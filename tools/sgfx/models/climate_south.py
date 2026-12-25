"""Sub-tropical town houses: a Central Asian Soviet republic (Tashkent, Ashgabat, Samarkand).

build(kind=..., stage=1|2|3, **kw) like models/town.py (the kinds register in its tables). OpenGFX's
sub-tropical house sprites carry their own ground, so every kind here paints its plot too (a dusty loess
yard, a paved forecourt or a building site, an aryk - irrigation ditch - along the street, poplars);
the jobs palettize them with alpha=200 so the plot covers exactly the 64 x 31 diamond. All kinds are
"ground kinds" for town.build(), so everything is clipped to the plot (G0..G1, per tile with part=).
Ochre and white concrete, sun screens with ganch (carved plaster) lattice, blue tiled domes.
"""
import math
import random
import bpy
import kit
from models import roofs, treeplace
from kit import box, cyl, cone, gable, hip, mat, mesh, windows, bands, text, ball


def rod(*a, **kw):
    """kit.rod, transform baked into the mesh (climate_town.bake)."""
    return bake(kit.rod(*a, **kw))
from models import town, site
from models.town import (gkind, put, door, shopfront, loggia, pilasters, faces_box, cornice, parapet_roof,
                         antenna, scaffold, block, raw_top, wins, ribbon, roof_bits, TRIM, DARK, DOOR, G0, G1)
from models.climate_town import parapet, bake, town_build
from models.bld import crane, glz, HOLE, RAW, GLASS, GLASS2, CONCRETE, slab_block
from models import climate_kishlak                   # registers the village houses (kishlak)
from models.bld import FH, FH_PUBLIC, FH_SHOP, FH_VILLAGE, TIN_GREY, TIN_RED, tar_roof, cap, bush

TILE = kit.TILE
LOESS = "#d0a060"
OCHRE = "#d4ac70"
WHITE = "#ece8dc"
BLUE = "#2c7cbc"
TURQ = "#3ca0b0"
LEAF = "#58703c"


@site.apart
def build(kind, **kw):
    town_build(kind, **kw)


def motif_cotton(s, t):
    """Uzbekistan's white gold: a cotton plant with open bolls rising to a golden sun, blue sky, red ribbon."""
    if t < 0.07:
        return "#b02c24"
    if math.hypot((s - 0.5) * 1.8, (t - 0.9) * 0.9) < 0.09:
        return "#e8b830"
    stem = 0.5 + 0.06 * math.sin(t * 9)
    if abs(s - stem) < 0.07 and 0.07 <= t < 0.82:
        return "#3c6c2c"
    for k in range(5):                                                        # bolls on alternating sides
        by = 0.2 + k * 0.13
        bx = 0.5 + (0.26 if k % 2 else -0.26)
        if math.hypot((s - bx) * 1.0, (t - by) * 3.2) < 0.17:
            return "#f4f0e8" if math.hypot((s - bx), (t - by) * 3.2) < 0.13 else "#7c5c34"
        if abs(t - (by - 0.02 + (s - 0.5) * 0.0)) < 0.012 and min(bx, 0.5) < s < max(bx, 0.5):
            return "#3c6c2c"
    return "#2c7cbc" if t > 0.5 else "#3c8cc0"


# ---------------------------------------------------------------- plot, trees, ditches

def poplar(x, y, h=11.0, r=0.9):
    """A pyramidal poplar: the landscape's own tree (models/treeplace.py)."""
    from models import treeplace
    treeplace.place(x, y, "poplar_pyr", h=h, seed=int(x * 7 + y * 13))


POMEGRANATE = ("#4e7424", "#5a7e2a", "#46681e", "#64822e")


def crown_tree(x, y, h=5.0, r=2.0, color="#5c7440"):
    """A yard tree: a plane tree (chinar) when it is a big one, else an elm (karagach) or an apricot, and
    a low one a big pomegranate bush; never the pollarded mulberry, whose dense dome read as a green ball
    behind every yard wall."""
    from models import treeplace
    seed = int(x * 11 + y * 5)
    if r >= 3.0:
        treeplace.place(x, y, "chinar", h=h, seed=seed)
    elif h <= 4.0:
        treeplace.shrub(x, y, 0.0, r * 1.15, seed=seed, h=h * 0.75, cols=POMEGRANATE)
    else:
        treeplace.place(x, y, "karagach" if seed % 3 else "apricot", h=h, seed=seed)


def aryk(axis="x", at=15.0, a=G0, b=G1):
    """A concrete-lined irrigation ditch along x (at = y) or y, with a trickle of water."""
    c, w = mat("#a8a498", tex="panel"), mat("#4c5c60", rough=0.2, tex="flat")
    if axis == "x":
        box(a, at - 0.55, 0, b, at - 0.35, 0.08, c)
        box(a, at - 0.35, 0, b, at + 0.35, 0.004, w)
        box(a, at + 0.35, 0, b, at + 0.55, 0.08, c)
    else:
        box(at - 0.55, a, 0, at - 0.35, b, 0.08, c)
        box(at - 0.35, a, 0, at + 0.35, b, 0.004, w)
        box(at + 0.35, a, 0, at + 0.55, b, 0.08, c)


def plot(style="yard", ditch=True, seed=1):
    """What stands on the plot: paved (light concrete slabs), site (heaps of loess). The ground of yards and sites is the
    landscape's own (lots_spec.py). ditch: an aryk along the street."""
    if style == "paved":
        box(G0, G0, 0, G1, G1, 0.002, mat("#b4aca0", tex="panel"))
    elif style == "site":
        rnd = random.Random(seed)
        for i in range(3):
            x, y = rnd.uniform(2, 6), rnd.uniform(9, 14)
            ball(x, y, 0, rnd.uniform(0.8, 1.3), mat("#94784c", tex="roof"), sx=1.4, sz=0.5, n=10)
    if ditch:
        aryk("x", 15.0)


