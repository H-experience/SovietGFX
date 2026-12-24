"""Run inside Blender: tools/sgfx/blend.sh tools/sgfx/track_layers.py OUTDIR

Renders the two layers of every junction overlay piece (models/infra_rail.py track parts
"osleepers" and "orails") to OUTDIR/S_<piece>.png and OUTDIR/R_<piece>.png, with render.py's
camera, light and canvas. infra_post.py composes the overlays 1005-1010 from them and puts the
cut-out sleeper bits into the junction grounds 1018-1022 (and their climate copies).
Normally started by infra_post.py itself when the layers are missing or older than the model.
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
src = open(os.path.join(HERE, "render.py")).read()
src = src[:src.rindex("main()")]                 # render.py's setup() without running its job loop
g = {"__name__": "render_setup", "__file__": os.path.join(HERE, "render.py")}
exec(compile(src, g["__file__"], "exec"), g)

import bpy
import kit
from models import infra_rail


def main():
    outdir = sys.argv[sys.argv.index("--") + 1]
    os.makedirs(outdir, exist_ok=True)
    g["setup"]()
    for piece in infra_rail.PIECES:
        for layer, parts in (("S", "osleepers"), ("R", "orails")):
            kit.reset()
            for o in list(bpy.data.objects):
                if o.type == "MESH":
                    bpy.data.objects.remove(o, do_unlink=True)
            infra_rail.build("track", tracks=(piece,), parts=parts)
            bpy.context.scene.render.filepath = os.path.join(outdir, "%s_%s.png" % (layer, piece))
            bpy.ops.render.render(write_still=True)
            print("rendered layer", layer, piece, flush=True)


main()
print("ALL DONE", flush=True)
