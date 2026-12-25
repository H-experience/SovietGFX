"""The two small parks: the war memorial (1457) and the town's emblem stele (1456). monuments.py calls them.

Stonework is laid from single blocks (ashlar, paving) with open joints, on stepped bases. Sculpture is a signed distance field built from
many masses that flow into each other (class Clay), turned into one skin by surface nets, so nothing looks like balls and
tubes; the emblem is one relief (a height field). Lawns and trodden paths: lots_spec.py.
World as in kit.py: metres, +X lower left, +Y lower right, both seen from outside.
"""
import math
import random
import bpy
import numpy as np
from mathutils import Matrix, Vector
import kit
from kit import box, mat, mesh, text

GILT = "#e8b03c"


def _gilt():
    return mat(GILT, rough=0.45, metal=0.25, tex="flat")


def _bronze():
    return mat("#6a5c40", rough=0.4, metal=0.6, tex="metal")


GREY = ("#a4a29a", "#9c9a94", "#aaa8a0", "#96948e")            # sawn granite, block by block
DARK = ("#56565a", "#5c5c60", "#505054")
REDS = ("#8e4034", "#863a30", "#964638", "#80382e")            # Karelian red granite
PAVE = ("#94918a", "#8c8982", "#9a978f", "#86837d", "#908b82")


def _carved(c, rough=0.8):
    """Stone for sculpture: rain and soot stay in the hollows, so folds and faces keep their drawing when they are a few pixels wide."""
    m = mat(c, rough=rough, tex="plaster")
    if "carved" not in m:
        m["carved"] = 1
        nt = m.node_tree
        for ao in [n for n in nt.nodes if n.type == "AMBIENT_OCCLUSION"]:
            ao.inputs["Distance"].default_value = 0.55
            ramp = ao.outputs["AO"].links[0].to_node
            ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = 0.25, 0.95
            ramp.inputs["To Min"].default_value = 0.22
    return m


def _stones(cols, rough=0.6, tex="plain"):
    return [mat(c, rough=rough, tex=tex) for c in cols]


# ---- masonry --------------------------------------------------------------------------------------

