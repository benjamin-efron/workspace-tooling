#!/usr/bin/env python3
"""Install tmux config onto the current device."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

TOOL = Path(__file__).resolve().parent
TPM_DIR = Path.home() / ".tmux" / "plugins" / "tpm"


def check_prerequisites():
    if subprocess.run(["which", "tmux"], capture_output=True).returncode != 0:
        print("ERROR: tmux is not installed.")
        print("  Install: brew install tmux")
        sys.exit(1)


check_prerequisites()

dst = Path.home() / ".tmux.conf"
shutil.copy(TOOL / "_mine" / "tmux.conf", dst)
print(f"wrote    {dst}")

if not TPM_DIR.exists():
    subprocess.run(["git", "clone", "--quiet", "https://github.com/tmux-plugins/tpm", str(TPM_DIR)], check=True)
    print(f"cloned   {TPM_DIR}")



def reload_tmux():
    """Load the new config into the running tmux server. Returns False if there isn't one."""
    if subprocess.run(["tmux", "list-sessions"], capture_output=True).returncode != 0:
        return False
    subprocess.run(["tmux", "source-file", str(dst)], check=True)
    return True


# Before installing plugins, because TPM reads its plugin path from a running server.
reload_tmux()

# Installs only missing plugins; existing ones are not updated.
result = subprocess.run(
    [str(TPM_DIR / "bin" / "install_plugins")],
    capture_output=True, text=True,
    env={**os.environ, "TMUX_PLUGIN_MANAGER_PATH": f"{TPM_DIR.parent}/"},
)
if result.returncode != 0:
    print(result.stdout + result.stderr)
    print("ERROR: tmux plugins failed to install. Re-run to retry.")
    sys.exit(1)
print("plugins  ready")

# Again, to load any plugin that was just installed.
if reload_tmux():
    print("reloaded tmux")
