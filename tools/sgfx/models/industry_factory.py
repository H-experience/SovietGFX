"""Machine-building factory (OpenTTD gfx 39-42 temperate, 121-124 sub-tropical; the same sprites): a 2 x 2 unit that every layout
puts down two or three times, side by side or one behind another. So nothing in it is a landmark:

(0, 0), (0, 1)   the assembly hall along y, edge to edge, so units in a row join into one hall; glazed north lights, and on
                 (0, 1) the gable with its windows, gate and the shop's name (hidden where the next hall continues)
(1, 0)           the front office in its garden, the low compressor house between it and the hall
(1, 1)           the goods yard, a ground sprite: finished tractors in rows, crates, a lorry. Nothing here may be taller than its
                 own diamond, the hall behind is drawn later
"""
import math
from kit import box, cyl, mat, rod, limb, mesh, text
from models.industry import (kind, gkind, beam, gate, sign, _rand, G0, G1, CONC, CONC_D, RAW, RUST, RUST_D, WHITE, YELLOW)

X0, X1, Y0, Y1, H = 1.2, 14.2, -0.3, 31.6, 9.6            # the hall
BAY = 16.0 / 3                                             # three bays to a tile
RISE = 3.1                                                 # of a sawtooth
WALL, PIER, PLINTH = "#b9ae98", "#a29c8e", "#8a5242"       # silicate brick, precast frame, red brick foot
OCHRE, TRIM = "#d0ae6c", "#e4dcc8"
OX0, OY0, OX1, OY1, OZ, FH = 19.6, 1.6, 29.4, 9.8, 0.9, 3.0   # the office, two and a half storeys


def _tooth(k, glass=True):
    """One north light: the felt slope rises towards +Y and ends in a glazed face that looks at the camera."""
    ya, yf = k * BAY + 0.12, k * BAY + BAY - 0.75
    zb, zt = H + 0.25, H + 0.25 + RISE
    xa, xb = X0 + 0.3, X1 - 0.1
    felt = mat("#6a675f", tex="roof")
    side = mat(PIER, tex="panel")
    if not glass:                                          # construction: the steel triangles and purlins
        st = mat("#7c4c3c", rough=0.6, metal=0.2, tex="metal")
        for x in (xa, (xa + xb) / 2, xb):
            limb((x, ya, zb), (x, yf, zt), 0.13, 0.13, st, n=4, smooth=False)
            limb((x, yf, zt), (x, yf + 0.4, zb), 0.13, 0.13, st, n=4, smooth=False)
            limb((x, ya, zb), (x, yf + 0.4, zb), 0.13, 0.13, st, n=4, smooth=False)
            limb((x, (ya + yf) / 2, (zb + zt) / 2), (x, yf + 0.3, zb), 0.08, 0.08, st, n=4, smooth=False)
        for t in (0.0, 0.33, 0.66, 1.0):
            y, z = ya + (yf - ya) * t, zb + (zt - zb) * t
            rod(xa, y, z, xb, y, z, 0.08, st)
        return
    mesh([(xa, ya, zb), (xb, ya, zb), (xb, yf, zt), (xa, yf, zt)], [(0, 1, 2, 3)], felt, "saw")
    mesh([(xb, ya, zb), (xb, yf + 0.4, zb), (xb, yf, zt)], [(0, 1, 2)], side, "sawend")
    mesh([(xa, ya, zb), (xa, yf, zt), (xa, yf + 0.4, zb)], [(0, 1, 2)], side, "sawend")

    def on(z):
        return yf + (zt - z) * 0.4 / RISE
    mesh([(xa, on(zb), zb), (xb, on(zb), zb), (xb, on(zt), zt), (xa, on(zt), zt)], [(3, 2, 1, 0)], side, "sawwall")
    z0, z1, n = zb + 0.55, zt - 0.2, 10
    fm = mat("#d2cec0", tex="flat")
    tones = ("#8499a2", "#7c929c", "#8ca0a6")
    for i in range(n):
        ua, ub = xa + 0.2 + (xb - xa - 0.4) * i / n, xa + 0.2 + (xb - xa - 0.4) * (i + 1) / n
        c = tones[(i * 5 + k * 3) % 7 % 3]
        mesh([(ua, on(z0) + 0.03, z0), (ub, on(z0) + 0.03, z0), (ub, on(z1) + 0.03, z1), (ua, on(z1) + 0.03, z1)], [(3, 2, 1, 0)],
             mat(c, rough=0.15, metal=0.2, tex="flat"), "pane")
    for i in range(n + 1):
        u = xa + 0.2 + (xb - xa - 0.4) * i / n
        rod(u, on(z0) + 0.06, z0, u, on(z1) + 0.06, z1, 0.05, fm)
    for z in (z0, (z0 + z1) / 2, z1):
        rod(xa + 0.2, on(z) + 0.06, z, xb - 0.2, on(z) + 0.06, z, 0.05, fm)
    box(xa - 0.1, yf - 0.16, zt - 0.03, xb + 0.1, yf + 0.18, zt + 0.12, mat("#8c8a82", metal=0.3, tex="metal"))
    for j in range(1, 4):                                  # joints of the felt, across the slope
        x = xa + (xb - xa) * j / 4
        rod(x, ya, zb + 0.02, x, yf, zt + 0.02, 0.05, mat("#55524b", tex="flat"))
    x, t = ((4.6, 0.45), (10.4, 0.55), (7.4, 0.4))[k % 3]
    y, z = ya + (yf - ya) * t, zb + (zt - zb) * t
    al = mat("#96958c", rough=0.5, metal=0.4, tex="metal")
    box(x - 0.5, y - 0.5, z - 0.4, x + 0.5, y + 0.5, z + 0.5, mat("#75726a", tex="panel"))
    cyl(x, y, z + 0.5, z + 1.1, 0.34, al, n=12)
    cyl(x, y, z + 1.1, z + 1.24, 0.6, al, n=14)
    cyl(x, y, z + 1.24, z + 1.5, 0.6, al, n=14, r1=0.1)


