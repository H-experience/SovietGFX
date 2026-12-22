#!/bin/bash
# water_canal_ingame.sh BASESET_DIR OUT_PREFIX [ZOOMS]
# water_ingame.sh for canals, locks and aqueducts: the TramTest AI (tools/sgfx/trams_ai, as trams_ingame.sh)
# builds its canal / lock / aqueduct yard at tile (40, 30); then for each zoom level in ZOOMS (default
# "0 1 2 3 4 5": 4x in .. 8x out) two "screenshot viewport" a month apart (palette animation in another
# state): OUT_PREFIX-z<L>a.png / -z<L>b.png, as water_ingame.sh (compare with water_diff.py).
# Env: BLITTER (default 32bpp-anim), CLIMATE (temperate, arctic, tropic), TILE (default the canal yard).
set -u
SET_DIR=$(realpath "$1"); OUT=$(realpath -m "$2"); ZOOMS=${3:-0 1 2 3 4 5}
HERE=$(dirname "$(realpath "$0")")
OTTD=${OTTD:-$HOME/.local/opt/openttd-16.0-linux-generic-amd64/openttd}
TILE=${TILE:-$((44 * 128 + 49))}
SEED=12345
H=$(mktemp -d); trap 'rm -rf "$H"' EXIT
mkdir -p "$H/baseset" "$H/scripts" "$H/ai" "$H/newgrf"
ln -s "$SET_DIR" "$H/baseset/$(basename "$SET_DIR")"
SETNAME=$(grep -h -m1 '^name' "$SET_DIR"/*.obg | sed 's/^name *= *//')
cp -r "$HERE/trams_ai" "$H/ai/TramTest"
# test-only tram NewGRF (default bus graphics): the AI needs a tram type for the rest of its yard
(cd "$HERE/trams_testgrf" && "$HERE/../../.venv/bin/nmlc" --grf "$H/newgrf/tramtest.grf" tramtest.nml >/dev/null)
cat > "$H/openttd.cfg" <<CFG
[game_creation]
landscape = ${CLIMATE:-temperate}
starting_year = 1985
map_x = 7
map_y = 7
land_generator = 1
town_name = russian
[difficulty]
number_towns = 1
terrain_type = 0
quantity_sea_lakes = 0
max_no_competitors = 1
infinite_money = true
[gui]
zoom_min = 0
zoom_max = 5
errmsg_duration = 0
[misc]
screenshot_format = png
[newgrf]
tramtest.grf =
CFG
printf 'unpause\nstart_ai TramTest\nschedule on-next-calendar-month scripts/m1.scr\n' > "$H/scripts/game_start.scr"
printf 'schedule on-next-calendar-month scripts/m2.scr\n' > "$H/scripts/m1.scr"
printf 'scrollto instant %s\nschedule on-next-calendar-month scripts/m3.scr\n' "$TILE" > "$H/scripts/m2.scr"
# the pairs start on 1 May, so none spans February (28 days: the palette animation was caught in the
# same state twice)
printf 'schedule on-next-calendar-month scripts/s0.scr\n' > "$H/scripts/m3.scr"
i=0   # "screenshot viewport" is deferred to the next redraw: one per script, so a and b in separate months
for L in $ZOOMS; do
    printf 'zoomto %s\nscreenshot viewport z%sa\nschedule on-next-calendar-month scripts/s%d.scr\n' "$L" "$L" $((i+1)) > "$H/scripts/s$i.scr"
    printf 'screenshot viewport z%sb\nschedule on-next-calendar-month scripts/s%d.scr\n' "$L" $((i+2)) > "$H/scripts/s$((i+1)).scr"
    i=$((i+2))
done
f=$H/screenshot/z${L}b.png
cd "$H"
SDL_VIDEODRIVER=offscreen SDL_AUDIODRIVER=dummy XDG_DATA_HOME=$H XDG_CONFIG_HOME=$H HOME=$H \
    "$OTTD" -c "$H/openttd.cfg" -I "$SETNAME" -S "No Sound" -M "No Music" -s null -m null -v sdl -r 1280x800 -d script=4 \
    -b "${BLITTER:-32bpp-anim}" -G "$SEED" -g > "$H/log.txt" 2>&1 &
pid=$!
for _ in $(seq 3600); do
    if [ -s "$f" ]; then sleep 2; break; fi
    kill -0 $pid 2>/dev/null || break
    sleep 0.5
done
kill -9 $pid 2>/dev/null; wait $pid 2>/dev/null
grep -i "warning" "$H/log.txt" | grep -iv tram | tail -10
for g in "$H"/screenshot/*.png; do [ -e "$g" ] && cp "$g" "$OUT-$(basename "$g")"; done
ls "$OUT"-* || tail -20 "$H/log.txt"
