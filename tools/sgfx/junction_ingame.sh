#!/bin/bash
# junction_ingame.sh BASESET_DIR OUT_PREFIX [CLIMATE] [YEAR]
# Starts the JunctionTest AI (tools/sgfx/junction_ai: all 63 flat track-bit combinations, electrified
# and plain, real double-track crossings, crossovers, scissors, half-tile foundations) on a 128 x 128
# map and takes, for each spot, a 4x shot (OUT_PREFIX-<spot>-big.png, 32bpp, 5120 x 3200) and a 1x
# shot (OUT_PREFIX-<spot>.png). CLIMATE: temperate (default), arctic (snow line lowered, the yard
# lies on snow) or tropic.
set -u
SET_DIR=$(realpath "$1"); OUT=$(realpath -m "$2"); CLIMATE=${3:-temperate}; YEAR=${4:-1990}
HERE=$(dirname "$(realpath "$0")")
OTTD=${OTTD:-$HOME/.local/opt/openttd-16.0-linux-generic-amd64/openttd}
H=$(mktemp -d); trap 'rm -rf "$H"' EXIT
mkdir -p "$H/baseset" "$H/scripts" "$H/ai"
ln -s "$SET_DIR" "$H/baseset/$(basename "$SET_DIR")"
cp -r "$HERE/junction_ai" "$H/ai/JunctionTest"
cat > "$H/openttd.cfg" <<CFG
[game_creation]
starting_year = $YEAR
map_x = 7
map_y = 7
land_generator = 1
landscape = $CLIMATE
snow_line_height = 2
town_name = russian
[difficulty]
number_towns = 1
terrain_type = 0
quantity_sea_lakes = 0
industry_density = 0
max_no_competitors = 1
infinite_money = true
[gui]
errmsg_duration = 0
[construction]
build_on_slopes = true
[economy]
larger_towns = 1
initial_city_size = 6
town_layout = 2
[misc]
screenshot_format = png
CFG
SPOTS="c1:9,24 c4:8,43 a:7,7 b:25,7 c2:41,24 c3:24,38 c5:30,37 d:7,52"
# the AI takes a while to clear and level its yard: wait.scr loops monthly until it is done
printf 'unpause\nstart_ai JunctionTest\nschedule on-next-calendar-month scripts/wait.scr\n' > "$H/scripts/game_start.scr"
printf 'schedule on-next-calendar-month scripts/wait.scr\n' > "$H/scripts/wait.scr"
cd "$H"
SDL_VIDEODRIVER=offscreen SDL_AUDIODRIVER=dummy XDG_DATA_HOME=$H XDG_CONFIG_HOME=$H HOME=$H \
    "$OTTD" -c "$H/openttd.cfg" -I "$(grep -h -m1 '^name' "$SET_DIR"/*.obg | sed 's/^name *= *//')" -S "No Sound" -M "No Music" -s null -m null -v sdl -r 1280x800 -d script=5 \
    -b 32bpp-optimized -G 4242 -g > "$H/log.txt" 2>&1 &
pid=$!
for _ in $(seq 3600); do grep -q "JNCT done" "$H/log.txt" 2>/dev/null && break; kill -0 $pid 2>/dev/null || break; sleep 0.5; done
read -r BX BY < <(grep -o "JNCT BASE [0-9]* [0-9]*" "$H/log.txt" | head -1 | cut -d" " -f3,4)
i=0
for s in $SPOTS; do
    name=${s%%:*}; xy=${s#*:}; t=$(( (BY + ${xy#*,}) * 128 + BX + ${xy%,*} ))
    printf 'scrollto instant %s\nschedule on-next-calendar-month scripts/t%d.scr\n' "$t" "$i" > "$H/scripts/s$i.scr"
    printf 'screenshot viewport %s\nscreenshot big %s-big\nschedule on-next-calendar-month scripts/s%d.scr\n' "$name" "$name" "$((i+1))" > "$H/scripts/t$i.scr"
    i=$((i+1))
done
printf 'screenshot big done\n' > "$H/scripts/s$i.scr"
# two more months (fences grow along the track), then the shots
printf 'schedule on-next-calendar-month scripts/w2.scr\n' > "$H/scripts/w1.scr"
printf 'schedule on-next-calendar-month scripts/s0.scr\n' > "$H/scripts/w2.scr"
printf 'schedule on-next-calendar-month scripts/w1.scr\n' > "$H/scripts/wait.scr"
f=$H/screenshot/done.png
for _ in $(seq 2400); do
    if [ -s "$f" ]; then s1=$(stat -c %s "$f"); sleep 2; [ "$(stat -c %s "$f")" = "$s1" ] && break; fi
    kill -0 $pid 2>/dev/null || break
    sleep 0.5
done
kill -9 $pid 2>/dev/null; wait $pid 2>/dev/null
grep -i -e "dbg: \[script\]" -e error -e warning "$H/log.txt" | grep -v "bits .*: ERR_ALREADY_BUILT" | tail -30
for s in $SPOTS; do n=${s%%:*}; cp "$H/screenshot/$n-big.png" "$OUT-$n-big.png" 2>/dev/null; cp "$H/screenshot/$n.png" "$OUT-$n.png" 2>/dev/null; done
cp "$H/log.txt" "$OUT-log.txt"; ls "$OUT"-*
