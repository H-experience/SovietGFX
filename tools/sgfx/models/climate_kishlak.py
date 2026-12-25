"""The four village houses of the sub-tropics (0x51, sprites 4597-4600). Whole desert villages consist of them, so each has an
outline and a tone of its own and none is a landmark:

v0 pakhsa house, long side to the street, an aivan between its two rooms, apricots drying on the roof, a tandoor in the yard
v1 a felt yurt beside the clay winter house, rugs airing on a line, a two-wheeled arba
v2 courtyard house with a balakhana (the room on the upper floor) and a long aivan on carved posts, the yard under a vine
v3 chaikhana: tea beds (tapchan) with red quilts under a roof on posts, a hauz (pool) and a plane tree in front

Walls are pakhsa: rammed clay in courses of about 0.7 m, a little wider at the foot. Roofs are flat, clay and straw over poles
whose ends stick out of the wall.
"""
import math
import random
import kit
from kit import box, cyl, mat, mesh, text, limb
from models import treeplace
from models.town import gkind
from models.bld import FH_VILLAGE

CLAY = ("#dca858", "#d29e50", "#e2b062")          # sun-dried pakhsa, three courses
COPING = "#e6be78"
ROOFCLAY = "#a88444"                              # clay and straw, darker than the wall and greyer than the sand
TIMBER = "#805c3c"
DOORBLUE = "#3c7c9c"
SHADE = "#3a3028"
RUG = "#a03428"


def _wood(c=TIMBER):
    return mat(c, tex="wood")


def _hex(c, k):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(int(c[i:i + 2], 16) * k))) for i in (1, 3, 5))


def pakhsa(x0, y0, x1, y1, h, z0=0.0, batter=0.16, seed=1, white=False):
    """A rammed clay wall block in courses, leaning in towards the top, with slightly uneven edges."""
    rnd = random.Random(seed)
    n = max(1, round((h - z0) / 0.72))
    cols = ("#e4dccb", "#dfd6c4", "#e8e1d1") if white else CLAY

    def ring(z, extra=0.0):
        o = batter * (1 - (z - z0) / (h - z0)) + extra
        return (x0 - o, y0 - o, x1 + o, y1 + o)
    for k in range(n):
        za, zb = z0 + (h - z0) * k / n, z0 + (h - z0) * (k + 1) / n
        a, b = ring(za, 0.02 * (k % 2)), ring(zb, 0.02 * (k % 2))
        j = [rnd.uniform(-0.03, 0.03) for _ in range(4)]
        v = [(a[0], a[1], za), (a[2], a[1], za), (a[2], a[3], za), (a[0], a[3], za),
             (b[0], b[1], zb), (b[2] + j[0], b[1], zb), (b[2] + j[1], b[3] + j[2], zb), (b[0], b[3] + j[3], zb)]
        mesh(v, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)],
             mat(cols[(k + seed) % 3], tex="plaster"), "pakhsa")


def clay_roof(x0, y0, x1, y1, z, seed=1, faces="xy", poles=True, lip=0.28):
    """Clay and straw, a low rounded lip all round, worn paler patches, pole ends and one wooden rain spout."""
    rnd = random.Random(seed)
    lm = mat(COPING, tex="plaster")
    box(x0 + 0.2, y0 + 0.2, z - 0.1, x1 - 0.2, y1 - 0.2, z + 0.06, mat(ROOFCLAY, tex="roof"))
    for k in range(3):                                      # where fresh clay was rolled on
        cx, cy = rnd.uniform(x0 + 1, x1 - 1), rnd.uniform(y0 + 1, y1 - 1)
        blob(cx, cy, z + 0.062 + 0.004 * k, rnd.uniform(0.6, 1.1), mat(_hex(ROOFCLAY, 1.12), tex="roof"), k + seed)
    for (a, b, c, d) in ((x0 - 0.06, y0 - 0.06, x1 + 0.06, y0 + 0.24), (x0 - 0.06, y1 - 0.24, x1 + 0.06, y1 + 0.06),
                         (x0 - 0.06, y0 + 0.24, x0 + 0.24, y1 - 0.24), (x1 - 0.24, y0 + 0.24, x1 + 0.06, y1 - 0.24)):
        box(a, b, z - 0.08, c, d, z + lip, lm)
    if poles:
        w = _wood("#5c4630")
        if "x" in faces:
            y = y0 + 0.5
            while y < y1 - 0.3:
                limb((x1 - 0.1, y, z - 0.28), (x1 + 0.34, y, z - 0.28), 0.085, 0.085, w, n=6)
                y += 0.85
        if "y" in faces:
            x = x0 + 0.5
            while x < x1 - 0.3:
                limb((x, y1 - 0.1, z - 0.28), (x, y1 + 0.34, z - 0.28), 0.085, 0.085, w, n=6)
                x += 0.85


