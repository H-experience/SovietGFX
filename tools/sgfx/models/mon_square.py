"""The two little town squares: the fountain (1455) and the park sculpture, the girl with an oar (1454).

Both are laid out in tile metres (0..16 from the tile's north corner). OpenTTD draws these two house sprites at a sub-tile
offset (town_land.h, tile_boxes.json), so _square() moves the finished model back by it: without that the square hangs over
the road in front and leaves a strip of bare ground behind. Water, blossoms and gravel are many small solids: at 4x they are
about a pixel each, so the anti-aliasing makes the spray translucent.
"""
import functools, math, random
import bpy
import kit
from kit import mat, mesh
from mathutils import Matrix, Vector, noise
from models import terrain_trees, treeplace, site

E = 0.15                       # the paving ends this far inside the tile
STONE = "#d6cdb8"              # cast stone, warm white


def _square(dx, dy):
    """Decorator: a builder in tile metres; the result is shifted to the slot's sprite origin (dx, dy)."""
    def deco(fn):
        @functools.wraps(fn)
        def run(stage=3):
            before = set(bpy.data.objects)
            fn()
            for o in bpy.data.objects:
                if o not in before:
                    o.matrix_world = Matrix.Translation((-dx, -dy, 0)) @ o.matrix_world
        return site.apart(run)
    return deco


# ---- small tools ---------------------------------------------------------------------------

def _painted(rough=0.9, spec=0.3):
    """A material that shows the mesh's own face colours (attribute "c")."""
    name = "painted_%.2f_%.2f" % (rough, spec)
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = spec
    a = nt.nodes.new("ShaderNodeAttribute")
    a.attribute_name = "c"
    nt.links.new(a.outputs["Color"], b.inputs["Base Color"])
    return m


class Bits:
    """Collects faces with a colour each into one object."""

    def __init__(self, rough=0.9, spec=0.3):
        self.v, self.f, self.c, self.m = [], [], [], _painted(rough, spec)

    def add(self, verts, faces, col):
        o = len(self.v)
        self.v += [tuple(p) for p in verts]
        for f in faces:
            self.f.append(tuple(i + o for i in f))
            self.c.append(col)

    def grain(self, p, r, col, along=None, stretch=1.0):
        """An eight-sided grain or drop, stretched along a direction (a drop's flight)."""
        p = Vector(p)
        d = Vector(along).normalized() if along is not None and Vector(along).length > 1e-6 else Vector((0, 0, 1))
        u = d.orthogonal().normalized()
        w = d.cross(u)
        vs = [p + d * r * stretch, p + u * r, p + w * r, p - u * r, p - w * r, p - d * r * stretch]
        self.add(vs, [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4)], col)

    def flush(self, name="bits", smooth=False):
        if not self.f:
            return None
        ob = mesh(self.v, self.f, self.m, name)
        at = ob.data.attributes.new("c", "FLOAT_COLOR", "FACE")
        at.data.foreach_set("color", [x for c in self.c for x in (c[0], c[1], c[2], 1.0)])
        if smooth:
            ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
        return ob


def _c(h, k=1.0):
    return tuple(v * k for v in kit.hexrgb(h))


def _mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(p + (q - p) * t for p, q in zip(a, b))


def lathe(cx, cy, prof, m, n=72, flute=0, depth=0.0, z0=0.0):
    """A turned body: prof = [(r, z, fluted 0..1)]; flute ribs of `depth` run round where the third value says so."""
    vs, fs = [], []
    for p in prof:
        r, z, k = p if len(p) == 3 else (*p, 0.0)
        for i in range(n):
            a = 2 * math.pi * i / n
            q = r * (1 + depth * k * (abs(math.cos(a * flute / 2)) - 0.6)) if flute else r
            vs.append((cx + q * math.cos(a), cy + q * math.sin(a), z0 + z))
    for j in range(len(prof) - 1):
        for i in range(n):
            a, b = j * n + i, j * n + (i + 1) % n
            fs.append((a, b, b + n, a + n))
    fs.append(tuple(range(n - 1, -1, -1)))
    fs.append(tuple(range((len(prof) - 1) * n, len(prof) * n)))
    return mesh(vs, fs, m, "lathe")


def slabs(inside, z=0.05, size=1.0, cols=("#a19a90", "#988f86", "#a9a298", "#93897f"), seed=3, x0=E, x1=16 - E):
    """Square paving slabs, each its own shade, on a dark bed; inside(x, y) says where."""
    rnd = random.Random(seed)
    B = Bits(0.92)
    n = int(round((x1 - x0) / size))
    s, g = (x1 - x0) / n, 0.03
    for i in range(n):
        for j in range(n):
            ax, ay = x0 + i * s, x0 + j * s
            if inside(ax + s / 2, ay + s / 2):
                gx0, gy0 = (0 if i == 0 else g), (0 if j == 0 else g)
                gx1, gy1 = (0 if i == n - 1 else g), (0 if j == n - 1 else g)
                zz = z + rnd.uniform(0, 0.012)
                B.add([(ax + gx0, ay + gy0, zz), (ax + s - gx1, ay + gy0, zz), (ax + s - gx1, ay + s - gy1, zz),
                       (ax + gx0, ay + s - gy1, zz)], [(0, 1, 2, 3)], _c(rnd.choice(cols), rnd.uniform(0.72, 0.8)))
    B.flush("slabs")


