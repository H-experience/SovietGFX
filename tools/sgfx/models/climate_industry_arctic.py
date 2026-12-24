"""Sub-arctic industries: Kolyma gold mine (rudnik), pulp and paper mill, printing works, plus the
snow variants of the forest, kolkhoz and oil wells the arctic climate grf replaces.

Snow follows one rule (climate_industry_common.old_snow): the forest is deep in snow (the game founds it above
the snow line only), the farm has none (below it only), all the others wear a thin old dusting in patches,
which snowify() lays on the kinds registered with snow=True, over bare yards. Heating mains run above
ground on supports and the bigger blocks stand on piles over the permafrost.
"""
import math
import bpy
from mathutils import Vector
import kit
from kit import box, cyl, cone, gable, hip, mat, text, rod, limb, ball, mesh
from models.industry import (beam, pipe, lattice, ribbon_windows, windows_on, gate, flat_roof, panel_wall, stack, blotches,
                             slogan, fence, tank, wheel, roof_letters, _rand, _speckle, _objs, bake, TILE,
                             CONC, CONC_D, RAW, SILICATE, BRICK, RUST, RUST_D, STEEL, STEEL_D, ROOF, SHIFER,
                             GLASS, DIRT, RED, WHITE, YELLOW, CC)
from models.climate_industry_common import (ckind, snowify, snow_sheet, drift, heat_main, piles, stilt_block, stair,
                                            corrugated, shed, hot_stack, steam, staged, construct, truck, flag,
                                            SNOW, SNOW_D, SNOW_DIRT, old_snow, ALU, PANEL_N, CORR, CORR_D, NOSNOW, G0, G1)
from models.industry_coal import heap, stockpile

ROCK = "#4c4640"
ROCK_L = "#6c665c"
ROAD = "#8c8478"


def yard_snow(seed=1, dirt=0.6):
    snow_sheet(seed=seed, dirt=dirt)


def site_snow(seed=1):
    """A building site in winter: snow scraped off, frozen mud, a stack of piles waiting."""
    snow_sheet(seed=seed, dirt=0.8, colour="#7a7264")


# ---------------------------------------------------------------- gold mine (4 x 4, gfx 72-88)
# Column x = 0 holds the buildings (mill, ore yard, garages, AБК on piles), the other 3 x 4 tiles are
# the open pit (five benches, a haul road spiralling down the two far walls to the floor), the wash plant
# beside its settling pond, the waste dump and the shaft with its headframe.

GM_PIT = (44.0, 22.5, 17.0, 19.0)          # centre x, y, half sizes
GM_BAND, GM_FW = 2.4, 1.0                   # bench pitch (face + berm) and face width
GM_STAGES = {0: (0, 2.2), 1: (2, 2.2), 2: (2, 2.2), 3: (5, 2.2)}    # benches, bench height
GM_POND = (22.0, 9.2, 4.2, 6.0)
GM_DUMP = (34.0, 50.0, 62.0, 62.0)
GM_ROADS = (((15.0, 36.0), (28.0, 36.0)), ((24.0, 36.0), (24.0, 54.0)), ((24.0, 54.0), (34.0, 56.0)))
HEAT_X = 14.4                               # the heating main along the buildings, tile-local x


def gm_dump(x, y, stage):
    """The waste dump (otval): a tipped spoil heap with a lobed, gullied outline, a steep tipping face and
    rows of fresh truck-load mounds on its top. Returns (height, fresh-mound weight)."""
    x0, y0, x1, y1 = GM_DUMP
    e = min(x - x0, x1 - x, y - y0, y1 - y)
    e += 0.9 * math.sin(x * 0.83 + 1.3) + 0.55 * math.sin(y * 1.27 + x * 0.41) + 0.3 * math.sin(x * 2.9 + y * 2.3)
    if e <= 0:
        return 0.0, 0.0
    hh = 3.4 if stage == 3 else 1.0
    base = hh * min(1.0, e / 3.0) ** 0.85
    if stage < 3 or e < 2.6:
        return base, 0.0
    mound = 0.0
    for j, cy in enumerate((y0 + 4.2, y0 + 7.4)):
        off = 1.6 if j else 0.0
        cx = x0 + 3.6 + off
        while cx < x1 - 3.0:
            d = math.hypot(x - cx, (y - cy) * 1.15)
            if d < 1.6:
                mound = max(mound, (1 - d / 1.6) ** 1.2)
            cx += 3.2
    w = min(1.0, (e - 2.6) / 1.0)
    return base + 1.25 * mound * w, mound * w


def gm_depth(X, Y):
    """Metres in from the pit rim (negative outside)."""
    import numpy as np
    cx, cy, ax, ay = GM_PIT
    u, v = (X - cx) / ax, (Y - cy) / ay
    r = (np.abs(u) ** 2.6 + np.abs(v) ** 2.6) ** (1 / 2.6)
    th = np.arctan2(v, u)
    return (1.0 - r) * ax + 0.4 * np.sin(3 * th + 0.8) + 0.28 * np.sin(5 * th + 2.0) + 0.15 * np.sin(11 * th)


def gm_haul(stage):
    """Centre line (N, 3) of the haul road: from the garages to the west rim, down the north-west and the
    north-east walls (the ones in view) to the floor."""
    import numpy as np
    cx, cy, ax, ay = GM_PIT
    nb, h = GM_STAGES[stage]
    end = 5 * GM_BAND
    phi = np.radians(np.linspace(140.0, 305.0, 420))
    ds = np.linspace(-1.3, end + 0.5, 420)
    rr = 1.0 - ds / ax
    c, s = np.cos(phi), np.sin(phi)
    X = cx + ax * rr * np.sign(c) * np.abs(c) ** (2 / 2.6)
    Y = cy + ay * rr * np.sign(s) * np.abs(s) ** (2 / 2.6)
    t = np.linspace(0, 1, 40)[:-1]
    X = np.concatenate([24.0 + (X[0] - 24.0) * t, X])
    Y = np.concatenate([36.0 + (Y[0] - 36.0) * t, Y])
    d = np.concatenate([np.full(len(t), -2.0), ds])
    return np.stack([X, Y, np.clip(-(5 * h / end) * d, -nb * h, 0.0)], 1)


GM_MUCK = {1: (40.0, 13.0), 2: (40.0, 13.0), 3: (41.0, 20.0)}


def gm_pit(X, Y, stage):
    """The pit alone: heights and the masks road, rut, toe."""
    import numpy as np
    from models.industry_pit import _sm, _noise, _road_dist
    nb, h = GM_STAGES[stage]
    d = gm_depth(X, Y)
    k = np.floor(np.maximum(d, 0) / GM_BAND)
    f = np.maximum(d, 0) - k * GM_BAND
    z = np.where(k >= nb, -nb * h, -(np.minimum(k, nb - 1) + _sm(f / GM_FW)) * h)
    z = np.where(d <= 0, 0.0, z)
    top = (f > GM_FW) | (k >= nb)
    z += np.where(d > 0, np.where(top, 0.05, 0.14) * _noise(X, Y, 1.9), 0.0)
    toe = np.where((d > 0) & (f > GM_FW) & (k < nb), _sm(1 - (f - GM_FW) / 0.9), 0.0)
    mx, my = GM_MUCK[stage]
    q = np.hypot(X - mx, (Y - my) * 1.2) / 2.6                       # blasted ore at the shovel
    z += np.where(q < 1, 1.7 * (1 - q) ** 1.3, 0.0)
    toe = np.maximum(toe, np.where(q < 1.1, 1.0, 0.0))
    dist, zr, side, _ = _road_dist(X, Y, gm_haul(stage), gm_depth)
    w = 1 - _sm((dist - 1.6) / 0.7)
    z = z * (1 - w) + zr * w
    t = (dist - 2.0) / 0.35                                          # windrow on the open side
    z += np.where((side > 0) & (np.abs(t) < 1) & (zr < -0.5), 0.42 * (1 - t * t), 0.0)
    road = np.clip(1 - (dist - 1.7) / 0.3, 0, 1)
    rut = np.exp(-((dist - 0.75) / 0.18) ** 2) * road
    return np.minimum(z, np.where(d > -0.5, -0.004, 0.0)), road, rut, toe * (1 - road)


