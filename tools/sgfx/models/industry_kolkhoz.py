"""Kolkhoz (OpenTTD gfx 33-38), temperate and sub-arctic; the sub-tropical grf has its cotton farm on the same tiles. What each tile
is follows from how often the three layouts use it:

gfx 33, 34  once, always side by side      kolkhoz_house   the board (правление); grain_point  silos, dryer and threshing floor
gfx 35      once or twice                  cow_shed        the whitewashed cowshed with its yard and cows
gfx 36      twice                          machine_shed    open wooden shed: combine, tractor
gfx 37      two to four times              plank_barn      weathered plank barn, low and quiet
gfx 38      two or three times             hay_yard        hay ricks and a tractor with its trailer: low and light
No stage sprites: the game shows the finished tile from the first day.
"""
import math, random
import numpy as np
import bpy
from mathutils import Vector, noise
from kit import box, cyl, cone, mat, rod, limb, mesh, text
from models.industry import kind, lattice, gate, CONC, CONC_D, STEEL_D, RUST_D, RED, WHITE

CREAM, TRIM, LIME = "#d8c498", "#ece6d6", "#dedbd0"
WOOD, WOOD_D, WOOD_L = "#9a8462", "#74604a", "#ac9268"
ZINC, ZINC_D = "#b9bdbb", "#8e9391"
HAY = ("#b8923a", "#94742c", "#ccaa50")


def planks(face, a, b, wall, z0, z1, col=WOOD, pitch=0.42, seed=0):
    """Upright boards on a wall, uneven in tone, with dark gaps. z1 may be a function of the position along the wall."""
    rnd = random.Random(seed)
    ms = [mat(c, tex="wood") for c in (col, _k(col, 0.88), _k(col, 1.1), _k(col, 0.97))]
    n = max(1, int((b - a) / pitch + 0.5))
    w = (b - a) / n
    for i in range(n):
        u = a + i * w
        top = z1(u + w / 2) if callable(z1) else z1
        t = 0.03 + 0.03 * rnd.random()
        q = (wall, u + 0.03, z0, wall + t, u + w - 0.03, top) if face == "x" else (u + 0.03, wall, z0, u + w - 0.03, wall + t, top)
        box(*q, ms[rnd.randrange(4)])


def _k(c, k):
    return "#%02x%02x%02x" % tuple(min(255, int(int(c[i:i + 2], 16) * k)) for i in (1, 3, 5))


def _straw(tris, n, mid, rnd):
    """Loose straw hanging down over a hay surface (triangles), in three tones."""
    cards = ([], [], [])
    for _ in range(n):
        a, b, c = (Vector(v) for v in tris[rnd.randrange(len(tris))])
        nn = (c - a).cross(b - a)
        if nn.length < 1e-6:
            continue
        nn.normalize()
        if nn.dot(a - Vector(mid)) < 0:
            nn = -nn
        if nn.x + nn.y + nn.z < 0.05:
            continue
        o = a + (b - a) * rnd.random() + (c - a) * rnd.random() + nn * 0.03
        d = Vector((rnd.uniform(-0.35, 0.35), rnd.uniform(-0.35, 0.35), -1.0))
        d = (d - nn * d.dot(nn)).normalized() * rnd.uniform(0.3, 0.8) + nn * rnd.uniform(0.0, 0.14)
        s = d.cross(nn).normalized() * 0.05
        cards[rnd.choice((0, 1, 1, 2))].append((o - s, o + s, o + d))
    for k, cs in enumerate(cards):
        mesh([tuple(v) for c in cs for v in c], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(cs))], mat(HAY[k], tex="flat"), "straw")


def _stack(cx, cy, r, h, prof, seed):
    rnd = random.Random(seed)
    n, zs = 28, 22
    vs = []
    for i in range(zs + 1):
        z = i / zs
        k = next(j for j in range(len(prof) - 1) if prof[j + 1][0] >= z - 1e-9)
        (za, ra), (zb, rb) = prof[k], prof[k + 1]
        q = ra + (rb - ra) * (z - za) / (zb - za)
        for j in range(n):
            a = 2 * math.pi * j / n
            p = Vector((math.cos(a) * 1.4 + seed * 3, math.sin(a) * 1.4, z * h * 0.9))
            w = q * r * (1 + 0.13 * noise.noise(p) + 0.05 * noise.noise(p * 3.3))
            vs.append((cx + w * math.cos(a) + 0.12 * z * r, cy + w * math.sin(a), z * h * (1 + 0.04 * noise.noise(p * 1.3))))
    fs = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(zs) for j in range(n)]
    fs.append(tuple(zs * n + j for j in range(n)))
    ob = mesh(vs, fs, mat(HAY[0], tex="roof"), "stack")
    for p in ob.data.polygons:
        p.use_smooth = True
    _straw([(vs[f[0]], vs[f[1]], vs[f[3]]) for f in fs[:-1]], int(230 * r * h / 3), (cx, cy, h * 0.3), rnd)
    limb((cx + 0.12 * r, cy, h * 0.9), (cx + 0.16 * r, cy, h + 0.75), 0.06, 0.04, mat("#75664e", tex="wood"), n=6)