def ring_slabs(cx, cy, r0, r1, rows, z, cols, seed=5, gap=0.025, size=0.95):
    """Paving laid in rings round a centre."""
    rnd = random.Random(seed)
    B = Bits(0.9)
    w = (r1 - r0) / rows
    for k in range(rows):
        a0, a1 = r0 + k * w + gap, r0 + (k + 1) * w - gap
        n = int(2 * math.pi * a1 / size)
        for i in range(n):
            t0, t1 = 2 * math.pi * (i + k * 0.5) / n + gap / a1, 2 * math.pi * (i + 1 + k * 0.5) / n - gap / a1
            pts = [(a0, t0), (a1, t0), (a1, (t0 + t1) / 2), (a1, t1), (a0, t1), (a0, (t0 + t1) / 2)]
            B.add([(cx + r * math.cos(t), cy + r * math.sin(t), z) for r, t in pts], [tuple(range(6))],
                  _c(rnd.choice(cols), rnd.uniform(0.74, 0.82)))
    B.flush("ringslabs")


def _area(poly):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1])) / 2


def _inside(poly, x, y):
    c = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            c = not c
    return c


def _edge(poly, x, y):
    best = 1e9
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        dx, dy = x1 - x0, y1 - y0
        t = max(0, min(1, ((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy + 1e-9)))
        best = min(best, math.hypot(x - x0 - t * dx, y - y0 - t * dy))
    return best


def kerb(poly, w=0.2, h=0.22, col="#c4bfb2"):
    """A low kerb along the edge of a polygon (counter-clockwise), standing on its inner side."""
    if _area(poly) < 0:
        poly = poly[::-1]
    n = len(poly)
    inner = []
    for i in range(n):
        p, q, r = Vector(poly[i - 1]), Vector(poly[i]), Vector(poly[(i + 1) % n])
        a, b = (q - p).normalized(), (r - q).normalized()
        na, nb = Vector((-a.y, a.x)), Vector((-b.y, b.x))
        k = (na + nb).normalized()
        inner.append(q + k * (w / max(0.5, k.dot(na))))
    vs = [(*p, 0) for p in poly] + [(*p, h) for p in poly] + [(p.x, p.y, h) for p in inner] + [(p.x, p.y, 0) for p in inner]
    fs = []
    for i in range(n):
        j = (i + 1) % n
        for k in range(3):
            fs.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
    return mesh(vs, fs, mat(col, tex="plaster"), "kerb")


LEAF = ("#4a6424", "#56702a", "#3e561e")


def planting(poly, seed, zones, z=0.15, h=0.3, step=0.11, soil="#4a3626", leaf=LEAF, density=1.0):
    """A planted bed: a soil mound, a low carpet of leaves, and blossoms in drifts. zones(x, y, edge distance) gives the
    blossom colours there (a tuple of hex colours) or None for leaves only."""
    rnd = random.Random(seed)
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    mesh([(*p, z) for p in poly], [tuple(range(len(poly)))] if _area(poly) > 0 else [tuple(range(len(poly) - 1, -1, -1))],
         mat(soil, tex="roof"), "soil")
    L = terrain_trees.Leaves()
    mats = terrain_trees.leafmats(leaf)
    B = Bits(0.8, 0.1)
    x = min(xs)
    while x < max(xs):
        y = min(ys)
        while y < max(ys):
            px, py = x + rnd.uniform(-0.05, 0.05), y + rnd.uniform(-0.05, 0.05)
            y += step
            if not _inside(poly, px, py) or rnd.random() > density:
                continue
            e = _edge(poly, px, py)
            if e < 0.2:
                continue
            lump = 0.5 + 0.5 * noise.noise(Vector((px * 1.9, py * 1.9, seed)))
            hh = h * min(1.0, 0.35 + e * 1.0) * (0.65 + 0.7 * lump)
            for q in range(3):                                            # leaves, facing up and out
                n = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(0.5, 1.4)))
                L.card(rnd.choice(mats), Vector((px, py, z + hh * rnd.uniform(0.35, 0.9))), n, rnd.uniform(0.14, 0.24), rnd)
            cols = zones(px, py, e)
            if cols and rnd.random() < 0.62 * (0.5 + lump):
                c = _c(rnd.choice(cols), rnd.uniform(0.8, 1.0))
                p = Vector((px, py, z + hh + rnd.uniform(0.0, 0.07)))
                r, t0 = rnd.uniform(0.06, 0.095), rnd.uniform(0, 6)
                tilt = Vector((rnd.uniform(-0.5, 0.7), rnd.uniform(-0.5, 0.7), 1)).normalized()
                u = tilt.orthogonal().normalized()
                w = tilt.cross(u)
                rim = [p + (u * math.cos(t0 + k * 1.2566) + w * math.sin(t0 + k * 1.2566)) * r for k in range(5)]
                B.add([p - tilt * 0.03] + rim, [(0, k + 1, (k + 1) % 5 + 1) for k in range(5)], c)
        x += step
    L.flush()
    B.flush("blossom")


