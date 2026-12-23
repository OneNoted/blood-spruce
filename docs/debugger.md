# The debugger

`spruce debug FILE` stops at the first statement and asks what to do. You can also put the commands on the command line, one for each argument, which is handy for a script or a bug report.

## Find out where the jam went

[`shop.spr`](../examples/shop.spr) sells tea and jam and fails on the last order, because the stock has no jam in it. Not "0 jam", but no such key. The mistake was made earlier.

```sh
$ spruce debug examples/shop.spr continue 'break 7' reverse 'watch stock' reverse 'watch stock' reverse 'watch stock'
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
dict {"tea": 3}
rewound to 156 instructions, 38 output bytes
breakpoint examples/shop.spr:7:5
      left
dict {"tea": 4}
rewound to 100 instructions, 19 output bytes
breakpoint examples/shop.spr:7:5
      left
dict {"jam": 3, "tea": 4}
```

`continue` runs into the crash. Only then is the breakpoint set, on the line where a sale is done. Each `reverse` goes back one sale. Between the second and the third stop the jam disappears, and line 6 is where that happens: it removes an item that is sold out, and nothing puts it back.

In the [playground](https://onenoted.github.io/blood-spruce/) it takes two clicks on `stock`.

## Commands

| Command | Effect |
| --- | --- |
| `break 23` | Stop at the first statement on line 23 |
| `break fares.spr:4:5` | Stop in another module, at the first statement from column 5 on |
| `clear 23` | Remove that breakpoint |
| `continue` | Run to the next breakpoint, a mistake or the end |
| `step` | Run one statement and follow it into calls |
| `next` | Run one statement, calls included |
| `out` | Run until the current function has returned |
| `back` | Go back one statement |
| `reverse` | Go back to the previous breakpoint, or to the start |
| `stack` | Show the calls, the innermost first |
| `frame 1` | Look at the caller. The next step selects frame 0 again. |
| `locals` | Show the variables of the chosen frame |
| `watch code` | Evaluate an expression in the chosen frame |
| `help`, `quit` | At the prompt |

A breakpoint inside a call also stops `next` and `out`. `watch` can call the functions of your script. It works on a copy, so an assignment inside a function has no effect on the run, and it may take a million instructions.

The exit status is 1 if the script stands at a mistake when the debugger ends, or if a command on the command line was wrong.

## How it goes back

A Spruce script can't read the clock, a random number or a file while it runs. The same script always takes the same path. So the debugger keeps no history: to go back it starts again, runs the same instructions, and stops earlier. Variables, calls and output are then what they were.

This costs time instead of memory. After a million instructions a step back takes about 15 milliseconds, and at the limit of 100 million between one and two seconds. The terminal can't take back what it has printed, so the debugger tells you how much of the output belongs to the moment you are at.

For debugging inside an editor, see [Editors](editors.md).