def blob(x, y, z, r, m, seed=0, n=11, sx=1.0, sy=1.0):
    rnd = random.Random(seed * 17 + 3)
    v = [(x + r * sx * k * math.cos(a), y + r * sy * k * math.sin(a), z)
         for a, k in ((2 * math.pi * i / n, rnd.uniform(0.75, 1.15)) for i in range(n))]
    mesh(v, [tuple(range(n))], m, "blob")


def wall(axis, at, a, b, h=1.7, seed=1, ends=True):
    """A yard wall of pakhsa with a rounded coping."""
    n = max(1, round((b - a) / 3.2))
    rnd = random.Random(seed)
    for k in range(n):                                      # built in lengths, none quite as high as the next
        p, q = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
        hh = h + rnd.uniform(-0.1, 0.1)
        r = (p, at - 0.2, q, at + 0.2) if axis == "x" else (at - 0.2, p, at + 0.2, q)
        pakhsa(*r, hh, batter=0.08, seed=seed + k)
        t = 0.27
        z = hh
        if axis == "x":
            v = [(p, at - t, z), (q, at - t, z), (q, at + t, z), (p, at + t, z), (p, at, z + 0.24), (q, at, z + 0.24)]
            f = [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)]
        else:
            v = [(at - t, p, z), (at + t, p, z), (at + t, q, z), (at - t, q, z), (at, p, z + 0.24), (at, q, z + 0.24)]
            f = [(1, 2, 5, 4), (3, 0, 4, 5), (0, 1, 4), (2, 3, 5), (0, 3, 2, 1)]
        mesh(v, f, mat(COPING, tex="plaster"), "coping")


def _p(face, w, u0, u1, z0, z1, d0, d1, m):
    if face == "x":
        return box(w + d0, u0, z0, w + d1, u1, z1, m)
    return box(u0, w + d0, z0, u1, w + d1, z1, m)


def door(face, w, c, z=0.0, wd=1.15, h=2.05, col=DOORBLUE):
    """A carved two-leaf door in a wooden frame."""
    _p(face, w, c - wd / 2 - 0.16, c + wd / 2 + 0.16, z, z + h + 0.16, 0.0, 0.2, _wood("#6a4a30"))
    for s in (0, 1):
        a = c - wd / 2 + s * wd / 2
        _p(face, w, a + 0.02, a + wd / 2 - 0.02, z + 0.05, z + h, 0.2, 0.25, mat(col, tex="wood"))
        for k in range(2):
            _p(face, w, a + 0.12, a + wd / 2 - 0.12, z + 0.25 + k * 0.95, z + 0.95 + k * 0.95, 0.25, 0.28, mat(_hex(col, 1.22), tex="wood"))


def window(face, w, c, z=0.85, wd=0.95, h=1.15, col=DOORBLUE):
    _p(face, w, c - wd / 2 - 0.13, c + wd / 2 + 0.13, z - 0.13, z + h + 0.13, 0.0, 0.2, mat(col, tex="wood"))
    _p(face, w, c - wd / 2, c + wd / 2, z, z + h, 0.2, 0.22, mat("#2c3440", rough=0.3, tex="flat"))
    f = mat("#9ca8a8", tex="flat")
    _p(face, w, c - 0.035, c + 0.035, z, z + h, 0.22, 0.26, f)
    _p(face, w, c - wd / 2, c + wd / 2, z + h * 0.6, z + h * 0.6 + 0.07, 0.22, 0.26, f)


def post(x, y, z0, z1, c="#94704a"):
    """A carved aivan post: stone foot, a swelling shaft that thins to the neck, a bracket under the beam."""
    box(x - 0.2, y - 0.2, z0, x + 0.2, y + 0.2, z0 + 0.18, mat("#b8ae9c", tex="panel"))
    m = _wood(c)
    h = z1 - z0
    prof = ((0.18, 0.08), (0.3, 0.16), (0.55, 0.17), (0.75, 0.11), (h * 0.8, 0.09), (h * 0.84, 0.15), (h, 0.11))
    for (za, ra), (zb, rb) in zip(prof, prof[1:]):
        cyl(x, y, z0 + za, z0 + zb, ra, m, n=10, r1=rb)
    box(x - 0.13, y - 0.5, z1 - 0.2, x + 0.13, y + 0.5, z1, m)
    box(x - 0.5, y - 0.13, z1 - 0.21, x + 0.5, y + 0.13, z1 - 0.01, m)


