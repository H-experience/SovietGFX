"""Power station (GRES): hyperbolic cooling towers, the main building with a banded chimney, the
control block and the open switchyard."""
import math
from kit import box, cyl, cone, gable, mat, text, rod, limb, ball
from models.industry import (kind, beam, pipe, lattice, ribbon_windows, windows_on, gate, flat_roof, panel_wall,
                             stack, sign, fence, hyperboloid, TILE,
                             CONC, CONC_D, RAW, SILICATE, BRICK, RUST, RUST_D, STEEL, STEEL_D, ROOF, SHIFER,
                             RED, WHITE)


@kind
def cooling_tower(stage=3):
    """A hyperbolic concrete cooling tower on its ring of raking legs, rain-streaked, open at the top: one looks down the far
    inner wall. Building it: 0 the basin with the first legs, 1 the shell rising ring by ring under its climbing formwork."""
    cx, cy = 8.0, 8.0
    shell = mat("#a6a49c", tex="panel")
    h = 25.0
    if stage < 3:
        return _tower_site(cx, cy, h, stage)
    # basin rim and the ring of slanted legs that carries the shell
    cyl(cx, cy, 0, 0.8, 7.2, mat(CONC_D, tex="panel"), n=32)
    cyl(cx, cy, 0.8, 0.82, 6.9, mat("#3c4448", rough=0.2, tex="flat"), n=32)        # water in the basin
    legs = 20
    lm = mat(CONC, tex="panel")
    for k in range(legs):
        a0 = 2 * math.pi * k / legs
        a1 = a0 + 2 * math.pi / legs * 0.9
        r = 6.55
        limb((cx + r * math.cos(a0), cy + r * math.sin(a0), 0.8), (cx + r * math.cos(a1), cy + r * math.sin(a1), 2.6), 0.16, 0.16, lm, n=4, smooth=False)
        limb((cx + r * math.cos(a1), cy + r * math.sin(a1), 0.8), (cx + r * math.cos(a0), cy + r * math.sin(a0), 2.6), 0.16, 0.16, lm, n=4, smooth=False)
    # the shell from 2.6 m up
    ob, rad = hyperboloid(cx, cy, 6.6, 4.5, 5.0, h - 2.6, (h - 2.6) * 0.74, shell, n=40, z0=2.6)
    # streaks: darker vertical bands down from the rim on the visible side
    sm = mat("#7c7a74", tex="flat")
    for a in (0.15, 0.5, 0.8, 1.15, 1.45, 1.75):
        z0 = 9.0 + 6.0 * ((a * 7) % 1)
        n = 10
        for i in range(n):
            zz0 = z0 + (h - 0.3 - z0) * i / n
            zz1 = z0 + (h - 0.3 - z0) * (i + 1) / n
            r0, r1 = rad(zz0 - 2.6) + 0.04, rad(zz1 - 2.6) + 0.04
            limb((cx + r0 * math.cos(a), cy + r0 * math.sin(a), zz0), (cx + r1 * math.cos(a), cy + r1 * math.sin(a), zz1),
                 0.22, 0.22, sm, n=4, smooth=False)
    # access ladder cage on the +X side
    a = 0.05
    for i in range(12):
        zz0, zz1 = 2.6 + (h - 2.6) * i / 12, 2.6 + (h - 2.6) * (i + 1) / 12
        r0, r1 = rad(zz0 - 2.6) + 0.15, rad(zz1 - 2.6) + 0.15
        limb((cx + r0 * math.cos(a), cy + r0 * math.sin(a), zz0), (cx + r1 * math.cos(a), cy + r1 * math.sin(a), zz1),
             0.06, 0.06, mat(STEEL_D, tex="flat"), n=4, smooth=False)
    # aviation lights on the rim
    for a in (0.6, 2.2):
        ball(cx + 5.0 * math.cos(a), cy + 5.0 * math.sin(a), h + 0.2, 0.2, mat(RED, emit=1.0, tex="flat"), n=6)


