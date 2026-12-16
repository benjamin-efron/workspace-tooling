# claude

Three things: a Claude Code hook script for `Notification` and `Stop` events (currently
[switched off](#notifications-are-off-by-default)) that hands off to Hammerspoon's notification HUD, a custom statusline, and a mechanism for
backing up Claude Code preferences to this repo without ever committing secrets.

## Depends on

- **[hammerspoon](../hammerspoon/README.md)** — `notify.py` writes a JSON file to
  `~/.hammerspoon/notifications/<session_id>.json`; Hammerspoon's `claude_notifications`
  module (a `pathwatcher`) picks it up and renders the HUD. Without Hammerspoon
  installed and `ClaudeNotifications = require('claude_notifications')` in `init.lua`,
  notification files are written but never displayed or cleaned up.
- **[aerospace](../aerospace/README.md)** — `notify.py` calls the `aerospace` CLI
  (`list-windows --all --json`, `list-workspaces --focused`) to resolve the session's
  window/workspace and to suppress notifications when the user is already looking at
  the session.
- **[tmux](../tmux/README.md)** — `notify.py` reads `TMUX_PANE` and calls `tmux
  display-message` to get the session name and pane-active state. Window/workspace
  resolution additionally depends on tmux's `set-titles-string '#S'` (see
  [tmux/README.md](../tmux/README.md)) to make the terminal window title match the
  tmux session name — without it, resolution silently fails and every notification
  falls back to "current focused workspace."

Install order: hammerspoon → aerospace → tmux → claude, so every dependency this hook
relies on is already in place before it's wired up. See the
[root README](../README.md#setup-on-a-new-machine) for the full sequence.

## Install

```sh
make claude
```
`_mine/hooks/` and `_mine/scripts/` are fully replaced on every run;
`~/.claude/settings.json` is merged
(see below), never fully replaced or printed-as-instructions.

## Settings backup (`_mine/settings/settings.json`)

`~/.claude/settings.json` can hold machine-specific secrets (e.g. a work resource-
tracking token in `env` or `apiKeyHelper`), and this repo is **public**, so it's never
copied wholesale. Instead `_mine/settings/settings.json` holds a specific allowlist of
non-sensitive preference keys (`model`, `editorMode`, `tui`, `statusLine`,
`permissions.defaultMode`, the `hooks` entries this tool owns, and a handful of UI
toggles), and `install.py`:

1. Backs up the live `~/.claude/settings.json` to `settings.json.bak`.
2. Substitutes `$HOME` in the template (statusline/hook command paths need this the
   same way AeroSpace does — see the root README's "Install-time path expansion"
   principle).
3. Merges — scalar managed keys overwrite the existing value, `permissions` and `hooks`
   merge per-sub-key — so anything not on the allowlist (tokens, `apiKeyHelper`, `env`,
   `enabledPlugins`, `extraKnownMarketplaces`, any hand-added permission rules or hook
   events) is left completely untouched and never has to appear in this repo.

There is no imperative `claude config set`-style CLI for these keys (only `claude mcp`
and `claude plugin` persist config, and to their own files) — `/config` inside a session
is the only way to change most of them, which is why this repo captures the *result*
(the JSON) rather than a replay script. Per-machine permission allowlists live in
`~/.claude/settings.local.json`, which this tool never touches. Plugins and MCP servers
aren't managed here either — use `claude plugin` / `claude mcp`, which own their own
config state and shouldn't be hand-edited.

## Statusline (`_mine/scripts/statusline.py`)

Reads the JSON Claude Code pipes to `statusLine.command` on stdin and prints a
color-coded status line, widgets separated by a padded `·` (muted grey, recedes rather
than competing with content) for breathing room on a wide terminal.

Colors live in a `THEMES` registry at the top of the script, keyed by semantic role
(`model`, `low`/`moderate`/`high`, `vim_normal`/`vim_insert`/`vim_visual`/
`vim_visual_line`, `git`, `diff_add`/`diff_del`, `session_name`, `pr_approved`/
`pr_changes_requested`/`pr_default`, `busy`, `effort`, `fast`, `separator`, `bracket`)
rather than by the source theme's own accent names — every other line in the script
reads `C['role']` (the resolved, currently-active palette) rather than a hex value, so
trying a different theme is just changing `ACTIVE_THEME` at the top and adding a new
entry to `THEMES` if it isn't there yet. Which roles render bold (`BOLD_ROLES`) is a
formatting decision independent of the palette, so it isn't repeated per theme.

Currently active: [Tokyo Night Storm](https://github.com/folke/tokyonight.nvim)
(`lua/tokyonight/colors/storm.lua`) — leans blue/green/teal/cyan. Also registered:
[Catppuccin Mocha](https://catppuccin.com/palette/) (used before switching on request,
more violet/peach-leaning), [Nord](https://www.nordtheme.com/docs/colors-and-palettes)
(minimal, restrained, arctic blue), [Everforest Dark Hard](https://github.com/sainnhe/everforest)
(green-forward), and [Iceberg Dark](https://github.com/cocopon/iceberg.vim) (cool, muted
blue-black — hex values sourced from Ghostty's bundled theme resource since the upstream
repo doesn't publish a plain-text palette). Nord and Iceberg have fewer distinct source
hues than the other themes, so they lean on more role reuse than usual — noted inline in
each theme's dict. Whichever theme is active, the same design rules apply:
every accent comes from one coordinated source rather than being picked ad hoc, and a
color is only reused across roles where the semantics genuinely line up (red = "needs
attention" for high context usage, removed lines, *and* a PR with requested changes;
green = "good" for low usage, added lines, *and* an approved PR) — never two unrelated
concepts sharing a color by coincidence. Brackets/parens framing a widget, and the `·`
separators between widgets, use their own muted blue-grey/grey (the `bracket`/
`separator` roles) rather than pure grey/`DIM`, which loses contrast on some
backgrounds, so punctuation never competes with the content it's framing.

- **Line 1** (always shown): model name, context-window bar + raw token count (bar
  fill is relative to the model's actual context size; color is by absolute tokens used
  — green under 150k, amber 150k–300k, red 300k+, since Claude 5-series models default
  to much larger windows than the old 200k-based thresholds assumed), vim mode
  (`NORMAL`/`INSERT`/`VISUAL`/`VISUAL LINE`, each a distinct high-contrast color — vim
  mode isn't in the `permissions`/mode sense, it's literally `data.vim.mode`), git
  branch or worktree label, and a `+insertions -deletions` diff-stat (standard
  green/red, summed across `git diff --shortstat` and `git diff --cached --shortstat`
  so it covers both staged and unstaged changes without erroring on a repo with no
  commits yet — plain file-count wasn't communicating much on its own).
- A muted dashed rule separates line 1 from line 2 when line 2 has anything to show — a
  blank line was tried first but got silently collapsed by Claude Code's TUI renderer.
- **Line 2** (only printed if there's something non-default to say — otherwise omitted
  entirely): session name (only populated if you've named the session via `--name` or
  `/rename` — naming a session is what makes it show up here), PR badge colored by
  review state, a count of *other* Claude Code sessions currently `busy` (via `claude
  agents --json`, filtered to exclude this session by `session_id`; idle sessions are
  deliberately not tracked — too many idle sessions pile up to be a useful signal, so
  this only answers "am I multitasking against something running right now"), an effort
  badge (only shown when effort isn't the default `high`), and a `FAST` badge when fast
  mode is on.

Permission mode is **not** shown — it isn't in the statusline JSON payload and there's
no other way for an external script to read it (checked: no env var, no session-state
file). What you see near the input box for that is Claude Code's own built-in
indicator, unrelated to this script.

Session cost, "last tool used", and a rate-limit badge were considered and left out:
cost is a notional estimate from list pricing (meaningless on a subscription plan and
not currently useful for personal-plan work either); "last tool used" can only ever show
the *last completed* tool, not one in progress, since the statusline command only reruns
at message boundaries (debounced ~300ms) — logged as a possible future addition, not
built; rate limits aren't something day-to-day usage runs into.

The script is deliberately defensive — malformed stdin, a `git`/`claude` subprocess
timeout, or any other failure falls back to printing `[claude]` rather than crashing and
blanking the status line.

## Notifications are off by default

`notify.py` is installed, but `_mine/settings/settings.json` doesn't register it, so the
notification HUD stays empty. To turn notifications on, add this under `hooks` in that
file, do the same for `"Stop"`, and run `make claude`:

```json
"Notification": [
  {
    "matcher": "",
    "hooks": [
      { "type": "command", "command": "python3 $HOME/.claude/_mine/hooks/notify.py" }
    ]
  }
]
```

`make claude` only adds hooks. To turn them off again, also remove them from
`~/.claude/settings.json`.

## How it works (`_mine/hooks/notify.py`)

1. Reads the hook payload from stdin for `session_id`; reads `TMUX_PANE` from the
   environment.
2. Resolves a human-readable `label` via `tmux display-message -p '#S:#I (#W)'`,
   falling back to the current directory name.
3. **Resolves the session's real window/workspace** (`_resolve_window()`): gets the
   tmux session name for `TMUX_PANE`, then matches it against
   `aerospace list-windows --all --json` for a Ghostty window whose title equals that
   session name. This relies on tmux's `set-titles-string '#S'` — Ghostty's AppleScript
   dictionary has no `tty` property, so there's no way to map a pty device straight to
   a window; matching on title is the workaround.
4. **Suppresses the notification** if the resolved workspace matches the currently
   focused AeroSpace workspace *and* tmux reports the pane as both the active window
   and active pane (`#{window_active}#{pane_active}` == `"11"`) — i.e. the user is
   already looking at the session. A failed resolution is never treated as a match.
5. Writes `~/.hammerspoon/notifications/<session_id short>.json` with the label,
   resolved workspace, tmux pane, and window-id.
6. Appends a debug line to `~/.claude/notify-debug.log` for every invocation
   (resolved/focused workspace, pane status, whether it suppressed) — useful for
   diagnosing resolution failures without adding print statements.

On the Hammerspoon side, selecting a notification in the HUD runs three phases, each
assuming the previous one succeeded regardless of whether it took any action:

1. `aerospace focus --window-id <id>` — focuses the exact window (pulls in the correct
   monitor and workspace as a side effect). Falls back to `aerospace workspace <ws>` if
   no window-id was resolved.
2. (fallback only) `aerospace workspace <ws>`.
3. `tmux switch-client -t <pane>`.

Phase 1 deliberately uses AeroSpace's own `focus` command rather than
`hs.window():focus()` or a redundant `aerospace workspace` call afterward — either
caused AeroSpace's internal state to desync from macOS's actual focus, producing a
flash-then-revert.

## Common commands

```sh
tail -f ~/.claude/notify-debug.log   # watch notification resolution in real time
hs -c "print(hs.console.getConsole())"  # Hammerspoon-side debug output (see hammerspoon/README.md)

# feed the statusline a synthetic payload to check formatting/colors without waiting for a real render
echo '{"session_id":"x","model":{"display_name":"Sonnet 5"},"cwd":"'"$PWD"'","context_window":{"used_percentage":20,"total_input_tokens":180000,"total_output_tokens":20000,"context_window_size":1000000}}' \
  | python3 ~/.claude/_mine/scripts/statusline.py

diff ~/.claude/settings.json.bak ~/.claude/settings.json   # see exactly what the last install.py merge changed
```
