# Making a new theme: the fast route

[Set up the machine](build.md#set-up-a-machine-once) first and build once unchanged. Then, in this order:

1. **Rename the set first** (a new base set must not reuse SovietGFX's ids):
   - `Makefile.config`: `REPO_NAME`, `REPO_SHORTNAME` (exactly 4 characters), `PROJECT_FILENAME`, and the grf names in `BASE_FILENAME`
     (with the `sgfx*.pnml` files they are made from).
   - `sprites/extra/extra-header.pnml`, line 2: `grfid`, the only GRF id in the set (ours is `"\FFSG\01"`).
   - The obg description, `lang/*`, `README.md`, `bananas.ini` and `bananas_description.txt`.
   - Keep `LICENSE` (GPL v2; the build copies it into the set as license.txt) and the OpenGFX credits.
2. **Retune the three global knobs.** This alone changes the whole game's mood in an hour:
   - `scripts/nmlc_override.py`: the GRADE (`GRADE_SATURATION`, `GRADE_DARKEN`, `_lut()`). It is a palette
     remap of every remaining OpenGFX sprite. For cyberpunk you would map to dark, slightly blue-purple
     values. Keep the protected index ranges as they are (0–9, 198–205 company colour, 217–255 animated,
     80–87 on vehicles). `SGFX_NO_GRADE=1` builds without the grade.
   - `tools/sgfx/kit.py`: `grade()` (`SATURATION`, `DARKEN`, `FLAT_SATURATION`). It grades every material
     colour of the renders. Emissive materials and company colour are exempt, so neon signs stay bright.
   - `tools/sgfx/render.py`: the light. Sun energy and angle, sky colour and strength. For night and neon:
     weak cold sky, almost no sun, and emissive materials (`mat(..., emit=…)`) for signs and windows.
3. **Change materials before changing geometry.** Models take colours from `mat()` calls. Windows use
   `glz()` / `tex="glass"`, which varies per pane, and signs use `text()`, which handles any Unicode
   (Cyrillic, katakana…). A cyberpunk town is mostly the same blocks with dark glass, emissive signs,
   rooftop clutter, cables and holograms. Copy a model module, change its look, and point the jobs at it.
4. **Re-render everything:** `tools/sgfx/rebuild_all.sh`: painted tiles first, then the Blender jobs (GPU and CPU in parallel), the composites,
   the post steps, the sprite lists and the build. How long that takes and what else to know: [build.md](build.md#from-a-job-to-the-game).
   While iterating, render one area: `tools/sgfx/rebuild_all.sh --only town`.
5. **Then replace what must look different**, in this order: town houses (most visible), roads and
   ground, vehicles, industries, the rest. Future rail types should look as if the theme's own country had built them.
6. **Parallel work with several agents works well.** Read [agents.md](agents.md) first.

Then [check](testing.md), get it [reviewed](qa.md#the-review-process), and only then [release](release.md). Begin at version 0.x.
