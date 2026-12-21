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
