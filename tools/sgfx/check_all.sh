#!/bin/bash
# check_all.sh [--fast] - every automatic check of the sprites, lists and docs, side by side (about half a minute).
# One line each: PASS, FAIL (with the last lines of its output) or SKIP (with the command that makes it possible).
# Logs in qa/check/. Exit code 1 if anything fails. --fast leaves out the two slowest (stale grounds, key colours).
# It can't see whether a sprite looks good or is easy to read: that needs eyes in the game (docs/guide/qa.md).
. "$(dirname "$(realpath "$0")")/env.sh"
set -u
cd "$ROOT"; L=qa/check; mkdir -p $L; rm -f $L/*.txt $L/*.rc
FAST=0; for a in "$@"; do [ "$a" = --fast ] && FAST=1 || { echo "unknown argument $a" >&2; exit 2; }; done
P="python3 -W ignore tools/sgfx"
names=()
run() { local n=$1; shift; names+=("$n"); ( s=$SECONDS; "$@" > $L/$n.txt 2>&1; echo "$? $((SECONDS - s))" > $L/$n.rc ) & }
skip() { names+=("$1"); echo "skip" > $L/$1.rc; echo "$2" > $L/$1.txt; }
black() { $P/black_scan.py --all > $L/black_all.txt || return 1; tail -1 $L/black_all.txt
    python3 -c "import re,sys; p=float(re.search(r'\(([\d.]+)%\)', sys.argv[1])[1]); sys.exit(p > 0.05)" "$(tail -1 $L/black_all.txt)" || { echo "more than 0.05 % near-black pixels: see black_scan.py"; return 1; }; }
canvas() { $P/canvas_audit.py > $L/canvas_all.txt || return 1; tail -5 $L/canvas_all.txt; tail -1 $L/canvas_all.txt | grep -q "^0 cut"; }
junctions() { local o; o=$($P/$1 2>&1) || { tail -3 <<< "$o"; return 1; }; tail -3 <<< "$o"; ! grep -E "covered +[1-9]" <<< "$o" | tail -1 | grep .; }
syntax() { local r=0 f; for f in tools/sgfx/*.sh; do bash -n "$f" || r=1; done; python3 - <<'X' || r=1
import ast, glob
[ast.parse(open(f).read(), f) for f in glob.glob("tools/sgfx/**/*.py", recursive=True) + glob.glob("scripts/*.py")]
X
return $r; }

for c in lists files ids links index private glow qa; do run $c $P/set_check.py $c; done
run syntax syntax
run redraw $P/redraw_scan.py
run canvas canvas
run bridge-joints $P/bridge_joints.py --check
run black black
run lots $P/lots.py --check
if [ $FAST = 1 ]; then skip stale-ground "left out by --fast"; skip key-colours "left out by --fast"
else run stale-ground $P/stale_ground.py; run key-colours $P/set_check.py keys; fi
[ -f qa/rc/1011.png ] && run track-junctions junctions track_check.py || skip track-junctions "needs composites: tools/sgfx/render.sh 1005-1036"
[ -f qa/rc/1087.png ] && run mono-junctions junctions mono_check.py || skip mono-junctions "only after monorail or maglev changes: tools/sgfx/mono_build.sh, 15 minutes (testing.md)"
wait
bad=0
for n in "${names[@]}"; do
    read -r rc t < $L/$n.rc
    case $rc in
        0) printf 'PASS  %-16s %3ss  %s\n' "$n" "$t" "$(tail -1 $L/$n.txt | cut -c1-110)";;
        skip) printf 'SKIP  %-16s       %s\n' "$n" "$(cat $L/$n.txt)";;
        *) bad=$((bad + 1)); printf 'FAIL  %-16s %3ss  (%s)\n' "$n" "$t" "$L/$n.txt"; tail -6 $L/$n.txt | cut -c1-170 | sed 's/^/        /';;
    esac
done
echo; [ $bad = 0 ] && echo "all checks passed" || { echo "$bad checks failed"; exit 1; }
