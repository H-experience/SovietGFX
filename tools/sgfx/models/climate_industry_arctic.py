"""Sub-arctic industries: Kolyma gold mine (rudnik), pulp and paper mill, printing works, plus the
snow variants of the forest, kolkhoz and oil wells the arctic climate grf replaces.

Everything here wears snow: roofs, ledges and pipe tops get it from snowify() (build() does it for
kinds registered with snow=True), yards are trodden snow, heating mains run above ground on
supports and the bigger blocks stand on piles over the permafrost.
"""
import math
import bpy
from mathutils import Vector
import kit
from kit import box, cyl, cone, gable, hip, mat, text, rod, limb, ball, mesh
from models.industry import (beam, pipe, lattice, ribbon_windows, windows_on, gate, flat_roof, panel_wall, stack,
                             slogan, fence, tank, wheel, roof_letters, _rand, _speckle, _objs, bake, TILE,
                             CONC, CONC_D, RAW, SILICATE, BRICK, RUST, RUST_D, STEEL, STEEL_D, ROOF, SHIFER,
                             GLASS, DIRT, RED, WHITE, YELLOW, CC)
from models.climate_industry_common import (ckind, snowify, snow_sheet, drift, heat_main, piles, stilt_block, stair,
                                            corrugated, shed, hot_stack, steam, staged, construct, truck, flag,
                                            SNOW, SNOW_D, SNOW_DIRT, ALU, PANEL_N, CORR, CORR_D, NOSNOW, G0, G1)
from models.industry_coal import heap, stockpile

ROCK = "#4c4640"
ROCK_L = "#6c665c"
ICE = "#a4b4ba"
ROAD = "#8c8478"
SNOW_BENCH = "#c8c8c2"


def yard_snow(seed=1, dirt=0.6):
    snow_sheet(seed=seed, dirt=dirt)


def site_snow(seed=1):
    """A building site in winter: snow scraped off, frozen mud, a stack of piles waiting."""
    snow_sheet(seed=seed, dirt=0.8, colour="#b8b8b2")


# ---------------------------------------------------------------- gold mine (4 x 4, gfx 72-88)
# Column x = 0 holds the buildings (mill, ore yard, garages, AБК on piles), the other 3 x 4 tiles are
# the snow-filled open pit, a frozen tailings pond, the waste dump and the shaft with its headframe.

GM_PIT = (46.0, 24.0, 14.5, 20.0)          # centre x, y, half sizes
GM_POND = (24.5, 12.0, 5.0, 8.5)
GM_DUMP = (34.0, 50.0, 62.0, 62.0)
GM_ROADS = (((15.0, 36.0), (31.5, 36.0)), ((24.0, 36.0), (24.0, 54.0)), ((24.0, 54.0), (34.0, 56.0)))
HEAT_X = 14.4                               # the heating main along the buildings, tile-local x


def _seg_dist(p, a, b):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(p[0] - ax - t * dx, p[1] - ay - t * dy)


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


def gm_height(x, y, stage):
    """Height of the mine ground at industry point (x, y): pit benches, pond, dump."""
    cx, cy, ax, ay = GM_PIT
    u, v = (x - cx) / ax, (y - cy) / ay
    th = math.atan2(v, u)
    r = (abs(u) ** 2.2 + abs(v) ** 2.2) ** (1 / 2.2)
    r *= 1.0 + 0.09 * math.sin(2 * th + 0.7) + 0.06 * math.sin(3 * th + 2.1) + 0.03 * math.sin(7 * th + 0.4)
    z = 0.0
    if stage >= 1 and r < 1.0:
        d = (1.0 - r) * min(ax, ay)
        benches, step_h, band = ((1, 1.5, 4.0), (1, 1.5, 4.0), (3, 3.0, 3.4))[stage - 1]
        band *= 1.0 + 0.55 * math.cos(th - 2.4)        # benches wide on the haul-road side, steep opposite
        k = int(d / band)
        f = d - k * band
        if k >= benches:
            z = -benches * step_h
        else:
            z = -(k + min(1.0, f / 1.3)) * step_h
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


def gm_class(x, y, z, steep, stage):
    px, py, pa, pb = GM_POND
    if stage >= 1 and math.hypot((x - px) / pa, (y - py) / pb) < 1.0:
        return "ice"
    if stage >= 1 and z > -0.01 and any(_seg_dist((x, y), a, b) < 1.6 for a, b in GM_ROADS):
        return "road"
    if steep:
        return "rock" if z < 0.3 else "dump"
    if z < -0.3:
        return "bench"
    if z > 0.3:
        return "snow"
    return "snow"


_GM_CACHE = {}


