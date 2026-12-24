"""Sub-arctic town houses: a Siberian Soviet town (Norilsk, Yakutsk). build(kind=..., stage=1|2|3, snow=False, **kw).

Panel blocks on piles over a ventilated crawl space, colourful Norilsk facades, wooden barracks and
log houses, insulated heating mains above ground. snow=True gives the "above the snow line" sprite:
the same model with snow on every upward face (snowfall()). The kinds register in models/town.py's
tables, so town.build() does the tile clipping (part=), offsets (dx, dy) and ground clipping.
Sub-tropical kinds live in models/climate_south.py.
"""
import random
import bpy
import kit
from kit import box, cyl, gable, hip, mat, windows, bands, text, rod
from models import town, bld, roofs, site
from models.town import (kind, gkind, put, door, shopfront, loggia, pilasters, faces_box, cornice, parapet_roof,
                         antenna, chimney, scaffold, block, raw_top, wins, ribbon, roof_bits, stage_crane, TRIM,
                         DARK, ROOF, DOOR, GRASS, PAVE, DIRT, ASPHALT)
from models.bld import crane, glz, HOLE, RAW, GLASS, GLASS2, CONCRETE, slab_block
from models.bld import (FH, FH_PUBLIC, FH_SHOP, FH_VILLAGE, CAP, PATCH, TIN_GREEN, TIN_RED, TIN_GREY, tar_roof, cap,
                        bush, LAWN, LAWN2)

TILE = kit.TILE
SNOW = "#dce0e8"
PILE = "#8c8c88"
CRAWL = "#2c2c2c"
CLAD = "#b8bcc0"          # aluminium cladding of the heating mains


# ---------------------------------------------------------------- snow

def snowfall(objs, t=0.22, min_nz=0.5, min_w=0.15):
    """Snow on every upward face of objs: a slab of thickness t on each face whose normal points up
    and that is at least min_w wide both ways (thin trim and log courses stay bare)."""
    sm = mat(SNOW, rough=0.95, tex="plaster")
    verts, faces = [], []
    for o in objs:
        if o.type != "MESH" or not o.data.materials:
            continue
        if kit._tex_of.get(o.data.materials[0].name) in ("glass",):
            continue
        mw = o.matrix_world
        rot = mw.to_3x3()
        for p in o.data.polygons:
            n = (rot @ p.normal).normalized()
            if n.z < min_nz:
                continue
            pts = [mw @ o.data.vertices[i].co for i in p.vertices]
            if min(max(v.x for v in pts) - min(v.x for v in pts), max(v.y for v in pts) - min(v.y for v in pts)) < min_w:
                continue
            if max(v.z for v in pts) < 0.05:          # the ground itself: its own snow style covers it
                continue
            k, m = len(verts), len(pts)
            verts += [(v.x, v.y, v.z + 0.004) for v in pts] + [(v.x, v.y, v.z + t) for v in pts]
            faces.append(tuple(range(k + m - 1, k - 1, -1)))
            faces.append(tuple(range(k + m, k + 2 * m)))
            faces += [(k + i, k + (i + 1) % m, k + m + (i + 1) % m, k + m + i) for i in range(m)]
    if faces:
        kit.mesh(verts, faces, sm, "snow")


# Trees and shrubs round the finished northern houses (tile metres, before the part/dx/dy shift); the lawns
# are in the grounds (north_ground), so the heating mains there stay visible. Summer: birch, larch, shrubs;
# above the snow line: snowy Siberian spruces and bare larches, snow mounds instead of shrubs.
GREEN_N = {
    "north_flats": dict(trees=((15.0, 2.2, "birch", 10.0), (15.2, 13.6, "larch", 11.0), (1.4, 15.2, "birch", 9.0)),
                        bushes=((14.6, 5.0, 0.7), (14.6, 11.0, 0.8))),
    "polar_tower": dict(trees=((14.8, 1.8, "larch", 12.0), (1.8, 14.8, "birch", 10.0), (14.6, 14.6, "birch", 9.0)),
                        bushes=((14.4, 6.0, 0.8), (8.0, 14.4, 0.7))),
    "color_tower": dict(trees=((14.8, 1.6, "birch", 11.0), (1.8, 14.6, "larch", 12.0)),
                        bushes=((14.3, 9.0, 0.8), (6.0, 14.2, 0.7), (14.4, 14.0, 0.7))),
    "long_slab": dict(trees=((6.0, 14.8, "birch", 10.0), (11.0, 15.0, "larch", 11.0), (21.0, 14.8, "birch", 9.5),
                             (26.5, 15.0, "larch", 11.0)),
                      bushes=((3.0, 14.4, 0.7), (8.5, 14.6, 0.6), (18.5, 14.6, 0.7), (29.5, 14.4, 0.7))),
    "admin9": dict(trees=((15.0, 1.6, "birch", 10.0), (1.6, 15.0, "birch", 10.0)), bushes=((15.0, 12.6, 0.7),)),
    "hotel_tower": dict(trees=((15.2, 1.4, "larch", 11.0),), bushes=((15.0, 12.0, 0.6),)),
    "wooden_barrack": dict(trees=((14.6, 14.6, "birch", 10.0), (1.6, 15.0, "larch", 11.0)),
                           bushes=((14.0, 3.0, 0.8), (14.0, 12.0, 0.7))),
    "brick_duplex": dict(trees=((14.8, 15.0, "birch", 9.5), (1.6, 15.2, "birch", 10.0)),
                         bushes=((14.6, 2.0, 0.8), (14.6, 8.0, 0.7), (8.0, 15.2, 0.7))),
    "finnish_house": dict(trees=((14.0, 14.6, "birch", 9.0), (2.0, 14.8, "larch", 10.0)),
                          bushes=((13.6, 3.0, 0.8), (13.6, 8.0, 0.8))),
    "izba_north": dict(trees=((14.6, 14.8, "birch", 9.0),), bushes=((13.8, 2.5, 0.8), (13.8, 13.5, 0.7))),
    "shlak_house": dict(trees=((15.0, 1.6, "birch", 9.5), (15.0, 15.0, "larch", 10.0)),
                        bushes=((14.6, 8.0, 0.7), (7.5, 15.2, 0.7), (4.0, 15.2, 0.7))),
    "stalin_north": dict(trees=((15.2, 15.2, "birch", 8.5),)),
    "trading_house": dict(trees=((15.0, 1.4, "birch", 9.0),)),
    "dk": dict(trees=((15.3, 1.0, "birch", 9.0), (15.3, 15.2, "birch", 9.0))),
    "hotel_north": dict(trees=((15.0, 1.6, "birch", 10.0), (15.0, 25.0, "larch", 11.0), (15.0, 30.4, "birch", 9.5)),
                        bushes=((15.0, 9.0, 0.7), (15.0, 22.0, 0.7))),
    "modern_store": dict(trees=((1.4, 15.2, "birch", 10.0),), bushes=((15.2, 1.6, 0.6),)),
    "khrushchyovka": dict(trees=((14.4, 2.6, "sib_spruce", 9.5), (14.3, 13.4, "larch", 9.0), (1.4, 15.0, "sib_spruce", 11.0))),
}


def north_green(g, snow, seed=1):
    """Trees and shrubs of GREEN_N entry g; returns the new objects."""
    from models import treeplace
    before = set(bpy.data.objects)
    for i, (x, y, sp, h) in enumerate(g.get("trees", ())):
        if snow:
            sp = "sib_spruce" if sp in ("birch", "sib_spruce") else "larch"
        elif sp == "sib_spruce":
            sp = "spruce"
        treeplace.place(x, y, sp, h=h, seed=seed * 7 + i, snow=snow)
    for i, b in enumerate(g.get("bushes", ())):
        if snow:                              # bare winter shrub in a drift of snow
            treeplace.shrub(b[0], b[1], 0.0, b[2], seed=seed + i, cols=treeplace.SHRUB_DRY)
            kit.ball(b[0], b[1], 0.0, b[2] * 1.1, mat(SNOW, rough=0.95, tex="plaster"), sx=1.3, sz=0.35, n=10)
        else:
            bush(b[0], b[1], b[2], seed=seed + i)
    return [o for o in bpy.data.objects if o not in before and o.type == "MESH"]


