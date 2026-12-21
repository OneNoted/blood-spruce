# Spruce

A scripting language with a bytecode compiler, virtual machine and diagnostic tools written in Blood.

## Build

Install [mise](https://mise.jdx.dev/). It builds the pinned [Transfusion](https://github.com/AfkaraLP/transfusion) interpreter once and shares it between projects.

```sh
mise install
mise run test
mise run run -- --help
```
