"""Sub-tropical copper ore mine (OpenTTD gfx 47-51). The two layouts use the tiles very unevenly, and that decides what each one is:

gfx 47/48  two or three times, animated   copper_shaft    a low auxiliary shaft: steel headframe, turning sheaves, winder house
gfx 49     two or three times             copper_crusher  crushing house; in both layouts it lies at +Y of a shaft, whose gallery ends here
gfx 50     once                           copper_main     the main shaft, the landmark of the mine: twice as high as the others
gfx 51     two or three times             copper_yard     ore stockpiles and the loading bunker: low
"""
import math
from kit import box, cyl, mat, rod, limb, mesh, TILE
from models.industry import (kind, beam, lattice, wheel, windows_on, gate, flat_roof, stack, sign, _rand,
                             CONC, CONC_D, RUST_D, RAW, construct, scaffold)
from models.industry_coal import gallery, trestle, loose_heap

GX, GZ = 6.0, 7.2                                   # where the ore gallery crosses from the shaft tile into the crusher tile (y = 16 / 0)
ORE = ("#6e5e44", "#8c7a5a", "#7c6c50")             # olive-brown rock, as the wagons carry it (climate_vehicles.COPPER)
MALACHITE = ("#2a9c66", "#38b07c", "#4c9a70")
ROPE = "#1e1e1e"
IRON = "#8a5a42"                                    # roof iron in red lead: the crushing houses stand apart from the grey yard


def ore_heap(tips, seed=0, green=70):
    """Copper ore: brown rock with green malachite among the pieces, mostly at the foot where the big ones lie."""
    loose_heap(tips, ORE, seed=seed, size=(0.12, 0.6))
    rnd = _rand(seed * 53 + 9)
    ms = [mat(c, tex="roof") for c in MALACHITE]
    for k in range(green):
        x, y, h = tips[int(rnd() * len(tips)) % len(tips)]
        a, q = rnd() * 6.283, 0.12 + 0.86 * rnd() ** 0.6
        r = q * h / 0.76
        px, py, z = x + r * math.cos(a), y + r * math.sin(a), h * (1 - q)
        s = 0.18 + 0.24 * rnd()
        t = rnd() * 1.5
        c, d = math.cos(t) * s, math.sin(t) * s
        v = [(px + c, py + d, z), (px - d, py + c, z - 0.05), (px - c, py - d, z), (px + d, py - c, z + 0.03),
             (px + d * 0.3, py + c * 0.2, z + s * 1.25)]
        mesh(v, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], ms[k % 3], "malachite")


def sheeted(x0, y0, x1, y1, z0, z1, col="#a8a79c", rib="#8c8b80", pitch=0.55):
    """A wall of ribbed asbestos-cement or steel sheets."""
    box(x0, y0, z0, x1, y1, z1, mat(col, tex="panel"))
    m = mat(rib, tex="flat")
    u = y0 + pitch / 2
    while u < y1:
        box(x1, u - 0.05, z0, x1 + 0.05, u + 0.05, z1, m)
        u += pitch
    u = x0 + pitch / 2
    while u < x1:
        box(u - 0.05, y1, z0, u + 0.05, y1 + 0.05, z1, m)
        u += pitch


def shed_roof(x0, y0, x1, y1, z, h, along="x", col="#77736a", over=0.25):
    """A low gable of corrugated sheets."""
    x0, y0, x1, y1 = x0 - over, y0 - over, x1 + over, y1 + over
    m, m2 = mat(col, tex="roof"), mat("#5f5c55", tex="flat")
    if along == "x":
        c = (y0 + y1) / 2
        mesh([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), (x0, c, z + h), (x1, c, z + h)],
             [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)], m, "roof")
        u = x0 + 0.4
        while u < x1:
            rod(u, c, z + h + 0.02, u, y1, z + 0.02, 0.035, m2)
            u += 0.8
    else:
        c = (x0 + x1) / 2
        mesh([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), (c, y0, z + h), (c, y1, z + h)],
             [(1, 2, 5, 4), (3, 0, 4, 5), (0, 1, 4), (2, 3, 5), (0, 3, 2, 1)], m, "roof")
        u = y0 + 0.4
        while u < y1:
            rod(c, u, z + h + 0.02, x1, u, z + 0.02, 0.035, m2)
            u += 0.8


