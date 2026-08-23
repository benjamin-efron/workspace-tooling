#!/usr/bin/env python3
"""Claude Code statusline: reads the session JSON payload from stdin and prints
a color-coded status line, plus an optional second line for state that isn't
worth showing when it's at its default (active PR, other busy sessions, a
raised effort level, fast mode, a named session).

Colors come from THEMES below, keyed by semantic role (not by the theme's own
accent names), so trying a different theme is just picking a different
ACTIVE_THEME -- no other line in this file needs to change. Within a theme, a
color is only reused across roles where the semantics genuinely line up (red
means "needs attention" for high context usage, removed lines, and a PR with
requested changes; green means "good" for low usage, added lines, and an
approved PR) -- never two unrelated things sharing a color by coincidence.
"""
import json
import re
import subprocess
import sys

ACTIVE_THEME = 'nord'

THEMES = {
    # https://github.com/folke/tokyonight.nvim -- lua/tokyonight/colors/storm.lua
    'tokyo_night_storm': {
        'model': '7aa2f7',
        'low': '9ece6a',
        'moderate': 'e0af68',
        'high': 'f7768e',
        'vim_normal': '0db9d7',
        'vim_insert': 'ff9e64',
        'vim_visual': 'bb9af7',
        'vim_visual_line': '9d7cd8',
        'git': '1abc9c',
        'diff_add': '9ece6a',
        'diff_del': 'f7768e',
        'session_name': '89ddff',
        'pr_approved': '9ece6a',
        'pr_changes_requested': 'f7768e',
        'pr_default': '2ac3de',
        'busy': '7dcfff',
        'effort': '73daca',
        'fast': 'e0af68',
        'separator': '565f89',
        'bracket': '737aa2',
    },
    # https://catppuccin.com/palette/ -- Mocha flavor
    'catppuccin_mocha': {
        'model': 'cba6f7',
        'low': 'a6e3a1',
        'moderate': 'f9e2af',
        'high': 'f38ba8',
        'vim_normal': '89b4fa',
        'vim_insert': 'fab387',
        'vim_visual': 'f5c2e7',
        'vim_visual_line': 'f2cdcd',
        'git': '94e2d5',
        'diff_add': 'a6e3a1',
        'diff_del': 'f38ba8',
        'session_name': 'b4befe',
        'pr_approved': 'a6e3a1',
        'pr_changes_requested': 'f38ba8',
        'pr_default': '89dceb',
        'busy': '74c7ec',
        'effort': 'f5e0dc',
        'fast': 'f9e2af',
        'separator': '6c7086',
        'bracket': '7f849c',
    },
    # https://www.nordtheme.com/docs/colors-and-palettes -- nord0-15
    'nord': {
        'model': '81a1c1',              # nord9  (frost blue)
        'low': 'a3be8c',                # nord14 (aurora green)
        'moderate': 'ebcb8b',           # nord13 (aurora yellow)
        'high': 'bf616a',               # nord11 (aurora red)
        'vim_normal': '5e81ac',         # nord10 (frost dark blue)
        'vim_insert': 'd08770',         # nord12 (aurora orange)
        'vim_visual': 'b48ead',         # nord15 (aurora purple)
        'vim_visual_line': '8fbcbb',    # nord7  (frost teal)
        'git': '88c0d0',                # nord8  (frost cyan)
        'diff_add': 'a3be8c',           # nord14
        'diff_del': 'bf616a',           # nord11
        'session_name': '5e81ac',       # nord10
        'pr_approved': 'a3be8c',        # nord14
        'pr_changes_requested': 'bf616a',  # nord11
        'pr_default': '88c0d0',         # nord8
        'busy': '8fbcbb',               # nord7
        'effort': 'b48ead',             # nord15
        'fast': 'ebcb8b',               # nord13
        'separator': '434c5e',          # nord2
        'bracket': '4c566a',            # nord3
    },
    # https://github.com/sainnhe/everforest -- palette.md, "hard dark" variant. Combines
    # the official soft foreground accents with the vivid ANSI-bright variants Ghostty
    # bundles for this theme, for enough distinct hues to avoid heavy role reuse.
    'everforest_dark_hard': {
        'model': '3a94c5',              # blue (ansi bright)
        'low': 'a7c080',                # green (soft)
        'moderate': 'dbbc7f',           # yellow (soft)
        'high': 'f85552',               # red (ansi bright)
        'vim_normal': '35a77c',         # teal (ansi bright)
        'vim_insert': 'e69875',         # orange (soft, only shade defined)
        'vim_visual': 'df69ba',         # purple (ansi bright)
        'vim_visual_line': 'd699b6',    # purple (soft)
        'git': '83c092',                # aqua/teal (soft)
        'diff_add': 'a7c080',           # green (soft)
        'diff_del': 'f85552',           # red (ansi bright)
        'session_name': '7fbbb3',       # blue (soft)
        'pr_approved': 'a7c080',        # green (soft)
        'pr_changes_requested': 'f85552',  # red (ansi bright)
        'pr_default': 'dfa000',         # yellow (ansi bright, more amber)
        'busy': '8da101',               # green (ansi bright, olive)
        'effort': 'd699b6',             # purple (soft)
        'fast': 'dbbc7f',               # yellow (soft)
        'separator': '7a8478',          # grey0
        'bracket': '859289',            # grey1
    },
    # https://github.com/cocopon/iceberg.vim, via Ghostty's bundled "Iceberg Dark"
    # theme resource (normal + bright ANSI pairs). Only one dedicated muted grey exists
    # in this theme (ansi bright-black) so separator and bracket share it.
    'iceberg_dark': {
        'model': '91acd1',              # blue (bright)
        'low': 'b4be82',                # green
        'moderate': 'e2a478',           # yellow/orange
        'high': 'e98989',               # red (bright)
        'vim_normal': '84a0c6',         # blue
        'vim_insert': 'e9b189',         # yellow/orange (bright)
        'vim_visual': 'ada0d3',         # purple (bright)
        'vim_visual_line': 'a093c7',    # purple
        'git': '89b8c2',                # cyan
        'diff_add': 'b4be82',           # green
        'diff_del': 'e98989',           # red (bright)
        'session_name': '95c4ce',       # cyan (bright)
        'pr_approved': 'b4be82',        # green
        'pr_changes_requested': 'e98989',  # red (bright)
        'pr_default': 'e2a478',         # yellow/orange
        'busy': 'c0ca8e',               # green (bright)
        'effort': 'a093c7',             # purple
        'fast': 'e2a478',               # yellow/orange
        'separator': '6b7089',          # bright-black
        'bracket': '6b7089',            # bright-black (theme has no second muted grey)
    },
}

