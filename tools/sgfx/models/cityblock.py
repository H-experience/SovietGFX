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


def tin(paint, z):
    """A nearly flat roof of painted iron sheets with standing seams (across the wing, so a joint is one more seam)."""
    m, rib = mat(paint, rough=0.7, tex="metal"), mat(bld_dark(paint), rough=0.7, tex="metal")
    body_in(z, z + 0.12, m)
    n = 16
    for i in range(n):
        a = i * T / n
        box(a - 0.05, IN if a < IN else 0, z + 0.12, a + 0.05, T - 0.25, z + 0.24, rib)


def bld_dark(c, k=0.72):
    return "#" + "".join("%02x" % int(int(c[i:i + 2], 16) * k) for i in (1, 3, 5))


def body_in(z0, z1, m):
    box(-EDGE, IN, z0, T - 0.25, T - 0.25, z1, m)
    box(IN, -EDGE, z0, T - 0.25, IN, z1, m)


def top_side(seed, roof="ruberoid"):
    strip(TOP - 0.05, TOP + 0.28, 0.12, mat(SLAB, tex="panel"))
    body(TOP, TOP + 0.16, mat(SLAB, tex="panel"))
    if roof[0] == "#":
        tin(roof, TOP + 0.16)
    else:
        bld._roof[0] = roof
        tar_roof(-EDGE, IN, T - 0.25, T - 0.25, TOP + 0.16, seed=seed)
        tar_roof(IN, -EDGE, T - 0.25, IN, TOP + 0.16, seed=seed + 1)
    rnd, z = random.Random(seed), TOP + 0.3
    for x, y in ((3.0, 11.3), (8.2, 12.6), (12.4, 7.4), (11.2, 2.8)):
        roofs.vent_stack(x + rnd.random(), y + rnd.random(), z, h=0.7 + rnd.random() * 0.4)
    roofs.roof_hatch(11.6, 11.6, z)
    roofs.tv_mast(9.6, 9.4, z, h=2.8, along="x", seed=seed)


def balconies(bays, floors, color, salt=0):
    for face in "xy":
        for i in bays:
            for f in floors:
                lived_in_balcony(face, bay(i), PLINTH + f * FH, T, color, seed=f * 7 + i * 5 + salt + (face == "x"))


def panel(wall="#c8bc9c", balc="#b07c3c", roof="gravel", bays=(1, 4), seed=31, joint="#8c8474", accent=None):
    """Large-panel section. accent: painted panels under the windows of the bays without balconies."""
    body(0, PLINTH, mat("#686868"))
    body(PLINTH, TOP, mat(wall, tex="panel"))
    windows(0, 0, T, T, PLINTH, FLOORS, FH, glz(GLASS), w=1.4, h=1.45, sill=0.75, pitch=BAY - 0.01)
    j = mat(joint)
    for f in range(1, FLOORS):
        strip(PLINTH + f * FH - 0.08, PLINTH + f * FH + 0.08, 0.04, j)
    for i in range(BAYS + 1):
        c = min(max(i * BAY, 0.07), T - 0.07)
        for face in "xy":
            _on(face, T, c - 0.07, c + 0.07, PLINTH, TOP, 0, 0.04, j)
    if accent:
        for face in "xy":
            for i in set(range(BAYS)) - set(bays):
                for f in range(1, FLOORS):
                    z = PLINTH + f * FH
                    _on(face, T, bay(i) - 1.2, bay(i) + 1.2, z + 0.1, z + 0.66, 0, 0.05, mat(accent, tex="panel"))
    balconies(bays, range(1, FLOORS), balc)
    for face in "xy":
        entrance(face, 3 * BAY)
    top_side(seed, roof)
    yard(seed=3, trees=((3.0, 3.2, "lime", 12.0),))


def shops(sign, names):
    for face in "xy":
        for i in range(BAYS):
            _on(face, T, bay(i) - 1.18, bay(i) + 1.18, 0.6, 2.45, 0, 0.1, glz(GLASS2))
            _on(face, T, bay(i) - 0.04, bay(i) + 0.04, 0.6, 2.45, 0.1, 0.14, mat("#c8c4b8", tex="flat"))
    strip(2.65, 3.45, 0.16, mat(sign, tex="flat"))
    strip(3.62, 3.80, 0.5, mat(SLAB, tex="panel"))
    ink = mat("#e8e0cc", tex="flat")
    w = [min(9.6, 1.05 * len(n)) for n in names]
    text(names[0], T + 0.16, 8 - w[0] / 2, 2.77, 0.56, ink, face="x", width=w[0], depth=0.04)
    text(names[1], 8 + w[1] / 2, T + 0.16, 2.77, 0.56, ink, face="y", width=w[1], depth=0.04)


def brick(wall="#c4b8a4", balc="#6c8c6c", roof="ruberoid", sign="#35506c", names=("ГАСТРОНОМ", "ПРОДУКТЫ"), bays=(2, 3),
          trim="#a49a88", tex="brick", seed=47):
    """Brick or plaster section over a row of shops."""
    body(0, 0.45, mat("#5c5c58"))
    body(0.45, PLINTH + FH, mat("#8c8880", tex="panel"))
    body(PLINTH + FH, TOP, mat(wall, tex=tex))
    windows(0, 0, T, T, PLINTH, FLOORS, FH, glz(GLASS), w=1.4, h=1.45, sill=0.75, pitch=BAY - 0.01, skip=(0,),
            frame=mat("#dcd6c6"))
    for f in range(2, FLOORS):
        strip(PLINTH + f * FH - 0.07, PLINTH + f * FH + 0.07, 0.05, mat(trim))
    balconies(bays, range(2, FLOORS), balc, salt=2)
    shops(sign, names)
    top_side(seed, roof)
    yard(seed=5, trees=((3.4, 2.8, "lime", 12.5),))


def redbrick():
    brick("#a4584a", "#d0c8b4", "#5c7c62", "#5c3c34", ("КНИГИ", "АПТЕКА"), (1, 3), "#d8d0bc", seed=53)


def yellow():
    brick("#dcb060", "#e0d8c4", "#8c4c3c", "#6c5434", ("СТОЛОВАЯ", "ПОЧТА"), (1, 4), "#e8e0cc", "plaster", seed=59)


def turquoise():
    panel("#d4d2c8", "#4c949c", "aluminium", (2, 3), 61, "#a4a49c", accent="#7cacac")


KINDS = dict(panel=panel, brick=brick, redbrick=redbrick, yellow=yellow, turquoise=turquoise)


@site.apart
def build(kind, stage=3, **kw):
    bld.set_roof("cityblock")
    KINDS[kind](**kw)
