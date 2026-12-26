"""Pitched roofs of small Soviet houses with real covering geometry (research: docs/design/ROOF_RESEARCH.md).

roof(x0, y0, x1, y1, z0, h, ...) replaces kit.gable / kit.hip for houses. It keeps their envelope (the
rectangle grown by `over`, eaves at z0, ridge at z0 + h) and builds:
  - a dark core (underlay), so nothing is see-through;
  - the covering on every slope, as geometry readable at 4x:
      slate  corrugated asbestos-cement sheets (шифер): wave profile, rows of sheets that overlap with a
             step, per-sheet tone (new / grey / lichen / dark streaked), a few orange lichen spots;
      tin    roof iron with standing seams (фальцевая кровля) every ~0.7 m, per-pane tone (faded, repainted,
             rust), painted green / red-brown (сурик) / galvanised grey;
      felt   roofing felt (рубероид) in strips down the slope, held by wooden battens over the joints;
      boards plank roof (тёс) of old izbas: two layers of grey weathered boards, a ridge log;
  - ridge caps (and hip caps), a fascia board along the eaves, bargeboards on the gables (carved on izbas,
    with the hanging "towel" board), an optional gutter with downpipes (town houses);
  - the gable wall triangle at the wall plane (boards or the wall material) under the overhang.
Helpers: stack() (brick chimney with a corbel, soot and a cap), tv_mast() (wave-channel TV antenna),
dormer() (a small gable dormer / slukhovoe okno). r.z_at(x, y) gives the roof height for placing them.

Sizes are slightly exaggerated where reality is below a pixel at 4x (slate waves 0.36 m instead of 0.15).
"""
import math
import random

import bpy
import kit
from kit import box, mat, cyl

# covering palettes: (weight, colour) per sheet / pane / strip; the first is the base tone
SLATE = ((6, "#7e7e78"), (3, "#787a72"), (2, "#86847c"), (2, "#74786c"), (1, "#949288"), (1, "#686a62"))
SLATE_OLD = ((5, "#70726a"), (3, "#6a6c62"), (2, "#787a72"), (2, "#666e5c"), (1, "#5c5e56"), (1, "#8a887e"))
LICHEN = ("#a08c58", "#8c8c60", "#5c6648")             # orange-yellow lichen, grey-green lichen, moss
TIN = {
    "green": ((10, "#4a6236"), (4, "#4d653a"), (3, "#475e33"), (1, "#546a40"), (0.6, "#5e5040")),
    "brown": ((10, "#7e4a3a"), (4, "#7a4738"), (3, "#764434"), (1, "#86503e"), (0.6, "#6c4a3c")),      # iron minium, years later
    # red-brown (сурик): picked so the rendered 1x colour sits on the DOS palette's dull brick reds (124/125)
    # in 8bpp, with little tonal spread (a wider spread dithered into orange / olive speckle and stripes)
    "red": ((10, "#9c3830"), (4, "#9a3a31"), (3, "#96362e"), (1, "#a03c32"), (0.6, "#8a3c30")),
    # the suburbs of the prefab city (1.5): grey-green paint gone dull, and one rusty roof among them
    "mossy": ((10, "#5a6656"), (4, "#5e6a59"), (3, "#566252"), (1, "#667060"), (0.6, "#6a6250")),
    "rust": ((10, "#745146"), (4, "#785548"), (3, "#6e4e44"), (1, "#80604f"), (0.6, "#666058")),
    "grey": ((10, "#6a6c6a"), (4, "#676967"), (3, "#6e706e"), (1, "#747674"), (0.6, "#6a5a4c")),
    "zinc": ((10, "#7a7e7e"), (4, "#767a7a"), (3, "#808484"), (1, "#6e706e"), (0.6, "#76645a")),
}
FELT = ((5, "#3e3c38"), (3, "#46443e"), (2, "#36342f"), (1, "#57544c"))
BOARDS = ((4, "#7c766a"), (3, "#706a5e"), (2, "#878072"), (2, "#645e52"), (1, "#5c6050"))
BOARDS_NEW = ((4, "#b09c78"), (3, "#a8946c"), (2, "#bca884"), (1, "#9c8860"))     # fresh sheathing (construction)
BATTEN = "#5c5448"
GUTTER = "#7c7e7c"
SOOT = "#6a645c"          # dark grey-brown soot: pure black read as a black hole on every chimney at 4x
ANT = "#9c9c98"


def _pick(rnd, pal):
    tot = sum(w for w, _ in pal)
    r = rnd.uniform(0, tot)
    for w, c in pal:
        r -= w
        if r <= 0:
            return c
    return pal[-1][1]


def _add(a, b, k=1.0):
    return (a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k)


def _norm(a):
    n = math.sqrt(a[0] ** 2 + a[1] ** 2 + a[2] ** 2) or 1.0
    return (a[0] / n, a[1] / n, a[2] / n)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


class Acc:
    """Collects polygons with materials into one mesh object (one object per roof part: cheap to render,
    and town._clip / climate_town.snowfall still see ordinary polygons)."""

    def __init__(self):
        self.v, self.f, self.mi, self.mats = [], [], [], []

    def m(self, material):
        if material not in self.mats:
            self.mats.append(material)
        return self.mats.index(material)

    def poly(self, pts, material, out=None):
        """A polygon; out (a vector) orients it so its normal points that way."""
        if out is not None and len(pts) >= 3:
            n = _cross(_add(pts[1], pts[0], -1), _add(pts[2], pts[0], -1))
            if _dot(n, out) < 0:
                pts = pts[::-1]
        k = len(self.v)
        self.v += [tuple(p) for p in pts]
        self.f.append(tuple(range(k, k + len(pts))))
        self.mi.append(self.m(material))

    def prism(self, base, top, material, out):
        """A strip between two parallel polylines lifted along out: base (on the surface) and top. Draws
        the top and the side walls (base[i] -> top[i])."""
        for i in range(len(base) - 1):
            self.poly([top[i], top[i + 1], base[i + 1], base[i]], material)

    def build(self, name="roof"):
        if not self.f:
            return None
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for m in self.mats:
            me.materials.append(m)
        me.polygons.foreach_set("material_index", self.mi)
        me.update()
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


