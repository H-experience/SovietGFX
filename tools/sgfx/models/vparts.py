"""Shared parts for the Soviet road vehicles (buses in veh.py, lorries in trucks.py).

Vehicles are built in metres, driving towards +X, centred on the origin, ground at z = 0.
Both sides are modelled (vehicles turn); the right-hand side (-Y) carries the doors and is
the one seen in the E view. Magenta (CC) becomes the owner's company colour.
At 1x a metre is about 3 px, at 4x about 12 px: details under 0.1 m vanish even at 4x.
"""
import math
import kit
from kit import box, mat

CC = "#a800a8"          # a darker magenta lands mid-ramp, like OpenGFX's own vehicles
CREAM, WHITE = "#e4d8a8", "#dcdcdc"
GLASS = "#1c2430"
TRIM = "#303030"
RUBBER = "#1a1a1a"
TYRE, CHASSIS = "#161616", "#2c2c2c"
LAMP, TAIL, AMBER = "#fff8c0", "#c01818", "#e89020"
CHROME = "#c8c8c0"
RIM = "#8c8c84"
STEEL = "#8c8c84"


def m_cc():
    return mat(CC, 0.5)


VEH_GLASS = ("#1c2430", "#222c3a", "#2a3646", "#1a2026", "#34445a", "#26303c")
_pane_n = [0]


def m_glass(k=None):
    """Vehicle glass: dark blue-greys, a different one for each pane in turn (kit's building
    glass has curtains and lit rooms, wrong for a bus). Deterministic, so renders repeat."""
    if k is None:
        _pane_n[0] += 1
        k = (_pane_n[0] * 7) % len(VEH_GLASS)
    return mat(VEH_GLASS[k % len(VEH_GLASS)], 0.75, tex="flat")   # matte: a glossy screen mirrors the magenta bonnet


def m_trim():
    return mat(TRIM, 0.6, tex="flat")


def m_chrome():
    return mat(CHROME, 0.3, 0.6, tex="flat")


# ---------------------------------------------------------------- primitives

def acyl(axis, c, a0, a1, r, m, n=12, r1=None, name="cyl"):
    """Cylinder along axis 'x', 'y' or 'z' from a0 to a1; c = centre in the other two axes
    (in order: x-axis -> (y, z), y-axis -> (x, z), z-axis -> (x, y)). r1: radius at a1."""
    r1 = r if r1 is None else r1
    v = []
    for a, rr in ((a0, r), (a1, r1)):
        for i in range(n):
            t = 2 * math.pi * (i + 0.5) / n
            u, w = c[0] + rr * math.cos(t), c[1] + rr * math.sin(t)
            v.append({"x": (a, u, w), "y": (u, a, w), "z": (u, w, a)}[axis])
    f = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    f += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return kit.mesh(v, f, m, name)


def prism(axis, pts, a0, a1, m, name="prism"):
    """Polygon pts extruded along axis from a0 to a1. axis 'y': pts are (x, z) (side profiles);
    axis 'x': pts are (y, z) (cross sections); axis 'z': pts are (x, y) (plans)."""
    n = len(pts)
    v = []
    for a in (a0, a1):
        for p, q in pts:
            v.append({"x": (a, p, q), "y": (p, a, q), "z": (p, q, a)}[axis])
    f = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    f += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return kit.mesh(v, f, m, name)


def arc(cx, cz, r, a0, a1, n=8):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cz + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def both(fn):
    """Call fn(s) for the left (s = 1) and right (s = -1) side."""
    for s in (1, -1):
        fn(s)


def yspan(s, y0, y1):
    """(lo, hi) of the y range from y0 to y1 mirrored to side s (y0, y1 >= 0)."""
    a, b = s * y0, s * y1
    return min(a, b), max(a, b)


def sbox(x0, x1, s, y0, y1, z0, z1, m):
    """box on side s between |y| = y0 and |y| = y1."""
    lo, hi = yspan(s, y0, y1)
    return box(x0, lo, z0, x1, hi, z1, m)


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


# ---------------------------------------------------------------- running gear

