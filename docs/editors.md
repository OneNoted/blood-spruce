# Editors

`spruce lsp` is a language server and `spruce dap` a debug adapter. Both talk over standard input and output, so any editor that speaks the [Language Server Protocol](https://microsoft.github.io/language-server-protocol/) or the [Debug Adapter Protocol](https://microsoft.github.io/debug-adapter-protocol/) can start them. They are tested with Neovim.

## Neovim

Put this in your configuration. It needs `spruce` on your `PATH`.

```lua
vim.filetype.add({ extension = { spr = "spruce" } })

vim.api.nvim_create_autocmd("FileType", {
  pattern = "spruce",
  callback = function(event)
    vim.lsp.start({
      name = "spruce",
      cmd = { "spruce", "lsp" },
      root_dir = vim.fs.dirname(vim.api.nvim_buf_get_name(event.buf)),
    })
  end,
})
```

For the debugger, install [nvim-dap](https://github.com/mfussenegger/nvim-dap) and add this.

```lua
local dap = require("dap")
dap.adapters.spruce = { type = "executable", command = "spruce", args = { "dap" } }
dap.configurations.spruce = {
  {
    name = "Debug this script",
    type = "spruce",
    request = "launch",
    program = "${file}",
  },
}
```

Open [`examples/ledger.spr`](../examples/ledger.spr), set a breakpoint on line 5 with `:DapToggleBreakpoint` and start with `:DapContinue`. `:lua require("dap").step_back()` goes back one statement and `:lua require("dap").reverse_continue()` to the previous breakpoint.

## What the language server does

- Mistakes appear as you type, at the place the compiler complains about. Nothing is executed.
- Completion offers the names that are visible at the cursor, and signature help shows which argument you are at, also in a line that isn't finished.
- Go to definition, references, highlights, hover and the outline of a file.
- An unknown name gets a suggestion if there is a similar one.
- Rename compiles the result and compares what every name refers to. If your new name would capture another variable, you get an error and no edit.
- `import sailing;` links to `sailing.spr` when that file is open too.

Each open file is looked at by itself. Mistakes across modules show up with `spruce check`. While a file has a mistake, only completion and signature help answer. The server holds up to 64 open files and 8 MiB.

## What the debug adapter does

It launches a script by its path, with `stopOnEntry` if you like, and offers breakpoints, stepping in both directions, the call stack, local and captured variables, and watches. Lists and dictionaries open up item by item. A mistake in the script stops the session where it happened, and you can go back from there.

- Conditional breakpoints are not supported and show as unverified.
- When a script ends normally the session is over. To go back from the end, use [`spruce debug`](debugger.md).
- After going back, output that runs again is shown again.
- Edits take effect with the next session.
