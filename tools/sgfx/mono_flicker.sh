#!/bin/bash
# mono_flicker.sh SAVE OUT_PREFIX X Y [ZOOM] [SHOTS]   (env SET_DIR = bundle)
# flicker_ingame.sh on a saved game: loads SAVE with the bundle, scrolls to tile X,Y at ZOOM
# (0 = 4x, 2 = 1x) and, once a month, takes the viewport / full render pair; flicker_diff.py compares.
set -u
SAVE=$(realpath "$1"); OUT=$(realpath -m "$2"); TX=$3; TY=$4; ZOOM=${5:-2}; SHOTS=${6:-4}
[ "$ZOOM" = 2 ] && FULL=normal || FULL=big
OTTD=${OTTD:-$HOME/.local/opt/openttd-16.0-linux-generic-amd64/openttd}
SET=$(realpath ${SET_DIR:?})
H=$(mktemp -d); trap 'rm -rf "$H"' EXIT
mkdir -p "$H/baseset" "$H/scripts"
ln -s "$SET" "$H/baseset/sovietgfx"
cat > "$H/openttd.cfg" <<CFG
[gui]
zoom_min = $ZOOM
zoom_max = $ZOOM
sprite_zoom_min = 0
errmsg_duration = 0
[news_display]
arrival_player = off
arrival_other = off
new_vehicles = off
general = off
economy = off
[misc]
screenshot_format = png
CFG
printf 'unpause\nzoomto %s\nscrollto instant %s %s\nschedule on-next-calendar-month scripts/t1.scr\n' "$ZOOM" "$TX" "$TY" > "$H/scripts/game_start.scr"
for i in $(seq "$SHOTS"); do
    printf 'screenshot viewport vp%d\nscreenshot '"$FULL"' nm%d\nschedule on-next-calendar-month scripts/t%d.scr\n' "$i" "$i" "$((i+1))" > "$H/scripts/t$i.scr"
done
printf 'quit\n' > "$H/scripts/t$((SHOTS+1)).scr"
cd "$H"
SDL_VIDEODRIVER=offscreen SDL_AUDIODRIVER=dummy XDG_DATA_HOME=$H XDG_CONFIG_HOME=$H HOME=$H \
  timeout 900 "$OTTD" -c "$H/openttd.cfg" -I SovietGFX -s null -m null -v sdl -r 1280x800 -b 32bpp-optimized -g "$SAVE" > "$H/log.txt" 2>&1
for f in "$H"/screenshot/*.png; do [ -e "$f" ] && cp "$f" "$OUT-$(basename "$f")"; done
ls "$OUT"-* | wc -l
