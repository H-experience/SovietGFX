"""Soviet town buildings. build(kind=..., stage=1|2|3, **options); stage 3 is finished.

Everything sits on a 16 x 16 m tile with (0, 0) at the north corner. Colours are picked
close to DOS palette entries so they survive the conversion to 8 bit.
"""
import random

import bpy
import kit
from models import site
from models import roofs
from kit import box, cyl, cone, gable, hip, mat, windows, bands, text, rod, ball

CONCRETE, RAW, HOLE = "#a8a8a8", "#949494", "#242424"
GLASS, GLASS2 = "#40405c", "#505074"
CRANE = "#b85a2c"          # faded orange-red

# ---- standards shared by every town building (bld.py, town.py, monuments.py, climate_*.py) ----------
# One storey height for the whole set, floor to floor:
FH = 2.8           # panel and brick housing: Khrushchyovka, 9- and 12-storey blocks, towers, barracks
FH_PUBLIC = 3.3    # Stalinist and pre-revolution buildings, offices, schools, clinics, hotels
FH_SHOP = 4.2      # a ground floor of shops, a lobby or a restaurant under housing / offices
FH_VILLAGE = 3.0   # the one storey of a log or brick village house (eaves height above the plinth)
PLINTH = 0.9       # the raised ground floor of a block of flats
# Flat roofs: a mix, so that a skyline is not one black (docs/guide/design.md). field, darker strips, lighter patches:
BITUMEN, BITUMEN2, PATCH, GRAVEL = "#34302b", "#28241f", "#4a443c", "#55504a"
ROOF_PAL = {
    "bitumen": (BITUMEN, BITUMEN2, PATCH),                 # a fresh coat of tar
    "ruberoid": ("#4c4945", "#3c3935", "#5c5851"),         # roofing felt weathered grey
    "gravel": ("#5f594f", "#4a453d", "#6e675b"),           # felt with gravel bedded in the tar
    "aluminium": ("#70757a", "#5c6064", "#82878a"),        # felt with aluminium paint (БТ-177), gone dull
}
# which roof a building has: by kind, or kind:v. Not listed = bitumen (industry, stations). Parts of one
# building always share it. build() of every town module calls set_roof().
ROOF_OF = dict(
    khrushchyovka="ruberoid", panel9="ruberoid", brick_khrushchyovka="gravel", modern_office="gravel",
    house_of_soviets="ruberoid", palace="gravel", tile_tower="bitumen",
    smallflats="gravel", tower="gravel", univermag="gravel", hotel="ruberoid", dom_byta="ruberoid", stalin_arch="ruberoid",
    admin85="aluminium", cinema="aluminium", stalinka="ruberoid",
    north_flats="ruberoid", admin9="gravel", polar_tower="aluminium", hotel_tower="ruberoid", trading_house="aluminium",
    dk="ruberoid", hotel_north="gravel", modern_store="ruberoid", color_tower="ruberoid", long_slab="gravel",
    tashkent9="ruberoid", ganch5="gravel", brise4="aluminium", flats4="ruberoid", hotel_uzb="gravel", ministry_uzb="aluminium")
ROOF_OF.update({"ministry:admin": "aluminium", "ministry:nii": "bitumen", "constructivist:grey": "gravel",
                "constructivist:pink": "ruberoid"})
_roof = ["bitumen"]


def set_roof(kind, v=None):
    """Choose the flat roofs (tar_roof) of the building that is built next."""
    _roof[0] = ROOF_OF.get("%s:%s" % (kind, v)) or ROOF_OF.get(kind, "bitumen")


CAP = "#3c3b39"            # galvanised flashing gone dark on parapets
TIN_GREEN, TIN_RED, TIN_GREY = "#4c5a40", "#6c4a3e", "#5a5a58"   # muted painted metal pitched roofs


_CALM = {}


def glz(c):
    """Window glass, or a dark hole while the building is going up. Calm glazing: kit's glass varies every
    pane a lot (a quilt of beige, blue and grey panes); here 86 % of the panes are the same dark glass
    (in two close shades) and about one in seven shows curtains, a blue-grey reflection or a lit room."""
    if c == HOLE:
        return mat(c, tex="flat")
    if c not in _CALM:
        m = mat(c, rough=0.1, tex="glass").copy()
        ramp = next(n for n in m.node_tree.nodes if n.type == "VALTORGB")
        e = ramp.color_ramp.elements
        for el, pos in zip(list(e), (0.0, 0.45, 0.86, 0.92, 0.965)):
            el.position = pos
        kit._tex_of[m.name] = "glass"
        _CALM[c] = m
    return _CALM[c]


def crane(x, y, top, jib_dir="y", jib=9.0, back=3.0):
    """A KB-type tower crane in faded orange-red: lattice mast, the cab, a jib with its tie bars to the
    tower head, the counter-jib (back metres long) with its concrete counterweight. Near the west and east corners
    of a tile the counter-jib must stay inside the redrawn area (redraw_scan.py): shorten it there."""
    m = mat(CRANE, rough=0.7)
    lat = mat("#8c4420", tex="flat")
    box(x - 0.45, y - 0.45, 0, x + 0.45, y + 0.45, top, m)
    for k in range(int(top / 1.8)):                                   # lattice bracing on the visible faces
        z = k * 1.8
        rod(x + 0.47, y - 0.45, z, x + 0.47, y + 0.45, z + 1.8, 0.04, lat)
        rod(x - 0.45, y + 0.47, z + 1.8, x + 0.45, y + 0.47, z, 0.04, lat)
    box(x - 0.6, y - 0.6, top + 0.8, x + 0.6, y + 0.6, top + 2.0, m)                         # cab
    box(x + 0.6, y - 0.4, top + 1.1, x + 0.64, y + 0.4, top + 1.8, glz(GLASS2))
    rod(x, y, top + 2.0, x, y, top + 4.0, 0.12, m)                                           # tower head
    sg = 1.0 if jib > 0 else -1.0                                     # the counter-jib points the other way
    if jib_dir == "y":
        box(x - 0.35, min(y - back * sg, y + jib), top, x + 0.35, max(y - back * sg, y + jib), top + 0.8, m)
        box(x - 0.8, min(y - back * sg, y - (back - 1.4) * sg), top - 1.2, x + 0.8, max(y - back * sg, y - (back - 1.4) * sg), top,
            mat("#686460", tex="panel"))                                                     # counterweight
        rod(x, y, top + 4.0, x, y + jib * 0.7, top + 0.8, 0.05, lat)
        rod(x, y, top + 4.0, x, y - (back - 0.2) * sg, top + 0.8, 0.05, lat)
        rod(x, y + jib * 0.6, top, x, y + jib * 0.6, top - 5.0, 0.02, mat("#3c3c3c", tex="flat"))   # hook rope
    else:
        box(min(x - back * sg, x + jib), y - 0.35, top, max(x - back * sg, x + jib), y + 0.35, top + 0.8, m)
        box(min(x - back * sg, x - (back - 1.4) * sg), y - 0.8, top - 1.2, max(x - back * sg, x - (back - 1.4) * sg), y + 0.8, top,
            mat("#686460", tex="panel"))
        rod(x, y, top + 4.0, x + jib * 0.7, y, top + 0.8, 0.05, lat)
        rod(x, y, top + 4.0, x - (back - 0.2) * sg, y, top + 0.8, 0.05, lat)
        rod(x + jib * 0.6, y, top, x + jib * 0.6, y, top - 5.0, 0.02, mat("#3c3c3c", tex="flat"))


def tar_roof(x0, y0, x1, y1, z, seed=0, gravel=False, t=0.12):
    """A flat felt roof from x0..x1, y0..y1 at height z in the building's roof kind (set_roof, ROOF_PAL): the field
    with repair strips, a few lighter worn patches, on weathered roofs one or two fresh black ones, and
    (gravel=True) a gravel ballast field. Returns the roof's top."""
    import random
    rnd = random.Random(seed * 101 + int(x0 * 7 + y1 * 3))
    field, strip, patch = ROOF_PAL[_roof[0]]
    box(x0, y0, z, x1, y1, z + t, mat(field, rough=0.95, tex="roof"))
    top = z + t
    if gravel:
        box(x0 + 0.5, y0 + 0.5, top, x1 - 0.5, y1 - 0.5, top + 0.01, mat(GRAVEL, tex="roof"))
    w, d = x1 - x0, y1 - y0
    for k in range(3 + int(w * d / 40)):                   # rubiroid strips, laid along x or y
        along_x = rnd.random() < 0.5
        L = (0.35 + rnd.random() * 0.5) * (w if along_x else d)
        a = rnd.random() * ((w if along_x else d) - L)
        b = rnd.random() * ((d if along_x else w) - 1.0)
        c = strip if rnd.random() < 0.6 else patch
        if k in (1, 6) and w * d > 60:
            c = BITUMEN                                    # a leak mended lately
        m = mat(c, rough=0.95, tex="roof")
        if along_x:
            box(x0 + a, y0 + b, top, x0 + a + L, y0 + b + 1.0, top + 0.012 + 0.002 * k, m)
        else:
            box(x0 + b, y0 + a, top, x0 + b + 1.0, y0 + a + L, top + 0.012 + 0.002 * k, m)
    return top


def cap(x0, y0, x1, y1, z, h=0.5, m_wall=None, t=0.3):
    """A parapet ring of height h on top of a wall (outer edge x0..x1, y0..y1, thickness t) with a dark
    metal cap; m_wall is the parapet's facade material (default: the cap colour all over)."""
    mw = m_wall or mat(CAP, rough=0.6, metal=0.3, tex="metal")
    mc = mat(CAP, rough=0.6, metal=0.3, tex="metal")
    for (a0, b0, a1, b1) in ((x0, y0, x1, y0 + t), (x0, y1 - t, x1, y1), (x0, y0 + t, x0 + t, y1 - t),
                             (x1 - t, y0 + t, x1, y1 - t)):
        box(a0, b0, z, a1, b1, z + h - 0.06, mw)
    box(x0 - 0.03, y0 - 0.03, z + h - 0.06, x1 + 0.03, y0 + t + 0.03, z + h, mc)
    box(x0 - 0.03, y1 - t - 0.03, z + h - 0.06, x1 + 0.03, y1 + 0.03, z + h, mc)
    box(x0 - 0.03, y0 + t + 0.03, z + h - 0.06, x0 + t + 0.03, y1 - t - 0.03, z + h, mc)   # no overlaps:
    box(x1 - t - 0.03, y0 + t + 0.03, z + h - 0.06, x1 + 0.03, y1 - t - 0.03, z + h, mc)   # black corners


def flat_roof(x0, y0, x1, y1, z, m_wall=None, h=0.5, seed=0, gravel=False):
    """Parapet with a dark cap round a bitumen roof: the standard Soviet flat roof. Returns the roof top."""
    cap(x0, y0, x1, y1, z, h=h, m_wall=m_wall)
    return tar_roof(x0 + 0.3, y0 + 0.3, x1 - 0.3, y1 - 0.3, z, seed=seed, gravel=gravel)


