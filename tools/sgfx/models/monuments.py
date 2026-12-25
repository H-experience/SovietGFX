"""Soviet monuments: Lenin statue, fountain, parks with a bust or a war memorial, the company monument.

build(kind=..., stage=3). Same conventions as bld.py: metres, 16 m tile, (0, 0) the north corner,
only +X / +Y faces and tops visible.
"""
import math
import kit
from kit import box, cyl, cone, mat, mesh, text, limb, ball, rod
from models import mon_square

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


def figure(x, y, z, h, m, pose="lenin", facing=0.0):
    """A standing man in a long coat, h metres tall, facing +X turned by `facing` radians
    (positive turns towards +Y). pose "lenin": right arm stretched forward and up."""
    s = h / 1.8
    ca, sa = math.cos(facing), math.sin(facing)

    def P(fx, fy, fz):            # forward, left, up -> world
        return (x + fx * ca - fy * sa, y + fx * sa + fy * ca, z + fz)
    for side, fwd in ((1, 0.12), (-1, -0.06)):          # legs with a stride, shoes
        limb(P(fwd * s, side * 0.11 * s, 0.05 * s), P(0.0, side * 0.1 * s, 0.9 * s), 0.075 * s, 0.1 * s, m)
        ball(*P(fwd * s + 0.06 * s, side * 0.11 * s, 0.05 * s), 0.08 * s, m, sx=1.5, sz=0.6)
    limb(P(0.02 * s, 0, 0.32 * s), P(0, 0, 1.35 * s), 0.31 * s, 0.2 * s, m, n=14)      # coat
    limb(P(0, 0, 0.95 * s), P(0, 0, 1.48 * s), 0.21 * s, 0.24 * s, m, n=14)            # chest
    ball(*P(0, 0, 1.47 * s), 0.235 * s, m, sz=0.45)                                     # shoulders
    limb(P(0, 0, 1.5 * s), P(0, 0, 1.6 * s), 0.07 * s, 0.07 * s, m)                    # neck
    ball(*P(0.01 * s, 0, 1.69 * s), 0.11 * s, m, sz=1.12)                               # head
    ball(*P(0.06 * s, 0, 1.63 * s), 0.07 * s, m, sx=0.8, sz=0.8)                        # beard
    if pose == "lenin":
        sh, el, ha = P(0.02 * s, -0.24 * s, 1.43 * s), P(0.3 * s, -0.34 * s, 1.55 * s), P(0.62 * s, -0.42 * s, 1.78 * s)
        limb(sh, el, 0.07 * s, 0.065 * s, m)
        limb(el, ha, 0.065 * s, 0.05 * s, m)
        ball(*ha, 0.06 * s, m)
        sh2, el2, ha2 = P(0, 0.24 * s, 1.43 * s), P(0.05 * s, 0.3 * s, 1.1 * s), P(0.2 * s, 0.12 * s, 1.2 * s)
        limb(sh2, el2, 0.07 * s, 0.065 * s, m)
        limb(el2, ha2, 0.065 * s, 0.05 * s, m)
        ball(*ha2, 0.07 * s, m, sz=0.6)                                                 # the cap
    else:
        for side in (1, -1):
            limb(P(0, side * 0.24 * s, 1.43 * s), P(0.04 * s, side * 0.3 * s, 0.85 * s), 0.07 * s, 0.05 * s, m)


def bust(x, y, z, h, m):
    """Head and shoulders, h metres tall."""
    s = h / 0.8
    ball(x, y, z + 0.18 * s, 0.32 * s, m, sx=0.75, sz=0.55)
    limb((x, y, z), (x, y, z + 0.35 * s), 0.25 * s, 0.3 * s, m, n=14)
    limb((x, y, z + 0.4 * s), (x, y, z + 0.5 * s), 0.08 * s, 0.08 * s, m)
    ball(x + 0.01 * s, y, z + 0.6 * s, 0.14 * s, m, sz=1.15)
    ball(x + 0.08 * s, y, z + 0.53 * s, 0.08 * s, m, sx=0.8, sz=0.8)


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


