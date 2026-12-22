#!/bin/bash
# fx_ingame.sh (env LANDSCAPE=temperate|arctic|tropic, SHOTS=6) BASESET_DIR GRAPHICS_SET_NAME OUTPREFIX YEAR SEED TILE
# Like climate_ingame_ind.sh with a TILE, but takes SHOTS fully zoomed-in 32bpp shots of TILE, one per game
# month (OUTPREFIX-1.png ...), so short-lived effects (smoke, sparks) get caught at least once.
set -u
SET_DIR=$(realpath "$1"); NAME=$2; OUT=$(realpath -m "$3"); YEAR=$4; SEED=$5; TILE=$6; SHOTS=${SHOTS:-6}
OTTD=${OTTD:-$HOME/.local/opt/openttd-16.0-linux-generic-amd64/openttd}
H=$(mktemp -d); trap 'rm -rf "$H"' EXIT
mkdir -p "$H/baseset" "$H/scripts" "$H/game"
cp -r "$(dirname "$(realpath "$0")")/showcase_gs" "$H/game/showcase"
ln -s "$SET_DIR" "$H/baseset/$(basename "$SET_DIR")"
cat > "$H/openttd.cfg" <<CFG
[game_creation]
starting_year = $YEAR
landscape = ${LANDSCAPE:-temperate}
snow_line_height = ${SNOWLINE:-4}
variety = 0
map_x = 7
map_y = 7
land_generator = 1
generation_seed = $SEED
town_name = russian
[difficulty]
number_towns = 1
terrain_type = ${TERRAIN:-0}
quantity_sea_lakes = 0
[economy]
larger_towns = 1
initial_city_size = 6
town_layout = 2
[misc]
screenshot_format = png
[game_scripts]
IndustryShowcase =
CFG
BLIT=32bpp-optimized
for k in $(seq "$SHOTS"); do
    nxt=""; [ "$k" -lt "$SHOTS" ] && nxt="schedule on-next-calendar-month scripts/s$((k + 1)).scr"
    printf 'screenshot big s%s\n%s\n' "$k" "$nxt" > "$H/scripts/s$k.scr"
done
printf 'unpause\nscrollto instant %s\nschedule on-next-calendar-month scripts/s1.scr\n' "$TILE" > "$H/scripts/game_start.scr"
cd "$H"
SDL_VIDEODRIVER=offscreen SDL_AUDIODRIVER=dummy XDG_DATA_HOME=$H XDG_CONFIG_HOME=$H HOME=$H \
    "$OTTD" -c "$H/openttd.cfg" -I "$NAME" -S "No Sound" -M "No Music" -s null -m null -v sdl -r 1280x800 \
    -b $BLIT -G "$SEED" -d script=4 -g > "$H/log.txt" 2>&1 &
pid=$!
f=$H/screenshot/s$SHOTS.png
for _ in $(seq 900); do
    if [ -s "$f" ]; then s1=$(stat -c %s "$f"); sleep 1; [ "$(stat -c %s "$f")" = "$s1" ] && break; fi
    kill -0 $pid 2>/dev/null || break
    sleep 0.5
done
kill -9 $pid 2>/dev/null; wait $pid 2>/dev/null
if [ ! -s "$f" ]; then echo "no screenshot; log:"; grep -i -e error -e fatal -e "not found" "$H/log.txt" | tail -20; exit 1; fi
for k in $(seq "$SHOTS"); do cp "$H/screenshot/s$k.png" "$OUT-$k.png" 2>/dev/null && echo "saved $OUT-$k.png"; done
grep -E "PLACED|FAILED" "$H/log.txt" | sed 's/.*\(PLACED\|FAILED\)/\1/' > "$OUT.log"