def snow_yard(edge=0.35):
    """A snowed-in plot drawn with the house (its ground is OpenGFX's concrete): snow with a trodden path."""
    box(edge, edge, 0, TILE - edge, TILE - edge, 0.03, mat(SNOW, rough=0.95, tex="plaster"))
    box(12.5, 7.0, 0, TILE - edge, 9.0, 0.035, mat("#b0b4bc", tex="plaster"))


def town_build(kind, part=None, dx=0, dy=0, **kw):
    """town.build, but with every new object's transform baked into its mesh before the part clip:
    town._clip/_shift move mesh vertices only, so trees (treeplace) and limbs/rods, which sit in their
    object transform, of the other tile would survive the clip unshifted (floating rhombs, stray trees)."""
    if kind in town.GROUNDS:
        return town.build(kind, part=part, dx=dx, dy=dy, **kw)
    before = set(bpy.data.objects)
    town.build(kind, **kw)
    objs = [bake(o) for o in bpy.data.objects if o not in before and o.type == "MESH"]
    px, py = part if part is not None else (0, 0)
    if part is not None:
        town._clip(objs, px * TILE, py * TILE, px * TILE + TILE, py * TILE + TILE)
        objs = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    if part is not None or dx or dy:
        town._shift(objs, -px * TILE - dx, -py * TILE - dy)


@site.apart
def build(kind, snow=False, part=None, dx=0, dy=0, **kw):
    before = set(bpy.data.objects)
    if kind in ("north_ground", "grounded"):
        kw["snow"] = snow                     # these paint their own snowy ground
    green_kind = kw.get("inner", kind)
    if kind in bld.KINDS and kind not in town.KINDS:
        if kind == "khrushchyovka" and snow:
            kw["green"] = False               # no summer lawn under the snow: snow_yard() instead
            snow_yard()
        bld.build(kind, **kw)
    else:
        town_build(kind, part, dx, dy, **kw)
    if snow:
        snowfall([o for o in bpy.data.objects if o not in before and o.type == "MESH"])
    g = GREEN_N.get(green_kind)
    if g and kw.get("stage", 3) == 3 and kind != "north_ground":
        gb = set(bpy.data.objects)
        objs = [bake(o) for o in north_green(g, snow, seed=len(green_kind))]
        if part is not None:                  # the same clipping and shift as town.build
            px, py = part
            town._clip(objs, px * TILE, py * TILE, px * TILE + TILE, py * TILE + TILE)
            objs = [o for o in bpy.data.objects if o not in gb and o.type == "MESH"]
        if part is not None or dx or dy:
            ox, oy = (part[0] * TILE, part[1] * TILE) if part is not None else (0.0, 0.0)
            town._shift(objs, -ox - dx, -oy - dy)


def lift(objs, dz):
    for o in objs:
        for v in o.data.vertices:
            v.co.z += dz
        o.data.update()


def on_piles(x0, y0, x1, y1, h, fn):
    """Build fn() (a model standing on z = 0) raised by h on piles over a dark crawl space."""
    before = set(bpy.data.objects)
    site.LIFT[0] = h
    fn()
    site.LIFT[0] = 0.0
    lift([o for o in bpy.data.objects if o not in before and o.type == "MESH" and not o.get("site_ground")], h)
    box(x0 + 0.5, y0 + 0.5, 0, x1 - 0.5, y1 - 0.5, h, mat(CRAWL, tex="flat"))
    m = mat(PILE, tex="panel")
    for face, (a, b) in (("x", (y0, y1)), ("y", (x0, x1))):
        n = max(2, int((b - a) / 2.4))
        for i in range(n + 1):
            c = a + 0.25 + (b - a - 0.5) * i / n
            put(face, x0, y0, x1, y1, c - 0.22, c + 0.22, 0, h, -0.6, -0.15, m)
    # grillage beam under the building's edge
    put("x", x0, y0, x1, y1, y0, y1, h - 0.35, h, -0.5, 0.0, m)
    put("y", x0, y0, x1, y1, x0, x1, h - 0.35, h, -0.5, 0.0, m)


def parapet(x0, y0, x1, y1, z, m_par, roof=ROOF, h=0.6, t=0.3, seed=0):
    """A parapet of facade material m_par with a dark metal cap round a bitumen roof (bld.cap / tar_roof;
    roof is ignored: every flat roof of the set is bitumen)."""
    cap(x0, y0, x1, y1, z, h=h, m_wall=m_par, t=t)
    tar_roof(x0 + t, y0 + t, x1 - t, y1 - t, z, seed=seed or int(x1 * 5 + y1 * 3 + z))


def dark_canopy(x0, y0, x1, y1, z0, z1):
    """A concrete entrance canopy covered with rubiroid (no bright slab tops)."""
    box(x0, y0, z0, x1, y1, z1, mat(CONCRETE))
    box(x0, y0, z1, x1, y1, z1 + 0.04, mat(PATCH, tex="roof"))


# ---------------------------------------------------------------- grounds

def heating_main(axis, at, a, b, z=0.7, loop=None):
    """Twin insulated pipes on concrete sleepers, along x (axis "x", at = y) or y; loop = position of
    a U-shaped expansion loop (bends out by 2.4 m towards the tile's inside)."""
    cl, sl = mat(CLAD, rough=0.45, metal=0.5, tex="metal"), mat("#8c8c84", tex="panel")
    for k, off in enumerate((0.0, 0.62)):
        r = 0.24 - 0.04 * k
        p = at + off if axis == "x" else at + off
        segs = [(a, b)]
        if loop is not None:
            segs = [(a, loop - 1.2), (loop + 1.2, b)]
        for s0, s1 in segs:
            if axis == "x":
                limb((s0, p, z + r), (s1, p, z + r), r, r, cl, n=10)
            else:
                limb((p, s0, z + r), (p, s1, z + r), r, r, cl, n=10)
        if loop is not None:
            d = -2.4 + off * 2
            pts = [(loop - 1.2 - off * 0.4, 0), (loop - 1.2 - off * 0.4, d), (loop + 1.2 + off * 0.4, d), (loop + 1.2 + off * 0.4, 0)]
            for (u0, w0), (u1, w1) in zip(pts, pts[1:]):
                if axis == "x":
                    limb((u0, p + w0, z + r), (u1, p + w1, z + r), r, r, cl, n=10)
                else:
                    limb((p + w0, u0, z + r), (p + w1, u1, z + r), r, r, cl, n=10)
    u = a + 0.8
    while u < b:
        if axis == "x":
            box(u - 0.2, at - 0.4, 0, u + 0.2, at + 1.0, z, sl)
        else:
            box(at - 0.4, u - 0.2, 0, at + 1.0, u + 0.2, z, sl)
        u += 3.2


def woodpile(x, y, l=3.0, h=1.1, along="y"):
    m = mat("#7c6448", tex="wood")
    for k in range(4):
        zz = k * h / 4
        if along == "y":
            limb((x, y, zz + 0.15), (x, y + l, zz + 0.15), 0.14, 0.14, m, n=6)
            limb((x + 0.3, y, zz + 0.15), (x + 0.3, y + l, zz + 0.15), 0.14, 0.14, m, n=6)
        else:
            limb((x, y, zz + 0.15), (x + l, y, zz + 0.15), 0.14, 0.14, m, n=6)
            limb((x, y + 0.3, zz + 0.15), (x + l, y + 0.3, zz + 0.15), 0.14, 0.14, m, n=6)
    if along == "y":
        box(x - 0.3, y - 0.2, h, x + 0.6, y + l + 0.2, h + 0.15, mat("#5c5c5c", tex="metal"))
    else:
        box(x - 0.2, y - 0.3, h, x + l + 0.2, y + 0.6, h + 0.15, mat("#5c5c5c", tex="metal"))


