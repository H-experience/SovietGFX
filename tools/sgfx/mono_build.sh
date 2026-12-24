#!/bin/bash
# mono_build.sh [ID|A-B ...] - monorail and maglev sprites (jobs_mono.py): render, composite (mono_post.py; the junction overlays
# are composed from layers, not rendered), palettize, finer junction notches at 2x / 4x, climate pnml lists.
# No arguments: all of them. A step of rebuild_all.sh and render.sh.
set -euo pipefail
. "$(dirname "$(realpath "$0")")/env.sh"
cd "$ROOT"; mkdir -p qa/r qa/rc
IDS=$(python3 tools/sgfx/rebuild_plan.py mono $([ $# = 0 ] || echo --ids "$@"))
[ -n "$IDS" ] || { echo "no monorail or maglev sprite: $*" >&2; exit 1; }
RENDER=$(python3 -c "
import sys; sys.path.insert(0,'tools/sgfx'); import jobs
print(*[j['id'] for j in jobs.JOBS if str(j['id']) in sys.argv[1:] and j.get('args',{}).get('parts')!='overlay'])" $IDS)
[ -z "$RENDER" ] || tools/sgfx/blend.sh tools/sgfx/render.py qa/r $RENDER
python3 -W ignore tools/sgfx/mono_post.py qa/r qa/rc $IDS | tail -1
python3 -W ignore tools/sgfx/palettize.py qa/rc $IDS | tail -1
python3 -W ignore tools/sgfx/infra_post.py --zooms qa/rc $IDS | tail -1
python3 -W ignore tools/sgfx/bridge_joints.py
python3 tools/sgfx/palettize.py --pnml            # the two steps above change sizes after palettize wrote the list
python3 tools/sgfx/climate_pnml.py | tail -1
