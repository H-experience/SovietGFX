#!/bin/bash
# under_yard.sh BUNDLE_DIR OUTDIR [AI_DIR] - every bridge type over tracks, roads and canals, built in seconds.
# Runs the AI (default under_ai) at full speed without a picture: OUTDIR/yard.sav and yard.spots. Then: yard.sh BUNDLE OUTDIR OUTDIR/yard.sav [SPOT ...]
# (The seeds leave next to no transmitters or houses in the way.) Env: CLIMATE=temperate|arctic|tropic, YEAR=2030, TICKS=250000.
. "$(dirname "$(realpath "$0")")/env.sh"
set -euo pipefail
seed=5; [ "${CLIMATE:-temperate}" != temperate ] || seed=8
[ $# -ge 2 ] || { "$0" --help; exit 2; }
SET=$(realpath "$1"); OUT=$(realpath -m "$2"); SRC=$(realpath "${3:-$SGFX_TOOLS/under_ai}"); mkdir -p "$OUT"
NAME=$(grep -h -m1 '^name' "$SET"/*.obg | sed 's/^name *= *//')
AI=$(sed -n 's/.*GetName.*return "\([^"]*\)".*/\1/p' "$SRC/info.nut" | head -1)
h=$(mktemp -d); trap 'rm -rf "$h"' EXIT
mkdir -p "$h/baseset" "$h/scripts" "$h/ai"; ln -s "$SET" "$h/baseset/set"; cp -r "$SRC" "$h/ai/test"
python3 -c "from PIL import Image; import sys; Image.new('L', (256, 256), 90).save(sys.argv[1])" "$h/flat.png"
cat > "$h/openttd.cfg" <<CFG
[gui]
autosave_on_exit = true
[game_creation]
custom_town_number = 1
starting_year = ${YEAR:-2030}
map_x = 8
map_y = 8
heightmap_height = 20
land_generator = 1
amount_of_rivers = 0
landscape = ${CLIMATE:-temperate}
snow_coverage = 100
desert_coverage = 100
tree_placer = 0
[difficulty]
number_towns = 4
industry_density = 0
max_no_competitors = 1
infinite_money = true
max_loan = 2000000000
[construction]
build_on_slopes = true
extra_tree_placement = 0
[vehicle]
never_expire_vehicles = true
[script]
script_max_opcode_till_suspend = 250000
CFG
printf 'unpause\nstart_ai %s\n' "$AI" > "$h/scripts/game_start.scr"
(cd "$h"; SDL_AUDIODRIVER=dummy XDG_DATA_HOME=$h XDG_CONFIG_HOME=$h HOME=$h timeout 900 "$OTTD" -c "$h/openttd.cfg" -I "$NAME" -s null -m null \
    -v null:ticks="${TICKS:-250000}" -G "${SEED:-$seed}" -g "$h/flat.png" -d script=5 > "$h/log.txt" 2>&1) || true
grep -o "FAIL .*" "$h/log.txt" | sort | uniq -c || true
grep -q "YARD DONE" "$h/log.txt" || { echo "the AI did not finish (TICKS=${TICKS:-250000})" >&2; tail -8 "$h/log.txt" >&2; exit 1; }
cp "$h/save/autosave/exit.sav" "$OUT/yard.sav"
grep -o "YARD SPOT .*" "$h/log.txt" | cut -d' ' -f3- > "$OUT/yard.spots"; cat "$OUT/yard.spots"
