"""Oil refinery (NPZ), oil wells (SK pumpjacks) and the offshore oil rig."""
import math
import bpy
import kit
from kit import box, cyl, cone, gable, mat, text, rod, limb, ball, mesh
from models.industry import (kind, gkind, beam, pipe, lattice, ribbon_windows, windows_on, gate, flat_roof, panel_wall,
                             stack, slogan, sign, fence, tank, construct, _rand, _speckle, TILE,
                             CONC, CONC_D, RAW, SILICATE, BRICK, RUST, RUST_D, STEEL, STEEL_D, ROOF, SHIFER,
                             RED, WHITE, YELLOW, CC, GLASS)
from models.bld import crane

SILVER = "#b4b4ac"         # aluminium-painted tanks and columns
PIPE = "#8c8c84"


def m_silver():
    return mat(SILVER, rough=0.45, metal=0.35, tex="metal")


def platform(x, y, r, z, m):
    """A round grating platform with a railing around a column."""
    cyl(x, y, z - 0.12, z, r + 0.9, m, n=16)
    for k in range(12):
        a = 2 * math.pi * k / 12
        px, py = x + (r + 0.85) * math.cos(a), y + (r + 0.85) * math.sin(a)
        box(px - 0.03, py - 0.03, z, px + 0.03, py + 0.03, z + 1.0, m)
    cyl(x, y, z + 0.95, z + 1.02, r + 0.88, m, n=16)
    cyl(x, y, z + 0.95, z + 1.03, r + 0.80, mat("#202020", tex="flat"), n=16)   # hollow look


def flame(x, y, z, s=1.0, lean=(0.25, 0.5)):
    """A gas flare burning in the wind: a pale root at the burner tip, an orange body of licking tongues
    bent downwind, red ragged ends torn off at the top. Colours are emitted at about 1.0, so they keep
    their hue (stronger emission clips to one flat yellow blob)."""
    def fm(c):
        return mat(c, emit=1.0, tex="flat")
    pale, yel, ora, red, dim = fm("#ffeeb0"), fm("#ffc850"), fm("#f89028"), fm("#d85a18"), fm("#9c3c18")
    heat = {pale.name: 1.45, yel.name: 1.2, ora.name: 1.0, red.name: 0.85, dim.name: 0.6}      # root white-hot, tips dull red
    lx, ly = lean

    def tongue(pts, r, cols):
        """A chain of tapering segments along pts, coloured from root to tip."""
        n = len(pts) - 1
        for i in range(n):
            t0, t1 = i / n, (i + 1) / n
            prof = lambda t: r * (0.55 + 1.7 * t * (1 - t) + 0.25 * (1 - t)) * (1 - t ** 3) + 0.02
            c = cols[min(len(cols) - 1, int(t0 * len(cols)))]
            kit.glow(limb(pts[i], pts[i + 1], prof(t0), prof(t1), c, n=7), "fire", heat[c.name],
                     axis=(0.15 * lx, 0.15 * ly, 1.0), wave=3.4 * s, noise=0.22, grain=0.8 * s)

    def path(h, wob, k, dx=0.0, dy=0.0, z0=0.0):
        out = []
        for i in range(8):
            t = i / 7
            w = wob * math.sin(k + t * 5.0) * t
            out.append((x + dx + (lx * t ** 1.5 * h + w) * s, y + dy + (ly * t ** 1.5 * h - w * 0.7) * s, z + (z0 + h * t) * s))
        return out
    # the far tongues are the red ones, the pale heart comes last and nearest to the camera
    tongue(path(4.6, 0.30, 0.4, dx=-0.25 * s, dy=-0.1 * s), 0.62 * s, (ora, ora, red, red, dim))
    tongue(path(3.5, 0.35, 2.2, dx=0.1 * s, dy=-0.3 * s), 0.55 * s, (yel, ora, ora, red))
    tongue(path(3.0, 0.28, 4.0, dx=0.15 * s, dy=0.25 * s), 0.52 * s, (yel, ora, ora, red))
    tongue(path(2.3, 0.12, 1.2, dx=0.35 * s, dy=0.3 * s), 0.42 * s, (pale, pale, yel, yel, ora))
    for (t, w, r) in ((1.12, 0.3, 0.16), (1.24, -0.1, 0.1)):                # torn-off licks
        kit.glow(limb((x + (lx * 4.6 * t + w) * s, y + (ly * 4.6 * t - w) * s, z + 4.5 * t * s),
                      (x + (lx * 5.0 * t + w) * s, y + (ly * 5.0 * t - w) * s, z + 4.95 * t * s), r * s, 0.02, red, n=5),
                 "fire", 0.85, wave=3.4 * s)


burn = flame            # ref_flare has a parameter of the same name


# ---------------------------------------------------------------- refinery

@kind
def ref_tank():
    """A big RVS crude tank: aluminium paint, a band in the industry colour, rust and a stair."""
    box(1.2, 1.2, 0, 14.8, 14.8, 0.5, mat(CONC_D, tex="panel"))          # bund floor
    for (a0, b0, a1, b1) in ((1.2, 1.2, 14.8, 1.5), (1.2, 14.5, 14.8, 14.8), (1.2, 1.2, 1.5, 14.8), (14.5, 1.2, 14.8, 14.8)):
        box(a0, b0, 0, a1, b1, 1.2, mat(CONC, tex="panel"))               # bund wall
    tank(8.0, 8.0, 6.0, 9.5, m=m_silver(), stripe=CC, z0=0.5)
    from models.industry_detail import tank_detail, pipe_rack_x, cat_ladder
    tank_detail(8.0, 8.0, 6.0, 9.5, z0=0.5)
    pipe((14.8, 4.0, 1.0), (10.0, 4.0, 1.0), 0.25, mat(PIPE, metal=0.4))
    for xx in (11.0, 13.5):
        box(xx - 0.08, 3.7, 0.5, xx + 0.08, 4.3, 0.75, mat(STEEL_D))
    # step-over stile on the bund wall
    for (a, b_) in ((14.2, 9.0), (15.2, 9.0)):
        box(a - 0.05, b_ - 0.5, 0, a + 0.05, b_ + 0.5, 1.6, mat(STEEL_D))


