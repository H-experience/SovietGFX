"""Sculpted figures for monuments: bodies and drapery as distance fields, meshed with surface nets (numpy only).

Tubes and balls look like shop-window dummies. Here a figure is some eighty muscles, bones and cloth masses that melt into
each other, like clay on an armature. Coordinates of a figure are (f, l, u) = forward, left, up in units where a man
is 1.8 tall; `place()` turns the finished group into the world.

    fld = Field((-1, -1, 0), (1, 1, 2.5), 0.012)   # a block of clay: lower corner, upper corner, voxel
    fld.cap(p0, p1, r0, r1, k)                     # add a tapered capsule, k = how softly it melts into the rest
    fld.ell(centre, radii, axes, k)                # add an ellipsoid; axes = frame(direction, side) or None
    fld.block(centre, half, axes, rnd, k)          # add a block with rounded edges
    fld.cut_ell(...), fld.cut_cap(...)             # carve
    ob = fld.mesh(material)                        # surface nets, smoothed

    body(fld, J, woman=False)                      # a nude heroic body on the joints J (see MAN, WOMAN)
    head(fld, J, woman=False), fist(...), open_hand(...)
    trousers(fld, J), skirt(fld, J), ribbon(path, widths, ...)        # garments
    steel(), granite(...)                          # weathered metal with dark folds, stone with ashlar joints
    worker_and_kolkhoz_woman(m)                    # the group; company_statue() = job 2632
"""
import math
import numpy as np
import bpy
from mathutils import Matrix, Vector
import kit
from kit import box, mat, mesh

V = lambda *a: np.array(a, dtype=np.float32)


def unit(v):
    v = np.asarray(v, dtype=np.float32)
    return v / (np.linalg.norm(v) or 1.0)


def frame(d, side):
    """Axes (3 rows): d itself, `side` made square to it, and their cross product."""
    a = unit(d)
    s = np.asarray(side, dtype=np.float32)
    b = unit(s - a * float(np.dot(a, s)))
    return np.stack([a, b, np.cross(a, b)])


def lerp(a, b, t):
    return np.asarray(a, dtype=np.float32) * (1 - t) + np.asarray(b, dtype=np.float32) * t


def folds(phase):
    """Cloth: round crests, narrow deep valleys. 0 in the valley, 1 on the crest."""
    return (np.sin(phase * math.pi) ** 2 + 0.03) ** 0.38


class Field:
    def __init__(self, lo, hi, h=0.012):
        self.lo, self.h = np.asarray(lo, dtype=np.float32), h
        self.n = [int(math.ceil((hi[i] - lo[i]) / h)) + 1 for i in range(3)]
        self.d = np.full(self.n, 9.0, dtype=np.float32)

    def region(self, lo, hi, pad):
        """The slices of the grid from lo to hi (+ pad) and their coordinates."""
        sl, ax = [], []
        for i in range(3):
            a = max(0, int((lo[i] - pad - self.lo[i]) / self.h))
            b = min(self.n[i], int((hi[i] + pad - self.lo[i]) / self.h) + 2)
            sl.append(slice(a, max(a, b)))
            ax.append(self.lo[i] + self.h * np.arange(a, max(a, b), dtype=np.float32))
        return tuple(sl), np.meshgrid(*ax, indexing="ij")

    def join(self, sl, d, k):
        a = self.d[sl]
        if k > 0:
            h = np.maximum(k - np.abs(a - d), 0) / k
            self.d[sl] = np.minimum(a, d) - h * h * k * 0.25
        else:
            self.d[sl] = np.minimum(a, d)

    def carve(self, sl, d, k):
        a = self.d[sl]
        h = np.maximum(k - np.abs(a + d), 0) / k if k > 0 else 0
        self.d[sl] = np.maximum(a, -d) + h * h * k * 0.25

    @staticmethod
    def _cap(P, p0, p1, r0, r1):
        p0, p1 = np.asarray(p0, dtype=np.float32), np.asarray(p1, dtype=np.float32)
        ba = p1 - p0
        q = [P[i] - p0[i] for i in range(3)]
        t = np.clip(sum(q[i] * ba[i] for i in range(3)) / max(1e-9, float(ba @ ba)), 0, 1)
        return np.sqrt(sum((q[i] - t * ba[i]) ** 2 for i in range(3))) - (r0 + (r1 - r0) * t)

    @staticmethod
    def _ell(P, c, r, R):
        q = [P[i] - c[i] for i in range(3)]
        if R is not None:
            q = [sum(R[j][i] * q[i] for i in range(3)) for j in range(3)]
        k0 = np.sqrt(sum((q[i] / r[i]) ** 2 for i in range(3)))
        k1 = np.sqrt(sum((q[i] / (r[i] * r[i])) ** 2 for i in range(3)))
        return k0 * (k0 - 1) / np.maximum(k1, 1e-6)

    def cap(self, p0, p1, r0, r1, k=0.03, cut=False):
        r = max(r0, r1) + k + 3 * self.h
        sl, P = self.region(np.minimum(p0, p1), np.maximum(p0, p1), r)
        (self.carve if cut else self.join)(sl, self._cap(P, p0, p1, r0, r1), k)

    def ell(self, c, r, R=None, k=0.03, cut=False):
        m = max(r) + k + 3 * self.h
        sl, P = self.region(c, c, m)
        (self.carve if cut else self.join)(sl, self._ell(P, c, r, R), k)

    def cut_cap(self, *a, **kw):
        self.cap(*a, cut=True, **kw)

    def cut_ell(self, *a, **kw):
        self.ell(*a, cut=True, **kw)

    def block(self, c, half, R=None, rnd=0.01, k=0.0, cut=False):
        m = float(np.linalg.norm(half)) + k + 3 * self.h
        sl, P = self.region(c, c, m)
        q = [P[i] - c[i] for i in range(3)]
        if R is not None:
            q = [sum(R[j][i] * q[i] for i in range(3)) for j in range(3)]
        q = [np.abs(q[i]) - half[i] + rnd for i in range(3)]
        d = np.sqrt(sum(np.maximum(v, 0) ** 2 for v in q)) + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - rnd
        (self.carve if cut else self.join)(sl, d, k)

    def mesh(self, m, name="sculpt", smooth=2):
        v, f = surface_nets(self.d)
        ob = _object(v * self.h + self.lo, f, m, name)
        if smooth:
            md = ob.modifiers.new("s", "SMOOTH")
            md.factor, md.iterations = 0.5, smooth
        return ob