def rick(x0, y0, x1, y1, h, seed=0, poles=True):
    """A hay rick: steep sides that lean out a little, a peaked top combed down by the rain, loose straw all over it. As long as
    it is wide it is a stack (стог): a blunt cone round its pole."""
    rnd = random.Random(seed)
    along_x = x1 - x0 >= y1 - y0
    L, W = (x1 - x0, y1 - y0) if along_x else (y1 - y0, x1 - x0)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    round_ = L < 1.25 * W
    prof = ((0.0, 0.82), (0.14, 0.90), (0.32, 1.0), (0.46, 0.97), (0.56, 0.84), (0.70, 0.60), (0.84, 0.35), (0.94, 0.15), (1.0, 0.03))
    if round_:
        prof = ((0.0, 0.80), (0.12, 0.92), (0.26, 1.0), (0.40, 0.95), (0.55, 0.78), (0.70, 0.55), (0.84, 0.31), (0.94, 0.13), (1.0, 0.04))
    pts = [(-r, z) for z, r in prof] + [(r, z) for z, r in reversed(prof[:-1])]
    fine = []
    for (a, za), (b, zb) in zip(pts, pts[1:]):
        fine += [(a + (b - a) * t / 4, za + (zb - za) * t / 4) for t in range(4)]
    fine.append(pts[-1])
    nl = max(8, int(L / 0.22))
    if round_:
        return _stack(cx, cy, W / 2, h, prof, seed)
    vs = []
    for i in range(nl + 1):
        t = 2.0 * i / nl - 1.0
        e = max(0.0, 1 - abs(t) ** 9) ** 0.5                  # rounded ends
        sag = 1.0 + 0.10 * noise.noise(Vector((t * 2.2 + seed * 3.1, 0.3, seed)))
        for (r, z) in fine:
            u = t * L / 2 * (1.0 - 0.16 * z)
            v, zz = r * W / 2 * e, z * h * (0.35 + 0.65 * e) * sag
            p = Vector((u * 1.3, v * 1.3, zz * 1.3 + seed * 5))
            k = 1 + 0.10 * noise.noise(p) + 0.05 * noise.noise(p * 3.1)
            v, zz = v * k, max(0.0, zz * (1 + 0.05 * noise.noise(p * 1.7)))
            vs.append((cx + u, cy + v, zz) if along_x else (cx + v, cy + u, zz))
    m = len(fine)
    f = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(nl) for j in range(m - 1)]
    ob = mesh(vs, f, mat(HAY[0], tex="roof"), "rick")
    for p in ob.data.polygons:
        p.use_smooth = True
    tris = [(vs[i * m + j], vs[(i + 1) * m + j], vs[i * m + j + 1]) for i in range(nl) for j in range(m - 1)]
    _straw(tris, int(330 * L * h / 8), (cx, cy, h * 0.3), rnd)
    if poles:                                                   # crossed poles hold the top down
        pm = mat("#75664e", tex="wood")
        for k in range(max(2, int(L / 1.6))):
            t = -0.36 + 0.72 * (k + 0.5) / max(2, int(L / 1.6))
            for s in (-1, 1):
                p0, p1 = (t * L + 0.1 * s, -0.10 * s * W, h * 1.05), (t * L + 0.3 * s, 0.46 * s * W, h * 0.55)
                g = (lambda q: (cx + q[0], cy + q[1], q[2])) if along_x else (lambda q: (cx + q[1], cy + q[0], q[2]))
                limb(g(p0), g(p1), 0.05, 0.05, pm, n=5)


_cows = {}