def lamp(x, y, h=4.5):
    cyl(x, y, 0, h, 0.08, mat("#3c3c3c", rough=0.5, metal=0.6))
    ball(x, y, h + 0.15, 0.25, mat("#f0ecd0", emit=0.6, tex="flat"), n=8)


def park_ground(paths):
    if kit.LOT:                  # lawn and paths: lots_spec.py
        return
    box(0, 0, 0, 16, 16, 0.1, mat(GRASS))
    for (x0, y0, x1, y1) in paths:
        box(x0, y0, 0.1, x1, y1, 0.14, mat(PATH))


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


# ---- the slots ---------------------------------------------------------------------------

def lenin_statue(stage=3):
    """Statue slot (1454): Lenin on a red granite pedestal, steps and flower beds."""
    cx, cy = 7.5, 8.0
    g = mat(GRANITE, rough=0.35)
    box(cx - 2.6, cy - 2.6, 0, cx + 2.6, cy + 2.6, 0.3, mat(GREY_GRANITE))
    box(cx - 2.0, cy - 2.0, 0.3, cx + 2.0, cy + 2.0, 0.6, mat(GREY_GRANITE))
    box(cx - 1.25, cy - 1.25, 0.6, cx + 1.25, cy + 1.25, 3.8, g)
    box(cx - 1.4, cy - 1.4, 3.8, cx + 1.4, cy + 1.4, 4.1, g)
    text("ЛЕНИН", cx + 1.25, cy - 0.95, 2.4, 0.7, gold(), face="x", width=1.9, depth=0.06)
    figure(cx + 0.1, cy, 4.1, 4.6, bronze(), pose="lenin", facing=math.radians(20))
    flowers(cx + 2.9, cy - 2.6, cx + 4.1, cy + 2.6)
    flowers(cx - 2.6, cy + 2.9, cx + 2.6, cy + 4.1)


def fountain(stage=3):
    """Fountain slot (1455): a round granite basin with a low bowl in the middle, one water cone rising from
    it and falling back, a ring of small jets; benches and flower beds round the paving."""
    cx, cy = 7.5, 7.5
    box(0.6, 0.6, 0, 15.0, 15.0, 0.03, mat("#8c8a84", tex="panel"))
    cyl(cx, cy, 0.03, 0.6, 4.8, mat(GREY_GRANITE), n=32)
    water = mat("#2c4450", rough=0.05, metal=0.2)                           # dark blue-grey water, glossy
    cyl(cx, cy, 0.6, 0.65, 4.4, water, n=32)
    cyl(cx, cy, 0.6, 1.3, 0.5, mat(GREY_GRANITE), n=12)
    cyl(cx, cy, 1.3, 1.5, 1.5, mat(GREY_GRANITE), n=20)                    # bowl
    cyl(cx, cy, 1.5, 1.53, 1.35, water, n=20)
    foam = mat("#e8eef0", rough=0.6, tex="flat")
    jet = mat("#8ca4b0", rough=0.1, tex="flat")                            # thin falling water, grey-blue
    limb((cx, cy, 1.5), (cx, cy, 4.4), 0.22, 0.05, foam, n=10)             # the main jet: white spout
    for i in range(8):                                                     # water falling back in strands
        a = 2 * math.pi * (i + 0.5) / 8
        limb((cx, cy, 4.3), (cx + 1.1 * math.cos(a), cy + 1.1 * math.sin(a), 1.55), 0.05, 0.08, jet, n=6)
    cyl(cx, cy, 1.53, 1.58, 0.9, foam, n=16)                              # foam where it lands
    for i in range(10):
        a = 2 * math.pi * i / 10
        bx, by = cx + 3.6 * math.cos(a), cy + 3.6 * math.sin(a)
        limb((bx, by, 0.65), (cx + 3.1 * math.cos(a), cy + 3.1 * math.sin(a), 1.5), 0.04, 0.03, jet, n=6)
        cyl(cx + 2.95 * math.cos(a), cy + 2.95 * math.sin(a), 0.65, 0.68, 0.35, foam, n=8)   # foam rings
    flowers(12.8, 2.0, 14.6, 5.0)
    flowers(2.0, 12.8, 5.0, 14.6)
    bench(13.6, 9.0)
    bench(9.0, 13.6, along="x")


