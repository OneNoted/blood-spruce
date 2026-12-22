import json
import os
import random
import subprocess
import tempfile
from pathlib import Path


def filter_run(script, data, path="-"):
    return subprocess.run(
        [os.environ.get("BLOOD", "transfusion"), "run", "--", "filter", script, path],
        check=False,
        input=data,
        capture_output=True,
        timeout=20,
    )


def compare(script, value, expected, path="-"):
    data = json.dumps(value, ensure_ascii=True).encode()
    if path != "-":
        path.write_bytes(data)
        data = b""
    result = filter_run(script, data, path)
    result.check_returncode()
    canonical = json.dumps(
        expected, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    assert result.stdout == (canonical + "\n").encode(), (
        result.stdout[:300],
        canonical[:300],
    )


def invalid(script, data, match):
    result = filter_run(script, data)
    assert result.returncode != 0 and not result.stdout, result
    assert match in result.stderr, result.stderr


def sample(rng, depth):
    text = "".join(rng.choices('a\nb\rα夜😀"\\\t\x00\x1c', k=rng.randrange(16)))
    if depth and rng.random() < 0.6:
        children = [sample(rng, depth - 1) for _ in range(rng.randrange(5))]
        if rng.random() < 0.5:
            return children
        return {f"{i} {text}": item for i, item in enumerate(children)}
    return rng.choice([None, True, False, text, rng.randrange(-(2**63), 2**63)])


def check_records(script, path, rng):
    script.write_text("fn(item) { item }")
    values = [sample(rng, 4) for _ in range(240)]
    values.extend([2**63 - 1, -(2**63), "n" * 70000])
    compare(script, values, values)
    compare(script, values, values, path)
    invalid(script, b'{"a":1,"a":false}', b"duplicate key")
    invalid(script, b"false false", b"JSON byte")
    invalid(script, b"9.7e4", b"integer")
    invalid(script, b"\xff", b"UTF-8")
    invalid(script, b" " * (2**20 + 1), b"1 MiB")
    script.write_text("fn(x){ print x; x }")
    invalid(script, b"true", b"without printing")
    script.write_text("fn(x){ x }")
    invalid(script, b"[1,]", b"JSON byte 3")


def check_updates(script, rng):
    script.write_text("""fn(ops) {
        var d = dict {};
        var log = [];
        for op in ops {
            let k = op[0];
            let old = get(d,k,0);
            d = if op[1]==nil { remove(d,k) } else { put(d,k,old+op[1]) };
            log = append(log,[old,has(d,k),len(d)]);
        }
        [log,pairs(d),keys(d),values(d),d]
    }""")
    keys = ["", "B", "ab", "a", "⚓", "é", "é", "表", '"', "\n", "z"]
    ops = [[rng.choice(keys), rng.choice([None, -3, 0, 5])] for _ in range(160)]
    log = []
    d = {}
    for key, delta in ops:
        previous = d.get(key, 0)
        if delta is None:
            d.pop(key, None)
        else:
            d[key] = previous + delta
        log.append([previous, key in d, len(d)])
    compare(
        script, ops, [log, sorted(d.items()), sorted(d), [d[k] for k in sorted(d)], d]
    )


def check_dispatch(rng):
    orders = []
    pending = []
    regions = {}
    for i in range(260):
        region = rng.choice(["South, coastal", "Bergen", "Zürich", "北", "East", ""])
        units = rng.choice([0, None, 1, 2, 17, 26])
        row = {"id": i, "region": region}
        if units is not None or rng.choice([True, False]):
            row["units"] = units
        orders.append(row)
        if units is None:
            pending.append(i)
        else:
            regions[region] = regions.get(region, 0) + units
    report = {"pending": pending, "regions": regions, "shipped": sum(regions.values())}
    compare("examples/dispatch.spr", orders, report)


if __name__ == "__main__":
    rng = random.Random(570)
    with tempfile.TemporaryDirectory() as root:
        script = Path(root) / "filter.spr"
        check_records(script, Path(root) / "input.json", rng)
        check_updates(script, rng)
    check_dispatch(rng)
    print("Matched 243 JSON values, 160 edits and 260 dispatch records against Python")
