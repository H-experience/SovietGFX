"""Soviet transport infrastructure: roads (country and town), street lights, and the shared
helpers for flat things lying on a (sloped) tile: surface heights, draping, clipping.

Ground pieces (roads, track) are built flat on the 16 x 16 m tile and then draped over the
tile's slope. Grass under country roads and track is NOT modelled here: tools/sgfx/infra_post.py
puts the current grass ground sprite (ours if the terrain set has one, else OpenGFX's) under
the render and cuts everything to that ground sprite's outline, so roads join the grass and
each other pixel-exactly.
"""
import math
import random
import bmesh
import bpy
import kit
from kit import box, cyl, mat, rod, limb

TILE = kit.TILE
# one height level (8 px at 1x) in metres: the camera looks down at 30 degrees
LEVEL = 8.0 / (64 / math.sqrt(2) / TILE * math.cos(math.radians(30)))

# corner bits as in OpenTTD's Slope: W=1, S=2, E=4, N=8; corners in metres
CORNERS = {"N": (0.0, 0.0), "W": (TILE, 0.0), "S": (TILE, TILE), "E": (0.0, TILE)}
BIT = {"W": 1, "S": 2, "E": 4, "N": 8}

ASPHALT, ASPHALT_OLD, ASPHALT_NEW = "#565654", "#686660", "#454543"
CRACK = "#363432"
GRAVEL = "#7c7464"
KERB = "#bcbcb4"
PAVE = "#a09e96"
MARK = "#c8c8bc"

KINDS = {}
_gmats = {}


def _vary(nt, l, col, amount, scale, x=0):
    """col * (1 +- amount/2) from noise; Blender noise stays near 0.5, so its 0.3..0.7 is stretched."""
    tc = nt.nodes.get("tc") or kit._n(nt, "ShaderNodeTexCoord", -1200, 0)
    tc.name = "tc"
    noise = kit._n(nt, "ShaderNodeTexNoise", x - 400, -300, Scale=scale, Detail=3.0)
    l.new(tc.outputs["Object"], noise.inputs["Vector"])
    r = kit._n(nt, "ShaderNodeMapRange", x - 200, -300)
    r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = 0.3, 0.7
    r.inputs["To Min"].default_value = 1.0 - amount / 2
    r.inputs["To Max"].default_value = 1.0 + amount / 2
    l.new(noise.outputs["Fac"], r.inputs["Value"])
    mix = kit._n(nt, "ShaderNodeMix", x, 0)
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    l.new(col, mix.inputs[6])
    l.new(r.outputs["Result"], mix.inputs[7])
    return mix.outputs[2]


def gmat(color, tex="asphalt"):
    """A material for flat ground layers: colour noise but no AO and no bevel (kit.mat's AO
    turns stacked or touching ground layers black). tex: asphalt, concrete, gravel, grass, flat."""
    key = (color, tex)
    if key in _gmats:
        return _gmats[key]
    m = bpy.data.materials.new("g%d" % len(_gmats))
    m.use_nodes = True
    nt, l = m.node_tree, m.node_tree.links
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.95
    rgb = kit.grade(kit.hexrgb(color), "flat" if tex == "flat" else "plain", 0)
    base = kit._n(nt, "ShaderNodeRGB", -1000, 200)
    base.outputs[0].default_value = rgb + (1.0,)
    col = base.outputs[0]
    amt = {"asphalt": ((0.16, 0.5), (0.16, 4.0), (0.12, 12.0)), "concrete": ((0.10, 0.6), (0.08, 4.0), (0.06, 12.0)),
           "gravel": ((0.30, 0.8), (0.55, 6.0), (0.40, 14.0)), "grass": ((0.25, 0.7), (0.30, 5.0), (0.2, 14.0)),
           "flat": ()}[tex]
    x = -800
    for a, sc in amt:
        col = _vary(nt, l, col, a, sc, x=x)
        x += 150
    l.new(col, b.inputs["Base Color"])
    _gmats[key] = m
    return m


def kind(f):
    KINDS[f.__name__] = f
    return f


# ---------------------------------------------------------------- slopes

def corner_heights(slope):
    h = {c: (LEVEL if slope & BIT[c] else 0.0) for c in CORNERS}
    if slope & 16:                       # steep: the corner opposite the low one is two levels up
        hi = {1: "E", 2: "N", 4: "W", 8: "S"}
        for low_bit, high in ((1, "E"), (2, "N"), (4, "W"), (8, "S")):
            if not slope & low_bit:
                h[high] = 2 * LEVEL
    return h


