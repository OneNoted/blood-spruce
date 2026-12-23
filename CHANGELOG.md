# Changelog

## 0.11.0

Spruce now builds with [Blood](https://blood-lang.org) itself, and runs in a web page as well as on the command line.

### New

- A [playground in the browser](https://onenoted.github.io/blood-spruce/) runs a script while you type, marks mistakes in place, draws which line ran when, and steps back through the run.
- `build/spruce.wasm` and `web/spruce.js` do the same for other pages, with the calls `run`, `check`, `record`, `revisit` and `lastChange`.
- `spruce debug` without commands opens a prompt.
- Watches can call the functions of the script.
- `--steps N` sets the limit on instructions for `run`, `eval`, `filter`, `profile` and `debug`.
- `spruce --version`, and `--help` for every command.
- `eval`, `disasm` and `tokens` also take a file.

### Changed

- `run` prints as it goes and keeps what was printed before a crash. Before, a crash lost all output, and output was limited to 1 MiB.
- A run may take 100 million instructions. It was one million.
- Copying or comparing large values costs extra instructions, and values may take up to 256 MiB.
- Columns in messages count UTF-16 units, as editors do. They were bytes.
- `disasm` and `tokens` show line and column instead of a byte offset.
- `profile` is sorted by instructions.
- `eval` of empty code gives `nil`. It was an error.
- `spruce` without a command is an error with status 2. It printed the help.
- Some messages are reworded, and a missing module is reported at its import.

### Gone

- A lone `.` in a script. It was accepted and meant nothing.

## Earlier versions

- 0.10.0: debug adapter for editors
- 0.9.0: debugger that runs forwards and backwards
- 0.8.0: completion, signature help and spelling fixes in unfinished scripts
- 0.7.0: language server with checked rename
- 0.6.0: modules and `deps`
- 0.5.0: dictionaries, JSON and `filter`
- 0.4.0: lists, text operations and `for`
- 0.3.0: functions, closures and `profile`
- 0.2.0: script files, variables, branches and loops
- 0.1.0: expressions, `tokens`, `disasm` and `eval`
