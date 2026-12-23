"""Objects: the Soviet TV transmitter mast, the lighthouse, and the company headquarters (a ministry-like
HQ in five sizes, 2 x 2 tiles: N = part (0, 0), W = (1, 0), E = (0, 1), S = (1, 1))."""
import math
from kit import box, cyl, cone, gable, hip, mat, text, rod, limb, ball, mesh
from models.industry import (kind, gkind, beam, pipe, lattice, ribbon_windows, windows_on, gate, flat_roof, panel_wall,
                             slogan, fence, _rand, _speckle, TILE, CONC, CONC_D, RAW, SILICATE, STEEL, STEEL_D, ROOF,
                             RED, WHITE, CC, GLASS)
from models.monuments import star

TRIM = "#ece4d0"
STONE = "#c0b4a4"


@kind
def transmitter():
    """TV transmitter: a guyed lattice mast in red and white bands with antenna platforms and red
    obstruction lights, a concrete equipment hut at its foot. Origin at the tile point (7, 7)."""
    cx, cy, h = 8.0, 8.0, 33.0
    w = 1.15
    for k in range(int(h / 3.0)):
        z0, z1 = k * 3.0, (k + 1) * 3.0
        m = mat(RED if k % 2 else WHITE, rough=0.5, metal=0.4)
        lattice(cx - w, cy - w, cx + w, cy + w, z0, z1, m, t=0.07, step=3.0)
    for z in (12.0, 21.0, 29.0):                                   # antenna platforms
        box(cx - 1.6, cy - 1.6, z, cx + 1.6, cy + 1.6, z + 0.15, mat(STEEL_D, metal=0.5))
        for (ax, ay) in ((cx + 1.6, cy), (cx, cy + 1.6), (cx - 1.6, cy), (cx, cy - 1.6)):
            box(ax - 0.25, ay - 0.25, z + 0.15, ax + 0.25, ay + 0.25, z + 1.4, mat("#c8c4bc", metal=0.3))
    cyl(cx, cy, h, h + 6.0, 0.25, mat(WHITE, metal=0.4), n=8)        # top antenna
    for z in (h + 6.0, 21.5, 12.5):
        ball(cx, cy, z + 0.2, 0.3, mat("#ff2010", emit=4.0, tex="flat"), n=8)
    # guy wires to the tile corners
    gm = mat("#3c3c3c", tex="flat")
    for (gx, gy) in ((0.6, 0.6), (15.4, 0.6), (0.6, 15.4), (15.4, 15.4)):
        rod(cx, cy, 24.0, gx, gy, 0.3, 0.04, gm)
        box(gx - 0.4, gy - 0.4, 0, gx + 0.4, gy + 0.4, 0.4, mat(CONC_D, tex="panel"))
    # equipment hut
    box(10.5, 2.0, 0, 14.5, 6.0, 3.0, mat(SILICATE, tex="brick"))
    flat_roof(10.5, 2.0, 14.5, 6.0, 3.0, parapet=0.3)
    from models.industry_detail import door as sdoor, louvre, window_row, mushroom_vent, m_dark
    sdoor("x", 14.5, 4.6, w=1.0, h=2.1, colour="#5c6058")
    louvre("x", 14.5, 2.5, 3.6, 1.4, 2.4)
    louvre("y", 6.0, 11.2, 12.4, 1.4, 2.4)
    window_row("y", 14.5, 6.0, 1.2, 12.6, 14.2, 1, w=0.9, h=1.0)
    mushroom_vent(12.0, 3.4, 3.1, r=0.3)
    # cable bridge from the hut to the mast foot, and the feeder cables up the mast
    box(9.0, 3.8, 2.2, 10.5, 4.2, 2.3, m_dark())
    for xx in (9.3, 10.2):
        box(xx - 0.05, 3.95, 0, xx + 0.05, 4.05, 2.2, m_dark())
    rod(cx + 0.3, cy - 0.3, 0.5, cx + 0.3, cy - 0.3, 29.0, 0.06, mat("#1c1c1c", tex="flat"))


