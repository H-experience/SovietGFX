#!/bin/bash
# climate_ingame_ind.sh (env LANDSCAPE=arctic|tropic, SNOWLINE) BASESET_DIR GRAPHICS_SET_NAME OUT.png [YEAR] [SEED] [TILE] - like ingame.sh, plus a game script
# (showcase_gs) that builds one industry of every type round the map centre; their tiles go to OUT.png.log.
# With TILE (a tile index): 32bpp blitter, scroll there and take a "big" (fully zoomed-in) shot.
# Runs OpenTTD 16 offscreen (SDL, no window, no sound) in a throwaway data dir: a new 128x128
# map where every town is a city, takes a giant screenshot and stops. OUT.png is the full shot.
set -u
SET_DIR=$(realpath "$1"); NAME=$2; OUT=$(realpath -m "$3"); YEAR=${4:-1985}; SEED=${5:-12345}; TILE=${6:-}
OTTD=${OTTD:-$HOME/.local/opt/openttd-16.0-linux-generic-amd64/openttd}
H=$(mktemp -d); trap 'rm -rf "$H"' EXIT
mkdir -p "$H/baseset" "$H/scripts" "$H/game"
cp -r "$(dirname "$(realpath "$0")")/showcase_gs" "$H/game/showcase"
ln -s "$SET_DIR" "$H/baseset/$(basename "$SET_DIR")"
cat > "$H/openttd.cfg" <<CFG
[game_creation]
starting_year = $YEAR
landscape = ${LANDSCAPE:-arctic}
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
BLIT=8bpp-optimized
if [ -n "$TILE" ]; then
    BLIT=32bpp-optimized
    # the viewport only moves on the next frame, so the shot waits for the next game month
    printf 'screenshot big shot\n' > "$H/scripts/shot.scr"
    printf 'unpause\nscrollto instant %s\nschedule on-next-calendar-month scripts/shot.scr\n' "$TILE" > "$H/scripts/game_start.scr"
else
    printf 'screenshot giant shot\n' > "$H/scripts/shot.scr"
    printf 'unpause\nschedule on-next-calendar-month scripts/shot.scr\n' > "$H/scripts/game_start.scr"
fi
cd "$H"
SDL_VIDEODRIVER=offscreen SDL_AUDIODRIVER=dummy XDG_DATA_HOME=$H XDG_CONFIG_HOME=$H HOME=$H \
    "$OTTD" -c "$H/openttd.cfg" -I "$NAME" -S "No Sound" -M "No Music" -s null -m null -v sdl -r 1280x800 \
    -b $BLIT -G "$SEED" -d script=4 -g > "$H/log.txt" 2>&1 &
pid=$!
f=$H/screenshot/shot.png
for _ in $(seq 240); do
    if [ -s "$f" ]; then s1=$(stat -c %s "$f"); sleep 1; [ "$(stat -c %s "$f")" = "$s1" ] && break; fi
    kill -0 $pid 2>/dev/null || break
    sleep 0.5
done
kill -9 $pid 2>/dev/null; wait $pid 2>/dev/null
if [ ! -s "$f" ]; then echo "no screenshot; log:"; grep -i -e error -e fatal -e "not found" "$H/log.txt" | tail -20; exit 1; fi
cp "$f" "$OUT"; echo "saved $OUT"
grep -E "PLACED|FAILED" "$H/log.txt" | sed 's/.*\(PLACED\|FAILED\)/\1/' > "$OUT.log"; cat "$OUT.log"
