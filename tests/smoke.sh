#!/usr/bin/env bash
# Runs the tool the way a shell user does. On Windows CI this is Git Bash.
set -euo pipefail
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/source/nested"
printf 'hello\n' > "$work/source/nested/file.txt"
python dirsnap.py save "$work/source" "$work/snap.json"
grep -q '"nested/file.txt"' "$work/snap.json"
mkdir -p "$work/restored"
python dirsnap.py restore "$work/snap.json" "$work/restored"
cmp "$work/source/nested/file.txt" "$work/restored/nested/file.txt"
echo "smoke ok"
