import random
import tempfile
from pathlib import Path

from records import compare
from scripts import script


def diagnose(root):
    entry = root / "main.spr"
    first = root / "fare.spr"
    second = root / "cost.spr"
    entry.write_text("import fare;\nprint fare(0);")
    first.write_text("import cost as amount;\nfn fare(x) { amount(x) } fare")
    error = script(entry, "check", status=1)
    assert f"{first}:1:8: {second}: NotFound" in error, error
    second.write_text("import main; true")
    error = script(entry, "check", status=1)
    assert f"{second}:1:8: import cycle: main -> fare -> cost -> main" in error
    second.write_text("fn price(n) {\n  42/n\n} price")
    assert script(entry, "check") == "ok\n"
    error = script(entry, status=1)
    assert f"{second}:2:5: division by zero" in error
    assert f"at price ({first}:2:20)" in error, error
    assert f"at fare ({entry}:2:11)" in error, error
    second.write_bytes(b"\xff")
    assert f"{second}: invalid UTF-8" in script(entry, "check", status=1)
    second.write_text("#" * 2**20)
    assert "project source exceeds" in script(entry, "check", status=1)


def reference_order(graph):
    order = []

    def visit(i):
        if i in order:
            return
        for child in graph[i]:
            visit(child)
        order.append(i)

    visit(len(graph) - 1)
    return order


def graph(root, rng):
    for _ in range(24):
        count = rng.randrange(3, 17)
        graph = [
            rng.sample(range(i), rng.randrange(min(i, 4) + 1)) for i in range(count)
        ]
        values = []
        paths = []
        for i, children in enumerate(graph):
            path = root / f"part{i}.spr"
            paths.append(path)
            imports = "".join(f"import part{k} as p{k}; " for k in children)
            terms = "".join(f" + p{k}" for k in children)
            path.write_text(f"{imports}print {i}; {i}{terms}")
            values.append(i + sum(values[k] for k in children))
        entry = root / "entry.spr"
        entry.write_text(f"import part{count - 1} as f; print f;")
        order = reference_order(graph)
        assert list(map(int, script(entry).splitlines())) == order + [values[-1]]
        report = script(entry, "deps").splitlines()
        expected = [str(paths[k]) for k in order] + [str(entry)]
        assert [line.split(" ", 1)[1].split(" <- ")[0] for line in report] == expected


def chain(root):
    for i in range(65):
        text = f"import x{i + 1}; x{i + 1}+1" if i < 64 else "1"
        (root / f"x{i}.spr").write_text(text)
    assert script(root / "x1.spr") == ""
    assert "exceeds 64 modules" in script(root / "x0.spr", status=1)


def ticket(row):
    weekend = row["day"] % 7 >= 5
    start, stride = (480, 30) if weekend else (360, 15)
    for t in range(start, 1321, stride):
        if t < row["ready"]:
            continue
        peak = not weekend and (420 <= t < 540 or 960 <= t < 1080)
        return {"departure": t, "price": row["riders"] * (18 if peak else 12)}
    return None


def ferry(rng):
    rows = [
        {"day": d, "ready": m, "riders": rng.randint(1, 8)}
        for d in range(7)
        for m in (0, 360, 421, 479, 520, 539, 944, 978, 1079, 1320, 1321)
    ]
    rows.extend(
        {"day": rng.randrange(31), "ready": rng.randrange(1440), "riders": 3}
        for _ in range(120)
    )
    compare("examples/ferry/plan.spr", rows, list(map(ticket, rows)))


if __name__ == "__main__":
    rng = random.Random(384)
    with tempfile.TemporaryDirectory() as work:
        root = Path(work) / "harbor 1"
        root.mkdir()
        diagnose(root)
        graph(root, rng)
        chain(root)
    ferry(rng)
    print(
        "Matched diagnostics, 24 random import graphs, a 64-module chain and 197 passenger fares"
    )