# ---- greenery round the houses ------------------------------------------------------------------
LEAVES = ("#3c5c20", "#46682a", "#35521c", "#507030")


def bush(x, y, r=0.8, seed=0, h=None):
    """A shrub (lilac, acacia, clipped privet) in the landscape trees' leaf-card style (treeplace.shrub)."""
    from models import treeplace
    treeplace.shrub(x, y, 0.0, r, seed=seed, h=h)


def hedge(x0, y0, x1, y1, h=0.9, seed=0):
    """A clipped hedge: a dark leafy core with leaf-card lobes along it (no smooth box, no balls)."""
    from models import treeplace, terrain_trees
    w = min(x1 - x0, y1 - y0)
    box(x0 + w * 0.15, y0 + w * 0.15, 0, x1 - w * 0.15, y1 - w * 0.15, h * 0.75,
        terrain_trees.leafmat(terrain_trees._shade(treeplace.SHRUB[1], 0.7)))
    L = max(x1 - x0, y1 - y0)
    n = max(1, int(L / 0.7))
    for i in range(n):
        u = (i + 0.5) / n
        cx, cy = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
        if x1 - x0 > y1 - y0:
            cy = (y0 + y1) / 2
        else:
            cx = (x0 + x1) / 2
        treeplace.shrub(cx, cy, 0.0, max(0.55, w * 0.75), seed=seed + i, h=h)


def yard(trees=(), bushes=(), hedges=(), seed=1):
    """Greenery on a house plot, drawn with the building: shrubs [(x, y[, r])], hedges [(x0, y0, x1, y1)] and trees
    [(x, y, species, h)] (models/treeplace.py). The lawn, the strip round the walls and the paths are not rendered: they are
    in lots_spec.py and made of the landscape's own ground (lots.py).
    Every coordinate is in the tile's own metres, before build()'s dx/dy/part shift."""
    for hd in hedges:
        hedge(*hd, seed=seed)
    for i, b in enumerate(bushes):
        bush(b[0], b[1], b[2] if len(b) > 2 else 0.8, seed=seed + i)
    if trees:
        from models import treeplace
        for i, t in enumerate(trees):
            x, y = t[0], t[1]
            sp = t[2] if len(t) > 2 else "birch"
            h = t[3] if len(t) > 3 else 9.0
            treeplace.place(x, y, sp, h=h, seed=seed * 7 + i)