class Face:
    """One slope: eave start E (at z0), eave direction t, inward direction w (both horizontal unit vectors),
    eave length L, horizontal run R to the ridge, slope s = rise / run; at inward distance v the slope spans
    u = a0 * v .. L - a1 * v (a = 1 at a hip, 0 at a gable, -1 at a valley)."""

    def __init__(self, E, t, w, L, R, s, a0, a1):
        self.E, self.t, self.w, self.L, self.R, self.s, self.a0, self.a1 = E, t, w, L, R, s, a0, a1
        self.n = _norm((-w[0] * s, -w[1] * s, 1.0))          # outward normal
        self.k = math.sqrt(1 + s * s)                        # slope length per metre of run

    def p(self, u, v, lift=0.0):
        E, t, w = self.E, self.t, self.w
        return (E[0] + u * t[0] + v * w[0] + lift * self.n[0],
                E[1] + u * t[1] + v * w[1] + lift * self.n[1],
                E[2] + v * self.s + lift * self.n[2])

    def lo(self, v):
        return self.a0 * v

    def hi(self, v):
        return self.L - self.a1 * v

    def ends(self):
        """The ends of the slope along the eave; past 0 .. L where it widens upwards, at a valley (a = -1)."""
        return min(0.0, self.lo(self.R)), max(self.L, self.hi(self.R))

    def clamp(self, u, v):
        return min(max(u, self.lo(v)), self.hi(v))


class Roof:
    def __init__(self, faces, ridges, z0, h, shape, env):
        self.faces, self.ridges, self.z0, self.h, self.shape, self.env = faces, ridges, z0, h, shape, env

    def z_at(self, x, y):
        """Height of the roof surface above (x, y) (no covering)."""
        z = self.z0 + self.h
        for f in self.faces:
            d = (x - f.E[0]) * f.w[0] + (y - f.E[1]) * f.w[1]
            z = min(z, self.z0 + max(0.0, d) * f.s)
        return z


def _faces(x0, y0, x1, y1, z0, h, shape, along, over, og):
    """The slopes of a gable (ridge along `along`, gable overhang og) or hip roof over the rectangle grown
    by over (the kit.gable / kit.hip envelope)."""
    X0, Y0, X1, Y1 = x0 - over, y0 - over, x1 + over, y1 + over
    faces, ridges = [], []
    if shape == "shed":                 # lean-to: eave along `along` on the +Y (along x) or +X (along y) side
        if along == "x":
            faces.append(Face((X0, Y1, z0), (1, 0, 0), (0, -1, 0), X1 - X0, Y1 - Y0, h / (Y1 - Y0), 0, 0))
        else:
            faces.append(Face((X1, Y1, z0), (0, -1, 0), (-1, 0, 0), Y1 - Y0, X1 - X0, h / (X1 - X0), 0, 0))
        return faces, ridges
    if shape == "gable":
        if along == "x":
            half = (Y1 - Y0) / 2
            s, L = h / half, (x1 - x0) + 2 * og
            faces.append(Face((x0 - og, Y1, z0), (1, 0, 0), (0, -1, 0), L, half, s, 0, 0))
            faces.append(Face((x1 + og, Y0, z0), (-1, 0, 0), (0, 1, 0), L, half, s, 0, 0))
            ridges.append(((x0 - og, (Y0 + Y1) / 2, z0 + h), (x1 + og, (Y0 + Y1) / 2, z0 + h), 0, 1))
        else:
            half = (X1 - X0) / 2
            s, L = h / half, (y1 - y0) + 2 * og
            faces.append(Face((X1, y1 + og, z0), (0, -1, 0), (-1, 0, 0), L, half, s, 0, 0))
            faces.append(Face((X0, y0 - og, z0), (0, 1, 0), (1, 0, 0), L, half, s, 0, 0))
            ridges.append((((X0 + X1) / 2, y0 - og, z0 + h), ((X0 + X1) / 2, y1 + og, z0 + h), 0, 1))
        return faces, ridges
    W, H = X1 - X0, Y1 - Y0
    d = min(W, H) / 2
    s = h / d
    # +Y, -Y, +X, -X slopes (eave runs so that the slope lies on the left of t when seen from outside)
    fy1 = Face((X0, Y1, z0), (1, 0, 0), (0, -1, 0), W, d, s, 1, 1)
    fy0 = Face((X1, Y0, z0), (-1, 0, 0), (0, 1, 0), W, d, s, 1, 1)
    fx1 = Face((X1, Y1, z0), (0, -1, 0), (-1, 0, 0), H, d, s, 1, 1)
    fx0 = Face((X0, Y0, z0), (0, 1, 0), (1, 0, 0), H, d, s, 1, 1)
    faces = [fy1, fy0, fx1, fx0]
    cx, cy, zt = (X0 + X1) / 2, (Y0 + Y1) / 2, z0 + h
    if W >= H:
        a, b = (X0 + d, cy, zt), (X1 - d, cy, zt)
        if W > H + 1e-6:
            ridges.append((a, b, 0, 1))
        ridges += [((X0, Y1, z0), a, 0, 3), ((X0, Y0, z0), a, 1, 3), ((X1, Y1, z0), b, 0, 2), ((X1, Y0, z0), b, 1, 2)]
    else:
        a, b = (cx, Y0 + d, zt), (cx, Y1 - d, zt)
        ridges.append((a, b, 2, 3))
        ridges += [((X0, Y0, z0), a, 3, 1), ((X1, Y0, z0), a, 2, 1), ((X0, Y1, z0), b, 3, 0), ((X1, Y1, z0), b, 2, 0)]
    return faces, ridges


# ---------------------------------------------------------------- coverings