def hexa(b, t, m, name="stone"):
    """A block from its four bottom and four top corners (counter-clockwise from above)."""
    return mesh(list(b) + list(t), [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, name)


def ashlar(x0, y0, z0, x1, y1, z1, ms, course=0.9, block=1.5, gap=0.05, seed=1, joint="#4c4a46"):
    """A wall or pier of sawn blocks: courses with staggered joints over a dark core."""
    rnd = random.Random(seed)
    box(x0 + 0.05, y0 + 0.05, z0, x1 - 0.05, y1 - 0.05, z1 - 0.04, mat(joint, tex="flat"))
    n = max(1, int(round((z1 - z0) / course)))
    g = gap / 2

    def cuts(a, b, odd):
        k = max(1, int(round((b - a) / block)))
        c = [a + (b - a) * i / k for i in range(k + 1)]
        if odd and k > 1:
            s = (b - a) / k
            c = [a] + [a + s * (i + 0.5) for i in range(k)] + [b]
        elif odd:
            c = [a, b]
        return c
    for i in range(n):
        za, zb = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
        ys, xs = cuts(y0, y1, i % 2), cuts(x0, x1, (i + 1) % 2)
        for ya, yb in zip(ys, ys[1:]):
            for xa, xb in zip(xs, xs[1:]):
                box(xa + (g if xa > x0 else 0), ya + (g if ya > y0 else 0), za + (g if i else 0),
                    xb - (g if xb < x1 else 0), yb - (g if yb < y1 else 0), zb - (g if i < n - 1 else 0), rnd.choice(ms))


def paving(x0, y0, x1, y1, size=1.2, h=0.08, seed=1, border=0.55, ms=None, skip=()):
    """Granite flags with open joints inside a darker border course; skip: rectangles left out."""
    rnd = random.Random(seed)
    ms = ms or _stones(PAVE, 0.75, "roof")
    bm = _stones(("#74726c", "#6e6c66"), 0.7, "roof")
    box(x0 + 0.03, y0 + 0.03, 0, x1 - 0.03, y1 - 0.03, h - 0.035, mat("#565248", tex="roof"))
    out = lambda a, b, c, d: any(a < X1 and c > X0 and b < Y1 and d > Y0 for X0, Y0, X1, Y1 in skip)

    def field(xa, ya, xb, yb, sx, sy, mm):
        nx, ny = max(1, int(round((xb - xa) / sx))), max(1, int(round((yb - ya) / sy)))
        for i in range(nx):
            for j in range(ny):
                a, c = xa + (xb - xa) * i / nx, xa + (xb - xa) * (i + 1) / nx
                b, d = ya + (yb - ya) * j / ny, ya + (yb - ya) * (j + 1) / ny
                if not out(a, b, c, d):
                    box(a + 0.025, b + 0.025, 0.0, c - 0.025, d - 0.025, h + rnd.uniform(-0.008, 0.008), rnd.choice(mm))
    b = border
    field(x0 + b, y0 + b, x1 - b, y1 - b, size, size, ms)
    for r in ((x0, y0, x1, y0 + b), (x0, y1 - b, x1, y1)):
        field(*r, size * 1.4, b, bm)
    for r in ((x0, y0 + b, x0 + b, y1 - b), (x1 - b, y0 + b, x1, y1 - b)):
        field(*r, b, size * 1.4, bm)


def star5(x, y, z, r, m, depth=0.12, face="x"):
    """A cut five-pointed star with ridges, lying on the face x (or on top, face "z"), centre (x, y, z)."""
    pts = [(math.sin(i * math.pi / 5) * r * (1 if i % 2 == 0 else 0.40), math.cos(i * math.pi / 5) * r * (1 if i % 2 == 0 else 0.40)) for i in range(10)]
    if face == "x":
        P = lambda u, v, d: (x + d, y + u, z + v)
    else:
        P = lambda u, v, d: (x - v, y + u, z + d)
    v = [P(u, w, 0.0) for u, w in pts] + [P(u, w, depth * 0.35) for u, w in pts] + [P(0, 0, depth)]
    f = [(i, (i + 1) % 10, 10 + (i + 1) % 10, 10 + i) for i in range(10)] + [(10 + i, 10 + (i + 1) % 10, 20) for i in range(10)]
    ob = mesh(v, f, m, "star")
    ob.data.update()
    return ob


# ---- sculpture: a distance field and its skin -----------------------------------------------------

class Clay:
    """Masses in a box of space, blended into one body: add() joins, cut() takes away; k is the softness of the joint."""

    def __init__(self, lo, hi, step):
        self.lo, self.step = np.array(lo, float), step
        n = [int(math.ceil((b - a) / step)) + 1 for a, b in zip(lo, hi)]
        self.x, self.y, self.z = np.meshgrid(*[a + step * np.arange(k) for a, k in zip(lo, n)], indexing="ij")
        self.d = np.full(self.x.shape, 9.0)

    @staticmethod
    def _smin(a, b, k):
        if k <= 0:
            return np.minimum(a, b)
        h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
        return b * (1 - h) + a * h - k * h * (1 - h)

    def add(self, d, k=0.03):
        self.d = self._smin(self.d, d, k)
        return self

    def cut(self, d, k=0.015):
        self.d = -self._smin(-self.d, d, k)
        return self

    def bar(self, p, q, r0, r1, flat=(1, 1, 1)):
        """Tapered round bar from p to q; flat squashes it along the axes."""
        p, q = np.array(p, float) / flat, np.array(q, float) / flat
        X, Y, Z = self.x / flat[0] - p[0], self.y / flat[1] - p[1], self.z / flat[2] - p[2]
        e = q - p
        t = np.clip((X * e[0] + Y * e[1] + Z * e[2]) / max(1e-9, e @ e), 0, 1)
        return np.sqrt((X - t * e[0]) ** 2 + (Y - t * e[1]) ** 2 + (Z - t * e[2]) ** 2) - (r0 + (r1 - r0) * t)

    def egg(self, c, r, pitch=0.0):
        """Ellipsoid with half axes r, nodding forward by pitch (radians)."""
        X, Y, Z = self.x - c[0], self.y - c[1], self.z - c[2]
        cp, sp = math.cos(pitch), math.sin(pitch)
        X, Z = X * cp - Z * sp, X * sp + Z * cp
        k = np.sqrt((X / r[0]) ** 2 + (Y / r[1]) ** 2 + (Z / r[2]) ** 2)
        return (k - 1) * min(r)

    def skin(self, m, matrix=None, name="sculpture", smooth=2):
        """Surface nets: one vertex per cell the surface runs through."""
        f = self.d
        ins = f < 0
        n = np.array(f.shape)
        acc, cnt = np.zeros(tuple(n + 1) + (3,)), np.zeros(tuple(n + 1))      # cell (i, j, k) stored at +1
        grid = np.stack(np.meshgrid(*[np.arange(v) for v in n], indexing="ij"), -1).astype(float)
        edges = []
        for a in range(3):
            s0, s1 = [slice(None)] * 3, [slice(None)] * 3
            s0[a], s1[a] = slice(0, -1), slice(1, None)
            f0, f1 = f[tuple(s0)], f[tuple(s1)]
            idx = np.argwhere(ins[tuple(s0)] != ins[tuple(s1)])
            v0, v1 = f0[tuple(idx.T)], f1[tuple(idx.T)]
            p = grid[tuple(idx.T)].copy()
            p[:, a] += v0 / (v0 - v1)
            b, c = (a + 1) % 3, (a + 2) % 3
            quad = []
            for db, dc in ((0, 0), (-1, 0), (-1, -1), (0, -1)):
                cell = idx + 1
                cell[:, b] += db
                cell[:, c] += dc
                np.add.at(acc, tuple(cell.T), p)
                np.add.at(cnt, tuple(cell.T), 1)
                quad.append(cell)
            edges.append((quad, v0 < 0))
        used = cnt > 0
        num = np.full(cnt.shape, -1)
        num[used] = np.arange(used.sum())
        verts = acc[used] / cnt[used][:, None] * self.step + self.lo
        faces = []
        for quad, up in edges:
            q = np.stack([num[tuple(c.T)] for c in quad], -1)
            faces.append(np.where(up[:, None], q, q[:, ::-1]))
        allq = np.concatenate(faces)
        for _ in range(smooth):                                       # takes the steps of the grid off the edges
            total, count = np.zeros(verts.shape), np.zeros(len(verts))
            for i in range(4):
                np.add.at(total, allq[:, i], verts[allq[:, (i + 1) % 4]] + verts[allq[:, (i + 3) % 4]])
                np.add.at(count, allq[:, i], 2)
            verts = 0.5 * verts + 0.5 * total / count[:, None]
        me = bpy.data.meshes.new(name)
        me.from_pydata(verts.tolist(), [], allq.tolist())
        me.update()
        me.materials.append(m)
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        if matrix is not None:
            me.transform(matrix)
        return ob


def mourning_soldier(x, y, z, h, m, facing=0.0):
    """A soldier in a groundsheet cape, bareheaded, the head bowed over the helmet he holds in both hands.
    h metres tall, standing at (x, y, z), looking along +X turned by facing towards +Y. Modelled 1.8 m high: x forward, y left."""
    C = Clay((-0.46, -0.52, -0.03), (0.52, 0.52, 1.86), 0.0115)
    X, Y, Z = C.x, C.y, C.z
    # legs in high boots, one foot forward, and the skirt of the tunic
    for s, fx in ((1, 0.07), (-1, -0.02)):
        C.add(C.bar((fx, s * 0.115, 0.08), (0.0, s * 0.10, 0.55), 0.068, 0.088), 0.03)
        C.add(C.bar((fx - 0.02, s * 0.12, 0.045), (fx + 0.15, s * 0.135, 0.035), 0.06, 0.05), 0.03)
        C.add(C.bar((fx, s * 0.115, 0.42), (fx, s * 0.115, 0.44), 0.086, 0.086), 0.01)
    skirt = (np.hypot(X / 0.92, Y / 1.08) - (0.152 + 0.17 * (1.0 - Z) + 0.010 * np.cos(11 * np.arctan2(Y, X)))) * 0.9
    C.add(np.maximum(np.maximum(skirt, 0.60 - Z), Z - 1.0), 0.012)
    C.add(C.egg((0.01, 0, 1.24), (0.15, 0.205, 0.27)), 0.05)
    C.add(C.bar((0.0, 0, 0.985), (0.0, 0, 1.015), 0.168, 0.168, (0.9, 1.05, 1)), 0.008)          # belt
    # shoulders and neck
    C.add(C.bar((-0.02, -0.17, 1.42), (-0.02, 0.17, 1.42), 0.085, 0.085), 0.06)
    # the cape: a bell with folds that deepen towards the hem, open in front, hanging over the elbows
    th = np.arctan2(Y, X)
    t = np.clip((1.50 - Z) / 1.28, 0, 1)
    rx = 0.15 + 0.17 * t ** 0.8
    ry = 0.235 + 0.13 * np.sin(np.clip(t * 2.2, 0, 1.57)) + 0.05 * t
    fold = (0.55 * np.cos(9 * th + 0.8 + 1.1 * t) + 0.45 * np.cos(14 * th - 1.3 - 0.8 * t)) * (0.012 + 0.050 * t)
    R = 1 / np.sqrt((np.cos(th) / rx) ** 2 + (np.sin(th) / ry) ** 2) + fold
    r = np.hypot(X, Y)
    bell = np.maximum(np.maximum((r - R) * 0.85, Z - 1.50), 0.20 + 0.03 * np.cos(3 * th + 1) - Z)
    inner = (r - R + 0.05) * 0.85
    gap = 0.20 + 0.50 * np.clip(t * 1.3, 0, 1)                                                    # half angle of the opening
    front = (np.abs(th + 0.06) - gap) * np.maximum(r, 0.05)
    cape = np.maximum(np.maximum(bell, -np.maximum(inner, Z - 1.40)), -front)
    C.add(cape, 0.012)
    C.add(np.hypot(np.hypot((X + 0.005) / 1.0, Y / 1.12) - 0.125, Z - 1.475 + 0.22 * X) - 0.045, 0.03)     # the hood, rolled round the neck
    # arms come out of the cape and hold the helmet
    for s in (1, -1):
        C.add(C.bar((-0.02, s * 0.235, 1.38), (0.03, s * 0.31, 1.10), 0.085, 0.075), 0.05)
        C.add(C.bar((0.03, s * 0.31, 1.10), (0.25, s * 0.145, 1.03), 0.072, 0.052), 0.03)
        C.add(C.egg((0.285, s * 0.125, 1.04), (0.062, 0.042, 0.055)), 0.012)
    dome = np.maximum(C.egg((0.31, 0, 1.03), (0.150, 0.130, 0.150)), 1.02 - Z)
    C.add(dome, 0.004)
    C.add(np.maximum(C.egg((0.315, 0, 1.03), (0.185, 0.158, 0.150)), np.abs(Z - 1.025) - 0.014), 0.008)     # its rim
    # neck and the bowed head, modelled upright in its own frame (a: forward, b: left, c: up from the nape)
    C.add(C.bar((-0.01, 0, 1.43), (0.045, 0, 1.585), 0.074, 0.066), 0.03)
    nod = 0.60
    a, c = X - 0.035, Z - 1.55
    a, b, c = a * math.cos(nod) - c * math.sin(nod), Y, a * math.sin(nod) + c * math.cos(nod)
    egg = lambda p, q: (np.sqrt(((a - p[0]) / q[0]) ** 2 + ((b - p[1]) / q[1]) ** 2 + ((c - p[2]) / q[2]) ** 2) - 1) * min(q)
    head = egg((0.0, 0, 0.145), (0.104, 0.080, 0.100))
    for d, k in ((egg((0.040, 0, 0.085), (0.068, 0.064, 0.095)), 0.02), (egg((0.075, 0, 0.012), (0.034, 0.040, 0.028)), 0.02),       # face, chin
                 (np.minimum(egg((0.086, 0.032, 0.128), (0.022, 0.036, 0.013)), egg((0.086, -0.032, 0.128), (0.022, 0.036, 0.013))), 0.01)):   # brows
        head = C._smin(head, d, k)
    for q in (1, -1):
        head = -C._smin(-head, egg((0.110, q * 0.034, 0.100), (0.026, 0.024, 0.016)), 0.010)
        head = C._smin(head, egg((-0.008, q * 0.080, 0.098), (0.024, 0.014, 0.034)), 0.006)       # ears
    head = C._smin(head, egg((0.108, 0, 0.082), (0.024, 0.015, 0.034)), 0.008)                    # nose
    line = np.minimum(0.158 + 0.03 * np.cos(20 * b) - c, a + 0.022)                             # the hairline: over the brow, behind the ears
    hair = np.maximum(np.maximum(egg((-0.008, 0, 0.150), (0.119, 0.094, 0.113)) + 0.004 * np.sin(70 * b + 25 * a), line), 0.03 - c)
    C.add(C._smin(head, hair, 0.003), 0.015)
    s = h / 1.8
    C.skin(m, Matrix.Translation((x, y, z)) @ Matrix.Rotation(facing, 4, "Z") @ Matrix.Scale(s, 4), "soldier")


def flame(x, y, z, h):
    """The eternal flame: tongues that twist round each other, licking to one side."""
    C = Clay((-0.42, -0.42, -0.05), (0.42, 0.42, 1.1), 0.02)
    for (px, py, top, r, lean, ph) in ((0, 0, 1.0, 0.17, 0.10, 0.4), (0.12, 0.10, 0.62, 0.12, 0.14, 2.0), (-0.12, 0.06, 0.72, 0.12, -0.10, 3.9), (0.06, -0.13, 0.55, 0.12, -0.13, 5.2)):
        n = 9
        pts = [(px * (1 - 0.3 * i / n) + 0.06 * math.sin(ph + 4.2 * i / n) * i / n, py + lean * (i / n) ** 2 + 0.05 * math.sin(ph * 2 + 5.0 * i / n), top * i / n) for i in range(n + 1)]
        for i in range(n):
            a, b = [r * (0.62 + 1.3 * t) * (1 - t) ** 0.8 if t < 1 else 0.004 for t in (i / n, (i + 1) / n)]
            C.add(C.bar(pts[i], pts[i + 1], max(a, 0.006), max(b, 0.006)), 0.03)
    ob = C.skin(mat("#f8a020", emit=3.0, tex="flat"), Matrix.Translation((x, y, z)) @ Matrix.Scale(h, 4), "flame")
    return kit.glow(ob, "fire", 1.2, wave=h * 1.15)


# ---- what lies and grows there --------------------------------------------------------------------

def carnations(x, y, z, seed=1, n=5, along="y"):
    """A small bunch laid down on a step: stems and red heads."""
    rnd = random.Random(seed)
    g, reds = mat("#48682c", tex="flat"), [mat(c, tex="flat") for c in ("#b42420", "#9c1c1c", "#c03028")]
    for i in range(n):
        a = rnd.uniform(-0.25, 0.25)
        dx, dy = (math.sin(a) + 0.4, math.cos(a)) if along == "y" else (math.cos(a), math.sin(a) + 0.4)
        o = (i - n / 2) * 0.05
        p, q = (x + o, y + o, z + 0.03 + 0.015 * i), (x + o + dx * 0.55, y + o + dy * 0.55, z + 0.06 + 0.015 * i)
        kit.limb(p, q, 0.018, 0.018, g, n=4)
        kit.ball(*q, 0.075, rnd.choice(reds), sz=0.8, n=6)


def wreath(x, y, z, r, seed=1):
    """A fir wreath with red ribbon leaning against a face that looks to +X."""
    from models import terrain_trees as T
    rnd = random.Random(seed)
    L = T.Leaves()
    ms = T.leafmats(("#2e4a2c", "#385636", "#264024"))
    red = T.leafmats(("#a82420", "#b83028"))
    for i in range(16):
        a = 2 * math.pi * i / 16
        c = (x - 0.25 * (r * math.sin(a)) * 0.6, y + r * math.cos(a), z + r + r * math.sin(a))
        T.lobe(L, rnd, c, r * 0.3, ms, ms[2], card=0.16, density=1.0)
        if i % 4 == 1:
            T.lobe(L, rnd, (c[0] + r * 0.28, c[1], c[2]), 0.09, red, None, card=0.13, density=1.4, up=0.2)
    L.flush()


def bed(x0, y0, x1, y1, seed=1, z=0.0, kerb=True, cols=("#a02420", "#b03028", "#8e1c1c"), share=0.6):
    """A flower bed as the city gardeners plant it: low leaves close together, dull red salvias in loose drifts, stone kerb."""
    from models import terrain_trees as T
    rnd = random.Random(seed)
    if kerb:
        g = _stones(("#8c8a84", "#848078"), 0.8, "roof")
        t = 0.16
        for (a, b, c, d) in ((x0, y0, x1, y0 + t), (x0, y1 - t, x1, y1), (x0, y0 + t, x0 + t, y1 - t), (x1 - t, y0 + t, x1, y1 - t)):
            box(a, b, 0, c, d, z + 0.26, g[int(a * 3 + b) % 2])
    box(x0 + 0.1, y0 + 0.1, 0, x1 - 0.1, y1 - 0.1, z + 0.16, mat("#4a3826", tex="roof"))
    L = T.Leaves()
    green, blooms = T.leafmats(("#50702a", "#5c7c30", "#446224")), T.leafmats(cols, mute=0.15)
    y = y0 + 0.3
    while y < y1 - 0.2:
        x = x0 + 0.3
        while x < x1 - 0.2:
            px, py = x + rnd.uniform(-0.09, 0.09), y + rnd.uniform(-0.09, 0.09)
            T.lobe(L, rnd, (px, py, z + 0.24), 0.2, green, green[2], card=0.14, density=0.8, up=0.4)
            if rnd.random() < share:
                T.lobe(L, rnd, (px, py, z + 0.40), 0.11, blooms, blooms[2], card=0.11, density=1.0, sz=1.3, up=0.7)
            x += 0.34
        y += 0.34
    L.flush()


def bench(x, y, along="y", flip=False):
    """A park bench: concrete cheeks, a seat and a leaning back of three slats."""
    w, c = mat("#94683c", tex="wood"), mat("#a09e96", tex="panel")
    parts = []

    def b(u0, v0, z0, u1, v1, z1, m):                     # u along the bench, v across it, forward = + (flip: -)
        if flip:
            v0, v1 = 0.5 - v1, 0.5 - v0
        parts.append(box(x + v0, y + u0, z0, x + v1, y + u1, z1, m) if along == "y" else box(x + u0, y + v0, z0, x + u1, y + v1, z1, m))
    for u in (0.15, 1.75):
        b(u, 0.0, 0, u + 0.16, 0.52, 0.42, c)
        b(u, -0.06, 0, u + 0.16, 0.08, 0.92, c)
    for k in range(3):
        b(0, 0.06 + k * 0.17, 0.42, 2.06, 0.19 + k * 0.17, 0.49, w)
    for k in range(2):
        b(0, 0.06 - 0.05 * k, 0.60 + k * 0.19, 2.06, 0.11 - 0.05 * k, 0.74 + k * 0.19, w)


def tree(x, y, species, h, seed):
    from models import treeplace
    treeplace.place(x, y, species, h=h, seed=seed)


# ---- 1457: the war memorial -----------------------------------------------------------------------

def tank_plinth(cx, cy, z, tilt, ms):
    """A wedge of granite that lifts the tank's nose: battered sides, joints, a plain base course, gilt letters."""
    L0, L1 = cy - 3.15, cy + 3.35
    up = lambda y: z + (y - cy) * math.tan(tilt)
    ashlar(cx - 2.15, L0 - 0.3, 0, cx + 2.15, L1 + 0.05, 0.32, _stones(DARK, 0.5), course=0.4, block=1.7, seed=4)
    core = mat("#4c4a46", tex="flat")
    n = 4
    g = 0.03
    for part in (0, 1):                                                                   # core first, then the facing blocks
        for i in range(1 if part == 0 else n):
            t0, t1 = (0.0, 1.0) if part == 0 else (i / n, (i + 1) / n)
            for j in range(1 if part == 0 else 2):
                k0, k1 = (0.0, 1.0) if part == 0 else (j / 2, (j + 1) / 2)

                def P(t, k, sx):                                                          # along, up, side
                    yb, yt = L0 - 0.1 + (L1 - L0 - 0.25) * t, L0 + 0.12 + (L1 - L0 - 0.12) * t
                    zt = up(yt)
                    w = 1.95 - 0.2 * k - (0.05 if part == 0 else 0)
                    return (cx + sx * w, yb + (yt - yb) * k, 0.32 + (zt - 0.32) * k - (0.03 if part == 0 and k else 0))
                e, f = (0, 0) if part == 0 else (g / 6 * (i > 0), g / 6 * (i < n - 1))
                lo, hi = (0, 0) if part == 0 else (g / 1.6 * (j > 0), g / 1.6 * (j < 1))
                a, b, c, d = t0 + e, t1 - f, k0 + lo, k1 - hi
                hexa([P(a, c, -1), P(a, c, 1), P(b, c, 1), P(b, c, -1)], [P(a, d, -1), P(a, d, 1), P(b, d, 1), P(b, d, -1)],
                     core if part == 0 else ms[(i * 2 + j * 3) % len(ms)])
    for sy in (-1.25, 1.25):                                                              # the beds the tracks stand on
        a, b = cy - 2.95, cy + 3.05
        hexa([(cx + sy - 0.34, a, up(a) - 0.1), (cx + sy + 0.34, a, up(a) - 0.1), (cx + sy + 0.34, b, up(b) - 0.1), (cx + sy - 0.34, b, up(b) - 0.1)],
             [(cx + sy - 0.34, a, up(a) + 0.06), (cx + sy + 0.34, a, up(a) + 0.06), (cx + sy + 0.34, b, up(b) + 0.06), (cx + sy - 0.34, b, up(b) + 0.06)], mat(DARK[0], rough=0.5))


def war_memorial(stage=3):
    """Inner-suburb park (1457): a soldier in mourning before a red granite pylon and the wall of names, the eternal flame, a T-34-85."""
    from models import monuments
    grey, dark, reds = _stones(GREY, 0.6), _stones(DARK, 0.35), _stones(REDS, 0.6)
    ax = 10.4                                                                              # the axis of the square
    paving(4.9, 7.1, 13.0, 13.7, seed=3)
    paving(13.0, 8.7, 16.0, 12.1, seed=5)
    # wall of names, on a base course, with a coping
    x0, x1 = 3.5, 4.2
    box(3.2, 5.9, 0, 5.0, 14.9, 0.16, mat("#8c8a84", tex="panel"))
    ashlar(3.3, 8.6, 0.16, 4.45, 14.7, 0.5, dark, course=0.4, block=1.9, seed=8)
    ashlar(x0, 8.4, 0.5, x1, 14.5, 2.75, reds, course=0.75, block=1.6, seed=9)
    box(x0 - 0.12, 8.4, 2.75, x1 + 0.14, 14.62, 2.95, dark[1])
    for k in range(3):                                                                     # tablets with the names of the fallen
        y = 9.05 + k * 1.8
        box(x1, y, 0.85, x1 + 0.07, y + 1.45, 2.45, dark[k])
        for j in range(7):
            w = (1.05, 0.9, 1.15, 0.98, 1.1, 0.86, 1.0)[(j * 2 + k) % 7]
            box(x1 + 0.07, y + 0.15, 2.22 - j * 0.19, x1 + 0.075, y + 0.15 + w, 2.28 - j * 0.19, mat("#c8b070", tex="flat"))
    # the pylon: a red blade and a lower grey one behind it, tops cut at a slant
    ashlar(3.0, 6.1, 0.16, 5.0, 9.1, 0.62, dark, course=0.5, block=1.6, seed=2)
    zs = [0.62 + 1.28 * i for i in range(6)] + [8.3]
    core = mat("#3c2824", tex="flat")
    box(3.45, 6.45, 0.6, 4.65, 8.35, 7.6, core)
    rnd = random.Random(6)
    for i, (za, zb) in enumerate(zip(zs, zs[1:])):
        g = 0.025 if i else 0
        top = [zb, zb] if i < 5 else [zb + 0.55, zb - 0.25]                                # (left end, right end)
        if i < 5:
            zb -= 0.025
            top = [zb, zb]
        hexa([(3.4, 6.4, za + g), (4.7, 6.4, za + g), (4.7, 8.4, za + g), (3.4, 8.4, za + g)],
             [(3.4, 6.4, top[0]), (4.7, 6.4, top[0]), (4.7, 8.4, top[1]), (3.4, 8.4, top[1])], reds[i % 4])
    star5(4.7, 7.4, 6.85, 0.72, _gilt(), depth=0.2)
    for k, s in enumerate(("1941", "1945")):
        text(s, 4.7, 6.65, 4.75 - k * 1.05, 1.05, _gilt(), face="x", width=1.5, depth=0.07)
    # the soldier on his block
    sx, sy = 6.3, 11.2
    ashlar(sx - 1.15, sy - 1.15, 0.08, sx + 1.15, sy + 1.15, 0.36, dark, course=0.4, block=1.2, seed=3)
    ashlar(sx - 0.85, sy - 0.85, 0.36, sx + 0.85, sy + 0.85, 1.45, grey, course=1.1, block=1.8, seed=4)
    box(sx - 0.93, sy - 0.93, 1.45, sx + 0.93, sy + 0.93, 1.6, grey[1])
    mourning_soldier(sx - 0.05, sy, 1.6, 4.3, _carved("#9c988a"), facing=math.radians(18))
    wreath(sx + 1.0, sy + 0.1, 0.36, 0.42, seed=3)
    # the eternal flame: a low podium of black granite, the bronze star
    fx, fy = 10.2, ax
    ashlar(fx - 1.6, fy - 1.6, 0.08, fx + 1.6, fy + 1.6, 0.26, grey, course=0.3, block=1.1, seed=5)
    box(fx - 1.2, fy - 1.2, 0.26, fx + 1.2, fy + 1.2, 0.5, mat("#38383c", rough=0.2))
    star5(fx, fy, 0.5, 1.0, _bronze(), depth=0.22, face="z")
    flame(fx, fy, 0.66, 1.75)
    carnations(fx + 1.25, fy - 1.0, 0.26, 1)
    carnations(fx + 1.3, fy + 0.3, 0.26, 2, n=4)
    # the tank climbs its wedge, the gun over the lawn towards the square
    tx, ty, tz, tilt = 12.0, 3.7, 1.75, math.radians(9)
    tank_plinth(tx, ty, tz, tilt, _stones(("#8a8880", "#84827a", "#908e86", "#7e7c76"), 0.7))
    box(tx + 1.6, ty - 2.5, 0.42, tx + 1.98, ty + 2.5, 1.22, dark[0])
    text("ЗА РОДИНУ", tx + 1.98, ty - 2.2, 0.52, 0.8, _gilt(), face="x", width=4.4, depth=0.05)
    before = set(bpy.data.objects)
    monuments.t34(0, 0, 0, facing=math.radians(90), green="#64763c")
    star5(1.15, 0.2, 1.88, 0.34, mat("#d8d4c4", tex="flat"), depth=0.05)                    # the red star on the turret, edged white
    star5(1.17, 0.2, 1.88, 0.26, mat("#b42420", tex="flat"), depth=0.06)
    bpy.context.view_layer.update()
    m = Matrix.Translation((tx, ty, tz + 0.07)) @ Matrix.Rotation(tilt, 4, "X")
    for o in set(bpy.data.objects) - before:
        o.matrix_world = m @ o.matrix_world
    for k, (x, y, h) in enumerate(((1.6, 1.6, 8.6), (4.6, 1.5, 7.2), (1.5, 7.8, 8.8), (1.3, 10.9, 7.6), (1.6, 13.8, 8.2))):
        tree(x, y, "spruce", h, 3 + k * 7)
    bed(6.6, 14.0, 12.4, 15.0, seed=4)


# ---- 1456: the emblem stele -----------------------------------------------------------------------

def emblem(cy, cz, x, R):
    """The state emblem as one cast relief on a face that looks to +X: sheaves of wheat bound with ribbon round the globe,
    hammer and sickle, the sun below, the star on top. R = its outer radius in metres."""
    n = 210
    u = np.linspace(-1.12, 1.12, n)
    U, V = np.meshgrid(u, u, indexing="ij")
    H = np.full(U.shape, -0.03)
    kind = np.zeros(U.shape, int)                                     # 0 gilt, 1 red enamel, 2 the globe, 3 the darker gold of the wheat

    def put(h, k):
        sel = h > H
        H[sel] = h[sel]
        kind[sel] = k

    def dome(cx, cy_, a, b, ang, z0, z1, k):
        c, s = math.cos(ang), math.sin(ang)
        p, q = (U - cx) * c + (V - cy_) * s, -(U - cx) * s + (V - cy_) * c
        e = 1 - (p / a) ** 2 - (q / b) ** 2
        put(np.where(e > 0, z0 + (z1 - z0) * np.sqrt(np.maximum(e, 0)), -1), k)

    def stroke(pts, w0, w1, z0, z1, k):
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            e = (b[0] - a[0], b[1] - a[1])
            t = np.clip(((U - a[0]) * e[0] + (V - a[1]) * e[1]) / (e[0] ** 2 + e[1] ** 2 or 1e-9), 0, 1)
            w = w0 + (w1 - w0) * (i + t) / (len(pts) - 1)
            f = np.hypot(U - a[0] - t * e[0], V - a[1] - t * e[1]) / w
            put(np.where(f < 1, z0 + (z1 - z0) * np.sqrt(np.maximum(0, 1 - f ** 4)), -1), k)
    # sun rays between the sheaves
    for i in range(9):
        a = math.radians(-90 + (i - 4) * 13)
        stroke([(0.44 * math.cos(a), 0.05 + 0.44 * math.sin(a)), (0.72 * math.cos(a), 0.05 + 0.72 * math.sin(a))], 0.022, 0.045, 0, 0.05, 0)
    # sheaves: a rope of stalks, on it two rows of ears like a plait
    for s in (-1, 1):
        arc = [(s * 0.80 * math.cos(math.radians(a)), 0.80 * math.sin(math.radians(a))) for a in range(-84, 63, 6)]
        stroke(arc, 0.10, 0.07, 0, 0.07, 3)
        for i in range(12):
            a = math.radians(-74 + i * 12)
            for lane in (-1, 1):
                r = 0.80 + lane * 0.075
                tang = a + math.pi / 2 - lane * 0.42
                px, py, an = r * math.cos(a), r * math.sin(a), tang
                if s < 0:
                    px, an = -px, math.pi - an
                dome(px, py, 0.115, 0.052, an, 0.03, 0.15, 3)
        a = math.radians(68)                                          # the last ear at the tip
        dome(s * 0.79 * math.cos(a), 0.79 * math.sin(a), 0.12, 0.05, (a + math.pi / 2) if s > 0 else (math.pi / 2 - a), 0.03, 0.14, 3)
        for ad in (-58, -22, 14):                                      # ribbon
            a = math.radians(ad)
            c, d = math.cos(a), math.sin(a)
            stroke([(s * 0.64 * c, 0.64 * d - 0.03), (s * 0.965 * c, 0.965 * d + 0.03)], 0.052, 0.052, 0, 0.185, 1)
    stroke([(-0.30, -0.80), (-0.1, -0.86), (0.1, -0.86), (0.30, -0.80)], 0.085, 0.085, 0, 0.19, 1)
    # globe with its grid
    gy, gr = 0.05, 0.55
    p, q = U / gr, (V - gy) / gr
    e = 1 - p * p - q * q
    ball = np.where(e > 0, 0.03 + 0.12 * np.sqrt(np.maximum(e, 0)), -1)
    lon = p / np.sqrt(np.maximum(1e-3, 1 - q * q))
    line = np.minimum(np.min([np.abs(q - k) for k in (-0.5, 0.5)], 0), np.min([np.abs(lon - k) for k in (-0.6, 0.6)], 0) * np.sqrt(np.maximum(1e-3, 1 - q * q)))
    put(np.where((e > 0) & (line < 0.045), ball + 0.012, ball), 2)
    put(np.where((e > -0.09) & (e < 0.03), 0.075, -1), 0)              # its rim
    # hammer and sickle, larger than in the drawing: they have to read at a few pixels
    sick = [(0.04 + 0.33 * math.cos(math.radians(a)), 0.07 + 0.33 * math.sin(math.radians(a))) for a in range(-128, 113, 12)]
    stroke(sick[::-1], 0.02, 0.085, 0.1, 0.24, 0)
    stroke([sick[0], (sick[0][0] - 0.15, sick[0][1] - 0.13)], 0.055, 0.055, 0.1, 0.24, 0)
    stroke([(0.31, -0.33), (-0.20, 0.23)], 0.05, 0.05, 0.1, 0.27, 0)
    stroke([(-0.36, 0.16), (-0.11, 0.39)], 0.10, 0.10, 0.1, 0.30, 0)
    # the star
    a, r = np.arctan2(U, V - 0.90), np.hypot(U, V - 0.90)
    w = np.abs((a + math.pi / 5) % (2 * math.pi / 5) - math.pi / 5)
    edge = 0.19 * 0.40 * math.sin(math.pi / 5) / (np.sin(w) * (1 - 0.40 * math.cos(math.pi / 5)) + 0.40 * math.sin(math.pi / 5) * np.cos(w))
    put(np.where(r < edge, 0.06 + 0.12 * (1 - r / edge), -1), 1)
    me = bpy.data.meshes.new("emblem")
    idx = np.arange(n * n).reshape(n, n)
    keep = (H[:-1, :-1] > 0) | (H[1:, :-1] > 0) | (H[1:, 1:] > 0) | (H[:-1, 1:] > 0)
    f = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1)[keep]
    v = np.stack([x + R * np.where(H > 0, H, -0.02), cy + R * U, cz + R * V], -1).reshape(-1, 3)
    me.from_pydata(v.tolist(), [], f.tolist())
    me.update()
    for m in (_gilt(), mat("#a82820", rough=0.4, tex="flat"), mat("#2c4450", rough=0.6, metal=0.0, tex="flat"), mat("#b07c28", rough=0.5, metal=0.25, tex="flat")):
        me.materials.append(m)
    corner = np.stack([kind[:-1, :-1], kind[1:, :-1], kind[1:, 1:], kind[:-1, 1:]], 0)
    hs = np.stack([H[:-1, :-1], H[1:, :-1], H[1:, 1:], H[:-1, 1:]], 0)
    k = np.take_along_axis(corner, hs.argmax(0)[None], 0)[0]          # a face belongs to the highest thing it touches
    me.polygons.foreach_set("material_index", k[keep].astype(np.int32))
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new("emblem", me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def emblem_stele(stage=3):
    """Outer-suburb park (1456): the emblem on a stone frame, a low wall with the slogan, a flower bed, birches. Towns build it often:
    small, and nothing on it that exists only once."""
    pale, dark = _stones(("#b4ac98", "#aca490", "#bab29e", "#a8a08c"), 0.85, "panel"), _stones(DARK, 0.4)
    paving(5.6, 4.2, 11.6, 13.4, seed=7, size=1.15)
    paving(11.6, 5.7, 16.0, 8.7, seed=8, size=1.15)
    # base, then the frame: two piers and a lintel round a dark polished slab
    ashlar(3.9, 4.0, 0, 6.4, 10.0, 0.34, dark, course=0.4, block=1.5, seed=1)
    ashlar(4.2, 4.3, 0.34, 6.05, 9.7, 0.8, pale, course=0.5, block=1.7, seed=2)
    y0, y1, zt = 4.5, 9.5, 6.35
    ashlar(4.4, y0, 0.8, 5.7, y0 + 0.5, zt, pale, course=0.95, block=2, seed=3)
    ashlar(4.4, y1 - 0.5, 0.8, 5.7, y1, zt, pale, course=0.95, block=2, seed=4)
    ashlar(4.4, y0, zt, 5.7, y1, zt + 0.5, pale, course=0.5, block=1.6, seed=5)
    box(4.28, y0 - 0.12, zt + 0.5, 5.84, y1 + 0.12, zt + 0.66, pale[0])
    box(4.7, y0 + 0.45, 0.8, 5.46, y1 - 0.45, zt, mat("#4c2826", rough=0.3))
    ashlar(4.6, y0 + 0.5, 0.8, 5.62, y1 - 0.5, 1.75, pale, course=0.95, block=1.8, seed=6)
    emblem((y0 + y1) / 2 - 0.12, 4.05, 5.46, 1.86)
    # the low wall with the slogan
    ashlar(4.5, 9.9, 0, 5.5, 15.2, 0.3, dark, course=0.3, block=1.6, seed=7)
    ashlar(4.65, 9.5, 0.3, 5.35, 15.05, 1.85, pale, course=0.78, block=1.7, seed=8)
    box(4.55, 9.5, 1.85, 5.47, 15.15, 2.02, pale[1])
    text("СЛАВА ТРУДУ", 5.35, 10.0, 0.68, 0.9, mat("#7c2420", tex="flat"), face="x", width=4.8, depth=0.07)
    bed(6.0, 10.2, 7.5, 13.2, seed=2)
    bench(8.8, 12.6, along="x", flip=True)
    bench(8.4, 4.5, along="x")
    tree(2.0, 2.4, "birch", 10.5, 3)
    tree(1.6, 7.6, "birch", 9.0, 8)
    tree(2.4, 12.6, "birch", 9.6, 5)
