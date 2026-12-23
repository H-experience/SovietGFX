#!/bin/bash
# climveh_ingame.sh BUNDLE_DIR OUTPREFIX YEAR PLANFILE [DX,DY ...]
# railgame.sh for the sub-arctic / sub-tropical vehicles: env LANDSCAPE=arctic|tropic (default arctic),
# SEED (default 12345), WAIT (game months between building and the first shot, default 2).
# The SgfxClimVeh AI (tools/sgfx/climveh_ai) builds the PLAN (Squirrel, see climveh_ai/main.nut.in:
# "rail" loops with trains, "road" rings with roaming lorries, "ind" lorry stops at industries where
# lorries full-load, so the loaded sprites show). When it is done, one game month apart, a 1x
# "screenshot" (OUTPREFIX-N-1x.png) and a 4x "screenshot big" (OUTPREFIX-N-4x.png) centred on each
# DX,DY (tiles from the AI's base corner) and on each industry stop. Offscreen, silent, no window.
set -u
SET_DIR=$(realpath "$1"); OUT=$(realpath -m "$2"); YEAR=$3; PLAN=$(realpath "$4"); shift 4
HERE=$(dirname "$(realpath "$0")")
OTTD=${OTTD:-$HOME/.local/opt/openttd-16.0-linux-generic-amd64/openttd}
SEED=${SEED:-12345}
H=$(mktemp -d); trap 'rm -rf "$H"' EXIT
mkdir -p "$H/baseset" "$H/scripts" "$H/ai/SgfxClimVeh"
ln -s "$SET_DIR" "$H/baseset/$(basename "$SET_DIR")"
cp "$HERE/climveh_ai/info.nut" "$H/ai/SgfxClimVeh/"
{ cat "$PLAN"; cat "$HERE/climveh_ai/main.nut.in"; } > "$H/ai/SgfxClimVeh/main.nut"
cat > "$H/openttd.cfg" <<CFG
[game_creation]
starting_year = $YEAR
landscape = ${LANDSCAPE:-arctic}
snow_line_height = ${SNOWLINE:-6}
snow_coverage = ${SNOWCOV:-30}
desert_coverage = ${DESERTCOV:-40}
map_x = ${MAPX:-8}
map_y = ${MAPY:-8}
land_generator = 1
generation_seed = $SEED
town_name = russian
[difficulty]
number_towns = 1
industry_density = 4
terrain_type = 0
quantity_sea_lakes = 0
max_loan = 2000000000
infinite_money = true
max_no_competitors = 0
[economy]
larger_towns = 1
initial_city_size = 6
town_layout = 2
[vehicle]
never_expire_vehicles = true
plane_crashes = 0
road_side = right
[station]
never_expire_airports = true
[pf]
forbid_90_deg = false
[gui]
zoom_min = 0
show_finances = false
[misc]
screenshot_format = png
CFG
printf 'start_ai SgfxClimVeh\nunpause\nschedule on-next-calendar-month scripts/wait.scr\n' > "$H/scripts/game_start.scr"
printf 'schedule on-next-calendar-month scripts/wait.scr\n' > "$H/scripts/wait.scr"
cd "$H"
SDL_VIDEODRIVER=offscreen SDL_AUDIODRIVER=dummy XDG_DATA_HOME=$H XDG_CONFIG_HOME=$H HOME=$H \
    timeout 3000 "$OTTD" -c "$H/openttd.cfg" -I SovietGFX -S "No Sound" -M "No Music" -s null -m null -v sdl -r 1280x800 \
    -b 32bpp-optimized -G "$SEED" -g -d script=4 > "$H/log.txt" 2>&1 &
pid=$!
for _ in $(seq 1200); do grep -q "SGFX DONE" "$H/log.txt" 2>/dev/null && break; kill -0 $pid 2>/dev/null || break; sleep 0.5; done
read -r BX BY < <(grep -o "SGFX BASE [0-9]* [0-9]*" "$H/log.txt" | head -1 | cut -d" " -f3,4)
TILES=()
for T in "$@"; do DX=${T%,*}; DY=${T#*,}; TILES+=($(( (BY + DY) * (1 << ${MAPX:-8}) + BX + DX ))); done
TILES+=($(grep -o "SGFX SHOT [0-9]*" "$H/log.txt" | cut -d" " -f3))
W=${WAIT:-2}
for k in $(seq 1 "$W"); do printf 'schedule on-next-calendar-month scripts/d%d.scr\n' "$((k+1))" > "$H/scripts/d$k.scr"; done
printf 'schedule on-next-calendar-month scripts/s1.scr\n' > "$H/scripts/d$((W+1)).scr"
i=1
for TILE in "${TILES[@]}"; do
    printf 'scrollto instant %s\nschedule on-next-calendar-month scripts/t%d.scr\n' "$TILE" "$i" > "$H/scripts/s$i.scr"
    printf 'screenshot shot%d-1x\nscreenshot big shot%d-4x\nschedule on-next-calendar-month scripts/s%d.scr\n' "$i" "$i" "$((i+1))" > "$H/scripts/t$i.scr"
    i=$((i+1))
done
printf 'quit\n' > "$H/scripts/s$i.scr"
printf 'schedule on-next-calendar-month scripts/d1.scr\n' > "$H/scripts/wait.scr"
wait $pid
cp "$H/log.txt" "$OUT-log.txt"; grep -E "SGFX|Warning|rror" "$H/log.txt" | head -40
for f in "$H"/screenshot/shot*.png; do [ -e "$f" ] && cp "$f" "$OUT-$(basename "$f" .png | sed 's/shot//').png"; done
ls "$OUT"-* 2>/dev/null