def wheel(x, y, s, r=0.5, w=0.3, rim=RIM, hub=True, studs=True):
    """Tyre centred at (x, y) on axle along Y; s = side, the rim faces outwards."""
    acyl("y", (x, r), y - w / 2, y + w / 2, r, mat(TYRE, 0.85), n=16, name="tyre")
    acyl("y", (x, r), y - w / 2 + 0.03, y + w / 2 - 0.03, r * 1.02, mat("#222222", 0.9), n=16, name="tread")
    if not hub:
        return
    yo = y + s * w / 2
    acyl("y", (x, r), yo - s * 0.02, yo + s * 0.005, r * 0.66, mat("#0e0e0e", 0.8, tex="flat"))  # rim well
    acyl("y", (x, r), yo - s * 0.04, yo - s * 0.0, r * 0.58, mat(rim, 0.45, 0.4, tex="metal"))
    acyl("y", (x, r), yo - s * 0.0, yo + s * 0.04, r * 0.24, mat("#4a4a46", 0.5, 0.3, tex="flat"))  # hub
    if studs:
        for i in range(6):
            a = 2 * math.pi * i / 6
            acyl("y", (x + 0.36 * r * math.cos(a), r + 0.36 * r * math.sin(a)), yo - s * 0.01, yo + s * 0.025,
                 0.035, mat("#2a2a28", tex="flat"), n=5)


def axle(x, b, r=0.5, w=0.3, dual=False, rim=RIM):
    """Wheels whose outer faces sit at |y| = b."""
    for s in (1, -1):
        wheel(x, s * (b - w / 2), s, r, w, rim)
        if dual:
            wheel(x, s * (b - w * 1.5 - 0.04), s, r, w, rim, hub=False)


def arch(x, r, s, y, m=None, gap=0.1, low=None, n=10):
    """Dark wheel-arch plate on a flat side at |y| = y (just proud of the body), around a wheel
    at x of radius r. low: height the plate's legs reach down to."""
    m = m or mat("#101010", 0.9, tex="flat")
    R = r + gap
    low = r * 0.55 if low is None else low
    pts = [(x + R, low)] + arc(x, r, R, 0, 180, n) + [(x - R, low)]
    lo, hi = yspan(s, y, y + 0.015)
    prism("y", pts, lo, hi, m, "arch")


def arch_rim(x, r, s, y, m, gap=0.1, t=0.08, low=None, n=10):
    """A raised lip around the arch (a fender edge), in body colour or chrome."""
    R = r + gap
    low = r * 0.55 if low is None else low
    outer = [(x + R + t, low)] + arc(x, r, R + t, 0, 180, n) + [(x - R - t, low)]
    inner = [(x - R, low)] + arc(x, r, R, 180, 0, n) + [(x + R, low)]
    lo, hi = yspan(s, y, y + 0.035)
    prism("y", outer + inner, lo, hi, m, "lip")


# ---------------------------------------------------------------- lamps and fittings

def headlamp(x, y, z, r=0.12, rim=True, d=0.06):
    """Round headlight facing +X at (x, y, z): chrome ring, glowing lens."""
    if rim:
        acyl("x", (y, z), x - 0.02, x + d * 0.6, r * 1.3, m_chrome(), n=12)
    acyl("x", (y, z), x, x + d, r, mat(LAMP, 0.2, emit=2.0, tex="flat"), n=12)


def rect_lamp(x, y, z, hw, hh, col=LAMP, emit=2.0, d=0.05, face=1):
    """Rectangular lamp on a face looking towards face*X."""
    x0, x1 = (x, x + d) if face > 0 else (x - d, x)
    box(x0, y - hw, z - hh, x1, y + hw, z + hh, mat(col, 0.3, emit=emit, tex="flat"))


def tail_lamps(x, b, z, hw=0.1, hh=0.1, inset=0.25, amber=True):
    """Rear lamp clusters at x (rear face, facing -X), red with an amber blinker above."""
    for s in (1, -1):
        y = s * (b - inset)
        rect_lamp(x, y, z, hw, hh, TAIL, 0.6, face=-1)
        if amber:
            rect_lamp(x, y, z + hh * 2 + 0.05, hw, hh * 0.7, AMBER, 0.6, face=-1)


