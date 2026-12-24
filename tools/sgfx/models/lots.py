"""Things lying about in a yard, for the plots of lots_spec.LOTS: build(of=ID) renders a ground sprite's props on a shadow
catcher (tools/sgfx/lots.py puts the landscape's ground and the painted paths and beds under them); finish(job) adds the
props and the catcher to a house that brings its own plot. No lawn, no soil here: ground is never rendered.
"""
import math
import random
import bpy
import kit
from kit import box, cyl, mat

TILE = kit.TILE


def _wood():
    return mat("#7c6448", tex="wood")


def bench(x, y, along="y"):
    w, l = mat("#8c6440", tex="wood"), mat("#8c8a84", tex="panel")
    sx, sy = (0.5, 1.8) if along == "y" else (1.8, 0.5)
    box(x, y, 0.42, x + sx, y + sy, 0.52, w)
    if along == "y":
        box(x - 0.08, y, 0.62, x, y + sy, 0.95, w)
        for k in (0.15, 1.5):
            box(x + 0.05, y + k, 0, x + 0.45, y + k + 0.15, 0.42, l)
    else:
        box(x, y - 0.08, 0.62, x + sx, y, 0.95, w)
        for k in (0.15, 1.5):
            box(x + k, y + 0.05, 0, x + k + 0.15, y + 0.45, 0.42, l)


def _log(p, q, r, m, n=7):
    from models.climate_town import limb
    limb(p, q, r, r, m, n=n)


def wood(x, y, l, along="x", seed=1):
    """A stack of split firewood under a strip of roofing felt."""
    rnd = random.Random(seed + int(x * 7))
    ms = [mat(c, tex="wood") for c in ("#9c7c50", "#866844", "#ac8c60")]
    n = int(l / 0.24)
    for j in range(4):
        for i in range(n):
            u, z = i * 0.24 + 0.12, 0.12 + j * 0.22
            m = rnd.choice(ms)
            if along == "x":
                _log((x + u, y, z), (x + u, y + 0.75, z), 0.115, m, 6)
            else:
                _log((x, y + u, z), (x + 0.75, y + u, z), 0.115, m, 6)
    f = mat("#4c4945", tex="roof")
    box(x - 0.1, y - 0.08, 0.95, x + (l if along == "x" else 0.75) + 0.1, y + (0.75 if along == "x" else l) + 0.08, 1.0, f)


def logs(x, y, l):
    """Birch and pine trunks dropped off for the winter."""
    ms = [mat(c, tex="wood") for c in ("#7a5c40", "#c4c0b0", "#866844")]
    for k, (dx, z) in enumerate(((0.0, 0.17), (0.38, 0.17), (0.76, 0.17), (0.19, 0.48), (0.57, 0.48), (1.25, 0.15))):
        _log((x + dx, y + 0.1 * (k % 3), z), (x + dx + (0.25 if k == 5 else 0), y + l - 0.12 * (k % 2), z), 0.17, ms[k % 3], 8)


def chopping(x, y):
    m = mat("#9c7c50", tex="wood")
    cyl(x, y, 0, 0.45, 0.3, m, n=10)
    rnd = random.Random(3)
    for k in range(9):
        a, d = rnd.uniform(0, 6.28), rnd.uniform(0.5, 1.3)
        px, py = x + d * math.cos(a), y + d * math.sin(a)
        _log((px, py, 0.08), (px + 0.35 * math.cos(a * 3), py + 0.35 * math.sin(a * 3), 0.08), 0.08, m, 5)


def laundry(x0, y0, x1, y1):
    """Two posts, a line, sheets and shirts."""
    p = mat("#6c6458", tex="wood")
    for (x, y) in ((x0, y0), (x1, y1)):
        box(x - 0.07, y - 0.07, 0, x + 0.07, y + 0.07, 1.9, p)
    al = abs(x1 - x0) > abs(y1 - y0)
    L = abs(x1 - x0) + abs(y1 - y0)
    u, k = 0.25, 0
    items = ((0.9, 1.1, "#dcd8cc"), (0.45, 0.7, "#8c9cb4"), (0.8, 1.0, "#d4d0c4"), (0.4, 0.6, "#b07468"), (0.5, 0.75, "#ccc4a8"))
    while u < L - 0.4:
        w, h, c = items[k % 5]
        w = min(w, L - 0.15 - u)
        m = mat(c, tex="plaster")
        if al:
            box(x0 + u, y0 - 0.02, 1.75 - h, x0 + u + w, y0 + 0.02, 1.75, m)
        else:
            box(x0 - 0.02, y0 + u, 1.75 - h, x0 + 0.02, y0 + u + w, 1.75, m)
        u += w + 0.16
        k += 1