def duval(axis, at, a, b, h=2.2, color="#b09474"):
    """An adobe yard wall with a little rounded coping."""
    m = mat(color, tex="plaster")
    if axis == "y":
        h += 0.02                         # no coincident faces where two walls meet
    if axis == "x":
        box(a, at - 0.2, 0, b, at + 0.2, h, m)
        box(a, at - 0.25, h, b, at + 0.25, h + 0.12, mat("#9c8064", tex="plaster"))
    else:
        box(at - 0.2, a, 0, at + 0.2, b, h, m)
        box(at - 0.25, a, h, at + 0.25, b, h + 0.12, mat("#9c8064", tex="plaster"))


def trellis(x0, y0, x1, y1, h=2.4):
    """A grapevine pergola (tokcha): posts, a lattice of laths and vine leaves on top."""
    m = mat("#6c5c48", tex="wood")
    for x in (x0, x1):
        for y in (y0, y1):
            box(x - 0.08, y - 0.08, 0, x + 0.08, y + 0.08, h, m)
    rnd = random.Random(int(x0 * 7 + y0))
    for i in range(int((x1 - x0) / 0.5) + 1):
        xx = x0 + i * 0.5
        box(xx - 0.04, y0, h, xx + 0.04, y1, h + 0.06, m)
    for i in range(14):
        xx, yy = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        treeplace.shrub(xx, yy, h - 0.05, rnd.uniform(0.5, 0.8), seed=i + int(x0), h=0.45)     # vine leaves


def grille(face, x0, y0, x1, y1, u0, u1, z0, z1, d=0.0, color=WHITE, cell=0.45):
    """A ganch sun screen: a diagonal lattice (rhombs) in a frame, standing d out from the wall."""
    m = mat(color, tex="plaster")
    t = 0.07
    put(face, x0, y0, x1, y1, u0, u1, z0, z1, d - 0.05, d, mat("#3c3830", tex="flat"))      # the shade behind
    put(face, x0, y0, x1, y1, u0, u1, z0, z0 + 0.12, d, d + 0.12, m)
    put(face, x0, y0, x1, y1, u0, u1, z1 - 0.12, z1, d, d + 0.12, m)
    put(face, x0, y0, x1, y1, u0, u0 + 0.12, z0, z1, d, d + 0.12, m)
    put(face, x0, y0, x1, y1, u1 - 0.12, u1, z0, z1, d, d + 0.12, m)
    wall = (x1 if face == "x" else y1) + d + 0.06
    H = z1 - z0
    k = -H
    while k < (u1 - u0):
        for sgn in (1, -1):
            # line u = u0 + k + s, z = z0 + s (sgn 1) or z = z1 - s, clipped to the frame
            s0, s1 = max(0.0, -k), min(H, u1 - u0 - k)
            if s1 - s0 < 0.05:
                continue
            ua, ub = u0 + k + s0, u0 + k + s1
            za, zb = (z0 + s0, z0 + s1) if sgn == 1 else (z1 - s0, z1 - s1)
            if face == "x":
                rod(wall, ua, za, wall, ub, zb, t / 2, m)
            else:
                rod(ua, wall, za, ub, wall, zb, t / 2, m)
        k += cell


def flat_roof(x0, y0, x1, y1, z, color="#6c5e4e"):
    """A flat roof of beaten clay over reeds (old houses: dark, earthy) with a low lip."""
    box(x0 - 0.1, y0 - 0.1, z, x1 + 0.1, y1 + 0.1, z + 0.3, mat(color, tex="roof"))


def dome(x, y, z, r, color=BLUE, ribs=True, drum=0.0):
    if drum:
        cyl(x, y, z, z + drum, r * 1.02, mat("#c8b898", tex="brick"), n=16)
        z += drum
    ball(x, y, z, r, mat(color, rough=0.35, tex="plain"), sz=1.15, n=16)
    if ribs:
        for k in range(12):
            a = 2 * math.pi * k / 12
            pts = []
            for j in range(7):
                t = j / 6 * math.pi / 2
                pts.append((x + math.cos(a) * r * 1.02 * math.cos(t), y + math.sin(a) * r * 1.02 * math.cos(t),
                            z + r * 1.17 * math.sin(t)))
            for p0, p1 in zip(pts, pts[1:]):
                rod(*p0, *p1, 0.05, mat("#1c5c8c", tex="flat"))
    cyl(x, y, z + r * 1.12, z + r * 1.12 + 0.8, 0.06, mat("#c8a040", metal=0.6, tex="flat"), n=6)


# ---------------------------------------------------------------- low houses

@gkind
def mahalla_house(stage=3):
    """A courtyard house of the old town (mahalla): one storey of ochre adobe with a flat clay roof, a
    wooden aivan (porch) on carved columns facing the yard, a high wall with a carved gate, a vine."""
    plot("yard", seed=21)
    x0, y0, x1, y1, h = 1.5, 1.5, 8.5, 14.0, FH_VILLAGE   # main wing along the back
    if stage == 1:
        duval("x", 14.0, 1.0, 15.0, h=0.8)
        box(x0, y0, 0, x1, y1, 0.9, mat("#a08460", tex="plaster"))
        for k in range(5):
            box(10.0 + k * 0.5, 3.0, 0, 10.4 + k * 0.5, 5.0, 0.3 * (k % 3 + 1), mat("#9c7c58", tex="brick"))
        return
    m = mat("#c8a478", tex="plaster") if stage == 3 else mat("#a08460", tex="plaster")
    box(x0, y0, 0, x1, y1, h, m)
    box(x1, 1.5, 0, 14.5, 5.0, h - 0.02, m)               # side wing
    duval("x", 14.6, 0.5, 15.5)
    duval("y", 15.0, 5.0, 15.0)
    if stage == 2:
        return
    flat_roof(x0, y0, x1, y1, h)
    flat_roof(x1 + 0.1, 1.5, 14.5, 5.0, h + 0.02)
    for k in range(4):                                     # wooden aivan along the yard side
        c = 6.0 + k * 2.4
        cyl(x1 + 1.8, c, 0.3, h, 0.14, mat("#7c5c3c", tex="wood"), n=8)
    box(x1, 5.0, 0, x1 + 2.2, y1, 0.3, mat("#9c8c78", tex="panel"))
    box(x1, 5.0, h, x1 + 2.2, y1, h + 0.2, mat("#7c5c3c", tex="wood"))
    g = glz(GLASS)
    for c in (6.5, 9.5, 12.5):
        put("x", x0, y0, x1, y1, c - 0.6, c + 0.6, 0.8, 2.5, 0, 0.1, mat("#5c7ca0", tex="flat"))
        put("x", x0, y0, x1, y1, c - 0.5, c + 0.5, 0.9, 2.4, 0.1, 0.14, g)
    for c in (10.5, 13.0):
        put("y", 0, 1.5, 14.5, 5.0, c - 0.5, c + 0.5, 0.9, 2.3, 0, 0.12, g)
    # carved double gate in the street wall
    put("y", 0, 0, 16, 14.6, 11.0, 13.0, 0, 2.6, 0.2, 0.3, mat("#6c4c2c", tex="wood"))
    put("y", 0, 0, 16, 14.6, 11.95, 12.05, 0, 2.6, 0.3, 0.33, mat("#3c2c1c", tex="flat"))
    trellis(10.0, 6.5, 13.5, 11.5)
    box(11.0, 8.0, 0, 13.0, 9.6, 0.45, mat("#a08c70", tex="wood"))       # topchan (sitting platform)
    crown_tree(4.5, 3.5, h=6.0, r=2.0)


