"""Soviet rail track: crushed-stone ballast, concrete sleepers, rusty broad-gauge rails.

Track pieces run between tile-edge midpoints; every piece is built flat, extended a little past
the tile edges (infra_post.py cuts the sprite to the tile outline) and draped over the slope.
Sleepers sit at half a spacing from each tile edge, so they continue evenly into the neighbours.
"""
import math
import random
import bpy
import kit
from kit import mat, box, cyl, rod, limb
from models.infra import TILE, LEVEL, gmat, drape, new_objs, height, KINDS, kind

# track centre lines (OpenTTD Track: X, Y, Upper = N corner, Lower = S, Left = W, Right = E)
TRACKS = {"x": ((0.0, 8.0), (16.0, 8.0)), "y": ((8.0, 0.0), (8.0, 16.0)),
          "upper": ((0.0, 8.0), (8.0, 0.0)), "lower": ((16.0, 8.0), (8.0, 16.0)),
          "left": ((8.0, 0.0), (16.0, 8.0)), "right": ((0.0, 8.0), (8.0, 16.0))}

BALLAST, BALLAST_DIRT = "#4e4840", "#36302a"
SLEEPER, SLEEPER_WOOD = "#a29e94", "#4a3a2c"
RAIL_SIDE, RAIL_TOP = "#3e3430", "#d4d4d0"

BH = 0.35          # ballast top
HALF_BOTTOM, HALF_TOP = 2.7, 1.95
GAUGE = 1.9        # rail centre to rail centre (broad gauge, exaggerated like everything in TTD)
SLEEPER_LEN, SLEEPER_W = 3.3, 0.45
SPACING = 1.33


class Mesh:
    """Collects quads for one material into a single object (fast to render)."""

    def __init__(self, m, name="part"):
        self.v, self.f, self.m, self.name = [], [], m, name

    def quad(self, a, b, c, d):
        n = len(self.v)
        self.v += [a, b, c, d]
        self.f.append((n, n + 1, n + 2, n + 3))

    def obox(self, cx, cy, ux, uy, hl, hw, z0, z1):
        """Box centred at (cx, cy), half length hl along unit (ux, uy), half width hw across."""
        nx, ny = -uy, ux
        p = [(cx + sx * hl * ux + sy * hw * nx, cy + sx * hl * uy + sy * hw * ny) for sx, sy in
             ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        lo = [(x, y, z0) for x, y in p]
        hi = [(x, y, z1) for x, y in p]
        self.quad(hi[0], hi[1], hi[2], hi[3])
        for i in range(4):
            j = (i + 1) % 4
            self.quad(lo[i], lo[j], hi[j], hi[i])

    def done(self):
        if not self.f:
            return None
        return kit.mesh(self.v, self.f, self.m, self.name)


def ext(path, e=1.2):
    (x0, y0), (x1, y1) = path
    L = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    return (x0 - ux * e, y0 - uy * e), (x1 + ux * e, y1 + uy * e), ux, uy, L


def ballast(path, zoff, m, dirt=None, rnd=None):
    a, b, ux, uy, L = ext(path)
    nx, ny = -uy, ux
    mb = Mesh(m, "ballast")
    z0, z1 = zoff, BH + zoff
    pts = lambda p, h, z: (p[0] + nx * h, p[1] + ny * h, z)
    # top, two slopes
    mb.quad(pts(a, -HALF_TOP, z1), pts(b, -HALF_TOP, z1), pts(b, HALF_TOP, z1), pts(a, HALF_TOP, z1))
    mb.quad(pts(a, HALF_TOP, z1), pts(b, HALF_TOP, z1), pts(b, HALF_BOTTOM, z0), pts(a, HALF_BOTTOM, z0))
    mb.quad(pts(a, -HALF_BOTTOM, z0), pts(b, -HALF_BOTTOM, z0), pts(b, -HALF_TOP, z1), pts(a, -HALF_TOP, z1))
    mb.done()
    if dirt is not None:
        # oil and rust stain between the rails
        md = Mesh(dirt, "stain")
        md.quad(pts(a, -0.75, z1 + 0.004), pts(b, -0.75, z1 + 0.004), pts(b, 0.75, z1 + 0.004), pts(a, 0.75, z1 + 0.004))
        md.done()


def sleepers_rails(path, zoff=0.0, wood=False):
    a, b, ux, uy, L = ext(path, 0.0)
    nx, ny = -uy, ux
    n = max(1, round(L / SPACING))
    sp = L / n
    ms = Mesh(gmat(SLEEPER_WOOD if wood else SLEEPER, "concrete"), "sleepers")
    k = -2
    while k < n + 2:
        t = (k + 0.5) * sp
        cx, cy = a[0] + ux * t, a[1] + uy * t
        ms.obox(cx, cy, nx, ny, SLEEPER_LEN / 2, SLEEPER_W / 2, BH - 0.12 + zoff, BH + 0.08 + zoff)
        k += 1
    ms.done()
    a2, b2, _, _, _ = ext(path, 1.4)
    cx, cy = (a2[0] + b2[0]) / 2, (a2[1] + b2[1]) / 2
    hl = math.hypot(b2[0] - a2[0], b2[1] - a2[1]) / 2
    mr, mt = Mesh(mat(RAIL_SIDE, rough=0.7, metal=0.4, tex="metal"), "rail"), Mesh(gmat(RAIL_TOP, "flat"), "railtop")
    for s in (-1, 1):
        ox, oy = cx + nx * s * GAUGE / 2, cy + ny * s * GAUGE / 2
        mr.obox(ox, oy, ux, uy, hl, 0.12, BH + 0.08 + zoff, BH + 0.26 + zoff)
        mt.obox(ox, oy, ux, uy, hl, 0.10, BH + 0.26 + zoff, BH + 0.28 + zoff)
    mr.done()
    mt.done()


def hull(points):
    pts = sorted(set(points))
    if len(pts) < 3:
        return pts
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], p) <= 0:
            hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]