def split_ns(slope):
    """True if the tile folds along its N-S diagonal (x == y), else along W-E (x + y == 16)."""
    h = corner_heights(slope)
    return h["W"] != h["E"]


def height(x, y, slope):
    if not slope:
        return 0.0
    h = corner_heights(slope)
    u, v = x / TILE, y / TILE            # u: N->W, v: N->E
    if split_ns(slope):
        if u >= v:                        # triangle N, W, S
            return h["N"] + (h["W"] - h["N"]) * (u - v) + (h["S"] - h["N"]) * v
        return h["N"] + (h["E"] - h["N"]) * (v - u) + (h["S"] - h["N"]) * u
    if u + v <= 1:                        # triangle N, W, E
        return h["N"] + (h["W"] - h["N"]) * u + (h["E"] - h["N"]) * v
    return h["S"] + (h["W"] - h["S"]) * (1 - v) + (h["E"] - h["S"]) * (1 - u)


def drape(objs, slope, level_out=False):
    """Bend flat-built meshes over the slope (cut along the fold first so faces stay planar).
    level_out: what runs past the tile's edges goes on level from there instead of on up or down the slope."""
    if not slope:
        return
    if split_ns(slope):
        co, no = (0, 0, 0), (1, -1, 0)
    else:
        co, no = (TILE, 0, 0), (1, 1, 0)
    for o in objs:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        cuts = [(co, no)]
        if level_out:
            cuts += [((TILE, 0, 0), (1, 0, 0)), ((0, TILE, 0), (0, 1, 0))]
        for co_, no_ in cuts:
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co_, plane_no=no_)
        for v in bm.verts:
            x, y = v.co.x, v.co.y
            if level_out:
                x, y = min(max(x, 0.0), TILE), min(max(y, 0.0), TILE)
            v.co.z += height(x, y, slope)
        bm.to_mesh(o.data)
        bm.free()
        o.data.update()


def new_objs(before, baked=True):
    """Meshes made since `before`; their object transforms (limb, rotated boxes) are applied to
    the vertices first, so later vertex edits (shifts, swaps, drapes) work in world space."""
    objs = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    if baked:
        from mathutils import Matrix
        bpy.context.view_layer.update()
        for o in objs:
            if o.matrix_world != Matrix.Identity(4):
                o.data.transform(o.matrix_world)
                o.matrix_world = Matrix.Identity(4)
                o.data.update()
    return objs