def cow(x, y, heading=0.0, seed=1, grazing=False, coat="bw"):
    """A cow, modelled as one body (models/sculpt_a.py Field): 2.4 m long; black-and-white or red-and-white."""
    from models.sculpt_a import Field
    f = Field((-1.6, -0.6, -0.1), (1.9, 0.6, 1.9), 0.026)
    f.ell((0.0, 0, 1.00), (0.80, 0.36, 0.37), None, 0.05)       # barrel
    f.ell((0.56, 0, 1.04), (0.40, 0.29, 0.40), None, 0.15)      # shoulders
    f.ell((-0.66, 0, 1.10), (0.42, 0.31, 0.32), None, 0.15)     # rump
    f.cap((-0.95, 0, 1.30), (0.60, 0, 1.30), 0.10, 0.11, 0.12)  # the straight back
    f.ell((-0.42, 0, 0.66), (0.22, 0.17, 0.16), None, 0.08)     # udder
    if grazing:
        n1, h0, h1 = (1.22, 0, 0.72), (1.30, 0, 0.48), (1.42, 0.0, 0.16)
    else:
        n1, h0, h1 = (1.26, 0, 1.44), (1.32, 0, 1.46), (1.66, 0.0, 1.24)
    f.cap((0.72, 0, 1.12), n1, 0.27, 0.16, 0.14)
    f.cap(h0, h1, 0.155, 0.095, 0.06)
    for s in (-1, 1):
        f.cap((h0[0] - 0.02, 0.10 * s, h0[2] + 0.08), (h0[0] - 0.10, 0.34 * s, h0[2] + 0.06), 0.05, 0.035, 0.03)      # ears
        f.cap((h0[0] - 0.04, 0.08 * s, h0[2] + 0.12), (h0[0] + 0.02, 0.17 * s, h0[2] + 0.30), 0.035, 0.016, 0.02)     # horns
        lead = 0.12 * s
        f.cap((0.62, 0.17 * s, 0.85), (0.62 + lead, 0.18 * s, 0.42), 0.13, 0.075, 0.08)
        f.cap((0.62 + lead, 0.18 * s, 0.42), (0.60 + lead, 0.18 * s, 0.0), 0.07, 0.06, 0.03)
        f.cap((-0.80, 0.18 * s, 0.95), (-0.92 - lead, 0.19 * s, 0.46), 0.17, 0.075, 0.08)
        f.cap((-0.92 - lead, 0.19 * s, 0.46), (-0.86 - lead, 0.19 * s, 0.0), 0.07, 0.06, 0.03)
    f.cap((-1.05, 0, 1.24), (-1.14, 0.03, 0.60), 0.04, 0.03, 0.03)       # tail
    ob = f.mesh(mat("#ded8ca", tex="flat"), "cow", smooth=2)
    ob.data.materials.append(mat({"bw": "#2c2927", "rw": "#8e4a2a"}[coat], tex="flat"))
    ob.data.materials.append(mat("#c49a88", tex="flat"))
    v = np.array([p.center for p in ob.data.polygons])
    for p, c in zip(ob.data.polygons, v):
        q = Vector((c[0] * 1.25 + seed * 9.1, c[1] * 0.9 + seed, c[2] * 1.0))
        dark = noise.noise(q) + 0.35 * noise.noise(q * 2.3) > (-0.06 if c[2] > 0.5 else 0.25)
        head = c[0] > h0[0] - 0.12
        if head:
            dark = abs(c[1]) > 0.045 or c[2] > h0[2] + 0.1
        p.material_index = 1 if dark else 2 if (c[2] < 0.66 and -0.62 < c[0] < -0.22 and abs(c[1]) < 0.17) or (head and c[0] > h1[0] + 0.03) else 0
    a, s = math.radians(heading), 1.12
    for vt in ob.data.vertices:
        px, py, pz = vt.co * s
        vt.co = (x + px * math.cos(a) - py * math.sin(a), y + px * math.sin(a) + py * math.cos(a), pz)
    return ob


def rail_fence(pts, h=1.15, col="#8c7c62", gap=None):
    """A paddock fence: split posts and three rails."""
    m = mat(col, tex="wood")
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        L = math.hypot(bx - ax, by - ay)
        n = max(1, int(L / 1.9 + 0.5))
        for i in range(n + 1):
            x, y = ax + (bx - ax) * i / n, ay + (by - ay) * i / n
            limb((x, y, 0), (x, y, h + 0.15), 0.085, 0.07, m, n=6)
        for z in (0.35, 0.72, 1.08):
            rod(ax, ay, z * h / 1.1, bx, by, z * h / 1.1, 0.055, m)


