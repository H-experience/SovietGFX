"""The company headquarters from the medium size on (2611-2631), as growth out of the small brick office
(industry_objects._small_office): 2 = the management house of a trust (red brick, white trim, iron roof), 3 = a main
administration of the early fifties (rusticated base, ochre plaster, white pilasters), 4 = a ministry (granite base,
stone piers, set-back crown with a colonnade).

Plan: a corner block with a cut-off corner over the north tile (BX0 .. BX1), a wing on the west and one on the east tile,
the court on the south tile. The tile edges lie exactly where the wings meet the block, so no wall runs over a joint.
OpenTTD draws the south tile as a ground sprite only: what stands there must stay inside its own diamond on screen
(height h at (x, y) needs x - 1.22 h > 16 and y - 1.22 h > 16), trees for the court stand on the other two tiles.

Everything is built with "walls": wall(u0, u1, z0, z1, d0, d1, m) puts a box on a facade, u along it, d out of it."""
import math
import bpy
from mathutils import Matrix
import kit
from kit import box, cyl, limb, mat, mesh, rod, text
from models import roofs
from models.industry import kind, RED, STEEL_D
from models.industry_detail import downpipe, m_glass, mushroom_vent, roof_hatch, vent_unit
from models.monuments import star

BX0, BX1, CUT = 1.5, 16.0, 11.0        # the corner block, and where its cut corner begins (= the wings' court front)
S2 = math.sqrt(2)
GOLD = "#c8a040"
CC = "#b400b4"                          # company colour as painted cloth and enamel: the full magenta comes out as neon


# ---------------------------------------------------------------- walls

def fx(x):
    """The wall x = x (faces +X, u = y)."""
    return lambda u0, u1, z0, z1, d0, d1, m: box(x + d0, u0, z0, x + d1, u1, z1, m)


def fy(y):
    return lambda u0, u1, z0, z1, d0, d1, m: box(u0, y + d0, z0, u1, y + d1, z1, m)


def fd(u0, u1, z0, z1, d0, d1, m):
    """The cut corner: faces the viewer, u from left to right on screen, 0 in the middle, +-3.5 at its ends."""
    c = (BX1 + CUT) / 2
    p = lambda u, d, z: (c + (d - u) / S2, c + (d + u) / S2, z)
    v = [p(u, d, z) for z in (z0, z1) for (u, d) in ((u0, d0), (u0, d1), (u1, d1), (u1, d0))]
    return mesh(v, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, "diag")


def on_cut(u, d):
    c = (BX1 + CUT) / 2
    return c + (d - u) / S2, c + (d + u) / S2


def cut_text(s, u, d, z, size, m, width, depth=0.1):
    """Letters on the cut corner, centred on u."""
    o = text(s, 0, 0, 0, size, m, face="x", depth=depth, width=width)
    x, y = on_cut(u - width / 2, d)
    o.data.transform(Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.pi / 4, 4, "Z"))
    return o


def corner(o=0.0):
    """The corner block's outline, o metres further out."""
    a, b, k = BX0 - o, BX1 + o, CUT + o * (S2 - 1)
    return [(a, a), (b, a), (b, k), (k, b), (a, b)]


def prism(o, z0, z1, m, o1=None):
    p, q = corner(o), corner(o if o1 is None else o1)
    n = len(p)
    v = [(x, y, z0) for x, y in p] + [(x, y, z1) for x, y in q]
    return mesh(v, [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] +
                [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], m, "prism")


class Side:
    """One of the two wings: u along it from the block outwards, v its depth. Mirror images of each other."""
    def __init__(self, west):
        self.west = west
        self.long, self.end = (fy, fx) if west else (fx, fy)

    def box(self, u0, v0, z0, u1, v1, z1, m):
        return box(u0, v0, z0, u1, v1, z1, m) if self.west else box(v0, u0, z0, v1, u1, z1, m)

    def xy(self, u, v):
        return (u, v) if self.west else (v, u)

    def roof(self, u0, v0, u1, v1, z, h, **kw):
        a, b = self.xy(u0, v0), self.xy(u1, v1)
        return roofs.roof(a[0], a[1], b[0], b[1], z, h, along="x" if self.west else "y", **kw)


SIDES = (Side(True), Side(False))


# ---------------------------------------------------------------- facade parts

_pane = [0]


def window(w, c, z, ww, h, bar="#d8d4c8", trim=None, key=None, sill=True, d=0.0, cross=0.66):
    """A window with its frame; trim: a surround of that material, key: a keystone or lintel too."""
    _pane[0] += 1
    k = _pane[0] * 7 % 11
    a, b, t = c - ww / 2, c + ww / 2, 0.08
    if trim:
        w(a - 0.2, b + 0.2, z - 0.1, z + h + 0.2, 0, d + 0.06, trim)
    if key:
        w(c - 0.18, c + 0.18, z + h + 0.1, z + h + 0.5, 0, d + 0.13, key)
    w(a, b, z, z + h, 0, d + 0.09, m_glass(k))
    if k in (3, 8):                                                   # a curtain, half drawn
        w(a, a + ww * 0.45, z, z + h, d + 0.09, d + 0.1, mat("#8c8878", tex="flat"))
    bm = mat(bar, tex="flat")
    for p, q in ((a, a + t), (b - t, b), (c - t / 2, c + t / 2)):
        w(p, q, z, z + h, d + 0.1, d + 0.14, bm)
    for p in (z, z + h - t, z + h * cross):
        w(a, b, p, p + t, d + 0.1, d + 0.135, bm)
    if sill and trim:
        w(a - 0.28, b + 0.28, z - 0.24, z - 0.08, 0, d + 0.2, trim)


def bays(u0, u1, n):
    st = (u1 - u0) / n
    return [u0 + st * (i + 0.5) for i in range(n)]


def cornice(w, u0, u1, z, m, out=0.5, teeth=0.9, back=0.0):
    """Moulding, brackets and the projecting slab; 0.8 m high, top at z + 0.8."""
    w(u0, u1, z, z + 0.22, -back, out * 0.35, m)
    w(u0, u1, z + 0.22, z + 0.5, -back, out * 0.25, m)
    if teeth:
        n = max(2, round((u1 - u0) / teeth))
        for c in bays(u0, u1, n):
            w(c - 0.16, c + 0.16, z + 0.24, z + 0.5, 0, out * 0.85, m)
    w(u0, u1, z + 0.5, z + 0.8, -back, out, m)


def rustic(w, u0, u1, z0, z1, m, joint, step=0.75):
    """Rusticated masonry: courses with a dark joint between them."""
    n = max(1, round((z1 - z0) / step))
    h = (z1 - z0) / n
    w(u0, u1, z0, z1, 0, 0.02, joint)
    for i in range(n):
        w(u0, u1, z0 + i * h + 0.06, z0 + (i + 1) * h - 0.06, 0, 0.14, m)


