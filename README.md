# workspace-tooling

Portable macOS workspace configuration: window management, terminal multiplexing, and
editor-integration glue, kept in one repo and pushed out to each tool's expected config
location by a per-tool `install.py`.

The repo is the **source of truth**. Installed config files are generated artifacts —
never edit them directly, edit the source in this repo and re-run the relevant
`install.py`.

## Tools

| Tool | Purpose | Docs |
|------|---------|------|
| [AeroSpace](https://github.com/nikitabobko/AeroSpace) | Tiling window manager — keybindings, workspace-to-monitor layout, window rules | [aerospace/README.md](aerospace/README.md) |
| [Hammerspoon](https://www.hammerspoon.org) | macOS automation — visual feedback (window flash, workspace badge, monitor mouse-warp) and the Claude Code notification HUD | [hammerspoon/README.md](hammerspoon/README.md) |
| [tmux](https://github.com/tmux/tmux) | Terminal multiplexer — vim-style navigation/resizing, TPM plugin management | [tmux/README.md](tmux/README.md) |
| [Neovim](https://neovim.io) | Editor — NvChad-based config, plugins managed by lazy.nvim | [neovim/README.md](neovim/README.md) |
| [Claude Code](https://claude.com/claude-code) | Optional Stop/Notification hooks, off by default (resolves which AeroSpace window/workspace a session is in and hands it to Hammerspoon), a custom statusline, and a secret-safe backup of settings.json preferences | [claude/README.md](claude/README.md) |

Each subdirectory README covers that tool in depth: what it depends on, how to install
it, and the commands you'll reach for day to day. This file stays focused on the repo
as a whole.

## Project structure

Each top-level directory is a self-contained tool:

```
<tool>/
  install.py          # idempotent setup script
  _mine/               # everything the tool needs at runtime
    config/            # config files (if the tool needs a separate config location)
    scripts/           # scripts invoked by the tool at runtime
```

Not every tool needs both `config/` and `scripts/` under `_mine/` — use whatever
structure fits. The `_mine/` name marks the directory as fully owned and replaced by
`install.py`; nothing outside it should be written there by hand.

## Design principles

- **Copy-based installs, not symlinks.** Each `install.py` fully replaces its target
  (`rmtree` + `copytree` for directories, overwrite for files). This is simple,
  predictable, and avoids dangling symlinks. The tradeoff: edits must be made in the
  repo and re-installed — never edit installed files directly.

- **All configuration lives in the repo.** Runtime scripts are generic and take
  configuration as arguments rather than hardcoding values, so they work unmodified on
  any machine. For example, workspace order is defined once in `aerospace.toml` and
  passed as CLI args to `workspace-cycle.py`.

- **Install-time path expansion.** Some tools (e.g. AeroSpace) launch as GUI apps
  without a shell environment, so env vars like `$HOME` never get expanded at runtime.
  `install.py` substitutes absolute paths into config files before writing them. Source
  files in the repo use `$HOME` as a readable placeholder.

- **Python only, stdlib only.** No shell scripts, no global packages. Every
  `install.py` and every runtime script invoked by a tool (e.g. an AeroSpace
  exec-and-forget callback) is plain Python using only the standard library.

- **Prerequisite checks.** Each `install.py` checks that the required binary or app is
  present and prints install instructions if it's missing, rather than failing
  silently partway through.

- **Automate setup, but don't edit files this repo doesn't own.** Installers do as much
  as they safely can (install plugins, reload the app). Steps that can't be scripted, such
  as granting macOS permissions, are printed by `checklist.py`. The one exception is
  `~/.hammerspoon/init.lua`: `hammerspoon/install.py` keeps a single marked block in it
  with any required lines the rest of the file lacks, and changes nothing outside that
  block. Don't extend this to other files without a deliberate decision.

- **Minimize Hammerspoon.** Hammerspoon is the least reliable piece of this stack —
  prefer the `aerospace` CLI and Python for control flow (focus switching, workspace
  navigation, monitor targeting). Reserve Hammerspoon/Lua for drawing on-screen UI
  (canvases, overlays) and anything only it can do. When Hammerspoon must trigger a
  focus/workspace change, shell out to `aerospace` (via `hs.task.new`) rather than
  using Hammerspoon's own window/screen APIs (e.g. `hs.window():focus()`) — mixing the
  two causes AeroSpace's internal state to fall out of sync with macOS's actual focus,
  producing flicker/revert bugs. AeroSpace should be the single source of truth for
  focus and workspace state.

## Setup

On a new Mac, install [Homebrew](https://brew.sh) first, which also provides `git` and
`make`. Then:

```sh
git clone https://github.com/benjamin-efron/workspace-tooling
cd workspace-tooling
make all
```

`make all` installs missing dependencies, enables the git hooks, runs every tool's
`install.py`, and ends with the few steps that can't be automated. It is safe to re-run,
and it stops at the first failure.

| Command | Does |
|---------|------|
| `make` | List the available commands |
| `make all` | Everything below, in order |
| `make deps` | Install missing Homebrew packages from the `Brewfile`; never upgrades existing ones |
| `make githooks` | Enable the secret-scanning hooks (see [Security](#security)) |
| `make <tool>` | Reinstall one tool after editing it, e.g. `make neovim` |
| `make checklist` | Show the manual steps again |

The `Makefile` only decides what runs and in which order (Hammerspoon goes first because
other tools call it). All logic lives in each tool's `install.py`, which can also be run
directly.

See each tool's README for required macOS settings and common commands.

## Security

This repo is public. `.githooks/` holds tracked pre-commit/commit-msg/pre-push hooks
that block secrets and PHI/PII-shaped content before it ever reaches GitHub. They're
enabled per clone by `make githooks` (part of `make all`), and need `gitleaks`, which
`make deps` installs. Hooks fail closed (block, don't skip) if it's missing.

What the hooks check:

- **`pre-commit`**: blocks staging files with secret/PII-shaped names (`.env`, `*.pem`,
  `*.csv`, `*dump*`, ...), scans the staged diff for PHI/PII-shaped content (SSNs,
  Luhn-valid credit card numbers, emails, IPs, phone numbers, PHI keywords like
  `patient`/`MRN`/`DOB` near a number), and runs `gitleaks protect --staged` for
  secrets.
- **`commit-msg`**: same PHI/PII scan against the commit message text.
- **`pre-push`**: re-scans the full commit range about to be pushed (not just staged
  changes) — this is what catches a commit made before hooks were installed, or one
  amended/rebased after a clean `pre-commit` pass.

All three fail closed: if `gitleaks` isn't installed, the hook blocks rather than
silently skipping the scan. False positives can be suppressed by adding the exact
matching substring to `.githooks/allowlist.txt` (tracked, so allowlisting is
reviewable, not silent).

These hooks only run if `core.hooksPath` is set and can be bypassed with
`--no-verify`, so they're not the only layer — GitHub's server-side settings below are
the backstop that runs regardless of local machine state. Configure these once, from
the repo's Settings tab:

- **Code security** → enable **Secret scanning** and **Push protection** (free for
  public repos; blocks a `git push` server-side if it contains a recognized secret
  pattern, before the content becomes public).
- **Branches** → add a protection rule for `main`: require a pull request before
  merging (no required approvals — solo maintainer), require the `gitleaks` status
  check to pass (from `.github/workflows/gitleaks.yml` — open one test PR first so the
  check appears in the picker), block force pushes, block deletions.

Note the real limits of this: push protection only covers GitHub's built-in secret
patterns (custom patterns need a paid license, not available on the free public tier),
and there's no way to make a PR private on a public repo — once something is pushed,
it's public immediately, regardless of PR or branch state. The CI check above is a
detective control (it runs after a push already succeeded, as an alarm and merge
gate); the hooks and push protection are the only preventative layers.

## Adding a new tool

1. Create a directory named after the tool.
2. Add `install.py`:
   - Check prerequisites with a clear error message if missing.
   - Copy config files to their OS-expected locations, substituting `$HOME` with
     `str(Path.home())` if the tool doesn't expand env vars at runtime.
   - Fully replace any managed directories: `shutil.rmtree(dst)` then
     `shutil.copytree(src, dst)`.
   - Automate follow-up steps where safe, such as installing plugins or reloading the app.
     Add steps that can't be automated to `checklist.py`.
3. Add `_mine/` with the tool's config and/or scripts.
4. Add a README.md for the tool (dependencies, install steps, common commands).
5. Add the tool to the table above, to `TOOLS` in the `Makefile`, and its packages to the
   `Brewfile`.