def _cover_slate(acc, f, rnd, old=False, wave=0.36, amp=0.055, row=1.5, sheet=1.0, step=0.07):
    """Corrugated asbestos-cement slate: rows of sheets up the slope, each row overlapping the one below
    (its lower edge stands proud by `step`), the wave profile across, per-sheet tone."""
    pal = SLATE_OLD if old else SLATE
    nrow = max(1, int(round(f.R * f.k / row)))
    dv = f.R / nrow
    cols = 6                                                # samples per wave
    du = wave / cols
    nu = int(math.ceil(f.L / du))
    jitter = rnd.uniform(0, sheet)
    for r in range(nrow):
        va, vb = r * dv, (r + 1) * dv - 0.001
        if f.hi(va) - f.lo(va) <= 0.01 and f.hi(vb) - f.lo(vb) <= 0.01:
            continue
        off = (jitter + r * 0.37 * sheet) % sheet           # sheets of the rows don't line up exactly
        tones = {}

        def tone(u):
            k = int(math.floor((u + off) / sheet))
            if k not in tones:
                c = _pick(rnd, pal)
                if r == 0 and rnd.random() < 0.35:           # the eave row gets the moss and dirt
                    c = rnd.choice(("#74786a", "#6c7064"))
                tones[k] = mat(c, rough=0.95)
            return tones[k]

        def lift(u, a):                                     # a = 0 at the row's foot, 1 at its head
            return amp * (0.5 + 0.5 * math.cos(2 * math.pi * u / wave)) + step * (1 - a) + 0.01

        for j in range(nu):
            u0, u1 = j * du, min(f.L, (j + 1) * du)
            c0, c1 = f.clamp(u0, va), f.clamp(u1, va)
            d0, d1 = f.clamp(u0, vb), f.clamp(u1, vb)
            if c1 - c0 < 1e-4 and d1 - d0 < 1e-4:
                continue
            m = tone((u0 + u1) / 2)
            acc.poly([f.p(c0, va, lift(c0, 0)), f.p(c1, va, lift(c1, 0)), f.p(d1, vb, lift(d1, 1)),
                      f.p(d0, vb, lift(d0, 1))], m, out=f.n)
            if c1 - c0 > 1e-4:                               # the sheet's lower edge (wavy, shows the step)
                acc.poly([f.p(c0, va, 0.0), f.p(c1, va, 0.0), f.p(c1, va, lift(c1, 0)), f.p(c0, va, lift(c0, 0))],
                         m, out=_add((0, 0, 0), f.w, -1))
    # lichen and moss spots: small flat patches on the sheets
    for _ in range(int(f.L * f.R * (0.10 if old else 0.05))):
        v = rnd.uniform(0.4, f.R * 0.75)
        u = rnd.uniform(f.lo(v) + 0.3, max(f.lo(v) + 0.31, f.hi(v) - 0.3))
        r = min(rnd.uniform(0.12, 0.3), v * 0.5)
        m = mat(rnd.choice(LICHEN), rough=1.0)
        ua, ub = f.clamp(u - r, v), f.clamp(u + r, v)
        top = amp + step * 0.5 + 0.02
        acc.poly([f.p(ua, v - r * 0.6, top), f.p(ub, v - r * 0.6, top), f.p(ub, v + r * 0.6, top),
                  f.p(ua, v + r * 0.6, top)], m, out=f.n)


def _rib(acc, f, u, va, vb, w, hgt, m, lift0=0.0):
    """A straight rib down the slope at u from va to vb: a little box standing on the surface."""
    a, b = u - w / 2, u + w / 2
    pts0 = [f.p(a, va, lift0), f.p(a, vb, lift0)]
    pts1 = [f.p(a, va, lift0 + hgt), f.p(a, vb, lift0 + hgt)]
    pts2 = [f.p(b, va, lift0 + hgt), f.p(b, vb, lift0 + hgt)]
    pts3 = [f.p(b, va, lift0), f.p(b, vb, lift0)]
    acc.poly([pts1[0], pts2[0], pts2[1], pts1[1]], m, out=f.n)                       # top
    acc.poly([pts0[0], pts1[0], pts1[1], pts0[1]], m, out=_add((0, 0, 0), f.t, -1))   # sides
    acc.poly([pts3[0], pts3[1], pts2[1], pts2[0]], m, out=f.t)
    acc.poly([pts0[0], pts3[0], pts2[0], pts1[0]], m, out=_add((0, 0, 0), f.w, -1))   # foot


def _rib_span(f, u, w):
    """How far up the slope a rib at u reaches before it meets a hip line."""
    vb = f.R
    if f.a0 > 0:
        vb = min(vb, (u - w) / f.a0)
    if f.a1 > 0:
        vb = min(vb, (f.L - u - w) / f.a1)
    return vb