def _gm_field(stage):
    """The mine field (columns x = 1..3) on the 0.125 m lattice: heights and masks (road, rut, -, ice)."""
    if stage in _GM_CACHE:
        return _GM_CACHE[stage]
    import numpy as np
    from models.industry_pit import _grid, _sm
    X, Y, faces = _grid(16.0 + G0 - 1.0, G0 - 1.0, 48.0 + G1 + 1.5, 48.0 + G1 + 1.5, 0.125)
    Z = np.vectorize(lambda x, y: gm_height(x, y, stage))(X, Y)
    dist = np.full(X.shape, 99.0)
    for (ax, ay), (bx, by) in GM_ROADS:
        dx, dy = bx - ax, by - ay
        t = np.clip(((X - ax) * dx + (Y - ay) * dy) / (dx * dx + dy * dy), 0, 1)
        dist = np.minimum(dist, np.hypot(X - ax - t * dx, Y - ay - t * dy))
    road = np.clip(1 - (dist - 1.4) / 0.4, 0, 1) * (Z > -0.01) * (stage >= 1)
    rut = np.exp(-((dist - 0.75) / 0.18) ** 2) * road
    px_, py_, pa, pb = GM_POND
    ice = (1 - _sm((np.hypot((X - px_) / pa, (Y - py_) / pb) - 0.96) / 0.06)) * (stage >= 1)
    fresh = np.vectorize(lambda x, y: gm_dump(x, y, stage)[1])(X, Y)
    M = np.stack([road, rut, np.clip(fresh * 1.6, 0, 1) * (1 - road), ice], -1)
    _GM_CACHE[stage] = (X, Y, faces, Z, M)
    return _GM_CACHE[stage]


@ckind(ground=True, window=True)
def gold_pit(stage=3, part=(1, 0)):
    """One tile of the mine field: the snow-filled pit, the frozen pond, the waste dump, haul roads, as
    one continuous terrain seen through this tile's window (models/industry_pit.py window_terrain); a
    shovel and BelAZ trucks in the pit, a dozer on the dump, the pad round the shaft on tile (1, 3)."""
    from models.industry_pit import window_terrain, window_finish, terrain_mat
    px, py = part
    x0, y0 = px * TILE + G0, py * TILE + G0
    before = set(bpy.data.objects)
    X, Y, faces, Z, M = _gm_field(stage)
    window_terrain(px, py, X, Y, faces, Z, M, terrain_mat("gold"))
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
    if stage == 3:
        from models.industry_vehicles import put, dozer, ekg5, belaz540
        floor = -3 * 3.0
        S = 0.62                     # machines to the set's compressed building scale
        put(ekg5, 46.0, 16.0, -9.0 + 0.05, 200.0, scale=S)
        put(belaz540, 50.5, 22.0, -9.0 + 0.05, 120.0, scale=S, load="ore")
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
        slogan("ЗОЛОТО — РОДИНЕ!", "y", 0, 15.4, 2.6, 11.6, 7.4, h=1.0)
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
        top = stilt_block(1.5, 2.0, 11.5, 14.5, 3, h0=1.6, fh=3.0, stripe="#8c3c30")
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
    snow_sheet(ox + G0, oy + G0, ox + G1, oy + G1, seed=py + 5, dirt=0.8, colour="#b8b8b2")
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
    sm = mat(SNOW, tex="plaster")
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

