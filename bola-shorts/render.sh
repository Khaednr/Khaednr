#!/usr/bin/env bash
# Pakai: ./render.sh episodes/<id>.v2.json   -> out/<id>/<id>.mp4
set -euo pipefail
cd "$(dirname "$0")"
EP="$1"; ID=$(python3 -c "import json,sys;print(json.load(open('$EP'))['id'])")
python3 build_props.py "$EP"
CH="${BROWSER_EXE:-/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell}"
cd remotion
[ -d node_modules ] || npm install --no-audit --no-fund
npx remotion render src/Root.tsx Main "../out/$ID/$ID.mp4" --props=props.json --browser-executable="$CH" --concurrency=4 --crf=20
echo "SELESAI -> out/$ID/$ID.mp4"