def picket(axis, at, a, b, h=1.2, color="#6c6458"):
    """A plank fence along x (at = y) or y."""
    m = mat(color, tex="wood")
    u = a
    while u < b:
        if axis == "x":
            box(u, at, 0, u + 0.12, at + 0.06, h, m)
        else:
            box(at, u, 0, at + 0.06, u + 0.12, h, m)
        u += 0.3
    if axis == "x":
        box(a, at - 0.04, h * 0.7, b, at, h * 0.7 + 0.1, m)
    else:
        box(at - 0.04, a, h * 0.7, at, b, h * 0.7 + 0.1, m)


@gkind
def north_ground(snow=False, style="yard", foot=None, pipes=True, wood=False, fence=False, seed=1):
    """Ground of a northern house. style: yard (gravel and tundra grass), paved (cleared concrete),
    site (a building site: mud, piles going in). snow: everything under snow, trodden paths."""
    z = 0.002
    A, B = -1.0, TILE + 1.0
    rnd = random.Random(seed)
    if snow:
        box(A, A, 0, B, B, z, mat(SNOW, tex="plaster"))
        if style == "paved":
            box(A, A, 0, B, B, z + 0.0005, mat("#b4b4b0", tex="panel"))
        if foot:
            x0, y0, x1, y1 = foot
            box(x1, (y0 + y1) / 2 - 0.7, 0, B, (y0 + y1) / 2 + 0.7, z + 0.001, mat("#b8bcc0", tex="plaster"))
            box((x0 + x1) / 2 - 0.7, y1, 0, (x0 + x1) / 2 + 0.7, B, z + 0.001, mat("#b8bcc0", tex="plaster"))
        for i in range(5):             # drifts
            x, y = rnd.uniform(1, 15), rnd.uniform(1, 15)
            if foot and foot[0] - 1 < x < foot[2] + 1 and foot[1] - 1 < y < foot[3] + 1:
                continue
            kit.ball(x, y, 0, rnd.uniform(0.6, 1.2), mat(SNOW, tex="plaster"), sx=1.6, sy=1.0, sz=0.35, n=10)
    elif style == "paved":
        box(A, A, 0, B, B, z, mat("#8c8c88", tex="panel"))
        for i in range(4):             # grey heaps of shovelled snow
            x, y = rnd.choice(((rnd.uniform(0.5, 3), rnd.uniform(1, 15)), (rnd.uniform(1, 15), rnd.uniform(0.5, 3))))
            kit.ball(x, y, 0, rnd.uniform(0.5, 0.9), mat("#c8ccd0", tex="plaster"), sx=1.4, sz=0.5, n=10)
    elif style == "site":
        box(A, A, 0, B, B, z, mat("#5c5040", tex="roof"))
        if foot:
            x0, y0, x1, y1 = foot
            box(x0 - 0.5, y0 - 0.5, 0, x1 + 0.5, y1 + 0.5, z + 0.001, mat("#4c4438", tex="roof"))
    else:
        # a lawn of tough northern grass with worn gravel patches (no more bare gravel yards)
        box(A, A, 0, B, B, z, mat("#506a32", tex="roof"))
        for i in range(9):
            x, y = rnd.uniform(0, 16), rnd.uniform(0, 16)
            col = ("#5e7438", "#6c6854", "#465e2c")[i % 3]
            box(x - 0.9, y - 0.7, 0, x + 0.9, y + 0.7, z + 0.00008 * (i + 1), mat(col, tex="roof"))
        if foot:
            x0, y0, x1, y1 = foot
            box(x0 - 0.6, y0 - 0.6, 0, x1 + 0.6, y1 + 0.6, z + 0.001, mat("#7c7870", tex="panel"))
            box(x1, (y0 + y1) / 2 - 0.7, 0, B, (y0 + y1) / 2 + 0.7, z + 0.0015, mat("#8c8880", tex="panel"))
    if pipes:
        heating_main("x", 14.6, -1.0, 17.0, loop=6.0)
    if wood:
        woodpile(1.2, 1.5, l=4.0)
    if fence:
        picket("y", 0.4, 0.0, 16.0)
        picket("x", 0.4, 0.0, 16.0)


@gkind
def grounded(inner, ground="paved", snow=False, seed=1, **kw):
    """A house whose table ground is bare land (3924): the house sprite brings its own paved plot
    (palettized with alpha=200, clipped like a ground sprite). The snow pass leaves the plot alone."""
    north_ground(snow=snow, style=ground, pipes=False, seed=seed)
    town.KINDS[inner](**kw)


# ---------------------------------------------------------------- panel blocks


def bake(o):
    """Bake an object's transform into its mesh: town._clip/_shift (multi-tile parts) work on mesh
    coordinates, so an unbaked limb or rod of the other tile would survive the clip, unshifted."""
    if o.data.users > 1:
        o.data = o.data.copy()
    o.data.transform(o.matrix_world)
    o.matrix_world = __import__("mathutils").Matrix.Identity(4)
    return o


def limb(*a, **kw):
    return bake(kit.limb(*a, **kw))


def canopy(face, x0, y0, x1, y1, c, z, col, w=2.4, d=1.4):
    """A painted entrance canopy (thin slab with a coloured fascia) on the +X or +Y face at c along it."""
    put(face, x0, y0, x1, y1, c - w / 2, c + w / 2, z, z + 0.3, 0, d, mat(col, tex="panel"))


@kind
def north_flats(stage=3):
    """5-storey panel block on piles (Norilsk, 1960s-70s): ochre-painted panels, blue loggia fronts, a
    terracotta cold vestibule at the entrance."""
    x0, y0, x1, y1, hp = 2.5, 1.5, 13.5, 14.5, 1.5

    def body():
        slab_block(x0, y0, x1, y1, 5, FH, "#d6a24c", "#8c6c3c", stage=stage, balconies=(("y", 5.0), ("y", 10.5)),
                   balc="#3c68a8", machine=False, roof="#5c5c5c", crane_at=(1.2, 1.2))
    on_piles(x0, y0, x1, y1, hp, body)
    if stage == 3:
        # cold vestibule at the entrance, steps up from the ground
        box(x1, 6.4, hp, x1 + 1.8, 9.0, hp + 2.8, mat("#b4583c", tex="plaster"))
        box(x1 + 1.8, 7.0, hp, x1 + 1.85, 8.4, hp + 2.2, mat(DOOR, tex="wood"))
        for k in range(4):
            box(x1 + 1.8 + k * 0.35, 6.8, 0, x1 + 2.2 + k * 0.35, 8.6, hp - k * 0.38, mat("#9c9c98", tex="panel"))


@kind
def polar_tower(stage=3):
    """9-storey point block on piles with Norilsk's painted stripes (red and yellow on white panels)."""
    x0, y0, x1, y1, hp, fh, n = 3.0, 3.0, 13.0, 13.0, 1.6, FH, 9

    def body():
        slab_block(x0, y0, x1, y1, n, fh, "#d8d8d4", "#8c8c88", stage=stage, balconies=(("y", 5.5), ("x", 10.0)),
                   balc="#e0b030", crane_at=(1.2, 1.2))
        if stage == 3:
            top = 0.9 + n * fh
            for face, c, w, col in (("y", 8.4, 1.6, "#c0402c"), ("x", 5.6, 1.6, "#c0402c"),
                                    ("y", 11.9, 1.4, "#e8b428"), ("x", 12.3, 1.2, "#e8b428"),
                                    ("y", 3.6, 1.0, "#2c6c9c")):
                put(face, x0, y0, x1, y1, c - w / 2, c + w / 2, 0.9, top, 0.02, 0.07, mat(col, tex="panel"))
            text("СЛАВА ТРУДУ", x1 + 0.1, y0 + 0.8, top - 2.2, 1.1, mat("#c04c3c", tex="flat"), face="x", width=8.4)
    on_piles(x0, y0, x1, y1, hp, body)


