import os
import subprocess
import tempfile
from pathlib import Path


def script(path, mode="run", *, status=0):
    p = subprocess.run(
        [os.environ.get("BLOOD", "transfusion"), "run", "--", mode, path],
        capture_output=True,
        text=True,
        check=False,
        timeout=5,
    )
    if p.returncode != status or bool(p.stderr) != bool(status):
        raise AssertionError((path, p.returncode, p.stdout, p.stderr))
    return p.stderr if status else p.stdout


def check():
    times = [n for n in range(13, 181, 13) if not 50 <= n < 80]
    assert script("examples/route.spr").splitlines() == [
        *map(str, times),
        "departures",
        str(len(times)),
    ]
    assert script("examples/fare.spr") == "fare in crowns\n70\n"
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "trial.spr"
        path.write_text("let x = 1;\nprint x / 0;")
        assert script(path, "check") == "ok\n"
        assert script(path, status=1).startswith(f"{path}:2:9: division by zero")
        path.write_text("let y = z;")
        assert script(path, "check", status=1).startswith(f"{path}:1:9: unknown name")
        path.write_bytes(b"\xff")
        assert "invalid UTF-8" in script(path, status=1)
        path.write_bytes(b"x" * (2**20 + 1))
        assert "source exceeds" in script(path, status=1)
    print("Matched the timetable, fare, check mode and file diagnostics")


if __name__ == "__main__":
    check()
