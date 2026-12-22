#!/bin/bash
# signal_ingame.sh BASESET_DIR OUT_PREFIX [SIDE] [SEMAPHORES]
# Starts the SignalTest AI (tools/sgfx/signal_ai: a signal in each of the 12 track directions for the
# block, one-way path, entry and two-way path types) and takes a 1x shot (OUT_PREFIX-<type>.png) and a
# 4x shot (OUT_PREFIX-<type>-big.png) of each type's area. SIDE: right (default) or left
# (construction.train_signal_side); SEMAPHORES=1 builds semaphores. Works with any base set
# (compare with OpenGFX: ~/GameDev/SovietGFX/qa/mp/opengfx).
set -u
SET_DIR=$(realpath "$1"); OUT=$(realpath -m "$2"); SIDE=${3:-right}; SEM=${4:-0}; YEAR=1990
SIDEV=$([ "$SIDE" = left ] && echo 0 || echo 2); ROADV=$([ "$SIDE" = left ] && echo left || echo right)
SEMB=$([ "$SEM" = 1 ] && echo 2100 || echo 1950)
HERE=$(dirname "$(realpath "$0")")
OTTD=${OTTD:-$HOME/.local/opt/openttd-16.0-linux-generic-amd64/openttd}
H=$(mktemp -d); trap 'rm -rf "$H"' EXIT
mkdir -p "$H/baseset" "$H/scripts" "$H/ai"
ln -s "$SET_DIR" "$H/baseset/$(basename "$SET_DIR")"
cp -r "$HERE/signal_ai" "$H/ai/SignalTest"
cat > "$H/openttd.cfg" <<CFG
[game_creation]
starting_year = $YEAR
map_x = 7
map_y = 7
land_generator = 1
landscape = temperate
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
semaphore_build_before = $SEMB
[vehicle]
road_side = $ROADV
[construction]
build_on_slopes = true
train_signal_side = $SIDEV
[economy]
larger_towns = 1
initial_city_size = 6
town_layout = 2
[misc]
screenshot_format = png
CFG
SPOTS="block:8,6 pbs1:28,6 entry:8,21 pbs:28,21"
# the AI takes a while to clear and level its yard: wait.scr loops monthly until it is done
printf 'unpause\nstart_ai SignalTest\nschedule on-next-calendar-month scripts/wait.scr\n' > "$H/scripts/game_start.scr"
printf 'schedule on-next-calendar-month scripts/wait.scr\n' > "$H/scripts/wait.scr"
cd "$H"
SDL_VIDEODRIVER=offscreen SDL_AUDIODRIVER=dummy XDG_DATA_HOME=$H XDG_CONFIG_HOME=$H HOME=$H \
    "$OTTD" -c "$H/openttd.cfg" -I "$(grep -h -m1 '^name' "$SET_DIR"/*.obg | sed 's/^name *= *//')" -S "No Sound" -M "No Music" -s null -m null -v sdl -r 1280x800 -d script=5 \
    -b 32bpp-optimized -G 4242 -g > "$H/log.txt" 2>&1 &
pid=$!
for _ in $(seq 3600); do grep -q "SIGT done" "$H/log.txt" 2>/dev/null && break; kill -0 $pid 2>/dev/null || break; sleep 0.5; done
read -r BX BY < <(grep -o "SIGT BASE [0-9]* [0-9]*" "$H/log.txt" | head -1 | cut -d" " -f3,4)
i=0
for s in $SPOTS; do
    name=${s%%:*}; xy=${s#*:}; t=$(( (BY + ${xy#*,}) * 128 + BX + ${xy%,*} ))
    printf 'scrollto instant %s\nschedule on-next-calendar-month scripts/t%d.scr\n' "$t" "$i" > "$H/scripts/s$i.scr"
    printf 'screenshot viewport %s\nscreenshot big %s-big\nschedule on-next-calendar-month scripts/s%d.scr\n' "$name" "$name" "$((i+1))" > "$H/scripts/t$i.scr"
    i=$((i+1))
done
printf 'screenshot big done\n' > "$H/scripts/s$i.scr"
# two more months, then the shots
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
