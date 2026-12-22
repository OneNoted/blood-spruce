local buf = vim.api.nvim_get_current_buf()
vim.api.nvim_buf_set_name(buf, vim.fn.tempname() .. " tide.spr")
vim.bo[buf].filetype = "spruce"
local function write(lines)
  vim.api.nvim_buf_set_lines(buf, 0, -1, false, lines)
end

write({ "let base=7;", "fn price(x){base+x}", '"🐟"; price(missing)' })
local exited
local id = assert(vim.lsp.start({
  name = "spruce",
  cmd = { "transfusion", "run", "--", "lsp" },
  root_dir = vim.fn.getcwd(),
  on_exit = function(code, signal)
    exited = { code, signal }
  end,
}))
local client = assert(vim.lsp.get_client_by_id(id))
local function diagnostics(n)
  assert(vim.wait(6000, function()
    return #vim.diagnostic.get(buf) == n
  end), vim.inspect(vim.diagnostic.get(buf)))
  return vim.diagnostic.get(buf)
end
local issue = diagnostics(1)[1]
assert(issue.lnum == 2 and issue.col == #'"🐟"; price(' and issue.message:find("missing"), vim.inspect(issue))
write({ "let base=7;", "fn price(x){base+x}", '"🐟"; price(base)' })
diagnostics(0)
local doc = vim.lsp.util.make_text_document_params(buf)
local function query(method, options)
  local params = options or {}
  params.textDocument = doc
  local response, err = client:request_sync("textDocument/" .. method, params, 4000, buf)
  assert(response and not response.err, vim.inspect(response or err))
  return response.result
end
local symbols = query("documentSymbol")
assert(#symbols == 2 and symbols[2].name == "price", vim.inspect(symbols))
local call = { line = 2, character = 6 }
local name = { line = 2, character = 12 }
local def = query("definition", { position = call })
assert(def.uri == doc.uri and def.range.start.line == 1 and def.range.start.character == 3)
local hover = query("hover", { position = call })
assert(hover.contents.value == "fn price(x)")
local refs = query("references", { position = name, context = { includeDeclaration = false } })
assert(#refs == 2)
local edit = query("rename", { position = name, newName = "fare" })
vim.lsp.util.apply_workspace_edit(edit, client.offset_encoding)
local actual = vim.api.nvim_buf_get_lines(buf, 0, -1, false)
assert(vim.deep_equal(actual, { "let fare=7;", "fn price(x){fare+x}", '"🐟"; price(fare)' }), vim.inspect(actual))
write({ "let fare=7;", "fn price(x){fare+x}", '"🐟"; pri' })
diagnostics(1)
local choices = query("completion", { position = { line = 2, character = 9 } })
assert(#choices == 1 and choices[1].detail == "fn price(x)", vim.inspect(choices))
vim.lsp.util.apply_text_edits({ choices[1].textEdit }, buf, client.offset_encoding)
diagnostics(0)
assert(vim.api.nvim_buf_get_lines(buf, 2, 3, false)[1] == '"🐟"; price')
write({ "fn fare(day,n){day*n}", "fare(len([1,2]), " })
diagnostics(1)
local help = query("signatureHelp", { position = { line = 1, character = 17 } })
assert(help.activeParameter == 1 and help.signatures[1].label == "fare(day, n)", vim.inspect(help))
write({ "fn fare(day,n){day*n}", '"⛴"; frae(4,5)' })
diagnostics(1)
local fixes = query("codeAction", {
  range = { start = { line = 1, character = 5 }, ["end"] = { line = 1, character = 8 } },
  context = { diagnostics = {}, only = { "quickfix" } },
})
assert(#fixes == 1 and fixes[1].isPreferred, vim.inspect(fixes))
vim.lsp.util.apply_workspace_edit(fixes[1].edit, client.offset_encoding)
diagnostics(0)
assert(vim.api.nvim_buf_get_lines(buf, 1, 2, false)[1] == '"⛴"; fare(4,5)')
client:stop()
assert(vim.wait(6000, function() return exited ~= nil end))
assert(vim.deep_equal(exited, { 0, 0 }), vim.inspect(exited))
print("Neovim verified diagnostics, navigation, rename, completion, signatures and a spelling fix")
