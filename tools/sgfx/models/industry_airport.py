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
SLAB_J = "#74746d"
GRASS = "#1e560a"
AEROFLOT = "#2c4c8c"       # Aeroflot blue
YLW = "#c8a84c"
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


SLAB_TONES = ("#95958d", "#90908a", "#999991", "#8e8e87", "#97978f")       # each cast plate weathers a little differently
PLATE_TONES = ((0, 3, 2, 4, 1, 0, 2, 3), (2, 0, 1, 2, 0, 3, 4, 1), (4, 1, 0, 3, 4, 2, 0, 4))         # set by hand: no groups of dark plates, they turn into wallpaper
PLATE = 16.0 / 3                                                          # plates 2 x 5.33 m: whole plates on every tile


def _ragged(poly, seed, amp=0.35, step=0.7):
    """The polygon with its inner edges (not those on the tile's border) broken up: crumbled concrete, grass creeping in."""
    rnd, out = _rand(seed), []
    on = lambda p, q: any(abs(p[i] - v) < 1e-6 and abs(q[i] - v) < 1e-6 for i in (0, 1) for v in (A, B))
    for k in range(len(poly)):
        p, q = poly[k], poly[(k + 1) % len(poly)]
        out.append(p)
        if on(p, q):
            continue
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        nx, ny = -(q[1] - p[1]) / L, (q[0] - p[0]) / L
        n = max(2, int(L / step))
        for i in range(1, n):
            t = i / n
            d = (rnd() - 0.35) * amp                                      # n points inwards (CCW): mostly the plate has lost a corner
            out.append((p[0] + (q[0] - p[0]) * t + nx * d, p[1] + (q[1] - p[1]) * t + ny * d))
    return out


def slabs(region=None, seed=1, hps=None, tones=SLAB_TONES, joint=SLAB_J):
    """PAG airfield plates with tarred joints, every plate a shade of its own, faint oil drips; optionally only where
    region(x, y) is true: a polygon with crumbled edges when its half-planes hps are given, else 1 m cells."""
    if hps is not None:
        poly = _clip(hps)
        if len(poly) >= 3:
            _prism(_ragged(poly, seed), Z, mat(tones[0], tex="plaster"))
    elif region is None:
        box(A, A, 0, B, B, Z, mat(tones[0], tex="plaster"))
    else:
        cells = []
        for j in range(-1, 17):
            for i in range(-1, 17):
                if region(i + 0.5, j + 0.5):
                    cells.append((i, j))
        _cells(cells, mat(tones[0], tex="plaster"), Z)
    ok = lambda x, y: region is None or region(x, y)
    for i in range(-1, 9):                                                # the plates' own shades, the same pattern on every tile
        for j in range(-1, 4):
            c = tones[PLATE_TONES[j % 3][i % 8]]
            x0, x1, y0, y1 = max(A, i * 2.0), min(B, i * 2.0 + 2), max(A, j * PLATE), min(B, (j + 1) * PLATE)
            if c == tones[0] or x1 <= x0 or y1 <= y0:
                continue
            if all(ok(x, y) for x in (x0 - 0.4, x1 + 0.4) for y in (y0 - 0.4, y1 + 0.4)):
                box(x0, y0, 0, x1, y1, Z + 0.0003, mat(c, tex="plaster"))
    jm = mat(joint, tex="flat")
    inner = (lambda x, y: all(region(x + a, y + b) for a in (-0.4, 0.4) for b in (-0.4, 0.4))) if region else None
    for k in range(0, 9):
        c = k * 2.0
        _line(lambda t: (c, t), jm, inner, Z + 0.0008, w=0.07)
    for k in range(0, 4):
        c = k * PLATE
        _line(lambda t: (t, c), jm, inner, Z + 0.0008, w=0.07)
    if region is None:                               # a few drips and one tarred repair, faint: this tile repeats
        _speckle(1.0, 1.0, 15.0, 15.0, 3, ("#96968e", "#9a9a93"), seed, z=Z + 0.00106, s=(0.4, 0.9))
        wear()