def junction_fill(tracks, m):
    """Ballast between the tracks of a junction (no grass islands inside)."""
    from models.infra import poly
    pts = []
    for t in tracks:
        (x0, y0), (x1, y1) = TRACKS[t]
        L = math.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / L, (y1 - y0) / L
        nx, ny = -uy, ux
        for (x, y) in ((x0, y0), (x1, y1)):
            for s in (-HALF_TOP, HALF_TOP):
                pts.append((round(x + nx * s, 4), round(y + ny * s, 4)))
    poly(hull(pts), BH - 0.012, m, "fill")


def weeds(path, rnd, m, n=6):
    a, b, ux, uy, L = ext(path, 0.0)
    nx, ny = -uy, ux
    mw = Mesh(m, "weeds")
    for i in range(n):
        t = rnd.uniform(0.5, L - 0.5)
        s = rnd.choice((-1, 1)) * rnd.uniform(1.9, 2.6)
        cx, cy = a[0] + ux * t + nx * s, a[1] + uy * t + ny * s
        mw.obox(cx, cy, ux, uy, rnd.uniform(0.2, 0.5), rnd.uniform(0.15, 0.35), 0.0, BH * 0.7)
    mw.done()


@kind
def track(tracks=("x",), slope=0, parts="all", seed=0, wood=False):
    """parts: all (ballast + sleepers + rails), ballast (junction ground), rails (overlay)."""
    before = set(bpy.data.objects)
    rnd = random.Random(seed * 13 + slope)
    mb = gmat(BALLAST, "gravel")
    md = gmat(BALLAST_DIRT, "gravel")
    if len(tracks) > 2 or parts == "ballast":
        junction_fill(tracks, mb)
    for i, t in enumerate(tracks):
        p = TRACKS[t]
        if parts in ("all", "ballast"):
            ballast(p, i * 0.004, mb, md if parts == "all" else None, rnd)
            weeds(p, rnd, gmat("#5c6a3a", "grass"), n=4)
        if parts in ("all", "rails"):
            sleepers_rails(p, i * 0.004, wood)
    drape(new_objs(before), slope)


