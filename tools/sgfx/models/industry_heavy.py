"""Steel mill (metallurgical kombinat), machine-building factory, vehicles of the open pit."""
import math
from kit import box, cyl, cone, gable, mat, text, rod, limb, ball, mesh
from models.industry import (kind, gkind, NOCLIP, G0, G1, beam, pipe, lattice, wheel, ribbon_windows, windows_on, gate, flat_roof,
                             panel_wall, stack, sign, roof_letters, fence, construct, _rand, _speckle, TILE,
                             CONC, CONC_D, RAW, SILICATE, BRICK, RUST, RUST_D, STEEL, STEEL_D, ROOF, SHIFER,
                             RED, WHITE, YELLOW, CC, GLASS)
from models.industry_coal import heap, gallery, stockpile

RUSTWALL = "#ac5430"       # rust-streaked corrugated sheet (warm enough to stay brown in 8bpp)
SOOT = "#4c4844"


def rusty_hall(x0, y0, x1, y1, h, lantern=True, wall=RUSTWALL, cc_band=True):
    """A big steel-shop hall: corrugated walls over a brick plinth, ribbon glazing, a roof lantern."""
    box(x0, y0, 0, x1, y1, 3.0, mat("#7c4c3c", tex="brick"))
    box(x0, y0, 3.0, x1, y1, h, mat(wall, rough=0.85, metal=0.0, tex="metal"))
    # vertical corrugation shading and rust streaks on the visible faces
    sm = mat("#8c5a40", tex="flat")
    for face, (a, b) in (("x", (y0, y1)), ("y", (x0, x1))):
        k = 0
        u = a + 0.4
        while u < b - 0.4:
            if face == "x":
                box(x1, u, 3.0, x1 + 0.04, u + 0.12, h, sm)
            else:
                box(u, y1, 3.0, u + 0.12, y1 + 0.04, h, sm)
            u += 0.9 + (k * 37 % 5) * 0.25
            k += 1
    ribbon_windows("x", x0, y0, x1, y1, h - 5.0, 2.6)
    ribbon_windows("y", x0, y0, x1, y1, h - 5.0, 2.6)
    box(x1, y0, h - 0.5, x1 + 0.1, y1, h, mat(CC if cc_band else CONC_D, tex="flat"))
    box(x0, y1, h - 0.5, x1, y1 + 0.1, h, mat(CC if cc_band else CONC_D, tex="flat"))
    box(x0, y0, h, x1, y1, h + 0.3, mat(SOOT, tex="roof"))
    if lantern:
        along_y = (y1 - y0) >= (x1 - x0)
        if along_y:
            cx = (x0 + x1) / 2
            box(cx - 1.6, y0 + 1.0, h + 0.3, cx + 1.6, y1 - 1.0, h + 2.0, mat("#4c5060", rough=0.12, metal=0.35, tex="flat"))
            box(cx - 2.0, y0 + 0.8, h + 2.0, cx + 2.0, y1 - 0.8, h + 2.3, mat(SOOT, tex="roof"))
        else:
            cy = (y0 + y1) / 2
            box(x0 + 1.0, cy - 1.6, h + 0.3, x1 - 1.0, cy + 1.6, h + 2.0, mat("#4c5060", rough=0.12, metal=0.35, tex="flat"))
            box(x0 + 0.8, cy - 2.0, h + 2.0, x1 - 0.8, cy + 2.0, h + 2.3, mat(SOOT, tex="roof"))


@kind
def foundation_plate(w=None):
    """A flat foundation slab over a whole tile (stage-0 sprites drawn as building over the ground)."""
    box(0.8, 0.8, 0, 15.2, 15.2, 0.3, mat(RAW, tex="panel"))
    box(1.6, 1.6, 0.3, 14.4, 14.4, 0.32, mat("#5c5850", tex="roof"))
    rm = mat(RUST, rough=0.6, tex="flat")
    for i in range(6):
        for j in range(6):
            if i in (0, 5) or j in (0, 5):
                x, y = 1.4 + i * 2.64, 1.4 + j * 2.64
                box(x - 0.04, y - 0.04, 0.3, x + 0.04, y + 0.04, 1.4, rm)


# steel mill: models/industry_steel.py


# factory: models/industry_factory.py


# ---------------------------------------------------------------- iron ore mine: open pit (models/industry_pit.py)

def shovel(x, y, z, heading=0.0):
    """EKG-5 rope shovel at (x, y) on ground z, boom towards heading (models/industry_vehicles.py)."""
    from models.industry_vehicles import put, ekg5
    put(ekg5, x, y, z, heading)


def belaz(x, y, z, face="y", load="ore"):
    """BelAZ-540 dump truck driving towards +X (face "x") or +Y (face "y"), laden."""
    from models.industry_vehicles import put, belaz540
    put(belaz540, x, y, z, 90.0 if face == "y" else 0.0, load=load)
