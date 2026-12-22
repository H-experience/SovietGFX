#!/bin/bash
# infra_build.sh ID|model ... - render, put the ground under, palettize (infra sprites).
# Renders into qa/r, composited into qa/rc (both git-ignored).
set -e
cd "$(dirname "$0")/../.."
SGFX_GPU=${SGFX_GPU:-OPTIX} ~/.local/opt/blender-4.3.2-linux-x64/blender -b -P tools/sgfx/render.py -- qa/r "$@" 2>&1 | grep -E "^rendered|Error|Traceback|line [0-9]" || true
IDS=$(.venv/bin/python -c "
import sys; sys.path.insert(0,'tools/sgfx'); import jobs
a=set(sys.argv[1:]); print(' '.join(str(j['id']) for j in jobs.JOBS if str(j['id']) in a or j['model'] in a))" "$@")
.venv/bin/python -W ignore tools/sgfx/infra_post.py qa/r qa/rc $IDS | tail -1
.venv/bin/python -W ignore tools/sgfx/palettize.py qa/rc $IDS | tail -1