def swap_xy(objs):
    """Mirror built geometry over x == y (rail axis X <-> Y), keeping faces outward."""
    import bmesh
    for o in objs:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        for v in bm.verts:
            v.co.x, v.co.y = v.co.y, v.co.x
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        bm.to_mesh(o.data)
        bm.free()
        o.data.update()


def boom(px, py, dirx, diry, length, closed, z=1.0):
    """Red and white striped barrier arm from pivot (px, py, z): lowered along (dirx, diry), or up."""
    mr, mw = mat("#c02818", tex="flat"), mat("#e8e8e0", tex="flat")
    seg = 0.7
    n = int(length / seg)
    for i in range(n):
        m = mr if i % 2 == 0 else mw
        a, b = i * seg, (i + 1) * seg
        if closed:
            x0, y0 = px + dirx * a, py + diry * a
            x1, y1 = px + dirx * b, py + diry * b
            box(min(x0, x1) - 0.12 * abs(diry), min(y0, y1) - 0.12 * abs(dirx), z - 0.12,
                max(x0, x1) + 0.12 * abs(diry), max(y0, y1) + 0.12 * abs(dirx), z + 0.12, m)
        else:
            box(px - 0.12, py - 0.12, z + a, px + 0.12, py + 0.12, z + b, m)


def crossing_post(x, y, face, closed):
    """Barrier drive box with the lamp head: two red lamps facing the road traffic (face = +1/-1 in y)."""
    mg = mat("#7c7c74", tex="panel")
    box(x - 0.45, y - 0.35, 0, x + 0.45, y + 0.35, 1.1, mat("#d8d4c8", tex="plain"))      # mechanism cabinet
    box(x - 0.47, y - 0.37, 0.55, x + 0.47, y + 0.37, 0.75, mat("#c02818", tex="flat"))
    cyl(x, y, 1.1, 3.2, 0.11, mg, n=8)
    box(x - 0.8, y - 0.08, 2.4, x + 0.8, y + 0.08, 2.9, mat("#202020", tex="flat"))       # lamp plate
    lit = mat("#ff3020", emit=6.0, tex="flat") if closed else mat("#5c2018", tex="flat")
    for dx in (-0.45, 0.45):
        box(x + dx - 0.18, y + face * 0.08, 2.47, x + dx + 0.18, y + face * 0.16, 2.83, lit)
    # St Andrew's cross sign above the lamps: white boards with red edges
    cyl(x, y, 3.2, 4.4, 0.08, mg, n=6)
    for z0, z1 in ((3.35, 4.3), (4.3, 3.35)):
        rod(x - 0.7, y + face * 0.15, z0, x + 0.7, y + face * 0.15, z1, 0.1, mat("#f0f0e8", tex="flat"))
        rod(x - 0.7, y + face * 0.05, z0, x + 0.7, y + face * 0.05, z1, 0.13, mat("#b02010", tex="flat"))