def headframe(xs, ys, z0, top, foot, st, t=0.2, step=3.0, splay=0.0, leg=0.3):
    """The steel tower over the shaft (xs, ys = its posts) with a raking pair of back legs to foot (x) and the platform on top."""
    (x0, x1), (y0, y1) = xs, ys
    lattice(x0, y0, x1, y1, z0, top, st, t=t, step=step, faces="xyXY")
    box(x0 - 0.5, y0 - 0.5, top, x1 + 0.6, y1 + 0.5, top + 0.35, st)
    A = [((x1, y, top), (foot, y + s * splay, 0.4)) for y, s in ((y0, -1), (y1, 1))]
    for a, b in A:
        limb(a, b, leg, leg, st, n=6, smooth=False)
        box(b[0] - 0.55, b[1] - 0.45, 0, b[0] + 0.45, b[1] + 0.45, 0.6, mat(CONC, tex="panel"))
    n = max(2, int(top / 4.5))
    P = lambda k, t_: tuple(A[k][0][i] + (A[k][1][i] - A[k][0][i]) * t_ for i in range(3))
    for i in range(1, n):
        rod(*P(0, i / n), *P(1, i / n), t * 0.55, st)
        if i < n - 1:
            rod(*P(0, i / n), *P(1, (i + 1) / n), t * 0.35, st)
        z = P(0, i / n)[2]                                    # ties back to the tower
        if z > z0:
            for k, y in ((0, y0), (1, y1)):
                rod(*P(k, i / n), x1, y, z, t * 0.4, st)


def ropes(cx, cz, r, ys, to, shaft):
    """The winding rope of every sheave: down the shaft on one side of the wheel, on the other side to the winder house."""
    m = mat(ROPE, tex="flat")
    for y in ys:
        rod(cx - r, y, cz, cx - r, y, shaft, 0.07, m)
        a = math.atan2(cz - to[1], to[0] - cx) + 0.12
        rod(cx + r * math.sin(a), y, cz + r * math.cos(a), to[0], y, to[1], 0.09, m)


def pad(x0, y0, x1, y1):
    """Construction stage 0: the foundation slab with its starter bars."""
    construct([box(x0, y0, 0, x1, y1, 1.0, mat(RAW, tex="panel"))], 0)


def carcass(x0, y0, x1, y1, h, n_x, n_y, wall="#9c7258", z=1.8, wh=2.0):
    """Construction stage 1: the bare brick walls of a shaft building, open windows, no roof yet, scaffolding in front."""
    m, dark = mat(wall, tex="brick"), mat("#26231f", tex="flat")
    box(x0, y0, 0, x1, y1, 1.0, mat(CONC_D, tex="panel"))
    for q in ((x0, y0, x1, y0 + 0.5), (x0, y1 - 0.5, x1, y1), (x0, y0 + 0.5, x0 + 0.5, y1 - 0.5), (x1 - 0.5, y0 + 0.5, x1, y1 - 0.5)):
        box(q[0], q[1], 1.0, q[2], q[3], h, m)
    box(x0 + 0.5, y0 + 0.5, 1.0, x1 - 0.5, y1 - 0.5, h - 1.6, mat(RAW, tex="panel"))
    for k in range(n_x):
        c = y0 + (y1 - y0) * (k + 0.5) / n_x
        box(x1, c - 0.6, z, x1 + 0.03, c + 0.6, z + wh, dark)
    for k in range(n_y):
        c = x0 + (x1 - x0) * (k + 0.5) / n_y
        box(c - 0.6, y1, z, c + 0.6, y1 + 0.03, z + wh, dark)
    scaffold(x0, y0, x1, y1, h)


