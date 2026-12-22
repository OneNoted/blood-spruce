import json
import os
import select
import subprocess
from contextlib import contextmanager


def frame(message):
    body = (
        message
        if isinstance(message, bytes)
        else json.dumps(message, ensure_ascii=False).encode()
    )
    return f"Content-Length: {len(body)}\r\n\r\n".encode() + body


def request(method, params=None, number=None):
    value = {"jsonrpc": "2.0", "method": method}
    if params is not None:
        value["params"] = params
    if number is not None:
        value["id"] = number
    return frame(value)


class Client:
    def __init__(self, process):
        self.process = process
        self.buffer = b""

    def send(self, data):
        self.process.stdin.write(data)
        self.process.stdin.flush()

    def read(self):
        pipe = self.process.stdout
        assert select.select([pipe], [], [], 10)[0], "no response before timeout"
        part = os.read(pipe.fileno(), 65536)
        assert part, "early server exit"
        self.buffer += part

    def read_message(self):
        while b"\r\n\r\n" not in self.buffer:
            self.read()
        header, self.buffer = self.buffer.split(b"\r\n\r\n", 1)
        assert header.startswith(b"Content-Length: "), header
        length = int(header.split(b": ")[1])
        while len(self.buffer) < length:
            self.read()
        body, self.buffer = self.buffer[:length], self.buffer[length:]
        return json.loads(body)

    def receive(self):
        response = self.read_message()
        assert response["jsonrpc"] == "2.0"
        return response

    def call(self, method, params=None, number=1):
        self.send(request(method, params, number))
        value = self.receive()
        assert value["id"] == number, value
        assert "result" in value, value
        return value["result"]


COMMAND = ["transfusion", "run", "--", "lsp"]


@contextmanager
def session():
    with subprocess.Popen(
        COMMAND, stdin=subprocess.PIPE, stdout=subprocess.PIPE
    ) as process:
        client = Client(process)
        try:
            yield client
            client.send(request("shutdown", number=4) + request("exit"))
            assert client.receive() == {"jsonrpc": "2.0", "id": 4, "result": None}
            assert process.wait(timeout=10) == 0
            assert not client.buffer and not process.stdout.read()
        finally:
            if process.poll() is None:
                process.kill()


def lifecycle():
    with session() as client:
        for b in request("initialize", {"capabilities": {}}, "λ🐦"):
            client.send(bytes([b]))
        hello = client.receive()
        assert hello["id"] == "λ🐦"
        assert hello["result"]["capabilities"]["positionEncoding"] == "utf-16"
        client.send(
            request("initialized") + frame(b"{nope") + request("no/such", number=-11)
        )
        assert client.receive()["error"]["code"] == -32700
        error = client.receive()
        assert error["id"] == -11 and error["error"]["code"] == -32601
    for data in [
        b"",
        request("exit"),
        b"Content-Length: 42\r\n\r\n{}",
        b"X: 2\r\n\r\n{}",
    ]:
        stopped = subprocess.run(
            COMMAND, input=data, capture_output=True, timeout=10, check=False
        )
        assert stopped.returncode == 1 and not stopped.stdout, stopped
    print("JSON-RPC handshake, UTF-8 frames, live pipe flushing and shutdown passed")


URI = "untitled:harbor.spr"


def notify(client, event, doc, **extra):
    client.send(request("textDocument/did" + event, {"textDocument": doc, **extra}))


def open_doc(client, text, uri=URI):
    notify(
        client, "Open", {"uri": uri, "languageId": "spruce", "version": 1, "text": text}
    )
    return diagnosis(client, uri, 1)


def diagnosis(client, uri, version):
    data = client.receive()
    assert data["method"] == "textDocument/publishDiagnostics", data
    params = data["params"]
    assert params["uri"] == uri and params["version"] == version, params
    return params["diagnostics"]


