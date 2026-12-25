"""Three corner houses (1.5) in place of the plainest grey blocks. L plan: both street fronts stand on the tile's edge and run its full
length, the yard with its trees is the open corner at the back.

  panel    1440-1442, 4569 with snow   five storeys of large panels, turquoise balconies, flat felt roof
  brick    1541, 1543, 1545            five storeys of red brick over a row of shops, green iron roof
  plaster  1430-1432                   three storeys of yellow plaster, red-brown iron roof (stands in small towns too)

Two of a kind may stand side by side, so all of them have six window bays per front (half a bay to each border), nothing special at
the borders (no pillar, no end wall), and gable roofs whose ridges run on over the border. The yard's ground can never be seen: every
wall in front of it is taller. A tree there shows only above the roof, so it has to be taller than the house.
"""
import random

import bpy
from kit import box, mat, windows, text, rod
from models import bld, roofs, site
from models.bld import FH, PLINTH, CONCRETE, GLASS, GLASS2, glz, yard

T, WING, BAYS = 16.0, 8.0, 6
# Where the +Y front starts, metres from the border: at the tile's right corner OpenTTD redraws one pixel less than the tile is wide, and the
# full wall left a strip of the old picture standing there when a house was finished. Beside a neighbour no gap shows: its +X wall stands behind.
EX = 0.4
BAY = T / BAYS                                    # three bays per wing end, so building sites have the same windows
IN = T - WING                                     # the yard is IN x IN metres
SLAB, WHITE, IRON = "#b4b0a6", "#dcd6c6", "#3c3c3a"
FACES = "xy"


def _on(face, wall, a0, a1, z0, z1, d0, d1, m):
    """bld._on, kept clear of the +Y front's start."""
    if face == "y":
        a0 = max(a0, EX + max(d1, 0.0) + 0.05)
        if a0 > a1 - 0.02:
            return
    bld._on(face, wall, a0, a1, z0, z1, d0, d1, m)


def bay(i):
    return (i + 0.5) * BAY


def body(z0, z1, m):
    box(EX, IN, z0, T, T, z1, m)
    box(IN, 0.0, z0, T, IN, z1, m)


def strip(z0, z1, out, m):
    """A band along both fronts, border to border; what stands out far starts a little later, inside the area the game redraws."""
    box(T, max(0.0, out - 0.25), z0, T + out, T + out, z1, m)
    box(EX + out + 0.05, T, z0, T, T + out, z1, m)


# ---------------------------------------------------------------- roofs

def tin_roof(z, h, paint, seed, over=0.2):
    """A gable roof over both wings: hip over the street corner, valley over the yard's corner, so every slope drains to its own eave.
    The gable ends lie on the hidden borders. Returns (roofs.Roof, height of the roof at x, y)."""
    X, xi, y0, x0 = T + over, IN - over, 0.0, EX + over
    R = (X - xi) / 2
    s = h / R
    F = roofs.Face
    faces = [F((X, X, z), (0, -1, 0), (-1, 0, 0), X - y0, R, s, 1, 0), F((x0, X, z), (1, 0, 0), (0, -1, 0), X - x0, R, s, 0, 1),
             F((xi, y0, z), (0, 1, 0), (1, 0, 0), xi - y0, R, s, 0, -1), F((xi, xi, z), (-1, 0, 0), (0, 1, 0), xi - x0, R, s, -1, 0)]
    c = xi + R
    top = (c, c, z + h)
    rnd = random.Random(seed)
    acc = roofs.Acc()
    core = mat("#3c3a36", rough=0.95)
    for f in faces:
        acc.poly([f.p(f.lo(0), 0), f.p(f.hi(0), 0), f.p(f.hi(R), R), f.p(f.lo(R), R)], core, out=f.n)
        back = f.w[0] + f.w[1] > 0                       # seen at a flat angle: fewer and lower seams, or they close up into stripes
        roofs._cover_tin(acc, f, rnd, paint=paint, pitch=1.3 if back else 0.8, seam_h=0.06 if back else 0.11)
    m = mat(roofs.TIN[paint][0][1], rough=0.6, metal=0.2, tex="metal")
    for a, b, i, j in (((c, y0, z + h), top, 0, 2), ((x0, c, z + h), top, 1, 3), ((X, X, z), top, 0, 1)):
        roofs._cap(acc, a, b, faces[i], faces[j], m, w=0.18, hgt=0.08)
    acc.build("tinroof")
    g = mat(roofs.GUTTER, rough=0.5, metal=0.4, tex="metal")
    box(X, 0.5, z - 0.16, X + 0.14, X + 0.14, z + 0.0, g)
    box(0.8, X, z - 0.16, X, X + 0.14, z + 0.0, g)

    def at(x, y):
        d = max(min(X - x, x - xi, X - y), min(X - y, y - xi, X - x))
        return z + s * min(max(d, 0.0), R)
    return roofs.Roof(faces, [], z, h, "gable", None), at


