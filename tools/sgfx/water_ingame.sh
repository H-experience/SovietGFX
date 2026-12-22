#!/bin/bash
# water_ingame.sh BASESET_DIR OUT_PREFIX TILE [SEED] [ZOOMS]
# Water animation check: a map with sea, lakes and rivers; centred on TILE (index y*128+x), for each zoom
# level in ZOOMS (default "0 1 2 3 4 5": 4x in .. 8x out) two "screenshot viewport" a month apart (the
# palette animation is in another state), OUT_PREFIX-z<L>a.png / -z<L>b.png. TILE=minimap only writes
# OUT_PREFIX-minimap.png (one tile per pixel) to pick a tile. Compare with water_diff.py.
set -u
SET_DIR=$(realpath "$1"); OUT=$(realpath -m "$2"); TILE=$3; SEED=${4:-4242}; ZOOMS=${5:-0 1 2 3 4 5}
HERE=$(dirname "$(realpath "$0")")
OTTD=${OTTD:-$HOME/.local/opt/openttd-16.0-linux-generic-amd64/openttd}
H=$(mktemp -d); trap 'rm -rf "$H"' EXIT
mkdir -p "$H/baseset" "$H/scripts"
ln -s "$SET_DIR" "$H/baseset/$(basename "$SET_DIR")"
SETNAME=$(grep -h -m1 '^name' "$SET_DIR"/*.obg | sed 's/^name *= *//')
cat > "$H/openttd.cfg" <<CFG
[game_creation]
starting_year = 1950
map_x = 7
map_y = 7
land_generator = 1
amount_of_rivers = 3
town_name = english
variety = 0
[difficulty]
number_towns = 1
terrain_type = 0
quantity_sea_lakes = 4
max_no_competitors = 0
[gui]
zoom_min = 0
zoom_max = 5
errmsg_duration = 0
[misc]
screenshot_format = png
CFG
if [ "$TILE" = minimap ]; then
    printf 'screenshot minimap mm\n' > "$H/scripts/game_start.scr"
    f=$H/screenshot/mm.png
else
    printf 'unpause\nscrollto instant %s\nschedule on-next-calendar-month scripts/s0.scr\n' "$TILE" > "$H/scripts/game_start.scr"
    i=0   # "screenshot viewport" is deferred to the next redraw: one per script, so a and b in separate months
    for L in $ZOOMS; do
        printf 'zoomto %s\nscreenshot viewport z%sa\nschedule on-next-calendar-month scripts/s%d.scr\n' "$L" "$L" $((i+1)) > "$H/scripts/s$i.scr"
        printf 'screenshot viewport z%sb\nschedule on-next-calendar-month scripts/s%d.scr\n' "$L" $((i+2)) > "$H/scripts/s$((i+1)).scr"
        i=$((i+2))
    done
    f=$H/screenshot/z${L}b.png
fi
cd "$H"
SDL_VIDEODRIVER=offscreen SDL_AUDIODRIVER=dummy XDG_DATA_HOME=$H XDG_CONFIG_HOME=$H HOME=$H \
    "$OTTD" -c "$H/openttd.cfg" -I "$SETNAME" -S "No Sound" -M "No Music" -s null -m null -v sdl -r 1280x800 \
    -b 32bpp-anim -G "$SEED" -g > "$H/log.txt" 2>&1 &
pid=$!
for _ in $(seq 2400); do
    if [ -s "$f" ]; then sleep 2; break; fi
    kill -0 $pid 2>/dev/null || break
    sleep 0.5
done
kill -9 $pid 2>/dev/null; wait $pid 2>/dev/null
for g in "$H"/screenshot/*.png; do [ -e "$g" ] && cp "$g" "$OUT-$(basename "$g")"; done
ls "$OUT"-* || tail -20 "$H/log.txt"