# Roles that are always bold, independent of theme -- a formatting choice, not a
# palette one, so it doesn't need to be repeated in every THEMES entry.
BOLD_ROLES = {'model', 'vim_insert', 'session_name', 'busy', 'fast'}

CONTEXT_MODERATE_THRESHOLD = 150_000
CONTEXT_HIGH_THRESHOLD = 300_000


def fg(hex_color):
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (0, 2, 4))
    return f'\x1b[38;2;{r};{g};{b}m'


BOLD = '\x1b[1m'
RESET = '\x1b[0m'


def resolve_theme(name):
    return {
        role: (BOLD if role in BOLD_ROLES else '') + fg(hex_color)
        for role, hex_color in THEMES[name].items()
    }


C = resolve_theme(ACTIVE_THEME)

VIM_COLORS = {
    'NORMAL': C['vim_normal'],
    'INSERT': C['vim_insert'],
    'VISUAL': C['vim_visual'],
    'VISUAL LINE': C['vim_visual_line'],
}
PR_COLORS = {
    'approved': C['pr_approved'],
    'changes_requested': C['pr_changes_requested'],
}

# Generous spacing for a wide terminal, with a muted separator so it recedes
# rather than competing with the colored content around it.
SEP = f"  {C['separator']}·{RESET}  "
DIVIDER = f"{C['separator']}{'╌' * 40}{RESET}"


def bracket(color, open_char, text, close_char):
    return f"{C['bracket']}{open_char}{RESET}{color}{text}{RESET}{C['bracket']}{close_char}{RESET}"


def format_tokens(n):
    if n >= 1_000_000:
        v = n / 1_000_000
        return f'{v:.0f}M' if v == int(v) else f'{v:.1f}M'
    if n >= 1_000:
        v = n / 1_000
        return f'{v:.0f}k' if v == int(v) else f'{v:.1f}k'
    return str(n)


def context_color(used_tokens):
    if used_tokens >= CONTEXT_HIGH_THRESHOLD:
        return C['high']
    if used_tokens >= CONTEXT_MODERATE_THRESHOLD:
        return C['moderate']
    return C['low']