def rug(x0, y0, x1, y1, z, field=RUG, t=0.05, along="x"):
    """A Turkmen carpet lying flat: dark border, a pale line, a red field with a row of medallions."""
    box(x0, y0, z, x1, y1, z + t, mat("#54201c", tex="flat"))
    box(x0 + 0.14, y0 + 0.14, z + t, x1 - 0.14, y1 - 0.14, z + t + 0.01, mat("#d8c4a0", tex="flat"))
    box(x0 + 0.22, y0 + 0.22, z + t + 0.01, x1 - 0.22, y1 - 0.22, z + t + 0.02, mat(field, tex="flat"))
    L = (x1 - x0) if along == "x" else (y1 - y0)
    n = max(1, round(L / 0.8))
    for k in range(n):
        u = (k + 0.5) / n
        cx, cy = ((x0 + 0.2 + (x1 - x0 - 0.4) * u), (y0 + y1) / 2) if along == "x" else ((x0 + x1) / 2, y0 + 0.2 + (y1 - y0 - 0.4) * u)
        for r, c, e in ((0.24, "#d8c4a0", 0.02), (0.15, "#3c1c1c", 0.03)):
            mesh([(cx + r, cy, z + t + e + 0.002), (cx, cy + r, z + t + e + 0.002), (cx - r, cy, z + t + e + 0.002), (cx, cy - r, z + t + e + 0.002)],
                 [(0, 1, 2, 3)], mat(c, tex="flat"), "gul")


def hung_rug(axis, at, a, b, z1, h, field=RUG):
    """A rug over a line, seen from the visible side."""
    f = "x" if axis == "y" else "y"
    _p(f, at, a, b, z1 - h, z1, -0.05, 0.05, mat("#54201c", tex="flat"))
    _p(f, at, a + 0.1, b - 0.1, z1 - h + 0.12, z1 - 0.1, 0.05, 0.06, mat("#d8c4a0", tex="flat"))
    _p(f, at, a + 0.17, b - 0.17, z1 - h + 0.19, z1 - 0.17, 0.06, 0.07, mat(field, tex="flat"))
    n = max(1, round((b - a) / 0.6))
    for k in range(n):
        c, zc, r = a + (b - a) * (k + 0.5) / n, z1 - h / 2, 0.2
        for rr, col, e in ((r, "#d8c4a0", 0.075), (r * 0.6, "#3c1c1c", 0.08)):
            q = [(c + rr, zc), (c, zc + rr * 1.3), (c - rr, zc), (c, zc - rr * 1.3)]
            mesh([(at + e, u, z) if f == "x" else (u, at + e, z) for u, z in q], [(0, 1, 2, 3)], mat(col, tex="flat"), "gul")


def tapchan(x0, y0, w=2.6, d=2.4, field=RUG, quilt="#c8a048", seed=1, tray=True):
    """A tea bed: a wooden platform on legs with a railing at the back, a rug, quilts along three sides, a low table with the pot."""
    x1, y1 = x0 + w, y0 + d
    m = _wood("#8c6844")
    for x in (x0 + 0.1, x1 - 0.1):
        for y in (y0 + 0.1, y1 - 0.1):
            box(x - 0.08, y - 0.08, 0, x + 0.08, y + 0.08, 0.5, m)
    box(x0, y0, 0.42, x1, y1, 0.58, m)
    rug(x0 + 0.08, y0 + 0.08, x1 - 0.08, y1 - 0.08, 0.58, field=field, t=0.03)
    for (a, b, c, e) in ((x0 + 0.1, y0 + 0.12, x0 + 0.75, y1 - 0.12), (x0 + 0.75, y0 + 0.12, x1 - 0.1, y0 + 0.75)):
        box(a, b, 0.6, c, e, 0.78, mat(quilt, tex="plaster"))
    if tray:
        cx, cy = x0 + w * 0.62, y0 + d * 0.62
        box(cx - 0.48, cy - 0.48, 0.86, cx + 0.48, cy + 0.48, 0.93, _wood("#6c4830"))
        for s, t in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
            box(cx + s * 0.4 - 0.04, cy + t * 0.4 - 0.04, 0.6, cx + s * 0.4 + 0.04, cy + t * 0.4 + 0.04, 0.86, _wood("#6c4830"))
        cyl(cx - 0.1, cy, 0.93, 1.16, 0.12, mat("#e8e4dc", tex="flat"), n=10, r1=0.08)
        for s in (0.22, -0.3):
            cyl(cx + s, cy + 0.25, 0.93, 1.02, 0.05, mat("#e8e4dc", tex="flat"), n=8, r1=0.09)
    # the railing, turned bars, along the two far sides
    for k in range(6):
        box(x0 + 0.02, y0 + 0.1 + k * (d - 0.2) / 5 - 0.03, 0.58, x0 + 0.08, y0 + 0.1 + k * (d - 0.2) / 5 + 0.03, 1.2, m)
        box(x0 + 0.1 + k * (w - 0.2) / 5 - 0.03, y0 + 0.02, 0.58, x0 + 0.1 + k * (w - 0.2) / 5 + 0.03, y0 + 0.08, 1.2, m)
    box(x0, y0, 1.2, x0 + 0.1, y1, 1.3, m)
    box(x0, y0, 1.2, x1, y0 + 0.1, 1.29, m)