def balustrade(w, u0, u1, z, m, h=1.1, d=-0.35):
    w(u0, u1, z, z + 0.2, d, d + 0.35, m)
    w(u0, u1, z + h - 0.2, z + h, d - 0.03, d + 0.38, m)
    n = max(1, round((u1 - u0) / 3.2))
    for i in range(n + 1):
        c = u0 + (u1 - u0) * i / n
        c = min(max(c, u0 + 0.25), u1 - 0.25)
        w(c - 0.25, c + 0.25, z, z + h + 0.08, d - 0.04, d + 0.4, m)
    k = max(1, round((u1 - u0) / 0.6))
    for c in bays(u0, u1, k):
        w(c - 0.1, c + 0.1, z + 0.2, z + h - 0.2, d + 0.08, d + 0.27, m)


def obelisk(x, y, z, h, m, r=0.45):
    """The small stone obelisk of the fifties: a stepped foot, a tapering shaft, a pointed top."""
    box(x - r - 0.12, y - r - 0.12, z, x + r + 0.12, y + r + 0.12, z + 0.35, m)
    box(x - r, y - r, z + 0.35, x + r, y + r, z + 0.8, m)

    def taper(z0, z1, a, b):
        v = [(x + sx * k, y + sy * k, zz) for zz, k in ((z0, a), (z1, b)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        mesh(v, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, "obelisk")
    taper(z + 0.8, z + h * 0.86, r * 0.72, r * 0.42)
    taper(z + h * 0.86, z + h, r * 0.42, 0.03)


def column(x, y, z0, z1, r, m):
    box(x - r * 1.4, y - r * 1.4, z0, x + r * 1.4, y + r * 1.4, z0 + 0.25, m)
    cyl(x, y, z0 + 0.25, z1 - 0.3, r, m, n=14, r1=r * 0.86)
    box(x - r * 1.35, y - r * 1.35, z1 - 0.3, x + r * 1.35, y + r * 1.35, z1, m)


def banner(w, c, z0, z1, ww=1.0, d=0.3):
    """A long cloth in the company's colour hanging on a facade, with a rod and a gilt fringe."""
    w(c - ww / 2, c + ww / 2, z0, z1, d, d + 0.06, mat(CC, tex="flat"))
    w(c - ww / 2 - 0.1, c + ww / 2 + 0.1, z1, z1 + 0.12, d - 0.05, d + 0.12, mat(STEEL_D, tex="flat"))
    w(c - ww / 2, c + ww / 2, z0 - 0.22, z0, d, d + 0.07, mat(GOLD, tex="flat"))


def flag(x, y, z, h, cloth, w=2.0, hh=1.3):
    """A pole with a flag in folds, blowing towards +Y (to the right on screen)."""
    sm = mat("#a8a8a4", metal=0.4, tex="flat")
    cyl(x, y, z, z + 0.25, 0.22, mat("#8c8880", tex="panel"), n=10)
    cyl(x, y, z, z + h, 0.07, sm, n=8)
    n = 6
    v = []
    for i in range(n + 1):
        t = i / n
        dx, dz = 0.16 * math.sin(t * 7.0) * (0.3 + t), -0.18 * t
        v += [(x + dx, y + 0.07 + w * t, z + h - 0.1 - hh + dz), (x + dx, y + 0.07 + w * t, z + h - 0.1 + dz)]
    f = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)]
    v += [(a - 0.03, b, c) for a, b, c in v]
    k = 2 * (n + 1)
    f += [(k + 2 * i, k + 2 * i + 1, k + 2 * i + 3, k + 2 * i + 2) for i in range(n)]
    mesh(v, f, mat(cloth, tex="flat"), "flag")


def tent(o0, z, h, o1, paint="green", rail=False):
    """The iron roof of the corner block: slopes with standing seams up to a flat top o1 (negative) further in."""
    pal = roofs.TIN[paint]
    rm, seam = mat(pal[0][1], rough=0.55, metal=0.3, tex="metal"), mat(shade(pal[0][1], 0.8), tex="flat")
    prism(o0, z, z + 0.15, mat("#5c5044", tex="wood"))
    prism(o0, z + 0.15, z + 0.15 + h, rm, o1=o1)
    p, q = corner(o0), corner(o1)
    for i in (1, 2, 3):                                                # the +X slope, the cut one, the +Y one
        a0, a1, b0, b1 = p[i], p[(i + 1) % 5], q[i], q[(i + 1) % 5]
        L = math.hypot(a1[0] - a0[0], a1[1] - a0[1])
        n = max(2, round(L / 0.8))
        for k in range(n + 1):
            t = k / n
            e = [a0[j] + (a1[j] - a0[j]) * t for j in (0, 1)]
            g = [b0[j] + (b1[j] - b0[j]) * t for j in (0, 1)]
            rod(e[0], e[1], z + 0.17, g[0], g[1], z + 0.17 + h, 0.05 if k in (0, n) else 0.035, seam)
    zt = z + 0.15 + h
    prism(o1 + 0.1, zt, zt + 0.12, seam)
    if rail:
        rm2 = mat(STEEL_D, metal=0.4)
        pts = corner(o1)
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            for zz in (0.5, 0.95):
                rod(x0, y0, zt + zz, x1, y1, zt + zz, 0.035, rm2)
            for k in range(3):
                x, y = x0 + (x1 - x0) * k / 3, y0 + (y1 - y0) * k / 3
                rod(x, y, zt, x, y, zt + 0.95, 0.035, rm2)
    return zt


def shade(c, k):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(int(c[i:i + 2], 16) * k))) for i in (1, 3, 5))


def clock(d, z, r, u=0.0):
    x, y = on_cut(u, d)
    n = (1 / S2, 1 / S2)
    tip = lambda k: (x + n[0] * k, y + n[1] * k, z)
    limb(tip(-0.05), tip(0.1), r + 0.16, r + 0.16, mat(GOLD, rough=0.4, metal=0.5, tex="flat"), n=24, smooth=False)
    limb(tip(0.1), tip(0.13), r, r, mat("#e8e0c8", tex="flat"), n=24, smooth=False)
    dk = mat("#2c2824", tex="flat")
    for k in range(12):
        a = k * math.pi / 6
        u_, z_ = math.sin(a) * r * 0.82, math.cos(a) * r * 0.82
        fd(u + u_ - 0.05, u + u_ + 0.05, z + z_ - 0.07, z + z_ + 0.07, d + 0.13, d + 0.15, dk)
    for a, L, t in ((math.radians(305), 0.55, 0.07), (math.radians(60), 0.78, 0.05)):         # ten past ten
        e = on_cut(u + math.sin(a) * r * L, d + 0.17)
        s = on_cut(u, d + 0.17)
        rod(s[0], s[1], z, e[0], e[1], z + math.cos(a) * r * L, t, dk)


