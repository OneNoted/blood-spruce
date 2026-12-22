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

    def receive(self):
        while b"\r\n\r\n" not in self.buffer:
            self.read()
        header, self.buffer = self.buffer.split(b"\r\n\r\n", 1)
        assert header.startswith(b"Content-Length: "), header
        length = int(header.split(b": ")[1])
        while len(self.buffer) < length:
            self.read()
        body, self.buffer = self.buffer[:length], self.buffer[length:]
        response = json.loads(body)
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
        stopped = subprocess.run(COMMAND, input=data, capture_output=True, timeout=10)
        assert stopped.returncode == 1 and not stopped.stdout, stopped
    print("JSON-RPC handshake, UTF-8 frames, live pipe flushing and shutdown passed")


if __name__ == "__main__":
    lifecycle()