VINE = ("#58782c", "#4e6e26", "#66863a", "#74903c")


def vine(x0, y0, x1, y1, h=2.5, seed=1, gaps=0.15):
    """A grape arbour: posts, laths, and a loose sheet of leaves with holes through which the yard shows."""
    m = _wood("#6c5844")
    nx, ny = max(1, round((x1 - x0) / 2.6)), max(1, round((y1 - y0) / 2.6))
    for i in range(nx + 1):
        for j in range(ny + 1):
            x, y = x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny
            box(x - 0.07, y - 0.07, 0, x + 0.07, y + 0.07, h, m)
    k = x0
    while k <= x1 + 0.01:
        box(k - 0.04, y0 - 0.2, h, k + 0.04, y1 + 0.2, h + 0.07, m)
        k += 0.65
    for j in range(ny + 1):
        y = y0 + (y1 - y0) * j / ny
        box(x0 - 0.2, y - 0.05, h - 0.1, x1 + 0.2, y + 0.05, h, m)
    rnd = random.Random(seed * 7)
    x = x0 + 0.3
    while x < x1:
        y = y0 + 0.3
        while y < y1:
            if rnd.random() > gaps:
                treeplace.shrub(x + rnd.uniform(-0.3, 0.3), y + rnd.uniform(-0.3, 0.3), h - 0.05, rnd.uniform(0.65, 0.95),
                                seed=int(x * 9 + y * 5) + seed, h=rnd.uniform(0.45, 0.8), cols=VINE)
            y += 0.95
        x += 0.95
    for y in (y0 + 0.1, y1 - 0.1):                                             # the old stems
        limb((x1 - 0.1, y, 0), (x1 - 0.4, y, h), 0.09, 0.05, m, n=6)


def tandoor(x, y, s=1.0):
    """A clay bread oven: a rounded, tapering jar in a clay bench, its mouth black with soot, turned to the street."""
    m = mat("#d0a47c", tex="plaster")
    box(x - 1.0 * s, y - 1.0 * s, 0, x + 0.9 * s, y + 0.9 * s, 0.5 * s, mat("#c09468", tex="plaster"))
    prof = ((0.5, 0.78), (0.85, 0.82), (1.2, 0.72), (1.45, 0.52))
    for (za, ra), (zb, rb) in zip(prof, prof[1:]):
        cyl(x, y, za * s, zb * s, ra * s, m, n=20, r1=rb * s)
    cyl(x, y, 1.42 * s, 1.55 * s, 0.56 * s, mat("#dcb48c", tex="plaster"), n=20, r1=0.46 * s)
    cyl(x, y, 1.5 * s, 1.56 * s, 0.38 * s, mat("#1c1410", tex="flat"), n=16)
    for k, (dx, dy) in enumerate(((0.55, -0.65), (0.2, -0.75), (0.65, -0.25))):       # flat bread put out to cool
        cyl(x + dx * s, y + dy * s, 0.5 * s, 0.56 * s, 0.2 * s, mat("#c88c48", tex="flat"), n=12)


def trays(spots, z, c="#cc7c30"):
    """Apricots (or tomatoes) drying on reed mats on the roof."""
    for i, (x, y, w, d) in enumerate(spots):
        box(x, y, z, x + w, y + d, z + 0.06, mat("#b8a070", tex="wood"))
        box(x + 0.12, y + 0.12, z + 0.06, x + w - 0.12, y + d - 0.12, z + 0.12, mat(c if i % 2 == 0 else _hex(c, 0.84), tex="roof"))


def hay(x0, y0, x1, y1, z, h=0.9, seed=1):
    """A store of dry lucerne on a roof: a low uneven heap with stalks hanging over."""
    rnd = random.Random(seed)
    n, k = 14, 5
    cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    v = [(cx, cy, z + h)]
    for i in range(1, k + 1):
        t = i / k
        for j in range(n):
            a = 2 * math.pi * j / n
            e = rnd.uniform(0.9, 1.1)
            v.append((cx + rx * t * e * math.cos(a), cy + ry * t * e * math.sin(a), z + (h * (1 - t ** 2.6) * rnd.uniform(0.88, 1.08) if i < k else 0)))
    f = [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)]
    for i in range(k - 1):
        for j in range(n):
            a, b = 1 + i * n + j, 1 + i * n + (j + 1) % n
            f.append((a, a + n, b + n, b))
    mesh(v, f, mat("#a89a54", tex="roof"), "hay")
    for _ in range(46):
        a, t = rnd.uniform(0, 6.28), rnd.uniform(0.3, 1.0)
        x, y, zz = cx + rx * t * math.cos(a), cy + ry * t * math.sin(a), z + h * (1 - t ** 2.6)
        limb((x, y, zz), (x + 0.45 * math.cos(a + 0.6), y + 0.45 * math.sin(a + 0.6), zz - 0.05), 0.025, 0.012,
             mat(rnd.choice(("#c0b068", "#94864a", "#b4a45c")), tex="flat"), n=4)