def gm_height(x, y, stage):
    """Height of the mine ground outside the pit at industry point (x, y): dump and pond."""
    z = 0.0
    if stage >= 1:
        zd = gm_dump(x, y, stage)[0]
        if zd > 0:
            # the dump is drawn in ground sprites, which OpenTTD does not sort: nothing may rise above the
            # tile's diamond, so the heap falls to the ground towards each tile's north-west and north-east
            # edges (in OpenTTD's projection 1 m of height lifts a point as far as 2 m of ground towards them)
            lx, ly = x % TILE, y % TILE
            zd = min(zd, max(0.0, (min(lx, ly) - 0.4) * 0.5))
            z = max(z, zd)
        px, py, pa, pb = GM_POND
        q = math.hypot((x - px) / pa, (y - py) / pb)
        if q < 1.25:
            z = 0.55 * max(0.0, 1.0 - abs(q - 1.12) / 0.13) if q > 1.0 else -0.35
    return z


_GM_CACHE = {}


def _gm_field(stage):
    """The mine field (columns x = 1..3) on the 0.125 m lattice: heights and masks (road, rut, toe, water)."""
    if stage in _GM_CACHE:
        return _GM_CACHE[stage]
    import numpy as np
    from models.industry_pit import _grid, _sm
    X, Y, faces = _grid(16.0 + G0 - 1.0, G0 - 1.0, 48.0 + G1 + 1.5, 48.0 + G1 + 1.5, 0.125)
    Z = np.vectorize(lambda x, y: gm_height(x, y, stage), otypes=[float])(X, Y)
    dist = np.full(X.shape, 99.0)
    for (ax, ay), (bx, by) in GM_ROADS:
        dx, dy = bx - ax, by - ay
        t = np.clip(((X - ax) * dx + (Y - ay) * dy) / (dx * dx + dy * dy), 0, 1)
        dist = np.minimum(dist, np.hypot(X - ax - t * dx, Y - ay - t * dy))
    road = np.clip(1 - (dist - 1.4) / 0.4, 0, 1) * (Z > -0.01) * (stage >= 1)
    rut = np.exp(-((dist - 0.75) / 0.18) ** 2) * road
    px_, py_, pa, pb = GM_POND
    ice = (1 - _sm((np.hypot((X - px_) / pa, (Y - py_) / pb) - 0.96) / 0.06)) * (stage >= 1)
    fresh = np.vectorize(lambda x, y: gm_dump(x, y, stage)[1], otypes=[float])(X, Y)
    toe = np.clip(fresh * 1.6, 0, 1) * (1 - road)
    if stage >= 1:
        pz, pr, pt, pe = gm_pit(X, Y, stage)
        inside = (pz < 0) | (pr > 0)
        Z = np.where(inside, np.minimum(Z, pz), Z)
        road, rut = np.maximum(road, pr), np.maximum(rut, pt)
        toe = np.maximum(toe, pe) * (1 - road)
    M = np.stack([road, rut, toe, ice], -1)
    _GM_CACHE[stage] = (X, Y, faces, Z, M)
    return _GM_CACHE[stage]


def wash_plant():
    """The gold wash plant (promyvochny pribor) on tile (1, 1) between the pit and the pond, in industry
    coordinates: feed hopper with its grizzly, belt up to the trommel, the riffled sluices under it, the cone
    of washed gravel, the pump on the pond's bank with its pipe, the operator's cabin, a loader feeding."""
    from models.industry_detail import belt_conveyor, railing, motor, m_dark, window_row
    from models.industry_vehicles import put, loader
    dk = m_dark()
    gn, rs = mat("#5c7058", rough=0.6, metal=0.35, tex="metal"), mat("#7c5a44", rough=0.7, metal=0.3, tex="metal")
    st = mat("#8c8c86", rough=0.5, metal=0.5, tex="metal")
    water = mat("#7c9498", rough=0.12, tex="flat")
    # hopper
    hx, hy = 21.0, 29.0
    for (a, b) in ((-1.0, -1.0), (1.0, -1.0), (-1.0, 1.0), (1.0, 1.0)):
        box(hx + a - 0.09, hy + b - 0.09, 0, hx + a + 0.09, hy + b + 0.09, 2.0, dk)
    mesh([(hx - 0.5, hy - 0.5, 1.2), (hx + 0.5, hy - 0.5, 1.2), (hx + 0.5, hy + 0.5, 1.2), (hx - 0.5, hy + 0.5, 1.2),
          (hx - 1.4, hy - 1.4, 2.8), (hx + 1.4, hy - 1.4, 2.8), (hx + 1.4, hy + 1.4, 2.8), (hx - 1.4, hy + 1.4, 2.8)],
         [(0, 3, 2, 1), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], gn, "hopper")
    for k in range(7):                                                  # grizzly bars, gravel between them
        box(hx - 1.3 + k * 0.42, hy - 1.4, 2.8, hx - 1.22 + k * 0.42, hy + 1.4, 2.92, dk)
    cone(hx, hy, 2.75, 3.25, 1.25, mat("#8a7050", tex="roof"), n=9)
    # belt to the trommel
    belt_conveyor((hx, 27.8, 0.9), (hx, 24.3, 4.1), w=0.9, load="#8a7050", hood=False, m=dk)
    # trommel: ribbed screen drum on rollers in a frame, falling away to the north
    ya, za, yb, zb = 24.6, 4.0, 19.9, 3.3

    def zt(y):
        return za + (zb - za) * (ya - y) / (ya - yb)
    limb((hx, ya, za), (hx, yb, zb), 0.78, 0.78, rs, n=18)
    for k in range(8):
        y = ya - 0.15 - k * 0.62
        limb((hx, y, zt(y)), (hx, y - 0.14, zt(y - 0.14)), 0.86, 0.86, st if k in (1, 6) else dk, n=18)
    limb((hx, yb, zb), (hx, yb - 0.04, zb), 0.6, 0.6, dk, n=14)
    for y in (24.0, 20.6):
        for s_ in (-1.0, 1.0):
            box(hx + s_ - 0.08, y - 0.08, 0, hx + s_ + 0.08, y + 0.08, zt(y) - 0.2, dk)
        box(hx - 1.08, y - 0.1, zt(y) - 1.02, hx + 1.08, y + 0.1, zt(y) - 0.84, dk)
    rod(hx + 1.0, 24.0, 0.3, hx + 1.0, 20.6, 2.0, 0.05, dk)
    rod(hx + 1.0, 20.6, 0.3, hx + 1.0, 24.0, 2.4, 0.05, dk)
    motor(hx + 0.2, 25.0, 3.0, axis="x", L=0.8, r=0.22)
    # spray bar over the drum and the riser from the pump
    blue = mat("#4c6c8c", rough=0.5, metal=0.4, tex="metal")
    pipe((hx - 0.2, ya - 0.2, za + 1.05), (hx - 0.2, yb + 0.4, zb + 1.05), 0.09, blue)
    pipe((hx - 0.2, yb + 0.4, zb + 1.05), (hx - 0.2, yb - 0.5, 0.5), 0.09, blue)
    pipe((hx - 0.2, yb - 0.5, 0.5), (22.6, 16.6, 0.45), 0.09, blue)
    box(22.2, 16.2, 0, 23.6, 17.0, 0.2, dk)                             # pump on its skid
    motor(22.5, 16.6, 0.45, axis="x", L=0.9, r=0.24)
    # sluices: two riffled troughs from under the drum down towards the pit side
    for y in (23.4, 21.6):
        x0, z0, x1, z1 = hx + 0.5, 2.3, 25.4, 0.9
        for s_ in (-0.42, 0.42):
            beam((x0, y + s_, z0), (x1, y + s_, z1), 0.07, 0.42, gn)
        beam((x0, y, z0), (x1, y, z1), 0.8, 0.06, gn)
        beam((x0, y, z0 + 0.12), (x1, y, z1 + 0.12), 0.76, 0.05, water)
        for k in range(1, 12):
            t = k / 12
            xx, zz = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
            box(xx - 0.03, y - 0.4, zz + 0.1, xx + 0.03, y + 0.4, zz + 0.24, dk)
        for t in (0.45, 0.9):
            xx, zz = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
            for s_ in (-0.4, 0.4):
                box(xx - 0.05, y + s_ - 0.05, 0, xx + 0.05, y + s_ + 0.05, zz, dk)
    box(25.2, 20.9, 0, 26.2, 24.1, 0.55, mat(CONC_D, tex="panel"))       # catch box
    box(25.3, 21.0, 0.55, 26.1, 24.0, 0.56, water)
    # washed gravel under the drum's end, sand tail beside the hopper
    stockpile(20.6, 18.9, 1.5, 1.5, "#a09884", seed=8, lumps=30)
    stockpile(18.0, 27.0, 1.3, 1.2, "#8a7050", seed=9, lumps=24)
    # cabin
    box(24.0, 26.6, 0, 26.6, 28.6, 0.3, dk)
    box(24.0, 26.6, 0.3, 26.6, 28.6, 2.6, mat("#a8643c", rough=0.6, metal=0.2, tex="metal"))
    window_row("y", 26.6, 28.6, 1.2, 24.1, 25.6, 1, w=0.9, h=0.9)
    box(25.7, 28.6, 0.35, 26.4, 28.64, 2.2, mat("#5c4030", tex="flat"))
    window_row("x", 26.6, 28.6, 1.2, 26.8, 28.4, 1, w=1.0, h=0.9)
    cyl(24.6, 27.2, 2.75, 3.5, 0.09, dk, n=8)
    box(23.9, 26.5, 2.6, 26.7, 28.7, 2.75, mat("#6c6a64", tex="roof"))
    put(loader, 24.6, 30.3, 0.02, 180.0, scale=0.62)