@kind
def kolkhoz_house():
    """The kolkhoz board: a cream plastered house on a stone foot, attic room under a red iron roof, a wooden porch, the flag."""
    from models.industry_detail import window_row, door
    from models.roofs import roof, stack
    from models.monuments import star
    x0, y0, x1, y1, z0, h = 3.0, 2.6, 11.2, 14.0, 0.8, 4.3
    pl, tr, wd = mat(CREAM, tex="plaster"), mat(TRIM, tex="flat"), mat("#55745e", tex="wood")
    box(x0 - 0.12, y0 - 0.12, 0, x1 + 0.12, y1 + 0.12, z0, mat("#8a857b", tex="panel"))
    box(x0, y0, z0, x1, y1, h, pl)
    box(x0 - 0.1, y0 - 0.1, h - 0.3, x1 + 0.1, y1 + 0.1, h, tr)
    for (a, b) in ((x1, y1), (x1, y0), (x0, y1)):
        box(a - 0.4, b - 0.4, z0, a + 0.06, b + 0.06, h, tr)
    c = 8.3
    window_row("x", x1, y1, z0 + 0.9, y0 + 0.5, c - 1.6, 2, w=1.2, h=1.6, frame="#f0ece0")
    window_row("x", x1, y1, z0 + 0.9, c + 1.6, y1 - 0.5, 2, w=1.2, h=1.6, frame="#f0ece0")
    window_row("y", x1, y1, z0 + 0.9, x0 + 0.5, x1 - 0.5, 3, w=1.2, h=1.6, frame="#f0ece0")
    sh = mat("#55745e", tex="flat")                             # green shutters
    for u in [y0 + 0.5 + (c - 2.1 - y0) * (i + 0.5) / 2 for i in range(2)] + [c + 1.6 + (y1 - 2.1 - c) * (i + 0.5) / 2 for i in range(2)]:
        for s in (-1, 1):
            box(x1, u + s * 0.62 - 0.19 + s * 0.19, z0 + 0.85, x1 + 0.07, u + s * 0.62 + 0.19 + s * 0.19, z0 + 2.55, sh)
    roof(x0, y0, x1, y1, h, 3.6, cover="tin", shape="gable", along="y", over=0.55, seed=4, paint="red", gable_m=wd, barge=TRIM, gutter=True)
    window_row("y", x1, y1, h + 0.7, 6.1, 8.1, 1, w=1.3, h=1.3, frame="#f0ece0")
    # porch in the middle of the front, with its own little gable
    px = x1 + 2.2
    box(x1, c - 1.5, 0, px, c + 1.5, z0, mat("#8c7a60", tex="wood"))
    for k in range(3):
        box(px, c - 0.9, 0, px + 0.9 - 0.3 * k, c + 0.9, z0 * (k + 1) / 4, mat("#9a8668", tex="wood"))
    door("x", x1, c, z=z0, w=1.3, h=2.2, colour="#6a4426", canopy=False, lamp=False)
    for y in (c - 1.35, c + 1.35):
        box(px - 0.22, y - 0.09, z0, px - 0.04, y + 0.09, h - 0.5, tr)
        rod(x1, y, z0 + 0.95, px - 0.1, y, z0 + 0.95, 0.05, tr)
    roof(x1 - 0.6, c - 1.5, px, c + 1.5, h - 0.5, 1.1, cover="tin", shape="gable", along="x", over=0.3, seed=2, paint="red", gable_m=wd, barge=TRIM, ridge=False)
    star(px + 0.34, c, h + 0.0, 0.32, mat(RED, tex="flat"), face="x")
    stack(6.0, 5.2, 7.3, h=1.3)
    stack(6.4, 11.4, 7.5, h=1.2)
    text("ПРАВЛЕНИЕ", x1 + 0.03, 3.0, h - 0.92, 0.5, mat("#7a2820", tex="flat"), face="x", depth=0.04, width=3.4)
    # flag at the porch
    st = mat("#a8a49a", metal=0.3, tex="metal")
    rod(13.0, 15.3, 0, 13.0, 15.3, 8.4, 0.07, st)
    n = 8
    vs = [(13.0 + 0.16 * math.sin(i * 0.9), 15.25 - 2.3 * i / n, z - 0.25 * (i / n) ** 1.5) for i in range(n + 1) for z in (6.9, 8.3)]
    mesh(vs, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)], mat("#b42a22", tex="flat"), "flag")
    # board of honour
    for y in (11.0, 13.4):
        box(13.6, y - 0.06, 0, 13.72, y + 0.06, 2.5, mat(TRIM, tex="flat"))
    box(13.58, 10.9, 0.9, 13.74, 13.5, 2.5, mat("#9c3428", tex="flat"))
    for k in range(3):
        box(13.74, 11.15 + 0.78 * k, 1.2, 13.78, 11.7 + 0.78 * k, 2.0, mat("#e4dcc8", tex="flat"))