@kind
def color_tower(stage=3):
    """1978 12-storey point tower on piles: blue-grey panels, white loggia stacks, a lift house."""
    x0, y0, x1, y1, hp, fh, n = 3.5, 3.0, 13.0, 12.5, 1.5, FH, 12

    def body():
        slab_block(x0, y0, x1, y1, n, fh, "#86a2cc", "#56688c", stage=stage,
                   balconies=(("y", 5.5), ("y", 10.0), ("x", 6.0)), balc="#ecece6", crane_at=(1.2, 1.2))
        if stage == 3:
            top = 0.9 + n * fh
            for c in (7.8,):
                put("y", x0, y0, x1, y1, c - 0.7, c + 0.7, 0.9, top, 0.02, 0.08, mat("#24447c", tex="panel"))
                put("x", x0, y0, x1, y1, c + 1.0, c + 2.4, 0.9, top, 0.02, 0.08, mat("#24447c", tex="panel"))
            canopy("x", x0, y0, x1, y1, 9.6, 3.2, "#3c845c")
    on_piles(x0, y0, x1, y1, hp, body)


@kind
def long_slab(stage=3):
    """2 x 1 tiles: a 9-storey slab on piles, 28 m long (Norilsk's "long house"), six entrances."""
    x0, y0, x1, y1, hp, fh, n = 1.5, 3.0, 30.5, 13.0, 1.5, FH, 9

    def body():
        slab_block(x0, y0, x1, y1, n, fh, "#c2704c", "#7c4430", stage=stage,
                   balconies=(("y", 4.0), ("y", 9.5), ("y", 15.0), ("y", 20.5), ("y", 26.0)), balc="#ece6d8",
                   machine=False, crane_at=(16.0, 1.0))
        if stage == 3:
            top = 0.9 + n * fh
            for c in (2.5, 28.5):          # painted gable-end bands
                put("y", x0, y0, x1, y1, c - 1.2, c + 1.2, 0.9, top, 0.02, 0.07, mat("#3c7c58", tex="panel"))
            put("x", x0, y0, x1, y1, y0 + 1.0, y1 - 1.0, 0.9, top, 0.02, 0.07, mat("#3c7c58", tex="panel"))
            for c in (6.8, 17.8, 23.3):
                canopy("y", x0, y0, x1, y1, c, 3.0, "#d8a440")
            for mx in (8.0, 23.0):
                roofs.machine_room(mx - 1.6, 6.0, mx + 1.6, 10.0, top, 2.4, mat("#d0c8b4", tex="panel"), seed=int(mx))
    on_piles(x0, y0, x1, y1, hp, body)


@kind
def admin9(stage=3):
    """1966 office block (also in the south): 9 storeys of white concrete behind vertical fins,
    a glazed ground floor and a flat roof with a plant room."""
    x0, y0, x1, y1, fh, n, z0 = 2.5, 2.5, 13.5, 13.5, FH_PUBLIC, 9, 1.0
    if stage < 3:
        site.house(x0, y0, x1, y1, z0, n if stage == 2 else 3, fh, "#c8c8c0", pitch=2.2, win_w=1.6, win_h=1.6, sill=0.7,
                   frame=True, crane=(1.2, 1.2, 6, "y", 8))
        return
    built = n if stage >= 2 else 3
    box(x0, y0, 0, x1, y1, z0, mat("#6c6c6c" if stage == 3 else RAW))
    top = z0 + built * fh
    if stage == 3:
        box(x0 + 0.5, y0 + 0.5, z0, x1 - 0.5, y1 - 0.5, z0 + fh, mat("#3c3c40", tex="flat"))
        ribbon("x", x0, y0, x1 - 0.5, y1 - 0.5, z0 + 0.2, fh - 0.6, glz(GLASS2), mull_pitch=1.8)
        ribbon("y", x0, y0, x1 - 0.5, y1 - 0.5, z0 + 0.2, fh - 0.6, glz(GLASS2), mull_pitch=1.8)
        box(x0, y0, z0 + fh, x1, y1, top, mat("#c8c8c0", tex="panel"))
        for fl in range(1, built):
            z = z0 + fl * fh
            for face in ("x", "y"):
                ribbon(face, x0, y0, x1, y1, z + 0.7, 1.6, glz(GLASS), mull_pitch=1.4)
            faces_box(x0, y0, x1, y1, z - 0.1, z + 0.12, mat("#6c94b0"), out=0.08)
        for face in ("x", "y"):
            for i in range(9):
                c = (y0 if face == "x" else x0) + 0.6 + i * 1.23
                put(face, x0, y0, x1, y1, c - 0.12, c + 0.12, z0 + fh, top, 0.0, 0.7, mat("#e0e0d8", tex="panel"))
        dark_canopy(x1, 6.0, x1 + 2.2, 10.0, z0 + fh - 0.2, z0 + fh + 0.1)      # entrance canopy
        parapet(x0, y0, x1, y1, top, mat("#b8b8b0"))
        roofs.machine_room(5.0, 5.0, 10.0, 9.0, top, 2.8, mat("#b8b8b0", tex="panel"), seed=33)
        roof_bits(x0, y0, x1, y1, top + 0.5, seed=9, vents=3, ants=1)


@kind
def hotel_tower(stage=3):
    """1974 residential tower (also in the south): 12 storeys of buff tiled concrete with green-fronted
    loggia stacks on a two-storey shop podium. No sign: a town's one hotel is hotel_north."""
    x0, y0, x1, y1, fh, n, z0 = 4.0, 2.5, 12.0, 13.5, FH_PUBLIC, 12, 0.8
    built = n if stage >= 2 else 4
    if stage < 3:
        box(1.5, 1.5, 0, 14.0, 14.5, z0, mat(RAW, tex="panel"))
        site.shell(1.5, 1.5, 14.0, 14.5, z0, 2, 2.8, wall=RAW, pitch=3.0, win_w=2.2, win_h=1.7, sill=0.6, seed=3, n_open=0)
        top = site.shell(x0, y0, x1, y1, z0 + 5.6, built, fh, wall="#c8b494", pitch=2.4, win_w=1.3, win_h=1.5, sill=0.7,
                         seed=5)
        box(x1 + 0.02, 1.8, z0 + 5.58, 13.7, 14.2, z0 + 5.7, mat("#b8b4a8", tex="panel"))
        site.yard(1.5, 1.5, 14.0, 14.5, seed=5)
        crane(1.2, 1.2, top + 5, jib=8)
        return
    # podium
    box(1.5, 1.5, 0, 14.0, 14.5, z0, mat("#6c6c6c" if stage == 3 else RAW))
    box(1.5, 1.5, z0, 14.0, 14.5, z0 + 5.6, mat("#bcb4a4", tex="panel") if stage == 3 else mat(RAW, tex="panel"))
    if stage == 3:
        for face in ("x", "y"):
            ribbon(face, 1.5, 1.5, 14.0, 14.5, z0 + 0.4, 2.2, glz(GLASS2), mull_pitch=1.6)
            ribbon(face, 1.5, 1.5, 14.0, 14.5, z0 + 3.2, 1.8, glz(GLASS), mull_pitch=1.6)
        parapet(1.5, 1.5, 14.0, 14.5, z0 + 5.6, mat("#e0dcd0"))
        dark_canopy(14.0, 6.0, 15.8, 10.5, z0 + 2.6, z0 + 2.9)
    zt = z0 + 5.6
    top = zt + built * fh
    box(x0, y0, zt, x1, y1, top, mat("#c8b494", tex="panel") if stage == 3 else mat(RAW, tex="panel"))
    windows(x0, y0, x1, y1, zt, built, fh, glz(GLASS if stage == 3 else HOLE), w=1.3, h=1.5, sill=0.7, pitch=2.4)
    bands(x0, y0, x1, y1, zt, built, fh, mat("#9c9080"), t=0.15, out=0.04)
    for fl in range(built):
        z = zt + fl * fh
        for c in (5.5, 10.5):
            put("y", x0, y0, x1, y1, c - 1.1, c + 1.1, z - 0.1, z + 0.05, 0, 1.0, mat("#e8e4dc"))
            put("y", x0, y0, x1, y1, c - 1.1, c + 1.1, z, z + 1.0, 0.9, 1.05, mat("#4c8458"))
        put("x", x0, y0, x1, y1, 7.0, 9.4, z - 0.1, z + 0.05, 0, 1.0, mat("#e8e4dc"))
        put("x", x0, y0, x1, y1, 7.0, 9.4, z, z + 1.0, 0.9, 1.05, mat("#4c8458"))
    parapet(x0, y0, x1, y1, top, mat("#e8e4dc"))
    roofs.machine_room(6.0, 6.0, 10.0, 10.0, top, 2.6, mat("#c8b494", tex="panel"), seed=34)


