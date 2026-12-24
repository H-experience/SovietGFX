"""Run inside Blender: tools/sgfx/blend.sh tools/sgfx/mono_layers.py OUTDIR

Renders the three layers of every junction overlay piece of both rail types (models/infra_mono.py track
parts "S": the guideway with its top held out, "T": the top only, "D": its shadow on the ground) to OUTDIR/<rt>_<S|T|D>_<piece>.png
("monodark": the monorail with the dark edges of the sub-arctic),
with render.py's camera, light and canvas. mono_post.py composes the overlays and the junction grounds
from them; it starts this script itself when the layers are missing or stale.
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
src = open(os.path.join(HERE, "render.py")).read()
src = src[:src.rindex("main()")]
g = {"__name__": "render_setup", "__file__": os.path.join(HERE, "render.py")}
exec(compile(src, g["__file__"], "exec"), g)

import bpy
import kit
from models import infra_mono


def main():
    outdir = sys.argv[sys.argv.index("--") + 1]
    os.makedirs(outdir, exist_ok=True)
    g["setup"]()
    for name, rt, dark in (("mono", "mono", False), ("monodark", "mono", True), ("maglev", "maglev", False)):
        for piece in infra_mono.PIECES:
            for layer in "STDCGE":
                kit.reset()
                for o in list(bpy.data.objects):
                    if o.type == "MESH":
                        bpy.data.objects.remove(o, do_unlink=True)
                infra_mono.build("track", rt=rt, tracks=(piece,), parts=layer, dark=dark)
                bpy.context.scene.render.filepath = os.path.join(outdir, "%s_%s_%s.png" % (name, layer, piece))
                bpy.ops.render.render(write_still=True)
                print("rendered layer", rt, layer, piece, flush=True)


main()
print("ALL DONE", flush=True)
