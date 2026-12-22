"""Field boundaries (sprites 4090-4125): six kinds x six pieces.

Piece 0/2/4: along the tile's SW edge (W corner -> S corner), the W end level / one step higher /
one step lower than the S end. Piece 1/3/5: along the SE edge (S corner -> E corner), the E end
level / higher / lower. The origin is the tile's north corner at the S corner's height
(clear_cmd.cpp DrawClearLandFence), so these run along x = 16 or y = 16 at a small inset.
kind: hedge, hedge_gate, wire (concrete posts and wire), dryhedge, lilac, wall (concrete slab fence).
"""
import math, random
from kit import mat, box, ball, limb, rod

STEP = 8 / (64 / math.sqrt(2) / 16 * math.cos(math.radians(30)))    # one height step in metres
IN = 0.6                                                              # inset from the tile edge


def _line(piece):
    """Start and end points (x, y, z) of the boundary."""
    dz = {0: 0, 2: STEP, 4: -STEP, 1: 0, 3: STEP, 5: -STEP}[piece]
    if piece % 2 == 0:                       # SW edge: W corner (16, 0) -> S corner (16, 16)
        return (16 - IN, 0.3, dz), (16 - IN, 15.7, 0.0)
    return (15.7, 16 - IN, 0.0), (0.3, 16 - IN, dz)       # SE edge: S -> E


def build(kind="hedge", piece=0, seed=1):
    rnd = random.Random(seed * 7 + piece)
    (x0, y0, z0), (x1, y1, z1) = _line(piece)
    L = math.hypot(x1 - x0, y1 - y0)

    def at(t, h=0.0):
        return x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z0 + (z1 - z0) * t + h

    if kind in ("hedge", "hedge_gate", "dryhedge", "lilac"):
        # kit.grade() halves the saturation: these come out as dull hedge greens
        cols = {"hedge": ("#4a7a18", "#568a1e", "#3e6a14"), "hedge_gate": ("#4a7a18", "#568a1e", "#3e6a14"),
                "dryhedge": ("#7a7a1c", "#8a7a24", "#6a6a18"), "lilac": ("#4a7418", "#7a5a8a", "#5a8020")}[kind]
        ms = [mat(c, tex="roof") for c in cols]
        n = int(L * 5)
        for i in range(n):
            t = (i + rnd.random()) / n
            if kind == "hedge_gate" and 0.42 < t < 0.58:
                continue
            x, y, z = at(t)
            ball(x + rnd.uniform(-0.25, 0.25), y + rnd.uniform(-0.25, 0.25), z + rnd.uniform(0.5, 1.2),
                 rnd.uniform(0.35, 0.6), rnd.choice(ms), sz=rnd.uniform(0.9, 1.3), n=6)
        if kind == "hedge_gate":             # a sagging field gate of steel pipe
            m = mat("#5c5a54", rough=0.5, metal=0.6)
            for t in (0.43, 0.57):
                x, y, z = at(t)
                limb((x, y, z), (x, y, z + 1.4), 0.07, 0.07, m, n=6)
            for h in (0.5, 1.2):
                rod(*at(0.43, h), *at(0.57, h - 0.1), 0.04, m)
            rod(*at(0.43, 0.5), *at(0.57, 1.1), 0.03, m)
        return
    if kind == "wire":                       # concrete posts, sagging wire
        post = mat("#8a8882", tex="panel")
        wire = mat("#4c4a46", rough=0.5, metal=0.7)
        n = int(L / 2.6)
        pts = []
        for i in range(n + 1):
            t = i / n
            x, y, z = at(t)
            lean = rnd.uniform(-0.12, 0.12)
            box(x - 0.1, y - 0.1, z - 0.2, x + 0.1, y + 0.1, z + 1.3, post)
            pts.append((x + lean, y, z))
        for h in (0.5, 0.95):
            for (a, b) in zip(pts, pts[1:]):
                mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2 + h - 0.08)
                rod(a[0], a[1], a[2] + h, *mid, 0.025, wire)
                rod(*mid, b[0], b[1], b[2] + h, 0.025, wire)
        # weeds along the fence line
        ms = [mat(c, tex="roof") for c in ("#5a7a1c", "#7a7a24")]
        for i in range(int(L * 2)):
            x, y, z = at(rnd.random())
            ball(x, y, z + 0.1, rnd.uniform(0.2, 0.35), rnd.choice(ms), sz=0.8, n=6)
        return
    # wall: Soviet prefab concrete fence panels (the diamond-pattern PO-2 kind), weathered
    panel = mat("#8c8a84", tex="panel")
    n = max(1, int(L / 4.0))
    for i in range(n):
        ta, tb = i / n, (i + 1) / n
        xa, ya, za = at(ta)
        xb, yb, zb = at(tb)
        zlo = min(za, zb)
        if piece % 2 == 0:
            box(xa - 0.08, min(ya, yb) + 0.05, zlo - 0.3, xa + 0.08, max(ya, yb) - 0.05, max(za, zb) + 1.8, panel)
            for k in range(3):
                yc = ya + (yb - ya) * (k + 0.5) / 3
                zc = za + (zb - za) * (k + 0.5) / 3
                box(xa + 0.08, yc - 0.35, zc + 0.7, xa + 0.11, yc + 0.35, zc + 1.2, mat("#7c7a74", tex="flat"))
        else:
            box(min(xa, xb) + 0.05, ya - 0.08, zlo - 0.3, max(xa, xb) - 0.05, ya + 0.08, max(za, zb) + 1.8, panel)
            for k in range(3):
                xc = xa + (xb - xa) * (k + 0.5) / 3
                zc = za + (zb - za) * (k + 0.5) / 3
                box(xc - 0.35, ya + 0.08, zc + 0.7, xc + 0.35, ya + 0.11, zc + 1.2, mat("#7c7a74", tex="flat"))
