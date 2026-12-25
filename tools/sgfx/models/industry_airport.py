"""Airports in the Aeroflot style: PAG concrete-slab aprons and runways, the terminal with the big sign,
the control tower (KDP), concourse, hangars, radar, windsock and the concrete airfield fence."""
import kit
import math
from kit import box, cyl, cone, gable, hip, mat, text, rod, limb, ball, mesh
from models.industry import (kind, gkind, NOCLIP, beam, pipe, lattice, ribbon_windows, windows_on, gate, flat_roof, panel_wall,
                             slogan, _rand, _speckle, TILE, CONC, CONC_D, RAW, SILICATE, STEEL, STEEL_D, ROOF,
                             RED, WHITE, CC, GLASS)
from models.monuments import star

SLAB = "#a4a49c"           # airfield concrete
SLAB_J = "#7c7c74"
GRASS = "#1e560a"
AEROFLOT = "#2c4c8c"       # Aeroflot blue
YLW = "#d8b030"
A, B, Z = -1.0, TILE + 1.0, 0.002


def _clip(hps):
    """The tile square (A..B) cut by half-planes (a, b, c): a x + b y > c. Returns the polygon (CCW)."""
    poly = [(A, A), (B, A), (B, B), (A, B)]
    for (a, b, c) in hps:
        out = []
        for k in range(len(poly)):
            p, q = poly[k], poly[(k + 1) % len(poly)]
            fp, fq = a * p[0] + b * p[1] - c, a * q[0] + b * q[1] - c
            if fp >= 0:
                out.append(p)
            if (fp >= 0) != (fq >= 0):
                t = fp / (fp - fq)
                out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
        poly = out
        if not poly:
            break
    return poly


