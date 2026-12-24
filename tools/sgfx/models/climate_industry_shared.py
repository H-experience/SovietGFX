"""Industries the sub-arctic and sub-tropical climates share (the same base sprites in both): the food
processing combine and the second bank. No snow and no sun screens here: neutral late-Soviet."""
import math
from kit import box, cyl, cone, gable, hip, mat, text, rod, limb, ball, mesh
from models.industry import (beam, pipe, lattice, ribbon_windows, windows_on, gate, flat_roof, panel_wall, stack,
                             slogan, fence, tank, roof_letters, _rand, _speckle, TILE,
                             CONC, CONC_D, RAW, SILICATE, BRICK, RUST, RUST_D, STEEL, STEEL_D, ROOF, SHIFER,
                             GLASS, RED, WHITE, YELLOW, CC)
from models.climate_industry_common import ckind, staged, truck, flag, G0, G1
from models.monuments import star

FP_WALL = "#c8c4b8"       # white silicate brick
FP_PANEL = "#b4b0a8"
STAINLESS = "#c4c8cc"


# ---------------------------------------------------------------- food processing plant (gfx 60-63)

@ckind()
def fp_hall(stage=3):
    """Production hall module (the game puts 3 x 2 or 4 of them together): silicate brick below,
    panels above, a band of glazing, roof lights and fans; walls run to the tile edges so neighbours
    join into one big hall."""
    def structure():
        x0, y0, x1, y1 = 0.0, 0.0, 15.8, 15.8
        box(x0, y0, 0, x1, y1, 3.0, mat(FP_WALL, tex="brick"))
        panel_wall(x0, y0, x1, y1, 3.0, 9.0, wall=FP_PANEL, ph=1.5)
        ribbon_windows("x", x0, y0, x1, y1, 3.6, 2.2, u0=0.6, u1=15.4)
        ribbon_windows("y", x0, y0, x1, y1, 3.6, 2.2, u0=0.6, u1=15.4)
        box(x1, y0, 8.0, x1 + 0.06, y1, 8.6, mat(CC, tex="flat"))
        box(x0, y1, 8.0, x1, y1 + 0.06, 8.6, mat(CC, tex="flat"))
        flat_roof(x0, y0, x1, y1, 9.0, parapet=0.4)
        gm = mat("#6c7484", rough=0.2, metal=0.3, tex="flat")
        for k in range(3):                      # roof light strips along y
            xx = 3.0 + k * 5.0
            box(xx, 2.0, 9.1, xx + 1.6, 14.0, 9.7, mat("#8c8c84", metal=0.3))
            gable(xx, 2.0, xx + 1.6, 14.0, 9.7, 0.6, gm, along="y", over=0.05)
        for (fx, fy) in ((5.5, 4.0), (10.5, 12.0)):
            cyl(fx, fy, 9.1, 10.2, 0.6, mat(STEEL, metal=0.5), n=12)
            cone(fx, fy, 10.2, 10.6, 0.75, mat(STEEL_D), n=12)
        for k in range(2):
            gate("x", x1, y1, 4.5 + k * 7.0, 0, 3.0, 3.2, m=mat("#6c7880", rough=0.6, metal=0.4, tex="metal"))
    staged(stage, structure)


@ckind()
def fp_boiler(stage=3):
    """Boiler and refrigeration wing of the combine. OpenTTD puts two or three of these side by side
    along x, so the red-brick wing runs to the tile edges along x (neighbours join into one long
    building) and carries nothing unique: steel flues and the ammonia condensers on the roof instead
    of a chimney and a name each."""
    def structure():
        x0, y0, x1, y1 = 0.0, 1.5, 16.0, 14.5
        box(x0, y0, 0, x1, y1, 9.0, mat("#8c5444", tex="brick"))
        flat_roof(x0, y0, x1, y1, 9.0, parapet=0.5)
        windows_on("y", x0, y0, x1, y1, 1.2, 1, 3.0, w=1.6, h=5.0, pitch=2.6, glass="#4c5060")
        windows_on("x", x0, y0, x1, y1, 1.2, 1, 3.0, w=1.6, h=5.0, pitch=2.6, glass="#4c5060", u0=2.0, u1=13.0)
        for u in (0.3, 8.0, 15.7):                                       # brick pilasters
            box(u - 0.35, y1, 0, u + 0.35, y1 + 0.2, 9.0, mat("#7c4a3c", tex="brick"))
        # two steel flues and the condenser bank on the roof
        for (fx, fy) in ((4.0, 4.5), (11.0, 4.5)):
            cyl(fx, fy, 9.0, 13.5, 0.4, mat(STEEL_D, metal=0.5), n=10)
            cyl(fx, fy, 13.5, 13.8, 0.5, mat("#202020", tex="flat"), n=10)
        box(6.0, 8.5, 9.1, 14.0, 13.0, 10.6, mat("#8c8c86", rough=0.6, metal=0.4, tex="metal"))
        for k in range(4):
            cyl(7.0 + k * 2.0, 10.75, 10.6, 10.9, 0.8, mat("#5c5c58", metal=0.4), n=12)
        # oil tank and the pipe run along the +Y wall
        limb((13.5, y1 + 0.9, 1.4), (6.0, y1 + 0.9, 1.4), 0.8, 0.8, mat("#6c7c58", metal=0.3), n=14)
        pipe((0.0, y1 + 0.35, 6.0), (16.0, y1 + 0.35, 6.0), 0.25, mat("#9c9c94", metal=0.4))
    staged(stage, structure)


