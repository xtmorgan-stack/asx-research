#!/usr/bin/env python3
"""Email the latest report via Apple Mail. Recipient comes from .env (EMAIL_TO), never from the repo."""
import os, subprocess, sys
from pathlib import Path

HERE = Path(__file__).parent
env = HERE / ".env"
if env.exists():
    for line in env.read_text().splitlines():
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())

to = os.environ.get("EMAIL_TO")
if not to:
    sys.exit("Set EMAIL_TO=you@example.com in .env first")
reports = sorted((HERE / "reports").glob("*.md"))
if not reports:
    sys.exit("No report found - run asx_report.py first")
latest = reports[-1]
body_file = latest.with_suffix(".txt")
html_file = latest.with_suffix(".html")

script = '''
on run argv
  tell application "Mail"
    set m to make new outgoing message with properties {subject:item 1 of argv, content:item 2 of argv & return & return, visible:false}
    tell m
      make new to recipient with properties {address:item 3 of argv}
      make new attachment with properties {file name:(POSIX file (item 4 of argv))} at after the last paragraph
    end tell
    delay 2
    send m
  end tell
end run
'''
subprocess.run(["osascript", "-e", script, f"ASX weekly research - {latest.stem}",
                body_file.read_text(), to, str(html_file)], check=True)
print(f"Sent {latest.name} to {to}")