@ckind(ground=True, window=True)
def gold_pit(stage=3, part=(1, 0)):
    """One tile of the mine field: the stepped pit, the settling pond, the waste dump, haul roads, as
    one continuous terrain seen through this tile's window (models/industry_pit.py window_terrain); a
    shovel and BelAZ trucks in the pit, the wash plant on tile (1, 1), the pad round the shaft on (1, 3)."""
    from models.industry_pit import window_terrain, window_finish, terrain_mat, _rocks
    import numpy as np
    px, py = part
    x0, y0 = px * TILE + G0, py * TILE + G0
    before = set(bpy.data.objects)
    X, Y, faces, Z, M = _gm_field(stage)
    tm = terrain_mat("gold")
    window_terrain(px, py, X, Y, faces, Z, M, tm)
    rnd = _rand(px * 7 + py * 13 + stage)
    if stage == 0:
        # survey stakes and a bulldozer scrape in the snow
        _speckle(x0 + 1, y0 + 1, x0 + 15, y0 + 15, 4, ("#a8a49c", "#b4b2ac"), px * 5 + py, z=0.01, s=(1.2, 3.0))
        for k in range(3):
            sx, sy = x0 + 2 + rnd() * 12, y0 + 2 + rnd() * 12
            box(sx, sy, 0, sx + 0.08, sy + 0.08, 1.2, mat("#8c6c44", tex="flat"))
            box(sx + 0.08, sy, 0.9, sx + 0.1, sy + 0.4, 1.15, mat(RED, tex="flat"))
        window_finish(before, px, py)
        return
    from models.industry_vehicles import put, ekg5, belaz540, dozer
    S = 0.62                         # machines to the set's compressed building scale
    nb, h = GM_STAGES[stage]
    floor = -nb * h
    r2 = _rand(23 + stage)           # rubble on the toes and the muck pile (the same for every tile)
    pts = []
    for k in range(1500 if stage == 3 else 800):
        x, y, t, r = 26 + r2() * 36, 2 + r2() * 41, r2(), r2()
        i, j = int(round((y - Y[0, 0]) / 0.125)), int(round((x - X[0, 0]) / 0.125))
        if M[i, j, 2] > 0.35 and M[i, j, 2] > t and M[i, j, 0] < 0.2 and Z[i, j] < -0.3:
            pts.append((x, y, float(Z[i, j]) + 0.04, 0.12 + r * 0.32))
    _rocks(pts, r2, tm)
    if stage == 3:
        put(ekg5, 45.5, 21.0, floor + 0.05, 170.0, scale=S)
        put(belaz540, 45.0, 27.0, floor + 0.06, 215.0, scale=S, load="ore")
        path = gm_haul(stage)
        for (i, up_) in ((192, True), (290, False)):               # one laden up the ramp, one empty down;
            # both below the rim: a machine that stands out over the edge between two tiles is shared by two ground
            # sprites, and their soft edges flicker (ind_flicker.sh)
            p, q = path[i], path[i - 20 if up_ else i + 20]
            L_ = math.hypot(q[0] - p[0], q[1] - p[1])
            put(belaz540, p[0], p[1], p[2] + 0.05, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])),
                pitch=math.degrees(math.atan((q[2] - p[2]) / L_)), scale=S, load="ore" if up_ else None)
        old = set(bpy.data.objects)
        wash_plant()
        # to the machines' scale and into the middle of its tile: nothing of it may reach over the tile's diamond
        from mathutils import Matrix
        T = Matrix.Translation((22.2, 24.6, 0)) @ Matrix.Scale(0.85, 4) @ Matrix.Translation((-21.0, -24.0, 0))
        for o in bpy.data.objects:
            if o not in old and o.type == "MESH":
                o.data.transform(T @ o.matrix_world)
                o.matrix_world = Matrix.Identity(4)
    else:
        put(dozer, 44.5, 14.5, floor + 0.05, 190.0, scale=S)     # low machines only: the shovel would stand out over the rim
        put(belaz540, 48.0, 19.5, floor + 0.06, 120.0, scale=S, load="ore")
    if stage >= 1:
        # the shaft yard: concrete pad, mine cars on a short track, heating main to the shaft house
        box(20.5, 50.5, 0, 31.5, 61.5, 0.06, mat("#8c8a84", tex="panel"))
        for yy in (57.2, 58.4):
            box(16.0 + G0, yy - 0.05, 0.06, 31.5, yy + 0.05, 0.16, mat("#5c5c58", metal=0.6, tex="flat"))
        if stage == 3:
            for k in range(3):
                xx = 18.0 + k * 1.9
                box(xx, 57.0, 0.2, xx + 1.5, 58.6, 1.2, mat("#6c5c3c", metal=0.3, tex="metal"))
                box(xx + 0.1, 57.1, 1.2, xx + 1.4, 58.5, 1.35, mat(ROCK, tex="roof"))
        heat_main((16.0 + G0, 53.0), (21.0, 53.0), z=1.2, n=2)
    window_finish(before, px, py)


@ckind(snow=True)
def gold_headframe(frame=0):
    """The shaft (tile (1, 3)): steel headframe with two sheave wheels over a heated shaft house, the
    hoist house beside it and the ropes between. frame 0..2 turns the wheels."""
    sm = mat("#6c5c4c", rough=0.6, metal=0.4, tex="metal")
    # shaft house, insulated sheeting
    shed(3.0, 3.0, 11.0, 11.0, 8.0, colour="#8c8c84", along="x", rise=1.2)
    box(11.0, 5.5, 0, 11.08, 8.5, 3.4, mat("#5c6058", metal=0.4, tex="metal"))
    windows_on("y", 3.0, 3.0, 11.0, 11.0, 5.0, 1, 2.0, w=1.0, h=1.0, pitch=2.4)
    # headframe: four legs up through the roof to the sheave deck, back legs leaning to the hoist house
    x0, y0, x1, y1 = 5.6, 5.2, 8.4, 8.8
    lattice(x0, y0, x1, y1, 8.0, 21.0, sm, t=0.13, step=2.6)
    for yy in (y0, y1):
        limb((13.2, yy, 0.2), (x1, yy, 19.5), 0.2, 0.16, sm, n=6, smooth=False)
        rod(13.2, yy, 6.0, x1, yy, 12.0, 0.08, sm)
    box(x0 - 0.4, y0 - 0.4, 21.0, x1 + 0.4, y1 + 0.4, 21.3, sm)
    for yy in (y0 + 0.4, y1 - 0.4):
        box(x1 + 0.3, yy - 0.04, 21.3, x1 + 0.36, yy + 0.04, 22.4, mat(STEEL_D, tex="flat"))
    a = frame * 2 * math.pi / 18
    wm = mat("#3c3c3a", rough=0.5, metal=0.6, tex="metal")
    for yy, ang in ((y0 + 1.0, a), (y1 - 1.0, -a + 0.3)):
        wheel((7.0, yy, 22.6), 1.7, wm, plane="y", angle=ang, spokes=6, t=0.14)
    # ropes down to the hoist house drums
    rm = mat("#202020", tex="flat")
    for yy in (y0 + 1.0, y1 - 1.0):
        rod(8.7, yy, 22.6, 13.0, yy, 5.6, 0.035, rm)
        rod(7.0 - 1.7, yy, 22.6, 7.0 - 1.7, yy, 8.0, 0.035, rm)
    # hoist house on the +X side: brick, flat roof, tall windows, a red star
    box(12.4, 1.0, 0, 15.6, 13.0, 6.5, mat("#8c5c4c", tex="brick"))
    flat_roof(12.4, 1.0, 15.6, 13.0, 6.5, parapet=0.4)
    windows_on("x", 12.4, 1.0, 15.6, 13.0, 1.4, 1, 3.0, w=1.2, h=3.4, pitch=2.6)
    from models.monuments import star
    star(7.0, 8.82, 18.0, 0.7, mat(RED, tex="flat"), face="y")