def carpet(x, y):
    """The carpet-beating frame every Soviet courtyard has, with a carpet on it."""
    s = mat("#6c7078", metal=0.5, tex="metal")
    for d in (0.0, 2.2):
        box(x - 0.05, y + d - 0.05, 0, x + 0.05, y + d + 0.05, 1.7, s)
    box(x - 0.04, y, 1.62, x + 0.04, y + 2.2, 1.7, s)
    box(x + 0.05, y + 0.4, 0.55, x + 0.1, y + 1.7, 1.73, mat("#a04838", tex="plaster"))
    box(x + 0.1, y + 0.6, 0.75, x + 0.12, y + 1.5, 1.5, mat("#c09060", tex="flat"))


def well(x, y):
    """A log well with a little gabled roof."""
    m, r = _wood(), mat("#5c4c3c", tex="wood")
    for k in range(4):
        z = k * 0.22
        for s in (-0.6, 0.6):
            box(x - 0.75, y + s - 0.1, z, x + 0.75, y + s + 0.1, z + 0.2, m)
            box(x + s - 0.1, y - 0.75, z + 0.02, x + s + 0.1, y + 0.75, z + 0.21, m)
    box(x - 0.5, y - 0.5, 0, x + 0.5, y + 0.5, 0.6, mat("#2c2824", tex="flat"))
    for s in (-0.62, 0.62):
        box(x - 0.06, y + s - 0.06, 0.8, x + 0.06, y + s + 0.06, 1.9, m)
    _log((x, y - 0.6, 1.35), (x, y + 0.6, 1.35), 0.11, m)
    kit.gable(x - 0.75, y - 0.85, x + 0.75, y + 0.85, 1.85, 0.6, r, along="y", over=0.08)


def barrel(x, y):
    cyl(x, y, 0, 0.9, 0.34, mat("#5c6c70", rough=0.6, metal=0.4, tex="metal"), n=14)
    cyl(x, y, 0.9, 0.905, 0.29, mat("#30383c", rough=0.2, tex="flat"), n=14)
    cyl(x + 0.75, y + 0.3, 0, 0.3, 0.18, mat("#a8acb0", metal=0.5, tex="metal"), n=10)


def sandbox(x, y):
    m = mat("#b06c40", tex="wood")
    box(x + 0.1, y + 0.1, 0, x + 1.7, y + 1.7, 0.14, mat("#c4a878", tex="roof"))
    for (a, b, c, d) in ((0, 0, 1.8, 0.12), (0, 1.68, 1.8, 1.8), (0, 0.12, 0.12, 1.68), (1.68, 0.12, 1.8, 1.68)):
        box(x + a, y + b, 0, x + c, y + d, 0.28, m)


def table(x, y):
    w = _wood()
    box(x - 0.9, y - 0.35, 0.68, x + 0.9, y + 0.35, 0.75, mat("#947454", tex="wood"))
    for d in (-0.75, 0.75):
        box(x - 0.9, y + d - 0.14, 0.4, x + 0.9, y + d + 0.14, 0.46, w)
        for e in (-0.7, 0.7):
            box(x + e - 0.05, y + d - 0.05, 0, x + e + 0.05, y + d + 0.05, 0.4, w)
    for e in (-0.6, 0.6):
        box(x + e - 0.06, y - 0.06, 0, x + e + 0.06, y + 0.06, 0.68, w)


VEG = {"potato": (("#4e6a20", "#5a7426", "#466018"), 0.30, 0.42), "cabbage": (("#74884c", "#80925a", "#62783c"), 0.27, 0.26)}


def veg(x0, y0, x1, y1, pitch=0.8, sort="potato", axis="y", seed=1):
    """Plants on the ridges of a painted bed (lots_spec.rows with the same numbers)."""
    from models import terrain_trees, treeplace
    cols, r, h = VEG[sort]
    rnd = random.Random(int(x0 * 11 + y0 * 5) + seed)
    L = terrain_trees.Leaves()
    a0, a1, b0, b1 = (x0, x1, y0, y1) if axis == "y" else (y0, y1, x0, x1)
    u = a0 + pitch / 2
    while u < a1 - 0.15:
        v = b0 + 0.25
        while v < b1 - 0.15:
            if rnd.random() > 0.08:                          # a gap here and there
                p = (u + rnd.uniform(-0.05, 0.05), v) if axis == "y" else (v, u + rnd.uniform(-0.05, 0.05))
                k = rnd.uniform(0.8, 1.15)
                treeplace.shrub(p[0], p[1], 0.0, r * k, seed=rnd.randrange(999), h=h * k, cols=cols, leaves=L)
            v += 0.62
        u += pitch
    L.flush()


