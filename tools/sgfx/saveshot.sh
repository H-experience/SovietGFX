#!/bin/bash
# saveshot.sh BUNDLE_DIR SAVE.sav OUTDIR NAME:X:Y[:big|normal[:WxH]] ... - photograph places in a savegame, without any window.
# X, Y: tile in the picture's centre (the game's land info tool shows it). big = 4x, the largest zoom; normal = 1x, as most
# people play. WxH: size in pixels (default 1920x1080). Eight games at a time, about a minute per eight pictures.
# BUNDLE_DIR: a built set (folder with the .obg file) - the release, a test build or OpenGFX: same save, same places,
# another OUTDIR gives the before/after pair. A savegame doesn't contain its graphics.
# NAMES=0 leaves out the name labels of towns and stations (for pictures on a page).
# Example: saveshot.sh sovietgfx-1.2.1 town.sav qa/new centre:128:128 mine:96:121:normal:1280x720
. "$(dirname "$(realpath "$0")")/env.sh"
set -euo pipefail
[ $# -ge 4 ] || { "$0" --help; exit 2; }
SET=$1; SAVE=$(realpath "$2"); OUT=$3; shift 3
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
ln -s "$SAVE" "$T/s.sav"
for a in "$@"; do
    [[ $a =~ ^[A-Za-z0-9_.-]+:[0-9]+:[0-9]+(:(big|normal)(:[0-9]+x[0-9]+)?)?$ ]] || { echo "not NAME:X:Y[:big|normal[:WxH]]: $a" >&2; exit 2; }
    echo "${a//:/ }" >> "$T/s.spots"
done
"$ROOT/tools/sgfx/yard.sh" "$SET" "$OUT" "$T/s.sav"