@kind
def lighthouse():
    """Soviet lighthouse (mayak): a round concrete tower in white with red bands, an iron gallery,
    the lantern with a lit lens, and the keeper's hut. Origin at the tile point (4, 4)."""
    cx, cy, h = 7.5, 7.5, 20.0
    for k in range(5):
        z0, z1 = k * h / 5, (k + 1) * h / 5
        r0, r1 = 2.4 - 0.9 * k / 5, 2.4 - 0.9 * (k + 1) / 5
        cyl(cx, cy, z0, z1, r0, mat(RED if k % 2 else WHITE, tex="plaster"), n=18, r1=r1)
    for z in (5.0, 10.5, 15.5):                                       # small windows on the visible side
        box(cx + 2.0 - z * 0.04, cy - 0.25, z, cx + 2.1 - z * 0.04, cy + 0.25, z + 0.9, mat("#2c3040", tex="flat"))
    cyl(cx, cy, h, h + 0.3, 2.3, mat(STEEL_D, metal=0.5), n=18)       # gallery
    for k in range(16):
        a = 2 * math.pi * k / 16
        box(cx + 2.2 * math.cos(a) - 0.03, cy + 2.2 * math.sin(a) - 0.03, h + 0.3, cx + 2.2 * math.cos(a) + 0.03, cy + 2.2 * math.sin(a) + 0.03, h + 1.3, mat(STEEL_D))
    cyl(cx, cy, h + 1.25, h + 1.33, 2.22, mat(STEEL_D), n=18)
    cyl(cx, cy, h + 0.3, h + 2.6, 1.1, mat("#ffe8a0", emit=3.0, tex="flat"), n=14)   # lantern
    for k in range(6):
        a = 2 * math.pi * k / 6
        box(cx + 1.12 * math.cos(a) - 0.05, cy + 1.12 * math.sin(a) - 0.05, h + 0.3, cx + 1.12 * math.cos(a) + 0.05, cy + 1.12 * math.sin(a) + 0.05, h + 2.6, mat(STEEL_D))
    cone(cx, cy, h + 2.6, h + 3.8, 1.35, mat(RED, metal=0.3), n=14)
    cyl(cx, cy, h + 3.8, h + 4.4, 0.08, mat(STEEL_D), n=6)
    # keeper's hut
    box(10.0, 9.5, 0, 14.5, 13.5, 2.8, mat(WHITE, tex="plaster"))
    gable(10.0, 9.5, 14.5, 13.5, 2.8, 1.4, mat("#6c6c64", tex="roof"), along="x", over=0.3)
    windows_on("x", 10.0, 9.5, 14.5, 13.5, 1.0, 1, 3, w=0.9, h=1.1, pitch=2.0)
    from models.industry_detail import door as sdoor, window_row
    sdoor("y", 13.5, 13.4, w=0.9, h=2.0, colour="#5c4c38", canopy=False)
    window_row("y", 14.5, 13.5, 1.0, 10.4, 12.2, 1, w=0.9, h=1.1)
    cyl(11.0, 11.5, 3.4, 4.6, 0.25, mat("#8c4c3c", tex="brick"), n=8)


# ---------------------------------------------------------------- company headquarters

def hq_size(size):
    """(floors, footprint of the main block in the 32 x 32 m area) per HQ size 0..4."""
    return size


@gkind
def hq_ground(size=0):
    """The HQ's plaza over its 2 x 2 tiles: granite paving, lawns with clipped bushes, a fountain on the
    forecourt (south tile), the company's flags; for the tiny and small HQ the low building itself."""
    z = 0.002
    box(-1.0, -1.0, 0, 33.0, 33.0, z, mat("#9c9890", tex="panel"))
    jm = mat("#7c7a74", tex="flat")
    for k in range(1, 16):
        c = k * 2.0
        box(c - 0.03, -1.0, z, c + 0.03, 33.0, z + 0.0005, jm)
        box(-1.0, c - 0.03, z, 33.0, c + 0.03, z + 0.0005, jm)
    # lawns along the outer edges
    gm = mat("#4c6c2c", tex="roof")
    box(29.0, 1.0, 0, 31.5, 31.0, z + 0.001, gm)
    box(1.0, 29.0, 0, 29.0, 31.5, z + 0.001, gm)          # stops at the other lawn: coplanar overlap shades black
    for u in (3.0, 7.0, 11.0, 20.0, 24.0, 28.0):
        ball(30.2, u, 0.6, 0.7, mat("#3c5c24", tex="roof"), sz=0.8, n=8)
        ball(u, 30.2, 0.6, 0.7, mat("#3c5c24", tex="roof"), sz=0.8, n=8)
    # forecourt: fountain and flagpoles on the south tile
    cyl(24.0, 24.0, 0, 0.6, 2.6, mat(STONE, tex="plaster"), n=20)
    cyl(24.0, 24.0, 0.55, 0.62, 2.3, mat("#4c5c64", rough=0.1, tex="flat"), n=20)
    cyl(24.0, 24.0, 0.6, 1.6, 0.3, mat(STONE, tex="plaster"), n=10)
    for k in range(3):
        fx, fy = 18.5 + k * 2.6, 28.0
        box(fx, fy, 0, fx + 0.1, fy + 0.1, 5.0, mat(STEEL, metal=0.5))
        box(fx + 0.1, fy, 4.0, fx + 1.4, fy + 0.06, 4.9, mat(CC if k != 1 else RED, tex="flat"))
    if size == 0:
        _pavilion(4.0, 4.0, 15.0, 15.0)
        _volga(18.0, 6.0)
    elif size == 1:
        _pavilion(3.0, 3.0, 27.0, 14.5, wings=True)
        _volga(18.0, 18.0)
        _volga(18.0, 21.5)


