---
name: basegfx-theme
description: Make or change a themed OpenTTD base graphics set with this repo's pipeline (SovietGFX, an OpenGFX fork with Blender-rendered and painted 32bpp/4x sprites). Use when asked to create a new theme (cyberpunk, western, sci-fi, …) from this repo, re-render or restyle sprites, add or replace a sprite, fix a sprite that looks wrong in game, build the set, or test it in OpenTTD.
---

# Themed OpenTTD base set: how to work in this repo

Read `docs/THEMING.md` first. It holds the architecture, the sprite id map (which ids are which, and where
their job and model live), the alignment rules, the test tools and the pitfalls. Do not rediscover them.

## Quality first (THEMING.md section 0)
A base set appears in OpenTTD's own graphics menu; treat a release as a responsibility, not a demo.
- Start at version 0.x and call it work in progress until it holds up; never rush a public release.
- Say openly that it was made with AI help.
- Every change is looked at in game (1x 8bpp, 1x 32bpp, 4x, every replaced climate) before it ships.
- Every area gets an independent in-game review against master and OpenGFX before merging; fix what it finds.
- Nothing may look worse than the OpenGFX sprite it replaces; otherwise keep OpenGFX's.

## Setup (once per machine)
- Python venv with NML 0.9+, Pillow and numpy: `python3 -m venv .venv && .venv/bin/pip install nml pillow numpy`.
- `grfid` and `grfcodec`: `apt install grfcodec`, or without root `apt-get download grfcodec && dpkg-deb -x grfcodec_*.deb x`
  and copy `x/usr/bin/*` into `~/.local/bin`.
- Blender 4.3 (blender.org build for GPU: `SGFX_GPU=OPTIX` or `CUDA`) and OpenTTD 16 for the in-game tests
  (`OTTD=/path/to/openttd`, default `~/.local/opt/openttd-16.0-linux-generic-amd64/openttd`).
- Put `.venv/bin` and `~/.local/bin` first on PATH for every build command.

## A new theme, in this order
1. **Rename the set** (docs/THEMING.md §3.1): new name, 4-letter shortname and GRF ids. Keep the GPL and the OpenGFX credits.
2. **Retune the three global knobs:** the GRADE in `scripts/nmlc_override.py`, `kit.grade()` in
   `tools/sgfx/kit.py`, and the light in `tools/sgfx/render.py`. Build and look in game.
   This restyles every remaining OpenGFX sprite at once.
3. **Restyle materials and colours in the model modules** (`tools/sgfx/models/*.py`), area by area, starting with town houses.
   Use emissive materials for neon. Copy a module rather than rewriting the geometry.
4. **Re-render:** `tools/sgfx/rebuild_all.sh --only AREA` while iterating, and the full `tools/sgfx/rebuild_all.sh` at the end.
5. **Build:** `make -j8 bundle`. Check the "N … sprites replaced" lines and test in game with `tools/sgfx/ingame.sh`
   (giant shot, plus a 4x shot with a TILE argument). Look at the images, crop them, fix, and repeat.
6. **For big jobs, fan out agents:** one git worktree and one jobs module per area. After merging, run
   `palettize.py --pnml` and `climate_pnml.py`.

## Never
- Publish a first version as 1.0, or publish anything nobody has reviewed in game.
- Run `render.py` on painted ids (terrain, water, foundations): use their generators (see THEMING.md §1).
- Paint company colour (magenta) without `cc=True` on the job.
- Test with an old bundle folder: delete `*-2026*/` bundles first.
- Remove `GIMP :=` from Makefile.config, or push to the upstream OpenGFX remote.

## Before you ship (each one caught real bugs in SovietGFX 1.0)
- `rm -rf sovietgfx-*/ && make bundle`, then compare `md5sum sgfx1_base.grf` with the bundle's copy (stale bundles fooled us twice).
- Flicker: `tools/sgfx/flicker_ingame.sh` must show 0 differing pixels between partial and full redraws, with trains, buses and planes moving.
- Lanes: `tools/sgfx/roadshift.py` within 0.5 px in every direction; trains and ships via their shift tables.
- Water: calm and animating at every zoom level, in and out (water_ingame.sh + water_diff.py).
- Smoke and effects start at the chimney (industry_cmd.cpp spawn points).
- Raw-magenta scan (THEMING.md section 5); duplicate job ids; no ball trees (`treeplace.py`).
- Read THEMING.md sections 7 (release) and 8 (bugs players found) before anything else.
- Signals: every slot's lamps face the train it protects, as OpenGFX's sprite for that slot (signal_ingame.sh).
- Junctions: track_check.py over all 63 combinations, 0 rail pixels under another track's sleepers.
- Bridges and crossings: rails continue without a step (overlay with plain track at 1x and 4x).
- Read THEMING.md section 9 (what was never verified) and section 10 (process traps) before you start a new theme.