@kind
def copper_shaft(frame=0, stage=3):
    """An auxiliary shaft: a small whitewashed shaft house, a low steel headframe, the ropes running down to the winder house in
    front, the ore gallery leaving to the crusher (+Y). frame 0..2 turns the sheaves (a sixth of a turn in all)."""
    from models.industry_detail import door, railing, window_row, mushroom_vent, cat_ladder, downpipe
    st = mat("#66706a", rough=0.6, metal=0.3, tex="metal")
    # shaft house
    x0, y0, x1, y1 = 3.4, 1.6, 8.8, 8.2
    if stage == 0:
        return pad(2.4, 0.9, 13.6, 13.2)
    if stage < 3:                                            # walls up, the headframe being bolted together
        carcass(x0, y0, x1, y1, 5.2, 3, 2)
        lattice(4.6, 3.2, 7.2, 6.4, 3.6, 10.4, mat("#7c4c3c", rough=0.6, metal=0.2, tex="metal"), t=0.17, step=2.3)
        for y in (2.7, 6.9):
            box(11.5, y - 0.45, 0, 12.5, y + 0.45, 0.6, mat(CONC, tex="panel"))
        box(12.6, 2.9, 0, 15.3, 7.0, 1.4, mat(RAW, tex="panel"))
        for k in range(4):
            box(11.0 + 0.5 * k, 9.6, 0.0, 11.2 + 0.5 * k, 14.2, 0.25, mat("#7c4c3c", tex="metal"))      # steel waiting on the ground
        return
    box(x0, y0, 0, x1, y1, 1.0, mat(CONC_D, tex="panel"))
    box(x0, y0, 1.0, x1, y1, 5.6, mat("#cfc4ac", tex="brick"))
    flat_roof(x0, y0, x1, y1, 5.6)
    window_row("x", x1, y1, 2.3, y0 + 0.5, y1 - 2.8, 2, w=1.2, h=1.6)
    gate("x", x1, y1, 6.9, 0, 2.0, 3.0)
    window_row("y", x1, y1, 2.3, x0 + 0.4, x1 - 0.4, 3, w=1.1, h=1.5)
    top = 12.4
    headframe((4.6, 7.2), (3.2, 6.4), 5.6, top, 12.0, st, t=0.17, step=2.3, leg=0.24, splay=0.5)
    railing((4.1, 6.9), (7.8, 6.9), top + 0.35)
    railing((7.8, 2.7), (7.8, 6.9), top + 0.35)
    cat_ladder("y", 6.5, 5.0, 5.7, top, cage=True)
    wm = mat("#3c3a38", rough=0.5, metal=0.5, tex="metal")
    cx, r, cz = 5.9, 1.45, top + 1.95
    a = frame * math.radians(20)
    for k, y in enumerate((4.0, 5.6)):
        for dx in (-0.55, 0.55):
            limb((cx + dx, y - 0.42, top + 0.3), (cx, y - 0.42, cz), 0.07, 0.07, st, n=5)
            limb((cx + dx, y + 0.42, top + 0.3), (cx, y + 0.42, cz), 0.07, 0.07, st, n=5)
        wheel((cx, y, cz), r, wm, plane="y", angle=a if k == 0 else -a, spokes=6, t=0.12)
    ropes(cx, cz, r, (4.0, 5.6), (13.4, 3.5), 5.7)
    # winder house, the ropes enter through its roof hood
    sheeted(12.6, 2.6, 15.3, 7.2, 0.0, 3.2, col="#a89c84", rib="#8c8068")
    shed_roof(12.6, 2.6, 15.3, 7.2, 3.2, 0.8, along="y")
    door("x", 15.3, 3.6, w=1.0, h=2.0, colour="#4c5c58")
    window_row("x", 15.3, 7.2, 1.1, 4.6, 6.8, 2, w=0.8, h=1.0)
    # gallery to the crusher
    gallery(y1 - 0.4, 3.4, TILE + 0.3, GZ, x=GX, w=2.0, h=2.0, wall="#a8a69a")
    trestle(GX, 12.6, 3.4 + (GZ - 3.4) * (12.6 - y1) / (TILE - y1), w=1.6)
    # pit props and a tub waiting on a short track
    wd = mat("#8c6c48", tex="wood")
    for k in range(5):
        for j in range(3 - k // 2):
            limb((10.6 + k * 0.36, 9.8, 0.18 + j * 0.34), (10.6 + k * 0.36, 13.2, 0.18 + j * 0.34), 0.16, 0.15, wd, n=8)


@kind
def copper_crusher():
    """The crushing house: the gallery from the shaft ends high in its back block, the screening floor lies in front, a belt
    throws the crushed ore on a heap, a cyclone and the brick stack of the dryer behind."""
    from models.industry_detail import belt_conveyor, door, window_row, cat_ladder, mushroom_vent, railing, round_duct, downpipe
    # back block: concrete foot, sheeted top
    x0, y0, x1, y1 = 3.5, 2.4, 8.6, 7.8
    box(x0, y0, 0, x1, y1, 4.2, mat("#a87c5c", tex="brick"))
    sheeted(x0, y0, x1, y1, 4.2, 11.0)
    shed_roof(x0, y0, x1, y1, 11.0, 1.0, along="y", col=IRON)
    window_row("x", x1, y1, 8.6, y0 + 0.4, y1 - 0.4, 3, w=1.1, h=1.2)
    window_row("y", x1, y1, 8.6, x0 + 0.4, x1 - 0.4, 3, w=1.1, h=1.2)
    window_row("y", x1, y1, 1.6, x0 + 0.4, x1 - 1.6, 2, w=1.2, h=1.5)
    gallery(-0.3, GZ, y0 + 0.1, GZ + 0.6, x=GX, w=2.0, h=2.0, wall="#a8a69a")
    # screening floor
    ax1, ay1 = 13.6, 7.2
    box(x1, y0, 0, ax1, ay1, 2.4, mat("#a87c5c", tex="brick"))
    sheeted(x1, y0, ax1, ay1, 2.4, 6.0, col="#a09c8c", rib="#848072")
    shed_roof(x1, y0, ax1, ay1, 6.0, 1.0, along="x", col=IRON)
    window_row("x", ax1, ay1, 3.6, y0 + 0.4, ay1 - 0.4, 3, w=1.0, h=1.3)
    door("x", ax1, 6.2, w=1.1, h=2.1, colour="#4c5c58")
    mushroom_vent(10.4, 4.8, 7.0, r=0.4)
    # dust collector: cyclone on legs between the block and the stack, its duct going into the stack
    cm = mat("#7c8480", rough=0.6, metal=0.3, tex="metal")
    cx, cy = 6.2, 9.8
    for dx, dy in ((-0.7, -0.7), (0.7, -0.7), (-0.7, 0.7), (0.7, 0.7)):
        box(cx + dx - 0.08, cy + dy - 0.08, 0, cx + dx + 0.08, cy + dy + 0.08, 4.4, mat(RUST_D, metal=0.3, tex="metal"))
    cyl(cx, cy, 1.6, 4.2, 0.25, cm, n=16, r1=1.05)
    cyl(cx, cy, 4.2, 6.4, 1.05, cm, n=18)
    for z in (4.2, 5.3, 6.3):
        cyl(cx, cy, z, z + 0.12, 1.12, mat("#626a66", tex="flat"), n=18)
    round_duct((cx, cy, 6.4), (cx, cy, 7.6), 0.42, cm)
    round_duct((cx, cy, 7.4), (9.4, 9.4, 7.4), 0.42, cm)
    # dryer stack: OpenTTD's copper mine smoke (EV_COPPER_MINE_SMOKE) starts at tile point (6, 6), 43 px up; the lip sits on
    # that view ray, at (9.4, 9.4) and 20.3 m
    box(8.3, 8.3, 0, 10.6, 10.5, 2.8, mat("#9c6c50", tex="brick"))
    box(8.2, 8.2, 2.8, 10.7, 10.6, 3.0, mat(CONC_D, tex="panel"))
    stack(9.4, 9.4, 20.0, 0.95, 0.6, bands=False, m=mat("#96644c", tex="brick"))
    for z in (8.0, 13.5, 18.8):
        cyl(9.4, 9.4, z, z + 0.16, 0.9 - 0.35 * z / 20.0 + 0.06, mat("#4c4844", metal=0.4, tex="flat"), n=16)
    # belt to the heap
    belt_conveyor((12.0, ay1, 3.4), (12.0, 13.0, 4.6), w=1.0, load="#7c6c50", hood=False, m=mat("#8c7038", tex="metal"))
    limb((11.4, 11.4, 0), (11.6, 11.4, 4.2), 0.1, 0.1, mat(RUST_D, tex="metal"), n=6)
    limb((12.6, 11.4, 0), (12.4, 11.4, 4.2), 0.1, 0.1, mat(RUST_D, tex="metal"), n=6)
    ore_heap([(12.0, 13.0, 2.3), (11.2, 12.9, 1.6)], seed=3, green=45)


@kind
def copper_main(stage=3):
    """The main shaft, the only one of its kind in every layout: a brick shaft building, the skip tower sheeted up to the tipping
    floor and open lattice above, two big sheaves with the rope-changing beam over them, splayed back legs that stand astride the
    winder house, a star that is lit when the plan is met."""
    from models.industry_detail import railing, window_row, cat_ladder, mushroom_vent, door, downpipe, vent_unit
    from models.monuments import star
    st = mat("#74483a", rough=0.6, metal=0.2, tex="metal")
    x0, y0, x1, y1 = 1.6, 2.2, 9.4, 12.0
    if stage == 0:
        return pad(1.0, 1.4, 14.6, 13.4)
    if stage < 3:
        from models.bld import crane
        carcass(x0, y0, x1, y1, 6.8, 5, 4)
        lattice(3.6, 3.6, 7.2, 7.8, 5.2, 15.0, st, t=0.24, step=3.1)
        for y in (1.9, 9.5):
            box(14.3, y - 0.45, 0, 15.3, y + 0.45, 0.6, mat(CONC, tex="panel"))
        box(11.9, 4.0, 0, 15.4, 7.6, 1.6, mat("#9c7258", tex="brick"))
        for k in range(4):
            box(11.6 + 0.6 * k, 10.0, 0.0, 11.85 + 0.6 * k, 15.0, 0.3, st)
        crane(1.6, 1.4, 21.0, jib_dir="y", jib=8)
        return
    box(x0, y0, 0, x1, y1, 1.0, mat(CONC_D, tex="panel"))
    box(x0, y0, 1.0, x1, y1, 7.2, mat("#b08464", tex="brick"))
    box(x0 - 0.1, y0 - 0.1, 6.5, x1 + 0.1, y1 + 0.1, 6.85, mat("#c8c0ac", tex="panel"))
    flat_roof(x0, y0, x1, y1, 7.2)
    window_row("x", x1, y1, 1.8, y0 + 0.4, y1 - 0.4, 5, w=1.2, h=2.0)
    window_row("y", x1, y1, 1.8, x0 + 0.4, x1 - 2.6, 3, w=1.2, h=2.0)
    window_row("y", x1, y1, 4.6, x0 + 0.4, x1 - 0.4, 4, w=1.2, h=1.3)
    door("y", y1, x1 - 1.4, w=1.4, h=2.4, colour="#4c5c58")
    sign("ГЛАВНЫЙ СТВОЛ", "x", x1, y1, 3.0, 11.2, 4.6, h=1.05)
    mushroom_vent(3.2, 10.6, 7.3, r=0.45)
    vent_unit(6.6, 9.4, 8.8, 11.4, 7.3, h=1.2)
    # skip tower
    tx, ty, top = (3.6, 7.2), (3.6, 7.8), 24.0
    sheeted(tx[0] - 0.2, ty[0] - 0.2, tx[1] + 0.2, ty[1] + 0.2, 7.3, 14.6, col="#a6a496", rib="#86847a", pitch=0.6)
    box(tx[0] - 0.7, ty[0] - 0.7, 14.6, tx[1] + 0.7, ty[1] + 0.7, 14.95, st)
    window_row("x", tx[1] + 0.2, ty[1] + 0.2, 12.2, ty[0] + 0.3, ty[1] - 0.3, 3, w=0.9, h=1.2)
    window_row("y", tx[1] + 0.2, ty[1] + 0.2, 12.2, tx[0] + 0.3, tx[1] - 0.3, 2, w=0.9, h=1.2)
    railing((tx[0] - 0.6, ty[1] + 0.6), (tx[1] + 0.6, ty[1] + 0.6), 14.95)
    railing((tx[1] + 0.6, ty[0] - 0.6), (tx[1] + 0.6, ty[1] + 0.6), 14.95)
    headframe(tx, ty, 14.6, top, 14.9, st, t=0.24, step=3.1, leg=0.36, splay=1.7)
    railing((tx[0] - 0.4, ty[1] + 0.45), (tx[1] + 0.5, ty[1] + 0.45), top + 0.35)
    railing((tx[1] + 0.5, ty[0] - 0.45), (tx[1] + 0.5, ty[1] + 0.45), top + 0.35)
    cat_ladder("y", 6.4, ty[1], 15.0, top, cage=True)
    # sheaves
    wm = mat("#34322f", rough=0.5, metal=0.5, tex="metal")
    cx, r, cz = 5.5, 2.25, top + 2.9
    ys = (4.7, 6.7)
    for k, y in enumerate(ys):
        for s in (-0.5, 0.5):
            for dx in (-0.9, 0.9):
                limb((cx + dx, y + s, top + 0.3), (cx, y + s, cz), 0.1, 0.1, st, n=5)
        wheel((cx, y, cz), r, wm, plane="y", angle=0.2 + 0.3 * k, spokes=8, t=0.15)
    ropes(cx, cz, r, ys, (13.2, 4.3), 14.9)
    # the beam over the sheaves with its hoist, on two trestles
    zb = cz + r + 1.0
    for y in (ty[0] - 0.1, ty[1] + 0.1):
        for dx in (-1.7, 1.7):
            limb((cx + dx, y, top + 0.3), (cx + dx * 0.25, y, zb), 0.12, 0.1, st, n=5)
    box(cx - 0.2, ty[0] - 0.7, zb - 0.15, cx + 0.2, ty[1] + 0.9, zb + 0.25, st)
    star(cx + 0.3, (ty[0] + ty[1]) / 2, zb + 1.15, 1.0, mat("#b8382c", tex="flat"), face="x")
    limb((cx, 5.7, zb + 0.2), (cx, 5.7, zb + 1.0), 0.07, 0.07, st, n=5)
    # winder house between the legs
    box(11.9, 4.0, 0, 15.4, 7.6, 3.9, mat("#b08464", tex="brick"))
    flat_roof(11.9, 4.0, 15.4, 7.6, 3.9)
    box(12.6, 4.4, 4.0, 13.7, 7.0, 4.9, mat("#8c8a80", tex="panel"))                    # hood with the rope slots
    window_row("x", 15.4, 7.6, 1.2, 4.3, 7.3, 2, w=1.1, h=1.6)
    window_row("y", 15.4, 7.6, 1.2, 12.2, 13.8, 1, w=1.1, h=1.6)
    door("y", 7.6, 14.6, w=0.9, h=2.0, colour="#4c5c58")
    # spare sheave and a cable drum on the yard
    wheel((12.2, 11.6, 1.35), 1.3, mat("#6c4634", tex="metal"), plane="y", angle=0.1, spokes=6, t=0.12)
    dm = mat("#8c6c48", tex="wood")
    for y in (13.2, 14.3):
        limb((9.6, y, 0.85), (9.6, y + 0.12, 0.85), 0.85, 0.85, dm, n=20, smooth=False)
    limb((9.6, 13.3, 0.85), (9.6, 14.3, 0.85), 0.5, 0.5, mat("#3a3835", tex="metal"), n=16)


@kind
def copper_yard(stage=3):
    """The ore yard: two tipped heaps of ore, green with malachite, the loading bunker and a dump truck under way to it."""
    from models.industry_detail import hopper_bunker, belt_conveyor
    from models.industry_vehicles import put, belaz540
    if stage == 0:
        return pad(2.0, 1.2, 8.0, 6.6)
    if stage < 3:                                            # the bunker's columns and ring beams stand, gravel for the yard is tipped
        lattice(2.75, 1.95, 6.85, 5.65, 0, 5.6, mat(RUST_D, rough=0.7, metal=0.3, tex="metal"), t=0.15, step=2.8)
        box(2.0, 1.2, 0, 7.6, 6.4, 0.25, mat(RAW, tex="panel"))
        scaffold(2.6, 1.8, 7.0, 5.8, 5.0)
        loose_heap([(11.6, 10.6, 1.7), (10.2, 11.8, 1.3)], ("#8a867c", "#a09a8c", "#8c8678"), seed=4)
        for k in range(3):
            box(11.0 + 0.7 * k, 3.0, 0, 11.3 + 0.7 * k, 7.4, 0.3, mat("#7c7a6c", tex="metal"))
        return
    ore_heap([(5.2, 11.6, 3.5), (3.7, 9.6, 2.6), (7.4, 12.8, 2.2)], seed=5, green=80)
    hopper_bunker(2.6, 1.8, 7.0, 5.8, 4.6, 2.3, colour="#7c7a6c")
    belt_conveyor((8.4, 11.0, 0.6), (5.4, 5.4, 6.9), w=1.0, load="#7c6c50", hood=False, m=mat("#8c7038", tex="metal"))
    ore_heap([(12.2, 3.6, 2.3), (13.0, 5.2, 1.7)], seed=8, green=45)
    put(belaz540, 12.4, 11.2, 0.0, 90.0, scale=0.8, load="ore", col="#b8a068")