def _prism(poly, z, m, name="slab"):
    from kit import mesh as _mesh
    n = len(poly)
    verts = [(x, y, 0.0) for (x, y) in poly] + [(x, y, z) for (x, y) in poly]
    faces = [tuple(range(n, 2 * n))] + [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
    _mesh(verts, faces, m, name)


def slabs(region=None, seed=1, hps=None):
    """PAG airfield plates (2 x 6 m) with dark joints and patched cracks, optionally only where
    region(x, y) is true: an exact polygon when its half-planes hps are given, else 1 m cells."""
    if hps is not None:
        poly = _clip(hps)
        if len(poly) >= 3:
            _prism(poly, Z, mat(SLAB, tex="panel"))
    elif region is None:
        box(A, A, 0, B, B, Z, mat(SLAB, tex="panel"))
    else:
        cells = []
        for j in range(-1, 17):
            for i in range(-1, 17):
                if region(i + 0.5, j + 0.5):
                    cells.append((i, j))
        _cells(cells, mat(SLAB, tex="panel"), Z)
    jm = mat(SLAB_J, tex="flat")
    for k in range(0, 9):
        c = k * 2.0
        _line(lambda t: (c, t), jm, region, Z + 0.0005, w=0.06)
    for k in range(0, 3):
        c = k * 6.0
        _line(lambda t: (t, c), jm, region, Z + 0.0005, w=0.06)
    if hps is None:                                  # patches only on whole slabs (not onto the grass)
        # a few faint repair patches (darker squares read as spots at 4x)
        _speckle(0.5, 0.5, 15.5, 15.5, 3, ("#94948c", "#9c9c94"), seed, z=Z + 0.0007, s=(0.6, 1.4))


def _cells(cells, m, z):
    """Merge 1 m cells row by row into boxes."""
    rows = {}
    for (i, j) in cells:
        rows.setdefault(j, []).append(i)
    for j, xs in rows.items():
        xs.sort()
        s = p = xs[0]
        for x in xs[1:] + [None]:
            if x is not None and x == p + 1:
                p = x
                continue
            box(s - 0.001 if s > -1 else A, j - 0.001 if j > -1 else A, 0, p + 1.001 if p < 16 else B, j + 1.001 if j < 16 else B, z, m)
            if x is not None:
                s = p = x


def _line(f, m, region, z, w=0.08, n=34):
    """A thin line along t in -1..17 through f(t) = (x, y) points, only where region allows."""
    pts = [f(-1.0 + 18.0 * k / n) for k in range(n + 1)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if region and not region((x0 + x1) / 2, (y0 + y1) / 2):
            continue
        if abs(x1 - x0) > abs(y1 - y0):
            box(min(x0, x1), y0 - w / 2, 0, max(x0, x1), y0 + w / 2, z, m)
        else:
            box(x0 - w / 2, min(y0, y1), 0, x0 + w / 2, max(y0, y1), z, m)


def grass(region=None, seed=2, full=False):
    if kit.LOT:                  # the landscape's own grass (lots.py)
        return
    gm = mat(GRASS, tex="flat")
    if region is None or full:
        box(A, A, 0, B, B, Z * 0.8, gm)
    else:
        cells = [(i, j) for j in range(-1, 17) for i in range(-1, 17) if region(i + 0.5, j + 0.5)]
        _cells(cells, gm, Z * 0.8)
    # darker tufts: never overlapping each other (coincident tops shade black) and only on the grass
    rnd = _rand(seed)
    placed = []
    for k in range(12):
        x, y, a = 0.5 + rnd() * 15.0, 0.5 + rnd() * 15.0, 0.6 + rnd() * 1.2
        if region is not None and not region(x, y):
            continue
        if any(abs(x - px) < (a + pa) / 2 + 0.1 and abs(y - py) < (a + pa) * 0.35 + 0.1 for (px, py, pa) in placed):
            continue
        placed.append((x, y, a))
        box(x - a / 2, y - a * 0.35, 0, x + a / 2, y + a * 0.35, Z * 0.9, mat(("#2c6414", "#1c4c0c")[k % 2], tex="roof"))


def yline(f, region=None, dashed=False):
    m = mat(YLW, tex="flat")
    n = 34
    pts = [f(-1.0 + 18.0 * k / n) for k in range(n + 1)]
    for k, ((x0, y0), (x1, y1)) in enumerate(zip(pts, pts[1:])):
        if dashed and k % 3 == 2:
            continue
        if region and not region((x0 + x1) / 2, (y0 + y1) / 2):
            continue
        rod(x0, y0, Z + 0.001, x1, y1, Z + 0.001, 0.09, m)


TAXI_HP = {   # the same tarmac regions as half-planes a x + b y > c, for straight edges
    "ns_west": ((1, -1, 8),), "ew_south": ((1, 1, 20),), "xing_south": ((1, -1, -8.5), (-1, 1, -8.5)),
    "xing_west": ((1, 1, 5), (-1, -1, -19)), "ns_ctr": ((1, -1, -8.5), (-1, 1, -8.5)),
    "xing_east": ((1, 1, 4), (-1, -1, -19)), "ns_east": ((-1, 1, 9),), "ew_north": ((-1, -1, -4),),
    "ew_ctr": ((1, 1, 4), (-1, -1, -19)),
}

TAXI = {      # sprite -> (tarmac region, centre lines)
    "apron": (None, ()),
    "ns_west": (lambda x, y: x - y > 8, ()),
    "ew_south": (lambda x, y: x + y > 20, ()),
    "xing_south": (lambda x, y: abs(x - y) < 8.5, ("ns",)),
    "xing_west": (lambda x, y: 5 < x + y < 19, ("ew",)),
    "ns_ctr": (lambda x, y: abs(x - y) < 8.5, ("ns",)),
    "xing_east": (lambda x, y: 4 < x + y < 19, ("ew",)),
    "ns_east": (lambda x, y: y - x > 9, ()),
    "ew_north": (lambda x, y: x + y < 4, ()),
    "ew_ctr": (lambda x, y: 4 < x + y < 19, ("ew",)),
}


@gkind
def apt_ground(v="apron", seed=1, axis="x"):
    """axis="y" turns the ground round (runways along y for the new airports' NS runway sprites)."""
    import bpy
    before = set(bpy.data.objects)
    _apt_ground(v, seed)
    if axis == "y":
        from models.industry_detail import swap_xy
        swap_xy(before)


def _apt_ground(v="apron", seed=1):
    """Airport grounds: apron, aircraft stand, the taxiway edge and centre pieces (concrete against
    grass), runway (exit A-D, end), small-airfield aprons and grass strip."""
    if v in TAXI:
        reg, lines = TAXI[v]
        if reg is None:
            slabs(seed=seed)
        else:
            grass(lambda x, y: not reg(x, y), seed=seed, full=True)   # grass under, tarmac polygon over it
            slabs(reg, seed=seed, hps=TAXI_HP[v])
        for l in lines:
            if l == "ns":
                yline(lambda t: (t, t), reg)
            else:
                yline(lambda t: (t, 11.5 - t), reg)
        return
    if v == "stand":
        slabs(seed=seed)
        m = mat(YLW, tex="flat")
        for (a, b, c, d) in ((1.0, 1.0, 14.0, 1.15), (1.0, 14.85, 14.0, 15.0), (1.0, 1.0, 1.15, 15.0)):
            box(a, b, Z, c, d, Z + 0.001, m)
        yline(lambda t: (t, 8.0) if 2.0 < t < 15.0 else (2.0, 8.0))
        box(13.4, 7.0, Z, 13.6, 9.0, Z + 0.001, mat(WHITE, tex="flat"))       # stop bar
        return
    if v in ("runway", "runway_end"):
        box(A, A, 0, B, B, Z, mat("#8c8c86", tex="panel"))                    # runway concrete, darker, rubber marks
        jm = mat("#6c6c66", tex="flat")
        for k in range(9):
            box(A, k * 2.0 - 0.03, Z, B, k * 2.0 + 0.03, Z + 0.0005, jm)
        for k in range(3):
            box(k * 7.5 - 0.03, A, Z, k * 7.5 + 0.03, B, Z + 0.0005, jm)
        _speckle(0.5, 5.0, 15.5, 11.0, 4, ("#74746e", "#7c7c76"), seed, z=Z + 0.0007, s=(1.0, 3.0))   # faint rubber
        wm = mat(WHITE, tex="flat")
        if v == "runway":
            for k in range(2):                                              # centreline dashes along x
                box(1.0 + k * 8.0, 7.75, Z + 0.001, 6.0 + k * 8.0, 8.25, Z + 0.002, wm)
        else:
            for k in range(6):                                              # threshold piano keys
                yy = 2.2 + k * 2.1 + (1.0 if k >= 3 else 0)
                box(2.0, yy, Z + 0.001, 12.0, yy + 0.9, Z + 0.002, wm)
        # edge lights along both long edges
        for k in range(4):
            xx = 2.0 + k * 4.0
            for yy in (0.4, 15.6):
                box(xx - 0.12, yy - 0.12, 0, xx + 0.12, yy + 0.12, 0.35, mat("#f0e8c0", emit=1.5, tex="flat"))
                kit.blinker(xx, yy, 0.3, 0.32, "lamp%d" % k, 1.2)                   # a light runs along the runway
        return
    if v in ("grass_left", "grass_right"):
        # half grass over the apron (drawn on top of it): the right (y > x) or left (x > y) half of the diamond
        from kit import mesh as _mesh
        tri = [(A, A, Z * 0.8), (B, B, Z * 0.8), (A, B, Z * 0.8)] if v == "grass_right" else \
              [(A, A, Z * 0.8), (B, A, Z * 0.8), (B, B, Z * 0.8)]
        _mesh(tri, [(0, 1, 2)], mat(GRASS, tex="flat"), "grass")
        rnd = _rand(seed)
        for k in range(14):                                                # clumps and worn patches
            a, b = rnd() * 15.0 + 0.5, rnd() * 15.0 + 0.5
            if (b > a + 0.8) if v == "grass_right" else (a > b + 0.8):
                c = ("#2c6414", "#1c4c0c", "#4c5c30")[k % 3]
                box(a - 0.5, b - 0.35, 0, a + 0.5, b + 0.35, Z * 0.9, mat(c, tex="flat" if k % 3 < 2 else "roof"))
        for k in range(10):                                                # kerb stones along the diagonal
            t = 0.8 + k * 1.6
            box(t - 0.25, t - 0.25, 0, t + 0.25, t + 0.25, 0.08, mat("#b4b2aa", tex="panel"))
        return
    if v in ("field", "field_mark"):
        grass(seed=seed)
        if v == "field_mark":
            for k in range(4):
                box(2.0 + k * 3.5, 2.0, Z, 3.0 + k * 3.5, 2.5, Z + 0.06, mat(WHITE, tex="flat"))
        return
    if v in ("strip", "strip_end"):
        grass(seed=seed)
        box(A, 3.0, 0, B, 13.0, Z, mat("#7c7050", tex="roof"))              # rolled earth strip along x
        rnd = _rand(seed)                                                  # worn patches, never overlapping
        placed = []
        for k in range(8):
            x, y, a = 0.5 + rnd() * 15.0, 3.6 + rnd() * 8.8, 0.8 + rnd() * 1.2
            if any(abs(x - px) < (a + pa) / 2 + 0.1 and abs(y - py) < (a + pa) * 0.35 + 0.1 for (px, py, pa) in placed):
                continue
            placed.append((x, y, a))
            box(x - a / 2, y - a * 0.35, 0, x + a / 2, y + a * 0.35, Z + 0.001, mat(("#6c6040", "#8c8058")[k % 2], tex="roof"))
        if v == "strip_end":
            for yy in (3.0, 12.4):
                for k in range(4):
                    box(2.0 + k * 3.5, yy, Z, 3.0 + k * 3.5, yy + 0.6, Z + 0.1, mat(WHITE, tex="flat"))
        return
    raise ValueError(v)


# ---------------------------------------------------------------- buildings

def aeroflot_sign(x, y0, y1, z, h=1.6):
    """Big rooftop letters on a frame, facing +X."""
    from models.industry import roof_letters
    roof_letters("АЭРОФЛОТ", x, y0, y1, z, h=h, m=mat(AEROFLOT, emit=0.0, tex="flat"))


@kind
def terminal_a():
    """Main terminal: a long glazed hall on a podium, white panel attic with the AEROPORT name,
    AEROFLOT letters on the roof, a canopy over the doors. Origin at (2, 0)."""
    x0, y0, x1, y1 = 2.5, 0.5, 13.0, 15.5
    box(x0, y0, 0, x1, y1, 0.8, mat(CONC_D, tex="panel"))
    # glass hall: tall glazing on both visible faces
    box(x0, y0, 0.8, x1, y1, 9.0, mat("#d0ccc0", tex="panel"))
    ribbon_windows("x", x0, y0, x1, y1, 1.2, 6.6, pitch=1.3)
    ribbon_windows("y", x0, y0, x1, y1, 1.2, 6.6, pitch=1.3)
    box(x0 - 0.2, y0 - 0.2, 8.4, x1 + 0.2, y1 + 0.2, 11.2, mat(WHITE, tex="panel"))          # attic band
    box(x1 + 0.2, y0, 8.4, x1 + 0.25, y1, 8.8, mat(CC, tex="flat"))
    text("АЭРОПОРТ", x1 + 0.25, 2.0, 9.1, 1.5, mat(AEROFLOT, tex="flat"), face="x", depth=0.08, width=12.0)
    box(x0, y0, 11.2, x1, y1, 11.4, mat(ROOF, tex="roof"))
    aeroflot_sign(x1 - 1.0, 2.0, 14.0, 11.4, h=2.0)
    # entrance canopy and columns
    box(x1, 3.0, 4.0, x1 + 2.4, 13.0, 4.3, mat(WHITE, tex="panel"))
    for yy in (3.5, 8.0, 12.5):
        cyl(x1 + 2.0, yy, 0, 4.0, 0.18, mat(STEEL, metal=0.5), n=8)
    # a rotunda waiting hall at the back
    cyl(5.5, 8.0, 0.8, 12.5, 2.6, mat("#c8c4b8", tex="panel"), n=24)
    cyl(5.5, 8.0, 12.5, 12.8, 2.8, mat(WHITE, tex="panel"), n=24)
    for a, b, z, k in ((5.5, 8.0, 13.1, "red_b"), (x0 + 0.3, y1 - 0.3, 11.7, "red_a")):  # obstruction lights
        kit.blinker(a, b, z, 0.32, k)
    # flagpole with the red flag
    box(x1 + 2.6, 0.8, 0, x1 + 2.7, 0.9, 10.0, mat(STEEL, metal=0.5))
    box(x1 + 2.6, 0.9, 8.6, x1 + 2.66, 2.8, 9.9, mat(RED, tex="flat"))


@kind
def control_tower():
    """KDP control tower: a square concrete shaft with a window strip, the glazed cab with an overhang,
    a red-and-white antenna mast. Origin at (3, 3)."""
    cx, cy = 8.0, 8.0
    box(cx - 2.2, cy - 2.2, 0, cx + 2.2, cy + 2.2, 20.0, mat("#c0bcb4", tex="panel"))
    box(cx + 2.2, cy - 0.5, 1.5, cx + 2.26, cy + 0.5, 19.0, mat("#4c5060", rough=0.12, metal=0.35, tex="flat"))
    for z in range(3, 20, 3):
        box(cx + 2.2, cy - 0.6, z, cx + 2.3, cy + 0.6, z + 0.15, mat("#8c8a84", tex="flat"))
    box(cx - 2.0, cy - 2.0, 0, cx + 5.5, cy + 5.0, 3.5, mat(SILICATE, tex="brick"))          # base block
    flat_roof(cx - 2.0, cy - 2.0, cx + 5.5, cy + 5.0, 3.5, parapet=0.3)
    windows_on("x", cx - 2.0, cy - 2.0, cx + 5.5, cy + 5.0, 1.2, 1, 3, w=1.2, h=1.4, pitch=2.0)
    # cab: wider, glazed all round, sloped glass
    box(cx - 3.2, cy - 3.2, 20.0, cx + 3.2, cy + 3.2, 20.6, mat(WHITE, tex="panel"))
    g = mat("#3c5068", rough=0.12, metal=0.35, tex="flat")
    mesh([(cx - 3.0, cy - 3.0, 20.6), (cx + 3.0, cy - 3.0, 20.6), (cx + 3.0, cy + 3.0, 20.6), (cx - 3.0, cy + 3.0, 20.6),
          (cx - 3.4, cy - 3.4, 23.2), (cx + 3.4, cy - 3.4, 23.2), (cx + 3.4, cy + 3.4, 23.2), (cx - 3.4, cy + 3.4, 23.2)],
         [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], g, "cab")
    for (px, py) in ((cx + 3.2, cy - 3.2), (cx + 3.2, cy + 3.2), (cx - 3.2, cy + 3.2), (cx + 3.2, cy)):
        box(px - 0.08, py - 0.08, 20.6, px + 0.08, py + 0.08, 23.2, mat(WHITE, tex="flat"))
    box(cx - 3.6, cy - 3.6, 23.2, cx + 3.6, cy + 3.6, 23.7, mat(WHITE, tex="panel"))
    box(cx - 3.62, cy - 3.62, 23.3, cx + 3.62, cy + 3.62, 23.5, mat(CC, tex="flat"))
    for k in range(4):
        z0 = 23.7 + k * 1.2
        box(cx - 0.12, cy - 0.12, z0, cx + 0.12, cy + 0.12, z0 + 1.2, mat(RED if k % 2 == 0 else WHITE))
    ball(cx, cy, 28.6, 0.2, mat("#ff2010", emit=3.0, tex="flat"), n=6)
    kit.blinker(cx, cy, 28.7, 0.32, "red_b")
    from models.industry_detail import railing, cat_ladder, m_dark
    # shaft: panel joints, a cable riser, a balcony under the cab, antennas and a radio dish on the roof
    for z in range(2, 20, 2):
        box(cx + 2.2, cy - 2.2, z - 0.03, cx + 2.23, cy + 2.2, z + 0.03, mat("#8c8a84", tex="flat"))
        box(cx - 2.2, cy + 2.2, z - 0.03, cx + 2.2, cy + 2.23, z + 0.03, mat("#8c8a84", tex="flat"))
    box(cx + 1.0, cy + 2.2, 3.5, cx + 1.4, cy + 2.45, 20.0, m_dark())
    box(cx - 2.6, cy - 2.6, 19.2, cx + 2.6, cy + 2.6, 19.35, m_dark())
    railing((cx + 2.55, cy - 2.55), (cx + 2.55, cy + 2.55), 19.35, h=0.9, m=m_dark())
    railing((cx - 2.55, cy + 2.55), (cx + 2.55, cy + 2.55), 19.35, h=0.9, m=m_dark())
    for (ax, ay, hh) in ((cx - 2.6, cy - 2.6, 3.5), (cx + 2.4, cy + 2.4, 2.4)):
        cyl(ax, ay, 23.7, 23.7 + hh, 0.05, mat(STEEL_D), n=6)
        kit.blinker(ax, ay, 23.8 + hh, 0.28, "red_a")
    limb((cx - 1.6, cy + 1.6, 24.6), (cx - 1.2, cy + 2.2, 24.4), 0.7, 0.05, mat("#c8c4bc", metal=0.3), n=14)  # dish
    box(cx - 1.75, cy + 1.45, 23.7, cx - 1.45, cy + 1.75, 24.4, m_dark())
    box(cx + 1.2, cy - 1.2, 23.7, cx + 1.3, cy - 1.1, 25.5, mat(STEEL_D))


@kind
def concourse():
    """Low concourse: two storeys of ribbon glazing under a deep white fascia, gates on the airside."""
    x0, y0, x1, y1 = 0.5, 1.5, 14.0, 14.5
    box(x0, y0, 0, x1, y1, 0.5, mat(CONC_D, tex="panel"))
    box(x0, y0, 0.5, x1, y1, 7.4, mat("#c8c4b8", tex="panel"))
    for z in (1.0, 4.4):
        ribbon_windows("x", x0, y0, x1, y1, z, 2.2, pitch=1.4)
        ribbon_windows("y", x0, y0, x1, y1, z, 2.2, pitch=1.4)
    box(x0 - 0.3, y0 - 0.3, 7.4, x1 + 0.3, y1 + 0.3, 8.4, mat(WHITE, tex="panel"))
    box(x1 + 0.3, y0, 7.6, x1 + 0.34, y1, 8.0, mat(CC, tex="flat"))
    box(x0, y0, 8.4, x1, y1, 8.6, mat(ROOF, tex="roof"))
    from models.industry_detail import vent_unit, skylight_strip, mushroom_vent, door as sdoor, downpipe, roof_hatch
    vent_unit(2.6, 3.4, 6.0, 6.4, 8.6, h=1.3)
    skylight_strip(7.0, 6.0, 12.6, 8.0, 8.6, along="x")
    mushroom_vent(10.0, 11.6, 8.6, r=0.45)
    roof_hatch(4.0, 11.6, 8.6)
    for a, b, z, k in ((6.0, 6.4, 10.4, "red_b"), (10.0, 11.6, 10.2, "red_a")):         # obstruction lights
        kit.blinker(a, b, z, 0.3, k)
    for u in (4.0, 11.0):                                                  # gate doors on the airside
        sdoor("x", x1, u, z=0.5, w=1.8, h=2.6, colour="#5a6470", canopy=True)
    downpipe("y", y1, x0 + 0.6, 0.5, 8.4)


@kind
def terminal_b():
    """Airport hotel / administration: four storeys of white panels with a blue sign. Origin (3, 3)."""
    x0, y0, x1, y1 = 3.5, 3.5, 12.8, 13.8
    box(x0, y0, 0, x1, y1, 13.6, mat("#d0ccc0", tex="panel"))
    for k in range(4):
        z = 0.6 + k * 3.2
        ribbon_windows("x", x0, y0, x1, y1, z + 0.9, 1.5, pitch=1.6)
        ribbon_windows("y", x0, y0, x1, y1, z + 0.9, 1.5, pitch=1.6)
    flat_roof(x0, y0, x1, y1, 13.6)
    from models.industry_detail import lift_room, vent_unit, mushroom_vent, door as sdoor
    lift_room(4.4, 4.4, 7.4, 7.4, 13.72, h=2.4)
    vent_unit(8.6, 4.4, 11.4, 6.8, 13.72, h=1.1)
    mushroom_vent(10.6, 11.4, 13.72, r=0.4)
    for (u, v) in ((x0 + 1.5, 0), (x1 - 1.5, 0)):
        pass
    box(x0 + 2.0, y1, 3.6, x1 - 2.0, y1 + 1.8, 3.85, mat(WHITE, tex="panel"))            # entrance canopy
    sdoor("y", y1, (x0 + x1) / 2, z=0.0, w=2.0, h=2.6, colour="#4a5058", canopy=False, lamp=False)
    box(x0 + 0.5, y1, 12.0, x1 - 0.5, y1 + 0.06, 13.2, mat(AEROFLOT, tex="flat"))
    text("ГОСТИНИЦА", x1 - 0.8, y1 + 0.06, 12.2, 0.8, mat(WHITE, tex="flat"), face="y", depth=0.04, width=x1 - x0 - 1.6)
    box(x1, y0 + 0.5, 13.6, x1 + 0.06, y1 - 0.5, 14.0, mat(CC, tex="flat"))


@kind
def terminal_c():
    """Long terminal block with the AEROFLOT letters along its roof. Origin (0, 3)."""
    x0, y0, x1, y1 = 0.5, 3.5, 15.5, 13.5
    box(x0, y0, 0, x1, y1, 0.6, mat(CONC_D, tex="panel"))
    box(x0, y0, 0.6, x1, y1, 10.0, mat("#c8c4b8", tex="panel"))
    for z in (1.0, 4.2, 7.2):
        ribbon_windows("x", x0, y0, x1, y1, z, 2.0, pitch=1.4)
        ribbon_windows("y", x0, y0, x1, y1, z, 2.0, pitch=1.4)
    box(x0 - 0.2, y0 - 0.2, 10.0, x1 + 0.2, y1 + 0.2, 10.8, mat(WHITE, tex="panel"))
    box(x0, y1 + 0.2, 10.2, x1, y1 + 0.24, 10.6, mat(CC, tex="flat"))
    box(x0, y0, 10.8, x1, y1, 11.0, mat(ROOF, tex="roof"))
    text("АЭРОФЛОТ", x1 - 1.0, 10.0, 11.0, 2.0, mat(AEROFLOT, tex="flat"), face="y", depth=0.2, width=13.0)
    box(1.0, 9.6, 11.0, 15.0, 9.8, 11.2, mat(STEEL_D, tex="flat"))
    from models.industry_detail import vent_unit, mushroom_vent, roof_hatch, downpipe
    vent_unit(2.0, 4.4, 5.4, 7.2, 11.0, h=1.2)
    for xx in (8.0, 12.0):
        mushroom_vent(xx, 5.6, 11.0, r=0.4)
    roof_hatch(13.8, 5.0, 11.0)
    for u in (4.0, 8.0, 12.0):                                             # pilasters between the glazing bays
        box(u - 0.2, y1, 0.6, u + 0.2, y1 + 0.15, 10.0, mat("#b4b0a6", tex="panel"))
    downpipe("y", y1 + 0.15, x1 - 0.5, 0.6, 10.0)
    box(x1, y0 + 1.5, 2.8, x1 + 2.2, y1 - 1.5, 3.05, mat(WHITE, tex="panel"))          # canopy over the doors
    for yy in (y0 + 2.0, y1 - 2.0):
        cyl(x1 + 1.9, yy, 0.0, 2.8, 0.12, mat(STEEL, metal=0.5), n=8)


@kind
def heliport():
    """Heliport on the roof of a five-storey block: the pad with the H and a red-white edge."""
    x0, y0, x1, y1 = 1.0, 1.0, 15.0, 15.0
    box(x0, y0, 0, x1, y1, 16.0, mat("#c8c4b8", tex="panel"))
    for k in range(5):
        ribbon_windows("x", x0, y0, x1, y1, 0.9 + k * 3.1, 1.5, pitch=1.5)
        ribbon_windows("y", x0, y0, x1, y1, 0.9 + k * 3.1, 1.5, pitch=1.5)
    box(x0 - 0.3, y0 - 0.3, 16.0, x1 + 0.3, y1 + 0.3, 16.5, mat(WHITE, tex="panel"))
    box(x1 + 0.3, y0, 16.0, x1 + 0.34, y1, 16.5, mat(CC, tex="flat"))
    box(x0, y0, 16.5, x1, y1, 16.6, mat("#5c5c58", tex="roof"))
    cyl(8.0, 8.0, 16.6, 16.62, 5.6, mat(WHITE, tex="flat"), n=32)
    cyl(8.0, 8.0, 16.62, 16.64, 5.2, mat("#5c5c58", tex="roof"), n=32)
    for (a, b, c, d) in ((6.2, 6.0, 9.8, 6.5), (6.2, 9.5, 9.8, 10.0), (7.75, 6.0, 8.25, 10.0)):
        box(a, b, 16.64, c, d, 16.66, mat(WHITE, tex="flat"))
    for k in range(8):                                         # edge lights
        a = 2 * math.pi * k / 8
        ball(8.0 + 6.2 * math.cos(a), 8.0 + 6.2 * math.sin(a), 16.75, 0.15, mat("#f0d040", emit=2.0, tex="flat"), n=6)
        kit.blinker(8.0 + 6.2 * math.cos(a), 8.0 + 6.2 * math.sin(a), 16.8, 0.28, "lamp%d" % (k % 4), 1.2)
    from models.industry_detail import railing, door as sdoor, downpipe, m_dark
    # safety net round the roof edge, the stair head to the pad, an entrance canopy, downpipes
    for (p0, p1) in (((x1 + 0.3, y0), (x1 + 0.3, y1)), ((x0, y1 + 0.3), (x1, y1 + 0.3))):
        railing(p0, p1, 16.0, h=0.6, m=m_dark(), posts=1.2)
    box(x0 + 0.4, y0 + 0.4, 16.6, x0 + 2.6, y0 + 2.4, 18.6, mat("#c8c4b8", tex="panel"))
    box(x0 + 0.3, y0 + 0.3, 18.6, x0 + 2.7, y0 + 2.5, 18.75, mat("#6c6a64", tex="panel"))
    sdoor("y", y0 + 2.4, x0 + 1.5, z=16.6, w=0.9, h=1.9, canopy=False)
    box(x1, 5.0, 3.2, x1 + 2.0, 11.0, 3.45, mat(WHITE, tex="panel"))
    sdoor("x", x1, 8.0, z=0.0, w=2.2, h=2.8, colour="#4a5058", canopy=False, lamp=False)
    downpipe("x", x1, y0 + 0.4, 0.0, 16.0)


@kind
def hangar(small=False, door="x"):
    """A steel arch hangar: corrugated walls on a concrete plinth, arched roof ribs with rust patches and
    skylight strips, a lean-to workshop with windows along one side, a gutter with downpipes.
    door: "x" = big sliding doors open on the +X end (the plane can go in), "y" = the same facing +Y,
    "back_x" / "back_y" = the doors face away (-X / -Y): the visible end is the closed rear gable with a
    personnel door, windows and a ventilation louvre. Origin at the front bounding box (14, 0)."""
    import bpy
    from models.industry_detail import (door as sdoor, downpipe, louvre, window_row, m_dark, swap_xy, glazing)
    before = set(bpy.data.objects)
    x0, y0, x1, y1 = 0.5, 0.8, 15.6, 15.2
    h = 6.0 if small else 8.0
    wc = "#9c9c94" if not small else "#8c7c64"
    wall = mat(wc, rough=0.6, metal=0.3, tex="metal")
    rib = mat("#7c7c74", tex="flat")
    dk = m_dark()
    open_front = door in ("x", "y")
    box(x0 - 0.2, y0 - 0.2, 0, x1 + 0.1, y1 + 0.2, 0.35, mat(CONC_D, tex="panel"))       # plinth
    box(x0, y0, 0, x1, y0 + 0.3, h, wall)
    box(x0, y1 - 0.3, 0, x1, y1, h, wall)
    box(x0, y0, 0, x0 + 0.3, y1, h, wall)
    k = x0 + 0.4
    while k < x1:                                                       # corrugation on the +Y side wall
        box(k - 0.04, y1, 0.35, k + 0.04, y1 + 0.04, h, rib)
        k += 0.4
    for xx in (x0 + 0.1, (x0 + x1) / 2, x1 - 0.25):                      # wall columns
        box(xx - 0.12, y1, 0, xx + 0.12, y1 + 0.15, h, dk)
    # barrel roof along x with arched ribs, rust patches and two skylight strips
    n = 12
    rm = mat("#7c7c74", rough=0.6, metal=0.3, tex="metal")
    cy, r = (y0 + y1) / 2, (y1 - y0) / 2
    gl = mat("#5a6470", rough=0.15, metal=0.3, tex="metal")
    for k in range(n):
        a0, a1 = math.pi * k / n, math.pi * (k + 1) / n
        ya, za = cy - r * math.cos(a0), h + r * 0.45 * math.sin(a0)
        yb, zb = cy - r * math.cos(a1), h + r * 0.45 * math.sin(a1)
        mesh([(x0, ya, za), (x1 + 0.3, ya, za), (x1 + 0.3, yb, zb), (x0, yb, zb)], [(0, 1, 2, 3)], rm, "roof")
        if k in (3, 8):
            mesh([(x0 + 1.0, ya, za + 0.03), (x1 - 1.0, ya, za + 0.03), (x1 - 1.0, yb, zb + 0.03), (x0 + 1.0, yb, zb + 0.03)],
                 [(0, 1, 2, 3)], gl, "skylight")
        if k % 4 == 1:
            mesh([(x1 - 3.0, ya, za + 0.02), (x1 - 1.6, ya, za + 0.02), (x1 - 1.6, yb, zb + 0.02), (x1 - 3.0, yb, zb + 0.02)],
                 [(0, 1, 2, 3)], mat("#6c4c34", tex="flat"), "rust")
        for xx in [x0 + 0.2 + i * (x1 - x0) / 5 for i in range(6)]:     # arched ribs
            limb((xx, ya, za + 0.05), (xx, yb, zb + 0.05), 0.07, 0.07, dk, n=4, smooth=False)
    box(x0, y1 - 0.1, h - 0.1, x1 + 0.3, y1 + 0.25, h + 0.1, dk)                      # gutter
    for xx in (x0 + 2.0, x1 - 2.0):
        downpipe("y", y1, xx, 0.35, h)
    # front gable wall (x = x1)
    gpts = [(x1, cy - r * math.cos(math.pi * k / n), h + r * 0.45 * math.sin(math.pi * k / n)) for k in range(n + 1)]
    mesh([(x1, y0, h)] + gpts[1:-1] + [(x1, y1, h)], [tuple(range(n + 1))], wall, "gable")
    k = y0 + 0.5
    while k < y1:                                                      # gable corrugation
        zt = h + r * 0.45 * math.sin(math.acos(max(-1.0, min(1.0, (cy - k) / r))))
        box(x1, k - 0.04, h - 1.2, x1 + 0.04, k + 0.04, zt - 0.1, rib)
        k += 0.5
    if open_front:
        box(x1 - 0.1, y0, h - 1.2, x1, y1, h, wall)
        dm = mat("#6c7c84", rough=0.5, metal=0.4, tex="metal")
        box(x1 + 0.05, y0 - 0.3, h - 1.3, x1 + 0.2, y1 + 0.3, h - 1.15, dk)            # door track
        for (u0, u1) in ((y0, y0 + 4.0), (y1 - 4.0, y1)):                            # leaves pushed aside
            box(x1 - 0.2, u0, 0, x1, u1, h - 1.3, dm)
            for zz in (1.5, 3.0, 4.5):
                if zz < h - 1.4:
                    box(x1, u0 + 0.1, zz - 0.05, x1 + 0.04, u1 - 0.1, zz + 0.05, dk)
            for uu in (u0 + 1.0, u0 + 2.0, u0 + 3.0):
                box(x1, uu - 0.04, 0.1, x1 + 0.04, uu + 0.04, h - 1.4, dk)
        box(x1 - 0.2, y0 + 4.0, 0, x1 - 0.1, y1 - 4.0, 0.05, mat("#3c3c3c", tex="flat"))
        box(x1 - 8.0, y0 + 4.2, 0.0, x1 - 0.2, y1 - 4.2, 0.01, mat("#4c4c48", tex="roof"))  # oil-stained floor
        box(x1, y0, h - 1.45, x1 + 0.04, y1, h - 1.3, mat(CC, tex="flat"))            # company stripe
    else:
        box(x1 - 0.05, y0 + 0.3, 0.35, x1 + 0.03, y1 - 0.3, h - 1.2, mat("#a8a69e", tex="panel"))   # brick-on-edge base wall
        for zz in (2.0, 4.0, 6.0):
            if zz < h - 1.3:
                box(x1 + 0.03, y0 + 0.3, zz - 0.03, x1 + 0.05, y1 - 0.3, zz + 0.03, mat("#7c7a74", tex="flat"))
        sdoor("x", x1 + 0.03, cy + 3.0, z=0.35, w=1.1, h=2.2, colour="#5a6470")
        window_row("x", x1 + 0.03, y1, 2.6, y0 + 1.0, cy + 1.6, 3, w=1.4, h=1.4)
        louvre("x", x1, cy - 1.2, cy + 1.2, h + 0.8, h + 2.0)
        box(x1, y0, h - 0.2, x1 + 0.04, y1, h - 0.05, mat(CC, tex="flat"))
    if door in ("y", "back_y"):
        swap_xy(before)
    if open_front and not small:
        if door == "x":
            text("АЭРОФЛОТ", x1 + 0.02, cy + 3.5, h + 0.3, 1.0, mat(AEROFLOT, tex="flat"), face="x", depth=0.04, width=7.0)
        else:
            text("АЭРОФЛОТ", cy + 3.5, x1 + 0.02, h + 0.3, 1.0, mat(AEROFLOT, tex="flat"), face="y", depth=0.04, width=7.0)


@kind
def helipad(cx=8.0, cy=8.0, d=12.4, z=0.0):
    """A helicopter pad decal over the apron: a round pad of darker sealed concrete with expansion
    joints, the white touchdown ring and H, a dashed outer edge line, yellow edge lights on little
    housings, tie-down rings, and a weight/size marking. Centred on (cx, cy), diameter d, at height z."""
    r = d / 2
    z0 = z + 0.004
    cyl(cx, cy, z, z0, r, mat("#6a6a66", tex="panel"), n=48)
    jm = mat("#55554f", tex="flat")
    box(cx - r * 0.98, cy - 0.04, z0, cx + r * 0.98, cy + 0.04, z0 + 0.0006, jm)
    box(cx - 0.04, cy - r * 0.98, z0, cx + 0.04, cy + r * 0.98, z0 + 0.0006, jm)
    wm = mat(WHITE, tex="flat")
    for k in range(32):                                                 # dashed edge line
        if k % 2:
            continue
        a0, a1 = 2 * math.pi * k / 32, 2 * math.pi * (k + 1) / 32
        rr = r - 0.35
        rod(cx + rr * math.cos(a0), cy + rr * math.sin(a0), z0 + 0.002, cx + rr * math.cos(a1), cy + rr * math.sin(a1),
            z0 + 0.002, 0.09, wm)
    rt = r * 0.62                                                       # touchdown ring
    n = 40
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        rod(cx + rt * math.cos(a0), cy + rt * math.sin(a0), z0 + 0.002, cx + rt * math.cos(a1), cy + rt * math.sin(a1),
            z0 + 0.002, 0.2, wm)
    hh, hw = rt * 0.62, rt * 0.42                                       # the H, upright on screen (bars along x)
    for (a0, b0, a1, b1) in ((cx - hh, cy - hw - 0.25, cx + hh, cy - hw + 0.25),
                             (cx - hh, cy + hw - 0.25, cx + hh, cy + hw + 0.25),
                             (cx - 0.25, cy - hw, cx + 0.25, cy + hw)):
        box(a0, b0, z0 + 0.001, a1, b1, z0 + 0.003, wm)
    lm = mat("#ffd040", emit=2.0, tex="flat")
    hm = mat("#3c3c38", tex="flat")
    for k in range(8):                                                  # edge lights
        a = 2 * math.pi * (k + 0.5) / 8
        px, py = cx + (r + 0.1) * math.cos(a), cy + (r + 0.1) * math.sin(a)
        cyl(px, py, z, z + 0.14, 0.16, hm, n=8)
        cyl(px, py, z + 0.14, z + 0.24, 0.1, lm, n=8)
        kit.blinker(px, py, z + 0.2, 0.28, "lamp%d" % (k % 4), 1.2)
    for a in (0.785, 2.356, 3.927, 5.498):                              # tie-down rings
        px, py = cx + rt * 0.75 * math.cos(a), cy + rt * 0.75 * math.sin(a)
        cyl(px, py, z0, z0 + 0.01, 0.16, mat("#2c2c2a", tex="flat"), n=10)


@kind
def radar(frame=0):
    """Surveillance radar: a lattice pedestal with a rotating parabolic-mesh antenna. frame 0..11."""
    cx, cy = 8.0, 8.0
    st = mat("#8c8c84", rough=0.5, metal=0.5, tex="metal")
    lattice(cx - 0.8, cy - 0.8, cx + 0.8, cy + 0.8, 0, 4.0, st, t=0.07, step=2.0)
    cyl(cx, cy, 4.0, 4.6, 0.6, mat(STEEL_D, metal=0.5), n=10)
    a = 2 * math.pi * frame / 12
    ux, uy = math.cos(a), math.sin(a)                                  # antenna faces (ux, uy)
    vx, vy = -uy, ux
    am = mat("#d8d4cc", rough=0.5, metal=0.4, tex="metal")
    # curved reflector: a strip of panels bent round
    pts = []
    for k in range(7):
        t = -1 + 2 * k / 6
        off = -0.6 * (1 - t * t)
        pts.append((cx + vx * t * 2.6 + ux * off, cy + vy * t * 2.6 + uy * off))
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        mesh([(x0, y0, 4.8), (x1, y1, 4.8), (x1, y1, 6.6), (x0, y0, 6.6)], [(0, 1, 2, 3)], am, "dish")
        mesh([(x0, y0, 6.6), (x1, y1, 6.6), (x1, y1, 4.8), (x0, y0, 4.8)], [(0, 1, 2, 3)], am, "dish")
    limb((cx, cy, 5.0), (cx + ux * 1.6, cy + uy * 1.6, 5.7), 0.08, 0.08, st, n=4, smooth=False)
    box(cx + ux * 1.6 - 0.2, cy + uy * 1.6 - 0.2, 5.5, cx + ux * 1.6 + 0.2, cy + uy * 1.6 + 0.2, 5.9, st)


@kind
def windsock(frame=0):
    """Windsock pole with a red-and-white striped sock, four wind states. Origin at (4, 11)."""
    cx, cy = 4.5, 11.5
    box(cx - 0.06, cy - 0.06, 0, cx + 0.06, cy + 0.06, 6.0, mat(STEEL, metal=0.5))
    a = math.radians((-40, 0, 40, 80)[frame % 4])
    droop = (0.9, 0.5, 0.35, 0.6)[frame % 4]
    ux, uy = math.cos(a), math.sin(a)
    for k in range(4):
        t0, t1 = k * 0.55, (k + 1) * 0.55
        r0, r1 = 0.32 - k * 0.05, 0.27 - k * 0.05
        limb((cx + ux * t0, cy + uy * t0, 5.8 - droop * t0), (cx + ux * t1, cy + uy * t1, 5.8 - droop * t1), r0, r1,
             mat(RED if k % 2 == 0 else WHITE, tex="flat"), n=8)


@kind
def apt_fence(along="y"):
    """Concrete airfield fence panels with a barbed-wire top, along y (x = 0..0.3) or x."""
    m = mat("#a09e96", tex="panel")
    wm = mat("#3c3c3c", tex="flat")
    if along == "y":
        box(0.05, 0, 0, 0.3, 16, 2.0, m)
        for k in range(5):
            box(0.0, k * 4.0, 0, 0.35, k * 4.0 + 0.3, 2.2, mat(CONC_D, tex="panel"))
        box(0.15, 0, 2.4, 0.2, 16, 2.45, wm)
    else:
        box(0, 0.05, 0, 16, 0.3, 2.0, m)
        for k in range(5):
            box(k * 4.0, 0.0, 0, k * 4.0 + 0.3, 0.35, 2.2, mat(CONC_D, tex="panel"))
        box(0, 0.15, 2.4, 16, 0.2, 2.45, wm)


@gkind
def airfield_building(v="a"):
    """The small airfield's buildings, low enough for ground sprites: a wooden terminal hut with
    the AEROFLOT board (a), a fuel store with tanks (b), the yard under the tower (c)."""
    grass(seed=3)
    if v == "a":
        from models.industry_detail import door as sdoor, window_row, downpipe
        box(2.8, 2.8, 0, 12.2, 9.2, 0.4, mat(CONC_D, tex="panel"))
        box(3.0, 3.0, 0.4, 12.0, 9.0, 3.0, mat("#8c7c5c", tex="wood"))
        k = 3.3
        while k < 9.0:                                                         # board battens
            box(12.0, k - 0.04, 0.4, 12.05, k + 0.04, 3.0, mat("#6c5c44", tex="flat"))
            k += 0.6
        gable(3.0, 3.0, 12.0, 9.0, 3.0, 1.4, mat("#5c6c5c", tex="roof"), along="y", over=0.3)
        window_row("x", 12.0, 9.0, 1.3, 3.4, 6.6, 2, w=1.0, h=1.2, frame="#e8e0d0")
        window_row("y", 12.0, 9.0, 1.3, 4.0, 11.0, 3, w=1.0, h=1.2, frame="#e8e0d0")
        sdoor("x", 12.0, 7.8, z=0.4, w=1.0, h=2.0, colour="#5c4c38")
        box(12.0, 6.9, 0.0, 13.2, 8.7, 0.4, mat(CONC, tex="panel"))            # porch step
        box(12.0, 4.0, 2.2, 12.06, 8.0, 2.9, mat(AEROFLOT, tex="flat"))
        downpipe("y", 9.0, 11.6, 0.4, 3.0)
        cyl(5.0, 6.0, 3.6, 5.0, 0.25, mat("#8c4c3c", tex="brick"), n=8)      # stove chimney
        slabs(lambda x, y: x > 12.5, seed=4)
    elif v == "b":
        from models.industry_detail import horizontal_tank, door as sdoor, window_row
        box(1.6, 2.6, 0, 8.6, 12.4, 0.12, mat(CONC_D, tex="panel"))               # bund floor and kerb
        for (a0, b0, a1, b1) in ((8.4, 2.6, 8.6, 12.4), (1.6, 12.2, 8.6, 12.4)):
            box(a0, b0, 0, a1, b1, 0.5, mat(CONC, tex="panel"))
        for (tx, ty) in ((5.0, 5.0), (5.0, 10.0)):
            horizontal_tank(tx, ty, 2.5, 1.1, z=0.2, colour="#a8a8a0")
        box(10.0, 3.0, 0, 13.0, 7.0, 2.6, mat(SILICATE, tex="brick"))             # pump house
        box(9.85, 2.85, 2.6, 13.15, 7.15, 2.8, mat(CONC, tex="panel"))
        box(10.0, 3.0, 2.8, 13.0, 7.0, 2.9, mat(ROOF, tex="roof"))
        sdoor("x", 13.0, 5.8, w=0.9, h=2.0, colour="#5c6458")
        window_row("y", 13.0, 7.0, 1.2, 10.4, 12.6, 1, w=0.8, h=0.9)
        box(13.0, 3.4, 1.9, 13.04, 4.6, 2.4, mat("#c8b040", tex="flat"))       # fuel grade plate
        for yy in (5.0, 10.0):                                                  # filling pipes to the pump house
            pipe((7.6, yy, 0.6), (10.0, min(yy, 6.6), 0.6), 0.08, mat("#5c5c58", metal=0.5, tex="metal"))
        slabs(lambda x, y: x > 13.5, seed=5)
    else:
        slabs(lambda x, y: x > 2.0, seed=6)


@kind
def small_tower():
    """The small airfield's tower: a two-storey silicate brick house with a glazed cab on top."""
    box(3.0, 3.0, 0, 11.0, 11.0, 6.0, mat(SILICATE, tex="brick"))
    windows_on("x", 3.0, 3.0, 11.0, 11.0, 1.0, 2, 3.0, w=1.2, h=1.4, pitch=2.0)
    windows_on("y", 3.0, 3.0, 11.0, 11.0, 1.0, 2, 3.0, w=1.2, h=1.4, pitch=2.0)
    flat_roof(3.0, 3.0, 11.0, 11.0, 6.0, parapet=0.3)
    box(5.0, 5.0, 6.0, 9.5, 9.5, 8.6, mat("#3c5068", rough=0.12, metal=0.35, tex="flat"))
    box(4.8, 4.8, 8.6, 9.7, 9.7, 9.0, mat(WHITE, tex="panel"))
    box(9.7, 4.8, 8.6, 9.74, 9.7, 8.8, mat(CC, tex="flat"))
    box(7.2, 7.2, 9.0, 7.3, 7.3, 11.0, mat(STEEL_D))


# ---------------------------------------------------------------- docks (river port)

LEVEL = 3.27         # one OpenTTD height level in model metres (8 px at 1x)


# ---------------------------------------------------------------- jetways (2659-2662)
# OpenTTD draws them as small 3 x 3 boxes at the stands of the big airports, but the sprites reach out to
# the concourse like OpenGFX's: the arms below follow OpenGFX's sprite outlines (world directions and
# lengths measured from them), so they meet the buildings where OpenGFX's do. Not clipped to the tile.
JETWAYS = {
    # n: (rotunda centre in tile coordinates, [(direction, length m, telescopic?)])
    1: ((8.5, 12.5), [((1, -1), 2.6, True), ((-1, -1), 4.0, False), ((0, 1), 2.4, False)]),
    2: ((3.5, 8.5), [((1, -1), 3.0, True), ((-1, 0), 8.0, False)]),
    3: ((4.5, 3.5), [((-1, 1), 5.0, True), ((0, -1), 5.6, False)]),
}


def _tube(p0, p1, z0=2.1, h=2.4, w=2.2, tele=False):
    """A jetway corridor from p0 to p1 (x, y): ribbed light-grey body, a glazed band on both sides,
    the company-colour stripe, darker telescopic sections."""
    body = mat("#c4c4bc" if not tele else "#a8a8a0", rough=0.5, metal=0.4, tex="metal")
    beam((p0[0], p0[1], z0), (p1[0], p1[1], z0), w, h, body)
    beam((p0[0], p0[1], z0 + h * 0.45), (p1[0], p1[1], z0 + h * 0.45), w + 0.06, h * 0.32,
         mat("#3c4c5c", rough=0.12, metal=0.35, tex="flat"))
    beam((p0[0], p0[1], z0 + h * 0.2), (p1[0], p1[1], z0 + h * 0.2), w + 0.07, h * 0.12, mat(CC, tex="flat"))
    L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    n = int(L / 1.3) if tele else 0              # telescopic sections overlap: a joint ring at each
    for k in range(1, n + 1):
        t = k / (n + 1)
        x, y = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
        ux, uy = (p1[0] - p0[0]) / L * 0.06, (p1[1] - p0[1]) / L * 0.06
        beam((x - ux, y - uy, z0 - 0.02), (x + ux, y + uy, z0 - 0.02), w + 0.05, h + 0.04, mat("#8c8c86", metal=0.4, tex="flat"))


@kind
def jetway(n=1, part=None):
    """Passenger boarding bridge n (1-3): the rotunda on its column, the fixed corridor to the concourse,
    the telescopic arm on a wheeled lift leg with the cab and bellows; n = 4: the long passenger tunnel
    (bbox (0, 8), 14 x 3) along x."""
    cm = mat("#8c8c86", rough=0.5, metal=0.4, tex="metal")
    if n == 4:
        _tube((-0.5, 9.5), (14.5, 9.5), z0=1.4, h=2.6, w=2.6)
        for xx in (2.0, 7.0, 12.0):
            box(xx - 0.25, 9.25, 0, xx + 0.25, 9.75, 1.4, cm)
        return
    (cx, cy), arms = JETWAYS[n]
    cyl(cx, cy, 0, 2.1, 0.45, cm, n=10)                                     # column
    cyl(cx, cy, 2.0, 4.7, 1.35, mat("#c4c4bc", rough=0.5, metal=0.4, tex="metal"), n=16)   # rotunda
    cyl(cx, cy, 4.7, 4.85, 1.45, mat("#6c6c66", metal=0.4), n=16)
    cyl(cx, cy, 3.1, 3.9, 1.37, mat("#3c4c5c", rough=0.12, metal=0.35, tex="flat"), n=16)
    for (dx, dy), L, tele in arms:
        d = math.hypot(dx, dy)
        ux, uy = dx / d, dy / d
        p0 = (cx + ux * 1.1, cy + uy * 1.1)
        p1 = (cx + ux * L, cy + uy * L)
        _tube(p0, p1, tele=tele)
        if tele:
            # lift leg with its wheel bogie under the cab, the cab and the black bellows hood
            lx, ly = cx + ux * (L - 1.0), cy + uy * (L - 1.0)
            for s_ in (-1, 1):
                px, py = lx - uy * 0.7 * s_, ly + ux * 0.7 * s_
                box(px - 0.12, py - 0.12, 0.5, px + 0.12, py + 0.12, 2.1, cm)
            box(lx - 0.9, ly - 0.9, 0.1, lx + 0.9, ly + 0.9, 0.55, mat("#3c3c3a", metal=0.4))
            beam((p1[0] - ux * 0.1, p1[1] - uy * 0.1, 2.0), (p1[0] + ux * 0.35, p1[1] + uy * 0.35, 2.0), 2.4, 2.6,
                 mat("#3a3a38", rough=0.8))
        else:
            for t in (0.5,):                                                 # a support column under the corridor
                px, py = cx + ux * L * t + ux * 0.5, cy + uy * L * t + uy * 0.5
                box(px - 0.2, py - 0.2, 0, px + 0.2, py + 0.2, 2.1, cm)


NOCLIP.add("jetway")


class _AB:
    """Dock frame: a along the dock's axis, b across it (axis x: a = x, b = y; axis y: a = y, b = x).
    The b+ side and the a+ end are the visible ones in both cases."""
    def __init__(self, axis):
        self.ax = axis

    def p(self, a, b, z=0.0):
        return (a, b, z) if self.ax == "x" else (b, a, z)

    def box(self, a0, b0, z0, a1, b1, z1, m):
        if self.ax == "x":
            return box(a0, b0, z0, a1, b1, z1, m)
        return box(b0, a0, z0, b1, a1, z1, m)

    def cyl(self, a, b, z0, z1, r, m, n=12, r1=None):
        x, y, _ = self.p(a, b)
        return cyl(x, y, z0, z1, r, m, n=n, r1=r1)

    def limb(self, p0, p1, r0, r1, m, n=8, smooth=False):
        return limb(self.p(*p0), self.p(*p1), r0, r1, m, n=n, smooth=smooth)

    def rod(self, p0, p1, t, m):
        return rod(*self.p(*p0), *self.p(*p1), t, m)

    def mesh(self, verts, faces, m, name="part"):
        vs = [self.p(a, b, z) for a, b, z in verts]
        if self.ax == "y":                         # the swap mirrors: keep faces pointing out
            faces = [tuple(reversed(f)) for f in faces]
        return mesh(vs, faces, m, name)


CRANE = "#c89a2c"          # port crane yellow
LAMP_ON = "#ffe0a0"


def _lattice_beam(F, p0, p1, w, h, m, step=1.6, t=0.07):
    """A box-lattice boom from p0 to p1 ((a, b, z) points, roughly along a): four chords and zigzag web."""
    import numpy as np
    p0, p1 = np.array(p0, float), np.array(p1, float)
    d = p1 - p0
    L = float(np.linalg.norm(d))
    u = d / L
    side = np.array([0.0, 1.0, 0.0])
    up = np.cross(u, side)
    up /= np.linalg.norm(up)
    taper = lambda f: 1.0 - 0.55 * f
    for sb in (-1, 1):
        for sz in (-1, 1):
            q0 = p0 + side * sb * w / 2 + up * sz * h / 2
            q1 = p1 + side * sb * w / 2 * taper(1) + up * sz * h / 2 * taper(1)
            F.rod(tuple(q0), tuple(q1), t, m)
    n = max(2, int(L / step))
    for i in range(n):
        f0, f1 = i / n, (i + 1) / n
        for sb in (-1, 1):
            a0 = p0 + d * f0 + side * sb * w / 2 * taper(f0) + up * h / 2 * taper(f0) * (1 if i % 2 else -1)
            a1 = p0 + d * f1 + side * sb * w / 2 * taper(f1) + up * h / 2 * taper(f1) * (-1 if i % 2 else 1)
            F.rod(tuple(a0), tuple(a1), t * 0.6, m)
        for sz in (-1, 1):
            a0 = p0 + d * f0 + up * sz * h / 2 * taper(f0) - side * w / 2 * taper(f0)
            a1 = p0 + d * f0 + up * sz * h / 2 * taper(f0) + side * w / 2 * taper(f0)
            F.rod(tuple(a0), tuple(a1), t * 0.6, m)


def portal_crane(F, a, b0, b1, deck=1.0, slew_to=1, boom=0.62, load=True):
    """A Soviet port portal crane (the Kirov / Ganz 'Sokol' kind) on the quay rails at b0 and b1: box-
    girder portal legs on rail bogies, the slewing turntable with machinery house, cab and
    counterweight, A-frame, the luffing lattice jib with the hinged proboscis, hoist rope, hook block
    and a sling of crates. Everything stays between b0 and b1 and the jib slews along the axis (slew_to
    = +1 / -1) so the crane does not leave the dock's bounding box."""
    cm = mat(CRANE, rough=0.55, metal=0.35, tex="metal")
    dk = mat("#2c2c2a", rough=0.6, metal=0.5)
    bc = (b0 + b1) / 2
    zp = deck + 7.0                              # portal girder top
    sa = 2.3
    # rail bogies and the four legs (tapering box sections leaning in to the portal ring)
    for la in (a - sa, a + sa):
        for lb in (b0, b1):
            F.box(la - 0.9, lb - 0.3, deck + 0.15, la + 0.9, lb + 0.3, deck + 0.75, dk)
            for k in (-0.5, 0.5):
                F.limb((la + k, lb - 0.3, deck + 0.45), (la + k, lb + 0.3, deck + 0.45), 0.25, 0.25, dk, n=10)
            top = (a + (la - a) * 0.55, bc + (lb - bc) * 0.62, zp)
            F.limb((la, lb, deck + 0.75), top, 0.28, 0.2, cm, n=4)
    for lb in (b0, b1):                                                     # portal girders
        F.box(a - sa * 0.6, bc + (lb - bc) * 0.66 - 0.25, zp - 0.6, a + sa * 0.6, bc + (lb - bc) * 0.66 + 0.25, zp, cm)
    for la in (a - sa * 0.55, a + sa * 0.55):
        F.box(la - 0.25, b0 + 0.6, zp - 0.6, la + 0.25, b1 - 0.6, zp, cm)
    F.cyl(a, bc, zp, zp + 0.7, 1.35, cm, n=18)                             # slewing ring
    F.cyl(a, bc, zp + 0.7, zp + 0.85, 1.6, dk, n=18)
    # turntable: machinery house to the rear, operator's cab at the front, counterweight at the back
    s = slew_to
    zt = zp + 0.85
    hb = min(1.35, (b1 - b0) / 2 - 0.3)
    rear0, rear1 = sorted((a - s * 3.0, a + s * 0.8))
    F.box(rear0, bc - hb, zt, rear1, bc + hb, zt + 2.6, mat("#d0ccc0", rough=0.6, metal=0.2, tex="panel"))
    F.box(rear0 - 0.05, bc - hb - 0.05, zt + 2.6, rear1 + 0.05, bc + hb + 0.05, zt + 2.75, mat("#6c6c66", tex="roof"))
    for k in range(3):                                                      # windows along the house side
        u = rear0 + 0.5 + k * (rear1 - rear0 - 1.0) / 2.5
        F.box(u, bc + hb, zt + 1.4, u + 0.6, bc + hb + 0.03, zt + 2.1, mat("#3c4c5c", rough=0.12, metal=0.35, tex="flat"))
    cw0, cw1 = sorted((a - s * 3.0, a - s * 3.9))
    F.box(cw0, bc - hb * 0.85, zt + 0.2, cw1, bc + hb * 0.85, zt + 2.2, mat("#4a4a46", metal=0.3, tex="panel"))
    for k in range(4):                                                      # black-yellow warning stripes
        F.box(cw0, bc + hb * 0.85, zt + 0.3 + k * 0.5, cw1, bc + hb * 0.85 + 0.02, zt + 0.55 + k * 0.5,
              mat("#1c1c1c" if k % 2 else "#d8b030", tex="flat"))
    ca = a + s * 1.4
    c0, c1 = sorted((ca - 0.7, ca + 0.7))
    F.box(c0, bc + 0.1, zt + 0.4, c1, bc + hb, zt + 2.3, mat("#d0ccc0", tex="panel"))       # cab
    F.box(c0, bc + hb, zt + 1.2, c1, bc + hb + 0.03, zt + 2.1, mat("#3c4c5c", rough=0.12, metal=0.35, tex="flat"))
    F.box(c1 if s > 0 else c0 - 0.03, bc + 0.2, zt + 1.2, (c1 + 0.03) if s > 0 else c0, bc + hb - 0.1, zt + 2.1,
          mat("#3c4c5c", rough=0.12, metal=0.35, tex="flat"))
    # A-frame over the house
    zA = zt + 6.0
    for sb in (-1, 1):
        F.limb((a - s * 2.2, bc + sb * hb * 0.8, zt + 2.6), (a - s * 0.6, bc + sb * 0.5, zA), 0.14, 0.12, cm)
        F.limb((a + s * 0.6, bc + sb * hb * 0.8, zt + 0.4), (a - s * 0.6, bc + sb * 0.5, zA), 0.14, 0.12, cm)
    F.box(a - s * 0.6 - 0.25, bc - 0.6, zA - 0.2, a - s * 0.6 + 0.25, bc + 0.6, zA + 0.2, cm)
    # luffing jib from the foot at the front of the turntable, the proboscis at its head
    foot = (a + s * 0.8, bc, zt + 0.8)
    L = 8.6
    head = (foot[0] + s * L * math.cos(boom * 1.2), bc, foot[2] + L * math.sin(boom * 1.2))
    _lattice_beam(F, foot, head, 0.9, 0.7, cm, step=1.4, t=0.07)
    tip = (head[0] + s * 1.8, bc, head[2] - 0.9)
    F.limb(head, tip, 0.22, 0.14, cm, n=6)                                  # proboscis
    F.limb((a - s * 0.6, bc, zA), (head[0] - s * 0.6, bc, head[2] + 0.2), 0.08, 0.06, cm, n=5)   # rocker tie
    F.limb((a - s * 0.6, bc, zA), (a - s * 3.6, bc, zt + 2.3), 0.07, 0.07, dk, n=5)             # back stay
    # warning paint on the jib head, beacon on the A-frame
    F.cyl(tip[0], bc, tip[2] - 0.1, tip[2] + 0.1, 0.25, mat(RED, tex="flat"), n=8)
    F.cyl(a - s * 0.6, bc, zA + 0.2, zA + 0.45, 0.12, mat("#ff3020", emit=2.0, tex="flat"), n=8)
    # hoist rope, hook block and a sling load of crates
    zl = deck + 3.2
    rope = mat("#141414", tex="flat")
    F.rod((tip[0], bc - 0.08, tip[2]), (tip[0], bc - 0.08, zl + 1.6), 0.025, rope)
    F.rod((tip[0], bc + 0.08, tip[2]), (tip[0], bc + 0.08, zl + 1.6), 0.025, rope)
    F.box(tip[0] - 0.3, bc - 0.25, zl + 1.3, tip[0] + 0.3, bc + 0.25, zl + 1.7, mat("#d8b030", tex="flat"))
    if load:
        for sb in (-1, 1):
            F.rod((tip[0], bc, zl + 1.3), (tip[0] + 0.7, bc + sb * 0.6, zl + 0.6), 0.02, rope)
            F.rod((tip[0], bc, zl + 1.3), (tip[0] - 0.7, bc + sb * 0.6, zl + 0.6), 0.02, rope)
        F.box(tip[0] - 0.8, bc - 0.7, zl - 0.4, tip[0] + 0.8, bc + 0.7, zl + 0.6, mat("#8c6c44", tex="wood"))


def _crate(F, a, b, z, w=1.2, d=1.0, h=0.9, col="#8c6c44"):
    m = mat(col, tex="wood")
    F.box(a, b, z, a + w, b + d, z + h, m)
    for k in (0.15, 0.5, 0.85):
        F.box(a + w * k - 0.04, b + d, z + 0.02, a + w * k + 0.04, b + d + 0.02, z + h - 0.02, mat("#6c5034", tex="flat"))


def _container(F, a, b, z, col="#4c6c84", along=True):
    """A Soviet 5-ton UUK-5 rail-road container: corrugated steel box, double doors at one end."""
    L, W, H = 2.6, 2.0, 2.3
    a1, b1 = (a + L, b + W) if along else (a + W, b + L)
    m = mat(col, rough=0.6, metal=0.35, tex="metal")
    F.box(a, b, z, a1, b1, z + H, m)
    rib = mat("#2c3c4c", tex="flat")
    n = 6
    for k in range(1, n):
        u = a + (a1 - a) * k / n
        F.box(u - 0.04, b1, z + 0.1, u + 0.04, b1 + 0.03, z + H - 0.1, rib)
    F.box(a1, b + 0.15, z + 0.15, a1 + 0.03, b1 - 0.15, z + H - 0.15, mat("#3c5468", rough=0.6, metal=0.3))
    F.box(a1 + 0.03, (b + b1) / 2 - 0.02, z + 0.2, a1 + 0.05, (b + b1) / 2 + 0.02, z + H - 0.2, rib)


def _lamp(F, a, b, z0, h=9.0):
    """A port lighting mast: a tapered steel pole with a cross arm and two flood lamps lit."""
    pm = mat("#7c7c78", rough=0.5, metal=0.5, tex="metal")
    F.cyl(a, b, z0, z0 + h, 0.14, pm, n=8, r1=0.08)
    F.box(a - 0.6, b - 0.05, z0 + h - 0.2, a + 0.6, b + 0.05, z0 + h - 0.1, pm)
    for k in (-0.5, 0.5):
        F.box(a + k - 0.18, b - 0.15, z0 + h - 0.55, a + k + 0.18, b + 0.15, z0 + h - 0.2, mat("#3c3c3a", metal=0.4))
        F.box(a + k - 0.14, b - 0.12, z0 + h - 0.58, a + k + 0.14, b + 0.12, z0 + h - 0.55, mat(LAMP_ON, emit=3.0, tex="flat"))


def _bollard(F, a, b, z):
    bm = mat("#2a2a28", rough=0.5, metal=0.5)
    F.cyl(a, b, z, z + 0.45, 0.16, bm, n=10)
    F.cyl(a, b, z + 0.45, z + 0.55, 0.24, bm, n=10)


def _fender(F, a, b, z):
    """A lorry tyre hung on a chain against the quay face (at b, facing +b)."""
    F.limb((a, b, z), (a, b + 0.32, z), 0.42, 0.42, mat("#1a1a1a", rough=0.8), n=12)
    F.limb((a, b + 0.33, z), (a, b + 0.34, z), 0.2, 0.2, mat("#0c0c0c", tex="flat"), n=8)
    F.rod((a, b + 0.16, z + 0.42), (a, b - 0.02, z + 0.95), 0.015, mat("#3c3c3a", metal=0.6, tex="flat"))


def _quay_edge(F, a0, a1, b, z, face=1):
    """The quay coping: a steel-capped concrete kerb with white-black paint along the edge at b."""
    F.box(a0, b - 0.35 if face > 0 else b, z, a1, b if face > 0 else b + 0.35, z + 0.18, mat(CONC_D, tex="panel"))
    n = int((a1 - a0) / 1.0)
    for k in range(n):
        if k % 2 == 0:
            u = a0 + k * (a1 - a0) / n
            bb = b if face > 0 else b - 0.01
            F.box(u, bb, z, u + (a1 - a0) / n, bb + 0.01, z + 0.18, mat("#e0dcd0", tex="flat"))


@kind
def dock_flat(axis="x"):
    """The water tile of the dock: a concrete quay deck on piles, the crane rails, a portal crane with a
    sling of crates, bollards and tyre fenders on the quay edges, a lighting mast, cargo on the deck.
    Stays inside the dock's 16 x 8 bounding box (b = 4..12). Origin (0, 4) for axis x, (4, 0) for y."""
    F = _AB(axis)
    z = 1.0
    b0, b1 = 4.0, 12.0
    pm = mat(CONC_D, tex="panel")
    F.box(0.0, b0, z - 0.45, 16.0, b1, z, mat(CONC, tex="panel"))                 # deck slab
    F.box(0.0, b1 - 0.02, z - 0.75, 16.0, b1, z - 0.45, pm)                        # edge beam on the visible side
    for k in range(7):                                                            # piles
        aa = 1.2 + k * 2.27
        for bb in (b0 + 0.5, 8.0, b1 - 0.5):
            F.box(aa - 0.22, bb - 0.22, 0.0, aa + 0.22, bb + 0.22, z - 0.45, pm)
    F.box(15.6, b0, 0.0, 16.0, b1, z - 0.45, pm)                                  # pile cap at the outer end
    for bb in (b0, b1):
        _quay_edge(F, 0.0, 16.0, bb, z, face=1 if bb == b1 else -1)
    # crane rails, sunk in the deck
    for bb in (5.2, 10.8):
        F.box(0.0, bb - 0.06, z, 16.0, bb + 0.06, z + 0.1, mat("#8c8c88", metal=0.7, tex="flat"))
    # fenders on the quay faces, bollards on the edges
    for k in range(6):
        aa = 1.4 + k * 2.65
        _fender(F, aa, b1, z - 0.7)
        _fender(F, aa, b0 - 0.32, z - 0.7)
    for aa in (1.6, 7.9, 14.4):
        _bollard(F, aa, b1 - 0.6, z)
        _bollard(F, aa, b0 + 0.6, z)
    portal_crane(F, 7.4, 5.2, 10.8, deck=z, slew_to=1, boom=0.68)
    _lamp(F, 15.3, b1 - 0.5, z)
    # cargo waiting on the deck: crates on pallets, a cable drum
    for (aa, bb, hz) in ((1.0, 6.2, 0.0), (1.0, 7.3, 0.0), (1.1, 6.7, 0.9)):
        _crate(F, aa, bb, z + hz)
    F.limb((3.4, 6.3, z + 0.7), (3.4, 7.5, z + 0.7), 0.7, 0.7, mat("#7c5c3c", tex="wood"), n=14)


@kind
def dock_slope(slope="ne"):
    """The shore tile of the dock: a concrete ramp with retaining walls up the slope, the road with a rail
    track set in it, a transit shed (corrugated, gable roof in company colour, loading doors and a
    canopy) on the high end, containers and crates on the apron, a lighting mast, bollards at the water
    end. slope: which corners are raised (ne, se, sw, nw). Origins (0, 4) or (4, 0)."""
    axis = "x" if slope in ("ne", "sw") else "y"
    F = _AB(axis)
    hi0 = slope in ("se", "sw")                       # high end at a = 0: SPR_DOCK_SLOPE_SE / _SW lie on the NW / NE slopes (y = 0 / x = 0 raised)
    b0, b1 = 4.0, 12.0
    zlo = 1.0

    def zr(a):                                        # ramp surface
        t = (1 - a / 16) if hi0 else a / 16
        return zlo + (LEVEL - zlo) * t

    def zg(a):                                        # the ground slope under it
        return LEVEL * ((1 - a / 16) if hi0 else a / 16)
    cm, cd = mat(CONC, tex="panel"), mat(CONC_D, tex="panel")
    n = 8
    pts = [16 * k / n for k in range(n + 1)]
    # ramp body: a prism from the ground slope up to the surface, retaining walls on the long sides
    verts, faces = [], []
    for i, aa in enumerate(pts):
        for bb in (b0, b1):
            verts.append((aa, bb, zg(aa) - 0.4))
            verts.append((aa, bb, zr(aa)))
    for i in range(n):
        q = i * 4
        a0b0l, a0b0h, a0b1l, a0b1h = q, q + 1, q + 2, q + 3
        a1b0l, a1b0h, a1b1l, a1b1h = q + 4, q + 5, q + 6, q + 7
        faces += [(a0b0h, a0b1h, a1b1h, a1b0h),                      # top
                  (a0b1l, a1b1l, a1b1h, a0b1h),                      # b+ wall
                  (a0b0l, a0b0h, a1b0h, a1b0l)]                      # b- wall
    e = n * 4
    faces += [(0, 2, 3, 1), (e + 0, e + 1, e + 3, e + 2)]
    F.mesh(verts, faces, cm, "ramp")
    for aa in pts[1:-1]:                                             # wall panel joints
        F.box(aa - 0.04, b1, zg(aa) - 0.2, aa + 0.04, b1 + 0.02, zr(aa), mat("#6c6a64", tex="flat"))
    # coping and kerbs along the walls
    for bb, s_ in ((b1, 1), (b0, -1)):
        F.mesh([(0.0, bb - 0.3 * s_ if s_ > 0 else bb, zr(0.0)), (16.0, bb - 0.3 * s_ if s_ > 0 else bb, zr(16.0)),
                (16.0, bb if s_ > 0 else bb + 0.3, zr(16.0)), (0.0, bb if s_ > 0 else bb + 0.3, zr(0.0)),
                (0.0, bb - 0.3 * s_ if s_ > 0 else bb, zr(0.0) + 0.2), (16.0, bb - 0.3 * s_ if s_ > 0 else bb, zr(16.0) + 0.2),
                (16.0, bb if s_ > 0 else bb + 0.3, zr(16.0) + 0.2), (0.0, bb if s_ > 0 else bb + 0.3, zr(0.0) + 0.2)],
               [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], cd, "coping")
    # road surface with a rail track set into it, running up the ramp
    rd = mat("#5c5c58", tex="roof")
    F.mesh([(0.0, 5.0, zr(0.0) + 0.01), (16.0, 5.0, zr(16.0) + 0.01), (16.0, 11.0, zr(16.0) + 0.01),
            (0.0, 11.0, zr(0.0) + 0.01)], [(0, 1, 2, 3)], rd, "road")
    for bb in (7.3, 8.7):
        F.mesh([(0.0, bb - 0.05, zr(0.0) + 0.02), (16.0, bb - 0.05, zr(16.0) + 0.02), (16.0, bb + 0.05, zr(16.0) + 0.02),
                (0.0, bb + 0.05, zr(0.0) + 0.02)], [(0, 1, 2, 3)], mat("#9c9c98", metal=0.7, tex="flat"), "rail")
    # transit shed on the high end
    s0, s1 = (0.4, 7.4) if hi0 else (8.6, 15.6)
    zs = LEVEL
    wall = mat("#a8a49c", rough=0.6, metal=0.3, tex="metal")
    F.box(s0, b0 + 0.4, zs - 0.4, s1, b1 - 0.4, zs + 4.2, wall)
    for k in range(13):                                              # corrugation on the visible long side
        u = s0 + 0.3 + k * (s1 - s0 - 0.6) / 12
        F.box(u - 0.04, b1 - 0.4, zs, u + 0.04, b1 - 0.38, zs + 4.2, mat("#8c887e", tex="flat"))
    F.box(s0, b1 - 0.4, zs + 3.2, s1, b1 - 0.37, zs + 3.7, mat("#3c4c5c", rough=0.12, metal=0.35, tex="flat"))  # clerestory
    # roof: dark corrugated sheets with ribs down the slope and a ridge cap; company colour only on the
    # fascia board along the visible eaves (a white company must not turn the whole roof white)
    rf = mat("#55575a", rough=0.6, metal=0.35, tex="roof")
    if axis == "x":
        gable(s0, b0 + 0.4, s1, b1 - 0.4, zs + 4.2, 1.3, rf, along="x", over=0.25)
    else:
        gable(b0 + 0.4, s0, b1 - 0.4, s1, zs + 4.2, 1.3, rf, along="y", over=0.25)
    bm_ = (b0 + b1) / 2
    rb = mat("#3e4042", rough=0.6, metal=0.4, tex="flat")
    k = s0 + 0.2
    while k < s1:
        for (bb0, zz0) in ((b1 - 0.15, zs + 4.2 - 0.02), ):
            F.mesh([(k - 0.05, bb0, zz0 + 0.04), (k + 0.05, bb0, zz0 + 0.04), (k + 0.05, bm_, zs + 5.5 + 0.04),
                    (k - 0.05, bm_, zs + 5.5 + 0.04)], [(0, 3, 2, 1)], rb, "rib")
        k += 0.6
    F.box(s0 - 0.25, bm_ - 0.15, zs + 5.45, s1 + 0.25, bm_ + 0.15, zs + 5.6, rb)          # ridge cap
    F.box(s0 - 0.25, b1 - 0.4 + 0.25 - 0.06, zs + 3.95, s1 + 0.25, b1 - 0.4 + 0.25, zs + 4.25, mat(CC, tex="flat"))  # CC fascia
    dm = mat("#5c6058", rough=0.6, metal=0.4, tex="metal")
    for dc in (s0 + 1.9, s1 - 1.9):                                  # two roller doors on the b+ side
        F.box(dc - 1.1, b1 - 0.4, zs, dc + 1.1, b1 - 0.34, zs + 2.8, dm)
        for k in range(1, 6):
            F.box(dc - 1.1, b1 - 0.34, zs + k * 0.5, dc + 1.1, b1 - 0.33, zs + k * 0.5 + 0.04, mat("#3c3c38", tex="flat"))
    F.box(s0, b1 - 0.4, zs + 3.0, s1, b1 + 0.0, zs + 3.12, mat("#6c6c66", metal=0.3))   # canopy over the doors
    end = s1 if hi0 else s0                                          # end wall towards the water: a door
    F.box(end - (0.0 if hi0 else 0.03), 6.4, zs, end + (0.03 if hi0 else 0.0), 9.6, zs + 3.0, dm)
    F.box(end - (0.0 if hi0 else 0.03), 6.9, zs + 3.3, end + (0.03 if hi0 else 0.0), 9.1, zs + 3.9,
          mat("#3c4c5c", rough=0.12, metal=0.35, tex="flat"))
    # apron cargo: two containers and crates between the shed and the water
    lo0, lo1 = (s1 + 0.5, 15.5) if hi0 else (0.5, s0 - 0.5)
    _container(F, lo0 + 0.3, b0 + 0.6, zr(lo0 + 1.6), col="#4c6c84")
    _container(F, lo0 + 0.3, b0 + 0.6, zr(lo0 + 1.6) + 2.3, col="#8c4c34")
    _crate(F, lo1 - 1.6, b1 - 1.8, zr(lo1 - 1.0))
    _crate(F, lo1 - 1.6, b1 - 2.9, zr(lo1 - 1.0))
    _crate(F, lo1 - 1.5, b1 - 2.4, zr(lo1 - 1.0) + 0.9, w=1.0, d=0.9, h=0.7, col="#7c6040")
    water_end = 15.6 if hi0 else 0.4
    for bb in (b0 + 0.5, b1 - 0.5):
        _bollard(F, water_end, bb, zr(water_end))
    _lamp(F, (s1 + 0.6) if hi0 else (s0 - 0.6), b1 - 0.5, zr((s1 + 0.6) if hi0 else (s0 - 0.6)))


# ---------------------------------------------------------------- ship depot (2 tiles along its axis)

@kind
def ship_depot(axis="x", piece="north", part=(0, 0)):
    """A small ship repair yard standing in the water: quay walls on both sides of a basin, over the north tile a
    brick repair hall that the ships pass under, over the south tile the open basin with a gantry crane on both quays.
    Everything is built once, 32 x 16 m along x (axis y: mirrored), and each sprite shows its share:
        north  the hall's outside with its strip of quay (all of tile 0)
        back   tile 1's rear quay with what stands on it, and the hall's dark inside as seen through the gateway
        front  tile 1's front quay and the crane bridge
    Ships are drawn between back and front, and under north. The game has no fixed order for north and back: no pixel
    may belong to both. So each is cut out by the other (holdout), and the gateway itself stays transparent."""
    import bpy
    from models import industry_detail as D
    F = _AB("x")                                              # mirrored for axis y below
    start = set(bpy.data.objects)
    group = {}

    def take(name, before):
        group.setdefault(name, []).extend(o for o in bpy.data.objects if o not in before)
    zq, a1, b0, b1, bi0, bi1 = 1.5, 31.6, 0.4, 15.9, 4.4, 13.3       # quay height, ends; the basin is bi0..bi1
    foot = -0.9                   # ships lie off the lane's middle towards +b (jobs_rail.SHIP_SHIFT): the front quay hides that side of the hull
    hx, hb0, hb1, eave, ridge = 15.4, 1.0, 14.6, 8.6, 10.6            # hall
    bm = (hb0 + hb1) / 2
    conc, dark = mat(CONC, tex="panel"), mat(CONC_D, tex="panel")
    wet, foam = mat("#2c3a30", rough=0.4, tex="flat"), mat("#8fa3ac", rough=0.4, tex="flat")
    edge = mat("#50605e", rough=0.4, tex="flat")                     # the outer face: on a canal it stands against the bank
    dk = mat("#2c2c2a", rough=0.6, metal=0.5)
    timber, rail = mat("#5c4a38", tex="wood"), mat("#8c8c88", metal=0.7, tex="flat")
    brick, sheet = mat("#94604c", tex="brick"), mat("#a8a89e", rough=0.6, metal=0.3, tex="metal")
    crane = mat(CRANE, rough=0.55, metal=0.35, tex="metal")
    cc = mat("#a800a8", tex="flat")                                 # dimmed: a bright company must not glow
    yl, bk = mat("#d8b030", tex="flat"), mat("#1c1c1c", tex="flat")

    def quay(u0, u1, v0, v1, faces, z0=0.0):
        """A length of quay wall; faces: "b" the side towards +b, "a" the end towards +a."""
        F.box(u0, v0, z0, u1, v1, zq, conc)
        F.box(u0, v0, zq, u1, v0 + 0.35, zq + 0.16, dark)
        F.box(u0, v1 - 0.35, zq, u1, v1, zq + 0.16, dark)
        if "b" in faces:                                       # waterline, weed, joints of the wall
            F.box(u0, v1, z0, u1, v1 + 0.05, z0 + 0.55, wet)
            F.box(u0, v1 + 0.05, z0, u1, v1 + 0.08, z0 + 0.13, foam if z0 == 0.0 else edge)
            k = u0 + 2.0
            while k < u1 - 0.5:
                F.box(k - 0.04, v1, z0 + 0.5, k + 0.04, v1 + 0.02, zq, dk)
                k += 4.0
        if "a" in faces:
            F.box(u1, v0, z0, u1 + 0.05, v1 + 0.05, z0 + 0.55, wet)
            F.box(u1 + 0.05, v0, z0, u1 + 0.08, v1 + 0.08, z0 + 0.13, foam)

    def ladder(a, b, z0=0.0):
        for s in (-0.22, 0.22):
            F.rod((a + s, b + 0.14, z0 + 0.1), (a + s, b + 0.14, zq + 0.7), 0.045, yl)
        z = z0 + 0.3
        while z < zq + 0.3:
            F.rod((a - 0.22, b + 0.14, z), (a + 0.22, b + 0.14, z), 0.035, yl)
            z += 0.32

    def head(b, z0=0.0):                                               # pile cluster at the mouth of the basin, striped
        for (da, db) in ((-0.35, 0.0), (0.05, -0.3), (0.05, 0.3)):
            F.cyl(a1 + da, b + db, z0, 2.7, 0.26, timber, n=8)
        F.cyl(a1 - 0.08, b, 2.0, 2.45, 0.68, yl, n=12)
        F.cyl(a1 - 0.08, b, 2.45, 2.9, 0.68, bk, n=12)
        F.cyl(a1 - 0.08, b, 2.9, 3.0, 0.6, mat("#b8b4a8", tex="flat"), n=12)

    # ---- the hall over the north tile
    t = set(bpy.data.objects)
    quay(0.0, 16.0, bi1, b1, "b", foot)
    F.box(0.0, hb1 - 0.4, zq, hx, hb1, 3.4, brick)
    F.box(0.0, hb1 - 0.4, 3.4, hx, hb1, eave, brick)
    D.glazing("y", 0.0, 0.0, hx, hb1, 4.0, 2.6, 1.0, 7.2, pitch=1.05, rows=3)
    D.glazing("y", 0.0, 0.0, hx, hb1, 4.0, 2.6, 8.4, 14.6, pitch=1.05, rows=3)
    for a in (0.3, 7.8, hx - 0.35):                                  # piers
        F.box(a - 0.35, hb1, zq, a + 0.35, hb1 + 0.22, eave, mat("#85543f", tex="brick"))
    F.box(0.0, hb1, 7.45, hx, hb1 + 0.12, 7.9, cc)                    # the company's band under the eaves
    D.door("y", hb1, 4.2, z=zq, w=1.0, h=2.1, colour="#4c5a54", canopy=False, lamp=True)
    D.downpipe("y", hb1 + 0.2, 7.8, zq, eave)
    # gable wall: front jamb, tympanum with the name; the opening is bi0..bi1, 7.6 m high
    F.box(hx - 0.4, bi1, zq, hx, hb1, eave, brick)
    F.mesh([(hx, hb0, 7.6), (hx, hb1, 7.6), (hx, hb1, eave), (hx, bm, ridge), (hx, hb0, eave),
            (hx - 0.4, hb0, 7.6), (hx - 0.4, hb1, 7.6), (hx - 0.4, hb1, eave), (hx - 0.4, bm, ridge), (hx - 0.4, hb0, eave)],
           [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5), (0, 5, 6, 1)], sheet, "gable")
    F.box(hx, hb0, 7.45, hx + 0.12, hb1, 7.85, cc)
    F.box(hx, 3.5, 8.0, hx + 0.12, 12.2, 9.1, mat("#2c3a44", tex="flat"))
    for k in range(5):                                          # warning stripes on the jamb
        F.box(hx, bi1, zq + k * 0.45, hx + 0.03, bi1 + 0.45, zq + (k + 1) * 0.45, yl if k % 2 else bk)
    # roof: two slopes of sheets with seams, a glazed lantern along the ridge, extractors
    rm, seam = mat("#6a6a62", rough=0.7, metal=0.2, tex="roof"), mat("#52524e", tex="flat")
    slope = (ridge - eave) / (hb1 - bm)
    zr = lambda b: ridge - slope * abs(b - bm)
    for (u, v) in ((hb0 - 0.4, bm), (bm, hb1 + 0.4)):
        F.mesh([(-0.1, u, zr(u)), (hx + 0.35, u, zr(u)), (hx + 0.35, v, zr(v)), (-0.1, v, zr(v)),
                (-0.1, u, zr(u) + 0.18), (hx + 0.35, u, zr(u) + 0.18), (hx + 0.35, v, zr(v) + 0.18), (-0.1, v, zr(v) + 0.18)],
               [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], rm, "roof")
        k = 0.6
        while k < hx:
            F.mesh([(k - 0.05, u, zr(u) + 0.2), (k + 0.05, u, zr(u) + 0.2), (k + 0.05, v, zr(v) + 0.2), (k - 0.05, v, zr(v) + 0.2)],
                   [(0, 1, 2, 3)], seam, "seam")
            k += 1.25
    for (k, u, v) in ((2.4, 10.4, 13.0), (12.4, 11.2, 14.0), (9.9, 1.4, 3.4)):                # renewed and rusty sheets
        F.mesh([(k - 0.6, u, zr(u) + 0.19), (k + 0.6, u, zr(u) + 0.19), (k + 0.6, v, zr(v) + 0.19), (k - 0.6, v, zr(v) + 0.19)],
               [(0, 1, 2, 3)], mat("#7a5a46" if k < 12 else "#84847c", tex="roof"), "sheet")
    F.box(1.6, bm - 1.5, ridge - 0.7, 13.4, bm + 1.5, ridge + 0.9, mat("#77776f", rough=0.6, metal=0.3, tex="metal"))
    D.glazing("y", 1.6, bm - 1.5, 13.4, bm + 1.5, ridge - 0.1, 0.8, 1.9, 13.1, pitch=1.1, rows=1)
    F.box(1.4, bm - 1.8, ridge + 0.9, 13.6, bm + 1.8, ridge + 1.08, mat("#5a5a55", tex="roof"))
    for a in (4.0, 10.6):
        D.mushroom_vent(a, bm, ridge + 1.08, r=0.4)
    # quay strip in front of the hall
    for a in (2.4, 13.2):
        _bollard(F, a, b1 - 0.6, zq + 0.02)
    for a in (1.3, 6.6, 11.9):
        _fender(F, a, b1 - 0.2, 0.5)
    ladder(9.4, b1, foot)
    D.cat_ladder("y", hb1, 1.6, zq, eave, cage=False, w=0.45)
    take("hall", t)

    # ---- inside of the hall, only seen through its gateway
    t = set(bpy.data.objects)
    inw = mat("#4c5450", tex="plaster")
    F.box(0.1, hb0, 0.0, hx - 0.1, hb0 + 0.3, eave - 0.2, inw)
    F.box(0.0, hb0 + 0.3, 0.0, hx - 0.1, bi0, zq, mat("#565a56", tex="panel"))
    F.box(0.0, bi0, 0.0, hx - 0.02, bi1, 0.02, mat("#0c1826", rough=0.5, tex="flat"))              # dark water
    F.box(0.0, hb0 + 0.3, 0.0, 0.1, hb1 - 0.4, 7.4, mat("#1c2224", tex="flat"))
    for a in (3.0, 7.0, 11.0):
        F.box(a - 0.2, hb0 + 0.3, zq, a + 0.2, hb0 + 0.6, eave, mat("#343836", tex="flat"))
    for a in (5.0, 9.0, 13.2):                                   # lamps over the inner quay, their light on the wall
        for q in range(5):
            w = 1.5 - 0.22 * q
            F.mesh([(a - w, hb0 + 0.32 + q * 0.01, zq + 0.45 * q), (a + w, hb0 + 0.32 + q * 0.01, zq + 0.45 * q),
                    (a + 0.4, hb0 + 0.32 + q * 0.01, 5.2), (a - 0.4, hb0 + 0.32 + q * 0.01, 5.2)],
                   [(0, 3, 2, 1)], mat("#8c7852", emit=0.2 + 0.2 * q, tex="flat"), "shine")
        F.box(a - 0.35, hb0 + 0.3, 5.2, a + 0.35, hb0 + 0.75, 5.5, mat("#ffe0a0", emit=1.6, tex="flat"))
    take("inside", t)

    ca, r0, r1, zb = 26.4, 2.0, 14.6, 10.4

    # ---- the rear quay of the south tile
    t = set(bpy.data.objects)
    quay(16.0, a1, b0, bi0, "ab")
    F.box(hx - 0.4, hb0, zq, hx, bi0, 7.6, brick)                     # the gateway's rear jamb: behind every ship
    F.box(hx - 0.6, b0, 0.0, 16.0, bi0, zq, conc)
    for k in range(5):
        F.box(hx, bi0 - 0.45, zq + k * 0.45, hx + 0.03, bi0, zq + (k + 1) * 0.45, yl if k % 2 else bk)
    F.box(16.0, r0 - 0.06, zq, a1 - 0.6, r0 + 0.06, zq + 0.1, rail)
    for a in (18.6, 23.8, 29.0):
        _fender(F, a, bi0, 0.95)
    ladder(21.0, bi0)
    _bollard(F, 22.6, bi0 - 0.55, zq + 0.02)
    _bollard(F, 30.2, bi0 - 0.55, zq + 0.02)
    head(bi0 - 0.8)
    # a bronze propeller waiting on its timbers
    pa, pb, pz = 19.0, 1.9, zq + 1.35
    bronze = mat("#b48a3c", rough=0.4, metal=0.5, tex="flat")
    for q in range(4):
        an = math.pi / 4 + q * math.pi / 2
        c, s = math.cos(an), math.sin(an)
        tip = 1.3
        F.mesh([(pa + c * 0.2, pb + 0.1, pz + s * 0.2), (pa + (c * 0.75 - s * 0.5) * tip, pb + 0.22, pz + (s * 0.75 + c * 0.5) * tip),
                (pa + c * tip, pb + 0.1, pz + s * tip), (pa + (c * 0.75 + s * 0.42) * tip, pb - 0.08, pz + (s * 0.75 - c * 0.42) * tip)],
               [(0, 3, 2, 1), (0, 1, 2, 3)], bronze, "blade")
    F.limb((pa, pb - 0.25, pz), (pa, pb + 0.4, pz), 0.34, 0.26, bronze, n=12)
    F.box(pa - 1.3, pb - 0.5, zq, pa + 1.3, pb + 0.3, zq + 0.22, timber)
    # hull plates and gas bottles
    for k in range(4):
        F.box(28.0, 0.8, zq + k * 0.14, 30.0 - 0.15 * k, 2.0, zq + 0.1 + k * 0.14, mat("#7a5444" if k % 2 else "#6c6c68", metal=0.3, tex="metal"))
    for k, c in enumerate(("#3c64a0", "#3c64a0", "#c8c4b8")):
        F.cyl(21.0 + k * 0.5, 0.9, zq, zq + 1.5, 0.2, mat(c, tex="flat"), n=8)
    _lamp(F, 31.0, 0.9, zq, h=7.6)

    # ---- the gantry crane: rear legs here, the front ones and the bridge with the front quay

    def legs(b):
        F.box(ca - 2.6, b - 0.35, zq + 0.12, ca + 2.6, b + 0.35, zq + 0.75, crane)
        for s in (-1, 1):
            F.box(ca + s * 2.0 - 0.55, b - 0.4, zq + 0.1, ca + s * 2.0 + 0.55, b + 0.4, zq + 0.5, dk)
            F.limb((ca + s * 2.1, b, zq + 0.7), (ca + s * 0.75, b, zb), 0.3, 0.26, crane, n=4)
        F.box(ca - 1.35, b - 0.14, 5.9, ca + 1.35, b + 0.14, 6.2, crane)
    legs(r0)
    take("rear", t)

    # ---- the front quay of the south tile
    t = set(bpy.data.objects)
    quay(16.0, a1, bi1, b1, "ab", foot)
    F.box(16.0, r1 - 0.06, zq, a1 - 0.6, r1 + 0.06, zq + 0.1, rail)
    for a in (17.6, 22.8, 28.0):
        _fender(F, a, b1 - 0.2, 0.5)
    ladder(24.4, b1, foot)
    for a in (18.0, 30.0):
        _bollard(F, a, bi1 + 0.6, zq + 0.02)
    head(bi1 + 0.9, foot)
    legs(r1)
    for s in (-1, 1):                                            # two girders with a trolley between them
        F.box(ca + s * 0.75 - 0.24, r0 - 0.6, zb, ca + s * 0.75 + 0.24, r1 + 0.6, zb + 0.95, crane)
    for b in (r0 - 0.6, r1 + 0.35):
        F.box(ca - 1.0, b, zb + 0.1, ca + 1.0, b + 0.25, zb + 0.85, crane)
    D.railing((ca + 0.98, r0 - 0.5), (ca + 0.98, r1 + 0.5), zb + 0.95, h=0.9, m=dk, posts=2.0)
    tb = 7.6
    F.box(ca - 0.95, tb - 0.9, zb + 0.95, ca + 0.95, tb + 0.9, zb + 1.2, dk)
    F.box(ca - 0.6, tb - 0.65, zb + 1.2, ca + 0.6, tb + 0.65, zb + 2.0, mat("#8a8c86", rough=0.6, metal=0.3, tex="metal"))
    for s in (-0.12, 0.12):
        F.rod((ca + s, tb, zb), (ca + s, tb, 8.9), 0.04, bk)
    F.box(ca - 0.3, tb - 0.25, 8.4, ca + 0.3, tb + 0.25, 8.95, yl)
    F.box(ca - 0.7, r0 + 0.8, zb - 2.0, ca + 0.7, r0 + 2.3, zb, mat("#d0ccc0", tex="panel"))             # driver's cab
    F.box(ca + 0.7, r0 + 0.9, zb - 1.3, ca + 0.73, r0 + 2.2, zb - 0.4, mat("#3c4c5c", rough=0.12, metal=0.35, tex="flat"))
    F.box(ca - 0.6, r0 + 2.3, zb - 1.3, ca + 0.6, r0 + 2.33, zb - 0.4, mat("#3c4c5c", rough=0.12, metal=0.35, tex="flat"))
    _crate(F, 19.6, 13.8, zq, w=1.3, d=0.9, h=0.8)
    F.cyl(30.0, 14.9, zq, zq + 0.35, 0.55, mat("#9a8a68", tex="flat"), n=14)                    # coiled hawser
    F.cyl(30.0, 14.9, zq + 0.35, zq + 0.36, 0.25, bk, n=10)
    take("front", t)

    if axis == "y":
        D.swap_xy(start)
    t = set(bpy.data.objects)
    if axis == "x":
        text("СУДОРЕМОНТ", hx + 0.12, 3.8, 8.2, 0.85, mat(WHITE, tex="flat"), face="x", depth=0.05, width=8.1)
    else:
        text("СУДОРЕМОНТ", 11.9, hx + 0.12, 8.2, 0.85, mat(WHITE, tex="flat"), face="y", depth=0.05, width=8.1)
    take("hall", t)
    own, cut = {"north": (("hall",), ("rear",)), "back": (("rear", "inside"), ("hall",)), "front": (("front",), ())}[piece]
    for name, objs in group.items():
        for o in objs:
            if name in cut:
                o.is_holdout = True                              # hides what is behind it and stays transparent
            elif name not in own:
                o.visible_camera = False                         # only its shadow


NOCLIP.add("ship_depot")
