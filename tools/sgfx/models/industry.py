"""Soviet industries (temperate): build(kind=..., stage=0..3, part=(px, py), dx=, dy=, **options).

Models are built in tile coordinates (metres, (0, 0) = north corner of the tile, or of the first tile
of a multi-tile structure). OpenTTD draws an industry tile as a ground sprite plus a building
sprite whose origin is the tile point (dx, dy) of its bounding box (table/industry_land.h), so the
model is moved by -(dx, dy) before rendering.

Construction stages 0..2 are made from the finished model (build() does it unless the kind takes
`stage` itself): 0 = a foundation slab with rebar, 1 = the lower third in raw concrete with
scaffolding, 2 = the shell up to three quarters, raw, scaffolded, with a crane.

Ground kinds (registered with @gkind) are flat tiles that exactly cover the 64 x 31 diamond
(palettize them with alpha=200).
"""
import inspect
import math
import os
import bmesh
import bpy
from mathutils import Vector
import kit
from kit import box, cyl, cone, gable, mat, text, rod, limb, ball, mesh
from models.town import _clip, _shift, G0, G1
from models.bld import crane

TILE = kit.TILE
KINDS, GROUNDS = {}, set()
NOCLIP = set()          # kinds that build only the tile given by part themselves (heightfields)

# palette: natural colours, kit.grade() greys them
CONC = "#a4a29c"          # weathered concrete
CONC_D = "#7c7a74"
RAW = "#949490"
SILICATE = "#c4bcac"       # white silicate brick
BRICK = "#8c4c3c"
RUST = "#7c4c30"
RUST_D = "#5c3828"
STEEL = "#6c6c68"
STEEL_D = "#3c3c3c"
ROOF = "#5c5c58"
SHIFER = "#9c9c94"        # asbestos-cement sheets
GLASS = "#40405c"
DIRT = "#6c5434"
COAL = "#262626"
RED = "#b0302c"
WHITE = "#e0dcd4"
YELLOW = "#d8b030"
CC = "#ff00ff"            # industry colour (job needs cc=True)


def kind(f):
    KINDS[f.__name__] = f
    return f


def gkind(f):
    GROUNDS.add(f.__name__)
    return kind(f)


def _objs(before):
    return [o for o in bpy.data.objects if o not in before and o.type == "MESH"]


def bake(objs):
    """Apply object transforms to the mesh data (limb()/rod() place their meshes with matrix_world),
    so clipping and shifting, which work on vertex coordinates, see the real positions."""
    from mathutils import Matrix
    for o in objs:
        if o.matrix_world != Matrix.Identity(4):
            o.data.transform(o.matrix_world)
            o.matrix_world = Matrix.Identity(4)


# Industries have no owner: OpenTTD would recolour a company-colour mask with the industry's random
# colour (neon stripes). Only company-owned kinds (HQ, airports, docks, ship depots) keep CC; in all
# others the magenta parts are repainted in a fixed dull paint after building (decc).
CC_MODULES = ("models.industry_objects", "models.hq", "models.industry_airport")
PAINT = {"steel_works": "#944e30", "bf_unit": "#944e30"}   # rust brown saturated enough to stay brown in 8bpp
PAINT_DEFAULT = "#55646e"            # faded blue-grey factory paint


def _is_cc(m):
    if not m or not m.use_nodes:
        return False
    for n in m.node_tree.nodes:
        if n.type == "RGB":
            r, g, b, _ = n.outputs[0].default_value
            return g < 0.02 and r > 0.3 and b > 0.3
    return False


def decc(before, kind_name, module=None):
    """Repaint company-colour magenta in the meshes made since `before` unless the kind is company-owned."""
    if module in CC_MODULES:
        return
    paint = PAINT.get(kind_name, PAINT_DEFAULT)
    for o in bpy.data.objects:
        if o in before or o.type != "MESH":
            continue
        for i, m in enumerate(o.data.materials):
            if _is_cc(m):
                bs = m.node_tree.nodes["Principled BSDF"]
                tex = kit._tex_of.get(m.name, "plain")
                o.data.materials[i] = mat(paint, rough=round(bs.inputs["Roughness"].default_value, 3),
                                          metal=round(bs.inputs["Metallic"].default_value, 3),
                                          tex="metal" if tex == "flat" else tex)