def slab_block(x0, y0, x1, y1, floors, fh, wall, joint, glass=GLASS, stage=3, balconies=(), balc="#8c4c40",
               plinth="#686868", roof="#585858", machine=True, pitch=3.0, vjoints=True, win_w=1.4, crane_at=None,
               spandrel=None):
    """A prefabricated panel block (Khrushchyovka, 9- or 12-storey). spandrel: painted panels between the
    windows of every second bay on the +X face."""
    built = floors if stage >= 2 else max(2, floors // 3)
    w = mat(wall, tex="panel")
    box(x0, y0, 0, x1, y1, 0.9, mat(plinth))
    if stage < 3:                                          # the building site (models/site.py)
        from models import site
        top = site.shell(x0, y0, x1, y1, 0.9, built, fh, wall=wall, tex="panel", pitch=pitch, win_w=win_w, seed=floors)
        site.scaffold("y", x0, y0, x1, y1, 0.0, min(top - 2 * fh, 0.9 + 4 * fh), fh=fh, u=(0.0, 0.62), seed=floors)
        site.yard(x0, y0, x1, y1, tex="panel", seed=floors)
        if crane_at:
            before = set(bpy.data.objects)
            crane(crane_at[0], crane_at[1], top + 5, jib=8)
            for o in bpy.data.objects:                     # stands on the ground also beside a house on piles
                if o not in before:
                    o["site_ground"] = 1
        return
    top = 0.9 + built * fh
    box(x0, y0, 0.9, x1, y1, top, w)
    windows(x0, y0, x1, y1, 0.9, built, fh, glz(glass), w=win_w, h=1.45, sill=0.75, pitch=pitch)
    if stage == 3:
        bands(x0, y0, x1, y1, 0.9, built, fh, mat(joint), t=0.18, out=0.04)
        if vjoints:
            for face in ("x", "y"):
                a, b = (y0, y1) if face == "x" else (x0, x1)
                n = max(1, int((b - a) / pitch))
                for i in range(1, n):
                    c = a + (b - a) * i / n
                    if face == "x":
                        box(x1, c - 0.08, 0.9, x1 + 0.04, c + 0.08, top, mat(joint))
                    else:
                        box(c - 0.08, y1, 0.9, c + 0.08, y1 + 0.04, top, mat(joint))
        for (face, c) in balconies:          # stacked loggias: (face, centre along that face)
            for fl in range(1, built):
                lived_in_balcony(face, c, 0.9 + fl * fh, x1 if face == "x" else y1, balc, seed=fl * 7 + int(c * 3))
        if spandrel:
            n = max(1, int((y1 - y0) / pitch))
            for i in range(0, n, 2):
                c = y0 + (y1 - y0) * (i + 0.5) / n
                if any(f == "x" and abs(c - u) < 2.0 for (f, u) in balconies):
                    continue
                for fl in range(1, built):
                    z = 0.9 + fl * fh
                    box(x1, c - win_w / 2, z - 0.55, x1 + 0.06, c + win_w / 2, z + 0.7, mat(spandrel, tex="panel"))
        clutter(x0, y0, x1, y1, 0.9, built, fh, pitch)
        flat_roof(x0, y0, x1, y1, top, m_wall=w, h=0.5, seed=floors)
        if machine:
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2
            roofs.machine_room(mx - 1.6, my - 2.0, mx + 1.6, my + 2.0, top + 0.12, 2.3, mat(wall, tex="panel"),
                               seed=floors)
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        rt = top + 0.13
        rnd = random.Random(floors)
        for k in range(2 + int((x1 - x0) * (y1 - y0) / 60)):             # vent stacks, a drain, aerials
            vx, vy = x0 + 1.2 + rnd.random() * (x1 - x0 - 2.4), y0 + 1.2 + rnd.random() * (y1 - y0 - 2.4)
            if not machine or abs(vx - mx) > 2.3 or abs(vy - my) > 2.7:
                roofs.vent_stack(vx, vy, rt, h=0.6 + rnd.random() * 0.4)
        if not machine:
            roofs.roof_hatch(mx, my, rt)
        roofs.drain(x0 + (x1 - x0) * 0.25, y0 + (y1 - y0) * 0.75, rt)
        roofs.tv_mast(x0 + 1.5, my + 3.5, rt, h=2.8, along="x", seed=floors)
        # entrance canopies on the +X side
        n = max(1, int((y1 - y0) / 7))
        for i in range(n):
            c = y0 + (y1 - y0) * (i + 0.5) / n
            box(x1, c - 1.0, 0.9, x1 + 0.05, c + 1.0, 0.9 + 2.2, mat("#5c3c20"))
            box(x1, c - 1.3, 3.1, x1 + 1.4, c + 1.3, 3.3, mat(CONCRETE))
            box(x1, c - 1.3, 3.3, x1 + 1.4, c + 1.3, 3.34, mat(PATCH, tex="roof"))


def scaffold(x0, y0, x1, y1, z0, top, seed=0):
    """Building site dressing for stages 1-2: steel scaffolding with plank decks on the two visible faces
    (one deck per storey, the upper ones still missing), and the next storey's columns sticking out of
    the top slab, so a site reads as work in progress and not as a burnt-out shell."""
    pole, plank = mat("#7c7c78", metal=0.4, tex="flat"), mat("#8c6c44", tex="wood")
    rnd = random.Random(seed)
    for face in ("x", "y"):
        a, b = (y0, y1) if face == "x" else (x0, x1)
        n = max(1, int((b - a) / 2.5))
        span = rnd.uniform(0.45, 0.8)                          # the scaffold covers part of the face
        lo = a + rnd.uniform(0, (1 - span) * (b - a))
        hi = lo + span * (b - a)
        for i in range(n + 1):
            u = lo + (hi - lo) * i / n
            for d in (0.15, 1.05):
                _on(face, x1 if face == "x" else y1, u - 0.05, u + 0.05, 0, top + 1.0, d, d + 0.1, pole)
        z = z0 + 2.0
        while z < top + 0.5:
            _on(face, x1 if face == "x" else y1, lo, hi, z - 0.08, z, 0.1, 1.2, plank)
            _on(face, x1 if face == "x" else y1, lo, hi, z + 0.9, z + 0.98, 1.1, 1.18, pole)     # guard rail
            z += 2.8
    for i in range(3):                                          # next storey's columns / rebar stubs
        for j in range(3):
            cx = x0 + 0.5 + (x1 - x0 - 1.0) * i / 2
            cy = y0 + 0.5 + (y1 - y0 - 1.0) * j / 2
            if (i + j + seed) % 3:
                box(cx - 0.2, cy - 0.2, top, cx + 0.2, cy + 0.2, top + 1.2 + 0.6 * ((i * j + seed) % 2),
                    mat(RAW, tex="panel"))


def _rnd(seed, n):
    """A fixed pseudo-random choice 0..n-1, so every render of a sprite looks the same."""
    return (seed * 2654435761 >> 7) % n


def _on(face, wall, a0, a1, z0, z1, d0, d1, m):
    """A box on a visible wall: face "x" (wall at x = wall, a runs along y) or "y" (wall at y = wall)."""
    if face == "x":
        return box(wall + d0, a0, z0, wall + d1, a1, z1, m)
    return box(a0, wall + d0, z0, a1, wall + d1, z1, m)


def lived_in_balcony(face, c, z, wall, balc, seed):
    """One balcony of a panel block as people really left it: open with laundry, glazed in by the
    owners (white or brown frames), or boarded up; with a rust streak running down from the slab."""
    style = _rnd(seed, 5)
    _on(face, wall, c - 1.4, c + 1.4, z - 0.1, z + 0.05, 0, 1.1, mat(CONCRETE, tex="panel"))
    _on(face, wall, c - 0.15, c + 0.15, z - 1.6 - _rnd(seed + 1, 3) * 0.5, z - 0.1, 1.08, 1.12,
        mat("#6c4c34", tex="flat"))                                        # rust from the drain
    if style in (0, 1):                                                    # open: parapet panel
        _on(face, wall, c - 1.4, c + 1.4, z, z + 1.0, 1.0, 1.15, mat(balc, tex="panel"))
        if style == 0:                                                     # laundry on a line
            for k in range(3):
                u = c - 0.9 + k * 0.7
                cloth = ("#d8d4cc", "#7c8ca4", "#a85c4c")[_rnd(seed + k, 3)]
                _on(face, wall, u, u + 0.45, z + 1.3, z + 1.9, 0.8, 0.85, mat(cloth, tex="flat"))
    else:                                                                  # glazed in by the owners
        frame = mat(("#e0dcd4", "#6c4c34", "#8c8c88")[style - 2], tex="flat")
        _on(face, wall, c - 1.4, c + 1.4, z, z + 1.0, 1.0, 1.15,
            mat(balc, tex="panel") if style != 4 else mat("#7c7c70", tex="wood"))
        _on(face, wall, c - 1.4, c + 1.4, z + 1.0, z + 2.4, 1.0, 1.1, glz(GLASS2))
        for k in range(5):
            u = c - 1.4 + k * 0.7
            _on(face, wall, u - 0.04, u + 0.04, z + 1.0, z + 2.4, 1.1, 1.14, frame)
        _on(face, wall, c - 1.45, c + 1.45, z + 2.4, z + 2.55, 1.0, 1.2, frame)


def clutter(x0, y0, x1, y1, z0, floors, fh, pitch):
    """Satellite dishes and air conditioners hung under random windows."""
    for face, (a, b), wall in (("x", (y0, y1), x1), ("y", (x0, x1), y1)):
        n = max(1, int((b - a) / pitch))
        for fl in range(1, floors):
            for i in range(n):
                seed = fl * 31 + i * 17 + (5 if face == "x" else 0)
                c = a + (b - a) * (i + 0.5) / n
                z = z0 + fl * fh
                pick = _rnd(seed, 11)
                if pick == 0:                                              # dish
                    p = (wall + 0.35, c + 0.6, z + 0.3) if face == "x" else (c + 0.6, wall + 0.35, z + 0.3)
                    ball(*p, 0.32, mat("#c8c8c4", rough=0.5), sx=0.35 if face == "x" else 1,
                         sy=1 if face == "x" else 0.35, n=10)
                elif pick == 1:                                            # air conditioner
                    _on(face, wall, c - 0.4, c + 0.4, z + 0.05, z + 0.55, 0, 0.35, mat("#e4e4e0"))


def khrushchyovka(stage=3, wall="#bcae8c", joint="#7c7468", green=True):
    """Five-storey panel Khrushchyovka (series 1-464 / K-7), the commonest house in the set."""
    slab_block(3.0, 1.5, 12.5, 14.5, 5, FH, wall, joint, stage=stage, balconies=(("y", 6.0),), balc="#5c98a0",
               machine=False, crane_at=(1.5, 1.5))
    if stage == 3 and green:
        yard(seed=2,
             trees=((14.4, 2.6, "birch", 9.5), (14.3, 13.4, "lime", 8.0), (1.4, 15.0, "poplar", 12.0)),
             bushes=((13.7, 5.2, 0.8), (13.8, 10.9, 0.9), (9.8, 15.3, 0.6), (5.5, 15.3, 0.7)))


def brick_khrushchyovka(stage=3):
    """Five-storey brick Khrushchyovka (series 1-447) of sand-lime brick with a Gastronom on the ground
    floor along the street (shops and offices 1973)."""
    x0, y0, x1, y1 = 2.5, 1.5, 13.0, 14.5
    shop = FH_SHOP - 0.6
    floors = 4
    if stage < 3:
        from models import site
        box(x0, y0, 0, x1, y1, 0.3, mat(RAW, tex="panel"))
        zs = site.shell(x0, y0, x1, y1, 0.3, 1, shop - 0.3, tex="panel", wall=RAW, pitch=2.2, win_w=1.7, win_h=2.0,
                        sill=0.5, seed=3, n_open=0) if stage == 2 else 0.3
        top = site.shell(x0, y0, x1, y1, zs, floors if stage == 2 else 2, FH, wall="#c8c0b0", tex="brick", pitch=2.7,
                         seed=4)
        site.scaffold("y", x0, y0, x1, y1, 0.0, top - FH, u=(0.0, 1.0), seed=4)
        site.yard(x0, y0, x1, y1, tex="brick", seed=4)
        crane(1.2, 1.2, top + 6, jib=8)
        return
    built = floors
    wall = mat("#c8c0b0", tex="brick")
    box(x0, y0, 0, x1, y1, shop, mat("#6c6c68") if stage == 3 else mat(RAW))
    top = shop + built * FH
    box(x0, y0, shop, x1, y1, top, wall)
    windows(x0, y0, x1, y1, shop, built, FH, glz(GLASS if stage == 3 else HOLE), w=1.3, h=1.45, sill=0.85,
            pitch=2.7, frame=mat("#e0dcd0"))
    for fl in range(1, built):                                      # stacked balconies
        lived_in_balcony("y", 5.5, shop + fl * FH, y1, "#6c946c", seed=fl * 3 + 2)
        lived_in_balcony("y", 10.5, shop + fl * FH, y1, "#6c946c", seed=fl * 3 + 5)
    clutter(x0, y0, x1, y1, shop, built, FH, 2.7)
    # the shop: glass band, a sign band with the name, the entrance on the corner
    for face, (a, b) in (("x", (y0 + 0.6, y1 - 0.6)), ("y", (x0 + 0.6, x1 - 0.6))):
        n = int((b - a) / 2.2)
        for i in range(n):
            u = a + (b - a) * i / n
            _on(face, x1 if face == "x" else y1, u + 0.15, u + (b - a) / n - 0.15, 0.5, shop - 1.1, 0, 0.1,
                glz(GLASS2))
        _on(face, x1 if face == "x" else y1, a - 0.4, b + 0.4, shop - 1.0, shop - 0.15, 0, 0.18,
            mat("#2c4c8c", tex="flat"))
    text("ГАСТРОНОМ", x1 + 0.18, y0 + 1.2, shop - 0.88, 0.62, mat("#f4ecd8", tex="flat"), face="x",
         width=10.0, depth=0.04)
    text("ПРОДУКТЫ", x1 - 1.0, y1 + 0.18, shop - 0.88, 0.62, mat("#f4ecd8", tex="flat"), face="y",
         width=8.0, depth=0.04)
    box(x0, y0, shop - 0.1, x1 + 0.3, y1 + 0.3, shop + 0.05, mat("#8c8c88"))     # slab over the shop
    flat_roof(x0, y0, x1, y1, top, m_wall=wall, h=0.5, seed=9)
    for (cx, cy) in ((5.0, 4.0), (9.0, 4.0), (5.0, 11.0), (9.0, 11.0)):           # vent stacks
        box(cx - 0.4, cy - 0.3, top, cx + 0.4, cy + 0.3, top + 1.1, mat("#c8c0b0", tex="brick"))
        box(cx - 0.5, cy - 0.4, top + 1.1, cx + 0.5, cy + 0.4, top + 1.2, mat(CAP))
    ant = mat("#606060", metal=0.6)
    rod(7.0, 7.5, top, 7.0, 7.5, top + 2.4, 0.04, ant)
    rod(6.2, 7.5, top + 2.2, 7.8, 7.5, top + 2.2, 0.03, ant)
    yard(seed=4,
         trees=((1.2, 15.0, "lime", 9.0), (15.0, 0.9, "birch", 9.5)),
         bushes=((1.4, 3.0, 0.7), (1.4, 8.0, 0.8)))


def panel9(stage=3):
    """Nine-storey panel block (series II-49 / 1-467), the 1960s-70s mass housing."""
    slab_block(3.0, 1.0, 13.0, 15.0, 9, FH, "#b4b0a4", "#808078", stage=stage,
               balconies=(("y", 5.0), ("y", 11.0), ("x", 8.0)), balc="#c08434", spandrel="#b88c4c", crane_at=(1.2, 1.2))
    if stage == 3:
        roof_slogan("СЛАВА ТРУДУ!", 12.0, 1.8, 14.2, PLINTH + 9 * FH + 0.5)
        yard(seed=5,
             trees=((14.6, 8.0, "birch", 10.0), (1.5, 15.2, "poplar", 13.0), (14.8, 15.0, "lime", 8.5)),
             bushes=((14.0, 1.4, 0.8), (14.0, 6.3, 0.7), (14.0, 10.0, 0.7), (8.0, 15.4, 0.6)))


def panel12(stage=3):
    slab_block(3.0, 3.0, 13.0, 13.0, 12, FH, "#bcbcb8", "#68788c", stage=stage,
               balconies=(("y", 5.5), ("y", 10.5), ("x", 8.0)), balc="#3c5888", crane_at=(1.2, 1.2))
    if stage == 3:
        yard(seed=6,
             trees=((14.6, 2.0, "birch", 10.0), (14.4, 14.4, "lime", 9.0), (2.0, 14.6, "birch", 11.0)),
             bushes=((14.2, 5.0, 0.8), (14.2, 11.2, 0.8), (6.0, 14.4, 0.7), (10.5, 14.4, 0.7)))


def brick_tower(stage=3):
    """A 1960s-70s tower of yellow-brown brick with white loggias."""
    x0, y0, x1, y1, fh = 3.5, 3.5, 12.5, 12.5, 2.8
    floors = 11
    built = floors if stage >= 2 else 3
    box(x0, y0, 0, x1, y1, 1.0, mat("#686868"))
    top = 1.0 + built * fh
    box(x0, y0, 1.0, x1, y1, top, mat("#b8946c", tex="brick") if stage == 3 else mat(RAW, tex="panel"))
    windows(x0, y0, x1, y1, 1.0, built, fh, glz(GLASS if stage == 3 else HOLE), w=1.3, h=1.5, sill=0.8, pitch=2.9,
            frame=mat("#e8e0d0") if stage == 3 else None)
    if stage == 3:
        for fl in range(1, built):
            z = 1.0 + fl * fh
            for c in (5.5, 10.5):
                box(c - 1.3, y1, z - 0.1, c + 1.3, y1 + 1.0, z + 0.05, mat("#e8e0d0"))
                box(c - 1.3, y1 + 0.9, z, c + 1.3, y1 + 1.05, z + 0.95, mat("#e8e0d0"))
            box(x1, 7.0, z - 0.1, x1 + 1.0, 9.0, z + 0.05, mat("#e8e0d0"))
            box(x1 + 0.9, 7.0, z, x1 + 1.05, 9.0, z + 0.95, mat("#e8e0d0"))
        flat_roof(x0, y0, x1, y1, top, m_wall=mat("#b8946c", tex="brick"), h=0.6, seed=11)
        box(6.5, 6.5, top, 9.5, 9.5, top + 2.6, mat("#b8946c", tex="brick"))
        box(x1, 7.2, 1.0, x1 + 1.6, 8.8, 3.3, mat("#e8e0d0"))
    else:
        crane(1.2, 1.2, top + 5)


def stalin_spire(stage=3, ox=-1.0):
    """Stalinist high-rise: podium, stepped tower, spire with a ruby star. The town's landmark: it sits in
    the church slot, which OpenTTD builds once per town. ox shifts it along x to fit the house table."""
    cream, base, trim = "#dcc8a0", "#a08058", "#f4ecd8"
    X = lambda v: v + ox
    # podium, 4 floors
    gz = FH_SHOP - 0.9                             # rusticated ground floor
    pz = gz + 3 * FH_PUBLIC
    box(X(2.5), 1.0, 0, X(14.5), 15.0, gz, mat(base if stage == 3 else RAW))
    box(X(2.5), 1.0, gz, X(14.5), 15.0, pz, mat(cream, tex="plaster") if stage == 3 else mat(RAW, tex="panel"))
    windows(X(2.5), 1.0, X(14.5), 15.0, gz, 3, FH_PUBLIC, glz(GLASS if stage == 3 else HOLE), w=1.1, h=1.9, sill=0.7, pitch=2.4,
            frame=mat(trim) if stage == 3 else None)
    if stage == 3:
        cap(X(2.4), 0.9, X(14.6), 15.1, pz, h=0.7, m_wall=mat(trim))
        tar_roof(X(2.7), 1.2, X(14.3), 14.8, pz, seed=3)
    if stage == 1:
        crane(X(1.8), 1.2, pz + 5, jib=7)
        return
    # tower body
    tz = pz + 6 * FH_PUBLIC
    box(X(5.5), 4.0, pz, X(11.5), 12.0, tz, mat(cream, tex="plaster") if stage == 3 else mat(RAW, tex="panel"))
    windows(X(5.5), 4.0, X(11.5), 12.0, pz, 6, FH_PUBLIC, glz(GLASS if stage == 3 else HOLE), w=1.0, h=1.7, sill=0.7, pitch=2.0)
    if stage == 2:
        crane(X(1.8), 1.2, tz + 4, jib=7)
        return
    box(X(5.4), 3.9, pz + 3 * FH_PUBLIC, X(11.6), 12.1, pz + 3 * FH_PUBLIC + 0.5, mat(trim))
    cap(X(5.4), 3.9, X(11.6), 12.1, tz, h=0.5, m_wall=mat(trim))
    tar_roof(X(5.7), 4.2, X(11.3), 11.8, tz, seed=4)
    # corner pinnacles and the stepped top
    for (cx, cy) in ((X(5.9), 4.4), (X(11.1), 4.4), (X(5.9), 11.6), (X(11.1), 11.6)):
        box(cx - 0.56, cy - 0.56, tz, cx + 0.56, cy + 0.56, tz + 2.2, mat(trim))
        cone(cx, cy, tz + 2.2, tz + 3.6, 0.5, mat(trim), n=4)
    box(X(6.8), 5.3, tz, X(10.2), 10.7, tz + 4.5, mat(cream, tex="plaster"))
    windows(X(6.8), 5.3, X(10.2), 10.7, tz, 1, 4.5, glz(GLASS), w=0.8, h=2.5, sill=1.0, pitch=1.7)
    box(X(6.7), 5.2, tz + 4.5, X(10.3), 10.8, tz + 5.0, mat(trim))
    box(X(7.6), 7.1, tz + 5.0, X(9.4), 8.9, tz + 7.0, mat(cream))
    cone(X(8.5), 8.0, tz + 7.0, tz + 16.0, 0.9, mat("#d49c20", rough=0.35, metal=0.7, tex="metal"), n=8)
    from models.monuments import star
    star(X(8.5), 8.0, tz + 16.9, 1.0, mat("#d01818", rough=0.2, emit=0.4, tex="flat"), depth=0.35)   # ruby star


def house_of_soviets(stage=3, ox=-1.0):
    """The town's House of Soviets (church slot, once per town, also in villages): a three-storey Stalinist
    block of cream plaster on a rusticated base, a columned portico, a central clock tower with a short gilded
    spire and a ruby star, the red flag. About 30 m: a landmark, not a skyscraper."""
    from models.monuments import star
    cream, base, trim = "#dcc8a0", "#a08058", "#f4ecd8"
    X = lambda v: v + ox
    x0, y0, x1, y1 = X(2.5), 1.0, X(14.5), 15.0
    gz = FH_SHOP - 0.9
    top = gz + 2 * FH_PUBLIC
    if stage < 3:                                                         # the building site (models/site.py)
        from models import site
        bw = dict(wall=cream, tex="plaster", pitch=2.4, win_h=1.9)
        box(x0, y0, 0, x1, y1, 0.5, mat(RAW, tex="panel"))
        site.shell(x0, y0, x1, y1, 0.5, 1, gz - 0.5, seed=7, n_open=0, win_w=1.2, sill=0.4, **bw)
        built = site.shell(x0, y0, x1, y1, gz, stage, FH_PUBLIC, seed=8, n_open=1 if stage == 1 else 0, win_w=1.1, sill=0.7, **bw)
        cols = 6 if stage == 2 else 4                                     # the portico's brick columns, as far as they are
        for i in range(6):
            c, h = 4.0 + i * 1.6, (built - 0.6 if i < 4 else built * 0.6) if stage == 2 else 1.6 + 0.5 * (i % 3)
            if i < cols:
                box(x1 + 0.9, c - 0.3, 0.6, x1 + 1.5, c + 0.3, h, mat("#9c6450", tex="brick"))
        box(x1, 3.6, 0, x1 + 1.9, 12.4, 0.6, mat(RAW, tex="panel"))
        if stage == 2:                                                    # the attic floor, on it the tower going up
            n = 9
            for i in range(n):
                a, b = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n
                box(x0 + 0.02, a + 0.03, built - 0.02, x1 - 0.05, b - 0.03, built + 0.2, mat(("#b8b4a8", "#aca89c", "#c0bcb0")[i % 3], tex="panel"))
            site.shell(X(6.0), 5.5, X(10.0), 10.5, built + 0.2, 2, FH_PUBLIC, seed=5, n_open=1, wall=cream, tex="plaster", pitch=1.6, win_w=0.9,
                       win_h=1.8)
            for (a, b, k) in ((2.0, 11.6, 0.9), (2.2, 2.4, 0.7)):         # bricks on pallets up there
                box(X(1.5 + a), b, built + 0.2, X(2.7 + a), b + 1.1, built + 0.2 + k, mat("#9c6450", tex="brick"))
            site.scaffold("y", X(6.0), 5.5, X(10.0), 10.5, built + 0.2, built + FH_PUBLIC, fh=FH_PUBLIC, seed=2)
        site.yard(x0, y0, x1, y1 - 0.4, tex="brick", seed=6, area=(0.0, 0.0, 16.0, 16.0), gate=(12.6, 14.6))
        crane(X(1.8), 1.2, built + (8 if stage == 1 else 12), jib=7)
        return
    g = glz(GLASS)
    box(x0, y0, 0, x1, y1, gz, mat(base))
    box(x0, y0, gz, x1, y1, top, mat(cream, tex="plaster"))
    windows(x0, y0, x1, y1, 0.3, 1, gz, g, w=1.2, h=1.9, sill=0.6, pitch=2.4, frame=mat(trim))
    windows(x0, y0, x1, y1, gz, 2, FH_PUBLIC, g, w=1.1, h=1.9, sill=0.7, pitch=2.4, frame=mat(trim))
    for k in range(3):                                                    # rustication grooves
        box(x1, y0, 0.8 + k * 0.9, x1 + 0.04, y1, 0.9 + k * 0.9, mat("#7c6444"))
        box(x0, y1, 0.8 + k * 0.9, x1, y1 + 0.04, 0.9 + k * 0.9, mat("#7c6444"))
    box(x1, y0, gz - 0.1, x1 + 0.2, y1 + 0.2, gz + 0.2, mat(trim))
    box(x0, y1, gz - 0.1, x1 + 0.2, y1 + 0.2, gz + 0.2, mat(trim))
    box(x0 - 0.35, y0 - 0.35, top, x1 + 0.35, y1 + 0.35, top + 0.5, mat(trim))      # cornice
    cap(x0, y0, x1, y1, top + 0.5, h=0.9, m_wall=mat(cream, tex="plaster"))         # attic with a balustrade look
    tar_roof(x0 + 0.3, y0 + 0.3, x1 - 0.3, y1 - 0.3, top + 0.5, seed=21)
    from models.town import roof_bits
    roof_bits(x0 + 0.5, y0 + 0.5, x1 - 0.8, 5.0, top + 0.63, seed=21, vents=2, ants=1)
    roof_bits(x0 + 0.5, 11.0, x1 - 0.8, y1 - 0.5, top + 0.63, seed=22, vents=2, ants=0)
    # portico of six columns on the +X front
    for i in range(6):
        c = 4.0 + i * 1.6
        cyl(x1 + 1.2, c, 1.2, top - 0.2, 0.3, mat(trim), n=10)
    box(x1, 3.4, top - 0.4, x1 + 1.7, 12.6, top + 0.5, mat(trim))
    roofs.roof(x1, 3.4, x1 + 1.7, 12.6, top + 0.5, 1.8, cover="tin", paint="zinc", along="x", over=0.05, og=0.1,
               seed=82, gable_m=mat(trim), fascia=trim)
    for k in range(4):                                                    # steps up to the portico
        box(x1, 3.6 + k * 0.1, 0, x1 + 2.6 - k * 0.35, 12.4 - k * 0.1, 0.3 * (k + 1), mat("#9c9890"))
    text("ДОМ СОВЕТОВ", x1 + 1.75, 4.6, top - 0.25, 0.55, mat("#c8a040", rough=0.4, metal=0.5, tex="flat"),
         face="x", width=6.8, depth=0.04)
    # central clock tower and spire
    tx0, ty0, tx1, ty1 = X(6.0), 5.5, X(10.0), 10.5
    tz = top + 0.5 + 2 * FH_PUBLIC
    box(tx0, ty0, top + 0.5, tx1, ty1, tz, mat(cream, tex="plaster"))
    windows(tx0, ty0, tx1, ty1, top + 0.5, 2, FH_PUBLIC, g, w=0.9, h=1.8, sill=0.8, pitch=1.6, frame=mat(trim))
    box(tx0 - 0.2, ty0 - 0.2, tz, tx1 + 0.2, ty1 + 0.2, tz + 0.4, mat(trim))
    box(tx0 + 0.4, ty0 + 0.4, tz + 0.4, tx1 - 0.4, ty1 - 0.4, tz + 3.0, mat(cream, tex="plaster"))
    for face, (cx, cy) in (("x", (tx1 - 0.4, (ty0 + ty1) / 2)), ("y", ((tx0 + tx1) / 2, ty1 - 0.4))):
        if face == "x":
            cyl(cx + 0.02, cy, tz + 1.0, tz + 1.02, 0.9, mat("#e8e0c8", tex="flat"), n=16)
        star(cx + (0.06 if face == "x" else 0), cy + (0.06 if face == "y" else 0), tz + 1.7, 0.35, mat("#c8a040", metal=0.6, rough=0.4), depth=0.06, face=face)
    gold = mat("#c49c30", rough=0.35, metal=0.7, tex="metal")
    box(tx0 + 0.3, ty0 + 0.3, tz + 3.0, tx1 - 0.3, ty1 - 0.3, tz + 3.3, mat(trim))
    cone((tx0 + tx1) / 2, (ty0 + ty1) / 2, tz + 3.3, tz + 9.0, 0.9, gold, n=8)
    from models.monuments import star as _star
    _star((tx0 + tx1) / 2, (ty0 + ty1) / 2, tz + 9.7, 0.7, mat("#d01818", rough=0.2, emit=0.4, tex="flat"), depth=0.3)
    box(X(4.0), 3.0, top + 0.5, X(4.1), 3.1, top + 7.5, mat("#d8d8d8"))           # flag pole and the red flag
    box(X(4.0), 3.1, top + 6.0, X(4.06), 5.0, top + 7.4, mat("#c40000", tex="flat"))
    yard(seed=13, trees=((15.0, 1.6, "spruce", 8.0), (15.0, 14.4, "spruce", 8.0)),
         bushes=((14.6, 3.0, 0.6), (14.6, 13.0, 0.6)))
    from models.monuments import flowers
    flowers(14.0, 5.0, 15.4, 11.0)


def stalin_house(stage=3):
    """Two-storey stucco house with pilasters and a hipped metal roof (1950s), lilacs in the garden."""
    x0, y0, x1, y1 = 3.0, 3.0, 13.0, 13.0
    top = 0.8 + 2 * FH_PUBLIC
    box(x0, y0, 0, x1, y1, 0.8, mat("#7c6848"))
    box(x0, y0, 0.8, x1, y1, top, mat("#e4b044", tex="plaster"))
    windows(x0, y0, x1, y1, 0.8, 2, FH_PUBLIC, glz(GLASS), w=1.1, h=1.8, sill=0.8, pitch=2.5, frame=mat("#f4ecd8"))
    for c in (x0 + 0.2, x1 - 0.2):
        box(c - 0.25, y1, 0.8, c + 0.25, y1 + 0.15, top, mat("#f4ecd8"))
    for c in (y0 + 0.2, y1 - 0.2):
        box(x1, c - 0.25, 0.8, x1 + 0.15, c + 0.25, top, mat("#f4ecd8"))
    box(x0 - 0.2, y0 - 0.2, top, x1 + 0.2, y1 + 0.2, top + 0.4, mat("#e4d8c0"))
    # roof iron painted green, standing seams, gutters and downpipes, attic dormers (слуховые окна)
    r = roofs.roof(x0, y0, x1, y1, top + 0.4, 3.2, cover="tin", paint="green", shape="hip", over=0.3, seed=71,
                   fascia="#e4d8c0", gutter=True)
    roofs.dormer(r, "x", 10.4, cover="tin", paint="green", frame="#e4d8c0", seed=72)
    roofs.dormer(r, "y", 5.6, cover="tin", paint="green", frame="#e4d8c0", seed=73)
    # porch: steps, two columns, a little pediment over the door
    for k in range(3):
        box(x1, 7.0, 0, x1 + 1.8 - k * 0.4, 9.0, 0.8 - k * 0.25, mat("#9c9890"))
    for c in (7.2, 8.8):
        cyl(x1 + 1.3, c, 0.8, 3.6, 0.14, mat("#f4ecd8"), n=8)
    box(x1, 6.9, 3.6, x1 + 1.6, 9.1, 3.85, mat("#f4ecd8"))
    roofs.roof(x1, 6.9, x1 + 1.6, 9.1, 3.85, 0.7, cover="tin", paint="green", along="x", over=0.05, og=0.05,
               seed=74, gable_m=mat("#f4ecd8"), fascia="#f4ecd8")
    box(x1, 7.4, 0.8, x1 + 0.1, 8.6, 3.0, mat("#5c3c20", tex="wood"))
    for k, (cx, cy) in enumerate(((5.5, 5.5), (10.0, 6.0))):
        roofs.stack(cx, cy, r.z_at(cx, cy), h=1.2, w=0.7, d=0.6, color="#8c4c40", cap="slab" if k else "hood",
                    plaster="#d8c8a0", seed=k)
    roofs.tv_mast(6.2, 9.4, r.z_at(6.2, 9.4), h=2.6, along="x", seed=11)


# izba roofs (docs/design/ROOF_RESEARCH.md): painted roof iron (red-brown сурик, green), grey asbestos slate (new and
# lichen-aged) and the old plank roof (тёс); chimney cap; TV aerial
IZBA_ROOF = {"a": ("tin", "red", "hood", True), "b": ("tin", "green", "none", False), "c": ("slate", "", "pipe", True),
             "d": ("boards", "", "none", False), "e": ("slate", "", "slab", True)}
IZBA = {  # roof (muted tin or slate), trim, wall
    "a": ("#74483c", "#f4ecd8", "#74581c"),
    "b": (TIN_GREEN, "#5890e8", "#684018"),
    "c": (TIN_GREY, "#f4ecd8", "#7c542c"),
    "d": ("#3e4c34", "#e8d8b0", "#603c08"),
    "e": (TIN_RED, "#80c4fc", "#74581c"),
}


def izba(v="a", x0=4.0, y0=4.0, x1=11.5, y1=12.0, wall_h=FH_VILLAGE, porch=True, fence=True, stage=3, green=False,
         mezz=False):
    roof, trim, wall = IZBA[v]
    if green and stage == 3:                       # lilacs along the street fence, a birch at the back
        yard(seed=ord(v), bushes=((14.4, 2.2, 0.8), (14.4, 13.8, 0.9), (13.0, 15.0, 0.6)),
             trees=((1.8, 14.6, "birch", 9.5),) if v in "ace" else ((14.6, 15.0, "lime", 8.0),))
    built = wall_h if stage >= 2 else 1.1
    box(x0, y0, 0, x1, y1, 0.5, mat("#686868"))
    box(x0, y0, 0.5, x1, y1, 0.5 + built, mat(wall, tex="wood"))
    for z in (1.2, 2.0, 2.8):                     # log courses
        if z < built:
            box(x1, y0, 0.5 + z, x1 + 0.06, y1, 0.5 + z + 0.12, mat("#4c2810"))
            box(x0, y1, 0.5 + z, x1, y1 + 0.06, 0.5 + z + 0.12, mat("#4c2810"))
    for cx, cy in ((x1, y1), (x1, y0), (x0, y1)):  # log ends at the corners
        box(cx - 0.3, cy - 0.3, 0.5, cx + 0.3, cy + 0.3, 0.5 + built, mat("#9c6010"))
    top = 0.5 + wall_h
    if stage >= 2:
        # three windows with carved frames on the street gable (+X), two on the long side
        for c in (y0 + 1.6, (y0 + y1) / 2, y1 - 1.6):
            box(x1, c - 0.75, 1.3, x1 + 0.12, c + 0.75, 3.0, mat(trim))
            box(x1, c - 0.5, 1.5, x1 + 0.2, c + 0.5, 2.8, glz(GLASS2 if stage == 3 else HOLE))
            box(x1, c - 0.9, 3.0, x1 + 0.18, c + 0.9, 3.3, mat(trim))
        for c in (x0 + 2.0, x1 - 2.0):
            box(c - 0.75, y1, 1.3, c + 0.75, y1 + 0.12, 3.0, mat(trim))
            box(c - 0.5, y1, 1.5, c + 0.5, y1 + 0.2, 2.8, glz(GLASS2 if stage == 3 else HOLE))
    if stage == 3:
        cover, paint, cap_, ant = IZBA_ROOF[v]
        r = roofs.roof(x0, y0, x1, y1, top, 3.0, cover=cover, paint=paint, old=v == "e", along="x", over=0.5,
                       og=0.45, seed=ord(v), gable_m=mat(wall, rough=0.9, tex="wood"), fascia=trim if v in "bd" else "#5c4c3c",
                       barge=trim, carved=True)
        # attic window in the street gable, in a carved frame
        ym = (y0 + y1) / 2
        box(x1, ym - 0.5, top + 0.55, x1 + 0.1, ym + 0.5, top + 1.75, mat(trim))
        box(x1, ym - 0.32, top + 0.7, x1 + 0.16, ym + 0.32, top + 1.55, glz(GLASS2))
        box(x1, ym - 0.04, top + 0.7, x1 + 0.19, ym + 0.04, top + 1.55, mat(trim))
        cx, cy = x0 + 2.4, y0 + 2.2
        roofs.stack(cx, cy, r.z_at(cx, cy), h=1.1, w=0.6, color="#a85c4c", cap=cap_, seed=ord(v),
                    plaster="#d8d4c8" if v in "ce" else None)
        if ant and not mezz:
            ax = x0 + 4.6
            roofs.tv_mast(ax, (y0 + y1) / 2, r.z_at(ax, (y0 + y1) / 2), h=2.6, along="y", seed=ord(v))
        if porch:
            box(x1 - 3.5, y1, 0.3, x1 - 1.0, y1 + 1.8, 0.6, mat("#7c542c"))
            pc, pp = ("tin", paint) if cover == "tin" else ("felt", "")
            roofs.roof(x1 - 3.5, y1, x1 - 1.0, y1 + 1.8, 2.7, 0.45, cover=pc, paint=pp, shape="shed", along="x",
                       over=0.12, seed=ord(v) + 1, fascia="#5c4c3c")
            for c in (x1 - 3.4, x1 - 1.1):
                box(c - 0.1, y1 + 1.6, 0.6, c + 0.1, y1 + 1.8, 2.9, mat("#7c542c"))
        if fence:
            for i in range(14):
                c = 0.6 + i * 1.1
                box(15.3, c, 0, 15.5, c + 0.6, 1.3, mat("#7c6848"))
            box(15.3, 0.5, 0.6, 15.45, 15.6, 0.75, mat("#68502c"))
    elif stage == 2:
        for i in range(6):                                  # bare rafters
            c = x0 + (x1 - x0) * i / 5
            gable(c - 0.12, y0, c + 0.12, y1, top, 3.0, mat("#b8a078"), along="x", over=0.3)


VILLAGE_GREEN = {   # shrubs by the street fence and a tree in the corner of the plot
    "long": dict(bushes=((14.6, 3.0, 0.8), (14.6, 12.5, 0.9)), trees=((14.6, 15.0, "birch", 9.0),)),
    "twostorey": dict(bushes=((14.0, 14.8, 0.8), (2.0, 14.8, 0.7)), trees=((1.6, 1.8, "lime", 10.0),)),
    "veranda": dict(bushes=((13.0, 2.0, 0.9), (13.2, 8.5, 0.8), (12.5, 15.0, 0.7)), trees=((14.8, 14.8, "birch", 9.0),)),
    "redbrick": dict(bushes=((14.0, 2.5, 0.8), (2.5, 14.5, 0.8), (8.0, 14.6, 0.7)), trees=((14.0, 14.4, "lime", 8.5),)),
}


def _brick_house_site(x0, y0, x1, y1, stage):
    """The brick village house going up: stage 1 the footing and the walls growing course by course; stage 2 the walls
    done and the hipped rafters on, boarded and slated as far as the family got at the weekend."""
    from models import site
    kw = dict(wall="#a85c4c", tex="brick", pitch=2.8, win_w=1.1, win_h=1.6, sill=1.0, seed=61)
    box(x0, y0, 0, x1, y1, 0.6, mat(RAW, tex="panel"))
    site.shell(x0, y0, x1, y1, 0.6, 1, FH_VILLAGE, n_open=1 if stage == 1 else 0, **kw)
    wood, wood2 = mat("#b8a078", tex="wood"), mat("#a48c64", tex="wood")
    if stage == 2:
        z, h, o = 0.6 + FH_VILLAGE, 2.6, 0.45
        a0, b0, a1, b1 = x0 - o, y0 - o, x1 + o, y1 + o
        d = (a1 - a0) / 2
        xm = (a0 + a1) / 2
        box(x0 + 0.02, y0 + 0.02, z - 0.05, x1 - 0.02, y1 - 0.02, z + 0.02, mat("#5a5046", tex="wood"))      # the ceiling boards
        for (p0, q0, p1, q1) in ((x0, y0, x1, y0 + 0.2), (x0, y1 - 0.2, x1, y1), (x0, y0 + 0.2, x0 + 0.2, y1 - 0.2), (x1 - 0.2, y0 + 0.2, x1, y1 - 0.2)):
            box(p0, q0, z, p1, q1, z + 0.18, wood2)                       # wall plates
        zt = lambda t: z + 0.1 + h * t                                    # height at the share t of the slope
        rod(xm, b0 + d, zt(1), xm, b1 - d, zt(1), 0.13, wood)
        for (cx, cy) in ((a0, b0), (a1, b0)):
            rod(cx, cy, zt(0), xm, b0 + d, zt(1), 0.11, wood)
        for (cx, cy) in ((a0, b1), (a1, b1)):
            rod(cx, cy, zt(0), xm, b1 - d, zt(1), 0.11, wood)
        n = 9
        for i in range(1, n):
            y = b0 + (b1 - b0) * i / n
            t = min(1.0, (y - b0) / d, (b1 - y) / d)
            for a in (a0, a1):
                rod(a, y, zt(0), a + (xm - a) * t, y, zt(t), 0.075, wood)
        for i in range(1, n):
            x = a0 + (a1 - a0) * i / n
            t = min((x - a0) / d, (a1 - x) / d)
            for b in (b0, b1):
                rod(x, b, zt(0), x, b + (d if b == b0 else -d) * t, zt(t), 0.075, wood)
        for k in range(1, 7):                                             # battens round the slopes
            t = k / 7.5
            g = d * t
            p = [(a1 - g, b0 + g), (a1 - g, b1 - g), (a0 + g, b1 - g)]
            for (u, v) in zip(p, p[1:]):
                rod(*u, zt(t) + 0.09, *v, zt(t) + 0.09, 0.045, wood2)
        for r in range(3):                                                # the first rows of slates on the +X slope
            for i in range(5 - r):
                t0, t1 = r * 0.2 - 0.01, r * 0.2 + 0.23
                u0 = b0 + d * t1 + 0.15 + i * 1.05
                za, zb = zt(t0) + 0.16 + 0.04 * r, zt(t1) + 0.16 + 0.04 * r
                kit.mesh([(a1 - d * t0, u0, za), (a1 - d * t0, u0 + 1.0, za), (a1 - d * t1, u0 + 1.0, zb), (a1 - d * t1, u0, zb)], [(0, 1, 2, 3)],
                         mat(("#8a8a84", "#7e807a", "#94928a")[(i + r) % 3], tex="roof"), "slate")
        rod(x1 + 1.5, 10.6, 0, x1 + 0.35, 10.6, z + 0.5, 0.06, wood)       # a ladder to the eaves
        rod(x1 + 1.5, 11.2, 0, x1 + 0.35, 11.2, z + 0.5, 0.06, wood)
        for k in range(1, 9):
            f = k / 9
            rod(x1 + 1.5 - 1.15 * f, 10.6, (z + 0.5) * f, x1 + 1.5 - 1.15 * f, 11.2, (z + 0.5) * f, 0.04, wood)
    # the family's own site: bricks, a mortar trough, a sand heap with boards, a timber stack
    yy = 5.0
    for i in range(2 if stage == 1 else 1):
        box(13.1, yy + i * 1.7, 0, 14.3, yy + i * 1.7 + 1.2, 0.14, wood2)
        box(13.15, yy + 0.05 + i * 1.7, 0.14, 14.25, yy + i * 1.7 + 1.15, 1.1 - 0.35 * i, mat("#a85c4c", tex="brick"))
    for i in range(4):
        box(12.9 + i * 0.36, 0.9, 0.1, 13.2 + i * 0.36, 4.0, 0.26 + 0.12 * (i % 2), wood if i % 2 else wood2)
    box(5.0, 13.7, 0.1, 6.4, 14.5, 0.45, wood2)
    box(5.1, 13.8, 0.4, 6.3, 14.4, 0.46, mat("#9c9a92", tex="roof"))
    box(8.4, 13.5, 0, 11.0, 14.6, 0.12, wood2)
    box(8.6, 13.6, 0.12, 9.7, 14.5, 0.7, mat("#8f8c84", tex="panel"))      # cement in sacks
    box(8.7, 13.7, 0.7, 9.5, 14.4, 0.95, mat("#9a978e", tex="panel"))


def village(k="long", stage=3):
    kind = k
    if stage == 3:
        yard(seed=len(k), **VILLAGE_GREEN[k])
    if kind == "long":            # long log house (pyatistenok) with carved window frames and a tin roof
        x0, y0, x1, y1 = 5.0, 2.0, 12.0, 14.0
        h = FH_VILLAGE if stage >= 2 else 1.0
        logs = mat("#6c4c28", tex="wood") if stage == 3 else mat("#9c7c50", tex="wood")
        box(x0, y0, 0, x1, y1, 0.5, mat("#686868"))
        box(x0, y0, 0.5, x1, y1, 0.5 + h, logs)
        for z in (0.9, 1.5, 2.1, 2.7, 3.3):
            if z < 0.5 + h:
                box(x1, y0, z, x1 + 0.05, y1, z + 0.1, mat("#44280c"))
                box(x0, y1, z, x1, y1 + 0.05, z + 0.1, mat("#44280c"))
        for cx, cy in ((x1, y1), (x1, y0), (x0, y1), (x1, 8.0)):          # log ends (and the inner wall)
            box(cx - 0.25, cy - 0.25, 0.5, cx + 0.25, cy + 0.25, 0.5 + h, mat("#8c6424", tex="wood"))
        if stage >= 2:
            g = glz(GLASS2 if stage == 3 else HOLE)
            for c in (3.6, 6.2, 9.8, 12.4):
                box(x1, c - 0.7, 1.3, x1 + 0.12, c + 0.7, 3.0, mat("#e8e0cc"))
                box(x1, c - 0.45, 1.5, x1 + 0.2, c + 0.45, 2.8, g)
                box(x1, c - 0.85, 3.0, x1 + 0.18, c + 0.85, 3.3, mat("#e8e0cc"))
            for c in (6.8, 10.2):
                box(c - 0.7, y1, 1.3, c + 0.7, y1 + 0.12, 3.0, mat("#e8e0cc"))
                box(c - 0.45, y1, 1.5, c + 0.45, y1 + 0.2, 2.8, g)
        if stage == 3:
            # roof iron painted with red-brown сурик, carved bargeboards on the yard gable
            r = roofs.roof(x0, y0, x1, y1, 0.5 + FH_VILLAGE, 2.6, cover="tin", paint="red", along="y", over=0.5,
                           seed=31, gable_m=mat("#6c4c28", rough=0.9, tex="wood"), barge="#e8e0cc", carved=True,
                           fascia="#5c4c3c")
            xm = (x0 + x1) / 2
            box(xm - 0.5, y1, 4.15, xm + 0.5, y1 + 0.1, 5.25, mat("#e8e0cc"))                  # attic window
            box(xm - 0.32, y1, 4.3, xm + 0.32, y1 + 0.16, 5.1, glz(GLASS2))
            box(x1, 7.2, 0.3, x1 + 1.6, 8.8, 0.6, mat("#7c542c", tex="wood"))          # porch
            roofs.roof(x1, 7.0, x1 + 1.8, 9.0, 2.7, 0.5, cover="tin", paint="red", along="x", over=0.1, seed=32,
                       gable_m=mat("#7c542c", tex="wood"), fascia="#5c4c3c")
            roofs.stack(7.3, 4.3, r.z_at(7.3, 4.3), h=1.2, w=0.6, color="#a85c4c", cap="hood", seed=3)
            roofs.tv_mast(8.5, 11.0, r.z_at(8.5, 11.0), h=2.4, along="x", seed=5)
            for i in range(13):                                                        # picket fence
                c = 0.8 + i * 1.15
                box(15.3, c, 0, 15.5, c + 0.6, 1.3, mat("#7c6848", tex="wood"))
            box(15.3, 0.5, 0.6, 15.45, 15.6, 0.75, mat("#68502c", tex="wood"))
    elif kind == "twostorey":     # wooden two-storey house with a mezzanine
        izba("c", x0=3.5, y0=3.0, x1=12.5, y1=13.0, wall_h=FH_VILLAGE, fence=True, stage=stage, porch=False, mezz=True)
        if stage == 3:
            box(6.0, 6.0, 5.5, 10.5, 10.0, 8.2, mat("#7c542c", tex="wood"))
            box(10.5, 7.2, 6.3, 10.62, 8.8, 7.6, glz(GLASS2))
            box(10.5, 7.0, 6.1, 10.6, 9.0, 6.3, mat("#f4ecd8"))
            r = roofs.roof(6.0, 6.0, 10.5, 10.0, 8.2, 1.8, cover="slate", along="x", over=0.3, seed=41,
                           gable_m=mat("#7c542c", tex="wood"), barge="#f4ecd8", fascia="#5c4c3c")
            roofs.tv_mast(7.0, 8.0, r.z_at(7.0, 8.0), h=2.2, along="y", seed=7)
    elif kind == "veranda":       # izba with a glazed green veranda
        izba("b", x0=4.0, y0=3.0, x1=11.0, y1=10.5, stage=stage, porch=False, fence=False)
        if stage == 3:
            box(4.5, 10.5, 0.4, 10.5, 14.0, 0.7, mat("#7c542c"))
            box(4.5, 10.5, 0.7, 10.5, 14.0, 1.4, mat("#5c9c34"))
            box(4.6, 10.6, 1.4, 10.4, 13.9, 3.0, mat("#80a8c8", rough=0.3))
            for c in (4.6, 6.6, 8.6, 10.4):
                box(c - 0.1, 13.8, 1.4, c + 0.1, 14.0, 3.0, mat("#5c9c34"))
            box(4.5, 10.5, 3.0, 10.5, 14.0, 3.15, mat("#5c9c34"))
            roofs.roof(4.5, 10.5, 10.5, 14.0, 3.15, 0.7, cover="tin", paint="green", shape="shed", along="x", over=0.2,
                       seed=51, fascia="#5c9c34")
    elif kind == "redbrick":      # village house of red brick with a rusty roof
        x0, y0, x1, y1 = 4.0, 4.0, 12.0, 12.5
        if stage < 3:
            _brick_house_site(x0, y0, x1, y1, stage)
            return
        box(x0, y0, 0, x1, y1, 0.6, mat("#686868"))
        box(x0, y0, 0.6, x1, y1, 0.6 + FH_VILLAGE, mat("#a85c4c", tex="brick"))
        windows(x0, y0, x1, y1, 0.6, 1, FH_VILLAGE, glz(GLASS), w=1.1, h=1.6, sill=1.0, pitch=2.8, frame=mat("#f4ecd8"))
        if stage == 3:
            # 1960s brick village house: hipped roof of grey asbestos slate (шифер)
            r = roofs.roof(x0, y0, x1, y1, 0.6 + FH_VILLAGE, 2.6, cover="slate", shape="hip", over=0.45, seed=61,
                           fascia="#6c5c4c")
            roofs.stack(9.8, 6.3, r.z_at(9.8, 6.3), h=1.1, w=0.6, color="#a85c4c", cap="slab", seed=6)
            roofs.tv_mast(7.0, 8.25, r.z_at(7.0, 8.25), h=2.4, along="y", seed=8)
            for i in range(12):
                c = 1.0 + i * 1.2
                box(15.3, c, 0, 15.5, c + 0.7, 1.2, mat("#5c9c34"))


def palace(stage=3):
    """Palace of culture (theatre slot, built often): two tall storeys, a portico of six columns, a pediment,
    the stage tower with a flag; a small square with flower beds and lime trees in front."""
    cream, trim = "#e4b048", "#f4ecd8"
    x0, y0, x1, y1 = 0.8, 2.0, 10.3, 14.0
    top = 1.0 + 2 * FH_SHOP
    box(x0, y0, 0, x1 + 2.6, y1, 1.0, mat("#a8a8a8"))                     # stylobate
    for i in range(3):
        box(x1 + 0.6 + i * 0.6, y0 + 2.0, 0, x1 + 1.2 + i * 0.6, y1 - 2.0, 1.0 - i * 0.3, mat("#b8b8b4"))
    box(x0, y0, 1.0, x1, y1, top, mat(cream, tex="plaster"))
    windows(x0, y0, x1, y1, 1.0, 2, FH_SHOP, glz(GLASS), w=1.2, h=2.6, sill=0.7, pitch=2.4, frame=mat(trim))
    for i in range(6):                                                      # portico columns
        c = y0 + 2.5 + i * (y1 - y0 - 5.0) / 5
        cyl(x1 + 2.0, c, 1.0, top - 0.8, 0.42, mat(trim), n=10)
    box(x1, y0 + 1.8, top - 0.8, x1 + 2.6, y1 - 1.8, top, mat(trim))
    roofs.roof(x1, y0 + 1.8, x1 + 2.6, y1 - 1.8, top, 2.6, cover="tin", paint="zinc", along="x", over=0.05, og=0.1,
               seed=81, gable_m=mat(trim), fascia=trim)
    box(x1 + 2.6, y0 + 1.8, top, x1 + 2.7, y1 - 1.8, top + 0.3, mat(trim))
    cap(x0, y0, x1, y1, top, h=0.6, m_wall=mat(trim))
    tar_roof(x0 + 0.3, y0 + 0.3, x1 - 0.3, y1 - 0.3, top, seed=5)
    box(4.0, 6.0, top, 7.0, 10.0, top + 3.2, mat(cream, tex="plaster"))      # stage tower
    tar_roof(4.0, 6.0, 7.0, 10.0, top + 3.2, seed=6, t=0.15)
    from models.town import roof_bits
    roof_bits(x0 + 0.5, y0 + 0.5, 3.8, y1 - 0.5, top + 0.13, seed=5, vents=3, ants=1)
    roofs.vent_stack(5.5, 7.0, top + 3.35, h=0.5, w=0.5, brick=False)
    box(5.5, 8.0, top + 3.35, 5.65, 8.15, top + 7.4, mat("#d8d8d8"))         # flag pole
    box(5.5, 8.15, top + 6.0, 5.6, 10.4, top + 7.4, mat("#c40000", tex="flat"))   # red flag
    text("ДВОРЕЦ КУЛЬТУРЫ", x1 + 2.72, y0 + 2.4, top + 0.6, 0.6, mat("#c8a040", rough=0.4, metal=0.5, tex="flat"),
         face="x", width=7.2, depth=0.04)
    # the square in front: paving, two flower beds, lime trees, benches
    box(x1 + 2.6, 0.5, 0, 15.6, 15.5, 0.01, mat("#8c8a84", tex="panel"))
    yard(seed=8, trees=((14.6, 1.6, "lime", 9.0), (14.6, 14.4, "lime", 9.5)),
         bushes=((12.0, 0.9, 0.7), (12.0, 15.1, 0.7)))
    from models.monuments import flowers, bench
    flowers(13.6, 5.0, 15.2, 7.4)
    flowers(13.6, 8.6, 15.2, 11.0)
    bench(13.7, 3.0)
    bench(13.7, 11.4)


SLOGAN_RED = "#c81c1c"


def roof_slogan(words, x, y0, y1, z, h=2.6, face="x"):
    """Red letters on a steel lattice along a roof edge, the way Soviet towers carried slogans.
    face "x": along the +X edge at x, from y0 to y1."""
    steel = mat("#505050", rough=0.5, metal=0.6)
    for yy in [y0 + (y1 - y0) * i / 4 for i in range(5)]:
        rod(x - 0.3, yy, z, x - 0.3, yy, z + h + 0.5, 0.06, steel)
        rod(x - 0.3, yy, z, x - 1.3, yy, z + 0.01, 0.05, steel)
    for zz in (z + 0.4, z + h + 0.3):
        rod(x - 0.3, y0, zz, x - 0.3, y1, zz, 0.05, steel)
    text(words, x - 0.2, y0, z + 0.4, h * 1.25, mat(SLOGAN_RED, rough=0.4, tex="flat"), face=face,
         width=y1 - y0, depth=0.15)


def tile_tower(stage=3):
    """12-storey point tower of white glazed tiles with red loggia strips, a shop below and a slogan."""
    x0, y0, x1, y1, fh = 3.5, 3.5, 12.5, 12.5, FH
    floors = 12
    built = floors if stage >= 2 else 3
    shop_h = 4.0
    if stage < 3:
        from models import site
        box(x0, y0, 0, x1, y1, 0.3, mat(RAW, tex="panel"))
        site.shell(x0, y0, x1, y1, 0.3, 1, shop_h - 0.3, wall=RAW, pitch=3.0, win_w=2.2, win_h=2.2, sill=0.5, seed=5,
                   n_open=0)
        top = site.shell(x0, y0, x1, y1, shop_h, built, fh, wall="#d0d0cc", pitch=2.25, win_w=1.25, seed=6)
        site.scaffold("y", x0, y0, x1, y1, 0.0, min(top - 2 * fh, shop_h + 3 * fh), u=(0.0, 0.7), seed=6)
        site.yard(x0, y0, x1, y1, seed=6)
        crane(1.2, 1.2, top + 5)
        return
    wall = mat("#d0d0cc", tex="panel") if stage == 3 else mat(RAW, tex="panel")
    box(x0, y0, 0, x1, y1, shop_h, mat("#585c60"))
    top = shop_h + built * fh
    box(x0, y0, shop_h, x1, y1, top, wall)
    windows(x0, y0, x1, y1, shop_h, built, fh, glz(GLASS if stage == 3 else HOLE), w=1.25, h=1.45, sill=0.8,
            pitch=2.25)
    bands(x0, y0, x1, y1, shop_h, built, fh, mat("#c8c4bc"), t=0.15, out=0.03)
    for fl in range(1, built):                        # loggia stacks in the middle of both faces
        z = shop_h + fl * fh
        lived_in_balcony("x", 8.0, z, x1, "#a8402c", seed=fl * 5 + 1)
        lived_in_balcony("y", 8.0, z, y1, "#a8402c", seed=fl * 5 + 3)
    clutter(x0, y0, x1, y1, shop_h, built, fh, 2.25)
    # shop: big windows and a sign on both street faces
    for i in range(3):
        c = y0 + 1.5 + i * 3.0
        box(x1, c - 1.2, 0.5, x1 + 0.1, c + 1.2, 3.0, glz(GLASS2))
        c = x0 + 1.5 + i * 3.0
        box(c - 1.2, y1, 0.5, c + 1.2, y1 + 0.1, 3.0, glz(GLASS2))
    box(x1, y0, 3.1, x1 + 0.25, y1, 3.9, mat("#2c4c8c", tex="flat"))
    text("ХЛЕБ  МОЛОКО", x1 + 0.25, y0 + 0.6, 3.25, 0.65, mat("#f4ecd8", tex="flat"), face="x", width=7.8, depth=0.05)
    box(x0, y1, 3.1, x1, y1 + 0.25, 3.9, mat("#2c4c8c", tex="flat"))
    text("ОВОЩИ", x1 - 2.0, y1 + 0.25, 3.25, 0.65, mat("#f4ecd8", tex="flat"), face="y", width=5.0, depth=0.05)
    flat_roof(x0, y0, x1, y1, top, m_wall=wall, h=0.5, seed=14)
    box(5.0, 5.0, top, 8.0, 8.5, top + 2.6, wall)                       # lift machine room
    tar_roof(4.9, 4.9, 8.1, 8.6, top + 2.6, seed=15, t=0.15)
    ant = mat("#606060", metal=0.6)
    for (ax, ay) in ((6.0, 6.0), (7.2, 7.6)):                         # fishbone TV aerials
        rod(ax, ay, top + 2.6, ax, ay, top + 4.6, 0.04, ant)
        rod(ax, ay - 1.0, top + 4.6, ax, ay + 1.0, top + 4.6, 0.03, ant)
        for k in range(5):
            yy = ay - 0.9 + k * 0.45
            rod(ax - 0.35 + k * 0.04, yy, top + 4.6, ax + 0.35 - k * 0.04, yy, top + 4.6, 0.02, ant)
    roof_slogan("МИРУ - МИР!", x1 - 0.2, y0 + 0.4, y1 - 0.4, top + 0.5)
    yard(seed=7, trees=((1.8, 14.6, "birch", 10.5), (14.6, 1.8, "lime", 9.0)), bushes=((1.6, 1.6, 0.9), (2.0, 8.0, 0.8)))


def _podium(x0, y0, x1, y1, z0, z1, conc):
    """The office tower's podium: a glazed ground floor between concrete piers (the institute's entrance under a
    canopy on +X, a bookshop beside it, more windows on +Y), a sign band, and a second floor of paired windows
    with sun-shade ribs."""
    from models.town import put
    zf = z0 + 3.1                                             # underside of the sign band
    zs = zf + 0.65
    dark, mull = mat("#2c3238", tex="flat"), mat("#a8aaa4", tex="flat")
    g, gs = glz("#4c6078"), glz("#607890")
    pier = mat("#b8b2a6", tex="panel")
    box(x0, y0, z0, x1 - 0.35, y1 - 0.35, z1, dark)
    for face, a, b, w in (("x", y0, y1, x1), ("y", x0, x1, y1)):
        n = 5 if face == "x" else 4
        st = (b - a) / n
        P = lambda u0, u1, za, zb, d0, d1, m: put(face, x0, y0, x1, y1, u0, u1, za, zb, d0, d1, m)
        for i in range(n):
            u0, u1 = a + st * i + 0.25, a + st * (i + 1) - 0.25
            um = (u0 + u1) / 2
            entry = face == "x" and i == 3
            if not entry:                                     # shop window: stall riser, two panes, a transom
                P(u0 - 0.24, u1 + 0.24, z0, z0 + 0.4, -0.34, -0.12, mat("#6c6860", tex="panel"))
                for p, q in ((u0, um - 0.04), (um + 0.04, u1)):
                    P(p, q, z0 + 0.45, z0 + 2.25, -0.34, -0.26, gs)
                    P(p, q, z0 + 2.35, zf, -0.34, -0.26, g)
            # second floor: a strip of windows with a spandrel under it
            P(u0 - 0.24, u1 + 0.24, zs, zs + 0.7, -0.34, -0.04, conc)
            for k in range(3):
                p, q = u0 + (u1 - u0) * k / 3, u0 + (u1 - u0) * (k + 1) / 3
                P(p + 0.04, q - 0.04, zs + 0.72, z1 - 0.02, -0.34, -0.25, g)
                P(q - 0.05, q + 0.05, zs + 0.7, z1 - 0.01, -0.34, -0.1, mull)
        for i in range(n + 1):                                # piers through both floors
            u = min(max(a + st * i, a + 0.25), b - 0.25)
            if face == "y" and i == n:
                continue                                      # the corner pier belongs to the +X face
            P(u - 0.25, u + 0.25, z0, zf, -0.34, 0.05, pier)
            P(u - 0.16, u + 0.16, zs, z1 - 0.005, -0.34, 0.08, pier)
        P(a, b - (0.0 if face == "x" else 0.36), zf, zs, -0.35, 0.02, mat("#8c887c", tex="panel"))
    st = (y1 - y0) / 5
    # goods in the windows of the bookshop
    for k, c in enumerate(("#a85c48", "#c8a050", "#4c7c84", "#c8c0a8", "#8c9c70", "#a85c48")):
        u = y0 + 0.6 + k * 1.2 + (0.25 if k > 1 else 0) + (0.25 if k > 3 else 0)
        put("x", x0, y0, x1, y1, u, u + 0.7, z0 + 0.5, z0 + 1.0 + 0.35 * (k % 2), -0.26, -0.24, mat(c, tex="flat"))
    put("x", x0, y0, x1, y1, y0 + 0.5, y0 + 3 * st - 0.4, zf - 0.18, zs + 0.12, 0.02, 0.12, mat("#7c3c30", tex="flat"))
    text("КНИГИ", x1 + 0.12, y0 + 1.6, zf - 0.06, 0.74, mat("#e8dcc0", tex="flat"), face="x", width=4.4, depth=0.05)
    # the institute's entrance: glazed doors, steps, a canopy on two posts, name plates
    e0, e1 = y0 + 3 * st + 0.25, y0 + 4 * st - 0.25
    em = (e0 + e1) / 2
    put("x", x0, y0, x1, y1, e0, e1, z0, zf, -0.34, -0.3, mat("#8c8470", emit=0.1, tex="flat"))
    for p, q in ((e0 + 0.08, em - 0.05), (em + 0.05, e1 - 0.08)):
        put("x", x0, y0, x1, y1, p, q, z0 + 0.1, z0 + 2.15, -0.3, -0.26, gs)
        put("x", x0, y0, x1, y1, p, q, z0 + 2.3, zf - 0.1, -0.3, -0.26, g)
    put("x", x0, y0, x1, y1, em - 0.05, em + 0.05, z0, zf, -0.3, -0.2, mull)
    put("x", x0, y0, x1, y1, e0, e1, z0 + 2.15, z0 + 2.3, -0.3, -0.2, mull)
    for k in range(3):
        box(x1 + 0.52, e0 - 0.4 + 0.06 * k, 0, x1 + 1.7 - k * 0.35, e1 + 0.4 - 0.06 * k, 0.2 * (k + 1) + 0.01, mat(("#98948a", "#a4a094", "#b0aca0")[k], tex="panel"))
    box(x1 + 0.03, e0 - 0.7, zf - 0.32, x1 + 2.3, e1 + 0.7, zf - 0.05, conc)
    box(x1 + 0.13, e0 - 0.6, zf - 0.05, x1 + 2.2, e1 + 0.6, zf - 0.01, mat(PATCH, tex="roof"))
    for c in (e0 - 0.45, e1 + 0.3):
        box(x1 + 1.95, c, 0, x1 + 2.1, c + 0.15, zf - 0.33, mat("#8c908c", metal=0.4, tex="flat"))
    for k in range(2):
        put("x", x0, y0, x1, y1, e1 + 0.32, e1 + 0.68 - 0.05, z0 + 1.2 + k * 0.6, z0 + 1.65 + k * 0.6, 0.05, 0.08,
            mat(("#2c3c5c", "#7c3c30")[k], tex="flat"))


def modern_office(stage=3, ox=-2.0):
    """Late-Soviet administration tower (1977): concrete fins, ribbon glazing, a glass podium,
    the state emblem on the crown. ox: the house table puts this sprite 2 m along x."""
    X = lambda v: v + ox
    fin, glass = mat("#d0ccc4", tex="panel"), glz(GLASS if stage == 3 else HOLE)
    x0, y0, x1, y1 = X(5.0), 3.5, X(13.5), 12.5
    pod = 7.0
    box(X(2.5), 1.0, 0, X(14.5), 15.0, 0.6, mat("#8c8c88"))
    if stage < 3:
        from models import site
        site.shell(X(3.0), 1.5, X(14.0), 14.5, 0.6, 2, (pod - 0.6) / 2, wall=RAW, tex="panel", pitch=2.8, win_w=2.0, win_h=1.9,
                   sill=0.6, seed=77, n_open=0)
        box(X(3.3), 1.8, pod - 0.03, X(13.7), 14.2, pod + 0.05, mat("#b8b4a8", tex="panel"))
        top = site.shell(x0, y0, x1, y1, pod, 6 if stage == 2 else 2, FH_PUBLIC, wall="#d0ccc4", tex="panel", pitch=1.5,
                         win_w=1.0, win_h=1.9, sill=0.6, seed=78, frame=True)
        site.yard(X(3.0), 1.5, X(14.0), 14.5, tex="panel", seed=77, area=(ox, 0.0, 16.0 + ox, 16.0))
        crane(X(2.0) + 0.6, 1.2, top + 5)
        return
    _podium(X(3.0), 1.5, X(14.0), 14.5, 0.6, pod - 0.6, fin)
    cap(X(2.8), 1.3, X(14.3), 14.7, pod - 0.6, h=0.9, m_wall=fin)
    tar_roof(X(3.1), 1.6, X(14.0), 14.4, pod - 0.6, seed=17)
    floors = 6                     # low enough that offices do not outgrow the housing
    fh = FH_PUBLIC
    built = floors
    top = pod + built * fh
    box(x0, y0, pod, x1, y1, top, glass)
    for fl in range(built + 1):                                                 # ribbon spandrels
        z = pod + fl * fh
        box(x0 - 0.05, y0 - 0.05, z - 0.45, x1 + 0.1, y1 + 0.1, z + 0.45, mat("#7898b4", tex="panel"))
    for i in range(7):                                                          # vertical fins
        c = y0 + i * (y1 - y0) / 6
        box(x1, c - 0.18, pod, x1 + 0.7, c + 0.18, top + 3.0, fin)
        c2 = x0 + i * (x1 - x0) / 6
        box(c2 - 0.18, y1, pod, c2 + 0.18, y1 + 0.7, top + 3.0, fin)
    box(x0, y0, top, x1, y1, top + 3.0, fin)                                    # crown
    tar_roof(x0 + 0.2, y0 + 0.2, x1 - 0.2, y1 - 0.2, top + 3.0, seed=18)
    # name band on the crown instead of the state emblem (that belongs to one building in town)
    box(x1 + 0.7, y0 + 0.5, top + 0.9, x1 + 0.8, y1 - 0.5, top + 2.1, mat("#2c4c8c", tex="flat"))
    text("ГИПРОГОР", x1 + 0.8, y0 + 1.2, top + 1.12, 0.85, mat("#e8e4d8", tex="flat"), face="x", width=y1 - y0 - 2.4,
         depth=0.04)
    from models import roofs
    roofs.machine_room(X(7.5), 6.0, X(10.5), 10.0, top + 3.0, 2.5, mat("#b8b4a8", tex="panel"), seed=19)
    rod(X(9.0), 8.0, top + 5.5, X(9.0), 8.0, top + 12.0, 0.08, mat("#c0c0c0", metal=0.7))   # radio mast
    for k in range(3):
        rod(X(8.4), 8.0, top + 8.0 + k * 1.3, X(9.6), 8.0, top + 8.0 + k * 1.3, 0.03, mat("#c0c0c0", metal=0.7))


KINDS = dict(tile_tower=tile_tower, modern_office=modern_office, khrushchyovka=khrushchyovka, panel9=panel9, panel12=panel12, brick_tower=brick_tower,
             brick_khrushchyovka=brick_khrushchyovka, house_of_soviets=house_of_soviets,
             stalin_spire=stalin_spire, stalin_house=stalin_house, izba=izba, village=village, palace=palace)


@site.apart
def build(kind, **kw):
    set_roof(kind, kw.get("v"))
    KINDS[kind](**kw)
