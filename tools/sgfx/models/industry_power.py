"""Power station (GRES): hyperbolic cooling towers, the main building with a banded chimney, the
control block and the open switchyard."""
import math
from kit import box, cyl, cone, gable, mat, text, rod, limb, ball
from models.industry import (kind, beam, pipe, lattice, ribbon_windows, windows_on, gate, flat_roof, panel_wall,
                             stack, slogan, fence, hyperboloid, TILE,
                             CONC, CONC_D, RAW, SILICATE, BRICK, RUST, RUST_D, STEEL, STEEL_D, ROOF, SHIFER,
                             RED, WHITE)
from models.monuments import star


@kind
def cooling_tower():
    """A hyperbolic concrete cooling tower on its ring of raking legs, rain-streaked, with a dark rim."""
    cx, cy = 8.0, 8.0
    shell = mat("#a6a49c", tex="panel")
    h = 25.0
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
    for (vx, vy) in ((11.5, 5.0), (11.5, 9.0), (14.0, 7.0)):                 # roof aerators
        box(vx - 0.7, vy - 0.7, 15.0, vx + 0.7, vy + 0.7, 16.0, mat(SHIFER, tex="roof"))
    # flue duct from the boiler house roof to the chimney
    beam((5.0, 7.5, 22.0), (3.8, 5.4, 24.5), 2.4, 2.4, mat(RUST_D, rough=0.7, metal=0.3, tex="metal"))
    # deaerator tanks on the bay between the halls, pipes along the +Y wall
    limb((bx1 + 0.6, 4.0, 16.4), (bx1 + 0.6, 12.0, 16.4), 0.9, 0.9, mat("#8c8a84", rough=0.5, metal=0.4, tex="metal"), n=14)
    for k, z in enumerate((3.0, 3.8)):
        pipe((bx0, by1 + 0.4 + k * 0.5, z), (tx1, by1 + 0.4 + k * 0.5, z), 0.22, pm)


@kind
def control_block():
    """Main control room block (BShchU): two storeys of panels with a glass band, a slogan,
    a coal bunker with a conveyor gallery behind."""
    x0, y0, x1, y1 = 1.5, 1.0, 14.5, 14.5
    # conveyor bunker at the back (-X side, raised)
    box(x0, y0, 0, 6.0, 9.0, 10.0, mat(SHIFER, tex="roof"))
    box(x0, y0, 10.0, 6.0, 9.0, 10.3, mat(ROOF, tex="roof"))
    beam((3.5, 0.0, 6.0), (3.5, 3.5, 9.6), 2.2, 2.0, mat(SHIFER, tex="roof"))
    # control block in front
    cx0 = 6.0
    panel_wall(cx0, y0, x1, y1, 0, 7.6, wall="#b4b0a8", ph=1.25, pw=4.0)
    ribbon_windows("x", cx0, y0, x1, y1, 4.6, 2.0, u0=2.0, u1=13.6)
    ribbon_windows("y", cx0, y0, x1, y1, 4.6, 2.0, u0=6.8, u1=13.6)
    windows_on("x", cx0, y0, x1, y1, 1.2, 1, 3, w=1.4, h=1.6, pitch=2.6, u0=2.0, u1=9.0)
    flat_roof(cx0, y0, x1, y1, 7.6)
    box(x1, 10.4, 0, x1 + 0.06, 12.4, 2.6, mat("#5c3c20"))
    box(x1, 10.0, 2.8, x1 + 1.6, 12.8, 3.05, mat(CONC, tex="panel"))
    slogan("ЭЛЕКТРИФИКАЦИЯ ВСЕЙ СТРАНЫ", "y", 0, y1, 6.4, 14.2, 8.0, h=1.2)
    star(x1 + 0.07, 6.0, 2.6, 0.8, mat(RED, tex="flat"), face="x")
    for (vx, vy) in ((9.0, 4.0), (12.0, 8.0)):
        box(vx - 0.5, vy - 0.5, 7.6, vx + 0.5, vy + 0.5, 8.6, mat(STEEL, metal=0.4))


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
