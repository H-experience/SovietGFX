"""Vehicle depots: motor pool garage (road), engine shed (rail), the modern halls of the monorail and the maglev.

A depot is laid out in a local frame (infra_bld.Frame): u runs from the closed end (0) to the gate (16), v across, from the
far side (0) to the side facing the viewer (16). The game draws a depot whose gate faces the viewer (SE, SW) as two sprites
with the vehicle between them, the other two (NE, NW) as one sprite over the vehicle:
  back   whatever a vehicle hides: floor, far wall, the gate's far jamb with its leaf
  front  whatever hides a vehicle: roof, lintel, near jamb and leaf, near wall, closed end
Both are rendered from the whole building (the other part only casts its shadow), so the inside is dark and nothing is cut.
Everything stays inside the tile, also the open gate leaves: the neighbour's track or road is drawn before or after us.
Company colour is on the gate leaves, the small door behind and one more small thing per depot, never on a band round the house.
"""
import math
import os
import random
import bpy
from kit import TILE, box, cyl, limb, mat, mesh, rod, text
from models import industry_detail as D
from models import infra_rail as R
from models import roofs, site
from models.infra import ASPHALT, gmat, new_objs, poly
from models.infra_bld import Frame
from models.town import _shift

CORNER = 14                                        # screen px (1x) from the tile's middle: from here on outwards see after()
CC = "#a800a8"                                     # dimmed: a bright company must not glow
GLASS = dict(rough=0.12, metal=0.35, tex="flat")
DARK = "#24282a"


class DFrame(Frame):
    """Frame with the walls' own coordinates: side "front" (near wall), "end" (closed end), "gate"; s along the wall,
    d outwards from its plane."""

    def wall(self, side, plane):
        if side == "front":
            return lambda s, d, z: (*self.f(s, plane + d), z)
        if side == "back":                          # the far wall from inside
            return lambda s, d, z: (*self.f(s, plane + d), z)
        k = 1 if side == "gate" else -1
        return lambda s, d, z: (*self.f(plane + k * d, s), z)

    def visible(self, side):
        return {"front": True, "gate": self.d in ("SE", "SW"), "end": self.d in ("NE", "NW")}[side]

    def cyl(self, u, v, z0, z1, r, m, n=12, r1=None):
        x, y = self.f(u, v)
        return cyl(x, y, z0, z1, r, m, n=n, r1=r1)

    def rod(self, a, b, t, m):
        return rod(*self.f(a[0], a[1]), a[2], *self.f(b[0], b[1]), b[2], t, m)

    def limb(self, a, b, r, m, n=12):
        return limb((*self.f(a[0], a[1]), a[2]), (*self.f(b[0], b[1]), b[2]), r, r, m, n=n, smooth=False)

    def rect(self, u0, v0, u1, v1):
        (x0, y0), (x1, y1) = self.f(u0, v0), self.f(u1, v1)
        return min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)

    def solid(self, lo, hi, m, name="solid"):
        """A block between two quads of (u, v, z)."""
        pts = [(*self.f(u, v), z) for u, v, z in list(lo) + list(hi)]
        o = mesh(pts, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, name)
        return _outward(o)


def _outward(o):
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(o.data)
    bm.free()
    return o


