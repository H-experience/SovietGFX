"""Run inside Blender: tools/sgfx/blend.sh tools/sgfx/render.py OUTDIR [--glow] [ID ...]

Renders every job in jobs.JOBS (or only the given sprite ids) to OUTDIR/<id>.png as RGBA at
SS times the game resolution. The world origin (the tile's north corner, or a vehicle's
position) lands on pixel edge (W/2, H/2) of the 1x canvas; palettize.py relies on that.
Models with animated light (kit.glow) get a second picture OUTDIR/glow/<id>.png for glow.py; --glow makes only that one.
"""
import importlib, math, os, sys
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kit, jobs

SS = 4
PX_PER_M = 64 / math.sqrt(2) / kit.TILE      # the 64 px wide tile diamond
W, H = jobs.CANVAS                            # default 1x canvas, origin in the middle (per job: jobs.canvas)
DIRS = [(-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1)]  # N NE E SE S SW W NW


def setup():
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    if os.environ.get("SGFX_GPU"):          # SGFX_GPU=OPTIX or CUDA (needs blender.org's build)
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = os.environ["SGFX_GPU"]
        prefs.get_devices()
        for d in prefs.devices:
            d.use = d.type != "CPU"
        sc.cycles.device = "GPU"
    sc.cycles.samples = 128           # Debian's Blender has no OIDN; the SS box filter averages the rest
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 3
    sc.render.film_transparent = True
    sc.render.filter_size = 0.75
    size(W, H)
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = 0.0
    sc.render.threads_mode = "FIXED"
    sc.render.threads = int(os.environ.get("SGFX_THREADS") or 14)

    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    cam.data.clip_end = 1000
    cam.rotation_euler = (math.radians(60), 0, math.radians(135))
    fwd = cam.rotation_euler.to_matrix() @ Vector((0, 0, -1))
    cam.location = -fwd * 300
    sc.camera = cam
    size(W, H)

    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sc.collection.objects.link(sun)
    sun.data.energy = 2.6
    sun.data.angle = math.radians(14)   # overcast: soft shadows
    sun.rotation_euler = (-Vector((1.0, 0.35, 1.25))).to_track_quat("-Z", "Y").to_euler()

    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.66, 0.70, 0.76, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.85
    sc.world = world


def size(w, h):
    """Canvas of w x h px at 1x; the camera keeps PX_PER_M and the origin in the middle."""
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = w * SS, h * SS
    if sc.camera:
        sc.camera.data.ortho_scale = max(w, h) / PX_PER_M


_boxes = {}


def redraw_box(sid):
    """(least, greatest y - x in metres) for a sprite of the house, industry and object tables: what OpenTTD redraws
    when the tile changes (redraw_scan.py, tile_boxes.json), a hair less for the soft edge; None for other sprites."""
    if not _boxes:
        import json
        _boxes.update(json.load(open(os.path.join(HERE, "tile_boxes.json"))))
    e = _boxes.get(str(sid % 100000)) if sid < 300000 else None
    if not e:
        return None
    # 2 px per metre at 1x; the origin is drawn one pixel right of the corner (palettize.py), at (dx, dy) of the table
    at = [2 * (dy - dx) for dx, dy in e["at"]]
    return (-32 + 0.3 - 1 - min(at)) / 2.0, (32 - 0.3 - 1 - max(at)) / 2.0


def render(job, outdir, glow_only=False):
    kit.reset()
    kit.LOT = bool(job.get("lot"))        # plots on the landscape's own ground: the models draw no lawn (lots.py lays it under)
    size(*jobs.canvas(job))
    model = importlib.import_module("models." + job["model"])
    objs_before = set(bpy.data.objects)
    model.build(**job.get("args", {}))
    if kit.LOT:
        importlib.import_module("models.lots").finish(job)
    parts = [o for o in bpy.data.objects if o not in objs_before and o.type == "MESH"]
    box = redraw_box(job["id"])
    if box:                               # houses, industries, objects: nothing may lean out of the redrawn area
        from models import treeplace
        treeplace.keep_in_tile(parts, *box)
    if "dir" in job:                      # vehicles are built driving towards +X, centred on the origin
        vx, vy = DIRS[job["dir"]]
        ang = math.atan2(vy, vx)
        s = job.get("scale", 1.0)
        wx, wy = job.get("wshift", (0.0, 0.0))     # world shift after turning (lines a vehicle up with its lane)
        for o in parts:
            o.matrix_world = (__import__("mathutils").Matrix.Translation((wx, wy, 0.0)) @
                              __import__("mathutils").Matrix.Rotation(ang, 4, "Z") @
                              __import__("mathutils").Matrix.Scale(s, 4)) @ o.matrix_world
        if job.get("shadow"):             # palettize.py lays the contact shadow under the sprite
            import veh_shadow
            veh_shadow.outline(parts, s, os.path.join(outdir, "foot", "%s.json" % job["id"]))
    if not glow_only:
        path = os.path.join(outdir, "%s.png" % job["id"])
        bpy.context.scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        if hasattr(model, "after"):       # a model may finish its picture: depots.py moves the corner under a catenary mast
            model.after(job, path)
    kit.glow_pass(os.path.join(outdir, "glow", "%s.png" % job["id"]))


PAINTED = ("terrain_ground", "water_painted", "climate_ground", "extra_found")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    glow_only = "--glow" in argv
    argv = [a for a in argv if a != "--glow"]
    outdir, only = argv[0], {a for a in argv[1:]}
    os.makedirs(os.path.join(outdir, "glow"), exist_ok=True)
    bad = only - {str(j["id"]) for j in jobs.JOBS} - {j["model"] for j in jobs.JOBS}
    if bad:
        raise SystemExit("unknown ids or models: " + " ".join(sorted(bad)))
    setup()
    n = 0
    for job in jobs.JOBS:
        if only and str(job["id"]) not in only and job["model"] not in only:
            continue
        if job.get("lot_copy"):           # another climate's copy of a lot: same render (lots.py)
            continue
        if job["model"] in PAINTED:
            if only:
                raise SystemExit("%s is painted (%s), not rendered: use tools/sgfx/render.sh" % (job["id"], job["model"]))
            continue
        render(job, outdir, glow_only)
        n += 1
        print("rendered", job["id"], flush=True)
    print("ALL DONE rendered", n, flush=True)


main()