def poly(pts, z, m, name="poly"):
    """A flat polygon (convex or not) at height z."""
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, z)) for x, y in pts]
    f = bm.faces.new(vs)
    bmesh.ops.triangulate(bm, faces=[f])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def slab(pts, z0, z1, m, name="slab"):
    """A flat polygon extruded from z0 up to z1 (a raised asphalt layer with visible edges)."""
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, z0)) for x, y in pts]
    f = bm.faces.new(vs)
    if f.normal.z > 0:
        f.normal_flip()
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in r["geom"]:
        if isinstance(v, bmesh.types.BMVert):
            v.co.z = z1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.triangulate(bm, faces=[q for q in bm.faces if len(q.verts) > 4])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def strip(pts, w, z0, z1, m, name="strip"):
    """A band of width w along a polyline, from z0 to z1 (kerbs, markings, cracks)."""
    if len(pts) < 2:
        return None
    left, right = [], []
    for i, (x, y) in enumerate(pts):
        a = pts[max(0, i - 1)]
        b = pts[min(len(pts) - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        d = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / d * w / 2, dx / d * w / 2
        left.append((x + nx, y + ny))
        right.append((x - nx, y - ny))
    verts, faces = [], []
    n = len(pts)
    for (x, y) in left + right:
        verts.append((x, y, z0))
    for (x, y) in left + right:
        verts.append((x, y, z1))
    T = 2 * n
    for i in range(n - 1):
        l0, l1, r0, r1 = i, i + 1, n + i, n + i + 1
        faces.append((T + l0, T + r0, T + r1, T + l1))      # top
        faces.append((l0, l1, T + l1, T + l0))              # sides
        faces.append((r1, r0, T + r0, T + r1))
    faces.append((0, T + 0, T + n, n))
    faces.append((n - 1, n + n - 1, T + n + n - 1, T + n - 1))
    return kit.mesh(verts, faces, m, name)


def arc(cx, cy, r, a0, a1, n=24):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cy + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def past_edges(pts, by=1.0):
    """An arc across the tile, running straight on past both tile edges, as the arms of straight roads do. An arc that ends
    exactly on the edge leaves the outermost pixels of the tile's stepped outline to the grass: a dotted green line between two bends."""
    def on(p, q):
        d = math.hypot(p[0] - q[0], p[1] - q[1])
        return (p[0] + (p[0] - q[0]) / d * by, p[1] + (p[1] - q[1]) / d * by)
    return [on(pts[0], pts[1])] + pts + [on(pts[-1], pts[-2])]


# ---------------------------------------------------------------- road layout

A, B = 3.2, 12.8           # asphalt edges across the road (lanes centred near 5.5 and 10.5)
MID = TILE / 2
NE, SE, SW, NW = 8, 4, 2, 1  # RoadBits

# the 19 road sprites of a set: index -> (road bits, slope)
ROAD_SPRITES = [(5, 0), (10, 0), (15, 0), (13, 0), (11, 0), (7, 0), (14, 0), (3, 0), (9, 0), (12, 0), (6, 0),
                (10, 12), (5, 6), (10, 3), (5, 9), (8, 0), (4, 0), (2, 0), (1, 0)]

# curve centre (the corner the curve goes round) for each pair of adjacent arms
CURVES = {NW | SW: (TILE, 0.0), NW | NE: (0.0, 0.0), SE | NE: (0.0, TILE), SW | SE: (TILE, TILE)}


def arm_rect(bit, a=A, b=B):
    """Rectangle of one road arm from its tile edge to the centre square (no overlap with it:
    coplanar overlapping faces shadow each other black in Cycles)."""
    if bit == NE:
        return (-1.0, a, a, b)
    if bit == SW:
        return (b, a, TILE + 1.0, b)
    if bit == NW:
        return (a, -1.0, b, a)
    return (a, b, b, TILE + 1.0)


def rect_pts(r):
    x0, y0, x1, y1 = r
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def arms(bits):
    return [b for b in (NE, SE, SW, NW) if bits & b]


def is_curve(bits):
    return bits in CURVES


def road_shapes(bits, a=A, b=B):
    """Polygons covering the road surface between a and b."""
    if is_curve(bits):
        cx, cy = CURVES[bits]
        return [annulus(cx, cy, a, b)]
    out = [rect_pts(arm_rect(x, a, b)) for x in arms(bits)]
    out.append(rect_pts((a, a, b, b)))
    return out


def corner_angles(cx, cy):
    """The quarter of the circle round tile corner (cx, cy) that lies inside the tile."""
    sx = 1 if cx == 0 else -1
    sy = 1 if cy == 0 else -1
    a0 = math.atan2(0, sx)
    a1 = math.atan2(sy, 0)
    if abs(a1 - a0) > math.pi:
        a1 += 2 * math.pi
    return a0, a1


def annulus(cx, cy, r0, r1, n=24):
    a0, a1 = corner_angles(cx, cy)
    if a1 < a0:                          # always counter-clockwise: a face pointing down is shaded as an
        a0, a1 = a1, a0                  # underside (infra_shade), which made two of the four bends dark
    outer = past_edges(arc(cx, cy, r1, a0, a1, n))
    inner = past_edges(arc(cx, cy, r0, a1, a0, n))
    return outer + inner


def inside(x, y, bits, a=A, b=B):
    if is_curve(bits):
        cx, cy = CURVES[bits]
        r = math.hypot(x - cx, y - cy)
        return a <= r <= b
    for bit in arms(bits):
        x0, y0, x1, y1 = arm_rect(bit, a, b)
        if x0 <= x <= x1 and y0 <= y <= y1:
            return True
    return a <= x <= b and a <= y <= b


def kerb_lines(bits, a=A, b=B):
    """Polylines along the road's edges (not along tile edges)."""
    if is_curve(bits):
        cx, cy = CURVES[bits]
        a0, a1 = corner_angles(cx, cy)
        return [past_edges(arc(cx, cy, r, a0, a1)) for r in (a, b)]
    lines = []
    have = set(arms(bits))
    # arm sides: from the tile edge to the centre square
    for bit in have:
        if bit == NE:
            lines += [[(0, a), (a, a)], [(0, b), (a, b)]]
        elif bit == SW:
            lines += [[(b, a), (TILE, a)], [(b, b), (TILE, b)]]
        elif bit == NW:
            lines += [[(a, 0), (a, a)], [(b, 0), (b, a)]]
        else:
            lines += [[(a, b), (a, TILE)], [(b, b), (b, TILE)]]
    # centre square sides without an arm
    if NE not in have:
        lines.append([(a, a), (a, b)])
    if SW not in have:
        lines.append([(b, a), (b, b)])
    if NW not in have:
        lines.append([(a, a), (b, a)])
    if SE not in have:
        lines.append([(a, b), (b, b)])
    return lines


def centre_lines(bits):
    """Dashed centre-line paths (each a polyline) for the road."""
    if is_curve(bits):
        cx, cy = CURVES[bits]
        a0, a1 = corner_angles(cx, cy)
        return [arc(cx, cy, MID, a0, a1)]
    have = arms(bits)
    if len(have) == 2 and bits in (NE | SW, NW | SE):
        return [[(0, MID), (TILE, MID)]] if bits == NE | SW else [[(MID, 0), (MID, TILE)]]
    out = []
    for bit in have:                     # junctions: markings stop short of the crossing box
        if bit == NE:
            out.append([(0, MID), (A - 0.8, MID)])
        elif bit == SW:
            out.append([(B + 0.8, MID), (TILE, MID)])
        elif bit == NW:
            out.append([(MID, 0), (MID, A - 0.8)])
        else:
            out.append([(MID, B + 0.8), (MID, TILE)])
    return out


def dashes(path, period=8.0, dash=3.0, phase=2.5):
    """Cut a path into dashes at fixed distances along each axis-aligned tile line, so that
    dashes continue across tile edges (the phase is measured from the path start)."""
    segs, out = [], []
    total = 0.0
    lens = []
    for i in range(len(path) - 1):
        l = math.hypot(path[i + 1][0] - path[i][0], path[i + 1][1] - path[i][1])
        lens.append(l)
        total += l

    def at(s):
        for i, l in enumerate(lens):
            if s <= l or i == len(lens) - 1:
                t = s / l if l else 0
                return (path[i][0] + (path[i + 1][0] - path[i][0]) * t, path[i][1] + (path[i + 1][1] - path[i][1]) * t)
            s -= l
    s = phase - period
    while s < total:
        s0, s1 = max(0.0, s), min(total, s + dash)
        if s1 - s0 > 0.4:
            n = max(2, int((s1 - s0) / 0.5) + 1)
            out.append([at(s0 + (s1 - s0) * k / (n - 1)) for k in range(n)])
        s += period
    return out


def tile_phase(path):
    """Dash phase so a straight centre line lines up with its neighbour tiles (period 8)."""
    (x0, y0) = path[0]
    start = x0 if abs(path[-1][0] - x0) > abs(path[-1][1] - y0) else y0
    return (2.5 - start) % 8.0


# ---------------------------------------------------------------- road surface details

def wear(bits, rnd, z, a=A, b=B, cracks=10, patches=4, town=False):
    """Repairs, cracks and potholes inside the asphalt."""
    m_patch = [gmat(ASPHALT_NEW), gmat(ASPHALT_OLD)]
    m_crack = gmat(CRACK, "flat")
    tries = 0
    made = 0
    while made < patches and tries < 200:
        tries += 1
        x, y = rnd.uniform(1, 15), rnd.uniform(1, 15)
        w, h = rnd.uniform(1.2, 3.5), rnd.uniform(0.8, 2.4)
        if rnd.random() < 0.5:
            w, h = h, w
        pts = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
        if all(inside(px, py, bits, a + 0.3, b - 0.3) for px, py in pts) and 0.6 < x and x + w < 15.4 and 0.6 < y and y + h < 15.4:
            poly(pts, z + 0.003 + made * 0.0007, rnd.choice(m_patch), "patch")
            made += 1
    made = tries = 0
    while made < cracks and tries < 400:
        tries += 1
        x, y = rnd.uniform(0.8, 15.2), rnd.uniform(0.8, 15.2)
        if not inside(x, y, bits, a + 0.2, b - 0.2):
            continue
        ang = rnd.uniform(0, 2 * math.pi)
        pts = [(x, y)]
        for k in range(rnd.randint(3, 7)):
            ang += rnd.uniform(-0.9, 0.9)
            step = rnd.uniform(0.4, 1.0)
            nx, ny = pts[-1][0] + math.cos(ang) * step, pts[-1][1] + math.sin(ang) * step
            if not (0.5 < nx < 15.5 and 0.5 < ny < 15.5 and inside(nx, ny, bits, a + 0.1, b - 0.1)):
                break
            pts.append((nx, ny))
        if len(pts) >= 3:
            strip(pts, rnd.uniform(0.07, 0.13), z, z + 0.006, m_crack, "crack")
            made += 1
    # a few potholes
    for k in range(0):
        x, y = rnd.uniform(1.5, 14.5), rnd.uniform(1.5, 14.5)
        if inside(x, y, bits, a + 0.8, b - 0.8):
            r = rnd.uniform(0.25, 0.5)
            pts = [(x + r * math.cos(t) * rnd.uniform(0.7, 1.2), y + r * math.sin(t) * rnd.uniform(0.7, 1.2))
                   for t in [i * math.pi / 4 for i in range(8)]]
            poly(pts, z + 0.007, gmat("#383634", "flat"), "hole")


def markings(bits, z):
    m = gmat(MARK, "flat")
    for path in centre_lines(bits):
        ph = tile_phase(path) if len(path) == 2 else 1.5
        for d in dashes(path, phase=ph):
            strip(d, 0.16, z, z + 0.006, m, "mark")


# ---------------------------------------------------------------- road tiles

def _outward(line, bits, a=A, b=B):
    """Unit normal of a road edge polyline pointing away from the asphalt."""
    (x0, y0), (x1, y1) = line[len(line) // 2 - 1], line[len(line) // 2]
    dx, dy = x1 - x0, y1 - y0
    d = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / d, dx / d
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    return (nx, ny) if not inside(mx + nx * 0.3, my + ny * 0.3, bits, a, b) else (-nx, -ny)


def edge_depth(bits, z_low, z_top):
    """Edges with depth (Reddit: "no shading on the roads"): the asphalt's broken edge throws a soft
    shadow onto the shoulder on the sides facing the viewer (+X, +Y), and catches a thin bright rim on
    the far sides, like a raised layer under the set's light."""
    dark, rim = gmat("#2e2e2c", "flat"), gmat("#7a7a74", "asphalt")
    for line in kerb_lines(bits):
        if len(line) < 2:
            continue
        pts = line if len(line) > 2 else [line[0], ((line[0][0] + line[1][0]) / 2, (line[0][1] + line[1][1]) / 2), line[1]]
        nx, ny = _outward(pts, bits)
        if nx + ny > 0.3:                  # facing the viewer: shadow on the shoulder
            off = [(x + nx * 0.22, y + ny * 0.22) for x, y in pts]
            strip(off, 0.44, z_low, z_low + 0.004, dark, "edgeshadow")
        elif nx + ny < -0.3:               # far side: lit rim on the asphalt edge
            off = [(x - nx * 0.1, y - ny * 0.1) for x, y in pts]
            strip(off, 0.2, z_top, z_top + 0.003, rim, "edgerim")


@kind
def road(bits=5, slope=0, town=False, seed=0):
    """One road ground sprite. town: pavements and kerbs instead of a gravel shoulder."""
    before = set(bpy.data.objects)
    rnd = random.Random(seed * 31 + bits * 7 + slope)
    z = 0.01
    if town:
        # pavement: concrete slabs (1 m grid, lines on whole metres so neighbours line up)
        poly(rect_pts((-0.5, -0.5, TILE + 0.5, TILE + 0.5)), 0.0, gmat(PAVE, "concrete"), "pave")
        mj = gmat("#6c6c66", "flat")
        for i in range(0, 17, 2):
            strip([(i, -0.5), (i, TILE + 0.5)], 0.05, 0.001, 0.002, mj, "joint")
            strip([(-0.5, i), (TILE + 0.5, i)], 0.05, 0.001, 0.002, mj, "joint")
        # worn spots and a few sunk slabs
        for k in range(5):
            x, y = rnd.uniform(0.5, 14.5), rnd.uniform(0.5, 14.5)
            if not inside(x, y, bits, A - 0.4, B + 0.4):
                gx, gy = math.floor(x / 2) * 2, math.floor(y / 2) * 2
                poly(rect_pts((gx + 0.05, gy + 0.05, gx + 1.95, gy + 1.95)), 0.0015,
                     gmat(rnd.choice(("#7c7c74", "#9c9c94", "#84806c")), "concrete"), "slab")
    else:
        for s in road_shapes(bits, A - 0.7, B + 0.7):
            poly(s, z - 0.006, gmat(GRAVEL, "gravel"), "shoulder")
    if town:
        for s in road_shapes(bits):
            poly(s, z, gmat(ASPHALT), "asphalt")
        # gutters: grime and wet dirt along the kerbs, the cleaner lanes in the middle
        for s in road_shapes(bits, A + 0.45, B - 0.45):
            poly(s, z + 0.001, gmat("#5c5c5a"), "lanes")
    else:
        # the asphalt is a raised layer (its broken edge drops to the gravel shoulder, shaded as a side
        # face by infra_shade), darker where the dirt washes onto its edges
        for s in road_shapes(bits):
            slab(s, z - 0.05, z + 0.06, gmat("#4a4a48"), "asphalt")
        for s in road_shapes(bits, A + 0.4, B - 0.4):
            poly(s, z + 0.061, gmat(ASPHALT), "lanes")
        edge_depth(bits, z - 0.004, z + 0.062)
        z += 0.062
    wear(bits, rnd, z, cracks=12, patches=4 if bits.bit_count() > 1 else 2, town=town)
    markings(bits, z + 0.002)
    if town:
        m = mat(KERB, tex="panel")
        for line in kerb_lines(bits):
            # the kerb sits on the pavement side of the asphalt edge
            strip(line, 0.32, -0.01, 0.16, m, "kerb")
    else:
        # grass creeping over the broken edge
        mg = gmat("#5c6c3c", "grass")
        nweed = 0
        for line in kerb_lines(bits):
            for k in range(3):
                t = rnd.uniform(0.15, 0.85)
                p = (line[0][0] + (line[-1][0] - line[0][0]) * t, line[0][1] + (line[-1][1] - line[0][1]) * t) \
                    if len(line) == 2 else line[int(t * (len(line) - 1))]
                r = rnd.uniform(0.3, 0.7)
                pts = [(p[0] + r * math.cos(q) * rnd.uniform(0.6, 1.3), p[1] + r * math.sin(q) * rnd.uniform(0.6, 1.3))
                       for q in [i * math.pi / 3 for i in range(6)]]
                nweed += 1
                poly(pts, z + 0.008 + nweed * 0.0007, mg, "weed")
    objs = new_objs(before)
    drape(objs, slope)
    from models.infra_shade import shade
    shade(objs)


@kind
def street_light(side="right"):
    """Soviet concrete lamp post with a curved steel arm and a sodium lamp head. side: which
    way (on screen) the arm reaches over the road."""
    mc = mat("#9c9c94", tex="panel")
    ms = mat("#5c5c5c", rough=0.5, metal=0.6, tex="metal")
    h = 8.0
    cyl(0, 0, 0, 0.6, 0.36, mc, n=8)
    cyl(0, 0, 0.6, h, 0.30, mc, n=8, r1=0.2)
    # screen-right is world (-x, +y); screen-left (+x, -y)
    sx, sy = (-0.707, 0.707) if side == "right" else (0.707, -0.707)
    L = 2.0
    pts = [(0, 0, h - 0.3)]
    for i in range(1, 7):
        t = i / 6
        pts.append((sx * L * t, sy * L * t, h - 0.3 + math.sin(t * math.pi / 2) * 0.7))
    for p0, p1 in zip(pts, pts[1:]):
        limb(p0, p1, 0.14, 0.12, ms, n=6)
    hx, hy, hz = pts[-1]
    box(hx - 0.55, hy - 0.4, hz - 0.3, hx + 0.55, hy + 0.4, hz + 0.1, ms)
    box(hx - 0.45, hy - 0.32, hz - 0.42, hx + 0.45, hy + 0.32, hz - 0.3, mat("#f0d088", emit=2.0, tex="flat"))


def build(kind, **kw):
    KINDS[kind](**kw)
