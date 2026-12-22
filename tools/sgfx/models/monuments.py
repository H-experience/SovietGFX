"""Soviet monuments: Lenin statue, fountain, parks with a bust or a war memorial, the company monument.

build(kind=..., stage=3). Same conventions as bld.py: metres, 16 m tile, (0, 0) the north corner,
only +X / +Y faces and tops visible.
"""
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
    limb((x, y, 0), (x + 0.2, y, h * 0.75), 0.22, 0.1, mat("#e8e4dc"))
    for k in range(4):                                   # black marks on the bark
        z = 1.0 + k * h * 0.15
        box(x - 0.05, y - 0.24, z, x + 0.25, y + 0.24, z + 0.18, mat("#2c2c2c", tex="flat"))
    for (dx, dy, dz, r) in ((0, 0, 0.72, 2.0), (0.8, 0.6, 0.55, 1.5), (-0.6, 0.7, 0.62, 1.4), (0.3, -0.8, 0.5, 1.3)):
        ball(x + dx, y + dy, h * dz, r, mat("#6c9c34"), sz=1.3, n=10)


def spruce(x, y, h=8.0):
    cyl(x, y, 0, 1.2, 0.2, mat("#4c3020"))
    for k in range(4):
        z0 = 0.8 + k * h * 0.2
        cone(x, y, z0, z0 + h * 0.42, 2.0 * (1 - k * 0.2), mat("#2c5444"), n=10)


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
    box(0, 0, 0, 16, 16, 0.1, mat(GRASS))
    for (x0, y0, x1, y1) in paths:
        box(x0, y0, 0.1, x1, y1, 0.14, mat(PATH))


def t34(x, y, z, facing=0.0, green="#4c5c30"):
    """A T-34-85, about 6.5 x 3 m, facing +X turned by `facing`."""
    m = mat(green, rough=0.7)
    ca, sa = math.cos(facing), math.sin(facing)

    def P(fx, fy, fz):
        return (x + fx * ca - fy * sa, y + fx * sa + fy * ca, z + fz)

    def hexa(pts, mm):
        return mesh([P(*p) for p in pts], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6),
                                          (3, 0, 4, 7)], mm, "tank")
    hexa([(-3.0, -1.5, 0.5), (3.0, -1.5, 0.5), (3.0, 1.5, 0.5), (-3.0, 1.5, 0.5),
          (-2.8, -1.4, 1.5), (1.8, -1.4, 1.5), (1.8, 1.4, 1.5), (-2.8, 1.4, 1.5)], m)
    for side in (-1, 1):                                   # tracks and road wheels
        hexa([(-3.0, side * 1.2, 0.0), (3.0, side * 1.2, 0.0), (3.0, side * 1.6, 0.0), (-3.0, side * 1.6, 0.0),
              (-3.2, side * 1.2, 0.9), (3.3, side * 1.2, 0.9), (3.3, side * 1.6, 0.9), (-3.2, side * 1.6, 0.9)],
             mat("#3c3c34", rough=0.8))
        for k in range(5):
            fx = -2.4 + k * 1.2
            limb(P(fx, side * 1.6, 0.45), P(fx, side * 1.7, 0.45), 0.4, 0.4, mat("#3c4428"), n=10, smooth=False)
    ball(*P(-0.2, 0, 1.5), 1.15, m, sx=1.25, sy=1.0, sz=0.55)        # turret
    limb(P(0.9, 0, 1.85), P(4.6, 0, 1.95), 0.09, 0.08, m, n=8)       # gun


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
    """Fountain slot (1455): round granite basin, a column with a gilded star, water jets."""
    cx, cy = 7.5, 7.5
    cyl(cx, cy, 0, 0.6, 4.8, mat(GREY_GRANITE), n=32)
    cyl(cx, cy, 0.6, 0.65, 4.4, mat("#3c6c9c", rough=0.05), n=32)          # water
    cyl(cx, cy, 0.6, 1.2, 1.4, mat(GREY_GRANITE), n=16)
    cyl(cx, cy, 1.2, 4.6, 0.45, mat("#d8d4c8", tex="plaster"), n=12)
    star(cx, cy, 5.5, 0.9, gold(), depth=0.25)
    jet = mat("#a8c8e0", rough=0.1, emit=0.15, tex="flat")
    for i in range(8):
        a = 2 * math.pi * i / 8
        limb((cx + 3.4 * math.cos(a), cy + 3.4 * math.sin(a), 0.65),
             (cx + 1.6 * math.cos(a), cy + 1.6 * math.sin(a), 2.4), 0.025, 0.06, jet, n=6)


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
    cone(8.5, 8.5, 0.6, 1.8, 0.45, mat("#f8a020", emit=3.0, tex="flat"), n=8)
    box(6.0, 6.0, 0.3, 7.0, 10.5, 7.0, mat(GRANITE, rough=0.35))              # stele
    text("1941-1945", 7.0, 6.3, 4.6, 0.8, gold(), face="x", width=3.9, depth=0.06)
    star(7.1, 8.25, 6.0, 0.7, gold(), depth=0.12, face="x")
    box(11.0, 1.0, 0.1, 15.0, 6.5, 1.8, mat("#a8a8a0", tex="panel"))           # T-34 on its plinth
    t34(13.0, 3.75, 1.8, facing=math.radians(90))
    for (x, y) in ((2.0, 2.0), (4.5, 1.5), (1.5, 4.5), (2.0, 11.0), (1.8, 14.0), (7.5, 1.8)):
        spruce(x, y, 7.5)
    flowers(9.5, 6.0, 10.5, 11.0)


def company_statue(stage=3):
    """The company's statue (2632): a worker with a red banner on a plinth in company colour."""
    cx, cy = 8.0, 8.0
    box(cx - 2.0, cy - 2.0, 0, cx + 2.0, cy + 2.0, 0.4, mat(GREY_GRANITE))
    box(cx - 1.4, cy - 1.4, 0.4, cx + 1.4, cy + 1.4, 1.0, mat(GREY_GRANITE))
    box(cx - 0.9, cy - 0.9, 1.0, cx + 0.9, cy + 0.9, 4.0, mat("#a800a8", tex="flat"))   # company colour
    figure(cx, cy, 4.0, 3.6, bronze(), pose="down", facing=math.radians(45))
    rod(cx + 0.3, cy + 0.6, 4.0, cx + 0.3, cy + 0.6, 9.0, 0.05, mat("#d8d8d8", tex="flat"))
    box(cx + 0.25, cy + 0.65, 7.6, cx + 0.35, cy + 2.6, 9.0, mat(RED, tex="flat"))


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


KINDS = dict(honour_board=honour_board, lenin_statue=lenin_statue, fountain=fountain, park_bust=park_bust, war_memorial=war_memorial,
             company_statue=company_statue)


def build(kind, **kw):
    KINDS[kind](**kw)
