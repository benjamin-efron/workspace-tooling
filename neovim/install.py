#!/usr/bin/env python3
"""Install Neovim config onto the current device."""
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

TOOL = Path(__file__).resolve().parent
NVIM_DIR = Path.home() / ".config" / "nvim"
MARKER = "managed by neovim/install.py"  # in the header of _mine/init.lua

# Needed to clone plugins, compile treesitter parsers, install language servers, and
# search in Telescope.
REQUIRED = {
    "nvim": "brew install neovim",
    "git": "xcode-select --install",
    "cc": "xcode-select --install",
    "tree-sitter": "brew install tree-sitter-cli",
    "npm": "install Node.js, e.g. with nvm",
    "rg": "brew install ripgrep",
}


def check_prerequisites():
    missing = [cmd for cmd in REQUIRED if shutil.which(cmd) is None]
    if missing:
        for cmd in missing:
            print(f"ERROR: {cmd} is not installed.")
            print(f"  Install: {REQUIRED[cmd]}")
        sys.exit(1)


def is_managed():
    init = NVIM_DIR / "init.lua"
    return init.exists() and MARKER in init.read_text()


check_prerequisites()

if NVIM_DIR.exists():
    if is_managed():
        shutil.rmtree(NVIM_DIR)
    else:
        saved = NVIM_DIR.with_name(f"nvim.bak-{datetime.now():%Y%m%d-%H%M%S}")
        NVIM_DIR.rename(saved)
        print(f"saved    {saved}/ (existing config not managed by this repo)")

shutil.copytree(TOOL / "_mine", NVIM_DIR)
print(f"replaced {NVIM_DIR}/")

print("installing missing plugins, parsers, and language servers (slow the first time)...", flush=True)
result = subprocess.run(
    ["nvim", "--headless", "-c", f"luafile {TOOL / 'bootstrap.lua'}"],
    stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    text=True, errors="replace",
)
if result.returncode != 0:
    print("\n".join(result.stdout.splitlines()[-40:]))
    print("ERROR: the config was installed, but some of the above failed. Re-run to retry.")
    sys.exit(1)
print("plugins, parsers, and language servers ready")
print("Restart any open nvim sessions to pick up changes.")
