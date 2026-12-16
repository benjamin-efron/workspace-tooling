require "nvchad.mappings"

-- add yours here

local map = vim.keymap.set

map("n", ";", ":", { desc = "CMD enter command mode" })
map("i", "jk", "<ESC>")

-- Session management
map("n", "<leader>qs", function() require("persistence").load() end, { desc = "Restore session for cwd" })
map("n", "<leader>ql", function() require("persistence").load({ last = true }) end, { desc = "Restore last session" })
map("n", "<leader>qd", function() require("persistence").stop() end, { desc = "Don't save session on exit" })

-- Tab navigation (NvChad tabufline)
map("n", "<S-l>", function() require("nvchad.tabufline").next() end, { desc = "Next buffer" })
map("n", "<S-h>", function() require("nvchad.tabufline").prev() end, { desc = "Prev buffer" })
map("n", "<Tab>", function() require("nvchad.tabufline").move_buf(1) end, { desc = "Move buffer right" })
map("n", "<S-Tab>", function() require("nvchad.tabufline").move_buf(-1) end, { desc = "Move buffer left" })

-- Copy diagnostic message at cursor to clipboard
map("n", "<leader>cd", function()
  local diags = vim.diagnostic.get(0, { lnum = vim.fn.line(".") - 1 })
  if #diags == 0 then
    vim.notify("No diagnostics on this line")
    return
  end
  local text = table.concat(vim.tbl_map(function(d) return d.message end, diags), "\n")
  vim.fn.setreg("+", text)
  vim.notify("Copied: " .. text)
end, { desc = "Copy diagnostic to clipboard" })

-- map({ "n", "i", "v" }, "<C-s>", "<cmd> w <cr>")