def silo(x, y, r, h, seed=0):
    """A galvanised grain bin: corrugated rings, upright stiffeners, conical lid with its hatch, ladder, door."""
    m, d = mat(ZINC, rough=0.55, metal=0.25, tex="metal"), mat(ZINC_D, rough=0.6, metal=0.25, tex="metal")
    cyl(x, y, 0, 0.35, r + 0.25, mat(CONC, tex="panel"), n=28)
    n = 30
    k = max(4, int((h - 0.35) / 0.42))
    prof = []
    for i in range(k):                                           # the wave of the sheets
        z = 0.35 + (h - 0.35) * i / k
        prof += [(r, z), (r + 0.06, z + (h - 0.35) / k * 0.5)]
    prof.append((r, h))
    vs = [(x + q * math.cos(2 * math.pi * j / n), y + q * math.sin(2 * math.pi * j / n), z) for q, z in prof for j in range(n)]
    fs = [(a * n + j, a * n + (j + 1) % n, (a + 1) * n + (j + 1) % n, (a + 1) * n + j) for a in range(len(prof) - 1) for j in range(n)]
    mesh(vs, fs, m, "bin")
    for j in range(8):
        a = 2 * math.pi * (j + 0.3) / 8
        limb((x + (r + 0.07) * math.cos(a), y + (r + 0.07) * math.sin(a), 0.35), (x + (r + 0.07) * math.cos(a), y + (r + 0.07) * math.sin(a), h), 0.055, 0.055, d, n=4, smooth=False)
    cyl(x, y, h, h + r * 0.55, r + 0.16, m, n=n, r1=0.42)
    for j in range(12):
        a = 2 * math.pi * j / 12
        rod(x + (r + 0.12) * math.cos(a), y + (r + 0.12) * math.sin(a), h + 0.05, x + 0.44 * math.cos(a), y + 0.44 * math.sin(a), h + r * 0.55, 0.035, d)
    cyl(x, y, h + r * 0.55, h + r * 0.55 + 0.35, 0.45, d, n=14)
    a = 0.12
    for s in (-0.09, 0.09):
        px, py = x + (r + 0.22) * math.cos(a + s), y + (r + 0.22) * math.sin(a + s)
        rod(px, py, 0.35, px, py, h, 0.035, mat("#4c4e4c", tex="flat"))
    return h + r * 0.55 + 0.35


@kind
def grain_point():
    """The grain point (зерноток): two galvanised bins, the light dryer with its burner, a slim elevator between them, and the
    slate-roofed threshing floor in front with this year's grain."""
    from models.roofs import roof
    from models.industry_coal import loose_heap
    from models.industry_detail import cat_ladder, railing
    m, d = mat(ZINC, rough=0.55, metal=0.25, tex="metal"), mat(ZINC_D, rough=0.6, metal=0.25, tex="metal")
    t0 = silo(3.4, 4.0, 2.2, 7.2)
    t1 = silo(3.4, 9.4, 2.2, 7.2)
    # dryer: a galvanised box in sections, open at the foot, the burner house beside it
    x0, y0, x1, y1, h = 2.0, 12.4, 5.0, 15.2, 7.6
    box(x0, y0, 0.9, x1, y1, h, m)
    for (a, b) in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
        box(a - 0.1, b - 0.1, 0, a + 0.1, b + 0.1, h, d)
    for z in (0.9, 2.5, 4.1, 5.7, 7.3):
        box(x0 - 0.05, y0 - 0.05, z, x1 + 0.08, y1 + 0.08, z + 0.14, d)
    for z in (1.4, 3.0, 4.6, 6.2):                                # air slots, two short rows to a section
        for k in (0, 1):
            box(x1, y0 + 0.35, z + 0.42 * k, x1 + 0.05, y1 - 0.35, z + 0.42 * k + 0.13, mat("#6c706e", tex="flat"))
            box(x0 + 0.35, y1, z + 0.42 * k, x1 - 0.35, y1 + 0.05, z + 0.42 * k + 0.13, mat("#6c706e", tex="flat"))
    mesh([(x0 - .1, y0 - .1, h), (x1 + .1, y0 - .1, h), (x1 + .1, y1 + .1, h), (x0 - .1, y1 + .1, h), ((x0 + x1) / 2, (y0 + y1) / 2, h + 1.1)],
         [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], m, "cap")
    # elevator leg behind, its spouts to the bins and the dryer
    ex, ey, top = 6.2, 6.7, 11.4
    lattice(ex - 0.5, ey - 0.5, ex + 0.5, ey + 0.5, 0, top - 0.4, mat("#7e8481", metal=0.3, tex="metal"), t=0.06, step=1.9)
    box(ex - 0.28, ey - 0.2, 0, ex + 0.28, ey + 0.2, top, m)
    box(ex - 0.55, ey - 0.45, top - 0.5, ex + 0.55, ey + 0.45, top + 0.6, m)
    mesh([(ex - .6, ey - .5, top + .6), (ex + .6, ey - .5, top + .6), (ex + .6, ey + .5, top + .6), (ex - .6, ey + .5, top + .6), (ex - .6, ey, top + 1.0), (ex + .6, ey, top + 1.0)],
         [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5)], d, "hood")
    for q in ((3.4, 4.0, t0), (3.4, 9.4, t1), (3.5, 13.8, h + 1.0)):
        limb((ex, ey, top + 0.1), q, 0.13, 0.13, d, n=8)
    # threshing floor: posts, slate roof, golden heaps
    a0, b0, a1, b1, zh = 9.0, 2.2, 14.2, 14.2, 3.4
    box(a0 - 0.4, b0 - 0.4, 0, a1 + 0.6, b1 + 0.4, 0.14, mat("#a5a298", tex="panel"))
    pm = mat(WOOD_D, tex="wood")
    for y in np.linspace(b0 + 0.2, b1 - 0.2, 5):
        for x in (a0 + 0.2, a1 - 0.2):
            box(x - 0.13, y - 0.13, 0, x + 0.13, y + 0.13, zh, pm)
        for s in (-1, 1):
            if b0 < y + s * 0.9 < b1:
                rod(a1 - 0.2, y, zh - 0.9, a1 - 0.2, y + s * 0.9, zh - 0.05, 0.07, pm)
    box(a0, b0, 0, a0 + 0.2, b1, zh, mat(WOOD, tex="wood"))
    box(a1 - 0.32, b0, zh - 0.25, a1 - 0.08, b1, zh, pm)
    roof(a0, b0, a1, b1, zh, 1.7, cover="slate", shape="gable", along="y", over=0.5, seed=7, old=True, gable_m=mat(WOOD, tex="wood"))
    loose_heap([(12.2, 4.4, 1.35), (12.5, 7.6, 1.5), (12.0, 10.8, 1.3)], ("#c49a44", "#b48a38", "#d0a850"), seed=6, size=(0.05, 0.12))