def _cover_tin(acc, f, rnd, paint="green", pitch=0.7, sheet=1.4, seam_h=0.11, seam_w=0.08):
    """Roof iron with standing seams down the slope every `pitch`, lying cross seams every `sheet`
    (staggered), per-sheet tone: faded, repainted and the odd rusty sheet."""
    pal = TIN[paint]
    metal = 0.35 if paint in ("grey", "zinc") else 0.15
    u0, u1 = f.ends()
    n = max(1, int(round((u1 - u0) / pitch)))
    p = (u1 - u0) / n
    nrow = max(1, int(math.ceil(f.R * f.k / sheet)))
    dv = f.R / nrow
    b = kit.hexrgb(pal[0][1])
    seam_k = 1.06 if paint == "red" else 1.2      # red seams: soft, or 8bpp picks orange for every seam
    seam = mat(tuple(min(1.0, c * seam_k) for c in b), rough=0.45, metal=metal, tex="metal")   # the seams catch the light
    for i in range(n):
        ua, ub = u0 + i * p, u0 + (i + 1) * p
        cuts = [r * dv for r in range(nrow)] + [f.R]
        if i % 2 and nrow > 1:                           # the cross seams of neighbouring panes are staggered
            cuts = [0.0] + [r * dv + dv / 2 for r in range(nrow - 1)] + [f.R]
        for r in range(len(cuts) - 1):
            va, vb = cuts[r], cuts[r + 1]
            if vb - va < 1e-3:
                continue
            c0, c1, d0, d1 = f.clamp(ua, va), f.clamp(ub, va), f.clamp(ua, vb), f.clamp(ub, vb)
            if c1 - c0 < 1e-4 and d1 - d0 < 1e-4:
                continue
            m = mat(_pick(rnd, pal), rough=0.65, metal=metal, tex="metal")
            lift = 0.012 + 0.006 * (r % 2)                   # the cross seam: a tiny step
            acc.poly([f.p(c0, va, lift), f.p(c1, va, lift), f.p(d1, vb, lift), f.p(d0, vb, lift)], m, out=f.n)
        if i > 0:
            u = u0 + i * p
            va = max(0.0, -u, u - f.L)                       # beside a valley the seam starts up the slope
            vb = _rib_span(f, u, seam_w)
            if vb > va + 0.05:
                _rib(acc, f, u, va, vb, seam_w, seam_h, seam, lift0=0.012)
    # the folded drip edge along the eave
    acc.poly([f.p(f.lo(0), 0, 0.0), f.p(f.hi(0), 0, 0.0), f.p(f.hi(0), 0, 0.03), f.p(f.lo(0), 0, 0.03)],
             seam, out=_add((0, 0, 0), f.w, -1))


def _cover_felt(acc, f, rnd, strip=0.95, batten_w=0.06, batten_h=0.05):
    """Roofing felt strips down the slope, a wooden batten over every joint."""
    n = max(1, int(round(f.L / strip)))
    p = f.L / n
    bat = mat(BATTEN, rough=0.9, tex="wood")
    for i in range(n):
        ua, ub = i * p, (i + 1) * p
        m = mat(_pick(rnd, FELT), rough=0.95)
        c0, c1, d0, d1 = f.clamp(ua, 0), f.clamp(ub, 0), f.clamp(ua, f.R), f.clamp(ub, f.R)
        if c1 - c0 < 1e-4 and d1 - d0 < 1e-4:
            continue
        acc.poly([f.p(c0, 0, 0.01), f.p(c1, 0, 0.01), f.p(d1, f.R, 0.01), f.p(d0, f.R, 0.01)], m, out=f.n)
        if rnd.random() < 0.25:                              # a patch of newer felt
            va = rnd.uniform(0, f.R * 0.6)
            vb = va + rnd.uniform(0.6, 1.4) / f.k
            e0, e1, g0, g1 = f.clamp(ua, va), f.clamp(ub, va), f.clamp(ua, vb), f.clamp(ub, vb)
            acc.poly([f.p(e0, va, 0.02), f.p(e1, va, 0.02), f.p(g1, vb, 0.02), f.p(g0, vb, 0.02)],
                     mat(_pick(rnd, FELT[1:]), rough=0.95), out=f.n)
        if i > 0:
            vb = _rib_span(f, ua, batten_w)
            if vb > 0.05:
                _rib(acc, f, ua, 0.0, vb, batten_w, batten_h, bat, lift0=0.01)
    # a batten along the eave holds the felt's lower edge
    _eave_batten(acc, f, bat, 0.08, 0.05)


def _eave_batten(acc, f, m, w, hgt):
    v0, v1 = 0.0, w / f.k
    pts = [f.p(f.lo(v0), v0, 0.01), f.p(f.hi(v0), v0, 0.01), f.p(f.hi(v1), v1, 0.01 + hgt),
           f.p(f.lo(v1), v1, 0.01 + hgt)]
    acc.poly(pts, m, out=f.n)
    acc.poly([f.p(f.lo(v0), v0, 0.0), f.p(f.hi(v0), v0, 0.0), f.p(f.hi(v0), v0, 0.01 + hgt),
              f.p(f.lo(v0), v0, 0.01 + hgt)], m, out=_add((0, 0, 0), f.w, -1))


def _cover_boards(acc, f, rnd, board=0.3, lift_hi=0.05, fresh=False):
    """Plank roof (тёс): boards down the slope in two layers (every other board lies on top, covering the
    joint), weathered silver-grey, mossy at the eaves."""
    cuts, u = [0.0], 0.0
    while u < f.L - 0.15:
        u = min(f.L, u + rnd.uniform(0.7, 1.3) * board)
        cuts.append(u)
    cuts[-1] = f.L
    for i in range(len(cuts) - 1):
        ua, ub = cuts[i] - (0.04 if i % 2 else 0), cuts[i + 1] + (0.04 if i % 2 else 0)
        lift = 0.012 + (lift_hi if i % 2 else 0.0)
        vb = f.R
        c0, c1, d0, d1 = f.clamp(ua, 0), f.clamp(ub, 0), f.clamp(ua, vb), f.clamp(ub, vb)
        if c1 - c0 < 1e-4 and d1 - d0 < 1e-4:
            continue
        m = mat(_pick(rnd, BOARDS_NEW if fresh else BOARDS), rough=0.95)
        acc.poly([f.p(c0, 0, lift), f.p(c1, 0, lift), f.p(d1, vb, lift), f.p(d0, vb, lift)], m, out=f.n)
        if i % 2:
            for u in (c0, c1):
                acc.poly([f.p(u, 0, 0.0), f.p(u, 0, lift), f.p(f.clamp(u, vb), vb, lift),
                          f.p(f.clamp(u, vb), vb, 0.0)], m)
            acc.poly([f.p(c0, 0, 0.0), f.p(c1, 0, 0.0), f.p(c1, 0, lift), f.p(c0, 0, lift)], m,
                     out=_add((0, 0, 0), f.w, -1))
        if not fresh and rnd.random() < 0.3:                 # moss on the lower ends
            mv = rnd.uniform(0.3, 0.9) / f.k
            acc.poly([f.p(c0, 0, lift + 0.005), f.p(c1, 0, lift + 0.005), f.p(f.clamp(ub, mv), mv, lift + 0.005),
                      f.p(f.clamp(ua, mv), mv, lift + 0.005)], mat("#5c6448", rough=1.0), out=f.n)