def _object(v, f, m, name):
    me = bpy.data.meshes.new(name)
    me.from_pydata(v.tolist(), [], f.tolist())
    me.update()
    me.materials.append(m)
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), dtype=bool))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def surface_nets(d):
    """Vertices (in voxels) and quads of the surface d = 0: one vertex in each cell the surface crosses."""
    n = np.array(d.shape)
    s = d < 0
    acc = np.zeros(tuple(n - 1) + (3,), dtype=np.float32)
    cnt = np.zeros(tuple(n - 1), dtype=np.float32)
    for ax in range(3):
        o = [a for a in range(3) if a != ax]
        for i in (0, 1):
            for j in (0, 1):
                sa = [slice(0, -1)] * 3
                sa[o[0]] = slice(i, n[o[0]] - 1 + i)
                sa[o[1]] = slice(j, n[o[1]] - 1 + j)
                sb = list(sa)
                sb[ax] = slice(1, None)
                a, b = d[tuple(sa)], d[tuple(sb)]
                x = (a < 0) != (b < 0)
                t = np.where(x, a / np.where(x, a - b, 1), 0)
                cnt += x
                acc[..., ax] += t
                acc[..., o[0]] += x * i
                acc[..., o[1]] += x * j
    on = cnt > 0
    idx = np.full(on.shape, -1, dtype=np.int64)
    idx[on] = np.arange(int(on.sum()))
    v = np.argwhere(on).astype(np.float32) + acc[on] / cnt[on][:, None]
    quads = []
    for ax in range(3):
        o = [(ax + 1) % 3, (ax + 2) % 3]
        sa, sb = [slice(1, -1)] * 3, [slice(1, -1)] * 3
        sa[ax], sb[ax] = slice(0, -1), slice(1, None)
        a, b = s[tuple(sa)], s[tuple(sb)]
        for flip, x in ((False, a & ~b), (True, ~a & b)):
            p = np.argwhere(x)
            if not len(p):
                continue
            p = p + 1
            p[:, ax] -= 1
            q = []
            for i, j in ((0, 0), (1, 0), (1, 1), (0, 1)):
                r = p.copy()
                r[:, o[0]] -= 1 - i
                r[:, o[1]] -= 1 - j
                q.append(idx[r[:, 0], r[:, 1], r[:, 2]])
            quads.append(np.stack(q[::-1] if flip else q, 1))
    return v, np.concatenate(quads)


# ---- bodies ------------------------------------------------------------------------------------------------
# Joints in (f, l, u). "in" is the raised arm and the leading leg, "out" the swept-back arm and the trailing leg;
# side = +1 when "in" is the figure's left. look = where the face points.

MAN = dict(side=1, pelvis=(0.0, 0, 0.92), waist=(0.02, 0, 1.10), chest=(0.09, 0, 1.33), neck=(0.13, 0, 1.53),
           head=(0.195, -0.02, 1.735), look=(1.0, 0.25, 0.27),
           sh_in=(0.11, 0.24, 1.50), el_in=(0.12, 0.33, 1.81), wr_in=(0.07, 0.35, 2.03),
           sh_out=(0.04, -0.27, 1.44), el_out=(-0.02, -0.46, 1.20), wr_out=(0.0, -0.68, 0.98),
           hip_in=(0.03, 0.10, 0.90), kn_in=(0.40, 0.12, 0.59), an_in=(0.40, 0.12, 0.10), toe_in=(0.64, 0.13, 0.035),
           hip_out=(-0.03, -0.10, 0.90), kn_out=(-0.30, -0.13, 0.50), an_out=(-0.63, -0.15, 0.17), toe_out=(-0.50, -0.17, 0.035))

WOMAN = dict(side=-1, pelvis=(0.0, 0, 0.88), waist=(0.03, 0, 1.06), chest=(0.10, 0, 1.25), neck=(0.14, 0, 1.42),
             head=(0.19, 0.0, 1.595), look=(1.0, 0.22, 0.29),
             sh_in=(0.14, -0.18, 1.40), el_in=(0.21, -0.21, 1.68), wr_in=(0.19, -0.13, 1.885),
             sh_out=(0.05, 0.19, 1.36), el_out=(-0.24, 0.31, 1.36), wr_out=(-0.51, 0.38, 1.42),
             hip_in=(0.03, -0.09, 0.86), kn_in=(0.38, -0.10, 0.56), an_in=(0.39, -0.10, 0.10), toe_in=(0.61, -0.11, 0.035),
             hip_out=(-0.03, 0.09, 0.86), kn_out=(-0.32, 0.12, 0.49), an_out=(-0.68, 0.15, 0.17), toe_out=(-0.55, 0.17, 0.035))


def limb_bone(fld, a, b, r0, r1, bulges, side, k=0.03):
    """A limb segment: the tapered core plus muscles (t along, offset towards axis1/axis2, length, thickness, width)."""
    a, b = V(*a), V(*b)
    R = frame(b - a, side)
    L = float(np.linalg.norm(b - a))
    fld.cap(a, b, r0, r1, k)
    for t, o1, o2, ln, th, wd in bulges:
        fld.ell(lerp(a, b, t) + R[1] * o1 + R[2] * o2, (ln * L, th, wd), R, k * 0.45)


def arm(fld, sh, el, wr, w=1.0, back=(0, 0, -1)):
    """Deltoid, biceps, triceps, elbow, the forearm's swell below it and a flat wrist."""
    limb_bone(fld, sh, el, 0.058 * w, 0.046 * w, [(0.05, 0.0, 0, 0.34, 0.078 * w, 0.074 * w),
              (0.55, -0.022 * w, 0, 0.36, 0.044 * w, 0.046 * w), (0.5, 0.026 * w, 0, 0.38, 0.042 * w, 0.046 * w)], back)
    limb_bone(fld, el, wr, 0.045 * w, 0.032 * w, [(0.26, 0.008 * w, 0, 0.36, 0.052 * w, 0.056 * w)], back)


def leg(fld, hip, kn, an, toe, w=1.0):
    """Thigh with quadriceps and hamstrings, a square knee, calf, shin and a heavy foot."""
    limb_bone(fld, hip, kn, 0.096 * w, 0.06 * w, [(0.42, 0.034 * w, 0, 0.42, 0.07 * w, 0.08 * w),
              (0.45, -0.035 * w, 0, 0.42, 0.06 * w, 0.072 * w)], (1, 0, 0.6), 0.04)
    fld.ell(V(*kn) + V(0.018, 0, 0.005) * w, (0.06 * w, 0.058 * w, 0.066 * w), None, 0.03)
    limb_bone(fld, kn, an, 0.055 * w, 0.037 * w, [(0.28, -0.035 * w, 0, 0.32, 0.052 * w, 0.056 * w)], (1, 0, 0.1), 0.03)
    foot(fld, an, toe, w)


def foot(fld, an, toe, w=1.0):
    """A heavy shoe: heel, instep, a broad toe cap, on a sole that ends flat."""
    an, toe = V(*an), V(*toe)
    d = toe - an
    lv = unit(V(d[0], d[1], 0))
    pitch = d[2] + 0.06                                                  # > 0: flat on the ground, < 0: heel raised
    flat = pitch > -0.03
    ax = lv if flat else unit(d + lv * 0.05)
    R = frame(ax, (0, 1, 0))
    dn = -R[2] if R[2][2] > 0 else R[2]
    heel = an - ax * 0.035 * w + dn * 0.045 * w
    tip = heel + ax * 0.235 * w
    fld.cap(an, an * 0.5 + heel * 0.5, 0.042 * w, 0.044 * w, 0.02)
    fld.cap(heel, lerp(heel, tip, 0.5), 0.042 * w, 0.044 * w, 0.02)
    fld.cap(an + ax * 0.02, lerp(heel, tip, 0.7), 0.036 * w, 0.036 * w, 0.02)
    fld.ell(lerp(heel, tip, 0.80), (0.075 * w, 0.050 * w, 0.036 * w), R, 0.015)
    fld.block(lerp(heel, tip, 0.45) + dn * 0.036 * w, (0.155 * w, 0.046 * w, 0.011 * w), R, 0.008, 0.0)


