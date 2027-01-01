#!/bin/sh
# Render everything and put it into the plugin: sh tools/panel/build.sh <work folder> [samples]
# With a third argument, only look: one picture with everything in it, <work folder>/all.png.
set -e
D=$(cd "$(dirname "$0")" && pwd); O=$1; N=${2:-128}; K=12.930
uv run -q --with fonttools python "$D/artwork.py" "$O"
for f in print named caps; do rsvg-convert -w 12480 "$O/$f.svg" -o "$O/$f.png" & done
for f in 0 1 2 3 4 5 6 7 8; do rsvg-convert -w 1656 "$O/light-$f.svg" -o "$O/light-$f.png" & done
wait
render() { blender -b --factory-startup -P "$D/render.py" -- "$1" "$O" "$2" "$N" > "$O/$1.log" 2>&1 && ! grep -A9 Traceback "$O/$1.log"; }
if [ -n "$3" ]; then render all "$3"; exit; fi
# ONLY: some of the renders, when the others are still good
for w in ${ONLY:-up down knob}; do render $w $K; done
uv run -q --with numpy --with pillow python "$D/pack.py" "$O" "$D/../../engine/crates/v8-plugin"