@kind
def ref_columns():
    """Two distillation columns with platforms and ladders, joined by vapour pipes."""
    sm = m_silver()
    gm = mat("#5c5c58", rough=0.5, metal=0.5, tex="metal")
    box(3.0, 3.0, 0, 13.0, 12.0, 0.5, mat(CONC_D, tex="panel"))
    for (cx, cy, r, h) in ((6.0, 6.0, 1.6, 26.0), (10.5, 9.5, 1.2, 20.0)):
        cyl(cx, cy, 0.5, h, r, sm, n=18)
        ball(cx, cy, h, r, sm, sz=0.6, n=14)
        for z in range(5, int(h), 5):
            platform(cx, cy, r, z, gm)
        cyl(cx, cy, h * 0.55, h * 0.55 + 0.5, r + 0.03, mat(CC), n=18)
        # ladder on the +X side
        box(cx + r + 0.05, cy - 0.25, 1.0, cx + r + 0.12, cy + 0.25, h - 0.5, mat(STEEL_D, tex="flat"))
    pm = mat(PIPE, metal=0.4)
    pipe((6.0, 6.0, 24.0), (10.5, 9.5, 18.0), 0.3, pm)
    pipe((10.5, 9.5, 3.0), (13.0, 9.5, 3.0), 0.3, pm)
    pipe((6.0, 6.0, 2.0), (6.0, 12.0, 2.0), 0.35, pm)


@kind
def ref_flare(flame=True):
    """The flare stack: a tall braced pipe with a burning flame on top."""
    st = mat(RUST, rough=0.6, metal=0.4, tex="metal")
    cx, cy, h = 7.5, 7.5, 28.0
    box(5.0, 5.0, 0, 10.0, 10.0, 0.6, mat(CONC_D, tex="panel"))
    lattice(cx - 1.2, cy - 1.2, cx + 1.2, cy + 1.2, 0.6, h * 0.7, st, t=0.1, step=2.4)
    cyl(cx, cy, 0.6, h, 0.35, mat("#7c7c74", metal=0.5), n=10)
    for k in range(int(h / 2.0)):           # red/white aviation paint
        if k > 6:
            cyl(cx, cy, k * 2.0, k * 2.0 + 2.0, 0.37, mat(RED if k % 2 else WHITE), n=10)
    cyl(cx, cy, h, h + 0.6, 0.5, mat(STEEL_D), n=10)
    # pilot gas line up the stack and the ladder with its platform under the burner head
    pipe((cx + 0.55, cy + 0.2, 0.6), (cx + 0.55, cy + 0.2, h - 0.4), 0.06, mat(YELLOW, metal=0.3))
    cyl(cx, cy, h * 0.7, h * 0.7 + 0.12, 1.7, mat("#4a4a46", metal=0.5, tex="metal"), n=12)
    cyl(cx, cy, h - 0.7, h - 0.55, 0.75, mat(STEEL_D), n=10)
    if flame:
        burn(cx, cy, h + 0.45, 1.0)


def stair_flight(x0, x1, ya, yb, za, zb, m, rail=True):
    """A steel stair along y between x0 and x1 (stringers, open treads, a handrail on the +X side)."""
    n = max(3, int(abs(zb - za) / 0.42))
    for xx in (x0, x1):
        rod(xx, ya, za, xx, yb, zb, 0.07, m)
    for k in range(n + 1):
        t = k / n
        yy, zz = ya + (yb - ya) * t, za + (zb - za) * t
        box(x0, yy - 0.14, zz - 0.03, x1, yy + 0.14, zz + 0.03, m)
    if rail:
        rm = mat(YELLOW, tex="flat")
        rod(x1, ya, za + 1.0, x1, yb, zb + 1.0, 0.035, rm)
        for k in range(4):
            t = k / 3
            yy, zz = ya + (yb - ya) * t, za + (zb - za) * t
            rod(x1, yy, zz, x1, yy, zz + 1.0, 0.03, rm)


def vessel(p0, p1, r, m, saddle=True):
    """A lying pressure vessel: dished heads, girth flanges, nozzles with flanges, saddles down to its deck."""
    from models.industry_detail import m_dark
    dk = m_dark()
    (xa, ya, z), (xb, yb, _) = p0, p1
    limb(p0, p1, r, r, m, n=18)
    along_x = abs(xb - xa) > abs(yb - ya)
    for (a, b_) in ((xa, ya), (xb, yb)):
        ball(a, b_, z, r, m, sx=0.45 if along_x else 1.0, sy=1.0 if along_x else 0.45, n=14)
    for t in (0.1, 0.5, 0.9):
        cx, cy = xa + (xb - xa) * t, ya + (yb - ya) * t
        d = (0.06, 0.0) if along_x else (0.0, 0.06)
        limb((cx - d[0], cy - d[1], z), (cx + d[0], cy + d[1], z), r + 0.07, r + 0.07, dk, n=18, smooth=False)
        if t != 0.5 and saddle:
            w = (0.15, r * 0.75) if along_x else (r * 0.75, 0.15)
            box(cx - w[0], cy - w[1], z - r - 0.45, cx + w[0], cy + w[1], z - r * 0.5, dk)
    for t in (0.3, 0.7):                                                # nozzles on top
        cx, cy = xa + (xb - xa) * t, ya + (yb - ya) * t
        cyl(cx, cy, z + r - 0.05, z + r + 0.45, 0.16, m, n=8)
        cyl(cx, cy, z + r + 0.4, z + r + 0.52, 0.28, dk, n=10)