# ---------------------------------------------------------------- older town

@kind
def wooden_barrack(stage=3, v="log"):
    """Pre-war two-storey wooden house on a low stone socle: v=log dark logs with white carved window
    frames, v=plank boarded and painted green."""
    x0, y0, x1, y1, fh, z0 = 3.5, 2.5, 12.0, 13.5, FH, 0.7
    wall, tex = ("#6c5a44", "wood") if v == "log" else ("#6c8464", "wood")
    box(x0, y0, 0, x1, y1, z0, mat("#5c5c58", tex="panel"))
    top = z0 + 2 * fh
    box(x0, y0, z0, x1, y1, top, mat(wall, tex=tex))
    if v == "log":
        for k in range(int(2 * fh / 0.32)):           # log courses
            z = z0 + 0.16 + k * 0.32
            faces_box(x0, y0, x1, y1, z - 0.04, z + 0.04, mat("#4c3c2c", tex="flat"), out=0.04)
    else:
        for k in range(int(2 * fh / 0.25)):
            z = z0 + k * 0.25
            faces_box(x0, y0, x1, y1, z, z + 0.04, mat("#4c6448", tex="flat"), out=0.03)
    for c in (x1, y1):                                  # corner posts
        pass
    box(x1 - 0.3, y1 - 0.3, z0, x1 + 0.15, y1 + 0.15, top, mat("#4c3c2c", tex="wood"))
    fr = mat("#e8e4d8", tex="flat") if v == "log" else mat("#d8d0b8", tex="flat")
    wins("x", x0, y0, x1, y1, z0, 2, fh, glz(GLASS), w=1.0, h=1.4, sill=0.8, pitch=2.2, frame=fr, arch=True)
    wins("y", x0, y0, x1, y1, z0, 2, fh, glz(GLASS), w=1.0, h=1.4, sill=0.8, pitch=2.2, frame=fr, arch=True)
    faces_box(x0, y0, x1, y1, z0 + fh - 0.1, z0 + fh + 0.1, mat("#4c3c2c", tex="wood"), out=0.12)
    # porch with a lean-to roof
    box(x1, 6.5, 0, x1 + 1.8, 9.5, 2.8, mat(wall, tex=tex))
    box(x1 + 1.8, 7.4, 0.3, x1 + 1.85, 8.6, 2.3, mat(DOOR, tex="wood"))
    # log barrack: aged grey slate; plank barrack: roofing felt on battens (qa/ROOF_RESEARCH.md)
    cover = "slate" if v == "log" else "felt"
    roofs.roof(x1, 6.5, x1 + 1.8, 9.5, 2.8, 0.8, cover=cover, old=True, along="x", over=0.2, seed=2,
               gable_m=mat(wall, tex=tex), fascia="#4c3c2c")
    r = roofs.roof(x0, y0, x1, y1, top, 3.0, cover=cover, old=True, along="y", over=0.5, seed=1 if v == "log" else 3,
                   gable_m=mat(wall, tex=tex), fascia="#4c3c2c", barge="#e8e4d8" if v == "log" else "#4c6448")
    for k, c in enumerate((5.0, 11.0)):
        roofs.stack(7.6, c, r.z_at(7.6, c), h=1.3, w=0.65, color="#8c5444", cap=("hood", "slab")[k], seed=k)
    antenna(9.2, 8.0, r.z_at(9.2, 8.0), 2.2)


@kind
def brick_duplex(stage=3):
    """Two-storey red brick house for two families (built by prisoners in the 1940s-50s): hipped roof,
    two porches, a white string course."""
    x0, y0, x1, y1, fh, z0 = 3.0, 2.5, 12.5, 13.5, FH_PUBLIC, 0.9
    wall = "#9c5444"
    if stage == 1:
        site.house(x0, y0, x1, y1, z0, 1, fh, wall, tex="brick", win_w=1.1, win_h=1.5, pitch=2.3)
        return
    if stage == 2:
        site.house(x0, y0, x1, y1, z0, 2, fh, wall, tex="brick", win_w=1.1, win_h=1.5, pitch=2.3)
        return
    box(x0, y0, 0, x1, y1, z0, mat("#6c6460" if stage == 3 else RAW, tex="panel"))
    top = z0 + 2 * fh
    box(x0, y0, z0, x1, y1, top, mat(wall, tex="brick") if stage == 3 else mat(RAW, tex="panel"))
    g = glz(GLASS if stage == 3 else HOLE)
    fr = mat("#e0dcd0") if stage == 3 else None
    for face in ("x", "y"):
        wins(face, x0, y0, x1, y1, z0, 2, fh, g, w=1.1, h=1.5, sill=0.8, pitch=2.3, frame=fr)
    faces_box(x0, y0, x1, y1, z0 + fh - 0.05, z0 + fh + 0.15, mat("#e0dcd0"), out=0.08)
    cornice(x0, y0, x1, y1, top, mat("#e0dcd0"), out=0.3, h=0.35)
    for c in (5.2, 10.8):
        box(x1, c - 1.0, 0, x1 + 1.4, c + 1.0, 2.6, mat(wall, tex="brick"))
        box(x1 + 1.4, c - 0.5, 0.3, x1 + 1.45, c + 0.5, 2.3, mat(DOOR, tex="wood"))
        roofs.roof(x1, c - 1.0, x1 + 1.4, c + 1.0, 2.6, 0.7, cover="tin", paint="green", along="x", over=0.15,
                   seed=int(c), gable_m=mat(wall, tex="brick"), fascia="#e0dcd0")
    r = roofs.roof(x0, y0, x1, y1, top + 0.35, 3.0, cover="tin", paint="green", shape="hip", over=0.4, seed=5,
                   fascia="#e0dcd0", gutter=True)
    roofs.stack(6.0, 6.0, r.z_at(6.0, 6.0), h=1.3, w=0.65, color="#9c5444", cap="hood", seed=1)
    roofs.stack(9.6, 10.0, r.z_at(9.6, 10.0), h=1.3, w=0.65, color="#9c5444", cap="slab", seed=2)
    antenna(7.8, 8.0, r.z_at(7.8, 8.0), 2.2)


@kind
def finnish_house(stage=3):
    """A Finnish prefab house (1940s-50s): one and a half storeys of painted boards, steep roof with a
    gable window, a glazed veranda."""
    x0, y0, x1, y1, z0 = 4.0, 4.0, 11.5, 12.0, 0.6
    wall = "#7c9c74"
    box(x0, y0, 0, x1, y1, z0, mat("#5c5c58", tex="panel"))
    top = z0 + FH_VILLAGE
    if stage == 1:
        site.shell(x0, y0, x1, y1, z0, 1, FH_VILLAGE, tex="wood")
        return
    box(x0, y0, z0, x1, y1, top, mat(wall, tex="wood") if stage == 3 else mat("#a08c6c", tex="wood"))
    g = glz(GLASS if stage == 3 else HOLE)
    fr = mat("#e8e4d8", tex="flat") if stage == 3 else None
    wins("x", x0, y0, x1, y1, z0, 1, 3.0, g, w=1.0, h=1.3, sill=0.9, pitch=2.6, frame=fr)
    wins("y", x0, y0, x1, y1, z0, 1, 3.0, g, w=1.0, h=1.3, sill=0.9, pitch=2.6, frame=fr)
    if stage == 2:
        roofs.roof(x0, y0, x1, y1, top, 4.2, cover="boards", fresh=True, along="x", over=0.3, seed=6,
                   gable_m=mat("#a08c6c", tex="wood"), fascia="#a08c6c", ridge=False)        # sheathing
        return
    for k in range(12):
        z = z0 + k * 0.25
        faces_box(x0, y0, x1, y1, z, z + 0.03, mat("#6c5c44", tex="flat"), out=0.03)
    r = roofs.roof(x0, y0, x1, y1, top, 4.2, cover="tin", paint="red", along="x", over=0.45, seed=7,
                   gable_m=mat(wall, tex="wood"), barge="#e8e4d8", fascia="#6c5c44")
    # gable end towards +X: window in the attic
    put("x", x0, y0, x1, y1, 7.4, 8.6, top + 0.6, top + 1.8, 0, 0.1, g)
    put("x", x0, y0, x1, y1, 7.2, 8.8, top + 0.45, top + 2.0, 0, 0.06, fr)
    # veranda on the +Y side
    box(6.0, y1, 0, 10.0, y1 + 2.0, z0, mat("#5c5c58", tex="panel"))
    box(6.0, y1, z0, 10.0, y1 + 2.0, z0 + 0.9, mat("#e8e4d8", tex="wood"))
    put("y", x0, y0, x1, y1, 6.0, 10.0, z0 + 0.9, z0 + 2.4, 1.9, 2.0, glz(GLASS2))
    roofs.roof(6.0, y1, 10.0, y1 + 2.0, z0 + 2.4, 0.6, cover="tin", paint="red", shape="shed", along="x", over=0.15,
               seed=8, fascia="#e8e4d8")
    roofs.stack(7.75, 6.5, r.z_at(7.75, 6.5), h=1.2, w=0.6, color="#8c4c40", cap="hood", seed=3)
    antenna(6.0, 8.0, r.z_at(6.0, 8.0), 2.0)