def downpipes(z0, z1, us=(0.75, T - 0.35)):
    g = mat(roofs.GUTTER, rough=0.5, metal=0.4, tex="metal")
    for face in FACES:
        for u in us:
            _on(face, T, u - 0.07, u + 0.07, z0, z1, 0.02, 0.16, g)


def felt_roof(top, wall, roof="aluminium", seed=61):
    """Flat roof: felt laid in strips across each wing, a low edge with a metal drip, vents over the kitchens, the way out, aerials."""
    strip(top - 0.05, top + 0.30, 0.14, mat(SLAB, tex="panel"))
    body(top, top + 0.16, mat(SLAB, tex="panel"))
    cap = mat(bld.CAP, rough=0.6, metal=0.3, tex="metal")
    strip(top + 0.30, top + 0.36, 0.17, cap)
    field, dark, light = (mat(c, rough=0.95, tex="roof") for c in bld.ROOF_PAL[roof])
    rnd = random.Random(seed)
    z = top + 0.16
    q = T - 0.2
    box(EX, IN, z, q, q, z + 0.12, field)
    box(IN, 0.0, z, q, IN, z + 0.12, field)
    z += 0.12
    for wing in FACES:                                                   # the joints of the strips, across the wing, and mended places
        for i in range(1, 11):
            u = i * T / 11 + rnd.uniform(-0.1, 0.1)
            if u > IN + 0.3 and wing == "y":
                continue
            m = dark if i % 3 else light
            w = 0.09 if i % 4 else 1.0
            (box(IN + 0.1, u, z, q - 0.1, u + w, z + 0.012 + 0.002 * i, m) if wing == "x" else
             box(u, IN + 0.1, z, u + w, q - 0.1, z + 0.013 + 0.002 * i, m))
    strip2 = mat(SLAB, tex="panel")
    box(q, 0.0, z - 0.12, T + 0.02, T + 0.02, z + 0.1, strip2)          # the low edge along both streets
    box(EX, q, z - 0.12, q, T + 0.02, z + 0.1, strip2)
    for x, y in ((2.6, 10.6), (6.6, 13.6), (13.4, 6.4), (10.6, 2.4), (13.2, 13.6)):
        roofs.vent_stack(x, y, z, h=0.75 + rnd.random() * 0.35)
    roofs.roof_hatch(10.6, 10.8, z)
    for x, y in ((4.6, 12.0), (12.0, 4.4)):
        roofs.drain(x, y, z + 0.03)
    roofs.tv_mast(9.0, 13.6, z, h=2.6, along="x", seed=seed)
    roofs.tv_mast(13.8, 9.4, z, h=2.2, along="y", seed=seed + 1)


# ---------------------------------------------------------------- balconies, doors, shops

STYLES = ("panel", "white", "laundry", "brown", "skis", "rail", "boards")