def _tower_site(cx, cy, h, stage):
    raw, rust = mat(RAW, tex="panel"), mat(RUST, rough=0.6, tex="flat")
    ring = lambda r, k, n: (cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n))
    cyl(cx, cy, 0, 0.8 if stage else 0.5, 7.2, raw, n=32)
    cyl(cx, cy, 0.5, 0.82 if stage else 0.52, 6.6, mat("#6c6250", tex="roof"), n=32)
    legs = 20
    for k in range(legs if stage else 11):                         # the raking legs, first on the far side
        a, b = ring(6.55, k + 8, legs), ring(6.55, k + 8.9, legs)
        limb((*a, 0.5), (*b, 2.6), 0.16, 0.16, raw, n=4, smooth=False)
        limb((*b, 0.5), (*a, 2.6), 0.16, 0.16, raw, n=4, smooth=False)
    if stage == 0:
        for k in range(legs):
            x, y = ring(6.9, k, legs)
            rod(x, y, 0.5, x, y, 1.7, 0.05, rust)
        for k in range(3):                                         # bundles of reinforcement on the slab
            for j in range(4):
                rod(5.0 + 0.16 * j, 5.6 + 1.6 * k, 0.6, 9.4 + 0.16 * j, 5.6 + 1.6 * k, 0.6, 0.06, rust)
        return
    H1 = 12.0
    # the lower part of the finished shell
    f0 = lambda z: 4.5 + (6.6 - 4.5) * (1 - z / ((h - 2.6) * 0.74)) ** 1.7
    from models.industry import mesh
    n, m = 40, 10
    for s, c in ((1.0, "#a6a49c"), (0.95, "#6a6862")):
        vs = [(cx + f0(H1 * i / m) * s * math.cos(2 * math.pi * j / n), cy + f0(H1 * i / m) * s * math.sin(2 * math.pi * j / n), 2.6 + H1 * i / m)
              for i in range(m + 1) for j in range(n)]
        o = mesh(vs, [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m) for j in range(n)], mat(c, tex="panel"), "shell")
        for p in o.data.polygons:
            p.use_smooth = True
    top, r = 2.6 + H1, f0(H1)
    for k in range(n):                                             # starter bars, then the climbing formwork with its platforms
        x, y = ring(r * 0.975, k, n)
        rod(x, y, top - 0.2, x, y, top + 1.3, 0.045, rust)
    st, wd = mat("#c09a3c", rough=0.6, metal=0.2, tex="metal"), mat("#9a7a50", tex="wood")
    for k in range(20):
        a, b = 2 * math.pi * k / 20, 2 * math.pi * (k + 1) / 20
        P = lambda q, a_, z: (cx + q * math.cos(a_), cy + q * math.sin(a_), z)
        for z in (top - 1.7, top - 0.1):
            mesh([P(r + 0.05, a, z), P(r + 1.0, a, z), P(r + 1.0, b, z), P(r + 0.05, b, z)], [(0, 1, 2, 3)], wd, "deck")
            rod(*P(r + 1.0, a, z + 0.95), *P(r + 1.0, b, z + 0.95), 0.05, st)
        rod(*P(r + 1.0, a, top - 1.7), *P(r + 1.0, a, top + 0.85), 0.06, st)
        rod(*P(r + 1.0, a, top - 1.7), *P(f0(H1 - 3.2), a, top - 3.2), 0.05, st)
    lattice(cx - 0.6, cy - 0.6, cx + 0.6, cy + 0.6, 0.8, 21.0, st, t=0.09, step=1.8)      # the hoist mast in the middle, two booms over the wall
    for a in (0.35, 0.35 + math.pi):
        e = (cx + 6.0 * math.cos(a), cy + 6.0 * math.sin(a), 20.0)
        limb((cx, cy, 20.0), e, 0.13, 0.1, st, n=4, smooth=False)
        rod(cx, cy, 22.6, *e, 0.05, st)
        rod(*e, e[0], e[1], 16.2, 0.03, mat("#222222", tex="flat"))
    rod(cx, cy, 21.0, cx, cy, 22.7, 0.09, st)


CHIMNEY_H = 54.0           # GRES stacks tower over the cooling towers (25 m); effects.py starts the plume here


