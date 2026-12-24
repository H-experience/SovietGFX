#!/bin/bash
# infra_build.sh ID|A-B|MODEL ... - sprites that lie on the ground (roads, track, crossings, tunnels, bridges): render, put the
# ground under, palettize. A step of rebuild_all.sh; by hand use render.sh, which also does the steps after it.
# Renders into qa/r, composited into qa/rc (git-ignored). The junction track overlays (track parts="overlay") are not rendered:
# infra_post.py composes them from layers.
set -euo pipefail
. "$(dirname "$(realpath "$0")")/env.sh"
cd "$ROOT"; mkdir -p qa/r qa/rc
[ $# -gt 0 ] || { "$0" --help; exit 2; }
IDS=$(python3 tools/sgfx/rebuild_plan.py composite --ids "$@")
[ -n "$IDS" ] || { echo "none of these lies on the ground: $*" >&2; exit 1; }
RENDER=$(python3 -c "
import sys; sys.path.insert(0,'tools/sgfx'); import jobs
print(*[j['id'] for j in jobs.JOBS if str(j['id']) in sys.argv[1:] and j.get('args',{}).get('parts')!='overlay' and j.get('args',{}).get('args',{}).get('parts')!='overlay'])" $IDS)
[ -z "$RENDER" ] || tools/sgfx/blend.sh tools/sgfx/render.py qa/r $RENDER
python3 -W ignore tools/sgfx/infra_post.py qa/r qa/rc $IDS | tail -1
python3 -W ignore tools/sgfx/palettize.py qa/rc $IDS | tail -1
python3 -W ignore tools/sgfx/infra_post.py --zooms qa/rc $IDS | tail -1
python3 -W ignore tools/sgfx/bridge_joints.py
python3 tools/sgfx/palettize.py --pnml            # the two steps above change sizes after palettize wrote the list