COVERS = {"slate": _cover_slate, "tin": _cover_tin, "felt": _cover_felt, "boards": _cover_boards}


def _cap(acc, a, b, fa, fb, m, w=0.24, hgt=0.11, base=0.06):
    """A ridge or hip cap along a -> b covering the two slopes fa and fb."""
    d = _norm(_add(b, a, -1))
    top = (0, 0, hgt)
    for f in (fa, fb):
        side = _norm(_cross(d, f.n))
        if side[2] > 0:
            side = (-side[0], -side[1], -side[2])
        pa, pb = _add(_add(a, side, w), f.n, base), _add(_add(b, side, w), f.n, base)
        acc.poly([_add(a, top), _add(b, top), pb, pa], m, out=_add(f.n, (0, 0, 0.3)))
        acc.poly([pa, pb, _add(pb, f.n, -base), _add(pa, f.n, -base)], m)


def roof(x0, y0, x1, y1, z0, h, cover="slate", shape="gable", along="x", over=0.45, og=None, seed=0, paint="green",
         old=False, gable_m=None, barge=None, carved=False, fascia="#5c5044", gutter=False, ridge=True,
         core="#3c3a36", fresh=False, pipes=True):
    """A pitched roof over the walls x0..x1, y0..y1 (top at z0). shape "gable" (ridge along `along`) or
    "hip"; over = eave overhang (and the envelope, as kit.gable / kit.hip), og = gable overhang (default
    over). cover: slate | tin | felt | boards; paint (tin): green | red | grey | zinc; old (slate): aged.
    gable_m: material of the gable wall triangles (default: boards in the fascia colour); barge: colour of
    the bargeboards (default fascia); carved: izba bargeboards (причелины) with teeth and the towel board.
    gutter: galvanised gutters on the visible eaves and downpipes. Returns a Roof (z_at for chimneys)."""
    og = over if og is None else og
    rnd = random.Random(seed * 7919 + int(x1 * 13 + y1 * 7 + z0 * 3))
    faces, ridges = _faces(x0, y0, x1, y1, z0, h, shape, along, over, og)
    r = Roof(faces, ridges, z0, h, shape, (x0, y0, x1, y1, over, og, along))
    # core: the roof body under the covering (dark underlay), with the soffit underneath
    cm = mat(core, rough=0.95)
    acc = Acc()
    for f in faces:
        pts = [f.p(f.lo(0), 0), f.p(f.hi(0), 0)]
        if f.hi(f.R) - f.lo(f.R) > 1e-4:
            pts += [f.p(f.hi(f.R), f.R), f.p(f.lo(f.R), f.R)]
        else:
            pts += [f.p(f.lo(f.R), f.R)]
        acc.poly(pts, cm, out=f.n)
        # the eave's thickness (fascia sits in front)
        acc.poly([f.p(f.lo(0), 0), f.p(f.hi(0), 0), _add(f.p(f.hi(0), 0), (0, 0, -0.12)),
                  _add(f.p(f.lo(0), 0), (0, 0, -0.12))], cm, out=_add((0, 0, 0), f.w, -1))
    X0, Y0, X1, Y1 = x0 - over, y0 - over, x1 + over, y1 + over
    if shape == "gable":
        gx0, gx1 = (x0 - og, x1 + og) if along == "x" else (X0, X1)
        gy0, gy1 = (Y0, Y1) if along == "x" else (y0 - og, y1 + og)
    else:
        gx0, gy0, gx1, gy1 = X0, Y0, X1, Y1
    acc.poly([(gx0, gy0, z0 - 0.12), (gx1, gy0, z0 - 0.12), (gx1, gy1, z0 - 0.12), (gx0, gy1, z0 - 0.12)],
             mat("#2c2a28", rough=1.0), out=(0, 0, -1))
    acc.build("roofcore")
    # covering
    acc = Acc()
    for f in faces:
        if cover == "slate":
            _cover_slate(acc, f, rnd, old=old)
        elif cover == "tin":
            _cover_tin(acc, f, rnd, paint=paint)
        elif cover == "felt":
            _cover_felt(acc, f, rnd)
        else:
            _cover_boards(acc, f, rnd, fresh=fresh)
    # ridge and hip caps
    if ridge:
        if cover == "slate":
            capm = mat("#7c7e78" if old else "#868680", rough=0.95)
        elif cover == "tin":
            capm = mat(TIN[paint][0][1], rough=0.6, metal=0.2, tex="metal")
        elif cover == "felt":
            capm = mat("#4a4842", rough=0.95)
        else:
            capm = None
        for a, b, ia, ib in ridges:
            if capm is not None:
                _cap(acc, a, b, faces[ia], faces[ib], capm,
                     w=0.18 if cover == "tin" else 0.26, hgt=0.08 if cover == "tin" else 0.12)
    acc.build("roofcover")
    if cover == "boards" and shape == "gable" and not fresh:       # ridge log (охлупень) with a carved horse head
        a, b = ridges[0][0], ridges[0][1]
        kit.limb(_add(a, (0, 0, 0.05)), _add(b, (0, 0, 0.05)), 0.17, 0.17, mat("#6c665a", rough=0.95, tex="wood"), n=8)
        _konek(b, along)
    fm = mat(fascia, rough=0.85, tex="wood")
    # gable walls at the wall plane, bargeboards at the overhang
    if shape == "gable":
        gm = gable_m or mat(fascia, rough=0.9, tex="wood")
        bm = mat(barge or fascia, rough=0.8)
        acc = Acc()
        f0, f1 = faces
        if along == "x":
            ym = (Y0 + Y1) / 2
            for xg, sgn in ((x1, 1), (x0, -1)):
                acc.poly([(xg, y0, z0), (xg, y1, z0), (xg, ym, z0 + h)], gm, out=(sgn, 0, 0))
        else:
            xm = (X0 + X1) / 2
            for yg, sgn in ((y1, 1), (y0, -1)):
                acc.poly([(x0, yg, z0), (x1, yg, z0), (xm, yg, z0 + h)], gm, out=(0, sgn, 0))
        acc.build("gablewall")
        _bargeboards(f0, f1, along, x1, y1, ridges[0][1], bm, carved)
    # fascia boards along the visible eaves
    acc = Acc()
    for f in faces:
        if f.w[0] < -0.5 or f.w[1] < -0.5:                 # slopes facing +X / +Y
            a, b = f.p(f.lo(0), 0, 0.0), f.p(f.hi(0), 0, 0.0)
            o = _add((0, 0, 0), f.w, -0.03)
            pa, pb = _add(a, o), _add(b, o)
            acc.poly([_add(pa, (0, 0, -0.22)), _add(pb, (0, 0, -0.22)), _add(pb, (0, 0, 0.04)), _add(pa, (0, 0, 0.04))],
                     fm, out=_add((0, 0, 0), f.w, -1))
    acc.build("fascia")
    if gutter:
        _gutters(faces, z0, shape, pipes)
    return r