def hall():
    from models.industry_detail import glazing, downpipe, door
    wall, pier = mat(WALL, tex="brick"), mat(PIER, tex="panel")
    box(X0, Y0, 0, X1, Y1, 1.5, mat(PLINTH, tex="brick"))
    box(X0, Y0, 1.5, X1, Y1, H, wall)
    box(X1, Y0, 1.5, X1 + 0.12, Y1, 1.68, pier)
    for k in range(6):                                     # +X: a tall steel window in every bay, the crane beam across it
        u = k * BAY
        a, b = u + 0.75, min(u + BAY - 0.75, Y1 - 0.75)
        if k == 4:                                         # the gate to the goods yard
            glazing("x", X0, Y0, X1, Y1, 6.4, 2.0, a, b, pitch=0.95, rows=2)
            gate("x", X1, 0, (a + b) / 2, 0, 3.6, 4.6, m=mat("#4f6a66", rough=0.6, metal=0.3, tex="metal"))
            box(X1, a - 0.2, 5.0, X1 + 1.5, b + 0.2, 5.22, mat("#7c7a72", metal=0.3, tex="metal"))
            for y in (a, b):
                rod(X1 + 1.4, y, 5.2, X1, y, 6.2, 0.06, mat(RUST_D, tex="metal"))
        else:
            glazing("x", X0, Y0, X1, Y1, 2.2, 3.2, a, b, pitch=0.95, rows=3)
            glazing("x", X0, Y0, X1, Y1, 6.4, 2.0, a, b, pitch=0.95, rows=2)
    for k in range(7):
        u = k * BAY
        box(X1, max(Y0, u - 0.42), 0, X1 + 0.34, min(Y1, u + 0.42), H - 0.1, pier)
    box(X0 - 0.1, Y0, H - 0.5, X1 + 0.42, Y1, H + 0.25, mat(CONC, tex="panel"))
    for u in (0.7, 16.7):
        downpipe("x", X1, u, 0.2, H - 0.5)
    for k in range(6):
        _tooth(k)
    # the gable
    w = (X1 - X0) / 3
    for i in range(4):
        x = X0 + i * w
        box(max(X0, x - 0.42), Y1, 0, min(X1 + 0.34, x + 0.42), Y1 + 0.2, H - 0.1, pier)
    box(X0, Y1, H - 0.5, X1 + 0.42, Y1 + 0.24, H + 0.25, mat(CONC, tex="panel"))
    for i in range(3):
        a, b = X0 + i * w + 0.7, X0 + (i + 1) * w - 0.7
        glazing("y", X0, Y0, X1, Y1, 6.3, 2.2, a, b, pitch=0.95, rows=2)
        if i == 1:
            gate("y", 0, Y1, (a + b) / 2, 0, b - a + 0.3, 4.2, m=mat("#4f6a66", rough=0.6, metal=0.3, tex="metal"))
        else:
            glazing("y", X0, Y0, X1, Y1, 2.0, 2.2, a, b, pitch=0.95, rows=2)
    sign("СБОРОЧНЫЙ ЦЕХ", "y", 0, Y1 + 0.21, X0 + 1.0, X1 - 1.0, 4.65, h=1.2, bg="#3d5c74", fg="#eeeade")