def diagnostics():
    with session() as client:
        caps = client.call("initialize", {"capabilities": {}})["capabilities"]
        assert caps["textDocumentSync"] == 1
        errors = open_doc(client, '#å\r\n"🐧"; unknown')
        assert len(errors) == 1 and errors[0]["severity"] == 1, errors
        assert errors[0]["range"] == {
            "start": {"line": 1, "character": 6},
            "end": {"line": 1, "character": 13},
        }
        other = "untitled:帰"
        assert open_doc(client, "let n=1; n/0", other) == []
        notify(
            client,
            "Change",
            {"uri": URI, "version": 3},
            contentChanges=[{"text": "let t="}, {"text": "import q; q(1)"}],
        )
        assert diagnosis(client, URI, 3) == []
        notify(
            client,
            "Change",
            {"uri": URI, "version": 2},
            contentChanges=[{"text": "missing"}],
        )
        notify(client, "Close", {"uri": other})
        assert diagnosis(client, other, 1) == []
        notify(client, "Close", {"uri": URI})
        assert diagnosis(client, URI, 3) == []
    print(
        "Two unsaved buffers, UTF-16 diagnostic ranges and stale change handling passed"
    )


def units(s):
    return len(s.encode("utf-16-le")) // 2


def offset(point, text):
    line = text.split("\n")[point["line"]]
    part = line.encode("utf-16-le")[: 2 * point["character"]].decode("utf-16-le")
    return sum(len(x) + 1 for x in text.split("\n")[: point["line"]]) + len(part)


def navigation():
    with session() as client:
        caps = client.call("initialize", {"capabilities": {}})["capabilities"]
        assert caps["definitionProvider"] and caps["renameProvider"]["prepareProvider"]
        uri = 'untitled:Spruce "🐿"'
        doc = {"uri": uri}
        for i in range(32):
            prefix = '"🐦" ; ' * (i % 6)
            name = "breadth_" + str(i)
            source = (
                f"var x=0;\r\n{prefix}fn next(){{x=x+1; x}}\n{{let x=2; x}}; [x,next()]"
            )
            if i == 0:
                assert open_doc(client, source, uri) == []
            else:
                notify(
                    client,
                    "Change",
                    {**doc, "version": i + 1},
                    contentChanges=[{"text": source}],
                )
                assert diagnosis(client, uri, i + 1) == []
            params = {
                "textDocument": doc,
                "position": {"line": 1, "character": units(prefix + "fn next(){")},
            }

            def call(method, params=params, **changes):
                return client.call("textDocument/" + method, {**params, **changes})

            assert call("definition") == {
                "uri": uri,
                "range": {
                    "start": {"line": 0, "character": 4},
                    "end": {"line": 0, "character": 5},
                },
            }
            refs = call("references", context={"includeDeclaration": True})
            assert len(refs) == 5
            assert call("prepareRename") == refs[1]["range"]
            edits = call("rename", newName=name)["changes"][uri]
            assert [e["range"] for e in edits] == [r["range"] for r in refs]
            result = source
            for edit in reversed(edits):
                start, end = [
                    offset(edit["range"][key], source) for key in ["start", "end"]
                ]
                assert source[start:end] == "x"
                result = result[:start] + edit["newText"] + result[end:]
            assert (
                result
                == f"var {name}=0;\r\n{prefix}fn next(){{{name}={name}+1; {name}}}\n{{let x=2; x}}; [{name},next()]"
            )
    print("Applied 32 independent renames with CRLF, emoji, captures and shadowing")


def import_links():
    with session() as client:
        caps = client.call("initialize", {"capabilities": {}})["capabilities"]
        assert "documentLinkProvider" in caps
        folder = "file:///route%20one/"
        uri = folder + "main.spr"
        params = {"textDocument": {"uri": uri}}
        modules = ["fare", "calendar", "lines"]
        source = "import fare; import calendar as dates; import lines; dates"
        assert open_doc(client, source, uri) == []
        assert client.call("textDocument/documentLink", params) == []
        for name in reversed(modules):
            assert open_doc(client, "42", folder + name + ".spr") == []
        links = client.call("textDocument/documentLink", params)
        assert [x["target"] for x in links] == [folder + m + ".spr" for m in modules]
        for module, link in zip(modules, links, strict=True):
            start, end = [
                offset(link["range"][key], source) for key in ["start", "end"]
            ]
            assert source[start:end] == module
            out = client.call(
                "textDocument/definition",
                {**params, "position": link["range"]["start"]},
            )
            assert out["uri"] == link["target"]
        notify(client, "Close", {"uri": links[1]["target"]})
        assert diagnosis(client, links[1]["target"], 1) == []
        assert client.call("textDocument/documentLink", params) == links[::2]
    print("Three module links tracked open siblings as the workspace changed")


if __name__ == "__main__":
    lifecycle()
    diagnostics()
    navigation()
    import_links()
