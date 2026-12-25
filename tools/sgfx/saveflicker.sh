#!/bin/bash
# saveflicker.sh BUNDLE_DIR SAVE.sav OUT_PREFIX NAME:X:Y[:ZOOM] ... - flicker test at places in a savegame, without any window.
# ZOOM: 0 = 4x, 1 = 2x, 2 = 1x (default). SHOTS=4 pairs per place, a game month apart. BLITTER=32bpp-optimized. SIZE=1920x1080.
# AI=DIR: the AI that built the save (tools/sgfx/veh_ai for its yard.sav): an idle stand-in is installed, or the game's AI window hides the view.
# Each pair is one moment twice: the screen as the player has it (built from partial redraws) and a fresh full render; where they
# differ something flickers or leaves traces. flicker_diff.py counts and marks the pixels. Good with yard.sh's yard.sav.
. "$(dirname "$(realpath "$0")")/env.sh"
set -euo pipefail
[ $# -ge 4 ] || { "$0" --help; exit 2; }
SET=$(realpath "$1"); SAVE=$(realpath "$2"); OUT=$(realpath -m "$3"); shift 3
NAME=$(grep -h -m1 '^name' "$SET"/*.obg | sed 's/^name *= *//')
SHOTS=${SHOTS:-4}; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT; mkdir -p "$(dirname "$OUT")"
one() {
    local n=$1 x=$2 y=$3 z=${4:-2} h=$T/$1 i full=big; [ "$z" = 2 ] && full=normal
    mkdir -p "$h/baseset" "$h/scripts"; ln -s "$SET" "$h/baseset/set"
    if [ -n "${AI:-}" ]; then
        mkdir -p "$h/ai/idle"; cp "$AI/info.nut" "$h/ai/idle/"
        printf 'class %s extends AIController { function Start() { while (true) this.Sleep(1000); } function Save() { return {}; } function Load(v, d) {} }\n' \
            "$(sed -n 's/.*CreateInstance.*return "\([^"]*\)".*/\1/p' "$AI/info.nut")" > "$h/ai/idle/main.nut"
    fi
    printf '[misc]\nscreenshot_format = png\ngui_scale = 100\n[gui]\nerrmsg_duration = 0\nshow_finances = false\nzoom_min = %s\nzoom_max = %s\nsprite_zoom_min = 0\n[news_display]\n' "$z" "$z" > "$h/openttd.cfg"
    for i in arrival_player arrival_other accident accident_other company_info open close economy production_player production_other \
        production_nobody advice new_vehicles acceptance subsidies general; do echo "$i = off" >> "$h/openttd.cfg"; done
    printf 'unpause\nzoomto %s\nscrollto instant %s %s\nschedule on-next-calendar-month scripts/t1.scr\n' "$z" "$x" "$y" > "$h/scripts/game_start.scr"
    for i in $(seq "$SHOTS"); do
        printf 'screenshot viewport vp%d\nscreenshot %s nm%d\nschedule on-next-calendar-month scripts/t%d.scr\n' "$i" "$full" "$i" "$((i+1))" > "$h/scripts/t$i.scr"
    done
    echo quit > "$h/scripts/t$((SHOTS+1)).scr"
    (cd "$h" && SDL_VIDEODRIVER=offscreen SDL_AUDIODRIVER=dummy XDG_DATA_HOME=$h XDG_CONFIG_HOME=$h HOME=$h timeout 1800 "$OTTD" -c "$h/openttd.cfg" \
        -I "$NAME" -s null -m null -v sdl -r "${SIZE:-1920x1080}" -b "${BLITTER:-32bpp-optimized}" -g "$SAVE" > "$h/log.txt" 2>&1) || true
    for i in "$h"/screenshot/*.png; do [ -e "$i" ] || { echo "no pictures of $n: $(tail -2 "$h/log.txt")" >&2; return 1; }; cp "$i" "$OUT-$n-$(basename "$i")"; done
    echo "== $n"; python3 "$SGFX_TOOLS/flicker_diff.py" "$OUT-$n"
}
for a in "$@"; do IFS=: read -r n x y z <<< "$a"; one "$n" "$x" "$y" "$z"; done
