#!/bin/bash
# mono_portals.sh BUNDLE_DIR OUTPREFIX   (env CLIMATE=arctic|tropic|temperate, BLITTER, SNOWCOV %, DESERT %)
# The monorail / maglev tunnel portals (and a level crossing two tiles in front of each) in game: a hilly random map, tunnels built by monoai/portals.nut
# at natural sites on plain and on snow / desert ground along both axes, a 1x and a 4x screenshot of
# each (a calendar month apart: about a minute each): OUTPREFIX-<rt 2 mono|3 maglev>-<snow|plain>-<axis>-<a|b>-<1x|4x>.png (a, b: the two ends).
set -u
SET_DIR=$(realpath "$1"); OUT=$(realpath -m "$2")
HERE=$(cd "$(dirname "$0")" && pwd)
OTTD=${OTTD:-$HOME/.local/opt/openttd-16.0-linux-generic-amd64/openttd}
H=$(mktemp -d); pid=; trap '[ -n "$pid" ] && kill -9 $pid 2>/dev/null; rm -rf "$H"' EXIT
mkdir -p "$H/baseset" "$H/scripts" "$H/ai/SgfxMono"
ln -s "$SET_DIR" "$H/baseset/sovietgfx"
cp "$HERE/monoai/info.nut" "$H/ai/SgfxMono/"; cp "$HERE/monoai/portals.nut" "$H/ai/SgfxMono/main.nut"
cat > "$H/openttd.cfg" <<CFG
[game_creation]
landscape = ${CLIMATE:-arctic}
snow_coverage = ${SNOWCOV:-50}
desert_coverage = ${DESERT:-50}
starting_year = 2030
map_x = 8
map_y = 8
land_generator = 1
generation_seed = 12345
tree_placer = 0
[difficulty]
number_towns = 1
terrain_type = ${TERRAIN:-3}
quantity_sea_lakes = 0
max_loan = 2000000000
infinite_money = true
max_no_competitors = 0
[gui]
zoom_min = 0
errmsg_duration = 0
[misc]
screenshot_format = png
CFG
printf 'start_ai SgfxMono\nunpause\nschedule on-next-calendar-month scripts/wait.scr\n' > "$H/scripts/game_start.scr"
printf 'schedule on-next-calendar-month scripts/wait.scr\n' > "$H/scripts/wait.scr"
cd "$H"
SDL_VIDEODRIVER=offscreen SDL_AUDIODRIVER=dummy XDG_DATA_HOME=$H XDG_CONFIG_HOME=$H HOME=$H \
    nice -n 10 "$OTTD" -c "$H/openttd.cfg" -I SovietGFX -s null -m null -v sdl -r 1280x800 \
    -b "${BLITTER:-32bpp-optimized}" -G 12345 -g -d script=4 > "$H/log.txt" 2>&1 &
pid=$!
for _ in $(seq 240); do grep -q "SGFX DONE" "$H/log.txt" && break; kill -0 $pid 2>/dev/null || break; sleep 0.5; done
grep -h "PORTAL\|no site" "$H/log.txt" | sed 's/.*\] //'
i=0; names=()
while read -r _ rt snow axis x y ex ey; do
    for e in "a $x $y" "b $ex $ey"; do
        read -r l tx ty <<< "$e"
        names[i]="$rt-$snow-$axis-$l"
        # a scroll only takes effect after its script: take this one's shots at the next change of month
        printf 'scrollto instant %s\nschedule on-next-calendar-month scripts/s%d.scr\n' $((ty * 256 + tx)) $((i+1)) >> "$H/scripts/s$i.scr"
        printf 'screenshot shot%d-1x\nscreenshot big shot%d-4x\n' $i $i > "$H/scripts/s$((i+1)).scr"
        i=$((i+1))
    done
done < <(grep -o "PORTAL.*" "$H/log.txt")
printf 'screenshot last\n' >> "$H/scripts/s$i.scr"
cp "$H/scripts/s0.scr" "$H/scripts/wait.scr"       # runs at the next change of month
for _ in $(seq 2400); do [ -s "$H/screenshot/last.png" ] && break; kill -0 $pid 2>/dev/null || break; sleep 0.5; done
sleep 1; kill -9 $pid 2>/dev/null; wait $pid 2>/dev/null
for k in "${!names[@]}"; do for z in 1x 4x; do [ -s "$H/screenshot/shot$k-$z.png" ] && cp "$H/screenshot/shot$k-$z.png" "$OUT-${names[k]}-$z.png"; done; done
ls "$OUT"-* 2>/dev/null | wc -l