@kind
def cow_shed():
    """The cowshed (коровник): long, whitewashed, slate roof with wooden air shafts; the cows are out in the yard."""
    from models.roofs import roof
    x0, y0, x1, y1, h = 1.4, 0.9, 8.2, 15.0, 3.1
    lm = mat(LIME, tex="plaster")
    box(x0, y0, 0, x1, y1, h, lm)
    foot = mat("#6e675a", tex="plaster")
    box(x1, y0, 0, x1 + 0.05, y1, 0.55, foot)
    box(x0, y1, 0, x1, y1 + 0.05, 0.55, foot)
    gl, fr = mat("#39404a", rough=0.15, metal=0.3, tex="flat"), mat("#8a9a9c", tex="flat")
    for k in range(6):
        y = y0 + 1.3 + k * 2.3
        if k == 3:
            continue
        box(x1, y - 0.6, 1.5, x1 + 0.05, y + 0.6, 2.3, gl)
        for u in (-0.6, 0, 0.6):
            box(x1 + 0.05, y + u - 0.04, 1.5, x1 + 0.08, y + u + 0.04, 2.3, fr)
    for (a, b) in ((7.4, 9.1),):                                  # the wide door to the yard, open
        box(x1, a, 0, x1 + 0.03, b, 2.5, mat("#25211d", tex="flat"))
        planks("x", a - 1.55, a - 0.05, x1 + 0.1, 0.1, 2.5, col="#5a7a74", seed=2)
    planks("y", 3.7, 5.9, y1 + 0.05, 0.1, 2.7, col="#5a7a74", seed=3)
    for x in (2.3, 7.2):
        box(x - 0.45, y1, 1.5, x + 0.45, y1 + 0.05, 2.3, gl)
        box(x - 0.04, y1 + 0.05, 1.5, x + 0.04, y1 + 0.08, 2.3, fr)
    r = roof(x0, y0, x1, y1, h, 2.5, cover="slate", shape="gable", along="y", over=0.5, seed=12, gable_m=mat(WOOD, tex="wood"))
    c = (x0 + x1) / 2
    for y in (3.4, 8.0, 12.6):
        box(c - 0.42, y - 0.42, h + 1.9, c + 0.42, y + 0.42, h + 3.4, mat(WOOD_L, tex="wood"))
        roof(c - 0.42, y - 0.42, c + 0.42, y + 0.42, h + 3.4, 0.4, cover="boards", shape="gable", along="y", over=0.18, seed=1, fresh=True)
    # the yard: fence, trough, cows
    rail_fence([(8.5, 0.7), (15.2, 0.7), (15.2, 15.2), (8.5, 15.2)])
    tm = mat("#8b8478", tex="panel")
    box(14.0, 3.0, 0.2, 14.7, 7.0, 0.62, tm)
    box(14.1, 3.1, 0.6, 14.6, 6.9, 0.66, mat(HAY[0], tex="roof"))
    for (x, y, a, s, g, coat) in ((11.0, 3.2, 20, 1, False, "bw"), (12.2, 6.2, -14, 3, True, "rw"), (10.8, 10.4, 80, 4, True, "bw"), (13.1, 12.2, 200, 6, False, "bw")):
        cow(x, y, a, seed=s, grazing=g, coat=coat)