@ckind()
def fp_tanks(stage=3):
    """Stainless storage tanks (milk, juice, oil) on a concrete pad with a gantry walkway."""
    def structure():
        sm = mat(STAINLESS, rough=0.3, metal=0.7, tex="metal")
        box(2.5, 2.5, 0, 13.5, 13.5, 0.4, mat(CONC_D, tex="panel"))
        for (x, y) in ((5.0, 5.0), (11.0, 5.0), (5.0, 11.0), (11.0, 11.0)):
            cyl(x, y, 0.4, 11.0, 2.2, sm, n=20)
            cone(x, y, 11.0, 11.8, 2.25, sm, n=20)
            for z in (3.0, 6.5, 10.0):
                cyl(x, y, z, z + 0.1, 2.23, mat("#8c9094", metal=0.6, tex="flat"), n=20)
        gm = mat(YELLOW, rough=0.6, metal=0.3, tex="metal")
        box(2.5, 7.6, 11.8, 13.5, 8.4, 12.0, gm)
        box(7.6, 2.5, 11.8, 8.4, 13.5, 12.0, gm)
        lattice(13.6, 7.4, 14.6, 8.6, 0, 12.0, gm, t=0.06, step=1.5)
        pipe((13.0, 13.0, 1.5), (16.4, 13.0, 1.5), 0.25, sm)
    staged(stage, structure)


@ckind()
def fp_yard(stage=3):
    """Loading yard: refrigerated lorries ("ПРОДУКТЫ", "МОЛОКО"), crates and pallets."""
    if stage < 3:
        for k in range(3):
            box(2.0 + k * 3.0, 3.0, 0, 4.2 + k * 3.0, 4.6, 1.2, mat("#8c6c44", tex="wood"))
        if stage > 0:
            truck(10.0, 10.0, face="x", colour="#5c6c4c", body="#7c7c70", cargo="#8c6c44")
        return
    truck(6.0, 5.0, face="x", colour="#a8a8a0", body="#e0e0d8", sign="ПРОДУКТЫ")
    truck(6.0, 11.0, face="x", colour="#3c6c8c", body="#d8dcd8", sign="МОЛОКО")
    wm = mat("#8c6c44", tex="wood")
    for i in range(3):
        for j in range(2):
            box(12.0 + j * 1.6, 3.0 + i * 1.6, 0, 13.3 + j * 1.6, 4.3 + i * 1.6, 1.0 + 0.4 * ((i + j) % 2), wm)
    for (lx, ly) in ((14.5, 14.5),):
        box(lx, ly, 0, lx + 0.12, ly + 0.12, 6.5, mat(STEEL_D))
        box(lx - 1.0, ly, 6.5, lx + 0.12, ly + 0.3, 6.7, mat(STEEL_D))


# ---------------------------------------------------------------- second bank (gfx 89-90; arctic and tropic)

