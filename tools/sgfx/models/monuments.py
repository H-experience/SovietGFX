"""Soviet monuments: small shared parts (star, flower bed, bench, spruce, the T-34) and the list of which model fills which slot.
The monuments themselves: mon_square.py (fountain, park statue), mon_memorial.py (war memorial, emblem), sculpt_a.py (company statue
and the way to sculpt figures: never build people from tubes and balls).

build(kind=..., stage=3). Same conventions as bld.py: metres, 16 m tile, (0, 0) the north corner,
only +X / +Y faces and tops visible.
"""
import importlib
import math
import kit
from kit import box, cyl, cone, mat, mesh, text, limb, ball, rod

GRANITE = "#6c4038"          # red granite
GREY_GRANITE = "#8c8c88"
RED = "#bc1c1c"
GRASS, PATH = "#4c7c2c", "#b8a47c"


def bronze():
    return mat("#4c4c40", rough=0.45, metal=0.6, tex="metal")


def gold():
    return mat("#d4a420", rough=0.3, metal=0.8, tex="flat")


def star(x, y, z, r, m, depth=0.15, face="xy"):
    """A five-pointed star standing upright, centre at (x, y, z). face: "xy" faces the viewer,
    "x" faces +X (lower left), "y" faces +Y (lower right)."""
    if face == "xy":
        ux, uy, nx, ny = 1 / math.sqrt(2), -1 / math.sqrt(2), 1 / math.sqrt(2), 1 / math.sqrt(2)
    elif face == "x":
        ux, uy, nx, ny = 0, 1, 1, 0
    else:
        ux, uy, nx, ny = -1, 0, 0, 1
    pts = []
    for i in range(10):
        a = math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.42
        pts.append((math.cos(a) * rr, math.sin(a) * rr))
    n = len(pts)
    v = [(x + u * ux + d * nx, y + u * uy + d * ny, z + h) for d in (-depth / 2, depth / 2) for (u, h) in pts]
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(v, faces, m, "star")






def flowers(x0, y0, x1, y1, colour=RED):
    """A raised bed of red flowers."""
    box(x0, y0, 0, x1, y1, 0.35, mat("#9c9c98"))
    box(x0 + 0.15, y0 + 0.15, 0.3, x1 - 0.15, y1 - 0.15, 0.45, mat("#3c6424"))
    nx, ny = max(1, int((x1 - x0) / 0.6)), max(1, int((y1 - y0) / 0.6))
    for i in range(nx):
        for j in range(ny):
            if (i + j) % 2 == 0:
                ball(x0 + (i + 0.5) * (x1 - x0) / nx, y0 + (j + 0.5) * (y1 - y0) / ny, 0.5, 0.2,
                     mat(colour, tex="flat"), n=6)


def birch(x, y, h=9.0):
    from models import treeplace
    treeplace.place(x, y, "birch", h=h, seed=int(x * 7 + y * 3))


def spruce(x, y, h=8.0):
    from models import treeplace
    treeplace.place(x, y, "spruce", h=h, seed=int(x * 5 + y * 11))


def bench(x, y, along="y"):
    w = mat("#7c4c2c", tex="wood")
    if along == "y":
        box(x, y, 0.45, x + 0.5, y + 1.8, 0.55, w)
        box(x - 0.05, y, 0.55, x + 0.05, y + 1.8, 1.0, w)
    else:
        box(x, y, 0.45, x + 1.8, y + 0.5, 0.55, w)
        box(x, y - 0.05, 0.55, x + 1.8, y + 0.05, 1.0, w)