def emblem(d, z, r):
    """The state emblem in simple relief: a wreath of ears with ribbons round a star over a globe."""
    gm, gd = mat(GOLD, rough=0.4, metal=0.5, tex="flat"), mat("#94742c", rough=0.5, metal=0.4, tex="flat")
    for s_ in (-1, 1):
        for k in range(9):
            a = math.radians(-78 + k * 17)
            u, h = s_ * math.cos(a) * r, math.sin(a) * r
            x, y = on_cut(u, d + 0.12)
            x2, y2 = on_cut(u * 1.0 - s_ * math.sin(a) * r * 0.3, d + 0.12)
            limb((x, y, z + h), (x2, y2, z + h + math.cos(a) * r * 0.3), r * 0.15, r * 0.07, gm if k % 3 else mat(RED, tex="flat"), n=6)
    x, y = on_cut(0, d + 0.05)
    limb((x, y, z - r * 0.15), (x + 0.12, y + 0.12, z - r * 0.15), r * 0.5, r * 0.5, gd, n=16, smooth=False)
    x, y = on_cut(0, d + 0.2)
    star(x, y, z + r * 0.72, r * 0.36, mat(RED, tex="flat"), depth=0.12)


def doors(d, z, n, w=1.25, h=2.9, pitch=1.6):
    """Oak double doors side by side in the cut corner, glazed, with a fanlight."""
    oak, dk = mat("#5c3e26", tex="wood"), m_glass(0)
    for c in bays(-n * pitch / 2, n * pitch / 2, n):
        fd(c - w / 2 - 0.1, c + w / 2 + 0.1, z, z + h + 0.9, d, d + 0.05, mat("#3c2c20", tex="wood"))
        for s_ in (-1, 1):
            a, b = sorted((c + s_ * 0.03, c + s_ * w / 2))
            fd(a, b, z, z + h, d + 0.05, d + 0.11, oak)
            fd(a + 0.12, b - 0.12, z + 1.0, z + h - 0.25, d + 0.11, d + 0.13, dk)
            fd(c + s_ * 0.1 - 0.03, c + s_ * 0.1 + 0.03, z + 1.0, z + 1.5, d + 0.11, d + 0.18, mat(GOLD, tex="flat"))
        fd(c - w / 2, c + w / 2, z + h + 0.1, z + h + 0.8, d + 0.05, d + 0.08, dk)


def steps(z, n, d, w, m):
    """A flight of steps in front of the cut corner, wider downwards, so that it reads from the court."""
    for k in range(n):
        fd(-w / 2 - (n - k) * 0.3, w / 2 + (n - k) * 0.3, 0, z * (k + 1) / n, 0, d + (n - 1 - k) * 0.4, m)


# ---------------------------------------------------------------- the three buildings