def office():
    """The works office, a plastered house of the fifties with a hipped iron roof, and its garden towards the street."""
    from models.industry_detail import window_row, downpipe, door, mushroom_vent
    from models.roofs import roof, stack
    from models.treeplace import place, shrub
    pl, tr = mat(OCHRE, tex="plaster"), mat(TRIM, tex="plaster")
    top = OZ + 3 * FH
    box(OX0 - 0.12, OY0 - 0.12, 0, OX1 + 0.12, OY1 + 0.12, OZ, mat("#8c867a", tex="panel"))
    box(OX0, OY0, OZ, OX1, OY1, top, pl)
    box(OX0 - 0.08, OY0 - 0.08, OZ + FH - 0.22, OX1 + 0.1, OY1 + 0.1, OZ + FH + 0.02, tr)
    box(OX0 - 0.3, OY0 - 0.3, top - 0.12, OX1 + 0.32, OY1 + 0.32, top + 0.28, tr)
    for (a, b) in ((OX1, OY1), (OX1, OY0), (OX0, OY1)):    # corner strips
        box(a - 0.45, b - 0.45, OZ, a + 0.07, b + 0.07, top, tr)
    for f in range(3):
        z = OZ + f * FH + 0.8
        window_row("y", OX1, OY1, z, OX0 + 0.6, OX1 - 0.6, 5, w=1.05, h=1.6, frame="#ece6d6")
        for s in ((OY0 + 0.5, 4.3), (7.1, OY1 - 0.5)) if f == 0 else ((OY0 + 0.5, OY1 - 0.5),):
            window_row("x", OX1, OY1, z, s[0], s[1], 1 if f == 0 else 4, w=1.05, h=1.6, frame="#ece6d6")
    # the entrance: steps, two pillars, a little balcony
    c = (OY0 + OY1) / 2
    for k in range(3):
        box(OX1, c - 1.7, 0, OX1 + 1.9 - 0.3 * k, c + 1.7, OZ * (k + 1) / 3, mat("#94908a", tex="panel"))
    door("x", OX1, c, z=OZ, w=1.5, h=2.2, colour="#6a4426", canopy=False, lamp=False)
    for s in (-1.35, 1.35):
        cyl(OX1 + 1.15, c + s, OZ, OZ + 2.75, 0.17, tr, n=12)
    box(OX1, c - 1.7, OZ + 2.7, OX1 + 1.45, c + 1.7, OZ + 3.0, tr)
    rm = mat("#3c3a36", tex="flat")
    rod(OX1 + 1.38, c - 1.65, OZ + 3.9, OX1 + 1.38, c + 1.65, OZ + 3.9, 0.045, rm)
    for k in range(9):
        y = c - 1.65 + 3.3 * k / 8
        rod(OX1 + 1.38, y, OZ + 3.0, OX1 + 1.38, y, OZ + 3.9, 0.03, rm)
    sign("ЗАВОДОУПРАВЛЕНИЕ", "x", OX1, 0, OY0 + 0.5, OY1 - 0.5, OZ + 2 * FH - 0.52, h=0.62, bg="#6a2c24", fg="#e8dcb4")
    r = roof(OX0, OY0, OX1, OY1, top + 0.28, 2.5, cover="tin", shape="hip", along="x", over=0.4, seed=3, paint="red", gutter=True)
    for (x, y) in ((22.4, 4.4), (26.6, 6.6)):
        stack(x, y, r.z_at(x, y), h=1.4)
    # compressor house between hall and office
    ax0, ax1, ay0, ay1, h = X1, OX0, 2.4, 9.0, 4.6
    box(ax0, ay0, 0, ax1, ay1, h, mat("#935a48", tex="brick"))
    box(ax0, ay0 - 0.1, h, ax1, ay1 + 0.15, h + 0.3, mat(CONC_D, tex="panel"))
    box(ax0 + 0.2, ay0 + 0.1, h + 0.3, ax1 - 0.1, ay1 - 0.1, h + 0.34, mat("#66635b", tex="roof"))
    window_row("y", 0, ay1, 1.4, ax0 + 0.7, ax1 - 1.6, 2, w=1.1, h=1.7, frame="#5c5e5a")
    door("y", ay1, ax1 - 0.9, w=1.0, h=2.2, colour="#4f6a66")
    from models.industry_detail import horizontal_tank
    mushroom_vent(17.6, 4.2, h + 0.3, r=0.42)
    # garden: hedge, two trees, the board of honour
    g = mat("#5f6e35", tex="roof")
    box(19.4, 10.9, 0, 30.4, 15.2, 0.12, g)
    kerb = mat("#a8a69c", tex="panel")
    for q in ((19.2, 10.7, 30.6, 10.9), (19.2, 15.2, 30.6, 15.4), (30.4, 10.9, 30.6, 15.2), (19.2, 10.9, 19.4, 15.2)):
        box(q[0], q[1], 0, q[2], q[3], 0.18, kerb)
    place(21.6, 13.4, "lime", h=6.6, seed=4)
    place(26.0, 13.8, "lime", h=4.6, seed=9)
    for k in range(5):
        shrub(29.6, 11.5 + 0.8 * k, 0.1, r=0.55, seed=k, h=0.9)
    for x in (23.0, 24.6):
        box(x - 0.05, 11.45, 0.1, x + 0.05, 11.55, 2.0, rm)
    box(22.4, 11.42, 0.9, 25.2, 11.58, 2.4, mat("#a2382c", tex="flat"))
    for k in range(4):
        box(22.6 + 0.65 * k, 11.58, 1.15, 23.05 + 0.65 * k, 11.62, 1.75, mat("#e0d8c4", tex="flat"))