def body(fld, J, woman=False, legs=True):
    """Torso, arms and legs on the joints J."""
    P = {k: V(*v) for k, v in J.items() if isinstance(v, tuple)}
    s = J["side"]
    across = unit(P["sh_in"] * V(1, 1, 0.55) - P["sh_out"] * V(1, 1, 0.55)) * s      # to the figure's left
    spine = unit(P["neck"] - P["waist"])
    R = frame(spine, across)                         # R[0] up the spine, R[1] left, R[2] = back or front
    fwd = R[2] if R[2][0] > 0 else -R[2]
    q = 0.86 if woman else 1.0
    c, w, p, nk = P["chest"], P["waist"], P["pelvis"], P["neck"]
    if woman:
        fld.ell(p, (0.11, 0.165, 0.115), frame((0, 0, 1), (0, 1, 0)), 0.05)
        fld.cap(p, w, 0.115, 0.095, 0.05)
        fld.ell(w, (0.10, 0.115, 0.09), R, 0.05)
        fld.ell(c, (0.17, 0.155, 0.112), R, 0.05)
        fld.ell(c + fwd * 0.070 - R[0] * 0.010, (0.072, 0.125, 0.066), R, 0.05)          # the breast, one soft form
    else:
        fld.ell(p, (0.12, 0.155, 0.11), frame((0, 0, 1), (0, 1, 0)), 0.05)
        fld.cap(p, w, 0.12, 0.115, 0.05)
        fld.ell(w, (0.12, 0.138, 0.10), R, 0.05)
        fld.ell(c, (0.19, 0.20, 0.125), R, 0.03)
    for n in ("in", "out"):                          # trapezius and collar
        fld.cap(nk + R[0] * 0.01 - fwd * 0.02, P["sh_" + n], 0.052 * q, 0.056 * q, 0.05)
        fld.cap(c + R[0] * 0.10, P["sh_" + n], 0.07 * q, 0.062 * q, 0.05)
    hd = P["head"]
    fld.cap(nk - fwd * 0.012, lerp(nk, hd, 0.75) - fwd * 0.012, 0.062 * q, 0.055 * q, 0.03)
    arm(fld, P["sh_in"], P["el_in"], P["wr_in"], 0.84 if woman else 1.08, back=(-1, 0, 0))
    arm(fld, P["sh_out"], P["el_out"], P["wr_out"], 0.84 if woman else 1.08)
    if legs:
        for n in ("in", "out"):
            leg(fld, P["hip_" + n], P["kn_" + n], P["an_" + n], P["toe_" + n], 0.9 if woman else 1.05)


def head(fld, J, woman=False, size=1.1):
    """Skull, a calm brow, a short straight nose, closed lips, a strong jaw; hair in a few large masses swept back."""
    c = V(*J["head"])
    R = frame(J["look"], (0, 1, 0))
    if R[2][2] < 0:
        R = np.stack([R[0], R[1], -R[2]])
    s = size * (0.94 if woman else 1.0)
    A = lambda f, l, u: c + (R[0] * f + R[1] * l + R[2] * u) * s
    E = lambda a, r, k=0.015, cut=False, RR=R: fld.ell(A(*a), tuple(x * s for x in r), RR, k * s, cut)
    B = lambda a, h, rnd, k: fld.block(A(*a), tuple(x * s for x in h), R, rnd * s, k * s)
    j = 0.88 if woman else 1.0
    E((-0.012, 0, 0.025), (0.098, 0.078, 0.092), 0.02)                      # skull
    B((0.022, 0, -0.036), (0.054, 0.053 * j, 0.066), 0.030, 0.025)          # face
    B((0.036, 0, -0.092), (0.044, 0.040 * j, 0.022), 0.016, 0.022)          # jaw and chin
    B((0.078, 0, 0.026), (0.016, 0.052 * j, 0.012), 0.010, 0.016)           # brow
    for sd in (-1, 1):
        E((0.062, 0.036 * sd, -0.024), (0.026, 0.024, 0.022), 0.02)         # cheekbones
        E((0.098, 0.030 * sd, 0.002), (0.019, 0.019, 0.011), 0.008, True)   # eyes: shallow, under the brow
        E((-0.01, 0.078 * sd, -0.015), (0.018, 0.012, 0.028), 0.006)        # ears
    fld.cap(A(0.086, 0, 0.018), A(0.103, 0, -0.024), 0.011 * s, 0.014 * s, 0.012 * s)               # nose
    B((0.052, 0, -0.046), (0.030, 0.026 * j, 0.022), 0.014, 0.02)           # upper lip, no hollow under the nose
    fld.cap(A(0.073, -0.015, -0.060), A(0.073, 0.015, -0.060), 0.008 * s, 0.008 * s, 0.004 * s)     # lips
    if woman:                                                               # bobbed hair in three broad waves
        E((-0.032, 0, 0.056), (0.102, 0.093, 0.080), 0.003)
        for sd in (-1, 0, 1):
            y = 0.066 * sd
            top = 0.075 if sd == 0 else 0.018
            fld.cap(A(0.052 - 0.02 * abs(sd), y * 0.9, top + 0.004), A(-0.075, y * 1.08, top + 0.008), 0.024 * s, 0.044 * s, 0.006)
            fld.cap(A(-0.075, y * 1.05, top + 0.004), A(-0.205, y * 0.8, top * 0.7), 0.042 * s, 0.022 * s, 0.012)
    else:                                                                   # thick hair combed back in one mass
        E((-0.034, 0, 0.056), (0.094, 0.091, 0.078), 0.003)
        for sd in (-1, 0, 1):
            y = 0.042 * sd
            fld.cap(A(0.066 - 0.012 * abs(sd), y, 0.086 - 0.010 * abs(sd)), A(-0.02, y * 1.2, 0.112 - 0.016 * abs(sd)), 0.020 * s, 0.032 * s, 0.006)
            fld.cap(A(-0.02, y * 1.2, 0.112 - 0.016 * abs(sd)), A(-0.115, y, 0.062), 0.032 * s, 0.030 * s, 0.010)


def fist(fld, wr, fore, grip, w=1.0):
    """A blocky fist round a shaft that runs along `grip`; returns its centre. fore = direction of the forearm."""
    # R[0] along the shaft, R[1] the back of the hand (onwards from the arm, or forward if the shaft continues the arm)
    along = abs(float(unit(fore) @ unit(grip))) > 0.8
    R = frame(grip, (0.6, -1, 0) if along else fore)
    c = V(*wr) + unit(fore) * 0.075 * w
    fld.block(c - R[1] * 0.012 * w, (0.052 * w, 0.045 * w, 0.044 * w), R, 0.02 * w, 0.02)
    for i in range(4):
        o = c + R[0] * (i - 1.5) * 0.027 * w
        for a, b in ((-0.052, 0.02), (0.02, 0.052)):
            fld.cap(o + R[1] * a * 0.4 + R[2] * 0.045 * w, o + R[1] * b * w + R[2] * 0.03 * w, 0.0145 * w, 0.0145 * w, 0.003)
    fld.cap(c - R[1] * 0.03 * w - R[2] * 0.04 * w, c + R[0] * 0.05 * w + R[1] * 0.04 * w, 0.019 * w, 0.016 * w, 0.006)
    return c


def open_hand(fld, wr, fore, palm, w=1.0):
    """An open hand swept back: palm = the normal of the palm."""
    R = frame(fore, palm)
    a = V(*wr)
    fld.block(a + R[0] * 0.055 * w, (0.055 * w, 0.018 * w, 0.046 * w), R, 0.014 * w, 0.02)
    for i in range(4):
        o = (i - 1.5) * 0.024 * w
        p = a + R[0] * 0.10 * w + R[2] * o
        q = p + R[0] * 0.045 * w + R[2] * o * 0.25 + R[1] * 0.006
        fld.cap(p, q, 0.0135 * w, 0.013 * w, 0.004)
        fld.cap(q, q + R[0] * (0.035 + 0.008 * (i in (1, 2))) * w + R[1] * 0.016 * w, 0.013 * w, 0.010 * w, 0.004)
    fld.cap(a + R[0] * 0.03 * w + R[2] * 0.04 * w, a + R[0] * 0.09 * w + R[2] * 0.085 * w + R[1] * 0.01, 0.018 * w, 0.012 * w, 0.008)