def lawn(poly, seed, z=0.12, cols=("#5c7030", "#667a36", "#52662a")):
    """Mown grass: a soft uneven green with short blades."""
    rnd = random.Random(seed)
    mesh([(*p, z) for p in poly], [tuple(range(len(poly)))] if _area(poly) > 0 else [tuple(range(len(poly) - 1, -1, -1))],
         terrain_trees.leafmat(cols[2]), "lawn")
    L, mats = terrain_trees.Leaves(), terrain_trees.leafmats(cols)
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    for _ in range(int(abs(_area(poly)) * 70)):
        px, py = rnd.uniform(min(xs), max(xs)), rnd.uniform(min(ys), max(ys))
        if _inside(poly, px, py) and _edge(poly, px, py) > 0.15:
            t = noise.noise(Vector((px * 0.8, py * 0.8, seed))) + rnd.uniform(-0.35, 0.35)
            L.card(mats[0 if abs(t) < 0.2 else 1 if t > 0 else 2], Vector((px, py, z + 0.05)),
                   Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 1.2)), rnd.uniform(0.12, 0.2), rnd)
    L.flush()


def hedge(x0, y0, x1, y1, h, seed, cols=("#3c5222", "#465e28", "#33481c")):
    """A clipped hedge: a leafy box with a slightly ragged skin."""
    rnd = random.Random(seed)
    L, mats = terrain_trees.Leaves(), terrain_trees.leafmats(cols)
    kit.box(x0 + 0.08, y0 + 0.08, 0.05, x1 - 0.08, y1 - 0.08, h - 0.08, terrain_trees.leafmat("#2c3e18"))
    def skin(n, count, f):
        for _ in range(count):
            L.card(rnd.choice(mats), Vector(f(rnd.random(), rnd.random())) + Vector([rnd.gauss(0, 0.05) for _ in range(3)]),
                   Vector(n) + Vector([rnd.uniform(-0.7, 0.7) for _ in range(3)]), rnd.uniform(0.16, 0.27), rnd)
    dx, dy = x1 - x0, y1 - y0
    skin((0, 0, 1), int(dx * dy * 75), lambda a, b: (x0 + dx * a, y0 + dy * b, h))
    skin((1, 0, 0), int(dy * h * 75), lambda a, b: (x1, y0 + dy * a, h * b))
    skin((0, 1, 0), int(dx * h * 75), lambda a, b: (x0 + dx * a, y1, h * b))
    L.flush()


def park_bench(x, y, ang, length=2.3, wood="#b08a58"):
    """The Soviet garden bench: a curved seat and back of slats on three cast-iron frames. ang: where the sitter looks."""
    before = set(bpy.data.objects)
    w, iron = mat(wood, rough=0.6, tex="flat"), mat("#2c302c", rough=0.6, metal=0.4)
    prof = [(0.52, 0.42), (0.40, 0.46), (0.27, 0.45), (0.14, 0.43), (0.02, 0.56), (-0.05, 0.71), (-0.10, 0.86), (-0.13, 1.0)]
    for i, (u, z) in enumerate(prof):
        if i < 4:
            kit.box(u - 0.05, -length / 2, z - 0.02, u + 0.05, length / 2, z + 0.02, w)
        else:
            kit.box(u - 0.02, -length / 2, z - 0.05, u + 0.02, length / 2, z + 0.05, w)
    for v in (-length / 2 + 0.2, 0, length / 2 - 0.2):
        for a, b in zip(prof, prof[1:]):
            kit.rod(a[0], v, a[1] - 0.05, b[0], v, b[1] - 0.05, 0.03, iron)
        kit.rod(0.45, v, 0.0, 0.38, v, 0.42, 0.035, iron)
        kit.rod(-0.12, v, 0.0, 0.08, v, 0.45, 0.035, iron)
    m = Matrix.Translation((x, y, 0.06)) @ Matrix.Rotation(ang, 4, "Z")
    for o in bpy.data.objects:
        if o not in before:
            o.matrix_world = m @ o.matrix_world


# ---- the fountain ------------------------------------------------------------------------------

G = 9.81


def _spray(B, rnd, p, v, r, t1, white=(0.86, 0.93, 0.98), breakup=0.45, dens=1.0, spread=0.05, z_end=None):
    """One jet: a thread of water that breaks into drops on its way. p start, v speed (m/s), r thickness, t1 seconds."""
    p, v = Vector(p), Vector(v)
    t, dt = 0.0, 0.018
    while t < t1:
        k = t / t1
        q = p + v * t + Vector((0, 0, -G / 2 * t * t))
        d = v + Vector((0, 0, -G * t))
        if z_end is not None and q.z < z_end and d.z < 0:
            break
        if k < breakup:
            B.grain(q, r * rnd.uniform(0.8, 1.1), white, d, max(1.0, d.length * dt / r * 0.8))
        else:
            j = (k - breakup) / (1 - breakup)
            for _ in range(2 if rnd.random() < dens else 1):
                o = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))) * spread * (0.4 + 1.6 * j)
                B.grain(q + o, r * rnd.uniform(0.45, 1.0), white, d, rnd.uniform(1.2, 2.4))
        t += dt
    return p + v * t + Vector((0, 0, -G / 2 * t * t))