@kind
def izba_north(stage=3, v="log"):
    """Small houses of the old settlement: v=log a log izba with blue carved window frames and shutters,
    v=barak a single-storey plastered barrack with a long porch."""
    if v == "log":
        x0, y0, x1, y1, z0, h = 4.5, 4.0, 11.5, 12.0, 0.6, FH_VILLAGE
        if stage == 1:
            box(x0, y0, 0, x1, y1, z0, mat("#5c5c58", tex="panel"))
            for k in range(4):
                z = z0 + k * 0.3
                limb((x1, y0, z + 0.15), (x1, y1, z + 0.15), 0.16, 0.16, mat("#8c7454", tex="wood"), n=8)
                limb((x0, y1, z + 0.15), (x1, y1, z + 0.15), 0.16, 0.16, mat("#8c7454", tex="wood"), n=8)
            return
        box(x0, y0, 0, x1, y1, z0, mat("#5c5c58", tex="panel"))
        m = mat("#6c5844" if stage == 3 else "#8c7454", tex="wood")
        for k in range(10):
            z = z0 + k * 0.3
            limb((x1, y0 - 0.2, z + 0.15), (x1, y1 + 0.2, z + 0.15), 0.17, 0.17, m, n=8)
            limb((x0 - 0.2, y1, z + 0.15), (x1 + 0.2, y1, z + 0.15), 0.17, 0.17, m, n=8)
        box(x0, y0, z0, x1 - 0.1, y1 - 0.1, z0 + h, m)
        top = z0 + h
        if stage == 2:
            roofs.roof(x0, y0, x1, y1, top, 2.6, cover="boards", fresh=True, along="y", over=0.3, seed=9,
                       gable_m=mat("#8c7454", tex="wood"), fascia="#8c7454", ridge=False)
            return
        blue, white = mat("#4c6c9c", tex="flat"), mat("#e8e4d8", tex="flat")
        for face, cs in (("x", (6.0, 10.0)), ("y", (6.5, 9.5))):
            for c in cs:
                put(face, x0, y0, x1, y1, c - 0.5, c + 0.5, z0 + 0.9, z0 + 2.2, 0.17, 0.27, glz(GLASS))
                put(face, x0, y0, x1, y1, c - 0.75, c + 0.75, z0 + 0.75, z0 + 2.5, 0.15, 0.22, white)
                put(face, x0, y0, x1, y1, c - 0.4, c + 0.4, z0 + 2.4, z0 + 2.8, 0.15, 0.24, white)
                for s in (-1, 1):                 # open shutters
                    put(face, x0, y0, x1, y1, c + s * 0.8 - 0.25, c + s * 0.8 + 0.25, z0 + 0.85, z0 + 2.3,
                        0.2, 0.26, blue)
        r = roofs.roof(x0, y0, x1, y1, top, 2.6, cover="slate", old=True, along="y", over=0.5, seed=10,
                       gable_m=mat("#6c5844", tex="wood"), barge="#e8e4d8", carved=True, fascia="#e8e4d8")
        roofs.stack(8.0, 6.0, r.z_at(8.0, 6.0), h=1.1, w=0.6, color="#a8a8a0", plaster="#c8c4b8", cap="pipe", seed=4)
        antenna(9.0, 9.5, r.z_at(9.0, 9.5), 2.4)
        return
    x0, y0, x1, y1, z0, h = 3.5, 3.0, 12.0, 13.0, 0.6, FH_VILLAGE
    wall = "#c0b49c"
    if stage == 1:
        site.house(x0, y0, x1, y1, z0, 1, FH_VILLAGE, wall, tex="wood")
        return
    top = block(x0, y0, x1, y1, 1, h, "#a08c6c" if stage == 2 else wall, 3, tex="wood" if stage == 2 else "plaster",
                plinth="#5c5c58", plinth_h=z0, win_w=1.1, win_h=1.4,
                pitch=2.4, frame="#7c5c44")
    if stage == 2:
        roofs.roof(x0, y0, x1, y1, top, 2.2, cover="boards", fresh=True, along="y", over=0.3, seed=11,
                   gable_m=mat("#8c7454", tex="wood"), fascia="#8c7454", ridge=False)
        return
    box(x1, y0 + 1.0, 0, x1 + 1.8, y1 - 1.0, z0, mat("#6c5844", tex="wood"))
    for c in (y0 + 1.2, (y0 + y1) / 2, y1 - 1.2):
        box(x1 + 1.6, c - 0.1, z0, x1 + 1.8, c + 0.1, z0 + 2.4, mat("#6c5844", tex="wood"))
    roofs.roof(x1, y0 + 1.0, x1 + 1.8, y1 - 1.0, z0 + 2.4, 0.4, cover="felt", shape="shed", along="y", over=0.1,
               seed=12, fascia="#6c5844")
    door("x", x0, y0, x1, y1, 6.0, z0, w=1.0, h=2.0, canopy=False)
    door("x", x0, y0, x1, y1, 10.0, z0, w=1.0, h=2.0, canopy=False)
    r = roofs.roof(x0, y0, x1, y1, top, 2.2, cover="felt", along="y", over=0.45, seed=13,
                   gable_m=mat(wall, tex="plaster"), fascia="#7c5c44")
    for k, c in enumerate((5.0, 8.0, 11.0)):
        roofs.stack(7.75, c, r.z_at(7.75, c), h=1.0, w=0.55, color="#a8a8a0", plaster="#c0b49c",
                    cap=("pipe", "hood", "none")[k], seed=k)


@kind
def shlak_house(stage=3):
    """1950s two-storey house of plastered slag blocks, pale green with white trim, hipped roof, two entrances."""
    x0, y0, x1, y1, fh, z0 = 3.0, 2.0, 12.5, 14.0, FH_PUBLIC, 0.8
    wall = "#a4c49c"
    top = block(x0, y0, x1, y1, 2, fh, wall, stage, plinth="#7c7468", plinth_h=z0, win_w=1.2, win_h=1.6,
                pitch=2.4, frame=TRIM)
    if stage == 1:
        raw_top(x0, y0, x1, y1, top)
        return
    if stage == 2:
        scaffold(x0, y0, x1, y1, 0, top)
        raw_top(x0, y0, x1, y1, top)
        return
    trim = mat(TRIM)
    faces_box(x0, y0, x1, y1, z0 + fh - 0.05, z0 + fh + 0.15, trim, out=0.1)
    box(x1 - 0.3, y1 - 0.3, z0, x1 + 0.1, y1 + 0.1, top, trim)
    cornice(x0, y0, x1, y1, top, trim, out=0.35, h=0.4)
    door("x", x0, y0, x1, y1, 5.5, z0 - 0.3)
    door("x", x0, y0, x1, y1, 10.5, z0 - 0.3)
    r = roofs.roof(x0, y0, x1, y1, top + 0.4, 2.8, cover="slate", shape="hip", over=0.4, seed=14, fascia=TRIM,
                   gutter=True)
    for k, c in enumerate((5.0, 11.0)):
        roofs.stack(7.75, c, r.z_at(7.75, c), h=1.2, w=0.65, color="#a4c49c", plaster="#a4c49c",
                    cap=("slab", "hood")[k], seed=k)
    antenna(7.75, 8.0, r.z_at(7.75, 8.0), 2.2)