def site(stage):
    """Under construction. 0: the footings of exactly this hall and office, 1: the frame with its first roof triangles, brickwork
    begun, the office up to the second floor."""
    from models.industry import construct
    from models.industry_copper import carcass
    raw, rust = mat(RAW, tex="panel"), mat(RUST, rough=0.6, tex="flat")
    soil = mat("#6e6048", tex="roof")
    if stage == 0:
        box(0.6, Y0, 0, 15.0, 31.9, 0.12, soil)
        for x in (X0, (X0 + X1) / 2, X1 - 0.6):
            box(x, Y0, 0, x + 0.6, Y1, 0.35, raw)
            for k in range(7):
                y = min(max(k * BAY, 0.8), Y1 - 0.7)
                box(x - 0.4, y - 0.7, 0, x + 1.0, y + 0.7, 0.8, raw)
                for dx, dy in ((0, -0.3), (0.6, -0.3), (0, 0.3), (0.6, 0.3)):
                    rod(x + dx, y + dy, 0.8, x + dx, y + dy, 1.9, 0.05, rust)
        box(OX0 - 0.8, OY0 - 0.6, 0, OX1 + 1.0, OY1 + 1.0, 0.12, soil)
        for q in ((OX0, OY0, OX1, OY0 + 0.6), (OX0, OY1 - 0.6, OX1, OY1), (OX0, OY0, OX0 + 0.6, OY1), (OX1 - 0.6, OY0, OX1, OY1),
                  (24.2, OY0, 24.8, OY1), (X1, 2.4, OX0, 3.0), (X1, 8.4, OX0, 9.0)):
            box(*q[:2], 0, *q[2:], 0.7, raw)
        for k in range(3):                                 # precast columns waiting
            for j in range(2):
                box(18.4 + 0.9 * k, 21.0 + 0.0 * j, 0.55 * j, 19.0 + 0.9 * k, 29.0, 0.5 + 0.55 * j, raw)
        from models.industry_coal import loose_heap
        loose_heap([(26.6, 21.6, 1.5), (28.0, 23.4, 1.1)], ("#a08c64", "#94805a", "#ac9870"), seed=3, size=(0.08, 0.2))
        return
    col = mat("#a9a69c", tex="panel")
    box(X0, Y0, 0, X1, Y1, 0.3, raw)
    for x in (X0 + 0.3, X1 - 0.3):
        for k in range(7):
            y = min(max(k * BAY, 0.3), Y1 - 0.3)
            box(x - 0.32, y - 0.32, 0, x + 0.32, y + 0.32, H, col)
        box(x - 0.2, Y0, 5.5, x + 0.2, Y1, 6.0, col)       # crane beam
        box(x - 0.3, Y0, H - 0.4, x + 0.3, Y1, H + 0.2, col)
    for k in range(7):
        y = min(max(k * BAY, 0.3), Y1 - 0.3)
        box(X0, y - 0.18, H - 0.4, X1, y + 0.18, H + 0.2, col)
    for k in (0, 1, 2, 3):
        _tooth(k, glass=False)
    br, wall = mat(PLINTH, tex="brick"), mat(WALL, tex="brick")
    box(X1 - 0.5, Y0, 0.3, X1, 20.5, 1.5, br)
    box(X1 - 0.45, Y0, 1.5, X1 - 0.02, 10.6, 2.2, wall)
    for k in range(3):                                     # the first bays bricked up round their window openings
        box(X1 - 0.45, k * BAY - 0.7, 1.5, X1 - 0.02, k * BAY + 0.75, 5.5 - 1.2 * k, wall)
    box(X0, Y1 - 0.5, 0.3, 5.2, Y1, 1.5, br)
    box(9.2, Y1 - 0.5, 0.3, X1, Y1, 1.5, br)
    carcass(OX0, OY0, OX1, OY1, OZ + 2 * FH, 4, 5, wall="#9c6a52", z=1.7, wh=1.6)
    for f in (1,):
        for k in range(5):
            c = OX0 + (OX1 - OX0) * (k + 0.5) / 5
            box(c - 0.55, OY1, OZ + f * FH + 0.8, c + 0.55, OY1 + 0.03, OZ + f * FH + 2.4, mat("#26231f", tex="flat"))
        for k in range(4):
            c = OY0 + (OY1 - OY0) * (k + 0.5) / 4
            box(OX1, c - 0.55, OZ + f * FH + 0.8, OX1 + 0.03, c + 0.55, OZ + f * FH + 2.4, mat("#26231f", tex="flat"))
    box(X1, 2.4, 0, OX0, 9.0, 1.3, mat("#935a48", tex="brick"))
    for k in range(3):                                     # pallets of brick in what will be the garden
        box(20.5 + 2.6 * k, 12.4, 0, 22.1 + 2.6 * k, 13.8, 0.2, mat("#8c6c44", tex="wood"))
        box(20.6 + 2.6 * k, 12.5, 0.2, 22.0 + 2.6 * k, 13.7, 1.1, mat("#9c6a52", tex="brick"))