def balcony(face, c, z, tones, style, seed, w=1.22):
    """One balcony, 2 w wide, in one of STYLES: open with the painted parapet, washing out, skis and a cupboard, iron bars, glazed by the
    owners in white or brown frames, boarded up. Unlike bld.lived_in_balcony it has a side towards the camera."""
    rnd = random.Random(seed)
    on = lambda a, b, z0, z1, d0, d1, m: _on(face, T, a, b, z0, z1, d0, d1, m)
    D = 1.0
    on(c - w, c + w, z - 0.12, z + 0.04, 0, D + 0.05, mat(CONCRETE, tex="panel"))
    paint = mat(tones[seed % len(tones)], tex="panel")
    if style == "rail":
        iron = mat(IRON, rough=0.6, metal=0.3, tex="flat")
        for i in range(9):
            u = c - w + 0.05 + i * (2 * w - 0.1) / 8
            on(u - 0.035, u + 0.035, z + 0.04, z + 0.98, D - 0.06, D, iron)
        for i in range(3):
            d = 0.1 + i * 0.3
            on(c + w - 0.1, c + w - 0.03, z + 0.04, z + 0.98, d, d + 0.06, iron)
        on(c - w, c + w, z + 0.98, z + 1.05, D - 0.08, D + 0.02, iron)
        on(c + w - 0.11, c + w - 0.02, z + 0.98, z + 1.05, 0, D - 0.08, iron)
    else:
        m = mat("#8a7a5c", tex="wood") if style == "boards" else paint
        on(c - w, c + w, z + 0.04, z + 1.0, D - 0.1, D, m)
        on(c + w - 0.1, c + w - 0.005, z + 0.04, z + 0.99, 0.0, D - 0.11, m)
    if style == "laundry":
        for k in range(3):
            u = c - 0.95 + k * 0.66
            on(u, u + 0.46, z + 1.25 + 0.1 * (k % 2), z + 1.95, D - 0.24, D - 0.19,
               mat(rnd.choice(("#d8d4cc", "#c8c4b8", "#7c8ca4", "#a86c5c")), tex="flat"))
        on(c - w, c + w, z + 1.94, z + 1.98, D - 0.25, D - 0.2, mat("#8c8c88", tex="flat"))
    elif style == "skis":
        on(c - w + 0.1, c - w + 0.75, z + 0.04, z + 1.75, 0.2, 0.7, mat("#7c5c40", tex="wood"))
        for k in range(2):
            on(c + 0.5 + k * 0.17, c + 0.6 + k * 0.17, z + 0.3, z + 2.05, D - 0.3, D - 0.25, mat("#b08850", tex="flat"))
    elif style in ("white", "brown", "boards"):
        fr = mat({"white": "#dedad0", "brown": "#6c4c34", "boards": "#8c8c84"}[style], tex="flat")
        on(c - w, c + w, z + 1.0, z + 2.28, D - 0.12, D - 0.06, glz(GLASS2))
        on(c + w - 0.12, c + w - 0.06, z + 1.0, z + 2.28, 0.0, D - 0.13, glz(GLASS2))
        for k in range(5):
            u = c - w + 0.04 + k * (2 * w - 0.08) / 4
            on(u - 0.04, u + 0.04, z + 1.0, z + 2.28, D - 0.055, D, fr)
        on(c + w - 0.055, c + w, z + 1.0, z + 2.28, 0.45, 0.53, fr)
        on(c - w, c + w, z + 1.0, z + 1.07, D - 0.05, D + 0.01, fr)
        on(c - w - 0.03, c + w + 0.03, z + 2.28, z + 2.42, 0, D + 0.06, fr)


def balconies(bays, floors, tones, salt=0, styles=STYLES, z0=PLINTH):
    """Stacks of balconies; no two neighbours, above or beside each other, are of the same style."""
    for face in FACES:
        for j, i in enumerate(bays):
            for f in floors:
                k = f * 3 + j * 2 + (face == "y") * 4 + salt
                balcony(face, bay(i), z0 + f * FH, tones, styles[k % len(styles)], seed=f * 7 + i * 5 + salt + (face == "x"))


def wall_windows(floors, doors=None, **kw):
    """kit.windows on both fronts; doors = {face: bay}: no window there on the ground floor."""
    before = set(bpy.data.objects)
    windows(0, 0, T, T, PLINTH, floors, FH, glz(GLASS), h=1.45, sill=0.75, pitch=BAY - 0.01, **kw)
    for o in [o for o in bpy.data.objects if o not in before]:
        co = [v.co for v in o.data.vertices]
        x, y, z = (sum(c[k] for c in co) / len(co) for k in range(3))
        for face, i in (doors or {}).items():
            u, d = (y, x) if face == "x" else (x, y)
            if z < PLINTH + FH and d > T - 0.01 and abs(u - bay(i)) < BAY / 2:
                bpy.data.objects.remove(o, do_unlink=True)
                break


def entrance(face, c, canopy=None, z=0.15):
    """A street door: two leaves with small panes, a step, a slab canopy (or a little iron roof in the colour canopy) and its lamp."""
    wood = mat("#5c3c24", tex="wood")
    _on(face, T, c - 0.95, c + 0.95, 0.0, 0.16, 0, 0.75, mat(CONCRETE, tex="panel"))
    _on(face, T, c - 0.9, c + 0.9, z, 2.62, 0, 0.12, mat(WHITE, tex="plaster"))
    _on(face, T, c - 0.7, c + 0.7, z + 0.02, 2.45, 0.12, 0.2, wood)
    for d in (-0.36, 0.36):
        _on(face, T, c + d - 0.2, c + d + 0.2, 1.45, 2.2, 0.2, 0.22, glz(GLASS2))
    _on(face, T, c - 0.02, c + 0.02, z + 0.02, 2.45, 0.2, 0.23, mat("#3c2818", tex="flat"))
    _on(face, T, c - 1.15, c + 1.15, 2.78, 2.92, 0, 0.95, mat(canopy or CONCRETE, tex="metal" if canopy else "panel"))
    for d in (-1.05, 1.05):
        _on(face, T, c + d - 0.04, c + d + 0.04, 2.35, 2.78, 0, 0.6, mat(IRON, tex="flat"))