def _bargeboards(f0, f1, along, x1, y1, apex, m, carved):
    """Boards along both rakes of the visible gable end (and plain ones at the back)."""
    acc = Acc()
    bw = 0.34 if carved else 0.24
    for f in (f0, f1):
        # the rake: the slope's end at u = L (visible end) and u = 0
        for u in (0.0, f.L):
            a, b = f.p(u, 0, 0.06), f.p(u, f.R, 0.06)
            # is this end the visible gable (x1 or y1 side)?
            px = a[0] if along == "x" else a[1]
            front = px > (x1 if along == "x" else y1)
            off = (0.03, 0, 0) if along == "x" else (0, 0.03, 0)
            if not front:
                off = (-off[0], -off[1], 0)
            a, b = _add(a, off), _add(b, off)
            down = _add((0, 0, 0), f.n, -bw)
            acc.poly([a, b, _add(b, down), _add(a, down)], m, out=off)
            if carved and front:                            # teeth along the lower edge of the причелина
                n = int(f.R * f.k / 0.32)
                for i in range(n):
                    c = (i + 0.5) / n
                    p0 = _add(_add(a, _add(b, a, -1), c - 0.35 / n), down)
                    p1 = _add(_add(a, _add(b, a, -1), c + 0.35 / n), down)
                    pm = _add(_add(_add(a, _add(b, a, -1), c), down), (0, 0, -0.14))
                    acc.poly([p0, p1, pm], m, out=off)
    if carved:                                              # the towel board hanging from the apex
        a = apex
        off = (0.05, 0, 0) if along == "x" else (0, 0.05, 0)
        a = _add(a, off)
        if along == "x":
            q = [(a[0], a[1] - 0.16, a[2]), (a[0], a[1] + 0.16, a[2]), (a[0], a[1] + 0.16, a[2] - 0.9),
                 (a[0], a[1], a[2] - 1.1), (a[0], a[1] - 0.16, a[2] - 0.9)]
        else:
            q = [(a[0] - 0.16, a[1], a[2]), (a[0] + 0.16, a[1], a[2]), (a[0] + 0.16, a[1], a[2] - 0.9),
                 (a[0], a[1], a[2] - 1.1), (a[0] - 0.16, a[1], a[2] - 0.9)]
        acc.poly(q, m, out=off)
    acc.build("barge")


def _konek(p, along):
    """The carved horse head at the street end of the ridge log: a rough silhouette of boards."""
    m = mat("#6c665a", rough=0.95, tex="wood")
    x, y, z = p
    if along == "x":
        box(x - 0.1, y - 0.07, z, x + 0.35, y + 0.07, z + 0.35, m)
        box(x + 0.15, y - 0.07, z + 0.3, x + 0.45, y + 0.07, z + 0.7, m)
        box(x + 0.35, y - 0.07, z + 0.5, x + 0.65, y + 0.07, z + 0.68, m)
    else:
        box(x - 0.07, y - 0.1, z, x + 0.07, y + 0.35, z + 0.35, m)
        box(x - 0.07, y + 0.15, z + 0.3, x + 0.07, y + 0.45, z + 0.7, m)
        box(x - 0.07, y + 0.35, z + 0.5, x + 0.07, y + 0.65, z + 0.68, m)


def _gutters(faces, z0, shape, pipes=True):
    m = mat(GUTTER, rough=0.5, metal=0.4, tex="metal")
    for f in faces:
        if not (f.w[0] < -0.5 or f.w[1] < -0.5):
            continue
        a, b = f.p(f.lo(0), 0, 0.0), f.p(f.hi(0), 0, 0.0)
        o = _add((0, 0, 0), f.w, -0.16)
        pa, pb = _add(a, o), _add(b, o)
        x0, x1 = min(pa[0], pb[0]) - 0.02, max(pa[0], pb[0]) + 0.02
        y0, y1 = min(pa[1], pb[1]) - 0.02, max(pa[1], pb[1]) + 0.02
        if abs(f.t[0]) > 0.5:
            y0, y1 = pa[1] - 0.08, pa[1] + 0.08
        else:
            x0, x1 = pa[0] - 0.08, pa[0] + 0.08
        box(x0, y0, z0 - 0.32, x1, y1, z0 - 0.16, m)
        if not pipes:
            continue
        # a downpipe at the far end of the eave (near the visible corner), down the wall
        end = pb if (pb[0] + pb[1]) > (pa[0] + pa[1]) else pa
        ex, ey = end[0] - f.t[0] * 0.35 * (1 if end is pb else -1), end[1] - f.t[1] * 0.35 * (1 if end is pb else -1)
        cyl(ex, ey, 0.3, z0 - 0.2, 0.07, m, n=8)
        cyl(ex, ey, 0.05, 0.35, 0.09, m, n=8)