def trust(z0=0.9, fh=3.4):
    """Medium: three storeys of red brick with white trim under an iron roof, the block with a fourth storey,
    a white porch and a gable with a clock: the small office's bigger brother."""
    br, tr = mat("#92503e", tex="brick"), mat("#d2ccbe", tex="plaster")
    pl, brp = mat("#8c887e", tex="panel"), mat("#92503e", tex="plaster")
    top, U = z0 + 3 * fh, 27.0
    for s in SIDES:
        lw, ew = s.long(CUT), s.end(U)
        v0 = 2.0
        s.box(BX1, v0 - 0.1, 0, U + 0.1, CUT + 0.12, z0, pl)
        s.box(BX1, v0, z0, U, CUT, top, br)
        rl = s.long(CUT + 0.5)                                         # the end bay stands forward under a gablet
        s.box(U - 4.2, CUT, 0, U + 0.1, CUT + 0.62, z0, pl)
        s.box(U - 4.2, CUT - 0.5, z0, U, CUT + 0.5, top + 0.9, br)
        for f in range(3):
            z = z0 + f * fh + 0.9
            arch = f == 1
            for c in bays(BX1 + 0.1, U - 4.2, 3):
                window(lw, c, z, 1.15, 1.75, trim=tr, key=tr if arch else None)
            for c in bays(U - 4.1, U - 0.1, 2):
                window(rl, c, z, 1.1, 1.75, trim=tr, key=tr if arch else None)
            for c in bays(v0 + 0.3, CUT + 0.2, 4):
                window(ew, c, z, 1.1, 1.75, trim=tr, key=tr if arch else None)
        for f in (1,):                                                # string course over the ground floor
            z = z0 + f * fh
            lw(BX1, U - 4.2, z - 0.1, z + 0.2, 0, 0.14, tr)
            rl(U - 4.2, U + 0.12, z - 0.1, z + 0.2, 0, 0.14, tr)
            ew(v0, CUT + 0.5, z - 0.1, z + 0.2, 0, 0.14, tr)
        for w, u in ((rl, U - 4.2), (rl, U - 0.55), (ew, CUT - 0.05), (ew, v0)):        # quoins
            for k in range(int((top - z0) / 0.7)):
                q = 0.62 if k % 2 else 0.42
                a = u if u in (U - 4.2, v0) else u + 0.55 - q
                w(a, a + q, z0 + k * 0.7 + 0.03, z0 + k * 0.7 + 0.4, 0, 0.09, tr)
        cornice(lw, BX1, U - 4.2, top - 0.5, tr, out=0.45, teeth=0.6)
        cornice(ew, v0 - 0.2, CUT + 0.5, top - 0.5, tr, out=0.45, teeth=0.6)
        cornice(rl, U - 4.2, U + 0.45, top - 0.5, tr, out=0.4, teeth=0.6)
        r = s.roof(BX1 - 8.0, v0, U, CUT, top + 0.32, 2.7, cover="tin", paint="green", shape="hip", over=0.5, seed=21, fascia="#d2ccbe")
        # the gablet over the end bay, with a round window
        zg = top + 0.3
        a, b = U - 4.4, U + 0.2
        pts = [(a, zg), (b, zg), ((a + b) / 2, zg + 1.9)]
        for (d0, d1, k, m) in ((CUT - 0.4, CUT + 0.55, 1.0, tr), (CUT + 0.55, CUT + 0.6, 0.72, brp)):
            c = (a + b) / 2
            tri = [(c + (u - c) * k, zg + 0.18 * (k < 1) + (z - zg) * k) for u, z in pts]
            v = [(*s.xy(u, dd), z) for dd in (d0, d1) for (u, z) in tri]
            mesh(v, [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], m, "gablet")
        x, y = s.xy((a + b) / 2, CUT + 0.6)
        e = s.xy((a + b) / 2, CUT + 0.68)
        limb((x, y, zg + 0.75), (e[0], e[1], zg + 0.75), 0.36, 0.36, m_glass(1), n=14, smooth=False)
        for c in (BX1 + 2.8,):                                         # a dormer on the slope
            x, y = s.xy(c, CUT - 1.6)
            z = r.z_at(x, y)
            q = s.long(CUT - 1.0)
            q(c - 0.8, c + 0.8, z - 0.6, z + 0.7, -1.6, 0, tr)
            q(c - 0.5, c + 0.5, z - 0.35, z + 0.5, 0, 0.05, m_glass(2))
            s.box(c - 1.0, CUT - 3.0, z + 0.7, c + 1.0, CUT - 0.8, z + 0.86, mat("#4a6236", rough=0.55, metal=0.3, tex="metal"))
        x, y = s.xy(U - 7.6, 6.0)
        roofs.stack(x, y, r.z_at(x, y), h=1.1, w=0.8, color="#92503e", cap="hood", seed=3)
        downpipe("y" if s.west else "x", CUT, U - 4.5, 0.2, top - 0.4)
    # the corner block
    bt = z0 + 4 * fh
    prism(0.12, 0, z0, pl)
    prism(0, z0, bt, brp)
    for w in (fx(BX1), fy(BX1)):
        for c in bays(BX0 + 0.4, CUT - 0.3, 3):
            window(w, c, z0 + 3 * fh + 0.9, 1.1, 1.75, trim=tr)
        w(CUT - 0.55, CUT, top, bt, 0, 0.1, tr)
        cornice(w, BX0, CUT + 0.2, bt - 0.4, tr, out=0.5, teeth=0.6)
    for u in (-3.1, 3.1):                                             # white pilasters frame the cut corner
        fd(u - 0.4, u + 0.4, z0, bt - 0.4, 0, 0.22, tr)
    for f in (1, 2, 3):
        for u in (-1.6, 0.0, 1.6):
            window(fd, u, z0 + f * fh + (1.2 if f == 1 else 0.8), 1.05, 1.8, trim=tr, key=tr if f == 2 else None)
    fd(-3.5, 3.5, z0 + fh, z0 + fh + 0.35, 0, 0.16, tr)
    cornice(fd, -3.7, 3.7, bt - 0.4, tr, out=0.5, teeth=0.6)
    zt = tent(0.5, bt + 0.4, 2.8, -4.4, rail=True)
    # gable with the clock in front of the roof
    for (hw, h, d0, d1, m) in ((3.3, 2.9, -1.2, 0.3, tr), (2.5, 2.1, 0.3, 0.34, brp)):
        a = [on_cut(-hw, d) + on_cut(hw, d) + on_cut(0, d) for d in (d0, d1)]
        zb = bt + 0.4 + (0.3 if d0 > 0 else 0)
        v = [p for q in a for p in ((q[0], q[1], zb), (q[2], q[3], zb), (q[4], q[5], zb + h))]
        mesh(v, [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], m, "gable")
    clock(0.34, bt + 1.45, 0.72)
    flag(8.0, 8.0, zt, 5.5, RED)
    # porch: four white columns carry a balcony, the name on the company's colour
    steps(z0, 4, 2.3, 5.0, pl)
    fd(-2.6, 2.6, 0, z0, 0, 2.2, pl)
    for u in (-2.2, -1.3, 1.3, 2.2):
        x, y = on_cut(u, 1.8)
        column(x, y, z0, z0 + fh - 0.3, 0.2, tr)
    fd(-2.6, 2.6, z0 + fh - 0.3, z0 + fh + 0.45, 0, 2.15, tr)
    fd(-2.45, 2.45, z0 + fh - 0.24, z0 + fh + 0.4, 2.15, 2.2, mat(CC, tex="flat"))
    for u in (-3.1, 3.1):                                             # the company's cloths on the white pilasters
        banner(fd, u, z0 + 1.5 * fh, bt - 1.0, ww=0.72, d=0.26)
    cut_text("УПРАВЛЕНИЕ", 0, 2.2, z0 + fh - 0.1, 0.52, mat("#f0ece0", tex="flat"), 4.4, depth=0.05)
    balustrade(fd, -2.55, 2.55, z0 + fh + 0.45, tr, h=0.9, d=1.7)
    doors(0.02, z0, 2)
    return zt


