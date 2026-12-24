#!/bin/bash
# climate_infra_build.sh ID|MODEL ... - old name of render.sh, kept for notes that mention it.
exec "$(dirname "$(realpath "$0")")/render.sh" "$@"
