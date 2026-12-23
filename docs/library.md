# Use Spruce from a program

## In a browser

`mise run wasm` writes `build/spruce.wasm`, about 250 KB. [`web/spruce.js`](../web/spruce.js) is the module that loads it. Neither needs anything else.

```js
import { load } from './spruce.js'

const spruce = await load(fetch('spruce.wasm'))
spruce.run('print "hello"; 6 * 7')
```

```json
{"output":"hello\n","value":"42","type":"int","steps":5,"diagnostics":[]}
```

| Call | Answer |
| --- | --- |
| `check(code)` | Compiles only. `diagnostics` is empty or has one mistake. |
| `run(code, limit)` | Output, value, type and the number of instructions. `limit` is 1,000,000 if you leave it out. |
| `record(code, limit)` | `lines`, with the line of every moment of the run, and the `answer` that `run` would give. `limit` is 100,000. |
| `revisit(code, moves, limit)` | The state after that many moves: `output`, `steps` and `frames` |
| `lastChange(code, moves, frame, variable, limit)` | The last of those moves that changed a variable, as `moves` and `line`, or `null`. `frame` and `variable` count into the answer of `revisit`. |

A mistake has a message, a range and the calls that led to it. Lines and characters count from 0 and characters are UTF-16 units, so they fit JavaScript strings and most editors as they are.

```json
{"message":"division by zero","range":{"start":{"line":0,"character":15},"end":{"line":0,"character":16}},"trace":[{"name":"half","start":{"line":1,"character":4}}]}
```

A moment is a place where the debugger can stop: before each statement, at a crash, and at the end. `lines` has `null` for a normal end. To step back, call `revisit` with one move less. Each frame has a `name`, a `start` and its `variables`, the innermost call first.

```js
const { lines, answer } = spruce.record(script)
const crash = spruce.revisit(script, lines.length - 1)
const before = spruce.revisit(script, lines.length - 2)
const changed = spruce.lastChange(script, lines.length - 1, 0, 0)
```

The calls are synchronous. A script can't touch the page, the network or the clock, `limit` bounds the time and the library never uses more than 256 MiB for values. Imports have nowhere to come from here and are reported as missing modules. The web server has to send the file as `application/wasm`.

[`site/app.js`](../site/app.js) is a complete playground on these calls.

## In Blood

```sh
blood pkg add https://github.com/OneNoted/blood-spruce --branch main --path lang --name spruce
```

```blood
namespace sums

pub fn main() needs { std.sys.Stdio } fails { spruce.SyntaxError, spruce.Crash, std.sys.IoError } {
    let project = spruce.Project.new("sums")
    project.add("sums", "var n = 0; for i in range(5) { n = n + i; } n")?
    let program = project.compile()?
    let vm = spruce.Machine.new(program, 10_000)
    vm.run(program)?
    std.sys.Stdio.write_out("${vm.heap.display(vm.result())}\n")?
}
```

A `Project` collects the source and says which module it wants next, a `Machine` runs the `Program`, and a `Debugger` moves a machine forwards and backwards. No function of the package needs a file, the network or a clock.
