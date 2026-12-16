# neovim

[NvChad](https://nvchad.com) v2.5 config, with plugins managed by
[lazy.nvim](https://github.com/folke/lazy.nvim).

## Depends on

Nothing in this repo. With [tmux](../tmux/README.md), `focus-events on` lets Neovim
reload files changed elsewhere as soon as its pane regains focus.

## Install

```sh
make neovim
```

This fully replaces `~/.config/nvim/`. If a config that this repo doesn't manage is
already there, it is moved to `~/.config/nvim.bak-<timestamp>/` first.

### Prerequisites

`make deps` installs Neovim, `tree-sitter-cli`, `ripgrep`, and Node.js (for `npm`, unless
something like nvm already provides it). Git and a C compiler come with the Xcode command
line tools, which Homebrew sets up.

Icons need a [Nerd Font](https://www.nerdfonts.com) in the terminal (Ghostty has the
symbols built in).

### What else it installs

After copying the config, `install.py` runs `bootstrap.lua` in headless Neovim to install
anything missing:

- **Plugins**, via lazy.nvim.
- **Treesitter parsers** listed under `ensure_installed` in `_mine/lua/plugins/init.lua`.
- **Language servers and formatters** listed in `MASON_PACKAGES` in `bootstrap.lua`. When
  enabling a new server in `_mine/lua/configs/lspconfig.lua`, add its Mason package there.

Anything already installed is left alone, so re-running is quick. Use `:Lazy update`,
`:TSUpdate`, and `:Mason` to update.

## Plugin versions

Versions are not pinned: a new machine gets the latest plugins, and `:Lazy update`
updates an existing one. lazy.nvim still writes a local lockfile to
`~/.local/share/nvim/lazy-lock.json`, which is untracked and unaffected by installs.

## Layout (`_mine/`)

| Path | Holds |
|------|-------|
| `init.lua` | lazy.nvim bootstrap and load order |
| `lua/chadrc.lua` | NvChad theme and UI options |
| `lua/options.lua`, `lua/mappings.lua`, `lua/autocmds.lua` | Overrides on top of NvChad's defaults |
| `lua/plugins/init.lua` | Plugin list and per-plugin options |
| `lua/configs/` | Config for lazy.nvim, LSP servers, and formatters |

## Common commands

```
:Lazy update    " update plugins
:Mason          " manage language servers and formatters
:checkhealth    " diagnose problems
```