def park_bust(stage=3):
    """Outer-suburb park (1456): birches, paths, benches, a Lenin bust."""
    park_ground([(7.0, 0.5, 9.0, 15.5), (0.5, 7.0, 15.5, 9.0)])
    box(6.6, 6.6, 0.1, 9.4, 9.4, 0.4, mat(GREY_GRANITE))
    box(7.3, 7.3, 0.4, 8.7, 8.7, 2.2, mat(GRANITE, rough=0.35))
    bust(8.0, 8.0, 2.2, 1.3, bronze())
    flowers(10.0, 10.0, 12.0, 12.0)
    for (x, y) in ((2.5, 2.5), (11.5, 2.0), (2.0, 11.5), (2.0, 5.0), (5.0, 1.8), (14.0, 2.2), (1.8, 14.0)):
        birch(x, y, 8.5 + (x * 7 + y * 3) % 3)
    bench(10.0, 3.0)
    bench(3.0, 10.0, along="x")
    lamp(9.6, 9.6)


def war_memorial(stage=3):
    """Inner-suburb park (1457): WWII memorial with an eternal flame, a stele and a T-34 on a plinth."""
    park_ground([(0.5, 6.5, 15.5, 9.5)])
    box(5.0, 5.0, 0.1, 11.0, 11.0, 0.3, mat(GREY_GRANITE))
    cyl(8.5, 8.5, 0.3, 0.6, 1.0, bronze(), n=10)                              # eternal flame
    kit.glow(cone(8.5, 8.5, 0.6, 1.8, 0.45, mat("#f8a020", emit=3.0, tex="flat"), n=8), "fire", 1.15, wave=2.0)
    box(6.0, 6.0, 0.3, 7.0, 10.5, 7.0, mat(GRANITE, rough=0.35))              # stele
    text("1941-1945", 7.0, 6.3, 4.6, 0.8, gold(), face="x", width=3.9, depth=0.06)
    star(7.1, 8.25, 6.0, 0.7, gold(), depth=0.12, face="x")
    # T-34-85 on a granite plinth with a bronze plaque, the gun pointing along the avenue (+Y)
    gg = mat("#6c6c68", rough=0.4, tex="panel")
    box(10.5, 0.6, 0.1, 14.5, 7.0, 0.4, gg)
    box(10.7, 0.8, 0.4, 14.3, 6.8, 1.9, mat("#7c7a74", rough=0.35, tex="panel"))
    box(10.6, 0.7, 1.9, 14.4, 6.9, 2.05, gg)
    box(14.3, 2.3, 0.75, 14.34, 5.3, 1.6, bronze())                           # plaque
    text("ГЕРОЯМ-ТАНКИСТАМ", 14.35, 2.5, 1.25, 0.28, gold(), face="x", width=2.6, depth=0.03)
    text("1941-1945", 14.35, 3.2, 0.88, 0.26, gold(), face="x", width=1.2, depth=0.03)
    t34(12.5, 3.85, 2.05, facing=math.radians(90))
    for (x, y) in ((2.0, 2.0), (4.5, 1.5), (1.5, 4.5), (2.0, 11.0), (1.8, 14.0), (7.5, 1.8)):
        spruce(x, y, 7.5)
    flowers(9.5, 6.0, 10.5, 11.0)