@kind
def ref_unit():
    """Process unit in an open steel frame of three decks, each smaller than the one below so that its
    plant can be seen: feed drums and pumps at ground level, heat exchangers on the first deck, a reflux
    drum on the second, fin-fan coolers on the top; two tall vessels rise through the decks. Railings on
    every deck edge, zigzag stairs up the +X side, a pipe run with valves in front."""
    from models.industry_detail import railing, motor, m_dark, flange_z, flange_y, cat_ladder
    fr = mat("#6c5040", rough=0.6, metal=0.4, tex="metal")
    gm = mat("#6a6a64", rough=0.6, metal=0.4, tex="metal")
    dk, sm = m_dark(), m_silver()
    ins = mat("#a8a294", rough=0.6, metal=0.2, tex="metal")            # insulated cladding, duller than the silver
    pm = mat(PIPE, metal=0.4)
    red, blu, yel = mat("#8c3c30", metal=0.3, tex="metal"), mat("#4c6478", metal=0.3, tex="metal"), mat("#a8903c", metal=0.3, tex="metal")
    x0, y0, x1, y1 = 2.5, 1.0, 12.2, 15.0
    box(x0 - 0.3, y0 - 0.3, 0, 14.6, y1 + 0.3, 0.4, mat(CONC_D, tex="panel"))
    decks = ((5.6, x1, y1), (10.8, 9.8, 12.4), (15.6, 7.0, 9.4))      # level, +X edge, +Y edge
    # frame: H columns under each deck, edge beams, bracing in the end bays
    for k, (z, ex, ey) in enumerate(decks):
        zb = 0.4 if k == 0 else decks[k - 1][0]
        for xx in (x0 + 0.15, (x0 + ex) / 2, ex - 0.15):
            for yy in (y0 + 0.15, (y0 + ey) / 2, ey - 0.15):
                if (xx < ex - 1 and xx > x0 + 1) and (yy < ey - 1 and yy > y0 + 1):
                    continue
                box(xx - 0.15, yy - 0.15, zb, xx + 0.15, yy + 0.15, z - 0.35, fr)
        box(x0, y0, z - 0.12, ex, ey, z, gm)                                  # grating
        for (a, b_, c, d) in ((ex - 0.12, y0, ex, ey), (x0, ey - 0.12, ex - 0.12, ey)):
            box(a, b_, z - 0.5, c, d, z - 0.12, fr)                           # edge beams
        for u in range(1, int(ey - y0)):                                      # grating bearers read as lines
            box(x0 + 0.1, y0 + u - 0.03, z, ex - 0.1, y0 + u + 0.03, z + 0.015, dk)
        rod(ex - 0.12, y0 + 0.2, zb, ex - 0.12, (y0 + ey) / 2, z - 0.4, 0.07, fr)
        rod(ex - 0.12, (y0 + ey) / 2, zb, ex - 0.12, y0 + 0.2, z - 0.4, 0.07, fr)
        rod(x0 + 0.2, ey - 0.12, zb, (x0 + ex) / 2, ey - 0.12, z - 0.4, 0.07, fr)
        rod((x0 + ex) / 2, ey - 0.12, zb, x0 + 0.2, ey - 0.12, z - 0.4, 0.07, fr)
        railing((ex - 0.06, y0), (ex - 0.06, ey), z, h=1.05)
        railing((x0, ey - 0.06), (ex, ey - 0.06), z, h=1.05)
        railing((x0 + 0.06, y0), (x0 + 0.06, ey), z, h=1.05)
    # ground: two feed drums, pump sets with motors in front of them
    vessel((9.6, 2.6, 2.1), (9.6, 8.0, 2.1), 1.15, sm)
    for k in range(3):
        yy = 10.0 + k * 1.7
        box(9.0, yy - 0.5, 0.4, 11.8, yy + 0.5, 0.65, mat(CONC_D, tex="panel"))
        motor(9.8, yy, 0.65, axis="x", L=1.2, r=0.32)
        limb((10.9, yy, 1.1), (11.4, yy, 1.1), 0.42, 0.42, blu, n=12)         # pump volute
        pipe((11.15, yy, 1.4), (11.15, yy, 4.2), 0.13, pm)
    # first deck: two stacks of shell-and-tube exchangers, their headers
    for yy in (13.6,):
        for zz in (6.75, 8.1):
            vessel((4.2, yy, zz), (10.8, yy, zz), 0.55, ins, saddle=zz < 7)
    vessel((11.0, 2.4, 6.9), (11.0, 11.4, 6.9), 0.75, sm)
    pipe((11.0, 5.1, 8.0), (11.0, 5.1, 9.4), 0.16, pm)
    pipe((11.0, 5.1, 9.4), (8.6, 5.1, 9.4), 0.16, pm)
    pipe((11.0, 8.7, 8.0), (11.0, 8.7, 8.8), 0.16, red)
    pipe((11.0, 8.7, 8.8), (11.0, 13.6, 8.8), 0.16, red)
    # second deck: the reflux drum
    vessel((8.5, 2.2, 12.2), (8.5, 8.8, 12.2), 0.85, sm)
    pipe((8.5, 4.2, 13.5), (8.5, 4.2, 14.6), 0.16, pm)
    pipe((8.5, 4.2, 14.6), (6.0, 4.2, 14.6), 0.16, pm)
    # two vertical vessels through the decks, with a manway platform and rungs
    for (cx, cy, r, top) in ((4.4, 11.0, 0.95, 20.0), (7.9, 11.0, 0.75, 16.4)):
        cyl(cx, cy, 0.4, top, r, sm, n=16)
        ball(cx, cy, top, r, sm, sz=0.55, n=14)
        for z in (3.0, 8.6, 13.4, top - 0.5):
            flange_z(cx, cy, z, r + 0.08, dk, t=0.06)
        platform(cx, cy, r, top - 2.2, gm)
        cat_ladder("x", cx + r, cy, 10.8, top - 2.2, cage=False, w=0.4)
        cyl(cx, cy, top + r * 0.5, top + r * 0.5 + 0.7, 0.14, pm, n=8)
    pipe((4.4, 11.0, 20.9), (4.4, 8.0, 20.0), 0.2, pm)                        # overhead vapour line to the coolers
    pipe((4.4, 8.0, 20.0), (4.4, 7.0, 17.6), 0.2, pm)
    # top deck: a bank of three fin-fan coolers
    for k in range(3):
        ya = 1.4 + k * 2.35
        for (px, py) in ((3.0, ya + 0.1), (6.3, ya + 0.1), (3.0, ya + 1.9), (6.3, ya + 1.9)):
            box(px - 0.07, py - 0.07, 15.6, px + 0.07, py + 0.07, 16.7, fr)
        box(2.8, ya, 16.7, 6.5, ya + 2.1, 17.5, ins)
        box(6.5, ya + 0.1, 16.8, 6.58, ya + 2.0, 17.4, dk)                    # tube header
        cyl(4.65, ya + 1.05, 17.5, 17.85, 0.9, gm, n=18)
        cyl(4.65, ya + 1.05, 17.85, 17.87, 0.82, mat("#262626", tex="flat"), n=18)
        for a in (0.3, 0.3 + 2 * math.pi / 3, 0.3 + 4 * math.pi / 3):
            rod(4.65, ya + 1.05, 17.88, 4.65 + 0.76 * math.cos(a), ya + 1.05 + 0.76 * math.sin(a), 17.88, 0.08, ins)
    # zigzag stairs up the +X side: ground - first deck - second deck
    stair_flight(12.35, 13.25, 2.0, 7.6, 0.4, 3.0, fr)
    box(12.35, 7.6, 2.9, 14.3, 8.8, 3.0, gm)
    railing((14.3, 7.6), (14.3, 8.8), 3.0, h=1.0)
    stair_flight(13.35, 14.25, 7.6, 2.0, 3.0, 5.6, fr)
    box(12.2, 0.9, 5.5, 14.3, 2.0, 5.6, gm)
    railing((14.3, 0.9), (14.3, 2.0), 5.6, h=1.0)
    for (px, py, z) in ((14.2, 7.7, 2.9), (14.2, 8.7, 2.9), (14.2, 1.0, 5.5)):
        box(px - 0.08, py - 0.08, 0.4, px + 0.08, py + 0.08, z, fr)
    stair_flight(10.1, 10.8, 1.6, 9.0, 5.6, 10.8, fr)
    # pipe run along the +X side on brackets, colour-coded, with flanged valves
    for k, (z, r, m_) in enumerate(((3.6, 0.2, pm), (4.15, 0.15, red), (4.6, 0.15, yel))):
        pipe((x1 + 0.35, 9.2, z), (x1 + 0.35, y1 + 0.2, z), r, m_)
        flange_y(x1 + 0.35, 11.0 + k, z, r + 0.1, dk)
        cyl(x1 + 0.35, 12.0 + k * 0.8, z, z + 0.5, 0.05, dk, n=6)
        cyl(x1 + 0.35, 12.0 + k * 0.8, z + 0.5, z + 0.55, 0.22, mat(RED, tex="flat"), n=10)
        pipe((x1 + 0.35, 9.2, z), (x1 - 0.8, 9.2, z), r, m_)
    for yy in (10.2, 14.6):
        box(x1 + 0.27, yy - 0.06, 0.4, x1 + 0.43, yy + 0.06, 4.9, fr)
    # +Y side: risers with a control valve station
    for k, m_ in enumerate((pm, blu, pm)):
        xx = 5.0 + k * 0.7
        pipe((xx, y1 + 0.18, 0.4), (xx, y1 + 0.18, 5.0 - k * 0.5), 0.14, m_)
        cyl(xx, y1 + 0.18, 1.5, 1.9, 0.26, dk, n=10)
        ball(xx, y1 + 0.18, 2.25, 0.28, mat("#5e6e5a", tex="metal"), sz=0.6, n=10)


