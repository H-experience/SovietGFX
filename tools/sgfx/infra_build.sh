#!/bin/bash
# infra_build.sh ID|model ... - render, put the ground under, palettize (infra sprites).
# Renders into qa/r, composited into qa/rc (both git-ignored). The junction track overlays
# (track parts="overlay") are not rendered here: infra_post.py composes them from layers.
set -e
cd "$(dirname "$0")/../.."
read -r RENDER IDS < <(.venv/bin/python -c "
import sys; sys.path.insert(0,'tools/sgfx'); import jobs
a=set(sys.argv[1:]); js=[j for j in jobs.JOBS if str(j['id']) in a or j['model'] in a]
r=[str(j['id']) for j in js if j.get('args',{}).get('parts')!='overlay']
print(','.join(r) or '-', ' '.join(str(j['id']) for j in js))" "$@")
if [ "$RENDER" != "-" ]; then
    flock qa/.blender.lock env SGFX_GPU=${SGFX_GPU:-OPTIX} ~/.local/opt/blender-4.3.2-linux-x64/blender -b -P tools/sgfx/render.py -- qa/r ${RENDER//,/ } 2>&1 | grep -E "^rendered|Error|Traceback|line [0-9]" || true
fi
.venv/bin/python -W ignore tools/sgfx/infra_post.py qa/r qa/rc $IDS | tail -1
.venv/bin/python -W ignore tools/sgfx/palettize.py qa/rc $IDS | tail -1
.venv/bin/python -W ignore tools/sgfx/infra_post.py --zooms qa/rc $IDS | tail -1
.venv/bin/python -W ignore tools/sgfx/bridge_joints.py
