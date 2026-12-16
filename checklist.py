#!/usr/bin/env python3
"""Print the setup steps that can't be automated. Settings that are already right are skipped."""
import shutil
import subprocess

# (defaults domain, key, wanted value, what to change in System Settings > Desktop & Dock)
MACOS_SETTINGS = [
    ("com.apple.spaces", "spans-displays", "1", "Displays have separate Spaces: OFF (then log out)"),
    ("com.apple.dock", "mru-spaces", "0", "Automatically rearrange Spaces based on most recent use: OFF"),
    ("com.apple.dock", "expose-group-apps", "1", "Group windows by application: ON"),
    ("-g", "AppleSpacesSwitchOnActivate", "0",
     "When switching to an application, switch to a Space with open windows: OFF"),
]


def read_default(domain, key):
    return subprocess.run(["defaults", "read", domain, key], capture_output=True, text=True).stdout.strip()


wrong = [label for domain, key, wanted, label in MACOS_SETTINGS if read_default(domain, key) != wanted]

print()
print("Done. On a new machine, also:")
print("  - Open Hammerspoon and AeroSpace, grant each the permission it asks for, and")
print("    reopen them. On macOS 27.3+ it's under Privacy & Security > System & App")
print("    Protection Override.")
print("  - Arrange your displays (see aerospace/README.md).")
if shutil.which("claude") is None:
    print("  - Install Claude Code: https://claude.com/claude-code")
if wrong:
    print("  - In System Settings > Desktop & Dock, set:")
    for label in wrong:
        print(f"      {label}")
