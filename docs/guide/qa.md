# Quality: checks, reviews, responsibility

**QA is the most important part of all of this.** Read this page before you make a sprite. The tools are in
[testing.md](testing.md), the design rules reviewers judge by in [design.md](design.md).

## Look at it in the game

Generating sprites is the easy part: a full set of first drafts takes a night. Quality comes from **looking at the
sprites in the running game**, again and again, by people and by independent reviewers who did not make them. Plan more
time for that than for making sprites.

- A sprite sheet proves nothing about seams, offsets, flicker, scale, repetition or palette. Look in game: 1x 32bpp first
  (that is how people play), then 1x 8bpp, then 4x, in every climate you replace.
- The author of a sprite is a poor judge of it. Nearly every review of 1.2 found real defects in work its author had called done.
- A check only counts if the picture shows the thing being checked ([agents.md](agents.md)).
- Don't stop at "it works": compare with OpenGFX at the same tile. If ours isn't clearly better, keep OpenGFX's.

## Check savegames: show exactly what changed

Playing a random map and hoping to meet the new sprites wastes the tester's time. For each round of work, build
savegames that contain exactly the changed things, laid out so that nothing is missed. For 1.2 these were:

| Save | Contents |
|---|---|
| Track yard | a loop with stations, depots, crossing, bridge, tunnel, hump, signals and trains; all 63 flat track combinations, spaced apart; real layouts (crossed double tracks, crossovers, half-tile foundations); a **connection patch**: each row has a connected piece on the left and the same pieces deliberately *not* connected on the right |
| Industries, one per climate | every industry of the climate in a grid, every airport type that fits, docks on all four sides, ship depot, HQ |
| Towns, one per climate | a big city with roadside trees, three villages with small houses, statue, HQ |

With them goes a **README that lists the tile coordinates** of everything ("level crossing: 141,91"). The tester jumps
there with `scrollto X Y` in the console, reviewers aim their screenshots at the same tiles, and a "before" and
"after" picture shows the same spot.

A savegame doesn't store the base set: it loads with any graphics. So build the saves with OpenGFX **while the new sprites are
still being made**, and use the same files for the old release, the new build and OpenGFX.