def pool(cx, cy, r, z, splashes, seed, deep="#34525c", light="#7d9ea2", n=230, froth=1.0):
    """A water surface painted with ripples round the points where water lands (x, y, foam radius) and with foam there."""
    B = Bits(0.12, 0.5)
    deep, light, foam = _c(deep), _c(light), (0.80, 0.88, 0.92)
    s = 2 * r / n

    def height(x, y):
        h = 0.35 * noise.noise(Vector((x * 1.3, y * 1.3, seed))) + 0.25 * noise.noise(Vector((x * 3.1, y * 3.1, seed + 9)))
        for (sx, sy, sr) in splashes:
            d = math.hypot(x - sx, y - sy)
            if d < 2.6:
                h += 0.5 * math.cos(d * 2 * math.pi / 0.55) * math.exp(-d / 0.8) * min(1.0, sr / 0.3)
        return h
    H = {}
    for i in range(n + 1):
        for j in range(n + 1):
            x, y = cx - r + i * s, cy - r + j * s
            if math.hypot(x - cx, y - cy) < r + 2 * s:
                H[i, j] = height(x, y)
    for (i, j), h in H.items():
        x, y = cx - r + (i + 0.5) * s, cy - r + (j + 0.5) * s
        if math.hypot(x - cx, y - cy) > r or (i + 1, j) not in H or (i, j + 1) not in H:
            continue
        slope = (h - H[i + 1, j] + (h - H[i, j + 1]) * 0.4) / s
        d = math.hypot(x - cx, y - cy)
        c = _mix(deep, light, 0.30 + 0.16 * slope + 0.30 * max(0, d / r - 0.75) * 4)
        f = 0.0
        for (sx, sy, sr) in splashes:
            q = math.hypot(x - sx, y - sy) / sr
            if q < 1.8:
                f = max(f, 1.35 - q + 0.7 * noise.noise(Vector((x * 6, y * 6, seed + 3))))
        c = _mix(c, foam, min(1.0, max(0.0, f)) * froth)
        a, b = cx - r + i * s, cy - r + j * s
        B.add([(a, b, z), (a + s, b, z), (a + s, b + s, z), (a, b + s, z)], [(0, 1, 2, 3)], c)
    return B.flush("pool")


def sheaf(cx, cy, z0, z1, m, seed=4, r=0.42):
    """A bound sheaf of wheat: stalks spreading below and above the band, heavy ears bending out at the top."""
    rnd = random.Random(seed)
    zb = z0 + (z1 - z0) * 0.42
    for ring, cnt in ((1.0, 16), (0.6, 9)):
        for i in range(cnt):
            a = 2 * math.pi * (i + 0.5 * ring) / cnt
            c, s = math.cos(a), math.sin(a)
            foot = (cx + c * r * 0.95 * ring, cy + s * r * 0.95 * ring, z0)
            mid = (cx + c * r * 0.52 * ring, cy + s * r * 0.52 * ring, zb)
            top = (cx + c * r * 1.15 * ring, cy + s * r * 1.15 * ring, z0 + (z1 - z0) * 0.78)
            ear = (cx + c * r * 1.75 * ring, cy + s * r * 1.75 * ring, z1 + 0.05 * rnd.random() + 0.12 * (1 - ring))
            kit.limb(foot, mid, 0.06, 0.05, m, n=6)
            kit.limb(mid, top, 0.05, 0.06, m, n=6)
            kit.limb(top, ear, 0.115, 0.03, m, n=6)
    kit.cyl(cx, cy, zb - 0.09, zb + 0.09, r * 0.68, m, n=16)


