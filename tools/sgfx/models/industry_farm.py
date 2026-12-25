"""The Gosbank branch, and the tractor of the farms (the kolkhoz itself: models/industry_kolkhoz.py)."""
import math
from kit import box, cyl, cone, gable, hip, mat, text, rod, limb, ball, mesh
from models.industry import (kind, gkind, beam, pipe, lattice, ribbon_windows, windows_on, gate, flat_roof, panel_wall,
                             stack, slogan, fence, _rand, _speckle, TILE,
                             CONC, CONC_D, RAW, SILICATE, BRICK, RUST, RUST_D, STEEL, STEEL_D, ROOF, SHIFER,
                             RED, WHITE, YELLOW, CC, GLASS, DIRT)
from models.monuments import star

PLASTER_Y = "#c8b07c"        # ochre plaster
WHITEWASH = "#d4d0c4"
TRIM = "#ece4d0"


def tractor(x, y, facing="x", colour="#a02a1e"):
    """A Belarus MTZ-80 (models/industry_vehicles.py) driving towards +X (facing "x") or +Y."""
    from models.industry_vehicles import put, mtz80
    put(mtz80, x, y, 0.0, 90.0 if facing == "y" else 0.0, col=colour)


@kind
def gosbank():
    """Gosbank branch over two tiles along x: Stalinist neoclassical house of grey-pink stone, a row of
    columns, the State emblem and the name in bronze letters. Built with part=(0|1, 0)."""
    x0, y0, x1, y1 = 2.0, 2.5, 30.0, 13.5
    stone = mat("#b8a898", tex="plaster")
    rust_ = mat("#8c8478", tex="panel")
    box(x0, y0, 0, x1, y1, 1.2, rust_)                     # rusticated base
    box(x0, y0, 1.2, x1, y1, 9.0, stone)
    box(x0 - 0.4, y0 - 0.4, 9.0, x1 + 0.4, y1 + 0.4, 9.8, mat(TRIM, tex="plaster"))      # cornice
    box(x0, y0, 9.8, x1, y1, 10.8, stone)                  # attic
    box(x0 + 0.3, y0 + 0.3, 10.8, x1 - 0.3, y1 - 0.3, 11.0, mat(ROOF, tex="roof"))
    # columns along the +Y face, central portico
    for k in range(10):
        xx = x0 + 2.0 + k * 2.8
        cyl(xx, y1 + 0.9, 1.2, 9.0, 0.42, mat(TRIM, tex="plaster"), n=12)
    box(x0 + 1.0, y1, 0, x1 - 1.0, y1 + 1.8, 1.2, rust_)                         # steps
    for k in range(3):
        box(x0 + 1.0, y1 + 1.8 + k * 0.4, 0, x1 - 1.0, y1 + 2.2 + k * 0.4, 1.0 - k * 0.35, rust_)
    box(x0 + 0.6, y1 + 0.4, 9.0, x1 - 0.6, y1 + 1.4, 9.8, mat(TRIM, tex="plaster"))  # entablature over columns
    # tall windows behind the columns, two rows
    windows_on("y", x0, y0, x1, y1, 2.2, 1, 3.6, w=1.4, h=2.6, pitch=2.8, glass="#3c3c50")
    windows_on("y", x0, y0, x1, y1, 6.0, 1, 3.6, w=1.4, h=2.0, pitch=2.8, glass="#3c3c50")
    windows_on("x", x0, y0, x1, y1, 2.2, 2, 3.8, w=1.4, h=2.2, pitch=2.8, glass="#3c3c50", frame=TRIM)
    # name in bronze on the attic and the emblem in the middle
    text("ГОСУДАРСТВЕННЫЙ  БАНК  СССР", x1 - 1.5, y1 + 0.02, 10.05, 0.65, mat("#a08030", metal=0.6, tex="flat"), face="y", depth=0.06, width=x1 - x0 - 3.0)
    ball(16.0, y1 - 0.2, 12.2, 1.1, mat("#a08030", metal=0.6, tex="flat"), sy=0.2, n=14)
    star(16.0, y1 + 0.05, 13.5, 0.45, mat(RED, tex="flat"), face="y")
    # skylight lantern over the banking hall, the emblem's pedestal at the front, roof hatches and vents
    from models.industry_detail import skylight_strip, roof_hatch, mushroom_vent
    skylight_strip(12.5, y0 + 2.0, 19.5, y1 - 3.2, 11.0, along="x", h=0.9)
    box(15.2, y1 - 1.6, 10.8, 16.8, y1 - 0.2, 11.4, stone)
    roof_hatch(x0 + 3.0, y0 + 2.5, 11.0)
    for xx in (x0 + 6.0, x1 - 6.0):
        mushroom_vent(xx, y0 + 2.5, 11.0, r=0.35)
    # the flag at one corner, a cast-iron lantern at the other
    fx, lx = x1 - 1.0, x0 + 1.0
    box(fx, y1 + 2.0, 0, fx + 0.1, y1 + 2.1, 8.0, mat(STEEL, metal=0.5))
    box(fx + 0.1, y1 + 2.0, 6.6, fx + 1.8, y1 + 2.06, 7.9, mat(RED, tex="flat"))
    iron = mat("#2e302e", rough=0.6, metal=0.4, tex="metal")
    cyl(lx, y1 + 2.05, 0, 0.7, 0.28, iron, n=8, r1=0.16)
    cyl(lx, y1 + 2.05, 0.7, 4.6, 0.09, iron, n=8)
    cyl(lx, y1 + 2.05, 4.6, 5.3, 0.2, mat("#d8d0b8", tex="flat"), n=8, r1=0.32)
    cone(lx, y1 + 2.05, 5.3, 5.65, 0.4, iron, n=8)


@gkind
def paved():
    import models.town
    models.town.ground(style="paved")