def shop_front(sign, goods):
    """The ground floor of the brick house: glazed bays between plastered piers, a door in the middle, a cornice; sign = (board colour, name)
    and goods (colours on the shelf behind the glass) per front."""
    pier, bar = mat("#a89e8a", tex="plaster"), mat("#c8c4b8", tex="flat")
    ink = mat("#ece4d0", tex="flat")
    for face in FACES:
        for i in range(BAYS + 1):
            c = i * BAY
            _on(face, T, max(c - 0.3, 0.0), min(c + 0.3, T), 0.5, 2.6, 0, 0.14, pier)
        for i in range(BAYS):
            c = bay(i)
            door = i == 2
            z0 = 0.2 if door else 0.75
            _on(face, T, c - 1.0, c + 1.0, z0, 2.5, 0, 0.08, glz(GLASS2))
            _on(face, T, c - 1.0, c + 1.0, 2.0, 2.06, 0.08, 0.12, bar)
            for u in ((-0.98, -0.04, 0.9) if not door else (-0.98, -0.5, -0.04, 0.42, 0.9)):
                _on(face, T, c + u, c + u + 0.08, z0, 2.5, 0.08, 0.13, bar)
            if door:
                _on(face, T, c - 1.1, c + 1.1, 0.0, 0.2, 0, 0.6, mat(CONCRETE, tex="panel"))
                _on(face, T, c - 0.42, c + 0.42, 0.22, 0.75, 0.08, 0.12, mat("#6c4c34", tex="wood"))
            else:
                rnd = random.Random(i * 5 + ord(face))
                u = c - 0.88
                while u < c + 0.8:                                       # what the shop shows: a row of things of one family of colours
                    w = rnd.uniform(0.16, 0.34)
                    if abs(u + w / 2 - c) > 0.12:
                        _on(face, T, u, min(u + w, c + 0.88), 0.78, 0.98 + rnd.uniform(0, 0.4), 0.08, 0.1, mat(rnd.choice(goods[face]), tex="flat"))
                    u += w + 0.05
        col, name = sign[face]
        L = 1.02 * len(name)
        _on(face, T, 8 - L / 2 - 0.6, 8 + L / 2 + 0.6, 2.68, 3.66, 0.05, 0.22, mat(col, tex="flat"))
        if face == "x":
            text(name, T + 0.22, 8 - L / 2, 2.84, 0.86, ink, face="x", width=L, depth=0.05)
        else:
            text(name, 8 + L / 2, T + 0.22, 2.84, 0.86, ink, face="y", width=L, depth=0.05)
    strip(3.74, 3.92, 0.42, mat(SLAB, tex="panel"))
    strip(3.92, 3.96, 0.44, mat(bld.CAP, rough=0.6, metal=0.3, tex="metal"))


# ---------------------------------------------------------------- the building sites (stages 1 and 2)

def shells(z0, floors, fh=FH, seed=3, **kw):
    """site.shell for both wings; the wing on +X stands in front of the other's end."""
    site.shell(EX, IN, IN, T, z0, floors, fh, seed=seed + 1, pitch=2.5, **kw)
    return site.shell(IN, 0.0, T, T, z0, floors, fh, seed=seed, pitch=2.5, **kw)


def visor(z, u0=1.6, u1=T - 0.4):
    """The plank visor over the pavement that catches falling bricks. The house fills its tile, so nothing of the site may stand in front of it:
    no poles, which would hang in the air where the ground falls away."""
    plank, iron = [mat(c, tex="wood") for c in ("#8c6c44", "#967650", "#806040")], mat(IRON, tex="flat")
    for face in FACES:
        n = 10
        for i in range(n):
            a, b = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n
            _on(face, T, a + 0.02, b - 0.02, z + 0.02 * (i % 3), z + 0.08 + 0.02 * (i % 3), 0.02, 1.15, plank[(i * 5 + (face == "x")) % 3])
            if i % 2 == 0:
                p = (lambda d, zz: (T + d, a + 0.1, zz)) if face == "x" else (lambda d, zz: (a + 0.1, T + d, zz))
                rod(*p(0.02, z - 0.9), *p(1.05, z), 0.05, iron)
        _on(face, T, u0, u1, z + 0.06, z + 0.34, 1.1, 1.16, plank[1])


