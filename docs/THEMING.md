# SovietGFX for developers: start here

SovietGFX is an OpenTTD **base graphics set**: a fork of OpenGFX in which about 4900 sprites are replaced by
our own, at 8bpp plus 32bpp with 1x/2x/4x zoom. A base set is client-only, so it works on any
vanilla server. Everything is generated from Python: Blender models for buildings and vehicles, and
painted 2D tiles for ground and water. Another theme (cyberpunk, Wild West, Mars colony…) can
reuse the whole pipeline.

> **QA is the most important part of all of this.** Making sprites is the easy part. Quality comes from looking at them in the
> running game, again and again, by people and reviewers who did not make them. Read [guide/qa.md](guide/qa.md) first.

## The flow

```
 job                       how it looks                    files in git                     the game
 tools/sgfx/jobs*.py       tools/sgfx/models/*.py          sprites/soviet/                  sovietgfx-<version>/
 "sprite 1488 is an   ──▶  Blender model, or a       ──▶   png, z1, z2, z4, meta,     ──▶   OpenGFX with our sprites
  izba, variant a"         painter (terrain_gen.py …)      soviet.pnml                      in their slots
                     render.sh / reground.py                              make bundle              saveshot.sh, yard.sh
```

| Step | Command (from the repo root) | More |
|---|---|---|
| Is this machine ready? | `tools/sgfx/doctor.sh` | [build.md](guide/build.md#set-up-a-machine-once) |
| Re-make sprites after changing a model or a job | `tools/sgfx/render.sh ID\|A-B\|MODEL ...` | [build.md](guide/build.md#from-a-job-to-the-game) |
| After changing a ground: everything drawn on it | `python3 tools/sgfx/reground.py MATERIAL` | [ground.md](guide/ground.md) |
| Re-make everything, or one area | `tools/sgfx/rebuild_all.sh [--only AREA]` | [build.md](guide/build.md#from-a-job-to-the-game) |
| Build the set | `make -j8 bundle` | [build.md](guide/build.md#build-the-set) |
| Look at a place in the game | `tools/sgfx/saveshot.sh BUNDLE SAVE OUT name:x:y` | [testing.md](guide/testing.md#take-a-screenshot-of-a-place) |
| All automatic checks | `tools/sgfx/check_all.sh` | [testing.md](guide/testing.md#all-checks-at-once) |
| Make a release | `tools/sgfx/release.sh VERSION` | [release.md](guide/release.md) |

Run `. tools/sgfx/env.sh` once in your shell (bash) before `python3 …` or `make`: it puts the repo's Python and tools on PATH.
Step-by-step recipes with exact commands (change a house, repaint a ground, add a sprite, take a screenshot, check, release):
[the skill](../.claude/skills/basegfx-theme/SKILL.md). They work just as well for people.

## Four tasks to start with

- **Change one house:** find its id, edit its model, `render.sh ID`, build, look. [Recipe](../.claude/skills/basegfx-theme/SKILL.md#recipe-change-a-house-or-any-other-rendered-sprite)
- **Repaint a ground:** edit the painter, look at it on a large flat area, then `reground.py`. [Recipe](../.claude/skills/basegfx-theme/SKILL.md#recipe-repaint-a-ground)
- **Photograph a place in the game:** `saveshot.sh` with a savegame and tile coordinates. [Recipe](../.claude/skills/basegfx-theme/SKILL.md#recipe-take-a-screenshot-of-a-place-in-the-game)
- **Check and release:** `check_all.sh`, a review by someone else, `release.sh`. [Recipe](../.claude/skills/basegfx-theme/SKILL.md#recipe-check)

## I want to …

| … | Read |
|---|---|
| know how good is good enough, make check savegames, review, learn what was never checked | [guide/qa.md](guide/qa.md) |
| set up a machine, build, understand jobs, sprite files and the colour grade | [guide/build.md](guide/build.md) |
| find out which sprite is what, and where its job and model are | [guide/sprite-map.md](guide/sprite-map.md) |
| change or add a building, vehicle or piece of track so that it lines up | [guide/alignment.md](guide/alignment.md) |
| repaint grass, snow, fields, water; change a yard or lawn | [guide/ground.md](guide/ground.md) |
| make something glow, flicker or blink | [guide/glow.md](guide/glow.md) |
| see it in the game, run the checks, find the right preview tool | [guide/testing.md](guide/testing.md) |
| find out why it builds wrong, flickers, or changed something else | [guide/traps.md](guide/traps.md) |
| judge a design: readability, roofs, signs, repetition | [guide/design.md](guide/design.md) |
| answer "can you add …?" | [guide/engine-limits.md](guide/engine-limits.md) |
| make a different theme | [guide/new-theme.md](guide/new-theme.md) |
| publish a version | [guide/release.md](guide/release.md) |
| work with several people or agents at once | [guide/agents.md](guide/agents.md) |
| look up a script | [TOOLS.md](TOOLS.md) (generated), or `NAME --help` |
| find open work | [BACKLOG.md](BACKLOG.md) |
| know why the monorail and maglev look as they do; their sprite ids | [design/MONO_DESIGN.md](design/MONO_DESIGN.md), [design/MONO_IDS.md](design/MONO_IDS.md) |
| read the sources on Soviet roofs | [design/ROOF_RESEARCH.md](design/ROOF_RESEARCH.md) |

## Where things are

| Folder | |
|---|---|
| `tools/sgfx/` | all our scripts; `models/` Blender models, `*_ai/` test AIs that build things in the game, `checksave/` makes check savegames |
| `sprites/soviet/` | our sprites, all generated: change the job or model, not the picture |
| `sprites/base/`, `sprites/extra/`, `sprites/png/`, `sgfx*.pnml`, `lang/` | OpenGFX's sources |
| `scripts/nmlc_override.py` | puts our sprites into OpenGFX's slots while building |
| `sgfx.env` | this machine's paths (yours, git-ignored; template `sgfx.env.example`) |
| `qa/` | renders, pictures and logs (git-ignored) |

The licence is the GPL v2 ([LICENSE](../LICENSE)). Keep the OpenGFX credits in the [README](../README.md#opengfx-credits).