@_square(3, 3)
def fountain():
    """Fountain slot (1455): a town square of the late Stalin years. A round basin with a moulded kerb, a fluted bowl on a
    stout foot, a gilded sheaf of wheat that carries the upper bowl and a plume of water above it all; thin arcs from the
    kerb. Four beds of salvia and alyssum fill the corners, benches stand on the far sides."""
    cx = cy = 8.0
    rnd = random.Random(11)
    stone, stone2 = mat(STONE, rough=0.7), mat("#beb4a0", rough=0.75)
    kit.box(E, E, 0, 16 - E, 16 - E, 0.03, mat("#5e5850", tex="roof"))
    slabs(lambda x, y: math.hypot(x - cx, y - cy) > 6.6, z=0.05, size=1.3)
    ring_slabs(cx, cy, 5.3, 6.95, 2, 0.07, ("#b8a894", "#ae9c88", "#bfb09c"))
    # the basin
    lathe(cx, cy, [(5.65, 0.0), (5.65, 0.16), (5.4, 0.18), (5.4, 0.24), (5.28, 0.3), (5.22, 0.52), (5.36, 0.6), (5.38, 0.72),
                   (5.3, 0.78), (4.86, 0.78), (4.8, 0.72), (4.78, 0.40)], stone, n=96)
    # bowls and foot
    lathe(cx, cy, [(1.5, 0.3), (1.5, 0.62), (1.3, 0.7), (1.05, 0.8, 1), (0.82, 1.1, 1), (0.78, 1.55, 1), (0.95, 1.75, 1), (1.6, 1.98, 1),
                   (2.15, 2.35, 1), (2.32, 2.62, 1), (2.45, 2.68), (2.47, 2.86), (2.25, 2.9), (2.14, 2.74)], stone, flute=20, depth=0.12, n=96)
    lathe(cx, cy, [(0.66, 2.7), (0.66, 3.0), (0.54, 3.06)], stone2, n=32)
    gold = mat("#c89a34", rough=0.35, metal=0.55, tex="flat")
    sheaf(cx, cy, 3.0, 4.95, gold, r=0.46)
    lathe(cx, cy, [(0.3, 4.7), (0.5, 4.88, 1), (0.9, 5.02, 1), (1.12, 5.22, 1), (1.22, 5.26), (1.22, 5.4), (1.06, 5.42),
                   (1.0, 5.32)], stone, flute=16, depth=0.12, n=64)
    kit.cyl(cx, cy, 5.2, 5.6, 0.14, gold, n=12)
    # water
    W = Bits(0.35, 0.4)
    white, blue = (0.88, 0.94, 0.98), (0.62, 0.76, 0.84)
    lands = []
    for i in range(230):                                        # the plume: a dense foaming core, drops falling round it
        a, k = rnd.uniform(0, 2 * math.pi), rnd.random()
        out = 0.12 + 0.75 * k * k
        up = 8.2 - 1.9 * k + rnd.uniform(-0.5, 0.2)
        t = rnd.uniform(0.0, 1.0)
        for _ in range(16):
            t = rnd.random() ** 0.8 * (2 * up / G + 0.05)
            q = Vector((cx + out * math.cos(a) * t, cy + out * math.sin(a) * t, 5.6 + up * t - G / 2 * t * t))
            W.grain(q + Vector((rnd.gauss(0, 0.035), rnd.gauss(0, 0.035), 0)), rnd.uniform(0.016, 0.026) + 0.018 * (1 - k), white,
                    (out * math.cos(a), out * math.sin(a), up - G * t), rnd.uniform(1.4, 3.0))
    for i in range(80):                                         # the upper bowl spills over: a thin veil
        a = 2 * math.pi * i / 80 + rnd.uniform(-0.02, 0.02)
        c, s = math.cos(a), math.sin(a)
        v = rnd.uniform(0.75, 1.0)
        _spray(W, rnd, (cx + 1.2 * c, cy + 1.2 * s, 5.4), (v * c, v * s, 0), 0.016, 0.85, white if i % 3 else blue, 0.3, 0.2, 0.03, 2.85)
    for i in range(20):                                         # the lower bowl: a strand from every flute
        a = 2 * math.pi * i / 20
        c, s = math.cos(a), math.sin(a)
        for k in range(3):
            _spray(W, rnd, (cx + 2.45 * c - s * 0.05 * (k - 1), cy + 2.45 * s + c * 0.05 * (k - 1), 2.87), (1.0 * c, 1.0 * s, 0.1),
                   0.02, 0.8, white, 0.35, 0.5, 0.045, 0.62)
        j = rnd.uniform(-0.08, 0.12)
        lands.append((cx + (3.13 + j) * c, cy + (3.13 + j) * s, rnd.uniform(0.10, 0.2)))
    for i in range(16):                                         # arcs from the kerb inwards
        a = 2 * math.pi * (i + 0.5) / 16
        c, s = math.cos(a), math.sin(a)
        kit.cyl(cx + 4.62 * c, cy + 4.62 * s, 0.5, 0.75, 0.06, gold, n=8)
        up, inw = 5.6, 0.95
        e = _spray(W, rnd, (cx + 4.62 * c, cy + 4.62 * s, 0.75), (-inw * c, -inw * s, up), 0.03, 1.3, white, 0.5, 0.9, 0.05, 0.62)
        lands.append((e.x, e.y, rnd.uniform(0.12, 0.22)))
    for (x, y, r) in lands:                                     # splashes
        for _ in range(10):
            a = rnd.uniform(0, 6.283)
            d = abs(rnd.gauss(0, r * 0.8))
            W.grain((x + d * math.cos(a), y + d * math.sin(a), 0.64 + abs(rnd.gauss(0, 0.1))), rnd.uniform(0.02, 0.045), white)
    W.flush("spray")
    pool(cx, cy, 4.8, 0.62, lands, 5)
    pool(cx, cy, 2.2, 2.8, [(cx + 1.7 * math.cos(k * 0.35), cy + 1.7 * math.sin(k * 0.35), 0.22 + 0.12 * math.sin(k * 2.4)) for k in range(18)], 8, n=110, froth=0.55)
    pool(cx, cy, 1.04, 5.35, [(cx, cy, 0.7)], 9, n=50)
    # corner beds: concave towards the basin
    red, wht, yel = ("#a43028", "#8e261e", "#ae3e30"), ("#d8d4c4", "#c8c4b2"), ("#c89c38", "#b88c30")
    for q, (sx, sy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        arc = [(7.15 * math.cos(math.radians(a)), 7.15 * math.sin(math.radians(a))) for a in range(66, 23, -6)]
        poly = arc + [(7.45, 2.75), (7.45, 7.45), (2.75, 7.45)]
        poly = [(cx + sx * u, cy + sy * v) for u, v in poly]
        if _area(poly) < 0:
            poly = poly[::-1]
        kerb(poly, 0.2, 0.26)
        planting(poly, 20 + q, lambda x, y, e: wht if e < 0.52 else red if e < 1.3 else yel, h=0.38)
    park_bench(cx - 7.2, cy, 0.0)
    park_bench(cx, cy - 7.2, math.pi / 2)


# ---- the girl with an oar ---------------------------------------------------------------------------

def _loft(rings, m):
    """A closed skin through rings of equal length."""
    n = len(rings[0])
    vs = [p for r in rings for p in r]
    fs = [tuple(range(n - 1, -1, -1)), tuple(range((len(rings) - 1) * n, len(rings) * n))]
    fs += [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(rings) - 1) for i in range(n)]
    return mesh(vs, fs, m, "flesh")