def board(c=12.8, z=0.15):
    """The board with the site's particulars, on the +X front."""
    _on("x", T, c - 0.95, c + 0.95, z, z + 1.35, 0.04, 0.1, mat("#c8c4b4", tex="flat"))
    _on("x", T, c - 0.95, c + 0.95, z + 1.0, z + 1.35, 0.1, 0.12, mat("#a03c30", tex="flat"))
    for k in range(3):
        _on("x", T, c - 0.8, c + 0.5 - 0.2 * (k % 2), z + 0.14 + k * 0.27, z + 0.23 + k * 0.27, 0.1, 0.115, mat("#5c5c58", tex="flat"))


def the_site(stage, floors, wall, tex, seed, ground=None):
    """Stage 1: the first storeys; stage 2: full height, the top storeys open. ground: the shop floor's height (cast concrete, wide openings)."""
    low = 2 if floors < 5 else 3
    n = floors if stage == 2 else low
    z = PLINTH
    body(0, PLINTH, mat(site.RAW1, tex="panel"))
    if ground:
        z = shells(PLINTH, 1, ground - PLINTH, seed=seed, wall=site.RAW1, tex="panel", win_w=1.9, win_h=2.0, sill=0.1, n_open=0)
        n -= 1
    top = shells(z, n, seed=seed + 2, wall=wall, tex=tex, win_w=1.4, win_h=1.45, sill=0.75, n_open=1 if n < 4 or tex != "panel" else 2)
    if stage == 2:
        visor(PLINTH + FH + 0.25)
    board()
    bld.crane(3.4, 3.4, top + 5.5, jib=8.5, back=3.0, jib_dir="y" if seed % 2 else "x")


# ---------------------------------------------------------------- the three houses

def panel(stage=3):
    wall, floors = "#d4d2c8", 5
    if stage < 3:
        return the_site(stage, floors, wall, "panel", 5)
    top = PLINTH + floors * FH
    body(0, PLINTH - 0.01, mat("#6c6c6a"))
    body(PLINTH, top, mat(wall, tex="panel"))
    doors = dict(x=1, y=4)
    wall_windows(floors, doors, w=1.4)
    j, accent = mat("#a4a49c"), mat("#7cacac", tex="panel")
    for f in range(1, floors):
        strip(PLINTH + f * FH - 0.07, PLINTH + f * FH + 0.07, 0.04, j)
    mid = (2, 3)
    for face in FACES:
        for i in range(BAYS + 1):
            c = min(max(i * BAY, 0.07 if face == "x" else EX + 0.16), T - 0.07)
            _on(face, T, c - 0.07, c + 0.07, PLINTH, top - 0.06, 0, 0.045, j)
        for i in set(range(BAYS)) - set(mid):
            for f in range(1, floors):
                _on(face, T, bay(i) - 1.2, bay(i) + 1.2, PLINTH + f * FH + 0.1, PLINTH + f * FH + 0.66, 0, 0.05, accent)
        entrance(face, bay(doors[face]))
    balconies(mid, range(1, floors), ("#4c949c", "#4c949c", "#5a9ca2", "#468890"))
    felt_roof(top, wall)


def brick(stage=3):
    wall, floors = "#a4584a", 5
    shop = PLINTH + FH
    if stage < 3:
        return the_site(stage, floors, "#9c5a4c", "brick", 8, ground=shop)
    top = PLINTH + floors * FH
    body(0, 0.5, mat("#5c5c58"))
    body(0.5, shop, mat("#8c8478", tex="plaster"))
    body(shop, top, mat(wall, tex="brick"))
    trim = mat("#d0c8b4", tex="plaster")
    wall_windows(floors, w=1.35, skip=(0,), frame=mat(WHITE))
    strip(PLINTH + 4 * FH - 0.09, PLINTH + 4 * FH + 0.09, 0.07, trim)
    shop_front(dict(x=("#6c2c28", "КНИГИ"), y=("#2c5444", "АПТЕКА")),
               dict(x=("#8c4438", "#3c5478", "#b89c5c", "#4c6448", "#c8c0ac"), y=("#d4d0c4", "#c4ccc8", "#7ca494", "#d8d4c8", "#a4b4b4")))
    balconies((1, 4), range(2, floors), ("#d0c8b4", "#c8bea8"), salt=2, styles=("rail", "white", "skis", "rail", "brown", "laundry", "panel"))
    cornice(top, trim, dentils=True)
    r, at = tin_roof(top + 0.42, 1.9, "green", seed=53)
    chimneys(at, ((12.0, 3.2), (12.0, 9.4), (4.2, 12.0)), "#8c4c40")
    roofs.dormer(r, "x", 6.4, paint="green", frame="#c8c0ac", seed=1)
    roofs.dormer(r, "y", 6.4, paint="green", frame="#c8c0ac", seed=2)
    downpipes(4.0, top + 0.2)