def _hero(P, s, m, woman=False, raise_side=-1):
    """One figure of a worker-and-kolkhoz-woman group in the local frame P(forward, left, up), s = scale
    (1 = 1.8 m). Striding forward; the arm on raise_side (-1 right, +1 left) is raised high with the tool."""
    # legs: a long stride
    limb(P(0.42 * s, 0.1 * s, 0.05 * s), P(0.08 * s, 0.1 * s, 0.9 * s), 0.08 * s, 0.11 * s, m)
    limb(P(-0.48 * s, -0.1 * s, 0.08 * s), P(-0.05 * s, -0.1 * s, 0.92 * s), 0.08 * s, 0.11 * s, m)
    ball(*P(0.5 * s, 0.1 * s, 0.05 * s), 0.09 * s, m, sx=1.6, sz=0.6)
    ball(*P(-0.52 * s, -0.1 * s, 0.07 * s), 0.09 * s, m, sx=1.6, sz=0.6)
    if woman:                                       # a skirt blown back by the wind
        limb(P(0.0, 0, 0.98 * s), P(-0.12 * s, 0, 0.42 * s), 0.2 * s, 0.36 * s, m, n=14)
    limb(P(0.0, 0, 0.9 * s), P(0.08 * s, 0, 1.45 * s), 0.16 * s, 0.2 * s, m, n=14)          # torso, leaning in
    ball(*P(0.08 * s, 0, 1.45 * s), 0.21 * s, m, sx=0.7, sz=0.4)                           # shoulders
    limb(P(0.09 * s, 0, 1.48 * s), P(0.1 * s, 0, 1.6 * s), 0.07 * s, 0.07 * s, m)
    ball(*P(0.12 * s, 0, 1.68 * s), 0.095 * s, m, sz=1.15)                                 # head, chin up
    if woman:
        ball(*P(0.06 * s, 0, 1.74 * s), 0.12 * s, m, sx=1.2, sz=0.7)                       # kerchief / hair
    r = raise_side
    sh = P(0.08 * s, r * 0.24 * s, 1.43 * s)                                               # raised arm
    el = P(0.22 * s, r * 0.3 * s, 1.78 * s)
    ha = P(0.36 * s, r * 0.18 * s, 2.15 * s)
    limb(sh, el, 0.075 * s, 0.065 * s, m)
    limb(el, ha, 0.065 * s, 0.05 * s, m)
    ball(*ha, 0.065 * s, m)
    sh2 = P(0.04 * s, -r * 0.24 * s, 1.43 * s)                                             # the other arm back
    el2 = P(-0.22 * s, -r * 0.34 * s, 1.15 * s)
    ha2 = P(-0.48 * s, -r * 0.36 * s, 1.0 * s)
    limb(sh2, el2, 0.075 * s, 0.065 * s, m)
    limb(el2, ha2, 0.065 * s, 0.05 * s, m)
    ball(*ha2, 0.06 * s, m)
    return ha


