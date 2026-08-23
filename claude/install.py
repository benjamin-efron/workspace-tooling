#!/usr/bin/env python3
"""Install Claude Code hooks, statusline, and preference settings onto the current device."""
import json
import shutil
from pathlib import Path

TOOL = Path(__file__).resolve().parent
CLAUDE_DIR = Path.home() / '.claude'
CLAUDE_DIR.mkdir(parents=True, exist_ok=True)

# --- _mine/ (hooks + statusline scripts): fully replaced, as with every other tool ---

_mine_dst = CLAUDE_DIR / '_mine'
if _mine_dst.exists():
    shutil.rmtree(_mine_dst)
shutil.copytree(TOOL / '_mine' / 'hooks', _mine_dst / 'hooks')
shutil.copytree(TOOL / '_mine' / 'scripts', _mine_dst / 'scripts')
print(f'replaced {_mine_dst}/hooks and {_mine_dst}/scripts')

# Clean up old install locations
old_hook = CLAUDE_DIR / 'hooks' / 'notify.py'
if old_hook.exists():
    old_hook.unlink()
    print(f'removed  {old_hook} (stale)')
old_statusline = CLAUDE_DIR / 'ctx_monitor.js'
if old_statusline.exists():
    old_statusline.unlink()
    print(f'removed  {old_statusline} (stale, replaced by _mine/scripts/statusline.py)')

# --- settings.json: merge only the keys this repo manages, leaving everything else ---
# --- (tokens, apiKeyHelper, env, enabledPlugins, extraKnownMarketplaces, etc.) untouched.
# --- settings.json is never fully replaced -- it's a shared file that may hold
# --- per-machine secrets (e.g. a work resource-tracking token), so this repo only
# --- owns a specific allowlist of keys.

MANAGED_SCALAR_KEYS = [
    'model', 'editorMode', 'tui', 'statusLine',
    'workflowKeywordTriggerEnabled', 'promptSuggestionEnabled',
    'awaySummaryEnabled', 'skipWorkflowUsageWarning', 'useAutoModeDuringPlan',
]

managed_raw = (TOOL / '_mine' / 'settings' / 'settings.json').read_text()
managed_raw = managed_raw.replace('$HOME', str(Path.home()))
managed = json.loads(managed_raw)

settings_path = CLAUDE_DIR / 'settings.json'
existing = {}
if settings_path.exists():
    backup_path = settings_path.with_suffix('.json.bak')
    shutil.copyfile(settings_path, backup_path)
    print(f'backed up {settings_path} -> {backup_path}')
    existing = json.loads(settings_path.read_text())

for key in MANAGED_SCALAR_KEYS:
    if key in managed:
        existing[key] = managed[key]

existing.setdefault('permissions', {})
existing['permissions'].update(managed.get('permissions', {}))

existing.setdefault('hooks', {})
for event, entry in managed.get('hooks', {}).items():
    existing['hooks'][event] = entry

settings_path.write_text(json.dumps(existing, indent=2) + '\n')
print(f'merged managed preferences into {settings_path}')

print()
print('Plugins and MCP servers are NOT managed here -- use `claude plugin` / `claude mcp`,')
print('which own their own config state.')
print()
print("Ensure ~/.hammerspoon/init.lua contains:")
print()
print("  ClaudeNotifications = require('claude_notifications')")
