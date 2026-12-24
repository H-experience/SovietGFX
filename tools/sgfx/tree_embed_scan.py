"""Run inside Blender: tools/sgfx/blend.sh tools/sgfx/tree_embed_scan.py OUT.json [MODEL ...]

Builds (does not render) every job that is not a tree or a vehicle and records which ones plant
landscape trees through models/treeplace.py: {id: [[species, h, snow, stage], ...]}. Lists the
sprites that must be re-rendered when the tree models change."""
import importlib, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy, kit, jobs
from models import treeplace

argv = sys.argv[sys.argv.index("--") + 1:]
out, only = argv[0], set(argv[1:])
orig = treeplace.place
log = []


def place(x, y, species="birch", h=None, stage=3, seed=1, snow=False):
    log.append([species, h, snow, stage])
    return orig(x, y, species, h=h, stage=stage, seed=seed, snow=snow)


treeplace.place = place
SKIP = {"terrain_trees", "climate_trees", "terrain_ground", "water_painted", "extra_found", "empty", "test"}
res, errs = {}, {}
for job in jobs.JOBS:
    if job["model"] in SKIP or "dir" in job or (only and job["model"] not in only):
        continue
    kit.reset()
    log.clear()
    try:
        importlib.import_module("models." + job["model"]).build(**job.get("args", {}))
    except Exception as e:                       # painted / special models
        errs[job["id"]] = "%s: %s" % (job["model"], e)
        continue
    if log:
        res[job["id"]] = dict(model=job["model"], args=job.get("args", {}), trees=list(log))
json.dump(dict(trees=res, errors=errs), open(out, "w"), indent=1, default=str)
print("SCAN", len(res), "with trees,", len(errs), "errors", flush=True)
print("ALL DONE", flush=True)