def company_statue(stage=3):
    """The company's monument (2632): a worker and a kolkhoz woman striding forward, hammer and sickle raised
    high, a scarf in company colour streaming behind them; a stepped red granite pedestal with company-colour
    reliefs and a gilded star; a small paved square with flower beds, spruces, benches and lamps."""
    import bpy
    from mathutils import Matrix
    cx, cy = 8.0, 8.0
    # the square
    box(0.4, 0.4, 0, 15.6, 15.6, 0.04, mat("#8c8a84", tex="panel"))
    jm = mat("#74726c", tex="flat")
    for k in range(1, 8):
        c = k * 2.0
        box(c - 0.03, 0.4, 0.04, c + 0.03, 15.6, 0.042, jm)
        box(0.4, c - 0.03, 0.04, 15.6, c + 0.03, 0.042, jm)
    for (x0, y0, x1, y1) in ((0.4, 0.4, 15.6, 0.6), (0.4, 15.4, 15.6, 15.6), (0.4, 0.6, 0.6, 15.4), (15.4, 0.6, 15.6, 15.4)):
        box(x0, y0, 0, x1, y1, 0.18, mat(GREY_GRANITE, rough=0.5))                         # granite kerb
    flowers(12.6, 3.4, 14.6, 6.6)
    flowers(3.4, 12.6, 6.6, 14.6)
    flowers(11.2, 11.2, 13.4, 13.4)
    spruce(1.8, 12.4, 8.0)
    spruce(12.4, 1.8, 8.0)
    spruce(1.6, 15.0, 6.0)
    bench(13.6, 8.6)
    bench(8.6, 13.6, along="x")
    for (lx, ly) in ((14.6, 2.0), (2.0, 14.6), (14.6, 14.6)):
        lamp(lx, ly, 4.0)
    # stepped pedestal
    g, rg = mat(GREY_GRANITE, rough=0.4), mat(GRANITE, rough=0.35)
    box(cx - 3.0, cy - 3.0, 0.04, cx + 3.0, cy + 3.0, 0.4, g)
    box(cx - 2.4, cy - 2.4, 0.4, cx + 2.4, cy + 2.4, 0.76, g)
    box(cx - 1.9, cy - 1.9, 0.76, cx + 1.9, cy + 1.9, 1.1, g)
    box(cx - 1.4, cy - 1.4, 1.1, cx + 1.4, cy + 1.4, 5.2, rg)
    box(cx - 1.6, cy - 1.6, 5.2, cx + 1.6, cy + 1.6, 5.55, rg)
    box(cx - 1.55, cy - 1.55, 0.95, cx + 1.55, cy + 1.55, 1.25, rg)
    cc = mat("#a800a8", tex="flat")                                                          # company colour reliefs
    box(cx + 1.4, cy - 1.0, 1.7, cx + 1.48, cy + 1.0, 4.6, cc)
    box(cx - 1.0, cy + 1.4, 1.7, cx + 1.0, cy + 1.48, 4.6, cc)
    star(cx + 1.52, cy, 3.9, 0.55, gold(), depth=0.08, face="x")
    star(cx, cy + 1.52, 3.9, 0.55, gold(), depth=0.08, face="y")
    for face, (x, y) in (("x", (cx + 1.5, cy - 0.85)), ("y", (cx + 0.85, cy + 1.5))):       # gilded band
        text("СЛАВА ТРУДУ", x, y, 2.2, 0.36, gold(), face=face, width=1.7, depth=0.04)
    # the group, built in a local frame facing +X, then turned towards the viewer
    before = set(bpy.data.objects)
    m = mat("#b0b4b0", rough=0.3, metal=0.85, tex="metal")                                 # stainless steel
    s = 3.6
    hand_w = _hero(lambda f, l, u: (f, l + 0.36 * s, u), s, m, woman=False, raise_side=-1)
    hand_k = _hero(lambda f, l, u: (f - 0.05 * s, l - 0.36 * s, u), s, m, woman=True, raise_side=1)
    hx, hy, hz = hand_w
    limb((hx - 0.35 * s, hy, hz + 0.05 * s), (hx + 0.3 * s, hy - 0.05 * s, hz + 0.55 * s), 0.035 * s, 0.035 * s, m)
    box(hx + 0.18 * s, hy - 0.12 * s, hz + 0.42 * s, hx + 0.42 * s, hy + 0.02 * s, hz + 0.7 * s, m)   # hammer head
    kx, ky, kz = hand_k
    for i in range(7):                                                                       # the sickle's blade
        a0, a1 = math.radians(200 - i * 30), math.radians(200 - (i + 1) * 30)
        r = 0.34 * s
        limb((kx + 0.05 * s + r * math.cos(a0), ky, kz + 0.45 * s + r * math.sin(a0)),
             (kx + 0.05 * s + r * math.cos(a1), ky, kz + 0.45 * s + r * math.sin(a1)),
             0.045 * s * (1 - i / 9), 0.045 * s * (1 - (i + 1) / 9), m, n=6)
    limb((kx, ky, kz), (kx - 0.12 * s, ky, kz + 0.25 * s), 0.03 * s, 0.03 * s, m, n=6)
    # the scarf: a band in company colour flying back from the woman's neck over both figures
    pts = [(0.1, -0.35, 1.5), (-0.4, -0.2, 1.62), (-0.9, 0.0, 1.85), (-1.35, 0.25, 1.95), (-1.8, 0.45, 2.15),
           (-2.2, 0.6, 2.1)]
    verts, faces = [], []
    for i, (f, l, u) in enumerate(pts):
        w = 0.32 - 0.03 * i
        wave = 0.08 * math.sin(i * 1.7)
        verts += [(f * s, l * s, (u - w / 2 + wave) * s), (f * s, l * s, (u + w / 2 + wave) * s)]
        if i:
            k = 2 * i
            faces.append((k - 2, k, k + 1, k - 1))
    kit.mesh(verts, faces, mat("#a800a8", tex="flat"), "scarf")
    verts2 = [(v[0], v[1] + 0.03, v[2]) for v in verts]
    kit.mesh(verts2, [tuple(reversed(f)) for f in faces], mat("#a800a8", tex="flat"), "scarf")
    new = [o for o in bpy.data.objects if o not in before]
    T = Matrix.Translation((cx, cy, 5.55)) @ Matrix.Rotation(math.radians(15), 4, "Z")
    for o in new:
        o.matrix_world = T @ o.matrix_world


