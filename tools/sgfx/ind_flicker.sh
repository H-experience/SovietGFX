#!/bin/bash
# ind_flicker.sh: flicker_ingame.sh with an industry (env IND, default "Steel Mill"; POS squirrel list of [dx, dy],
# default [[2, 10]] inside loop A, clear of its tracks) and LANDSCAPE added; ZOOM 0 really shoots at 4x (zoomto).
# flicker_ingame.sh BASESET_DIR OUT_PREFIX [ZOOM] [SHOTS] [DX,DY]
# Runs the FlickerTest AI (tools/sgfx/flicker_ai: 4-platform station with roofs, double-track X crossings
# with signals, fields, four trains running) and, once a month, takes a pair of screenshots of the same
# moment: "viewport" (the real screen buffer, built from partial redraws as a player sees it) and
# "normal" (a fresh full render of the same area). Wherever the two differ in a place where nothing
# is moving, a sprite paints outside what OpenTTD expects: flicker. flicker_diff.py compares the pairs.
# Env: MODE=2 for the monorail / maglev / bridge / bus scene, YEAR (default 1985; MODE=2 wants 2050).
# ZOOM: 0 = 4x in, 1 = 2x in, 2 = normal (default). Centre DX,DY relative to the AI's base (default 16,8).
set -u
SET_DIR=$(realpath "$1"); OUT=$(realpath -m "$2"); ZOOM=${3:-2}; SHOTS=${4:-4}; C=${5:-16,8}
# zoomto sets the viewport zoom (zoom_min/max alone left it at 1x). The full render of a zoomed-in view is
# "screenshot big" (the same area at the most zoomed-in level, which zoom_min = ZOOM makes this one).
[ "$ZOOM" = 2 ] && FULL=normal || FULL=big
HERE=$(dirname "$(realpath "$0")")
OTTD=${OTTD:-$HOME/.local/opt/openttd-16.0-linux-generic-amd64/openttd}
mkdir -p "$HERE/../../qa/tmp"; H=$(mktemp -d -p "$HERE/../../qa/tmp"); trap 'rm -rf "$H"' EXIT
mkdir -p "$H/baseset" "$H/scripts" "$H/ai"
ln -s "$SET_DIR" "$H/baseset/$(basename "$SET_DIR")"
cp -r "$HERE/flicker_ai" "$H/ai/FlickerTest"
sed -i "s/!= \"Farm\") continue;/!= \"${IND:-Steel Mill}\") continue;/; s/foreach (p in \[\[28, 2\], \[12, 21\], \[30, 14\], \[2, 22\]\])/foreach (p in ${POS:-[[2, 10]]})/" "$H/ai/FlickerTest/main.nut"
sed -i "s/^MODE <- 1;/MODE <- ${MODE:-1};/" "$H/ai/FlickerTest/main.nut"
cat > "$H/openttd.cfg" <<CFG
[game_creation]
landscape = ${LANDSCAPE:-temperate}
starting_year = ${YEAR:-1985}
map_x = 7
map_y = 7
land_generator = 1
town_name = russian
[difficulty]
number_towns = 1
terrain_type = 0
quantity_sea_lakes = 0
max_loan = 2000000000
infinite_money = true
max_no_competitors = 1
[station]
never_expire_airports = true
[construction]
raw_industry_construction = 1
[economy]
larger_towns = 1
initial_city_size = 6
town_layout = 2
[vehicle]
never_expire_vehicles = true
[pf]
forbid_90_deg = false
[gui]
zoom_min = $ZOOM
zoom_max = $ZOOM
sprite_zoom_min = 0
errmsg_duration = 0
[news_display]
arrival_player = off
arrival_other = off
accident = off
accident_other = off
company_info = off
open = off
close = off
economy = off
production_player = off
production_other = off
production_nobody = off
advice = off
new_vehicles = off
acceptance = off
subsidies = off
general = off
[misc]
screenshot_format = png
CFG
printf 'start_ai FlickerTest\nzoomto %s\nunpause\nschedule on-next-calendar-month scripts/s0.scr\n' "$ZOOM" > "$H/scripts/game_start.scr"
printf 'schedule on-next-calendar-month scripts/s1.scr\n' > "$H/scripts/s0.scr"
cd "$H"
SDL_VIDEODRIVER=offscreen SDL_AUDIODRIVER=dummy XDG_DATA_HOME=$H XDG_CONFIG_HOME=$H HOME=$H \
    timeout 900 "$OTTD" -c "$H/openttd.cfg" -I "$(grep -h -m1 '^name' "$SET_DIR"/*.obg | sed 's/^name *= *//')" -S "No Sound" -M "No Music" -s null -m null -v sdl -r 1280x800 \
    -b 32bpp-optimized -G 12345 -g -d script=4 > "$H/log.txt" 2>&1 &
pid=$!
for _ in $(seq 240); do grep -q "FLKT BASE" "$H/log.txt" 2>/dev/null && break; sleep 0.5; done
read -r BX BY < <(grep -o "FLKT BASE [0-9]* [0-9]*" "$H/log.txt" | head -1 | cut -d" " -f3,4)
TILE=$(( (BY + ${C#*,}) * 128 + BX + ${C%,*} ))
printf 'zoomto '"$ZOOM"'\nscrollto instant %s\nschedule on-next-calendar-month scripts/t1.scr\n' "$TILE" > "$H/scripts/s1.scr"
for i in $(seq "$SHOTS"); do
    printf 'screenshot viewport vp%d\nscreenshot '"$FULL"' nm%d\nschedule on-next-calendar-month scripts/t%d.scr\n' "$i" "$i" "$((i+1))" > "$H/scripts/t$i.scr"
done
printf 'screenshot big big\nquit\n' > "$H/scripts/t$((SHOTS+1)).scr"
wait $pid
grep -E "script|FLKT" "$H/log.txt" | grep -v "^$" | head -40
cp "$H/log.txt" "$OUT-log.txt"
for f in "$H"/screenshot/*.png; do [ -e "$f" ] && cp "$f" "$OUT-$(basename "$f")"; done
ls "$OUT"-*