`tools/sgfx/checksave.sh OUTDIR` makes ours from the game scripts in `tools/sgfx/checksave/` (needs `OPENGFX` in sgfx.env); without
names it builds the rail yard and, for each climate, industries and towns. Tile coordinates go to `OUTDIR/NAME.log`.
Photograph places in a save with [saveshot.sh](testing.md#take-a-screenshot-of-a-place).

To write a new one, start from these or from `showcase_gs`, `monoai` or `junction_ai` in `tools/sgfx/`:

1. Write a game script that lays everything out and logs `PLACED name at x,y` for each thing, `FAIL what: error` for each
   failed command, and `DONE` at the end. The coordinates in the README come from that log.
2. Start OpenTTD offscreen (`SDL_VIDEODRIVER=offscreen`, `-v sdl -s null -m null`, a throwaway home folder) on a new map with a
   fixed seed (`-G`), few towns, no random industries, infinite money and high terraform limits.
3. Wait for `DONE`, let a few months pass so that trains run and houses finish, then `save` from a scheduled console script.
4. Read the log for `FAIL`, then **load the save and look at a screenshot of every part**.

Traps:

- **No AI companies in the save.** On a machine where that AI isn't installed, the game reports errors and pauses. Let the game script
  build as the player's own company (`GSCompanyMode` with the first valid company); a missing game script only
  gives a harmless log line.
- One big `LevelTiles` stops at the terraform limit: level in 8 x 8 chunks. Demolishing near a town ruins the rating,
  and a town takes only a limited number of airports: build far from towns, or loosen both settings.
- Some things need the right place: arctic forest above the snow line and farm below it, sub-tropical plantations and
  lumber mill off the desert, an oil rig on real sea. Maglev needs a year around 2030.
- Town houses are random. Don't promise a building in the README that may not be there.

## The review process

1. **Author.** Makes the change on a branch of their own and looks at it in game.
2. **Independent review, per branch.** Someone else (a person or another agent) gets the branch and the rules, not the author's
   conclusions. They build it from a **clean clone** (`git clone --branch X`, then `make bundle_tar`, see [build.md](build.md#build-the-set)), look at the same
   tiles in the branch, the last release and OpenGFX, run the flicker and audit tools ([testing.md](testing.md)), and write a report: verdict,
   findings ranked by severity, each with a picture, a sprite id and a proposed fix, plus what was *not* checked.
3. **Fixes** by the author, then the same checks again.
4. **Whole-set critic.** After the merges, a fresh reviewer looks at the complete set as a sceptical long-time player would:
   **1x first**, then 4x, next to OpenGFX at the same tiles. This finds what no branch review can: areas that don't fit each other.
   The first critic round of 1.2 had 30 findings. The second, after a round of fixes, counted 12 fixed, 16 partly fixed
   and 2 open, and added 27 new ones.
5. **Repeat** until the critic finds nothing serious. Fixes to the critic's findings are new work and need a review too.

What reviews of 1.2 caught after the author had finished: a branch that didn't build from git because sprite files were
untracked, an 8bpp change that turned towns grey, black holes in trees, an airport test that had never built an airport, and
"a few pixels" of false track that were 7162 when counted.

**Blind tests** work well for readability: show a reviewer a picture of random connected and disconnected track with
labelled ends, and let them say which are connected before they see the answer.

**Check feedback against sources**, whether it comes from players, reviewers or an AI. Most of it is right, some only half:
- "Roofs should be dark": true for flat bitumen roofs, wrong for pitched ones (grey slate, painted iron).
- "Make the panel tower a 22-25 storey P-3": that series has 16 or 17 storeys.
- "Round bales are western": the Soviet Union made them too; only the perfect grid was wrong.

Note the source with the decision ([ROOF_RESEARCH.md](../design/ROOF_RESEARCH.md) is an example), and mark what is only an estimate.

## Responsibility

A base set on BaNaNaS shows up in the game's own **base graphics menu**, next to OpenGFX. Many players see it.

- **Don't rush the first release.** SovietGFX 1.0 went out after one night of work; players found cut-off
  sprites, inconsistent storey heights, too-bright roofs, mis-facing signals, flickering tiles and junction
  artefacts within hours. Start at **0.x**, label it work in progress, and only call it 1.0 when it holds up.
  BaNaNaS never lets a version number go down again.
- **Be open about how it was made.** Say plainly in the description, the README and your posts that the
  set was made with AI help and how. Hiding it costs far more trust than saying it.
- **Listen and fix.** Take player feedback seriously, answer it, fix what is right, and say what you can't fix
  ([engine-limits.md](engine-limits.md)) and why. Keep [the backlog](../BACKLOG.md) and the last section of this page honest.
- **Respect the OpenTTD team and community.** Keep the GPL and the OpenGFX credits, follow BaNaNaS rules,
  and if the developers set rules for base sets or AI-made content, follow them. The OpenTTD engine repository
  asks people not to submit AI-generated issues or pull requests: don't.

## What was never verified (1.2): check these yourself

**Never seen in a running game, or not named in any review**
- Monorail and maglev level crossings with closed barriers, and in towns (sheets only).
- Sloped track sprites (OpenTTD only shows them as path reservations); tram tracks on crossings with catenary; the semaphore signals.
- Arctic forest industry close up; the construction stages of the lumber mill; a loaded steel wagon or lorry; livestock vans in the arctic; grain and
  wood on the monorail.
- River rapids up close; the bridge types the test AI doesn't build (5, 8, 10 and up).
- Diesel exhaust and pantograph sparks (never caught in a screenshot); switchyard sparks (offline composite only).
- Other blitters: OpenGL alignment, and 40bpp-anim (it crashes offscreen, also with OpenGFX).
- JGRPP; multiplayer only on a local vanilla dedicated server, never with many players.
- The rebuilds after the second critic round (snow and rocks, printing works, gold mine, small HQ, Univermag, station roofs, building
  sites, tubular bridge, ships) were checked by their authors; there is no independent review report for them yet.

- Flicker in arctic and tropic towns and beside monorail track (temperate city: 0 pixels); canals and trams in arctic and tropic on the new ground;
  portals and airports in 8bpp.
**Known small flaws**
- Maglev: faint lane stubs on beams where another piece could cross but isn't built ([MONO_DESIGN.md](../design/MONO_DESIGN.md), section 2).
- Faint sleeper bits on some junction tiles where neither of the overlapping tracks is built. Monorail and maglev have none, but
  a hair-thin gap in the beam instead (same file).
- A bridge pylon against a house roof flickers at 4x: single pixels. The bushes of field hedges are cut off at the tile's edge there in partial redraws.
- The foot of a catenary pylon on a sloped bridge head flickers at 4x while a train passes (OpenGFX's does too: the engine sorts it either way).
- River rapids lose their foam at 4x zoomed out; at 8x out the sea shows a faint repeating pattern (old water and OpenGFX do too).
- 8bpp blitter only: thin poles vanish at the alpha cut.
- Some original engines have no OpenGFX slot for a Soviet counterpart (TEM2, VL8, VL80, ChS2).
- Toyland and the smoke/spark of toyland industries are OpenGFX's (graded).

Open work is in [BACKLOG.md](../BACKLOG.md).