def honour_board(stage=3):
    """Statue slot (1454): a small square with the Board of Honour (portraits of the best workers
    under a red banner and a star), flower beds and benches. Built often, so no Lenin here."""
    box(4.5, 4.0, 0, 11.0, 12.5, 0.15, mat(GREY_GRANITE))
    g = mat("#9c9c98", tex="panel")
    x = 7.0
    for yy in (4.6, 11.4):                                              # posts
        box(x - 0.2, yy - 0.2, 0.15, x + 0.2, yy + 0.2, 3.4, g)
    box(x - 0.15, 4.6, 0.9, x + 0.15, 11.4, 3.0, mat("#c8c4b8", tex="plaster"))         # the board
    box(x - 0.2, 4.4, 3.0, x + 0.25, 11.6, 3.7, mat(RED, tex="flat"))                    # banner
    text("ДОСКА ПОЧЁТА", x + 0.25, 4.8, 3.12, 0.6, mat("#f4ecd8", tex="flat"), face="x", width=6.4, depth=0.04)
    for i in range(6):                                                  # portraits
        for j in range(2):
            yy, zz = 5.2 + i * 1.0, 1.3 + j * 0.85
            box(x + 0.15, yy, zz, x + 0.2, yy + 0.6, zz + 0.65, mat("#e8e4dc", tex="flat"))
            box(x + 0.2, yy + 0.12, zz + 0.1, x + 0.24, yy + 0.48, zz + 0.5, mat("#5c5850", tex="flat"))
    star(x + 0.1, 8.0, 4.4, 0.55, gold(), depth=0.12, face="x")
    flowers(8.6, 4.5, 9.8, 11.5)
    bench(10.3, 5.5)
    bench(10.3, 9.0)
    lamp(9.0, 12.2)


<<<<<<< HEAD
KINDS = dict(honour_board=mon_square.park_sculpture, lenin_statue=lenin_statue, fountain=mon_square.fountain, park_bust=park_bust, war_memorial=war_memorial,
             company_statue=company_statue)
=======
KINDS = dict(honour_board=honour_board, lenin_statue=lenin_statue, fountain=fountain, park_bust=park_bust, war_memorial=war_memorial,
             company_statue=lambda **kw: __import__("models.sculpt_a", fromlist=["x"]).company_statue(**kw))
>>>>>>> stat-statA


def build(kind, **kw):
    KINDS[kind](**kw)


# ---- the emblem stele (replaces the little birch park, 1456) --------------------------------------

def _arc(cx, cz, r, a0, a1, n):
    import math
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / (n - 1))),
             cz + r * math.sin(math.radians(a0 + (a1 - a0) * i / (n - 1)))) for i in range(n)]


def _polyline(pts, w, r0, r1, m):
    """Round bar along points (u, v) at depth w in the stele's local frame (u across, w out, v up)."""
    n = len(pts)
    for i in range(n - 1):
        ra = r0 + (r1 - r0) * i / max(1, n - 1)
        rb = r0 + (r1 - r0) * (i + 1) / max(1, n - 1)
        limb((pts[i][0], w, pts[i][1]), (pts[i + 1][0], w, pts[i + 1][1]), ra, rb, m, n=6)