@ckind(snow=True)
def print_works(stage=3, part=(0, 0)):
    """The regional printing combine (обл. типография) over 2 x 2 tiles: editorial block with roof
    letters (0, 0), print hall with a sawtooth roof (1, 0), paper store (0, 1), loading yard (1, 1)."""
    def editorial():
        # (0, 0): five-storey editorial and office block with a glazed stair tower
        stilt_block(1.5, 2.0, 15.0, 15.0, 5, h0=1.2, fh=3.0, wall="#b8b0a0", stripe=CC)
        from models.industry_detail import curtain
        curtain(12.0, 12.0, 15.6, 15.6, 0, 18.2, colour="#4c5462", row=1.5)
        box(12.1, 12.1, 0, 15.5, 15.5, 18.1, mat(RAW, tex="panel"))     # stair core: caps the cut tower in the stages
        for z in range(2, 18, 3):
            box(12.0, 12.0, z, 15.65, 15.65, z + 0.2, mat("#d8d4c8", tex="flat"))
        roof_letters("ТИПОГРАФИЯ", 14.0, 2.5, 11.5, 16.7, h=2.0)

    def hall():
        # (1, 0): print hall, sheeted walls, sawtooth roof with north lights
        x0, y0, x1, y1 = 16.0, 1.5, 31.0, 15.0
        panel_wall(x0, y0, x1, y1, 0, 8.0, wall="#a8a498")
        ribbon_windows("x", x0, y0, x1, y1, 3.0, 2.6, u0=2.5, u1=14.0)
        box(x0, y1, 6.6, x1, y1 + 0.08, 7.2, mat(CC, tex="flat"))
        for k in range(5):
            xa = x0 + k * 3.0
            mesh([(xa, y0, 8.0), (xa + 3.0, y0, 8.0), (xa + 3.0, y1, 8.0), (xa, y1, 8.0),
                  (xa, y0, 10.2), (xa, y1, 10.2)], [(0, 1, 2, 3), (1, 4, 5, 2), (0, 4, 1), (3, 2, 5), (0, 3, 5, 4)],
                 mat(SHIFER, tex="roof"), "saw")
            box(xa - 0.05, y0, 8.0, xa + 0.05, y1, 10.2, mat("#5c6472", rough=0.1, tex="flat"))
        windows_on("y", x0, y0, x1, y1, 2.6, 1, 3.0, w=2.0, h=3.4, pitch=3.0)

    def store():
        # (0, 1): paper store, a long low block with a loading ramp on its +Y side
        panel_wall(2.0, 17.0, 14.0, 29.0, 0, 6.5, wall="#a8a498")
        flat_roof(2.0, 17.0, 14.0, 29.0, 6.5, parapet=0.4)
        box(2.0, 29.0, 0, 14.0, 31.0, 1.2, mat(CONC_D, tex="panel"))
        box(2.0, 29.0, 3.8, 14.0, 31.4, 4.1, mat("#7c8080", metal=0.4))
        for k in range(3):
            gate("y", 14.0, 29.0, 4.5 + k * 3.5, 1.2, 2.4, 2.6)
        heat_main((16.0, 18.0), (16.0, 30.0), z=1.0, n=2)
    def yard():
        z = snow_sheet(0 + G0, 0 + G0, 32 + G1 - 16, 32 + G1 - 16, seed=21, dirt=0.8)
        box(17.0, 16.5, z, 32.0 + G1 - 16, 31.5, z + 0.01, mat("#9c9a94", tex="roof"))     # cleared yard
        for (x, y) in ((20.0, 19.0), (21.4, 19.0), (20.7, 20.3)):
            cyl(x, y, 0, 1.6, 0.6, mat("#e4e0d4", tex="plaster"), n=14)
        truck(26.0, 22.0, face="y", colour="#3c5c7c", body="#c8c4b8", sign="ПЕЧАТЬ", sign_col="#3c5c7c")
        truck(29.0, 27.0, face="x", colour="#5c6c4c", body="#c8c4b8")
        drift(17.5, 30.0, 31.5, 31.6, h=0.7, seed=5)
        drift(30.0, 16.5, 31.6, 26.0, h=0.7, seed=6)
        for (lx, ly) in ((18.0, 29.0), (30.0, 18.0)):
            box(lx, ly, 0, lx + 0.12, ly + 0.12, 6.0, mat(STEEL_D))
            box(lx, ly, 6.0, lx + 1.0, ly + 0.3, 6.2, mat(STEEL_D))
    def site():
        snow_sheet(0 + G0, 0 + G0, 32 + G1 - 16, 32 + G1 - 16, seed=22, dirt=0.8, colour="#b8b8b2")
    staged(stage, (editorial, hall, store), yard=yard, site=site)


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


@ckind(snow=dict(min_area=0.08, min_width=0.15))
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


@ckind(snow=True)
def arctic_farm(kind_="cow_shed", part=(0, 0)):
    """A kolkhoz building of master's in winter: snow on the roofs, drifts against the walls."""
    _master(kind_)
    if kind_ == "kolkhoz_office":
        drift(14.5, 26.0, 16.2, 31.5, h=0.5, seed=3)
    elif kind_ in ("cow_shed", "machine_yard"):
        drift(0.5, 0.5, 2.2, 15.0, h=0.6, seed=4)


@ckind(ground=True)
def arctic_farm_ground(v="yard", seed=1):
    """Kolkhoz grounds of the north (farms stay below the snow line): frozen mud and dead grass with
    patches of old snow, brown ruts; the office's front garden with a cleared path."""
    A, B = G0 - 1, G1 + 1
    z = 0.002
    snowp = ("#d8dcde", "#c8ccd0")
    if v == "office":
        box(A, A, 0, B, B, z, mat("#6c6c48", tex="roof"))
        box(A, 6.0, 0, B, 10.5, z + 0.001, mat("#8c8a84", tex="panel"))
        _speckle(0.5, 0.5, 15.5, 15.5, 12, snowp + ("#5c5c3c",), seed, z=z + 0.0008, s=(0.8, 2.4))
        return
    box(A, A, 0, B, B, z, mat("#6c6450" if v == "yard" else "#5c5040", tex="roof"))
    tm = mat("#4c4030", tex="roof")
    for (a, b) in ((5.0, 5.8), (9.5, 10.3)):
        box(A, a, 0, B, b, z + 0.0012, tm)
    _speckle(1.0, 1.0, 15.0, 15.0, 12 if v == "yard" else 8, snowp + ("#7c7058",), seed + 2,
             z=z + 0.0015, s=(0.8, 2.6))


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
    _speckle(0.5, 0.5, 15.5, 15.5, 26, ("#d8dcde", "#c8ccd0"), 11, z=0.003, s=(0.4, 1.2))
    box(2.6, 2.0, 0, 14.6, 14.8, 0.006, mat("#8c8880", tex="roof"))
    _speckle(3.0, 2.4, 14.2, 14.4, 16, ("#c8ccd0", "#9c9890", "#6c665c"), 21, z=0.007, s=(0.3, 0.9))
    _speckle(5.0, 10.5, 10.0, 14.4, 7, ("#1c1c1c", "#2c2824"), 3, z=0.008, s=(0.6, 2.0))
    for xx in (14.9, 16.3):
        box(xx - 0.2, -1.0, 0.004, xx + 0.2, 17.0, 0.0065, mat("#5c5850", tex="roof"))
