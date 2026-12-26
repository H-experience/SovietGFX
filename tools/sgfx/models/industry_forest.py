"""The forest industry (OpenTTD gfx 16-17), temperate and sub-arctic. All 18 to 23 tiles of a forest are one gfx: they show the same
sprite until wood is taken away, then every tile goes its own way (felled, planted, young, pole wood, grown). So:

- each age has trees of its own at places of its own: a forest in use is a patchwork of five different pictures;
- a tile's trees are laid out as on a torus (layout() below): what stands at one edge belongs with what stands at the opposite one,
  so the wood runs on over the tile edges and shows neither gaps nor a clump or a stripe that comes back with every tile;
- crowns may lean over the tile's front and back edges, but not out of its 64 columns (redraw_scan.py): |y - x| + crown < 16.
The feet stay inside. The trees are the landscape's (models/wood_trees.py, 1.4), not those of treeplace.py.
"""
import math, random
import bpy
from mathutils import Matrix, Vector
from kit import mat, rod
from models.industry import NOCLIP, kind, blotch, bake, _objs
from models.industry_misc import log_stack, stump
from models.climate_industry_common import ckind

COLS = 15.2                 # |y - x| a crown may reach

SEED_TREES = ((1.4, 2.4, "pine", 13.4, 81), (1.0, 9.4, "birch", 10.4, 84))      # left standing on the cut
# bare crowns are brown spots in the white wood: one birch and one larch a tile, half a tile apart, or they line up
NORTH_MIX = tuple({4: "birch", 16: "aspen"}.get(k, "pine" if k % 3 == 1 else "spruce") for k in range(23))
NORTH = {"spruce": "sib_spruce", "pine": "sib_pine", "birch": "birch", "aspen": "larch"}


def layout(n, seed, mix, low, high):
    """n trees (x, y, species, height, seed) on the tile as a torus. On the screen the picture of a tile comes back every 32 px down
    and, half a period lower, every 32 px to the side. A line of trees of one kind below each other would make a stripe through the
    whole wood; so every tree gets a column of its own (u) and a depth (v) far from its neighbours' (golden-ratio steps), and mix,
    the order of species, is dealt out over the columns: every column shows light and dark crowns, tall and short ones in turn."""
    rnd = random.Random(seed)
    out = []
    for k in range(n):
        u, v = 16.0 * (k + rnd.uniform(0.1, 0.9)) / n, 32.0 * ((k * 0.6180339887 + seed * 0.37 + rnd.uniform(-0.03, 0.03)) % 1.0)
        for a, b in sorted(((u, v), (u - 16.0, (v + 16.0) % 32.0)), key=lambda q: abs(q[0])):
            if abs(a) + 0.8 <= b <= 31.2 - abs(a):
                break
        else:
            b = min(31.2 - abs(a), max(abs(a) + 0.8, b))
        h = low + (high - low) * ((k * 0.7548777 + 0.3 * seed) % 1.0)
        sp = mix[k % len(mix)]
        h *= {"spruce": 1.14, "pine": 0.96, "birch": 0.9, "aspen": 0.9}[sp]         # spires over the round crowns
        out.append(((b - a) / 2, (b + a) / 2, sp, h, seed * 40 + k))
    return out


def tree(x, y, species, h, seed, north=False):
    """One tree of the landscape, h metres high, its crown kept inside the tile's columns."""
    from models import terrain_trees, climate_trees
    from models.industry_vehicles import join
    before = set(bpy.data.objects)
    age = 1 if h < 5 else 2 if h < 9 else 3                    # young trees have a young tree's shape
    if north:
        climate_trees.build(species=NORTH[species], stage=age, seed=seed, snow=True, wood=True)
    else:
        terrain_trees.build(species=species, stage=age, seed=seed, wood=True)
    o = join([o for o in bpy.data.objects if o not in before], "nosnow_tree")
    top = max(v.co.z for v in o.data.vertices)
    turn = Matrix.Rotation(seed * 2.4, 4, "Z")
    o.data.transform(Matrix.Scale(h / top, 4) @ turn)
    r = max(abs(v.co.y - v.co.x) for v in o.data.vertices)
    u = max(-(COLS - r), min(COLS - r, y - x)) - (y - x)
    if abs(u) > 0.05:
        print("tree %s moved %.1f m into the tile's columns" % (species, u), flush=True)
    o.data.transform(Matrix.Translation((x - u / 2, y + u / 2, 0)))
    o["open_cut"] = True
    return o


def grass_tufts(seed, n, north):
    """Undergrowth: bilberry and fern under the trees, dry grass sticking out of the snow in the north."""
    from models import terrain_trees as T
    rnd = random.Random(seed)
    mats = T.leafmats(("#7e7244", "#6e643e") if north else ("#5a6c2a", "#4c5e24", "#6c7634"))
    L = T.Leaves()
    for _ in range(n):
        x, y = rnd.uniform(0.8, 15.2), rnd.uniform(0.8, 15.2)
        if abs(y - x) < 13.5:
            T.lobe(L, rnd, (x, y, 0.15), rnd.uniform(0.3, 0.55), mats, None, card=0.2, density=0.5 if north else 0.8, sz=0.8, up=0.5)
    L.flush()