def t34(x, y, z, facing=0.0, green="#4c5c30"):
    """A T-34-85 (the memorial tank): 6.1 m hull, 8.15 m with the gun, 3.0 m wide, 2.7 m high, facing +X
    turned by `facing`; (x, y, z) is the middle of the hull on the plinth top. Sloped glacis and sponsons,
    the big cast 85 mm turret with the long ZiS-S-53 gun, commander's cupola, five big road wheels a side,
    the drive sprocket at the rear and the idler at the front, segmented tracks, fenders, fuel tanks on the
    sponsons, exhaust covers on the rear plate, the hull machine gun in its ball mount."""
    ca, sa = math.cos(facing), math.sin(facing)
    paint = mat(green, rough=0.65)
    paint2 = mat("#56663a", rough=0.75)                 # worn, sun-bleached edges and tops
    dark = mat("#2c2e28", rough=0.8)
    steel = mat("#3c3c38", rough=0.55, metal=0.5)
    rubber = mat("#262624", rough=0.9)

    def P(fx, fy, fz):
        return (x + fx * ca - fy * sa, y + fx * sa + fy * ca, z + fz)

    def limb(p0, p1, r0, r1, mm, n=10, smooth=False):
        """A capped (tapered) cylinder between two world points, with its own basis (kit.limb's track
        quaternion flips for axes along world Y)."""
        d = [p1[i] - p0[i] for i in range(3)]
        L = math.sqrt(sum(c * c for c in d)) or 1.0
        d = [c / L for c in d]
        up = (0, 0, 1) if abs(d[2]) < 0.9 else (1, 0, 0)
        u = [d[1] * up[2] - d[2] * up[1], d[2] * up[0] - d[0] * up[2], d[0] * up[1] - d[1] * up[0]]
        ul = math.sqrt(sum(c * c for c in u))
        u = [c / ul for c in u]
        w = [d[1] * u[2] - d[2] * u[1], d[2] * u[0] - d[0] * u[2], d[0] * u[1] - d[1] * u[0]]
        vs = []
        for p, r in ((p0, r0), (p1, r1)):
            for i in range(n):
                a_ = 2 * math.pi * i / n
                vs.append(tuple(p[k] + r * (math.cos(a_) * u[k] + math.sin(a_) * w[k]) for k in range(3)))
        fs = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + \
             [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        return mesh(vs, fs, mm, "tank")

    def solid(rings, mm, name="tank"):
        """A loft through closed rings of equal length (local points), capped at both ends."""
        n = len(rings[0])
        vs = [P(*p) for r in rings for p in r]
        fs = [tuple(range(n - 1, -1, -1)), tuple(range((len(rings) - 1) * n, len(rings) * n))]
        for k in range(len(rings) - 1):
            for i in range(n):
                fs.append((k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i))
        return mesh(vs, fs, mm, name)

    def prism(profile, fy0, fy1, mm):
        """A side profile (fx, z) extruded across fy0..fy1."""
        return solid([[(px, fy0, pz) for px, pz in profile], [(px, fy1, pz) for px, pz in profile]], mm)

    def wheel(fx, fy0, fy1, fz, r, mm, n=16):
        return limb(P(fx, fy0, fz), P(fx, fy1, fz), r, r, mm, n=n, smooth=False)

    # lower hull between the tracks, upper hull with the 60 deg glacis, sloped sponsons and the rear plate
    prism([(-2.9, 0.42), (2.75, 0.42), (3.05, 0.95), (-3.0, 0.95)], -1.0, 1.0, paint)
    solid([[(-3.0, -1.5, 0.95), (3.05, -1.5, 0.95), (3.05, 1.5, 0.95), (-3.0, 1.5, 0.95)],
           [(-2.55, -1.2, 1.5), (1.85, -1.2, 1.5), (1.85, 1.2, 1.5), (-2.55, 1.2, 1.5)]], paint)
    box_l = lambda a, b, mm: solid([[(a[0], a[1], a[2]), (b[0], a[1], a[2]), (b[0], b[1], a[2]), (a[0], b[1], a[2])],
                                    [(a[0], a[1], b[2]), (b[0], a[1], b[2]), (b[0], b[1], b[2]), (a[0], b[1], b[2])]], mm)
    box_l((-2.5, -1.15, 1.5), (1.8, 1.15, 1.53), paint2)                     # deck plates
    box_l((-2.2, -0.75, 1.53), (-1.0, 0.75, 1.6), paint)                    # engine deck grille
    for k in range(5):
        box_l((-2.1 + k * 0.22, -0.7, 1.6), (-2.0 + k * 0.22, 0.7, 1.62), dark)
    # fenders over the tracks, front and rear mudguards
    for sd in (-1, 1):
        box_l((-3.05, min(sd * 1.0, sd * 1.52), 0.93), (3.1, max(sd * 1.0, sd * 1.52), 0.97), paint2)
    # driver's hatch with its two periscopes, hull machine gun in a ball mount (on the glacis)
    gl = lambda fx: 0.95 + (3.05 - fx) * (0.55 / 1.2)                       # glacis height at fx
    solid([[(2.05, 0.15, gl(2.05) + 0.02), (2.65, 0.15, gl(2.65) + 0.02), (2.65, 0.85, gl(2.65) + 0.02),
            (2.05, 0.85, gl(2.05) + 0.02)],
           [(2.05, 0.15, gl(2.05) + 0.09), (2.65, 0.15, gl(2.65) + 0.09), (2.65, 0.85, gl(2.65) + 0.09),
            (2.05, 0.85, gl(2.05) + 0.09)]], paint2)
    for fy in (0.3, 0.7):
        box_l((2.0, fy - 0.07, gl(2.0)), (2.12, fy + 0.07, gl(2.0) + 0.16), dark)
    ball(*P(2.45, -0.6, gl(2.45) + 0.05), 0.17, paint, n=10)
    limb(P(2.5, -0.6, gl(2.5) + 0.07), P(3.0, -0.6, gl(2.5) + 0.02), 0.035, 0.035, steel, n=6)
    # tow hooks on the nose, track links and spare track on the glacis
    for fy in (-1.1, 1.1):
        box_l((3.0, fy - 0.1, 0.7), (3.15, fy + 0.1, 0.82), steel)
    for k in range(3):
        box_l((1.95 + k * 0.32 - 0.12, -1.18, gl(1.95 + k * 0.32) - 0.02),
              (1.95 + k * 0.32 + 0.12, -0.95, gl(1.95 + k * 0.32) + 0.06), steel)
    # rear: plate with the round transmission hatch and the two armoured exhaust covers
    for fy in (-0.6, 0.6):
        box_l((-3.05, fy - 0.17, 0.62), (-2.85, fy + 0.17, 0.82), dark)
    limb(P(-2.85, 0, 0.75), P(-3.0, 0, 0.75), 0.36, 0.36, paint2, n=14)
    # external fuel tanks on the rear half of the sponsons (T-34-85: three a side, all behind the turret)
    for sd in (-1, 1):
        for fx0, fx1 in ((-2.75, -2.05), (-1.95, -1.25), (-1.15, -0.45)):
            limb(P(fx0, sd * 1.38, 1.22), P(fx1, sd * 1.38, 1.22), 0.19, 0.19, paint, n=10)
            for fx in (fx0 + 0.15, fx1 - 0.15):                         # straps
                limb(P(fx, sd * 1.38, 1.22), P(fx + 0.05, sd * 1.38, 1.22), 0.2, 0.2, dark, n=10)
    # running gear: five big road wheels a side (rubber tyre, dished disc, hub), rear drive sprocket with its
    # rollers, front idler; the track as a loop of links
    # road wheels from the rear: the T-34's tell-tale wider gap between the 2nd and 3rd wheel from the front
    WHEELS = (-2.05, -1.134, -0.216, 1.154, 2.07)
    for sd in (-1, 1):
        o0, o1 = sd * 1.0, sd * 1.5
        for fx in WHEELS:
            wheel(fx, sd * 1.04, sd * 1.46, 0.41, 0.41, rubber)
            wheel(fx, sd * 1.46, sd * 1.5, 0.41, 0.33, paint)
            wheel(fx, sd * 1.5, sd * 1.56, 0.41, 0.12, paint2, n=8)
        wheel(-2.78, sd * 1.06, sd * 1.5, 0.56, 0.34, paint)                       # drive sprocket
        for i in range(6):
            a = 2 * math.pi * i / 6
            wheel(-2.78 + 0.26 * math.cos(a), sd * 1.5, sd * 1.54, 0.56 + 0.26 * math.sin(a), 0.06, steel, n=6)
        wheel(2.8, sd * 1.06, sd * 1.5, 0.52, 0.3, paint)                          # idler
        wheel(2.8, sd * 1.5, sd * 1.54, 0.52, 0.1, paint2, n=8)
        # the track: bottom run, round the idler, the slack top run on the wheels, round the sprocket
        loop = []
        for i in range(9):                                       # front: round the idler
            a = -math.pi / 2 + math.pi * i / 8
            loop.append((2.8 + 0.4 * math.cos(a), 0.52 + 0.47 * math.sin(a)))
        for fx in reversed(WHEELS):
            loop.append((fx + 0.4, 0.86))
            loop.append((fx, 0.84))
        for i in range(9):                                       # rear: round the sprocket
            a = math.pi / 2 + math.pi * i / 8
            loop.append((-2.78 + 0.42 * math.cos(a), 0.56 + 0.52 * math.sin(a)))
        loop.append((-2.05, 0.0))
        loop.append((2.2, 0.0))
        pts = []                                                 # resample into 0.22 m links
        for i in range(len(loop)):
            a, b = loop[i], loop[(i + 1) % len(loop)]
            d = math.hypot(b[0] - a[0], b[1] - a[1])
            n = max(1, int(round(d / 0.22)))
            pts += [(a[0] + (b[0] - a[0]) * j / n, a[1] + (b[1] - a[1]) * j / n) for j in range(n)]
        cx = sum(p[0] for p in pts) / len(pts)
        for i in range(len(pts)):
            a, b = pts[i], pts[(i + 1) % len(pts)]
            # each link a plate 6 cm thick, out from the loop; every other one with a raised grouser
            dx, dz = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dz) or 1.0
            nx, nz = dz / L, -dx / L
            t = 0.07 if i % 2 else 0.05
            q = [(a[0], a[1]), (b[0], b[1]), (b[0] + nx * t, b[1] + nz * t), (a[0] + nx * t, a[1] + nz * t)]
            prism(q, o0, o1, rubber if i % 2 else steel)
    # the cast turret of the T-34-85: wide, low, rounded, with the rear bustle; mantlet and the long gun
    tx = 0.35                                                    # turret ring centre, ahead of the middle

    def ring(z, sx, sy, n=20):
        pts = []
        for i in range(n):
            a = 2 * math.pi * i / n
            c, s_ = math.cos(a), math.sin(a)
            r = 1.0 + (0.12 if c < -0.3 else 0.0) * (-c)         # the bustle at the back
            pts.append((tx + 0.15 + sx * c * r * (1.08 if c < 0 else 1.0), sy * s_ * (abs(s_) ** 0.15), z))
        return pts
    solid([ring(1.53, 1.45, 1.22), ring(1.85, 1.42, 1.18), ring(2.15, 1.25, 1.0), ring(2.35, 1.0, 0.8)], paint)
    solid([ring(2.35, 1.0, 0.8), ring(2.37, 0.9, 0.72)], paint2)
    # mantlet: a rounded block on the turret front, and the ZiS-S-53 with its sleeve and muzzle ring
    limb(P(tx + 1.4, -0.48, 1.98), P(tx + 1.4, 0.48, 1.98), 0.32, 0.32, paint, n=12)
    box_l((tx + 1.15, -0.5, 1.68), (tx + 1.45, 0.5, 2.28), paint)
    limb(P(tx + 1.6, 0, 1.98), P(tx + 2.4, 0, 2.0), 0.14, 0.12, paint, n=10)
    limb(P(tx + 2.4, 0, 2.0), P(5.15, 0, 2.1), 0.1, 0.09, paint, n=10)
    limb(P(5.0, 0, 2.095), P(5.15, 0, 2.1), 0.1, 0.1, paint2, n=10)
    limb(P(5.14, 0, 2.1), P(5.16, 0, 2.1), 0.05, 0.05, dark, n=8)
    limb(P(tx + 1.3, 0.38, 2.12), P(tx + 1.7, 0.38, 2.12), 0.04, 0.04, steel, n=6)  # coaxial MG
    # commander's cupola (rear left) with its periscope ring and hatch, loader's hatch, two vent domes
    cyl(*P(tx - 0.55, 0.42, 0)[:2], z + 2.35, z + 2.62, 0.34, paint, n=14)
    for i in range(5):
        a = 2 * math.pi * i / 5 + 0.3
        px, py, _ = P(tx - 0.55 + 0.34 * math.cos(a), 0.42 + 0.34 * math.sin(a), 0)
        box(px - 0.05, py - 0.05, z + 2.44, px + 0.05, py + 0.05, z + 2.54, dark)
    cyl(*P(tx - 0.55, 0.42, 0)[:2], z + 2.62, z + 2.7, 0.3, paint2, n=14)
    cyl(*P(tx - 0.3, -0.45, 0)[:2], z + 2.35, z + 2.42, 0.28, paint2, n=12)
    for fy in (-0.1, 0.2):
        ball(*P(tx - 1.0, fy, 2.36), 0.13, paint, sz=0.6, n=8)
    # grab rails on the turret side and a red star with the white number (memorial tanks carry them)
    for sd in (-1, 1):
        limb(P(tx - 0.6, sd * 1.12, 2.0), P(tx + 0.6, sd * 1.12, 2.0), 0.025, 0.025, steel, n=4)


# ---- the slots: which model stands where -----------------------------------------------------

def _model(module, func):
    """The model function, loaded when it is needed (those files use the helpers above)."""
    def make(**kw):
        return getattr(importlib.import_module("models." + module), func)(**kw)
    return make


KINDS = dict(honour_board=_model("mon_square", "park_sculpture"),       # 1454, the town's statue slot: the girl with an oar
             fountain=_model("mon_square", "fountain"),                 # 1455
             emblem_stele=_model("mon_memorial", "emblem_stele"),       # 1456
             war_memorial=_model("mon_memorial", "war_memorial"),       # 1457
             company_statue=_model("sculpt_a", "company_statue"))       # 2632


def build(kind, **kw):
    KINDS[kind](**kw)
