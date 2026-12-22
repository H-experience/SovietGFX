#!/bin/bash
# climate_infra_build.sh ID|MODEL ... - climate infrastructure (model climate_infra): render (Blender,
# one at a time via the lock), lay the climate ground under it (infra_post.py), palettize, and
# regenerate the climate pnml files. Renders go to qa/r, composites to qa/rc of this worktree.
set -eu
cd "$(dirname "$0")/../.."
[ $# -gt 0 ] || { echo "usage: $0 ID|MODEL ..."; exit 1; }
mkdir -p qa/r qa/rc
IDS=$(.venv/bin/python - "$@" <<'PY'
import sys; sys.path.insert(0, "tools/sgfx")
import jobs
want = set(sys.argv[1:])
print(" ".join(str(j["id"]) for j in jobs.JOBS if str(j["id"]) in want or j["model"] in want))
PY
)
flock qa/.blender.lock env SGFX_GPU=OPTIX ~/.local/opt/blender-4.3.2-linux-x64/blender -b -P tools/sgfx/render.py -- qa/r $IDS 2>&1 \
    | grep -E "^rendered|Error|Traceback|line [0-9]" || true
.venv/bin/python -W ignore tools/sgfx/infra_post.py qa/r qa/rc $IDS | tail -1
.venv/bin/python -W ignore tools/sgfx/palettize.py qa/rc $IDS | tail -1
.venv/bin/python -W ignore tools/sgfx/infra_post.py --zooms qa/rc $IDS | tail -1
.venv/bin/python tools/sgfx/climate_pnml.py