def _gm_main():
    heat_main((HEAT_X, -0.6), (HEAT_X, 16.6), z=1.2, n=2)


@ckind(snow=True)
def gold_mill(stage=3):
    """Gold recovery mill (ZIF), tile (0, 0): crusher tower, the long mill hall with its roof monitor,
    a conveyor gallery up to the tower, a hot boiler chimney."""
    def structure():
        # crusher tower
        box(1.5, 1.5, 0, 7.0, 7.0, 15.0, mat(CORR, rough=0.6, metal=0.3, tex="metal"))
        corrugated("x", 1.5, 1.5, 7.0, 7.0, 0.5, 15.0)
        corrugated("y", 1.5, 1.5, 7.0, 7.0, 0.5, 15.0)
        flat_roof(1.5, 1.5, 7.0, 7.0, 15.0, parapet=0.3)
        ribbon_windows("x", 1.5, 1.5, 7.0, 7.0, 11.0, 1.6, u0=2.2, u1=6.3)
        # mill hall along y
        panel_wall(2.0, 7.0, 12.5, 15.4, 0, 10.0, wall=PANEL_N)
        ribbon_windows("x", 2.0, 7.0, 12.5, 15.4, 5.5, 2.6, u0=7.6, u1=14.8)
        ribbon_windows("y", 2.0, 7.0, 12.5, 15.4, 5.5, 2.6, u0=2.6, u1=11.8)
        box(2.0, 7.0, 10.0, 12.5, 15.4, 10.3, mat(ROOF, tex="roof"))
        box(6.0, 7.5, 10.3, 8.5, 15.0, 12.0, mat(CORR, metal=0.3, tex="metal"))        # roof monitor
        gable(6.0, 7.5, 8.5, 15.0, 12.0, 0.8, mat(SHIFER, tex="roof"), along="y", over=0.2)
        gate("x", 12.5, 15.4, 11.0, 0, 3.0, 3.6)
        # conveyor gallery from the ground up to the tower top
        beam((11.5, 3.0, 1.0), (7.0, 3.0, 12.5), 2.0, 2.0, mat("#9c9c94", metal=0.3, tex="metal"))
        for t in (0.3, 0.65):
            xx, zz = 11.5 - 4.5 * t, 1.0 + 11.5 * t
            box(xx - 0.15, 2.4, 0, xx + 0.15, 3.6, zz, mat(RUST_D, metal=0.3))
        hot_stack(3.5, 12.5, 24.0, 0.8, 0.55, bands=True, z0=10.3)
        slogan("ЗИФ № 2", "y", 0, 15.4, 4.4, 10.0, 8.45, h=1.3)
        _gm_main()
    staged(stage, structure, yard=lambda: yard_snow(1), site=lambda: (site_snow(1), _gm_main()))


@ckind(ground=True)
def gold_yard(stage=3):
    """Tile (0, 1): ore stockpile by the mill, a loader, the heating main."""
    if stage == 0:
        site_snow(2)
        return
    yard_snow(2, dirt=1.0)
    _gm_main()
    if stage == 3:
        stockpile(6.5, 8.0, 4.5, 2.6, "#5c5850", seed=3, sx=0.9, sy=1.2)
        drift(1.0, 1.0, 4.0, 15.0, h=0.5, seed=4)
        # wheel loader at the ore heap
        from models.industry_vehicles import put, loader
        put(loader, 10.3, 11.8, 0.0, 180.0)
    else:
        stockpile(6.5, 8.0, 3.0, 1.2, "#5c5850", seed=3, lumps=16)


@ckind(snow=True)
def gold_garage(stage=3):
    """Tile (0, 2): heated garages and repair shop, long and low, doors to the pit; a lorry outside."""
    def structure():
        panel_wall(2.0, 1.5, 11.0, 14.5, 0, 5.5, wall="#a8a498")
        flat_roof(2.0, 1.5, 11.0, 14.5, 5.5, parapet=0.4)
        for k in range(3):
            u = 3.6 + k * 4.0
            gate("x", 11.0, 14.5, u, 0, 3.0, 4.0, m=mat("#5c6c74", rough=0.6, metal=0.4, tex="metal"))
        windows_on("y", 2.0, 1.5, 11.0, 14.5, 2.4, 1, 3.0, w=1.4, h=1.4, pitch=2.8)
        hot_stack(4.0, 4.0, 8.0, 0.35, 0.3, bands=False, z0=5.5, m=mat(STEEL_D, metal=0.4))
        _gm_main()
    def yard():
        yard_snow(3, dirt=1.2)
        truck(12.8, 8.0, face="x", colour="#5c6c4c", body="#6c7458", kind="tipper")
    staged(stage, structure, yard=yard, site=lambda: (site_snow(3), _gm_main()))


@ckind(snow=True)
def gold_abk(stage=3):
    """Tile (0, 3): the mine office and bath house (АБК), a three-storey panel block on piles."""
    def structure():
        top = stilt_block(1.5, 2.0, 11.5, 14.5, 3, h0=1.6, fh=3.0, stripe="#4c6478")
        stair("x", 11.5, 14.5, 8.0, 1.6)
        roof_letters("РУДНИК «СЕВЕРНЫЙ»", 10.6, 2.6, 13.9, top, h=1.6)
        flag(9.5, 12.0, top, h=4.0)
        _gm_main()
    staged(stage, structure, yard=lambda: yard_snow(4), site=lambda: (site_snow(4), _gm_main()))


@ckind(ground=True)
def gold_site(stage=0, part=(0, 0)):
    """Stage 0 of the building column: cleared snow, frozen mud, survey stakes (industry coordinates)."""
    px, py = part
    ox, oy = px * TILE, py * TILE
    snow_sheet(ox + G0, oy + G0, ox + G1, oy + G1, seed=py + 5, dirt=0.8, colour="#7a7264")
    for k in range(4):
        sx, sy = ox + 2.0 + 3.3 * k, oy + 3.0 + 2.5 * (k % 2)
        box(sx, sy, 0, sx + 0.08, sy + 0.08, 1.2, mat("#8c6c44", tex="flat"))
        box(sx + 0.08, sy, 0.9, sx + 0.1, sy + 0.4, 1.15, mat(RED, tex="flat"))


# ---------------------------------------------------------------- pulp and paper mill (4 x 3, gfx 64-71)
# Layout: (0,0) wood room, (1,0) chip pile, (2,0)+(0,2) tanks, (3,0)+(2,1)+(3,1) log yard,
# (0,1) digester house, (1,1) recovery boiler with the big chimney, (1,2)+(2,2) paper machine hall,
# (3,2) its end with the reel store. Every tile is self-contained (the game repeats some).

PM_WALL = "#a8a49a"
CHIPS = "#b89c64"


def gallery_x(xa, xb, za, zb, y=8.0, w=1.8, h=1.8):
    """A covered conveyor gallery along x (sheeted box on a slant) with a trestle under it."""
    beam((xa, y, za), (xb, y, zb), w, h, mat("#9c9c94", rough=0.6, metal=0.3, tex="metal"))
    for t in (0.25, 0.75):
        xx, zz = xa + (xb - xa) * t, za + (zb - za) * t
        if zz > 1.0:
            lattice(xx - 0.5, y - 0.7, xx + 0.5, y + 0.7, 0, zz, mat(RUST_D, metal=0.3, tex="metal"), t=0.07, step=2.5)


@ckind(snow=True)
def pm_woodroom(stage=3):
    """Wood room: the debarking drum hall, a log infeed conveyor from the yard, the chip gallery out."""
    def structure():
        shed(1.5, 3.0, 12.5, 13.0, 9.0, colour="#8c908c", along="x", rise=1.6)
        ribbon_windows("y", 1.5, 3.0, 12.5, 13.0, 5.6, 1.6, u0=2.0, u1=12.0)
        gate("x", 12.5, 13.0, 8.0, 0, 3.2, 4.0)
        gallery_x(10.0, 16.4, 9.5, 12.0, y=8.0)
        beam((4.0, 16.4, 0.4), (4.0, 13.0, 4.5), 1.2, 0.6, mat(RUST_D, metal=0.3, tex="metal"))     # log infeed
        for k in range(3):
            limb((3.3, 14.8 - k * 0.9, 1.4 + k * 1.1), (4.7, 14.8 - k * 0.9, 1.4 + k * 1.1), 0.3, 0.3,
                 mat("#946c40", tex="wood"), n=8)
        # bark boiler stack
        hot_stack(3.0, 5.0, 16.0, 0.5, 0.4, bands=False, z0=9.0, m=mat(STEEL_D, metal=0.4))
    staged(stage, structure, yard=lambda: yard_snow(11), site=lambda: site_snow(11))


