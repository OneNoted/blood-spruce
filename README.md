# Spruce

A scripting language with a bytecode compiler, virtual machine and diagnostic tools written in Blood.

## Build

Install [mise](https://mise.jdx.dev/). It builds the pinned [Transfusion](https://github.com/AfkaraLP/transfusion) interpreter once and shares it between projects.

```sh
mise install
mise run test
mise run run -- --help
```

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
