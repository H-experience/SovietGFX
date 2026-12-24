# Making a new theme: the fast route

A new theme is a repo of its own that keeps SovietGFX as `upstream`, so that later improvements of the tools and docs can be merged
(`git fetch --no-tags upstream && git merge upstream/master`). In a *branch* of SovietGFX the two sets would overwrite each other's sprites.

```bash
git clone --no-tags -o upstream https://github.com/H-experience/SovietGFX MyGFX && cd MyGFX      # no tags: 1.0, 1.1 ... are SovietGFX's
git remote set-url --push upstream no-push
# set up the machine (build.md), then
. tools/sgfx/env.sh && python3 tools/sgfx/rename_set.py MyGFX MYGX --url https://github.com/YOU/MyGFX --author YOU
git add -A && git commit -m "MyGFX, based on SovietGFX" && make -j8 bundle
```

On GitHub make an empty repo and push to it (`git remote add origin ...`). GitHub's own Fork button doesn't work inside the same account.
[Set up the machine](build.md#set-up-a-machine-once) first. Then, in this order:

1. **Rename the set first,** with `rename_set.py` as above. It changes `Makefile.config`, the GRF id, `lang/`, `bananas.ini`, `.gitignore` and the
   changelog, and prints the texts that a person must write. The scripts take the name from `Makefile.config`. Keep `LICENSE` (GPL v2) and the credits of
   OpenGFX and SovietGFX. Files and folders called `sgfx` or `sprites/soviet` can keep their names: merging from upstream needs them.
   Then go through [design.md](design.md) and sort its rules: those about readability, scale, repetition, track and ground hold for every theme;
   those about roofs, signs, materials, trees and future rail are Soviet and need their counterpart. Write that down **before** the first model, with
   sources: which place, which years, what the three climates stand for, what a player must recognise at 1x.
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
