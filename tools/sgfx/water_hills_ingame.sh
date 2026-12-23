#!/bin/bash
# water_ingame.sh (env TERRAIN=0..4 hilliness, VARIETY=0..5: hilly maps for river rapids) BASESET_DIR OUT_PREFIX TILE [SEED] [ZOOMS]
# Water animation check: a map with sea, lakes and rivers; centred on TILE (index y*128+x), for each zoom
# level in ZOOMS (default "0 1 2 3 4 5": 4x in .. 8x out) two "screenshot viewport" a month apart (the
# palette animation is in another state), OUT_PREFIX-z<L>a.png / -z<L>b.png. TILE=minimap only writes
# OUT_PREFIX-minimap.png (one tile per pixel) to pick a tile. Compare with water_diff.py.
# Env: BLITTER (default 32bpp-anim; 8bpp-optimized for the 8bpp sprites), CLIMATE (temperate, arctic,
# tropic: the climate grfs' water), SHOT (default "viewport"; "normal" renders a fresh frame), FLICKER=1
# (also OUT_PREFIX-nm<L>.png, a full render of the same area, zoom and tick as z<L>a: link vp<L> to z<L>a
# and run flicker_diff.py; use BLITTER=32bpp-optimized, which does not animate the palette, and give ONE
# zoom level in ZOOMS, 0..2 only: OpenTTD caps zoom_min at normal, so out levels have no fresh render).
set -u
SET_DIR=$(realpath "$1"); OUT=$(realpath -m "$2"); TILE=$3; SEED=${4:-4242}; ZOOMS=${5:-0 1 2 3 4 5}
HERE=$(dirname "$(realpath "$0")")
OTTD=${OTTD:-$HOME/.local/opt/openttd-16.0-linux-generic-amd64/openttd}
H=$(mktemp -d); trap 'rm -rf "$H"' EXIT
ZMIN=0
# FLICKER=1: the full render is "screenshot big" (the main viewport's area drawn afresh at zoom_min), so
# zoom_min is set to the (single) zoom level in ZOOMS to compare it with the screen buffer at that level
if [ "${FLICKER:-0}" = 1 ]; then set -- $ZOOMS; ZMIN=$1; fi
mkdir -p "$H/baseset" "$H/scripts"
ln -s "$SET_DIR" "$H/baseset/$(basename "$SET_DIR")"
SETNAME=$(grep -h -m1 '^name' "$SET_DIR"/*.obg | sed 's/^name *= *//')
cat > "$H/openttd.cfg" <<CFG
[game_creation]
landscape = ${CLIMATE:-temperate}
starting_year = 1950
map_x = 7
map_y = 7
land_generator = 1
amount_of_rivers = 3
town_name = english
variety = ${VARIETY:-0}
[difficulty]
number_towns = 1
terrain_type = ${TERRAIN:-0}
quantity_sea_lakes = 4
max_no_competitors = 0
[gui]
zoom_min = $ZMIN
zoom_max = 5
errmsg_duration = 0
[misc]
screenshot_format = png
CFG
if [ "$TILE" = minimap ]; then
    printf 'screenshot minimap mm\n' > "$H/scripts/game_start.scr"
    f=$H/screenshot/mm.png
else
    # the pairs start on 1 March: a pair from 1 February to 1 March (28 days) caught the palette animation
    # in the same state twice (no change at all), the 30 / 31 day months do not
    printf 'unpause\nscrollto instant %s\nschedule on-next-calendar-month scripts/w0.scr\n' "$TILE" > "$H/scripts/game_start.scr"
    printf 'schedule on-next-calendar-month scripts/s0.scr\n' > "$H/scripts/w0.scr"
    i=0   # "screenshot viewport" is deferred to the next redraw: one per script, so a and b in separate months
    for L in $ZOOMS; do
        printf 'zoomto %s\nscreenshot %s z%sa\n' "$L" "${SHOT:-viewport}" "$L" > "$H/scripts/s$i.scr"
        # FLICKER=1: a full render of the same tick too (vs the screen buffer: flicker_diff.py PREFIX)
        [ "${FLICKER:-0}" = 1 ] && printf 'screenshot big nm%s\n' "$L" >> "$H/scripts/s$i.scr"
        printf 'schedule on-next-calendar-month scripts/s%d.scr\n' $((i+1)) >> "$H/scripts/s$i.scr"
        printf 'screenshot %s z%sb\nschedule on-next-calendar-month scripts/s%d.scr\n' "${SHOT:-viewport}" "$L" $((i+2)) > "$H/scripts/s$((i+1)).scr"
        i=$((i+2))
    done
    f=$H/screenshot/z${L}b.png
fi
cd "$H"
SDL_VIDEODRIVER=offscreen SDL_AUDIODRIVER=dummy XDG_DATA_HOME=$H XDG_CONFIG_HOME=$H HOME=$H \
    "$OTTD" -c "$H/openttd.cfg" -I "$SETNAME" -S "No Sound" -M "No Music" -s null -m null -v sdl -r 1280x800 \
    -b "${BLITTER:-32bpp-anim}" -G "$SEED" -g > "$H/log.txt" 2>&1 &
pid=$!
for _ in $(seq 2400); do
    if [ -s "$f" ]; then sleep 2; break; fi
    kill -0 $pid 2>/dev/null || break
    sleep 0.5
done
kill -9 $pid 2>/dev/null; wait $pid 2>/dev/null
for g in "$H"/screenshot/*.png; do [ -e "$g" ] && cp "$g" "$OUT-$(basename "$g")"; done
ls "$OUT"-* || tail -20 "$H/log.txt"
