"""More Soviet town buildings (the rest of the temperate houses). build(kind=..., stage=1|2|3, **options).

Models are built in tile coordinates (metres, (0, 0) = north corner of the house's first tile).
Options every kind understands (handled by build()):
  part=(px, py)  multi-tile houses: keep only tile (px, py) of the model and move it to the origin;
  dx, dy         the house table's sprite offset (town_land.h): the sprite origin sits at (dx, dy).
Ground sprites are kinds too ("ground"): a flat tile with paving and lawns.
"""
import math
import random
import bmesh
import bpy
import kit
from kit import box, cyl, cone, gable, hip, mat, windows, bands
from models import roofs, site
from models.bld import crane, glz, slab_block, HOLE, RAW, GLASS, GLASS2, CONCRETE
from models.bld import (FH, FH_PUBLIC, FH_SHOP, PLINTH, BITUMEN, CAP, PATCH, TIN_GREEN, TIN_RED, TIN_GREY, tar_roof,
                        cap, flat_roof, yard, bush, set_roof)

TILE = kit.TILE
TRIM = "#f0e8d4"          # white plaster trim
DARK = "#3c3c3c"
ROOF = BITUMEN            # flat roofs: bitumen (bld.tar_roof)
DOOR = "#5c3c20"
ASPHALT = "#606060"

KINDS = {}


def kind(f):
    KINDS[f.__name__] = f
    return f


def gkind(f):
    GROUNDS.add(f.__name__)
    return kind(f)


# ---------------------------------------------------------------- clipping to one tile

def _bake(o):
    """Apply the object transform to its mesh (trees, rods and limbs keep their place in matrix_world),
    so that _clip and _shift, which work on vertex coordinates, see where the object really is."""
    from mathutils import Matrix
    if o.type != "MESH" or o.matrix_world == Matrix.Identity(4):
        return
    if o.data.users > 1:
        o.data = o.data.copy()
    o.data.transform(o.matrix_world)
    o.matrix_world = Matrix.Identity(4)


