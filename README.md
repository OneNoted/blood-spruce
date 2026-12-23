# Spruce

Spruce is a small scripting language with a time travel debugger: when a script crashes, you step backwards from the crash to its cause.

[Try it in your browser](https://onenoted.github.io/blood-spruce/) · [Language guide](docs/language.md) · [Releases](https://github.com/OneNoted/blood-spruce/releases) · [![CI](https://github.com/OneNoted/blood-spruce/actions/workflows/ci.yml/badge.svg)](https://github.com/OneNoted/blood-spruce/actions/workflows/ci.yml)

[![A script on the left and a chart of the lines it ran on the right. The debugger has gone back from the crash to the moment when line 6 removed the jam from the stock.](docs/playground.webp)](https://onenoted.github.io/blood-spruce/)

## What you can do with it

- **Step back.** `spruce debug` runs forwards and backwards, with breakpoints that you can set after the crash. See [The debugger](docs/debugger.md).
- **Write small scripts.** Functions, closures, lists, dictionaries and modules, in a language that fits in [one guide](docs/language.md).
- **Filter JSON.** `spruce filter script.spr data.json` passes a document through a function and prints the result. See [The command line](docs/command-line.md#filter-json).
- **Find the slow function.** `spruce profile` counts instructions, so two runs always give the same numbers.
- **Use your editor.** `spruce lsp` completes, renames and explains mistakes, and `spruce dap` brings the debugger, step back included. See [Editors](docs/editors.md).
- **Put it in a page or a program.** The same code is a WebAssembly file of about 250 KB and a Blood package. See [Use Spruce from a program](docs/library.md).

## Install

**In the browser:** nothing to install, [open the page](https://onenoted.github.io/blood-spruce/). Your script stays on your machine.

**As a program:** take the archive for your system from the [latest release](https://github.com/OneNoted/blood-spruce/releases/latest): `spruce-linux-x86_64.tar.gz`, `spruce-linux-arm64.tar.gz` or `spruce-macos-arm64.tar.gz`. The program inside is `spruce/spruce`, and it needs nothing else.

**From source:** install [Blood](https://blood-lang.org) and Clang, then build.

```sh
curl -fsSLO https://github.com/anomalyco/blood/raw/HEAD/tools/install/install.sh && sh install.sh
export PATH="$HOME/.blood/bin:$PATH"

git clone https://github.com/OneNoted/blood-spruce
cd blood-spruce
blood pkg update
mkdir -p build
blood build -o build/spruce
export PATH="$PWD/build:$PATH"
```

## A first session

[`examples/shop.spr`](examples/shop.spr) sells tea and jam, and fails on the last order.

```sh
$ spruce run examples/shop.spr
2 tea sold, 4 left
1 jam sold, 3 left
3 jam sold, 0 left
1 tea sold, 3 left
examples/shop.spr:4:21: missing key "jam"
    let left = stock[item] - count;
                    ^
  at sell (examples/shop.spr:13:20)
```

Why is there no jam in the stock, not even 0? Run into the crash, set a breakpoint where a sale is done, and go back sale by sale.

```sh
$ spruce debug examples/shop.spr continue 'break 7' reverse reverse 'watch stock' reverse 'watch stock'
entry examples/shop.spr:1:1
  var stock = dict { "tea": 6, "jam": 4 };
output "2 tea sold, 4 left\n1 jam sold, 3 left\n3 jam sold, 0 left\n1 tea sold, 3 left\n"
fault examples/shop.spr:4:21
      let left = stock[item] - count;
missing key "jam"
break examples/shop.spr:7:5
rewound to 206 instructions, 57 output bytes
breakpoint examples/shop.spr:7:5
      left
rewound to 156 instructions, 38 output bytes
breakpoint examples/shop.spr:7:5
      left
dict {"tea": 4}
rewound to 100 instructions, 19 output bytes
breakpoint examples/shop.spr:7:5
      left
dict {"jam": 3, "tea": 4}
```

One sale took the last three, and line 6 removes an item that is sold out. Without commands, `spruce debug` opens a prompt.

## How it works

The compiler turns a script into bytecode in one pass, and a stack machine executes it one instruction at a time. A script has no access to a clock, random numbers or files, so it always takes the same path. To go back, the debugger starts again and stops earlier. It stores no history.

| Folder | Contents |
| --- | --- |
| [`lang/`](lang/) | The language: `syntax` compiles, `run` holds the machine and its heap, `debug` moves it both ways, `editor` knows what a name means |
| [`app/`](app/) | The command line, the debugger prompt and the two servers for editors |
| [`web/`](web/) | The WebAssembly library and its JavaScript module |
| [`site/`](site/) | The web page |

If you read [Blood](https://blood-lang.org), look at `lang/`. A function that touches a file, the network or a clock has to say so with `needs`, which the compiler checks. None in there does, and that is why replaying a run is safe. Operations, tokens and mistakes are enums, the profiler and the debugger are plain loops around `Machine.step`, and the machine has its own mark-and-sweep heap. Property tests compare it with Blood's own arithmetic, text and list operations. `mise run check`, `test` and `site` run what CI runs.

## Limits

- Numbers are whole, 64 bits wide. There are no fractions.
- Lists and dictionaries are copied when you add to them, which is fine for tens of thousands of items.
- Going back late in a very long run is slow: between one and two seconds after 100 million instructions.
- The language server looks at one open file at a time. `spruce check` covers all modules.
- There is no formatter.
- Blood is pre-alpha and changes often, and Spruce changes with it.

## More

[Hearth](https://github.com/OneNoted/blood-hearth) steps through WebAssembly files instead of scripts, and [Shuttle](https://github.com/OneNoted/blood-shuttle) generates parsers if you want to start a language of your own. Both belong to a [collection of programs in Blood](https://github.com/OneNoted/blood-transfusions-boogaloo).