@ckind()
def bank2_square(stage=3):
    """Forecourt of the savings bank (tile (0, 0)): granite paving, a clock stele with the state emblem,
    two flags and benches."""
    box(6.5, 6.5, 0, 9.5, 8.0, 0.6, mat("#6c6460", tex="panel"))
    box(7.2, 6.9, 0.6, 8.8, 7.6, 7.5, mat("#b8b0a4", tex="plaster"))
    cyl(8.0, 7.65, 6.2, 6.25, 0.55, mat("#e8e4d8", tex="flat"), n=16)
    for a in (0.0, 1.6):
        rod(8.0, 7.7, 6.2, 8.0 + 0.4 * math.cos(a), 7.7, 6.2 + 0.4 * math.sin(a), 0.03, mat("#202020", tex="flat"))
    star(8.0, 7.62, 4.4, 0.45, mat(RED, tex="flat"), face="y")
    flag(3.5, 12.0, 0, h=8.0)
    flag(12.0, 3.5, 0, h=8.0, face="x")
    for (bx, by) in ((11.0, 11.0), (4.0, 4.0)):
        box(bx, by, 0.4, bx + 2.0, by + 0.5, 0.5, mat("#7c6448", tex="wood"))
        for xx in (bx + 0.2, bx + 1.7):
            box(xx, by, 0, xx + 0.1, by + 0.5, 0.4, mat(STEEL_D))
    # lawns with fir trees in the corners
    box(12.0, 12.0, 0.05, 15.5, 15.5, 0.12, mat("#56702c", tex="roof"))
    from models.industry_vehicles import tree
    tree(13.8, 13.8, "spruce", h=4.2, seed=3)


@ckind()
def bank2(stage=3):
    """The savings bank / Gosbank office (tile (1, 0)): a late-Soviet modernist box, mosaic panel on
    the visible end, glass ground floor, the name in steel letters."""
    def structure():
        x0, y0, x1, y1 = 1.0, 1.5, 14.5, 14.5
        box(x0, y0, 0, x1, y1, 0.6, mat("#6c6460", tex="panel"))
        from models.industry_detail import curtain
        curtain(x0, y0, x1, y1, 0.6, 4.0, colour="#3c4454", pitch=2.1, row=3.4)
        for k in range(7):
            yy = y0 + 0.5 + k * 2.1
            box(x1 - 0.1, yy, 0.6, x1 + 0.1, yy + 0.3, 4.0, mat("#9c9890", tex="panel"))
        box(x0, y0, 4.0, x1, y1, 11.0, mat("#c8c0b0", tex="panel"))
        windows_on("y", x0, y0, x1, y1, 5.0, 2, 3.0, w=1.8, h=1.8, pitch=2.7, glass="#3c4454")
        # mosaic on the +X end: a stylised worker and sun in coloured tiles
        box(x1, y0 + 1.5, 4.6, x1 + 0.06, y1 - 1.5, 10.4, mat("#c8b070", tex="flat"))
        for (u, z, w, h, c) in ((3.0, 5.0, 2.4, 4.6, "#2c5c8c"), (6.0, 7.5, 3.0, 2.4, "#b0302c"), (9.6, 5.2, 1.6, 3.0, "#e0d0a0"),
                                (10.8, 8.2, 1.4, 1.4, "#d8a030")):
            box(x1 + 0.06, y0 + u, z, x1 + 0.1, y0 + u + w, z + h, mat(c, tex="flat"))
        box(x0 - 0.4, y0 - 0.4, 11.0, x1 + 0.4, y1 + 0.4, 11.6, mat("#8c8884", tex="panel"))
        box(x0 + 0.3, y0 + 0.3, 11.6, x1 - 0.3, y1 - 0.3, 11.8, mat(ROOF, tex="roof"))
        text("СБЕРЕГАТЕЛЬНЫЙ БАНК", x1 - 0.6, y1 + 0.42, 11.05, 0.5, mat("#d0d0c8", metal=0.6, tex="flat"), face="y", depth=0.05, width=12.5)
        # entrance canopy on the +Y side
        box(5.0, y1, 3.6, 10.0, y1 + 2.0, 3.9, mat("#8c8884", tex="panel"))
        box(6.5, y1, 0.6, 8.5, y1 + 0.05, 3.2, mat("#5c3c20"))
    structure()


@ckind(ground=True)
def bank2_ground(v=0):
    """Granite paving of the bank's two tiles (v = 1: the building's, with a strip of lawn)."""
    box(G0 - 1, G0 - 1, 0, G1 + 1, G1 + 1, 0.01, mat("#8c8884", tex="panel"))
    jm = mat("#6c6864", tex="flat")
    for k in range(0, 5):
        c = k * 4.0
        box(c - 0.04, G0 - 1, 0.01, c + 0.04, G1 + 1, 0.012, jm)
        box(G0 - 1, c - 0.04, 0.01, G1 + 1, c + 0.04, 0.012, jm)
    if v:
        box(G0, 15.0, 0.012, G1, G1, 0.02, mat("#56702c", tex="roof"))