def state_emblem(cz, w, metal, field):
    """The state emblem in relief, built in the local frame: u = x (across), w = y (out of the face), v = z (up).
    cz is the height of the globe's centre, w the face it stands on."""
    import math
    # recessed round field behind the emblem
    limb((0, w - 0.02, cz + 0.1), (0, w + 0.04, cz + 0.1), 1.75, 1.75, field, n=40, smooth=False)
    limb((0, w + 0.03, cz + 0.1), (0, w + 0.07, cz + 0.1), 1.82, 1.82, metal, n=40, smooth=False)
    limb((0, w + 0.03, cz + 0.1), (0, w + 0.08, cz + 0.1), 1.70, 1.70, field, n=40, smooth=False)
    # the globe: a shallow dome with parallels and meridians
    gw = w + 0.08
    ball(0, gw, cz, 0.78, metal, sx=1.0, sy=0.28, sz=1.0, n=24)
    for k in (-0.5, 0.0, 0.5):                                   # parallels
        rr = 0.78 * math.sqrt(1 - k * k)
        pts = [(-rr + 2 * rr * i / 12, cz + k * 0.78) for i in range(13)]
        _polyline(pts, gw + 0.2 * math.sqrt(max(0.0, 1 - k * k)), 0.025, 0.025, metal)
    for s in (0.35, 0.7):                                        # meridians (ellipses)
        pts = [(s * 0.78 * math.cos(math.radians(a)), cz + 0.78 * math.sin(math.radians(a))) for a in range(-90, 91, 15)]
        _polyline(pts, gw + 0.16, 0.025, 0.025, metal)
        _polyline([(-u, v) for u, v in pts], gw + 0.16, 0.025, 0.025, metal)
    _polyline([(0, cz - 0.78), (0, cz + 0.78)], gw + 0.2, 0.025, 0.025, metal)
    # hammer and sickle over the globe
    hw = gw + 0.3
    _polyline([(-0.55, cz - 0.6), (0.36, cz + 0.48)], hw, 0.08, 0.075, metal)          # hammer handle
    limb((0.16, hw, cz + 0.7), (0.6, hw, cz + 0.24), 0.16, 0.16, metal, n=6)           # hammer head
    sick = _arc(0.02, cz + 0.05, 0.58, 205, -45, 16)                                    # sickle blade
    _polyline(sick, hw + 0.03, 0.14, 0.04, metal)
    _polyline([sick[0], (sick[0][0] - 0.2, sick[0][1] - 0.32)], hw + 0.02, 0.06, 0.06, metal)   # sickle grip
    # the rising sun under the globe
    for i in range(9):
        a = math.radians(200 + i * 17.5)
        _polyline([(0.95 * math.cos(a), cz - 0.95 + 0.6 * math.sin(a) * 0.4),
                   (1.25 * math.cos(a), cz - 0.95 + 0.8 * math.sin(a) * 0.4)], w + 0.1, 0.03, 0.015, metal)
    # wheat wreaths: ears along two arcs, ribbon bands across them
    for side in (-1, 1):
        arc = _arc(0, cz - 0.15, 1.3, -95, 70, 13)
        for i, (u, v) in enumerate(arc):
            u = u * side
            a = math.radians(-95 + 170 * i / 14 + 90)                # tangent direction
            du, dv = math.cos(a) * side, math.sin(a)
            for off in (-0.17, 0.0, 0.17):                            # three ears side by side
                pu, pv = u + off * math.cos(a - math.pi / 2) * side, v + off * math.sin(a - math.pi / 2)
                limb((pu, w + 0.1, pv), (pu + du * 0.5, w + 0.16, pv + dv * 0.5), 0.12, 0.035, metal, n=8)
        for v0 in (cz - 1.15, cz - 0.55, cz + 0.05, cz + 0.6):       # ribbon bands
            ang = math.asin(max(-1.0, min(1.0, (v0 - (cz - 0.15)) / 1.38)))
            u0 = 1.38 * math.cos(ang) * side
            box(min(u0 - 0.38 * side, u0 + 0.38 * side), w + 0.12, v0 - 0.09, max(u0 - 0.38 * side, u0 + 0.38 * side),
                w + 0.32, v0 + 0.09, metal)
    # ribbon knot at the bottom and the star on top
    limb((-0.5, w + 0.2, cz - 1.6), (0.5, w + 0.2, cz - 1.6), 0.13, 0.13, metal, n=6)
    limb((0, w + 0.22, cz - 1.6), (0, w + 0.22, cz - 1.95), 0.09, 0.05, metal, n=6)
    star(0, w + 0.12, cz + 1.4, 0.34, metal, depth=0.1, face="y")


