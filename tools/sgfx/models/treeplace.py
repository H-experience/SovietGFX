"""Real trees inside building models: place(x, y, species, h=...) plants the same tree the landscape uses
(models/terrain_trees.py for temperate species, models/climate_trees.py for the others), so trees in parks,
yards and around industries match the forests next to them. Use this instead of ball-and-stick trees."""
import bpy
from mathutils import Matrix
from models import terrain_trees, climate_trees


def place(x, y, species="birch", h=None, stage=3, seed=1, snow=False):
    """A tree standing at (x, y); h scales it to that height in metres (None: the species' own size)."""
    before = set(bpy.data.objects)
    if species in terrain_trees.SIZE:
        terrain_trees.build(species=species, stage=stage, seed=seed)
    else:
        climate_trees.build(species=species, stage=stage, seed=seed, snow=snow)
    new = [o for o in bpy.data.objects if o not in before]
    s = 1.0
    if h:
        top = max((o.matrix_world @ __import__("mathutils").Vector(c)).z for o in new for c in o.bound_box)
        s = h / top if top > 0 else 1.0
    m = Matrix.Translation((x, y, 0.0)) @ Matrix.Scale(s, 4)
    for o in new:
        o.matrix_world = m @ o.matrix_world
    return new


SHRUB = ("#5a7426", "#4e6a20", "#667a2a", "#6e7030")      # final albedo (terrain_trees.leafmat), dull summer scrub
SHRUB_DRY = ("#8a7a34", "#7e6e2e")


def shrub(x, y, z=0.0, r=0.8, seed=1, h=None, cols=SHRUB, dry=0.0, leaves=None):
    """A bush in the landscape trees' style instead of smooth balls: two or three overlapping leaf-card
    lobes on a dark irregular core (no visible spheres), r metres across, h tall (default 1.4 r).
    dry: share of dry brown leaves. leaves: a terrain_trees.Leaves to collect into (flush it yourself),
    else the bush is flushed at once."""
    import random
    rnd = random.Random(seed * 13 + int(x * 31 + y * 17))
    T = terrain_trees
    h = h or r * 1.4
    cs = list(cols) + (list(SHRUB_DRY) if dry > 0 and rnd.random() < dry * 3 else [])
    mats = T.leafmats(cs)
    core = T.leafmat(T._shade(cols[0], 0.8))
    L = leaves or T.Leaves()
    for k in range(rnd.choice((2, 3))):
        dx, dy = (rnd.random() - 0.5) * r * 0.7, (rnd.random() - 0.5) * r * 0.7
        rr = r * rnd.uniform(0.5, 0.68)
        T.lobe(L, rnd, (x + dx, y + dy, z + h * (0.4 + 0.12 * k)), rr, mats, core, card=max(0.22, 0.3 * r),
               density=1.1, sz=h / (2 * r) * rnd.uniform(0.85, 1.05) + 0.3, up=0.3)
    if leaves is None:
        L.flush()