def mirror(x, s, y, z, arm=0.35, h=0.35, w=0.18, drop=0.0):
    """Wing mirror on side s: a thin arm from (x, y, z) outwards, mirror head at its end."""
    yo = y + arm
    sbox(x - 0.03, x + 0.03, s, y, yo, z - 0.03, z + 0.03, mat(RUBBER, tex="flat"))
    sbox(x - 0.05, x + 0.05, s, yo - 0.02, yo + w * 0.5, z - h - drop, z - drop, mat(RUBBER, 0.5, tex="flat"))


def plate(x, z, hw=0.25, hh=0.07, face=1):
    """Number plate on the front (face=1) or rear (face=-1)."""
    x0, x1 = (x, x + 0.02) if face > 0 else (x - 0.02, x)
    box(x0, -hw, z - hh, x1, hw, z + hh, mat("#e8e8e0", 0.6, tex="flat"))


def pane(x0, x1, z0, z1, s, y, vent=False, frame=0.0):
    """Side window glass on side s at |y| = y (its own object, so each pane catches the light
    differently). vent: the small top-hinged fortochka bar across the top quarter."""
    sbox(x0, x1, s, y, y + 0.02, z0, z1, m_glass())
    if vent:
        zz = z1 - (z1 - z0) * 0.3
        sbox(x0, x1, s, y + 0.02, y + 0.035, zz - 0.03, zz + 0.03, m_trim())
    if frame:
        m = m_trim()
        for a, b2 in ((x0 - frame, x0), (x1, x1 + frame)):
            sbox(a, b2, s, y, y + 0.03, z0 - frame, z1 + frame, m)
        for za, zb in ((z0 - frame, z0), (z1, z1 + frame)):
            sbox(x0, x1, s, y, y + 0.03, za, zb, m)


def outline(x0, x1, z0, z1, s, y, t=0.035, m=None):
    """A thin dark rectangle outline on a side: door shut lines, hatches."""
    m = m or mat("#141414", tex="flat")
    sbox(x0, x0 + t, s, y, y + 0.012, z0, z1, m)
    sbox(x1 - t, x1, s, y, y + 0.012, z0, z1, m)
    sbox(x0, x1, s, y, y + 0.012, z0, z0 + t, m)
    sbox(x0, x1, s, y, y + 0.012, z1 - t, z1, m)


def handle(x, s, y, z):
    sbox(x - 0.09, x + 0.09, s, y, y + 0.035, z - 0.025, z + 0.025, m_chrome())


def louvres(x0, x1, z0, z1, s, y, n=5, m=None):
    """Horizontal slats on a side (engine vents)."""
    m = m or mat("#181818", tex="flat")
    for i in range(n):
        zz = z0 + (z1 - z0) * (i + 0.5) / n
        sbox(x0, x1, s, y, y + 0.015, zz - 0.025, zz + 0.025, m)


def grille_x(x, y0, y1, z0, z1, bars, vertical=False, m_frame=None, m_bar=None, m_back=None, d=0.04):
    """Grille on a face looking +X: dark back, frame, bars (horizontal or vertical)."""
    m_back = m_back or mat("#121212", 0.8, tex="flat")
    m_bar = m_bar or m_chrome()
    box(x, y0, z0, x + d * 0.5, y1, z1, m_back)
    if m_frame:
        t = 0.05
        for (a0, a1, b0, b1) in ((y0 - t, y0, z0 - t, z1 + t), (y1, y1 + t, z0 - t, z1 + t),
                                 (y0, y1, z0 - t, z0), (y0, y1, z1, z1 + t)):
            box(x, a0, b0, x + d, a1, b1, m_frame)
    for i in range(bars):
        if vertical:
            yy = y0 + (y1 - y0) * (i + 0.5) / bars
            box(x, yy - 0.025, z0, x + d, yy + 0.025, z1, m_bar)
        else:
            zz = z0 + (z1 - z0) * (i + 0.5) / bars
            box(x, y0, zz - 0.022, x + d, y1, zz + 0.022, m_bar)
