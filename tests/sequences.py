import json
import random
import tempfile
from pathlib import Path

from scripts import script


def literal(value):
    return json.dumps(value, ensure_ascii=False)


def check_script(path, source, values):
    path.write_text(source)
    result = script(path).splitlines()
    if result != values:
        raise AssertionError((source, result, values))


def samples(rng):
    chars = "éあa🔔💿o\u0304"
    for _ in range(120):
        text = "".join(rng.choices(chars, k=rng.randrange(1, 21)))
        start, stop = rng.sample(range(-26, 26), 2)
        step = rng.choice([-7, -3, -1, 1, 2, 4])
        index = rng.randrange(-len(text), len(text))
        numbers = list(range(start, stop, step))
        prefix = f"range({start},{stop},{step})"
        yield f"{prefix}[{index}:]", numbers[index:]
        yield f"{literal(text)}[{start}:{stop}]", text[start:stop]
        yield f"{literal(text)}[{index}]", text[index]
        delimiter = rng.choice(chars)
        yield f"split({literal(text)}, {literal(delimiter)})", text.split(delimiter)
        yield f'{{ var r=""; for c in {literal(text)} {{ r=c+r; }} r }}', text[::-1]
        yield f"int({literal(f'{start:+04}')})", start


def schedule(readings):
    best = (0, 0)
    for begin in range(len(readings)):
        for end in range(begin + 1, len(readings) + 1):
            if end - begin > best[1] - best[0] and all(
                x is not None and x >= 0 for x in readings[begin:end]
            ):
                best = (begin, end)
    if best == (0, 0):
        return "closed"
    return "–".join(f"{6 + n // 2:02}:{30 * (n % 2):02}" for n in best)


def check():
    rng = random.Random(401)
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "sequences.spr"
        cases = list(samples(rng))
        for begin in range(0, len(cases), 60):
            part = cases[begin : begin + 60]
            statements = [f"print [{code}];" for code, _ in part]
            check_script(path, "\n".join(statements), [literal([v]) for _, v in part])
        source = Path("examples/tides.spr").read_text().split("let gauges =")[0]
        for batch in range(10):
            lines, expected = [], []
            for n in range(10):
                values = rng.choices([None, -2, -1, 0, 1, 3], k=rng.randrange(1, 25))
                data = ",".join("" if x is None else str(x) for x in values)
                name = f"Gauge {batch}-{n}"
                lines.append(f'print window("{name}|{data}");')
                expected.append(f"{name} {schedule(values)}")
            check_script(path, source + "\n".join(lines), expected)
    print(
        f"Matched {len(cases)} sequence expressions and 100 exhaustive tide schedules"
    )


if __name__ == "__main__":
    check()