def planting(seed, north):
    """Set trees in loose rows along the furrows, a few survivors of the old undergrowth between them."""
    rnd = random.Random(seed)
    soil = mat("#6a5638", tex="roof")
    for i in range(6):
        y0 = 1.5 + 2.6 * i
        if not north:
            for k in range(7):
                x = 0.9 + 2.3 * k + rnd.uniform(-0.3, 0.3)
                if abs(y0 - x) < 13.4 and rnd.random() < 0.8:
                    blotch(x, y0 + rnd.uniform(-0.15, 0.15), 0.62, 0.012 + 0.001 * k, soil, seed=seed + 9 * i + k, sx=1.7, sy=0.55)
        for k in range(6):
            x = 1.4 + 2.55 * k + rnd.uniform(-0.45, 0.45)
            y = y0 + rnd.uniform(-0.25, 0.25)
            if abs(y - x) < 13.2 and rnd.random() < 0.88:
                tree(x, y, "spruce" if (i + k // 2) % 3 else "pine", rnd.uniform(1.7, 2.9), 90 + (i * 6 + k) % 7, north)
    tree(3.6, 3.0, "birch", 4.4, 97, north)
    for (x, y) in ((6.6, 7.8), (11.8, 4.2), (13.0, 12.0), (5.0, 13.6)):
        stump(x, y, 0.26, 0.4)


def wood(age, north):
    if age == 0:
        planting(7, north)
        return
    for t in {1: lambda: layout(20, 5, ("birch", "spruce", "birch", "pine", "spruce"), 3.4, 6.2),
              2: lambda: layout(20, 3, ("pine", "birch", "pine", "spruce"), 7.0, 10.0),
              3: lambda: layout(23, 1, NORTH_MIX if north else ("spruce", "birch", "spruce", "pine", "spruce", "birch", "spruce", "aspen", "pine"), 10.0, 15.2)}[age]():
        tree(*t, north=north)
    grass_tufts(age, (0, 26, 20, 16)[age] // (2 if north else 1), north)
    if age == 1:
        for (x, y) in ((6.8, 2.8), (11.0, 9.6), (3.4, 6.6)):
            stump(x, y, 0.24, 0.35)
    if age == 2:                                                 # thinned this winter: a stack in the gap, one trunk still lying
        log_stack(8.8, 9.0, 11.6, 10.6, 3, r=0.2, along="x", seed=2)


def cut(north):
    """The clearing: two stacks of logs across each other, stumps where the trees stood, brushwood, the skidder with its load. Two
    seed trees were left and a few saplings have already come up at the edge."""
    from models.industry_vehicles import put, tdt55
    rnd = random.Random(5)
    if not north:
        for k, (x, y, r, c) in enumerate(((8.5, 7.8, 3.6, "#80622f"), (4.6, 10.4, 2.6, "#74582c"), (12.0, 6.4, 2.6, "#74582c"), (10.6, 11.6, 2.4, "#846838"))):
            blotch(x, y, r, 0.004 + 0.002 * k, mat(c, tex="roof"), seed=k + 3, n=17)
    log_stack(2.6, 5.0, 6.2, 10.4, 5, r=0.3, along="y", seed=4)
    log_stack(8.4, 10.4, 13.6, 13.0, 4, r=0.27, along="x", seed=6)
    put(tdt55, 11.4, 5.0, 0.0, 12.0)
    for (x, y) in ((1.2, 6.2), (3.4, 1.4), (6.2, 2.2), (8.6, 1.2), (12.8, 2.0), (14.4, 8.2), (7.4, 14.6), (2.2, 12.6), (5.0, 13.6), (14.8, 11.4), (7.2, 5.2)):
        stump(x, y, 0.24 + 0.08 * rnd.random(), 0.32 + 0.15 * rnd.random())
    br = [mat(c, tex="flat") for c in ("#5c4c34", "#6e5c3e", "#4c4430")]
    for (cx, cy) in ((6.6, 3.6), (11.6, 14.6), (1.6, 9.6)):         # heaps of brushwood
        for k in range(26):
            a, s, z = rnd.uniform(0, math.pi), rnd.uniform(0.5, 1.1), rnd.uniform(0.05, 0.55)
            x, y = cx + rnd.gauss(0, 0.45), cy + rnd.gauss(0, 0.35)
            rod(x - s * math.cos(a), y - s * math.sin(a), max(0.05, z - 0.2), x + s * math.cos(a), y + s * math.sin(a), z + rnd.uniform(0, 0.3), 0.045, br[k % 3])
    if north:
        from models.climate_industry_common import snowify
        bake(_objs(set()))
        snowify(set(), min_area=0.08, min_width=0.15, full=True)
    for t in SEED_TREES:
        tree(*t, north=north)
    for (x, y, sp, h, s) in ((3.0, 15.0, "spruce", 2.6, 92), (15.0, 5.6, "spruce", 3.2, 93), (10.0, 2.0, "birch", 3.8, 95), (0.8, 13.0, "birch", 3.0, 96)):
        tree(x, y, sp, h, s, north)
    grass_tufts(9, 12, north)


@kind
def forest_trees(age=3, part=(0, 0)):
    """Mixed taiga of spruce, pine, birch and aspen; age 0..3 grows it."""
    wood(age, False)


@kind
def forest_felled(part=(0, 0)):
    cut(False)


NOCLIP |= {"forest_trees", "forest_felled"}


@ckind(window=True)
def arctic_forest(age=3):
    """The same wood in the snow: Siberian spruce and stone pine, bare birches and larches."""
    wood(age, True)


@ckind(window=True)
def arctic_felled():
    cut(True)