# ---- garments ----------------------------------------------------------------------------------------------

def trousers(fld, J, w=1.0):
    """Wide work trousers blown against the front of the leg, their folds pulling back from knee and hip."""
    P = {k: V(*v) for k, v in J.items() if isinstance(v, tuple)}
    for n, sd in (("in", J["side"]), ("out", -J["side"])):
        hip, kn, an = P["hip_" + n], P["kn_" + n], P["an_" + n]
        end = lerp(kn, an, 0.95)
        lo = np.minimum(np.minimum(hip, kn), end)
        hi = np.maximum(np.maximum(hip, kn), end)
        sl, (F, L, U) = fld.region(lo, hi, 0.26)
        X = (F, L, U)
        back = V(-0.040, 0, 0)
        d1 = fld._cap(X, hip + V(-0.005, 0, 0), kn + back * 0.3, 0.128 * w, 0.092 * w)
        d2 = fld._cap(X, kn + back * 0.3, end + back, 0.094 * w, 0.122 * w)
        h = np.maximum(0.05 - np.abs(d1 - d2), 0) / 0.05
        d = np.minimum(d1, d2) - h * h * 0.05 * 0.25
        behind = np.clip((kn[0] - F) * 6 + 0.55, 0.38, 1)            # taut over the knee, loose behind it
        ph = (U - 0.9 * (kn[0] - F) - kn[2]) * 6.5 + 0.35 * np.sin(L * 16 + F * 9 + U * 5)
        d = d - 0.040 * w * behind * folds(ph) * np.clip((U - end[2]) / 0.22, 0.25, 1) + 0.012
        shin = unit(an - kn)
        cut = (F - end[0]) * shin[0] + (L - end[1]) * shin[1] + (U - end[2]) * shin[2] - 0.02 * np.sin(F * 30)
        d = np.maximum(d, cut)
        fld.join(sl, d * 0.8, 0.012)
    p = P["pelvis"]
    fld.ell(p + V(0, 0, -0.01), (0.135 * w, 0.175 * w, 0.13), None, 0.03)
    fld.ell(P["waist"] + V(0, 0, -0.045), (0.122, 0.146, 0.026), None, 0.02)     # belt


def skirt(fld, J, hem=0.36, billow=0.80):
    """A heavy skirt from the waist: tight over the leading thigh, streaming back; folds fan out from the front hip."""
    w = V(*J["waist"])
    kn = V(*J["kn_in"])
    top = w[2] + 0.0
    sl, (F, L, U) = fld.region(V(w[0] - 1.1, w[1] - 0.5, hem - 0.1), V(w[0] + 0.6, w[1] + 0.5, top), 0.05)
    L = L - w[1]

    t = np.clip((top - U) / (top - hem), 0, 1.15)
    front = w[0] + 0.105 + (kn[0] + 0.11 - w[0] - 0.105) * np.clip(t * 1.35, 0, 1) ** 0.85
    rear = w[0] - 0.10 - billow * np.clip(t, 0, 1.1) ** 1.35
    a, fc = (front - rear) / 2, (front + rear) / 2
    x = (F - fc) / a
    wd = (0.125 + 0.15 * t ** 0.8) * (1.0 - 0.25 * np.clip(-x, 0, 1) ** 2)
    e = np.sqrt(np.abs(x) ** 2.3 + np.abs(L / wd) ** 2.3 + 1e-6)
    g = np.sqrt((x / a) ** 2 + (L / wd / wd) ** 2) / np.maximum(e, 0.2)
    plain = (e - 1) / np.maximum(g, 0.8)
    # few, heavy, uneven folds: they start under the belt at the front hip and bend back in the wind
    pf, pu = F - w[0] - 0.13, top + 0.04 - U
    rr = np.sqrt(pf ** 2 + pu ** 2)
    phi = np.arctan2(-pf, pu) - 0.55 * (rr - 0.3)                    # 0 = straight down, pi/2 = straight back
    ph = 4.0 * phi + 0.33 * np.sin(phi * 4.1 + 0.6) + 0.20 * np.sin(rr * 8.0 + L * 4) + 0.35 * (L < 0)
    amp = (0.010 + 0.150 * np.clip(rr - 0.05, 0, 0.7)) * np.clip(1.0 - 0.75 * x, 0.35, 1)
    soft = lambda q: (np.sin(q * math.pi) ** 2 + 0.10) ** 0.5            # valleys wide enough for the voxels
    d = plain - amp * (soft(ph) - 0.6) - 0.25 * amp * (soft(ph * 2 + 0.3 * np.sin(rr * 6)) - 0.6) * np.clip(rr * 2 - 0.4, 0, 1)
    low = hem + 0.035 * np.sin(ph * math.pi * 2) + 0.11 * np.clip((0.15 - F + w[0]) / 0.8, 0, 1.2) - U
    d = np.maximum(d, low * 0.8)
    inner = np.maximum(plain + 0.13, U - (hem + 0.30))
    d = np.maximum(d, -inner)
    d = np.maximum(d, U - top) * 0.7
    for ax in range(3):                                              # a light blur closes the pits in steep folds
        e = np.pad(d, [(1, 1) if a == ax else (0, 0) for a in range(3)], mode="edge")
        d = (np.take(e, range(0, d.shape[ax]), ax) + 2 * d + np.take(e, range(2, d.shape[ax] + 2), ax)) / 4
    fld.join(sl, d, 0.015)
    fld.ell(w + V(0, 0, 0.0), (0.112, 0.13, 0.026), None, 0.006)     # belt


def layer(fld, lo, hi, thick, inside, k=0.0):
    """Clothing that lies on the body: the surface moves out by `thick` (number or array function of f, l, u) wherever
    inside(f, l, u) < 0, with a clean edge there."""
    sl, (F, L, U) = fld.region(V(*lo), V(*hi), 0.0)
    t = thick(F, L, U) if callable(thick) else thick
    fld.join(sl, np.maximum(fld.d[sl] - t, inside(F, L, U)), k)


def bodice(fld, J):
    """The sarafan's top: cloth over the breast with a round neckline and broad straps, drawn in diagonal folds to the waist."""
    c, w, nk = V(*J["chest"]), V(*J["waist"]), V(*J["neck"])
    near = lerp(V(*J["sh_out"]), nk, 0.40)

    def inside(F, L, U):
        l = np.abs(L - c[1])
        neckline = U - (c[2] + 0.068 + 0.10 * np.clip((l - 0.055) / 0.05, 0, 3) ** 2 * 1.0)
        straps = np.maximum(np.abs(l - 0.105) - 0.028, U - (nk[2] + 0.05))
        arms = l - 0.155
        return np.maximum(np.maximum(np.minimum(neckline, straps), arms), w[2] - 0.02 - U)

    def thick(F, L, U):
        ph = np.arctan2(L - c[1] - 0.02, U - w[2] + 0.14) * 7.0 + (F - c[0]) * 3
        return 0.018 + 0.016 * folds(ph) * np.clip((c[2] - 0.03 - U) / 0.12, 0.0, 1)
    layer(fld, c - V(0.3, 0.2, 0.3), c + V(0.3, 0.2, 0.25), thick, inside)