def plaster(stage=3):
    wall, floors = "#dcb060", 3
    if stage < 3:
        return the_site(stage, floors, site.BRICK, "brick", 11)
    top = PLINTH + floors * FH
    trim = mat("#e8e0cc", tex="plaster")
    body(0, PLINTH, mat("#7c766c", tex="plaster"))
    body(PLINTH, top, mat(wall, tex="plaster"))
    strip(PLINTH - 0.06, PLINTH + 0.06, 0.06, mat("#a49a88"))
    doors = dict(x=2, y=3)
    wall_windows(floors, doors, w=1.25, frame=trim)
    strip(PLINTH + FH - 0.1, PLINTH + FH + 0.1, 0.07, trim)
    for face in FACES:
        entrance(face, bay(doors[face]), canopy="#7e4a3a")
    balconies((1, 4), (1, 2), ("#e0d8c4", "#d4ccb8"), salt=1, styles=("rail", "laundry", "panel", "rail", "white"))
    cornice(top, trim)
    r, at = tin_roof(top + 0.42, 1.8, "brown", seed=59)
    chimneys(at, ((12.0, 2.8), (12.0, 10.4), (3.6, 12.0)), "#8c5444")
    roofs.dormer(r, "x", 6.6, paint="brown", frame="#d8d0bc", seed=1)
    roofs.dormer(r, "y", 6.6, paint="brown", frame="#d8d0bc", seed=2)
    downpipes(0.3, top + 0.2)


def cornice(top, trim, dentils=False):
    strip(top - 0.3, top - 0.12, 0.1, trim)
    if dentils:
        for face in FACES:
            for i in range(24):
                u = max((i + 0.5) * T / 24, 0.75)
                _on(face, T, u - 0.16, u + 0.16, top - 0.12, top + 0.12, 0, 0.14, trim)
        body(top - 0.02, top + 0.4, trim)
    else:
        body(top - 0.02, top + 0.4, trim)
    strip(top + 0.12, top + 0.4, 0.18, trim)


def chimneys(at, places, color):
    for i, (x, y) in enumerate(places):
        roofs.stack(x, y, at(x, y), h=0.95 + 0.12 * (i % 2), w=0.8 if i % 2 else 1.1, d=0.8, color=color, cap="hood" if i % 2 else "slab", seed=i)


KINDS = dict(panel=panel, brick=brick, plaster=plaster)
# the yard's trees (x, y, species, height), far back in the yard and tall: enough of the crown stands clear of the roof to read as a tree
# behind the house. Lower or nearer ones look like a bush growing on the roof.
TREES = dict(panel=((2.6, 1.6, "poplar", 24.0), (1.2, 4.4, "poplar", 22.0)), brick=((2.0, 3.0, "lime", 20.0), (4.0, 0.8, "poplar", 23.0)),
             plaster=((2.0, 2.0, "birch", 17.0),))
SNOWY = ((2.0, 2.0, "larch", 21.0),)


@site.apart
def build(kind, stage=3, snow=False):
    from models import climate_town, treeplace
    before = set(bpy.data.objects)
    KINDS[kind](stage=stage)
    if snow:
        bpy.context.view_layer.update()
        climate_town.snowfall([o for o in bpy.data.objects if o not in before and o.type == "MESH" and
                               abs(max(v.co.z for v in o.data.vertices) - PLINTH) > 0.05])      # not between plinth and wall
        for i, (x, y, sp, h) in enumerate(SNOWY):
            treeplace.place(x, y, sp, h=h, seed=5 + i, snow=True)
    elif stage == 3:
        yard(seed=5, trees=TREES[kind])
