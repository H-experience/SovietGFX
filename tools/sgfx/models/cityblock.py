"""City blocks that join (1.5): five-storey sections, each on its own tile, that read as one long house side by side.

A base set cannot see a house's neighbours, so the drawing alone does it. The rules every section keeps:
- the two street fronts stand on the tile's edge and run its full length; the back corner is an open courtyard (L plan)
- one storey height, one plinth, one eaves height, one roof edge, six window bays per front (half a bay to each border)
- walls and roof run EDGE metres past the two hidden borders, under or over the neighbour, so no light gap shows at a joint
- nothing special at the corners (no pillars, no parapet): a joint is just the next panel seam or downpipe
Fronts differ in material, balconies and shops.
"""
import random

import kit
from kit import box, mat, windows, bands, text, rod
from models import bld, roofs, site
from models.bld import FH, PLINTH, CONCRETE, GLASS, GLASS2, glz, _on, lived_in_balcony, tar_roof, yard

T, EDGE, WING, FLOORS, BAYS = 16.0, 0.15, 9.0, 5, 6
BAY = T / BAYS
IN = T - WING                                     # the courtyard is IN x IN metres
TOP = PLINTH + FLOORS * FH
SLAB = "#b4b0a6"                                  # the roof edge, the same on every section


def bay(i):
    return (i + 0.5) * BAY


def body(z0, z1, m):
    box(-EDGE, IN, z0, T, T, z1, m)
    box(IN, -EDGE, z0, T, IN, z1, m)


def strip(z0, z1, out, m):
    """A band along both fronts, border to border."""
    box(T, -EDGE, z0, T + out, T + out, z1, m)
    box(-EDGE, T, z0, T, T + out, z1, m)


def entrance(face, c):
    _on(face, T, c - 0.75, c + 0.75, 0.15, 2.6, 0.1, 0.2, mat("#5c3c20", tex="wood"))
    _on(face, T, c - 1.15, c + 1.15, 2.75, 2.93, 0, 0.9, mat(CONCRETE, tex="panel"))


def top_side(seed):
    strip(TOP - 0.05, TOP + 0.28, 0.12, mat(SLAB, tex="panel"))
    body(TOP, TOP + 0.16, mat(SLAB, tex="panel"))
    tar_roof(-EDGE, IN, T - 0.25, T - 0.25, TOP + 0.16, seed=seed)
    tar_roof(IN, -EDGE, T - 0.25, IN, TOP + 0.16, seed=seed + 1)
    rnd, z = random.Random(seed), TOP + 0.3
    for x, y in ((3.0, 11.3), (8.2, 12.6), (12.4, 7.4), (11.2, 2.8)):
        roofs.vent_stack(x + rnd.random(), y + rnd.random(), z, h=0.7 + rnd.random() * 0.4)
    roofs.roof_hatch(11.6, 11.6, z)
    roofs.tv_mast(9.6, 9.4, z, h=2.8, along="x", seed=seed)


def panel(v="panel"):
    """Large-panel section, cream, with ochre balconies."""
    body(0, PLINTH, mat("#686868"))
    body(PLINTH, TOP, mat("#bcae8c", tex="panel"))
    windows(0, 0, T, T, PLINTH, FLOORS, FH, glz(GLASS), w=1.4, h=1.45, sill=0.75, pitch=BAY - 0.01)
    j = mat("#7c7468")
    for f in range(1, FLOORS):
        strip(PLINTH + f * FH - 0.08, PLINTH + f * FH + 0.08, 0.04, j)
    for i in range(BAYS + 1):
        c = min(max(i * BAY, 0.07), T - 0.07)
        for face in "xy":
            _on(face, T, c - 0.07, c + 0.07, PLINTH, TOP, 0, 0.04, j)
    for face, bays in (("y", (1, 4)), ("x", (1, 4))):
        for i in bays:
            for f in range(1, FLOORS):
                lived_in_balcony(face, bay(i), PLINTH + f * FH, T, "#b07c3c", seed=f * 7 + i * 5 + (face == "x"))
    for face in "xy":
        entrance(face, 3 * BAY)
    top_side(31)
    yard(seed=3, trees=((3.0, 3.2, "lime", 16.5),))


def brick(v="brick"):
    """Sand-lime brick section over a row of shops."""
    body(0, 0.45, mat("#5c5c58"))
    body(0.45, PLINTH + FH, mat("#8c8880", tex="panel"))
    body(PLINTH + FH, TOP, mat("#c4b8a4", tex="brick"))
    windows(0, 0, T, T, PLINTH, FLOORS, FH, glz(GLASS), w=1.4, h=1.45, sill=0.75, pitch=BAY - 0.01, skip=(0,),
            frame=mat("#dcd6c6"))
    for f in range(2, FLOORS):
        strip(PLINTH + f * FH - 0.07, PLINTH + f * FH + 0.07, 0.05, mat("#a49a88"))
    for face in "xy":
        for i in range(BAYS):
            _on(face, T, bay(i) - 1.18, bay(i) + 1.18, 0.6, 2.45, 0, 0.1, glz(GLASS2))
            _on(face, T, bay(i) - 0.04, bay(i) + 0.04, 0.6, 2.45, 0.1, 0.14, mat("#c8c4b8", tex="flat"))
        for i in (2, 3):
            for f in range(2, FLOORS):
                lived_in_balcony(face, bay(i), PLINTH + f * FH, T, "#6c8c6c", seed=f * 3 + i * 11 + (face == "x"))
    strip(2.65, 3.45, 0.16, mat("#35506c", tex="flat"))
    strip(3.62, 3.80, 0.5, mat(SLAB, tex="panel"))
    ink = mat("#e8e0cc", tex="flat")
    text("ГАСТРОНОМ", T + 0.16, 3.2, 2.77, 0.56, ink, face="x", width=9.6, depth=0.04)
    text("ПРОДУКТЫ", T - 4.0, T + 0.16, 2.77, 0.56, ink, face="y", width=8.0, depth=0.04)
    top_side(47)
    yard(seed=5, trees=((3.4, 2.8, "lime", 17.0),))


KINDS = dict(panel=panel, brick=brick)


@site.apart
def build(kind, stage=3, **kw):
    bld.set_roof("cityblock")
    KINDS[kind](**kw)
