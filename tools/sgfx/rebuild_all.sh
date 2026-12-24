#!/bin/bash
# rebuild_all.sh [--only AREA ...] [--ids ID|A-B|MODEL ...] [--no-build] - re-make sprites from their jobs, then build.
# AREAs: town vehicles terrain water infra industry climates (rebuild_plan.py). Without --only or --ids: every sprite, which takes
# hours (about 5 s per Blender sprite). For a few sprites use render.sh, after repainting a ground reground.py.
# Long lists run as two Blender processes, GPU and CPU (CPU_BLENDER=path, or CPU_BLENDER= to use only the GPU). CPU and GPU
# renders differ in noise, so a re-render of unchanged models still changes files. Any failed step stops the script.
# Renders go to qa/r, composites to qa/rc, logs to qa/rebuild_*.log (git-ignored).
set -euo pipefail
. "$(dirname "$(realpath "$0")")/env.sh"
cd "$ROOT"
PY=python3
FILTER=(); BUILD=1; IDS=0
while [ $# -gt 0 ]; do
    case $1 in
        --only|--ids) [ "$1" = --ids ] && IDS=1; FILTER+=("$1"); n=0; shift
            while [ $# -gt 0 ] && [[ $1 != --* ]]; do FILTER+=("$1"); n=1; shift; done
            [ $n = 1 ] || { echo "nothing given after --only / --ids" >&2; exit 2; };;
        --no-build) BUILD=0; shift;;
        *) echo "unknown argument $1 (see --help)" >&2; exit 2;;
    esac
done
mkdir -p qa/r qa/rc
step() { echo; echo "== $*"; }
plan() { $PY tools/sgfx/rebuild_plan.py "$1" "${FILTER[@]}"; }
logged() { local log=$1; shift; "$@" > "$log" 2>&1 || { tail -15 "$log" >&2; echo "FAILED: $* (log: $log)" >&2; exit 1; }; }

all=$(plan all)                                  # stops here if an id or area is unknown
echo "$(wc -w <<< "$all") sprites"

# 1. painted tiles (generators palettize themselves)
ids=$(plan painted-terrain); [ -z "$ids" ] || { step "terrain tiles"; logged qa/rebuild_terrain.log $PY tools/sgfx/terrain_gen.py $ids; }
ids=$(plan painted-water);   [ -z "$ids" ] || { step "water tiles"; w=$ids; [ $IDS = 1 ] || w=; logged qa/rebuild_water.log $PY tools/sgfx/water_gen.py $w; }
ids=$(plan painted-climate); [ -z "$ids" ] || { step "climate tiles"; logged qa/rebuild_climate.log $PY tools/sgfx/climate_terrain.py $ids; }
[ $IDS = 1 ] || [ -z "$ids" ] || { step "climate water"; logged qa/rebuild_climwater.log $PY tools/sgfx/climate_water.py; }
ids=$(plan painted-found);   [ -z "$ids" ] || { step "foundations"; $PY tools/sgfx/extra_found.py qa/r $ids > /dev/null; logged qa/rebuild_pal.log $PY tools/sgfx/palettize.py qa/r $ids; }

# 2. Blender jobs; a long list goes to two renderers
ids=$(plan blender)
if [ -n "$ids" ]; then
    n=$(wc -w <<< "$ids"); step "Blender: $n sprites"
    CPU_BLENDER=${CPU_BLENDER-$(command -v blender || echo "$BLENDER")}
    if [ "$n" -gt 60 ] && [ -n "$CPU_BLENDER" ] && [ -n "$SGFX_GPU" ]; then
        A=$(tr ' ' '\n' <<< "$ids" | awk 'NR%2==1' | tr '\n' ' '); B=$(tr ' ' '\n' <<< "$ids" | awk 'NR%2==0' | tr '\n' ' ')
        tools/sgfx/blend.sh tools/sgfx/render.py qa/r $A & a=$!
        SGFX_NOLOCK=1 SGFX_GPU= BLENDER=$CPU_BLENDER tools/sgfx/blend.sh tools/sgfx/render.py qa/r $B & b=$!
        ra=0; rb=0; wait $a || ra=$?; wait $b || rb=$?
        [ $ra = 0 ] && [ $rb = 0 ] || { echo "FAILED: Blender (GPU $ra, CPU $rb)" >&2; exit 1; }
    else tools/sgfx/blend.sh tools/sgfx/render.py qa/r $ids; fi
    logged qa/rebuild_pal.log $PY tools/sgfx/palettize.py qa/r $ids
fi

# 3. pieces that lie on the ground: render, lay the ground under, palettize
ids=$(plan composite); [ -z "$ids" ] || { step "ground pieces: $(wc -w <<< "$ids")"; logged qa/rebuild_infra.log tools/sgfx/infra_build.sh $ids; }
ids=$(plan mono);      [ -z "$ids" ] || { step "monorail and maglev: $(wc -w <<< "$ids")"; logged qa/rebuild_mono.log tools/sgfx/mono_build.sh $ids; }

# 4. post steps
ids=$(plan water);    [ -z "$ids" ] || { step "aqueduct water"; logged qa/rebuild_aqua.log $PY tools/sgfx/trams_water.py qa/r $ids; }
ids=$(plan defringe); [ -z "$ids" ] || { step "vehicle company-colour fringes"; logged qa/rebuild_defringe.log $PY tools/sgfx/veh_defringe.py $ids; }
ids=$(plan remap);    [ -z "$ids" ] || { step "tree/fence 8bpp colours"; logged qa/rebuild_remap.log $PY tools/sgfx/terrain_gen.py --remap $ids; }
ids=$(plan remap8);   [ -z "$ids" ] || { step "climate house 8bpp colours"; logged qa/rebuild_remap8.log $PY tools/sgfx/climate_remap8.py $ids; }
step "light that the game animates: flames, molten metal, lamps"; logged qa/rebuild_glow.log $PY tools/sgfx/glow.py $all; tail -1 qa/rebuild_glow.log
step "bridge joints"; $PY -W ignore tools/sgfx/bridge_joints.py
step "airport half-grass overlays from the landscape grass"; $PY tools/sgfx/grass_half.py
[ $IDS = 1 ] || { step "house plots, yards and lawns on the landscape's ground"; $PY tools/sgfx/lots.py; }
ids=$(plan icons);    [ -z "$ids" ] || { step "toolbar icons, cursors, bridge list, airport previews"; logged qa/rebuild_icons.log $PY tools/sgfx/icons.py; }

# 5. sprite lists and build
step "sprite lists"
$PY tools/sgfx/palettize.py --pnml
$PY tools/sgfx/climate_pnml.py
if [ $BUILD = 1 ]; then
    step "build"
    rm -rf .nmlcache
    logged qa/rebuild_make.log make -j8 bundle
    grep -E "replaced" qa/rebuild_make.log || true
fi
echo; echo "DONE. Changed sprites: $(git status --short sprites/soviet/z4 | grep -vc '_m.png' || true) at 4x; see git status sprites/"