@kind
def ref_furnace():
    """Tube furnace (heater) in brick and steel with two stacks, and a sphere tank for gas."""
    x0, y0, x1, y1 = 1.0, 1.5, 9.5, 13.5
    fm = mat("#7c7468", rough=0.7, metal=0.3, tex="metal")
    box(x0, y0, 0, x1, y1, 1.0, mat(CONC_D, tex="panel"))
    box(x0 + 0.5, y0 + 0.5, 1.0, x1 - 0.5, y1 - 0.5, 11.0, fm)
    for k in range(6):                                 # vertical stiffeners
        u = y0 + 1.0 + k * 2.0
        box(x1 - 0.5, u - 0.1, 1.0, x1 - 0.3, u + 0.1, 11.0, mat(STEEL_D))
    box(x0 + 0.3, y0 + 0.3, 11.0, x1 - 0.3, y1 - 0.3, 12.6, mat(RUST_D, tex="metal"))
    for yy in (4.5, 10.5):
        stack(5.0, yy, 12.0, 0.7, 0.55, bands=False, z0=12.6, m=mat("#6c6c64", metal=0.4))
    for zz in (4.0, 8.0):                              # peep doors glowing
        for u in (3.5, 7.5, 11.5):
            kit.glow(box(x1 - 0.5, u - 0.25, zz, x1 - 0.45, u + 0.25, zz + 0.4, mat("#ff8030", emit=3.0, tex="flat")),
                     "fire", 0.95, axis=(0, 1, 1), wave=9.0)
            box(x1 - 0.45, u - 0.35, zz - 0.1, x1 - 0.4, u + 0.35, zz - 0.04, mat(STEEL_D))
    from models.industry_detail import railing, cat_ladder, m_dark, flange_z
    # burner level: the fuel-gas header and burner pipes along the floor, a platform with handrails at
    # each row of peep doors, a caged ladder, the convection section's header boxes on top
    pipe((x1 - 0.2, y0 + 1.0, 1.4), (x1 - 0.2, y1 - 1.0, 1.4), 0.15, mat("#9a8c40", metal=0.3, tex="metal"))
    for u in (2.5, 4.5, 6.5, 8.5, 10.5, 12.5):
        limb((x1 - 0.2, u, 1.4), (x1 - 0.55, u, 1.0), 0.07, 0.07, m_dark(), n=6)
    for zz in (3.6, 7.6):
        box(x1 - 0.5, y0 + 0.5, zz - 0.15, x1 + 0.6, y1 - 0.5, zz - 0.05, mat("#4a4a46", metal=0.5, tex="metal"))
        railing((x1 + 0.55, y0 + 0.5), (x1 + 0.55, y1 - 0.5), zz - 0.05)
    cat_ladder("x", x1 + 0.6, y0 + 0.9, 1.0, 7.6, cage=True)
    for u in (y0 + 1.3, y1 - 1.3):                                     # header boxes (return bends)
        box(x0 + 0.6, u - 0.6, 11.0, x1 - 0.6, u + 0.6, 12.9, mat("#6c645c", rough=0.6, metal=0.4, tex="metal"))
    for yy in (4.5, 10.5):
        flange_z(5.0, yy, 12.7, 0.95, m_dark())
    # gas sphere (Horton sphere) on legs, in front
    sx, sy = 12.5, 11.5
    for k in range(6):
        a = 2 * math.pi * k / 6
        box(sx + 2.3 * math.cos(a) - 0.1, sy + 2.3 * math.sin(a) - 0.1, 0, sx + 2.3 * math.cos(a) + 0.1, sy + 2.3 * math.sin(a) + 0.1, 4.2, mat(STEEL_D))
    ball(sx, sy, 4.6, 2.6, m_silver(), n=20)
    cyl(sx, sy, 4.4, 4.8, 2.64, mat(CC), n=20)
    pipe((x1 - 0.3, 3.0, 2.0), (15.5, 3.0, 2.0), 0.3, mat(PIPE, metal=0.4))
    pipe((x1 - 0.3, 3.6, 2.6), (15.5, 3.6, 2.6), 0.22, mat(PIPE, metal=0.4))


