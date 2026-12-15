#!/usr/bin/python3
"""Triggered by AeroSpace on-focus-changed. Flashes a border around the focused window.

The window id is resolved here and passed in so Hammerspoon never has to query the
focused app itself, which would block it whenever that app is unresponsive.
"""
import subprocess

window_id = subprocess.run(
    ['/opt/homebrew/bin/aerospace', 'list-windows', '--focused', '--format', '%{window-id}'],
    stdin=subprocess.DEVNULL, capture_output=True, text=True
).stdout.strip()

if window_id.isdigit():
    subprocess.run(['/opt/homebrew/bin/hs', '-c', f'WindowFlash.show({window_id})'],
                   stdin=subprocess.DEVNULL)
