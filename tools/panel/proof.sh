#!/bin/sh
# Render the proof section: sh tools/panel/proof.sh <output folder> [pixels per mm] [samples]
# 12.93 pixels per mm is the size of the large image set (6240 pixels for the whole front).
set -e
D=$(cd "$(dirname "$0")" && pwd); O=$1; K=${2:-12.93}; N=${3:-256}
uv run -q --with fonttools python "$D/artwork.py" "$O"
for f in print caps lit; do rsvg-convert -w "$(python3 -c "print(round(197 * $K * 2))")" "$O/$f.svg" -o "$O/$f.png"; done
blender -b --factory-startup -P "$D/render.py" -- "$O" "$K" "$N" > "$O/blender.log" 2>&1 || { tail -20 "$O/blender.log"; exit 1; }
uv run -q --with numpy --with pillow python "$D/glow.py" "$O" "$K"
