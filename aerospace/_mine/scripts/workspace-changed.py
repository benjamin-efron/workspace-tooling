#!/usr/bin/python3
"""Triggered by AeroSpace on-focused-workspace-changed."""
import os
import subprocess

workspace = os.environ.get('AEROSPACE_FOCUSED_WORKSPACE', '')
result = subprocess.run(
    ['/opt/homebrew/bin/aerospace', 'list-monitors', '--focused'],
    capture_output=True, text=True
)
monitor = result.stdout.strip().split(' | ', 1)[-1]

# Both updates go in one hs call to keep the work queued on Hammerspoon's main thread small.
calls = []
if workspace:
    calls.append(f"WorkspaceIndicator.show('{workspace}', '{monitor}')")
if monitor:
    calls.append(f"MonitorSwitch.onFocus('{monitor}')")
if calls:
    subprocess.run(['/opt/homebrew/bin/hs', '-c', '; '.join(calls)], stdin=subprocess.DEVNULL)
