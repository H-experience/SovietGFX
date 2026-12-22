#!/bin/bash
# climate_infra_ingame.sh BASESET_DIR OUT_PREFIX [YEAR] [SEED]: infra_ingame.sh in another climate.
# env LANDSCAPE=arctic|tropic (default arctic), SNOWCOV / DESERTCOV (default 0 / 0: no snow, no desert;
# 100 / 100: the yard on snow / desert), RAISE (levels to lift the yard by first, default 0).
# Like ingame.sh, but starts the InfraTest AI (tools/sgfx/infra_ai), which builds a yard with
# every track, road, depot, stop, station and signal piece at tile (40, 30), waits four months
# and takes OUT_PREFIX-big.png (fully zoomed in on the yard, 32bpp) and OUT_PREFIX-giant.png.
set -u
SET_DIR=$(realpath "$1"); OUT=$(realpath -m "$2"); YEAR=${3:-1985}; SEED=${4:-12345}
HERE=$(dirname "$(realpath "$0")")
OTTD=${OTTD:-$HOME/.local/opt/openttd-16.0-linux-generic-amd64/openttd}
TILE=${TILE:-$((44 * 128 + 52))}
H=$(mktemp -d); trap 'rm -rf "$H"' EXIT
mkdir -p "$H/baseset" "$H/scripts" "$H/ai"
ln -s "$SET_DIR" "$H/baseset/$(basename "$SET_DIR")"
cp -r "$HERE/infra_ai" "$H/ai/InfraTest"
# RAISE=N: lift the yard N levels first (LevelTiles levels to its first tile), e.g. above the snow line
if [ "${RAISE:-0}" -gt 0 ]; then
    sed -i "s|\tchk(AITile.LevelTiles(T(0, 0), T(30, 46)), \"level\");|\tfor (local i = 0; i < ${RAISE}; i++) AITile.RaiseTile(T(0, 0), AITile.SLOPE_ELEVATED);\n&|" "$H/ai/InfraTest/main.nut"
    grep -q "SLOPE_ELEVATED" "$H/ai/InfraTest/main.nut" || echo "RAISE: patch failed"
fi
cat > "$H/openttd.cfg" <<CFG
[game_creation]
starting_year = $YEAR
landscape = ${LANDSCAPE:-arctic}
snow_coverage = ${SNOWCOV:-0}
desert_coverage = ${DESERTCOV:-0}
map_x = 7
map_y = 7
land_generator = 1
generation_seed = $SEED
town_name = russian
[difficulty]
number_towns = 1
terrain_type = 0
quantity_sea_lakes = 0
max_no_competitors = 1
infinite_money = true
[economy]
larger_towns = 1
initial_city_size = 6
town_layout = 2
[misc]
screenshot_format = png
CFG
printf 'unpause\nstart_ai InfraTest\nschedule on-next-calendar-month scripts/m1.scr\n' > "$H/scripts/game_start.scr"
printf 'schedule on-next-calendar-month scripts/m1b.scr\n' > "$H/scripts/m1.scr"
printf 'schedule on-next-calendar-month scripts/m1c.scr\n' > "$H/scripts/m1b.scr"
printf 'schedule on-next-calendar-month scripts/m2.scr\n' > "$H/scripts/m1c.scr"
printf 'scrollto instant %s\nschedule on-next-calendar-month scripts/m3.scr\n' "$TILE" > "$H/scripts/m2.scr"
TILE2=${TILE2:-$((58 * 128 + 54))}
printf 'screenshot big big\nscrollto instant %s\nschedule on-next-calendar-month scripts/m4.scr\n' "$TILE2" > "$H/scripts/m3.scr"
printf 'screenshot big big2\nscreenshot giant giant\n' > "$H/scripts/m4.scr"
cd "$H"
SDL_VIDEODRIVER=offscreen SDL_AUDIODRIVER=dummy XDG_DATA_HOME=$H XDG_CONFIG_HOME=$H HOME=$H \
    "$OTTD" -c "$H/openttd.cfg" -I "$(basename "$SET_DIR" | sed 's/-.*//')" -S "No Sound" -M "No Music" -s null -m null -v sdl -r 1280x800 -d script=5 \
    -b 32bpp-optimized -G "$SEED" -g > "$H/log.txt" 2>&1 &
pid=$!
f=$H/screenshot/giant.png
for _ in $(seq 2400); do
    if [ -s "$f" ]; then s1=$(stat -c %s "$f"); sleep 2; [ "$(stat -c %s "$f")" = "$s1" ] && break; fi
    kill -0 $pid 2>/dev/null || break
    sleep 0.5
done
kill -9 $pid 2>/dev/null; wait $pid 2>/dev/null
grep -i -e "dbg: \[script\]" -e error -e warning "$H/log.txt" | tail -40
if [ ! -s "$f" ]; then echo "no screenshot"; tail -20 "$H/log.txt"; exit 1; fi
cp "$H/screenshot/big.png" "$OUT-big.png"; cp "$H/screenshot/big2.png" "$OUT-big2.png"; cp "$f" "$OUT-giant.png"; cp "$H/log.txt" "$OUT-log.txt"; echo "saved $OUT-big.png $OUT-giant.png"
