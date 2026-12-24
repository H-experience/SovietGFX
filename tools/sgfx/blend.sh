#!/bin/bash
# blend.sh SCRIPT.py [ARGS ...] - run a script inside Blender, one at a time per worktree (SGFX_NOLOCK=1: don't wait).
# Fails when Blender or the script fails: plain "blender -b -P" returns 0 even after a Python error.
# The script must print "ALL DONE" as its last word. The log goes to qa/blend-<script>-<pid>.log and is removed on success.
set -u
. "$(dirname "$(realpath "$0")")/env.sh"
[ $# -gt 0 ] || { "$0" --help; exit 2; }
S=$(realpath "$1"); shift
mkdir -p "$ROOT/qa"; log=$ROOT/qa/blend-$(basename "$S" .py)-$$.log
command -v "$BLENDER" > /dev/null || { echo "no Blender at $BLENDER (set BLENDER, see sgfx.env.example)" >&2; exit 1; }
lock=(flock "$ROOT/qa/.blender.lock"); [ -n "${SGFX_NOLOCK:-}" ] && lock=()
"${lock[@]}" "$BLENDER" -b --python-exit-code 1 -P "$S" -- "$@" > "$log" 2>&1; rc=$?
if [ $rc != 0 ] || ! grep -q "^ALL DONE" "$log"; then
    grep -E "Error|Traceback|line [0-9]|unknown" "$log" | tail -12 >&2
    echo "BLENDER FAILED (exit $rc): $log" >&2; exit 1
fi
grep "^ALL DONE" "$log" | sed 's/^ALL DONE *//'; rm -f "$log"
