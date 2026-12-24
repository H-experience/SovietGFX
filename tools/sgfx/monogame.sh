#!/bin/bash
# (monogame.sh: railgame.sh with the monorail / maglev test yard AI tools/sgfx/monoai and the env vars
# BLITTER=8bpp-optimized|32bpp-optimized, CLIMATE=temperate|arctic|tropic, SNOWLINE=height, DESERT=%)
# monogame.sh BUNDLE_DIR OUTPREFIX YEAR PLANFILE DX,DY [DX,DY ...]
# Like ingame.sh, but the SgfxMono test AI (tools/sgfx/monoai) first lays the loops and trains given
# in PLANFILE (Squirrel: PLAN <- [ ["rail", dx, dy, L, m, railtype_index, [[loco, wagon, ...], ...]],
# ["water", dx, dy, w, h, [ship, ...]], ["air", dx, dy, [aircraft, ...]], ... ];
# dx/dy relative to a base corner away from the town). Then, a month apart, for each TILE a 1x
# "screenshot" (OUTPREFIX-N-1x.png) and a 4x "screenshot big" (OUTPREFIX-N-4x.png) centred on each
# DX,DY (tiles from the same base corner; the AI logs the corner it picked, the shot scripts are
# written as soon as it has).
set -u
SET_DIR=$(realpath "$1"); OUT=$(realpath -m "$2"); YEAR=$3; PLAN=$(realpath "$4"); shift 4
HERE=$(dirname "$(realpath "$0")")
OTTD=${OTTD:-$HOME/.local/opt/openttd-16.0-linux-generic-amd64/openttd}
H=$(mktemp -d); trap 'rm -rf "$H"' EXIT
mkdir -p "$H/baseset" "$H/scripts" "$H/ai/SgfxMono"
ln -s "$SET_DIR" "$H/baseset/$(basename "$SET_DIR")"
cp "$HERE/monoai/info.nut" "$H/ai/SgfxMono/"
{ cat "$PLAN"; cat "$HERE/monoai/main.nut.in"; } > "$H/ai/SgfxMono/main.nut"
cat > "$H/openttd.cfg" <<CFG
[game_creation]
landscape = ${CLIMATE:-temperate}
snow_line_height = ${SNOWLINE:-15}
desert_coverage = ${DESERT:-50}
starting_year = $YEAR
map_x = ${MAPX:-7}
map_y = ${MAPX:-7}
land_generator = 1
generation_seed = 12345
town_name = russian
[difficulty]
number_towns = 1
town_council_tolerance = 2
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
[station]
never_expire_airports = true
[pf]
forbid_90_deg = false
[gui]
zoom_min = 0
[misc]
screenshot_format = png
CFG
printf 'start_ai SgfxMono\nunpause\nschedule on-next-calendar-month scripts/s0.scr\n' > "$H/scripts/game_start.scr"
printf 'schedule on-next-calendar-month scripts/s1.scr\n' > "$H/scripts/s0.scr"
cd "$H"
SDL_VIDEODRIVER=offscreen SDL_AUDIODRIVER=dummy XDG_DATA_HOME=$H XDG_CONFIG_HOME=$H HOME=$H \
    timeout 1800 "$OTTD" -c "$H/openttd.cfg" -I SovietGFX -S "No Sound" -M "No Music" -s null -m null -v sdl -r 1280x800 \
    -b ${BLITTER:-32bpp-optimized} -G 12345 -g -d script=4 > "$H/log.txt" 2>&1 &
pid=$!
for _ in $(seq 120); do grep -q "SGFX BASE" "$H/log.txt" 2>/dev/null && break; sleep 0.5; done
read -r BX BY < <(grep -o "SGFX BASE [0-9]* [0-9]*" "$H/log.txt" | head -1 | cut -d" " -f3,4)
i=1
for T in "$@"; do
    DX=${T%,*}; DY=${T#*,}
    TILE=$(( (BY + DY) * (1 << ${MAPX:-7}) + BX + DX ))
    printf 'scrollto instant %s\nschedule on-next-calendar-month scripts/t%d.scr\n' "$TILE" "$i" > "$H/scripts/s$i.scr"
    printf 'screenshot shot%d-1x\nscreenshot big shot%d-4x\nschedule on-next-calendar-month scripts/s%d.scr\n' "$i" "$i" "$((i+1))" > "$H/scripts/t$i.scr"
    i=$((i+1))
done
printf 'quit\n' > "$H/scripts/s$i.scr"
wait $pid
cp "$H/log.txt" "$OUT-log.txt"; grep -E "script" "$H/log.txt" | head -30
for f in "$H"/screenshot/shot*.png; do [ -e "$f" ] && cp "$f" "$OUT-$(basename "$f" .png | sed 's/shot//').png"; done
ls "$OUT"-* 2>/dev/null