def emblem_stele(stage=3):
    """A granite stele with the state emblem in relief on a two-step plinth, a trodden earth circle in the
    meadow, carnations at its foot, two birches behind. Built in a local frame, turned to face the viewer."""
    import bpy, math
    from mathutils import Matrix
    # (no grass of our own: the house table draws the landscape's grass tile under this sprite)
    for k, (x, y, r) in enumerate(((9.0, 9.0, 5.0), (9.6, 8.8, 4.0), (8.6, 9.8, 3.8))):   # trodden earth
        cyl(x, y, 0.0, 0.03 + 0.012 * k, r, mat(("#6e4a26", "#7a5430", "#644222")[k], tex="roof"), n=32)
    for i in range(14):                                               # pebbles on the trodden earth
        a = i * 1.7
        ball(9.0 + (2.0 + i % 4 * 0.6) * math.cos(a), 9.0 + (2.0 + i % 4 * 0.6) * math.sin(a), 0.06, 0.12,
             mat("#8c8478"), sz=0.5, n=6)
    for i in range(26):                                               # grass tufts on the earth's edge
        a = i * 0.9 + 0.3
        rr = 4.7 + 0.5 * math.sin(i * 2.3)
        cyl(9.0 + rr * math.cos(a), 9.0 + rr * math.sin(a), 0.0, 0.18, 0.3, mat("#56702c"), n=6)
    from models import treeplace
    treeplace.place(1.6, 1.8, "birch", h=10.0, seed=3)
    treeplace.place(1.2, 4.8, "birch", h=8.5, seed=8)
    before = set(bpy.data.objects)
    gran = mat("#4a5260", rough=0.3, tex="plain")
    step = mat("#5c6470", rough=0.5, tex="plain")
    field = mat("#404856", rough=0.35, tex="flat")
    metal = mat("#b4b8b4", rough=0.3, metal=0.85, tex="metal")
    box(-3.2, -1.5, 0.0, 3.2, 1.5, 0.45, step)                        # plinth
    box(-2.7, -1.05, 0.45, 2.7, 1.05, 1.1, step)
    box(-2.2, -0.4, 1.1, 2.2, 0.4, 5.6, gran)                         # the stele
    box(-2.25, -0.45, 5.6, 2.25, 0.45, 5.75, gran)
    state_emblem(3.45, 0.4, metal, field)
    for k, u in enumerate((-1.4, -0.9, 1.1)):                          # carnations laid on the step
        for j in range(5):
            limb((u + 0.05 * j, 0.7, 0.47), (u + 0.12 * j - 0.2, 1.2, 0.5), 0.03, 0.03, mat("#3c6424", tex="flat"), n=4)
            ball(u + 0.12 * j - 0.2, 1.22, 0.52, 0.09, mat("#b81c1c", tex="flat"), n=6)
    new = [o for o in bpy.data.objects if o not in before]
    m = Matrix.Translation((8.2, 8.2, 0.04)) @ Matrix.Rotation(math.radians(-45), 4, "Z") @ Matrix.Scale(1.2, 4)
    for o in new:
        o.matrix_world = m @ o.matrix_world


from models import mon_memorial            # the parks 1456 and 1457 (the functions above are the 1.3 versions)

KINDS.update(emblem_stele=mon_memorial.emblem_stele, war_memorial=mon_memorial.war_memorial)
