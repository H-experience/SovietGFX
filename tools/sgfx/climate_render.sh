#!/bin/bash
# climate_render.sh ID|MODEL ... - old name of render.sh, kept for notes that mention it.
exec "$(dirname "$(realpath "$0")")/render.sh" "$@"