@kind
def main_building():
    """Boiler house and turbine hall of a GRES unit: big windowless panel halls with high strips of
    glazing, the flue duct, and the banded chimney, more than twice as tall as the cooling towers."""
    stack(3.5, 5.0, CHIMNEY_H, 2.3, 1.35)
    pm = mat("#7c7c74", rough=0.5, metal=0.4, tex="metal")
    # boiler house: the tallest block, at the back
    bx0, by0, bx1, by1 = 1.0, 2.5, 9.0, 13.5
    panel_wall(bx0, by0, bx1, by1, 0, 22.0, wall="#9a9892", ph=1.8, pw=5.5)
    ribbon_windows("x", bx0, by0, bx1, by1, 18.6, 2.2, u0=3.0, u1=13.0)
    ribbon_windows("y", bx0, by0, bx1, by1, 18.6, 2.2, u0=1.6, u1=8.4)
    flat_roof(bx0, by0, bx1, by1, 22.0)
    # turbine hall in front (+X): long and plain, a single high band of glazing under the roof,
    # pilasters of the crane-girder columns, a big roller gate for the turbine sets
    tx0, tx1 = bx1, 15.6
    panel_wall(tx0, by0, tx1, by1, 0, 15.0, wall="#a6a49e", ph=1.5, pw=6.0)
    ribbon_windows("x", tx0, by0, tx1, by1, 11.6, 2.0, u0=3.0, u1=13.0, pitch=1.2)
    ribbon_windows("y", tx0, by0, tx1, by1, 11.6, 2.0, u0=9.6, u1=15.0, pitch=1.2)
    for u in (2.8, 6.4, 10.0, 13.4):
        box(tx1, u - 0.3, 0, tx1 + 0.22, u + 0.3, 15.0, mat("#96948e", tex="panel"))
    gate("x", tx1, by1, 8.2, 0, 3.6, 5.6)
    flat_roof(tx0, by0, tx1, by1, 15.0)
    from models.industry_detail import (mushroom_vent, skylight_strip, round_duct, flange_z, cat_ladder, railing,
                                        roof_hatch, m_paint, m_dark, hbeam, downpipe)
    skylight_strip(10.4, 4.0, 14.6, 5.6, 15.12, along="x")                  # turbine hall roof lights
    skylight_strip(10.4, 9.6, 14.6, 11.2, 15.12, along="x")
    for (vx, vy) in ((11.4, 7.6), (13.8, 7.6)):
        mushroom_vent(vx, vy, 15.12, r=0.5)
    roof_hatch(14.2, 12.6, 15.12)
    for u in (3.6, 12.6):
        downpipe("x", tx1 + 0.22, u, 0.0, 15.0)
    # chimney: concrete collar where it passes the boiler house roof
    cyl(3.5, 5.0, 22.0, 23.0, 2.3 - (2.3 - 1.35) * 22.0 / CHIMNEY_H + 0.35, mat(CONC_D, tex="panel"), n=20)
    # the flue: from the boiler's breeching hood on the roof, a round insulated duct with flange rings
    # rises on a steel trestle and enters the chimney through an expansion joint
    fm = m_paint("#7a7670")
    box(5.6, 7.4, 22.12, 8.2, 11.4, 23.4, fm)                                 # breeching hood
    for yy in (8.0, 9.0, 10.0, 10.8):
        box(8.2, yy - 0.05, 22.12, 8.26, yy + 0.05, 23.4, m_dark())
    cyl(6.9, 9.4, 23.4, 24.6, 1.05, fm, n=16)                                 # riser stub
    flange_z(6.9, 9.4, 24.6, 1.15, m_dark())
    p0, p1 = (6.9, 9.4, 25.6), (4.9, 6.4, 25.6)
    round_duct(p0, p1, 1.0, fm, rib=0.9)
    from kit import ball as _ball
    _ball(6.9, 9.4, 24.9, 1.02, fm, n=14)                                      # elbow
    limb((4.9, 6.4, 25.6), (4.3, 5.6, 25.6), 1.15, 1.15, mat("#3c3a38", rough=0.8, tex="roof"), n=16)   # expansion joint
    hbeam(6.5, 8.2, 22.12, 6.8, 8.5, 24.6, m_dark())                           # trestle legs
    hbeam(5.3, 6.9, 22.12, 5.6, 7.2, 24.6, m_dark())
    railing((5.0, 11.6), (8.6, 11.6), 22.12)
    cat_ladder("x", bx1, 4.2, 15.12, 22.0, cage=True)
    # deaerator on the bay roof between the halls: a lying vessel with dished heads on saddles, the
    # deaeration column on top, nozzles and a safety valve, a service platform with a railing
    dm = mat("#8c8a84", rough=0.5, metal=0.4, tex="metal")
    dx_, dz = bx1 + 0.9, 16.3
    limb((dx_, 4.4, dz), (dx_, 11.6, dz), 0.85, 0.85, dm, n=18)
    _ball(dx_, 4.4, dz, 0.85, dm, sy=0.45, n=14)
    _ball(dx_, 11.6, dz, 0.85, dm, sy=0.45, n=14)
    for yy in (5.2, 8.0, 10.8):
        box(dx_ - 0.7, yy - 0.2, 15.12, dx_ + 0.7, yy + 0.2, dz - 0.5, m_dark())         # saddles
        limb((dx_, yy - 0.06, dz), (dx_, yy + 0.06, dz), 0.9, 0.9, m_dark(), n=18, smooth=False)  # girth seams
    cyl(dx_, 9.2, dz + 0.6, dz + 2.8, 0.55, dm, n=14)                                       # deaeration column
    _ball(dx_, 9.2, dz + 2.8, 0.55, dm, sz=0.5, n=12)
    flange_z(dx_, 9.2, dz + 1.7, 0.62, m_dark())
    cyl(dx_ + 0.2, 6.0, dz + 0.7, dz + 1.5, 0.12, m_dark(), n=8)                              # safety valve
    cyl(dx_ + 0.2, 6.0, dz + 1.5, dz + 1.7, 0.2, mat(RED, tex="flat"), n=8)
    for yy in (4.9, 11.1):                                                                 # nozzles
        limb((dx_ + 0.6, yy, dz), (dx_ + 1.2, yy, dz), 0.14, 0.14, m_dark(), n=8)
        flange_x = __import__("models.industry_detail", fromlist=["flange_x"]).flange_x
        flange_x(dx_ + 1.2, yy, dz, 0.24, m_dark(), t=0.05)
    railing((dx_ + 1.3, 4.0), (dx_ + 1.3, 12.0), 15.12)
    # feed-water and steam pipes along the +Y wall on brackets, with flanges
    for k, z in enumerate((3.0, 3.8)):
        pipe((bx0, by1 + 0.4 + k * 0.5, z), (tx1, by1 + 0.4 + k * 0.5, z), 0.22, pm)
        xx = bx0 + 1.5
        while xx < tx1:
            box(xx - 0.06, by1, z - 0.35, xx + 0.06, by1 + 0.4 + k * 0.5 + 0.1, z - 0.22, m_dark())
            limb((xx + 1.0, by1 + 0.4 + k * 0.5, z), (xx + 1.1, by1 + 0.4 + k * 0.5, z), 0.3, 0.3, m_dark(), n=10, smooth=False)
            xx += 3.0


