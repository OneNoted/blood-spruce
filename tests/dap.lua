local plugin = assert(vim.env.NVIM_DAP, "Set NVIM_DAP to an nvim-dap checkout")
vim.opt.runtimepath:prepend(plugin)
local dap = require("dap")
local program = vim.fn.fnamemodify("examples/ledger.spr", ":p")
vim.cmd.edit(vim.fn.fnameescape(program))
vim.bo.filetype = "spruce"
dap.adapters.spruce = {
  type = "executable",
  command = "transfusion",
  args = { "run", "--", "dap" },
}
local stops, output = {}, {}
dap.listeners.after.event_stopped.spruce = function(_, event)
  table.insert(stops, event.reason)
end
dap.listeners.after.event_output.spruce = function(_, event)
  if event.category == "stdout" then table.insert(output, event.output) end
end
local function wait_for(description, check)
  assert(vim.wait(10000, check, 15), description .. " " .. vim.inspect(stops))
end
local last_frame
local function stop(number, reason, line)
  local frame
  wait_for("frame " .. number, function()
    local session = dap.session()
    frame = session and session.current_frame
    if not frame or frame.id == last_frame or not frame.scopes or #stops < number or frame.line ~= line then return false end
    for _, scope in ipairs(frame.scopes) do
      if not scope.variables then return false end
    end
    return true
  end)
  last_frame = frame.id
  assert(stops[number] == reason, vim.inspect(stops))
  assert(frame.source.path == program and frame.name == "post", vim.inspect(frame.source))
  assert(vim.api.nvim_win_get_cursor(0)[1] == line)
  local values = {}
  for _, scope in ipairs(frame.scopes) do
    for _, member in ipairs(scope.variables) do
      values[member.name] = member.value
    end
  end
  return values
end

vim.api.nvim_win_set_cursor(0, { 5, 0 })
dap.toggle_breakpoint()
dap.run({ type = "spruce", request = "launch", name = "Ledger", program = program })
local first = stop(1, "breakpoint", 5)
assert(first.balance == "60" and first.next == "36", vim.inspect(first))
dap.continue()
local second = stop(2, "breakpoint", 5)
assert(second.balance == "36" and second.next == "-9", vim.inspect(second))
dap.step_back()
local previous = stop(3, "step", 4)
assert(previous.amount == "-45" and previous.next == nil, vim.inspect(previous))
dap.reverse_continue()
local original = stop(4, "breakpoint", 5)
assert(vim.deep_equal(original, first))
dap.clear_breakpoints()
dap.continue()
wait_for("exit", function() return dap.session() == nil end)
assert(table.concat(output) == "posted\nposted\ndeclined\nposted\nposted\n", vim.inspect(output))
print("Neovim stopped in the till, read captures, stepped backwards, revisited the prior debit and resumed")