# ---------------------------------------------------------------- chimneys, antennas, dormers

def stack(x, y, z_roof, h=1.3, w=0.62, d=None, color="#8c4c40", cap="hood", plaster=None, seed=0):
    """A brick chimney standing on the roof at (x, y) (z_roof = the roof height there): brick shaft from
    below the roof, a corbelled band of bricks near the top, soot round the mouth and a cap:
    hood (a little gable roof of sheet metal on four posts), slab (a concrete slab on brick piers),
    pipe (an asbestos-cement pipe stuck in the top) or none. plaster: whitewashed shaft colour."""
    d = w if d is None else d
    z0, top = z_roof - 0.8, z_roof + h
    shaft = mat(plaster, tex="plaster") if plaster else mat(color, tex="brick")
    box(x - w / 2, y - d / 2, z0, x + w / 2, y + d / 2, top, shaft)
    band = mat(plaster or color, tex="plaster" if plaster else "brick")
    box(x - w / 2 - 0.07, y - d / 2 - 0.07, top - 0.35, x + w / 2 + 0.07, y + d / 2 + 0.07, top - 0.18, band)
    box(x - w / 2 - 0.035, y - d / 2 - 0.035, top - 0.18, x + w / 2 + 0.035, y + d / 2 + 0.035, top,
        mat("#5a4a40" if not plaster else "#66625a"))                # soot-darkened head
    box(x - w / 2 + 0.1, y - d / 2 + 0.1, top - 0.1, x + w / 2 - 0.1, y + d / 2 - 0.1, top + 0.005, mat(SOOT, tex="flat"))
    sm = mat("#5c5e5c", rough=0.5, metal=0.4, tex="metal")
    if cap == "hood":
        for sx in (-1, 1):
            for sy in (-1, 1):
                box(x + sx * (w / 2 - 0.06) - 0.03, y + sy * (d / 2 - 0.06) - 0.03, top,
                    x + sx * (w / 2 - 0.06) + 0.03, y + sy * (d / 2 - 0.06) + 0.03, top + 0.3, sm)
        kit.gable(x - w / 2 - 0.1, y - d / 2 - 0.1, x + w / 2 + 0.1, y + d / 2 + 0.1, top + 0.3, 0.22, sm,
                  along="x" if seed % 2 else "y", over=0.0)
    elif cap == "slab":
        for sx in (-1, 1):
            box(x + sx * (w / 2 - 0.1) - 0.1, y - d / 2 + 0.02, top, x + sx * (w / 2 - 0.1) + 0.1, y + d / 2 - 0.02,
                top + 0.22, mat(color, tex="brick"))
        box(x - w / 2 - 0.08, y - d / 2 - 0.08, top + 0.22, x + w / 2 + 0.08, y + d / 2 + 0.08, top + 0.32,
            mat("#8c8c88", tex="panel"))
    elif cap == "pipe":
        cyl(x, y, top - 0.05, top + 0.55, 0.12, mat("#8c8c84"), n=10)
    return top


def tv_mast(x, y, z, h=2.4, along="x", seed=0):
    """A TV aerial on a pole: a wave-channel (Yagi) boom with its elements, pointing along `along`, and a
    second short ring/element pair lower down on some."""
    m = mat(ANT, rough=0.5, metal=0.6, tex="flat")
    t = 0.045
    box(x - t, y - t, z, x + t, y + t, z + h, m)
    rnd = random.Random(seed)
    for zz, L, n in ((z + h - 0.08, 1.6, 6), (z + h - 0.75, 1.0, 4)) if rnd.random() < 0.5 else ((z + h - 0.08, 1.8, 7),):
        if along == "x":
            box(x - L / 2, y - t * 0.8, zz - t * 0.8, x + L / 2, y + t * 0.8, zz + t * 0.8, m)
            for k in range(n):
                c = x - L / 2 + 0.05 + k * (L - 0.1) / (n - 1)
                e = 0.42 - 0.035 * k
                box(c - 0.025, y - e, zz - 0.025, c + 0.025, y + e, zz + 0.025, m)
        else:
            box(x - t * 0.8, y - L / 2, zz - t * 0.8, x + t * 0.8, y + L / 2, zz + t * 0.8, m)
            for k in range(n):
                c = y - L / 2 + 0.05 + k * (L - 0.1) / (n - 1)
                e = 0.42 - 0.035 * k
                box(x - e, c - 0.025, zz - 0.025, x + e, c + 0.025, zz + 0.025, m)
    # guy wire stub / clamp at the foot
    box(x - 0.09, y - 0.09, z, x + 0.09, y + 0.09, z + 0.18, m)


