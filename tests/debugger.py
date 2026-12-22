import json
import os
import random
import re
import subprocess
import tempfile
from pathlib import Path

from scripts import script


def run(path, *commands, status=0):
    p = subprocess.run(
        [os.environ.get("BLOOD", "transfusion"), "run", "--", "debug", path, *commands],
        text=True,
        capture_output=True,
        check=False,
        timeout=20,
    )
    assert p.returncode == status, (p.returncode, p.stdout[-500:], p.stderr)
    return p.stdout, p.stderr


def output(text):
    return "".join(
        json.loads(s[7:]) for s in text.splitlines() if s.startswith("output ")
    )


def watch_values(text):
    return [int(s) for s in text.splitlines() if re.fullmatch(r"-?\d+", s)]


def cashier(root):
    rng = random.Random(949753)
    fees = [rng.randrange(-85, 25) for _ in range(75)]
    caller = root / "main.spr"
    library = root / "till.spr"
    library.write_text(
        "fn till(n) {\n"
        "  var total=n;\n"
        "  fn debit(amount) {\n"
        "    let next=total+amount;\n"
        "    if next<0 {return false;}\n"
        "    total=next;\n"
        "    true\n"
        "  }\n"
        "  debit\n"
        "}\n"
        "till\n"
    )
    caller.write_text(
        f"import till as make;\nlet charge=make(125);\nfor fee in {fees} {{\n"
        '    if charge(fee) {print fee;} else {print "declined";}\n'
        "}\n"
    )
    total = 125
    balances = []
    lines = []
    for fee in fees:
        balances.append((total, fee, total + fee, fee))
        if total + fee >= 0:
            total += fee
            lines.append(str(fee))
        else:
            lines.append("declined")
    commands = ["break till.spr:5"]
    inspect = ("watch total", "watch amount", "watch next", "frame 1", "watch fee")
    for fee in fees:
        commands.extend(("continue", *inspect))
    text, err = run(caller, *commands, "continue")
    assert not err
    assert text.count(f"breakpoint {library}:5:5") == len(fees)
    assert text.count(f"*1 <script> {caller}:4:") == len(fees)
    assert watch_values(text) == [n for row in balances for n in row]
    assert output(text) == script(caller) == "".join(f"{line}\n" for line in lines)
    commands = ["continue", "break till.spr:5"]
    for _ in fees[-15:]:
        commands.extend(("reverse", *inspect))
    text, err = run(caller, *commands)
    assert not err
    assert watch_values(text) == [n for row in balances[:-16:-1] for n in row]
    counts = [int(x) for x in re.findall(r"rewound to (\d+) instructions", text)]
    assert len(set(counts)) == 15 and counts == sorted(counts, reverse=True)
    print(
        "Matched the amounts, balances, caller frames and output at 75 stops and 15 reverse stops"
    )


def error_handling(root):
    path = root / "failure.spr"
    path.write_text("fn bad(x) {\n  42/x\n}\nprint bad(0);")
    text, _ = run(path, "continue", "stack", "watch x", status=1)
    assert f"fault {path}:2:5" in text and f"*0 bad {path}:2:5" in text
    assert watch_values(text) == [0]
    text, _ = run(path, "continue", "back", "watch x")
    assert f"step {path}:2:3" in text and watch_values(text) == [0]
    _, err = run(path, "break 3", status=1)
    assert "no executable statement" in err
    _, err = run(path, "continue", "watch bad(4)", status=1)
    assert "cannot call program functions" in err
    path.write_text("import missing;\nmissing(3)")
    _, err = run(path, status=1)
    assert str(path) in err and "missing.spr" in err
    print(
        "Checked fault recovery, unavailable breakpoints, watch isolation and import diagnostics"
    )


with tempfile.TemporaryDirectory() as work:
    cashier(Path(work))
    error_handling(Path(work))

for name in ("primes", "route", "tides", "ledger"):
    path = Path(f"examples/{name}.spr")
    log, errors = run(path, "continue")
    assert not errors and output(log) == script(path)
print("Matched the normal interpreter on four examples")
