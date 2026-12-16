# workspace-tooling

Portable macOS workspace configuration. Each top-level directory is a tool. The repo is the source of truth — `install.py` pushes config to OS-expected locations, not the other way around.

## Design principles

**Copy-based installs, not symlinks.** Each `install.py` fully replaces its target (rmtree + copytree for directories, overwrite for files). This is simple, predictable, and avoids dangling symlinks. The downside is that edits must be made in the repo and re-installed — never edit installed files directly.

**All configuration lives in the repo.** Runtime scripts should be generic and receive configuration as arguments rather than hardcoding values. For example, workspace order is defined in `aerospace.toml` and passed as CLI args to `workspace-cycle.py`, so the script works on any machine without modification.

**Install-time path expansion.** Some tools (e.g. AeroSpace) launch as GUI apps without a shell environment, so env vars like `$HOME` are not expanded at runtime. `install.py` handles this by substituting absolute paths into config files before writing them. Source files in the repo use `$HOME` as a readable placeholder.

**Python only, stdlib only.** No shell scripts. No global packages. `install.py` scripts run with system Python and use only the standard library. Runtime scripts called by tools (e.g. AeroSpace exec-and-forget scripts) follow the same rule.

**Prerequisite checks.** Each `install.py` checks that the required binary or app is present and prints install instructions if not, rather than failing silently.

**Automate setup, but don't edit files this repo doesn't own.** Installers do as much as they safely can (install plugins, reload the app). Steps that can't be scripted, such as granting macOS permissions, go in `checklist.py`. The one exception is `~/.hammerspoon/init.lua`: `hammerspoon/install.py` keeps a single marked block in it with any required lines the rest of the file lacks, and changes nothing outside that block. Don't extend this to other files without asking.

**The Makefile is only an entry point.** `make all` installs everything and `make <tool>` reinstalls one tool. The Makefile holds the order and nothing else; logic belongs in each `install.py`. `make deps` installs missing Homebrew packages from the `Brewfile` and must never upgrade existing ones.

**Minimize Hammerspoon.** Hammerspoon is unreliable — prefer the `aerospace` CLI and Python for control flow (focus switching, workspace navigation, monitor targeting). Reserve Hammerspoon/Lua for drawing on-screen UI (canvases, overlays) and other tasks only it can do. When Hammerspoon must trigger a focus/workspace change, shell out to `aerospace` (via `hs.task.new`) rather than using Hammerspoon's own window/screen APIs (e.g. `hs.window():focus()`) — mixing the two causes AeroSpace's internal state to fall out of sync with macOS's actual focus, producing flicker/revert bugs. AeroSpace should be the single source of truth for focus and workspace state.

## Directory structure

Each tool follows this layout:

```
<tool>/
  install.py          # idempotent setup script
  _mine/           # everything the tool needs at runtime
    config/           # config files (if the tool needs a separate config location)
    scripts/          # scripts called by the tool at runtime
```

Not all tools need both `config/` and `scripts/` — use whatever structure makes sense. The `_mine/` directory is fully replaced on each install.

## Adding a new tool

1. Create a directory named after the tool.
2. Add `install.py`:
   - Check prerequisites with a clear error message if missing.
   - Copy config files to their OS-expected locations, substituting `$HOME` with `str(Path.home())` if the tool doesn't expand env vars at runtime.
   - Fully replace any managed directories: `shutil.rmtree(dst)` then `shutil.copytree(src, dst)`.
   - Automate follow-up steps where safe, such as installing plugins or reloading the app.
     Add steps that can't be automated to `checklist.py`.
3. Add `_mine/` with the tool's config and/or scripts.
4. Add the tool to the root README's table, to `TOOLS` in the `Makefile`, and its packages to the `Brewfile`.
5. Add a per-tool `README.md`: dependencies on other tools in this repo, install steps
   and prerequisites, and common commands.

## Tools

### aerospace

AeroSpace is a tiling WM that launches as a GUI app at login. Its `exec-and-forget` directive execs scripts directly without a shell, so env vars are not available. `install.py` substitutes `$HOME` with the absolute home path before writing `aerospace.toml`.

Runtime scripts in `aerospace/_mine/scripts/` are called by AeroSpace bindings. They use full binary paths (`/opt/homebrew/bin/hs`, `/opt/homebrew/bin/aerospace`) since Homebrew's PATH is not available in AeroSpace's runtime environment.

### hammerspoon

Hammerspoon manages visual feedback triggered by AeroSpace events: window border flash on focus change, workspace badge on workspace switch, and mouse warp on monitor switch. `install.py` fully manages `~/.hammerspoon/_mine/`, plus one marked block in `init.lua` (see the exception under Design principles); the rest of `init.lua` varies per machine and is left alone.

The monitor mouse-warp (`monitor_switch.lua`'s `MonitorSwitch.onFocus`) is skipped when `hs.mouse.getCurrentScreen()` already equals the target screen — this covers both a mouse-driven monitor switch (clicking a window on the other monitor) and a same-monitor keyboard workspace jump (where the mouse never left that screen to begin with), neither of which should yank the cursor to the corner.

### tmux

Standard tmux config. No path substitution needed. Plugins are managed by TPM; `install.py` clones it if needed, installs missing plugins, and reloads a running tmux server.

### neovim

NvChad-based config. `install.py` fully replaces `~/.config/nvim/`; the first time, an existing config it doesn't manage (no marker in `init.lua`) is moved to `~/.config/nvim.bak-<timestamp>/` instead of deleted. Plugin versions are deliberately not pinned: lazy.nvim's lockfile lives in `~/.local/share/nvim/`, outside the managed directory, and is not tracked.

After copying, `install.py` runs `bootstrap.lua` in headless Neovim to install missing plugins, treesitter parsers, and Mason packages. A language server needs both its name in `lua/configs/lspconfig.lua` and its Mason package in `bootstrap.lua`.

### claude

Claude Code hook script for `Stop` and `Notification` events, deliberately not registered in `_mine/settings/settings.json` (notifications are switched off; don't re-add the hooks unless asked). `install.py` copies `_mine/` to `~/.claude/_mine/` and merges only the keys this repo manages into `~/.claude/settings.json` (backing it up first), since that file also holds other per-machine settings.

`notify.py` resolves which AeroSpace workspace and window the Claude session is on via:
1. `$TMUX_PANE` → tmux session name (`#{session_name}`)
2. `aerospace list-windows --all --json` to find the Ghostty window whose title equals the session name — this relies on `tmux.conf` setting `set-titles on` / `set-titles-string '#S'`, since Ghostty's AppleScript dictionary has no way to map a pty device to a window (no `tty` property exists on its `terminal` element, despite the name suggesting otherwise).

The resolved workspace, window-id, and tmux pane are written to `~/.hammerspoon/notifications/<session_id>.json`. Hammerspoon's pathwatcher picks this up and shows the notification HUD. On selection, `claude_notifications.lua` runs phases assuming the prior phase succeeded regardless of outcome: (1) `aerospace focus --window-id <id>` to pull the correct monitor and workspace into focus (falls back to `aerospace workspace <ws>` if no window-id was resolved), then (2) `tmux switch-client -t <pane>`. Focus is deliberately routed through AeroSpace's own commands rather than `hs.window():focus()` or a redundant `aerospace workspace` call after the window focus — either caused AeroSpace's internal state to desync from macOS's actual focus, producing a flash-then-revert.

`notify.py` also suppresses the notification file write entirely when the resolved workspace matches the currently-focused AeroSpace workspace and tmux reports the pane as both the active window and active pane (`#{window_active}#{pane_active}` == `"11"`) — i.e. the user is already looking at the session.
