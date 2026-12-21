import math
import random
import tempfile
from pathlib import Path

from scripts import script


def counters(rng):
    a, b = rng.sample(range(-100, 100), 2)
    changes = [rng.randrange(-5, 6) for _ in range(15)]
    statements = [
        "fn counter(x) { var n = x; fn(y) { n = n+y; n } }",
        f"let a = counter({a}); let b = counter({b});",
    ]
    outputs = []
    for delta in changes:
        if rng.randrange(2):
            statements.append(f"print a({delta});")
            a += delta
            outputs.append(str(a))
        else:
            statements.append(f"print b({delta});")
            b += delta
            outputs.append(str(b))
    return "\n".join(statements), outputs


def skipped(rng):
    maximum, step, block = (
        rng.randrange(30, 50),
        rng.randrange(1, 7),
        rng.randrange(2, 8),
    )
    source = f"""
    var total = 0;
    var n = 0;
    while true {{
        n = n + {step};
        if n > {maximum} {{ break; }} else {{}};
        if n % {block} == 0 {{ continue; }} else {{}};
        let m = n;
        {{ let n = 2*m; total = total + n; }};
    }}
    print total;
    """
    return source, [
        str(sum(2 * n for n in range(step, maximum + 1, step) if n % block))
    ]


def check():
    primes = [
        x for x in range(2, 101) if all(x % d for d in range(2, math.isqrt(x) + 1))
    ]
    assert script("examples/primes.spr").splitlines() == [
        *map(str, primes),
        "count",
        str(len(primes)),
    ]
    table = script("examples/primes.spr", "profile").splitlines()
    assert sum(int(row.split()[1]) for row in table[2:]) == int(table[0].split()[1])
    rng = random.Random(3017)
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "oracle.spr"
        for _ in range(40):
            for build in [skipped, counters]:
                source, expected = build(rng)
                path.write_text(source)
                actual = script(path).splitlines()
                if actual != expected:
                    raise AssertionError((source, actual, expected))
        pairs = [
            (rng.randrange(1, 1_000_000), rng.randrange(1, 1_000_000))
            for _ in range(80)
        ]
        path.write_text(
            "fn gcd(x,y) { if y == 0 { x } else { gcd(y, x % y) } }\n"
            + "\n".join(f"print gcd({a},{b});" for a, b in pairs)
        )
        assert list(map(int, script(path).splitlines())) == [
            math.gcd(a, b) for a, b in pairs
        ]
    print(
        "Matched primes, exclusive profile totals, 80 stateful programs and 80 recursive gcd calls"
    )


if __name__ == "__main__":
    check()
