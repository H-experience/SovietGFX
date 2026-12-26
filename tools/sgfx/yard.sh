#!/bin/bash
# yard.sh BUNDLE_DIR OUTDIR AI_DIR|YARD.sav [SPOT ...] - a test AI builds a yard on flat land; every spot it names is photographed.
# Env: CLIMATE=temperate|arctic|tropic, YEAR=2030, TREES=0 (2 = woods of all ages everywhere), BLITTER=32bpp-anim, SIZE=1920x1080 (picture size in pixels at 4x), Z=big
# (big = 4x, normal = 1x), JOBS=8 (games at a time), WAIT=600 (seconds the AI may take), LAND=generated (a map with sea and rivers, seed SEED=4242, not flat land), FAST=1 (build at full speed: for an AI that waits
# for years, such as fields_ai). About two minutes to build and one per 8 spots.
# The AI logs "YARD SPOT name x y" for every place worth a picture (tile coordinates), "FAIL ..." for what it could not build,
# and "YARD DONE". Failures are printed and make the exit code 1. The finished yard is kept as OUTDIR/yard.sav with yard.spots:
# give that .sav instead of the AI to photograph the same yard with another bundle (a save doesn't store its graphics).
# A line of yard.spots is "name x y [big|normal [WxH]]"; for places in any other savegame use saveshot.sh.
# SPOT: only these spots. A new test: copy ends_ai, change name and short name in info.nut.
. "$(dirname "$(realpath "$0")")/env.sh"
set -u
[ $# -ge 3 ] || { "$0" --help; exit 2; }
SET=$(realpath "$1"); OUT=$(realpath -m "$2"); SRC=$(realpath -s "$3"); shift 3; mkdir -p "$OUT"
NAME=$(grep -h -m1 '^name' "$SET"/*.obg | sed 's/^name *= *//'); [ -n "$NAME" ] || { echo "no .obg in $SET" >&2; exit 1; }
T=$(mktemp -d); trap 'kill -9 $(cat "$T"/*.pid 2>/dev/null) 2>/dev/null; rm -rf "$T"' EXIT
game() {   # game FOLDER ARGS...: start OpenTTD offscreen and silent with its own data folder, pid in FOLDER.pid
    local h=$1; shift
    (cd "$h" && SDL_VIDEODRIVER=offscreen SDL_AUDIODRIVER=dummy XDG_DATA_HOME=$h XDG_CONFIG_HOME=$h HOME=$h \
        exec "$OTTD" -c "$h/openttd.cfg" -I "$NAME" -s null -m null -v "${VIDEO:-sdl}" -r "${RES:-1280x800}" -b "${BLITTER:-32bpp-anim}" "$@" > "$h/log.txt" 2>&1) &
    echo $! > "$h.pid"
}
alive() { kill -0 "$(cat "$1.pid")" 2>/dev/null; }
rc=0
if [ -d "$SRC" ]; then
    h=$T/build; mkdir -p "$h/baseset" "$h/scripts" "$h/ai"; ln -s "$SET" "$h/baseset/set"; cp -r "$SRC" "$h/ai/test"
    AI=$(sed -n 's/.*GetName.*return "\([^"]*\)".*/\1/p' "$SRC/info.nut" | head -1)
    python3 -c "from PIL import Image; import sys; Image.new('L', (256, 256), 60).save(sys.argv[1])" "$h/flat.png"
    cat > "$h/openttd.cfg" <<CFG
[game_creation]
starting_year = ${YEAR:-2030}
map_x = 8
map_y = 8
heightmap_height = 20
amount_of_rivers = 3
land_generator = 1
landscape = ${CLIMATE:-temperate}
tree_placer = ${TREES:-0}
snow_coverage = ${SNOWCOV:-100}
desert_coverage = ${DESERT:-100}
[difficulty]
number_towns = 0
industry_density = 0
max_no_competitors = 1
terrain_type = 1
quantity_sea_lakes = 2
infinite_money = true
max_loan = 2000000000
town_council_tolerance = 3
[economy]
found_town = 1
[station]
never_expire_airports = true
[construction]
terraform_per_64k_frames = 1073741824
terraform_frame_burst = 1073741824
build_on_slopes = true
raw_industry_construction = 1
extra_tree_placement = 0
[economy]
multiple_industry_per_town = true
[vehicle]
never_expire_vehicles = true
[gui]
errmsg_duration = 0
[misc]
screenshot_format = png
CFG
    printf 'unpause\nstart_ai %s\nschedule on-next-calendar-month scripts/wait.scr\n' "$AI" > "$h/scripts/game_start.scr"
    printf 'schedule on-next-calendar-month scripts/wait.scr\n' > "$h/scripts/wait.scr"
    [ -z "${FAST:-}" ] || export VIDEO=null:ticks=100000000          # no picture and no clock: years in seconds
    if [ "${LAND:-flat}" = generated ]; then game "$h" -G "${SEED:-4242}" -g -d script=5; else game "$h" -G "${SEED:-4242}" -g "$h/flat.png" -d script=5; fi
    for _ in $(seq $((${WAIT:-600} * 2))); do grep -q "YARD DONE" "$h/log.txt" && break; alive "$h" || break; sleep 0.5; done
    ! grep -q "FAIL " "$h/log.txt" || { grep -o "FAIL .*" "$h/log.txt" | sort | uniq -c; rc=1; }
    grep -q "YARD DONE" "$h/log.txt" || { echo "the AI did not finish" >&2; tail -8 "$h/log.txt" >&2; exit 1; }
    printf 'save yard\n' > "$h/scripts/wait.scr"
    for _ in $(seq 240); do [ -s "$h/save/yard.sav" ] && break; alive "$h" || break; sleep 0.5; done
    sleep 1; cp "$h/save/yard.sav" "$OUT/yard.sav" || exit 1
    grep -o "YARD SPOT .*" "$h/log.txt" | cut -d' ' -f3- > "$OUT/yard.spots"
    kill -9 "$(cat "$h.pid")"; SRC=$OUT/yard.sav; unset VIDEO
fi
shot() {
    local name=$1 x=$2 y=$3 Z=${4:-${Z:-big}} SIZE=${5:-${SIZE:-1920x1080}} h=$T/$1; mkdir -p "$h/baseset" "$h/scripts" "$h/ai"; ln -s "$SET" "$h/baseset/set"
    printf '[misc]\nscreenshot_format = png\n[gui]\nerrmsg_duration = 0\n' > "$h/openttd.cfg"
    [ "${NAMES:-1}" = 1 ] || sed -i 's/^\[misc\]$/[misc]\ndisplay_opt = FULL_ANIMATION|FULL_DETAIL/' "$h/openttd.cfg"
    # the picture starts at the window's top left corner, so the window must show the same area to be centred on the tile
    local w=${SIZE:-1920x1080} zoom=0; local r=$w
    if [ "${Z:-big}" != big ]; then zoom=2; elif [ "${w%x*}" -gt 2000 ]; then zoom=2; r=$((${w%x*} / 4))x$((${w#*x} / 4)); fi
    printf 'unpause\nzoomto '$zoom'\nscrollto instant %s %s\nschedule on-next-calendar-month scripts/m.scr\n' "$x" "$y" > "$h/scripts/game_start.scr"
    printf 'screenshot %s size %s shot\n' "${Z:-big}" "${w/x/ }" > "$h/scripts/m.scr"
    RES=$r game "$h" -g "$SRC"
    for _ in $(seq 400); do [ -s "$h/screenshot/shot.png" ] && break; alive "$h" || break; sleep 0.5; done
    local a=0 b=1; while [ "$a" != "$b" ]; do a=$b; sleep 1; b=$(stat -c %s "$h/screenshot/shot.png" 2>/dev/null || echo 0); done
    kill -9 "$(cat "$h.pid")" 2>/dev/null
    [ -s "$h/screenshot/shot.png" ] && cp "$h/screenshot/shot.png" "$OUT/$name.png" || { echo "no picture of $name: $(tail -2 "$h/log.txt")" >&2; return 1; }
}
n=0; pids=()
while read -r name x y z size; do
    [ $# = 0 ] || [[ " $* " == *" $name "* ]] || continue
    shot "$name" "$x" "$y" "$z" "$size" & pids+=($!); n=$((n+1))
    [ $((n % ${JOBS:-8})) != 0 ] || { for p in "${pids[@]}"; do wait $p || rc=1; done; pids=(); }
done < "${SRC%.sav}.spots"
for p in "${pids[@]}"; do wait $p || rc=1; done
echo "$n spots, pictures in $OUT"; exit $rc