@gkind
def south_villa(stage=3):
    """A two-storey whitewashed house with a wooden gallery on the upper floor, a low tin roof, a garden
    behind a wall."""
    plot("yard", seed=22)
    x0, y0, x1, y1, fh = 3.0, 2.0, 11.0, 12.0, FH
    if stage < 3:
        site.house(x0, y0, x1, y1, 0.5, stage, fh, "#a89c84", tex="brick", win_w=1.1, win_h=1.6, pitch=2.5)
        return
    wall = mat(WHITE, tex="plaster") if stage == 3 else mat("#a89c84", tex="brick")
    box(x0, y0, 0, x1, y1, 0.5, mat("#8c8478"))
    box(x0, y0, 0.5, x1, y1, 0.5 + 2 * fh, wall)
    top = 0.5 + 2 * fh
    g = glz(GLASS if stage == 3 else HOLE)
    for face in ("x", "y"):
        wins(face, x0, y0, x1, y1, 0.5, 2, fh, g, w=1.1, h=1.6, sill=0.8, pitch=2.5,
             frame=mat("#4c7ca0") if stage == 3 else None)
    # gallery on the +Y side, upstairs, on wooden posts
    box(x0, y1, 0.5 + fh, x1, y1 + 1.6, 0.5 + fh + 0.2, mat("#7c5c3c", tex="wood"))
    for k in range(5):
        c = x0 + 0.3 + k * (x1 - x0 - 0.6) / 4
        box(c - 0.1, y1 + 1.4, 0, c + 0.1, y1 + 1.6, top, mat("#7c5c3c", tex="wood"))
    put("y", x0, y0, x1, y1, x0, x1, 0.5 + fh + 0.2, 0.5 + fh + 1.1, 1.5, 1.6, mat("#e8e0d0", tex="wood"))
    # low hipped roof of galvanised roof iron (docs/design/ROOF_RESEARCH.md: slate or roof iron in Soviet Uzbekistan)
    r = roofs.roof(x0, y0, x1, y1 + 1.6, top, 1.4, cover="tin", paint="zinc", shape="hip", over=0.5, seed=21,
                   fascia="#d8d0c0", gutter=True)
    roofs.stack(5.0, 4.5, r.z_at(5.0, 4.5), h=1.0, w=0.55, color="#a8604c", plaster=WHITE, cap="hood", seed=1)
    roofs.tv_mast(7.0, 8.0, r.z_at(7.0, 8.0), h=3.2, along="y", seed=21)
    duval("y", 15.2, 0.5, 15.5, h=1.8, color="#d8d0c0")
    duval("x", 14.6, 0.5, 15.2, h=1.8, color="#d8d0c0")
    for (x, y) in ((13.0, 4.0), (13.5, 9.5)):
        crown_tree(x, y, h=4.5, r=1.6, color="#5c7840")
    poplar(1.0, 1.0, h=11.0)
    poplar(1.0, 6.0, h=10.0)


@gkind
def south_cottage(stage=3):
    """A one-storey brick house painted pale blue with a veranda, a garden of fruit trees and vines."""
    plot("yard", seed=23)
    x0, y0, x1, y1, h = 3.5, 3.0, 10.5, 11.0, 0.6 + FH_VILLAGE
    if stage == 1:
        box(x0, y0, 0, x1, y1, 0.6, mat("#8c8478", tex="panel"))
        site.shell(x0, y0, x1, y1, 0.6, 1, FH_VILLAGE, wall="#a8604c", tex="brick", win_w=1.1, win_h=1.4, pitch=2.4, seed=23)
        return
    wall = mat("#bcc8cc", tex="plaster") if stage == 3 else mat("#a8604c", tex="brick")
    box(x0, y0, 0, x1, y1, 0.6, mat("#8c8478"))
    box(x0, y0, 0.6, x1, y1, h, wall)
    g = glz(GLASS if stage == 3 else HOLE)
    for face in ("x", "y"):
        wins(face, x0, y0, x1, y1, 0.6, 1, h, g, w=1.1, h=1.4, sill=0.8, pitch=2.4,
             frame=mat(WHITE) if stage == 3 else None)
    if stage == 2:                                         # rafters and boarding on, no slates yet
        roofs.roof(x0, y0, x1, y1, h, 1.8, cover="boards", fresh=True, along="y", over=0.3, seed=22,
                   gable_m=mat("#a8604c", tex="brick"), fascia="#a08c6c", ridge=False)
        return
    box(x1, 4.5, 0, x1 + 2.2, 9.5, 0.6, mat("#9c948c", tex="panel"))
    for c in (4.7, 7.0, 9.3):
        box(x1 + 2.0, c - 0.1, 0.6, x1 + 2.2, c + 0.1, h, mat(WHITE, tex="wood"))
    roofs.roof(x1, 4.4, x1 + 2.2, 9.6, h - 0.2, 0.5, cover="tin", paint="zinc", shape="shed", along="y", over=0.15,
               seed=23, fascia=WHITE)
    # one-storey house: grey asbestos slate on a low hipped roof
    r = roofs.roof(x0, y0, x1, y1, h, 1.8, cover="slate", shape="hip", over=0.5, seed=22, fascia="#c8c4b8")
    roofs.stack(6.0, 5.5, r.z_at(6.0, 5.5), h=0.9, w=0.55, color="#a8604c", cap="pipe", seed=2)
    trellis(3.5, 12.0, 9.5, 14.2, h=2.2)
    for (x, y) in ((13.5, 3.0), (13.5, 7.0), (13.5, 11.0)):
        crown_tree(x, y, h=3.6, r=1.2, color="#5c7c40")
    box(G0 + 0.4, 0.5, 0, 15.5, 0.6, 1.3, mat("#6c6c64", tex="metal"))      # wire fence


