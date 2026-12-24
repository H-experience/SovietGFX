#!/bin/bash
# render.sh ID|A-B|MODEL ... - re-make these sprites, whatever kind they are: render or paint, lay the ground under,
# palettize, post steps, sprite lists. Then look at them (sheet.py, townsheet.py) and build with make.
# The same as rebuild_all.sh --no-build --ids ...; for a repainted ground use reground.py instead.
. "$(dirname "$(realpath "$0")")/env.sh"
[ $# -gt 0 ] || { "$0" --help; exit 2; }
exec "$SGFX_TOOLS/rebuild_all.sh" --no-build --ids "$@"