def decoplanar(objs, step=0.0002, max_faces=120, min_area=2e-4):
    """Move apart the faces of different meshes that lie in the same plane and overlap.

    Two such faces hide the light from each other: Cycles starts the shadow and occlusion rays of one ON the
    other, so the overlap shades pure black (parapet corners, bund walls, signs over window glass). The larger
    face stays where it is; every smaller one goes a tiny step (well under a pixel) further out, so details
    (a sign on a wall) also end up on top of what they are fixed to. Only faces the camera can see are looked
    at. The step is smaller than the 0.0005 m between ground decals, so those keep their order."""
    planes = {}
    for o in objs:
        me = o.data
        if not me.polygons or len(me.polygons) > max_faces or o.name.startswith(("pit", "water")):
            continue
        mid = sum((v.co for v in me.vertices), Vector()) / len(me.vertices)
        for p in me.polygons:
            n = p.normal
            if n.dot(p.center - mid) < -1e-4:                                    # beam() winds its faces inwards
                n = -n
            if n.x + n.y + n.z * 0.8165 < 1e-3 or p.area < min_area:          # faces away from the camera
                continue
            vs = [me.vertices[i].co for i in p.vertices]
            d = n.dot(vs[0])
            ax = max(range(3), key=lambda k: abs(n[k]))
            u, w = [k for k in range(3) if k != ax]
            r = (min(v[u] for v in vs), min(v[w] for v in vs), max(v[u] for v in vs), max(v[w] for v in vs))
            key = (round(n.x, 3), round(n.y, 3), round(n.z, 3))
            planes.setdefault(key, []).append((d, p.area, o, p.index, r, n.copy()))
    moves = []
    for faces in planes.values():
        faces.sort(key=lambda f: f[0])
        i = 0
        while i < len(faces):
            j = i + 1
            while j < len(faces) and faces[j][0] - faces[j - 1][0] < 1e-4:
                j += 1
            group = sorted(faces[i:j], key=lambda f: -f[1])
            i = j
            if len(group) < 2:
                continue
            placed = []
            for d, area, o, pi, r, n in group:
                lv = 0
                for o2, r2, lv2 in placed:
                    if o2 is not o and min(r[2], r2[2]) - max(r[0], r2[0]) > 1e-3 and min(r[3], r2[3]) - max(r[1], r2[1]) > 1e-3:
                        lv = max(lv, lv2 + 1)
                placed.append((o, r, lv))
                if lv:
                    moves.append((o, pi, n * (step * lv)))
    seen = set()
    for o, pi, dv in moves:
        if o.data.users > 1:
            o.data = o.data.copy()
        for vi in o.data.polygons[pi].vertices:
            k = (o.name, vi, tuple(round(c, 5) for c in dv))
            if k not in seen:                    # two coplanar faces of one mesh share this vertex: move it once
                seen.add(k)
                o.data.vertices[vi].co += dv
        o.data.update()
    return len(moves)


def build(kind, stage=3, part=None, dx=0, dy=0, **kw):
    before = set(bpy.data.objects)
    _build_kind(kind, stage, part, dx, dy, **kw)
    if not os.environ.get("SGFX_COPLANAR"):              # set it to see the old black overlaps again
        objs = _objs(before)
        bake(objs)
        decoplanar(objs)
    decc(before, kw.get("kind_", kind), KINDS[kind].__module__)


def _build_kind(kind, stage=3, part=None, dx=0, dy=0, **kw):
    before = set(bpy.data.objects)
    f = KINDS[kind]
    takes_stage = "stage" in inspect.signature(f).parameters
    if kind in NOCLIP:
        kw["part"] = part or (0, 0)
    if takes_stage:
        f(stage=stage, **kw)
    else:
        f(**kw)
    objs = _objs(before)
    bake(objs)
    px, py = part if part is not None else (0, 0)
    a, b = (G0, G1) if kind in GROUNDS else (0.0, TILE)
    if kind in NOCLIP:
        pass
    elif part is not None or kind in GROUNDS:
        _clip(objs, px * TILE + a, py * TILE + a, px * TILE + b, py * TILE + b)
    else:
        _clip(objs, -0.01, -0.01, TILE + 0.01, TILE + 0.01)
    objs = _objs(before)
    ox, oy = (0, 0) if kind in NOCLIP else (px * TILE, py * TILE)
    if ox or oy:
        _shift(objs, -ox, -oy)
    if stage < 3 and not takes_stage:                          # nothing burns on a building site yet
        for o in objs:
            if "glow" in o:
                bpy.data.objects.remove(o, do_unlink=True)
        objs = _objs(before)
    if stage < 3 and not takes_stage and kind not in GROUNDS:
        construct(objs, stage)
        objs = _objs(before)
    if dx or dy:
        _shift(objs, -dx, -dy)


# ---------------------------------------------------------------- construction stages