def _flesh(path, m, n=20):
    """A limb through [(point, radius across, radius deep)], rounded at both ends."""
    P = [Vector(p[0]) for p in path]
    rings = []
    for i, (p, ra, rb) in enumerate(path):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        f = Vector((1, 0, 0))
        f = (f - d * f.dot(d)).normalized() if abs(d.x) < 0.9 else (Vector((0, 0, 1)) - d * d.z).normalized()
        l = d.cross(f)
        rings.append([tuple(Vector(p) + l * (ra * math.cos(2 * math.pi * k / n)) + f * (rb * math.sin(2 * math.pi * k / n))) for k in range(n)])
    return _loft(rings, m)


def girl_with_oar(m):
    """The figure in life size (1.75 m), facing +X, the left hand side +Y: weight on the right leg, the left knee forward,
    the left hand on the hip, the right hand holding an upright oar. A gathered sports blouse with rolled sleeves and a
    heavy knee-long skirt that the wind presses to the thighs and blows out behind her. Built from anatomical masses, fused
    by a voxel remesh, smoothed like plaster; the eye sockets are pressed in afterwards."""
    before = set(bpy.data.objects)
    F = lambda *p: _flesh(p, m)
    B = lambda x, y, z, r, sx=1.0, sy=1.0, sz=1.0: kit.ball(x, y, z, r, m, sx=sx, sy=sy, sz=sz, n=20)
    # legs: thigh, knee, calf, ankle
    F(((0.0, -0.10, 0.92), 0.10, 0.105), ((0.02, -0.10, 0.75), 0.095, 0.10), ((0.03, -0.09, 0.56), 0.072, 0.076), ((0.035, -0.085, 0.48), 0.064, 0.07),
      ((-0.005, -0.08, 0.35), 0.069, 0.078), ((-0.01, -0.075, 0.23), 0.054, 0.058), ((0.0, -0.07, 0.10), 0.040, 0.046), ((0.0, -0.07, 0.0), 0.046, 0.056))
    F(((0.0, 0.08, 0.90), 0.10, 0.105), ((0.10, 0.11, 0.74), 0.095, 0.10), ((0.20, 0.135, 0.56), 0.072, 0.076), ((0.21, 0.14, 0.48), 0.064, 0.07),
      ((0.14, 0.155, 0.35), 0.068, 0.076), ((0.095, 0.165, 0.23), 0.054, 0.058), ((0.07, 0.175, 0.11), 0.040, 0.046), ((0.07, 0.175, 0.0), 0.046, 0.056))
    for x, y, a in ((0.0, -0.07, -0.2), (0.07, 0.175, 0.35)):                 # feet
        c, s = math.cos(a), math.sin(a)
        F(((x - 0.06 * c, y - 0.06 * s, 0.03), 0.042, 0.042), ((x + 0.07 * c, y + 0.07 * s, 0.045), 0.052, 0.05), ((x + 0.19 * c, y + 0.19 * s, 0.02), 0.052, 0.036), ((x + 0.225 * c, y + 0.225 * s, 0.015), 0.036, 0.024))
    # blouse: broad shoulders, full chest, gathered and hanging over the belt in soft folds
    prof = [(1.03, 0.150, 0.112, 0), (1.06, 0.172, 0.135, 1), (1.11, 0.170, 0.135, 1), (1.18, 0.163, 0.125, 0.7), (1.25, 0.172, 0.130, 0.4), (1.32, 0.185, 0.132, 0.2),
            (1.39, 0.196, 0.115, 0), (1.44, 0.180, 0.088, 0), (1.475, 0.115, 0.07, 0), (1.49, 0.07, 0.06, 0)]
    rings = []
    for z, w, d, k in prof:
        lean = -0.015 if z < 1.1 else 0.0
        ring = []
        for i in range(56):
            a = 2 * math.pi * i / 56
            q = 1 + 0.07 * k * math.sin(11 * a + z * 9)
            ring.append((0.0 + d * q * math.cos(a), lean + w * q * math.sin(a), z))
        rings.append(ring)
    _loft(rings, m)
    B(0.062, 0.072, 1.295, 0.088, 0.85, 1.0, 1.0), B(0.062, -0.068, 1.305, 0.088, 0.85, 1.0, 1.0)
    B(0.052, 0.0, 1.27, 0.105, 0.80, 1.25, 0.95)
    F(((0.0, -0.14, 1.445), 0.02, 0.026), ((0.075, -0.05, 1.45), 0.02, 0.03), ((0.115, 0.0, 1.40), 0.02, 0.03), ((0.075, 0.05, 1.45), 0.02, 0.03), ((0.0, 0.14, 1.445), 0.02, 0.026))   # collar
    # skirt: deep folds that open towards the hem, pressed to the front thigh, blown out behind and to her left
    n, rings = 72, []
    for k in range(12):
        t = k / 11.0
        z = 1.06 - 0.60 * t
        ring = []
        for i in range(n):
            a = 2 * math.pi * i / n
            back = max(0.0, -math.cos(a - 0.7))                                  # 1 at the lee side
            fold = t ** 0.8 * (0.046 + 0.030 * back) * (1 - abs(math.sin(4.5 * a + 0.9 * t + 0.6)) * 2)
            rx = 0.115 + 0.135 * t ** 0.75 + fold + 0.17 * back * t ** 1.4
            ry = 0.155 + 0.115 * t ** 0.7 + fold + 0.13 * back * t ** 1.4
            ring.append((0.045 * t + rx * math.cos(a), -0.012 + ry * math.sin(a), z + 0.07 * back * t * t + 0.012 * math.sin(3 * a) * t))
        rings.append(ring)
    _loft(rings[::-1], m)
    # neck and head, turned a little to her right, the chin up; a short 1930s haircut, brushed back
    F(((-0.012, 0.0, 1.45), 0.062, 0.062), ((0.0, 0.0, 1.53), 0.052, 0.056), ((0.012, 0.0, 1.58), 0.052, 0.056))
    B(0.030, 0.0, 1.650, 0.100, 0.90, 0.78, 1.10)
    B(0.058, 0.0, 1.592, 0.052, 1, 1.05, 0.85)                                   # jaw and chin
    F(((0.114, 0.0, 1.682), 0.010, 0.010), ((0.130, 0.0, 1.648), 0.014, 0.014))   # nose
    # hair: a cap with a wave over the brow, full at the nape
    B(-0.020, 0.0, 1.705, 0.122, 1.0, 0.98, 0.86)
    F(((0.035, 0.078, 1.705), 0.026, 0.030), ((0.080, 0.048, 1.750), 0.030, 0.034), ((0.085, -0.005, 1.768), 0.028, 0.034), ((0.060, -0.055, 1.755), 0.028, 0.032), ((0.030, -0.078, 1.71), 0.026, 0.030))
    for sd in (-1, 1):
        F(((0.03, sd * 0.076, 1.72), 0.034, 0.045), ((0.0, sd * 0.098, 1.665), 0.038, 0.066), ((-0.02, sd * 0.092, 1.605), 0.034, 0.064), ((-0.03, sd * 0.06, 1.575), 0.02, 0.05))
    B(-0.070, 0.0, 1.635, 0.085, 0.85, 1.1, 1.0)
    # left arm: the hand on the hip
    F(((-0.01, 0.13, 1.415), 0.06, 0.066), ((-0.015, 0.205, 1.395), 0.068, 0.07), ((-0.05, 0.285, 1.28), 0.055, 0.058), ((-0.09, 0.37, 1.15), 0.044, 0.048),
      ((-0.055, 0.335, 1.095), 0.049, 0.049), ((0.0, 0.26, 1.045), 0.040, 0.042), ((0.045, 0.19, 1.015), 0.032, 0.042), ((0.09, 0.13, 1.0), 0.028, 0.040))
    F(((-0.012, 0.185, 1.395), 0.064, 0.07), ((-0.043, 0.27, 1.30), 0.066, 0.07), ((-0.05, 0.288, 1.277), 0.062, 0.064))   # sleeve
    # right arm: out to the oar, the hand closed round it at the height of her chin
    F(((-0.01, -0.13, 1.415), 0.06, 0.066), ((-0.005, -0.21, 1.40), 0.068, 0.07), ((0.03, -0.30, 1.325), 0.055, 0.058), ((0.06, -0.385, 1.255), 0.045, 0.048),
      ((0.095, -0.405, 1.33), 0.049, 0.049), ((0.125, -0.41, 1.44), 0.040, 0.040), ((0.14, -0.415, 1.53), 0.034, 0.036))
    F(((-0.007, -0.19, 1.395), 0.064, 0.07), ((0.027, -0.285, 1.335), 0.066, 0.07), ((0.033, -0.302, 1.32), 0.062, 0.064))
    B(0.148, -0.422, 1.565, 0.050, 1.05, 1.0, 1.0), B(0.150, -0.428, 1.60, 0.043, 1.05, 1.0, 0.8)
    # the oar: shaft and the long blade upwards
    F(((0.15, -0.43, -0.02), 0.029, 0.029), ((0.15, -0.43, 1.84), 0.029, 0.029), ((0.15, -0.43, 1.92), 0.045, 0.032), ((0.15, -0.43, 2.04), 0.088, 0.026),
      ((0.15, -0.43, 2.44), 0.105, 0.022), ((0.15, -0.43, 2.50), 0.085, 0.020))
    # a stump behind the standing leg holds the plaster up
    F(((-0.10, -0.10, -0.02), 0.09, 0.08), ((-0.09, -0.10, 0.12), 0.065, 0.06), ((-0.07, -0.10, 0.42), 0.06, 0.055))
    parts = [o for o in bpy.data.objects if o not in before]
    # fuse
    vs, fs = [], []
    for o in parts:
        k = len(vs)
        vs += [o.matrix_world @ v.co for v in o.data.vertices]
        fs += [tuple(i + k for i in p.vertices) for p in o.data.polygons]
        bpy.data.objects.remove(o, do_unlink=True)
    ob = mesh(vs, fs, m, "girl")
    r = ob.modifiers.new("r", "REMESH")
    r.mode, r.voxel_size, r.use_smooth_shade = "VOXEL", 0.008, True
    s = ob.modifiers.new("s", "SMOOTH")
    s.factor, s.iterations = 0.5, 4
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    ob.modifiers.clear()
    ob.data = me
    for v in me.vertices:                                                        # eyes and mouth
        if v.co.z > 1.58 and v.co.x > 0.05:
            for y, z, r, d in ((0.036, 1.672, 0.024, 0.024), (-0.036, 1.672, 0.024, 0.024), (0.0, 1.615, 0.012, 0.005)):
                q = ((v.co.y - y) ** 2 + (v.co.z - z) ** 2) / (r * r)
                v.co.x -= d * math.exp(-q)
    return ob


