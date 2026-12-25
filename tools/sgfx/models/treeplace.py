"""Real trees inside building models: place(x, y, species, h=...) plants a tree of
models/wood_trees.py (broadleaves, pine and larch, in the planted shapes of its TOWN table), models/terrain_trees.py (spruce)
or models/climate_trees.py (Siberian spruce and pine, juniper). Use this instead of ball-and-stick trees."""
import bpy
from mathutils import Matrix
from models import terrain_trees, climate_trees, wood_trees


CITY = {"lime": ("lime", "maple", "chestnut")}          # what the gardeners planted: "lime" is one of these, by the seed


def place(x, y, species="birch", h=None, stage=3, seed=1, snow=False):
    """A tree standing at (x, y); h scales it to that height in metres (None: the species' own size)."""
    before = set(bpy.data.objects)
    if species in CITY:
        species = CITY[species][seed % len(CITY[species])]
    if species in wood_trees.TREES or species in wood_trees.TOWN:
        wood_trees.build(species, stage, seed, winter=snow, town=True, h=h)
    elif species in terrain_trees.SIZE:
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
    _tag(new)
    return new


_plants = [0]


def _tag(objs):
    """Mark the objects of one tree or bush as belonging together (keep_in_tile moves them as one)."""
    _plants[0] += 1
    for o in objs:
        o["plant"] = _plants[0]


SLIDE = 1.2          # metres (along x and along y) a tree may move before it is made smaller instead


def keep_in_tile(objs, left, right):
    """Trees and bushes that stick out sideways of the strip OpenTTD redraws for a tile (tools/sgfx/redraw_scan.py)
    slide back along the screen's horizontal, y - x staying between left and right (metres): the foot keeps its height
    in the picture. What a slide of SLIDE metres does not cure is cured by a smaller tree. Called by render.py."""
    from mathutils import Vector
    groups = {}
    for o in objs:
        if o.get("plant") is not None:
            groups.setdefault(o["plant"], []).append(o)
    for g in groups.values():
        co = [o.matrix_world @ v.co for o in g for v in o.data.vertices]
        if not co:
            continue
        us = [c.y - c.x for c in co]
        lo, hi = min(us), max(us)
        if lo >= left and hi <= right:
            continue
        out = max(left - lo, hi - right)
        slide = min(out, 2 * SLIDE) * (1 if lo < left else -1)
        low = min(c.z for c in co)
        foot = [c for c in co if c.z < low + 0.4]
        fx, fy = sum(c.x for c in foot) / len(foot), sum(c.y for c in foot) / len(foot)
        s = 1.0
        if out > 2 * SLIDE:                    # crown half-width left beside the (moved) trunk
            u0 = fy - fx
            s = (u0 + slide - left) / (u0 - lo) if lo < left else (right - u0 - slide) / (hi - u0)
        m = (Matrix.Translation((fx - slide / 2, fy + slide / 2, low)) @ Matrix.Scale(s, 4) @
             Matrix.Translation((-fx, -fy, -low)))
        for o in g:
            o.matrix_world = m @ o.matrix_world
        print("plant moved %.2f m into the tile%s" % (slide / 2, " and scaled %.2f" % s if s < 1 else ""), flush=True)


SHRUB = ("#5a7426", "#4e6a20", "#667a2a", "#6e7030")      # final albedo (terrain_trees.leafmat), dull summer scrub
SHRUB_DRY = ("#8a7a34", "#7e6e2e")


def shrub(x, y, z=0.0, r=0.8, seed=1, h=None, cols=SHRUB, dry=0.0, leaves=None):
    """A bush in the landscape trees' style instead of smooth balls: three to five uneven leaf-card lobes
    on dark irregular cores, spread over an irregular footprint at different heights, plus a few small
    sprays without a core sticking out of the outline (a ragged silhouette, never a round dome),
    r metres across, h tall (default 1.4 r). dry: share of dry brown leaves. leaves: a
    terrain_trees.Leaves to collect into (flush it yourself), else the bush is flushed at once."""
    import math, random
    rnd = random.Random(seed * 13 + int(x * 31 + y * 17))
    T = terrain_trees
    before = set(bpy.data.objects)
    h = h or r * 1.4
    cs = list(cols) + (list(SHRUB_DRY) if dry > 0 and rnd.random() < dry * 3 else [])
    mats = T.leafmats(cs)
    core = T.leafmat(T._shade(cols[0], 0.8))
    L = leaves or T.Leaves()
    card = max(0.2, 0.28 * r)
    ex, ey = rnd.uniform(0.7, 1.3), rnd.uniform(0.7, 1.3)          # an uneven, not round footprint
    a0 = rnd.uniform(0, 2 * math.pi)
    n = rnd.choice((3, 4, 4, 5))
    tops = []
    for k in range(n):
        a = a0 + 2 * math.pi * k / n + rnd.uniform(-0.5, 0.5)
        d = r * rnd.uniform(0.15, 0.5) if k else 0.0
        cx, cy = x + math.cos(a) * d * ex, y + math.sin(a) * d * ey
        rr = r * rnd.uniform(0.32, 0.55)
        cz = z + h * rnd.uniform(0.28, 0.5) + (h * 0.12 if k == 0 else 0.0)
        T.lobe(L, rnd, (cx, cy, cz), rr, mats, core, card=card, density=1.0,
               sz=h / (2 * r) * rnd.uniform(0.75, 1.15) + 0.25, up=0.3)
        tops.append((cx, cy, cz, rr))
    for _ in range(rnd.randint(3, 6)):                              # sprays poking out of the outline
        cx, cy, cz, rr = rnd.choice(tops)
        a = rnd.uniform(0, 2 * math.pi)
        up = rnd.uniform(-0.1, 0.9)
        p = (cx + math.cos(a) * rr * 0.95, cy + math.sin(a) * rr * 0.95, cz + up * rr * 0.9)
        T.lobe(L, rnd, p, r * rnd.uniform(0.14, 0.24), mats, None, card=card * 0.85, density=0.8, up=0.4)
    if leaves is None:
        L.flush()
        _tag([o for o in bpy.data.objects if o not in before])