def wear():
    """What years of frost and fuel do to the plates, spread evenly over the tile because it repeats: grey seams of dust and tar
    along the joints, crumbled corners, moss in some joints, two hairline cracks. Nothing here may catch the eye at 1x.
    Heights: 0.0001 m apart where things overlap, or decoplanar() lifts one over the joints; nothing overlaps on its own level."""
    rnd = _rand(77)
    dust, moss, crumb = mat("#8b8b84", tex="flat"), mat("#7b7e68", tex="flat"), mat("#a2a199", tex="flat")
    def blot(x, y, rx, ry, m, z):
        n = 9
        mesh([(min(B, max(A, x + rx * (0.65 + 0.5 * rnd()) * math.cos(2 * math.pi * i / n))),
               min(B, max(A, y + ry * (0.65 + 0.5 * rnd()) * math.sin(2 * math.pi * i / n))), z) for i in range(n)], [tuple(range(n))], m, "wear")
    for k in range(8):                                                      # along the long joints, then along the short ones
        for i in range(3):
            blot(k * 2.0, (i + 0.35 + 0.3 * rnd()) * PLATE, 0.16 + 0.1 * rnd(), 0.8 + 0.7 * rnd(), dust, Z + 0.00042)
    for k in range(3):
        for i in range(5):
            blot((i + 0.35 + 0.3 * rnd()) * 3.2, k * PLATE, 0.5 + 0.4 * rnd(), 0.17, dust, Z + 0.00054)
    for k in range(11):                                                     # moss
        if k % 3:
            blot(2.0 * ((k * 3) % 8), 1.0 + 1.35 * k + 0.6 * rnd(), 0.07, 0.35 + 0.3 * rnd(), moss, Z + 0.00092)
        else:
            blot(1.2 + 1.3 * k, PLATE * (1 + k % 2), 0.4, 0.07, moss, Z + 0.00092)
    for k in range(7):                                                      # broken corners, filled with lighter mortar
        blot(2.0 * ((k * 5) % 8) + 0.16, PLATE * (k % 3) + 0.2, 0.22, 0.26, crumb, Z + 0.00066)
    cm = mat("#7d7d76", tex="flat")
    for pts in (((4.1, 7.2), (4.7, 7.5), (5.1, 7.3), (5.9, 7.7)), ((12.1, 12.9), (12.6, 12.5), (13.3, 12.6), (13.9, 12.2))):
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            L = math.hypot(xb - xa, yb - ya)
            nx, ny = -(yb - ya) / L * 0.03, (xb - xa) / L * 0.03
            mesh([(xa - nx, ya - ny, Z + 0.00092), (xb - nx, yb - ny, Z + 0.00092), (xb + nx, yb + ny, Z + 0.00092), (xa + nx, ya + ny, Z + 0.00092)],
                 [(0, 1, 2, 3)], cm, "crack")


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
    """A painted taxi line, worn: every half metre another shade, here and there rubbed off."""
    paint = [mat(c, tex="flat") for c in (YLW, "#bda45a", "#b39d62", "#bfa355", "#aa9a6c")]
    n = 34
    pts = [f(-1.0 + 18.0 * k / n) for k in range(n + 1)]
    for k, ((x0, y0), (x1, y1)) in enumerate(zip(pts, pts[1:])):
        if dashed and k % 3 == 2:
            continue
        if region and not region((x0 + x1) / 2, (y0 + y1) / 2):
            continue
        rod(x0, y0, Z + 0.001, x1, y1, Z + 0.001, 0.11, paint[(k * 7 + k // 5) % 5])


TAXI_HP = {    # the same edges as half-planes a x + b y >= c. All pieces share two strips: 4 < x + y < 20 and |x - y| < 8.5
    "ns_west": ((1, -1, 7.5),), "ew_south": ((1, 1, 20),), "xing_south": ((1, -1, -8.5), (-1, 1, -8.5)),
    "xing_west": ((1, 1, 4), (-1, -1, -20)), "ns_ctr": ((1, -1, -8.5), (-1, 1, -8.5)),
    "xing_east": ((1, 1, 4), (-1, -1, -20)), "ns_east": ((-1, 1, 7.5),), "ew_north": ((-1, -1, -4),),
    "ew_ctr": ((1, 1, 4), (-1, -1, -20)),
}

TAXI_LAMPS = {   # blue taxiway lights on the lawn, a step off the concrete
    "ns_west": ((10.6, 4.0),), "ew_south": ((8.0, 10.6), (13.0, 5.6)), "xing_south": ((12.6, 2.6), (2.6, 12.6)),
    "xing_west": ((1.4, 1.4), (12.6, 9.0)), "ns_ctr": ((12.6, 2.6), (2.6, 12.6)), "xing_east": ((1.4, 1.4), (12.6, 9.0)),
    "ns_east": ((4.0, 10.6),), "ew_north": ((3.0, 2.6),), "ew_ctr": ((1.4, 1.4), (12.6, 9.0)),
}

TAXI = {      # sprite -> (tarmac region, centre lines)
    "apron": (None, ()),
    "ns_west": (lambda x, y: x - y > 7.5, ()),
    "ew_south": (lambda x, y: x + y > 20, ("ew2",)),         # ew2: the corner of the line that runs past below
    "xing_south": (lambda x, y: abs(x - y) < 8.5, ("ns", "ew2")),
    "xing_west": (lambda x, y: 4 < x + y < 20, ("ew",)),
    "ns_ctr": (lambda x, y: abs(x - y) < 8.5, ("ns",)),
    "xing_east": (lambda x, y: 4 < x + y < 20, ("ew",)),
    "ns_east": (lambda x, y: y - x > 7.5, ()),
    "ew_north": (lambda x, y: x + y < 4, ()),
    "ew_ctr": (lambda x, y: 4 < x + y < 20, ("ew",)),
}


def stain(x, y, rx, ry, seed, colour="#8f8f87"):
    """A faint oil or soot stain: three uneven ovals."""
    rnd = _rand(seed)
    for k, c in enumerate((colour, "#898982", "#83837c")):
        f = 1.0 - 0.3 * k
        n, pts = 18, []
        for i in range(n):
            a, r = 2 * math.pi * i / n, f * (0.8 + 0.35 * rnd())
            pts.append((x + rx * r * math.cos(a), y + ry * r * math.sin(a), Z + 0.00135 + k * 0.00012))
        mesh(pts, [tuple(range(n))], mat(c, tex="flat"), "stain")


LAMP = "#ffe9b0"


def edge_lamp(x, y, z=0.0, colour=LAMP, r=0.2):
    """A steady edge light: a warm glass on a low dark socket. It is always lit: the game's own running lights are pure
    black three quarters of the time, and a row of them looks like pepper on concrete (docs/guide/glow.md)."""
    cyl(x, y, z, z + 0.12, r * 1.7, mat("#4a4a46", tex="flat"), n=10)
    cyl(x, y, z + 0.12, z + 0.3, r * 0.8, mat("#5c5c58", tex="flat"), n=8)
    ball(x, y, z + 0.38, r, mat(colour, emit=1.1, tex="flat"), n=8)


RUNWAY = ("#74746f", "#71716c", "#777772", "#6f6f6a", "#757570")


def runway(end, seed):
    """Runway along x: a dark strip (y 3 .. 13) between shoulders of apron concrete, so it reads as a runway at 1x; white
    edge lines, rubber where the wheels run, steady edge lights. The end piece has the piano keys and red end lights, steady too: off, red_a and red_b are black."""
    slabs(seed=seed, tones=("#96968f", "#93938c", "#99988f", "#90908a", "#97978f"))                    # shoulders
    y0, y1 = 3.0, 13.0
    for k in range(5):                                                      # lanes of the strip, each its own shade
        box(A, y0 + k * 2.0, 0, B, y0 + 2.0 + k * 2.0, Z + 0.0016, mat(RUNWAY[k], tex="plaster"))
        if k:
            box(A, y0 + k * 2.0 - 0.03, 0, B, y0 + k * 2.0 + 0.03, Z + 0.0020, mat("#62625d", tex="flat"))
    for k in range(3):
        box(k * PLATE - 0.03, y0, 0, k * PLATE + 0.03, y1, Z + 0.0020, mat("#666661", tex="flat"))
    # rubber: streaks along the whole tile, so that they join on every piece
    for yy, w, c in ((6.0, 0.9, "#6a6a65"), (5.8, 0.3, "#60605b"), (6.7, 0.25, "#64645f"), (9.8, 0.9, "#6a6a65"), (10.0, 0.3, "#60605b"),
                     (9.3, 0.25, "#64645f"), (7.5, 0.35, "#696964")):
        box(A, yy - w / 2, 0, B, yy + w / 2, Z + 0.0022 + w * 1e-4, mat(c, tex="flat"))
    wm = mat("#d4d2c8", tex="flat")
    for yy in (y0 + 0.35, y1 - 0.35):
        box(A, yy - 0.14, 0, B, yy + 0.14, Z + 0.0030, wm)
    if not end:
        for k in range(2):                                                  # centre line
            box(1.0 + k * 8.0, 7.78, 0, 6.0 + k * 8.0, 8.22, Z + 0.0030, wm)
    else:
        for k in range(6):                                                  # threshold: piano keys, worn in the middle
            yy = 4.0 + k * 1.3 + (0.7 if k >= 3 else 0)
            box(2.5, yy, 0, 12.5, yy + 0.75, Z + 0.0030, wm)
            box(6.0 + (k % 3) * 0.6, yy, 0, 7.6 + (k % 2) * 1.2, yy + 0.75, Z + 0.0032, mat("#b4b2a9", tex="flat"))
    for yy in (2.7, 13.25):                                                 # the near row just clears the fence in front of it
        for k, xx in enumerate((4.0, 12.0)):
            if end:                                                         # red at the runway's ends
                edge_lamp(xx, yy, colour="#d8321e", r=0.24)
            else:
                edge_lamp(xx, yy)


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
            elif l == "ew2":
                yline(lambda t: (t, 27.5 - t), lambda x, y: x < 17 and y < 17)
            else:
                yline(lambda t: (t, 11.5 - t), reg)
        for (x, y) in TAXI_LAMPS.get(v, ()):
            edge_lamp(x, y, colour="#7fa4ff", r=0.17)
        return
    if v == "stand":
        slabs(seed=seed)
        z1 = Z + 0.0018
        m = mat("#c8a84c", tex="flat")
        tm = mat("#8e8e87", tex="flat")
        for y in (6.3, 9.1):                                                  # tyre tracks beside the line, right through
            box(A, y - 0.3, Z, B, y + 0.3, Z + 0.00122, tm)
        stain(8.6, 6.6, 2.4, 0.55, seed)                                      # under the engines
        stain(8.0, 9.2, 1.9, 0.5, seed + 1)
        stain(4.4, 7.8, 0.8, 0.45, seed + 2)
        box(12.4, 3.2, Z, 13.2, 4.0, z1, mat("#7a7b75", tex="flat"))             # the lid of the fuel hydrant
        box(12.5, 3.3, Z, 13.1, 3.9, z1 + 0.0003, mat("#8a8b84", tex="flat"))
        paint = [mat(c, tex="flat") for c in (YLW, "#bda45a", "#b39d62", "#bfa355", "#aa9a6c")]
        for k in range(18):                                                  # lead-in line: it goes on over the next stand or to the taxi lane
            box(k - 1.0, 7.59, Z, k + 0.0, 7.81, z1, paint[(k % 16 * 7) % 5])
        box(7.7, 6.2, Z, 7.98, 9.2, z1, m)                                    # stop bar
        for y in (0.45, 15.55):                                              # edge of the stand, dashed and faded
            for k in range(4):
                box(k * 4.0 + 0.8, y - 0.09, Z, k * 4.0 + 3.0, y + 0.09, z1, mat(("#b3b1a6", "#aba99f")[k % 2], tex="flat"))
        return
    if v in ("runway", "runway_end"):
        return runway(v == "runway_end", seed)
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
    if v in ("strip", "strip_end"):                 # the rolled earth strip itself is a trace (lots_spec.py): soft edges
        grass(seed=seed)
        if v == "strip_end":
            for yy in (3.0, 12.4):
                for k in range(4):
                    box(2.0 + k * 3.5, yy, Z, 3.0 + k * 3.5, yy + 0.5, Z + 0.1, mat("#d0cec4", tex="flat"))
        return
    raise ValueError(v)


# ---------------------------------------------------------------- buildings

def aeroflot_sign(x, y0, y1, z, h=1.6):
    """Big rooftop letters on a frame, facing +X."""
    from models.industry import roof_letters
    roof_letters("АЭРОФЛОТ", x, y0, y1, z, h=h, m=mat(AEROFLOT, emit=0.0, tex="flat"))


# ground equipment. It stands only on building tiles, on the strip in front of the wall: no aircraft taxies there
# (airport_movement.h), and it is lower than the wall behind it, so it never hides one.

def cart_train(x, y, n=3, tug=True):
    """A battery tug with n baggage carts along +y, the tug in front (at the larger y)."""
    dk = mat("#2a2a28", tex="flat")
    bags = ("#6c4c38", "#3c4c5c", "#8a7a5c", "#5c2c28", "#4a5a44")
    for k in range(n):
        y0 = y + k * 1.75
        box(x, y0, 0.35, x + 1.0, y0 + 1.4, 0.47, mat("#8a8a84", tex="metal"))
        for (a, b) in ((0.05, 0.1), (0.85, 0.1), (0.05, 1.1), (0.85, 1.1)):
            box(x + a, y0 + b, 0.0, x + a + 0.12, y0 + b + 0.3, 0.32, dk)
        box(x + 0.45, y0 + 1.4, 0.3, x + 0.55, y0 + 1.75, 0.38, dk)
        for (a, b, c, d, h, i) in ((0.08, 0.08, 0.5, 0.65, 0.5, 0), (0.55, 0.1, 0.92, 0.7, 0.36, 1), (0.1, 0.72, 0.6, 1.3, 0.34, 2),
                                   (0.62, 0.78, 0.92, 1.3, 0.55, 3)):
            if (i + k) % 5 != 4:
                box(x + a, y0 + b, 0.47, x + c, y0 + d, 0.47 + h, mat(bags[(i * 2 + k) % 5], tex="plaster"))
    if tug:
        y0, m = y + n * 1.75, mat("#c89a30", tex="metal")
        box(x + 0.05, y0, 0.25, x + 0.95, y0 + 1.7, 0.7, m)
        box(x + 0.05, y0 + 1.1, 0.7, x + 0.95, y0 + 1.7, 0.95, m)
        box(x + 0.2, y0 + 0.45, 0.7, x + 0.8, y0 + 0.75, 1.1, dk)
        for (a, b) in ((0.0, 0.1), (0.85, 0.1), (0.0, 1.2), (0.85, 1.2)):
            box(x + a, y0 + b, 0.0, x + a + 0.15, y0 + b + 0.4, 0.4, dk)


def air_stairs(x, y, colour="#d8d4c8"):
    """SPT-20 boarding stairs on a light lorry chassis, along y: the cab at small y, the flight rising to 3.2 m."""
    dk, wm = mat("#2a2a28", tex="flat"), mat(colour, tex="metal")
    box(x + 0.1, y + 0.1, 0.45, x + 1.8, y + 5.2, 0.75, mat("#4c4c48", tex="metal"))
    for yy in (y + 0.7, y + 4.0):
        for xx in (x + 0.05, x + 1.55):
            limb((xx, yy, 0.42), (xx + 0.3, yy, 0.42), 0.42, 0.42, dk, n=12, smooth=False)
    box(x + 0.15, y, 0.7, x + 1.75, y + 1.4, 1.9, mat("#3f6a94", tex="metal"))
    box(x + 1.75, y + 0.3, 1.25, x + 1.78, y + 1.2, 1.75, mat("#2c3844", tex="flat"))
    v = [(x + 0.3, y + 5.6, 0.5), (x + 1.6, y + 5.6, 0.5), (x + 1.6, y + 1.6, 2.9), (x + 0.3, y + 1.6, 2.9)]
    mesh(v + [(a, b, c + 0.25) for a, b, c in v], [(4, 5, 6, 7), (1, 2, 6, 5), (0, 1, 5, 4), (3, 0, 4, 7)], wm, "flight")
    for k in range(9):
        t = (k + 0.5) / 9
        box(x + 0.4, y + 5.6 - 4.0 * t - 0.08, 0.76 + 2.4 * t, x + 1.5, y + 5.6 - 4.0 * t + 0.08, 0.8 + 2.4 * t, mat("#5c5c58", tex="flat"))
    box(x + 0.3, y + 0.3, 2.95, x + 1.6, y + 1.7, 3.15, wm)
    for xx in (x + 0.33, x + 1.57):
        rod(xx, y + 5.6, 1.5, xx, y + 1.6, 3.95, 0.05, wm)
        rod(xx, y + 1.6, 3.95, xx, y + 0.3, 3.95, 0.05, wm)
        for t in (0.0, 0.33, 0.66, 1.0):
            rod(xx, y + 5.6 - 4.0 * t, 0.75 + 2.4 * t, xx, y + 5.6 - 4.0 * t, 1.5 + 2.45 * t, 0.04, wm)


def apron_lorry(x, y, heading=90, **kw):
    from models.industry_vehicles import lorry, put
    put(lorry, x, y, 0.0, heading, **kw)


def fascia(x0, y0, x1, y1, z0, z1, m=None):
    box(x0, y0, z0, x1, y1, z1, m or mat("#d6d2c6", tex="panel"))


def gravel_roof(x0, y0, x1, y1, z, c="#77766f", parapet=0.45):
    flat_roof(x0, y0, x1, y1, z, parapet=parapet, m_par=mat("#c2beb2", tex="panel"), roof=c)


@kind
def terminal_a():
    """The departure hall: four thin concrete barrel vaults (the roof of Kiev-Boryspil, 1965) over a tall glass front with
    white piers. The vaults run into the next tile, so two halls side by side (international airport) are one long hall;
    no name on it for the same reason. Baggage carts and boarding stairs on the airside. Origin at (2, 0)."""
    x0, xf, xe = 2.2, 11.4, 12.9                                       # back wall, glass front, edge of the vaults
    zs, rise = 7.0, 1.7                                                # springing line, height of a vault
    shell, pier = mat("#b4b2a8", tex="plaster"), mat("#d6d2c6", tex="panel")
    glass, bar = mat("#3a444e", rough=0.12, metal=0.3, tex="flat"), mat("#8f928e", tex="flat")
    box(x0, 0.0, 0, xf + 0.9, 16.0, 0.5, mat(CONC_D, tex="panel"))
    box(x0, 0.0, 0.5, xf, 16.0, zs, mat("#c8c4b8", tex="panel"))
    box(xf, 0.0, 0.7, xf + 0.05, 16.0, zs - 0.5, glass)
    for k in range(17):                                                # glazing bars
        box(xf + 0.05, k - 0.04, 0.7, xf + 0.1, k + 0.04, zs - 0.5, bar)
    for zz in (0.75, 3.1, 4.9):
        box(xf + 0.05, 0.0, zz - 0.05, xf + 0.12, 16.0, zz + 0.05, bar)
    n = 14
    arc = lambda c, t, r=1.0: (c - 2.0 * math.cos(math.pi * t), zs + rise * r * math.sin(math.pi * t))
    for k in range(4):
        c = 2.0 + 4.0 * k
        pts = [arc(c, i / n) for i in range(n + 1)]
        # the glazed lunette under the arch, with a fan of bars
        mesh([(xf, y, z) for y, z in pts], [tuple(range(n + 1))], glass, "lunette")
        for t in (0.25, 0.5, 0.75):
            y, z = arc(c, t)
            rod(xf + 0.06, c, zs, xf + 0.06, y, z, 0.07, bar)
        mesh([(x0, y, z) for y, z in pts], [tuple(range(n, -1, -1))], pier, "gable")
        for i in range(n):                                             # the shell: top, front rim
            (ya, za), (yb, zb) = pts[i], pts[i + 1]
            top = mesh([(x0 - 0.2, ya, za + 0.24), (xe, ya, za + 0.24), (xe, yb, zb + 0.24), (x0 - 0.2, yb, zb + 0.24)], [(0, 1, 2, 3)], shell, "shell")
            mesh([(xe, ya, za - 0.06), (xe, yb, zb - 0.06), (xe, yb, zb + 0.24), (xe, ya, za + 0.24)], [(0, 1, 2, 3)], mat("#e0dcd0", tex="flat"), "rim")
            mesh([(xf, ya, za - 0.06), (xe, ya, za - 0.06), (xe, yb, zb - 0.06), (xf, yb, zb - 0.06)], [(0, 3, 2, 1)], shell, "soffit")
        for xx in (5.0, 8.0, 11.0):                                    # stiffening ribs over the shell
            for i in range(n):
                (ya, za), (yb, zb) = pts[i], pts[i + 1]
                mesh([(xx, ya, za + 0.27), (xx + 0.25, ya, za + 0.27), (xx + 0.25, yb, zb + 0.27), (xx, yb, zb + 0.27)], [(0, 1, 2, 3)],
                     mat("#9a988e", tex="flat"), "rib")
        for yy in ((c - 2.0) if k else 0.0, ):
            box(x0, yy - 0.18 if k else 0.0, zs + 0.2, xe - 0.1, yy + 0.18, zs + 0.42, mat("#6a6962", tex="roof"))    # valley gutter
    box(x0, 15.82, zs + 0.2, xe - 0.1, 16.0, zs + 0.42, mat("#6a6962", tex="roof"))
    for k in range(5):                                                  # piers under the valleys, leaning out to the rim
        y = 4.0 * k
        a, b = max(0.0, y - 0.22), min(16.0, y + 0.22)
        v = [(xf, a, 0.5), (xf + 0.55, a, 0.5), (xe - 0.05, a, zs + 0.2), (xf, a, zs + 0.2)]
        mesh(v + [(p, b, q) for p, _, q in v], [(0, 1, 2, 3), (7, 6, 5, 4), (1, 5, 6, 2)], pier, "pier")
    box(xf + 0.12, 0.0, zs - 0.45, xf + 0.3, 16.0, zs - 0.2, mat(CC, tex="flat"))
    # gate canopy with doors, low enough to leave the glass visible
    box(xf, 0.0, 3.0, xe + 0.1, 16.0, 3.25, pier)
    for y in (3.0, 6.0, 10.0, 13.0):
        box(xf + 0.05, y - 0.8, 0.5, xf + 0.16, y + 0.8, 2.7, mat("#23282e", tex="flat"))
        box(xf + 0.16, y - 0.05, 0.5, xf + 0.2, y + 0.05, 2.7, bar)
    # the end wall: white panels with one tall window strip
    box(x0, 15.86, 0.5, xf, 15.95, zs, mat("#cbc7bb", tex="panel"))
    for xx in (4.0, 6.0, 8.0, 10.0):
        box(xx - 0.55, 15.95, 1.2, xx + 0.55, 15.99, zs - 0.7, glass)
    cyl(3.0, 8.0, zs + 0.3, zs + 2.9, 0.2, mat(STEEL_D, metal=0.4), n=8)          # obstruction light on a short mast
    kit.glow(ball(3.0, 8.0, zs + 3.0, 0.3, mat("#7a1a14", tex="flat"), n=8), "red_b")
    cart_train(13.9, 1.0, 3)
    air_stairs(13.5, 9.6)


def _octa(cx, cy, r0, z0, r1, z1, m, top=True):
    """An eight-sided frustum with flats facing +X, +Y and the camera; r = the corner radius."""
    P = lambda r, z: [(cx + r * math.cos(math.pi * (k + 0.5) / 4), cy + r * math.sin(math.pi * (k + 0.5) / 4), z) for k in range(8)]
    f = [tuple(range(7, -1, -1))] + [(k, (k + 1) % 8, 8 + (k + 1) % 8, 8 + k) for k in range(8)] + ([tuple(range(8, 16))] if top else [])
    return mesh(P(r0, z0) + P(r1, z1), f, m, "octa")


def _octa_rail(cx, cy, r, z, h, m):
    """The railing round an eight-sided gallery: two rails, posts at the corners and between them."""
    P = [(cx + r * math.cos(math.pi * (k + 0.5) / 4), cy + r * math.sin(math.pi * (k + 0.5) / 4)) for k in range(8)]
    for k in range(8):
        (xa, ya), (xb, yb) = P[k], P[(k + 1) % 8]
        for zz, t in ((z + h, 0.05), (z + h * 0.5, 0.03)):
            rod(xa, ya, zz, xb, yb, zz, t, m)
        for t in (0.0, 0.34, 0.67):
            x, y = xa + (xb - xa) * t, ya + (yb - ya) * t
            rod(x, y, z, x, y, z + h, 0.04, m)


def _cab(cx, cy, r0, z0, r1, z1, blinds=(), panes=2):
    """The controllers' cab: eight glass walls leaning outwards, white posts, some blinds let down against the sun.
    blinds: (wall 0..7, pane, how far down 0..1); wall 7 faces +X, 0 the camera's left half, 1 +Y (see _octa)."""
    post, bar = mat("#dedace", tex="flat"), mat("#a9aaa4", tex="flat")
    tones = ("#40545f", "#2d3b45", "#25313a", "#25313a", "#25313a", "#25313a", "#25313a", "#364853")       # the sky in the glass, wall by wall
    A = lambda r, z, k: (cx + r * math.cos(math.pi * (k + 0.5) / 4), cy + r * math.sin(math.pi * (k + 0.5) / 4), z)
    for k in range(8):
        a, b, c, d = A(r0, z0, k), A(r0, z0, k + 1), A(r1, z1, k + 1), A(r1, z1, k)
        def P(u, v, out=0.0):
            n = math.pi * (k + 1) / 4
            q = [(a[i] * (1 - u) + b[i] * u) * (1 - v) + (d[i] * (1 - u) + c[i] * u) * v for i in range(3)]
            return (q[0] + out * math.cos(n), q[1] + out * math.sin(n), q[2])
        mesh([P(0, 0), P(1, 0), P(1, 1), P(0, 1)], [(0, 1, 2, 3)], mat(tones[k], rough=0.15, metal=0.3, tex="flat"), "pane")
        for w, i, t in blinds:
            if w == k:
                u0, u1 = i / panes + 0.03, (i + 1) / panes - 0.03
                mesh([P(u0, 1 - t, 0.02), P(u1, 1 - t, 0.02), P(u1, 1, 0.02), P(u0, 1, 0.02)], [(0, 1, 2, 3)], mat("#b9b193", tex="flat"), "blind")
        for i in range(1, panes):
            rod(*P(i / panes, 0, 0.04), *P(i / panes, 1, 0.04), 0.05, bar)
        rod(*P(0, 0, 0.0), *P(0, 1, 0.0), 0.1, post)


def _whip(x, y, z, h, m=None):
    cyl(x, y, z, z + 0.35, 0.12, mat("#8a8a84", tex="flat"), n=8)
    cyl(x, y, z + 0.35, z + h, 0.05, m or mat("#d0ccc0", tex="flat"), n=6)


def raf(x, y, heading=90, col="#bd8c1e"):
    """The airfield's yellow RAF minibus with the board on its roof that leads aircraft to their stand."""
    import models.trucks as trucks
    from models.industry_vehicles import put

    def van():
        trucks.raf_van(armoured=False)
        box(-1.6, -0.62, 2.42, -1.45, 0.62, 2.5, mat("#4a4a46", tex="flat"))
        box(-1.75, -0.75, 2.5, -0.1, 0.75, 2.62, mat("#4a4a46", tex="flat"))
        box(-1.62, -0.8, 2.62, -1.5, 0.8, 3.2, mat("#26282a", tex="flat"))
        limb((-0.4, 0.0, 2.62), (-0.4, 0.0, 2.85), 0.16, 0.12, mat("#c86a1c", tex="flat"), n=10)
    old = trucks.m_cc
    trucks.m_cc = lambda: mat(col, 0.5, tex="flat")
    try:
        put(van, x, y, 0.0, heading)
    finally:
        trucks.m_cc = old


@kind
def control_tower():
    """KDP, the control tower: a panelled stair shaft with corner ribs and a glazed stair, an eight-sided flared head with the
    technical floor, a gallery with railing, the canted glass cab with blinds under a wide roof, aerials and the obstruction
    lamp; at its foot the two-storey technical block of white brick, the entrance, the yellow RAF. Origin at (3, 3)."""
    from models.industry_detail import door as sdoor, window_row, downpipe, louvre, vent_unit, mushroom_vent, railing, m_dark
    cx, cy, w = 6.6, 6.6, 2.15
    wall, rib = mat("#bfbbb0", tex="panel"), mat("#d6d2c6", tex="panel")
    glass, bar, dk = mat("#3a464f", rough=0.12, metal=0.3, tex="flat"), mat("#9c9d97", tex="flat"), m_dark()
    brick, joint = mat("#c6c0b0", tex="brick"), mat("#8f8c83", tex="flat")
    # the shaft
    x1, y1, zt = cx + w, cy + w, 16.4
    box(cx - w, cy - w, 0, x1, y1, zt, wall)
    for sx, sy in ((1, -1), (1, 1), (-1, 1)):                                # ribs at the corners
        x, y = cx + sx * w, cy + sy * w
        box(x - 0.34, y - 0.34, 0, x + 0.16, y + 0.16, zt, rib) if (sx, sy) == (1, 1) else \
            box(x - 0.34, y - 0.16, 0, x + 0.16, y + 0.34, zt, rib) if sx == 1 else box(x - 0.16, y - 0.34, 0, x + 0.34, y + 0.16, zt, rib)
    fh = 2.8
    for k in range(1, 6):                                                     # panel joints, storey by storey
        box(x1, cy - w + 0.34, k * fh - 0.03, x1 + 0.02, y1 - 0.34, k * fh + 0.03, joint)
        box(cx - w + 0.34, y1, k * fh - 0.03, x1 - 0.34, y1 + 0.02, k * fh + 0.03, joint)
    box(x1, cy - 0.85, 4.3, x1 + 0.05, cy + 0.85, 15.7, glass)                    # the stair behind glass, landings showing
    for y in (cy - 0.85, cy, cy + 0.85):
        box(x1 + 0.05, y - 0.06, 4.3, x1 + 0.12, y + 0.06, 15.7, bar)
    k = 4.3
    while k < 15.8:
        box(x1 + 0.05, cy - 0.85, k - 0.05, x1 + 0.12, cy + 0.85, k + 0.05, bar)
        k += 1.425
    for k in (2, 3, 4):
        box(x1 + 0.03, cy - 0.85, k * fh + 0.95, x1 + 0.08, cy + 0.85, k * fh + 1.3, mat("#a7a49a", tex="flat"))
    for k in range(2, 6):                                                     # duty rooms on the other side
        window_row("y", x1, y1, k * fh + 0.75, cx - 1.25, cx + 0.15, 1, w=1.0, h=1.25)
    box(cx + 0.85, y1, 6.6, cx + 1.25, y1 + 0.16, zt, dk)                         # cable riser
    # the head: flared underside, technical floor, gallery
    _octa(cx, cy, 2.9, 15.6, 4.15, 17.1, rib)
    _octa(cx, cy, 4.15, 17.1, 4.15, 19.5, mat("#cbc7bb", tex="panel"))
    ap = 4.15 * math.cos(math.pi / 8)
    for n in range(8):                                                       # a window or a louvre in each of its walls
        a = math.pi * n / 4
        ux, uy, vx, vy = math.cos(a), math.sin(a), -math.sin(a), math.cos(a)
        def quad(u0, u1, z0, z1, o, m):
            mesh([(cx + ux * (ap + o) + vx * u, cy + uy * (ap + o) + vy * u, z) for u, z in ((u0, z0), (u1, z0), (u1, z1), (u0, z1))],
                 [(0, 1, 2, 3)], m, "tech")
        if n % 2:
            quad(-1.05, 1.05, 17.7, 18.95, 0.03, mat("#33332f", tex="flat"))
            for j in range(5):
                quad(-1.05, 1.05, 17.78 + j * 0.25, 17.9 + j * 0.25, 0.07, mat("#8d8e88", tex="flat"))
        else:
            quad(-1.1, 1.1, 17.7, 18.95, 0.03, glass)
            for u in (-1.1, -0.36, 0.36, 1.1):
                quad(u - 0.05, u + 0.05, 17.7, 18.95, 0.06, bar)
    _octa(cx, cy, 4.95, 19.5, 4.95, 19.75, rib)
    _octa_rail(cx, cy, 4.85, 19.75, 1.05, mat("#c9c6bb", tex="flat"))
    # the cab
    _octa(cx, cy, 3.45, 19.75, 3.45, 20.55, mat("#d6d2c6", tex="panel"))
    _cab(cx, cy, 3.4, 20.55, 4.15, 23.3, panes=2, blinds=((0, 1, 0.42), (1, 0, 0.42), (7, 0, 0.3)))
    _octa(cx, cy, 4.15, 23.2, 4.85, 23.4, mat("#a8a59b", tex="flat"))
    _octa(cx, cy, 4.85, 23.4, 4.85, 23.95, mat("#dedacf", tex="panel"))
    _octa(cx, cy, 4.9, 23.42, 4.9, 23.86, mat(CC, tex="flat"), top=False)
    _octa(cx, cy, 4.6, 23.95, 1.5, 24.5, mat("#8e8d85", tex="roof"))
    # on the roof: the mast with its lamp, whips, the radio relay dish, a floodlight
    for k in range(5):
        cyl(cx, cy, 24.4 + k * 0.9, 25.3 + k * 0.9, 0.2, mat("#a8382e" if k % 2 == 0 else "#dcd8cc", tex="flat"), n=8)
    rod(cx, cy - 1.0, 27.4, cx, cy + 1.0, 27.4, 0.05, bar)
    for y in (cy - 1.0, cy - 0.5, cy + 0.5, cy + 1.0):
        rod(cx - 0.5, y, 27.4, cx + 0.5, y, 27.4, 0.035, bar)
    kit.glow(ball(cx, cy, 29.1, 0.32, mat("#7a1a14", tex="flat"), n=8), "red_b")
    for x, y, h in ((cx - 2.6, cy + 2.4, 3.6), (cx + 2.7, cy - 2.2, 3.0), (cx + 2.5, cy + 2.5, 2.4)):
        _whip(x, y, 24.05, h)
    cyl(cx + 0.6, cy - 2.4, 24.2, 25.1, 0.08, dk, n=6)
    limb((cx + 0.6, cy - 2.4, 25.1), (cx + 0.95, cy - 2.4, 25.15), 0.2, 0.6, mat("#d2cec2", tex="flat"), n=16)
    # technical block along the back and the right side
    bx0, by0, bx1, by1, bz = 2.4, y1 + 0.16, 12.6, 13.6, 6.2
    box(bx0 - 0.1, by0, 0, bx1 + 0.1, by1 + 0.1, 0.5, mat(CONC_D, tex="panel"))
    box(bx0, by0, 0.5, bx1, by1, bz, brick)
    box(bx0, by1, 3.15, bx1, by1 + 0.06, 3.4, rib)
    box(bx1, by0, 3.15, bx1 + 0.06, by1, 3.4, rib)
    window_row("y", bx1, by1, 1.2, bx0 + 0.4, bx1 - 2.6, 4, w=1.15, h=1.4)
    window_row("y", bx1, by1, 4.0, bx0 + 0.4, bx1 - 0.4, 5, w=1.15, h=1.4)
    window_row("x", bx1, by1, 4.0, by0 + 0.3, by1 - 0.3, 2, w=1.15, h=1.4)
    louvre("x", bx1, by0 + 0.6, by0 + 2.2, 1.0, 2.6)
    sdoor("y", by1, bx1 - 1.4, z=0.4, w=1.1, h=2.2, colour="#4c5c50")
    flat_roof(bx0, by0, bx1, by1, bz, parapet=0.4, m_par=rib, roof="#6f6e68")
    box(bx1 + 0.02, by0, bz - 0.35, bx1 + 0.06, by1, bz - 0.12, mat(CC, tex="flat"))
    vent_unit(9.4, by0 + 1.0, 11.6, by0 + 2.8, bz + 0.1, h=1.0)
    mushroom_vent(4.0, by0 + 3.2, bz + 0.1, r=0.35)
    mushroom_vent(7.0, by0 + 3.2, bz + 0.1, r=0.35)
    downpipe("y", by1, bx0 + 0.3, 0.4, bz)
    # entrance hall in front of the stair, KDP over the door
    ex, ey0 = 11.6, 4.6
    box(x1, ey0, 0, ex + 0.1, by0, 0.4, mat(CONC_D, tex="panel"))
    box(x1, ey0, 0.4, ex, by0, 3.5, wall)
    flat_roof(x1, ey0, ex, by0, 3.5, parapet=0.3, m_par=rib, roof="#6f6e68")
    box(ex, 6.2, 0.4, ex + 0.05, by0 - 0.25, 2.8, glass)
    for y in (6.2, 7.0, 7.8, by0 - 0.25):
        box(ex + 0.05, y - 0.05, 0.4, ex + 0.1, y + 0.05, 2.8, bar)
    box(ex + 0.05, 7.05, 0.4, ex + 0.12, 7.75, 2.5, mat("#6a4a30", tex="wood"))
    box(ex, 5.9, 2.85, ex + 1.2, by0, 3.05, rib)
    text("КДП", ex + 0.05, 4.9, 1.7, 0.7, mat("#2f5da8", tex="flat"), face="x", depth=0.05)
    box(ex, 2.6, 0, 15.0, by0 - 0.3, 0.05, mat("#8f8f88", tex="plaster"))          # hard standing: in some airports the tower is on grass
    raf(13.6, 5.7)


@kind
def concourse():
    """The satellite: the round "wine glass" of Sheremetyevo-1 (1964): a glazed drum, a flared concrete bowl and a glazed
    ring under a wide saucer roof. Jetways and the passenger tunnel dock under the bowl. Origin (0, 1)."""
    cx, cy, n = 7.1, 8.0, 48
    pier = mat("#d6d2c6", tex="panel")
    glass = mat("#3a444e", rough=0.12, metal=0.3, tex="flat")
    bar = mat("#9a9c98", tex="flat")
    smooth = lambda o: [setattr(q, "use_smooth", True) for q in o.data.polygons if len(q.vertices) == 4] and o
    cyl(cx, cy, 0, 0.35, 5.2, mat(CONC_D, tex="panel"), n=n)
    cyl(cx, cy, 0.35, 3.0, 4.2, glass, n=n)
    for k in range(24):
        a = 2 * math.pi * k / 24
        cyl(cx + 4.3 * math.cos(a), cy + 4.3 * math.sin(a), 0.35, 3.0, 0.16 if k % 2 else 0.08, pier if k % 2 else bar, n=6)
    smooth(cyl(cx, cy, 3.0, 5.4, 4.4, mat("#c2beb2", tex="panel"), n=n, r1=6.4))       # the bowl
    for k in range(24):                                                             # its ribs
        a = 2 * math.pi * (k + 0.5) / 24
        limb((cx + 4.4 * math.cos(a), cy + 4.4 * math.sin(a), 3.05), (cx + 6.4 * math.cos(a), cy + 6.4 * math.sin(a), 5.4), 0.12, 0.16,
             mat("#dedace", tex="flat"), n=4, smooth=False)
    cyl(cx, cy, 5.4, 5.9, 6.5, pier, n=n)
    cyl(cx, cy, 5.9, 8.1, 6.15, glass, n=n)
    for k in range(32):
        a = 2 * math.pi * k / 32
        cyl(cx + 6.18 * math.cos(a), cy + 6.18 * math.sin(a), 5.9, 8.1, 0.07, bar, n=5)
    cyl(cx, cy, 6.9, 6.98, 6.2, bar, n=n)
    cyl(cx, cy, 8.1, 8.9, 6.85, mat("#e0dcd0", tex="panel"), n=n)                         # saucer edge
    cyl(cx, cy, 8.32, 8.58, 6.88, mat(CC, tex="flat"), n=n)
    cyl(cx, cy, 8.9, 9.7, 6.6, mat("#8b8a82", tex="roof"), n=64, r1=2.3)                 # low cone, painted sheet (flat facets: smooth ones speckle)
    for k in range(16):
        a = 2 * math.pi * k / 16
        limb((cx + 6.55 * math.cos(a), cy + 6.55 * math.sin(a), 8.93), (cx + 2.3 * math.cos(a), cy + 2.3 * math.sin(a), 9.73), 0.07, 0.07,
             mat("#6c6b65", tex="flat"), n=4, smooth=False)
    cyl(cx, cy, 9.6, 10.6, 2.2, glass, n=24)                                           # lantern over the waiting hall
    for k in range(16):
        a = 2 * math.pi * k / 16
        cyl(cx + 2.22 * math.cos(a), cy + 2.22 * math.sin(a), 9.6, 10.6, 0.06, pier, n=5)
    cyl(cx, cy, 10.6, 10.85, 2.5, mat("#d6d2c6", tex="panel"), n=24)
    cyl(cx, cy, 10.85, 11.1, 1.0, mat("#8b8a82", tex="roof"), n=16)
    cyl(cx, cy, 11.1, 12.6, 0.18, mat(STEEL_D, metal=0.4), n=8)
    kit.glow(ball(cx, cy, 12.7, 0.3, mat("#7a1a14", tex="flat"), n=8), "red_a")
    cart_train(12.7, 12.0, 1)


def mosaic(x0, x1, y, z0, z1):
    """A smalt mosaic on a wall facing +Y: a white aircraft climbing over sun rays and a blue sky, in flat pieces."""
    w, h = x1 - x0, z1 - z0
    P = lambda u, v, d: (x1 - u * w, y + d, z0 + v * h)                          # u runs to the right on screen
    def poly(pts, c, d):
        mesh([P(u, v, d) for u, v in pts], [tuple(range(len(pts)))], mat(c, tex="flat"), "mosaic")
    box(x0 - 0.15, y, z0 - 0.15, x1 + 0.15, y + 0.06, z1 + 0.15, mat("#cfcabc", tex="flat"))
    poly([(0, 0), (1, 0), (1, 1), (0, 1)], "#35587c", 0.07)
    for k, (a, b, c) in enumerate(((0.0, 0.16, "#b98b3c"), (0.30, 0.46, "#a87a38"), (0.62, 0.8, "#4d7597"), (0.94, 1.12, "#4d7597"))):
        poly([(0.0, 0.0), (min(1.0, 1.15 - a * 0.4), min(1.0, a * 1.05)), (min(1.0, 1.15 - b * 0.4), min(1.0, b * 1.05))], c, 0.075 + k * 0.001)
    poly([(0, 0), (0.26, 0.0), (0.24, 0.16), (0.14, 0.27), (0, 0.32)], "#a63a2c", 0.085)
    f = "#e6e2d6"
    poly([(0.20, 0.30), (0.30, 0.27), (0.88, 0.72), (0.90, 0.80), (0.82, 0.80)], f, 0.09)       # fuselage
    poly([(0.50, 0.53), (0.62, 0.55), (0.66, 0.16), (0.58, 0.14)], f, 0.092)                     # near wing
    poly([(0.50, 0.55), (0.60, 0.63), (0.34, 0.86), (0.28, 0.82)], f, 0.093)                     # far wing
    poly([(0.22, 0.32), (0.32, 0.38), (0.17, 0.58), (0.12, 0.56)], f, 0.094)                     # fin


@kind
def terminal_b():
    """The airport's name building (one on every airport): a glazed ground floor set back under two concrete storeys with
    deep fins, AEROPORT in standing letters on the roof edge, a mosaic of a climbing aircraft on the side wall, a fuel
    bowser in front. Origin (3, 3)."""
    x0, y0, x1, y1 = 3.2, 3.2, 12.4, 13.8
    wall, fin = mat("#c6c2b6", tex="panel"), mat("#d8d4c8", tex="panel")
    glass = mat("#3a444e", rough=0.12, metal=0.3, tex="flat")
    box(x0, y0, 0, x1 + 0.2, y1, 0.35, mat(CONC_D, tex="panel"))
    box(x0, y0, 0.35, x1 - 0.8, y1 - 0.8, 3.4, glass)
    for k in range(6):                                                      # columns of the arcade
        y = y0 + 0.4 + k * (y1 - y0 - 0.8) / 5
        box(x1 - 0.45, y - 0.2, 0.35, x1 - 0.05, y + 0.2, 3.4, fin)
    for k in range(5):
        x = x0 + 0.4 + k * (x1 - x0 - 1.2) / 4
        box(x - 0.2, y1 - 0.45, 0.35, x + 0.2, y1 - 0.05, 3.4, fin)
    for y in (5.4, 8.5, 11.4):
        box(x1 - 0.8, y - 0.7, 0.35, x1 - 0.72, y + 0.7, 2.6, mat("#8c5a34", tex="wood"))                # wooden doors
        box(x1 - 0.72, y - 0.04, 0.35, x1 - 0.7, y + 0.04, 2.6, mat("#3c2c20", tex="flat"))
    box(x0, y0, 3.4, x1, y1, 10.0, wall)
    for z in (4.2, 7.1):                                                      # two rows of windows between deep fins
        box(x1, y0 + 0.5, z, x1 + 0.05, y1 - 0.5, z + 2.0, glass)
    box(x1, y0, 6.4, x1 + 0.3, y1, 6.9, fin)
    k = y0 + 0.5
    while k < y1 - 0.3:
        box(x1, k - 0.12, 3.9, x1 + 0.55, k + 0.12, 9.4, fin)
        k += (y1 - y0 - 1.0) / 8
    fascia(x0 - 0.15, y0 - 0.15, x1 + 0.65, y1 + 0.15, 9.4, 10.3)
    box(x1 + 0.65, y0, 9.5, x1 + 0.7, y1, 9.75, mat(CC, tex="flat"))
    mosaic(x0 + 2.0, x1 - 0.7, y1, 4.0, 9.0)
    box(x0 + 0.5, y1, 4.0, x0 + 1.4, y1 + 0.06, 9.0, glass)                       # stair window beside it
    for z in (5.0, 6.0, 7.0, 8.0):
        box(x0 + 0.5, y1 + 0.06, z - 0.05, x0 + 1.4, y1 + 0.1, z + 0.05, fin)
    gravel_roof(x0, y0, x1 + 0.5, y1, 10.3)
    from models.industry import roof_letters
    from models.industry_detail import lift_room, vent_unit, mushroom_vent
    roof_letters("АЭРОПОРТ", x1 + 0.2, y0 + 0.3, y1 - 0.3, 10.6, h=2.3, m=mat("#2f5da8", tex="flat"))
    lift_room(4.0, 4.0, 6.6, 7.0, 10.42, h=2.1)
    vent_unit(4.4, 9.4, 7.0, 11.6, 10.42, h=1.0)
    mushroom_vent(9.4, 12.2, 10.42, r=0.35)
    apron_lorry(14.45, 8.6, cab="zil130", body="tank", col="#c8c6bc")


@kind
def terminal_c():
    """The long office and transit block beside the hall: white ribs over three storeys, a set-back glazed restaurant on the
    roof terrace, AEROFLOT in standing letters along the front, an entrance porch. Origin (0, 3)."""
    x0, y0, x1, y1 = 0.4, 3.4, 13.4, 13.4
    wall, rib = mat("#bab6aa", tex="panel"), mat("#d8d4c8", tex="panel")
    glass = mat("#3a444e", rough=0.12, metal=0.3, tex="flat")
    span = mat("#5d7484", tex="flat")                                          # faded blue spandrel glass
    box(x0, y0, 0, x1, y1, 0.6, mat(CONC_D, tex="panel"))
    box(x0, y0, 0.6, x1, y1, 9.6, wall)
    for z in (0.9, 3.9, 6.9):
        box(x1, y0 + 0.4, z, x1 + 0.05, y1 - 0.4, z + 1.9, glass)
        box(x0 + 0.4, y1, z, x1 - 0.4, y1 + 0.05, z + 1.9, glass)
        if z > 1:
            box(x1, y0 + 0.4, z - 0.9, x1 + 0.04, y1 - 0.4, z, span)
            box(x0 + 0.4, y1, z - 0.9, x1 - 0.4, y1 + 0.04, z, span)
    for k in range(9):
        y = y0 + 0.4 + k * (y1 - y0 - 0.8) / 8
        box(x1, y - 0.11, 0.6, x1 + 0.4, y + 0.11, 9.6, rib)
    for k in range(11):
        x = x0 + 0.4 + k * (x1 - x0 - 0.8) / 10
        box(x - 0.11, y1, 0.6, x + 0.11, y1 + 0.35, 9.6, rib)
    fascia(x0, y0, x1 + 0.5, y1 + 0.45, 9.3, 10.0)
    box(x0, y1 + 0.45, 9.45, x1 + 0.5, y1 + 0.5, 9.7, mat(CC, tex="flat"))
    gravel_roof(x0, y0, x1 + 0.45, y1 + 0.4, 10.0, c="#6f6e68", parapet=0.3)
    from models.industry_detail import railing, vent_unit, mushroom_vent, door as sdoor
    rx0, ry0, rx1, ry1 = 1.6, 4.4, 9.6, 10.0                                      # restaurant pavilion
    box(rx0, ry0, 10.1, rx1, ry1, 12.6, glass)
    for k in range(6):
        y = ry0 + k * (ry1 - ry0) / 5
        box(rx1, y - 0.06, 10.1, rx1 + 0.08, y + 0.06, 12.6, rib)
    for k in range(8):
        x = rx0 + k * (rx1 - rx0) / 7
        box(x - 0.06, ry1, 10.1, x + 0.06, ry1 + 0.08, 12.6, rib)
    fascia(rx0 - 0.4, ry0 - 0.3, rx1 + 0.7, ry1 + 0.7, 12.6, 13.0)
    box(rx0 - 0.2, ry0 - 0.1, 13.0, rx1 + 0.5, ry1 + 0.5, 13.08, mat("#84837b", tex="roof"))
    vent_unit(2.4, 5.0, 4.8, 7.0, 13.08, h=0.9)
    mushroom_vent(7.4, 7.4, 13.08, r=0.35)
    text("АЭРОФЛОТ", x1 - 0.2, y1 + 0.05, 10.55, 2.1, mat("#2f5da8", tex="flat"), face="y", depth=0.14, width=12.0)
    fr = mat(STEEL_D, tex="flat")
    for k in range(7):
        x = x0 + 0.8 + k * 2.0
        rod(x, y1 - 0.05, 10.1, x, y1 - 0.05, 12.2, 0.05, fr)
    # porch
    box(x1, 5.4, 0, x1 + 2.2, 11.4, 0.3, mat(CONC, tex="panel"))
    box(x1, 5.2, 3.0, x1 + 2.2, 11.6, 3.35, rib)
    for y in (5.6, 8.4, 11.2):
        box(x1 + 1.75, y - 0.1, 0.3, x1 + 1.95, y + 0.1, 3.0, rib)
    box(x1 + 0.05, 7.4, 0.6, x1 + 0.45, 9.4, 2.8, mat("#23282e", tex="flat"))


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
        edge_lamp(8.0 + 6.2 * math.cos(a), 8.0 + 6.2 * math.sin(a), 16.6, r=0.17)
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


def workshop(x0, x1, y0, y1):
    """The hangar's lean-to along x: white brick, a row of windows, a door, a sloping felt roof, a stove pipe, and what
    mechanics leave outside: oxygen bottles, oil drums, an engine cowl on a stand."""
    from models.industry_detail import door as sdoor, window_row
    ym = y1 - 0.75                                                         # the drums stand on the last 0.75 m
    box(x0, y0, 0, x1, ym, 0.3, mat(CONC_D, tex="panel"))
    box(x0, y0, 0.3, x1, ym, 3.1, mat("#beb8a8", tex="brick"))
    v = [(x0 - 0.1, y0, 4.3), (x1 + 0.1, y0, 4.3), (x1 + 0.1, ym + 0.25, 3.1), (x0 - 0.1, ym + 0.25, 3.1)]
    mesh(v + [(a, b, c - 0.18) for a, b, c in v], [(0, 1, 2, 3), (2, 1, 5, 6), (3, 2, 6, 7)], mat("#5f5f5a", tex="roof"), "leanto")
    mesh([(x1, y0, 3.0), (x1, ym, 3.0), (x1, ym, 3.1), (x1, y0, 4.2)], [(0, 1, 2, 3)], mat("#beb8a8", tex="brick"), "cheek")
    window_row("y", x1, ym, 1.2, x0 + 0.8, x0 + 8.6, 4, w=1.3, h=1.3)
    sdoor("y", ym, x0 + 10.0, z=0.3, w=1.0, h=2.1, colour="#4c5c50")
    window_row("x", x1, ym, 1.3, y0 + 0.5, ym - 0.2, 1, w=0.9, h=1.1)
    cyl(x0 + 3.0, y0 + 0.9, 3.6, 5.6, 0.16, mat("#4a4a46", metal=0.4), n=8)
    for k, c in enumerate(("#4a5a48", "#6a4a34", "#4a5a48")):
        cyl(x0 + 11.6 + k * 0.68, ym + 0.42, 0, 0.88, 0.29, mat(c, tex="metal"), n=12)
    for k in range(4):
        cyl(x0 + 7.0 + k * 0.32, ym + 0.25, 0, 1.45, 0.13, mat("#4f7ba0", tex="metal"), n=8, r1=0.11)


@kind
def hangar(small=False, door="x"):
    """A steel arch hangar: corrugated walls on a concrete plinth, arched roof ribs with patched sheets and
    skylight strips, a brick lean-to workshop with windows along one side (not the small one), a gutter with downpipes.
    door: "x" = big sliding doors open on the +X end (the plane can go in), "y" = the same facing +Y,
    "back_x" / "back_y" = the doors face away (-X / -Y): the visible end is the closed rear gable with a
    personnel door, windows and a ventilation louvre. Origin at the front bounding box (14, 0)."""
    import bpy
    from models.industry_detail import (door as sdoor, downpipe, louvre, window_row, m_dark, swap_xy, glazing)
    before = set(bpy.data.objects)
    x0, y0, x1, y1 = 0.5, 0.8, 15.6, 15.2
    if not small:
        y1 = 12.6                                                       # the door is then where the aircraft come out (4 to 8 m)
    h = 6.0 if small else 7.6
    wc = "#9c9c94" if not small else "#7c8470"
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
    if not small:
        workshop(x0 + 0.4, x1 - 0.3, y1, 15.5)
    if door in ("y", "back_y"):
        swap_xy(before)
    if open_front:                                                      # what stood over every Soviet hangar door
        w, u, zt = (5.4, 2.7, h + 0.75) if not small else (6.4, 3.2, h - 1.05)
        if door == "x":
            text("НЕ КУРИТЬ", x1 + 0.05, cy - u, zt, 0.95, mat("#a8302a", tex="flat"), face="x", depth=0.05, width=w)
        else:
            text("НЕ КУРИТЬ", cy + u, x1 + 0.05, zt, 0.95, mat("#a8302a", tex="flat"), face="y", depth=0.05, width=w)


@kind
def helipad(cx=8.0, cy=8.0, d=12.4, z=0.0):
    """A helicopter pad decal over the apron: a round pad of darker sealed concrete with expansion
    joints, the white touchdown ring and H, a dashed outer edge line, steady edge lights, tie-down rings, and a weight/size marking. Centred on (cx, cy), diameter d, at height z."""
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
    for k in range(8):                                                  # edge lights, steady, on the dark rim
        a = 2 * math.pi * (k + 0.5) / 8
        edge_lamp(cx + (r - 0.3) * math.cos(a), cy + (r - 0.3) * math.sin(a), z, r=0.17)
    for a in (0.785, 2.356, 3.927, 5.498):                              # tie-down rings
        px, py = cx + rt * 0.75 * math.cos(a), cy + rt * 0.75 * math.sin(a)
        cyl(px, py, z0, z0 + 0.01, 0.16, mat("#2c2c2a", tex="flat"), n=10)


@kind
def radar(frame=0):
    """The surveillance radar: a red brick equipment house with a railed roof, on it the turntable with a truncated parabolic
    reflector of slats on a red steel truss, the feed horn on its boom and the counterweight. frame 0..11, 30 degrees each,
    about the axis (8, 8): everything that turns is built once, straight, and turned as one piece."""
    from models.industry_detail import door as sdoor, window_row, louvre, railing, m_dark
    import bpy
    from mathutils import Matrix, Vector
    cx, cy, a, h = 8.0, 8.0, 2.75, 3.1
    conc, dk = mat("#c6c2b6", tex="panel"), m_dark()
    box(cx - a - 0.12, cy - a - 0.12, 0, cx + a + 0.12, cy + a + 0.12, 0.35, mat(CONC_D, tex="panel"))
    box(cx - a, cy - a, 0.35, cx + a, cy + a, h, mat("#8e5a46", tex="brick"))
    box(cx - a - 0.25, cy - a - 0.25, h, cx + a + 0.25, cy + a + 0.25, h + 0.3, conc)
    box(cx - a - 0.1, cy - a - 0.1, h + 0.3, cx + a + 0.1, cy + a + 0.1, h + 0.34, mat("#6f6e68", tex="roof"))
    sdoor("x", cx + a, cy + 1.4, z=0.35, w=1.1, h=2.1, colour="#55655a", canopy=False)
    louvre("x", cx + a, cy - 2.0, cy - 0.4, 1.2, 2.4)
    window_row("y", cx + a, cy + a, 1.2, cx - 2.3, cx + 0.3, 1, w=1.4, h=1.2)
    box(cx + 0.9, cy + a, 0.4, cx + 2.0, cy + a + 0.45, 2.0, mat("#7c8478", tex="metal"))                      # switch cabinet, cable
    box(cx + 0.95, cy + a + 0.45, 0.5, cx + 1.43, cy + a + 0.49, 1.9, mat("#6c7468", tex="metal"))
    box(cx + 1.47, cy + a + 0.45, 0.5, cx + 1.95, cy + a + 0.49, 1.9, mat("#6c7468", tex="metal"))
    rod(cx + 1.4, cy + a + 0.1, 2.0, cx + 1.4, cy + a + 0.1, h, 0.08, dk)
    z = h + 0.34
    rl = mat("#c9c6bb", tex="flat")
    e = a + 0.1
    for p, q in (((cx - e, cy - e), (cx + e, cy - e)), ((cx - e, cy - e), (cx - e, cy + e)), ((cx + e, cy - e), (cx + e, cy + e)), ((cx - e, cy + e), (cx + e, cy + e))):
        railing(p, q, z, h=0.9, m=rl)
    # the pedestal
    cyl(cx, cy, z, z + 0.25, 1.15, mat("#8a8a84", tex="metal"), n=20)
    cyl(cx, cy, z + 0.25, z + 1.5, 0.75, mat("#a3a49e", tex="metal"), n=20, r1=0.55)
    before = set(bpy.data.objects)
    # the part that turns, looking along +x from the axis at the origin; its heights are absolute
    red, pale, z0 = mat("#a04a34", tex="flat"), mat("#d9d5c8", tex="flat"), z + 1.5
    zc, W, H = z0 + 1.75, 3.35, 1.45
    cyl(0, 0, z0, z0 + 0.3, 0.8, mat("#6e706c", tex="metal"), n=20)
    box(-0.75, -0.6, z0 + 0.3, 0.45, 0.6, z0 + 0.95, mat("#8f948c", tex="metal"))                          # drive
    dep = lambda t, v: -0.55 + 1.05 * (t / W) ** 2 + 0.35 * (v / H) ** 2                                # the reflector's bowl
    lim = lambda t: H * (1.0 - 0.38 * abs(t / W) ** 3)
    n, rows = 14, 11
    vs, fs = [], []
    for r in range(rows):                                                                            # slats, light between them
        for i in range(n):
            ta, tb = -W + 2 * W * i / n, -W + 2 * W * (i + 1) / n
            v = lambda t, d: (-1 + 2 * (r + 0.5) / rows + d / rows) * lim(t)
            b = len(vs)
            vs += [(dep(ta, v(ta, -0.62)), ta, zc + v(ta, -0.62)), (dep(tb, v(tb, -0.62)), tb, zc + v(tb, -0.62)),
                   (dep(tb, v(tb, 0.62)), tb, zc + v(tb, 0.62)), (dep(ta, v(ta, 0.62)), ta, zc + v(ta, 0.62))]
            fs.append((b, b + 1, b + 2, b + 3))
    mesh(vs, fs, pale, "slats")
    P = lambda t, u, back=0.0: (dep(t, u * lim(t)) - back, t, zc + u * lim(t))
    for u in (-1.0, 1.0):                                                                            # rim
        for i in range(n):
            ta, tb = -W + 2 * W * i / n, -W + 2 * W * (i + 1) / n
            rod(*P(ta, u), *P(tb, u), 0.08, pale)
    for t in (-W, W):
        rod(*P(t, -1), *P(t, 1), 0.08, pale)
    ts = [-W * 0.96, -W * 0.64, -W * 0.32, 0.0, W * 0.32, W * 0.64, W * 0.96]
    for t in ts:                                                                                     # ribs behind the slats
        for j in range(4):
            rod(*P(t, -1 + j * 0.5, 0.08), *P(t, -0.5 + j * 0.5, 0.08), 0.06, red)
    B = lambda t, v: (-1.15 + 0.7 * abs(t / W), t, zc + v)                                              # back truss
    for v in (-0.62, 0.62):
        for ta, tb in zip(ts, ts[1:]):
            rod(*B(ta, v), *B(tb, v), 0.075, red)
        for t in ts:
            rod(*B(t, v), *P(t, v * 0.9 / H, 0.05), 0.06, red)
    for k, (ta, tb) in enumerate(zip(ts, ts[1:])):
        s_ = 0.62 if k % 2 else -0.62
        rod(*B(ta, s_), *B(tb, -s_), 0.055, red)
    for y in (-0.5, 0.5):                                                                            # arms to the drive
        rod(-0.5, y, z0 + 0.9, -1.0, y, zc - 0.55, 0.11, red)
        rod(-0.5, y, z0 + 0.9, -1.0, y, zc + 0.55, 0.08, red)
    box(-2.0, -0.7, zc - 0.55, -1.45, 0.7, zc + 0.05, mat("#5e625c", tex="metal"))                         # counterweight
    for y in (-0.55, 0.55):
        rod(-1.1, y, zc - 0.3, -1.6, y, zc - 0.3, 0.07, red)
    rod(0.4, 0.0, z0 + 0.6, 2.5, 0.0, zc - 0.55, 0.1, red)                                              # boom and feed horn
    rod(-0.2, 0.0, zc - 1.35, 2.4, 0.0, zc - 0.55, 0.05, red)
    box(2.3, -0.32, zc - 0.62, 2.75, 0.32, zc - 0.1, pale)
    M = Matrix.Translation((cx, cy, 0)) @ Matrix.Rotation(2 * math.pi * frame / 12, 4, "Z")
    for o in bpy.data.objects:
        if o not in before and o.type == "MESH":
            o.data.transform(M @ o.matrix_world)
            o.matrix_world = Matrix.Identity(4)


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
    """The airfield fence along y (x = 0..0.3) or x: PO-2 concrete panels with their pillow relief, 1.7 m high (a higher
    one hides the runway lights behind it), on footings, with a trodden drain gutter. Its ends are cut at the tile's edge
    (palettize.py trim_tile)."""
    F = _AB("y" if along == "y" else "x")
    m, d = mat("#a3a198", tex="panel"), mat("#8b8980", tex="panel")
    F.box(0.0, 0.08, 0.0, 16.6, 0.24, 1.6, m)
    F.box(0.0, 0.04, 1.6, 16.6, 0.28, 1.7, mat("#b4b2a8", tex="panel"))                  # coping
    for k in range(4):
        for i in range(4):                                                   # pillows: a raised diamond in each field
            a, b = k * 4.0 + 0.72 + i * 0.86, 0.24
            F.mesh([(a - 0.36, b, 0.85), (a, b, 0.3), (a + 0.36, b, 0.85), (a, b, 1.4), (a, b + 0.1, 0.85)],
                   [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)] if along == "y" else [(1, 0, 4), (2, 1, 4), (3, 2, 4), (0, 3, 4)], m, "pillow")
    for k in range(5):                                                       # posts between the panels
        F.box(max(0.0, k * 4.0 - 0.15), 0.0, 0.0, min(16.0, k * 4.0 + 0.15), 0.34, 1.78, d)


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
        slabs(lambda x, y: x > 12.5, seed=4, hps=((1, 0, 12.5),))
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
        slabs(lambda x, y: x > 13.5, seed=5, hps=((1, 0, 13.5),))
    else:
        slabs(lambda x, y: x > 2.0, seed=6, hps=((1, 0, 2.0),))


@kind
def small_tower():
    """SKP, the small airfield's tower: a silicate brick house of one and two storeys, on it the eight-sided cab on a chequered
    parapet, an outside stair to the roof terrace, a lattice aerial mast, the fire board and a bench by the door."""
    from models.industry_detail import door as sdoor, window_row, downpipe, mushroom_vent, railing, m_dark
    brick, trim = mat("#c6c0b0", tex="brick"), mat("#d6d2c6", tex="panel")
    red, dk, rl = mat("#93503e", tex="brick"), m_dark(), mat("#c9c6bb", tex="flat")
    base = mat(CONC_D, tex="panel")
    # ground floor with the radio room, terrace on top
    x0, y0, x1, y1, h = 2.4, 2.4, 12.2, 12.2, 3.5
    box(x0 - 0.1, y0 - 0.1, 0, x1 + 0.1, y1 + 0.1, 0.45, base)
    box(x0, y0, 0.45, x1, y1, h, brick)
    for z in (0.95, 2.85):                                                   # courses of red brick under and over the windows
        box(x1, y0, z, x1 + 0.03, y1, z + 0.18, red)
        box(x0, y1, z, x1, y1 + 0.03, z + 0.18, red)
    flat_roof(x0, y0, x1, y1, h, parapet=0.3, m_par=trim, roof="#6f6e68")
    window_row("y", x1, y1, 1.2, x0 + 0.5, x1 - 0.6, 4, w=1.2, h=1.5)
    window_row("x", x1, y1, 1.2, 7.6, y1 - 0.4, 2, w=1.2, h=1.5)
    sdoor("x", x1, 6.4, z=0.4, w=1.1, h=2.2, colour="#4f6f8c")
    box(x1, 5.5, 0, x1 + 1.1, 7.3, 0.35, mat(CONC, tex="panel"))
    text("СКП", x1 + 0.04, 7.7, 3.05, 0.6, mat("#2f5da8", tex="flat"), face="x", depth=0.05)
    box(x1 + 0.03, 3.1, 0.9, x1 + 0.1, 4.7, 2.2, mat("#a8382e", tex="flat"))                 # fire board: hook, bucket, axe
    for y, z in ((3.45, 1.15), (3.9, 1.05), (4.3, 1.3)):
        box(x1 + 0.1, y - 0.06, z, x1 + 0.16, y + 0.06, 2.05, mat("#d8d4c8", tex="flat"))
    # first floor of the tower, set back
    tx0, ty0, tx1, ty1, t = 2.9, 2.9, 8.9, 8.9, 6.6
    box(tx0, ty0, h, tx1, ty1, t, brick)
    for z in (h + 0.75, h + 2.5):
        box(tx1, ty0, z, tx1 + 0.03, ty1, z + 0.18, red)
        box(tx0, ty1, z, tx1, ty1 + 0.03, z + 0.18, red)
    window_row("x", tx1, ty1, h + 1.0, ty0 + 0.4, ty1 - 0.3, 2, w=1.2, h=1.35)
    window_row("y", tx1, ty1, h + 1.0, tx0 + 0.3, tx1 - 2.0, 2, w=1.2, h=1.35)
    sdoor("y", ty1, tx1 - 1.0, z=h + 0.1, w=0.95, h=2.0, colour="#4f6f8c", canopy=False, lamp=False)
    e = 0.45
    box(tx0 - e, ty0 - e, t, tx1 + e, ty1 + e, t + 0.25, trim)
    # chequered parapet of the gallery
    for k in range(8):
        for r in range(2):
            m = mat("#a8483c" if (k + r) % 2 else "#dad6ca", tex="flat")
            d = (tx1 - tx0 + 2 * e) / 8
            box(tx1 + e - 0.1, ty0 - e + k * d, t + 0.25 + r * 0.45, tx1 + e, ty0 - e + (k + 1) * d, t + 0.7 + r * 0.45, m)
            box(tx0 - e + k * d, ty1 + e - 0.1, t + 0.25 + r * 0.45, tx0 - e + (k + 1) * d, ty1 + e, t + 0.7 + r * 0.45,
                mat("#a8483c" if (k + r + 1) % 2 else "#dad6ca", tex="flat"))
    railing((tx0 - e, ty0 - e), (tx1 + e, ty0 - e), t + 0.25, h=0.95, m=rl)
    railing((tx0 - e, ty0 - e), (tx0 - e, ty1 + e), t + 0.25, h=0.95, m=rl)
    # the cab
    cx, cy = (tx0 + tx1) / 2, (ty0 + ty1) / 2
    _octa(cx, cy, 2.65, t + 0.25, 2.65, t + 1.35, trim)
    _cab(cx, cy, 2.6, t + 1.35, 3.1, t + 3.35, panes=2, blinds=((0, 0, 0.4), (7, 1, 0.4)))
    _octa(cx, cy, 3.1, t + 3.3, 3.65, t + 3.45, mat("#a8a59b", tex="flat"))
    _octa(cx, cy, 3.65, t + 3.45, 3.65, t + 3.85, mat("#dedacf", tex="panel"))
    _octa(cx, cy, 3.7, t + 3.42, 3.7, t + 3.82, mat(CC, tex="flat"), top=False)
    _octa(cx, cy, 3.4, t + 3.85, 0.7, t + 4.5, mat("#5f6f62", tex="roof"))
    _whip(cx - 1.6, cy + 1.6, t + 4.0, 2.6)
    _whip(cx + 1.7, cy - 1.5, t + 4.0, 2.2)
    for k in range(3):                                                       # short pole with the red lamp's bracket and a siren
        cyl(cx, cy, t + 4.4 + k * 0.7, t + 5.1 + k * 0.7, 0.13, mat("#a8382e" if k % 2 == 0 else "#dcd8cc", tex="flat"), n=8)
    # stair from the yard to the terrace, along the +Y wall
    sy = y1 + 0.35
    for yy in (sy, sy + 1.0):
        beam((11.6, yy, 0.0), (6.4, yy, h + 0.2), 0.1, 0.25, dk)
        rod(11.6, yy, 1.0, 6.4, yy, h + 1.2, 0.045, rl)
        for k in range(5):
            f = k / 4
            rod(11.6 - 5.2 * f, yy, (h + 0.2) * f, 11.6 - 5.2 * f, yy, (h + 0.2) * f + 1.0, 0.04, rl)
    for k in range(14):
        f = (k + 0.5) / 14
        box(11.6 - 5.2 * f - 0.14, sy, (h + 0.2) * f + 0.1, 11.6 - 5.2 * f + 0.14, sy + 1.0, (h + 0.2) * f + 0.16, mat("#8a8a84", tex="flat"))
    box(4.9, y1, h + 0.1, 6.4, sy + 1.0, h + 0.25, mat("#8a8a84", tex="flat"))
    for x in (5.0, 6.3):
        rod(x, sy + 0.92, 0, x, sy + 0.92, h + 0.1, 0.08, dk)
    rod(5.0, sy + 0.92, h - 1.2, 6.3, sy + 0.92, h, 0.05, dk)
    rod(4.9, sy + 0.98, h + 0.15, 6.4, sy + 0.98, h + 0.15, 0.1, dk)
    rod(4.9, sy + 1.0, h + 1.2, 6.4, sy + 1.0, h + 1.2, 0.045, rl)
    rod(4.9, sy + 1.0, h + 0.2, 4.9, sy + 1.0, h + 1.2, 0.045, rl)
    # terrace: railing, a ventilator, a bench with a view of the field
    railing((x1 - 0.1, y0), (x1 - 0.1, y1 - 0.1), h + 0.3, h=0.8, m=rl)
    railing((6.5, y1 - 0.1), (x1 - 0.1, y1 - 0.1), h + 0.3, h=0.8, m=rl)
    mushroom_vent(10.9, 3.6, h + 0.1, r=0.35)
    downpipe("y", y1, x0 + 0.3, 0.4, h)
    box(13.0, 8.6, 0.4, 13.45, 11.0, 0.5, mat("#8c6a44", tex="wood"))
    for y in (8.8, 10.7):
        box(13.05, y, 0, 13.4, y + 0.15, 0.4, mat(CONC, tex="flat"))


# ---------------------------------------------------------------- docks (river port)

LEVEL = 3.27         # one OpenTTD height level in model metres (8 px at 1x)


# ---------------------------------------------------------------- jetways (2659-2662)
# OpenTTD draws them as small 3 x 3 boxes at the stands of the big airports, but the sprites reach out to
# the concourse like OpenGFX's: the arms below follow OpenGFX's sprite outlines (world directions and
# lengths measured from them), so they meet the buildings where OpenGFX's do. Not clipped to the tile.
JETWAYS = {
    # n: (rotunda centre in tile coordinates, [(direction, length m, telescopic?)])
    1: ((8.5, 12.5), [((1, -1), 2.6, True), ((-1, -1), 4.0, False), ((0, 1), 5.0, False)]),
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
        _tube((-3.0, 9.5), (17.2, 9.5), z0=1.4, h=2.6, w=2.6)
        for xx in (2.0, 7.0, 12.0):
            box(xx - 0.25, 9.25, 0, xx + 0.25, 9.75, 1.4, cm)
        apron_lorry(6.6, 13.5, 0, cab="zil130", body="box", col="#3f6a94", body_col="#cfccc2", sign="АЭРОФЛОТ")     # the galley van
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


    if n == 1:                                                               # on the side away from the aircraft (airport_movement.h)
        cart_train(12.5, 10.4, 2)
    elif n == 3:
        air_stairs(9.2, 2.0)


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
    track set in it, a transit shed (brick and sheet cladding, slate roof, loading platform with a canopy) on the high end, containers and crates on the apron, a lighting mast, bollards at the water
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
    dkm = mat("#3c3e3c", tex="flat")
    # transit shed on the high end: brick below, sheet cladding above, a band of windows, sliding doors behind a loading
    # platform with its canopy; a slate roof with a ridge ventilator. Company colour: the foot of the doors only, whole doors looked like lit windows
    from models import industry_detail as D, roofs
    s0, s1 = (0.4, 7.4) if hi0 else (8.6, 15.6)
    zs, w0, w1, eave = LEVEL, b0 + 0.4, b1 - 0.9, LEVEL + 4.3
    brick, sheet = mat("#94604c", tex="brick"), mat("#a09c90", rough=0.6, metal=0.3, tex="metal")
    seam, stone = mat("#7c786e", tex="flat"), mat("#8c887e", tex="panel")
    side, end_ = ("y", "x") if axis == "x" else ("x", "y")                         # the faces with +b and +a in front
    F.box(s0, w0, zs - 0.4, s1, w1, zs + 2.9, brick)
    F.box(s0, w0, zs + 2.9, s1, w1, eave, sheet)
    F.box(s0 - 0.04, w0, zs + 2.84, s1 + 0.04, w1 + 0.06, zs + 2.96, stone)
    k = s0 + 0.35
    while k < s1:
        F.box(k - 0.035, w1, zs + 2.96, k + 0.035, w1 + 0.05, eave, seam)
        k += 0.5
    face = lambda f, plane, z, h, u0, u1, rows: D.glazing(f, 0.0, 0.0, plane, plane, z, h, u0, u1, pitch=0.85, rows=rows, frame="#c8c4b8", sill=False)
    face(side, w1 + 0.03, zs + 3.2, 0.75, s0 + 0.5, s1 - 0.5, 1)
    cd_ = mat("#a800a8", tex="flat")                                                  # dimmed: a bright company must not glow
    steel = mat("#6a7670", rough=0.6, metal=0.3, tex="metal")
    for dc in (s0 + 1.9, s1 - 1.9):
        F.box(dc - 1.25, w1, zs + 0.45, dc + 1.25, w1 + 0.05, zs + 2.65, stone)
        F.box(dc - 1.1, w1 + 0.05, zs + 1.15, dc + 1.1, w1 + 0.12, zs + 2.55, steel)
        F.box(dc - 1.1, w1 + 0.05, zs + 0.45, dc + 1.1, w1 + 0.12, zs + 1.15, cd_)
        for u in (-1.1, -0.04, 1.02):
            F.box(dc + u, w1 + 0.12, zs + 0.45, dc + u + 0.08, w1 + 0.16, zs + 2.55, dkm)
        for z in (0.45, 1.11, 2.47):
            F.box(dc - 1.1, w1 + 0.12, zs + z, dc + 1.1, w1 + 0.15, zs + z + 0.08, dkm)
    F.box(s0, w1, zs - 0.3, s1, b1 - 0.05, zs + 0.4, stone)                            # loading platform, rubber edge
    F.box(s0, b1 - 0.05, zs + 0.2, s1, b1, zs + 0.4, mat("#1c1c1a", tex="flat"))
    F.mesh([(s0 + 0.2, w1, zs + 2.95), (s1 - 0.2, w1, zs + 2.95), (s1 - 0.2, b1, zs + 2.7), (s0 + 0.2, b1, zs + 2.7),
            (s0 + 0.2, w1, zs + 3.05), (s1 - 0.2, w1, zs + 3.05), (s1 - 0.2, b1, zs + 2.8), (s0 + 0.2, b1, zs + 2.8)],
           [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat("#6a6c66", metal=0.3, tex="metal"), "canopy")
    _crate(F, (s0 + s1) / 2 - 0.5, w1 + 0.12, zs + 0.4, w=1.0, d=0.65, h=0.7)
    bm_ = (w0 + w1) / 2
    r0 = (s0, w0, s1, w1) if axis == "x" else (w0, s0, w1, s1)
    roofs.roof(*r0, eave, 1.7, cover="slate", along=axis, over=0.35, og=0.2, seed=2, gable_m=sheet, fascia="#5a4a3c")
    zt = eave + 1.7
    F.box(s0 + 1.4, bm_ - 0.55, zt - 0.5, s1 - 1.4, bm_ + 0.55, zt + 0.5, mat("#77756c", rough=0.6, metal=0.3, tex="metal"))
    for k in range(3):                                               # louvres of the ridge ventilator
        F.box(s0 + 1.6, bm_ + 0.55, zt + 0.02 + k * 0.15, s1 - 1.6, bm_ + 0.6, zt + 0.09 + k * 0.15, dkm)
    F.box(s0 + 1.2, bm_ - 0.8, zt + 0.5, s1 - 1.2, bm_ + 0.8, zt + 0.62, mat("#64625c", tex="roof"))
    if hi0:                                                          # the end that faces the water and the viewer
        F.box(s1, bm_ - 1.6, zs, s1 + 0.05, bm_ + 1.6, zs + 2.75, stone)
        F.box(s1 + 0.05, bm_ - 1.4, zs + 0.8, s1 + 0.12, bm_ + 1.4, zs + 2.6, steel)
        F.box(s1 + 0.05, bm_ - 1.4, zs, s1 + 0.12, bm_ + 1.4, zs + 0.8, cd_)
        for u in (-1.4, -0.05, 1.3):
            F.box(s1 + 0.12, bm_ + u, zs, s1 + 0.16, bm_ + u + 0.1, zs + 2.6, dkm)
        for z in (0.0, 0.75, 2.5):
            F.box(s1 + 0.12, bm_ - 1.4, zs + z, s1 + 0.15, bm_ + 1.4, zs + z + 0.1, dkm)
        face(end_, s1 + 0.03, zs + 3.2, 0.75, w0 + 0.5, w1 - 0.5, 1)
        F.box(s1, bm_ - 1.9, eave + 0.05, s1 + 0.1, bm_ + 1.9, eave + 0.85, mat("#2c4454", tex="flat"))
        white = mat(WHITE, tex="flat")
        if axis == "x":
            text("ПРИЧАЛ", s1 + 0.1, bm_ - 1.6, eave + 0.2, 0.6, white, face="x", depth=0.04, width=3.2)
        else:
            text("ПРИЧАЛ", bm_ + 1.6, s1 + 0.1, eave + 0.2, 0.6, white, face="y", depth=0.04, width=3.2)
    else:
        F.box(s1, bm_ - 0.5, zs, s1 + 0.05, bm_ + 0.5, zs + 2.2, mat("#4c5a54", tex="flat"))        # the landward end: a small door, windows
        face(end_, s1 + 0.03, zs + 1.2, 1.2, w0 + 0.6, bm_ - 0.9, 2)
        face(end_, s1 + 0.03, zs + 1.2, 1.2, bm_ + 0.9, w1 - 0.6, 2)
        face(end_, s1 + 0.03, zs + 3.2, 0.75, w0 + 0.5, w1 - 0.5, 1)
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