def main_office(z0=0.9, fh=3.3):
    """Large: a rusticated ground floor with tall arched windows, four storeys of ochre plaster between white
    pilasters, an attic storey over the main cornice, iron roofs; the corner block two storeys higher with a clock."""
    gr, jt = mat("#938b7d", tex="panel"), mat("#5e594f", tex="flat")
    oc, tr, pl = mat("#d0a862", tex="plaster"), mat("#dcd2b8", tex="plaster"), mat("#6e6a62", tex="panel")
    gz = z0 + 4.4
    main = gz + 4 * fh                 # the main cornice's foot
    at = main + 0.8                    # the attic's floor
    top = at + 2.9
    U, R = 30.4, 25.6                  # the wing's end, where its end pavilion begins
    for s in SIDES:
        lw, rl, ew = s.long(CUT), s.long(CUT + 0.8), s.end(U)
        s.box(BX1, BX0 - 0.1, 0, U + 0.2, CUT + 0.2, z0, pl)
        s.box(R - 0.1, CUT, 0, U + 0.2, CUT + 1.0, z0, pl)
        s.box(BX1, BX0, z0, U, CUT, top, oc)
        s.box(R, CUT - 0.5, z0, U, CUT + 0.8, top, oc)
        parts = ((lw, BX1, R, 4), (rl, R, U, 2), (ew, BX0, CUT + 0.8, 4))
        for w, a, b, n in parts:
            rustic(w, a, b + (0.14 if w is not lw else 0), z0, gz - 0.3, gr, jt)
            w(a, b + (0.2 if w is not lw else 0), gz - 0.3, gz + 0.15, 0, 0.25, tr)
            for c in bays(a, b, n):
                window(w, c, z0 + 0.8, 1.35, 2.5, trim=gr, key=tr, d=0.13)
                for f in range(4):
                    window(w, c, gz + f * fh + 0.95, 1.25, 1.95 if f < 2 else 1.7, trim=tr if f < 3 else None, key=tr if f == 0 else None)
                window(w, c, at + 0.75, 1.25, 1.35, sill=False, trim=tr)
            st = (b - a) / n
            for i in range(n + 1):                                    # giant pilasters with base and capital
                if w is lw and i in (0, n):
                    continue
                c = min(max(a + st * i, a + 0.32), b - 0.32)
                w(c - 0.32, c + 0.32, gz + 0.15, main, 0, 0.26, tr)
                w(c - 0.42, c + 0.42, gz + 0.15, gz + 0.6, 0, 0.34, tr)
                w(c - 0.42, c + 0.42, main - 0.55, main - 0.1, 0, 0.36, tr)
                w(c - 0.3, c + 0.3, at, top - 0.1, 0, 0.12, tr)
            cornice(w, a, b + (0.6 if w is not lw else 0), main, tr, out=0.75, teeth=0.8)
            w(a, b + (0.3 if w is not lw else 0), top - 0.2, top + 0.15, 0, 0.35, tr)
        s.roof(BX1 - 8.0, BX0, R + 3.0, CUT, top + 0.15, 2.5, cover="tin", paint="red", shape="hip", over=0.4, seed=31, fascia="#8c8478")
        # the end pavilion: a raised parapet with the company's band, obelisks on its corners
        s.box(R, BX0, top, U, CUT + 0.8, top + 1.5, oc)
        s.box(R + 0.35, BX0 + 0.35, top + 1.5, U - 0.35, CUT + 0.45, top + 1.52, mat("#6c6a64", tex="roof"))
        for w, a, b in ((rl, R, U), (ew, BX0, CUT + 0.8)):
            w(a, b, top + 0.3, top + 1.15, 0, 0.1, mat(CC, tex="flat"))
            w(a, b + 0.2, top + 1.3, top + 1.7, -0.35, 0.22, tr)
        for (u, v) in ((R + 0.5, CUT + 0.3), (U - 0.5, CUT + 0.3), (U - 0.5, BX0 + 0.5)):
            obelisk(*s.xy(u, v), top + 1.6, 3.0, tr)
        x, y = s.xy(20.0, 6.0)
        roofs.stack(x, y, top + 2.2, h=1.0, w=0.8, color="#b09868", cap="hood", seed=5)
        for c in (19.0, 23.2):                                         # dormers
            q = s.long(CUT - 0.9)
            q(c - 0.75, c + 0.75, top + 0.3, top + 1.6, -1.8, 0, tr)
            q(c - 0.45, c + 0.45, top + 0.6, top + 1.4, 0, 0.05, m_glass(1))
            s.box(c - 0.9, CUT - 3.0, top + 1.6, c + 0.9, CUT - 0.75, top + 1.76, mat("#9c3830", rough=0.6, metal=0.2, tex="metal"))
        downpipe("y" if s.west else "x", CUT + 0.3, R - 0.35, 0.3, main)
    # roof letters over the wings, read across the court
    lm = mat(CC, tex="flat")
    fr = mat(STEEL_D, tex="flat")
    text("ГЛАВНОЕ", R - 0.7, CUT + 0.32, top + 0.45, 1.75, lm, face="y", depth=0.14, width=7.6)
    text("УПРАВЛЕНИЕ", CUT + 0.32, BX1 + 0.6, top + 0.45, 1.75, lm, face="x", depth=0.14, width=8.6)
    for s in SIDES:
        s.box(BX1 + 0.4, CUT + 0.2, top + 0.3, R - 0.4, CUT + 0.3, top + 0.42, fr)
        s.box(BX1 + 0.4, CUT + 0.2, top + 1.2, R - 0.4, CUT + 0.26, top + 1.28, fr)
    # the corner block
    bz = gz + 7 * fh
    prism(0.2, 0, z0, pl)
    prism(0, z0, bz + 3.4, oc)
    for w in (fx(BX1), fy(BX1)):
        for c in bays(BX0 + 0.3, CUT - 0.3, 4):
            for f in (5, 6):
                window(w, c, gz + f * fh + 0.95, 1.2, 1.75, trim=tr)
            window(w, c, bz + 1.1, 1.2, 1.4, trim=tr, sill=False)
        for c in (BX0 + 0.3, 6.2, CUT - 0.32):
            w(c - 0.32, c + 0.32, top, bz, 0, 0.24, tr)
        cornice(w, BX0, CUT + 0.3, bz, tr, out=0.8, teeth=0.8)
        w(BX0, CUT, bz + 2.75, bz + 3.4, 0, 0.1, mat(CC, tex="flat"))
        w(BX0, CUT + 0.2, bz + 3.4, bz + 3.75, -0.3, 0.45, tr)
    rustic(fd, -3.6, 3.6, z0, gz - 0.3, gr, jt)
    fd(-3.6, 3.6, gz - 0.3, gz + 0.15, 0, 0.25, tr)
    for u in (-3.05, 3.05):
        fd(u - 0.42, u + 0.42, gz, bz, 0, 0.3, tr)
        fd(u - 0.52, u + 0.52, bz - 0.6, bz - 0.1, 0, 0.42, tr)
    for f in range(7):
        for u in (-0.95, 0.95):
            window(fd, u, gz + f * fh + 0.95, 1.25, 1.75, trim=tr, key=tr if f == 1 else None)
    cornice(fd, -3.8, 3.8, bz, tr, out=0.8, teeth=0.8)
    fd(-3.5, 3.5, bz + 0.8, bz + 4.6, -1.0, 0.25, tr)                 # the clock's gable over the attic
    fd(-2.6, 2.6, bz + 4.6, bz + 5.4, -1.0, 0.25, tr)
    fd(-3.7, 3.7, bz + 4.45, bz + 4.7, -1.1, 0.4, tr)
    fd(-2.8, 2.8, bz + 5.4, bz + 5.65, -1.1, 0.4, tr)
    clock(0.25, bz + 2.9, 1.35)
    zt = tent(0.35, bz + 3.6, 2.9, -4.6, paint="red", rail=True)
    for p in (corner(-0.4)[1], corner(-0.4)[4]):
        obelisk(p[0], p[1], bz + 3.75, 3.0, tr)
    flag(8.2, 8.2, zt, 7.0, RED, w=2.6, hh=1.7)
    # portal: two storeys high, four columns, a balcony with flags for the great days
    steps(z0, 4, 2.5, 6.0, pl)
    fd(-3.1, 3.1, 0, z0, 0, 2.4, pl)
    for u in (-2.6, -1.45, 1.45, 2.6):
        x, y = on_cut(u, 1.9)
        column(x, y, z0, gz + 0.1, 0.27, tr)
    fd(-3.1, 3.1, gz + 0.1, gz + 0.95, 0, 2.35, tr)
    fd(-3.25, 3.25, gz + 0.95, gz + 1.15, 0, 2.5, tr)
    cut_text("ГЛАВК", 0, 2.35, gz + 0.27, 0.62, mat(GOLD, rough=0.4, metal=0.4, tex="flat"), 3.4, depth=0.06)
    balustrade(fd, -3.1, 3.1, gz + 1.15, tr, h=1.0, d=2.0)
    doors(0.16, z0, 2, h=2.7)
    for u in (-2.05, 2.05):
        banner(fd, u, gz + 2 * fh + 0.3, gz + 5 * fh, ww=0.75)
    return zt