def zclip(objs, z):
    """Cut every mesh at height z, closing the cut; drop what is above. Returns the survivors."""
    keep = []
    z_all = z
    for i, o in enumerate(objs):
        z = z_all + (i % 31) * 0.004         # cut caps of different meshes never coplanar (Cycles shades those black)
        vs = [v.co for v in o.data.vertices]
        if not vs:
            continue
        lo, hi = min(v.z for v in vs), max(v.z for v in vs)
        if lo >= z - 1e-4:
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        if hi <= z:
            keep.append(o)
            continue
        bm = bmesh.new()
        bm.from_mesh(o.data)
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        res = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, z), plane_no=(0, 0, 1), clear_outer=True)
        cut = [e for e in res["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
        if cut and not o.name.startswith("shell"):
            bmesh.ops.holes_fill(bm, edges=cut, sides=0)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(o.data)
        bm.free()
        if not o.data.polygons:
            bpy.data.objects.remove(o, do_unlink=True)
        else:
            keep.append(o)
    return keep


def _bounds(objs):
    xs, ys, zs = [], [], []
    for o in objs:
        for v in o.data.vertices:
            xs.append(v.co.x); ys.append(v.co.y); zs.append(v.co.z)
    return min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)


def scaffold(x0, y0, x1, y1, z1, step=2.0):
    """Tube scaffolding with planks along the two visible faces."""
    m = mat("#8c8c84", rough=0.5, metal=0.5, tex="flat")
    w = mat("#8c6c44", tex="wood")
    for face in ("x", "y"):
        a, b = (y0, y1) if face == "x" else (x0, x1)
        n = max(1, int((b - a) / step))
        for i in range(n + 1):
            u = a + (b - a) * i / n
            p = (x1 + 0.9, u) if face == "x" else (u, y1 + 0.9)
            box(p[0] - 0.05, p[1] - 0.05, 0, p[0] + 0.05, p[1] + 0.05, z1, m)
        z = 2.0
        while z < z1:
            if face == "x":
                box(x1 + 0.3, y0, z, x1 + 1.0, y1 + 1.0, z + 0.08, w)
                box(x1 + 0.92, y0, z + 1.0, x1 + 0.98, y1 + 1.0, z + 1.06, m)
            else:
                box(x0, y1 + 0.3, z, x1 + 1.0, y1 + 1.0, z + 0.08, w)
                box(x0, y1 + 0.92, z + 1.0, x1 + 1.0, y1 + 0.98, z + 1.06, m)
            z += 2.0


def construct(objs, stage):
    """Turn a finished model into construction stage 0, 1 or 2 (see the module doc)."""
    if not objs:
        return
    x0, y0, z0, x1, y1, z1 = _bounds(objs)
    x0, y0, x1, y1 = max(x0, 0.3), max(y0, 0.3), min(x1, TILE - 0.3), min(y1, TILE - 0.3)
    if stage == 0:
        for o in objs:
            bpy.data.objects.remove(o, do_unlink=True)
        box(x0, y0, 0, x1, y1, 0.35, mat(RAW, tex="panel"))
        box(x0 + 0.8, y0 + 0.8, 0.35, x1 - 0.8, y1 - 0.8, 0.37, mat("#5c5850", tex="roof"))
        rm = mat(RUST, rough=0.6, tex="flat")
        nx, ny = max(2, int((x1 - x0) / 2.5)), max(2, int((y1 - y0) / 2.5))
        for i in range(nx + 1):
            for j in range(ny + 1):
                if i in (0, nx) or j in (0, ny):
                    x, y = x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny
                    x, y = min(max(x, x0 + 0.3), x1 - 0.3), min(max(y, y0 + 0.3), y1 - 0.3)
                    box(x - 0.04, y - 0.04, 0.35, x + 0.04, y + 0.04, 1.6, rm)
        box(x0 + 1.0, y1 - 3.0, 0.37, x0 + 3.0, y1 - 1.6, 0.9, mat("#8c6c44", tex="wood"))   # pallet of blocks
        box(x0 + 1.1, y1 - 2.9, 0.9, x0 + 2.9, y1 - 1.7, 1.5, mat(RAW, tex="panel"))
        return
    h = max(2.5, (z1 - z0) * (0.38 if stage == 1 else 0.75))
    objs = zclip(objs, h)
    raw, rust = mat(RAW, tex="panel"), mat(RUST_D, rough=0.7, metal=0.3)
    for o in objs:
        t = kit._tex_of.get(o.data.materials[0].name, "plain") if o.data.materials else "plain"
        o.data.materials[0] = rust if t in ("metal",) else raw
    scaffold(x0, y0, x1, y1, h + 1.0)
    if stage == 2 and x1 - x0 > 5 and y1 - y0 > 5:
        crane(x0 + 1.0, y0 + 1.0, h + 6, jib=7)


# ---------------------------------------------------------------- grounds

FLAT_SPECKLE = {"#2c6414", "#1c4c0c"}


def _speckle(x0, y0, x1, y1, n, colours, seed, z=0.0025, s=(0.4, 1.6)):
    """Small irregular patches (oil stains, weeds, coal crumbs)."""
    r = (seed * 7919) % 1000
    for i in range(n):
        r = (r * 1103515245 + 12345) % 2147483648
        x = x0 + (r % 1000) / 1000 * (x1 - x0)
        r = (r * 1103515245 + 12345) % 2147483648
        y = y0 + (r % 1000) / 1000 * (y1 - y0)
        r = (r * 1103515245 + 12345) % 2147483648
        a = s[0] + (r % 100) / 100 * (s[1] - s[0])
        c = colours[i % len(colours)]
        box(x - a / 2, y - a * 0.35, 0, x + a / 2, y + a * 0.35, z, mat(c, tex="flat" if c in FLAT_SPECKLE else "roof"))


def blotch(x, y, r, z, m, seed=0, n=11, sx=1.0, sy=1.0):
    """An irregular flat patch (moss, litter, mud, old snow) at height z."""
    rnd = _rand(seed)
    ph = [rnd() * 6.283 for _ in range(3)]
    vs = []
    for i in range(n):
        a = 2 * math.pi * i / n
        k = 1.0 + 0.22 * math.sin(2 * a + ph[0]) + 0.16 * math.sin(3 * a + ph[1]) + 0.12 * math.sin(5 * a + ph[2]) + (rnd() - 0.5) * 0.12
        vs.append((x + r * k * sx * math.cos(a), y + r * k * sy * math.sin(a), z))
    return mesh(vs, [tuple(range(n))], m, "blotch")


def blotches(x0, y0, x1, y1, n, colours, seed, z, s=(0.4, 1.4)):
    """n irregular patches scattered over a rectangle, each a hair above the last."""
    rnd = _rand(seed * 5 + 3)
    for i in range(n):
        x, y = x0 + rnd() * (x1 - x0), y0 + rnd() * (y1 - y0)
        r = s[0] + rnd() * (s[1] - s[0])
        blotch(x, y, r, z + i * 0.00003, mat(colours[i % len(colours)], tex="roof"), seed=seed * 101 + i, sx=0.8 + rnd() * 0.5, sy=0.6 + rnd() * 0.4)


def _rand(seed):
    r = [(seed * 7919 + 17) % 2147483648]

    def nxt():
        r[0] = (r[0] * 1103515245 + 12345) % 2147483648
        return (r[0] >> 8) % 10000 / 10000.0
    return nxt


@gkind
def ground(style="concrete", seed=1):
    """Industrial yards: concrete (cracked slabs, oil stains, weeds), dirt, coal (coal-blackened
    dirt), ore (red), forest (needles and stumps), farmyard."""
    z = 0.002
    A, B = -1.0, TILE + 1.0
    if style == "concrete":
        box(A, A, 0, B, B, z, mat("#8c8a84", tex="panel"))
        j = mat("#6c6a64", tex="flat")
        for i in range(0, 5):
            c = i * 4.0
            box(c - 0.04, A, z, c + 0.04, B, z + 0.0005, j)
            box(A, c - 0.04, z, B, c + 0.04, z + 0.0005, j)
        # a few slabs sunk and darker, oil stains, weeds in the joints
        for (sx, sy) in ((1, 2), (3, 0), (0, 3), (2, 1)):
            if (sx + sy + seed) % 3 == 0:
                box(sx * 4 + 0.05, sy * 4 + 0.05, 0, sx * 4 + 3.95, sy * 4 + 3.95, z + 0.0003, mat("#7c7a72", tex="panel"))
        _speckle(0.5, 0.5, 15.5, 15.5, 6, ("#4c4a44", "#3c3a36"), seed, z=z + 0.0008)
        _speckle(0.5, 0.5, 15.5, 15.5, 9, ("#5c6c38", "#4c5c30"), seed + 3, z=z + 0.0009, s=(0.2, 0.6))
        return
    if style == "coal":
        box(A, A, 0, B, B, z, mat("#645c50", tex="roof"))
        _speckle(0.5, 0.5, 15.5, 15.5, 18, ("#3c3834", "#4c4238", "#2c2a28"), seed, z=z + 0.001, s=(0.8, 2.6))
        return
    if style == "ore":
        box(A, A, 0, B, B, z, mat("#6c4434", tex="roof"))
        _speckle(0.5, 0.5, 15.5, 15.5, 14, ("#5c3428", "#7c5444", "#4c3c34"), seed, z=z + 0.001)
        return
    if style == "dirt":
        box(A, A, 0, B, B, z, mat(DIRT, tex="roof"))
        _speckle(0.5, 0.5, 15.5, 15.5, 10, ("#5c4428", "#7c6444", "#5c6c38"), seed, z=z + 0.001)
        return
    if style == "forest":
        box(A, A, 0, B, B, z, mat("#4c6a20", tex="roof"))
        _speckle(0.5, 0.5, 15.5, 15.5, 16, ("#6c5428", "#2c5c1c", "#7c7430"), seed, z=z + 0.001)
        return
    if style == "farmyard":
        box(A, A, 0, B, B, z, mat("#5c5c34", tex="roof"))
        _speckle(0.5, 0.5, 15.5, 15.5, 12, ("#6c5434", "#4c4428", "#5c6c38"), seed, z=z + 0.001, s=(0.8, 2.4))
        return
    raise ValueError(style)


# ---------------------------------------------------------------- parts

def beam(p0, p1, w, h, m):
    """A box of width w and height h along the line p0 -> p1 (conveyor galleries, girders):
    flat bottom, upright sides."""
    p0, p1 = Vector(p0), Vector(p1)
    d = (p1 - p0)
    u = Vector((-d.y, d.x, 0))
    if u.length < 1e-6:
        u = Vector((1, 0, 0))
    u.normalize()
    u *= w / 2
    up = Vector((0, 0, h))
    vs = [p0 - u, p0 + u, p1 + u, p1 - u, p0 - u + up, p0 + u + up, p1 + u + up, p1 - u + up]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return mesh(vs, f, m, "beam")


def pipe(p0, p1, r, m, n=8):
    return limb(p0, p1, r, r, m, n=n)


def lattice(x0, y0, x1, y1, z0, z1, m, t=0.08, step=2.0, faces="xyXY"):
    """A square lattice mast/frame: corner posts plus X bracing on the faces given
    (x = the x0 face, X = the x1 face, y, Y likewise)."""
    for (x, y) in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
        box(x - t, y - t, z0, x + t, y + t, z1, m)
    n = max(1, int((z1 - z0) / step + 0.5))
    hz = (z1 - z0) / n
    for i in range(n + 1):
        z = z0 + i * hz
        box(x0, y0 - t / 2, z - t / 2, x1, y0 + t / 2, z + t / 2, m)
        box(x0, y1 - t / 2, z - t / 2, x1, y1 + t / 2, z + t / 2, m)
        box(x0 - t / 2, y0, z - t / 2, x0 + t / 2, y1, z + t / 2, m)
        box(x1 - t / 2, y0, z - t / 2, x1 + t / 2, y1, z + t / 2, m)
        if i == n:
            break
        za, zb = z, z + hz
        if "x" in faces:
            rod(x0, y0, za, x0, y1, zb, t * 0.6, m)
        if "X" in faces:
            rod(x1, y0, za, x1, y1, zb, t * 0.6, m); rod(x1, y1, za, x1, y0, zb, t * 0.6, m)
        if "y" in faces:
            rod(x0, y0, za, x1, y0, zb, t * 0.6, m)
        if "Y" in faces:
            rod(x0, y1, za, x1, y1, zb, t * 0.6, m); rod(x1, y1, za, x0, y1, zb, t * 0.6, m)


def wheel(c, r, m, plane="y", angle=0.0, spokes=6, t=0.18):
    """A spoked sheave wheel centred at c, in the plane x = const (plane "x") or y = const ("y")."""
    cx, cy, cz = c
    n = 20

    def at(a, rr):
        if plane == "y":
            return (cx + rr * math.cos(a), cy, cz + rr * math.sin(a))
        return (cx, cy + rr * math.cos(a), cz + rr * math.sin(a))
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        limb(at(a0, r), at(a1, r), t, t, m, n=6, smooth=False)
    for k in range(spokes):
        a = angle + 2 * math.pi * k / spokes
        limb(at(a, 0.0), at(a, r), t * 0.55, t * 0.55, m, n=4, smooth=False)
    if plane == "y":
        limb((cx, cy - 0.35, cz), (cx, cy + 0.35, cz), 0.3, 0.3, m, n=8)
    else:
        limb((cx - 0.35, cy, cz), (cx + 0.35, cy, cz), 0.3, 0.3, m, n=8)


def ribbon_windows(face, x0, y0, x1, y1, z, h, u0=None, u1=None, pitch=1.6, frame="#5c5c58"):
    """A band of factory glazing (steel frames, dirty glass) on a visible face. One uniform industrial
    glass per band (no per-pane house colours: random beige/blue panes read as noise on plant)."""
    g = mat("#40464e", rough=0.12, metal=0.35, tex="flat")
    fm = mat(frame, tex="flat")
    if face == "x":
        a, b = (u0 if u0 is not None else y0 + 0.5), (u1 if u1 is not None else y1 - 0.5)
        box(x1, a, z, x1 + 0.06, b, z + h, g)
        n = max(1, int((b - a) / pitch))
        for i in range(n + 1):
            u = a + (b - a) * i / n
            box(x1 + 0.06, u - 0.05, z, x1 + 0.1, u + 0.05, z + h, fm)
        for zz in (z, z + h / 2, z + h):
            box(x1 + 0.06, a, zz - 0.04, x1 + 0.1, b, zz + 0.04, fm)
    else:
        a, b = (u0 if u0 is not None else x0 + 0.5), (u1 if u1 is not None else x1 - 0.5)
        box(a, y1, z, b, y1 + 0.06, z + h, g)
        n = max(1, int((b - a) / pitch))
        for i in range(n + 1):
            u = a + (b - a) * i / n
            box(u - 0.05, y1 + 0.06, z, u + 0.05, y1 + 0.1, z + h, fm)
        for zz in (z, z + h / 2, z + h):
            box(a, y1 + 0.06, zz - 0.04, b, y1 + 0.1, zz + 0.04, fm)


def windows_on(face, x0, y0, x1, y1, z, rows, fh, w=1.2, h=1.4, pitch=3.0, u0=None, u1=None, glass=GLASS, frame=None):
    """Single windows in rows: uniform glass (no random house-pane colours), a mullion and transom,
    a concrete sill."""
    g = mat(glass, rough=0.12, metal=0.35, tex="flat")
    mu = mat("#c8c4b8", tex="flat")
    sl = mat("#8a8882", tex="panel")
    for r in range(rows):
        zz = z + r * fh
        a = (u0 if u0 is not None else (y0 if face == "x" else x0) + 0.6)
        b = (u1 if u1 is not None else (y1 if face == "x" else x1) - 0.6)
        n = max(1, int((b - a) / pitch))
        for i in range(n):
            c = a + (b - a) * (i + 0.5) / n
            if face == "x":
                box(x1, c - w / 2, zz, x1 + 0.06, c + w / 2, zz + h, g)
                box(x1 + 0.06, c - 0.035, zz, x1 + 0.09, c + 0.035, zz + h, mu)
                box(x1 + 0.06, c - w / 2, zz + h * 0.66, x1 + 0.09, c + w / 2, zz + h * 0.66 + 0.06, mu)
                if not frame:
                    box(x1, c - w / 2 - 0.06, zz - 0.1, x1 + 0.13, c + w / 2 + 0.06, zz, sl)
                if frame:
                    box(x1, c - w / 2 - 0.1, zz - 0.12, x1 + 0.1, c + w / 2 + 0.1, zz, mat(frame, tex="flat"))
            else:
                box(c - w / 2, y1, zz, c + w / 2, y1 + 0.06, zz + h, g)
                box(c - 0.035, y1 + 0.06, zz, c + 0.035, y1 + 0.09, zz + h, mu)
                box(c - w / 2, y1 + 0.06, zz + h * 0.66, c + w / 2, y1 + 0.09, zz + h * 0.66 + 0.06, mu)
                if not frame:
                    box(c - w / 2 - 0.06, y1, zz - 0.1, c + w / 2 + 0.06, y1 + 0.13, zz, sl)
                if frame:
                    box(c - w / 2 - 0.1, y1, zz - 0.12, c + w / 2 + 0.1, y1 + 0.1, zz, mat(frame, tex="flat"))


def gate(face, x1, y1, u, z0, w, h, m=None):
    """A big steel roll-up or swing gate on a visible face, centred at u."""
    m = m or mat("#5c6058", rough=0.6, metal=0.4, tex="metal")
    if face == "x":
        box(x1, u - w / 2, z0, x1 + 0.08, u + w / 2, z0 + h, m)
        for k in range(1, int(h / 0.5)):
            box(x1 + 0.08, u - w / 2, z0 + k * 0.5, x1 + 0.1, u + w / 2, z0 + k * 0.5 + 0.05, mat("#3c3c38", tex="flat"))
    else:
        box(u - w / 2, y1, z0, u + w / 2, y1 + 0.08, z0 + h, m)
        for k in range(1, int(h / 0.5)):
            box(u - w / 2, y1 + 0.08, z0 + k * 0.5, u + w / 2, y1 + 0.1, z0 + k * 0.5 + 0.05, mat("#3c3c38", tex="flat"))


def flat_roof(x0, y0, x1, y1, z, parapet=0.5, m_par=None, roof=ROOF):
    box(x0, y0, z, x1, y1, z + 0.12, mat(roof, tex="roof"))
    m_par = m_par or mat(CONC_D, tex="panel")
    t = 0.25
    for (a0, b0, a1, b1) in ((x0, y0, x1, y0 + t), (x0, y1 - t, x1, y1), (x0, y0, x0 + t, y1), (x1 - t, y0, x1, y1)):
        box(a0, b0, z, a1, b1, z + parapet, m_par)


def panel_wall(x0, y0, x1, y1, z0, z1, wall=CONC, joint="#6c6a64", ph=1.2, pw=6.0):
    """A prefab hall wall: big horizontal concrete panels with dark joints (visible faces only get joints)."""
    box(x0, y0, z0, x1, y1, z1, mat(wall, tex="panel"))
    jm = mat(joint, tex="flat")
    z = z0 + ph
    while z < z1 - 0.2:
        box(x1, y0, z - 0.04, x1 + 0.03, y1, z + 0.04, jm)
        box(x0, y1, z - 0.04, x1, y1 + 0.03, z + 0.04, jm)
        z += ph
    for face, (a, b) in (("x", (y0, y1)), ("y", (x0, x1))):
        n = max(1, int((b - a) / pw + 0.5))
        for i in range(1, n):
            u = a + (b - a) * i / n
            if face == "x":
                box(x1, u - 0.05, z0, x1 + 0.03, u + 0.05, z1, jm)
            else:
                box(u - 0.05, y1, z0, u + 0.05, y1 + 0.03, z1, jm)


def stack(x, y, h, r0, r1=None, bands=True, z0=0.0, m=None, n=16):
    """A tall chimney: concrete or brick, with red/white aviation bands near the top."""
    r1 = r0 * 0.7 if r1 is None else r1
    m = m or mat(CONC, tex="panel")
    cyl(x, y, z0, z0 + h, r0, m, n=n, r1=r1)
    if bands:
        for k in range(4):
            za = z0 + h - 1.6 * (k + 1)
            fa = (za - z0) / h
            fb = (za + 1.6 - z0) / h
            ra, rb = r0 + (r1 - r0) * fa + 0.04, r0 + (r1 - r0) * fb + 0.04
            cyl(x, y, za, za + 1.6, ra, mat(RED if k % 2 == 0 else WHITE, tex="plain"), n=n, r1=rb)
    cyl(x, y, z0 + h, z0 + h + 0.3, r1 + 0.12, mat(STEEL_D), n=n)
    cyl(x, y, z0 + h + 0.3, z0 + h + 0.32, r1 - 0.12, mat("#141414", tex="flat"), n=n)
    # soot at the lip
    cyl(x, y, z0 + h - 0.8, z0 + h, r1 + 0.06, mat("#3c3834", tex="roof"), n=n)


def tank(x, y, r, h, m=None, roof=True, stripe=None, ladder=True, z0=0.0):
    m = m or mat("#a8a8a0", rough=0.5, metal=0.3, tex="metal")
    cyl(x, y, z0, z0 + h, r, m, n=24)
    if roof:
        cone(x, y, z0 + h, z0 + h + r * 0.18, r + 0.05, m, n=24)
    if stripe:
        cyl(x, y, z0 + h * 0.62, z0 + h * 0.74, r + 0.03, mat(stripe), n=24)
    if ladder:                                     # spiral-ish stair: a slanted band on the visible side
        a0, a1 = math.radians(20), math.radians(80)
        k = 8
        for i in range(k):
            t0, t1 = i / k, (i + 1) / k
            p0 = (x + (r + 0.15) * math.cos(a0 + (a1 - a0) * t0), y + (r + 0.15) * math.sin(a0 + (a1 - a0) * t0), z0 + h * t0)
            p1 = (x + (r + 0.15) * math.cos(a0 + (a1 - a0) * t1), y + (r + 0.15) * math.sin(a0 + (a1 - a0) * t1), z0 + h * t1)
            limb(p0, p1, 0.08, 0.08, mat(STEEL_D, tex="flat"), n=4, smooth=False)
    # rust streaks
    for a in (0.3, 0.9, 1.3):
        px, py = x + (r + 0.02) * math.cos(a), y + (r + 0.02) * math.sin(a)
        box(px - 0.1, py - 0.1, z0 + h * 0.35, px + 0.1, py + 0.1, z0 + h * 0.98, mat("#7c5c44", tex="flat"))


def slogan(s, face, x1, y1, u0, u1, z, h=1.4, bg=RED, fg=WHITE, depth=0.06):
    """A red banner with white letters on a visible face, from u0 to u1 along it."""
    if face == "x":
        box(x1, u0, z, x1 + depth, u1, z + h, mat(bg, tex="flat"))
        text(s, x1 + depth, u0 + 0.25, z + h * 0.2, h * 0.68, mat(fg, tex="flat"), face="x", depth=0.04, width=u1 - u0 - 0.5)
    else:
        box(u0, y1, z, u1, y1 + depth, z + h, mat(bg, tex="flat"))
        text(s, u1 - 0.25, y1 + depth, z + h * 0.2, h * 0.68, mat(fg, tex="flat"), face="y", depth=0.04, width=u1 - u0 - 0.5)


def sign(s, face, x1, y1, u0, u1, z, h=0.9, bg="#2f4a66", fg="#e4e0d4"):
    """A working sign on a visible face, from u0 to u1 along it: a department's name, a safety notice. bg=None: letters
    painted straight on the wall. For every tile that an industry repeats; slogans and flags only on tiles that occur
    once (docs/guide/design.md)."""
    if bg:
        slogan(s, face, x1, y1, u0, u1, z, h=h, bg=bg, fg=fg)
    elif face == "x":
        text(s, x1, u0, z, h, mat(fg, tex="flat"), face="x", depth=0.04, width=u1 - u0)
    else:
        text(s, u1, y1, z, h, mat(fg, tex="flat"), face="y", depth=0.04, width=u1 - u0)


def roof_letters(s, x, y0, y1, z, h=2.0, m=None):
    """Big separate letters on a frame on a roof, facing +X (as on Soviet factory roofs)."""
    m = m or mat(RED, emit=0.0, tex="flat")
    fr = mat(STEEL_D, tex="flat")
    box(x - 0.3, y0, z, x - 0.25, y1, z + 0.12, fr)
    n = 4
    for i in range(n + 1):
        u = y0 + (y1 - y0) * i / n
        rod(x - 0.3, u, z, x - 0.3, u, z + h, 0.04, fr)
    text(s, x - 0.2, y0, z + 0.25, h * 0.8, m, face="x", depth=0.1, width=y1 - y0)


def fence(x0, y0, x1, y1, h=1.8, sides="XY", m=None):
    """Concrete panel fence (the grey PO-2 kind) along the given edges: x/X = x0/x1 side, y/Y = y0/y1."""
    m = m or mat("#a09e96", tex="panel")
    for s in sides:
        if s == "x":
            box(x0, y0, 0, x0 + 0.15, y1, h, m)
        if s == "X":
            box(x1 - 0.15, y0, 0, x1, y1, h, m)
        if s == "y":
            box(x0, y0, 0, x1, y0 + 0.15, h, m)
        if s == "Y":
            box(x0, y1 - 0.15, 0, x1, y1, h, m)


def hyperboloid(x, y, r0, rw, r1, h, zw, m, n=32, rings=14, inner=None, z0=0.0):
    """Hyperbolic cooling-tower shell: radius r0 at the base, rw at height zw (the waist), r1 at the top;
    open at the top, the inner wall in view."""
    def rad(z):
        if z <= zw:
            t = z / zw
            return rw + (r0 - rw) * (1 - t) ** 1.7
        t = (z - zw) / (h - zw)
        return rw + (r1 - rw) * t ** 1.8
    verts, faces = [], []
    zs = [h * i / rings for i in range(rings + 1)]
    for z in zs:
        rr = rad(z)
        for j in range(n):
            a = 2 * math.pi * j / n
            verts.append((x + rr * math.cos(a), y + rr * math.sin(a), z + z0))
    for i in range(rings):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            faces.append((a, b, b + n, a + n))
    ob = mesh(verts, faces, m, "shell")
    for p in ob.data.polygons:
        p.use_smooth = True
    # the inner wall, open to the sky: concrete at the lip, wetter and darker the deeper it goes. From the game's camera one
    # looks down the far side to a depth of about 1.2 radii; ribs of the formwork lifts give it scale
    lip = r1 * 0.93
    steps = ((0.0, 0.6, "#97948a"), (0.6, 1.5, "#87847b"), (1.5, 2.5, "#74726b"), (2.5, 3.5, "#605f5a"), (3.5, 4.6, "#4e4e4b"), (4.6, 5.8, "#3e3f3e"), (5.8, 9.0, "#2c2e2e"))
    for d0, d1, c in steps:
        q0, q1 = max(0.0, h - d0), max(0.0, h - d1)
        if q0 <= q1:
            break
        a0, a1 = rad(q0) * 0.93, rad(q1) * 0.93
        vv = [(x + r_ * math.cos(2 * math.pi * j / n), y + r_ * math.sin(2 * math.pi * j / n), z0 + q) for r_, q in ((a0, q0), (a1, q1)) for j in range(n)]
        o2 = mesh(vv, [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)], inner or mat(c, tex="panel"), "shell_in")
        for p in o2.data.polygons:
            p.use_smooth = True
    fl = max(0.05, h - 9.0)
    mesh([(x + rad(fl) * 0.93 * math.cos(2 * math.pi * j / n), y + rad(fl) * 0.93 * math.sin(2 * math.pi * j / n), z0 + fl) for j in range(n)], [tuple(range(n))],
         mat("#202222", tex="flat"), "shell_floor")
    # the lip: a stiffening ring with a walkway, as an open annulus
    lm = mat("#b2afa5", tex="panel")
    ring = [(lip, h - 0.35), (lip, h + 0.12), (r1 + 0.22, h + 0.12), (r1 + 0.22, h - 0.35), (rad(h - 0.5) + 0.01, h - 0.5)]
    vv = [(x + r_ * math.cos(2 * math.pi * j / n), y + r_ * math.sin(2 * math.pi * j / n), z0 + q) for r_, q in ring for j in range(n)]
    mesh(vv, [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(ring) - 1) for j in range(n)], lm, "shell_lip")
    return ob, rad


import models.industry_coal          # noqa: E402,F401  (registers kinds)
import models.industry_power         # noqa: E402,F401
import models.industry_misc          # noqa: E402,F401
import models.industry_oil           # noqa: E402,F401
import models.industry_farm          # noqa: E402,F401
import models.industry_kolkhoz       # noqa: E402,F401
import models.industry_heavy         # noqa: E402,F401
import models.industry_copper        # noqa: E402,F401
import models.industry_factory       # noqa: E402,F401
import models.industry_objects       # noqa: E402,F401
import models.hq                     # noqa: E402,F401
import models.industry_airport       # noqa: E402,F401
import models.industry_vehicles      # noqa: E402,F401
import models.industry_pit           # noqa: E402,F401
import models.industry_steel         # noqa: E402,F401
import models.industry_forest        # noqa: E402,F401  (last: it needs models/climate_industry_common.py)