@kind
def ref_office():
    """Plant management: a two-storey block of white silicate brick, with its sign on the roof."""
    x0, y0, x1, y1 = 3.5, 1.5, 12.8, 13.8
    box(x0, y0, 0, x1, y1, 0.5, mat(CONC_D, tex="panel"))
    box(x0, y0, 0.5, x1, y1, 6.8, mat(SILICATE, tex="brick"))
    for z in (3.6,):
        box(x1, y0, z, x1 + 0.06, y1, z + 0.15, mat(CONC_D, tex="flat"))
        box(x0, y1, z, x1, y1 + 0.06, z + 0.15, mat(CONC_D, tex="flat"))
    windows_on("x", x0, y0, x1, y1, 1.4, 2, 3.1, w=1.4, h=1.5, pitch=2.0, frame=WHITE)
    windows_on("y", x0, y0, x1, y1, 1.4, 2, 3.1, w=1.4, h=1.5, pitch=2.0, frame=WHITE)
    flat_roof(x0, y0, x1, y1, 6.8)
    # the airports' offices are this same sprite (OpenTTD shares it), so the sign must fit both
    sign("ДИСПЕТЧЕРСКАЯ", "x", x1, y1, y0 + 1.2, y1 - 1.2, 7.35, h=1.35)
    for u in (y0 + 2.0, (y0 + y1) / 2, y1 - 2.0):                      # the sign's frame on the roof
        rod(x1 - 1.0, u, 6.95, x1 - 0.05, u, 8.5, 0.05, mat(STEEL_D))
        rod(x1 - 0.05, u, 6.8, x1 - 0.05, u, 8.6, 0.05, mat(STEEL_D))
    from models.industry_detail import mushroom_vent, roof_hatch, vent_unit, downpipe
    mushroom_vent(6.0, 4.5, 6.92, r=0.4)
    mushroom_vent(6.0, 10.5, 6.92, r=0.4)
    roof_hatch(9.5, 11.6, 6.92)
    vent_unit(7.4, 5.4, 9.6, 8.2, 6.92, h=0.8)
    downpipe("y", y1, x0 + 0.4, 0.5, 6.8)
    box(x1, 6.6, 0.5, x1 + 0.06, 8.2, 2.8, mat("#5c3c20"))
    box(x1, 6.2, 2.9, x1 + 1.5, 8.6, 3.1, mat(CONC, tex="panel"))
    # a lamp post at the door (two of these offices stand in every refinery: no flag)
    box(14.5, 3.0, 0, 14.62, 3.12, 6.4, mat(STEEL, metal=0.5))
    box(14.2, 3.0, 6.3, 15.3, 3.12, 6.42, mat(STEEL_D, metal=0.4))
    box(14.9, 2.9, 6.16, 15.4, 3.22, 6.34, mat("#d8d0b8", tex="flat"))


# ---------------------------------------------------------------- oil wells

PJ_PAINT = "#5c7084"       # blue-grey factory paint of the SK frame and beam
PJ_WEIGHT = "#8c3a2c"      # red-brown counterweights


def _prism_x(x0, x1, pts, m, name="prism"):
    """Extrude the (y, z) polygon pts between x0 and x1."""
    n = len(pts)
    verts = [(x0, y, z) for y, z in pts] + [(x1, y, z) for y, z in pts]
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(verts, faces, m, name)


