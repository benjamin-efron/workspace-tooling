-- Run headlessly by install.py after the config is copied. Installs whatever is missing:
-- treesitter parsers (listed in _mine/lua/plugins/init.lua) and the Mason packages below.
-- Plugins are already installed by the time this runs, by lazy.nvim on startup.

-- Servers enabled in _mine/lua/configs/lspconfig.lua and formatters in configs/conform.lua.
local MASON_PACKAGES = { "typescript-language-server", "html-lsp", "css-lsp", "stylua" }
local TIMEOUT_MS = 5 * 60 * 1000

local function log(msg)
  io.stdout:write("\n" .. msg)
end

local function install_parsers()
  require("lazy").load { plugins = { "nvim-treesitter" } }
  local wanted = require("lazy.core.config").plugins["nvim-treesitter"].opts.ensure_installed
  local ts = require "nvim-treesitter"
  ts.install(wanted):wait(TIMEOUT_MS)

  local installed = ts.get_installed "parsers"
  local missing = vim.tbl_filter(function(lang)
    return not vim.tbl_contains(installed, lang)
  end, wanted)
  assert(#missing == 0, "parsers not installed: " .. table.concat(missing, ", "))
  log("parsers  " .. #wanted .. " ready")
end

local function install_mason_packages()
  require("lazy").load { plugins = { "mason.nvim" } }
  local registry = require "mason-registry"
  local function missing()
    return vim.tbl_filter(function(name)
      return not registry.is_installed(name)
    end, MASON_PACKAGES)
  end

  local todo = missing()
  if #todo > 0 then
    registry.refresh()
    local pending = #todo
    for _, name in ipairs(todo) do
      registry.get_package(name):install({}, function()
        pending = pending - 1
      end)
    end
    vim.wait(TIMEOUT_MS, function()
      return pending == 0
    end, 200)
  end

  local failed = missing()
  assert(#failed == 0, "Mason packages not installed: " .. table.concat(failed, ", "))
  log("mason    " .. #MASON_PACKAGES .. " ready")
end

local failed = false
for _, step in ipairs { install_parsers, install_mason_packages } do
  local ok, err = pcall(step)
  if not ok then
    failed = true
    log("ERROR: " .. tostring(err))
  end
end
vim.cmd(failed and "cquit 1" or "qall!")