def yurt(cx, cy, r=3.5, hw=1.75, hr=1.75, door_at=22.0):
    """A felt yurt: the lattice wall behind a reed mat, a red woven band, the roof of two overlapping white felts that curves up to
    the crown, ropes thrown over it, the open crown ring with its bent bars, a felt flap folded back, painted doors."""
    n = 72
    da = 2 * math.pi / n

    def pt(a, rr, z):
        return (cx + rr * math.cos(a), cy + rr * math.sin(a), z)
    reed = [mat(c, tex="plaster") for c in ("#a8803c", "#94702f", "#b48c48", "#9c7836")]
    rnd = random.Random(4)
    for i in range(n):                                       # the reed mat, stem by stem
        a, b = i * da, (i + 1) * da
        mesh([pt(a, r, 0), pt(b, r, 0), pt(b, r * 0.985, hw), pt(a, r * 0.985, hw)], [(0, 1, 2, 3)], reed[rnd.randrange(4)], "reed")

    def lathe(prof, m, a0=0.0, a1=2 * math.pi, name="felt"):
        k = max(2, round((a1 - a0) / da))
        v = [pt(a0 + (a1 - a0) * i / k, rr, z) for rr, z in prof for i in range(k + 1)]
        f = [(j * (k + 1) + i, j * (k + 1) + i + 1, (j + 1) * (k + 1) + i + 1, (j + 1) * (k + 1) + i)
             for j in range(len(prof) - 1) for i in range(k)]
        o = mesh(v, f, m, name)
        for p in o.data.polygons:
            p.use_smooth = True
        return o

    def roofz(t):                                            # t 0 at the eave .. 1 at the crown: steep shoulder, then flatter
        return hw + hr * (1.28 * t - 0.28 * t * t)

    rc = 0.85                                                # crown radius

    def roof_prof(t0, t1, out=0.0, k=9):
        return [((r + 0.14) + (rc - r - 0.14) * (t0 + (t1 - t0) * j / k) + out, roofz(t0 + (t1 - t0) * j / k) + out) for j in range(k + 1)]
    felt, felt2 = mat("#d8caa8", tex="plaster"), mat("#c8b890", tex="plaster")
    lathe([(r + 0.14, hw - 0.32)] + roof_prof(0, 1), felt)
    lathe([(r + 0.2, hw - 0.36)] + roof_prof(0, 1, 0.05), felt2, math.radians(62), math.radians(200), "felt2")
    # woven bands: a broad red one under the eave, a thin one round the middle of the wall
    lathe([(r + 0.03, hw - 0.62), (r + 0.03, hw - 0.3)], mat("#9c3426", tex="flat"))
    lathe([(r + 0.04, hw * 0.4), (r + 0.04, hw * 0.4 + 0.1)], mat("#d8ccb0", tex="flat"))
    # ornament on the edge of the roof felt: a row of red-brown triangles standing on a line
    red = mat("#8c3a28", tex="flat")
    lathe([((r + 0.14) + (rc - r - 0.14) * t + 0.075, roofz(t) + 0.075) for t in (0.0, 0.05)], red)
    for i in range(30):
        a, w = (i + 0.5) * 2 * math.pi / 30, math.pi / 30 * 0.8

        def rp(t, aa, e=0.085):
            return pt(aa, (r + 0.14) + (rc - r - 0.14) * t + e, roofz(t) + e)
        mesh([rp(0.05, a - w), rp(0.05, a + w), rp(0.15, a)], [(0, 1, 2)], red, "tri")
    # ropes over the roof, crossing, tied down to the wall
    rope = mat("#a08a68", tex="flat")
    for i in range(8):
        for s in (-1, 1):
            a0 = i * 2 * math.pi / 8
            q = [pt(a0 + s * 0.62 * t, (r + 0.14) + (rc - r - 0.14) * t + 0.1, roofz(t) + 0.1) for t in (0, 0.25, 0.5, 0.75, 0.97)]
            q = [pt(a0, r + 0.12, 0.45)] + q
            for p0, p1 in zip(q, q[1:]):
                limb(p0, p1, 0.028, 0.028, rope, n=4)
    # crown: the dark opening, its ring, two crossed bundles of bent bars, the flap folded back
    zc = roofz(1.0)
    cyl(cx, cy, zc - 0.05, zc + 0.07, rc - 0.05, mat("#1c1814", tex="flat"), n=28)
    ring = _wood("#7c3c28")
    for i in range(28):
        a, b = 2 * math.pi * i / 28, 2 * math.pi * (i + 1) / 28
        limb(pt(a, rc, zc + 0.09), pt(b, rc, zc + 0.09), 0.1, 0.1, ring, n=6)
    for ang in (0.35, 0.35 + math.pi / 2):
        for off in (-0.17, 0.0, 0.17):
            c, s = math.cos(ang), math.sin(ang)
            q = [(cx + c * u - s * off, cy + s * u + c * off, zc + 0.1 + 0.32 * (1 - (u / rc) ** 2)) for u in (-rc, -rc / 2, 0, rc / 2, rc)]
            for p0, p1 in zip(q, q[1:]):
                limb(p0, p1, 0.035, 0.035, ring, n=4)
    v = [pt(math.radians(d), rc * k + 0.12, zc + 0.16 + e) for k, e in ((1.0, 0.0), (0.45, 0.34)) for d in range(150, 291, 14)]
    m = len(v) // 2
    mesh(v, [(i, i + 1, m + i + 1, m + i) for i in range(m - 1)], mat("#dccfb0", tex="plaster"), "flap")
    # doors, a felt curtain rolled up over them
    a = math.radians(door_at)
    dx, dy = math.cos(a), math.sin(a)

    def slab(u0, u1, z0, z1, d0, d1, mm):
        b = [(cx + dx * (r + d) - dy * u, cy + dy * (r + d) + dx * u) for d, u in ((d0, u0), (d1, u0), (d1, u1), (d0, u1))]
        mesh([(*p, z0) for p in b] + [(*p, z1) for p in b], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mm, "door")
    slab(-0.78, 0.78, 0, 1.72, -0.35, 0.14, _wood("#6c3420"))
    for s in (-1, 1):
        slab(min(0.03 * s, 0.6 * s), max(0.03 * s, 0.6 * s), 0.1, 1.56, 0.14, 0.18, mat("#b4482c", tex="wood"))
        slab(min(0.14 * s, 0.48 * s), max(0.14 * s, 0.48 * s), 0.3, 0.8, 0.18, 0.21, mat("#d8a040", tex="flat"))
        slab(min(0.14 * s, 0.48 * s), max(0.14 * s, 0.48 * s), 0.95, 1.42, 0.18, 0.21, mat("#d8a040", tex="flat"))
    p0 = (cx + dx * (r + 0.24) + dy * 0.85, cy + dy * (r + 0.24) - dx * 0.85, 1.84)
    p1 = (cx + dx * (r + 0.24) - dy * 0.85, cy + dy * (r + 0.24) + dx * 0.85, 1.84)
    limb(p0, p1, 0.15, 0.15, mat("#c8bca0", tex="plaster"), n=10)