@kind
def machine_shed():
    """An open machine shed of posts and planks with a slate roof; a combine has pulled out of it, a tractor stands inside."""
    from models.roofs import roof
    from models.industry_vehicles import put, niva, mtz80
    x0, y0, x1, y1, h = 1.6, 1.0, 8.4, 15.0, 4.1
    pm = mat(WOOD_D, tex="wood")
    box(x0, y0, 0, x0 + 0.2, y1, h, mat(WOOD, tex="wood"))
    box(x0, y0, 0, x1, y0 + 0.2, h, mat(WOOD, tex="wood"))
    box(x0, y1 - 0.2, 0, x1, y1, h, mat(_k(WOOD, 0.7), tex="wood"))
    planks("y", x0, x1, y1, 0, h, seed=5)
    box(x0, y0, 0, x1 - 0.3, y1, 0.05, mat("#4c4236", tex="roof"))
    box(x0 + 0.2, y0 + 0.2, h - 0.2, x1, y1 - 0.2, h, pm)
    for k in range(5):
        y = y0 + 0.2 + (y1 - y0 - 0.4) * k / 4
        box(x1 - 0.32, y - 0.15, 0, x1 - 0.02, y + 0.15, h, pm)
        for s in (-1, 1):
            if y0 < y + s < y1:
                rod(x1 - 0.17, y, h - 1.1, x1 - 0.17, y + s, h - 0.1, 0.08, pm)
    planks("x", y0 + 0.4, 4.3, x1, 0, h, col="#6b7f70", seed=8)    # one bay is a closed workshop
    box(x1 + 0.06, 1.9, 0, x1 + 0.12, 3.6, 2.7, mat("#4e5e54", tex="wood"))
    roof(x0, y0, x1, y1, h, 2.3, cover="slate", shape="gable", along="y", over=0.55, seed=21, gable_m=mat(WOOD, tex="wood"))
    put(mtz80, 6.6, 6.1, 0.0, 0.0, col="#3c6c9c")
    put(niva, 12.3, 11.2, 0.0, 0.0, col="#b03a28")
    # harrows leaning, drums of diesel
    dm = mat("#5a6c74", metal=0.3, tex="metal")
    for (x, y) in ((10.0, 2.0), (10.8, 2.3), (10.2, 2.9)):
        cyl(x, y, 0, 0.95, 0.32, dm, n=14)
        cyl(x, y, 0.45, 0.5, 0.35, mat("#46545a", tex="flat"), n=14)
    rm = mat(RUST_D, rough=0.7, metal=0.2, tex="metal")
    for k in range(4):                                            # a disc harrow
        limb((13.0, 2.2 + 0.7 * k, 0.4), (13.08, 2.2 + 0.7 * k, 0.4), 0.4, 0.4, rm, n=14)
        limb((14.2, 2.5 + 0.7 * k, 0.4), (14.28, 2.5 + 0.7 * k, 0.4), 0.4, 0.4, rm, n=14)
    rod(13.0, 2.0, 0.55, 13.0, 4.6, 0.55, 0.07, rm)
    rod(14.2, 2.2, 0.55, 14.2, 4.9, 0.55, 0.07, rm)
    rod(13.0, 3.3, 0.6, 15.2, 3.5, 0.5, 0.07, rm)


