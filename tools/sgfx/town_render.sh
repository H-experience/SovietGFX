#!/bin/bash
# town_render.sh (climate_render.sh with its own lock, so the town and climate agents render in parallel) ID|MODEL ... - render (Blender, one at a time via a lock), palettize, and
# regenerate soviet.pnml + the climate pnml files. Renders go to qa/r of this worktree.
set -eu
cd "$(dirname "$0")/../.."
[ $# -gt 0 ] || { echo "usage: $0 ID|MODEL ..."; exit 1; }
mkdir -p qa/r
flock qa/.blender-town.lock env SGFX_GPU=OPTIX ~/.local/opt/blender-4.3.2-linux-x64/blender -b -P tools/sgfx/render.py -- qa/r "$@" 2>&1 \
    | grep -E "^rendered|Error|Traceback|error" || true
# palettize takes ids only: expand model names via jobs.py
IDS=$(.venv/bin/python - "$@" <<'PY'
import sys; sys.path.insert(0, "tools/sgfx")
import jobs
want = set(sys.argv[1:])
print(" ".join(str(j["id"]) for j in jobs.JOBS if str(j["id"]) in want or j["model"] in want))
PY
)
.venv/bin/python tools/sgfx/palettize.py qa/r $IDS | tail -1
.venv/bin/python tools/sgfx/climate_pnml.py
