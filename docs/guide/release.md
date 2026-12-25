# Releasing (GitHub and BaNaNaS, the in-game content list)

Read [Responsibility](qa.md#responsibility) first. **QA is the most important part of all of this:** nothing goes out that nobody has reviewed in the game.

## Commands

```bash
tools/sgfx/release.sh 1.3              # checks, clean build, load test, server join test, private-data scan; both tars in release/ of the main checkout
tools/sgfx/release.sh 1.3 --publish    # only after a person has played it: tags the commit and uploads to GitHub
```

Before the first command: `changelog.txt` starts with the line `SovietGFX 1.3 (date)`, a line of dashes and the entries, everything is committed (for `--publish` also on GitHub's master), and `OPENGFX` is set in `sgfx.env` (the server test
needs it). Without `--publish` nothing leaves the machine. The BaNaNaS upload stays a manual step (below).

Then the page players are linked to, `CHANGELOG.md`: put before and after pictures into `docs/changelog/` as
`VERSION-NN-name.jpg` (about 1600 px wide), add their captions to `docs/changelog/captions.txt`, and run
`python3 tools/sgfx/changelog_page.py`. Never edit `CHANGELOG.md` by hand. The link stays the same for every version.

A **test bundle** for other people is not a release: build it with `make bundle_tar`, say that it is a test, and
let them remove it afterwards (see "internal version").

## Checklist

What no script can decide. Each point caught real bugs.

- `tools/sgfx/check_all.sh` has no FAIL, and you know why each SKIP is skipped.
- `git status --short sprites/` is empty and a **clean clone** builds (release.sh builds one).
- Flicker: 0 differing pixels between partial and full redraws, at 1x and 4x, with trains, buses and planes moving ([testing.md](testing.md#flicker-test)).
- Lanes: `roadshift.py` within 0.5 px in every direction; trains and ships via their shift tables.
- Junctions: all 63 combinations, 0 covered rail pixels. Bridges and crossings: rails continue without a step, also
  [with diagonal track in front](testing.md#diagonal-track-in-front-of-everything).
- Tunnel portals: hood and ground match in every climate.
- Thin snow next to roads, track and houses at 1x: no dark islands in white.
- Signals: every slot's lamps face the train it protects, as OpenGFX's sprite for that slot (`signal_ingame.sh`).
- Water: calm and animating at every zoom level (`water_ingame.sh` + `water_diff.py`). Smoke starts at the chimney.
- Signs suit every object that shares the sprite.
- Go through [what was never verified](qa.md#what-was-never-verified-12-check-these-yourself) and update it.

## What a release needs, and why

- Declare the set 32bpp: `REPO_BLITTER = 32bpp` in Makefile.config, or OpenTTD may pick the 8bpp blitter
  and nobody sees the 32bpp/4x sprites.
- GPL needs the source available: make the repo public before publishing.
- The build takes its version from the tag (`git tag -a 1.0`), then `make bundle_tar`.
- **Internal version** (obg `version`): the commit date in days since 2000. OpenTTD uses it to pick the newer
  of two installed copies. A second release on the same day needs a bumped number: `make bundle_tar NEWGRF_VERSION=<previous + 1>`.
  Test builds need a higher number than the last release, and the release then hides behind them: remove them from the baseset folder.
- Test the tar in a fresh game, and on a vanilla server: a local dedicated server with OpenGFX and
  a client with your set (`-n 127.0.0.1:PORT`) must join without NewGRF mismatches.
- Before pushing: no test pictures in git (`git ls-files qa` must be empty), and search the diff for private data.
- Push only to your own remote, never to OpenGFX's.

## BaNaNaS, by hand

- BaNaNaS rejects a `license.txt` in the tar when the licence is GPL v2. The build makes that file from the repo's `LICENSE`; release.sh writes a second
  tar without it, `release/sovietgfx-VERSION-bananas.tar`. By hand: `tar xf X.tar && rm X/license.txt && tar cf X-bananas.tar X`.
- The description may be at most 511 characters.
- Upload on https://bananas.openttd.org/manager in ONE tab: each "Upload new content" click starts a new
  session and throws away the previous upload. For a new version use "Upload update" on the package page. Order: terms box, upload the tar with "Add",
  "Auto-fill", check the fields (project site, GPL v2, Vanilla OpenTTD minimum `>= 14.0`, JGRPP empty), Validate, Publish.
- Browser automation can't hand over files above 10 MB, so a person uploads the file.
- `make bananas` (OpenGFX's own upload target) doesn't work here: it needs `musa.py`, which is not in the repo.
