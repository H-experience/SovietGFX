#!/bin/bash
# trams_build.sh ID|model ... - infra_build.sh (render, cut to the tile, palettize), then
# trams_water.py for the jobs with water (aqueducts).
set -e
cd "$(dirname "$0")/../.."
tools/sgfx/infra_build.sh "$@"
IDS=$(.venv/bin/python -c "
import sys; sys.path.insert(0,'tools/sgfx'); import jobs
a=set(sys.argv[1:]); print(' '.join(str(j['id']) for j in jobs.JOBS if (str(j['id']) in a or j['model'] in a) and j.get('water')))" "$@")
[ -n "$IDS" ] && .venv/bin/python tools/sgfx/trams_water.py qa/rc $IDS || true