def flowers(x0, y0, x1, y1):
    """A bed of phlox and marigolds: low leaves, blossoms on top."""
    from models import terrain_trees as T, treeplace
    rnd = random.Random(int(x0 * 13 + y0 * 7))
    L = T.Leaves()
    blooms = [T.leafmats([c]) for c in ("#c8543c", "#d8a440", "#d8d0c4", "#b85c80")]
    x = x0 + 0.25
    while x < x1 - 0.1:
        y = y0 + 0.25
        while y < y1 - 0.1:
            treeplace.shrub(x, y, 0.0, 0.25, seed=rnd.randrange(999), h=0.3, leaves=L)
            for _ in range(2):
                T.lobe(L, rnd, (x + rnd.uniform(-0.18, 0.18), y + rnd.uniform(-0.18, 0.18), 0.38), 0.1, rnd.choice(blooms), None, card=0.13, density=1.0, up=0.8)
            y += 0.42
        x += 0.42
    L.flush()


def pad(x0, y0, x1, y1, h):
    box(x0, y0, 0, x1, y1, h, mat("#7c7468", tex="panel"))


def walls(x0, y0, x1, y1, h):
    m = mat("#949494", tex="panel")
    for (a, b, c, d) in ((x0, y0, x0 + 0.4, y1), (x1 - 0.4, y0, x1, y1), (x0 + 0.4, y0, x1 - 0.4, y0 + 0.4), (x0 + 0.4, y1 - 0.4, x1 - 0.4, y1)):
        box(a, b, 0, c, d, h, m)


def bricks(x, y):
    m = mat("#a85c4c", tex="brick")
    box(x, y, 0, x + 1.2, y + 1.6, 0.7, m)
    box(x + 0.1, y + 1.9, 0, x + 1.1, y + 2.7, 0.35, m)


def planks(x, y):
    for k in range(5):
        box(x + 0.02 * k, y + 0.1 * (k % 2), 0.1 * k, x + 1.0, y + 4.0 - 0.15 * (k % 3), 0.1 * k + 0.08, mat(("#b09468", "#a08458")[k % 2], tex="wood"))


def oil(seed=3):
    """Oil stains round the wellhead, thin and dark."""
    rnd = random.Random(seed)
    for k in range(6):
        x, y, r = rnd.uniform(5.6, 9.6), rnd.uniform(11.0, 14.0), rnd.uniform(0.3, 0.9)
        cyl(x, y, 0, 0.004 + 0.001 * k, r, mat(("#2a2724", "#34302b")[k % 2], tex="roof"), n=18)


def _props(items, tile0):
    from models import climate_town as N, treeplace
    for it in items:
        k, a = it[0], it[1:]
        if k == "veg":
            veg(*a[:4], pitch=a[4], sort=a[5], axis=a[6] if len(a) > 6 else "y")
        elif k == "bush":
            treeplace.shrub(a[0], a[1], 0.0, a[2], seed=int(a[0] * 7 + a[1]))
        elif k == "pipes":
            before = set(bpy.data.objects)
            N.heating_main("x", 14.6, -1.0, 17.0, loop=6.0)
            for o in set(bpy.data.objects) - before:
                for v in o.data.vertices:
                    v.co.x += tile0[0]
                    v.co.y += tile0[1]
        elif k == "woodn":
            N.woodpile(a[0], a[1], l=a[2])
        elif k == "fence":
            N.picket(*a)
        else:
            globals()[k](*a)


def finish(job):
    """Props, the house's shadow and the shadow catcher for a job with a lot. render.py calls it after the model's build()."""
    import lots_spec
    from models import climate_town as N, town
    sp = lots_spec.LOTS[job["id"]]
    before = set(bpy.data.objects)
    _props(sp.props, sp.shift)
    new = lambda: [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    if sp.base == lots_spec.SNOW:
        N.snowfall(new(), t=0.14)
    bpy.context.view_layer.update()
    plot = (sp.shift[0], sp.shift[1], sp.shift[0] + TILE, sp.shift[1] + TILE)
    if (sp.area[2], sp.area[3]) != (TILE, TILE):
        town._clip(new(), *plot)
    if sp.flat and sp.foot:                       # the house is another sprite: here it only casts its shadow
        x0, y0, x1, y1 = sp.foot
        box(x0 + 0.1, y0 + 0.1, 0, x1 - 0.1, y1 - 0.1, sp.high, mat("#a09c90", tex="flat")).visible_camera = False
    if any(sp.shift) or any(sp.at):
        town._shift(new(), -sp.shift[0] - sp.at[0], -sp.shift[1] - sp.at[1])
    a, b = (-0.2, TILE + 0.2) if sp.flat else (0.0, TILE)
    kit.mesh([(a - sp.at[0], a - sp.at[1], 0), (b - sp.at[0], a - sp.at[1], 0), (b - sp.at[0], b - sp.at[1], 0), (a - sp.at[0], b - sp.at[1], 0)],
             [(0, 1, 2, 3)], mat("#8c8c80", tex="flat"), "lawn").is_shadow_catcher = True


def build(of):
    """A ground sprite: nothing but what finish() adds."""