@kind
def pumpjack(phase=0):
    """Soviet SK walking-beam pumpjack (stanok-kachalka) on a small fenced pad: the base frame on two
    concrete blocks, the four-legged samson post, the I-beam walking beam with the horse head over the
    well, the wire-rope bridle and polished rod into the wellhead (valves, flow line), at the back the
    gearbox with the two cranks and their counterweights, the pitman arms to the equalizer, the motor
    with the belt guard, the control cabinet. OpenTTD plays phases 0..5 forwards and back (ping-pong),
    so the cranks swing through half a turn: phase 0 = horse head down, 5 = up."""
    pm = mat(PJ_PAINT, rough=0.55, metal=0.4, tex="metal")
    dm = mat("#3c3c3a", rough=0.6, metal=0.5, tex="metal")
    wm = mat(PJ_WEIGHT, rough=0.6, metal=0.3, tex="metal")
    cm = mat(CONC_D, tex="panel")
    x = 7.0
    # foundation blocks and base frame (two I-beams with cross members)
    for xx in (5.7, 8.3):
        box(xx - 0.55, 2.2, 0, xx + 0.55, 11.6, 0.5, cm)
        box(xx - 0.2, 2.3, 0.5, xx + 0.2, 11.5, 0.85, pm)
    for yy in (2.6, 5.0, 7.4, 9.8, 11.2):
        box(5.6, yy - 0.12, 0.6, 8.4, yy + 0.12, 0.8, pm)
    # samson post: four legs to the saddle bearing
    py, pz = 8.0, 6.3
    for (lx, ly) in ((5.75, 6.6), (8.25, 6.6), (5.75, 9.6), (8.25, 9.6)):
        limb((lx, ly, 0.85), (x + (0.35 if lx > x else -0.35), py, pz - 0.35), 0.11, 0.09, pm, n=6, smooth=False)
    for zz in (2.6, 4.4):                                              # bracing
        f = (zz - 0.85) / (pz - 0.35 - 0.85)
        xa, xb = 5.75 + (x - 0.35 - 5.75) * f, 8.25 - (8.25 - x - 0.35) * f
        ya, yb = 6.6 + (py - 6.6) * f, 9.6 - (9.6 - py) * f
        rod(xb, ya, zz, xb, yb, zz, 0.05, pm)
        rod(xa, yb, zz, xb, yb, zz, 0.05, pm)
    box(x - 0.45, py - 0.35, pz - 0.45, x + 0.45, py + 0.35, pz - 0.1, dm)          # saddle bearing
    for k in range(5):                                                 # ladder up the post
        zz = 1.4 + k * 1.0
        f = (zz - 0.85) / (pz - 0.35 - 0.85)
        rod(8.25 - (8.25 - x - 0.35) * f + 0.05, 9.6 - (9.6 - py) * f - 0.35, zz,
            8.25 - (8.25 - x - 0.35) * f + 0.05, 9.6 - (9.6 - py) * f + 0.35, zz, 0.03, dm)
    # crank angle and beam tilt (rear end follows the crank pin)
    a = math.radians(-90 + 180 * phase / 5)
    Rc, L0, L1 = 1.15, 4.3, 4.3
    tilt = -math.asin(Rc * math.sin(a) / L0)          # > 0: horse head up
    ca, sa = math.cos(tilt), math.sin(tilt)

    def bp(u, v):                                     # beam point: u along the beam (+Y), v up from its axis
        return (py + u * ca - v * sa, pz + u * sa + v * ca)
    # walking beam: I-section, web and flanges
    for (v0, v1, w) in ((-0.45, 0.45, 0.08), (-0.45, -0.33, 0.28), (0.33, 0.45, 0.28)):
        pts = [bp(-L0 - 0.2, v0), bp(L1 - 0.6, v0), bp(L1 - 0.6, v1), bp(-L0 - 0.2, v1)]
        _prism_x(x - w, x + w, pts, pm, "walkbeam")
    # horse head: an arc centred on the pivot so the bridle hangs plumb
    R = L1 + 0.4
    arc = [(py + R * math.cos(tilt + t), pz + R * math.sin(tilt + t)) for t in [-0.26 + 0.52 * k / 8 for k in range(9)]]
    back = [bp(L1 - 1.5, 0.55), bp(L1 - 1.5, -0.55)]
    _prism_x(x - 0.32, x + 0.32, [arc[0]] + arc[1:] + back, pm, "horsehead")
    _prism_x(x - 0.34, x + 0.34, [(y, z) for y, z in [(py + (R + 0.06) * math.cos(tilt + t), pz + (R + 0.06) * math.sin(tilt + t))
                                                      for t in [-0.26 + 0.52 * k / 8 for k in range(9)]]] +
             list(reversed(arc)), dm, "headplate")
    # bridle: two wire ropes from the arc's front down to the carrier bar, polished rod into the well
    hy = py + R + 0.06
    zc = pz + R * tilt - 3.1                          # the rope rolls off the arc as the beam tilts
    rope = mat("#1c1c1c", tex="flat")
    for s in (-1, 1):
        rod(x + s * 0.2, hy, pz + R * tilt * 0.98, x + s * 0.2, hy, zc, 0.025, rope)
    box(x - 0.35, hy - 0.1, zc - 0.12, x + 0.35, hy + 0.1, zc, dm)                 # carrier bar
    rod(x, hy, zc, x, hy, 1.7, 0.04, mat("#d0d0c8", metal=0.8, tex="flat"))         # polished rod
    # wellhead: casing head, tee, stuffing box, two gate valves with hand wheels, the flow line
    vm = mat("#4c5c4c", rough=0.6, metal=0.4, tex="metal")
    cyl(x, hy, 0.0, 0.5, 0.42, dm, n=12)
    cyl(x, hy, 0.5, 0.62, 0.55, dm, n=12)
    cyl(x, hy, 0.62, 1.45, 0.2, vm, n=10)
    cyl(x, hy, 1.45, 1.75, 0.16, dm, n=8)
    limb((x, hy, 1.05), (x + 1.4, hy, 1.05), 0.12, 0.12, vm, n=8)
    for vx in (x + 0.55, x + 1.15):
        box(vx - 0.14, hy - 0.16, 0.9, vx + 0.14, hy + 0.16, 1.22, vm)
        cyl(vx, hy, 1.22, 1.5, 0.04, dm, n=6)
        cyl(vx, hy, 1.5, 1.54, 0.26, mat(RED, tex="flat"), n=12)
    limb((x + 1.4, hy, 1.05), (x + 1.6, hy, 0.4), 0.11, 0.11, vm, n=8)
    limb((x + 1.6, hy, 0.4), (15.6, hy, 0.4), 0.11, 0.11, vm, n=8)               # flow line to the manifold
    for xx in (10.0, 13.0):
        box(xx - 0.12, hy - 0.2, 0, xx + 0.12, hy + 0.2, 0.3, cm)
    # gearbox on its pedestal, cranks, counterweights, pitman arms to the equalizer
    gy, gz = 4.3, 2.35
    box(x - 0.75, gy - 0.9, 0.85, x + 0.75, gy + 0.9, 1.4, pm)
    box(x - 0.55, gy - 0.75, 1.4, x + 0.55, gy + 0.75, 2.75, mat("#4c5c6c", rough=0.5, metal=0.5, tex="metal"))
    limb((x - 1.25, gy, gz), (x + 1.25, gy, gz), 0.13, 0.13, dm, n=8)          # output shaft
    pin = (gy + Rc * math.cos(a), gz + Rc * math.sin(a))
    rear = bp(-L0, -0.45)
    box(x - 1.2, rear[0] - 0.12, rear[1] - 0.25, x + 1.2, rear[0] + 0.12, rear[1], dm)   # equalizer
    for s in (-1, 1):
        ox = x + s * 1.05
        cw = (gy - 0.95 * math.cos(a), gz - 0.95 * math.sin(a))
        # crank arm: a tapered plate from the counterweight end through the shaft to the pin
        limb((ox, cw[0], cw[1]), (ox, pin[0], pin[1]), 0.2, 0.12, dm, n=6, smooth=False)
        # two counterweight blocks on the arm, opposite the pin
        for d in (0.65, 1.2):
            c = (gy - d * math.cos(a), gz - d * math.sin(a))
            u = (-math.sin(a), math.cos(a))
            pts = [(c[0] + u[0] * 0.55 - math.cos(a) * 0.24, c[1] + u[1] * 0.55 - math.sin(a) * 0.24),
                   (c[0] + u[0] * 0.55 + math.cos(a) * 0.24, c[1] + u[1] * 0.55 + math.sin(a) * 0.24),
                   (c[0] - u[0] * 0.55 + math.cos(a) * 0.24, c[1] - u[1] * 0.55 + math.sin(a) * 0.24),
                   (c[0] - u[0] * 0.55 - math.cos(a) * 0.24, c[1] - u[1] * 0.55 - math.sin(a) * 0.24)]
            _prism_x(ox + s * 0.05 - 0.13, ox + s * 0.05 + 0.13, pts, wm, "counterweight")
        limb((ox + s * 0.12, pin[0], pin[1]), (ox + s * 0.12, pin[0], pin[1]), 0.12, 0.12, dm, n=6)
        # pitman arm up to the equalizer end
        limb((ox + s * 0.18, pin[0], pin[1]), (x + s * 1.15, rear[0], rear[1] - 0.15), 0.08, 0.07, pm, n=6, smooth=False)
    # motor on its slide base behind the gearbox, V-belt guard on the visible side, the brake
    box(x - 0.6, 2.3, 0.85, x + 0.6, 3.1, 1.0, dm)
    limb((x - 0.45, 2.7, 1.5), (x + 0.5, 2.7, 1.5), 0.45, 0.45, mat("#4c6c54", rough=0.5, metal=0.4), n=12)
    box(x + 0.55, 2.3, 1.0, x + 0.75, gy + 0.3, 2.3, mat(YELLOW, tex="metal"))
    box(x + 0.76, 2.4, 1.6, x + 0.78, gy + 0.2, 1.75, mat("#202020", tex="flat"))
    rod(x - 0.9, 3.2, 0.9, x - 0.9, 3.4, 2.4, 0.04, mat(RED, tex="flat"))         # brake lever
    # control cabinet with the cable to the motor; a little danger sign
    box(10.8, 2.7, 0, 12.0, 3.5, 1.9, mat("#8c9488", rough=0.6, metal=0.3, tex="metal"))
    box(12.0, 2.85, 0.3, 12.02, 3.35, 1.7, mat("#6c746c", tex="flat"))
    box(11.15, 3.5, 1.1, 11.65, 3.52, 1.6, mat(YELLOW, tex="flat"))
    rod(10.8, 3.1, 0.15, x + 0.6, 2.7, 0.15, 0.04, rope)
    # pipe-rail fence round the pad, gate gap at the front for the service lorry
    fm = mat("#8c8c84", rough=0.5, metal=0.5, tex="metal")
    X0, Y0, X1, Y1 = 2.6, 2.0, 14.6, 14.8

    def run(p, q):
        (ax, ay), (bx, by) = p, q
        L = math.hypot(bx - ax, by - ay)
        n = max(1, int(L / 2.0 + 0.5))
        for i in range(n + 1):
            t = i / n
            cx_, cy_ = ax + (bx - ax) * t, ay + (by - ay) * t
            box(cx_ - 0.05, cy_ - 0.05, 0, cx_ + 0.05, cy_ + 0.05, 1.15, fm)
        for zz in (0.55, 1.1):
            rod(ax, ay, zz, bx, by, zz, 0.035, fm)
    run((X0, Y0), (X1, Y0))
    run((X0, Y0), (X0, Y1))
    run((X1, Y0), (X1, 9.0))
    run((X1, 12.4), (X1, Y1))
    run((X0, Y1), (X1, Y1))