@ckind(snow=True)
def pm_chips():
    """Chip pile under the stacker: the gallery from the wood room ends in a head tower over a heap of
    wood chips (snow on its shoulders, the fresh top bare)."""
    yard_snow(12)
    gallery_x(-0.4, 5.0, 12.0, 13.5, y=8.0)
    lattice(4.6, 7.0, 6.6, 9.0, 0, 13.5, mat(RUST_D, metal=0.3, tex="metal"), t=0.1, step=2.2)
    box(4.4, 6.8, 13.5, 6.8, 9.2, 15.2, mat("#9c9c94", metal=0.3, tex="metal"))
    ob = heap(9.5, 8.5, 6.0, 6.0, mat(CHIPS, tex="roof"), seed=12, sx=1.0, sy=1.15)
    ob.name = NOSNOW + "chips"
    drift(3.0, 13.0, 14.0, 15.5, h=0.6, seed=2)


@ckind(snow=True)
def pm_tanks(stage=3):
    """Pulp and liquor storage: two tall tanks with a stair tower and a pipe bridge."""
    def structure():
        tm = mat("#b0aca4", rough=0.5, metal=0.3, tex="metal")
        tank(5.0, 5.5, 3.2, 13.0, m=tm, stripe="#7c4c30")
        tank(11.0, 11.0, 2.6, 10.0, m=mat("#9c9890", rough=0.5, metal=0.3, tex="metal"))
        lattice(10.5, 2.5, 12.5, 4.5, 0, 14.0, mat(YELLOW, rough=0.6, metal=0.3, tex="metal"), t=0.08, step=1.6)
        pipe((11.5, 3.5, 13.5), (5.0, 5.5, 13.6), 0.25, mat(ALU, metal=0.5, tex="metal"))
        pipe((11.5, 3.5, 11.0), (16.4, 3.5, 11.0), 0.3, mat(ALU, metal=0.5, tex="metal"))
        pipe((11.0, 11.0, 6.0), (11.0, 16.4, 6.0), 0.3, mat(ALU, metal=0.5, tex="metal"))
        box(1.0, 11.5, 0, 6.0, 15.0, 3.6, mat(PM_WALL, tex="panel"))       # pump house
        flat_roof(1.0, 11.5, 6.0, 15.0, 3.6, parapet=0.3)
        gate("y", 6.0, 15.0, 3.5, 0, 1.4, 2.2)
    staged(stage, structure, yard=lambda: yard_snow(13), site=lambda: site_snow(13))


@ckind(snow=True)
def pm_logs():
    """Log yard in winter: long stacks of roundwood under snow, a jib crane, ploughed lanes."""
    from models.industry_misc import log_stack
    yard_snow(14, dirt=0.8)
    sm = old_snow(0.5)
    for (x0, x1, rows) in ((1.0, 5.5, 5), (7.0, 11.5, 5), (12.5, 15.4, 3)):
        log_stack(x0, 1.0, x1, 15.0, rows, r=0.32, seed=int(x0 * 3))
        top = 0.32 + (rows - 1) * 0.32 * 1.72 + 0.32
        gable(x0 + 0.6, 1.2, x1 - 0.6, 14.8, top - 0.25, 0.35, sm, along="y", over=0.2)
    # jib crane on a post between the stacks
    cm = mat("#c8a030", rough=0.6, metal=0.3, tex="metal")
    cyl(6.25, 8.0, 0, 9.0, 0.35, cm, n=10)
    box(5.6, 7.4, 9.0, 6.9, 8.6, 10.2, cm)
    box(5.9, 7.6, 9.4, 6.6, 8.4, 10.0, mat("#4c5462", rough=0.1, tex="flat"))
    beam((6.25, 8.0, 10.2), (6.25, 15.0, 12.5), 0.5, 0.5, cm)
    rod(6.25, 14.8, 12.4, 6.25, 14.8, 7.0, 0.03, mat("#202020", tex="flat"))


def _pm_block(x0, y0, x1, y1, h, slogan_=None):
    panel_wall(x0, y0, x1, y1, 0, h, wall=PM_WALL, ph=1.5)
    ribbon_windows("x", x0, y0, x1, y1, h * 0.35, 2.4, u0=y0 + 1.0, u1=y1 - 1.0)
    ribbon_windows("y", x0, y0, x1, y1, h * 0.35, 2.4, u0=x0 + 1.0, u1=x1 - 1.0)
    ribbon_windows("x", x0, y0, x1, y1, h * 0.7, 2.0, u0=y0 + 1.0, u1=y1 - 1.0)
    ribbon_windows("y", x0, y0, x1, y1, h * 0.7, 2.0, u0=x0 + 1.0, u1=x1 - 1.0)
    flat_roof(x0, y0, x1, y1, h, parapet=0.5)
    if slogan_:
        slogan(slogan_, "y", x0, y1, x0 + 1.0, x1 - 1.0, h * 0.55, h=1.2)


@ckind(snow=True)
def pm_digester(stage=3, chimney=False):
    """Digester house (tile (0, 1)): a tall panel block with the continuous digester rising out of the
    roof; chimney=True is the recovery boiler next door with the mill's red-and-white chimney."""
    def structure():
        if not chimney:
            _pm_block(0.0, 1.5, 16.0, 14.5, 18.0)
            cm = mat("#a8a8a0", rough=0.5, metal=0.4, tex="metal")
            cyl(5.0, 6.0, 18.0, 31.0, 1.7, cm, n=16)
            ball(5.0, 6.0, 31.0, 1.7, cm, sz=0.5, n=16)
            for z in (22.0, 26.5, 30.0):
                cyl(5.0, 6.0, z, z + 0.15, 2.4, mat(YELLOW, metal=0.3, tex="flat"), n=16)
            cyl(10.0, 5.0, 18.0, 25.0, 1.2, cm, n=14)
            box(9.0, 9.0, 18.0, 14.0, 13.0, 21.0, mat(PM_WALL, tex="panel"))
            flat_roof(9.0, 9.0, 14.0, 13.0, 21.0, parapet=0.3)
        else:
            _pm_block(0.0, 1.5, 14.5, 14.5, 22.0, slogan_="БУМАГА — ПЯТИЛЕТКЕ!")
            hot_stack(4.0, 5.0, 46.0, 2.0, 1.3, bands=True, z0=0.0)
            for k in range(3):
                box(8.0 + k * 2.0, 4.0, 22.0, 9.2 + k * 2.0, 6.0, 25.0, mat(STEEL, metal=0.4))
            box(10.0, 9.0, 22.0, 13.5, 13.5, 26.0, mat("#8c908c", metal=0.3, tex="metal"))
    staged(stage, structure, yard=lambda: yard_snow(15 + chimney), site=lambda: site_snow(15 + chimney))


@ckind(snow=True)
def pm_hall(stage=3, end=False):
    """Paper machine hall along x (tiles (1, 2), (2, 2)); end=True is its +X end (3, 2): gable wall,
    the reel store with paper rolls, a box car siding."""
    x1 = 13.0 if end else 16.0

    def structure():
        panel_wall(0.0, 2.0, x1, 14.0, 0, 11.0, wall=PM_WALL, ph=1.5)
        ribbon_windows("y", 0.0, 2.0, x1, 14.0, 5.0, 3.2, u0=0.5, u1=x1 - 0.5)
        flat_roof(-0.2, 2.0, x1, 14.0, 11.0, parapet=0.4)
        if end:
            ribbon_windows("x", 0.0, 2.0, x1, 14.0, 5.0, 3.2, u0=3.0, u1=13.0)
            gate("x", x1, 14.0, 6.0, 0, 3.6, 4.4)
        # roof monitor and machine hood exhaust fans
        box(2.0, 6.5, 11.0, x1 - (1.0 if end else 0.0), 9.5, 13.0, mat("#8c908c", metal=0.3, tex="metal"))
        for k in range(4 if not end else 3):
            xx = 2.5 + k * 3.6
            hot_stack(xx, 11.5, 3.0, 0.45, 0.45, bands=False, z0=11.0, m=mat(STEEL, metal=0.5))
        if end:
            # reel store: rolls of paper on the +X apron under a canopy
            box(x1, 2.0, 5.6, 16.4, 14.0, 5.9, mat("#7c8080", metal=0.4, tex="metal"))
            for yy in (2.2, 13.6):
                box(15.6, yy, 0, 15.8, yy + 0.2, 5.6, mat(STEEL_D))
            pm = mat("#e4e0d4", tex="plaster")
            for i in range(3):
                for j in range(2):
                    cyl(14.0 + j * 1.2, 9.0 + i * 1.5, 0, 1.4, 0.55, pm, n=14)
    staged(stage, structure, yard=lambda: yard_snow(17 + end), site=lambda: site_snow(17 + end))