def _clip(objs, x0, y0, x1, y1):
    """Cut every mesh to x0..x1, y0..y1 (closing the cuts); drop what lies outside."""
    eps = 1e-4
    for o in objs:
        _bake(o)
        vs = [v.co for v in o.data.vertices]
        lo_x, hi_x = min(v.x for v in vs), max(v.x for v in vs)
        lo_y, hi_y = min(v.y for v in vs), max(v.y for v in vs)
        if hi_x <= x0 + eps or lo_x >= x1 - eps or hi_y <= y0 + eps or lo_y >= y1 - eps:
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        if lo_x >= x0 - eps and hi_x <= x1 + eps and lo_y >= y0 - eps and hi_y <= y1 + eps:
            continue
        # foliage (terrain_trees leaf cards and cores, also joined into one tree object) is cut but never
        # capped: capping the cut cards and lobe cores made big dark n-gons (black patches in trees)
        open_cut = bool(o.get("open_cut")) or any(m is not None and m.get("open_cut") for m in o.data.materials)
        bm = bmesh.new()
        bm.from_mesh(o.data)
        for co, no, lo, hi in (((x0, 0, 0), (-1, 0, 0), lo_x, x0), ((x1, 0, 0), (1, 0, 0), x1, hi_x),
                               ((0, y0, 0), (0, -1, 0), lo_y, y0), ((0, y1, 0), (0, 1, 0), y1, hi_y)):
            if lo >= hi - eps:
                continue
            geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
            res = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no, clear_outer=True)
            cut = [e for e in res["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
            if cut and not open_cut:                 # foliage (leaf cards): cut, never capped
                bmesh.ops.holes_fill(bm, edges=cut, sides=0)
        bm.to_mesh(o.data)
        bm.free()
        if not o.data.polygons:
            bpy.data.objects.remove(o, do_unlink=True)


def _shift(objs, sx, sy):
    for o in objs:
        _bake(o)
        for v in o.data.vertices:
            v.co.x += sx
            v.co.y += sy
        o.data.update()


# Ground sprites: the slab is a little off the tile so that the 1x sprite (palettized with
# alpha=200) covers exactly OpenGFX's 64 x 31 diamond.
G0, G1 = -0.375, TILE - 0.125
GROUNDS = set()


# Greenery round the finished houses (bld.yard), in tile metres before the dx/dy/part shift:
# shrubs and trees (lawns, paths and the strip round the walls: lots_spec.py).
L, B_, P_ = "lime", "birch", "poplar"
GREEN = {
    ("stalinka", "brick"): dict(trees=((14.6, 7.6, L, 10.0), (1.2, 14.8, P_, 13.0), (14.8, 14.8, B_, 9.0)),
                                bushes=((14.3, 2.0, 0.7), (14.3, 13.4, 0.7), (8.0, 14.5, 0.7), (4.5, 14.5, 0.7))),
    ("stalinka", "shop"): dict(trees=((14.6, 11.8, L, 9.5),), bushes=((14.3, 10.0, 0.7), (14.3, 14.0, 0.6))),
    ("townhouse", None): dict(trees=((1.4, 14.6, B_, 10.0), (14.6, 14.6, L, 8.0), (14.6, 2.0, "oak", 9.0)),
                              bushes=((8.0, 14.3, 0.7), (5.0, 14.3, 0.7), (14.3, 4.6, 0.8), (14.3, 12.6, 0.6))),
    ("smallflats", None): dict(trees=((13.6, 2.6, B_, 10.0), (13.2, 9.8, L, 9.0), (3.6, 13.6, B_, 9.5),
                                      (14.4, 14.4, P_, 12.0)),
                               bushes=((12.6, 4.4, 0.8), (8.5, 12.6, 0.8), (12.2, 12.6, 0.7), (6.0, 12.6, 0.6))),
    ("polyclinic", None): dict(trees=((14.6, 2.2, L, 9.0), (14.6, 13.6, L, 9.0), (1.2, 15.2, B_, 10.0)),
                               bushes=((13.0, 12.6, 0.7), (13.0, 3.4, 0.7), (6.0, 15.2, 0.6), (9.0, 15.2, 0.6))),
    ("ministry", "admin"): dict(trees=((14.6, 13.4, B_, 11.0), (2.0, 14.6, B_, 10.0), (14.6, 1.6, L, 9.0)),
                                bushes=((13.4, 11.4, 0.7), (8.0, 14.0, 0.7), (5.0, 14.0, 0.7), (11.0, 14.0, 0.7))),
    ("ministry", "nii"): dict(trees=((14.6, 13.4, P_, 12.0), (2.0, 14.6, B_, 10.0), (14.6, 1.8, B_, 9.5)),
                              bushes=((13.4, 4.0, 0.8), (13.4, 10.4, 0.8), (7.0, 14.0, 0.7))),
    ("stalin_corner", None): dict(trees=((15.0, 1.6, L, 9.0), (1.6, 15.0, L, 9.0))),
    ("constructivist", "grey"): dict(trees=((14.8, 3.6, L, 9.0), (1.2, 1.4, B_, 10.0)),
                                     bushes=((14.3, 6.0, 0.7), (14.3, 8.6, 0.6), (14.0, 1.6, 0.7))),
    ("constructivist", "pink"): dict(trees=((14.6, 10.6, L, 9.0), (14.6, 2.0, B_, 9.5)),
                                     bushes=((14.6, 4.0, 0.6), (11.0, 15.0, 0.7))),
    ("merchant", None): dict(trees=((2.0, 15.2, L, 9.0),), bushes=((6.5, 15.3, 0.6), (10.5, 15.3, 0.6))),
    ("stalin_arch", None): dict(trees=((1.4, 15.4, L, 9.0),), bushes=((6.0, 15.5, 0.5), (10.0, 15.5, 0.5))),
    ("gastronom_corner", None): dict(trees=((15.0, 1.8, L, 9.0), (1.8, 15.0, L, 9.0))),
    ("hotel", None): dict(trees=((14.6, 3.0, L, 10.0), (14.6, 7.5, L, 10.0), (14.8, 28.5, L, 10.0), (2.0, 31.0, B_, 11.0)),
                          bushes=((14.2, 10.0, 0.7), (14.4, 22.0, 0.6), (8.0, 31.2, 0.7), (11.0, 31.2, 0.7))),
    ("dom_byta", None): dict(trees=((1.2, 15.0, B_, 10.0), (15.0, 1.4, L, 8.5)),
                             bushes=((15.0, 12.0, 0.6), (9.0, 14.8, 0.6), (5.0, 14.8, 0.6))),
    ("admin85", None): dict(trees=((14.8, 1.8, B_, 10.0), (14.8, 13.2, L, 9.0), (2.0, 15.2, B_, 10.0)),
                            bushes=((14.4, 12.0, 0.6), (7.0, 15.0, 0.6), (10.5, 15.0, 0.6))),
    ("cinema", None): dict(trees=((0.9, 15.3, B_, 10.0),),
                           bushes=((3.0, 15.3, 0.5), (15.4, 1.0, 0.6), (15.4, 15.0, 0.6))),
}


@site.apart
def build(kind, part=None, dx=0, dy=0, **kw):
    before = set(bpy.data.objects)
    set_roof(kind, kw.get("v"))
    KINDS[kind](**kw)
    g = GREEN.get((kind, kw.get("v")))
    if g and kw.get("stage", 3) == 3:
        yard(seed=len(kind) + 3, **g)
    objs = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    bpy.context.view_layer.update()                # matrix_world of objects placed via location
    ox = oy = 0.0
    px, py = part if part is not None else (0, 0)
    if part is not None or kind in GROUNDS:
        a, b = (G0, G1) if kind in GROUNDS else (0.0, TILE)
        _clip(objs, px * TILE + a, py * TILE + a, px * TILE + b, py * TILE + b)
        objs = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
        ox, oy = px * TILE, py * TILE
    if ox or oy or dx or dy:
        _shift(objs, -ox - dx, -oy - dy)


# ---------------------------------------------------------------- small parts

def m_wall(color, tex, stage):
    return mat(color, tex=tex) if stage == 3 else mat(RAW, tex="panel")


def faces_box(x0, y0, x1, y1, z0, z1, m, out=0.0):
    """Only a frame/band on the two visible faces (+X and +Y)."""
    box(x1, y0, z0, x1 + out, y1 + out, z1, m)
    box(x0, y1, z0, x1 + out, y1 + out, z1, m)


def cornice(x0, y0, x1, y1, z, m, out=0.35, h=0.45):
    box(x0 - out, y0 - out, z, x1 + out, y1 + out, z + h, m)


def parapet_roof(x0, y0, x1, y1, z, m_par, roof=ROOF, h=0.6, t=0.3, seed=0, gravel=False):
    """Parapet (facade material m_par, dark metal cap) round a bitumen roof (bld.flat_roof)."""
    cap(x0, y0, x1, y1, z, h=h, m_wall=m_par, t=t)
    tar_roof(x0 + t, y0 + t, x1 - t, y1 - t, z, seed=seed or int(x1 * 7 + y1 * 3), gravel=gravel)


def antenna(x, y, z, h=2.6):
    """A TV aerial: a wave-channel (Yagi) boom on a pole (models/roofs.tv_mast)."""
    roofs.tv_mast(x, y, z, h=h, along="x" if int(x * 3 + y) % 2 else "y", seed=int(x * 7 + y * 3))


def chimney(x, y, z, h=1.6, w=0.6, color="#8c4c40"):
    """A brick chimney from z up h: corbelled head, soot and a sheet-metal hood (or a slab) on top."""
    # the shaft below roofs.stack's own (which starts 0.8 m under its base): a hair narrower, so no face of
    # the two boxes is coplanar (Cycles shades coplanar overlapping faces black: a black square on the chimney)
    box(x - w / 2 + 0.01, y - w / 2 + 0.01, z, x + w / 2 - 0.01, y + w / 2 - 0.01, z + h - 0.5, mat(color, tex="brick"))
    roofs.stack(x, y, z + h - 0.5, h=0.5, w=w, color=color, cap="hood" if int(x + y) % 3 else "slab",
                seed=int(x * 5 + y))


def put(face, x0, y0, x1, y1, u0, u1, z0, z1, d0, d1, m):
    """A box on a visible face: face "x" (x = x1, u along y) or "y" (y = y1, u along x)."""
    if face == "x":
        return box(x1 + d0, u0, z0, x1 + d1, u1, z1, m)
    return box(u0, y1 + d0, z0, u1, y1 + d1, z1, m)


def door(face, x0, y0, x1, y1, c, z0, w=1.4, h=2.3, canopy=True, cm=None, stage=3):
    if stage < 3:
        put(face, x0, y0, x1, y1, c - w / 2, c + w / 2, z0, z0 + h, 0, 0.04, mat(HOLE, tex="flat"))
        return
    put(face, x0, y0, x1, y1, c - w / 2 - 0.2, c + w / 2 + 0.2, z0, z0 + h + 0.2, 0, 0.04, mat(TRIM))
    put(face, x0, y0, x1, y1, c - w / 2, c + w / 2, z0, z0 + h, 0, 0.08, mat(DOOR, tex="wood"))
    put(face, x0, y0, x1, y1, c - 0.04, c + 0.04, z0, z0 + h, 0, 0.1, mat("#3c2410", tex="flat"))
    if canopy:
        put(face, x0, y0, x1, y1, c - w / 2 - 0.5, c + w / 2 + 0.5, z0 + h + 0.3, z0 + h + 0.5, 0, 1.3,
            cm or mat(CONCRETE))
        put(face, x0, y0, x1, y1, c - w / 2 - 0.3, c + w / 2 + 0.3, z0 - 0.3, z0, 0, 1.2, mat("#8c8c8c"))


def shopfront(face, x0, y0, x1, y1, u0, u1, z0, h, sign, stage=3, panes=None, sign_h=0.7, frame="#3c3c3c",
              label=None, ink="#f4f0e0"):
    """Ground-floor shop: big glass panes with a coloured sign band above, lettered with label
    (ГАСТРОНОМ, ПРОДУКТЫ, ...; None: light blocks that read as lettering)."""
    if stage < 3:
        put(face, x0, y0, x1, y1, u0, u1, z0 + 0.4, z0 + h - 0.6, 0, 0.04, mat(HOLE, tex="flat"))
        return
    n = panes or max(1, int((u1 - u0) / 2.0))
    step = (u1 - u0) / n
    put(face, x0, y0, x1, y1, u0, u1, z0, z0 + h, 0, 0.05, mat(frame))
    for i in range(n):
        a = u0 + i * step + 0.12
        put(face, x0, y0, x1, y1, a, a + step - 0.24, z0 + 0.45, z0 + h - sign_h - 0.15, 0, 0.1,
            glz("#506488"))
    put(face, x0, y0, x1, y1, u0, u1, z0 + h - sign_h, z0 + h, 0, 0.14, mat(sign, tex="flat"))
    if label:
        sign_text(face, x0, y0, x1, y1, u0, u1, z0 + h - sign_h, sign_h, label, ink=ink, d=0.14)
        return
    # light letter blocks on the sign: reads as lettering at 4x
    rnd = random.Random(int(u0 * 100 + z0 * 10))
    u = u0 + 0.5
    while u < u1 - 0.8:
        wl = 0.25 + rnd.random() * 0.2
        put(face, x0, y0, x1, y1, u, u + wl, z0 + h - sign_h + 0.18, z0 + h - 0.18, 0.14, 0.17,
            mat("#f4f0e0", emit=0.0, tex="flat"))
        u += wl + 0.18 + (0.5 if rnd.random() < 0.15 else 0)


def sign_text(face, x0, y0, x1, y1, u0, u1, z, h, label, ink="#f4f0e0", d=0.14, fill=0.8, emit=0.0):
    """Cyrillic letters centred on a sign band from u0 to u1 along a visible face (z = band bottom, h = band
    height, d = the band's front). Letters are 70 % of the band high and squeezed to fit."""
    size = h * 0.72
    n = len(label)
    width = min((u1 - u0) * fill, n * size * 0.62)
    mid = (u0 + u1) / 2
    m = mat(ink, emit=emit, tex="flat")
    if face == "x":
        kit.text(label, x1 + d, mid - width / 2, z + h * 0.16, size, m, face="x", width=width, depth=0.04)
    else:
        kit.text(label, mid + width / 2, y1 + d, z + h * 0.16, size, m, face="y", width=width, depth=0.04)


def mosaic(face, x1, y1, u0, u1, z0, z1, motif, cell=0.22, d=0.05, seed=1):
    """A smalt mosaic panel on a visible wall from u0 (screen left) to u1 (screen right), z0..z1. face "x": the
    wall x = x1, u is y (u0 < u1); face "y": the wall y = y1, u is x (u0 > u1: the +Y face runs along -x on
    screen). motif(s, t) -> colour for s, t in 0..1 (left to right, bottom to top). One mesh per colour."""
    rnd = random.Random(seed)
    nu, nz = max(1, int(abs(u1 - u0) / cell)), max(1, int((z1 - z0) / cell))
    du, dz = (u1 - u0) / nu, (z1 - z0) / nz
    quads = {}
    for i in range(nu):
        for j in range(nz):
            c = motif((i + 0.5) / nu, (j + 0.5) / nz)
            if rnd.random() < 0.2:                             # smalt: every tile a little different
                c = _shade(c, rnd.choice((0.88, 1.1)))
            quads.setdefault(c, []).append((i, j))
    for c, cells in quads.items():
        verts, faces = [], []
        for (i, j) in cells:
            a, b = u0 + i * du, u0 + (i + 1) * du
            za, zb = z0 + j * dz, z0 + (j + 1) * dz
            k = len(verts)
            if face == "x":
                verts += [(x1 + d, a, za), (x1 + d, b, za), (x1 + d, b, zb), (x1 + d, a, zb)]
            else:
                verts += [(a, y1 + d, za), (b, y1 + d, za), (b, y1 + d, zb), (a, y1 + d, zb)]
            faces.append((k, k + 1, k + 2, k + 3))
        kit.mesh(verts, faces, mat(c, rough=0.5, tex="flat"), "mosaic")
    lo, hi = min(u0, u1), max(u0, u1)                          # a plaster frame round the panel
    put(face, x1 - 1, y1 - 1, x1, y1, lo - 0.12, hi + 0.12, z0 - 0.12, z1 + 0.12, 0, d - 0.005,
        mat("#d8d4c8", tex="plaster"))


def _shade(c, k):
    r, g, b = (int(c[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(v * k))) for v in (r, g, b))


# Mosaic motifs: f(s, t) -> "#rrggbb" for s (left to right) and t (bottom to top) in 0..1.
def _in_ellipse(s, t, cx, cy, rx, ry):
    return ((s - cx) / rx) ** 2 + ((t - cy) / ry) ** 2 <= 1.0


def _star5(s, t, cx, cy, r):
    """Inside a five-pointed star (point up) of outer radius r?"""
    pts = []
    for i in range(10):
        ang = math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.42
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    inside = False
    for i in range(10):
        (xa, ya), (xb, yb) = pts[i], pts[(i + 1) % 10]
        if (ya > t) != (yb > t) and s < xa + (t - ya) * (xb - xa) / (yb - ya):
            inside = not inside
    return inside


def motif_cosmos(s, t):
    """Yuri Gagarin's flight: a rocket climbing out of the Earth's arc towards a red star, deep blue sky."""
    if _in_ellipse(s, t, 0.15, -0.55, 0.95, 0.75):                         # the Earth
        return "#2c6c9c" if (math.sin(s * 19) + math.cos(t * 23)) > 0.4 else "#3c8c5c"
    # the rocket: a slanted body along the line from (0.25, 0.2) to (0.7, 0.8)
    ux, uy = 0.6, 0.8
    px, py = s - 0.28, t - 0.22
    along, across = px * ux + py * uy, -px * uy + py * ux
    if 0.0 < along < 0.62 and abs(across) < 0.055 * (1.0 if along < 0.5 else (0.62 - along) / 0.12):
        return "#c43c30" if along > 0.5 else ("#f0ece0" if abs(across) > 0.018 or along < 0.45 else "#5c7ca8")
    if -0.3 < along <= 0.0 and abs(across) < 0.05 + along * -0.12:         # the flame / trail
        return "#f0b830" if abs(across) < 0.025 else "#e07c28"
    if _star5(s, t, 0.8, 0.82, 0.12):
        return "#d42c24"
    if (int(s * 37) * 7 + int(t * 41) * 13) % 53 == 0:                     # stars
        return "#e8e4d8"
    return "#1c2c5c" if t > 0.55 else "#2c3c6c"


def motif_sun_wheat(s, t):
    """A golden sun over two wheat ears and a red ribbon: the harvest emblem of a Dom Byta / kolkhoz market."""
    if 0.0 <= t < 0.16:
        return "#b02c24" if 0.1 < s < 0.9 else "#d8c8a0"                     # red ribbon
    cx, cy = 0.5, 0.66
    r = math.hypot(s - cx, (t - cy) * 0.9)
    if r < 0.17:
        return "#f0c030"
    a = math.atan2(t - cy, s - cx)
    if r < 0.33 and t > 0.42 and math.cos(a * 12) > 0.55:                    # rays
        return "#e8a028"
    for side in (-1, 1):                                                     # wheat ears: a curved stalk of grains
        x0 = 0.5 + side * 0.36
        k = (t - 0.16) / 0.8
        if 0 <= k <= 1:
            sx = x0 - side * 0.22 * k * k
            if abs(s - sx) < 0.018:
                return "#a8842c"
            if k > 0.35 and abs(s - sx) < 0.07 and (int(k * 22) % 2 == 0):
                return "#d8a838" if abs(s - sx) < 0.045 else "#c08c2c"
    return "#d8c8a0" if r > 0.42 else "#e0d4b0"


def motif_dove(s, t):
    """A white dove of peace with an olive branch over a sky blue field and a red sun."""
    if _in_ellipse(s, t, 0.78, 0.8, 0.12, 0.12):
        return "#c8442c"
    if _in_ellipse(s, t, 0.45, 0.5, 0.22, 0.11):                              # body
        return "#f4f0e8"
    if _in_ellipse(s, t, 0.66, 0.56, 0.07, 0.07):                             # head
        return "#f4f0e8" if not _in_ellipse(s, t, 0.68, 0.58, 0.015, 0.015) else "#2c2c2c"
    if 0.7 < s < 0.79 and abs(t - 0.555) < 0.02:                              # beak
        return "#e0a030"
    if 0.25 < s < 0.6 and 0.55 < t < 0.55 + (s - 0.25) * 1.3 and t < 0.92:    # raised wing
        return "#e8e4dc" if int((s + t) * 30) % 3 else "#c8c8c8"
    if 0.08 < s < 0.28 and abs(t - 0.5) < (0.28 - s) * 0.6:                  # tail
        return "#e8e4dc"
    if 0.74 < s < 0.98 and abs(t - (0.42 - (s - 0.74) * 0.5)) < 0.012:        # branch
        return "#4c6c2c"
    if 0.76 < s < 0.98 and (int(s * 40) % 3 == 0) and abs(t - (0.42 - (s - 0.74) * 0.5)) < 0.045:
        return "#5c8c3c"
    return "#5c8cb8" if t > 0.3 else "#4c7ca8"


def motif_workers(s, t):
    """A worker with a hammer and a kolkhoz woman with a sheaf, against a red field and a gear wheel."""
    gx, gy = 0.5, 0.7
    r = math.hypot(s - gx, t - gy)
    if 0.2 < r < 0.27 or (r < 0.3 and 0.2 < r and math.cos(math.atan2(t - gy, s - gx) * 10) > 0.3):
        return "#8c8c88"
    for (cx, col, cloth) in ((0.33, "#d8a07c", "#3c4c6c"), (0.67, "#d8a07c", "#c8b890")):
        if _in_ellipse(s, t, cx, 0.62, 0.05, 0.06):                          # head
            return col if cx > 0.5 or t < 0.66 else "#3c2c20"
        if abs(s - cx) < 0.1 - (t - 0.1) * 0.06 and 0.08 < t < 0.55:          # body
            return cloth
    if 0.12 < s < 0.26 and 0.5 < t < 0.92 and abs(s - (0.26 - (t - 0.5) * 0.3)) < 0.03:  # raised arm + hammer
        return "#d8a07c" if t < 0.82 else "#5c5c5c"
    if 0.74 < s < 0.86 and 0.45 < t < 0.95 and abs(s - (0.74 + (t - 0.45) * 0.2)) < 0.04:  # sheaf
        return "#e0b030"
    return "#a8302c" if (s + t) % 0.2 > 0.02 else "#982820"


def loggia(face, x0, y0, x1, y1, c, z, w=2.6, depth=1.0, rail="#8c4c40", slab=CONCRETE):
    put(face, x0, y0, x1, y1, c - w / 2, c + w / 2, z - 0.12, z + 0.05, 0, depth + 0.05, mat(slab))
    put(face, x0, y0, x1, y1, c - w / 2, c + w / 2, z, z + 1.0, depth - 0.1, depth + 0.05, mat(rail))


def iron_balcony(face, x0, y0, x1, y1, c, z, w=1.8, depth=0.8):
    put(face, x0, y0, x1, y1, c - w / 2, c + w / 2, z - 0.1, z + 0.05, 0, depth, mat("#a8a8a8"))
    m = mat("#3c3c3c", tex="flat")
    put(face, x0, y0, x1, y1, c - w / 2, c + w / 2, z + 0.9, z + 1.0, depth - 0.06, depth, m)
    for k in range(int(w / 0.25) + 1):
        u = c - w / 2 + k * w / int(w / 0.25)
        put(face, x0, y0, x1, y1, u - 0.025, u + 0.025, z, z + 0.9, depth - 0.05, depth - 0.01, m)


def pilasters(x0, y0, x1, y1, z0, z1, m, pitch=2.5, w=0.45, out=0.18, skip_ends=False):
    for face in ("x", "y"):
        a, b = (y0, y1) if face == "x" else (x0, x1)
        n = max(1, int(round((b - a) / pitch)))
        for i in range(0 if not skip_ends else 1, n + 1 if not skip_ends else n):
            c = a + (b - a) * i / n
            c = min(max(c, a + w / 2), b - w / 2)
            put(face, x0, y0, x1, y1, c - w / 2, c + w / 2, z0, z1, 0, out, m)


def scaffold(x0, y0, x1, y1, z0, z1):
    """Construction scaffolding on the +Y side, up to the storey that is still open."""
    site.scaffold("y", x0, y0, x1, y1, z0, z1 - SITE["fh"], fh=SITE["fh"], seed=SITE["seed"])


def block(x0, y0, x1, y1, floors, fh, wall, stage, tex="plaster", z0=0.0, plinth="#7c7468", plinth_h=0.8,
          win=GLASS, win_w=1.3, win_h=1.6, pitch=2.6, frame=None, skip=(), grow=True, sill=0.8, mull=None):
    """A rectangular body with windows; returns the top height. Stage 1 = a storey of walls,
    stage 2 = the raw shell, stage 3 = finished."""
    built = floors if (stage >= 2 or not grow) else 1
    if stage < 3:                                                      # the building site (models/site.py)
        box(x0, y0, z0, x1, y1, z0 + plinth_h, mat(RAW, tex="panel"))
        built = built if stage >= 2 or floors <= 2 else 2
        SITE.update(tex=tex, fh=fh, seed=int(x1 * 3 + y1 + floors))
        return site.shell(x0, y0, x1, y1, z0 + plinth_h, built, fh, wall=wall, tex=tex, pitch=pitch, win_w=win_w,
                          win_h=win_h, sill=sill, seed=SITE["seed"], frame=tex == "panel" and fh > 3.0)
    box(x0, y0, z0, x1, y1, z0 + plinth_h, mat(plinth if stage == 3 else RAW))
    top = z0 + plinth_h + built * fh
    box(x0, y0, z0 + plinth_h, x1, y1, top, m_wall(wall, tex, stage))
    windows(x0, y0, x1, y1, z0 + plinth_h, built, fh, glz(win if stage == 3 else HOLE), w=win_w, h=win_h,
            sill=sill, pitch=pitch, frame=mat(frame) if (frame and stage == 3) else None, skip=skip, mull=mull)
    return top


SITE = dict(tex="panel", fh=2.8, seed=1)        # what block() built last, for scaffold() and raw_top()


def raw_top(x0, y0, x1, y1, z, area=None):
    """The building site round an unfinished house: fence, gate, stacked panels or bricks (models/site.py)."""
    site.yard(x0, y0, x1, y1, tex=SITE["tex"], seed=SITE["seed"], area=area)


def prism(pts, z0, z1, m):
    """A vertical prism over a convex polygon (counter-clockwise, seen from above)."""
    n = len(pts)
    v = [(x, y, z0) for x, y in pts] + [(x, y, z1) for x, y in pts]
    f = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    f += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return kit.mesh(v, f, m, "prism")


def wins(face, x0, y0, x1, y1, z0, floors, fh, m, w=1.3, h=1.6, sill=0.8, pitch=2.6, u0=None, u1=None,
         frame=None, mull=None, skip=(), arch=False):
    """Windows on one visible face, optionally only between u0 and u1 along it."""
    a = (y0 if face == "x" else x0) if u0 is None else u0
    b = (y1 if face == "x" else x1) if u1 is None else u1
    if mull is None:
        mull = kit._tex_of.get(m.name) == "glass"
    bar = mat(kit.MULLION, tex="flat") if mull is True else (mull or None)
    n = max(1, int((b - a) / pitch))
    step = (b - a) / n
    t = 0.07
    for fl in range(floors):
        if fl in skip:
            continue
        z = z0 + fl * fh + sill
        for i in range(n):
            c = a + step * (i + 0.5)
            if frame:
                put(face, x0, y0, x1, y1, c - w / 2 - 0.15, c + w / 2 + 0.15, z - 0.15, z + h + 0.15, 0, 0.08, frame)
                if arch:
                    put(face, x0, y0, x1, y1, c - 0.25, c + 0.25, z + h + 0.15, z + h + 0.5, 0, 0.12, frame)
            put(face, x0, y0, x1, y1, c - w / 2, c + w / 2, z, z + h, 0, 0.16, m)
            if bar:
                put(face, x0, y0, x1, y1, c - t / 2, c + t / 2, z, z + h, 0.16, 0.19, bar)
                put(face, x0, y0, x1, y1, c - w / 2, c + w / 2, z + h * 0.68 - t / 2, z + h * 0.68 + t / 2, 0.16, 0.19, bar)
                for uu in (c - w / 2, c + w / 2 - t):
                    put(face, x0, y0, x1, y1, uu, uu + t, z, z + h, 0.16, 0.19, bar)
                for zz in (z, z + h - t):
                    put(face, x0, y0, x1, y1, c - w / 2, c + w / 2, zz, zz + t, 0.16, 0.19, bar)


def ribbon(face, x0, y0, x1, y1, z, h, m, u0=None, u1=None, mull_pitch=1.5, mull="#d8d4c8"):
    """A continuous window band (modernist / constructivist)."""
    a = (y0 if face == "x" else x0) if u0 is None else u0
    b = (y1 if face == "x" else x1) if u1 is None else u1
    n = max(1, int((b - a) / mull_pitch))
    step = (b - a) / n
    for i in range(n):
        put(face, x0, y0, x1, y1, a + i * step + 0.05, a + (i + 1) * step - 0.05, z, z + h, 0, 0.12, m)
    mm = mat(mull, tex="flat")
    for i in range(n + 1):
        u = a + i * step
        put(face, x0, y0, x1, y1, max(a, u - 0.05), min(b, u + 0.05), z, z + h, 0, 0.15, mm)
    put(face, x0, y0, x1, y1, a, b, z - 0.06, z, 0, 0.18, mm)


def roof_bits(x0, y0, x1, y1, z, seed=0, vents=3, ants=2):
    """Things on a flat bitumen roof: brick vent stacks with caps, a roof exit hatch, drains, TV aerials."""
    rnd = random.Random(seed)
    for i in range(vents):
        x = x0 + 1 + rnd.random() * (x1 - x0 - 2)
        y = y0 + 1 + rnd.random() * (y1 - y0 - 2)
        roofs.vent_stack(x, y, z, h=0.7 + rnd.random() * 0.4, brick=rnd.random() < 0.6)
    if vents and (x1 - x0) > 4 and (y1 - y0) > 4:
        roofs.roof_hatch(x0 + 1.4 + rnd.random() * (x1 - x0 - 2.8), y0 + 1.3 + rnd.random() * (y1 - y0 - 2.6), z)
        roofs.drain(x0 + (x1 - x0) * 0.7, y0 + (y1 - y0) * 0.3, z)
    for i in range(ants):
        x = x0 + 1 + rnd.random() * (x1 - x0 - 2)
        y = y0 + 1 + rnd.random() * (y1 - y0 - 2)
        antenna(x, y, z, 2.2 + rnd.random())


def stage_crane(stage, x, y, top, jib=8):
    if stage < 3:
        crane(x, y, top + 5, jib=jib)


# ---------------------------------------------------------------- grounds

GRASS, GRASS2, PAVE, DIRT = "#4c7034", "#5c7c3c", "#8c8c84", "#6c5434"


# ---------------------------------------------------------------- residential

@kind
def stalinka(stage=3, v="brick"):
    """1935 flats: v=brick: four storeys of red brick with white trim, iron balconies and a green
    hipped roof; v=shop: salmon plaster, Gastronom on the ground floor, flat roof with an attic."""
    x0, y0, x1, y1 = 2.0, 2.0, 13.2, 13.2
    fh, floors = FH_PUBLIC, 4
    trim = mat(TRIM)
    if v == "brick":
        wall, tex, roofc = "#a85c4c", "brick", TIN_GREEN
    else:
        wall, tex, roofc = "#dc9c80", "plaster", TIN_RED
    z0 = 1.0
    if stage == 1:
        top = block(x0, y0, x1, y1, floors, fh, wall, 1, tex=tex, plinth_h=z0)
        raw_top(x0, y0, x1, y1, top)
        crane(1.7, 14.5, top + 9, jib_dir="x", jib=7, back=1.9)
        return
    if stage == 2:
        top = block(x0, y0, x1, y1, floors, fh, wall, 2, tex=tex, plinth_h=z0, pitch=2.2, win_w=1.2, win_h=1.8, sill=0.7)
        scaffold(x0, y0, x1, y1, 0, top)
        raw_top(x0, y0, x1, y1, top)
        crane(1.7, 14.5, top + 6, jib_dir="x", jib=7, back=1.9)
        return
    shop = v == "shop"
    built = floors
    box(x0, y0, 0, x1, y1, z0, mat("#8c7c6c" if stage == 3 else RAW, tex="panel"))
    top = z0 + floors * fh
    box(x0, y0, z0, x1, y1, top, m_wall(wall, tex, stage))
    g = glz(GLASS if stage == 3 else HOLE)
    fr = trim if stage == 3 else None
    for face in ("x", "y"):
        wins(face, x0, y0, x1, y1, z0, floors, fh, g, w=1.2, h=1.8, sill=0.7, pitch=2.2, frame=fr,
             skip=(0,) if shop else (), arch=(v == "brick"))
    if shop:
        shopfront("y", x0, y0, x1, y1, x0 + 0.6, x1 - 0.6, z0 - 0.6, fh + 0.4, "#2c58a0", stage=stage,
                  label="ГАСТРОНОМ")
        shopfront("x", x0, y0, x1, y1, y0 + 0.6, 7.0, z0 - 0.6, fh + 0.4, "#2c58a0", stage=stage,
                  label="ВИНО")
        wins("x", x0, y0, x1, y1, z0, 1, fh, g, w=1.2, h=1.6, sill=0.9, pitch=2.2, u0=9.6, u1=y1, frame=fr)
    # finished: rustication, string course, corners, cornice
    if v == "brick":
        for k in range(3):
            faces_box(x0, y0, x1, y1, z0 + 0.6 + k * 0.85, z0 + 0.72 + k * 0.85, mat("#8c4c40"), out=0.05)
        faces_box(x0, y0, x1, y1, z0 + fh - 0.1, z0 + fh + 0.15, trim, out=0.12)
        for c in (x1 - 0.35,):
            box(c, y1 - 0.35, z0, x1 + 0.12, y1 + 0.12, top, trim)
        box(x1 - 0.35, y0, z0, x1 + 0.12, y0 + 0.4, top, trim)
        box(x0, y1 - 0.35, z0, x0 + 0.4, y1 + 0.12, top, trim)
        for fl in (1, 2, 3):
            z = z0 + fl * fh
            iron_balcony("y", x0, y0, x1, y1, (x0 + x1) / 2, z, w=2.4)
            iron_balcony("x", x0, y0, x1, y1, (y0 + y1) / 2, z, w=2.4)
        door("x", x0, y0, x1, y1, 4.2, z0 - 0.3, stage=stage)
        door("x", x0, y0, x1, y1, 11.0, z0 - 0.3, stage=stage)
        cornice(x0, y0, x1, y1, top, trim, out=0.4, h=0.5)
        # green roof iron with standing seams, gutters, an eaves railing, dormers (docs/design/ROOF_RESEARCH.md)
        r = roofs.roof(x0, y0, x1, y1, top + 0.5, 3.2, cover="tin", paint="green", shape="hip", over=0.45, seed=81,
                       fascia=TRIM, gutter=True)
        roofs.railing(r)
        for (cx, cy) in ((5.0, 5.0), (10.5, 5.5), (5.5, 10.5)):
            roofs.stack(cx, cy, r.z_at(cx, cy), h=1.3, w=0.7, color="#8c4c40", cap="hood", seed=int(cx))
        roofs.dormer(r, "x", 7.6, cover="tin", paint="green", frame="#e8e0cc", seed=82)
        roofs.dormer(r, "y", 9.6, cover="tin", paint="green", frame="#e8e0cc", seed=83)
        antenna(7.0, 8.0, r.z_at(7.0, 8.0), 2.4)
    else:
        for c in (y1 - 0.25,):
            pass
        pilasters(x0, y0, x1, y1, z0 + fh, top, mat("#e8c0a8"), pitch=4.0, w=0.6, out=0.15)
        faces_box(x0, y0, x1, y1, z0 + fh - 0.05, z0 + fh + 0.3, trim, out=0.18)
        for fl in (1, 2, 3):
            loggia("y", x0, y0, x1, y1, 4.6, z0 + fl * fh, w=2.2, depth=0.9, rail="#e8e0cc")
            loggia("y", x0, y0, x1, y1, 10.6, z0 + fl * fh, w=2.2, depth=0.9, rail="#e8e0cc")
        door("x", x0, y0, x1, y1, 8.3, z0 - 0.3, stage=stage)
        cornice(x0, y0, x1, y1, top, trim, out=0.45, h=0.55)
        box(x0, y0, top + 0.55, x1, y1, top + 1.4, m_wall(wall, tex, stage))         # attic storey
        box(x0 - 0.1, y0 - 0.1, top + 1.4, x1 + 0.1, y1 + 0.1, top + 1.6, mat(CAP, tex="metal"))
        tar_roof(x0 + 0.3, y0 + 0.3, x1 - 0.3, y1 - 0.3, top + 1.5, seed=27)
        roofs.roof(x0 + 1.0, y0 + 1.0, x1 - 1.0, y1 - 1.0, top + 1.5, 1.6, cover="tin", paint="red", shape="hip",
                   over=0.2, seed=84)
        chimney(5.0, 5.5, top + 1.6, h=2.0)
        roof_bits(x0 + 1, y0 + 1, x1 - 1, y1 - 1, top + 2.4, seed=3, vents=0, ants=2)


@kind
def townhouse(stage=3):
    """Town houses: a two-storey wooden house for four families (1930s-50s), plank cladding painted a faded
    ochre over a brick ground course, carved white window frames, a tin gable roof, a lean-to porch with a
    bench, a woodshed at the back."""
    x0, y0, x1, y1 = 3.0, 2.5, 12.8, 13.0
    fh, z0 = FH, 0.6
    wall, trim, roofc = "#a08454", "#e8e0cc", TIN_GREY
    if stage == 1:
        top = block(x0, y0, x1, y1, 1, fh, wall, 1, tex="wood", plinth_h=z0)
        raw_top(x0, y0, x1, y1, top)
        return
    box(x0, y0, 0, x1, y1, z0, mat("#7c5c48", tex="brick") if stage == 3 else mat(RAW))
    top = z0 + 2 * fh
    box(x0, y0, z0, x1, y1, top, mat(wall, tex="wood") if stage == 3 else mat("#b8a078", tex="wood"))
    g = glz(GLASS if stage == 3 else HOLE)
    fr = mat(trim) if stage == 3 else None
    for face in ("x", "y"):
        wins(face, x0, y0, x1, y1, z0, 2, fh, g, w=1.0, h=1.35, sill=0.8, pitch=2.3, frame=fr, arch=stage == 3)
    if stage == 2:
        for i in range(6):
            c = y0 + (y1 - y0) * i / 5
            gable(x0, c - 0.1, x1, c + 0.1, top, 2.6, mat("#b8a078"), along="y", over=0.3)
        return
    for k in range(9):                                      # plank courses
        faces_box(x0, y0, x1, y1, z0 + 0.6 * k + 0.3, z0 + 0.6 * k + 0.33, mat("#7c6440", tex="flat"), out=0.02)
    faces_box(x0, y0, x1, y1, z0 + fh - 0.1, z0 + fh + 0.1, mat("#6c5434", tex="wood"), out=0.1)
    for (cx, cy) in ((x1, y1), (x1, y0 + 0.15), (x0 + 0.15, y1)):                    # corner boards
        box(cx - 0.15, cy - 0.15, z0, cx + 0.08, cy + 0.08, top, mat(trim))
    box(x0 - 0.15, y0 - 0.15, top, x1 + 0.15, y1 + 0.15, top + 0.2, mat("#6c5434", tex="wood"))
    # 1950s wooden двухэтажка: grey asbestos slate, aged, plain bargeboards (docs/design/ROOF_RESEARCH.md)
    r = roofs.roof(x0, y0, x1, y1, top + 0.2, 2.8, cover="slate", old=True, along="y", over=0.45, seed=91,
                   gable_m=mat(wall, tex="wood"), barge=trim, fascia="#6c5434")
    for k, c in enumerate((5.0, 10.5)):
        roofs.stack(7.9, c, r.z_at(7.9, c), h=1.2, w=0.6, color="#8c4c40", cap=("hood", "pipe")[k], seed=k)
    antenna(9.4, 8.0, r.z_at(9.4, 8.0), 2.4)
    # porch on the +X side: steps, posts, a lean-to roof, a bench
    door("x", x0, y0, x1, y1, 7.75, z0 - 0.2, w=1.2, canopy=False, stage=stage)
    box(x1, 6.3, 0, x1 + 1.6, 9.2, 0.5, mat("#6c5a44", tex="wood"))
    for c in (6.4, 9.1):
        box(x1 + 1.4, c - 0.08, 0.5, x1 + 1.56, c + 0.08, 2.9, mat("#6c5434", tex="wood"))
    roofs.roof(x1, 6.1, x1 + 1.8, 9.4, 2.9, 0.5, cover="slate", along="x", over=0.1, seed=92,
               gable_m=mat("#6c5434", tex="wood"), fascia="#6c5434")
    box(x1 + 0.2, 9.6, 0.45, x1 + 0.6, 11.4, 0.55, mat("#7c4c2c", tex="wood"))      # bench
    # woodshed and a woodpile behind, a washing line in the yard
    box(0.6, 0.6, 0, 2.6, 4.0, 2.2, mat("#6c5a44", tex="wood"))
    roofs.roof(0.6, 0.6, 2.6, 4.0, 2.2, 0.5, cover="felt", along="y", over=0.1, seed=93,
               gable_m=mat("#6c5a44", tex="wood"), fascia="#5c4c3c")              # woodshed: roofing felt
    for k in range(4):
        box(0.8 + k * 0.5, 4.3, 0, 1.2 + k * 0.5, 6.0, 0.9, mat("#8c6c44", tex="wood"))


@kind
def smallflats(stage=3):
    """1968 small block: three storeys of yellow brick, white loggias, flat roof (12 x 12 box)."""
    x0, y0, x1, y1 = 1.2, 1.0, 10.6, 11.0
    fh, z0 = 2.8, 0.7
    wall = "#c8a46c"
    top = block(x0, y0, x1, y1, 3, fh, wall, stage, tex="brick", plinth="#6c6c6c", plinth_h=z0, win_w=1.3,
                win_h=1.45, pitch=2.4, frame="#e8e0d0", mull=None)
    if stage < 3:
        raw_top(x0, y0, x1, y1, top)
        return
    for fl in (1, 2):
        loggia("y", x0, y0, x1, y1, 3.6, z0 + fl * fh, w=2.4, depth=0.9, rail="#84a884", slab="#e8e0d0")
        loggia("y", x0, y0, x1, y1, 8.2, z0 + fl * fh, w=2.4, depth=0.9, rail="#84a884", slab="#e8e0d0")
    box(x1, 5.0, z0 - 0.3, x1 + 1.3, 7.0, 2.8, mat("#e8e0d0"))       # entrance porch
    box(x1, 5.4, z0, x1 + 1.32, 6.6, 2.5, mat(DOOR, tex="wood"))
    parapet_roof(x0, y0, x1, y1, top, mat("#e8e0d0"))
    box(4.0, 4.0, top, 6.0, 6.5, top + 2.2, mat("#9c9890", tex="panel"))            # stair exit, concrete
    box(6.0, 4.6, top + 0.12, 6.05, 5.6, top + 2.0, mat("#4c4c48", tex="metal"))         # its steel door
    tar_roof(3.9, 3.9, 6.1, 6.6, top + 2.2, seed=6, t=0.12)
    roof_bits(x0, y0, x1, y1, top + 0.5, seed=5, vents=2, ants=1)


# ---------------------------------------------------------------- public and office buildings

@kind
def polyclinic(stage=3):
    """1957 polyclinic: three storeys of ochre plaster, white pilasters, columned porch, hipped roof
    (house box 14 x 16)."""
    x0, y0, x1, y1 = 1.5, 1.5, 11.5, 14.5
    fh, z0, wall = FH_PUBLIC, 0.9, "#e4b044"
    top = block(x0, y0, x1, y1, 3, fh, wall, stage, plinth="#9c8c78", plinth_h=z0, win_w=1.2, win_h=1.9,
                pitch=2.2, frame=TRIM, sill=0.7)
    if stage == 1:
        raw_top(x0, y0, x1, y1, top)
        return
    if stage == 2:
        scaffold(x0, y0, x1, y1, 0, top)
        raw_top(x0, y0, x1, y1, top)
        return
    trim = mat(TRIM)
    pilasters(x0, y0, x1, y1, z0, top, trim, pitch=4.4, w=0.5, out=0.15)
    faces_box(x0, y0, x1, y1, z0 + fh - 0.1, z0 + fh + 0.2, trim, out=0.15)
    cornice(x0, y0, x1, y1, top, trim, out=0.45, h=0.6)
    r = roofs.roof(x0, y0, x1, y1, top + 0.6, 2.8, cover="tin", paint="red", shape="hip", over=0.5, seed=95,
                   fascia=TRIM, gutter=True)
    roofs.railing(r)
    # porch with four columns and a pediment on the +X side
    c, w = 8.0, 5.0
    box(x1, c - w / 2 - 0.4, 0, x1 + 2.6, c + w / 2 + 0.4, z0, mat("#b0aca0"))
    for k in range(3):
        box(x1 + 2.6 + k * 0.4, c - w / 2, 0, x1 + 3.0 + k * 0.4, c + w / 2, z0 * (3 - k) / 4, mat("#b0aca0"))
    for k in range(4):
        cyl(x1 + 2.1, c - w / 2 + 0.4 + k * (w - 0.8) / 3, z0, z0 + 2 * fh - 0.4, 0.3, trim, n=10)
    box(x1, c - w / 2 - 0.2, z0 + 2 * fh - 0.4, x1 + 2.6, c + w / 2 + 0.2, z0 + 2 * fh + 0.2, trim)
    roofs.roof(x1, c - w / 2 - 0.2, x1 + 2.6, c + w / 2 + 0.2, z0 + 2 * fh + 0.2, 1.4, cover="tin", paint="red",
               along="x", over=0.05, og=0.1, seed=99, gable_m=trim, fascia=TRIM)
    box(x1, c - 0.9, z0, x1 + 0.1, c + 0.9, z0 + 2.8, mat(DOOR, tex="wood"))
    box(x1 + 2.62, c - 2.2, z0 + 2 * fh - 0.25, x1 + 2.7, c + 2.2, z0 + 2 * fh + 0.15, mat("#2c4c8c", tex="flat"))
    sign_text("x", x1, 0, x1 + 2.7, 16, c - 2.2, c + 2.2, z0 + 2 * fh - 0.25, 0.4, "ПОЛИКЛИНИКА", d=0.0, fill=0.95)
    for cx, cy in ((4.0, 4.5), (4.0, 11.5)):
        chimney(cx, cy, top + 1.0, h=2.6, color="#e4b044")


@kind
def ministry(stage=3, v="admin"):
    """Tall office 1963 (box 14 x 14 x 60): v=admin a modernist administration block (white ribbon
    windows, glass lobby, flagpole); v=nii a brick research institute with window strips."""
    x0, y0, x1, y1 = 1.5, 1.5, 12.0, 12.5
    fh, z0, floors = FH_PUBLIC, 1.2, 8
    if stage == 1:
        top = block(x0, y0, x1, y1, floors, fh, "#c8c8c8", 1, tex="panel", plinth_h=z0)
        raw_top(x0, y0, x1, y1, top)
        crane(14.2, 1.0, top + 12, jib_dir="y", jib=7, back=2.2)
        return
    if stage == 2:
        top = block(x0, y0, x1, y1, floors, fh, "#c8c8c8", 2, tex="panel", plinth_h=z0, pitch=2.0)
        raw_top(x0, y0, x1, y1, top)
        crane(14.2, 1.0, top + 6, jib_dir="y", jib=7, back=2.2)
        return
    top = z0 + floors * fh
    if v == "admin":
        box(x0, y0, 0, x1, y1, z0, mat("#686868"))
        box(x0, y0, z0, x1, y1, z0 + fh + 0.6, mat("#3c3c44"))                        # dark lobby floor
        for face in ("x", "y"):
            ribbon(face, x0, y0, x1, y1, z0 + 0.3, fh - 0.2, glz("#7088a8"),
                   mull_pitch=1.6, mull="#9c9c9c")
        box(x0, y0, z0 + fh + 0.6, x1, y1, top, mat("#e0e0d8", tex="panel"))
        for fl in range(1, floors):
            z = z0 + fl * fh + 0.9
            for face in ("x", "y"):
                ribbon(face, x0, y0, x1, y1, z, 1.5, glz(GLASS), mull_pitch=1.3, mull="#c8c8c0")
        # vertical blue-grey end strips and a canopy over the door
        box(x1 - 1.2, y1, z0 + fh + 0.6, x1 + 0.08, y1 + 0.08, top, mat("#5c84ac", tex="panel"))
        box(x1, y0, z0 + fh + 0.6, x1 + 0.08, y0 + 1.2, top, mat("#5c84ac", tex="panel"))
        box(x1, 4.0, z0 + fh, x1 + 2.5, 10.0, z0 + fh + 0.3, mat("#d8d8d8"))
        for c in (4.3, 9.7):
            box(x1 + 2.2, c - 0.1, 0, x1 + 2.4, c + 0.1, z0 + fh, mat("#9c9c9c"))
        parapet_roof(x0, y0, x1, y1, top, mat("#e0e0d8"), h=0.7)
        roofs.machine_room(4.0, 4.0, 8.5, 9.0, top, 2.8, mat("#c4c4bc", tex="panel"), seed=12)
        box(x1 - 1.0, y1 - 1.0, top + 0.6, x1 - 0.9, y1 - 0.9, top + 6.0, mat("#d8d8d8"))       # flagpole
        box(x1 - 1.0, y1 - 0.9, top + 4.6, x1 - 0.95, y1 + 0.9, top + 5.9, mat("#c40000", tex="flat"))
        roof_bits(x0, y0, x1, y1, top + 0.15, seed=11, vents=3, ants=1)
    else:
        wall = "#a86450"
        box(x0, y0, 0, x1, y1, z0, mat("#686868"))
        box(x0, y0, z0, x1, y1, top, mat(wall, tex="brick"))
        for face in ("x", "y"):
            a, b = (y0, y1) if face == "x" else (x0, x1)
            n = int((b - a) / 2.4)
            st = (b - a) / n
            for i in range(n):
                c = a + st * (i + 0.5)
                put(face, x0, y0, x1, y1, c - 0.75, c + 0.75, z0 + 0.6, top - 0.6, 0, 0.06, mat("#d8d0c0"))
                for fl in range(floors):
                    put(face, x0, y0, x1, y1, c - 0.6, c + 0.6, z0 + fl * fh + 0.8, z0 + fl * fh + 2.5, 0, 0.12,
                        glz(GLASS))
                    put(face, x0, y0, x1, y1, c - 0.6, c + 0.6, z0 + fl * fh + 2.5, z0 + fl * fh + 3.0 + 0.6, 0, 0.1,
                        mat("#6c6c74", tex="flat")) if fl < floors - 1 else None
        door("x", x0, y0, x1, y1, 7.0, z0 - 0.4, w=2.4, h=2.6, stage=3)
        parapet_roof(x0, y0, x1, y1, top, mat("#d8d0c0"), h=0.8)
        roofs.machine_room(3.0, 3.0, 7.0, 6.0, top, 3.2, mat(wall, tex="brick"), seed=13)
        cyl(9.0, 9.0, top, top + 4.5, 0.9, mat("#9c9c9c", tex="metal"), n=10)        # water tank
        cone(9.0, 9.0, top + 4.5, top + 5.2, 1.0, mat("#7c7c7c", tex="metal"), n=10)
        roof_bits(x0, y0, x1, y1, top + 0.15, seed=12, vents=2, ants=2)


@kind
def stalin_corner(stage=3):
    """1951 office block (box 16 x 16 x 42): five storeys of ochre Stalinist plaster with a corner
    tower, a small spire with a star, shops on the ground floor."""
    x0, y0, x1, y1 = 1.0, 1.0, 14.0, 14.0
    fh, z0, floors, wall = FH_PUBLIC, 1.0, 5, "#dca856"
    if stage < 3:
        top = block(x0, y0, x1, y1, floors, fh, wall, stage, plinth_h=z0, pitch=2.2, win_w=1.1, win_h=1.8)
        raw_top(x0, y0, x1, y1, top)
        if stage == 2:
            scaffold(x0, y0, x1, y1, 0, top)
        crane(14.8, 1.2, top + (8 if stage == 1 else 6), jib_dir="y", jib=7, back=1.9)
        return
    trim = mat(TRIM)
    top = z0 + floors * fh
    box(x0, y0, 0, x1, y1, z0 + fh, mat("#b08c5c", tex="plaster"))        # rusticated base storey
    box(x0, y0, z0 + fh, x1, y1, top, mat(wall, tex="plaster"))
    for k in range(4):
        faces_box(x0, y0, x1, y1, 0.8 + k * 0.85, 0.9 + k * 0.85, mat("#8c6c44"), out=0.04)
    for face in ("x", "y"):
        shopfront(face, x0, y0, x1, y1, (y0 if face == "x" else x0) + 0.8, (y1 if face == "x" else x1) - 3.5, 0.3,
                  fh + 0.3, "#b02c24", sign_h=0.6, label="КНИГИ" if face == "x" else "ОДЕЖДА")
        wins(face, x0, y0, x1, y1, z0, floors, fh, glz(GLASS), w=1.1, h=1.8, sill=0.7, pitch=2.2, frame=trim,
             skip=(0,), arch=True)
    faces_box(x0, y0, x1, y1, z0 + fh - 0.05, z0 + fh + 0.3, trim, out=0.2)
    pilasters(x0, y0, x1, y1, z0 + fh, top, mat("#ecd8b0"), pitch=4.4, w=0.5, out=0.12)
    for fl in (2, 4):
        iron_balcony("x", x0, y0, x1, y1, 6.5, z0 + fl * fh, w=3.0)
        iron_balcony("y", x0, y0, x1, y1, 6.5, z0 + fl * fh, w=3.0)
    cornice(x0, y0, x1, y1, top, trim, out=0.5, h=0.6)
    r = roofs.roof(x0, y0, x1, y1, top + 0.6, 2.6, cover="tin", paint="green", shape="hip", over=0.5, seed=96,
                   fascia=TRIM, gutter=True)
    roofs.railing(r)
    # corner tower on the front corner
    tx0, ty0, tx1, ty1 = x1 - 3.8, y1 - 3.8, x1 + 0.2, y1 + 0.2
    box(tx0, ty0, top, tx1, ty1, top + 3.6, mat(wall, tex="plaster"))
    for face in ("x", "y"):
        wins(face, tx0, ty0, tx1, ty1, top, 1, 3.6, glz(GLASS), w=0.8, h=2.0, sill=0.8, pitch=1.3, frame=trim,
             arch=True)
    cornice(tx0, ty0, tx1, ty1, top + 3.6, trim, out=0.25, h=0.4)
    box(tx0 + 0.9, ty0 + 0.9, top + 4.0, tx1 - 0.9, ty1 - 0.9, top + 5.4, mat(wall, tex="plaster"))
    cone((tx0 + tx1) / 2, (ty0 + ty1) / 2, top + 5.4, top + 9.5, 0.8, mat("#d49c20", rough=0.35, metal=0.7, tex="metal"), n=8)
    box((tx0 + tx1) / 2 - 0.25, (ty0 + ty1) / 2 - 0.25, top + 9.5, (tx0 + tx1) / 2 + 0.25, (ty0 + ty1) / 2 + 0.25,
        top + 10.2, mat("#bc1c1c", rough=0.5))
    for cx, cy in ((4.0, 4.0), (4.0, 9.0), (9.0, 4.0)):
        chimney(cx, cy, top + 1.2, h=2.4, color=wall)


@kind
def constructivist(stage=3, v="grey"):
    """1930s constructivist block: ribbon windows, a glazed round stair tower at the front corner,
    flat roof with a roof terrace railing. v=grey (box x 1..15, y 3..14) or v=pink (L-shaped)."""
    if v == "grey":
        x0, y0, x1, y1, floors, wall, acc = 1.5, 3.3, 13.0, 13.3, 5, "#c8c4b8", "#a04838"
    else:
        x0, y0, x1, y1, floors, wall, acc = 1.5, 1.5, 13.2, 13.5, 4, "#dca890", "#6c7c8c"
    fh, z0 = FH_PUBLIC, 0.6
    if stage < 3:
        top = block(x0, y0, x1, y1, floors, fh, wall, stage, plinth_h=z0, pitch=2.0, win_w=1.5, win_h=1.4)
        raw_top(x0, y0, x1, y1, top)
        if stage == 1:
            crane(1.7, y1 + 1.0 if y1 < 14.5 else 15.2, top + 9, jib_dir="x", jib=7, back=1.9)
        return
    top = z0 + floors * fh
    box(x0, y0, 0, x1, y1, z0, mat("#5c5c5c"))
    box(x0, y0, z0, x1, y1, top, mat(wall, tex="plaster"))
    g = glz(GLASS)
    for fl in range(floors):
        z = z0 + fl * fh + 0.9
        for face in ("x", "y"):
            if fl == 0 and face == "y" and v == "grey":
                continue
            ribbon(face, x0, y0, x1, y1, z, 1.3, g, u0=(y0 if face == "x" else x0) + 0.4,
                   u1=(y1 if face == "x" else x1) - (2.8 if v == "grey" else 0.4), mull_pitch=1.2, mull="#e8e4dc")
    if v == "grey":
        shopfront("y", x0, y0, x1, y1, x0 + 0.4, x1 - 3.0, 0.2, fh + 0.4, "#b03028", sign_h=0.6, label="АПТЕКА")
        # glazed stair cylinder at the front corner
        cx, cy, r = x1 - 1.0, y1 - 1.0, 1.9
        cyl(cx, cy, 0, top + 1.6, r, mat("#e8e4dc", tex="plaster"), n=20)
        for fl in range(floors + 1):
            cyl(cx, cy, z0 + fl * fh + 0.4, z0 + fl * fh + 2.7, r + 0.05, glz("#6878a0"), n=20)
        cyl(cx, cy, top + 1.6, top + 1.8, r + 0.15, mat(acc), n=20)
        # cantilevered balconies with solid red fronts on the +X side
        for fl in range(1, floors):
            z = z0 + fl * fh
            box(x1, 4.0, z - 0.1, x1 + 1.2, 9.5, z + 0.05, mat("#d8d4cc"))
            box(x1 + 1.05, 4.0, z, x1 + 1.2, 9.5, z + 1.0, mat(acc))
        door("x", x0, y0, x1, y1, 10.8, z0 - 0.4, w=1.6, stage=3)
    else:
        # corner balconies wrapping the front corner, a tall stair window, a red band on top
        for fl in range(1, floors):
            z = z0 + fl * fh
            box(x1 - 4.0, y1, z - 0.1, x1 + 1.2, y1 + 1.2, z + 0.05, mat("#e8e4dc"))
            box(x1, y1 - 4.0, z - 0.1, x1 + 1.2, y1 + 1.2, z + 0.05, mat("#e8e4dc"))
            box(x1 - 4.0, y1 + 1.05, z, x1 + 1.2, y1 + 1.2, z + 0.9, mat(acc))
            box(x1 + 1.05, y1 - 4.0, z, x1 + 1.2, y1 + 1.2, z + 0.9, mat(acc))
        box(x1, 5.4, z0, x1 + 0.1, 7.0, top - 0.5, mat("#e8e4dc"))
        box(x1, 5.6, z0 + 0.3, x1 + 0.16, 6.8, top - 0.8, glz("#6878a0"))
        door("x", x0, y0, x1, y1, 6.2, z0 - 0.3, w=1.4, stage=3)
        shopfront("y", x0, y0, x1, y1, x0 + 0.5, x1 - 5.0, 0.2, fh + 0.4, "#2c7848", sign_h=0.6, label="ОВОЩИ")
    parapet_roof(x0, y0, x1, y1, top, mat(wall, tex="plaster"), h=0.9)
    box(x0 + 1.0, y0 + 1.0, top, x0 + 4.5, y0 + 5.0, top + 2.6, mat(wall, tex="plaster"))     # roof pavilion
    tar_roof(x0 + 0.9, y0 + 0.9, x0 + 4.6, y0 + 5.1, top + 2.6, seed=23, t=0.15)
    put("x", x0 + 1.0, y0 + 1.0, x0 + 4.5, y0 + 5.0, y0 + 2.4, y0 + 3.3, top + 0.15, top + 2.2, 0, 0.05,
        mat("#4c5048", rough=0.6, metal=0.3))                                           # steel door
    ribbon("y", x0 + 1.0, y0 + 1.0, x0 + 4.5, y0 + 5.0, top + 1.3, 0.8, glz(GLASS), u0=x0 + 1.4, u1=x0 + 4.1)
    m = mat("#3c3c3c", tex="flat")
    box(x0 + 4.5, y0 + 1.0, top + 1.6, x1 - 1.0, y0 + 1.06, top + 1.66, m)
    roof_bits(x0, y0, x1, y1, top + 0.15, seed=21, vents=2, ants=2)


@kind
def merchant(stage=3):
    """Pre-revolution merchant's house (box x 3..14, y 1..15): three storeys of red brick with white
    window arches, a decorated cornice and a shop with arched windows downstairs."""
    x0, y0, x1, y1 = 3.3, 1.3, 13.6, 14.6
    fh, z0, wall = FH_PUBLIC, 0.5, "#9c5040"
    if stage < 3:
        top = block(x0, y0, x1, y1, 3, fh, wall, stage, tex="brick", plinth_h=z0, pitch=2.2, win_w=1.1, win_h=1.9)
        raw_top(x0, y0, x1, y1, top)
        return
    trim = mat("#e8dcc4")
    top = z0 + 3 * fh
    box(x0, y0, 0, x1, y1, z0, mat("#6c6460"))
    box(x0, y0, z0, x1, y1, top, mat(wall, tex="brick"))
    for face in ("x", "y"):
        wins(face, x0, y0, x1, y1, z0, 3, fh, glz(GLASS), w=1.1, h=1.9, sill=0.8, pitch=2.2, frame=trim,
             arch=True, skip=(0,))
    shopfront("x", x0, y0, x1, y1, y0 + 0.5, y1 - 0.5, 0.2, fh + 0.4, "#2c7848", panes=5, sign_h=0.65, label="БУЛОЧНАЯ",
              frame="#5c3c20")
    wins("y", x0, y0, x1, y1, z0, 1, fh, glz(GLASS), w=1.3, h=2.0, sill=0.6, pitch=2.2, frame=trim, arch=True)
    for k in range(2):
        faces_box(x0, y0, x1, y1, z0 + fh * (k + 1) - 0.1, z0 + fh * (k + 1) + 0.15, trim, out=0.1)
    for (a, b) in ((x1 - 0.5, None),):
        box(x1 - 0.5, y1 - 0.5, z0, x1 + 0.15, y1 + 0.15, top, trim)
    # decorated cornice: dentils
    cornice(x0, y0, x1, y1, top, mat(wall, tex="brick"), out=0.3, h=0.35)
    for face in ("x", "y"):
        a, b = (y0, y1) if face == "x" else (x0, x1)
        u = a + 0.2
        while u < b - 0.3:
            put(face, x0, y0, x1, y1, u, u + 0.25, top - 0.45, top - 0.1, 0, 0.2, trim)
            u += 0.55
    cornice(x0, y0, x1, y1, top + 0.35, trim, out=0.45, h=0.3)
    r = roofs.roof(x0, y0, x1, y1, top + 0.65, 2.2, cover="tin", paint="grey", shape="hip", over=0.5, seed=97,
                   fascia=TRIM, gutter=True)
    # a little attic gable over the shop door with a round window
    box(x1, 7.0, top, x1 + 0.3, 9.0, top + 1.8, mat(wall, tex="brick"))
    gable(x1 - 1.0, 6.8, x1 + 0.4, 9.2, top + 1.8, 0.9, trim, along="x", over=0.0)
    cyl(x1 + 0.32, 8.0, top + 0.6, top + 1.3, 0.0001, trim, n=4)
    for cx, cy in ((6.0, 4.0), (6.0, 11.0), (10.5, 4.0)):
        chimney(cx, cy, top + 1.0, h=2.0, color=wall)


@kind
def stalin_arch(stage=3):
    """1930-60 office (box x 2..15): six storeys of mint plaster, an arcade on the ground floor,
    white columns over two storeys and an attic with a balustrade."""
    x0, y0, x1, y1 = 2.5, 1.0, 13.8, 15.0
    fh, z0, floors, wall = FH_PUBLIC, 0.8, 6, "#98c09a"
    if stage < 3:
        top = block(x0, y0, x1, y1, floors, fh, wall, stage, plinth_h=z0, pitch=2.0, win_w=1.0, win_h=1.7)
        raw_top(x0, y0, x1, y1, top)
        if stage == 2:
            scaffold(x0, y0, x1, y1, 0, top)
        crane(2.4, 15.45, top + (12 if stage == 1 else 5), jib_dir="x", jib=6, back=1.7)
        return
    trim = mat(TRIM)
    top = z0 + floors * fh
    box(x0, y0, 0, x1, y1, z0, mat("#8c8c80"))
    box(x0, y0, z0, x1, y1, top, mat(wall, tex="plaster"))
    box(x0, y0, z0, x1, y1, z0 + fh + 0.5, mat("#e4dcc8", tex="plaster"))
    # arcade on the +X face: arched openings to a shaded gallery with shop windows
    n = 5
    for i in range(n):
        c = y0 + (y1 - y0) * (i + 0.5) / n
        box(x1, c - 1.0, 0.2, x1 + 0.12, c + 1.0, z0 + fh - 0.6, mat("#2c2c34", tex="flat"))
        box(x1 + 0.05, c - 0.7, 0.6, x1 + 0.14, c + 0.7, z0 + fh - 1.2, glz("#7088a8"))
        cyl(x1 + 0.13, c, z0 + fh - 0.6, z0 + fh - 0.59, 1.0, mat("#2c2c34", tex="flat"), n=12)
    wins("y", x0, y0, x1, y1, z0, 1, fh, glz(GLASS), w=1.3, h=2.0, sill=0.6, pitch=2.2, frame=trim, arch=True)
    for face in ("x", "y"):
        wins(face, x0, y0, x1, y1, z0, floors, fh, glz(GLASS), w=1.0, h=1.7, sill=0.7, pitch=2.0, frame=trim,
             skip=(0,))
    faces_box(x0, y0, x1, y1, z0 + fh + 0.4, z0 + fh + 0.7, trim, out=0.2)
    # giant order: white half columns over floors 3-4 on the +X face
    for i in range(7):
        c = y0 + 0.9 + i * (y1 - y0 - 1.8) / 6
        cyl(x1 + 0.1, c, z0 + 2 * fh, z0 + 4 * fh, 0.28, trim, n=10)
    faces_box(x0, y0, x1, y1, z0 + 4 * fh, z0 + 4 * fh + 0.35, trim, out=0.25)
    cornice(x0, y0, x1, y1, top, trim, out=0.5, h=0.6)
    # balustrade
    for face in ("x", "y"):
        a, b = (y0, y1) if face == "x" else (x0, x1)
        u = a + 0.3
        while u < b - 0.2:
            put(face, x0 - 0.1, y0 - 0.1, x1 + 0.1, y1 + 0.1, u, u + 0.18, top + 0.6, top + 1.4, -0.4, -0.2, trim)
            u += 0.45
        put(face, x0 - 0.1, y0 - 0.1, x1 + 0.1, y1 + 0.1, a, b, top + 1.4, top + 1.6, -0.45, -0.15, trim)
    tar_roof(x0 + 0.5, y0 + 0.5, x1 - 0.6, y1 - 0.6, top + 0.6, seed=31)
    box(x0 + 2.0, 6.0, top + 0.6, x0 + 6.0, 10.0, top + 3.0, mat(wall, tex="plaster"))
    tar_roof(x0 + 1.9, 5.9, x0 + 6.1, 10.1, top + 3.0, seed=32, t=0.15)
    roof_bits(x0 + 1, y0 + 1, x1 - 1, y1 - 1, top + 0.72, seed=31, vents=2, ants=2)


@kind
def gastronom_corner(stage=3):
    """Shops & offices up to 1955: five storeys of pale blue plaster, a cut front corner with the shop
    entrance under a corner turret, Gastronom shop windows along both streets."""
    x0, y0, x1, y1 = 1.0, 1.0, 14.0, 14.0
    fh, z0, floors, wall = FH_PUBLIC, 0.8, 5, "#9cb0c6"
    trim = mat(TRIM)
    top = z0 + floors * fh
    ch = 3.2                                       # the cut front corner
    pts = [(x0, y0), (x1, y0), (x1, y1 - ch), (x1 - ch, y1), (x0, y1)]
    prism(pts, 0, z0, mat("#8c7c6c"))
    prism(pts, z0, top, mat(wall, tex="plaster"))
    for face in ("x", "y"):
        a, b = (y0, y1) if face == "x" else (x0, x1)
        shopfront(face, x0, y0, x1, y1, a + 0.6, b - ch - 0.3, 0.2, fh + 0.5, "#a83028", sign_h=0.7,
                  label="ГАСТРОНОМ" if face == "x" else "КУЛИНАРИЯ")
        wins(face, x0, y0, x1, y1, z0, floors, fh, glz(GLASS), w=1.2, h=1.8, sill=0.7, pitch=2.3, frame=trim,
             skip=(0,), u1=b - ch)
    # the corner face: entrance below, a window per floor above
    d = ch / math.sqrt(2)
    cx, cy = x1 - ch / 2 + 0.05, y1 - ch / 2 + 0.05
    for fl in range(floors):
        z = z0 + fl * fh
        za, zb = (0.2, 3.0) if fl == 0 else (z + 0.7, z + 2.5)
        col = mat(DOOR, tex="wood") if fl == 0 else glz(GLASS)
        prism([(cx - 0.5, cy + 0.5), (cx + 0.5, cy - 0.5), (cx + 0.62, cy - 0.38), (cx - 0.38, cy + 0.62)], za, zb, col)
    prism([(cx - 1.3, cy + 1.3), (cx + 1.3, cy - 1.3), (cx + 2.2, cy - 0.4), (cx - 0.4, cy + 2.2)], 3.3, 3.5,
          mat(CONCRETE))
    def ring(o):
        return [(x0 - o, y0 - o), (x1 + o, y0 - o), (x1 + o, y1 - ch + o * 0.41), (x1 - ch + o * 0.41, y1 + o),
                (x0 - o, y1 + o)]
    prism(ring(0.2), z0 + fh - 0.1, z0 + fh + 0.25, trim)
    for fl in (1, 2, 3, 4):
        iron_balcony("x", x0, y0, x1, y1, 4.5, z0 + fl * fh, w=2.0)
        iron_balcony("y", x0, y0, x1, y1, 4.5, z0 + fl * fh, w=2.0)
    prism(ring(0.5), top, top + 0.6, trim)
    r = roofs.roof(x0, y0, x1, y1 - 1.5, top + 0.6, 2.4, cover="tin", paint="grey", shape="hip", over=0.5, seed=98,
                   fascia=TRIM, gutter=True, pipes=False)
    roofs.railing(r)
    # corner turret
    cyl(x1 - 1.0, y1 - 1.0, top, top + 4.0, 1.8, mat(wall, tex="plaster"), n=8)
    for k in range(8):
        ang = 2 * math.pi * k / 8
        box(x1 - 1.0 + 1.75 * math.cos(ang) - 0.3, y1 - 1.0 + 1.75 * math.sin(ang) - 0.3, top + 1.0,
            x1 - 1.0 + 1.75 * math.cos(ang) + 0.3, y1 - 1.0 + 1.75 * math.sin(ang) + 0.3, top + 3.0, glz(GLASS))
    cyl(x1 - 1.0, y1 - 1.0, top + 4.0, top + 4.4, 2.0, trim, n=8)
    cone(x1 - 1.0, y1 - 1.0, top + 4.4, top + 7.0, 1.9, mat(TIN_GREEN, rough=0.7, tex="metal"), n=8)
    for cx, cy in ((4.0, 4.0), (4.0, 10.0), (10.0, 4.0)):
        chimney(cx, cy, top + 1.0, h=2.2, color=wall)


@kind
def hotel(stage=3):
    """1959 hotel over two tiles (y 0..32): seven storeys of pale yellow plaster in vertical strips, a glazed
    restaurant floor, a flat roof with a red sign frame and a lift tower."""
    x0, y0, x1, y1 = 1.5, 1.5, 13.0, 30.5
    fh, z0, floors, wall = FH_PUBLIC, 0.8, 7, "#e8cc8c"
    if stage < 3:
        built = 2 if stage == 1 else floors
        top = block(x0, y0, x1, y1, floors if stage == 2 else 2, fh, wall, 2, plinth_h=z0, pitch=2.0, win_w=1.2,
                    win_h=1.5)
        raw_top(x0, y0, x1, y1, top)
        crane(14.6, 16.0, top + (12 if stage == 1 else 5), jib_dir="y", jib=-9)
        return
    top = z0 + floors * fh
    box(x0, y0, 0, x1, y1, z0, mat("#686868"))
    box(x0, y0, z0, x1, y1, z0 + fh + 0.6, mat("#3c3c44"))
    for face in ("x", "y"):
        ribbon(face, x0, y0, x1, y1, z0 + 0.25, fh - 0.1, glz("#90a0b8"), mull_pitch=1.8,
               mull="#c8c8c0")
    box(x0, y0, z0 + fh + 0.6, x1, y1, top, mat(wall, tex="plaster"))
    for face in ("x", "y"):
        wins(face, x0, y0, x1, y1, z0 + fh + 0.6, floors - 1, fh, glz(GLASS), w=1.3, h=1.5, sill=0.6, pitch=2.1)
        a, b = (y0, y1) if face == "x" else (x0, x1)
        n = int((b - a) / 2.1)
        for i in range(n + 1):
            c = a + (b - a) * i / n
            put(face, x0, y0, x1, y1, c - 0.18, c + 0.18, z0 + fh + 0.6, top, 0, 0.25, mat("#f4ecd8"))
    # entrance canopy and flagpoles in front of the +X face
    box(x1, 12.0, z0 + fh - 0.1, x1 + 3.0, 20.0, z0 + fh + 0.25, mat("#d8d8d8"))
    for c in (12.4, 19.6):
        box(x1 + 2.7, c - 0.1, 0, x1 + 2.9, c + 0.1, z0 + fh - 0.1, mat("#9c9c9c"))
    for k, col in enumerate(("#c40000", "#2c58a0", "#c40000")):
        c = 22.0 + k * 1.6
        box(x1 + 2.0, c - 0.05, 0, x1 + 2.1, c + 0.05, 8.0, mat("#d8d8d8"))
        box(x1 + 2.0, c + 0.05, 6.6, x1 + 2.06, c + 1.2, 7.8, mat(col, tex="flat"))
    parapet_roof(x0, y0, x1, y1, top, mat("#f4ecd8"), h=0.7)
    roofs.machine_room(4.0, 13.0, 8.5, 19.0, top, 3.2, mat(wall, tex="plaster"), seed=42)
    # roof sign: ГОСТИНИЦА in red letters on a steel frame
    m = mat("#4c4c4c", rough=0.5, metal=0.6, tex="flat")
    sx = x1 - 1.0
    for c in (6.0, 13.0, 20.0, 26.0):
        box(sx - 0.05, c - 0.05, top, sx + 0.05, c + 0.05, top + 2.9, m)
    box(sx - 0.05, 5.0, top + 0.9, sx + 0.05, 27.0, top + 1.0, m)
    kit.text("ГОСТИНИЦА", sx + 0.05, 5.4, top + 1.0, 1.9, mat("#d41c1c", emit=0.3, tex="flat"), face="x",
             width=21.2, depth=0.2)
    roof_bits(x0, y0, x1, y1, top + 0.15, seed=41, vents=3, ants=3)


@kind
def dom_byta(stage=3):
    """1983 'warehouse' as a Dom Byta (house of services, box x 1..16, y 2..14): two storeys, a glass
    ribbon on the ground floor, an orange mosaic panel and a cantilevered upper floor."""
    x0, y0, x1, y1 = 1.5, 2.5, 14.0, 13.6
    fh, z0 = 3.6, 0.4
    if stage < 3:
        top = block(x0, y0, x1, y1, 2, fh, "#d8d8d0", stage, tex="panel", plinth_h=z0, pitch=1.6, win_w=1.3,
                    win_h=2.0)
        raw_top(x0, y0, x1, y1, top)
        return
    top = z0 + 2 * fh
    box(x0, y0, 0, x1, y1, z0, mat("#686868"))
    box(x0, y0, z0, x1 - 0.8, y1 - 0.8, z0 + fh, mat("#4c4c54"))
    for face in ("x", "y"):
        ribbon(face, x0, y0, x1 - 0.8, y1 - 0.8, z0 + 0.1, fh - 0.4, glz("#8898b0"),
               mull_pitch=1.7, mull="#bcbcbc")
    box(x0, y0, z0 + fh, x1, y1, top, mat("#e8e4dc", tex="panel"))
    for face in ("x", "y"):
        ribbon(face, x0, y0, x1, y1, z0 + fh + 0.9, 1.6, glz(GLASS), u0=(y0 if face == "x" else x0) + 0.5,
               u1=(y1 if face == "x" else x1) - 5.5, mull_pitch=1.4, mull="#d8d8d8")
    # smalt mosaics on the front corner: the harvest sun on the +X wall, the dove of peace on the +Y wall
    mosaic("x", x1, y1, y1 - 4.9, y1 - 0.2, z0 + fh + 0.2, top - 0.3, motif_sun_wheat, seed=3)
    mosaic("y", x1, y1, x1 - 0.2, x1 - 4.9, z0 + fh + 0.2, top - 0.3, motif_dove, seed=4)
    # the name over the glass ground floor
    put("x", x0, y0, x1, y1, y0 + 0.4, y1 - 5.4, z0 + fh + 0.02, z0 + fh + 0.78, 0, 0.08, mat("#b8402c", tex="flat"))
    sign_text("x", x0, y0, x1, y1, y0 + 0.4, y1 - 5.4, z0 + fh + 0.02, 0.76, "ДОМ БЫТА", d=0.08, fill=0.9)
    box(x1 - 0.8, 5.0, z0 + fh - 0.4, x1 + 1.6, 10.0, z0 + fh - 0.1, mat("#d8d8d8"))     # canopy
    parapet_roof(x0, y0, x1, y1, top, mat("#a84c34"), h=0.5)                              # red fascia
    roof_bits(x0, y0, x1, y1, top + 0.4, seed=51, vents=3, ants=1)


@kind
def admin85(stage=3):
    """1985 administration building (box x 1..15, y 0..15): six storeys of white concrete with
    vertical fins, a two-storey glass entrance hall, a red flag on the roof."""
    x0, y0, x1, y1 = 1.5, 1.0, 13.0, 14.0
    fh, z0, floors = FH_PUBLIC, 0.9, 6
    if stage < 3:
        top = block(x0, y0, x1, y1, floors, fh, "#d8d8d0", stage, tex="panel", plinth_h=z0, pitch=1.4, win_w=1.0,
                    win_h=1.9)
        raw_top(x0, y0, x1, y1, top)
        crane(14.6, 1.1, top + (12 if stage == 1 else 5), jib_dir="y", jib=8, back=2.0)
        return
    top = z0 + floors * fh
    box(x0, y0, 0, x1, y1, z0, mat("#8c8c8c"))
    box(x0, y0, z0, x1, y1, top, mat("#e4e4dc", tex="panel"))
    g = glz(GLASS)
    for face in ("x", "y"):
        a, b = (y0, y1) if face == "x" else (x0, x1)
        n = int((b - a) / 1.45)
        st = (b - a) / n
        for i in range(n):
            c = a + st * (i + 0.5)
            put(face, x0, y0, x1, y1, c - 0.55, c + 0.55, z0 + 2 * fh + 0.2, top - 0.8, 0, 0.08, mat("#5c7c94", tex="flat"))
            for fl in range(2, floors):
                put(face, x0, y0, x1, y1, c - 0.5, c + 0.5, z0 + fl * fh + 0.6, z0 + fl * fh + 2.6, 0, 0.12, g)
        for i in range(n + 1):
            c = a + st * i
            put(face, x0, y0, x1, y1, c - 0.12, c + 0.12, z0 + 2 * fh, top, 0, 0.7, mat("#f0f0e8", tex="panel"))
    # glazed hall over two floors
    for face in ("x", "y"):
        ribbon(face, x0, y0, x1, y1, z0 + 0.2, 2 * fh - 0.6, glz("#7c8ca8"), mull_pitch=1.9,
               mull="#5c5c5c")
    box(x1, 4.0, z0 + 2 * fh - 0.4, x1 + 3.2, 11.0, z0 + 2 * fh, mat("#d8d8d0", tex="panel"))
    for c in (4.4, 10.6):
        box(x1 + 2.8, c - 0.2, 0, x1 + 3.2, c + 0.2, z0 + 2 * fh - 0.4, mat("#d8d8d0", tex="panel"))
    # coat of arms panel over the canopy
    box(x1 + 0.7, 6.6, z0 + 2 * fh, x1 + 0.9, 8.4, z0 + 2 * fh + 1.6, mat("#c49c30", metal=0.5, rough=0.4, tex="metal"))
    parapet_roof(x0, y0, x1, y1, top, mat("#f0f0e8"), h=0.9)
    # lift and ventilation plant: door and louvre, a bank of louvres on the front, a fan duct on its roof
    roofs.machine_room(4.0, 4.0, 8.5, 9.0, top + 0.1, 2.7, mat("#b4b2a8", tex="panel"), seed=62)
    for k in range(6):
        box(8.5, 7.3, top + 0.8 + k * 0.25, 8.62, 8.7, top + 0.9 + k * 0.25, mat("#8c908c", tex="flat"))
    box(8.5, 7.25, top + 0.72, 8.54, 8.75, top + 2.35, mat("#2c2c2a", tex="flat"))
    cyl(6.9, 7.4, top + 2.9, top + 3.5, 0.55, mat("#8c908c", metal=0.3, tex="metal"), n=14)
    cyl(6.9, 7.4, top + 3.5, top + 3.6, 0.65, mat("#4c4e4c", tex="metal"), n=14)
    roof_bits(x0, y0, x1, y1, top + 0.15, seed=61, vents=3, ants=1)


@kind
def tower(stage=3):
    """House 36 (2000, box 16 x 16 x 100): a 16-storey residential panel tower of the P-3 / II-68 kind,
    the point block of every late-Soviet district: panel joints, stacked loggias on both visible faces,
    a stairwell strip with its narrow windows, ochre corner panels and blue-grey loggias, a lift room on the roof.
    Housing, so mass repetition in big towns is plausible (it used to be an Intourist hotel)."""
    x0, y0, x1, y1 = 3.0, 3.0, 13.0, 13.0
    floors = 16
    slab_block(x0, y0, x1, y1, floors, FH, "#dcdad2", "#94948c", stage=stage, pitch=2.5, win_w=1.3,
               balconies=(("x", 5.0), ("x", 11.0), ("y", 4.6), ("y", 10.4)), balc="#6c88ac", crane_at=(1.2, 1.2))
    if stage < 3:
        return
    top = PLINTH + floors * FH
    wall = mat("#dcdad2", tex="panel")
    # stairwell strip on the +Y face: a shallow riser with a narrow window every half landing
    box(6.6, y1, PLINTH, 8.4, y1 + 0.35, top + 1.4, wall)
    for k in range(2 * floors - 1):
        z = PLINTH + 1.6 + k * FH / 2
        box(7.15, y1 + 0.35, z, 7.85, y1 + 0.38, z + 0.9, glz(GLASS))
    tar_roof(6.6, y1 - 0.2, 8.4, y1 + 0.35, top + 1.4, seed=95, t=0.05)
    # ochre corner panels: the painted accent the II-68 towers carried
    acc = mat("#c49c60", tex="panel")
    box(x1, y0, PLINTH, x1 + 0.05, y0 + 1.2, top, acc)
    box(x1 - 1.2, y1, PLINTH, x1, y1 + 0.05, top, acc)
    box(x1, y1 - 1.2, PLINTH, x1 + 0.05, y1, top, acc)
    box(x0, y1, PLINTH, x0 + 1.2, y1 + 0.05, top, acc)
    antenna(5.0, 5.0, top + 0.5, 3.0)
    yard(seed=36,
         trees=((15.0, 3.0, "birch", 10.0), (14.8, 14.6, "lime", 9.0), (2.0, 15.0, "poplar", 13.0)),
         bushes=((14.4, 5.6, 0.8), (14.4, 11.0, 0.8), (5.0, 14.4, 0.7), (11.0, 14.4, 0.7)))

@kind
def cinema(stage=3):
    """Modernist cinema (1945+, finished only): a tall blank hall with a smalt mosaic of Gagarin's flight on
    the +Y wall, a glass foyer on the +X side under a thin roof slab, film posters and КИНО on the roof."""
    trim = mat("#e8e4dc", tex="panel")
    hx0, hy0, hx1, hy1 = 1.0, 1.5, 9.0, 14.5
    box(hx0, hy0, 0, hx1, hy1, 0.6, mat("#787878"))
    box(hx0, hy0, 0.6, hx1, hy1, 11.0, mat("#d8ccb0", tex="plaster"))
    mosaic("y", hx1, hy1, hx1 - 0.6, hx0 + 0.6, 2.0, 10.2, motif_cosmos, seed=9)
    cap(hx0 - 0.1, hy0 - 0.1, hx1 + 0.1, hy1 + 0.1, 11.0, h=0.5, m_wall=trim)
    tar_roof(hx0 + 0.2, hy0 + 0.2, hx1 - 0.2, hy1 - 0.2, 11.0, seed=71)
    # foyer: glass box in front of the hall, roof slab on thin columns
    fx1 = 14.0
    box(hx1, hy0 + 0.5, 0, fx1, hy1 - 0.5, 0.6, mat("#a8a8a0"))
    for k in range(2):                         # steps 0.4 and 0.2 high
        box(fx1 + k * 0.4, hy0 + 1.0, 0, fx1 + 0.4 + k * 0.4, hy1 - 1.0, 0.6 - 0.2 * (k + 1), mat("#a8a8a0"))
    box(hx1, hy0 + 1.0, 0.6, fx1 - 1.2, hy1 - 1.0, 6.4, mat("#3c3c44"))
    ribbon("x", hx1, hy0 + 1.0, fx1 - 1.2, hy1 - 1.0, 0.8, 5.4, glz("#8898b8"),
           mull_pitch=1.3, mull="#5c5c5c")
    ribbon("y", hx1, hy0 + 1.0, fx1 - 1.2, hy1 - 1.0, 0.8, 5.4, glz("#8898b8"),
           mull_pitch=1.3, mull="#5c5c5c")
    box(hx1, hy0 + 0.3, 6.4, fx1 + 0.3, hy1 - 0.3, 7.0, trim)
    tar_roof(hx1, hy0 + 0.3, fx1 + 0.3, hy1 - 0.3, 7.0, seed=72, t=0.05)
    for c in (hy0 + 0.8, (hy0 + hy1) / 2, hy1 - 0.8):
        cyl(fx1, c, 0.6, 6.4, 0.18, mat("#d8d8d8"), n=8)
    for k in range(8):                         # running lights under the slab's edge
        c = hy0 + 1.0 + k * (hy1 - hy0 - 2.0) / 7
        kit.glow(kit.ball(fx1 + 0.35, c, 6.1, 0.24, trim, n=8), "fire", 1.15, only=True, axis=(0, 1, 0), wave=5.5)
    # film posters on stands by the door
    for c, col in ((hy0 + 1.8, "#c45024"), (hy1 - 1.8, "#2c58a0")):
        box(fx1 + 0.8, c - 0.7, 0.4, fx1 + 0.9, c + 0.7, 2.6, mat(col, tex="flat"))
        box(fx1 + 0.85, c - 0.5, 1.2, fx1 + 0.95, c + 0.5, 2.3, mat("#e8b030", tex="flat"))
    # roof sign over the foyer: КИНО in big red letters on a steel frame
    m = mat("#4c4c4c", rough=0.5, metal=0.6, tex="flat")
    for c in (3.6, 12.4):
        box(fx1 - 1.5, c - 0.05, 7.05, fx1 - 1.4, c + 0.05, 9.9, m)
    box(fx1 - 1.5, 3.6, 7.6, fx1 - 1.4, 12.4, 7.7, m)
    kit.text("КИНО", fx1 - 1.4, 4.0, 7.6, 2.6, mat("#d41c1c", emit=0.3, tex="flat"), face="x", width=8.0, depth=0.2)
    roof_bits(hx0, hy0, hx1, hy1, 11.12, seed=71, vents=4, ants=0)


# ---------------------------------------------------------------- stadiums (2 x 2 tiles: 32 x 32 m)

BENCH, STEP = "#5c4632", "#c4beb0"


def _tribune(face, a, b, base, rows, deep, rise, z0, seat, aisle=5.2):
    """Seating rising away from the pitch: concrete steps, painted benches on them, stairs between the blocks.
    face "y": rows along x from a to b, rising towards y = base (the stand faces +Y); "x": along y, rising towards x = base."""
    conc = [mat(c, tex="panel") for c in ("#a29e94", "#9a968c")]
    seatm, dark, stair = mat(seat, tex="wood"), mat("#5a574f", tex="flat"), mat(STEP, tex="panel")
    n = max(1, round((b - a) / aisle))
    cuts = [a + (b - a) * k / n for k in range(n + 1)]

    def put_(u0, u1, d0, d1, za, zb, m):
        if face == "y":
            return box(u0, d0, za, u1, d1, zb, m)
        return box(d0, u0, za, d1, u1, zb, m)
    for r in range(rows):
        z = z0 + (r + 1) * rise
        d0, d1 = base + (rows - r - 1) * deep, base + (rows - r) * deep
        put_(a, b, d0, d1, 0, z, conc[r % 2])
        for k in range(n):                                               # a bench per block, its shadow gap under it
            u0, u1 = cuts[k] + 0.45, cuts[k + 1] - 0.45
            put_(u0 + 0.1, u1 - 0.1, d0 + 0.2, d0 + 0.42, z, z + 0.26, dark)
            put_(u0, u1, d0 + 0.12, d0 + 0.55, z + 0.26, z + 0.36, seatm)
        for c in cuts[1:-1]:                                             # the stairs: half steps
            put_(c - 0.4, c + 0.4, d0 + 0.02, d1 + deep * 0.5, 0, z + 0.02, stair)
    return base + rows * deep, z0 + rows * rise


def _turned(before, x, y, deg):
    """Turn what was built round (0, 0) since `before` by deg and set it down at (x, y)."""
    from mathutils import Matrix
    M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(deg), 4, "Z")
    bpy.context.view_layer.update()
    for o in bpy.data.objects:
        if o not in before and o.type == "MESH":
            o.data.transform(M @ o.matrix_world)
            o.matrix_world = Matrix.Identity(4)


def _mast(x, y, h, face):
    """A floodlight mast: a tapering lattice of angle iron with a ladder, on top a platform and a rack of round lamps
    that look towards `face` (degrees: 45 = towards the viewer)."""
    from kit import rod, limb
    before = set(bpy.data.objects)
    m, dk = mat("#8a8c88", rough=0.5, metal=0.5, tex="flat"), mat("#4a4c4a", metal=0.3, tex="flat")
    lens = mat("#cfd2c6", rough=0.2, tex="flat")
    box(-0.8, -0.8, 0, 0.8, 0.8, 0.35, mat("#8c8880", tex="panel"))
    w = lambda z: 0.62 - 0.36 * z / h
    P = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    for sx, sy in P:
        rod(sx * w(0), sy * w(0), 0.3, sx * w(h), sy * w(h), h, 0.075, m)
    n = max(4, round(h / 1.7))
    for i in range(n):
        za, zb = 0.35 + (h - 0.35) * i / n, 0.35 + (h - 0.35) * (i + 1) / n
        for k in range(4):
            (ax, ay), (bx, by) = P[k], P[(k + 1) % 4]
            if i % 2:
                (ax, ay), (bx, by) = (bx, by), (ax, ay)
            rod(ax * w(za), ay * w(za), za, bx * w(zb), by * w(zb), zb, 0.04, m)
            rod(P[k][0] * w(zb), P[k][1] * w(zb), zb, P[(k + 1) % 4][0] * w(zb), P[(k + 1) % 4][1] * w(zb), zb, 0.04, m)
    # platform with a rail, the rack leaning down towards the pitch
    box(-0.7, -1.5, h, 0.55, 1.5, h + 0.08, dk)
    for yy in (-1.5, 0.0, 1.5):
        rod(-0.7, yy, h, -0.7, yy, h + 0.95, 0.035, m)
    rod(-0.7, -1.5, h + 0.95, -0.7, 1.5, h + 0.95, 0.035, m)
    q = lambda yy, t, d=0.0: (0.45 + 0.28 * t + d, yy, h + 0.25 + 2.0 * t - 0.14 * d)
    for yy in (-1.45, 0.0, 1.45):
        rod(*q(yy, 0), *q(yy, 1), 0.05, dk)
        rod(-0.5, yy, h + 0.1, *q(yy, 0.75), 0.035, dk)
    for t in (0.04, 0.5, 0.96):
        rod(*q(-1.55, t), *q(1.55, t), 0.05, dk)
    for t in (0.12, 0.5, 0.88):
        for yy in (-1.2, -0.4, 0.4, 1.2):
            limb(q(yy, t, -0.02), q(yy, t, 0.3), 0.17, 0.31, dk, n=12)
            limb(q(yy, t, 0.3), q(yy, t, 0.33), 0.27, 0.27, lens, n=12)
    _turned(before, x, y, face)


def _stand_roof(x0, x1, y0, y1, z, lift, m, seam, glass=None, frames=5, truss=None, pitch=0.8):
    """The roof of a main stand from its back edge y0 to the front y1: profiled steel sheets, some of them see-through
    plastic; on frames of columns behind and lattice girders on top (truss: their paint), lifted towards the front."""
    from kit import rod
    zf = lambda y: z + lift * (y - y0) / (y1 - y0)
    n = round((x1 - x0) / pitch)
    st = (x1 - x0) / n
    for i in range(n):
        a = x0 + i * st
        g = glass and i % 6 in (2, 3)
        v = [(a, y0, zf(y0)), (a + st, y0, zf(y0)), (a + st, y1, zf(y1)), (a, y1, zf(y1))]
        kit.mesh(v + [(p, q, r - 0.1) for p, q, r in v], [(0, 1, 2, 3), (7, 6, 5, 4), (3, 2, 6, 7), (1, 0, 4, 5), (2, 1, 5, 6), (0, 3, 7, 4)],
                 glass if g else m[i % len(m)], "sheet")
        rod(a, y0, zf(y0) + 0.05, a, y1, zf(y1) + 0.05, 0.055, seam)
    if truss:
        for k in range(frames):
            x = x0 + 0.7 + (x1 - x0 - 1.4) * k / (frames - 1)
            hh = lambda y: 1.35 * (1 - 0.75 * (y - y0) / (y1 - y0))
            rod(x, y0 + 0.1, zf(y0) + 0.14, x, y1 - 0.1, zf(y1) + 0.14, 0.09, truss)
            rod(x, y0 + 0.1, zf(y0) + hh(y0), x, y1 - 0.1, zf(y1) + hh(y1), 0.09, truss)
            c = 6
            for i in range(c + 1):
                ya, yb = y0 + 0.1 + (y1 - y0 - 0.2) * i / c, y0 + 0.1 + (y1 - y0 - 0.2) * min(c, i + 1) / c
                rod(x, ya, zf(ya) + 0.14, x, ya, zf(ya) + hh(ya), 0.055, truss)
                if i < c:
                    rod(x, ya, zf(ya) + hh(ya), x, yb, zf(yb) + 0.14, 0.05, truss)
    return zf


def _goal(x, y, back, m):
    """A goal with its net, 5 m wide, the mouth at x, the net going back by `back`."""
    from kit import rod
    net = mat("#b4b8ae", tex="flat")
    for s in (-2.2, 2.2):
        rod(x, y + s, 0, x, y + s, 1.9, 0.11, m)
        rod(x, y + s, 1.9, x + back, y + s, 0, 0.035, net)
    rod(x, y - 2.2, 1.9, x, y + 2.2, 1.9, 0.11, m)
    for k in range(1, 8):
        c = y - 2.2 + 4.4 * k / 8
        rod(x, c, 1.9, x + back, c, 0, 0.02, net)


@gkind
def stadium_ground(v=1):
    """A red cinder running track and the pitch's markings over 2 x 2 tiles; v = 2 with paving round it. The grass is
    the landscape's (lots_spec.py mows it): nothing is drawn there."""
    z = 0.002
    tx0, ty0, tx1, ty1 = (5.5, 6.0, 26.5, 26.0) if v == 1 else (6.5, 7.0, 25.5, 25.0)
    r = (ty1 - ty0) / 2
    pitch = (tx0 + 2.2, ty0 + 2.0, tx1 - 2.2, ty1 - 2.0)
    xa, xb, cy = tx0 + r * 0.5, tx1 - r * 0.5, (ty0 + ty1) / 2           # the bends' centres
    if v == 2:
        _round_pitch(pitch, lambda x, y: -1.0 < x < 33.0 and -1.0 < y < 33.0, z, mat("#7c7c74", tex="panel"))
    _round_pitch(pitch, lambda x, y: math.hypot(x - min(max(x, xa), xb), y - cy) < r, z + 0.001, mat("#a85030", tex="roof"))
    _markings(*pitch, z)


def _round_pitch(pitch, inside, z, m, n=96):
    """A flat ring from the pitch's rim out to where inside(x, y) ends."""
    px0, py0, px1, py1 = pitch
    cx, cy = (px0 + px1) / 2, (py0 + py1) / 2
    verts = []
    for k in range(n):
        ux, uy = math.cos(2 * math.pi * (k + 0.5) / n), math.sin(2 * math.pi * (k + 0.5) / n)
        t = min((px1 - cx) / abs(ux), (py1 - cy) / abs(uy))
        lo, hi = t, 60.0
        for _ in range(40):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if inside(cx + ux * mid, cy + uy * mid) else (lo, mid)
        verts += [(cx + ux * t, cy + uy * t, z), (cx + ux * lo, cy + uy * lo, z)]
    for q in (0, 1):                                        # the corners of the pitch (and of the paving) exactly
        for sx in (px0, px1) if q == 0 else (-1.0, 33.0):
            for sy in (py0, py1) if q == 0 else (-1.0, 33.0):
                if q == 0 or inside(sx * 0.99 + 0.1, sy * 0.99 + 0.1):
                    k = min(range(n), key=lambda i: math.hypot(verts[2 * i + q][0] - sx, verts[2 * i + q][1] - sy))
                    verts[2 * k + q] = (sx, sy, z)
    kit.mesh(verts, [(2 * k, 2 * k + 1, (2 * k + 3) % (2 * n), (2 * k + 2) % (2 * n)) for k in range(n)], m, "ring")


def _markings(px0, py0, px1, py1, z):
    """White lines a full pixel wide at 1x: thinner ones came out as dots."""
    w = mat("#f0f0e8", tex="flat")
    t, h = 0.32, 0.003
    cx, cy = (px0 + px1) / 2, (py0 + py1) / 2

    def ring(x, y, r, a0=0.0, a1=360.0, n=40):
        v = []
        for k in range(n + 1):
            a = math.radians(a0 + (a1 - a0) * k / n)
            v += [(x + math.cos(a) * q, y + math.sin(a) * q, z + h) for q in (r - t / 2, r + t / 2)]
        kit.mesh(v, [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(n)], w, "ring")
    lines = [(px0, py0, px1, py0 + t), (px0, py1 - t, px1, py1), (px0, py0 + t, px0 + t, py1 - t), (px1 - t, py0 + t, px1, py1 - t),
             (cx + 0.3, py0 + t, cx + 0.3 + t, py1 - t)]        # beside the joint of the tiles, whose stairs would cut it up
    for a, s_ in ((px0, 1), (px1, -1)):
        for d, hw in ((3.0, 4.0),):                                      # the penalty area
            x0, x1 = sorted((a + s_ * t, a + s_ * d))
            lines += [(x0, cy - hw, x1, cy - hw + t), (x0, cy + hw - t, x1, cy + hw)]
            e = sorted((a + s_ * d, a + s_ * (d - t)))
            lines.append((e[0], cy - hw + t, e[1], cy + hw - t))
        ring(a + s_ * 2.0, cy, 1.75, -52 if s_ > 0 else 128, 52 if s_ > 0 else 232, 12)
        _goal(a, cy, -s_ * 1.1, w)
    for (a0, b0, a1, b1) in lines:
        box(a0, b0, z, a1, b1, z + h, w)
    ring(cx, cy, 2.5)
    box(cx + 0.2, cy + 0.2, z, cx + 0.75, cy + 0.75, z + h + 0.001, w)              # the spot: clear of the joint too


def _outer_wall(face, a, b, v0, v1, h, wall, trim, n, gates, plinth, gate_m, pier=None):
    """The back of a low stand as the street sees it: piers, a plinth and a coping, slatted gates between lamps,
    high ventilation slots in the closed bays. (a, b): along the wall; v0, v1: its depth, v1 outside."""
    x0, y0, x1, y1 = (v0, a, v1, b) if face == "x" else (a, v0, b, v1)
    box(x0, y0, 0, x1, y1, h, wall)
    p = lambda u0, u1, z0, z1, d0, d1, m: put(face, x0, y0, x1, y1, u0, u1, z0, z1, d0, d1, m)
    p(a, b, 0, 0.45, 0, 0.1, plinth)
    p(a, b, h - 0.3, h + 0.05, -0.35, 0.22, trim)
    p(a, b, h, h + 0.03, -(v1 - v0), -0.36, mat("#8a867c", tex="roof"))
    st = (b - a) / n
    dk = mat("#2c2a26", tex="flat")
    for i in range(n + 1):
        c = min(max(a + st * i, a + 0.25), b - 0.25)
        p(c - 0.25, c + 0.25, 0, h - 0.3, 0, 0.2, pier or trim)
    for i in range(n):
        c = a + st * (i + 0.5)
        if i in gates:
            p(c - 0.95, c + 0.95, 0, 2.15, 0, 0.05, dk)
            for k in range(8):
                u = c - 0.88 + 1.76 * k / 7
                p(u - 0.05, u + 0.05, 0.08, 2.05, 0.05, 0.11, gate_m)
            for z in (0.25, 1.1, 1.95):
                p(c - 0.92, c + 0.92, z - 0.05, z + 0.05, 0.05, 0.13, gate_m)
            p(c - 1.1, c + 1.1, 2.15, 2.35, 0, 0.5, trim)
        else:
            for k in (-0.55, 0.55):
                p(c + k - 0.35, c + k + 0.35, h - 0.95, h - 0.6, 0, 0.03, dk)
            p(c - 0.6, c + 0.6, 0.8, 1.55, 0, 0.05, mat(("#b8ab8c", "#8c3a30", "#c4bca4", "#3e5a78")[i % 4], tex="flat"))      # posters
            p(c - 0.45, c + 0.05, 0.95, 1.4, 0.05, 0.06, mat(("#8c3a30", "#d8d0b8", "#3e5a78", "#d8d0b8")[i % 4], tex="flat"))


def _diag_text(s, x, y, z, size, m, width):
    """Letters facing the viewer, centred on (x, y)."""
    before = set(bpy.data.objects)
    kit.text(s, 0, -width / 2, z, size, m, face="x", depth=0.08, width=width)
    _turned(before, x, y, 45)


def _scoreboard(y0, y1, z, rows, back, frame):
    """The scoreboard over the end stand, facing +X: a boarded back on a lattice, team names and figures."""
    from kit import rod
    for y in (y0 + 0.3, (y0 + y1) / 2, y1 - 0.3):
        rod(0.55, y, z - 1.8, 0.55, y, z + 2.6, 0.09, frame)
        rod(0.3, y, z - 1.8, 0.5, y, z + 1.6, 0.05, frame)
    box(0.65, y0, z, 0.85, y1, z + 2.6, back)
    fl = mat("#d8d2bc", tex="flat")
    for (a0, b0, a1, b1) in ((y0, z, y1, z + 0.12), (y0, z + 2.48, y1, z + 2.6), (y0, z, y0 + 0.12, z + 2.6), (y1 - 0.12, z, y1, z + 2.6)):
        box(0.85, a0, b0, 0.92, a1, b1, fl)
    for k, (name, n) in enumerate(rows):
        zz = z + 1.45 - k * 1.05
        kit.text(name, 0.86, y0 + 0.35, zz, 0.85, fl, face="x", depth=0.04, width=(y1 - y0) * 0.58)
        kit.text(n, 0.86, y1 - 1.0, zz, 0.95, mat("#d8a838", tex="flat"), face="x", depth=0.04, width=0.5)


@kind
def stadium(v=1, stage=3):
    """v=1: the old village stadium: brick-walled stands with wooden benches, a main stand under a tin roof on timber
    posts, a columned gate. v=2 (1958+): the city stadium: concrete stands, a steel roof hung under lattice girders,
    a scoreboard, floodlights on lattice masts. Only stands and masts here; the pitch is stadium_ground."""
    from kit import rod
    before = set(bpy.data.objects)
    rows = 6 if v == 1 else 10
    wall = mat("#a85c4c", tex="brick") if v == 1 else mat("#b4aea0", tex="panel")
    trim = mat("#d8d0bc", tex="plaster") if v == 1 else mat("#c8c2b4", tex="panel")
    seat = "#4e6e3c" if v == 1 else "#38629c"
    rise, deep = (0.45, 0.75) if v == 1 else (0.48, 0.75)
    pl = mat("#77736a", tex="panel")
    # main stand: along the upper-left edge (y = 0.5), facing +Y
    y_end, z_top = _tribune("y", 5.0, 27.0, 0.5, rows, deep, rise, 0.4, seat)
    box(5.0, 0.3, 0, 27.0, 0.5, z_top + 0.8, wall)
    for xx in (4.8, 27.0):                                              # the side walls step down with the rows
        for r in range(rows):
            box(xx, 0.3 if r == rows - 1 else 0.5 + (rows - r - 1) * deep, 0, xx + 0.2, 0.5 + (rows - r) * deep, 0.4 + (r + 1) * rise + 0.8, wall)
            box(xx - 0.03, 0.5 + (rows - r - 1) * deep, 0.4 + (r + 1) * rise + 0.8, xx + 0.23, 0.5 + (rows - r) * deep, 0.4 + (r + 1) * rise + 0.88, trim)
    rail = mat("#c8c4b4", tex="flat")
    for z in (0.55, 1.05):                                              # the barrier in front of the first row
        rod(5.2, y_end + 0.25, z, 26.8, y_end + 0.25, z, 0.045, rail)
    for k in range(12):
        rod(5.2 + 21.6 * k / 11, y_end + 0.25, 0, 5.2 + 21.6 * k / 11, y_end + 0.25, 1.05, 0.045, rail)
    if v == 1:
        wd = mat("#c4bca8", tex="wood")
        z = z_top + 2.5
        for xx in (6.6, 11.3, 16.0, 20.7, 25.4):
            box(xx - 0.12, y_end - 0.3, 0, xx + 0.12, y_end - 0.06, z - 0.2, wd)
            for s in (-1, 1):
                rod(xx, y_end - 0.18, z - 1.2, xx + s * 1.0, y_end - 0.18, z - 0.25, 0.07, wd)
            rod(xx, 0.6, z - 0.2, xx, y_end + 0.1, z - 0.2, 0.09, wd)
        roofs.roof(5.6, 0.4, 26.4, y_end + 0.2, z - 0.1, 1.5, cover="tin", paint="green", shape="gable", along="x", over=0.25, seed=79,
                   gable_m=mat("#b8a888", tex="wood"), fascia="#d8d0bc")
        kit.text("О СПОРТ, ТЫ — МИР!", 21.6, y_end + 0.5, z - 0.32, 0.6, mat("#8c2c24", tex="flat"), face="y", width=11.0, depth=0.05)
    else:
        sheet = [mat(c, rough=0.55, metal=0.3, tex="metal") for c in ("#8b8f8e", "#868a89", "#90948f")]
        steel = mat("#5f7484", rough=0.5, metal=0.3, tex="flat")
        z = z_top + 3.0
        zf = _stand_roof(5.0, 27.0, 0.1, y_end + 0.7, z, 1.1, sheet, mat("#6a6e6e", tex="flat"), glass=mat("#b4bfbd", rough=0.4, tex="flat"), truss=steel)
        for k in range(5):
            xx = 5.7 + 20.6 * k / 4
            for d in (0.2, 0.75):
                rod(xx, d, z_top - 0.5, xx, d, z + 0.1, 0.1, steel)
            rod(xx, 0.75, z_top + 0.5, xx, 4.6, zf(4.6) - 0.1, 0.08, steel)
        y1 = y_end + 0.7
        box(5.0, y1, zf(y1) - 0.55, 27.0, y1 + 0.08, zf(y1) + 0.12, mat("#c8c2b0", tex="flat"))                 # fascia with the club's name
        kit.text("ДИНАМО", 20.6, y1 + 0.08, zf(y1) - 0.45, 0.62, mat("#2c5490", tex="flat"), face="y", width=9.2, depth=0.05)
        # press box
        box(12.6, 0.5, z_top - 0.3, 19.4, 2.2, z_top + 2.0, mat("#c4bca8", tex="panel"))
        box(12.4, 0.4, z_top + 2.0, 19.6, 2.5, z_top + 2.15, pl)
        ribbon("y", 12.6, 0.5, 19.4, 2.2, z_top + 0.55, 1.1, glz(GLASS), mull_pitch=1.1)
    # stand along the upper-right edge (x = 0.5), facing +X, with the scoreboard over it
    rows2 = rows - 2 if v == 1 else rows - 3
    x_end, z2 = _tribune("x", 6.5, 25.5, 0.5, rows2, deep, rise, 0.4, seat)
    box(0.3, 6.5, 0, 0.5, 25.5, z2 + 0.6, wall)
    box(0.26, 6.5, z2 + 0.6, 0.54, 25.5, z2 + 0.72, trim)
    if v == 1:
        _scoreboard(13.4, 18.6, z2 + 0.9, (("ХОЗЯЕВА", "2"), ("ГОСТИ", "1")), mat("#33463a", tex="wood"), mat("#6c5c48", tex="wood"))
    else:
        _scoreboard(12.2, 19.8, z2 + 1.1, (("ДИНАМО", "3"), ("ШАХТЁР", "2")), mat("#26302e", tex="metal"), mat("#5f7484", metal=0.3, tex="flat"))
    # low stands along the front edges: we see their back walls with the gates
    h = 2.6 if v == 1 else 3.3
    gm = mat("#4e6e3c" if v == 1 else "#5f7484", tex="flat")
    for face, a, b in (("y", 5.0, 26.4), ("x", 6.5, 26.4)):
        _outer_wall(face, a, b, 29.6, 31.4, h, wall, trim, 6, (1, 4), pl, gm, pier=wall if v == 1 else None)
        seatm, conc = mat(seat, tex="wood"), mat("#a29e94", tex="panel")
        for r, d in enumerate((28.9, 28.2)):                            # two rows in front of the wall, their backs to us
            zz = h - 0.75 - r * 0.45
            q = (lambda u0, d0, z0, u1, d1, z1, m: box(u0, d0, z0, u1, d1, z1, m)) if face == "y" else \
                (lambda u0, d0, z0, u1, d1, z1, m: box(d0, u0, z0, d1, u1, z1, m))
            q(a, d, 0, b, d + 0.7, zz, conc)
            q(a + 0.4, d + 0.12, zz + 0.2, b - 0.4, d + 0.5, zz + 0.32, seatm)
    # the gate at the front corner
    red = mat("#c40000", tex="flat")
    if v == 1:
        for (cx, cy) in ((27.5, 30.5), (30.5, 27.5), (28.6, 31.6), (31.6, 28.6)):
            box(cx - 0.45, cy - 0.45, 0, cx + 0.45, cy + 0.45, 0.35, pl)
            cyl(cx, cy, 0.35, 4.1, 0.34, mat(TRIM), n=12, r1=0.28)
            box(cx - 0.42, cy - 0.42, 4.1, cx + 0.42, cy + 0.42, 4.35, mat(TRIM))
        cream = mat("#dccfae", tex="plaster")
        prism([(26.9, 30.0), (30.0, 26.9), (32.0, 28.9), (28.9, 32.0)], 4.35, 5.35, cream)
        prism([(26.7, 29.9), (29.9, 26.7), (32.05, 28.85), (28.85, 32.05)], 5.35, 5.6, mat(TRIM))
        _diag_text("СТАДИОН", 30.47, 30.47, 4.55, 0.75, mat("#8c2c24", tex="flat"), 3.6)
        g = set(bpy.data.objects)                                       # a low pediment, seen from the front
        kit.mesh([(d, u, z) for d in (-0.35, 0.35) for (u, z) in ((-2.3, 5.6), (2.3, 5.6), (0, 6.75))],
                 [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], cream, "pediment")
        _turned(g, 29.9, 29.9, 45)
        from models.monuments import star
        star(30.2, 30.2, 6.0, 0.36, red, depth=0.08)
        box(29.55, 29.55, 6.5, 29.65, 29.65, 9.2, mat("#d8d8d8"))
        box(29.57, 29.65, 8.0, 29.63, 31.2, 9.1, red)
    else:
        # two ticket pylons with a sign between them, flags of the sports societies
        st = mat("#c8c0ac", tex="plaster")
        for (cx, cy) in ((27.7, 30.7), (30.7, 27.7)):
            box(cx - 0.8, cy - 0.8, 0, cx + 0.8, cy + 0.8, 0.4, pl)
            box(cx - 0.7, cy - 0.7, 0.4, cx + 0.7, cy + 0.7, 4.6, st)
            box(cx - 0.85, cy - 0.85, 4.6, cx + 0.85, cy + 0.85, 4.9, trim)
            for f in ("x", "y"):
                put(f, cx - 0.7, cy - 0.7, cx + 0.7, cy + 0.7, (cy if f == "x" else cx) - 0.4, (cy if f == "x" else cx) + 0.4, 1.2, 2.2, 0, 0.05, glz(GLASS))
                put(f, cx - 0.7, cy - 0.7, cx + 0.7, cy + 0.7, (cy if f == "x" else cx) - 0.5, (cy if f == "x" else cx) + 0.5, 2.3, 2.6, 0, 0.3, trim)
        g = set(bpy.data.objects)
        box(-0.15, -3.0, 4.9, 0.15, 3.0, 6.0, mat("#2c5490", tex="flat"))
        _turned(g, 29.2, 29.2, 45)
        _diag_text("СТАДИОН", 29.32, 29.32, 5.1, 0.85, mat("#e4dfcc", tex="flat"), 5.0)
        for k, c in enumerate(("#2c5490", "#c40000", "#e0dcc8")):
            x = 8.0 + k * 1.4
            box(x, 30.4, 3.3, x + 0.08, 30.48, 6.6, mat("#d8d8d8"))
            box(x + 0.01, 30.48, 5.5, x + 0.07, 31.7, 6.5, mat(c, tex="flat"))
        # no fourth mast in the front corner: it would stand before the pitch
        for (mx, my, f) in ((2.4, 2.4, 45), (2.4, 29.0, -45), (29.0, 2.4, 135)):
            _mast(mx, my, 13.5, f)


# ---------------------------------------------------------------- department store (2 x 2 tiles)

@gkind
def mall_ground(stage=3):
    """Paving for the Univermag: a forecourt with flower beds on the front tile; foundations
    while it is built."""
    A, B = -1.0, 33.0
    z = 0.002
    if stage < 3:
        box(A, A, 0, B, B, z, mat(DIRT, tex="roof"))
        m = mat(RAW, tex="panel")
        # strip footings of the two wings, the pads for the fins, the slab poured so far, stacked slabs
        for (a0, b0, a1, b1) in ((1.5, 1.5, 2.0, 30.4), (13.7, 14.3, 14.2, 30.4), (2.0, 1.5, 24.0, 2.0), (23.5, 2.0, 24.0, 14.2),
                                 (2.0, 29.9, 13.7, 30.4), (14.3, 13.7, 23.5, 14.2), (7.6, 14.3, 8.1, 29.9)):
            box(a0, b0, 0, a1, b1, 0.8, m)
        for k in range(8):
            y = 16.6 + k * 1.95
            box(14.4, y - 0.35, 0, 15.2, y + 0.35, 0.5, mat("#a8a498", tex="panel"))
        box(2.3, 2.3, 0, 13.4, 13.4, 0.3, mat("#7c7468", tex="panel"))
        for (sx, sy) in ((20.0, 19.0), (20.0, 22.5), (25.0, 19.5)):
            for k in range(3):
                box(sx, sy, 0.1 + k * 0.28, sx + 3.0, sy + 1.4, 0.3 + k * 0.28, mat("#b8b4a8", tex="panel"))
        return
    box(A, A, 0, B, B, z, mat(PAVE, tex="panel"))
    for i in range(1, 17):
        c = i * 2.0
        box(c - 0.03, A, z, c + 0.03, B, z + 0.0005, mat("#74746c", tex="flat"))
        box(A, c - 0.03, z, B, c + 0.03, z + 0.0005, mat("#74746c", tex="flat"))
    # the steps and the landing before the main entrance, darker paving leading to them
    for k in range(3):
        box(15.0, 20.0 - k * 0.35, 0, 16.6 + k * 0.45, 26.4 + k * 0.35, 0.36 - 0.12 * k, mat(("#b0aca0", "#a4a094", "#98948a")[k], tex="panel"))
    box(17.6, 21.6, z, 31.0, 24.8, z + 0.001, mat("#7a7870", tex="panel"))
    # forecourt: flower beds with red flowers and a ring of benches around a round bed
    for (bx, by) in ((21.0, 18.9), (26.0, 18.9), (21.0, 28.2)):
        box(bx - 1.6, by - 1.6, 0, bx + 1.6, by + 1.6, 0.35, mat("#b8b8b0"))
        box(bx - 1.4, by - 1.4, 0.35, bx + 1.4, by + 1.4, 0.4, mat("#5a5238", tex="roof"))
        rnd = random.Random(int(bx * 10 + by))
        for k in range(10):
            fx, fy = bx - 1.2 + rnd.random() * 2.4, by - 1.2 + rnd.random() * 2.4
            box(fx - 0.15, fy - 0.15, 0.4, fx + 0.15, fy + 0.15, 0.5, mat("#c43c30", tex="flat"))
    cyl(26.6, 28.0, 0, 0.4, 2.0, mat("#b8b8b0"), n=20)
    cyl(26.6, 28.0, 0.4, 0.45, 1.8, mat("#5a5238", tex="roof"), n=20)
    for (bx, by) in ((23.4, 26.0), (28.8, 21.0), (23.4, 20.9)):                    # benches
        box(bx - 0.8, by - 0.2, 0.3, bx + 0.8, by + 0.2, 0.42, mat("#7c5438", tex="wood"))
        for dx in (-0.6, 0.6):
            box(bx + dx - 0.1, by - 0.18, 0, bx + dx + 0.1, by + 0.18, 0.3, mat("#8c8a84"))
    for k in range(6):
        ang = 2 * math.pi * k / 6 + 0.3
        fx, fy = 26.6 + 1.1 * math.cos(ang), 28.0 + 1.1 * math.sin(ang)
        box(fx - 0.2, fy - 0.2, 0.45, fx + 0.2, fy + 0.2, 0.55, mat("#e8b030", tex="flat"))


def motif_fabrics(s, t):
    """The department store's panel: bolts of cloth unrolling in waves under a stylised sun, a snowflake and a
    flower (goods for all seasons), in calm sixties colours."""
    wave = 0.10 * math.sin(s * 7.5) + 0.04 * math.sin(s * 15 + 1)
    for lo, hi, c in ((0.06, 0.2, "#c8b48c"), (0.2, 0.25, "#e4dcc8"), (0.25, 0.4, "#a8583c"), (0.4, 0.45, "#e4dcc8"),
                      (0.45, 0.58, "#c89838")):
        if lo + wave < t < hi + wave:
            return c
    r = math.hypot((s - 0.17) * 3.0, t - 0.8)
    if r < 0.09:
        return "#d8a040"
    if r < 0.17 and math.cos(math.atan2(t - 0.8, (s - 0.17) * 3.0) * 8) > 0.2:
        return "#c89838"
    dx, dy = (s - 0.52) * 3.0, t - 0.82
    r = math.hypot(dx, dy)
    if r < 0.15 and (abs(math.sin(math.atan2(dy, dx) * 3)) < 0.35 or r < 0.03):
        return "#dcdcd4"
    dx, dy = (s - 0.84) * 3.0, t - 0.82
    r = math.hypot(dx, dy)
    if r < 0.045:
        return "#d8a040"
    if r < 0.085 + 0.05 * abs(math.cos(math.atan2(dy, dx) * 2.5)):
        return "#b0583c"
    return "#3c6470" if t > 0.3 else "#34545e"


def _lantern(x0, y0, x1, y1, z, h=1.0, pitch=1.1):
    """A glazed roof lantern (зенитный фонарь) with its ridge along y: a curb, sloped panes in steel bars, the odd
    pane tarred over."""
    box(x0, y0, z, x1, y1, z + 0.35, mat("#8c8a84", tex="panel"))
    xm, ms = (x0 + x1) / 2, mat("#5c605e", rough=0.6, metal=0.4, tex="metal")
    za, zb = z + 0.36, z + h
    n = max(2, round((y1 - y0) / pitch))
    for s, xe in ((-1, x0 + 0.1), (1, x1 - 0.1)):
        for i in range(n):
            a, b = y0 + 0.1 + (y1 - y0 - 0.2) * i / n, y0 + 0.1 + (y1 - y0 - 0.2) * (i + 1) / n
            m = mat("#4a4a44", tex="metal") if (i * 5 + s) % 13 == 3 else mat(("#5c6c78", "#667682", "#546470")[(i * 2 + (s > 0)) % 3],
                                                                         rough=0.25, tex="flat")
            v = [(xe, a + 0.04, za), (xe, b - 0.04, za), (xm + s * 0.04, b - 0.04, zb), (xm + s * 0.04, a + 0.04, zb)]
            kit.mesh(v, [(0, 1, 2, 3) if s > 0 else (3, 2, 1, 0)], m, "pane")
        for i in range(n + 1):
            y = y0 + 0.1 + (y1 - y0 - 0.2) * i / n
            kit.rod(xe, y, za, xm, y, zb, 0.05, ms)
    box(xm - 0.07, y0 + 0.1, zb - 0.05, xm + 0.07, y1 - 0.1, zb + 0.06, ms)
    for y, s in ((y0 + 0.1, -1), (y1 - 0.1, 1)):                                   # glazed gables
        kit.mesh([(x0 + 0.1, y, za), (x1 - 0.1, y, za), (xm, y, zb)], [(2, 1, 0) if s > 0 else (0, 1, 2)],
                 mat("#4c5a66", rough=0.25, tex="flat"), "pane")


def _air_plant(x0, y0, x1, y1, z, h=1.7):
    """A rooftop ventilation chamber: sheet-metal box with louvres on both visible faces, a duct and a cowl."""
    m, d = mat("#8c908c", rough=0.6, metal=0.3, tex="metal"), mat("#34383a", tex="flat")
    box(x0, y0, z, x1, y1, z + h, m)
    for face, a, b in (("x", y0, y1), ("y", x0, x1)):
        put(face, x0, y0, x1, y1, a + 0.25, b - 0.25, z + 0.4, z + h - 0.25, 0, 0.03, d)
        for k in range(5):
            zz = z + 0.48 + k * (h - 0.75) / 5
            put(face, x0, y0, x1, y1, a + 0.25, b - 0.25, zz, zz + 0.08, 0.03, 0.09, mat("#a0a4a0", tex="flat"))
    box(x0 - 0.08, y0 - 0.08, z + h, x1 + 0.08, y1 + 0.08, z + h + 0.1, mat("#5c5e5a", tex="metal"))
    cyl(x0 + 0.7, y0 + 0.7, z + h + 0.1, z + h + 0.8, 0.28, m, n=10)
    cyl(x0 + 0.7, y0 + 0.7, z + h + 0.8, z + h + 1.05, 0.5, d, n=10, r1=0.15)


@kind
def univermag(stage=3):
    """Late-Soviet department store (about 1975-83) over three tiles round a forecourt on the front tile.
    The main hall (tiles (0,0), (0,1)): three floors of glass between tall concrete fins under a deep attic that
    carries the one sign, the entrance under a canopy. The low wing (tile (1,0)): shop windows, a smalt mosaic
    above them; beside it the delivery yard with its loading dock. Every part stays inside its own tile: anything
    over the forecourt tile would be cut off."""
    CONC, CONC2, PALE = "#ccc6b8", "#b4aea0", "#d8d2c4"
    fin, attic = mat(CONC, tex="panel"), mat("#b87858", tex="panel")      # attic and canopies: terracotta tiles
    ax0, ay0, ax1, ay1 = 1.5, 1.5, 14.2, 30.4                 # main hall
    P, F1, F2, ZT, TOP = 0.5, 4.1, 6.7, 9.3, 11.0             # plinth, floors, underside and top of the attic
    box(ax0 - 0.2, ay0 - 0.2, 0, ax1 + 0.95, ay1 + 0.95, P, mat("#7c7870", tex="panel"))
    box(ax0, ay0, P, ax1, ay1, ZT, mat("#33373c", tex="flat"))
    g, gs = glz("#4c6076"), glz("#5c7088")
    mull, sp = mat("#a4a69e", tex="flat"), mat("#4c8494", tex="flat")
    ENT = (19.9, 26.3)                                       # the entrance bay (y)
    for face, a, b in (("x", ay0, ay1), ("y", ax0, ax1)):
        n = round((b - a) / 2.05)
        st = (b - a) / n
        for i in range(n):
            u0, u1 = a + st * i, a + st * (i + 1)
            if face == "x" and u1 < 14.0:
                continue                                     # behind the low wing
            um = (u0 + u1) / 2
            for lo, hi, gg in ((P + 0.35, F1 - 0.5, gs), (F1 + 0.1, F2 - 0.35, g), (F2 + 0.1, ZT - 0.05, g)):
                if face == "x" and lo < 1 and ENT[0] - 0.2 < um < ENT[1] + 0.2:
                    continue
                for (p, q) in ((u0, um), (um, u1)):          # two panes per bay and floor
                    put(face, ax0, ay0, ax1, ay1, p + 0.04, q - 0.04, lo, hi, 0, 0.06, gg)
                put(face, ax0, ay0, ax1, ay1, um - 0.04, um + 0.04, lo, hi, 0, 0.1, mull)
                put(face, ax0, ay0, ax1, ay1, u0, u1, lo + (hi - lo) * 0.7, lo + (hi - lo) * 0.7 + 0.07, 0, 0.09, mull)
            for z0, z1 in ((F1 - 0.45, F1 + 0.05), (F2 - 0.3, F2 + 0.05)):                 # spandrels at the floors
                put(face, ax0, ay0, ax1, ay1, u0, u1, z0, z1, 0, 0.12, sp)
        for i in range(n + 1):                               # the fins
            u = min(max(a + st * i, a + 0.15), b - 0.15)
            if face == "x" and u < 14.4:
                continue
            z0 = F1 - 0.05 if face == "x" and ENT[0] < u < ENT[1] else P
            put(face, ax0, ay0, ax1, ay1, u - 0.15, u + 0.15, z0, ZT, 0.0, 0.85, fin)
    box(ax1, ay1, P, ax1 + 0.85, ay1 + 0.85, ZT, fin)       # corner pier: closes the gap between the last fins
    put("x", ax0, ay0, ax1, ay1, ay0, 14.05, P, ZT, 0.0, 0.1, mat(CONC2, tex="panel"))        # blank wall over the wing
    for k in range(6):
        u = 2.3 + k * 1.95
        put("x", ax0, ay0, ax1, ay1, u, u + 1.3, 7.75, 8.75, 0.1, 0.16, g)
        put("x", ax0, ay0, ax1, ay1, u + 0.61, u + 0.69, 7.75, 8.75, 0.16, 0.2, mull)
    # vitrines: goods and posters behind the ground-floor glass
    for k, (u, c) in enumerate(((16.0, "#a85c48"), (18.4, "#c8a050"), (27.6, "#4c7c84"), (29.4, "#b88870"))):
        put("x", ax0, ay0, ax1, ay1, u - 0.35, u + 0.35, P + 0.45, P + 1.9 + 0.2 * (k % 2), 0.065, 0.075, mat(c, tex="flat"))
    # the attic: a deep ribbed band on the fins; the sign, once, in the middle of the forecourt side
    box(ax0 - 0.1, ay0 - 0.1, ZT, ax1 + 1.0, ay1 + 1.0, TOP - 0.35, attic)
    for face, a, b in (("x", 14.6, ay1 + 1.0), ("y", ax0, ax1 + 1.0)):
        w = ax1 + 1.0 if face == "x" else ay1 + 1.0
        n = round((b - a) / 0.5)
        for i in range(1, n):
            u = a + (b - a) * i / n
            if face == "x" and 17.0 < u < 29.6:
                continue
            put(face, 0, 0, w, w, u - 0.06, u + 0.06, ZT + 0.12, TOP - 0.45, 0, 0.06, mat(CONC2, tex="flat"))
        put(face, 0, 0, w, w, a, b, ZT, ZT + 0.12, 0, 0.08, mat(CONC2, tex="panel"))
    put("x", 0, 0, ax1 + 1.0, 32, 17.0, 29.6, ZT + 0.12, TOP - 0.4, 0, 0.05, mat("#a83026", tex="flat"))        # sign board
    kit.text("УНИВЕРМАГ", ax1 + 1.05, 17.7, ZT + 0.22, 1.32, mat("#ece4d0", tex="flat"), face="x", width=11.2, depth=0.12)
    cap(ax0 - 0.1, ay0 - 0.1, ax1 + 1.0, ay1 + 1.0, TOP - 0.35, h=0.4, m_wall=attic)
    # entrance: doors in a light frame, a warm hall behind, a canopy on two brackets
    e0, e1 = ENT
    put("x", ax0, ay0, ax1, ay1, e0, e1, P, F1 - 0.5, 0.0, 0.08, mat("#8c8470", emit=0.12, tex="flat"))
    for k in range(6):
        u0 = e0 + 0.1 + (e1 - e0 - 0.2) * k / 6
        u1 = e0 + 0.1 + (e1 - e0 - 0.2) * (k + 1) / 6
        put("x", ax0, ay0, ax1, ay1, u0 + 0.1, u1 - 0.1, P + 0.12, P + 2.2, 0.08, 0.12, gs)
        put("x", ax0, ay0, ax1, ay1, u0 + 0.1, u1 - 0.1, P + 2.35, F1 - 0.6, 0.08, 0.12, gs)
        put("x", ax0, ay0, ax1, ay1, u0 - 0.05, u0 + 0.05, P, F1 - 0.5, 0.08, 0.17, mull)
        put("x", ax0, ay0, ax1, ay1, u1 - 0.28, u1 - 0.22, P + 0.9, P + 1.5, 0.12, 0.17, mull)     # handles
    put("x", ax0, ay0, ax1, ay1, e0 - 0.4, e1 + 0.4, F1 - 0.5, F1 - 0.15, 0.0, 1.72, attic)
    put("x", ax0, ay0, ax1, ay1, e0 - 0.35, e1 + 0.35, F1 - 0.15, F1 - 0.1, 0.13, 1.67, mat(PATCH, tex="roof"))
    put("x", ax0, ay0, ax1, ay1, e0 - 0.42, e1 + 0.42, F1 - 0.42, F1 - 0.24, 1.72, 1.75, mat("#a83026", tex="flat"))
    # roof of the main hall: lanterns over the sales floors, plant rooms, stacks
    zr = tar_roof(ax0 + 0.2, ay0 + 0.2, ax1 + 0.7, ay1 + 0.7, TOP - 0.35, seed=31, gravel=False)
    for (y0, y1) in ((9.0, 15.0), (17.0, 22.4), (23.6, 29.0)):
        _lantern(3.6, y0, 6.2, y1, zr)
        _lantern(9.4, y0, 12.0, y1, zr)
    roofs.machine_room(8.6, 2.6, 12.2, 6.4, zr, 2.3, mat(CONC2, tex="panel"), seed=33)
    _air_plant(3.2, 3.0, 5.8, 6.6, zr)
    for (vx, vy) in ((7.8, 11.0), (7.8, 19.0), (7.8, 26.6), (13.6, 8.0)):
        roofs.vent_stack(vx, vy, zr, h=0.7, w=0.6, brick=False)
    roofs.roof_hatch(7.8, 14.6, zr)
    roofs.drain(7.8, 22.9, zr)
    # ---- the low wing
    bx0, by0, bx1, by1, BT = 15.3, 1.5, 24.0, 14.2, 6.8
    wall = mat(CONC, tex="panel")
    box(ax1 + 0.96, by0, 0, bx1, by1, P, mat("#7c7870", tex="panel"))
    box(ax1 + 0.96, by0, P, bx1, by1, BT, wall)
    n = 4
    for i in range(n):                                      # shop windows under a canopy strip
        u0, u1 = 15.9 + (bx1 - 0.4 - 15.9) * i / n, 15.9 + (bx1 - 0.4 - 15.9) * (i + 1) / n
        put("y", bx0, by0, bx1, by1, u0 + 0.1, u1 - 0.1, P + 0.35, 3.2, 0, 0.05, mat("#33373c", tex="flat"))
        for (p, q) in ((u0 + 0.14, (u0 + u1) / 2 - 0.03), ((u0 + u1) / 2 + 0.03, u1 - 0.14)):
            put("y", bx0, by0, bx1, by1, p, q, P + 0.4, 3.15, 0.05, 0.1, gs)
        c = ("#c8a050", "#4c7c84", "#a85c48", "#8c9c70")[i]
        put("y", bx0, by0, bx1, by1, u0 + 0.45, u0 + 1.0, P + 0.5, P + 1.7, 0.1, 0.11, mat(c, tex="flat"))
    put("y", bx0, by0, bx1, by1, 15.3, bx1 + 0.1, 3.3, 3.5, 0, 1.2, attic)
    put("y", bx0, by0, bx1, by1, 15.35, bx1 + 0.05, 3.5, 3.54, 0.05, 1.15, mat(PATCH, tex="roof"))
    mosaic("y", bx1, by1, bx1 - 0.5, 16.3, 3.85, 6.45, motif_fabrics, cell=0.17, d=0.06, seed=6)
    cap(ax1 + 0.96, by0, bx1, by1, BT, h=0.5, m_wall=wall)
    zb = tar_roof(ax1 + 1.2, by0 + 0.3, bx1 - 0.3, by1 - 0.3, BT, seed=35)
    for (x, y) in ((17.6, 4.0), (17.6, 7.4), (17.6, 10.8), (20.4, 7.4), (20.4, 10.8)):     # dome lights
        box(x - 0.85, y - 0.85, zb, x + 0.85, y + 0.85, zb + 0.3, mat("#8c8a84", tex="panel"))
        hip(x - 0.75, y - 0.75, x + 0.75, y + 0.75, zb + 0.3, 0.5, mat("#667682", rough=0.25, tex="flat"), over=0.0)
    _air_plant(20.6, 2.6, 23.0, 5.0, zb, h=1.4)
    roofs.vent_stack(22.8, 8.8, zb, h=0.7, w=0.6, brick=False)
    # ---- the delivery yard
    from models import industry_vehicles as iv
    box(bx1, 0.5, 0, 31.6, 14.9, 0.03, mat(ASPHALT, tex="roof"))
    box(bx1, 2.4, 0, bx1 + 1.3, 13.0, 1.1, mat(CONC2, tex="panel"))                       # dock
    box(bx1 + 1.3, 2.4, 0.75, bx1 + 1.36, 13.0, 1.08, mat("#b89038", tex="flat"))
    for k, u in enumerate((3.4, 6.7, 10.0)):                                              # roller doors
        put("x", bx0, by0, bx1, by1, u, u + 2.4, 1.1, 3.7, 0, 0.05, mat("#4c5a50", tex="metal"))
        for j in range(8):
            put("x", bx0, by0, bx1, by1, u + 0.05, u + 2.35, 1.2 + j * 0.31, 1.26 + j * 0.31, 0.05, 0.08, mat("#647064", tex="flat"))
    box(bx1, 2.2, 4.1, bx1 + 2.2, 13.2, 4.3, attic)                                        # canopy
    box(bx1 + 0.05, 2.25, 4.3, bx1 + 2.15, 13.15, 4.34, mat(PATCH, tex="roof"))
    put("x", bx0, by0, bx1, by1, 5.2, 10.4, 4.75, 5.6, 0, 0.08, mat("#3c5468", tex="flat"))
    sign_text("x", bx0, by0, bx1, by1, 5.2, 10.4, 4.75, 0.85, "ПРИЁМ ТОВАРА", d=0.08, fill=0.92)
    iv.put(iv.lorry, 28.7, 4.6, 0.03, heading=0.0, scale=0.92, cab="gaz53", body="box", col="#5c7484")
    for (x, y, w, h, c) in ((24.6, 10.6, 0.8, 0.8, "#8c6c44"), (24.55, 11.7, 0.7, 0.55, "#7c6040"), (24.7, 7.4, 0.6, 0.6, "#94744c")):
        box(x - w / 2 + 0.05, y - w / 2, 1.1, x + w / 2 + 0.05, y + w / 2, 1.1 + h, mat(c, tex="wood"))
    for k in range(3):                                                                     # empties on the ground
        box(27.0 + k * 1.1, 12.2, 0.03, 27.9 + k * 1.1, 13.2, 0.65 + 0.45 * (k % 2), mat(("#8c6c44", "#7c6040", "#94744c")[k], tex="wood"))
    # a concrete slab fence round the yard, its gate open to the street
    pf = [mat(c, tex="panel") for c in ("#a09c90", "#969286", "#a8a498")]
    for i in range(3):
        u0 = 24.2 + i * 2.45
        box(u0 + 0.05, 14.94, 0, u0 + 2.38, 15.06, 1.9, pf[i])
        for r in range(2):
            box(u0 + 0.3, 15.06, 0.3 + r * 0.8, u0 + 2.12, 15.1, 0.85 + r * 0.8, pf[(i + 1) % 3])
        box(u0 - 0.08, 14.9, 0, u0 + 0.045, 15.12, 2.0, mat("#7c786e", tex="panel"))
    for i in range(2):
        v0 = 9.9 + i * 2.5
        box(31.5, v0 + 0.05, 0, 31.62, v0 + 2.42, 1.9, pf[i])
        for r in range(2):
            box(31.62, v0 + 0.3, 0.3 + r * 0.8, 31.66, v0 + 2.12, 0.85 + r * 0.8, pf[(i + 1) % 3])
        box(31.46, v0 - 0.08, 0, 31.68, v0 + 0.045, 2.0, mat("#7c786e", tex="panel"))
    box(29.0, 9.62, 0.15, 31.4, 9.7, 1.8, mat("#4c6478", tex="metal"))                     # the open leaf
