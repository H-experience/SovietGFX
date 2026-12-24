#!/bin/bash
# detail_render.sh ID... - render the given ids on the GPU into qa/r and palettize them (detail work helper)
set -e
cd "$(dirname "$(realpath "$0")")/../.."
mkdir -p qa/r
SGFX_GPU=OPTIX ~/.local/opt/blender-4.3.2-linux-x64/blender -b -P tools/sgfx/render.py -- qa/r "$@" > qa/r/render.log 2>&1 || { tail -30 qa/r/render.log; exit 1; }
grep -iE "error|Traceback" qa/r/render.log | head -5 || true
.venv/bin/python tools/sgfx/palettize.py qa/r "$@" > qa/r/pal.log 2>&1 || { tail -20 qa/r/pal.log; exit 1; }
.venv/bin/python tools/sgfx/grass_half.py > /dev/null      # airport grass from the landscape grass (idempotent)
echo done "$@"
