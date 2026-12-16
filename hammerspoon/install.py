#!/usr/bin/env python3
"""Install Hammerspoon modules onto the current device."""
import re
import shutil
import subprocess
import sys
from pathlib import Path

TOOL = Path(__file__).resolve().parent
HS_DIR = Path.home() / ".hammerspoon"

INIT_LUA = HS_DIR / "init.lua"
HS_CLI = Path("/opt/homebrew/bin/hs")
APP_CLI = Path("/Applications/Hammerspoon.app/Contents/Frameworks/hs/hs")

BLOCK_START = "-- >>> workspace-tooling (managed by hammerspoon/install.py) >>>"
BLOCK_END = "-- <<< workspace-tooling <<<"

# (pattern showing init.lua already has the line, line to add if it doesn't)
INIT_LINES = [
    (r"""require\W+hs\.ipc\b""", 'require("hs.ipc")  -- enables the hs CLI'),
    (r"""package\.path\s*=.*\.hammerspoon/_mine/\?\.lua""",
     "package.path = package.path .. ';' .. os.getenv('HOME') .. '/.hammerspoon/_mine/?.lua'"),
    (r"^\s*MonitorSwitch\s*=", "MonitorSwitch = require('monitor_switch')"),
    (r"^\s*WorkspaceIndicator\s*=", "WorkspaceIndicator = require('workspace_indicator')"),
    (r"^\s*WindowFlash\s*=", "WindowFlash = require('window_flash')"),
    (r"^\s*ClaudeNotifications\s*=", "ClaudeNotifications = require('claude_notifications')"),
]


def check_prerequisites():
    app = Path("/Applications/Hammerspoon.app")
    cli = subprocess.run(["which", "hs"], capture_output=True).returncode == 0
    if not app.exists() and not cli:
        print("ERROR: Hammerspoon is not installed.")
        print("  Install: brew install --cask hammerspoon")
        sys.exit(1)


check_prerequisites()

HS_DIR.mkdir(parents=True, exist_ok=True)

_mine_dst = HS_DIR / "_mine"
if _mine_dst.exists():
    shutil.rmtree(_mine_dst)
shutil.copytree(TOOL / "_mine" / "scripts", _mine_dst)
print(f"replaced {_mine_dst}/")


def update_init_lua():
    """Keep one marked block in init.lua holding whichever required lines the rest of it lacks.

    init.lua isn't owned by this repo. This is the one deliberate exception to the rule
    against editing such files; nothing outside the markers is changed.
    """
    text = INIT_LUA.read_text() if INIT_LUA.exists() else ""
    block = re.compile(re.escape(BLOCK_START) + r".*?" + re.escape(BLOCK_END) + r"\n?", re.S)
    unmanaged = block.sub("", text)
    code = "\n".join(line for line in unmanaged.splitlines() if not line.lstrip().startswith("--"))

    missing = [line for pattern, line in INIT_LINES if not re.search(pattern, code, re.M)]
    new_block = "\n".join([BLOCK_START, *missing, BLOCK_END]) + "\n" if missing else ""

    if block.search(text):
        new_text = block.sub(lambda _: new_block, text, count=1)
    elif missing:
        separator = "" if not text else "\n" if text.endswith("\n") else "\n\n"
        new_text = text + separator + new_block
    else:
        new_text = text

    if new_text != text:
        INIT_LUA.write_text(new_text)
        print(f"updated  {INIT_LUA} (workspace-tooling block only)")


def reload_hammerspoon():
    if subprocess.run(["pgrep", "-x", "Hammerspoon"], capture_output=True).returncode != 0:
        return
    # Reload from a timer so this command gets its reply before Hammerspoon restarts.
    try:
        ok = subprocess.run(
            [str(HS_CLI), "-c", "hs.timer.doAfter(0.1, hs.reload)"],
            stdin=subprocess.DEVNULL, capture_output=True, timeout=10,
        ).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        ok = False
    print("reloaded Hammerspoon" if ok else "Reload Hammerspoon from its menu bar icon to pick up changes.")


update_init_lua()
if not HS_CLI.exists() and APP_CLI.exists():
    HS_CLI.symlink_to(APP_CLI)  # same as Hammerspoon's "Install CLI Tools"
    print(f"linked   {HS_CLI}")
reload_hammerspoon()