def _volga(x, y):
    """A black GAZ-24 Volga, parked along x."""
    m = mat("#1c1c1c", rough=0.3, metal=0.5, tex="metal")
    box(x - 2.4, y - 0.9, 0.3, x + 2.4, y + 0.9, 1.0, m)
    box(x - 1.0, y - 0.8, 1.0, x + 0.9, y + 0.8, 1.45, mat("#3c4050", rough=0.12, metal=0.35, tex="metal"))
    for (wx, wy) in ((x - 1.5, y - 0.9), (x + 1.5, y - 0.9), (x - 1.5, y + 0.9), (x + 1.5, y + 0.9)):
        limb((wx, wy - 0.1, 0.32), (wx, wy + 0.1, 0.32), 0.32, 0.32, mat("#101010"), n=8)


def _pavilion(x0, y0, x1, y1, wings=False):
    """A one-storey modernist office pavilion (fits into the ground sprites of the tiny and small HQ)."""
    box(x0, y0, 0, x1, y1, 0.4, mat(STONE, tex="panel"))
    box(x0 + 0.3, y0 + 0.3, 0.4, x1 - 0.3, y1 - 0.3, 3.4, mat("#d8d4c8", tex="panel"))
    ribbon_windows("x", x0 + 0.3, y0 + 0.3, x1 - 0.3, y1 - 0.3, 1.0, 1.9, pitch=1.4)
    ribbon_windows("y", x0 + 0.3, y0 + 0.3, x1 - 0.3, y1 - 0.3, 1.0, 1.9, pitch=1.4)
    box(x0, y0, 3.4, x1, y1, 3.8, mat(CC, tex="flat"))                       # company-colour fascia
    box(x0 + 0.2, y0 + 0.2, 3.8, x1 - 0.2, y1 - 0.2, 3.9, mat(ROOF, tex="roof"))
    box(x1, (y0 + y1) / 2 - 1.5, 0.4, x1 + 2.0, (y0 + y1) / 2 + 1.5, 0.5, mat(STONE, tex="panel"))
    box(x1, (y0 + y1) / 2 - 1.8, 3.0, x1 + 2.2, (y0 + y1) / 2 + 1.8, 3.3, mat(CONC, tex="panel"))