def shirt(fld, J):
    """A plain work shirt: one planar chest, a straight front to the waist, sleeves rolled up above the elbow."""
    c, w = V(*J["chest"]), V(*J["waist"])
    R = frame(V(*J["neck"]) - w, (0, 1, 0))
    fwd = R[2] if R[2][0] > 0 else -R[2]
    fld.block(c + fwd * 0.035 + R[0] * 0.015, (0.150, 0.178, 0.100), R, 0.06, 0.03)          # chest
    fld.block(lerp(c, w, 0.62) + fwd * 0.030, (0.150, 0.148, 0.092), R, 0.055, 0.04)         # down to the belt
    nk = V(*J["neck"])
    fld.cap(c + R[0] * 0.09 + fwd * 0.03, nk - R[0] * 0.03, 0.115, 0.078, 0.05)            # closed at the collar
    for n in ("in", "out"):
        sh, el = V(*J["sh_" + n]), V(*J["el_" + n])
        end = lerp(sh, el, 0.66)
        fld.cap(sh, end, 0.080, 0.070, 0.03)
        fld.cap(lerp(sh, el, 0.56), end, 0.077, 0.077, 0.004)                                # the rolled cuff


def bib(fld, J):
    """The overalls over the shirt: a flat bib, two broad straight straps, a belt line."""
    c, w, nk = V(*J["chest"]), V(*J["waist"]), V(*J["neck"])

    def inside(F, L, U):
        l = np.abs(L - c[1])
        plate = np.maximum(np.maximum(l - 0.142, U - (c[2] + 0.035)), c[0] - F)
        straps = np.maximum(np.abs(l - 0.112) - 0.030, c[2] - U)
        return np.maximum(np.minimum(plate, straps), np.maximum(U - np.where((L - c[1]) * J["side"] > 0, nk[2] + 0.05, nk[2] - 0.07), w[2] - 0.03 - U))
    layer(fld, c - V(0.3, 0.3, 0.4), c + V(0.3, 0.3, 0.3), 0.022, inside)
    layer(fld, w - V(0.3, 0.3, 0.1), w + V(0.3, 0.3, 0.1), 0.020, lambda F, L, U: np.abs(U - w[2] + 0.02) - 0.026)


def catmull(pts, n):
    p = np.array([pts[0]] + list(pts) + [pts[-1]], dtype=np.float32)
    out = []
    m = len(pts) - 1
    for i in range(n):
        x = i / (n - 1) * m
        k = min(int(x), m - 1)
        t = x - k
        a, b, c, d = p[k], p[k + 1], p[k + 2], p[k + 3]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out, dtype=np.float32)


def ribbon(path, widths, m, up=(0, 0, 1), nf=3.0, amp=0.04, thick=0.022, seed=0.0, twist=None, skew=0.0, name="cloth"):
    """A heavy length of cloth along `path`: lengthwise folds that wander and swell, a rolled edge, real thickness.
    widths: one per path point; twist: degrees per path point (0 = hanging upright)."""
    ns, nv = 90, 34
    C = catmull(path, ns)
    W = catmull([(w, 0, 0) for w in widths], ns)[:, 0]
    TW = catmull([(t, 0, 0) for t in (twist or [0] * len(path))], ns)[:, 0]
    T = np.gradient(C, axis=0)
    mid = np.zeros((ns, nv, 3), dtype=np.float32)
    for i in range(ns):
        R = frame(T[i], up)
        a = math.radians(TW[i])
        side, nrm = R[1] * math.cos(a) + R[2] * math.sin(a), R[2] * math.cos(a) - R[1] * math.sin(a)
        s = i / (ns - 1)
        for j in range(nv):
            v = j / (nv - 1)
            ph = nf * v + 0.75 * math.sin(s * 5.2 + seed) * v * (1.3 - v) + 0.4 * math.sin(s * 8 + seed * 2) + 0.6 * s
            f = float(folds(np.float32(ph))) - 0.6
            flutter = 0.075 * math.sin(s * 10 + seed + v * 1.6) * s
            mid[i, j] = C[i] + T[i] * ns * skew * s ** 3 * (v - 0.5) * 0.12 + side * (v - 0.5) * W[i] + nrm * (amp * (0.5 + s) * f + flutter)
    n = np.cross(np.gradient(mid, axis=0), np.gradient(mid, axis=1))
    n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-9
    v = np.concatenate([(mid + n * thick / 2).reshape(-1, 3), (mid - n * thick / 2).reshape(-1, 3)])
    q = []
    N = ns * nv
    at = lambda i, j: i * nv + j
    for i in range(ns - 1):
        for j in range(nv - 1):
            a, b, c, d = at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)
            q += [(a, b, c, d), (N + d, N + c, N + b, N + a)]
    for i in range(ns - 1):
        for j in (0, nv - 1):
            a, b = at(i, j), at(i + 1, j)
            q.append((a, N + a, N + b, b) if j == 0 else (b, N + b, N + a, a))
    for j in range(nv - 1):
        for i in (0, ns - 1):
            a, b = at(i, j), at(i, j + 1)
            q.append((b, N + b, N + a, a) if i == 0 else (a, N + a, N + b, b))
    return _object(v, np.array(q), m, name)


# ---- materials ---------------------------------------------------------------------------------------------

def _nodes(name, rough, metal):
    m = bpy.data.materials.get(name)
    if m:
        return m, None, None, None
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rough, metal
    return m, nt, nt.links, b