@gkind
def south_hall(stage=3):
    """The church slot: a fourteenth-century mausoleum, kept by the republic as a museum: a tall portal
    (pishtaq) with blue and white tiles, a ribbed turquoise dome on a drum."""
    plot("paved", ditch=False, seed=24)
    x0, y0, x1, y1, h = 3.0, 3.0, 12.0, 12.0, 7.0
    brick = mat("#c4a47c", tex="brick")
    box(x0, y0, 0, x1, y1, h, brick)
    # tile bands
    for z in (h - 1.2, h - 0.5):
        faces_box(x0, y0, x1, y1, z, z + 0.4, mat(BLUE, tex="flat"), out=0.05)
    # portal on +X, taller than the cube
    c, w, ph = 7.5, 6.5, 11.0
    put("x", x0, y0, x1, y1, c - w / 2, c + w / 2, 0, ph, 0, 1.0, brick)
    put("x", x0, y0, x1, y1, c - 1.6, c + 1.6, 0, 5.5, 1.0, 1.05, mat("#3c3430", tex="flat"))      # niche
    put("x", x0, y0, x1, y1, c - 1.6, c + 1.6, 5.5, 6.7, 0.7, 1.02, mat("#3c3430", tex="flat"))
    for (u0, u1, z0, z1) in ((c - w / 2, c - w / 2 + 0.6, 0, ph), (c + w / 2 - 0.6, c + w / 2, 0, ph),
                             (c - w / 2, c + w / 2, ph - 0.8, ph), (c - 2.1, c - 1.6, 0, 7.2), (c + 1.6, c + 2.1, 0, 7.2),
                             (c - 2.1, c + 2.1, 6.7, 7.2)):
        put("x", x0, y0, x1, y1, u0, u1, z0, z1, 1.0, 1.08, mat(BLUE, tex="flat"))
    rnd = random.Random(5)
    for i in range(6):                                     # mosaic flecks in the spandrels
        for j in range(3):
            u = c - w / 2 + 0.8 + i * 0.9
            if c - 2.1 < u < c + 2.1 and j < 2:
                continue
            put("x", x0, y0, x1, y1, u, u + 0.4, 7.4 + j * 0.9, 7.8 + j * 0.9, 1.08, 1.12,
                mat(rnd.choice((TURQ, WHITE, "#d8b048")), tex="flat"))
    put("x", x0, y0, x1, y1, c - 0.9, c + 0.9, 0, 2.8, 1.04, 1.1, mat("#6c4c2c", tex="wood"))
    for u in (c - w / 2 + 0.3, c + w / 2 - 0.3):           # little corner minarets (guldasta)
        p = (x1 + 0.9, u)
        cyl(p[0], p[1], ph, ph + 1.4, 0.35, brick, n=10)
        ball(p[0], p[1], ph + 1.4, 0.4, mat(TURQ, tex="plain"), n=10)
    # drum and dome
    dome(7.5, 7.5, h, 3.4, color=TURQ, drum=2.4)
    text("МУЗЕЙ", x1 + 1.1, c - 1.3, 5.9, 0.55, mat("#e8e4dc", tex="flat"), face="x", width=2.6)
    for (x, y) in ((1.0, 13.0), (13.5, 1.0)):
        poplar(x, y, h=10.0)


@gkind
def south_house2(stage=3):
    """A 1950s two-storey house of yellow brick with an arcaded veranda on both floors and a hipped roof
    of roof iron painted red-brown (Tashkent's old Russian quarter)."""
    plot("yard", seed=25)
    x0, y0, x1, y1, fh = 3.0, 2.5, 11.5, 12.0, FH_PUBLIC
    wall = "#d4b47c"
    if stage < 3:
        site.house(x0, y0, x1, y1, 0.8, stage, fh, wall, tex="brick", win_w=1.1, win_h=1.7, pitch=2.4)
        return
    top = 0.8 + 2 * fh
    box(x0, y0, 0, x1, y1, 0.8, mat("#8c8478", tex="panel"))
    box(x0, y0, 0.8, x1, y1, top, mat(wall, tex="brick") if stage == 3 else mat("#b8a080", tex="brick"))
    g = glz(GLASS if stage == 3 else HOLE)
    for face in ("x", "y"):
        wins(face, x0, y0, x1, y1, 0.8, 2, fh, g, w=1.1, h=1.7, sill=0.8, pitch=2.4,
             frame=mat(WHITE) if stage == 3 else None, arch=True)
    # two-storey arcade on +X
    box(x1, 4.0, 0, x1 + 2.0, 10.5, 0.8, mat("#9c948c", tex="panel"))
    for fl in range(2):
        z = 0.8 + fl * fh
        box(x1, 4.0, z + fh - 0.5, x1 + 2.0, 10.5, z + fh, mat(WHITE, tex="plaster"))
        for k in range(4):
            c = 4.2 + k * 2.03
            box(x1 + 1.6, c - 0.2, z, x1 + 2.0, c + 0.2, z + fh - 0.5, mat(WHITE, tex="plaster"))
        if fl:
            box(x1 + 1.8, 4.0, z, x1 + 2.0, 10.5, z + 0.9, mat(WHITE, tex="plaster"))
    r = roofs.roof(x0, y0, x1 + 2.0, y1, top, 2.4, cover="tin", paint="red", shape="hip", over=0.5, seed=25,
                   fascia=WHITE, gutter=True)
    roofs.stack(6.0, 6.0, r.z_at(6.0, 6.0), h=1.1, w=0.6, color="#a8604c", plaster=wall, cap="slab", seed=3)
    roofs.tv_mast(8.0, 9.0, r.z_at(8.0, 9.0), h=3.0, along="x", seed=25)
    duval("y", 15.0, 0.5, 15.5, h=1.6, color="#d8d0c0")
    crown_tree(1.5, 13.5, h=5.0, r=1.6)
    poplar(14.5, 1.0, h=11.0)


