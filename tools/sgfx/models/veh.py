"""Soviet road vehicles. build(kind=..., load=False).

Every vehicle is centred on the world origin and drives towards +X; render.py rotates it
for the eight directions. All sides are modelled (vehicles turn). Main paint is magenta
(#ff00ff), which palettize.py turns into the owner's company colour.

kinds: zis155 (1950s rounded city bus), liaz677 (1970s bus), ikarus260 (rigid Ikarus),
       zil130 (dump truck; load=True shows a coal heap).
"""
import math
import kit
from kit import box, mat

CC = "#a800a8"          # a darker magenta lands mid-ramp, like OpenGFX's own buses
CREAM, WHITE = "#e4d8a8", "#dcdcdc"
GLASS = "#1c2430"
TRIM = "#303030"
TYRE, CHASSIS = "#141414", "#2c2c2c"
LAMP, TAIL = "#fff8c0", "#c01818"


def rrect(xf, xr, b, rf, rr, n=4):
    """Plan of a rounded rectangle from x=xr (rear) to x=xf (front), half width b."""
    pts = []
    for cx, cy, r, a0 in ((xf - rf, b - rf, rf, 0), (xr + rr, b - rr, rr, 90),
                          (xr + rr, -b + rr, rr, 180), (xf - rf, -b + rf, rf, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def loft(levels, mats, n=4):
    """Stack of rounded-rectangle rings. levels: [(z, xf, xr, b, rf, rr)];
    the band between level i and i+1 gets mats[i], the top cap mats[-1]."""
    verts, faces, fm = [], [], []
    k = None
    for (z, xf, xr, b, rf, rr) in levels:
        ring = rrect(xf, xr, b, rf, rr, n)
        k = len(ring)
        verts += [(x, y, z) for x, y in ring]
    L = len(levels)
    faces.append(tuple(range(k - 1, -1, -1))); fm.append(0)
    for i in range(L - 1):
        for j in range(k):
            a, b2 = i * k + j, i * k + (j + 1) % k
            faces.append((a, b2, b2 + k, a + k)); fm.append(i)
    faces.append(tuple(range((L - 1) * k, L * k))); fm.append(len(mats) - 1)
    ob = kit.mesh(verts, faces, mats[0], "body")
    me = ob.data
    for m in mats[1:]:
        if m.name not in [x.name for x in me.materials]:
            me.materials.append(m)
    names = [x.name for x in me.materials]
    for p, mi in zip(me.polygons, fm):
        p.material_index = names.index(mats[mi].name)
    return ob


def wheel(x, y, r=0.5, w=0.32, n=12):
    """Wheel on axle along Y, centred at (x, y)."""
    v = []
    for yy in (y - w / 2, y + w / 2):
        v += [(x + r * math.cos(2 * math.pi * i / n), yy, r + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    f += [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    kit.mesh(v, f, mat(TYRE), "wheel")


def axle(x, b, r=0.5, dual=False):
    for s in (1, -1):
        wheel(x, s * (b - 0.2), r)
        if dual:
            wheel(x, s * (b - 0.55), r)


def lamps(x, b, z, r=0.13, col=LAMP, emit=2.0):
    for s in (1, -1):
        box(x - 0.05, s * (b - 0.35) - r, z - r, x + 0.06, s * (b - 0.35) + r, z + r, mat(col, emit=emit))


def bumpers(xf, xr, b, z=0.4, h=0.35, m=None):
    m = m or mat(TRIM)
    box(xf - 0.1, -b + 0.05, z, xf + 0.08, b - 0.05, z + h, m)
    box(xr - 0.08, -b + 0.05, z, xr + 0.1, b - 0.05, z + h, m)


def pillars(xs, b, z0, z1, m, t=0.12):
    for x in xs:
        box(x - t, -b - 0.02, z0, x + t, b + 0.02, z1, m)


# ---------------------------------------------------------------- buses

def zis155():
    """ZIS-155 (1949-57): short, bulbous, cream sweep along the side and cream top.
    Heights are exaggerated like OpenTTD's own vehicles."""
    xf, xr, b = 4.4, -4.4, 1.25
    cc, cr, gl, tr = mat(CC, 0.5), mat(CREAM, 0.6), mat(GLASS, 0.3), mat(TRIM)
    levels = [(0.45, xf - 0.25, xr + 0.15, b - 0.05, 1.0, 0.9),
              (0.75, xf, xr, b, 1.15, 1.0),
              (1.30, xf, xr, b, 1.15, 1.0),
              (1.65, xf, xr, b, 1.15, 1.0),
              (1.95, xf - 0.05, xr + 0.05, b, 1.15, 1.0),
              (3.05, xf - 0.35, xr + 0.25, b - 0.06, 1.2, 1.05),
              (3.35, xf - 0.6, xr + 0.5, b - 0.2, 1.1, 1.0),
              (3.55, xf - 1.0, xr + 0.9, b - 0.55, 0.7, 0.45)]
    loft(levels, [cc, cc, tr, cr, gl, cr, cr, cr], n=5)    # cream top, as most ZIS-155s were
    pillars([1.4, -1.4], b - 0.04, 1.95, 3.05, cr, t=0.14)
    axle(2.8, b); axle(-2.5, b)
    bumpers(xf - 0.25, xr + 0.15, b - 0.15, z=0.45, h=0.3)
    lamps(xf - 0.12, b - 0.2, 0.6, r=0.13)


def liaz677():
    """LiAZ-677 (1967-94): slab sides, big windows, a light band below them.
    Light areas never touch the magenta directly: mixed pixels would turn lavender."""
    xf, xr, b = 4.7, -4.7, 1.25
    cc, cr, gl, tr = mat(CC, 0.5), mat(CREAM, 0.6), mat(GLASS, 0.3), mat(TRIM)
    levels = [(0.40, xf - 0.05, xr + 0.05, b, 0.45, 0.4),
              (1.05, xf, xr, b, 0.5, 0.45),
              (1.40, xf, xr, b, 0.5, 0.45),
              (1.80, xf, xr, b, 0.5, 0.45),
              (3.15, xf - 0.05, xr, b - 0.04, 0.5, 0.45),
              (3.40, xf - 0.1, xr + 0.05, b - 0.08, 0.5, 0.45),
              (3.60, xf - 0.3, xr + 0.25, b - 0.3, 0.45, 0.4)]
    loft(levels, [cc, tr, cr, gl, cc, cc, cc], n=4)
    pillars([1.6, -1.5], b - 0.03, 1.8, 3.15, cc, t=0.11)
    axle(2.8, b); axle(-2.4, b, dual=True)
    bumpers(xf, xr, b, z=0.4, h=0.4)
    lamps(xf + 0.06, b, 0.6, r=0.12)


def ikarus260():
    """Ikarus 260 (1971-2002): flat front and sides, huge windows, white top half."""
    xf, xr, b = 4.9, -4.9, 1.25
    cc, wh, gl, tr = mat(CC, 0.5), mat(WHITE, 0.6), mat(GLASS, 0.3), mat(TRIM)
    levels = [(0.40, xf, xr, b, 0.2, 0.2),
              (1.50, xf, xr, b, 0.22, 0.2),
              (3.15, xf, xr, b, 0.22, 0.2),
              (3.45, xf, xr, b, 0.22, 0.2),
              (3.50, xf - 0.05, xr + 0.05, b - 0.05, 0.2, 0.2)]
    loft(levels, [cc, gl, wh, wh, wh], n=3)       # body colour up to the windows, white above
    pillars([1.6, -1.6], b - 0.02, 1.5, 3.15, mat(TRIM), t=0.1)
    axle(3.0, b); axle(-2.2, b, dual=True)
    bumpers(xf, xr, b, z=0.4, h=0.45)
    lamps(xf + 0.06, b + 0.05, 0.62, r=0.12)
    box(-4.4, -0.7, 3.45, -3.0, 0.7, 3.65, mat("#b8b8b8"))                       # roof vent


# ---------------------------------------------------------------- truck

def zil130(load=False):
    """ZIL-130 / MMZ-555 dump truck: rounded bonnet, three-man cab, steel tipper body."""
    b = 1.1
    cc, gl, ch = mat(CC, 0.5), mat(GLASS, 0.3), mat(CHASSIS)
    box(-3.3, -0.5, 0.45, 3.6, 0.5, 0.85, ch)                                 # frame
    # bonnet with the wide grille
    loft([(0.75, 3.7, 2.0, b - 0.1, 0.35, 0.05),
          (1.45, 3.65, 2.0, b - 0.15, 0.35, 0.05),
          (1.75, 3.45, 2.0, b - 0.45, 0.4, 0.05)], [cc, cc, cc], n=3)
    box(3.66, -0.75, 0.85, 3.74, 0.75, 1.35, mat("#3a3a3a"))                 # grille
    box(3.6, -b - 0.05, 0.6, 3.8, b + 0.05, 0.78, mat(TRIM))                # bumper
    for s in (1, -1):                                                        # front wings
        box(2.2, s * b - 0.32 if s > 0 else -b, 0.95, 3.5, b if s > 0 else -b + 0.32, 1.25, cc)
    lamps(3.7, 0.95, 1.05, r=0.13)                                       # in the grille, clear of the paint
    # cab
    loft([(0.85, 2.05, 0.45, b, 0.25, 0.1),
          (1.75, 2.05, 0.45, b, 0.25, 0.1),
          (2.55, 1.85, 0.45, b - 0.05, 0.25, 0.1),
          (2.75, 1.75, 0.5, b - 0.15, 0.3, 0.15)], [cc, gl, cc, cc], n=3)
    box(0.9, -b - 0.02, 1.75, 1.0, b + 0.02, 2.55, cc)                        # door pillar
    # tipper body
    steel, floor = mat("#8c8c84", 0.7), mat("#3c3c38", 0.8)
    x0, x1, z0, z1 = -3.6, 0.25, 1.0, 1.9
    box(x0, -b - 0.05, z0 - 0.2, x1, b + 0.05, z0, ch)
    box(x0, -b, z0, x1, b, z0 + 0.12, floor)
    box(x0, -b, z0, x1, -b + 0.1, z1, steel)
    box(x0, b - 0.1, z0, x1, b, z1, steel)
    box(x0, -b, z0, x0 + 0.1, b, z1, steel)
    box(x1 - 0.1, -b, z0, x1, b, z1 + 0.25, steel)                           # front wall, taller
    box(x1 - 0.1, -b + 0.2, z1 + 0.2, x1 + 0.35, b - 0.2, z1 + 0.3, mat("#4a4a46"))  # cab guard
    for xx in (-2.6, -1.4, -0.2):                                            # side ribs
        for s in (1, -1):
            box(xx - 0.06, s * b - 0.06, z0, xx + 0.06, s * b + 0.06, z1, mat("#5c5c56"))
    if load:
        coal = mat("#0c0c0c", 0.35)          # glossy, so the lit lumps give it some texture
        loft([(z0 + 0.1, x1 - 0.12, x0 + 0.12, b - 0.12, 0.05, 0.05),
              (z1 + 0.05, x1 - 0.12, x0 + 0.12, b - 0.12, 0.05, 0.05),
              (z1 + 0.5, x1 - 0.45, x0 + 0.4, b - 0.4, 0.3, 0.3),
              (z1 + 0.85, x1 - 1.2, x0 + 1.1, b - 0.85, 0.2, 0.2)], [coal] * 4, n=3)
        for (cx, cy, r) in ((-2.4, 0.3, 0.35), (-1.0, -0.35, 0.3), (-1.8, -0.4, 0.28), (-0.6, 0.4, 0.25)):
            kit.cone(cx, cy, z1 + 0.4, z1 + 1.0, r, coal, n=5)
    axle(2.85, b, r=0.5)
    axle(-2.2, b, r=0.5, dual=True)
    lamps(x0 - 0.05, b, 0.75, col=TAIL, emit=0.5)


def build(kind="zis155", load=False):
    if kind == "zil130":
        zil130(load)
    else:
        {"zis155": zis155, "liaz677": liaz677, "ikarus260": ikarus260}[kind]()
