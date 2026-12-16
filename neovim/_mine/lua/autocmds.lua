require "nvchad.autocmds"

-- Auto-reload files changed outside of neovim
vim.o.autoread = true
vim.api.nvim_create_autocmd({ "FocusGained", "BufEnter", "CursorHold", "CursorHoldI" }, {
  pattern = "*",
  callback = function()
    if vim.fn.mode() ~= "c" then
      vim.cmd "checktime"
    end
  end,
})

-- Poll for file changes every second, even when pane is not focused
local timer = vim.uv.new_timer()
timer:start(1000, 1000, vim.schedule_wrap(function()
  vim.cmd "silent! checktime"
end))