def run(cmd, cwd=None, timeout=1.0):
    try:
        result = subprocess.run(
            cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            timeout=timeout, check=False,
        )
        return result.stdout.decode().strip()
    except Exception:
        return ''


def git_diff_stat(cwd):
    """(insertions, deletions) across unstaged + staged changes. Uses two calls with
    no ref ('git diff' and 'git diff --cached') rather than 'git diff HEAD', since the
    latter errors out on a fresh repo with no commits yet."""
    if not cwd:
        return 0, 0
    insertions = deletions = 0
    for args in (['git', 'diff', '--shortstat'], ['git', 'diff', '--cached', '--shortstat']):
        out = run(args, cwd=cwd)
        m = re.search(r'(\d+) insertion', out)
        if m:
            insertions += int(m.group(1))
        m = re.search(r'(\d+) deletion', out)
        if m:
            deletions += int(m.group(1))
    return insertions, deletions


def git_segment(data):
    wt = data.get('worktree') or {}
    cwd = wt.get('path') or (data.get('workspace') or {}).get('current_dir') or data.get('cwd')

    if wt.get('name') or wt.get('branch'):
        label = f"{wt['name']}:{wt['branch']}" if wt.get('branch') else wt['name']
    else:
        if not cwd:
            return ''
        branch = run(['git', 'branch', '--show-current'], cwd=cwd)
        if not branch:
            branch = run(['git', 'rev-parse', '--short', 'HEAD'], cwd=cwd)
        if not branch:
            return ''
        git_worktree = (data.get('workspace') or {}).get('git_worktree')
        label = f'{git_worktree}:{branch}' if git_worktree else branch

    seg = bracket(C['git'], '(', label, ')')
    insertions, deletions = git_diff_stat(cwd)
    if insertions:
        seg += f" {C['diff_add']}+{insertions}{RESET}"
    if deletions:
        seg += f" {C['diff_del']}-{deletions}{RESET}"
    return seg


def busy_other_sessions(data):
    self_id = data.get('session_id')
    out = run(['claude', 'agents', '--json'], timeout=1.5)
    if not out:
        return 0
    try:
        sessions = json.loads(out)
    except Exception:
        return 0
    return sum(
        1 for s in sessions
        if s.get('status') == 'busy' and s.get('sessionId') != self_id
    )


def pr_segment(data):
    pr = data.get('pr')
    if not pr or not pr.get('number'):
        return ''
    color = PR_COLORS.get(pr.get('review_state'), C['pr_default'])
    return f'{color}PR#{pr["number"]}{RESET}'


def main():
    data = json.loads(sys.stdin.read())

    model_name = (data.get('model') or {}).get('display_name', '?')
    cw = data.get('context_window') or {}
    pct = int(cw.get('used_percentage') or 0)
    used = (cw.get('total_input_tokens') or 0) + (cw.get('total_output_tokens') or 0)
    max_tokens = cw.get('context_window_size') or 0

    filled = pct * 10 // 100
    bar = '▓' * filled + '░' * (10 - filled)
    color = context_color(used)

    vim_mode = (data.get('vim') or {}).get('mode')
    vim_seg = f'{VIM_COLORS[vim_mode]}{vim_mode}{RESET}' if vim_mode in VIM_COLORS else ''

    line1_parts = [
        bracket(C['model'], '[', model_name, ']'),
        f'{color}{bar} {pct}% ({format_tokens(used)}/{format_tokens(max_tokens)}){RESET}',
    ]
    if vim_seg:
        line1_parts.append(vim_seg)
    git_seg = git_segment(data)
    if git_seg:
        line1_parts.append(git_seg)

    parts2 = []

    session_name = data.get('session_name')
    if session_name:
        parts2.append(f"{C['session_name']}{session_name}{RESET}")

    pr_seg = pr_segment(data)
    if pr_seg:
        parts2.append(pr_seg)

    busy = busy_other_sessions(data)
    if busy:
        parts2.append(f"{C['busy']}{busy} busy{RESET}")

    effort = (data.get('effort') or {}).get('level')
    if effort and effort.lower() != 'high':
        parts2.append(f"{C['effort']}eff:{effort}{RESET}")

    if data.get('fast_mode'):
        parts2.append(f"{C['fast']}FAST{RESET}")

    print(SEP.join(line1_parts))
    if parts2:
        print(DIVIDER)
        print(SEP.join(parts2))


if __name__ == '__main__':
    try:
        main()
    except Exception:
        # A crashed statusline should never blank out the display.
        print('[claude]')