@kind
def stalin_north(stage=3, v="yellow"):
    """Norilsk's Leningrad-style Stalinist block (1950s): five storeys, pastel plaster, rusticated ground
    floor with shops, white pilasters, a heavy cornice and a corner bay."""
    x0, y0, x1, y1, fh, z0 = 1.5, 1.5, 14.0, 14.5, FH_PUBLIC, 0.9
    wall = {"yellow": "#dcc07c", "pink": "#d49c88"}[v]
    trim = mat(TRIM)
    box(x0, y0, 0, x1, y1, z0, mat("#7c7468", tex="panel"))
    top = z0 + 5 * fh
    box(x0, y0, z0, x1, y1, z0 + fh, mat("#b8a890", tex="plaster"))
    box(x0, y0, z0 + fh, x1, y1, top, mat(wall, tex="plaster"))
    for k in range(4):
        faces_box(x0, y0, x1, y1, z0 + 0.7 + k * 0.75, z0 + 0.78 + k * 0.75, mat("#8c8070", tex="flat"), out=0.04)
    shopfront("y", x0, y0, x1, y1, x0 + 0.8, x1 - 0.8, z0 - 0.5, fh, "#2c58a0", label="ГАСТРОНОМ")
    shopfront("x", x0, y0, x1, y1, y0 + 0.8, 8.0, z0 - 0.5, fh, "#a83c30", label="КНИГИ")
    door("x", x0, y0, x1, y1, 11.5, z0 - 0.3)
    g = glz(GLASS)
    for face in ("x", "y"):
        wins(face, x0, y0, x1, y1, z0 + fh, 4, fh, g, w=1.2, h=1.8, sill=0.7, pitch=2.3, frame=trim)
    pilasters(x0, y0, x1, y1, z0 + fh, top - fh, trim, pitch=3.1, w=0.4, out=0.14)
    faces_box(x0, y0, x1, y1, z0 + fh - 0.1, z0 + fh + 0.25, trim, out=0.2)
    faces_box(x0, y0, x1, y1, top - fh - 0.1, top - fh + 0.15, trim, out=0.15)
    for fl in (2, 3):
        loggia("y", x0, y0, x1, y1, (x0 + x1) / 2, z0 + fl * fh, w=3.0, depth=0.8, rail=TRIM, slab=TRIM)
    cornice(x0, y0, x1, y1, top, trim, out=0.6, h=0.7)
    box(x0 + 0.4, y0 + 0.4, top + 0.7, x1 - 0.4, y1 - 0.4, top + 1.3, mat(wall, tex="plaster"))
    roofs.roof(x0 + 0.6, y0 + 0.6, x1 - 0.6, y1 - 0.6, top + 1.3, 2.0, cover="tin", paint="green", shape="hip",
               over=0.2, seed=15)
    # corner tower with a little dome-like roof over the +X/+Y corner
    box(x1 - 3.0, y1 - 3.0, top + 0.7, x1, y1, top + 3.6, mat(wall, tex="plaster"))
    wins("x", x1 - 3.0, y1 - 3.0, x1, y1, top + 0.7, 1, 2.9, g, w=0.9, h=1.6, sill=0.6, pitch=1.5, frame=trim)
    wins("y", x1 - 3.0, y1 - 3.0, x1, y1, top + 0.7, 1, 2.9, g, w=0.9, h=1.6, sill=0.6, pitch=1.5, frame=trim)
    cornice(x1 - 3.0, y1 - 3.0, x1, y1, top + 3.6, trim, out=0.2, h=0.3)
    roofs.roof(x1 - 3.0, y1 - 3.0, x1, y1, top + 3.9, 1.8, cover="tin", paint="green", shape="hip", over=0.1,
               seed=16)
    for (cx, cy) in ((4.0, 4.0), (11.0, 4.5)):
        chimney(cx, cy, top + 2.0, h=2.0, color=wall)


@kind
def trading_house(stage=3):
    """A two-storey stone shop (Univermag Polyarny): pink rendered walls, a big shop window, a glazed
    cold porch on the corner, the sign on the roof."""
    x0, y0, x1, y1, fh, z0 = 2.0, 2.0, 13.5, 14.0, FH_PUBLIC, 0.8
    wall = "#d4a48c"
    top = block(x0, y0, x1, y1, 2, fh, wall, stage, tex="panel", plinth="#5c5c58", plinth_h=z0, win_w=1.4,
                win_h=1.8, pitch=2.6, frame="#d8d4c8", skip=(0,))
    if stage < 3:
        scaffold(x0, y0, x1, y1, 0, top)
        raw_top(x0, y0, x1, y1, top)
        return
    shopfront("y", x0, y0, x1, y1, x0 + 0.6, x1 - 0.6, z0 - 0.4, fh, "#a83c30", panes=4, label="ОДЕЖДА  ОБУВЬ")
    shopfront("x", x0, y0, x1, y1, y0 + 0.6, y1 - 3.6, z0 - 0.4, fh, "#a83c30", panes=3, label="ТКАНИ")
    # cold porch (tambour) at the corner
    box(x1, y1 - 3.4, 0, x1 + 2.0, y1, 3.2, mat("#585c60", tex="metal"))
    put("x", x0, y0, x1, y1, y1 - 3.2, y1 - 0.2, 0.3, 2.8, 2.0, 2.06, glz(GLASS2))
    dark_canopy(x1 - 0.1, y1 - 3.6, x1 + 2.2, y1 + 0.2, 3.2, 3.45)
    faces_box(x0, y0, x1, y1, z0 + fh - 0.1, z0 + fh + 0.2, mat("#d8d4c8"), out=0.12)
    parapet(x0, y0, x1, y1, top, mat("#d8d4c8"))
    # rooftop letters on a frame
    m = mat("#3c3c3c", tex="flat")
    for c in (4.0, 8.0, 12.0):
        box(x1 - 1.2, c - 0.06, top, x1 - 1.1, c + 0.06, top + 1.0, m)
    text("УНИВЕРМАГ", x1 - 1.1, y0 + 1.0, top + 1.0, 1.5, mat("#d84838", emit=0.5, tex="flat"), face="x", width=11.0)
    roof_bits(x0, y0, x1 - 2, y1, top + 0.4, seed=4, vents=2, ants=1)