# ---------------------------------------------------------------- printing works (2 x 2, gfx 43-46)

@ckind(snow=dict(cover=0.34))
def print_works(stage=3, part=(0, 0)):
    """The printing combine over 2 x 2 tiles. OpenTTD puts this unit down three times side by side, and each
    of its four tiles always shows the same sprite, so any landmark would stand there three times: the unit
    carries no tower. The long brick press hall with its glazed sawtooth roof fills the tiles (0, 0)-(0, 1)
    edge to edge, so units in a row join into one hall; in front of it stand the three-storey offices (1, 0),
    the one part with the name on it, and the yard (1, 1): the loading dock along the hall, newsprint reels
    under its canopy and lorries taking the papers out."""
    from models.industry_detail import (glazing, window_row, door as sdoor, mushroom_vent, vent_unit, roof_hatch, downpipe,
                                        railing, louvre, cat_ladder, m_dark)
    BR, BRT, BRD = "#8e5240", "#c8bfae", "#6e4034"
    dk = m_dark()

    def hall():
        x0, x1, y0, y1, h = 1.2, 13.2, G0 - 0.2, 32 + G1 - 16 + 0.2, 7.6
        br, tr = mat(BR, tex="brick"), mat(BRT, tex="brick")
        box(x0, y0, 0, x1, y1, 0.8, mat(CONC_D, tex="panel"))
        box(x0, y0, 0.8, x1, y1, h, br)
        # +X front: brick piers, tall steel windows between them, a light brick band and a coping
        for k in range(8):
            u0 = k * 4.0 + 0.55
            glazing("x", x0, y0, x1, y1, 2.0, 3.9, u0, u0 + 2.9, pitch=0.72, rows=4, tone=k)
            box(x1, u0 - 0.1, 5.9, x1 + 0.1, u0 + 3.0, 6.2, tr)
        for k in range(9):
            u = k * 4.0
            box(x1, max(y0, u - 0.4), 0.8, x1 + 0.3, min(y1, u + 0.4), h - 0.5, br)
            box(x1, max(y0, u - 0.46), h - 0.5, x1 + 0.36, min(y1, u + 0.46), h - 0.25, tr)
        box(x1, y0, 6.55, x1 + 0.08, y1, 6.8, tr)
        box(x0 - 0.1, y0, h, x1 + 0.4, y1, h + 0.22, mat(CONC_D, tex="panel"))
        # sawtooth: eight bays of 4 m, the glazed face to the south-east (in view, lit), the slope behind it
        tar = mat("#55534e", tex="roof")
        gl = mat("#70828c", rough=0.15, metal=0.2, tex="flat")
        lit = mat("#c8b88c", emit=0.35, tex="flat")
        fm = mat("#d0ccc0", tex="flat")
        zb, zt = h + 0.22, h + 2.75
        xa, xb = x0 + 0.35, x1 - 0.15
        for k in range(8):
            ya, yf = k * 4.0 + 0.1, k * 4.0 + 3.5                          # slope from ya up to the ridge at yf
            mesh([(xa, ya, zb), (xb, ya, zb), (xb, yf, zt), (xa, yf, zt)], [(0, 1, 2, 3)], tar, "saw")
            mesh([(xb, ya, zb), (xb, yf + 0.3, zb), (xb, yf, zt)], [(0, 1, 2)], br, "sawend")
            mesh([(xa, ya, zb), (xa, yf, zt), (xa, yf + 0.3, zb)], [(0, 1, 2)], br, "sawend")
            sl = 0.3 / (zt - zb)

            def on(z):                                                      # the glazed face leans back a little
                return yf + (zt - z) * sl
            z0g, z1g = zb + 0.35, zt - 0.2
            mesh([(xa, on(zb), zb), (xb, on(zb), zb), (xb, on(zt), zt), (xa, on(zt), zt)], [(3, 2, 1, 0)], mat("#8a8a84", metal=0.3), "sawwall")
            n = 13
            for i in range(n):
                ua, ub = xa + 0.15 + (xb - xa - 0.3) * i / n, xa + 0.15 + (xb - xa - 0.3) * (i + 1) / n
                m_ = lit if (i * 5 + k * 3) % 11 in (0, 4) else gl
                mesh([(ua, on(z0g) + 0.03, z0g), (ub, on(z0g) + 0.03, z0g), (ub, on(z1g) + 0.03, z1g), (ua, on(z1g) + 0.03, z1g)], [(3, 2, 1, 0)], m_,
                     NOSNOW + "pane")
                rod(ua, on(z0g) + 0.05, z0g, ua, on(z1g) + 0.05, z1g, 0.045, fm)
            rod(xb - 0.15, on(z0g) + 0.05, z0g, xb - 0.15, on(z1g) + 0.05, z1g, 0.045, fm)
            for zz in (z0g, (z0g + z1g) / 2, z1g):
                rod(xa + 0.15, on(zz) + 0.05, zz, xb - 0.15, on(zz) + 0.05, zz, 0.04, fm)
            box(xa - 0.05, yf - 0.12, zt - 0.02, xb + 0.05, yf + 0.14, zt + 0.1, mat("#7c7e7a", metal=0.4, tex="metal"))   # ridge flashing
            # vents out of the slope: warm, so the snow round them is gone
            for (vx, t) in (((3.6, 0.5), (9.6, 0.42)) if k % 2 else ((6.4, 0.45), (11.2, 0.55))):
                yy = ya + (yf - ya) * t
                zz = zb + (zt - zb) * t
                before = set(bpy.data.objects)
                box(vx - 0.42, yy - 0.42, zz - 0.4, vx + 0.42, yy + 0.42, zz + 0.45, mat("#6c6a64", metal=0.2, tex="metal"))
                cyl(vx, yy, zz + 0.45, zz + 0.95, 0.27, mat("#8c8c86", metal=0.45, tex="metal"), n=12)
                cyl(vx, yy, zz + 0.95, zz + 1.07, 0.45, mat("#8c8c86", metal=0.45, tex="metal"), n=12)
                cone(vx, yy, zz + 1.07, zz + 1.3, 0.45, mat("#7c7c76", metal=0.45, tex="metal"), n=12)
                for o in _objs(before):
                    o.name = NOSNOW + o.name

    def offices():
        # three storeys of the same brick, set forward of the hall, joined to it by a glazed link
        x0, y0, x1, y1, z0, fh = 18.4, 1.4, 29.6, 13.4, 0.9, 3.1
        top = z0 + 3 * fh
        br, tr = mat(BR, tex="brick"), mat(BRT, tex="brick")
        from models.industry_detail import curtain
        curtain(13.3, 5.4, x0, 8.6, 3.2, 6.0, colour="#4c5a64", pitch=0.9, row=1.4)
        box(13.3, 5.2, 6.0, x0, 8.8, 6.25, mat(CONC_D, tex="panel"))
        for xx in (14.6, 17.0):
            for yy in (5.6, 8.4):
                box(xx - 0.13, yy - 0.13, 0, xx + 0.13, yy + 0.13, 3.2, dk)
        box(x0 - 0.12, y0 - 0.12, 0, x1 + 0.12, y1 + 0.12, z0, mat(CONC_D, tex="panel"))
        box(x0, y0, z0, x1, y1, top, br)
        for f in range(3):
            zz = z0 + f * fh + 0.85
            window_row("x", x1, y1, zz, y0 + 0.5, y1 - 0.5, 5, w=1.35, h=1.65)
            if f:
                window_row("y", x1, y1, zz, x0 + 0.5, x1 - 0.5, 5, w=1.35, h=1.65)
            else:
                window_row("y", x1, y1, zz, x0 + 0.5, x0 + 4.4, 2, w=1.35, h=1.65)
                window_row("y", x1, y1, zz, x1 - 4.4, x1 - 0.5, 2, w=1.35, h=1.65)
            box(x1, y0, zz - 0.33, x1 + 0.05, y1 + 0.05, zz - 0.13, tr)
            box(x0, y1, zz - 0.33, x1, y1 + 0.05, zz - 0.13, tr)
        for k in range(6):                                                  # lesenes at the corners and between the windows
            u = y0 + 0.5 + k * (y1 - y0 - 1.0) / 5
            box(x1, u - 0.17, z0, x1 + 0.12, u + 0.17, top - 0.3, br)
            u = x0 + 0.5 + k * (x1 - x0 - 1.0) / 5
            if k in (0, 1, 4, 5):
                box(u - 0.17, y1, z0, u + 0.17, y1 + 0.12, top - 0.3, br)
            else:
                box(u - 0.17, y1, z0 + fh, u + 0.17, y1 + 0.12, top - 0.3, br)
        # parapet and roof
        t = 0.28
        for (a0, b0, a1, b1) in ((x0, y0, x1, y0 + t), (x0, y1 - t, x1, y1), (x0, y0 + t, x0 + t, y1 - t), (x1 - t, y0 + t, x1, y1 - t)):
            box(a0, b0, top, a1, b1, top + 0.6, br)
            box(a0 - 0.08, b0 - 0.08, top + 0.6, a1 + 0.08, b1 + 0.08, top + 0.72, mat(CONC_D, tex="panel"))
        box(x0 + t, y0 + t, top, x1 - t, y1 - t, top + 0.12, mat("#55534e", tex="roof"))
        zr = top + 0.12
        vent_unit(20.0, 3.0, 23.2, 5.6, zr, h=1.1)
        roof_hatch(26.8, 3.4, zr)
        for (vx, vy) in ((21.0, 9.0), (24.4, 7.6), (27.0, 6.6)):
            mushroom_vent(vx, vy, zr, r=0.42)
        # the name in letters on a steel frame along the front edge of the roof: nothing stands before it
        zs = top + 1.0
        for k in range(8):
            xx = x0 + 0.4 + k * (x1 - x0 - 0.8) / 7
            rod(xx, y1 - 0.5, zr, xx, y1 - 0.5, zs + 1.9, 0.055, dk)
            rod(xx, y1 - 0.5, zs + 1.6, xx, y1 - 1.7, zr, 0.045, dk)
        for zz in (zs, zs + 1.85):
            rod(x0 + 0.4, y1 - 0.5, zz, x1 - 0.4, y1 - 0.5, zz, 0.055, dk)
        text("ТИПОГРАФИЯ", x1 - 0.35, y1 - 0.44, zs + 0.1, 2.35, mat("#c83a30", tex="flat"), face="y", depth=0.16, width=x1 - x0 - 0.7)
        # entrance on the +Y side: steps, double doors, canopy on posts, name plate, lamp
        uc = (x0 + x1) / 2
        for k in range(3):
            box(uc - 1.6, y1 + 0.12, 0, uc + 1.6, y1 + 2.1 - k * 0.4, z0 * (k + 1) / 3, mat("#8c8a82", tex="panel"))
        for s_ in (-0.5, 0.5):
            sdoor("y", y1, uc + s_, z=z0, w=0.9, h=2.1, colour="#6a4a30", canopy=False, lamp=False)
        box(uc - 1.7, y1, z0 + 2.5, uc + 1.7, y1 + 1.8, z0 + 2.72, mat(CONC_D, tex="panel"))
        for s_ in (-1.45, 1.45):
            box(uc + s_ - 0.07, y1 + 1.55, z0, uc + s_ + 0.07, y1 + 1.69, z0 + 2.5, dk)
        box(uc - 0.12, y1 + 0.02, z0 + 2.25, uc + 0.12, y1 + 0.2, z0 + 2.42, mat("#ffe8b0", emit=0.9, tex="flat"))
        downpipe("x", x1, y1 - 0.3, 0.2, top)
        downpipe("y", y1, x0 + 0.2, 0.2, top)
        cat_ladder("x", x1, y0 + 0.35, 0.4, top + 0.6, cage=True)

    def dock():
        # (1, 1): the raised dock along the hall, its canopy, gates and hoist, reels of newsprint
        dx0, dx1, dy0, dy1, hd = 13.5, 18.2, 17.6, 31.0, 1.1
        box(dx0, dy0, 0, dx1, dy1, hd, mat("#8c8a82", tex="panel"))
        box(dx1, dy0, hd - 0.25, dx1 + 0.08, dy1, hd, mat(YELLOW, tex="flat"))
        for k in range(6):                                                  # rubber buffers
            box(dx1, dy0 + 1.0 + k * 2.3, 0.3, dx1 + 0.18, dy0 + 1.35 + k * 2.3, 0.8, mat("#242424"))
        gm = mat("#5c6c74", rough=0.6, metal=0.4, tex="metal")
        for u in (20.0, 24.6, 28.8):
            gate("x", 13.5, 0, u, hd, 2.6, 3.0, m=gm)
        cz = 5.0
        box(dx0, dy0 - 0.3, cz, dx1 - 0.9, dy1 + 0.2, cz + 0.22, mat("#7c8080", metal=0.4, tex="metal"))
        box(dx1 - 0.9, dy0 - 0.3, cz - 0.15, dx1 - 0.78, dy1 + 0.2, cz + 0.32, mat("#c0b8a4", tex="metal"))
        for k in range(4):
            yy = dy0 + 0.4 + k * (dy1 - dy0 - 0.8) / 3
            box(dx1 - 1.2, yy - 0.1, hd, dx1 - 1.0, yy + 0.1, cz, dk)
            rod(dx1 - 1.1, yy, cz - 1.0, dx0, yy, cz, 0.06, dk)
        for k in range(4):                                                  # steps down to the yard
            box(dx1 - 1.4, dy1 + k * 0.32, 0, dx1, dy1 + (k + 1) * 0.32, hd * (1 - (k + 1) / 5), mat("#8c8a82", tex="panel"))

    def yard():
        z = snow_sheet(G0, G0, 32 + G1 - 16, 32 + G1 - 16, seed=21, dirt=0.8)
        box(18.4, 15.6, z, 31.6, 31.8, z + 0.008, mat("#8a8780", tex="panel"))             # concrete apron
        jm = mat("#6c6a64", tex="flat")
        for k in range(1, 4):
            box(18.4 + k * 3.3 - 0.03, 15.6, z, 18.4 + k * 3.3 + 0.03, 31.8, z + 0.0085, jm)
            box(18.4, 15.6 + k * 4.0 - 0.03, z, 31.6, 15.6 + k * 4.0 + 0.03, z + 0.009, jm)
        blotches(19.0, 17.0, 31.0, 31.0, 7, ("#6a6760", "#76736c"), 31, z + 0.0095, s=(0.3, 1.0))
        # reels: standing on the dock and in the yard, wrapped in kraft paper, white ends, the core hole
        kr, wh, core = mat("#a8895e", tex="plaster"), mat("#dcd8cc", tex="plaster"), mat("#4c3c2c", tex="flat")

        def reel(x, y, z_, r=0.62, h=1.35, lying=None):
            if lying:
                p0, p1 = ((x - h / 2, y, z_ + r), (x + h / 2, y, z_ + r)) if lying == "x" else ((x, y - h / 2, z_ + r), (x, y + h / 2, z_ + r))
                d = (0.02, 0) if lying == "x" else (0, 0.02)
                limb(p0, p1, r, r, kr, n=18)
                limb(p1, (p1[0] + d[0], p1[1] + d[1], p1[2]), r * 0.95, r * 0.95, wh, n=18)
                limb((p1[0] + d[0], p1[1] + d[1], p1[2]), (p1[0] + 2 * d[0], p1[1] + 2 * d[1], p1[2]), r * 0.18, r * 0.18, core, n=8)
                return
            cyl(x, y, z_, z_ + h, r, kr, n=18)
            cyl(x, y, z_ + h, z_ + h + 0.02, r * 0.95, wh, n=18)
            cyl(x, y, z_ + h + 0.02, z_ + h + 0.03, r * 0.18, core, n=8)
        before = set(bpy.data.objects)
        for (yy, n) in ((22.2, 2), (23.6, 1), (26.6, 2), (28.0, 1)):
            for q in range(n):
                reel(17.4 - q * 1.35, yy, 1.1)
        for i in range(4):                                                  # a lying stack of reels on chocks
            reel(20.3 + i * 1.32, 30.5, z, lying="y")
        for i in range(3):
            reel(20.96 + i * 1.32, 30.5, z + 1.12, lying="y")
        reel(25.9, 29.3, z)
        reel(27.3, 30.4, z)
        from models.industry_vehicles import put, lvov
        put(lvov, 24.0, 27.2, 0.0, 180.0, scale=0.9)
        truck(21.3, 20.8, face="x", colour="#3c5c7c", body="#c8c4b8", sign="ПЕЧАТЬ", sign_col="#3c5c7c")
        truck(21.3, 24.4, face="x", colour="#5c6c4c", body="#b0ac9c", sign="ГАЗЕТЫ", sign_col="#8c3428")
        for o in _objs(before):
            o.name = NOSNOW + o.name
        for (lx, ly) in ((31.0, 17.0),):                                    # yard lamp
            box(lx, ly, 0, lx + 0.14, ly + 0.14, 6.5, dk)
            box(lx - 1.1, ly, 6.5, lx + 0.14, ly + 0.14, 6.62, dk)
            box(lx - 1.2, ly - 0.08, 6.38, lx - 0.7, ly + 0.22, 6.52, mat("#e8dcb0", emit=0.5, tex="flat"))
        drift(28.6, 30.7, 31.6, 31.7, h=0.45, seed=5)                       # what the plough left in the corner
        drift(30.6, 26.5, 31.6, 30.6, h=0.5, seed=6)
        # verge in front of the offices: dead grass, two young spruces
        box(30.2, 1.0, z, 31.7, 14.2, z + 0.01, mat("#6a6844", tex="roof"))
        from models.industry_vehicles import tree
        tree(31.0, 3.4, "sib_spruce", h=4.0, seed=4)
        tree(31.0, 9.8, "sib_spruce", h=3.4, seed=7)

    def site():
        snow_sheet(G0, G0, 32 + G1 - 16, 32 + G1 - 16, seed=22, dirt=0.8, colour="#7a7264")
    staged(stage, (hall, offices, dock), yard=yard, site=site)


