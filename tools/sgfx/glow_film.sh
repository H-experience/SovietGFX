#!/bin/bash
# glow_film.sh BUNDLE_DIR SAVE.sav OUTDIR NAME:X:Y[:big|normal[:SECONDS]] ... - film places in a savegame at the game's own speed.
# For what a screenshot can't show: lights and flames that move. X, Y as in saveshot.sh; big = 4x, normal = 1x (default).
# Gives OUTDIR/NAME.mkv, lossless, one picture per game tick (37 per second); default 1.4 s, more than one round of every lamp.
# glow_diff.py measures it and makes GIFs. Draws on a private Xvfb screen (apt install xvfb, or XVFB=path of the program), no window, no sound.
# Env: BLITTER=32bpp-anim (8bpp-optimized shows the 8bpp sprites), SIZE=1000x700, WAIT=8 (seconds before filming).
. "$(dirname "$(realpath "$0")")/env.sh"
set -u
[ $# -ge 4 ] || { "$0" --help; exit 2; }
XVFB=${XVFB:-$(command -v Xvfb)}; [ -n "$XVFB" ] || { echo "no Xvfb: apt install xvfb, or XVFB=/path/to/Xvfb" >&2; exit 1; }
SET=$(realpath "$1"); SAVE=$(realpath "$2"); OUT=$(realpath -m "$3"); shift 3; mkdir -p "$OUT"
NAME=$(grep -h -m1 '^name' "$SET"/*.obg | sed 's/^name *= *//'); R=${SIZE:-1000x700}
T=$(mktemp -d); X=; P=; trap 'kill -9 $P $X 2>/dev/null; rm -rf "$T"' EXIT
"$XVFB" -displayfd 3 -screen 0 "${R}x24" -nolisten tcp 3> "$T/display" > /dev/null 2>&1 & X=$!
for _ in $(seq 40); do [ -s "$T/display" ] && break; sleep 0.25; done
D=:$(cat "$T/display"); [ "$D" != : ] || { echo "Xvfb gave no display" >&2; exit 1; }
rc=0
for a in "$@"; do
    IFS=: read -r n x y z s <<< "$a"
    h=$T/$n; mkdir -p "$h/baseset" "$h/scripts" "$h/ai"; ln -s "$SET" "$h/baseset/set"
    cp -r "$ROOT"/tools/sgfx/*_ai "$h/ai/"      # a yard.sav wants its AI, or an error window covers the view
    printf '[gui]\nerrmsg_duration = 0\n' > "$h/openttd.cfg"
    printf 'unpause\nzoomto %s\nscrollto instant %s %s\n' "$([ "${z:-normal}" = big ] && echo 0 || echo 2)" "$x" "$y" > "$h/scripts/game_start.scr"
    (cd "$h" && DISPLAY=$D SDL_VIDEODRIVER=x11 SDL_AUDIODRIVER=dummy XDG_DATA_HOME=$h XDG_CONFIG_HOME=$h HOME=$h \
        exec "$OTTD" -c "$h/openttd.cfg" -I "$NAME" -s null -m null -v sdl -r "$R" -b "${BLITTER:-32bpp-anim}" -g "$SAVE" > "$h/log.txt" 2>&1) & P=$!
    sleep "${WAIT:-8}"
    ffmpeg -loglevel error -y -f x11grab -draw_mouse 0 -framerate 37 -video_size "$R" -i "$D" -t "${s:-1.4}" -c:v ffv1 -pix_fmt bgr0 "$OUT/$n.mkv" || rc=1
    kill -0 $P 2>/dev/null || { echo "$n: the game stopped: $(tail -2 "$h/log.txt")" >&2; rc=1; }
    kill -9 $P 2>/dev/null; wait $P 2>/dev/null; P=
    echo "$OUT/$n.mkv"
done
exit $rc