def ministry(z0=1.0, fh=3.4):
    """Huge: a two-storey base of dark granite with a tall portal, storeys behind close stone piers, an attic with a
    balustrade; the corner block rises to twelve storeys, ends in an open colonnade and a set-back with the emblem."""
    gn, gj = mat("#6e5a52", tex="panel"), mat("#3e3430", tex="flat")
    st, tr = mat("#bfa67c", tex="plaster"), mat("#d2c19c", tex="plaster")
    dk, sp = mat("#4c4a46", tex="flat"), mat("#6a665c", tex="metal", metal=0.2)
    gz = z0 + 7.6
    main = gz + 5 * fh
    at = main + 0.8
    top = at + 3.3
    U, R = 30.4, 25.2

    def piers(w, a, b, n, z1, floors, lo=gz):
        """Bays of dark window strips with spandrels between stone piers."""
        q = (b - a) / n
        for i in range(n):
            c = a + q * (i + 0.5)
            w(c - 0.72, c + 0.72, lo + 0.5, z1 - 0.5, 0, 0.05, sp)
            for f in range(floors):
                window(w, c, lo + f * fh + 0.95, 1.3, 2.0, bar="#b8b2a4", d=0.05)
                w(c - 0.35, c + 0.35, lo + f * fh + 0.2, lo + f * fh + 0.62, 0.05, 0.12, dk)
        for i in range(n + 1):
            c = min(max(a + q * i, a + 0.3), b - 0.3)
            w(c - 0.3, c + 0.3, lo + 0.3, z1, 0, 0.45, tr)
            w(c - 0.38, c + 0.38, z1 - 0.7, z1 - 0.3, 0, 0.55, tr)

    def base(w, a, b, n, e=0.0):
        rustic(w, a, b + e * 0.14, z0, gz - 0.5, gn, gj, step=0.95)
        w(a, b + e * 0.4, gz - 0.5, gz + 0.3, 0, 0.4, tr)
        for c in bays(a, b, n):
            window(w, c, z0 + 0.9, 1.4, 2.2, bar="#b8b2a4", d=0.14, trim=gn)
            window(w, c, z0 + 4.0, 1.4, 2.0, bar="#b8b2a4", d=0.14, trim=tr)

    for s in SIDES:
        lw, rl, ew = s.long(CUT), s.long(CUT + 0.9), s.end(U)
        s.box(BX1, BX0 - 0.1, 0, U + 0.25, CUT + 0.25, z0, gn)
        s.box(R - 0.1, CUT, 0, U + 0.25, CUT + 1.15, z0, gn)
        s.box(BX1, BX0, z0, U, CUT, top, st)
        s.box(R, BX0, z0, U, CUT + 0.9, top + fh + 0.6, st)            # the end pavilion is a storey higher
        for w, a, b, n, e in ((lw, BX1, R, 4, 0), (rl, R, U, 2, 1), (ew, BX0, CUT + 0.9, 4, 1)):
            base(w, a, b, n, e)
            piers(w, a, b, n, main, 5)
            cornice(w, a, b + e * 0.7, main, tr, out=0.85, teeth=0.8)
            for c in bays(a, b, n):
                window(w, c, at + 0.8, 1.3, 1.7, trim=tr, bar="#b8b2a4")
            if e:
                w(a, b + 0.3, top - 0.1, top + 0.25, 0, 0.3, tr)
                for c in bays(a, b, n):
                    window(w, c, top + 0.75, 1.3, 1.9, trim=tr, bar="#b8b2a4")
                w(a, b, top + fh - 0.35, top + fh + 0.45, 0, 0.12, mat(CC, tex="flat"))
                cornice(w, a - 0.4 * (w is rl), b + 0.6, top + fh + 0.6, tr, out=0.7, teeth=0.8, back=0.5)
            else:
                w(a, b, top - 0.3, top + 0.1, 0, 0.4, tr)
                balustrade(w, a, b, top + 0.1, tr)
        # roofs: felt between the parapets, the plant of a big house, a hipped iron roof on the pavilion
        s.box(BX1, BX0 + 0.3, top, R, CUT - 0.3, top + 0.1, mat("#67655f", tex="roof"))
        x, y = s.xy(20.4, 5.2)
        vent_unit(x - 1.5, y - 1.5, x + 1.5, y + 1.5, top + 0.1, h=1.5)
        for u, v in ((17.6, 8.4), (23.6, 8.6), (23.6, 3.4)):
            mushroom_vent(*s.xy(u, v), top + 0.1, r=0.42)
        roof_hatch(*s.xy(17.4, 4.0), top + 0.1)
        zp = top + fh + 1.4
        s.roof(R, BX0, U, CUT + 0.9, zp, 1.7, cover="tin", paint="zinc", shape="hip", over=0.2, seed=41, fascia="#8c8478")
        for (u, v) in ((R + 0.1, CUT + 0.8), (U - 0.1, CUT + 0.8), (U - 0.1, BX0 + 0.1)):
            obelisk(*s.xy(u, v), zp, 3.6, tr, r=0.5)
    # slogan in roof letters over the balustrades
    lm, fr = mat(CC, tex="flat"), mat(STEEL_D, tex="flat")
    text("СЛАВА", R - 1.0, CUT + 0.1, top + 1.45, 2.3, lm, face="y", depth=0.16, width=7.2)
    text("ТРУДУ", CUT + 0.1, BX1 + 1.0, top + 1.45, 2.3, lm, face="x", depth=0.16, width=7.2)
    for s in SIDES:
        for z in (1.3, 2.3):
            s.box(BX1 + 0.8, CUT - 0.08, top + z, R - 0.8, CUT + 0.02, top + z + 0.09, fr)
        for u in (17.2, 20.6, 24.0):
            s.box(u - 0.05, CUT - 0.1, top + 0.1, u + 0.05, CUT, top + 3.1, fr)
    # the corner block
    n_up = 10
    bz = gz + n_up * fh
    prism(0.25, 0, z0, gn)
    prism(0, z0, bz, st)
    for w in (fx(BX1), fy(BX1)):
        zlo = gz + 6 * fh
        piers(w, BX0, CUT, 4, bz, n_up - 6, lo=zlo)
        cornice(w, BX0, CUT + 0.35, bz, tr, out=0.9, teeth=0.8)
    base(fd, -3.6, 3.6, 1)
    for u in (-3.05, 3.05):
        fd(u - 0.5, u + 0.5, gz + 0.3, bz, 0, 0.5, tr)
        fd(u - 0.6, u + 0.6, bz - 0.8, bz - 0.3, 0, 0.62, tr)
    piers(fd, -2.55, 2.55, 3, bz, n_up)
    cornice(fd, -3.9, 3.9, bz, tr, out=0.9, teeth=0.8)
    # the crown: a gallery behind columns, then the set-back with the emblem and the state's flag
    zc = bz + 0.8
    hc = 5.0
    prism(-1.7, zc, zc + hc, mat("#8a7c64", tex="plaster"))
    for along, w in (("x", fx(BX1)), ("y", fy(BX1))):
        for c in bays(BX0, CUT, 4):
            w(c - 0.6, c + 0.6, zc + 0.6, zc + hc - 1.0, -1.7, -1.64, m_glass(0))
        for c in [BX0 + 0.5 + i * (CUT - BX0 - 0.9) / 4 for i in range(5)]:
            column(*((BX1 - 0.5, c) if along == "x" else (c, BX1 - 0.5)), zc, zc + hc, 0.34, tr)
        balustrade(w, BX0, CUT, zc, tr, h=0.9, d=-0.2)
    for u in (-3.1, -1.1, 1.1, 3.1):
        x, y = on_cut(u, -0.5)
        column(x, y, zc, zc + hc, 0.34, tr)
    for c in (-2.1, 0, 2.1):
        fd(c - 0.6, c + 0.6, zc + 0.6, zc + hc - 1.0, -1.7, -1.64, m_glass(0))
    balustrade(fd, -3.5, 3.5, zc, tr, h=0.9, d=-0.2)
    prism(0.05, zc + hc, zc + hc + 0.75, mat(CC, tex="flat"))
    prism(0.55, zc + hc + 0.75, zc + hc + 1.1, tr)
    ze = zc + hc + 1.1
    prism(-0.3, ze, ze + 0.12, mat("#67655f", tex="roof"))
    prism(-3.0, ze, ze + 3.6, st)
    for w in (fx(BX1 - 3.0), fy(BX1 - 3.0)):
        for c in bays(BX0 + 3.0, CUT - 1.2, 3):
            window(w, c, ze + 0.9, 1.1, 1.7, trim=tr)
    prism(-2.7, ze + 3.6, ze + 4.0, tr)
    fd(-2.4, 2.4, ze, ze + 4.6, -3.2, -2.6, tr)                       # the emblem's stone panel
    fd(-1.7, 1.7, ze + 4.6, ze + 5.3, -3.2, -2.6, tr)
    emblem(-2.6, ze + 2.7, 1.75)
    for p in corner(-0.5)[1:]:
        obelisk(p[0], p[1], ze + 0.1, 3.4, tr, r=0.5)
    zt = tent(-2.7, ze + 4.0, 1.6, -5.4, paint="zinc", rail=True)
    flag(8.0, 8.0, zt, 7.5, RED, w=3.2, hh=2.0)
    # the portal: granite steps, six-metre columns, the name in gilt letters
    steps(z0, 5, 2.6, 6.4, mat("#8c8478", tex="panel"))
    fd(-3.4, 3.4, 0, z0, 0, 2.5, gn)
    fd(-2.7, 2.7, z0, gz - 0.6, 0.14, 0.2, mat("#3c322e", tex="panel"))
    for u in (-2.85, -1.6, 1.6, 2.85):
        x, y = on_cut(u, 1.9)
        column(x, y, z0, gz - 0.6, 0.36, tr)
    fd(-3.4, 3.4, gz - 0.6, gz + 0.75, 0, 2.45, tr)
    fd(-3.6, 3.6, gz + 0.75, gz + 1.0, 0, 2.7, tr)
    cut_text("МИНИСТЕРСТВО", 0, 2.45, gz - 0.3, 0.85, mat("#b08828", rough=0.4, metal=0.4, tex="flat"), 6.0, depth=0.07)
    balustrade(fd, -3.4, 3.4, gz + 1.0, tr, h=1.0, d=2.1)
    doors(0.2, z0, 3, w=1.1, h=3.2, pitch=1.4)
    fd(-2.1, 2.1, z0 + 4.6, z0 + 5.6, 0.2, 0.26, mat(GOLD, rough=0.5, metal=0.4, tex="flat"))      # a grille over the doors
    for k in range(9):
        c = -2.0 + k * 0.5
        fd(c - 0.09, c + 0.17, z0 + 4.7, z0 + 5.5, 0.26, 0.28, mat("#2c2624", tex="flat"))
    for u in (-3.05, 3.05):
        banner(fd, u, gz + 3 * fh, gz + 6.6 * fh, ww=0.85, d=0.62)
    return zt