def steel(name="sculpt_steel", light=(0.44, 0.455, 0.445), dark=(0.016, 0.02, 0.023), reach=1.1):
    """Weathered stainless steel: matt, with soot in the folds and rain streaks; reach = size of a fold in metres."""
    m, nt, l, b = _nodes(name, 0.55, 0.25)
    if nt is None:
        return m
    N = nt.nodes.new
    ao = N("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value, ao.samples = reach, 16
    r = N("ShaderNodeMapRange")
    r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = 0.50, 0.98
    l.new(ao.outputs["AO"], r.inputs["Value"])
    geo, mp, nz = N("ShaderNodeNewGeometry"), N("ShaderNodeMapping"), N("ShaderNodeTexNoise")
    mp.inputs["Scale"].default_value = (2.2, 2.2, 0.35)
    l.new(geo.outputs["Position"], mp.inputs["Vector"])
    l.new(mp.outputs[0], nz.inputs["Vector"])
    st = N("ShaderNodeMapRange")
    st.inputs["To Min"].default_value, st.inputs["To Max"].default_value = 0.8, 1.12
    l.new(nz.outputs["Fac"], st.inputs["Value"])
    sep, wash = N("ShaderNodeSeparateXYZ"), N("ShaderNodeMapRange")          # rain keeps the upper sides bright
    l.new(geo.outputs["Normal"], sep.inputs[0])
    wash.inputs["From Min"].default_value, wash.inputs["From Max"].default_value = -0.7, 0.75
    wash.inputs["To Min"].default_value, wash.inputs["To Max"].default_value = 0.20, 1.0
    l.new(sep.outputs[2], wash.inputs["Value"])
    pre, mul = N("ShaderNodeMath"), N("ShaderNodeMath")
    pre.operation = mul.operation = "MULTIPLY"
    l.new(r.outputs[0], pre.inputs[0])
    l.new(wash.outputs[0], pre.inputs[1])
    l.new(pre.outputs[0], mul.inputs[0])
    l.new(st.outputs[0], mul.inputs[1])
    mix = N("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value, mix.inputs[7].default_value = dark + (1,), light + (1,)
    l.new(mul.outputs[0], mix.inputs["Factor"])
    l.new(mix.outputs[2], b.inputs["Base Color"])
    return m


# ---- the group ---------------------------------------------------------------------------------------------

def shifted(J, d, **kw):
    J = {k: (tuple(np.asarray(v) + np.asarray(d)) if isinstance(v, tuple) and k != "look" else v) for k, v in J.items()}
    J.update(kw)
    return J


def worker_and_kolkhoz_woman(m, view=(1.0, 1.0), h=0.012):
    """The pair in one stride, (0, 0, 0) on the plinth between the feet. view: the camera's direction in the group's own
    (f, l) plane; hammer and sickle are held square to it, so that they are read."""
    man = shifted(MAN, (0.10, -0.31, 0))
    wom = shifted(WOMAN, (-0.04, 0.31, 0))
    vw = unit(V(view[0], view[1], 0))
    right = np.cross(V(0, 0, 1), vw)                 # to the right on screen
    up = V(0, 0, 1)
    # the worker
    g = Field((-0.75, -1.35, 0), (0.95, 0.26, 2.40), h)
    body(g, man)
    head(g, man, size=1.2)
    trousers(g, man)
    shirt(g, man)
    bib(g, man)
    shaft = unit(up * 1.0 + right * 0.16)
    hc = fist(g, man["wr_in"], V(*man["wr_in"]) - V(*man["el_in"]), shaft, 1.2)
    open_hand(g, man["wr_out"], V(*man["wr_out"]) - V(*man["el_out"]), (0.1, 0.2, -1), 1.25)
    obs = [g.mesh(m, "worker")]
    # the kolkhoz woman
    g = Field((-1.0, -0.05, 0), (0.75, 0.88, 2.2), h)
    body(g, wom, woman=True)
    head(g, wom, woman=True, size=1.16)
    bodice(g, wom)
    skirt(g, wom)
    grip = unit(up * 1.0 - right * 0.1)
    sc = fist(g, wom["wr_in"], V(*wom["wr_in"]) - V(*wom["el_in"]), grip, 1.1)
    fist(g, wom["wr_out"], V(*wom["wr_out"]) - V(*wom["el_out"]), (0.1, 0.2, 1), 1.05)
    obs.append(g.mesh(m, "kolkhoz_woman", smooth=3))
    # hammer: shaft and a square head; sickle: grip and a crescent that swings round it
    lo = np.minimum(hc, sc) - 0.7
    g = Field(lo, np.maximum(hc, sc) + V(0.7, 0.7, 0.95), h)
    top = hc + shaft * 0.27
    g.cap(hc - shaft * 0.15, top, 0.022, 0.024, 0)
    R = frame(unit(np.cross(vw, shaft)), shaft)
    g.block(top, (0.128, 0.058, 0.058), R, 0.008, 0)
    obs.append(g.mesh(m, "hammer", smooth=1))
    g = Field(lo, np.maximum(hc, sc) + V(0.7, 0.7, 0.95), h)
    g.cap(sc - grip * 0.12, sc + grip * 0.12, 0.026, 0.022, 0)
    base = sc + grip * 0.12
    rr = 0.34
    cc = base + up * 0.31 - right * 0.02
    prev = base
    for i in range(21):
        t = i / 20
        a = math.radians(-72 + 212 * t)
        p = cc + (right * math.cos(a) + up * math.sin(a)) * rr * (1 + 0.12 * t)
        r = 0.010 + 0.040 * math.sin(math.pi * min(1, 0.12 + 0.88 * t)) ** 0.8
        g.cap(prev, p, r, r, 0)
        prev = p
    obs.append(g.mesh(m, "sickle", smooth=1))
    # the scarf, from behind their backs through her hand and far out behind
    hand = V(*wom["wr_out"]) + V(-0.07, 0.02, 0.02)
    path = [(0.0, 0.02, 1.34), (-0.30, 0.30, 1.22), tuple(hand + V(0.10, 0.02, -0.08)), tuple(hand + V(-0.20, 0.05, -0.02)),
            tuple(hand + V(-0.42, 0.0, 0.0)), tuple(hand + V(-0.66, 0.06, 0.10))]
    obs.append(ribbon(path, (0.22, 0.32, 0.20, 0.34, 0.42, 0.34), m, twist=(0, 10, 0, 18, -14, 24), skew=1.0, name="scarf"))
    return obs


def place(obs, at, scale, turn=0.0):
    """Scale the group and put its origin at `at`, turned `turn` degrees (0 = striding towards +X)."""
    T = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Scale(scale, 4)
    for o in obs:
        o.matrix_world = T @ o.matrix_world


TURN, SIZE = -8.0, 4.3


def statue(at=(8.0, 8.0, 0.0)):
    a = math.radians(45 - TURN)
    obs = worker_and_kolkhoz_woman(steel(), view=(math.cos(a), math.sin(a)))
    place(obs, at, SIZE, TURN)
    return obs


# ---- pedestal and square -----------------------------------------------------------------------------------

class Die:
    """A battered block (a frustum) round (cx, cy): half sizes (ax, ay) at z0 and (bx, by) at z1. at(face, u, z, out) is a point
    on its +X face ("x", u along +Y) or +Y face ("y", u along -X), u in metres from the middle, `out` metres before the wall."""

    def __init__(self, cx, cy, z0, z1, a, b):
        self.c, self.z, self.a, self.b = (cx, cy), (z0, z1), a, b

    def half(self, z):
        t = (z - self.z[0]) / (self.z[1] - self.z[0])
        return tuple(self.a[i] + (self.b[i] - self.a[i]) * t for i in (0, 1))

    def at(self, face, u, z, out=0.0):
        hx, hy = self.half(z)
        if face == "x":
            return (self.c[0] + hx + out, self.c[1] + u, z)
        return (self.c[0] - u, self.c[1] + hy + out, z)

    def solid(self, m, grow=0.0):
        v = [(self.c[0] + sx * (h[0] + grow), self.c[1] + sy * (h[1] + grow), z) for z, h in zip(self.z, (self.a, self.b))
             for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        return mesh(v, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, "die")

    def slab(self, face, u0, u1, z0, z1, d0, d1, m):
        """A plate on the face, from u0 to u1 (metres, or callables of z) and z0 to z1, d0 .. d1 before the wall."""
        g = lambda u, z: u(z) if callable(u) else u
        v = [self.at(face, g(u, z), z, d) for d in (d0, d1) for u, z in ((u0, z0), (u1, z0), (u1, z1), (u0, z1))]
        return mesh(v, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, "slab")


def ashlar(die, courses, length, tones, core):
    """Dressed blocks with open joints on the two visible faces of a die."""
    die.solid(core)
    z0, z1 = die.z
    h, g = (z1 - z0) / courses, 0.035
    k = 0
    for c in range(courses):
        za, zb = z0 + c * h + g, z0 + (c + 1) * h - g * 0.3
        for face, i in (("x", 1), ("y", 0)):
            w = die.half(z0)[i]
            n = max(2, round(2 * w / length))
            edges = [-1.0] + [(-1 + 2 * (j + (0.5 if c % 2 else 0)) / n) for j in range(0 if c % 2 else 1, n)] + [1.0]
            for e0, e1 in zip(edges, edges[1:]):
                k += 1
                f = lambda e, d: (lambda z: e * die.half(z)[i] + (0.05 * e if abs(e) == 1 else d))
                die.slab(face, f(e0, g), f(e1, -g), za, zb, 0, 0.05, tones[(k * 7 + c * 3) % len(tones)])


def bronze(name="sculpt_bronze"):
    """Old bronze: brown, green in the hollows."""
    return steel(name, light=(0.21, 0.155, 0.085), dark=(0.02, 0.036, 0.028), reach=0.35)


def company_cloth(name="sculpt_cc"):
    """Company colour (magenta) seen by the camera only: to light that bounces off it the cloth is grey, or the granite
    beside it would turn pink and stay so in every company's colour."""
    m, nt, l, b = _nodes(name, 0.9, 0.0)
    if nt is None:
        return m
    lp, mix = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value, mix.inputs[7].default_value = (0.08, 0.08, 0.08, 1), (0.27, 0.0, 0.27, 1)
    l.new(lp.outputs["Is Camera Ray"], mix.inputs["Factor"])
    l.new(mix.outputs[2], b.inputs["Base Color"])
    b.inputs["Specular IOR Level"].default_value = 0.0
    return m


def frieze(die, face, u0, u1, z0, z1, m):
    """A bronze relief on the die: a crowd on the march towards the front of the monument, in two overlapping ranks, no two
    alike: tall and short, with a banner, a flag, a hammer and a sheaf on their shoulders, an arm raised."""
    w, h = u1 - u0, z1 - z0
    die.slab(face, u0 - 0.09, u1 + 0.09, z0 - 0.09, z1 + 0.09, 0.03, 0.10, m)
    g = Field((0, 0, -0.1), (w, h, 0.35), 0.022)                       # u along the panel, v up, out of the wall
    g.block((w / 2, h / 2, -0.05), (w / 2, h / 2, 0.06), None, 0.01)
    # place along the panel (0..1), height, rank (0 = behind), what they carry
    crowd = ((0.10, 0.66, 0, ""), (0.27, 0.72, 0, "banner"), (0.45, 0.63, 0, ""), (0.66, 0.70, 0, "flag"), (0.88, 0.64, 0, ""),
             (0.07, 0.60, 1, "hammer"), (0.21, 0.55, 1, ""), (0.38, 0.62, 1, "sheaf"), (0.56, 0.54, 1, "wave"),
             (0.72, 0.60, 1, ""), (0.93, 0.56, 1, "hammer"))
    for k, (x, tall, near, tool) in enumerate(crowd):
        x, s, o = x * w, tall * h, 0.015 + 0.045 * near
        P = lambda a, b, c=0.0: (x - a * s, b * s, o + c)               # a = marching direction (to the front)
        st = 0.13 + 0.05 * (k * 5 % 4) / 3
        g.cap(P(0.0, 0.45), P(0.05, 0.74), 0.13 * s, 0.14 * s, 0.03)
        g.cap(P(0.07, 0.93, 0.02), P(0.08, 0.95, 0.02), 0.08 * s, 0.08 * s, 0.01)
        g.cap(P(0.0, 0.47), P(st, 0.02), 0.09 * s, 0.06 * s, 0.03)
        g.cap(P(0.0, 0.47), P(-st - 0.03, 0.03), 0.09 * s, 0.06 * s, 0.03)
        if tool in ("banner", "flag"):
            top = (x - 0.10 * w * (tool == "flag"), h * 0.95, o)
            g.cap(P(0.10, 0.60, 0.03), top, 0.022, 0.022, 0.005)
            n = 9
            for i in range(n):                                          # the cloth blows back
                a = i / (n - 1) * w * (0.26 if tool == "banner" else 0.20)
                g.cap((top[0] + a, h * 0.92 + 0.02 * math.sin(i), o), (top[0] + a, h * 0.72 + 0.03 * math.sin(i * 0.9), o),
                      0.035, 0.035, 0.02)
        elif tool == "hammer":
            g.cap(P(0.16, 0.62, 0.04), P(-0.12, 1.08, 0.03), 0.022, 0.022, 0.0)
            g.cap(P(-0.20, 1.02, 0.03), P(-0.04, 1.14, 0.03), 0.05, 0.05, 0.0)
        elif tool == "sheaf":
            g.cap(P(0.14, 0.66, 0.04), P(-0.20, 0.98, 0.03), 0.05, 0.10, 0.01)
        elif tool == "wave":
            g.cap(P(0.05, 0.74, 0.02), P(0.24, 1.10, 0.02), 0.05 * s, 0.04 * s, 0.01)
    ob = g.mesh(m, "frieze", smooth=1)
    for v in ob.data.vertices:
        a, b, c = v.co
        v.co = die.at(face, u0 + a if face == "x" else u1 - a, z0 + b, 0.08 + c)
    if face == "y":
        ob.data.flip_normals()
    return ob


def wreath(die, face, z, r, m):
    """A bronze wreath with a five-pointed star, on the middle of a face."""
    g = Field((-r * 1.3, -r * 1.3, -0.1), (r * 1.3, r * 1.3, 0.3), 0.025)
    n = 11
    for sd in (-1, 1):
        for i in range(n):
            a = math.radians(-82 + 150 * i / (n - 1))
            c = V(sd * math.cos(a) * r, math.sin(a) * r, 0.06)
            t = V(-sd * math.sin(a), math.cos(a), 0)
            o = V(sd * math.cos(a), math.sin(a), 0)
            for q in (-0.5, 0.5):
                e = c + o * q * 0.16 * r
                g.cap(e, e + unit(t + o * q * 0.9) * 0.24 * r, 0.085 * r, 0.03 * r, 0.01)
    ob = g.mesh(m, "wreath", smooth=1)
    st, R = [], r * 0.66
    for i in range(10):
        a = math.pi / 2 + i * math.pi / 5
        q = R if i % 2 == 0 else R * 0.42
        st.append((math.cos(a) * q, math.sin(a) * q, 0.03))
    st.append((0, 0, 0.2))
    so = mesh(st, [(i, (i + 1) % 10, 10) for i in range(10)], m, "star")
    for o in (ob, so):
        for v in o.data.vertices:
            a, b, c = v.co
            v.co = die.at(face, a if face == "x" else -a, z + b, 0.06 + c)
    return ob


def hanging(die, face, u, w, ztop, zlow, m, rod, seed=0.0):
    """A cloth in company colour hanging down the wall from a bronze rod: soft vertical folds, a swallow-tailed hem."""
    nu, nz = 25, 26
    v, q = [], []
    for j in range(nz):
        t = j / (nz - 1)
        for i in range(nu):
            s = i / (nu - 1)
            end = zlow + 0.34 * w * (1 - abs(2 * s - 1))                # the notch of the swallow tail
            z = ztop + (end - ztop) * t
            wob = 0.05 * math.sin(3.2 * t + seed + 2 * s)
            d = 0.10 + 0.14 * (0.35 + 0.65 * t) * float(folds(np.float32(3.0 * s + 0.35 * math.sin(2.4 * t + seed)))) + 0.03 * t
            v.append(die.at(face, u + (s - 0.5) * w * (1 - 0.06 * math.sin(math.pi * t)) + wob * t, z, d))
    for j in range(nz - 1):
        for i in range(nu - 1):
            a = j * nu + i
            q.append((a, a + nu, a + nu + 1, a + 1))
    ob = mesh(v, q, m, "hanging")
    rim = [j * nu for j in range(nz)] + [(nz - 1) * nu + i for i in range(1, nu)] + [j * nu + nu - 1 for j in range(nz - 2, -1, -1)]
    e, f = [], []                                                       # a dark selvedge: a clean edge in any colour
    for k, a in enumerate(rim):
        j, i = divmod(a, nu)
        side = -1 if i == 0 else 1 if i == nu - 1 else 0
        p, o = V(*v[a]), V(*die.at(face, 1, ztop)) - V(*die.at(face, 0, ztop))
        e += [tuple(p), tuple(p + o * side * 0.13 + V(0, 0, -0.15 if j == nz - 1 else 0))]
        if k:
            f.append((2 * k - 2, 2 * k - 1, 2 * k + 1, 2 * k))
    mesh(e, f, mat("#120c10", tex="flat"), "selvedge")
    for p in ob.data.polygons:
        p.use_smooth = True
    a, b = V(*die.at(face, u - w / 2 - 0.12, ztop, 0.13)), V(*die.at(face, u + w / 2 + 0.12, ztop, 0.13))
    kit.limb(tuple(a), tuple(b), 0.06, 0.06, rod, n=8)
    return ob


def pedestal(cx=8.0, cy=8.0):
    """Steps, a dark base, a battered die of red granite blocks, a cornice and the plinth the figures stride on.
    Bronze frieze and wreath, cloths in company colour beside them. Returns the height of its top."""
    grey, grey2 = mat("#8f8e88", rough=0.6), mat("#7d7c77", rough=0.6)
    dark = mat("#4c4744", rough=0.4)
    red = [mat(c, rough=0.45) for c in ("#80544a", "#8a5c50", "#774c43", "#845a50", "#7c5148")]
    core = mat("#3a2a27", rough=0.9)
    F = lambda z0, z1, a, b, m: Die(cx, cy, z0, z1, a, b).solid(m)
    for z0, z1, hx, hy, m in ((0.0, 0.26, 5.0, 3.9, grey2), (0.26, 0.52, 4.6, 3.5, grey), (0.52, 0.78, 4.2, 3.1, grey2)):
        F(z0, z1, (hx, hy), (hx, hy), m)
        F(z1, z1 + 0.012, (hx, hy), (hx, hy), grey)
    F(0.78, 1.18, (3.95, 2.85), (3.95, 2.85), dark)
    F(1.18, 1.36, (3.95, 2.85), (3.72, 2.62), dark)
    die = Die(cx, cy, 1.36, 4.26, (3.60, 2.50), (3.36, 2.26))
    ashlar(die, 5, 1.7, red, core)
    F(4.26, 4.40, (3.44, 2.34), (3.66, 2.56), red[0])                   # cornice
    F(4.40, 4.62, (3.74, 2.64), (3.74, 2.64), red[1])
    F(4.62, 4.72, (3.74, 2.64), (3.50, 2.40), red[3])
    F(4.72, 5.0, (3.36, 2.26), (3.30, 2.20), mat("#625c57", rough=0.6, tex="panel"))      # the plinth of the group
    br = bronze()
    cc = company_cloth()
    frieze(die, "y", -1.55, 1.55, 1.95, 3.7, steel("sculpt_relief", (0.155, 0.120, 0.075), (0.05, 0.050, 0.036), 0.3))
    wreath(die, "x", 2.82, 0.8, br)
    for u in (-2.45, 2.45):
        hanging(die, "y", u, 1.05, 4.12, 1.62, cc, br, u)
    for u in (-1.62, 1.62):
        hanging(die, "x", u, 0.95, 4.12, 1.62, cc, br, u * 2)
    return 5.0


def flower_bed(x0, y0, x1, y1, seed=1):
    """A low granite curb, a clipped green edge and dense dull-red salvias, all of small leaves and petals."""
    import random
    rnd = random.Random(seed)
    curb = mat("#85847e", rough=0.6)
    for a in ((x0, y0, x1, y0 + 0.16), (x0, y1 - 0.16, x1, y1), (x0, y0 + 0.16, x0 + 0.16, y1 - 0.16),
              (x1 - 0.16, y0 + 0.16, x1, y1 - 0.16)):
        box(a[0], a[1], 0, a[2], a[3], 0.26, curb)
    box(x0 + 0.1, y0 + 0.1, 0, x1 - 0.1, y1 - 0.1, 0.2, mat("#3a3226"))
    parts = {}
    area = (x1 - x0) * (y1 - y0)
    for i in range(int(area * 150)):
        x, y = rnd.uniform(x0 + 0.2, x1 - 0.2), rnd.uniform(y0 + 0.2, y1 - 0.2)
        rim = min(x - x0, x1 - x, y - y0, y1 - y) < 0.52
        blossom = not rim and rnd.random() < 0.5
        z = 0.22 + (rnd.uniform(0.05, 0.28) if rim else rnd.uniform(0.25, 0.42) if blossom else rnd.uniform(0.0, 0.26))
        c = rnd.choice(("#8e2a22", "#9c3428", "#7c2420")) if blossom else rnd.choice(("#44602a", "#3a5424", "#506a30"))
        s, a, t = rnd.uniform(0.08, 0.14), rnd.uniform(0, 6.3), rnd.uniform(-0.7, 0.7)
        ux, uy = math.cos(a) * s, math.sin(a) * s
        v, f = parts.setdefault(c, ([], []))
        n = len(v)
        v += [(x - ux, y - uy, z - t * s), (x + uy, y - ux, z), (x + ux, y + uy, z + t * s), (x - uy, y + ux, z)]
        f.append((n, n + 1, n + 2, n + 3))
    for c, (v, f) in parts.items():
        mesh(v, f, mat(c, tex="flat"), "bed")


def lantern(x, y, h=3.9):
    """A cast-iron lamp post: base, shaft with rings, a bracket with two shaded lamps."""
    iron = mat("#33363a", rough=0.6, metal=0.3)
    glass = mat("#c8c4b0", tex="flat")
    kit.cyl(x, y, 0.03, 0.5, 0.25, iron, n=8, r1=0.17)
    kit.cyl(x, y, 0.5, h, 0.13, iron, n=8, r1=0.11)     # thick enough for the 8bpp alpha cut
    d = 0.42 / math.sqrt(2)
    kit.rod(x - d, y + d, h, x + d, y - d, h, 0.04, iron)
    for sd in (-1, 1):
        a, b = x + sd * d, y - sd * d
        kit.cyl(a, b, h - 0.42, h - 0.08, 0.11, glass, n=8, r1=0.16)
        kit.cone(a, b, h - 0.08, h + 0.14, 0.24, iron, n=8)


def square():
    """The paved square: granite kerb, slabs with joints, a darker band round the monument, beds, benches, lamps, spruces."""
    from models import monuments
    box(0.4, 0.4, 0, 15.6, 15.6, 0.02, mat("#6c6a64", tex="flat"))                 # joints
    tones = [mat(c, tex="panel") for c in ("#929089", "#8b8982", "#98958d")]
    band = mat("#77706a", tex="plain", rough=0.8)
    n, w = 10, 1.5
    for i in range(n):
        for j in range(n):
            x, y = 0.5 + i * w, 0.5 + j * w
            edge = i in (1, 8) and 1 <= j <= 8 or j in (1, 8) and 1 <= i <= 8
            box(x + 0.025, y + 0.025, 0, x + w - 0.025, y + w - 0.025, 0.04, band if edge else tones[(i * 5 + j * 3 + i * j) % 3])
    kerb = mat("#8c8c86", rough=0.6)
    for a in ((0.3, 0.3, 15.7, 0.5), (0.3, 15.5, 15.7, 15.7), (0.3, 0.5, 0.5, 15.5), (15.5, 0.5, 15.7, 15.5)):
        box(a[0], a[1], 0, a[2], a[3], 0.16, kerb)
    flower_bed(13.55, 5.2, 15.0, 10.8, 1)
    flower_bed(4.2, 13.1, 11.8, 14.6, 2)
    monuments.bench(13.9, 2.9)
    monuments.bench(1.4, 13.6, along="x")
    lantern(14.6, 1.5)
    lantern(1.5, 14.9)
    monuments.spruce(12.2, 1.7, 6.6)
    monuments.spruce(1.7, 11.8, 6.6)


def company_statue(stage=3):
    """The company's monument (2632): a worker and a kolkhoz woman in one stride, hammer and sickle raised, on a granite
    pedestal hung with cloths in company colour, on a small paved square."""
    square()
    statue((8.0, 8.0, pedestal()))