# ---------------------------------------------------------------- flats and offices

def sun_block(x0, y0, x1, y1, floors, fh, wall, stage, z0=0.9, screens=(), fins=False, roof=WHITE, win_w=1.3):
    """A panel block of the south: deep loggias behind ganch screens on the sunny faces, optional
    concrete fins. screens = (face, u0, u1) stacks of screened loggias. Returns the top."""
    built = floors if stage >= 2 else max(1, floors // 3)
    if stage < 3:
        return site.house(x0, y0, x1, y1, z0, built, fh, wall, win_w=win_w, win_h=1.5, sill=0.75, pitch=2.8)
    w = mat(wall, tex="panel")
    box(x0, y0, 0, x1, y1, z0, mat("#8c8478"))
    top = z0 + built * fh
    box(x0, y0, z0, x1, y1, top, w)
    windows(x0, y0, x1, y1, z0, built, fh, glz(GLASS if stage == 3 else HOLE), w=win_w, h=1.5, sill=0.75, pitch=2.8)
    bands(x0, y0, x1, y1, z0, built, fh, mat("#a89c88"), t=0.16, out=0.04)
    for face, u0, u1 in screens:
        put(face, x0, y0, x1, y1, u0, u1, z0, top, 0, 0.02, mat("#3c3830", tex="flat"))
        for fl in range(built):
            z = z0 + fl * fh
            put(face, x0, y0, x1, y1, u0, u1, z - 0.1, z + 0.1, 0, 1.1, mat(WHITE, tex="panel"))
            grille(face, x0, y0, x1, y1, u0 + 0.1, u1 - 0.1, z + 0.1, z + fh - 0.1, d=0.95)
        put(face, x0, y0, x1, y1, u0, u1, top - 0.1, top + 0.1, 0, 1.1, mat(WHITE, tex="panel"))
    if fins:
        for face in ("x", "y"):
            a, b = (y0, y1) if face == "x" else (x0, x1)
            n = max(2, int((b - a) / 1.4))
            for i in range(n + 1):
                c = a + (b - a) * i / n
                if any(f == face and u0 - 0.2 < c < u1 + 0.2 for f, u0, u1 in screens):
                    continue
                put(face, x0, y0, x1, y1, c - 0.1, c + 0.1, z0, top, 0, 0.8, mat(WHITE, tex="panel"))
            for fl in range(1, built):
                z = z0 + fl * fh
                put(face, x0, y0, x1, y1, a, b, z - 0.08, z + 0.08, 0, 0.8, mat(WHITE, tex="panel"))
    parapet(x0, y0, x1, y1, top, mat(roof))
    return top


@gkind
def tashkent9(stage=3):
    """9-storey block of the Tashkent series (after the 1966 earthquake): ochre panels, white ganch
    screens over the loggias, a water tank on the roof."""
    plot("yard" if stage == 3 else "site", seed=26)
    if stage == 1:
        top = sun_block(3.0, 2.5, 13.0, 14.0, 9, 2.8, OCHRE, 1)
        crane(1.2, 1.2, top + 6, jib=9)
        return
    top = sun_block(3.0, 2.5, 13.0, 14.0, 9, 2.8, OCHRE, stage, screens=(("y", 4.0, 7.0), ("y", 9.0, 12.0), ("x", 6.5, 10.0)))
    if stage < 3:
        crane(1.2, 1.2, top + 5, jib=9)
        return
    roofs.machine_room(5.0, 5.0, 9.0, 8.0, top, 2.4, mat(OCHRE, tex="panel"), seed=41)
    cyl(10.5, 6.0, top, top + 2.8, 1.0, mat("#8c8c88", metal=0.5, tex="metal"), n=12)
    box(13.0, 7.0, 0.9, 14.6, 9.0, 3.2, mat(WHITE, tex="panel"))
    tar_roof(13.0, 7.0, 14.6, 9.0, 3.2, seed=42, t=0.05)
    poplar(1.0, 1.0, 12.0)
    poplar(1.0, 15.0, 11.0)
    poplar(15.0, 1.0, 12.0)
    crown_tree(14.6, 12.5, h=5.5, r=1.7)
    for (bx, by) in ((14.4, 4.5), (8.0, 15.0), (5.0, 15.0)):
        bush(bx, by, 0.7, seed=int(bx + by))


@gkind
def ganch5(stage=3):
    """1973 5-storey block: white panels, every loggia behind a ganch screen, a mosaic on the end wall."""
    plot("yard" if stage == 3 else "site", seed=27)
    if stage == 1:
        site.house(2.5, 2.0, 13.5, 14.0, 0.9, 2, 2.8, "#d8d4c8", crane=(1.2, 1.2, 6, "y", 9))
        return
    top = sun_block(2.5, 2.0, 13.5, 14.0, 5, 2.8, "#d8d4c8", stage,
                    screens=(("y", 3.5, 6.5), ("y", 9.5, 12.5), ("x", 3.5, 6.5), ("x", 9.5, 12.5)))
    if stage < 3:
        crane(1.2, 1.2, top + 5, jib=9)
        return
    town.mosaic("y", 13.5, 14.0, 9.0, 7.2, 1.5, 12.75, motif_cotton, cell=0.2, seed=3)   # cotton, tall panel
    poplar(1.0, 15.0, 11.0)
    crown_tree(13.8, 3.0, h=5.0, r=1.6)
    crown_tree(15.0, 15.0, h=4.6, r=1.4)
    for (bx, by) in ((14.6, 7.5), (14.6, 11.0), (4.0, 15.2)):
        bush(bx, by, 0.7, seed=int(bx * 3 + by))


@gkind
def brise4(stage=3):
    """1962 4-storey block: a Khrushchyovka for the heat, its windows in an egg-crate of concrete fins."""
    plot("yard" if stage == 3 else "site", seed=28)
    if stage == 1:
        site.house(3.0, 2.0, 13.0, 14.0, 0.9, 1, 2.8, "#9cc0b8", seed=9)
        return
    top = sun_block(3.0, 2.0, 13.0, 14.0, 4, 2.8, "#9cc0b8", stage, fins=True, roof="#d8d4c8")
    if stage < 3:
        crane(1.2, 1.2, top + 6, jib=9)
        return
    for c in (5.5, 10.5):
        box(13.0, c - 0.9, 0.9, 14.4, c + 0.9, 3.1, mat(WHITE, tex="panel"))
    crown_tree(13.8, 12.0, h=5.0, r=1.7)
    poplar(1.0, 1.0, 11.0)
    crown_tree(14.6, 2.6, h=4.5, r=1.4)
    for (bx, by) in ((14.4, 8.0), (6.0, 15.0), (10.0, 15.0)):
        bush(bx, by, 0.7, seed=int(bx * 5 + by))


@gkind
def flats4(stage=3):
    """A 4-storey block of yellow brick with arched loggias (1950s), flat roof with a cornice."""
    plot("yard" if stage == 3 else "site", seed=29)
    x0, y0, x1, y1, fh, z0 = 2.5, 2.5, 13.0, 13.5, FH_PUBLIC, 0.8
    wall = "#d0ac74"
    if stage == 1:
        site.house(x0, y0, x1, y1, z0, 1, fh, wall, tex="brick", win_w=1.2, win_h=1.7, pitch=2.4)
        return
    top = block(x0, y0, x1, y1, 4, fh, wall, stage, tex="brick", plinth="#8c8478", plinth_h=z0, win_w=1.2,
                win_h=1.7, pitch=2.4, frame=WHITE)
    if stage < 3:
        scaffold(x0, y0, x1, y1, 0, top)
        raw_top(x0, y0, x1, y1, top)
        return
    for fl in range(1, 4):
        z = z0 + fl * fh
        for face, c in (("y", 5.5), ("y", 10.0), ("x", 8.0)):
            put(face, x0, y0, x1, y1, c - 1.3, c + 1.3, z - 0.1, z + 0.05, 0, 1.0, mat(WHITE))
            put(face, x0, y0, x1, y1, c - 1.3, c - 1.05, z, z + fh - 0.1, 0.75, 1.0, mat(WHITE))
            put(face, x0, y0, x1, y1, c + 1.05, c + 1.3, z, z + fh - 0.1, 0.75, 1.0, mat(WHITE))
            put(face, x0, y0, x1, y1, c - 1.3, c + 1.3, z + fh - 0.6, z + fh - 0.1, 0.75, 1.0, mat(WHITE))
            grille(face, x0, y0, x1, y1, c - 1.05, c + 1.05, z, z + 1.0, d=0.85, cell=0.35)
    door("x", x0, y0, x1, y1, 5.0, z0 - 0.3)
    door("x", x0, y0, x1, y1, 11.0, z0 - 0.3)
    cornice(x0, y0, x1, y1, top, mat(WHITE), out=0.4, h=0.5)
    tar_roof(x0 + 0.3, y0 + 0.3, x1 - 0.3, y1 - 0.3, top + 0.5, seed=43)
    roof_bits(x0, y0, x1, y1, top + 0.6, seed=8, vents=2, ants=2)
    poplar(1.0, 1.0, 11.0)
    poplar(14.6, 14.6, 9.0)
    crown_tree(14.6, 2.0, h=5.0, r=1.6)
    for (bx, by) in ((14.2, 8.0), (8.0, 14.6)):
        bush(bx, by, 0.7, seed=int(bx + by * 3))


@gkind
def hotel_uzb(stage=3):
    """2 x 1 tiles: the 1974 hotel Uzbekistan - a 16-storey slab whose whole front is a white ganch
    lattice of concrete, on a glazed podium; the name on top."""
    x0, y0, x1, y1, fh, n = 3.0, 4.0, 29.0, 12.0, FH_PUBLIC, 15
    # plot over both tiles (build() clips to one); the ditch and poplars along the street
    z = 0.002
    box(G0, G0, 0, TILE + G1, G1, z, mat("#b4aca0" if stage == 3 else "#a0845c", tex="panel" if stage == 3 else "roof"))
    aryk("x", 15.0, G0, TILE + G1)
    if stage == 1:
        site.house(1.5, 2.0, 30.5, 14.0, 0.3, 2, 2.1, RAW, frame=True, pitch=4.0, win_w=2.6, win_h=1.3, sill=0.5, seed=74,
                   scaf=False)
        crane(16.0, 2.0, 22.0, jib=10)
        return
    if stage == 2:
        site.shell(1.5, 2.0, 30.5, 14.0, 0.0, 2, 2.25, wall=RAW, pitch=4.0, win_w=2.6, win_h=1.4, sill=0.5, seed=74, n_open=0)
        box(1.8, 2.3, 4.45, 30.2, 13.7, 4.55, mat("#b8b4a8", tex="panel"))
        top = site.shell(x0, y0, x1, y1, 4.5, 9, fh, wall="#d8d0c0", pitch=2.0, win_w=1.4, win_h=1.6, sill=0.7, seed=75,
                         frame=True)
        site.yard(1.5, 2.0, 30.5, 14.0, seed=74)
        crane(16.0, 2.0, top + 5, jib=10)
        return
    built = n
    box(1.5, 2.0, 0, 30.5, 14.0, 4.5, mat("#3c3c40", tex="flat") if stage == 3 else mat(RAW, tex="panel"))
    if stage == 3:
        ribbon("y", 1.5, 2.0, 30.5, 14.0, 0.3, 3.6, glz(GLASS2), mull_pitch=2.0)
        ribbon("x", 1.5, 2.0, 30.5, 14.0, 0.3, 3.6, glz(GLASS2), mull_pitch=2.0)
        parapet(1.5, 2.0, 30.5, 14.0, 4.5, mat(WHITE))
    zt = 4.5
    top = zt + built * fh
    box(x0, y0, zt, x1, y1, top, mat("#3c3830", tex="flat") if stage == 3 else mat(RAW, tex="panel"))
    windows(x0, y0, x1, y1, zt, built, fh, glz(GLASS if stage == 3 else HOLE), w=1.4, h=1.6, sill=0.7, pitch=2.0)
    # the lattice: horizontal slabs, vertical fins, and a ganch rhomb in every bay of the long +Y face
    w = mat("#e4dccc", tex="panel")
    for fl in range(built + 1):
        zz = zt + fl * fh
        put("y", x0, y0, x1, y1, x0, x1, zz - 0.12, zz + 0.12, 0, 0.9, w)
        put("x", x0, y0, x1, y1, y0, y1, zz - 0.12, zz + 0.12, 0, 0.9, w)
    for i in range(14):
        u = x0 + i * 2.0
        put("y", x0, y0, x1, y1, u - 0.1, u + 0.1, zt, top, 0, 0.9, w)
    for i in range(5):
        u = y0 + i * 2.0
        put("x", x0, y0, x1, y1, u - 0.1, u + 0.1, zt, top, 0, 0.9, w)
    for fl in range(built):
        zz = zt + fl * fh
        for i in range(13):
            u = x0 + 1.0 + i * 2.0
            pts = [(u, zz + 0.3), (u + 0.75, zz + fh / 2), (u, zz + fh - 0.3), (u - 0.75, zz + fh / 2), (u, zz + 0.3)]
            for (ua, za), (ub, zb) in zip(pts, pts[1:]):
                rod(ua, y1 + 0.85, za, ub, y1 + 0.85, zb, 0.06, w)
    cap(x0, y0, x1, y1, top, h=0.9, m_wall=w)
    tar_roof(x0 + 0.3, y0 + 0.3, x1 - 0.3, y1 - 0.3, top, seed=44)
    box(12.0, 6.0, top, 20.0, 10.0, top + 3.4, w)
    tar_roof(11.9, 5.9, 20.1, 10.1, top + 3.4, seed=45, t=0.15)
    text("УЗБЕКИСТАН", 26.0, y1 + 0.3, top + 1.1, 2.0, mat("#2c7cbc", emit=0.3, tex="flat"), face="y", width=20.0)
    poplar(1.2, 1.2, 12.0)
    poplar(30.6, 1.2, 12.0)


def panjara(face, x0, y0, x1, y1, a, b, z, fh, n, m, d=0.45, t=0.24):
    """One storey of a precast sun screen, n bays wide between a and b, standing d out from the wall: in every bay a slab with one
    pointed-arch opening and a low lattice in its foot. Coarse on purpose: a bay is 2.8 m wide, so at 1x it stays a row of
    openings and never turns into a moire."""
    wall = (x1 if face == "x" else y1) + d
    w = (b - a) / n

    def P(u, zz, out):
        return (wall + out, u, zz) if face == "x" else (u, wall + out, zz)
    r, zs, zp = w / 2 - 0.25, z + fh * 0.52, z + fh - 0.3                   # half width, where the arch springs, its point
    arc = [(r * (1 - q ** 1.9), zs + (zp - zs) * q) for q in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)]
    for i in range(n):
        c = a + w * (i + 0.5)
        edge = [(c - r, z + 0.16)] + [(c - u, zz) for u, zz in arc] + [(c + u, zz) for u, zz in reversed(arc[:-1])] + [(c + r, z + 0.16)]
        k = len(edge)
        for sgn in (-1, 1):                                                 # the slab: a strip from each jamb out to the fin
            half = edge[:k // 2 + 1] if sgn < 0 else edge[k // 2:][::-1]
            v = [P(u, zz, t) for u, zz in half] + [P(c + sgn * w / 2, zz, t) for _, zz in half]
            v += [P(c, z + fh - 0.12, t), P(c + sgn * w / 2, z + fh - 0.12, t)]
            h = len(half)
            f = [(j, j + 1, h + j + 1, h + j) for j in range(h - 1)] + [(h - 1, 2 * h, 2 * h + 1, 2 * h - 1)]
            mesh(v, f, m, "panjara")
        v = [P(u, zz, t) for u, zz in edge] + [P(u, zz, 0.0) for u, zz in edge]        # the reveal
        mesh(v, [(j, j + 1, k + j + 1, k + j) for j in range(k - 1)], m, "reveal")
        z1, bars = z + 0.85, 5
        put(face, x0, y0, x1, y1, c - r, c + r, z1, z1 + 0.1, d + 0.05, d + 0.17, m)
        for j in range(bars):
            ua, ub = c - r + 2 * r * j / bars, c - r + 2 * r * (j + 1) / bars
            rod(*P(ua, z + 0.16, 0.11), *P(ub, z1, 0.11), 0.045, m)
            rod(*P(ub, z + 0.16, 0.11), *P(ua, z1, 0.11), 0.045, m)


@gkind
def ministry_uzb(stage=3):
    """A ministry of the 1970s in Tashkent: nine storeys of offices behind a coarse panjara of precast concrete, each storey a
    ledge that throws a shadow on the glass, closed corner piers, a glazed ground floor behind columns, a sunk attic storey with a
    strip of dull turquoise tiles, a cornice slab, on the roof the lift machine room, cooling units and the parapet.
    About ten stand in one city: no flag, no letters, no strong colour."""
    plot("paved" if stage == 3 else "site", seed=31)
    x0, y0, x1, y1, fh, n, z0 = 3.0, 3.0, 13.0, 13.0, FH_PUBLIC, 9, 0.6
    lobby, attic = FH_SHOP, 2.4
    zt = z0 + lobby                                          # where the office storeys start
    pale, ledge, wall = mat("#d6caac", tex="panel"), mat("#e2dbc8", tex="panel"), "#c8c0ae"
    pier = 0.8                                               # the closed corner
    if stage < 3:
        floors = 2 if stage == 1 else 6
        top = site.house(x0, y0, x1, y1, z0, floors, fh, wall, frame=True, pitch=2.5, win_w=1.9, win_h=1.9, sill=0.7, seed=31,
                         crane=(1.2, 1.2, 9 if stage == 1 else 5, "y", 9), scaf=stage == 1)
        if stage == 2:                                       # ledges and screens follow the frame up, two storeys behind it
            for fl in range(1, 4):
                z = z0 + fl * fh
                for face in ("x", "y"):
                    a, b = (y0, y1) if face == "x" else (x0, x1)
                    put(face, x0, y0, x1, y1, a, b + (0.7 if face == "x" else 0.0), z - 0.14, z + 0.14, 0, 0.7, ledge)
                    if fl < 3:
                        panjara(face, x0, y0, x1, y1, a + pier, b - pier, z, fh, 3, pale)
        return
    # ground floor: dark glass set back behind columns, the entrance on the left front
    box(x0 - 0.8, y0 - 0.8, 0, x1 + 0.9, y1 + 0.9, z0, mat("#b8b0a0", tex="panel"))
    for k in range(3):
        box(x1 + 0.9, 5.4, 0, x1 + 1.9 - k * 0.33, 10.6, z0 * (k + 1) / 4, mat("#c0b8a8", tex="panel"))
    box(x0, y0, z0, x1 - 1.2, y1 - 1.2, zt, mat("#50483e", tex="panel"))
    for face in ("x", "y"):
        ribbon(face, x0, y0, x1 - 1.2, y1 - 1.2, z0 + 0.3, lobby - 0.9, glz(GLASS2), mull_pitch=1.6)
    for c in (0.45, 3.35, 6.65, 9.55):
        put("x", x0, y0, x1, y1, y0 + c - 0.32, y0 + c + 0.32, z0, zt, -0.6, 0.0, pale)
        if c < 9:
            put("y", x0, y0, x1, y1, x0 + c - 0.32, x0 + c + 0.32, z0, zt, -0.6, 0.0, pale)
    door("x", x0, y0, x1 - 1.2, y1, 8.0, z0, w=2.2, h=2.5, canopy=False)
    box(x1 - 0.2, 5.8, zt - 1.0, x1 + 2.0, 10.2, zt - 0.72, ledge)                      # canopy on two posts
    for c in (6.1, 9.9):
        cyl(x1 + 1.7, c, z0 * 0.2, zt - 1.0, 0.1, mat("#8c8a84", metal=0.4, tex="metal"), n=8)
    # the office storeys
    # calm glass: two dark tones, one in five paler behind curtains; no lit rooms, the panes are too large for that
    pane = [mat(c, rough=0.25, tex="flat") for c in ("#434c5a", "#4b5666", "#434c5a", "#5d6670")]
    top = zt + (n - 1) * fh
    box(x0, y0, zt, x1, y1, top, mat(wall, tex="panel"))
    for face in ("x", "y"):
        a, b = (y0, y1) if face == "x" else (x0, x1)
        w = (b - a - 2 * pier) / 3
        for fl in range(n - 1):
            z = zt + fl * fh
            for i in range(3):                               # a pane per bay, light parapet wall under it
                c = a + pier + w * (i + 0.5)
                put(face, x0, y0, x1, y1, c - w / 2 + 0.16, c + w / 2 - 0.16, z + 0.5, z + fh - 0.3, 0, 0.06, pane[(fl * 5 + i * 3 + (face == "y") * 2) % 11 % 4])
                put(face, x0, y0, x1, y1, c - 0.05, c + 0.05, z + 0.5, z + fh - 0.3, 0.06, 0.1, mat("#a8aaa4", tex="flat"))
            panjara(face, x0, y0, x1, y1, a + pier, b - pier, z, fh, 3, pale)
        for i in range(4):                                   # fins between the bays
            c = a + pier + w * i
            put(face, x0, y0, x1, y1, c - 0.13, c + 0.13, zt, top, 0, 0.66, pale)
    for fl in range(n):                                      # the ledges, round the corner
        z = zt + fl * fh
        put("x", x0, y0, x1, y1, y0, y1 + 0.8, z - 0.16, z + 0.16, 0, 0.8, ledge)
        put("y", x0, y0, x1, y1, x0, x1, z - 0.16, z + 0.16, 0, 0.8, ledge)
    for face in ("x", "y"):                                  # closed corners, flush with the screen
        a, b = (y0, y1) if face == "x" else (x0, x1)
        for u0, u1 in ((a, a + pier - 0.13), (b - pier + 0.13, b + (0.6 if face == "x" else 0.0))):
            put(face, x0, y0, x1, y1, u0, u1, zt, top, 0, 0.6, pale)
    # attic: a low storey set back, small openings, the tile strip, the cornice slab over it
    box(x0 + 0.1, y0 + 0.1, top, x1 + 0.1, y1 + 0.1, top + attic, pale)
    for face in ("x", "y"):
        a = y0 if face == "x" else x0
        put(face, x0, y0, x1 + 0.1, y1 + 0.1, a + 0.3, a + 9.9, top + 0.55, top + 1.55, 0, 0.05, mat("#5c868a", tex="panel"))
        for k in range(9):
            put(face, x0, y0, x1 + 0.1, y1 + 0.1, a + 0.55 + k * 1.06, a + 1.15 + k * 1.06, top + 0.75, top + 1.35, 0.05, 0.09, mat("#3a4a50", tex="flat"))
    zr = top + attic
    box(x0 - 0.3, y0 - 0.3, zr, x1 + 0.9, y1 + 0.9, zr + 0.3, ledge)
    cap(x0 - 0.1, y0 - 0.1, x1 + 0.7, y1 + 0.7, zr + 0.3, h=0.55, m_wall=pale)
    rt = tar_roof(x0 + 0.2, y0 + 0.2, x1 + 0.4, y1 + 0.4, zr + 0.3, seed=46)
    roofs.machine_room(4.4, 4.2, 8.6, 8.0, rt, 2.7, mat("#cbc3b2", tex="panel"), seed=5)
    antenna(5.2, 7.2, rt + 2.9, h=3.0)
    from models.industry_detail import vent_unit
    vent_unit(9.8, 4.6, 12.2, 6.8, rt, h=1.3)
    vent_unit(5.0, 9.8, 7.4, 11.8, rt, h=1.3)
    for x, y in ((10.6, 9.4), (10.6, 11.4)):
        roofs.vent_stack(x, y, rt, h=0.8, w=0.6, brick=False)
    roofs.roof_hatch(9.4, 8.2, rt)
    poplar(0.8, 15.0, 11.0)
    poplar(15.0, 0.8, 11.0)