@kind
def factory(stage=3):
    """The 2 x 2 unit; built with part=(px, py)."""
    if stage < 3:
        site(stage)
    else:
        hall()
        office()


@gkind
def factory_ground(v="hall", seed=1):
    """Grounds of the factory: worn concrete; yard: tractors fresh from the line, crates, a lorry being loaded."""
    from models.industry import ground
    ground(style="concrete", seed=seed)
    if v != "yard":
        return
    from models.industry_vehicles import put, lorry, mtz80, lvov
    z = 0.004
    for k in range(4):                                     # the painted places of the tractors
        box(5.5 + k * 3.1, 9.0, 0, 5.62 + k * 3.1, 15.2, z, mat("#d8d4c4", tex="flat"))
    for row, col in ((0, "#b83424"), (1, "#4a80b4")):
        for k in range(3):
            put(mtz80, 7.1 + k * 3.1, 10.4 + 3.3 * row, 0.0, 90.0, scale=0.72, col=col)
    wm, dk = mat("#a07c4c", tex="wood"), mat("#6c5234", tex="flat")
    for (x, y, n) in ((1.0, 9.4, 2), (1.0, 11.9, 1), (3.0, 12.2, 1)):      # crated engines
        for k in range(n):
            box(x, y, k * 1.05, x + 1.7, y + 2.0, k * 1.05 + 1.0, wm)
            for zz in (0.08, 0.84):
                box(x + 1.7, y, k * 1.05 + zz, x + 1.74, y + 2.0, k * 1.05 + zz + 0.12, dk)
                box(x, y + 2.0, k * 1.05 + zz, x + 1.7, y + 2.04, k * 1.05 + zz + 0.12, dk)
    put(lorry, 6.4, 3.6, 0.0, 0.0, scale=0.82, cab="zil130", body="flat", col="#5c6c4c", load="#a07c4c")
    put(lvov, 3.0, 6.2, 0.0, -60.0, scale=0.9)


@kind
def site_crane():
    """The yard tile under construction (2160): precast slabs and brick on the ground, a mobile crane."""
    box(1.0, 1.0, 0, 15.0, 15.0, 0.05, mat("#7a6c54", tex="roof"))
    from models.industry_vehicles import put, truck_crane
    put(truck_crane, 9.6, 9.6, 0.0, 225.0)
    raw = mat("#a9a69c", tex="panel")
    for k in range(3):
        box(2.4 + 0.06 * k, 8.4, 0.3 * k, 5.8 - 0.05 * k, 14.0, 0.3 * k + 0.24, raw)
    box(5.2, 3.8, 5.8, 7.6, 4.2, 6.4, raw)
    for x in (5.4, 7.4):
        rod(x, 4.0, 6.4, 6.4, 4.0, 7.8, 0.04, mat("#222222", tex="flat"))