def _ministry(size):
    """The building of the medium, large and huge HQ: an L of office blocks over the N, W and E tiles,
    open to the forecourt on the S tile."""
    floors, fh = {2: 4, 3: 9, 4: 11}[size], 3.2
    top = 0.8 + floors * fh
    stone = mat("#c8bcac" if size == 4 else "#b8b4aa", tex="plaster" if size == 4 else "panel")
    # wing along y over the N and E tiles, wing along x over the N and W tiles
    wings = ((2.0, 2.0, 14.0, 30.0), (14.0, 2.0, 30.0, 14.0))
    for (x0, y0, x1, y1) in wings:
        box(x0, y0, 0, x1, y1, 0.8, mat("#8c8478", tex="panel"))
        box(x0, y0, 0.8, x1, y1, top, stone)
        for k in range(floors):
            z = 0.8 + k * fh
            windows_on("x", x0, y0, x1, y1, z + 0.9, 1, fh, w=1.3, h=1.6, pitch=2.0, glass="#3c4050")
            windows_on("y", x0, y0, x1, y1, z + 0.9, 1, fh, w=1.3, h=1.6, pitch=2.0, glass="#3c4050")
        if size == 4:
            for u in range(4, 30, 4):                                       # pilasters
                if x1 > 20:
                    box(u - 0.25, y1, 0.8, u + 0.25, y1 + 0.2, top - 1.0, mat(TRIM, tex="plaster"))
                if y1 > 20:
                    box(x1, u - 0.25, 0.8, x1 + 0.2, u + 0.25, top - 1.0, mat(TRIM, tex="plaster"))
        box(x0 - 0.3, y0 - 0.3, top, x1 + 0.3, y1 + 0.3, top + 0.6, mat(CC, tex="flat"))   # cornice in company colour
        box(x0, y0, top + 0.6, x1, y1, top + 0.8, mat(ROOF, tex="roof"))
    # entrance: a portico in the inner corner, facing the forecourt
    box(14.0, 14.0, 0, 17.0, 17.0, 0.8, mat("#8c8478", tex="panel"))
    for (cx, cy) in ((16.4, 9.0), (16.4, 11.5), (9.0, 16.4), (11.5, 16.4)):
        cyl(cx, cy, 0.8, 7.0, 0.35, mat(TRIM, tex="plaster"), n=10)
    box(14.0, 7.5, 7.0, 17.0, 13.0, 7.6, mat(TRIM, tex="plaster"))
    box(7.5, 14.0, 7.0, 13.0, 17.0, 7.6, mat(TRIM, tex="plaster"))
    if size >= 3:
        # roof sign in company colour letters
        text("ПРАВЛЕНИЕ", 13.0, 29.0, top + 1.0, 1.6, mat(CC, tex="flat"), face="y", depth=0.15, width=9.0)
    if size == 4:
        # the Stalinist tower with a spire over the N tile
        tx0, ty0, tx1, ty1 = 3.0, 3.0, 12.0, 12.0
        t2 = top + 9.0
        box(tx0, ty0, top, tx1, ty1, t2, stone)
        windows_on("x", tx0, ty0, tx1, ty1, top + 1.2, 3, 2.8, w=1.2, h=1.6, pitch=1.8, glass="#3c4050")
        windows_on("y", tx0, ty0, tx1, ty1, top + 1.2, 3, 2.8, w=1.2, h=1.6, pitch=1.8, glass="#3c4050")
        box(tx0 - 0.3, ty0 - 0.3, t2, tx1 + 0.3, ty1 + 0.3, t2 + 0.6, mat(TRIM, tex="plaster"))
        box(tx0 + 1.5, ty0 + 1.5, t2 + 0.6, tx1 - 1.5, ty1 - 1.5, t2 + 5.0, stone)
        cone((tx0 + tx1) / 2, (ty0 + ty1) / 2, t2 + 5.0, t2 + 13.0, 2.0, mat("#a08030", rough=0.3, metal=0.7, tex="flat"), n=8)
        star((tx0 + tx1) / 2, (ty0 + ty1) / 2, t2 + 13.8, 0.9, mat(RED, emit=0.6, tex="flat"))
    from models.industry_detail import lift_room, vent_unit, mushroom_vent, roof_hatch, door as sdoor
    if size == 3:
        lift_room(5.0, 5.0, 10.0, 10.0, top + 0.8, h=2.6, wall="#b8b4aa")       # lift machine room
    # roof plant on the wings: air handling units, extractors, hatches
    vent_unit(4.0, 18.0, 8.0, 21.0, top + 0.8, h=1.2)
    vent_unit(18.0, 4.0, 21.0, 8.0, top + 0.8, h=1.2)
    for (vx, vy) in ((10.0, 24.0), (24.0, 10.5), (11.0, 13.0)):
        mushroom_vent(vx, vy, top + 0.8, r=0.4)
    roof_hatch(5.5, 26.0, top + 0.8)
    roof_hatch(26.0, 5.5, top + 0.8)
    # entrance doors in the inner corner under the portico
    for u in (9.4, 11.6):
        sdoor("x", 14.0, u, z=0.8, w=1.2, h=3.0, colour="#4c3c2c", canopy=False, lamp=False)
        sdoor("y", 14.0, u, z=0.8, w=1.2, h=3.0, colour="#4c3c2c", canopy=False, lamp=False)
    for (ax, ay) in ((8.0, 24.0), (24.0, 8.0)):
        box(ax - 0.05, ay - 0.05, top + 0.8, ax + 0.05, ay + 0.05, top + 3.5, mat(STEEL, metal=0.5))


@kind
def hq_building(size=2):
    _ministry(size)