# ---------------------------------------------------------------- greenery and the court

def flowerbed(x0, y0, x1, y1, cols=("#b03a30", "#c4483c"), seed=1, edge="#a8a49a"):
    """A kerbed bed: soil, a dense low carpet of flowers (leaf cards, not balls)."""
    from models.treeplace import shrub
    box(x0, y0, 0, x1, y1, 0.22, mat(edge, tex="panel"))
    box(x0 + 0.14, y0 + 0.14, 0.2, x1 - 0.14, y1 - 0.14, 0.26, mat("#4c3e2a", tex="roof"))
    nx, ny = max(1, round((x1 - x0) / 0.8)), max(1, round((y1 - y0) / 0.8))
    for i in range(nx):
        for j in range(ny):
            rim = i in (0, nx - 1) or j in (0, ny - 1)
            shrub(x0 + (i + 0.5) * (x1 - x0) / nx, y0 + (j + 0.5) * (y1 - y0) / ny, 0.2, r=0.48, h=0.55, seed=seed + i * 7 + j,
                  cols=cols if not (rim and nx > 2 and ny > 2) else ("#5a7426", "#4e6a20"))


def hedge(s, u0, u1, v0, v1, seed=1, r=0.52):
    """A kerbed strip with a clipped hedge."""
    from models.treeplace import shrub
    s.box(u0, v0, 0, u1, v1, 0.14, mat("#a8a49a", tex="panel"))
    s.box(u0 + 0.12, v0 + 0.12, 0.1, u1 - 0.12, v1 - 0.12, 0.18, mat("#4c3e2a", tex="roof"))
    for k, c in enumerate(bays(u0 + 0.2, u1 - 0.2, max(1, round((u1 - u0 - 0.4) / (r * 1.35))))):
        shrub(*s.xy(c, (v0 + v1) / 2), 0.1, r=r, h=0.95, seed=seed * 5 + k)


def lamp(x, y, h=3.6):
    """A cast-iron park lamp with two opal globes."""
    dk = mat("#34362f", metal=0.3)
    cyl(x, y, 0, 0.5, 0.2, dk, n=8, r1=0.12)
    cyl(x, y, 0.5, h, 0.07, dk, n=8)
    rod(x + 0.45, y - 0.45, h - 0.25, x - 0.45, y + 0.45, h - 0.25, 0.05, dk)
    for s_ in (-0.45, 0.45):
        kit.ball(x - s_, y + s_, h, 0.24, mat("#e4dfcc", tex="flat"), n=10)
        cyl(x - s_, y + s_, h - 0.26, h - 0.18, 0.14, dk, n=8)


