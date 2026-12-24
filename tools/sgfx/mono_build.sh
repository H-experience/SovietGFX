#!/bin/bash
# mono_build.sh [ID|MODEL ...] - monorail / maglev sprites (jobs_mono.py): render (Blender, one at a time
# via the lock; the junction overlays are not rendered, mono_post.py composes them from layers),
# composite (mono_post.py), palettize, finer junction notches at 2x / 4x, climate pnml lists.
# No arguments: every infra_mono job.
set -e
cd "$(dirname "$0")/../.."
mkdir -p qa/r qa/rc
read -r RENDER IDS < <(.venv/bin/python -c "
import sys; sys.path.insert(0,'tools/sgfx'); import jobs
a=set(sys.argv[1:]); js=[j for j in jobs.JOBS if j['model']=='infra_mono' and (not a or str(j['id']) in a)]
r=[str(j['id']) for j in js if j.get('args',{}).get('parts')!='overlay']
print(','.join(r) or '-', ' '.join(str(j['id']) for j in js))" "$@")
if [ "$RENDER" != "-" ]; then
    flock qa/.blender.lock env SGFX_GPU=${SGFX_GPU:-OPTIX} ~/.local/opt/blender-4.3.2-linux-x64/blender -b -P tools/sgfx/render.py -- qa/r ${RENDER//,/ } 2>&1 | grep -E "Error|Traceback|line [0-9]" || true
fi
.venv/bin/python -W ignore tools/sgfx/mono_post.py qa/r qa/rc $IDS | tail -1
.venv/bin/python -W ignore tools/sgfx/palettize.py qa/rc $IDS | tail -1
.venv/bin/python -W ignore tools/sgfx/infra_post.py --zooms qa/rc $IDS | tail -1
.venv/bin/python -W ignore tools/sgfx/bridge_joints.py
.venv/bin/python tools/sgfx/climate_pnml.py | tail -1
