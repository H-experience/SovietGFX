"""Run inside Blender: tools/sgfx/blend.sh tools/sgfx/tree_species_render.py OUTDIR SPEC...

Renders single trees for a species contact sheet (tree_species_sheet.py), without jobs:
SPEC = species[:stage[:flags[:seed]]] with flags any of s (snow), a (autumn), t (street), w (the landscape's wood_trees.py); output OUTDIR/<SPEC>.png
(':' replaced by '_'). Same camera, light and canvas as render.py."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
src = open(os.path.join(HERE, "render.py")).read().rsplit("\nmain()", 1)[0]
g = {"__file__": os.path.join(HERE, "render.py"), "__name__": "render_lib"}
exec(compile(src, "render.py", "exec"), g)
import bpy, kit
from models import terrain_trees, climate_trees

argv = sys.argv[sys.argv.index("--") + 1:]
out = argv[0]
os.makedirs(out, exist_ok=True)
g["setup"]()
for spec in argv[1:]:
    p = spec.split(":")
    sp, st, fl = p[0], int(p[1]) if len(p) > 1 else 3, p[2] if len(p) > 2 else ""
    kit.reset()
    g["size"](160, 320)
    if sp in terrain_trees.SIZE and "s" not in fl:
        terrain_trees.build(species=sp, stage=st, seed=int(p[3]) if len(p) > 3 else 11, autumn="a" in fl, street="t" in fl, wood="w" in fl)
    else:
        climate_trees.build(species=sp, stage=st, seed=int(p[3]) if len(p) > 3 else 11, snow="s" in fl, street="t" in fl, autumn="a" in fl, wood="w" in fl)
    bpy.context.scene.render.filepath = os.path.join(out, spec.replace(":", "_") + ".png")
    bpy.ops.render.render(write_still=True)
    print("rendered", spec, flush=True)
print("ALL DONE", flush=True)
