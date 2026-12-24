#!/bin/bash
# checksave.sh OUTDIR [rail|industry|town[:temperate|arctic|tropic] ...] - make savegames for checking the set by eye in the game.
# Without names: rail, and industry and town in all three landscapes (7 saves, built side by side; about 10 minutes).
#   rail      monorail and maglev (temperate, 2030): loops with trains, all 63 junctions, connected next to not connected
#   industry  every industry of the landscape and all airports
#   town      a big town and villages with every kind of house, parks, statues
# Prints where things are ("SGFX ..." lines with tile coordinates) into OUTDIR/NAME.log. Built with OpenGFX (OPENGFX in sgfx.env):
# a savegame stores no graphics, so every set can be compared in the same save (saveshot.sh photographs places in it).
# The builders are game scripts in tools/sgfx/checksave/.
. "$(dirname "$(realpath "$0")")/env.sh"
set -u
[ $# -ge 1 ] || { "$0" --help; exit 2; }
[ -e "${OPENGFX:-}" ] || { echo "set OPENGFX in sgfx.env to an OpenGFX folder or tar" >&2; exit 1; }
OUT=$(realpath -m "$1"); shift; mkdir -p "$OUT"
[ $# -gt 0 ] || set -- rail {industry,town}:{temperate,arctic,tropic}
T=$(mktemp -d); trap 'kill -9 $(cat "$T"/*.pid 2>/dev/null) 2>/dev/null; rm -rf "$T"' EXIT
one() {
    local what=${1%%:*} land=temperate year=2005 gs months=2 terrain=0 snow=100 name; [[ $1 != *:* ]] || land=${1#*:}
    case $what in rail) gs=CheckRail; year=2030; months=3;; industry) gs=CheckInd;; town) gs=CheckTown; months=4;; *) echo "unknown: $1" >&2; return 2;; esac
    case $land in temperate|tropic) ;; arctic) [ $what != industry ] || { terrain=2; snow=20; };; *) echo "unknown landscape: $1" >&2; return 2;; esac
    name=${what}_$land; local h=$T/$name; mkdir -p "$h"/{baseset,scripts,game}
    ln -s "$(realpath "$OPENGFX")" "$h/baseset/$(basename "$OPENGFX")"; cp -r "$ROOT/tools/sgfx/checksave/$gs" "$h/game/$gs"
    cat > "$h/openttd.cfg" <<CFG
[game_creation]
starting_year = $year
landscape = $land
map_x = 8
map_y = 8
land_generator = 1
town_name = russian
snow_coverage = $snow
variety = 0
custom_town_number = 1
oil_refinery_limit = 128
desert_coverage = 50
[difficulty]
number_towns = 4
terrain_type = $terrain
industry_density = 0
quantity_sea_lakes = 0
max_loan = 2000000000
infinite_money = true
max_no_competitors = 0
[construction]
raw_industry_construction = 1
max_bridge_length = 64
$(for k in terraform clear tree build_object; do printf '%s_per_64k_frames = 1073741824\n%s_frame_burst = 1073741824\n' $k $k; done)
[economy]
multiple_industry_per_town = true
larger_towns = 1
initial_city_size = 6
town_layout = 2
town_growth_rate = 4
[vehicle]
never_expire_vehicles = true
plane_crashes = 0
[station]
never_expire_airports = true
station_spread = 64
[pf]
forbid_90_deg = false
[gui]
errmsg_duration = 0
[game_scripts]
$gs =
CFG
    printf 'unpause\nschedule on-next-calendar-month scripts/s0.scr\n' > "$h/scripts/game_start.scr"
    printf 'schedule on-next-calendar-month scripts/s0.scr\n' > "$h/scripts/s0.scr"
    (cd "$h" && SDL_VIDEODRIVER=offscreen SDL_AUDIODRIVER=dummy XDG_DATA_HOME=$h XDG_CONFIG_HOME=$h HOME=$h \
        exec "$OTTD" -c "$h/openttd.cfg" -I OpenGFX -s null -m null -v sdl -r 640x480 -b 8bpp-optimized -G 12345 -g -d script=4 > "$h/log.txt" 2>&1) &
    local pid=$!; echo $pid > "$h.pid"
    for _ in $(seq 2400); do grep -q "SGFX DONE" "$h/log.txt" 2>/dev/null && break; kill -0 $pid 2>/dev/null || break; sleep 1; done
    # let towns finish their houses and trains spread out for some months, then save
    local k; for k in $(seq $months); do printf 'schedule on-next-calendar-month scripts/w%d.scr\n' $((k + 1)) > "$h/scripts/w$k.scr"; done
    printf 'save out\nschedule on-next-calendar-month scripts/q.scr\n' > "$h/scripts/w$months.scr"; printf 'quit\n' > "$h/scripts/q.scr"
    printf 'schedule on-next-calendar-month scripts/w1.scr\n' > "$h/scripts/s0.scr"
    for _ in $(seq 900); do kill -0 $pid 2>/dev/null || break; sleep 1; done
    grep -o "SGFX .*" "$h/log.txt" > "$OUT/$name.log"
    if grep -q "SGFX DONE" "$h/log.txt" && cp "$h/save/out.sav" "$OUT/$name.sav" 2>/dev/null; then echo "$name.sav"; else echo "FAILED $name: $(tail -2 "$h/log.txt")" >&2; return 1; fi
}
pids=(); for a in "$@"; do one "$a" & pids+=($!); done
rc=0; for p in "${pids[@]}"; do wait $p || rc=1; done; exit $rc