def dormer(r, face, c, cover="tin", paint="green", w=1.1, hgt=0.9, frame="#e8e4d8", seed=0):
    """A small gable dormer (слуховое окно) on the +X (face "x") or +Y (face "y") slope of roof r, centred
    at c along that side, a third of the way up: front wall with a louvred opening, its own little roof."""
    f = next(f for f in r.faces if (f.w[0] < -0.5 if face == "x" else f.w[1] < -0.5))
    v = f.R * 0.32
    u = (c - f.E[1]) * f.t[1] if face == "x" else (c - f.E[0]) * f.t[0]
    p = f.p(u, v)
    zb = p[2]
    wall = mat(frame, tex="plaster")
    if face == "x":
        xf = p[0]
        box(xf - 1.6, c - w / 2, zb - 0.3, xf, c + w / 2, zb + hgt, wall)
        box(xf, c - w / 2 + 0.18, zb + 0.1, xf + 0.03, c + w / 2 - 0.18, zb + hgt - 0.1, mat("#2c2c2a", tex="flat"))
        for k in range(4):
            zz = zb + 0.18 + k * (hgt - 0.35) / 3
            box(xf, c - w / 2 + 0.18, zz, xf + 0.06, c + w / 2 - 0.18, zz + 0.05, mat("#6c6a64"))
        sub = roof(xf - 1.6, c - w / 2, xf, c + w / 2, zb + hgt, 0.55, cover=cover, along="x", over=0.12,
                   paint=paint, seed=seed, gable_m=wall, fascia="#6c6a64")
    else:
        yf = p[1]
        box(c - w / 2, yf - 1.6, zb - 0.3, c + w / 2, yf, zb + hgt, wall)
        box(c - w / 2 + 0.18, yf, zb + 0.1, c + w / 2 - 0.18, yf + 0.03, zb + hgt - 0.1, mat("#2c2c2a", tex="flat"))
        for k in range(4):
            zz = zb + 0.18 + k * (hgt - 0.35) / 3
            box(c - w / 2 + 0.18, yf, zz, c + w / 2 - 0.18, yf + 0.06, zz + 0.05, mat("#6c6a64"))
        sub = roof(c - w / 2, yf - 1.6, c + w / 2, yf, zb + hgt, 0.55, cover=cover, along="y", over=0.12,
                   paint=paint, seed=seed, gable_m=wall, fascia="#6c6a64")
    return sub


def railing(r, h=0.6, pitch=1.2, color="#3c3c3a"):
    """The low steel railing (ограждение кровли) along the visible eaves of a town house over two storeys."""
    m = mat(color, rough=0.6, metal=0.4, tex="flat")
    for f in r.faces:
        if not (f.w[0] < -0.5 or f.w[1] < -0.5):
            continue
        v = 0.25
        a, b = f.lo(v) + 0.2, f.hi(v) - 0.2
        if b - a < 0.5:
            continue
        n = max(1, int((b - a) / pitch))
        for i in range(n + 1):
            p = f.p(a + (b - a) * i / n, v)
            box(p[0] - 0.03, p[1] - 0.03, p[2], p[0] + 0.03, p[1] + 0.03, p[2] + h, m)
        pa, pb = f.p(a, v), f.p(b, v)
        kit.rod(pa[0], pa[1], pa[2] + h, pb[0], pb[1], pb[2] + h, 0.03, m)
        kit.rod(pa[0], pa[1], pa[2] + h * 0.5, pb[0], pb[1], pb[2] + h * 0.5, 0.02, m)


# ---------------------------------------------------------------- flat-roof details (bitumen roofs)

def vent_stack(x, y, z, h=0.9, w=0.7, color="#8c5c4c", brick=True):
    """A ventilation shaft on a flat roof: brick (or concrete) with a concrete cap on four short piers,
    the dark gap under the cap shows it is open."""
    m = mat(color, tex="brick") if brick else mat("#8c8c88", tex="panel")
    box(x - w / 2, y - w / 2, z, x + w / 2, y + w / 2, z + h, m)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(x + sx * (w / 2 - 0.08) - 0.07, y + sy * (w / 2 - 0.08) - 0.07, z + h,
                x + sx * (w / 2 - 0.08) + 0.07, y + sy * (w / 2 - 0.08) + 0.07, z + h + 0.22, m)
    box(x - w / 2 + 0.1, y - w / 2 + 0.1, z + h - 0.02, x + w / 2 - 0.1, y + w / 2 - 0.1, z + h + 0.22,
        mat("#1c1c1a", tex="flat"))
    box(x - w / 2 - 0.1, y - w / 2 - 0.1, z + h + 0.22, x + w / 2 + 0.1, y + w / 2 + 0.1, z + h + 0.32,
        mat("#7c7c78", tex="panel"))


def roof_hatch(x, y, z):
    """The roof exit: a low box with a sheet-metal lid and a steel door on its +X side."""
    box(x - 0.7, y - 0.6, z, x + 0.7, y + 0.6, z + 0.9, mat("#8c8a84", tex="panel"))
    kit.gable(x - 0.75, y - 0.65, x + 0.75, y + 0.65, z + 0.9, 0.25, mat("#5c5e5c", rough=0.5, metal=0.4, tex="metal"),
              along="y", over=0.05)
    box(x + 0.7, y - 0.35, z + 0.05, x + 0.74, y + 0.35, z + 0.85, mat("#4c5048", rough=0.6, metal=0.3))


def drain(x, y, z):
    """An internal roof drain: a dark funnel grating in a lighter patch."""
    cyl(x, y, z, z + 0.015, 0.45, mat("#4a443c", rough=0.95), n=12)
    cyl(x, y, z + 0.015, z + 0.03, 0.14, mat("#1c1c1a", tex="flat"), n=10)


def machine_room(x0, y0, x1, y1, z, h, wall_m, seed=0):
    """The lift machine room on a block's roof: walls, a steel door and a louvre on the visible faces,
    bitumen roof with a vent."""
    from models.bld import tar_roof
    box(x0, y0, z, x1, y1, z + h, wall_m)
    cy = (y0 + y1) / 2
    box(x1, cy - 0.45, z + 0.05, x1 + 0.05, cy + 0.45, z + 2.0, mat("#4c5048", rough=0.6, metal=0.3))
    cx = (x0 + x1) / 2
    box(cx - 0.6, y1, z + h - 1.2, cx + 0.6, y1 + 0.04, z + h - 0.5, mat("#2c2c2a", tex="flat"))
    for k in range(4):
        zz = z + h - 1.15 + k * 0.17
        box(cx - 0.6, y1, zz, cx + 0.6, y1 + 0.09, zz + 0.05, mat("#6c6c68"))
    top = tar_roof(x0 - 0.1, y0 - 0.1, x1 + 0.1, y1 + 0.1, z + h, seed=seed + 1, t=0.2)
    vent_stack(x0 + 0.8, y0 + 0.8, top, h=0.5, w=0.5, brick=False)
    return top
