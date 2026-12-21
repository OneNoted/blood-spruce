import os
import random
import subprocess
from operator import add, mul, sub

compiler = os.environ.get("BLOOD", "transfusion")


def run(source):
    return subprocess.run(
        [compiler, "run", "--", "eval", source],
        check=False,
        capture_output=True,
        text=True,
        timeout=5,
    )


def divide(a, b):
    value = abs(a) // abs(b)
    return -value if (a < 0) != (b < 0) else value


operations = {
    "+": add,
    "-": sub,
    "*": mul,
    "/": divide,
    "%": lambda a, b: a - divide(a, b) * b,
}


def expression(rng, depth):
    if not depth or rng.randrange(5) == 0:
        n = rng.randint(-20, 20)
        return str(n), n
    left, a = expression(rng, depth - 1)
    right, b = expression(rng, depth - 1)
    key = rng.choice(list(operations))
    if not b and key in ("/", "%"):
        key = "-"
    value = operations[key](a, b)
    return f"({left} {key} {right})", value


def check():
    rng = random.Random(541)
    for _ in range(120):
        source, expected = expression(rng, 3)
        p = run(source)
        if p.returncode or p.stdout != f"{expected}\n" or p.stderr:
            raise ValueError((source, expected, p.stdout, p.stderr))

    for source, column in [("1 / 0", 3), ("3 * false", 3), ("2 + )", 5)]:
        p = run(source)
        if p.returncode != 1 or not p.stderr.startswith(f"<input>:1:{column}:"):
            raise ValueError((source, p.stderr))

    print("Matched 120 integer expressions and three error locations")


if __name__ == "__main__":
    check()
