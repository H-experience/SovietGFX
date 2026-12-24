#!/bin/bash
# release.sh VERSION [--publish] - make a release, or publish one that is made.
# First: release.sh 1.3
#   checks (check_all.sh, a changelog entry, everything committed), builds from a clean clone of HEAD, tests the tar in a
#   fresh game and on a server (release_test.sh), looks for private data, and writes release/sovietgfx-1.3.tar, release/
#   sovietgfx-1.3-bananas.tar (without license.txt, which BaNaNaS refuses) and release/notes-1.3.md. Nothing leaves the machine.
# Then a person plays it. Then: release.sh 1.3 --publish
#   tags the same commit, pushes the tag and makes the GitHub release with the tar. Upload the -bananas.tar by hand on
#   https://bananas.openttd.org/manager (docs/guide/release.md).
# The set's internal version, by which OpenTTD picks the newer copy, is always higher than that of every tar in release/.
# Env: RELEASE_DIR (default release/ of the main worktree), REMOTE=origin.
. "$(dirname "$(realpath "$0")")/env.sh"
set -euo pipefail
cd "$ROOT"
V=${1:-}; PUB=${2:-}; REMOTE=${REMOTE:-origin}
[[ $V =~ ^[0-9]+\.[0-9]+(\.[0-9]+)?$ ]] && [[ $PUB = "" || $PUB = --publish ]] || { "$0" --help; exit 2; }
MAIN=$(git worktree list --porcelain | sed -n '1s/^worktree //p'); OUT=${RELEASE_DIR:-$MAIN/release}; mkdir -p "$OUT"
TAR=$OUT/$SET_FILE-$V.tar; HEAD=$(git rev-parse HEAD)
die() { echo "STOP: $*" >&2; exit 1; }

if [ "$PUB" = --publish ]; then
    [ -f "$TAR" ] && [ -f "$OUT/$SET_FILE-$V.commit" ] || die "first make it: release.sh $V"
    C=$(cat "$OUT/$SET_FILE-$V.commit")
    git fetch -q "$REMOTE"; git merge-base --is-ancestor "$C" "$REMOTE/master" || die "$C is not on $REMOTE/master"
    git tag -a "$V" -m "$SET_NAME $V" "$C"; git push "$REMOTE" "$V"
    REPO=$(git remote get-url "$REMOTE" | sed -E 's#.*github.com[:/]##; s#\.git$##')
    gh release create "$V" "$TAR" --repo "$REPO" --title "$SET_NAME $V" --notes-file "$OUT/notes-$V.md" --verify-tag
    echo "DONE. Now upload $OUT/$SET_FILE-$V-bananas.tar by hand: https://bananas.openttd.org/manager"
    exit 0
fi

git rev-parse -q --verify "refs/tags/$V" > /dev/null && die "tag $V exists already"
[ -z "$(git status --porcelain)" ] || die "commit first: $(git status --short | head -3)"
head -1 changelog.txt | grep -qF "$SET_NAME $V (" || die "changelog.txt must start with '$SET_NAME $V (date)', it says: $(head -1 changelog.txt)"
echo "== checks"; tools/sgfx/check_all.sh
awk -v n="$SET_NAME" 'NR > 2 { if ($1 == n && $2 ~ /^[0-9]/) exit; print }' changelog.txt > "$OUT/notes-$V.md"

echo "== clean build (about ten minutes, log: qa/release_build.log)"
N=$(( $(git log -1 --format=%ct) / 86400 - 10957 ))         # days since 2000, as Makefile.vcs
for t in "$OUT/$SET_FILE"-*.tar; do
    [ -f "$t" ] && [ "$t" != "$TAR" ] || continue
    o=$(tar xOf "$t" --wildcards '*.obg' | sed -n 's/^version *= *//p'); [ "${o:-0}" -lt "$N" ] || N=$((o + 1))
done
B=$(mktemp -d -p "$ROOT/qa"); trap 'rm -rf "$B"' EXIT
git clone -q --no-hardlinks "$ROOT" "$B/src"; cd "$B/src"; git -c advice.detachedHead=false checkout -q "$HEAD"
git tag -a "$V" -m "$SET_NAME $V" 2>/dev/null || git -c user.name=build -c user.email=build@localhost tag -a "$V" -m "$SET_NAME $V"
make bundle_tar NEWGRF_VERSION=$N > "$ROOT/qa/release_build.log" 2>&1 || { tail -5 "$ROOT/qa/release_build.log"; die "build failed"; }
cd "$ROOT"; [ -f "$B/src/$SET_FILE-$V.tar" ] || die "the build is not called $SET_FILE-$V.tar: $(cd "$B/src"; ls *.tar)"
mv "$B/src/$SET_FILE-$V.tar" "$TAR"; echo "$HEAD" > "$OUT/$SET_FILE-$V.commit"

echo "== test"; tools/sgfx/release_test.sh "$TAR"
echo "== private data"; mkdir "$B/x"; tar xf "$TAR" -C "$B/x"
if grep -rlaE "/home/[a-z]+/|$(git config user.email || echo no-mail)|gh[pousr]_[A-Za-z0-9]{20}" "$B/x"; then die "private data in the tar"; fi; echo "none"
D=$(sed -n 's/^description *= *//p' "$B"/x/*/*.obg | wc -m); [ "$D" -le 511 ] || die "description has $D characters, BaNaNaS takes 511"
rm "$B"/x/$SET_FILE-$V/license.txt; tar cf "$OUT/$SET_FILE-$V-bananas.tar" -C "$B/x" "$SET_FILE-$V"
ls -l "$TAR" "$OUT/$SET_FILE-$V-bananas.tar"
echo "MADE, not published (internal version $N, commit ${HEAD:0:9}). Look at qa/release_test.png, play it, then: tools/sgfx/release.sh $V --publish"
