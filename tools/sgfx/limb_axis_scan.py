"""Run inside Blender: tools/sgfx/blend.sh tools/sgfx/limb_axis_scan.py OUT.json [MODEL ...]

Builds (does not render) every job and records each kit.limb / kit.rod call whose axis runs along
world Y (|d.y| >= 0.95 |d|) and checks, right after kit.limb returns, that the object really spans
p0..p1 in world space with the right radius (a vanishing or misplaced limb). Objects that the model
moves afterwards (treeplace trees, town part shifts) are not limb bugs, so nothing is checked later.
{id: {model, n_y, bad: [[p0, p1, problem], ...]}}."""
import importlib, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy, kit, jobs
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
out, only = argv[0], set(argv[1:])
orig = kit.limb
log = []


def check(ob, p0, p1, r0, r1):
    """None if the limb's vertices lie on circles of radius r0 / r1 round p0 / p1, else the problem."""
    p0, p1 = Vector(p0), Vector(p1)
    d = (p1 - p0).normalized()
    ws = [ob.matrix_world @ v.co for v in ob.data.vertices]
    if not ws:
        return "no vertices"
    for w in ws:
        t = (w - p0).dot(d)
        end, r = (p0, r0) if abs(t) < abs(t - (p1 - p0).length) else (p1, r1)
        off = w - end
        if abs(off.dot(d)) > 1e-3 or abs(off.length - r) > 1e-3 * max(1.0, r):
            return "vertex %s off (axial %.4f, radial %.4f vs r %.4f)" % (tuple(round(c, 3) for c in w),
                                                                         off.dot(d), off.length, r)
    return None


def limb(p0, p1, r0, r1, m, n=10, smooth=True):
    ob = orig(p0, p1, r0, r1, m, n=n, smooth=smooth)
    d = Vector(p1) - Vector(p0)
    if d.length > 1e-6 and abs(d.y) >= 0.95 * d.length:
        log.append((tuple(p0), tuple(p1), check(ob, p0, p1, r0, r1)))
    return ob


kit.limb = limb
import glob
for f in sorted(glob.glob(os.path.join(HERE, "models", "*.py"))):    # every model module, then rebind
    n = os.path.basename(f)[:-3]                                       # their `from kit import limb`
    try:
        importlib.import_module("models." + n)
    except Exception as e:
        print("import", n, e)
for n, m in list(sys.modules.items()):
    if n.startswith("models.") and getattr(m, "limb", None) is orig:
        m.limb = limb
SKIP = {"terrain_ground", "water_painted", "extra_found", "climate_ground", "empty", "test"}
res = {}
for job in jobs.JOBS:
    if job["model"] in SKIP or (only and job["model"] not in only):
        continue
    kit.reset()
    log.clear()
    mod = importlib.import_module("models." + job["model"])      # (kit.rod calls the patched kit.limb)
    try:
        mod.build(**job.get("args", {}))
    except Exception as e:
        res[job["id"]] = dict(model=job["model"], error=str(e))
        continue
    if not log:
        continue
    bad = [[p0, p1, pr] for p0, p1, pr in log if pr]
    res[job["id"]] = dict(model=job["model"], n_y=len(log), bad=bad)
json.dump(res, open(out, "w"), indent=1, default=str)
print("SCAN", len(res), "jobs with Y-axis limbs,", sum(1 for v in res.values() if v.get("bad")), "with broken ones", flush=True)
print("ALL DONE", flush=True)