# ---------------------------------------------------------------- oil rig (3 tiles along y)

@kind
def oil_rig(stage=3):
    """Offshore platform: a deck on lattice legs over three tiles (y 0..48): helideck, living quarters
    with lifeboats, the drilling derrick, a crane and a flare boom. Built with part=(0, n)."""
    lm = mat("#c8a030", rough=0.6, metal=0.3, tex="metal")         # yellow legs
    rm = mat(RUST, rough=0.6, metal=0.4, tex="metal")
    deck_z = 9.0
    x0, x1, y0, y1 = 2.0, 14.0, 2.0, 46.0
    legs = [(x, y) for x in (3.0, 13.0) for y in (4.0, 20.0, 28.0, 44.0)]
    leg_top = deck_z if stage >= 1 else 4.0
    for (lx, ly) in legs:
        cyl(lx, ly, 0.0, leg_top, 0.75, lm, n=12)
        cyl(lx, ly, 0.0, 0.6, 0.9, mat("#4c4030", tex="roof"), n=12)            # weed and rust at the waterline
    if stage == 0:
        return
    # bracing between legs
    for x in (3.0, 13.0):
        for (ya, yb) in ((4.0, 20.0), (28.0, 44.0)):
            rod(x, ya, 1.0, x, yb, deck_z - 0.5, 0.12, lm)
            rod(x, yb, 1.0, x, ya, deck_z - 0.5, 0.12, lm)
    box(x0, y0, deck_z, x1, y1, deck_z + 1.2, mat("#7c7c74", rough=0.6, metal=0.4, tex="metal"))   # deck girders
    box(x0, y0, deck_z + 1.2, x1, y1, deck_z + 1.3, mat("#6c6c64", tex="roof"))
    if stage < 3:
        before = set(bpy.data.objects)
        crane(7.0, 24.0, 12.0 - 1.3, jib=8)                         # it stands on the deck
        for o in bpy.data.objects:
            if o not in before:
                o.location.z += deck_z + 1.3
        box(4.0, 26.0, deck_z + 1.3, 12.0, 36.0, deck_z + 4.0, mat(RAW, tex="panel"))
        return
    # railing round the deck
    for (a, b, c, d) in ((x1, y0, x1 + 0.05, y1), (x0, y1, x1, y1 + 0.05)):
        box(a, b, deck_z + 2.2, c, d, deck_z + 2.28, mat(YELLOW, tex="flat"))
    # tile 0: helideck on a frame, raised and overhanging at the -Y end
    hz = deck_z + 6.0
    lattice(4.0, 3.0, 12.0, 11.0, deck_z + 1.3, hz, rm, t=0.12, step=2.4)
    cyl(8.0, 7.0, hz, hz + 0.3, 6.2, mat("#5c5c58", tex="roof"), n=8)
    cyl(8.0, 7.0, hz + 0.3, hz + 0.32, 5.6, mat(YELLOW, tex="flat"), n=24)
    cyl(8.0, 7.0, hz + 0.32, hz + 0.34, 5.2, mat("#5c5c58", tex="roof"), n=24)
    for (a, b, c, d) in ((6.3, 5.8, 9.7, 6.3), (6.3, 7.7, 9.7, 8.2), (7.75, 5.8, 8.25, 8.2)):
        box(a, b, hz + 0.34, c, d, hz + 0.36, mat(WHITE, tex="flat"))
    for a in (0.0, 0.5, 1.0, 1.5):                                             # four flashing lamps on the deck's edge
        kit.blinker(8.0 + 5.9 * math.cos(a * math.pi), 7.0 + 5.9 * math.sin(a * math.pi), hz + 0.5, 0.3, "lamp0")
    # tile 1: living quarters, three storeys of white modules, lifeboats on the +X side
    qx0, qx1, qy0, qy1 = 3.0, 12.0, 17.0, 30.0
    box(qx0, qy0, deck_z + 1.3, qx1, qy1, deck_z + 10.3, mat("#d0ccc0", tex="panel"))
    for k in range(3):
        z = deck_z + 1.3 + k * 3.0
        windows_on("x", qx0, qy0, qx1, qy1, z + 1.0, 1, 3, w=0.9, h=1.0, pitch=1.6)
        windows_on("y", qx0, qy0, qx1, qy1, z + 1.0, 1, 3, w=0.9, h=1.0, pitch=1.6)
        box(qx1, qy0, z + 2.85, qx1 + 0.06, qy1, z + 3.0, mat("#8c8c84", tex="flat"))
    flat_roof(qx0, qy0, qx1, qy1, deck_z + 10.3)
    from models.industry_detail import (glazing, vent_unit, mushroom_vent, railing, cat_ladder, door as sdoor,
                                        crane_cab, m_dark)
    # radio room / control bridge on the roof: glazed all round, a door to the roof, HVAC beside it
    crane_cab(5.0, 20.0, 9.0, 24.0, deck_z + 10.42, h=2.2, colour="#d0ccc0")
    vent_unit(4.0, 26.6, 7.0, 29.0, deck_z + 10.42, h=1.0)
    mushroom_vent(10.6, 19.0, deck_z + 10.42, r=0.4)
    # external stair towers with landings on the +X face, doors per storey
    for k in range(3):
        z = deck_z + 1.3 + k * 3.0
        sdoor("x", qx1, 29.3, z=z, w=0.8, h=2.0, colour="#8c8478", canopy=False, lamp=True)
        box(qx1, 28.7, z - 0.1, qx1 + 1.2, 29.95, z, m_dark())
        railing((qx1 + 1.2, 28.7), (qx1 + 1.2, 29.95), z, h=0.9, m=m_dark())
    cat_ladder("x", qx1 + 1.2, 29.0, deck_z + 1.3, deck_z + 10.3, cage=False, m=m_dark())
    for y in (19.0, 24.5):                                                     # orange lifeboats
        limb((qx1 + 1.0, y, deck_z + 3.5), (qx1 + 1.0, y + 4.0, deck_z + 3.5), 0.9, 0.9, mat("#e07020"), n=12)
        ball(qx1 + 1.0, y, deck_z + 3.5, 0.9, mat("#e07020"), sy=0.5, n=12)
        ball(qx1 + 1.0, y + 4.0, deck_z + 3.5, 0.9, mat("#e07020"), sy=0.5, n=12)
        box(qx1 + 0.45, y + 1.0, deck_z + 4.25, qx1 + 1.55, y + 3.0, deck_z + 4.55, mat(WHITE, tex="flat"))   # canopy hatch
        for yy in (y + 0.5, y + 3.5):                                          # davits
            box(qx1 + 0.2, yy - 0.1, deck_z + 1.3, qx1 + 0.4, yy + 0.1, deck_z + 5.2, mat(STEEL_D))
            rod(qx1 + 0.3, yy, deck_z + 5.2, qx1 + 1.0, yy, deck_z + 4.4, 0.06, mat(STEEL_D))
    # the name on a board of its own along the roof edge: over the windows it could not be read
    slogan("КАСПИЙ", "x", qx1 + 0.1, qy1, 17.6, 27.4, deck_z + 10.45, h=2.3)
    for u in (18.0, 21.0, 24.0, 27.0):
        rod(qx1 - 1.4, u, deck_z + 10.4, qx1 + 0.05, u, deck_z + 12.4, 0.06, mat(STEEL_D))
        box(qx1, u - 0.06, deck_z + 9.6, qx1 + 0.1, u + 0.06, deck_z + 12.7, mat(STEEL_D))
    # radio mast on the quarters
    lattice(8.0, 26.0, 9.0, 27.0, deck_z + 10.3, deck_z + 18.0, mat("#c0c0b8", metal=0.4, tex="flat"), t=0.05, step=1.5)
    kit.blinker(8.7, 26.7, deck_z + 17.4, 0.3, "red_a")
    # tile 2: the drilling derrick over the moon pool, pipe rack, crane, flare boom
    dx0, dx1, dy0, dy1 = 5.0, 11.0, 35.0, 41.0
    box(dx0 - 1.0, dy0 - 1.0, deck_z + 1.3, dx1 + 1.0, dy1 + 1.0, deck_z + 4.5, mat("#c8c4b8", tex="panel"))   # drill floor
    dz = deck_z + 4.5
    top = dz + 22.0
    for (cx, cy) in ((dx0, dy0), (dx1, dy0), (dx0, dy1), (dx1, dy1)):
        limb((cx, cy, dz), ((dx0 + dx1) / 2 + (cx - (dx0 + dx1) / 2) * 0.25, (dy0 + dy1) / 2 + (cy - (dy0 + dy1) / 2) * 0.25, top), 0.26, 0.18, mat(RED, metal=0.3), n=6, smooth=False)
    mx, my = (dx0 + dx1) / 2, (dy0 + dy1) / 2
    prev = None
    for k in range(0, 10):
        t = k / 9
        z = dz + (top - dz) * t
        s_ = 1 - 0.75 * t
        hx, hy = (dx1 - dx0) / 2 * s_, (dy1 - dy0) / 2 * s_
        dm_ = mat(WHITE if k % 2 else RED, metal=0.3)
        for (a, b, c, d) in ((mx - hx, my - hy, mx + hx, my - hy), (mx + hx, my - hy, mx + hx, my + hy),
                             (mx + hx, my + hy, mx - hx, my + hy), (mx - hx, my + hy, mx - hx, my - hy)):
            rod(a, b, z, c, d, z, 0.09, dm_)
        if prev:
            pz, phx, phy = prev
            # X bracing on the two visible faces (+X and +Y)
            rod(mx + phx, my - phy, pz, mx + hx, my + hy, z, 0.06, dm_)
            rod(mx + phx, my + phy, pz, mx + hx, my - hy, z, 0.06, dm_)
            rod(mx - phx, my + phy, pz, mx + hx, my + hy, z, 0.06, dm_)
            rod(mx + phx, my + phy, pz, mx - hx, my + hy, z, 0.06, dm_)
        prev = (z, hx, hy)
    box((dx0 + dx1) / 2 - 1.0, (dy0 + dy1) / 2 - 1.0, top, (dx0 + dx1) / 2 + 1.0, (dy0 + dy1) / 2 + 1.0, top + 1.2, mat(RED))
    kit.blinker(mx, my, top + 1.5, 0.35, "red_b")                              # obstruction lights: derrick, crane jib
    kit.blinker(15.5, 46.0, deck_z + 19.0, 0.3, "red_a")
    # pipe rack
    for k in range(6):
        limb((3.5, 43.0 + k * 0.0, deck_z + 1.6 + k * 0.3), (12.5, 43.0, deck_z + 1.6 + k * 0.3), 0.15, 0.15, mat(RUST_D, metal=0.4), n=6)
    # pedestal crane on the +X edge
    cyl(13.0, 33.0, deck_z + 1.3, deck_z + 6.0, 0.8, lm, n=10)
    box(12.0, 32.0, deck_z + 6.0, 14.0, 34.5, deck_z + 8.0, lm)
    lattice(13.6, 34.0, 14.4, 34.8, deck_z + 7.0, deck_z + 7.8, lm, faces="")
    rod(13.5, 33.5, deck_z + 7.0, 15.5, 46.0, deck_z + 19.0, 0.2, lm)
    # flare boom sticking out over the water at the far +Y end
    # (a braced boom, the gas line on it, the burner head with its wind shield, the flame)
    fz0, fz1 = deck_z + 2.0, deck_z + 8.6
    for (ax_, bz) in ((-0.45, 0.0), (0.45, 0.0), (0.0, 0.8)):
        rod(4.0 + ax_, 44.0, fz0 + bz, 4.0 + ax_ * 0.35, 47.3, fz1 + bz * 0.35, 0.07, rm)
    for k in range(7):
        t0, t1 = k / 7, (k + 1) / 7
        ya, yb, za, zb = 44.0 + 3.3 * t0, 44.0 + 3.3 * t1, fz0 + 6.6 * t0, fz0 + 6.6 * t1
        w0, w1 = 0.45 * (1 - 0.65 * t0), 0.45 * (1 - 0.65 * t1)
        rod(4.0 + w0, ya, za, 4.0, yb, zb + 0.8 * (1 - 0.65 * t1), 0.04, rm)
        rod(4.0 - w0, ya, za, 4.0 + w1, yb, zb, 0.04, rm)
    pipe((4.0, 44.0, fz0 + 0.3), (4.0, 47.3, fz1 + 0.25), 0.11, mat(PIPE, metal=0.4))
    cyl(4.0, 47.35, fz1 + 0.1, fz1 + 0.8, 0.28, mat(STEEL_D), n=10, r1=0.36)
    flame(4.0, 47.35, fz1 + 0.75, 0.62, lean=(0.45, -0.25))
