# Spruce

A scripting language with a bytecode compiler, virtual machine and diagnostic tools written in Blood.

## Build

Install [mise](https://mise.jdx.dev/) and review [mise.toml](mise.toml). It builds the pinned [Transfusion](https://github.com/AfkaraLP/transfusion) interpreter once and shares it between projects.

```sh
mise trust
mise install
mise run test
mise run run -- --help
```

## Debug a payment

```sh
mise run run -- debug examples/ledger.spr 'break 5' continue locals continue 'watch next' 'frame 1' 'watch charge'
mise run run -- debug examples/ledger.spr continue 'break 5' reverse 'watch balance'
mise run debugger
```

Stop inside a closure, inspect its caller and rewind a finished run. To do this in Neovim, [configure the debug adapter](docs/releases/v0.10.0.md) or test it with `mise run adapter`. The [debugger guide](docs/releases/v0.9.0.md) traces the declined payment and lists commands for stepping, watches and source breakpoints.

## Expressions

```sh
mise run run -- eval '9 * -(5 - 8) / 3'
mise run run -- tokens 'items >= 3'
mise run run -- eval '"soup" > "salad"'
```

These print 9, a token listing and true. Spruce compiles expressions to stack instructions before evaluating them. A type mismatch, overflow or division by zero reports the operator's location in the original source.

Integers are signed 64-bit values. Division truncates toward zero. A remainder keeps the sign of its dividend. Text compares in UTF-8 byte order. Equality distinguishes types. Only a boolean accepts `!`.

Use `disasm` to see what the VM executes. The first column is a zero-based instruction number. The second is the source byte offset. For example, an `if.true 8` that succeeds leaves the boolean on the stack and skips forward to instruction 8.

```sh
mise run run -- disasm 'true || 1 / 0 == 0'
mise run oracle
```

The optional oracle uses Python 3 to generate small expression trees and compare integer results with a separate evaluator. The interpreter, compiler and normal tests run entirely in Blood.

## Script files

```sh
mise run run -- check examples/fare.spr
mise run run -- run examples/fare.spr
mise run run -- run examples/route.spr
```

Files can declare immutable values with `let` or assignable slots with `var`. A block returns its final expression. An empty block and a block ending in a statement both return `nil`. Use a semicolon after a binding, assignment, print or discarded expression.

```text
var total = 0;
var n = 1;
while n <= 10 {
    total = total + n;
    n = n + 1;
}
print total;
```

This prints 55. The file runner only displays what you print. Inline `eval` also displays the last result. See the [script examples and limits](docs/releases/v0.2.0.md).

## Functions and profiling

```sh
mise run run -- eval 'fn gcd(x,y) { if y == 0 { x } else { gcd(y, x % y) } } gcd(143,91)'
mise run run -- run examples/primes.spr
mise run run -- profile examples/primes.spr
mise run oracle
```

The first command prints 13. The [sieve](examples/primes.spr) chains closures together to reject composite numbers. The [function guide](docs/releases/v0.3.0.md) covers captured variables, call limits and interpretation of the profiler's instruction counts.

## Lists and text

```sh
mise run run -- eval 'let xs = range(7, 0, -2); [xs[-1], xs[1:3], put(xs, 0, 9)]'
mise run run -- eval 'var t = 0; for n in split("9,-3,8", ",") { t = t + int(n); } t'
mise run run -- run examples/tides.spr
```

The first expression returns `[1, [5, 3], [9, 5, 3, 1]]`. The second sums three signed fields to get 14. The [tide table](examples/tides.spr) finds the longest open interval at each station. Read the [sequence guide](docs/releases/v0.4.0.md) for indexing, loop bindings and builtins.

## Records and JSON filters

```sh
mise run run -- filter examples/dispatch.spr examples/orders.json
mise run run -- eval 'let d = dict {"station":"North","depth":3}; to_json(put(d,"depth",4))'
```

The [dispatch script](examples/dispatch.spr) reports 33 shipped units across three regions and one pending order. Filter programs can read a document from a file or stdin. See the [dictionary and filter guide](docs/releases/v0.5.0.md) for missing fields, ordering, limits and a CSV pipeline using Quarry.

## Modules

```sh
mise run run -- deps examples/ferry/trips.spr
mise run run -- profile examples/ferry/trips.spr
mise run run -- filter examples/ferry/plan.spr examples/ferry/requests.json
```

The [ferry planner](examples/ferry/plan.spr) imports sailing and pricing functions that share a single calendar. The [module guide](docs/releases/v0.6.0.md) covers private bindings, initialization order, cycle diagnostics and early returns.

## Editor

Start the [language server](docs/releases/v0.7.0.md) in this checkout with `mise exec -- transfusion run -- lsp`. It can find definitions and references, report compiler errors and check that a rename preserves lexical scope. [Try an unfinished call](docs/releases/v0.8.0.md) for completion, signature help, spelling corrections and links to open sibling modules.

Run `mise run editor` for the protocol checks or `mise run neovim` for a headless Neovim session.