# ---------------------------------------------------------------- snow variants the arctic grf replaces
# forest (2072-2077), kolkhoz (2106-2117), oil wells (2173-2179): master's temperate models, snowed on.

def _master(kind_, **kw):
    from models.industry import KINDS
    KINDS[kind_](**kw)


def snowy_spruce(x, y, h, seed=0):
    """The sub-arctic landscape's Siberian spruce under snow (models/climate_trees.py)."""
    from models.industry_vehicles import tree
    tree(x, y, "sib_spruce", h=h, seed=seed, snow=True)


def larch(x, y, h, seed=0):
    """The sub-arctic landscape's larch in winter: bare, snow along the boughs."""
    from models.industry_vehicles import tree
    ob = tree(x, y, "larch", h=h, seed=seed, snow=True)
    if ob:
        ob.name = NOSNOW + "larch"


@ckind()
def arctic_forest(age=3, seed=1):
    """Snowbound taiga: snow-laden spruce with a few bare larches; age 0..3 grows it."""
    rnd = _rand(seed * 13 + 1)
    hmax = (2.5, 6.0, 10.0, 14.0)[age]
    n = (14, 16, 18, 20)[age]
    pts = []
    tries = 0
    while len(pts) < n and tries < 400:
        tries += 1
        e = 0.3 + hmax * 0.21
        x, y = e + rnd() * (16 - 2 * e), e + rnd() * (16 - 2 * e)
        if all((x - a) ** 2 + (y - b) ** 2 > (2.6 if age >= 2 else 2.0) ** 2 for a, b in pts):
            pts.append((x, y))
    for i, (x, y) in enumerate(pts):
        h = hmax * (0.7 + rnd() * 0.3)
        if rnd() < 0.22 and age >= 1:
            larch(x, y, h * 1.05, seed=i)
        else:
            snowy_spruce(x, y, h, seed=i)


