#!/bin/bash
# rebuild_all.sh [--only AREA ...] [--ids ID ...] [--no-build] - re-make every sprite from its job, then build.
# AREAs: town vehicles terrain water infra industry climates (see rebuild_plan.py). Without --only, everything.
# Blender jobs run as two processes in parallel (GPU via blender.org's build if found, and CPU),
# painted tiles via their generators, ground pieces via infra_build.sh. A full run takes hours
# (~5 s per Blender sprite); iterate with --only / --ids. Renders go to qa/r and qa/rc (git-ignored).
set -euo pipefail
cd "$(dirname "$0")/../.."
export PATH=$PWD/.venv/bin:$HOME/.local/bin:$PATH
PY=python3
PLAN="$PY tools/sgfx/rebuild_plan.py"
FILTER=(); BUILD=1
while [ $# -gt 0 ]; do
    case $1 in
        --only|--ids) FILTER+=("$1"); shift; while [ $# -gt 0 ] && [[ $1 != --* ]]; do FILTER+=("$1"); shift; done;;
        --no-build) BUILD=0; shift;;
        -h|--help) sed -n 2,6p "$0"; exit 0;;
        *) echo "unknown argument $1"; exit 1;;
    esac
done
GPU_BLENDER=${GPU_BLENDER:-$HOME/.local/opt/blender-4.3.2-linux-x64/blender}
CPU_BLENDER=${CPU_BLENDER:-$(command -v blender || echo "$GPU_BLENDER")}
mkdir -p qa/r qa/rc
step() { echo; echo "== $*"; }

# 1. painted tiles (generators palettize themselves)
ids=$($PLAN painted-terrain "${FILTER[@]}"); [ -n "$ids" ] && { step "terrain tiles"; $PY tools/sgfx/terrain_gen.py $ids; }
ids=$($PLAN painted-water "${FILTER[@]}");   [ -n "$ids" ] && { step "water tiles"; $PY tools/sgfx/water_gen.py $ids; }
ids=$($PLAN painted-climate "${FILTER[@]}"); [ -n "$ids" ] && { step "climate tiles + water"; $PY tools/sgfx/climate_terrain.py $ids; $PY tools/sgfx/climate_water.py; }
ids=$($PLAN painted-found "${FILTER[@]}");   [ -n "$ids" ] && { step "foundations"; $PY tools/sgfx/extra_found.py qa/r $ids; $PY tools/sgfx/palettize.py qa/r $ids; }

# 2. Blender jobs: two renderers on halves of the list
ids=$($PLAN blender "${FILTER[@]}")
if [ -n "$ids" ]; then
    step "Blender: $(echo $ids | wc -w) sprites"
    A=$(echo $ids | tr ' ' '\n' | awk 'NR%2==1' | tr '\n' ' '); B=$(echo $ids | tr ' ' '\n' | awk 'NR%2==0' | tr '\n' ' ')
    (SGFX_GPU=${SGFX_GPU:-OPTIX} "$GPU_BLENDER" -b -P tools/sgfx/render.py -- qa/r $A > qa/rebuild_gpu.log 2>&1) &
    if [ -n "$B" ]; then ("$CPU_BLENDER" -b -P tools/sgfx/render.py -- qa/r $B > qa/rebuild_cpu.log 2>&1) & fi
    wait
    grep -h -E "Error|Traceback" qa/rebuild_gpu.log qa/rebuild_cpu.log 2>/dev/null | head -5 || true
    $PY tools/sgfx/palettize.py qa/r $ids > qa/rebuild_pal.log
fi

# 3. ground pieces: render, lay the ground under, palettize
ids=$($PLAN composite "${FILTER[@]}"); [ -n "$ids" ] && { step "ground pieces: $(echo $ids | wc -w)"; tools/sgfx/infra_build.sh $ids > qa/rebuild_infra.log 2>&1; }

# 4. post steps
ids=$($PLAN water "${FILTER[@]}");  [ -n "$ids" ] && { step "aqueduct water"; $PY tools/sgfx/trams_water.py qa/r $ids; }
ids=$($PLAN defringe "${FILTER[@]}"); [ -n "$ids" ] && { step "vehicle company-colour fringes"; $PY tools/sgfx/veh_defringe.py $ids; }
ids=$($PLAN remap "${FILTER[@]}");  [ -n "$ids" ] && { step "tree/fence 8bpp colours"; $PY tools/sgfx/terrain_gen.py --remap $ids; }
ids=$($PLAN remap8 "${FILTER[@]}"); [ -n "$ids" ] && { step "climate house 8bpp colours"; $PY tools/sgfx/climate_remap8.py $ids; }
step "airport half-grass overlays from the landscape grass"; $PY tools/sgfx/grass_half.py
step "house plots, yards and lawns on the landscape's ground"; $PY tools/sgfx/lots.py

step "toolbar icons, cursors, bridge list, airport previews from the current sprites"; $PY tools/sgfx/icons.py

# 5. sprite lists and build
step "sprite lists"
$PY tools/sgfx/palettize.py --pnml
$PY tools/sgfx/climate_pnml.py
if [ $BUILD = 1 ]; then
    step "build"
    rm -rf .nmlcache
    make -j8 bundle > qa/rebuild_make.log 2>&1 || { grep -E "rror" qa/rebuild_make.log | head -5; echo "BUILD FAILED, see qa/rebuild_make.log"; exit 1; }
    grep -E "replaced" qa/rebuild_make.log || true
fi