@kind
def hq_building(size=2):
    from models.industry_vehicles import tree
    {2: trust, 3: main_office, 4: ministry}[size]()
    # trees in front of the wings: these two tiles have building sprites, so a crown may stand up here
    for s in SIDES:
        if size == 2:
            plan = ((24.6, 14.6, "birch", 7.0, 3 + s.west), (29.8, 9.0, "lime", 7.5, 2), (30.2, 4.0, "birch", 7.0, 5 + s.west))
        elif size == 3:
            plan = ((19.0, 13.6, "spruce", 5.6, 2), (23.6, 14.0, "lime", 5.6, 3 + s.west))
        else:
            plan = ((18.9, 13.8, "spruce", 6.6, 4), (22.0, 13.8, "spruce", 5.6, 5), (28.0, 14.6, "lime", 6.0, 3 + s.west))
        for u, v, sp, h, sd in plan:
            tree(*s.xy(u, v), sp, h=h, seed=sd)


def court(size):
    """The forecourt: a drive round a planted island, parked cars, lamps, beds along the walls."""
    from models.industry_objects import _volga
    from models.industry_vehicles import put
    from models.treeplace import shrub
    z = 0.006
    drive, kerb, line = mat("#6e6c66", tex="roof"), mat("#b0aca0", tex="panel"), mat("#cac6ba", tex="flat")
    a0, a1, i0, i1 = 17.0, 28.6, 21.4, 25.8
    box(a0, a0, 0, a1, a1, z, drive)
    for s in SIDES:                                                   # the way out to the street on either side
        s.box(a1, i0, 0, 33.0, i1 - 1.0, z, drive)
        s.box(a0 - 0.2, a0 - 0.2, 0, a1 + 0.2, a0, 0.13, kerb)
        s.box(a1, a0, 0, a1 + 0.2, i0, 0.13, kerb)
        s.box(a1, i1 - 1.0, 0, a1 + 0.2, a1 + 0.2, 0.13, kerb)
        for k in range(3):                                            # parking along the walls
            s.box(19.4 + k * 4.5, a0 + 0.1, 0, 19.52 + k * 4.5, a0 + 2.0, z + 0.001, line)
    # the island
    box(i0 - 0.2, i0 - 0.2, 0, i1 + 0.2, i1 + 0.2, 0.16, kerb)
    m = (i0 + i1) / 2
    if size == 4:
        pool, stone = mat("#3f5a64", rough=0.08, tex="flat"), mat("#b8b0a0", tex="plaster")
        box(i0, i0, 0.1, i1, i1, 0.18, mat("#8c8880", tex="panel"))
        cyl(m, m, 0.1, 0.65, 1.95, stone, n=28)
        cyl(m, m, 0.6, 0.67, 1.7, pool, n=28)
        cyl(m, m, 0.6, 1.3, 0.55, stone, n=14, r1=0.3)
        cyl(m, m, 1.3, 1.5, 0.35, stone, n=16, r1=0.95)
        cyl(m, m, 1.5, 1.54, 0.85, pool, n=16)
        w = mat("#d4dce0", rough=0.3, tex="flat")
        for k in range(8):
            a = k * math.pi / 4 + 0.2
            p = (m + math.cos(a) * 0.8, m + math.sin(a) * 0.8)
            q = (m + math.cos(a) * 1.35, m + math.sin(a) * 1.35)
            limb((p[0], p[1], 1.5), (q[0], q[1], 0.66), 0.035, 0.09, w, n=6)
        limb((m, m, 1.5), (m, m, 2.5), 0.09, 0.03, w, n=6)
        for (x, y) in ((i0, i0), (i1 - 1.1, i0), (i0, i1 - 1.1), (i1 - 1.1, i1 - 1.1)):
            flowerbed(x, y, x + 1.1, y + 1.1, seed=int(x * 3 + y))
    elif size == 3:
        flowerbed(i0, i0, i1, i1, seed=5)
        box(m - 0.75, m - 0.75, 0.2, m + 0.75, m + 0.75, 0.6, mat("#8c8880", tex="panel"))
        flag(m, m, 0.6, 4.4, CC, w=1.9, hh=1.2)
    else:
        flowerbed(i0, i0, i1, i1, seed=9)
    # cars parked along the walls: (side, place, colour); the minister's own waits at the steps
    cars = {2: ((0, 1, "#8c3a30"), (1, 0, "#1c1c1c")), 3: ((0, 1, "#c0bcae"), (1, 1, "#3c5a4c")),
            4: ((0, 1, "#d0ccc0"), (1, 1, "#7a2a24"))}[size]
    for side, k, col in cars:
        x, y = SIDES[side].xy(21.75 + k * 4.5, a0 + 1.05)
        put(lambda: _volga(0, 0, colour=col), x, y, 0.0, 90 * side)
    if size > 2:
        put(lambda: _volga(0, 0, colour="#1c1c1c"), 19.0, 19.0, 0.0, 135, scale=1.0 if size == 3 else 1.15)
        for s in SIDES:                                                # clipped hedges towards the street
            for u0, u1 in ((17.2, i0 - 0.6), (i1 - 0.2, 32.2)):
                hedge(s, u0, u1, 30.3, 31.5, seed=int(u0) + s.west)
            hedge(s, 2.0, 15.2, 31.0, 31.8, seed=3 + s.west, r=0.42)
    if size == 2:                                                      # the company's flags beside the island
        for s in SIDES:
            flag(*s.xy(i1 + 1.2, i0 - 0.9), 0, 4.2, CC, w=1.6, hh=1.1)
    # lamps where the drive turns, beds and hedges along the outer edge
    for (x, y) in ((a1 + 0.8, a1 + 0.8), (a1 + 0.8, i0 - 0.6), (i0 - 0.6, a1 + 0.8)):
        lamp(x, y, 3.0 if x == y else 2.4)
    for s in SIDES:
        if size > 2:
            fb = s.xy(18.0, 12.0), s.xy(24.6, 12.9)
            flowerbed(*s.xy(a1 + 0.5, i1 + 0.4), *s.xy(29.9, a1 + 0.2), seed=31 + s.west)
            flowerbed(*fb[0], *fb[1], cols=("#c4483c", "#c89a34"), seed=21 + s.west)
        for k in range(5 if size == 2 else 0):
            shrub(*s.xy(31.2, 17.6 + k * 0.75 + (0.0 if k < 4 else 4.6)), r=0.55, seed=11 + k)