@ckind(snow=dict(min_area=0.08, min_width=0.15, full=True))
def arctic_felled():
    """A winter logging cut: stumps with snow caps, slash, stacked logs and a skidder."""
    _master("forest_felled")


@ckind(ground=True)
def arctic_forest_floor():
    """Snow on the forest floor: drifts, a ski track, needles and twigs poking through."""
    box(G0 - 1, G0 - 1, 0, G1 + 1, G1 + 1, 0.002, mat("#dfe2e4", tex="roof"))
    _speckle(0.5, 0.5, 15.5, 15.5, 10, ("#c4c8cc", "#b8bcc0", "#6c7458"), 4, z=0.003, s=(0.5, 2.2))
    for (a, b) in ((4.0, 4.3), (4.7, 5.0)):
        box(G0 - 1, a, 0.003, G1 + 1, b, 0.0035, mat("#c0c4c8", tex="flat"))


@ckind()
def arctic_farm(kind_="cow_shed", part=(0, 0)):
    """A kolkhoz building in the north: the temperate one, without snow (the game founds farms below the
    snow line only)."""
    _master(kind_)


@ckind(ground=True)
def arctic_farm_ground(v="yard", seed=1):
    """Kolkhoz grounds of the north (below the snow line, so without snow): thin tundra grass, trodden
    earth, brown ruts; the office's front garden with its path."""
    from models.industry import blotches
    A, B = G0 - 1, G1 + 1
    z = 0.002
    if v == "office":
        box(A, A, 0, B, B, z, mat("#66683c", tex="roof"))
        blotches(0.0, 0.0, 16.0, 16.0, 22, ("#5c5f34", "#727044", "#7a7450"), seed, z + 0.0008, s=(0.4, 1.4))
        box(A, 6.0, 0, B, 10.5, z + 0.003, mat("#8c8a84", tex="panel"))
        return
    box(A, A, 0, B, B, z, mat("#6c6448" if v == "yard" else "#5c5040", tex="roof"))
    blotches(0.3, 0.3, 15.7, 15.7, 26 if v == "yard" else 18, ("#645a40", "#767052", "#5e6038"), seed + 2, z + 0.0008, s=(0.4, 1.5))
    tm = mat("#4c4030", tex="roof")
    for (a, b) in ((5.0, 5.8), (9.5, 10.3)):
        box(A, a, 0, B, b, z + 0.003, tm)


@ckind(snow=True)
def arctic_pumpjack(phase=0):
    """Master's SK pumpjack in Western Siberia: snow on the beam and base, a heated instrument box
    (блок-бокс) beside it."""
    _master("pumpjack", phase=phase)
    # the heated box stands beside the base frame, clear of the frame, flow line and gate
    x0, y0, x1, y1 = 10.0, 5.0, 12.8, 8.2
    box(x0, y0, 0, x1, y1, 2.6, mat("#c8c4b8", rough=0.6, metal=0.3, tex="metal"))
    box(x1, 6.0, 0.2, x1 + 0.05, 7.0, 2.1, mat("#5c6070", metal=0.4))
    box(x0 - 0.1, y0 - 0.1, 2.6, x1 + 0.1, y1 + 0.1, 2.75, mat(STEEL_D))
    box(x0 + 0.5, y1, 1.6, x0 + 1.9, y1 + 0.06, 2.2, mat(RED, tex="flat"))


@ckind(ground=True)
def arctic_well_pad():
    """The pad round a Siberian well (the temperate pad's layout): tundra with old snow, the gravel
    square inside the fence, ploughed snow along it, an oil stain by the wellhead, the lorry ruts."""
    box(G0 - 1, G0 - 1, 0, G1 + 1, G1 + 1, 0.002, mat("#6c6a50", tex="roof"))
    blotches(0.0, 0.0, 16.0, 16.0, 24, ("#5e5e42", "#767456", "#c6cacb"), 11, 0.003, s=(0.25, 0.9))
    box(2.6, 2.0, 0, 14.6, 14.8, 0.006, mat("#8c8880", tex="roof"))
    _speckle(3.0, 2.4, 14.2, 14.4, 16, ("#a8a89f", "#9c9890", "#6c665c"), 21, z=0.007, s=(0.3, 0.9))
    _speckle(5.0, 10.5, 10.0, 14.4, 7, ("#1c1c1c", "#2c2824"), 3, z=0.008, s=(0.6, 2.0))
    for xx in (14.9, 16.3):
        box(xx - 0.2, -1.0, 0.004, xx + 0.2, 17.0, 0.0065, mat("#5c5850", tex="roof"))