@kind
def control_block():
    """Main control room block (BShchU): two storeys of panels with a glass band, its sign,
    a coal bunker with a conveyor gallery behind."""
    x0, y0, x1, y1 = 1.5, 1.0, 14.5, 14.5
    # conveyor bunker at the back (-X side, raised)
    from models.industry_detail import (glazing, vent_unit, mushroom_vent, roof_hatch, cat_ladder, belt_conveyor,
                                        downpipe, door as sdoor, louvre)
    # coal bunker bay at the back: corrugated sheeting on a steel frame, a strip of glazing, the belt
    # conveyor arriving from the coal yard, a louvred vent and roof extractors
    box(x0, y0, 0, 6.0, 9.0, 10.0, mat(SHIFER, tex="roof"))
    k = y0 + 0.3
    while k < 9.0:                                                         # corrugation on +X
        box(6.0, k - 0.04, 0.6, 6.05, k + 0.04, 10.0, mat("#7c7c74", tex="flat"))
        k += 0.3
    for yy in (y0 + 0.1, 5.0, 8.9):                                         # frame columns
        box(6.0, yy - 0.15, 0, 6.2, yy + 0.15, 10.0, mat(STEEL_D, metal=0.4, tex="metal"))
    glazing("x", x0, y0, 6.05, 9.0, 7.6, 1.2, y0 + 0.6, 4.6, pitch=1.0, rows=1)
    box(x0 - 0.1, y0 - 0.1, 10.0, 6.1, 9.1, 10.3, mat(ROOF, tex="roof"))
    mushroom_vent(3.0, 3.5, 10.3, r=0.4)
    mushroom_vent(3.0, 7.0, 10.3, r=0.4)
    belt_conveyor((3.5, -0.2, 6.6), (3.5, 2.6, 8.4), w=1.4, load="#202022")
    louvre("x", 6.05, 5.6, 8.2, 2.0, 4.0)
    # control block in front
    cx0 = 6.0
    panel_wall(cx0, y0, x1, y1, 0, 7.6, wall="#b4b0a8", ph=1.25, pw=4.0)
    ribbon_windows("x", cx0, y0, x1, y1, 4.6, 2.0, u0=2.0, u1=13.6)
    ribbon_windows("y", cx0, y0, x1, y1, 4.6, 2.0, u0=6.8, u1=13.6)
    windows_on("x", cx0, y0, x1, y1, 1.2, 1, 3, w=1.4, h=1.6, pitch=2.6, u0=2.0, u1=9.0)
    flat_roof(cx0, y0, x1, y1, 7.6)
    box(x1, 10.4, 0, x1 + 0.06, 12.4, 2.6, mat("#5c3c20"))
    box(x1, 10.0, 2.8, x1 + 1.6, 12.8, 3.05, mat(CONC, tex="panel"))
    sign("БЛОЧНЫЙ ЩИТ УПРАВЛЕНИЯ", "y", 0, y1, 6.6, 14.0, 3.0, h=0.95)
    sign("СТОЙ! НАПРЯЖЕНИЕ", "x", x1, y1, 2.6, 7.2, 3.55, h=0.7, bg="#d8d4c8", fg="#9c2c24")
    vent_unit(8.0, 3.0, 10.6, 5.6, 7.72, h=1.2)
    mushroom_vent(12.4, 8.6, 7.72, r=0.45)
    roof_hatch(9.0, 11.6, 7.72)
    downpipe("x", x1, y0 + 0.4, 0.0, 7.6)


