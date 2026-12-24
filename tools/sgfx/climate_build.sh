#!/bin/bash
# climate_build.sh - make the bundle (one build at a time in this worktree, via a lock) and print
# the bundle directory. Regenerates the pnml files first.
. "$(dirname "$(realpath "$0")")/env.sh"
set -eu
cd "$(dirname "$0")/../.."
.venv/bin/python tools/sgfx/palettize.py --pnml >/dev/null
.venv/bin/python tools/sgfx/climate_pnml.py >/dev/null
export PATH=$PWD/.venv/bin:$HOME/.local/bin:$PATH
flock qa/.make.lock make -j8 bundle > qa/build.log 2>&1 || { flock qa/.make.lock sh -c 'make clean >/dev/null; make -j8 bundle' > qa/build.log 2>&1 || { tail -30 qa/build.log; exit 1; }; }
ls -dt "$SET_FILE"-*/ | head -1