@kind
def plank_barn():
    """A plank barn along x, grey with age, its gate in the gable towards the road, a lean-to on the sunny side."""
    from models.roofs import roof
    x0, y0, x1, y1, h, rise = 1.4, 2.0, 13.2, 9.8, 3.6, 3.7
    base = mat(_k(WOOD, 0.72), tex="wood")
    box(x0, y0, 0, x1, y1, 0.4, mat("#7f7a70", tex="panel"))
    box(x0 + 0.05, y0 + 0.05, 0.4, x1 - 0.02, y1 - 0.02, h, base)
    c = (y0 + y1) / 2
    top = lambda y: h + rise * (1 - abs(y - c) / (c - y0 + 0.45)) - 0.05
    r = roof(x0, y0, x1, y1, h, rise, cover="slate", shape="gable", along="x", over=0.45, seed=31, old=True, gable_m=base)
    planks("x", y0, c - 1.75, x1, 0.4, top, seed=11)
    planks("x", c + 1.75, y1, x1, 0.4, top, seed=12)
    planks("x", c - 1.75, c + 1.75, x1, 3.7, top, seed=13)
    planks("y", x0, x1, y1, 0.4, h, seed=14)
    # double gate, one leaf ajar, and the hay hatch above
    planks("x", c - 1.7, c + 0.05, x1 + 0.06, 0.15, 3.6, col="#7c5a40", seed=15)
    box(x1 + 0.03, c + 0.05, 0.1, x1 + 0.06, c + 1.7, 3.6, mat("#1f1b17", tex="flat"))
    limb((x1 + 0.1, c + 1.72, 1.85), (x1 + 1.35, c + 2.35, 1.85), 0.05, 0.05, mat("#7c5a40", tex="wood"), n=4)
    mesh([(x1 + 0.08, c + 1.72, 0.15), (x1 + 1.45, c + 2.4, 0.15), (x1 + 1.45, c + 2.4, 3.55), (x1 + 0.08, c + 1.72, 3.55)], [(0, 1, 2, 3), (3, 2, 1, 0)], mat("#7c5a40", tex="wood"), "leaf")
    wt = mat("#d8d2c2", tex="flat")
    for z in (0.5, 3.2):
        box(x1 + 0.12, c - 1.65, z, x1 + 0.17, c, z + 0.16, wt)
    rod(x1 + 0.15, c - 1.6, 0.6, x1 + 0.15, c - 0.05, 3.25, 0.07, wt)
    box(x1 + 0.05, c - 0.75, 4.4, x1 + 0.1, c + 0.75, 5.7, mat("#1f1b17", tex="flat"))
    box(x1 + 0.08, c - 0.7, 4.4, x1 + 0.2, c + 0.7, 4.75, mat(HAY[0], tex="roof"))
    # lean-to along +Y with firewood and a cart
    lx0, lx1, ly = 2.4, 9.6, 12.4
    roof_m = mat("#8a8a83", tex="roof")
    mesh([(lx0, y1, 3.2), (lx1, y1, 3.2), (lx1, ly + 0.3, 2.2), (lx0, ly + 0.3, 2.2), (lx0, y1, 3.08), (lx1, y1, 3.08), (lx1, ly + 0.3, 2.08), (lx0, ly + 0.3, 2.08)],
         [(0, 1, 2, 3), (3, 2, 6, 7), (1, 5, 6, 2)], roof_m, "leanto")
    for k in range(9):
        x = lx0 + (lx1 - lx0) * k / 8
        rod(x, y1, 3.22, x, ly + 0.3, 2.22, 0.04, mat("#74746e", tex="flat"))
    for x in (lx0 + 0.2, (lx0 + lx1) / 2, lx1 - 0.2):
        box(x - 0.1, ly - 0.1, 0, x + 0.1, ly + 0.1, 2.15, mat(WOOD_D, tex="wood"))
    from models.lots import wood
    wood(3.4, ly - 0.6, 5.0, "x", 3)
    # milk churns and a ladder against the wall
    al = mat("#a6aaa8", rough=0.5, metal=0.4, tex="metal")
    for k in range(3):
        cyl(11.0 + 0.55 * k, 10.5, 0, 0.62, 0.2, al, n=12)
        cyl(11.0 + 0.55 * k, 10.5, 0.62, 0.8, 0.2, al, n=12, r1=0.12)
        cyl(11.0 + 0.55 * k, 10.5, 0.8, 0.88, 0.15, al, n=12)
    # box for potatoes at the far corner
    for k in range(3):
        box(12.4, 12.4 + 0.9 * k, 0, 13.5, 13.2 + 0.9 * k, 0.75, mat(WOOD_L, tex="wood"))
        box(12.5, 12.5 + 0.9 * k, 0.74, 13.4, 13.1 + 0.9 * k, 0.8, mat("#7a6644", tex="roof"))


@kind
def hay_yard():
    """The hay yard: a long rick, two stacks round their poles, and a tractor bringing the next load."""
    from models.industry_vehicles import put, mtz80
    rick(1.4, 1.2, 5.8, 10.6, 4.3, seed=3)
    rick(8.8, 1.2, 12.6, 5.0, 4.4, seed=8)
    rick(3.6, 11.8, 6.8, 15.0, 3.6, seed=5)
    put(mtz80, 13.2, 9.6, 0.0, 0.0, col="#b03a28", scale=0.95)
    # trailer with hay
    wd, dk = mat("#6f8a5c", tex="wood"), mat("#2a2826", tex="flat")
    box(6.6, 8.6, 0.85, 10.6, 10.6, 1.0, wd)
    for y in (8.6, 10.52):
        box(6.6, y, 1.0, 10.6, y + 0.08, 1.55, wd)
    for x in (6.6, 10.52):
        box(x, 8.6, 1.0, x + 0.08, 10.6, 1.55, wd)
    for x in (7.4, 9.8):
        for y in (8.62, 10.44):
            limb((x, y, 0.45), (x, y + 0.16, 0.45), 0.45, 0.45, dk, n=16)
            limb((x, y + 0.16, 0.45), (x, y + 0.18, 0.45), 0.2, 0.2, mat("#b8a468", tex="flat"), n=12)
    rod(10.6, 9.6, 0.8, 11.6, 9.6, 0.7, 0.07, dk)
    before = set(bpy.data.objects)
    rick(6.5, 8.45, 10.7, 10.75, 1.7, seed=9, poles=False)
    for o in set(bpy.data.objects) - before:
        for v in o.data.vertices:
            v.co.z += 1.2
    # pitchforks stuck in the big rick, loose hay on the ground
    pm = mat("#8c7850", tex="wood")
    limb((6.0, 5.4, 1.2), (7.0, 5.9, 2.6), 0.045, 0.045, pm, n=5)
    from models.industry import blotch
    for (x, y, r, s) in ((7.4, 6.0, 1.1, 1), (9.6, 12.6, 0.9, 2), (12.0, 6.6, 0.8, 4), (6.4, 13.4, 0.8, 6)):
        blotch(x, y, r, 0.03, mat(HAY[1], tex="roof"), seed=s)
