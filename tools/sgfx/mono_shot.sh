#!/bin/bash
# shot.sh SAVE OUT.png TILE_X TILE_Y [ZOOM]   load SAVE with the r12 SovietGFX bundle offscreen (1920x1080), screenshot centred on the tile
set -u
SAVE=$(realpath "$1"); OUT=$(realpath -m "$2"); TX=$3; TY=$4; Z=${5:-2}
OTTD=$HOME/.local/opt/openttd-16.0-linux-generic-amd64/openttd
SET=$(realpath ${SET_DIR:?})
H=$(mktemp -d); trap 'rm -rf "$H"' EXIT
mkdir -p "$H/baseset" "$H/scripts"
ln -s "$SET" "$H/baseset/sovietgfx"
printf '[misc]\nscreenshot_format = png\n[gui]\nerrmsg_duration = 0\n' > "$H/openttd.cfg"
printf 'unpause\nzoomto %s\nscrollto instant %s %s\nschedule on-next-calendar-month scripts/m.scr\n' "$Z" "$TX" "$TY" > "$H/scripts/game_start.scr"
printf 'screenshot shot\n' > "$H/scripts/m.scr"
cd "$H"
SDL_VIDEODRIVER=offscreen SDL_AUDIODRIVER=dummy XDG_DATA_HOME=$H XDG_CONFIG_HOME=$H HOME=$H \
  "$OTTD" -c "$H/openttd.cfg" -I SovietGFX -s null -m null -v sdl -r 1920x1080 -b ${BLITTER:-32bpp-optimized} -g "$SAVE" > "$H/log.txt" 2>&1 &
pid=$!
f=$H/screenshot/shot.png
for _ in $(seq 240); do
    if [ -s "$f" ]; then s1=$(stat -c %s "$f"); sleep 1; [ "$(stat -c %s "$f")" = "$s1" ] && break; fi
    kill -0 $pid 2>/dev/null || break; sleep 0.5
done
kill -9 $pid 2>/dev/null; wait $pid 2>/dev/null
if [ -s "$f" ]; then cp "$f" "$OUT"; echo "shot $OUT"; else echo "NO SHOT"; tail -5 "$H/log.txt"; fi