@kind
def crossing(axis="x", closed=False, town=False, seed=0):
    """Level crossing ground sprite: the road (Y road for rail axis X) with the track set in
    concrete panels, and four striped barriers (raised, or lowered with the red lamps lit)."""
    from models.infra import road, A, B, poly, rect_pts
    before = set(bpy.data.objects)
    road(bits=5, slope=0, town=town, seed=seed + 40)
    yc = 8.0
    # the track is the plain track's own geometry (ballast, sleepers, rails at the same height and
    # gauge), so the rails continue without a step into the neighbouring track tiles; over the road
    # a concrete crossing deck rises to the rail heads, with ramps down to the road surface
    rnd = random.Random(seed * 13)
    path = TRACKS["x"]
    ballast(path, 0.0, gmat(BALLAST, "gravel"), gmat(BALLAST_DIRT, "gravel"), rnd)
    sleepers_rails(path, 0.0)
    top = BH + 0.25                        # deck surface: rail heads (BH + 0.28) just stand proud
    x0, x1 = A - 0.35, B + 0.35
    w0, w1 = 1.8, 3.2                      # deck half width, ramp foot half width
    mc = gmat("#8a8880", "concrete")
    md = Mesh(mc, "deck")
    md.quad((x0, yc - w0, top), (x1, yc - w0, top), (x1, yc + w0, top), (x0, yc + w0, top))
    md.quad((x0, yc + w0, top), (x1, yc + w0, top), (x1, yc + w1, 0.02), (x0, yc + w1, 0.02))
    md.quad((x0, yc - w1, 0.02), (x1, yc - w1, 0.02), (x1, yc - w0, top), (x0, yc - w0, top))
    for xe in (x0, x1):                    # deck ends facing the track beyond the road
        md.quad((xe, yc - w1, 0.0), (xe, yc - w0, top), (xe, yc + w0, top), (xe, yc + w1, 0.0))
    md.done()
    mj = Mesh(gmat("#5c5a56", "flat"), "joint")
    for xj in (x0 + 0.04, 8.0, x1 - 0.04):
        mj.quad((xj - 0.04, yc - w0, top + 0.004), (xj + 0.04, yc - w0, top + 0.004),
                (xj + 0.04, yc + w0, top + 0.004), (xj - 0.04, yc + w0, top + 0.004))
    mj.done()
    # rails over the deck again (the deck hides the sleepers, not the rail heads)
    mr, mt = Mesh(mat(RAIL_SIDE, rough=0.7, metal=0.4, tex="metal"), "rail"), Mesh(gmat(RAIL_TOP, "flat"), "railtop")
    for sgn in (-1, 1):
        mr.obox(8.0, yc + sgn * GAUGE / 2, 1, 0, (x1 - x0) / 2, 0.12, top - 0.02, BH + 0.26)
        mt.obox(8.0, yc + sgn * GAUGE / 2, 1, 0, (x1 - x0) / 2, 0.10, BH + 0.26, BH + 0.28)
    mr.done()
    mt.done()
    # barriers: posts outside the road on both sides of the track, arms over their half of the road
    for (py, face) in ((3.0, -1), (13.0, 1)):
        for (px, d) in ((A - 0.9, 1), (B + 0.9, -1)):
            crossing_post(px, py, face, closed)
            boom(px, py, d, 0, 8.0 - px if d > 0 else px - 8.0, closed, z=1.0)
    if axis == "y":
        swap_xy(new_objs(before))


@kind
def fence(axis="x", rise=0, diag=None):
    """Railway boundary fence (concrete posts, wire strands) along a tile edge line through the
    origin: axis x (0..16 along x) or y; rise = +1 / -1 levels over its length; diag = 'vert'
    (along the N-S diagonal) or 'horz' (W-E diagonal), both through the origin."""
    mc = mat("#a8a49a", tex="panel")
    mw = gmat("#5c5c58", "flat")
    if diag:
        if diag == "vert":                 # x == y line through the tile centre: from -8,-8 to 8,8
            p0, p1 = (-8.0, -8.0), (8.0, 8.0)
        else:                              # W-E line: from (8, -8) to (-8, 8)
            p0, p1 = (8.0, -8.0), (-8.0, 8.0)
        z0 = z1 = 0.0
    else:
        p0, p1 = ((0.0, 0.0), (TILE, 0.0)) if axis == "x" else ((0.0, 0.0), (0.0, TILE))
        z0, z1 = 0.0, rise * LEVEL
    L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    n = max(1, round(L / 2.67))
    for k in range(n):
        t = (k + 0.5) / n
        x, y, z = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t, z0 + (z1 - z0) * t
        box(x - 0.11, y - 0.11, z - 0.2, x + 0.11, y + 0.11, z + 1.4, mc)
    for h in (0.5, 0.9, 1.3):
        limb((p0[0], p0[1], z0 + h), (p1[0], p1[1], z1 + h), 0.05, 0.05, mw, n=4, smooth=False)