@kind
def dk(stage=3):
    """The town's Palace of Culture (the church slot): a portico of six columns with a pediment on a
    broad stair, ochre walls, a relief of the miners, the name in letters."""
    x0, y0, x1, y1, fh, z0 = 2.0, 1.5, 12.0, 14.5, 4.2, 1.2
    wall, trim = "#d8bc84", mat(TRIM)
    if stage == 1:
        site.house(x0, y0, x1, y1, z0, 1, fh, wall, tex="plaster", pitch=2.5, win_h=2.6, crane=(1.0, 1.0, 8, "y", 8))
        return
    if stage == 2:
        site.house(x0, y0, x1, y1, z0, 2, fh, wall, tex="plaster", pitch=2.5, win_h=2.6)
        return
    box(x0, y0, 0, x1, y1, z0, mat("#8c8478" if stage == 3 else RAW, tex="panel"))
    top = z0 + 2 * fh
    box(x0, y0, z0, x1, y1, top, mat(wall, tex="plaster") if stage == 3 else mat(RAW, tex="panel"))
    g = glz(GLASS if stage == 3 else HOLE)
    wins("y", x0, y0, x1, y1, z0, 2, fh, g, w=1.3, h=2.6, sill=0.8, pitch=2.5, frame=trim if stage == 3 else None, arch=True)
    pilasters(x0, y0, x1, y1, z0, top, trim, pitch=2.5, w=0.45, out=0.14)
    # portico on +X
    c, w = 8.0, 9.0
    for k in range(4):
        box(x1, c - w / 2 - 0.6, 0, x1 + 3.6 - k * 0.45, c + w / 2 + 0.6, z0 * (k + 1) / 4, mat("#a8a49c", tex="panel"))
    for k in range(6):
        cyl(x1 + 2.6, c - w / 2 + 0.5 + k * (w - 1.0) / 5, z0, top, 0.36, trim, n=12)
    box(x1, c - w / 2 - 0.3, top, x1 + 3.3, c + w / 2 + 0.3, top + 0.8, trim)
    roofs.roof(x1, c - w / 2 - 0.3, x1 + 3.3, c + w / 2 + 0.3, top + 0.8, 2.0, cover="tin", paint="zinc", along="x",
               over=0.05, og=0.1, seed=17, gable_m=trim, fascia=TRIM)
    put("x", x0, y0, x1, y1, c - 1.0, c + 1.0, top + 1.0, top + 2.3, 3.32, 3.38, mat("#c8a040", tex="flat"))   # emblem
    for k in range(3):
        put("x", x0, y0, x1, y1, c - 3.5 + k * 2.5, c - 2.3 + k * 2.5, z0, z0 + 3.0, 0, 0.1, mat(DOOR, tex="wood"))
    text("ДВОРЕЦ КУЛЬТУРЫ", x1 + 0.02, c - w / 2 + 0.3, top - 1.1, 0.9, mat("#3c3c3c", tex="flat"), face="x", width=w - 0.6)
    cornice(x0, y0, x1, y1, top, trim, out=0.5, h=0.7)
    tar_roof(x0 + 0.4, y0 + 0.4, x1 - 0.4, y1 - 0.4, top + 0.7, seed=37, t=0.2)
    # stage house (fly tower) behind
    box(x0 + 0.5, 4.0, top, x0 + 5.0, 11.0, top + 4.0, mat(wall, tex="plaster"))
    cornice(x0 + 0.5, 4.0, x0 + 5.0, 11.0, top + 4.0, trim, out=0.2, h=0.4)
    tar_roof(x0 + 0.4, 3.9, x0 + 5.1, 11.1, top + 4.4, seed=35, t=0.12)


@kind
def hotel_north(stage=3):
    """1 x 2 tiles: 1972 hotel Sever: six storeys of white panels with ribbon windows, a glass lobby and
    the name on the roof."""
    x0, y0, x1, y1, fh, z0, n = 2.0, 2.0, 13.0, 30.0, FH_PUBLIC, 0.8, 6
    built = n if stage >= 2 else 2
    if stage < 3:
        site.house(x0, y0, x1, y1, z0, built, fh, "#d8d8d0", pitch=2.8, win_w=1.7, win_h=1.4, frame=True,
                   crane=(1.0, 16.0, 6, "y", 9))
        return
    box(x0, y0, 0, x1, y1, z0, mat("#6c6c6c" if stage == 3 else RAW))
    top = z0 + fh + (built - 1) * fh
    box(x0 + 0.6, y0, z0, x1 - 0.6, y1, z0 + fh, mat("#3c3c40", tex="flat"))
    ribbon("x", x0, y0, x1 - 0.6, y1, z0 + 0.2, fh - 0.5, glz(GLASS2), mull_pitch=2.0)
    box(x0, y0, z0 + fh, x1, y1, top, mat("#d8d8d0", tex="panel"))
    for fl in range(1, built):
        z = z0 + fl * fh
        for face in ("x", "y"):
            ribbon(face, x0, y0, x1, y1, z + 0.7, 1.4, glz(GLASS), mull_pitch=1.5)
    for c in range(3):                       # loggia stacks
        u = 6.0 + c * 9.0
        for fl in range(1, built):
            loggia("x", x0, y0, x1, y1, u, z0 + fl * fh, w=3.0, depth=0.9, rail="#4c74a4", slab="#d8d8d0")
    dark_canopy(x1, 12.0, x1 + 2.6, 20.0, z0 + fh - 0.3, z0 + fh)
    for c in (12.4, 19.6):
        box(x1 + 2.3, c - 0.15, 0, x1 + 2.6, c + 0.15, z0 + fh - 0.3, mat("#3c3c3c"))
    parapet(x0, y0, x1, y1, top, mat("#b8b8b0"))
    roofs.machine_room(5.0, 13.0, 10.0, 18.0, top, 2.6, mat("#d0d0c8", tex="panel"), seed=36)
    text("ГОСТИНИЦА «СЕВЕР»", x1 - 0.8, 6.0, top + 0.5, 1.5, mat("#d84838", emit=0.5, tex="flat"), face="x", width=20.0)
    roof_bits(x0, y0, x1, y1, top + 0.5, seed=12, vents=4, ants=2)


@kind
def modern_store(stage=3):
    """1963 shops and offices (also in the south): a three-storey modernist trade house with a glass
    ground floor, ribbon windows, a mosaic panel on the end wall and big letters."""
    x0, y0, x1, y1, fh, z0 = 1.5, 2.0, 13.5, 14.0, FH_PUBLIC, 0.5
    if stage < 3:
        site.house(x0, y0, x1, y1, z0, 1 if stage == 1 else 3, fh, "#c8c8c0", pitch=2.6, win_w=2.0, win_h=1.6, frame=True,
                   crane=(1.0, 1.0, 10 if stage == 1 else 6, "y", 8))
        return
    box(x0, y0, 0, x1, y1, z0, mat("#6c6c6c" if stage == 3 else RAW))
    top = z0 + 3 * fh
    box(x0 + 0.5, y0 + 0.5, z0, x1 - 0.5, y1 - 0.5, z0 + fh, mat("#3c3c40", tex="flat"))
    for face in ("x", "y"):
        ribbon(face, x0, y0, x1 - 0.5, y1 - 0.5, z0 + 0.2, fh - 0.4, glz(GLASS2), mull_pitch=2.0)
    box(x0, y0, z0 + fh, x1, y1, top, mat("#d4d0c4", tex="panel"))
    for fl in (1, 2):
        ribbon("x", x0, y0, x1, y1, z0 + fl * fh + 0.8, 1.8, glz(GLASS), mull_pitch=1.5)
        ribbon("y", x0, y0, x1, y1, z0 + fl * fh + 0.8, 1.8, glz(GLASS), mull_pitch=1.5, u1=7.0)
    # smalt mosaic on the +Y end wall: the worker and the kolkhoz woman under a gear wheel
    town.mosaic("y", x1, y1, 12.9, 7.6, z0 + fh + 0.4, top - 0.5, town.motif_workers, seed=7)
    parapet(x0, y0, x1, y1, top, mat("#e8e4dc"))
    dark_canopy(x1 - 0.5, 4.0, x1 + 0.6, y1 - 0.5, z0 + fh, z0 + fh + 0.3)
    text("ДОМ БЫТА", x1 + 0.3, y0 + 1.5, top + 0.4, 1.8, mat("#d84838", emit=0.5, tex="flat"), face="x", width=9.0)
    for c in (2.5, 13.0):
        box(x1 + 0.2, c - 0.05, top, x1 + 0.3, c + 0.05, top + 0.5, mat(DARK))


@kind
def north_pit(stage=0, seed=0):
    """Stage 0 of the tall northern blocks: a cleared site with a pile driver and a row of piles."""
    m = mat(PILE, tex="panel")
    for i in range(4):
        for j in range(4):
            x, y = 4.0 + i * 2.6, 4.0 + j * 2.6
            box(x - 0.2, y - 0.2, 0, x + 0.2, y + 0.2, 0.8 + ((i + j) % 3) * 0.6, m)
    y = mat("#d8a838")
    box(11.5, 2.0, 0, 14.5, 5.0, 1.2, y)
    box(12.6, 3.0, 1.2, 13.0, 3.4, 11.0, mat("#585858", metal=0.5))
    box(12.4, 2.8, 10.6, 13.2, 3.6, 11.4, y)
    for k in range(3):
        box(1.0, 9.0 + k * 0.5, k * 0.4, 6.0, 9.4 + k * 0.5, k * 0.4 + 0.4, m)
