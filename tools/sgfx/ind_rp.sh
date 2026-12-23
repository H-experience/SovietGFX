#!/bin/bash
# ind_rp.sh IDS... : render (GPU) into qa/r and palettize the given ids (industry agent helper)
cd "$(dirname "$0")/../.." || exit 1
SGFX_GPU=OPTIX ~/.local/opt/blender-4.3.2-linux-x64/blender -b -P tools/sgfx/render.py -- qa/r "$@" > qa/render.log 2>&1
grep -iE "error|traceback" -A3 qa/render.log | head -20
.venv/bin/python tools/sgfx/palettize.py qa/r "$@" 2>&1 | tail -1
.venv/bin/python tools/sgfx/climate_pnml.py > /dev/null