@_square(6, 5)
def park_sculpture():
    """Statue slot (1454): the plaster girl with an oar, the sculpture of every Soviet park of culture. A granite pedestal in
    a bed of red salvia on a round of crushed brick, lawn corners behind whitewashed kerbs, a clipped hedge and limes
    behind her, so that the white figure stands before dark green. Built often: a common sculpture, no landmark."""
    cx, cy = 8.4, 8.4
    kit.box(E, E, 0, 16 - E, 16 - E, 0.03, mat("#5e5850", tex="roof"))
    slabs(lambda x, y: x > 13.9 or y > 13.9, z=0.05, size=1.3)
    # crushed brick
    rnd = random.Random(2)
    kit.box(E, E, 0.0, 14.53, 14.53, 0.06, mat("#9c7656", rough=1.0, tex="roof"))
    g, rg = mat("#7e6a64", rough=0.5), mat("#6e5a54", rough=0.5)
    R = 5.0
    for q, (sx, sy) in enumerate(((1, 1), (1, -1), (-1, 1))):
        w = 5.3 if sx > 0 else 5.3
        ex, ey = (5.3 if sx > 0 else 7.0), (5.3 if sy > 0 else 7.0)
        a0, a1 = 72, 18
        arc = [(R * math.cos(math.radians(a)), R * math.sin(math.radians(a))) for a in range(a0, a1 - 1, -6)]
        poly = [(cx + sx * u, cy + sy * v) for u, v in arc + [(ex, R * math.sin(math.radians(a1))), (ex, ey), (R * math.cos(math.radians(a0)), ey)]]
        if _area(poly) < 0:
            poly = poly[::-1]
        kerb(poly, 0.13, 0.2, "#b8b2a4")
        lawn(poly, 40 + q)
    for (x0, y0, x1, y1) in ((0.5, 0.5, 1.5, 15.2), (1.5, 0.5, 15.2, 1.5)):
        hedge(x0, y0, x1, y1, 1.7, int(x0 * 10))
    for (x, y, h) in ((2.8, 2.8, 8.6), (2.3, 7.4, 7.0), (7.4, 2.3, 7.0)):
        treeplace.place(x, y, "lime", h=h, seed=int(x * 3 + y * 7))
    # pedestal
    for (a, z0, z1, mm) in ((1.95, 0, 0.35, g), (1.65, 0.35, 0.65, g), (1.27, 0.65, 0.85, rg), (1.15, 0.85, 2.85, g), (1.24, 2.85, 2.95, rg),
                            (1.38, 2.95, 3.17, g), (1.24, 3.17, 3.25, rg)):
        kit.box(cx - a, cy - a, z0, cx + a, cy + a, z1, mm)
    for u0, u1, z0, z1 in ((-0.85, 0.85, 1.05, 1.15), (-0.85, 0.85, 2.55, 2.65), (-0.85, -0.75, 1.15, 2.55), (0.75, 0.85, 1.15, 2.55)):   # panel frames
        kit.box(cx + 1.15, cy + u0, z0, cx + 1.22, cy + u1, z1, rg)
        kit.box(cx + u0, cy + 1.15, z0, cx + u1, cy + 1.22, z1, rg)
    b = 2.95
    bed = [(cx - b, cy - b), (cx + b, cy - b), (cx + b, cy + b), (cx - b, cy + b)]
    kerb(bed, 0.17, 0.26, "#b8b2a4")
    red, wht = ("#a43028", "#8e261e", "#ae3e30"), ("#d8d4c4", "#c8c4b2")
    planting(bed, 31, lambda x, y, e: wht if e < 0.45 else red, h=0.32)
    park_bench(4.0, 9.0, 0.0)
    park_bench(9.0, 4.0, math.pi / 2)
    plaster = mat("#cfcabc", rough=0.75, tex="plain")
    kit.box(cx - 1.2, cy - 1.2, 3.25, cx + 1.2, cy + 1.2, 3.42, plaster)
    ob = girl_with_oar(plaster)
    ob.matrix_world = Matrix.Translation((cx - 0.1, cy + 0.15, 3.42)) @ Matrix.Rotation(math.radians(34), 4, "Z") @ Matrix.Diagonal((2.85, 2.85, 3.2, 1.0)) @ ob.matrix_world


KINDS = dict(fountain=fountain, park_sculpture=park_sculpture)
