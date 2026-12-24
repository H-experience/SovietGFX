#!/bin/bash
# release_test.sh X.tar - would this tar work for a player? Loads it in a fresh game and joins a server that has only OpenGFX.
# Needs OPENGFX (sgfx.env). Offscreen and silent, about a minute. Keeps qa/release_test.png, a picture from the joined game: look at it.
. "$(dirname "$(realpath "$0")")/env.sh"
set -u
[ $# = 1 ] && [ -f "$1" ] || { "$0" --help; exit 2; }
[ -e "${OPENGFX:-}" ] || { echo "set OPENGFX in sgfx.env to an OpenGFX folder or tar" >&2; exit 1; }
TAR=$(realpath "$1"); T=$(mktemp -d); PORT=$((39000 + RANDOM % 900)); S=; C=
trap 'kill -9 $S $C 2>/dev/null; rm -rf "$T"' EXIT
mkdir -p "$T"/s/baseset "$T"/c/{baseset,scripts}; ln -s "$(realpath "$OPENGFX")" "$T/s/baseset/$(basename "$OPENGFX")"; cp "$TAR" "$T/c/baseset/"
WANT=$(tar xOf "$TAR" --wildcards '*.obg' | sed -n 's/^version *= *//p')
printf '[network]\nserver_name = t\nserver_game_type = local\n[game_creation]\nmap_x = 7\nmap_y = 7\n' > "$T/s/openttd.cfg"
printf '[misc]\nscreenshot_format = png\n[network]\nclient_name = tester\n' > "$T/c/openttd.cfg"
printf 'screenshot viewport shot\n' > "$T/c/scripts/x.scr"; printf 'schedule on-next-calendar-month scripts/x.scr\n' > "$T/c/scripts/on_client.scr"
cp "$T/c/scripts/on_client.scr" "$T/c/scripts/game_start.scr"
(cd "$T/s" && XDG_DATA_HOME=$T/s XDG_CONFIG_HOME=$T/s HOME=$T/s exec "$OTTD" -c "$T/s/openttd.cfg" -D 127.0.0.1:$PORT -d net=3 > "$T/s/log" 2>&1) & S=$!; disown $S
for _ in $(seq 60); do ss -lnt | grep -q ":$PORT " && break; sleep 0.5; done
(cd "$T/c" && SDL_VIDEODRIVER=offscreen SDL_AUDIODRIVER=dummy XDG_DATA_HOME=$T/c XDG_CONFIG_HOME=$T/c HOME=$T/c exec "$OTTD" -c "$T/c/openttd.cfg" \
    -I "$SET_NAME" -s null -m null -v sdl -b 32bpp-anim -r 1280x800 -n 127.0.0.1:$PORT -d net=3 -d grf=1 > "$T/c/log" 2>&1) & C=$!; disown $C
for _ in $(seq 60); do grep -qi "tester.*joined\|tester has joined" "$T/s/log" && break; kill -0 $C 2>/dev/null || break; sleep 0.5; done
rc=0; ok() { echo "ok    $1"; }; no() { echo "FAIL  $1"; rc=1; }
grep -qi "tester.*joined" "$T/s/log" && ok "joins a server that has only OpenGFX" || { no "did not join the server"; tail -5 "$T/s/log" "$T/c/log"; }
sleep 10; kill -0 $C 2>/dev/null && ok "still running 10 s later" || no "the game stopped"
grep -iE "mismatch|desync|corrupt|missing|invalid sprite" "$T/c/log" | head -5 | grep . && no "messages in the log" || ok "no complaints in the log"
[ -n "$WANT" ] && ok "obg version $WANT" || no "no version in the obg"
for _ in $(seq 140); do [ -s "$T/c/screenshot/shot.png" ] && break; kill -0 $C 2>/dev/null || break; sleep 0.5; done; sleep 1
mkdir -p "$ROOT/qa"; [ -s "$T/c/screenshot/shot.png" ] && cp "$T/c/screenshot/shot.png" "$ROOT/qa/release_test.png" && ok "picture: qa/release_test.png" || no "no picture"
exit $rc
