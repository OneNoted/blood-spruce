import os
import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path

from server import Client, frame

COMMAND = [os.environ.get("BLOOD", "transfusion"), "run", "--", "dap"]


class DebugClient(Client):
    outgoing = 0
    incoming = 0

    def request(self, command, **arguments):
        self.outgoing += 1
        return frame(
            {
                "seq": self.outgoing,
                "type": "request",
                "command": command,
                "arguments": arguments,
            }
        )

    def message(self):
        value = self.read_message()
        self.incoming += 1
        assert value["seq"] == self.incoming, value
        return value

    def event(self, event):
        value = self.message()
        assert value["type"] == "event" and value["event"] == event, value
        return value.get("body", {})

    def reply(self, seq, command, *, ok=True):
        value = self.message()
        assert value["type"] == "response" and value["command"] == command, value
        assert value["request_seq"] == seq and value["success"] is ok, value
        return value["body"] if ok else value["message"]

    def call(self, command, *, ok=True, **kwargs):
        self.send(self.request(command, **kwargs))
        return self.reply(self.outgoing, command, ok=ok)

    def stop(self, reason):
        event = self.event("stopped")
        assert event["threadId"] == 1 and event["reason"] == reason, event
        return self.call("stackTrace", threadId=1)["stackFrames"]

    def evaluate(self, expr, selected):
        return self.call(
            "evaluate", expression=expr, frameId=selected["id"], context="hover"
        )

    def contents(self, item, **kwargs):
        return self.call(
            "variables", variablesReference=item["variablesReference"], **kwargs
        )["variables"]


@contextmanager
def session(*, start=1):
    with subprocess.Popen(
        COMMAND, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE
    ) as process:
        client = DebugClient(process)
        try:
            init = client.request(
                "initialize",
                adapterID="spruce",
                clientName="Harbour 🛟",
                linesStartAt1=bool(start),
                columnsStartAt1=bool(start),
            )
            for byte in init:
                client.send(bytes([byte]))
            caps = client.reply(1, "initialize")
            assert caps["supportsStepBack"] and caps["supportsConfigurationDoneRequest"]
            yield client
            client.call("disconnect")
            assert process.wait(timeout=10) == 0
            assert (
                not client.buffer
                and not process.stdout.read()
                and not process.stderr.read()
            )
        finally:
            if process.poll() is None:
                process.kill()


def ledger():
    program = str(Path("examples/ledger.spr").resolve())
    with session() as c:
        c.send(c.request("launch", program=program) + c.request("threads"))
        c.reply(2, "launch")
        c.event("initialized")
        assert c.reply(3, "threads")["threads"] == [{"name": "Spruce", "id": 1}]
        (source,) = c.call("loadedSources")["sources"]
        assert (
            c.call("source", sourceReference=source["sourceReference"])["content"]
            == Path(program).read_text()
        )
        stops = c.call(
            "setBreakpoints",
            source={"path": program},
            breakpoints=[{"line": 5}, {"line": 11}],
        )["breakpoints"]
        assert (
            stops[0] == {"verified": True, "line": 5, "column": 9}
            and not stops[1]["verified"]
        )
        c.call("configurationDone")
        frames = c.stop("breakpoint")
        assert [f["name"] for f in frames] == ["post", "<script>"]
        assert c.evaluate("next", frames[0])["result"] == "36"
        assert c.evaluate("charge", frames[1])["result"] == "-24"
        local, captured = c.call("scopes", frameId=frames[0]["id"])["scopes"]
        assert c.contents(captured)[0]["value"] == "60"
        assert [v["name"] for v in c.contents(local)] == ["next", "amount", "post"]
        c.call("continue", threadId=1)
        assert c.event("output")["output"] == "posted\n"
        second = c.stop("breakpoint")
        assert "expired" in c.call(
            "variables", variablesReference=local["variablesReference"], ok=False
        )
        assert c.evaluate("next", second[0])["result"] == "-9"
        c.call("reverseContinue", threadId=1)
        previous = c.stop("breakpoint")
        assert c.evaluate("amount", previous[0])["result"] == "-24"
        c.call("stepBack", threadId=1)
        assert c.stop("step")[0]["line"] == 4
        c.call("setBreakpoints", source=source, breakpoints=[])
        c.call("continue", threadId=1)
        assert c.event("output")["output"] == "posted\ndeclined\nposted\nposted\n"
        assert c.event("exited") == {"exitCode": 0}
        c.event("terminated")
    print(
        "Inspected two transactions, discarded stale handles and rewound across the first debit"
    )


def exception(root):
    lib = root / "charges.spr"
    main = root / "main 🚢.spr"
    lib.write_text(
        'fn charge(data){\r\n  let units=data["fees"];\r\n  42/units[1]\r\n}\r\ncharge'
    )
    main.write_text('import charges;\ncharges(dict {"fees":[24,0,45]})')
    with session(start=0) as c:
        c.call("launch", program=str(main))
        c.event("initialized")
        sources = c.call("loadedSources")["sources"]
        assert [s["path"] for s in sources] == [str(main), str(lib)]
        assert "Unknown source" in c.call("source", sourceReference=3, ok=False)
        c.call("configurationDone")
        frames = c.stop("exception")
        assert [(f["line"], f["column"]) for f in frames] == [(2, 4), (1, 7)]
        info = c.call("exceptionInfo", threadId=1)
        assert (
            str(lib) in info["details"]["stackTrace"] and "zero" in info["description"]
        )
        assert c.evaluate("units[1]", frames[0])["result"] == "0"
        data = c.evaluate("data", frames[0])
        (fees,) = c.contents(data)
        assert fees["indexedVariables"] == 3
        assert c.contents(fees, start=1, count=1)[0]["value"] == "0"
        c.call("stepBack", threadId=1)
        assert c.stop("step")[0]["column"] == 2
        c.call("terminate")
        c.event("terminated")
    print(
        "Matched zero-based CRLF frames, nested values, Unicode paths and exception details"
    )


def framing():
    for message in [
        b"Content-Length: 3\r\n\r\n{}",
        b"Content-Length: 1\r\n\r\n\xff",
        b"Content-Length: 9999999\r\n\r\n",
    ]:
        bad = subprocess.run(
            COMMAND, input=message, capture_output=True, check=False, timeout=10
        )
        assert bad.returncode == 1 and not bad.stdout and bad.stderr
    print("Rejected short, malformed and oversized packets on a clean protocol stream")


if __name__ == "__main__":
    ledger()
    with tempfile.TemporaryDirectory() as work:
        exception(Path(work))
    framing()