FACING = {"SW": (1, 0), "NE": (-1, 0), "SE": (0, 1), "NW": (0, -1),
          "E": (-1, 1), "W": (1, -1), "S": (1, 1), "N": (-1, -1)}


@kind
def signal(face="SW", green=False):
    """Soviet colour-light signal: mast with a ladder, black backboard with green, yellow and
    red lamps under visors; the lamps face `face` (towards the trains it protects)."""
    before = set(bpy.data.objects)
    _signal(face, green)
    from mathutils import Matrix
    for o in new_objs(before):
        o.matrix_world = Matrix.Scale(1.45, 4) @ o.matrix_world


def _signal(face, green):
    fx, fy = FACING[face]
    L = math.hypot(fx, fy)
    fx, fy = fx / L, fy / L
    sx, sy = -fy, fx                        # sideways along the backboard
    mm = mat("#8c8c88", rough=0.5, metal=0.5, tex="metal")
    box(-0.35, -0.35, 0, 0.35, 0.35, 0.4, mat("#9c988e", tex="panel"))
    cyl(0, 0, 0.4, 6.4, 0.13, mm, n=8)
    # ladder on the back of the mast
    for k in range(9):
        z = 0.8 + k * 0.6
        rod(-fx * 0.25 - sx * 0.18, -fy * 0.25 - sy * 0.18, z, -fx * 0.25 + sx * 0.18, -fy * 0.25 + sy * 0.18, z, 0.025, mm)
    for side in (-0.18, 0.18):
        rod(-fx * 0.25 + sx * side, -fy * 0.25 + sy * side, 0.6, -fx * 0.25 + sx * side, -fy * 0.25 + sy * side, 5.6, 0.03, mm)
    # backboard (rounded at the ends: a box and two cylinders) and the lamp head
    bx, by = fx * 0.25, fy * 0.25
    black = mat("#1c1c1c", rough=0.6, tex="flat")
    hz0, hz1 = 4.0, 6.0
    ob = box(-0.08, -0.45, hz0, 0.08, 0.45, hz1, black)
    ob.rotation_euler = (0, 0, math.atan2(fy, fx))
    ob.location = (bx, by, 0)
    for z in (hz0, hz1):
        limb((bx - sx * 0.45, by - sy * 0.45, z), (bx + sx * 0.45, by + sy * 0.45, z), 0.0, 0.0, black)
        limb((bx - fx * 0.08, by - fy * 0.08, z), (bx + fx * 0.08, by + fy * 0.08, z), 0.45, 0.45, black, n=12)
    lamps = (("#40d060", 5.45, green), ("#e8c040", 5.0, False), ("#ff3020", 4.55, not green))
    for col, z, lit in lamps:
        m = mat(col, emit=8.0, tex="flat") if lit else mat("#2a2a26", rough=0.2, tex="flat")
        limb((bx + fx * 0.08, by + fy * 0.08, z), (bx + fx * 0.12, by + fy * 0.12, z), 0.17, 0.17, m, n=10)
        # visor
        limb((bx + fx * 0.08, by + fy * 0.08, z + 0.2), (bx + fx * 0.4, by + fy * 0.4, z + 0.2), 0.05, 0.05, black, n=6)
    # little white number plate under the head
    pb = box(-0.03, -0.2, 3.5, 0.03, 0.2, 3.85, mat("#e8e8e0", tex="flat"))
    pb.rotation_euler = (0, 0, math.atan2(fy, fx))
    pb.location = (fx * 0.15, fy * 0.15, 0)


def build(kind, **kw):
    KINDS[kind](**kw)