def slab(P, pts, d0, d1, m, name="slab"):
    """The polygon pts (s, z) on the wall P, from d0 to d1 out of it."""
    n = len(pts)
    v = [P(s, d0, z) for s, z in pts] + [P(s, d1, z) for s, z in pts]
    f = [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return _outward(mesh(v, f, m, name))


def plate(P, s0, s1, z0, z1, d0, d1, m):
    return slab(P, [(s0, z0), (s1, z0), (s1, z1), (s0, z1)], d0, d1, m)


def window(P, c, z, w, h, frame, arch=0.0, cols=3, rows=4, lintel=None, sill="#8a8882", tone=0):
    """A steel-framed window, its head raised by `arch` in the middle; lintel: material of the course round the head."""
    n = 8 if arch else 1
    top = [(c + w / 2 - w * i / n, z + h + arch * (1 - (2 * i / n - 1) ** 2)) for i in range(n + 1)]
    head = lambda s: z + h + arch * (1 - ((s - c) / (w / 2)) ** 2)
    slab(P, [(c - w / 2, z), (c + w / 2, z)] + top, -0.05, 0.03, mat(("#46505e", "#525c68", "#3c4450")[tone % 3], **GLASS), "glass")
    for i in range(cols + 1):
        s = c - w / 2 + w * i / cols
        plate(P, s - 0.05, s + 0.05, z, head(min(max(s, c - w / 2 + 0.01), c + w / 2 - 0.01)), 0.03, 0.08, frame)
    for j in range(rows + 1):
        zz = z + h * j / rows
        plate(P, c - w / 2, c + w / 2, zz - 0.04, zz + 0.04, 0.03, 0.08, frame)
    if lintel:
        out = [(c + (s - c) * 1.18, zz + 0.32) for s, zz in top]
        for i in range(n):
            slab(P, [top[i], top[i + 1], out[i + 1], out[i]], 0.0, 0.1, lintel, "lintel")
    plate(P, c - w / 2 - 0.15, c + w / 2 + 0.15, z - 0.16, z, 0.0, 0.18, mat(sill, tex="panel"))


def door(P, c, w=1.0, h=2.1, z=0.0, colour="#4c5a54", canopy=None):
    plate(P, c - w / 2 - 0.1, c + w / 2 + 0.1, z, z + h + 0.1, 0.0, 0.06, mat("#3c3c3a", tex="flat"))
    plate(P, c - w / 2, c + w / 2, z, z + h, 0.06, 0.1, mat(colour, tex="flat"))
    if canopy:
        plate(P, c - w / 2 - 0.35, c + w / 2 + 0.35, z + h + 0.3, z + h + 0.45, 0.0, 0.8, canopy)


def pipe(P, s, z0, z1):
    m = mat("#6c6c68", rough=0.5, metal=0.4, tex="flat")
    plate(P, s - 0.17, s + 0.17, z1 - 0.35, z1, 0.02, 0.27, m)
    plate(P, s - 0.08, s + 0.08, z0, z1 - 0.35, 0.05, 0.2, m)


def ladder(P, s, z0, z1, w=0.5):
    m = mat("#50504c", rough=0.6, metal=0.4, tex="flat")
    for k in (-w / 2, w / 2):
        plate(P, s + k - 0.04, s + k + 0.04, z0, z1, 0.15, 0.22, m)
    z = z0 + 0.3
    while z < z1 - 0.1:
        plate(P, s - w / 2, s + w / 2, z - 0.025, z + 0.025, 0.16, 0.2, m)
        z += 0.36


def leaf(F, u0, v, h, n=2, w=0.85, far=False):
    """One side of the open folding gate: n panels folded against each other, standing out from the wall at u0 beside the
    opening. The panel ends stay inside the tile."""
    m, fr = mat(CC, tex="flat"), mat("#3c3e3c", rough=0.6, metal=0.3, tex="flat")
    g = mat("#5a6674", **GLASS)
    zz = 0.5                                                 # how far the fold sticks out to the side
    k = -1 if far else 1                                     # away from the opening
    pts = [(u0 + i * w, v + k * (zz if i % 2 else 0.0)) for i in range(n + 1)]
    t = 0.09
    for (ua, va), (ub, vb) in zip(pts, pts[1:]):
        def part(a, b, z0, z1, e, mm):
            """a..b: fraction along the panel; e: half thickness."""
            ux, vx = ua + (ub - ua) * a, va + (vb - va) * a
            uy, vy = ua + (ub - ua) * b, va + (vb - va) * b
            q = lambda z: [(ux, vx - e, z), (uy, vy - e, z), (uy, vy + e, z), (ux, vx + e, z)]
            F.solid(q(z0), q(z1), mm, "leaf")
        part(0.0, 1.0, 0.12, h, t, m)
        part(0.0, 1.0, 0.1, 0.32, t + 0.04, fr)
        part(0.0, 1.0, h - 0.14, h + 0.02, t + 0.04, fr)
        part(0.0, 0.08, 0.12, h, t + 0.04, fr)
        part(0.92, 1.0, 0.12, h, t + 0.04, fr)
        part(0.18, 0.82, h * 0.56, h * 0.86, t + 0.03, g)
        part(0.46, 0.54, h * 0.56, h * 0.86, t + 0.05, fr)


def stripes(P, s0, s1, z0, n=4, h=0.4):
    """Black and yellow edge marking on a gate jamb."""
    for k in range(n):
        plate(P, s0, s1, z0 + k * h, z0 + (k + 1) * h, 0.0, 0.05, mat("#1c1c1c" if k % 2 else "#d0a830", tex="flat"))


def lamp(P, s, z):
    plate(P, s - 0.06, s + 0.06, z + 0.1, z + 0.18, 0.0, 0.5, mat("#3c3c3a", tex="flat"))
    plate(P, s - 0.25, s + 0.25, z - 0.05, z + 0.12, 0.35, 0.75, mat("#4a4c4a", tex="flat"))
    plate(P, s - 0.18, s + 0.18, z - 0.1, z - 0.05, 0.4, 0.7, mat("#ffe0a0", emit=1.6, tex="flat"))


def inside_light(F, us, v, z):
    """Lamps on the far wall inside; seen through the gate they say that the dark is a room."""
    P = F.wall("back", v)
    for u in us:
        plate(P, u - 0.5, u + 0.5, z, z + 0.22, 0.0, 0.2, mat("#ffe2a8", emit=1.4, tex="flat"))


# ---------------------------------------------------------------- yard things

def drum(F, u, v, z, colour):
    F.cyl(u, v, z, z + 0.95, 0.36, mat(colour, rough=0.6, metal=0.3, tex="metal"), n=12)
    for zz in (0.3, 0.62):
        F.cyl(u, v, z + zz, z + zz + 0.05, 0.38, mat("#3c3c3a", tex="flat"), n=12)
    F.cyl(u, v, z + 0.95, z + 0.97, 0.3, mat("#8a8a84", tex="flat"), n=10)


def tyres(F, u, v, n, r=0.62):
    bk = mat("#1e1e1e", rough=0.85, tex="plain")
    for k in range(n):
        du = 0.05 * ((k * 7) % 3 - 1)
        F.cyl(u + du, v, k * 0.32, k * 0.32 + 0.27, r, bk, n=16)
        F.cyl(u + du, v, k * 0.32 + 0.27, k * 0.32 + 0.31, r * 0.88, mat("#34342f", tex="flat"), n=16)
    F.cyl(u + du, v, (n - 1) * 0.32 + 0.31, (n - 1) * 0.32 + 0.33, r * 0.5, mat("#0a0a0a", tex="flat"), n=12)


def fuel_pump(F, u, v):
    """A Soviet fuel pump under a small light roof on two posts: housing, dial, hose; the company's colour on its lower half."""
    F.box(u - 0.95, v - 0.55, 0.0, u + 0.95, v + 0.55, 0.16, mat("#a8a49a", tex="panel"))
    F.box(u - 0.42, v - 0.3, 0.16, u + 0.42, v + 0.3, 1.15, mat(CC, tex="flat"))
    F.box(u - 0.42, v - 0.3, 1.15, u + 0.42, v + 0.3, 2.0, mat("#d8d4c6", tex="flat"))
    F.box(u - 0.3, v - 0.33, 1.4, u + 0.3, v + 0.33, 1.85, mat("#2c3238", tex="flat"))
    F.box(u - 0.45, v - 0.22, 1.4, u + 0.45, v + 0.22, 1.85, mat("#2c3238", tex="flat"))
    bk = mat("#1c1c1c", tex="flat")
    pts = [(u + 0.45, v + 0.1, 1.2), (u + 0.72, v + 0.12, 0.5), (u + 0.6, v + 0.34, 0.45), (u + 0.35, v + 0.36, 1.3)]
    for a, b in zip(pts, pts[1:]):
        F.rod(a, b, 0.06, bk)


def bed(F, u0, v0, u1, v1, m, z=0.05):
    F.box(u0, v0, 0.0, u1, v1, z, m)


# ---------------------------------------------------------------- the four buildings
#
# Each returns {"back": [...], "front": [...]}: the objects by sprite part.

class Parts(dict):
    def take(self, name, before):
        self.setdefault(name, []).extend(new_objs(before))


def road(F, tram=False):
    """Motor pool (avtobaza): a garage of white and red brick under a flat felt roof with two glazed rooflights, a folding
    gate over the whole width of the road, in front and beside it the yard with fuel pump, drums and tyres."""
    P = Parts()
    u0, u1, vb, vf, H = 0.5, 11.6, 0.5, 13.5, 4.9
    g0, g1, gh = 2.7, 12.5, 4.0
    wall, red = mat("#b9b29e", tex="brick"), mat("#8e5444", tex="brick")
    plinth, cap = mat("#6c6a64", tex="panel"), mat("#8f9088", rough=0.6, metal=0.3, tex="metal")
    fr, grey = mat("#dcd8cc", tex="flat"), mat("#56584f", rough=0.6, metal=0.3, tex="metal")

    t = set(bpy.data.objects)                                                # ---- behind the vehicles
    if F.visible("gate"):
        poly([F.pt(*p) for p in ((u1 - 0.4, 0.15), (15.9, 0.15), (15.9, 3.2), (16.0, 3.2), (16.0, 12.8), (15.9, 12.8), (15.9, vf + 0.1), (u1 - 0.4, vf + 0.1))],
             0.012, gmat(ASPHALT), "apron")
        F.box(u0 + 0.3, vb + 0.3, 0.0, u1 - 0.2, vf - 0.3, 0.02, mat("#6e6c66", tex="panel"))               # floor
        rnd = random.Random(4)
        for (u, v, r) in ((12.6, 5.6, 0.9), (14.4, 10.2, 0.75), (13.6, 8.4, 0.5), (9.5, 5.2, 1.0), (9.0, 10.4, 1.0)):   # oil
            pts = [(u + r * math.cos(a) * rnd.uniform(0.6, 1.2), v + r * math.sin(a) * rnd.uniform(0.6, 1.2))
                   for a in [i * math.pi / 5 for i in range(10)]]
            poly([F.pt(*p) for p in pts], 0.03, gmat("#3a3a38"), "oil")
        if tram:
            for c in (5.5, 10.5):
                for s in (-0.72, 0.72):
                    F.box(u0 + 0.3, c + s - 0.09, 0.03, 16.0, c + s + 0.09, 0.05, mat("#9c9c98", metal=0.6, tex="flat"))
    F.box(u0, vb, 0, u1 - 0.2, vb + 0.35, H, wall)
    B = F.wall("back", vb + 0.35)
    plate(B, u0, u1 - 0.3, 0.0, 1.5, 0.0, 0.04, mat("#5c7068", tex="plaster"))                              # oil-painted dado
    for u in (4.0, 8.0):
        plate(B, u - 0.25, u + 0.25, 0.0, H, 0.0, 0.25, wall)
    inside_light(F, (6.0, 9.8), vb + 0.35, 2.9)
    F.box(u1 - 0.4, vb, 0, u1, g0, gh, red)
    G = F.wall("gate", u1)
    stripes(G, g0 - 0.35, g0, 0.0)
    leaf(F, u1 + 0.02, g0 - 0.7, gh - 0.15, n=3, w=0.75, far=True)
    P.take("back", t)

    t = set(bpy.data.objects)                                                # ---- before the vehicles
    F.box(u0, vf - 0.35, 0, u1, vf, H, wall)
    F.box(u0, vb, 0, u0 + 0.35, vf, H, wall)
    F.box(u1 - 0.4, g1, 0, u1, vf, gh, red)
    F.box(u1 - 0.4, vb, gh, u1, vf, H, wall)
    plate(G, g0 - 0.5, g1 + 0.4, gh - 0.05, gh + 0.3, 0.0, 0.14, mat("#9a968c", tex="panel"))                # lintel beam
    stripes(G, g1, g1 + 0.35, 0.0)
    leaf(F, u1 + 0.02, g1 + 0.25, gh - 0.15, n=3, w=0.75)
    S, E = F.wall("front", vf), F.wall("end", u0)
    plate(S, u0, u1, 0.0, 0.5, 0.0, 0.08, plinth)
    plate(E, vb, vf, 0.0, 0.5, 0.0, 0.08, plinth)
    n = 3
    step = (u1 - u0) / n
    for i in range(n + 1):                                                   # red brick piers and bays between them
        s = min(max(u0 + i * step, u0 + 0.3), u1 - 0.3)
        plate(S, s - 0.3, s + 0.3, 0.5, H + 0.05, 0.0, 0.16, red)
    for i in range(n):
        window(S, u0 + (i + 0.5) * step, 1.7, 2.3, 1.9, fr, cols=3, rows=2, tone=i)
    m = 4
    step = (vf - vb) / m
    for i in range(m + 1):
        s = min(max(vb + i * step, vb + 0.3), vf - 0.3)
        plate(E, s - 0.3, s + 0.3, 0.5, H + 0.05, 0.0, 0.16, red)
    for i in (0, 1, 3):
        window(E, vb + (i + 0.5) * step, 1.7, 2.0, 1.9, fr, cols=3, rows=2, tone=i + 1)
    door(E, vb + 2.5 * step, w=1.3, h=2.3, colour=CC, canopy=mat("#9a968c", tex="panel"))
    for Q, a, b in ((S, u0, u1), (E, vb, vf)):
        plate(Q, a, b, H - 0.35, H - 0.1, 0.0, 0.12, red)                      # cornice course
    pipe(S, u0 + 0.75, 0.3, H)
    pipe(E, vf - 0.75, 0.3, H)
    # flat roof: rolled felt in strips, the parapet under metal, rooflights, ventilators, the exhaust of the workshop
    F.box(u0 + 0.2, vb + 0.2, H, u1 - 0.2, vf - 0.2, H + 0.12, mat("#5a5a56", tex="roof"))
    rnd = random.Random(2)
    k, tones = vb + 0.3, ("#77756e", "#6f6d67", "#7f7d75", "#73716b")
    while k < vf - 0.4:
        e = min(k + 1.0, vf - 0.3)
        F.box(u0 + 0.3, k + 0.03, H + 0.12, u1 - 0.3, e - 0.03, H + 0.16, mat(rnd.choice(tones), tex="roof"))
        k += 1.0
    F.box(3.4, 11.2, H + 0.16, 5.6, 12.4, H + 0.18, mat("#4c4c4a", tex="roof"))                           # a fresh patch
    zp = H + 0.5
    for a in ((u0, vb, u1, vb + 0.3), (u0, vf - 0.3, u1, vf), (u0, vb, u0 + 0.3, vf), (u1 - 0.3, vb, u1, vf)):
        F.box(a[0], a[1], H, a[2], a[3], zp, wall)
        F.box(a[0] - 0.06, a[1] - 0.06, zp, a[2] + 0.06, a[3] + 0.06, zp + 0.09, cap)
    glass, bar = mat("#75828e", rough=0.15, metal=0.3, tex="flat"), mat("#c8c6bc", tex="flat")
    for u in (3.1, 6.6):                                                     # rooflights across the hall
        z = H + 0.5
        F.box(u - 1.0, 2.5, H + 0.12, u + 1.0, 10.3, z, mat("#8c8a82", tex="panel"))
        for s in (-1, 1):
            F.solid([(u + s * 0.9, 2.6, z), (u + s * 0.9, 10.2, z), (u, 10.2, z), (u, 2.6, z)],
                    [(u + s * 0.9, 2.6, z + 0.02), (u + s * 0.9, 10.2, z + 0.02), (u, 10.2, z + 0.7), (u, 2.6, z + 0.7)], glass, "rooflight")
            for i in range(7):
                v = 2.65 + i * 7.5 / 6
                F.rod((u + s * 0.92, v, z + 0.04), (u, v, z + 0.73), 0.05, bar)
        F.rod((u, 2.55, z + 0.74), (u, 10.25, z + 0.74), 0.07, bar)
    for u, v in ((9.3, 3.0), (9.3, 7.4)):
        D.mushroom_vent(*F.pt(u, v), H + 0.16, r=0.42)
    F.box(8.8, 10.2, H + 0.16, 10.0, 11.6, H + 1.1, mat("#8c8e88", rough=0.6, metal=0.3, tex="metal"))     # fan housing
    F.box(8.7, 10.1, H + 1.1, 10.1, 11.7, H + 1.2, grey)
    # the board over the gate, readable from both sides of the depot
    b0, b1, zb = 3.6, 11.6, zp + 0.25
    F.box(u1 - 0.32, b0, zb, u1 - 0.14, b1, zb + 1.25, mat("#7c3228", tex="flat"))
    for v in (b0 + 0.8, (b0 + b1) / 2, b1 - 0.8):
        F.box(u1 - 0.3, v - 0.07, H, u1 - 0.16, v + 0.07, zb, grey)
        F.rod((u1 - 0.3, v, zb + 1.0), (u1 - 1.3, v, H + 0.2), 0.05, grey)
    if F.visible("gate"):
        cream = mat("#dcd6c4", tex="flat")
        (x0, y0), (x1, y1) = F.pt(u1 - 0.14, b0 + 0.5), F.pt(u1 - 0.14, b1 - 0.5)
        if F.d == "SW":
            text("АВТОБАЗА", x0, min(y0, y1), zb + 0.25, 0.95, cream, face="x", depth=0.05, width=b1 - b0 - 1.0)
        else:
            text("АВТОБАЗА", max(x0, x1), y0, zb + 0.25, 0.95, cream, face="y", depth=0.05, width=b1 - b0 - 1.0)
    lamp(G, (g0 + g1) / 2, gh + 0.45)
    # the yard: along the near wall and in the corner by the road
    tyres(F, 1.5, 14.75, 4)
    tyres(F, 2.9, 14.9, 2)
    F.limb((4.0, 14.1, 0.62), (4.0, 14.35, 0.62), 0.62, mat("#1e1e1e", rough=0.85), n=16)                 # one against the wall
    F.limb((4.0, 14.35, 0.62), (4.0, 14.38, 0.62), 0.3, mat("#8a8a84", tex="flat"), n=12)
    F.box(5.2, 14.1, 0.0, 9.2, 15.6, 0.14, mat("#7a684e", tex="wood"))                                     # drums on a pallet
    for i in range(5):
        for j in range(2):
            if (i, j) != (4, 1):
                drum(F, 5.65 + i * 0.78, 14.45 + j * 0.76, 0.14, ("#3e5c74", "#3e5c74", "#7c4a34", "#5a6450", "#7c4a34")[i])
    F.box(10.0, 13.75, 0.9, 11.4, 13.86, 2.3, mat("#a83428", tex="flat"))                                   # fire board and sand box
    F.box(10.0, 14.0, 0.0, 11.4, 14.7, 0.75, mat("#a83428", tex="flat"))
    F.box(9.95, 13.95, 0.75, 11.45, 14.75, 0.85, mat("#8a3a30", tex="flat"))
    fuel_pump(F, 14.0, 14.7)
    P.take("front", t)
    return P


def rail(F):
    """Engine shed (depo): red brick with tall arched windows between piers, a slate roof with a glazed lantern and two
    smoke hoods over the track, folding gate."""
    P = Parts()
    u0, u1, vb, vf, H = 1.5, 14.2, 1.5, 14.3, 6.1
    g0, g1, gh = 4.3, 11.7, 5.1
    brick, dark = mat("#9a5a48", tex="brick"), mat("#824838", tex="brick")
    stone, fr = mat("#b4ae9e", tex="panel"), mat("#d8d4c6", tex="flat")
    rust = mat("#6a5a4e", rough=0.7, metal=0.3, tex="metal")

    t = set(bpy.data.objects)
    if F.visible("gate"):
        F.box(u0 + 0.3, vb + 0.3, 0.0, u1 - 0.1, vf - 0.3, R.BH + 0.05, mat("#6a6862", tex="panel"))
        zf = R.BH + 0.05
        F.box(u0 + 1.5, 7.35, zf, u1 - 0.9, 8.65, zf + 0.01, mat("#141414", tex="flat"))                    # inspection pit
        R.rails((F.pt(1.4 + u0 + 0.3, 8.0), F.pt(u1 - 1.4, 8.0)))
    F.box(u0, vb, 0, u1 - 0.2, vb + 0.5, H, brick)
    B = F.wall("back", vb + 0.5)
    plate(B, u0, u1 - 0.4, 0.0, 2.0, 0.0, 0.04, mat("#66706a", tex="plaster"))
    plate(B, u0, u1 - 0.4, 2.0, H, 0.0, 0.03, mat("#a8a494", tex="plaster"))
    for u in (5.0, 9.0, 12.4):
        plate(B, u - 0.3, u + 0.3, 0.0, H, 0.0, 0.3, brick)
    inside_light(F, (7.0, 10.7), vb + 0.5, 3.6)
    F.box(u1 - 0.5, vb, 0, u1, g0, gh, brick)
    G = F.wall("gate", u1)
    plate(G, g0 - 0.45, g0, 0.0, gh, 0.0, 0.1, stone)
    stripes(G, g0 - 0.45, g0, 0.3)
    leaf(F, u1 + 0.05, g0 - 0.75, gh - 0.2, n=2, w=0.82, far=True)
    P.take("back", t)

    t = set(bpy.data.objects)
    F.box(u0, vf - 0.5, 0, u1, vf, H, brick)
    F.box(u0, vb, 0, u0 + 0.5, vf, H, brick)
    F.box(u1 - 0.5, g1, 0, u1, vf, gh, brick)
    F.box(u1 - 0.5, vb, gh, u1, vf, H, brick)
    plate(G, g1, g1 + 0.45, 0.0, gh, 0.0, 0.1, stone)
    stripes(G, g1, g1 + 0.45, 0.3)
    plate(G, g0 - 0.45, g1 + 0.45, gh - 0.02, gh + 0.4, 0.0, 0.14, stone)
    leaf(F, u1 + 0.05, g1 + 0.25, gh - 0.2, n=2, w=0.82)
    S, E = F.wall("front", vf), F.wall("end", u0)
    for Q, a, b, n in ((S, u0, u1, 4), (E, vb, vf, 4)):
        plate(Q, a - 0.05, b + 0.05, 0.0, 0.7, 0.0, 0.12, mat("#6c6a64", tex="panel"))
        step = (b - a) / n
        for i in range(n + 1):
            s = min(max(a + i * step, a + 0.35), b - 0.35)
            plate(Q, s - 0.35, s + 0.35, 0.7, H - 0.5, 0.0, 0.22, dark)
        plate(Q, a, b, H - 0.5, H - 0.25, 0.0, 0.22, dark)                      # corbelled cornice
        plate(Q, a, b, H - 0.25, H, 0.0, 0.32, brick)
    step = (u1 - u0) / 4
    for i in range(4):
        window(S, u0 + (i + 0.5) * step, 1.5, 1.75, 2.6, fr, arch=0.5, cols=3, rows=4, lintel=stone, tone=i)
    step = (vf - vb) / 4
    for i in (0, 1, 3):
        window(E, vb + (i + 0.5) * step, 1.5, 1.75, 2.6, fr, arch=0.5, cols=3, rows=4, lintel=stone, tone=i + 1)
    door(E, vb + 2.5 * step, w=1.4, h=2.4, colour=CC, canopy=stone)
    window(E, vb + 2.5 * step, 3.6, 1.3, 0.8, fr, cols=2, rows=1)
    pipe(S, u0 + 0.85, 0.2, H - 0.2)
    pipe(S, u1 - 0.85, 0.2, H - 0.2)
    # the roof
    h, c = 2.5, (vb + vf) / 2
    x0, y0, x1, y1 = F.rect(u0, vb, u1, vf)
    roofs.roof(x0, y0, x1, y1, H, h, cover="slate", along=F.along, over=0.5, og=0.25, seed=3, gable_m=brick, fascia="#5a4a3c")
    zr = lambda v: H + h * (1 - abs(v - c) / ((vf - vb) / 2 + 0.5))
    for Q in (G, E):                                                          # round window in the gable, stone ring
        ring = [(c + 0.85 * math.cos(a), H + 1.0 + 0.7 * math.sin(a)) for a in [i * math.pi / 8 for i in range(16)]]
        slab(Q, ring, 0.0, 0.08, stone, "ring")
        slab(Q, [(c + (s - c) * 0.72, H + 1.0 + (z - H - 1.0) * 0.72) for s, z in ring], 0.08, 0.12, mat("#46505e", **GLASS), "eye")
    a0, a1, w, zl = 4.6, 11.0, 1.35, H + h - 0.55                              # lantern
    F.box(a0, c - w, zl, a1, c + w, zl + 1.35, mat("#6c5a4c", tex="wood"))
    L = F.wall("front", c + w)
    window(L, (a0 + a1) / 2, zl + 0.45, a1 - a0 - 0.5, 0.75, fr, cols=7, rows=1, tone=1)
    for Q, pl in (("gate", a1), ("end", a0)):
        window(F.wall(Q, pl), c, zl + 0.45, 1.9, 0.75, fr, cols=2, rows=1)
    x0, y0, x1, y1 = F.rect(a0, c - w, a1, c + w)
    roofs.roof(x0, y0, x1, y1, zl + 1.35, 0.7, cover="slate", along=F.along, over=0.35, seed=5, gable_m=mat("#6c5a4c", tex="wood"), fascia="#5a4a3c")
    for u in (2.9, 12.7):                                                     # smoke hoods over the engine's chimney
        F.box(u - 0.55, c - 0.55, H + h - 0.6, u + 0.55, c + 0.55, H + h + 0.3, mat("#57504a", rough=0.7, metal=0.2, tex="metal"))
        q = lambda r, z: [(u - r, c - r, z), (u + r, c - r, z), (u + r, c + r, z), (u - r, c + r, z)]
        F.solid(q(0.55, H + h + 0.3), q(0.34, H + h + 1.0), rust, "hood")
        F.box(u - 0.34, c - 0.34, H + h + 1.0, u + 0.34, c + 0.34, H + h + 1.7, rust)
        F.box(u - 0.3, c - 0.3, H + h + 1.7, u + 0.3, c + 0.3, H + h + 1.85, mat("#121212", tex="flat"))
        F.solid(q(0.62, H + h + 1.85), q(0.12, H + h + 2.2), rust, "cowl")
        for v0, v1 in ((c + 0.6, c + 2.6),):                                    # soot down the slates
            F.solid([(u - 0.5, v0, zr(v0) + 0.1), (u + 0.5, v0, zr(v0) + 0.1), (u + 0.25, v1, zr(v1) + 0.1), (u - 0.25, v1, zr(v1) + 0.1)],
                    [(u - 0.5, v0, zr(v0) + 0.13), (u + 0.5, v0, zr(v0) + 0.13), (u + 0.25, v1, zr(v1) + 0.13), (u - 0.25, v1, zr(v1) + 0.13)],
                    mat("#4e4c48", tex="roof"), "soot")
    lamp(G, c, gh + 0.5)
    # along the near wall: sleepers, a pair of wheels
    wood = mat("#4c4036", tex="wood")
    for j in range(3):
        for k in range(4 - j):
            F.box(3.0, 14.72 + 0.32 * k + 0.16 * j, 0.24 * j, 6.4, 15.0 + 0.32 * k + 0.16 * j, 0.22 + 0.24 * j, wood)
    steel = mat("#6c625a", rough=0.5, metal=0.5, tex="metal")
    for u in (9.0, 10.3):
        for v in (14.75, 15.75):
            F.limb((u, v - 0.07, 0.55), (u, v + 0.07, 0.55), 0.55, steel, n=16)
        F.limb((u, 14.7, 0.55), (u, 15.86, 0.55), 0.13, mat("#8c847c", metal=0.5, tex="flat"), n=8)
    P.take("front", t)
    return P


def modern(F, rt):
    """Depot of the monorail or the maglev in the concrete of their stations: monorail a flat slab under grey felt between
    light beams, ochre mosaic; maglev folded plates on V columns, blue tiles and glass."""
    from models import infra_mono as M
    P = Parts()
    u0, u1, vb, vf, H = 1.3, 14.3, 1.5, 14.3, 6.2
    g0, g1, gh = 4.0, 12.0, 5.3
    mono = rt == "mono"
    conc, dark, light = mat("#a6a298", tex="panel"), mat("#827e74", tex="panel"), mat("#b6b2a8", tex="panel")
    felt = lambda k: mat(("#5e6265", "#585c5f", "#646769")[k % 3], tex="roof")
    fr = mat("#c4c2ba" if mono else "#d4d6d4", tex="flat")
    tile = mat("#a8803c" if mono else M.BLUE, tex="flat")

    t = set(bpy.data.objects)
    if F.visible("gate"):
        F.box(u0 + 0.3, vb + 0.3, 0.0, u1 - 0.1, vf - 0.3, 0.06, mat("#74726c", tex="panel"))
        M._frame_guideway(rt, F, u0 + 0.5, u1 - 0.1)                              # the beam goes on inside, in the hall's shade
    F.box(u0, vb, 0, u1 - 0.2, vb + 0.4, H, conc)
    B = F.wall("back", vb + 0.4)
    plate(B, u0, u1 - 0.4, 0.0, 2.2, 0.0, 0.05, tile)
    for u in (4.5, 7.7, 10.9):
        plate(B, u - 0.22, u + 0.22, 0.0, H, 0.0, 0.3, conc)
    inside_light(F, (6.1, 9.3, 12.3), vb + 0.4, 3.9)
    F.box(u1 - 0.6, vb, 0, u1, g0, gh, light)
    G = F.wall("gate", u1)
    stripes(G, g0 - 0.45, g0, 0.0, n=5)
    leaf(F, u1 + 0.05, g0 - 0.6, gh - 0.2, n=2, w=0.78, far=True)
    P.take("back", t)

    t = set(bpy.data.objects)
    F.box(u0, vf - 0.4, 0, u1, vf, H, conc)
    F.box(u0, vb, 0, u0 + 0.4, vf, H, conc)
    F.box(u1 - 0.6, g1, 0, u1, vf, gh, light)
    F.box(u1 - 0.6, vb, gh, u1, vf, H, light)
    stripes(G, g1, g1 + 0.45, 0.0, n=5)
    leaf(F, u1 + 0.05, g1 + 0.1, gh - 0.2, n=2, w=0.78)
    S, E = F.wall("front", vf), F.wall("end", u0)
    lamp(G, (g0 + g1) / 2, gh + 0.25)
    for Q, a, b in ((S, u0, u1), (E, vb, vf)):
        plate(Q, a, b, 0.0, 0.6, 0.0, 0.1, dark)
    if mono:
        n = 6
        for Q, a, b in ((S, u0, u1), (E, vb, vf)):                               # fins, strip windows, blank panels under them
            step = (b - a) / n
            for i in range(n + 1):
                if Q is E and i == n // 2:
                    continue
                s = min(max(a + i * step, a + 0.16), b - 0.16)
                plate(Q, s - 0.16, s + 0.16, 0.0, H, 0.0, 0.42, light)
            for i in range(n):
                s = a + (i + 0.5) * step
                if Q is E and i in (2, 3):
                    continue
                window(Q, s, 3.0, step - 0.5, 2.2, fr, cols=2, rows=2, tone=i, sill="#96928a")
                plate(Q, s - step / 2 + 0.3, s + step / 2 - 0.3, 0.75, 2.5, 0.0, 0.08, tile)
        door(E, vb + 6.4, w=2.0, h=2.6, colour=CC, canopy=light)                  # mosaic over the door behind
        cols = M.MOSAIC["mono"]
        for i in range(10):
            for j in range(6):
                plate(E, vb + 4.4 + i * 0.4, vb + 4.77 + i * 0.4, 3.3 + j * 0.4, 3.67 + j * 0.4, 0.0, 0.1,
                      mat(cols[(i * 3 + j * 2 + (i * j) % 3) % len(cols)], tex="flat"))
        # flat roof slab with felt between the beams
        o = 0.35
        F.box(u0 - o, vb - o, H, u1 + o, vf + o, H + 0.3, light)
        k, i = u0, 0
        while k < u1 - 0.1:
            e = min(k + 2.6, u1)
            F.box(k + 0.1, vb, H + 0.3, e - 0.1, vf, H + 0.36, felt(i))
            F.box(e - 0.12, vb - o, H + 0.3, e + 0.12, vf + o, H + 0.62, light)
            k, i = e, i + 1
        F.box(u0 - o, vb - o, H + 0.3, u0 + 0.1, vf + o, H + 0.62, light)
        for v in (vb - o, vf + o - 0.3):
            F.box(u0 - o, v, H + 0.3, u1 + o, v + 0.3, H + 0.62, light)
        g = mat("#6d7a86", rough=0.15, metal=0.3, tex="flat")
        for k in range(5):                                                     # one long rooflight in every bay
            u, va, ve = u0 + 1.3 + k * 2.6, 3.6, 9.8
            F.box(u - 0.72, va, H + 0.36, u + 0.72, ve, H + 0.72, light)
            q = lambda r, z: [(u - 0.62 + r, va + 0.1 + r, z), (u + 0.62 - r, va + 0.1 + r, z), (u + 0.62 - r, ve - 0.1 - r, z), (u - 0.62 + r, ve - 0.1 - r, z)]
            F.solid(q(0, H + 0.72), q(0.3, H + 1.05), g, "dome")
            for i in range(1, 4):
                v = va + i * (ve - va) / 4
                F.box(u - 0.45, v - 0.05, H + 0.8, u + 0.45, v + 0.05, H + 1.1, fr)
        x0, y0, x1, y1 = F.rect(u0 + 5.6, 11.0, u0 + 7.4, 13.0)
        D.vent_unit(x0, y0, x1, y1, H + 0.36, h=1.1)
    else:
        n = 4
        step = (u1 - u0) / n
        plate(S, u0, u1, 0.6, 2.2, 0.0, 0.08, tile)                               # tiles below, glass above, V columns before it
        plate(S, u0, u1, 2.2, 2.4, 0.0, 0.2, light)
        window(S, (u0 + u1) / 2, 2.5, u1 - u0 - 0.3, H - 2.8, fr, cols=12, rows=3)
        for i in range(n):
            s = u0 + (i + 0.5) * step
            for k in (-1, 1):
                slab(S, [(s + k * 0.05, 0.0), (s + k * 0.6, 0.0), (s + k * (step / 2), H), (s + k * (step / 2 - 0.55), H)], 0.1, 0.55, light, "vleg")
        plate(E, vb, vf, 0.6, 2.2, 0.0, 0.08, tile)
        for i in range(5):
            s = min(max(vb + i * (vf - vb) / 4, vb + 0.2), vf - 0.2)
            plate(E, s - 0.2, s + 0.2, 0.0, H, 0.0, 0.4, light)
        for i in (0, 1, 3):
            window(E, vb + (i + 0.5) * (vf - vb) / 4, 2.5, 2.6, H - 3.0, fr, cols=3, rows=3, tone=i)
        door(E, vb + 2.5 * (vf - vb) / 4, w=1.8, h=2.6, colour=CC, canopy=light)
        D_ = vb + 2.5 * (vf - vb) / 4
        plate(E, D_ - 1.1, D_ + 1.1, 3.6, 5.0, 0.0, 0.1, tile)
        # folded plates across the hall, a glazed sawtooth over the near wall
        o, zv, zr_ = 0.45, H + 0.1, H + 1.75
        F.box(u0 - 0.1, vb - 0.1, H - 0.15, u1 + 0.1, vf + 0.1, H + 0.1, light)
        lit, shade = mat("#b6b2a8", tex="panel"), mat("#918d84", tex="panel")
        for i in range(n):
            a, c, b = u0 + i * step, u0 + (i + 0.5) * step, u0 + (i + 1) * step
            slab(S, [(a + 0.15, zv), (b - 0.15, zv), (c, zr_ - 0.12)], -0.15, 0.0, mat("#46505e", **GLASS), "gablet")
            slab(S, [(c - 0.06, zv), (c + 0.06, zv), (c + 0.06, zr_ - 0.1), (c - 0.06, zr_ - 0.1)], 0.0, 0.06, fr)
            for (ua, za, ub, zb, m) in ((a, zv, c, zr_, shade), (c, zr_, b, zv, lit)):
                F.solid([(ua, vb - o, za), (ub, vb - o, zb), (ub, vb - o, zb + 0.24), (ua, vb - o, za + 0.24)],
                        [(ua, vf + o + 0.15, za), (ub, vf + o + 0.15, zb), (ub, vf + o + 0.15, zb + 0.24), (ua, vf + o + 0.15, za + 0.24)], m, "fold")
            F.box(c - 0.09, vb - o, zr_ + 0.16, c + 0.09, vf + o + 0.15, zr_ + 0.3, dark)
            if i < n - 1:
                F.box(b - 0.12, vb - o, zv + 0.2, b + 0.12, vf + o + 0.1, zv + 0.3, dark)            # gutter in the valley
            c_ = (vb + vf) / 2
            k = -1 if (F.d in ("NE", "NW")) else 1                              # rooflights in the slope that faces the viewer
            for v, half in ((c_, 5.0),):
                f0, f1 = 0.22, 0.58
                uu = lambda f: c + k * f * step / 2
                zz = lambda f: zr_ + (zv - zr_) * f + 0.26
                F.solid([(uu(f0), v - half, zz(f0)), (uu(f1), v - half, zz(f1)), (uu(f1), v + half, zz(f1)), (uu(f0), v + half, zz(f0))],
                        [(uu(f0), v - half, zz(f0) + 0.08), (uu(f1), v - half, zz(f1) + 0.08), (uu(f1), v + half, zz(f1) + 0.08), (uu(f0), v + half, zz(f0) + 0.08)],
                        mat("#6d7a86", rough=0.15, metal=0.3, tex="flat"), "rooflight")
    # along the near wall: transformer cabinets behind a kerb
    F.box(3.6, 14.95, 0.0, 8.2, 15.85, 0.15, dark)
    for k in range(3):
        a = 3.8 + k * 1.45
        F.box(a, 15.05, 0.15, a + 1.25, 15.7, 1.75, mat("#7c8a84" if k != 1 else "#8a8c86", rough=0.6, metal=0.3, tex="metal"))
        F.box(a - 0.05, 15.0, 1.75, a + 1.3, 15.8, 1.85, mat("#5c605c", tex="flat"))
        F.box(a + 0.6, 15.7, 0.25, a + 0.65, 15.73, 1.65, mat("#3c3e3c", tex="flat"))
        F.box(a + 0.2, 15.7, 1.2, a + 0.45, 15.74, 1.45, mat("#d0a830", tex="flat"))
    P.take("front", t)
    return P


@site.apart
def build(kind="rail", d="SE", part=None, origin=(0, 0), **kw):
    """part: back / front (gate towards the viewer), None (gate on the far side: one sprite)."""
    before = set(bpy.data.objects)
    F = DFrame(d)
    parts = {"road": road, "rail": rail}[kind](F, **kw) if kind in ("road", "rail") else modern(F, kind)
    if part == "back":                                        # daylight from the rooflights: a dark hall, not a black hole
        before_ = set(bpy.data.objects)
        F.box(3.0, 3.6, 4.35 if kind == "road" else 5.6, 10.4, 11.6, 4.4 if kind == "road" else 5.65, mat("#ffeccc", emit=0.55, tex="flat"))
        for o in new_objs(before_):
            o.visible_camera = False
    _front[:] = parts["front"] if part == "back" else []
    if part:
        for name, objs in parts.items():
            if name != part:
                for o in objs:
                    o.visible_camera = False                       # it only casts its shadow
    _shift(new_objs(before), -origin[0], -origin[1])


_front = []                                    # the front part's objects while a back part is rendered


def after(job, path):
    """Electric track puts a mast at the gate, right where the far end of the eaves is on the screen. The game can't tell
    whether that mast (and its arms) or the front part is nearer (one is ahead along x, the other along y), so the corner flickered. The back
    part is behind the mast for certain: it gets everything in the outermost columns. Nothing of the depot in them is nearer
    than v = 7.5 and all of it is above a train there, so it never covers one."""
    import numpy as np
    a = job["args"]
    if a["kind"] == "road" or not a.get("part"):
        return
    right = a["d"] == "SE"
    ox, oy = a["origin"]
    sc = bpy.context.scene

    def pixels(p, new=None, name=None):
        im = bpy.data.images.load(p, check_existing=False)
        im.colorspace_settings.name, im.alpha_mode = "Non-Color", "CHANNEL_PACKED"
        w, h = im.size
        if new is None:
            out = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)
        else:
            im.pixels[:] = new.ravel()
            im.file_format = "PNG"
            im.save()
            out = None
        bpy.data.images.remove(im)
        return out
    pic = pixels(path)
    ss = sc.render.resolution_x // 160
    x = pic.shape[1] // 2 + ss * ((CORNER if right else -CORNER) - 2 * (oy - ox))
    cols = slice(x, None) if right else slice(None, x)
    if a["part"] == "front":
        pic[:, cols] = 0
    else:
        for o in _front:
            o.visible_camera = True
        whole = path[:-4] + "_whole.png"
        sc.render.filepath = whole
        bpy.ops.render.render(write_still=True)
        pic[:, cols] = pixels(whole)[:, cols]
        os.remove(whole)
    pixels(path, pic)