def insulator_string(x, y, z, n=5, m=None):
    m = m or mat("#7c5c3c", rough=0.3, tex="flat")          # brown porcelain
    for k in range(n):
        cyl(x, y, z - 0.25 * (k + 1), z - 0.25 * k - 0.08, 0.18, m, n=8)


@kind
def switchyard():
    """Open 220 kV switchyard: two transformers with radiators and bushings, lattice portals with
    insulator strings and wires, gravel and a fence."""
    box(0.6, 0.6, 0, 15.4, 15.4, 0.06, mat("#7c7a72", tex="roof"))          # gravel bed
    st = mat("#8c8c88", rough=0.5, metal=0.5, tex="metal")
    # two portals running along x at y = 3 and y = 13
    for yy in (3.0, 13.0):
        for xx in (2.0, 14.0):
            lattice(xx - 0.4, yy - 0.4, xx + 0.4, yy + 0.4, 0, 12.0, st, t=0.08, step=2.0)
        lattice(2.0 - 0.4, yy - 0.35, 14.0 + 0.4, yy + 0.35, 11.2, 12.0, st, t=0.07, step=0.8, faces="yY")
        for xx in (5.0, 8.0, 11.0):
            insulator_string(xx, yy, 11.2)
    # wires between the portals
    wm = mat("#2c2c2c", tex="flat")
    for xx in (5.0, 8.0, 11.0):
        rod(xx, 3.0, 9.9, xx, 13.0, 9.9, 0.03, wm)
    # transformers
    for (tx, ty) in ((5.5, 8.0), (11.0, 8.0)):
        tm = mat("#5c605c", rough=0.6, metal=0.3, tex="metal")
        box(tx - 1.4, ty - 2.0, 0, tx + 1.4, ty + 2.0, 0.5, mat(CONC_D, tex="panel"))
        box(tx - 1.2, ty - 1.6, 0.5, tx + 1.2, ty + 1.6, 3.6, tm)
        for k in range(6):                                   # radiator fins on the +X side
            yy = ty - 1.4 + k * 0.55
            box(tx + 1.2, yy, 0.8, tx + 1.9, yy + 0.18, 3.2, tm)
        cyl(tx - 0.6, ty, 3.6, 4.4, 0.45, tm, n=12)          # conservator
        limb((tx - 0.6, ty - 1.3, 4.6), (tx - 0.6, ty + 1.3, 4.6), 0.4, 0.4, tm, n=10)
        for (bx, by) in ((tx + 0.4, ty - 0.9), (tx + 0.4, ty), (tx + 0.4, ty + 0.9)):
            cyl(bx, by, 3.6, 5.6, 0.16, mat("#8c5c3c", rough=0.3, tex="flat"), n=8)
            rod(bx, by, 5.6, bx, by + (13.0 - by) * 0.0 + 0.01, 9.9, 0.02, wm)
    # fence along the visible edges
    fm = mat("#6c6c68", metal=0.4, tex="flat")
    for k in range(9):
        u = 0.8 + k * 1.8
        box(15.2, u - 0.04, 0, 15.3, u + 0.04, 2.0, fm)
        box(u - 0.04, 15.2, 0, u + 0.04, 15.3, 2.0, fm)
    box(15.22, 0.8, 1.9, 15.28, 15.3, 1.96, fm)
    box(0.8, 15.22, 1.9, 15.3, 15.28, 1.96, fm)
    # danger sign
    box(15.3, 7.4, 1.0, 15.34, 8.4, 1.7, mat("#d8d0b0", tex="flat"))