def arba(x, y):
    """The two-wheeled cart of the oases: man-high spoked wheels, a plank bed, the shafts resting on the ground (towards +Y)."""
    from models.industry import wheel
    m = _wood("#8c6c48")
    for s in (-0.75, 0.75):
        wheel((x + s, y, 1.0), 0.95, _wood("#6c5034"), plane="x", angle=0.2, spokes=10, t=0.06)
    limb((x - 0.8, y, 1.0), (x + 0.8, y, 1.0), 0.07, 0.07, m, n=8)
    v = [(x - 0.6, y - 1.3, 1.45), (x + 0.6, y - 1.3, 1.45), (x + 0.6, y + 1.2, 1.05), (x - 0.6, y + 1.2, 1.05)]
    mesh(v + [(p[0], p[1], p[2] + 0.1) for p in v],
         [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, "bed")
    for s in (-0.58, 0.58):
        limb((x + s, y - 1.3, 1.5), (x + s * 0.8, y + 3.2, 0.1), 0.055, 0.045, m, n=6)
        limb((x + s, y - 1.3, 1.85), (x + s, y + 1.2, 1.5), 0.04, 0.04, m, n=5)
        for k in (0.0, 0.5, 1.0):
            limb((x + s, y - 1.3 + 2.5 * k, 1.5 - 0.4 * k), (x + s, y - 1.3 + 2.5 * k, 1.85 - 0.35 * k), 0.035, 0.035, m, n=5)


# ---------------------------------------------------------------- the four houses

def pakhsa_house():
    """v0: rooms left and right of an aivan, facing the street on the right."""
    h = FH_VILLAGE
    x0, y0, x1, y1 = 1.4, 1.4, 14.4, 6.4
    pakhsa(x0, y0, 5.4, y1, h, seed=3)
    pakhsa(9.6, y0, x1, y1, h, seed=5)
    pakhsa(5.4, y0, 9.6, 3.2, h - 0.03, batter=0.0, seed=4, white=True)          # back wall of the aivan, whitewashed
    box(5.5, 3.2, 0, 9.5, y1 + 0.5, 0.35, mat("#b98c56", tex="plaster"))         # its clay floor
    rug(6.0, 3.6, 8.9, 5.6, 0.35)
    door("y", 3.2, 7.5, z=0.35)
    box(5.3, y1 - 0.15, h - 0.28, 9.7, y1 + 0.13, h - 0.02, _wood("#6a4a30"))
    for x in (6.75, 8.25):
        post(x, y1, 0.35, h - 0.28)
    clay_roof(x0, y0, x1, y1, h, seed=2)
    window("y", y1, 3.4)
    window("y", y1, 12.0)
    window("x", x1, 3.9)
    trays(((2.0, 2.2, 1.7, 2.6), (4.1, 2.0, 1.7, 2.6), (6.3, 2.3, 1.7, 2.6)), h + 0.06)
    hay(10.4, 2.1, 13.7, 5.3, h, h=1.15, seed=3)
    # the yard: oven, arbour, a wall to the street with a gap for the gate
    tandoor(12.4, 9.6, s=1.15)
    vine(1.8, 8.4, 6.0, 12.6, h=2.4, seed=2)
    box(2.4, 9.4, 0, 5.0, 11.6, 0.45, _wood("#8c6844"))
    rug(2.5, 9.5, 4.9, 11.5, 0.45)
    wall("x", 14.0, 0.7, 7.6, h=1.35, seed=4)
    wall("x", 14.0, 10.0, 15.2, h=1.35, seed=6)
    wall("y", 15.0, 6.6, 14.0, h=1.35, seed=8)
    treeplace.place(8.9, 11.0, "apricot", h=4.3, seed=5)


def yurt_yard():
    """v1: the yurt in front, the clay winter house behind it."""
    h = FH_VILLAGE - 0.3
    pakhsa(1.3, 1.3, 6.6, 5.6, h, seed=7)
    clay_roof(1.3, 1.3, 6.6, 5.6, h, seed=7)
    door("x", 6.6, 2.7, h=1.9)
    window("x", 6.6, 4.5, wd=0.8, h=0.9)
    hay(1.8, 1.8, 4.9, 5.0, h, h=1.2, seed=8)
    yurt(9.4, 9.2, r=3.75, hw=2.0, hr=1.85)
    # rugs airing on a line at the left, the cart at the right
    for y in (1.6, 5.4):
        limb((12.6, y, 0), (12.6, y, 2.0), 0.07, 0.06, _wood("#6c5844"), n=6)
    limb((12.6, 1.6, 1.9), (12.6, 5.4, 1.9), 0.03, 0.03, _wood("#54442f"), n=4)
    hung_rug("y", 12.6, 1.8, 3.5, 1.92, 1.35)
    hung_rug("y", 12.6, 3.7, 5.2, 1.92, 1.2, field="#3c4c64")
    arba(3.4, 10.0)
    # a hearth with its cauldron in front of the yurt
    for k in range(7):
        a = 2 * math.pi * k / 7
        kit.ball(14.6 + 0.5 * math.cos(a), 12.6 + 0.5 * math.sin(a), 0.1, 0.17, mat("#8c8478", tex="panel"), n=6)
    cyl(14.6, 12.6, 0.3, 0.62, 0.3, mat("#24221f", tex="metal"), n=14, r1=0.46)


def balakhana_house():
    """v2: the courtyard house with an upper room over the corner and a long aivan facing left."""
    h = FH_VILLAGE
    x0, y0, x1, y1 = 1.3, 1.3, 5.6, 14.2
    pakhsa(x0, y0, x1, y1, h, seed=11)
    clay_roof(x0, y0, x1, y1, h, seed=12, faces="y")
    # aivan along the whole front, a lean roof of poles and clay
    ax = 8.0
    box(x1, 5.6, 0, ax + 0.2, y1, 0.4, mat("#b98c56", tex="plaster"))
    box(x1, 5.7, h - 0.36, ax + 0.35, y1 + 0.05, h - 0.2, _wood("#6a4a30"))
    box(x1 - 0.1, 5.6, h - 0.2, ax + 0.45, y1 + 0.15, h + 0.04, mat(ROOFCLAY, tex="roof"))
    for k in range(4):
        post(ax, 6.0 + k * 2.65, 0.4, h - 0.36)
    door("x", x1, 8.6, z=0.4)
    window("x", x1, 6.8, z=1.1)
    window("x", x1, 10.7, z=1.1)
    window("x", x1, 12.8, z=1.1)
    # balakhana: the light upper room on projecting beams, wooden shutters, its own roof
    bz, bh = h + 0.25, 2 * FH_VILLAGE - 0.1
    pakhsa(x0, y0, 9.6, 5.5, h, seed=13)
    for k in range(9):
        limb((9.2, 1.6 + k * 0.46, h - 0.02), (10.1, 1.6 + k * 0.46, h - 0.02), 0.09, 0.09, _wood("#5c4630"), n=6)
    pakhsa(x0, y0, 9.9, 5.5, bh, z0=h + 0.02, batter=0.03, seed=14, white=True)
    clay_roof(x0, y0, 9.9, 5.5, bh, seed=15)
    for c in (2.3, 3.4, 4.5):
        window("x", 9.9, c, z=bz + 0.75, wd=0.75, h=1.25)
    for c in (6.6, 8.6):
        window("y", 5.5, c, z=bz + 0.75, wd=0.8, h=1.25)
    door("x", 9.6, 3.4, wd=2.0, h=2.2, col="#7c5434")                      # the gateway under it
    trays(((2.0, 7.6, 2.6, 1.7), (2.2, 10.0, 2.6, 1.7)), h + 0.06, c="#a83c28")   # tomatoes and peppers drying
    # yard under a vine, a tea bed below, walls to the streets
    vine(10.0, 8.0, 13.6, 12.6, h=2.4, seed=5, gaps=0.2)
    tapchan(10.6, 9.2, quilt="#3c6480")
    wall("y", 15.0, 6.2, 15.0, h=1.5, seed=15)
    wall("x", 14.9, 1.0, 15.0, h=1.5, seed=17)
    treeplace.shrub(13.4, 2.4, 0.0, 1.1, seed=4, h=1.6, cols=("#4e7424", "#5a7e2a", "#46681e"))
    treeplace.shrub(12.7, 4.6, 0.0, 0.8, seed=6, h=1.2, cols=("#5a7e2a", "#64822e"))


def chaikhana():
    """v3: the teahouse of a village: an open hall on posts with three tea beds, a pool and a plane tree in front."""
    h = 3.3
    pakhsa(1.2, 1.2, 3.6, 14.4, h, seed=21, white=True)
    door("x", 3.6, 4.9, h=2.1)
    for c in (2.6, 7.6, 10.2, 12.9):
        window("x", 3.6, c, z=1.1)
    fx = 7.4
    box(3.6, 1.2, 0, fx + 0.3, 14.4, 0.16, mat("#a89880", tex="panel"))
    for k in range(5):
        post(fx, 1.6 + k * 3.1, 0.16, h - 0.32)
    box(3.5, 1.3, h - 0.32, fx + 0.3, 14.3, h - 0.1, _wood("#6a4a30"))
    clay_roof(1.1, 1.1, fx + 0.5, 14.5, h, seed=22)
    for k, (f, q) in enumerate(((RUG, "#d8a83c"), ("#8c2c34", "#3c6480"), (RUG, "#d8a83c"))):
        tapchan(4.6, 1.8 + k * 4.2, w=2.7, d=3.2, field=f, quilt=q, seed=k)
    bx = fx + 0.62                                                          # the sign over the posts
    box(bx, 5.4, h - 0.3, bx + 0.08, 9.9, h + 0.42, mat("#2f5c78", tex="flat"))
    text("ЧАЙХАНА", bx + 0.08, 5.65, h - 0.16, 0.6, mat("#e8dfc8", tex="flat"), face="x", width=4.0, depth=0.05)
    # hauz: the village pool, stone steps down to green standing water; tea beds on two sides, the plane tree over it
    x0, y0, x1, y1 = 10.2, 8.4, 14.0, 12.2
    for k, c in enumerate(("#a89c84", "#968a72", "#7c725e")):
        a, m = 0.42 - 0.32 * k, mat(c, tex="panel")
        z = 0.26 - 0.09 * k
        for q in ((x0 - a, y0 - a, x1 + a, y0 - a + 0.34), (x0 - a, y1 + a - 0.34, x1 + a, y1 + a),
                  (x0 - a, y0 - a + 0.34, x0 - a + 0.34, y1 + a - 0.34), (x1 + a - 0.34, y0 - a + 0.34, x1 + a, y1 + a - 0.34)):
            box(q[0], q[1], 0, q[2], q[3], z, m)
    box(x0 + 0.4, y0 + 0.4, 0.0, x1 - 0.4, y1 - 0.4, 0.04, mat("#4c6444", rough=0.15, tex="flat"))
    tapchan(10.6, 4.6, w=3.0, d=2.7, quilt="#d8a83c")
    tapchan(10.8, 13.0, w=2.9, d=2.5, field="#8c2c34", quilt="#3c6480")
    treeplace.place(13.2, 2.9, "chinar", h=8.8, seed=3)


KISHLAK = (pakhsa_house, yurt_yard, balakhana_house, chaikhana)


@gkind
def kishlak(v=0, stage=3):
    KISHLAK[v]()
