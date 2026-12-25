"""Sub-tropical industries as Soviet Central Asia (Uzbek, Turkmen SSR): ochre and whitewashed
concrete, panjara sun screens, blue tiled friezes and domes, aryks and pyramidal poplars.

Diamond mine (3 x 3), water supply (2 x 2), water tower, lumber mill (2 x 2), fruit orchard and the
kok-saghyz (Soviet rubber dandelion) plantation; plus the cotton kolkhoz and the oil wells the
tropic climate grf replaces.
"""
import math
import kit
from kit import box, cyl, cone, gable, hip, mat, text, rod, limb, ball, mesh
from models.industry import (beam, pipe, lattice, ribbon_windows, windows_on, gate, flat_roof, panel_wall, stack,
                             slogan, sign, fence, tank, roof_letters, wheel, _rand, _speckle, TILE,
                             CONC, CONC_D, RAW, SILICATE, BRICK, RUST, RUST_D, STEEL, STEEL_D, ROOF, SHIFER,
                             GLASS, RED, WHITE, YELLOW, CC)
from models.climate_industry_common import (ckind, staged, truck, flag, ganch_screen, tile_band, dome, poplar,
                                            fruit_tree, aryk, dust_sheet, G0, G1, OCHRE, OCHRE_D, CHALK, TILE_B,
                                            TILE_T, TILE_W, SAND, SAND_D, NOSNOW)
from models.industry_coal import heap, stockpile
from models.monuments import star

EARTH = "#a88c68"        # dry loess
PIT_FACE = "#8c6040"
PIT_BENCH = "#b89870"
BLUE_GROUND = "#6c7478"  # kimberlite


def ca_block(x0, y0, x1, y1, h, wall=CHALK, screens=True, band=True, roof=ROOF, floors=None, fh=3.3, z0=0.0):
    """A Central Asian concrete block: whitewashed or ochre walls, windows behind panjara screens,
    a frieze of blue tiles under a deep flat cornice."""
    box(x0, y0, z0, x1, y1, z0 + h, mat(wall, tex="plaster"))
    floors = floors or max(1, int((h - 0.6) / fh))
    for f in range(floors):
        z = z0 + 0.9 + f * fh
        windows_on("x", x0, y0, x1, y1, z, 1, fh, w=1.4, h=1.6, pitch=2.8, glass="#3c4458")
        windows_on("y", x0, y0, x1, y1, z, 1, fh, w=1.4, h=1.6, pitch=2.8, glass="#3c4458")
    if screens:
        n = max(1, int((y1 - y0 - 2.0) / 6.0))
        for k in range(n):
            u = y0 + 1.0 + (y1 - y0 - 2.0) * (k + 0.5) / n
            ganch_screen("x", x1, y1, u - 1.6, u + 1.6, z0 + 0.6, z0 + h - 1.0, out=0.35, cell=0.55)
        n = max(1, int((x1 - x0 - 2.0) / 6.0))
        for k in range(n):
            u = x0 + 1.0 + (x1 - x0 - 2.0) * (k + 0.5) / n
            ganch_screen("y", x1, y1, u - 1.6, u + 1.6, z0 + 0.6, z0 + h - 1.0, out=0.35, cell=0.55)
    if band:
        tile_band(x0, y0, x1, y1, z0 + h - 0.8, h=0.55)
    box(x0 - 0.6, y0 - 0.6, z0 + h, x1 + 0.6, y1 + 0.6, z0 + h + 0.45, mat(CHALK if wall != CHALK else "#d8d0bc", tex="plaster"))
    box(x0, y0, z0 + h + 0.45, x1, y1, z0 + h + 0.6, mat(roof, tex="roof"))
    return z0 + h + 0.6


def yard_dust(seed=1, colour="#c4ae88"):
    dust_sheet(seed=seed, colour=colour)


def site_dust(seed=1):
    dust_sheet(seed=seed, colour="#b09872", n=14)


# ---------------------------------------------------------------- diamond mine (3 x 3, gfx 91-99)

DM_PIT = (32.0, 32.0, 14.6, 14.6)


def dm_height(x, y, stage):
    cx, cy, ax, ay = DM_PIT
    u, v = (x - cx) / ax, (y - cy) / (ay * 0.82)
    th = math.atan2(v, u)
    r = (abs(u) ** 2.1 + abs(v) ** 2.1) ** (1 / 2.1)
    r *= 1.0 + 0.08 * math.sin(2 * th + 1.9) + 0.05 * math.sin(3 * th + 0.3) + 0.03 * math.sin(6 * th + 2.6)
    if stage == 0 or r >= 1.0:
        return 0.0
    d = (1.0 - r) * ax
    benches, step_h, band = ((1, 1.5, 4.0), (1, 1.5, 4.0), (4, 3.0, 2.6))[stage - 1]
    band *= 1.0 + 0.5 * math.cos(th - 0.8)             # the haul-road side terraced wide, the far wall steep
    k = int(d / band)
    f = d - k * band
    if k >= benches:
        return -benches * step_h
    return -(k + min(1.0, f / 1.2)) * step_h


_DM_CACHE = {}


def _dm_field(stage):
    """The whole 3 x 3 mine ground on the 0.125 m lattice: pit heights; the "wet" channel is the blue
    kimberlite at the bottom, the toe channel darkens the foot of each face."""
    if stage in _DM_CACHE:
        return _DM_CACHE[stage]
    import numpy as np
    from models.industry_pit import _grid
    X, Y, faces = _grid(G0 - 1.0, G0 - 1.0, 48.0 + G1 - 16.0 + 1.5, 48.0 + G1 - 16.0 + 1.5, 0.125)
    Z = np.vectorize(lambda x, y: dm_height(x, y, stage))(X, Y)
    Z = Z + np.where(Z < -0.05, 0.05 * np.sin(1.7 * X + 0.3) * np.sin(1.3 * Y + 1.1), 0.0)
    floor = Z.min()
    blue = np.clip((floor + 1.0 - Z) / 0.6, 0, 1) * (stage == 3)
    zero = np.zeros_like(Z)
    M = np.stack([zero, zero, zero, blue], -1)
    _DM_CACHE[stage] = (X, Y, faces, Z, M)
    return _DM_CACHE[stage]


@ckind(ground=True, window=True)
def diamond_pit(stage=3, part=(1, 1)):
    """One tile of the kimberlite pit (2 x 2 in the corner of the mine), or the bare ground round it:
    ochre benches, red-brown faces, the blue-grey kimberlite at the bottom, one continuous terrain seen
    through this tile's window (models/industry_pit.py window_terrain); a BelAZ on the rim road."""
    import bpy
    from models.industry_pit import window_terrain, window_finish, terrain_mat
    px, py = part
    x0, y0 = px * TILE + G0, py * TILE + G0
    before = set(bpy.data.objects)
    X, Y, faces, Z, M = _dm_field(stage)
    window_terrain(px, py, X, Y, faces, Z, M, terrain_mat("diamond"))
    if stage == 3:
        from models.industry_vehicles import put, belaz540
        put(belaz540, 30.0, 29.8, Z.min() + 0.06, 0.0, scale=0.62, load="ore")      # a laden BelAZ on the pit floor
    window_finish(before, px, py)


@ckind()
def dm_office(stage=3):
    """Tile (0, 0): the mine office, two storeys of whitewashed concrete behind sun screens, a blue
    tiled portal, the flag and two poplars."""
    def structure():
        top = ca_block(2.0, 2.0, 12.0, 14.0, 7.2)
        box(12.0, 6.0, 0, 13.2, 10.0, 8.4, mat(TILE_B, rough=0.25, tex="flat"))       # tiled portal (peshtak)
        from models.industry_detail import curtain
        curtain(13.15, 6.6, 13.25, 9.4, 0, 6.2, colour="#3c4458", pitch=0.9, row=1.55)
        box(13.2, 6.0, 7.0, 13.3, 10.0, 7.6, mat(TILE_W, tex="flat"))
        flag(10.0, 4.0, top, h=4.0)
        text("АЛМАЗЫ", 13.3, 6.3, 7.05, 0.5, mat(TILE_B, tex="flat"), face="x", depth=0.03, width=3.4)
        poplar(14.6, 2.0, 13.0, seed=1)
        poplar(14.6, 14.4, 12.0, seed=2)
    staged(stage, structure, yard=lambda: yard_dust(31), site=lambda: site_dust(31))


@ckind()
def dm_plant(stage=3):
    """Tile (0, 1): the concentrator (обогатительная фабрика): tall stepped ochre block with a sheeted
    top storey and a conveyor gallery coming up from the pit."""
    def structure():
        box(1.5, 1.5, 0, 13.0, 14.5, 12.0, mat(OCHRE, tex="plaster"))
        ribbon_windows("x", 1.5, 1.5, 13.0, 14.5, 3.0, 2.0, u0=2.5, u1=13.5)
        ribbon_windows("x", 1.5, 1.5, 13.0, 14.5, 7.5, 2.0, u0=2.5, u1=13.5)
        ribbon_windows("y", 1.5, 1.5, 13.0, 14.5, 3.0, 2.0, u0=2.5, u1=12.0)
        tile_band(1.5, 1.5, 13.0, 14.5, 11.0, h=0.5)
        flat_roof(1.5, 1.5, 13.0, 14.5, 12.0, parapet=0.4)
        box(3.0, 3.0, 12.0, 9.0, 10.0, 17.0, mat("#c0bcb0", metal=0.3, tex="metal"))
        flat_roof(3.0, 3.0, 9.0, 10.0, 17.0, parapet=0.3)
        ribbon_windows("x", 3.0, 3.0, 9.0, 10.0, 13.5, 1.6, u0=3.6, u1=9.4)
        beam((16.4, 8.0, 2.0), (9.0, 8.0, 14.0), 1.8, 1.8, mat("#b8b0a0", rough=0.6, metal=0.3, tex="metal"))
        lattice(13.6, 7.3, 14.6, 8.7, 0, 5.0, mat(RUST_D, metal=0.3, tex="metal"), t=0.07, step=2.5)
        stack(11.0, 12.0, 6.0, 0.4, 0.35, bands=False, z0=12.0, m=mat(STEEL, metal=0.4))
        sign("ФАБРИКА № 3", "y", 1.5, 14.5, 5.9, 12.9, 8.9, h=1.2, bg=None, fg="#5a3c28")
    staged(stage, structure, yard=lambda: yard_dust(32), site=lambda: site_dust(32))


@ckind()
def dm_crusher(stage=3):
    """Tile (0, 2): primary crusher on its ramp, an ore heap and the gallery up to the plant."""
    def structure():
        box(2.0, 2.0, 0, 9.0, 9.0, 8.0, mat("#c0b8a4", tex="panel"))
        flat_roof(2.0, 2.0, 9.0, 9.0, 8.0, parapet=0.3)
        tile_band(2.0, 2.0, 9.0, 9.0, 7.2, h=0.4, pattern=False)
        gate("x", 9.0, 9.0, 5.5, 0, 3.0, 3.6)
        # dump ramp for the trucks along +X
        mesh([(9.0, 10.0, 0), (16.4, 10.0, 0), (16.4, 14.5, 0), (9.0, 14.5, 0), (9.0, 10.0, 4.0), (9.0, 14.5, 4.0)],
             [(0, 3, 2, 1), (1, 2, 5, 4), (0, 1, 4), (3, 5, 2), (0, 4, 5, 3)], mat("#a89070", tex="roof"), "ramp")
        box(6.0, 10.0, 0, 9.0, 14.5, 5.0, mat(CONC_D, tex="panel"))
        beam((5.5, 2.0, 7.0), (5.5, -0.4, 9.5), 1.6, 1.6, mat("#b8b0a0", rough=0.6, metal=0.3, tex="metal"))
        stockpile(13.0, 4.5, 3.0, 2.2, "#7c6c5c", seed=6)
    staged(stage, structure, yard=lambda: yard_dust(33), site=lambda: site_dust(33))


@ckind()
def dm_sorting(stage=3):
    """Tile (1, 0): the X-ray sorting house (рентгенолюминесцентная сепарация): a closed white block
    with a guarded steel door, a tower and a fence round it."""
    def structure():
        top = ca_block(3.0, 3.0, 12.5, 12.0, 6.8, screens=False)
        box(5.0, 4.5, top, 9.0, 8.5, top + 5.0, mat(CHALK, tex="plaster"))
        tile_band(5.0, 4.5, 9.0, 8.5, top + 4.0, h=0.5)
        box(4.8, 4.3, top + 5.0, 9.2, 8.7, top + 5.3, mat(CHALK, tex="plaster"))
        windows_on("x", 5.0, 4.5, 9.0, 8.5, top + 1.0, 1, 3.0, w=1.0, h=1.4, pitch=2.0)
        box(12.5, 7.0, 0, 12.6, 8.6, 2.4, mat("#5c6470", metal=0.5, tex="metal"))
        fence(1.0, 1.0, 15.0, 15.0, h=2.2, sides="XY")
        for k in range(8):
            xx = 1.0 + k * 2.0
            rod(xx, 15.0, 2.2, xx + 2.0, 15.0, 2.2, 0.03, mat("#3c3c3c", tex="flat"))
        box(13.0, 13.0, 0, 14.4, 14.4, 2.6, mat("#8c7c5c", tex="wood"))      # guard hut
        box(12.8, 12.8, 2.6, 14.6, 14.6, 2.8, mat(ROOF))
    staged(stage, structure, yard=lambda: yard_dust(34), site=lambda: site_dust(34))


@ckind()
def dm_water(stage=3):
    """Tile (2, 0): process water: a steel tank with a blue band, pump house, settling basin."""
    def structure():
        tank(5.5, 5.5, 3.6, 7.0, m=mat("#c8c4b8", rough=0.5, metal=0.3, tex="metal"), stripe=TILE_B)
        box(10.0, 2.0, 0, 14.5, 7.5, 4.0, mat(CHALK, tex="plaster"))
        tile_band(10.0, 2.0, 14.5, 7.5, 3.2, h=0.4)
        flat_roof(10.0, 2.0, 14.5, 7.5, 4.0, parapet=0.3)
        gate("x", 14.5, 7.5, 4.5, 0, 1.4, 2.2)
        pipe((9.1, 5.5, 1.0), (10.0, 5.5, 1.0), 0.25, mat(STEEL, metal=0.4))
    def yard():
        yard_dust(35)
        box(3.0, 10.5, -0.05, 14.0, 15.0, 0.5, mat(CONC, tex="panel"))
        box(3.4, 10.9, 0.5, 13.6, 14.6, 0.52, mat("#5c7c84", rough=0.1, tex="flat"))
    staged(stage, structure, yard=yard, site=lambda: site_dust(35))


# ---------------------------------------------------------------- water supply (2 x 2) and water tower

@ckind()
def ws_pump(stage=3):
    """Artesian well pump house (gfx 118): whitewashed, a blue frieze, the wellhead with its valves,
    a transformer on a pole; on a concrete pad in the sand."""
    def structure():
        box(2.0, 2.0, 0, 14.0, 14.0, 0.25, mat(CONC, tex="panel"))
        top = ca_block(3.0, 3.0, 10.0, 9.5, 5.0, screens=True)
        dome(6.5, 6.25, top, 1.8, colour=TILE_T, drum=0.8)
        # wellhead and pipes
        cyl(12.0, 5.0, 0.25, 1.6, 0.35, mat("#5c6c84", metal=0.5), n=10)
        for z in (0.9, 1.4):
            cyl(12.0, 5.0, z, z + 0.08, 0.5, mat(RED, tex="flat"), n=10)
        pipe((12.0, 5.0, 1.0), (12.0, 16.4, 1.0), 0.28, mat("#6c7c94", metal=0.4))
        pipe((10.0, 7.0, 1.0), (12.0, 7.0, 1.0), 0.2, mat("#6c7c94", metal=0.4))
        box(3.5, 12.0, 0, 3.7, 12.2, 7.0, mat("#8c8a84", tex="panel"))
        box(3.2, 11.6, 4.0, 4.2, 12.6, 5.4, mat("#7c8078", metal=0.4))
    def yard():
        poplar(14.8, 14.8, 12.0, seed=4)
    staged(stage, structure, yard=yard)


@ckind()
def ws_reservoir(stage=3):
    """Water works (gfx 119): the covered clean-water reservoir, a concrete box banked with sown earth, its roof
    of precast slabs with gooseneck vents, the hatch house and gauge board; beside it the open settling basin
    in two lanes of water behind a concrete rim, with a railed footbridge, sluice gates and the inlet main."""
    from models.industry_detail import railing, door as sdoor, louvre, cat_ladder, flange_x, m_dark
    conc, cd = mat("#aaa698", tex="panel"), mat(CONC_D, tex="panel")
    dk = m_dark()
    water = mat("#3f7484", rough=0.12, tex="flat")
    blue = mat("#5c7890", rough=0.5, metal=0.4, tex="metal")

    def structure():
        # --- reservoir: sloped earth banks, a parapet, the slab roof
        x0, y0, x1, y1, h = 2.2, 1.6, 13.8, 7.4, 2.1
        earth = mat("#8a8250", tex="roof")
        o = 1.5
        lo = [(x0 - o, y0 - o + 0.6, 0), (x1 + o, y0 - o + 0.6, 0), (x1 + o, y1 + o - 0.2, 0), (x0 - o, y1 + o - 0.2, 0)]
        hi = [(x0, y0, h - 0.35), (x1, y0, h - 0.35), (x1, y1, h - 0.35), (x0, y1, h - 0.35)]
        mesh(lo + hi, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], earth, "bank")
        rnd = _rand(12)
        from models.treeplace import shrub
        for k in range(22):                                               # dry camel thorn and grass on the banks
            t, f = rnd(), 0.12 + 0.6 * rnd()
            z = (h - 0.35) * f
            px, py = (x1 + o * (1 - f), y0 + (y1 - y0) * t) if k % 2 else (x0 + (x1 - x0) * t, y1 + (o - 0.2) * (1 - f))
            shrub(px, py, z=z - 0.05, r=0.28 + 0.2 * rnd(), seed=60 + k, dry=0.4)
        box(x0, y0, h - 0.6, x1, y1, h, conc)
        for (a0, b0, a1, b1) in ((x0, y0, x1, y0 + 0.2), (x0, y1 - 0.2, x1, y1), (x0, y0 + 0.2, x0 + 0.2, y1 - 0.2), (x1 - 0.2, y0 + 0.2, x1, y1 - 0.2)):
            box(a0, b0, h, a1, b1, h + 0.3, cd)
        for k in range(1, 6):                                             # slab joints filled with bitumen
            xx = x0 + k * (x1 - x0) / 6
            box(xx - 0.05, y0 + 0.2, h, xx + 0.05, y1 - 0.2, h + 0.015, mat("#4c4a46", tex="flat"))
        box(x0 + 0.2, (y0 + y1) / 2 - 0.05, h, x1 - 0.2, (y0 + y1) / 2 + 0.05, h + 0.02, mat("#4c4a46", tex="flat"))
        for (vx, vy) in ((3.6, 2.9), (7.2, 2.9), (3.6, 6.0), (7.2, 6.0)):         # gooseneck vents on their curbs
            box(vx - 0.35, vy - 0.35, h, vx + 0.35, vy + 0.35, h + 0.25, cd)
            cyl(vx, vy, h + 0.25, h + 1.25, 0.13, blue, n=8)
            for q in range(5):
                a, b_ = math.pi * q / 5, math.pi * (q + 1) / 5
                limb((vx + 0.3 - 0.3 * math.cos(a), vy, h + 1.25 + 0.3 * math.sin(a)), (vx + 0.3 - 0.3 * math.cos(b_), vy, h + 1.25 + 0.3 * math.sin(b_)),
                     0.13, 0.13, blue, n=8)
            cyl(vx + 0.6, vy, h + 0.95, h + 1.25, 0.17, dk, n=8)
        # hatch house over the valve chamber, whitewashed, with its door towards the basin
        hx0, hy0, hx1, hy1 = 9.9, 2.6, 12.9, 6.0
        box(hx0, hy0, h, hx1, hy1, h + 2.5, mat(CHALK, tex="plaster"))
        box(hx0 - 0.25, hy0 - 0.25, h + 2.5, hx1 + 0.25, hy1 + 0.25, h + 2.72, cd)
        box(hx1, hy0, h + 2.1, hx1 + 0.05, hy1, h + 2.35, mat(TILE_B, tex="flat"))
        box(hx0, hy1, h + 2.1, hx1, hy1 + 0.05, h + 2.35, mat(TILE_B, tex="flat"))
        sdoor("y", hy1, 11.0, z=h, w=0.9, h=1.9, colour="#4c6478", canopy=False)
        louvre("x", hx1, hy0 + 0.5, hy0 + 1.7, h + 1.0, h + 1.7)
        text("ВОДА", hx1 + 0.06, hy0 + 1.95, h + 0.95, 0.75, mat(TILE_B, tex="flat"), face="x", depth=0.04, width=1.3)
        cat_ladder("x", x1, y1 - 0.9, 0.3, h, cage=False, m=dk)
        railing((x1 - 0.1, y0), (x1 - 0.1, y1), h + 0.3, h=0.8, m=blue, posts=1.6)
        railing((x0, y1 - 0.1), (x1, y1 - 0.1), h + 0.3, h=0.8, m=blue, posts=1.6)
        # --- settling basin: rim walls, two lanes of water, the dividing wall, a footbridge across
        bx0, by0, bx1, by1, hw = 1.0, 10.3, 14.4, 15.4, 1.0
        t = 0.4
        box(bx0, by0, 0, bx1, by1, 0.1, cd)
        for (a0, b0, a1, b1) in ((bx0, by0, bx1, by0 + t), (bx0, by1 - t, bx1, by1), (bx0, by0 + t, bx0 + t, by1 - t), (bx1 - t, by0 + t, bx1, by1 - t)):
            box(a0, b0, 0, a1, b1, hw, conc)
        ym = (by0 + by1) / 2
        box(bx0 + t, ym - 0.14, 0, bx1 - 2.4, ym + 0.14, hw - 0.04, conc)              # water turns round its open end
        box(bx0 + t, by0 + t, 0.1, bx1 - t, by1 - t, hw - 0.3, water)
        foam = mat("#7ea4aa", rough=0.3, tex="flat")
        for (fx, fy, w_) in ((2.4, 11.5, 1.6), (4.8, 11.9, 1.2), (8.0, 11.4, 1.8), (6.0, 14.2, 1.4), (10.2, 13.9, 1.6), (3.2, 13.6, 1.0)):
            box(fx, fy, hw - 0.3, fx + w_, fy + 0.06, hw - 0.296, foam)
        gm = mat("#6a6a64", rough=0.6, metal=0.4, tex="metal")
        box(6.6, by0, hw + 0.02, 7.5, by1, hw + 0.1, gm)
        for xx in (6.6, 7.5):
            railing((xx, by0 + 0.1), (xx, by1 - 0.1), hw + 0.1, h=0.9, m=mat(YELLOW, tex="flat"), posts=1.2)
        for yy in (11.5, 14.1):                                           # sluice gates with hand wheels at the +X end
            box(bx1 - t - 0.12, yy - 0.5, 0.3, bx1 - t, yy + 0.5, hw + 0.1, blue)
            for s_ in (-0.5, 0.5):
                box(bx1 - t - 0.1, yy + s_ - 0.05, hw, bx1 - t + 0.05, yy + s_ + 0.05, hw + 1.1, dk)
            box(bx1 - t - 0.1, yy - 0.55, hw + 1.1, bx1 - t + 0.05, yy + 0.55, hw + 1.2, dk)
            cyl(bx1 - t - 0.02, yy, hw, hw + 1.4, 0.04, dk, n=6)
            cyl(bx1 - t - 0.02, yy, hw + 1.4, hw + 1.45, 0.3, mat(RED, tex="flat"), n=12)
        limb((bx0 - 0.6, 11.4, 1.35), (bx0 + 1.0, 11.4, 1.35), 0.24, 0.24, blue, n=10)      # inlet main and its fall
        flange_x(bx0 + 0.2, 11.4, 1.35, 0.34, dk)
        limb((bx0 + 1.0, 11.4, 1.35), (bx0 + 1.3, 11.4, 0.75), 0.2, 0.14, foam, n=8)
        box(bx1, 12.5, 0.2, bx1 + 0.05, 13.1, 1.0, mat(WHITE, tex="flat"))                 # depth gauge
        for q in range(4):
            box(bx1 + 0.05, 12.5, 0.25 + q * 0.2, bx1 + 0.07, 12.8, 0.33 + q * 0.2, mat("#1c1c1c", tex="flat"))

    def yard():
        aryk(G0, 9.05, G1, 9.65, along="x", w=0.4)
    staged(stage, structure, yard=yard)


@ckind()
def water_tower(stage=3):
    """Water tower of the 1970s: a slender slip-formed concrete shaft that carries a wide, shallow saucer
    (an upturned cone under a flat dome, "a flying saucer on a pole"). Worn: rust runs from the rim, damp
    under the bowl, patched concrete, a faded blue band, a caged ladder and a railing on the roof."""
    from models.industry_detail import cat_ladder, door as sdoor, m_dark
    X, Y, N = 8.0, 8.0, 40
    conc = mat("#aca698", tex="panel")
    bowl = mat("#b4ae9e", tex="panel")
    damp = mat("#7c776a", tex="plaster")
    patch = mat("#c4bfb0", tex="plaster")
    rust, rust_l = mat("#7c4a2c", tex="plaster"), mat("#94694a", tex="plaster")
    blue = mat("#5f7f94", rough=0.8, tex="plaster")
    dk = m_dark()
    # (radius, z) of the bowl's skin from the shaft to the rim
    SKIN = [(1.35, 14.6), (2.0, 15.4), (4.3, 17.6), (6.5, 19.9), (7.3, 21.1)]

    def pt(r, a, z):
        return (X + r * math.cos(a), Y + r * math.sin(a), z)

    def skin(z):
        for (r0, z0), (r1, z1) in zip(SKIN, SKIN[1:]):
            if z <= z1:
                return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
        return SKIN[-1][0]

    def run(a, w, z1, z0, m, out=0.05):
        """A stain running down the bowl from z1 to z0, pointed at its lower end."""
        zs = [z1] + [z for (r, z) in reversed(SKIN) if z0 < z < z1] + [z0]
        v, f = [], []
        for k, z in enumerate(zs):
            h = w * (1.0 - 0.8 * k / (len(zs) - 1)) / 2 / max(skin(z), 1.0)
            v += [pt(skin(z) + out, a - h, z - out), pt(skin(z) + out, a + h, z - out)]
        for k in range(len(zs) - 1):
            f.append((2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1))
        mesh(v, f, m, "run")

    def structure():
        cyl(X, Y, 0, 0.5, 3.0, mat(CONC_D, tex="panel"), n=24)
        cyl(X, Y, 0.5, 1.6, 2.1, conc, n=24, r1=1.6)
        cyl(X, Y, 1.6, 14.6, 1.5, conc, n=24, r1=1.35)
        if stage < 3:                                     # under construction: the shaft alone in its scaffold
            cyl(X, Y, 14.6, 24.0, 1.4, conc, n=24)
            box(X - 4, Y - 4, 0, X + 4, Y + 4, 0.3, mat(CONC, tex="panel"))
            return
        for k in range(1, 7):                             # joints of the climbing formwork
            z = 1.6 + k * 2.0
            cyl(X, Y, z, z + 0.12, 1.55 - 0.012 * z, damp, n=24)
        for (r0, z0), (r1, z1) in zip(SKIN, SKIN[1:]):
            cyl(X, Y, z0, z1, r0, bowl, n=N, r1=r1)
        for k in range(20):                               # ribs of the bowl
            a = 2 * math.pi * k / 20
            for (r0, z0), (r1, z1) in zip(SKIN[1:-1], SKIN[2:-1]):
                rod(*pt(r0, a, z0), *pt(r1, a, z1), 0.09, conc)
        cyl(X, Y, 21.1, 22.0, 7.3, blue, n=N)              # rim with what is left of its paint
        cyl(X, Y, 21.95, 22.3, 7.45, conc, n=N)
        top = [(7.3, 22.3), (6.0, 23.2), (4.2, 24.0), (2.4, 24.5), (1.2, 24.6)]
        roof = mat("#8c897e", tex="roof")
        for (r0, z0), (r1, z1) in zip(top, top[1:]):
            cyl(X, Y, z0, z1, r0, roof, n=N, r1=r1)
        cyl(X, Y, 24.4, 25.7, 1.1, conc, n=16)             # hatch house, vent and obstruction lamp mast
        cyl(X, Y, 25.7, 25.9, 1.35, mat(CONC_D, tex="panel"), n=16)
        rod(X, Y, 25.9, X, Y, 28.4, 0.2, dk)              # thick enough to stay in the 8bpp sprite, the lamp with it
        rod(X - 0.6, Y, 27.4, X + 0.6, Y, 27.4, 0.05, dk)
        kit.glow(ball(X, Y, 28.3, 0.5, mat("#a03028", tex="flat")), "red_a", 1.1)             # obstruction light
        n = 24
        for k in range(n):                                # railing on the rim, two bays gone
            if k in (3, 11):
                continue
            a, b = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            rod(*pt(7.1, a, 22.3), *pt(7.1, a, 23.2), 0.035, dk)
            for z in (22.75, 23.2):
                rod(*pt(7.1, a, z), *pt(7.1, b, z), 0.03, dk)
        # wear: rust from the rim, lime and damp under it, patches on the shaft and bowl
        rnd = _rand(77)
        for k in range(34):
            a = math.radians(-65 + 220 * (k + 0.8 * rnd()) / 34)
            m = (rust, rust_l, damp, damp, damp)[int(rnd() * 5) % 5]
            w = 0.2 + 0.45 * rnd()
            run(a, w, 21.08, 15.6 + 4.5 * rnd(), m)
            if rnd() < 0.6:                               # the same run where it crosses the painted rim
                h = w / 2 / 7.3
                mesh([pt(7.35, a - h, 21.08), pt(7.35, a + h, 21.08), pt(7.35, a + h * 0.6, 21.95), pt(7.35, a - h * 0.6, 21.95)],
                     [(0, 1, 2, 3)], m, "run")
        for k in range(9):                                # damp drawn out below the joints of the shaft
            a = math.radians(-20 + 130 * (k + 0.6 * rnd()) / 9)
            z1 = 3.6 + 2.0 * int(rnd() * 5)
            h, hh, q = 0.05 + 0.09 * rnd(), 0.8 + 2.2 * rnd(), 1.56
            mesh([pt(q, a - h, z1), pt(q, a + h, z1), pt(q + 0.03, a + h * 0.2, z1 - hh), pt(q + 0.03, a - h * 0.2, z1 - hh)],
                 [(3, 2, 1, 0)], rust_l if k % 4 == 0 else damp, "run")
        for z in (5.0, 8.4, 11.8):                        # stair windows
            box(X + 1.3, Y - 0.25, z, X + 1.57, Y + 0.25, z + 0.8, mat("#3c4048", tex="flat"))
        cat_ladder("y", X, Y + 1.6, 2.4, 15.0)
        sdoor("x", X + 1.95, Y, z=0.5)
        # valve chamber and the main that leaves it
        box(11.6, 9.2, 0, 14.6, 12.6, 1.5, mat(CHALK, tex="plaster"))
        box(11.4, 9.0, 1.5, 14.8, 12.8, 1.8, mat(CONC_D, tex="roof"))
        sdoor("x", 14.6, 10.9, w=0.9, h=1.3, canopy=False, lamp=False)
        pipe((9.6, 10.4, 0.7), (11.6, 10.4, 0.7), 0.28, mat("#6c7c94", metal=0.4))
        pipe((13.0, 12.6, 0.6), (13.0, 16.2, 0.6), 0.28, mat("#6c7c94", metal=0.4))
        for z in (0.9, 1.2):
            cyl(13.0, 14.2, z, z + 0.08, 0.45, mat(RED, tex="flat"), n=10)

    def yard():
        fence_m = mat("#8c8a80", tex="panel")
        for k in range(5):                                # what is left of the concrete fence
            box(1.0, 1.0 + k * 2.9, 0, 1.25, 3.7 + k * 2.9, 1.5, fence_m)
            if k != 2:
                box(1.0 + k * 2.9, 1.0, 0, 3.7 + k * 2.9, 1.25, 1.5, fence_m)
        poplar(3.2, 13.4, 11.0, seed=8)
    staged(stage, structure, yard=yard)


# ---------------------------------------------------------------- lumber mill (2 x 2, gfx 125-128)

@ckind()
def lumber_mill(stage=3, part=(0, 0)):
    """Woodworking kombinat over 2 x 2 tiles: office and open saw shed (0, 0), the saw hall with its
    cyclones (0, 1), drying sheds (1, 0), the log yard (1, 1). Ochre brick, flat roofs on posts."""
    def structure():
        from models.industry_misc import log_stack, plank_stack
        # (0, 0): office and an open shed on posts
        top = ca_block(1.5, 1.5, 8.0, 14.0, 4.2, screens=True)
        box(9.0, 1.5, 0, 15.5, 14.5, 0.3, mat(CONC_D, tex="panel"))
        for (px_, py_) in ((9.3, 1.8), (15.2, 1.8), (9.3, 8.0), (15.2, 8.0), (9.3, 14.2), (15.2, 14.2)):
            box(px_ - 0.15, py_ - 0.15, 0.3, px_ + 0.15, py_ + 0.15, 5.0, mat("#7c6448", tex="wood"))
        box(8.8, 1.2, 5.0, 15.8, 14.8, 5.4, mat("#9c9c94", metal=0.3, tex="metal"))
        box(11.0, 5.0, 0.3, 13.6, 11.0, 2.0, mat("#4c5c58", metal=0.4))      # band saw
        limb((12.3, 3.0, 1.3), (12.3, 13.0, 1.3), 0.32, 0.3, mat("#a07c50", tex="wood"), n=8)
        # (0, 1): saw hall, ochre brick, roof lights, two cyclones
        box(1.5, 17.5, 0, 13.0, 30.5, 8.0, mat("#b08c64", tex="brick"))
        tile_band(1.5, 17.5, 13.0, 30.5, 7.2, h=0.45, pattern=False)
        flat_roof(1.5, 17.5, 13.0, 30.5, 8.0, parapet=0.4)
        ribbon_windows("x", 1.5, 17.5, 13.0, 30.5, 3.0, 2.4, u0=18.5, u1=29.5)
        ribbon_windows("y", 1.5, 17.5, 13.0, 30.5, 3.0, 2.4, u0=2.5, u1=12.0)
        gate("x", 13.0, 30.5, 24.0, 0, 3.4, 4.0)
        for (cx, cy) in ((4.0, 20.0), (7.0, 20.0)):
            cm = mat("#b0aca0", rough=0.5, metal=0.4, tex="metal")
            cyl(cx, cy, 10.5, 12.5, 0.9, cm, n=14)
            cyl(cx, cy, 8.0, 10.5, 0.25, cm, n=14, r1=0.9)
            pipe((cx, cy, 12.4), (cx, 26.0, 9.0), 0.25, cm)
        stack(10.5, 21.0, 14.0, 0.6, 0.45, bands=False, z0=0.0, m=mat("#8c6448", tex="brick"))
        # (1, 0): drying sheds, planks under flat roofs on posts
        for k, ya in enumerate((1.5, 8.8)):
            plank_stack(18.0, ya + 0.5, 30.0, ya + 5.6, 2.6, along="x")
            for xx in (17.6, 23.8, 30.4):
                for yy in (ya, ya + 6.2):
                    box(xx - 0.12, yy - 0.12, 0, xx + 0.12, yy + 0.12, 4.6, mat("#7c6448", tex="wood"))
            box(17.2, ya - 0.4, 4.6, 30.8, ya + 6.6, 4.9, mat("#9c9c94", metal=0.3, tex="metal"))
    def yard():
        from models.industry_misc import log_stack
        yard_dust(41)
        dust_sheet(16 + G0, 16 + G0, 16 + G1, 16 + G1, seed=42, colour="#b09872")
        log_stack(18.0, 17.5, 24.0, 30.5, 4, r=0.35, seed=3)
        log_stack(26.0, 18.0, 30.5, 25.0, 3, r=0.3, seed=4)
        truck(28.5, 28.5, face="x", colour="#3c6c8c", body="#7c7464", kind="logs")
        for k in range(4):
            poplar(17.0 + k * 4.0, 31.4, 11.0 + k % 2, seed=10 + k)
        dust_sheet(G0, 16 + G0, G1, 16 + G1, seed=43)
        dust_sheet(16 + G0, G0, 16 + G1, G1, seed=44)
    def site():
        for (ox, oy) in ((0, 0), (0, 16), (16, 0), (16, 16)):
            dust_sheet(ox + G0, oy + G0, ox + G1, oy + G1, seed=45 + ox + oy, colour="#b09872")
    staged(stage, structure, yard=yard, site=site)


# ---------------------------------------------------------------- plantations (every tile alike)

@ckind(ground=True)
def plantation_ground():
    """Irrigated loess of a plantation: furrows along y, wet in the bottoms, an aryk along the x edge."""
    box(G0 - 1, G0 - 1, 0, G1 + 1, G1 + 1, 0.002, mat("#9c7c58", tex="roof"))
    for k in range(9):
        yy = 0.9 + k * 1.75
        box(G0 - 1, yy, 0.002, G1 + 1, yy + 0.55, 0.003, mat("#6c5438", tex="roof"))
    aryk(G0, 14.6, G1, 15.4, along="x", w=0.4)


@ckind()
def orchard():
    """A kolkhoz orchard tile: apricot and apple trees in rows, trunks whitewashed against pests."""
    rnd = _rand(5)
    k = 0
    for i in range(3):
        for j in range(3):
            x, y = 2.8 + i * 5.2 + (rnd() - 0.5) * 0.4, 2.4 + j * 4.6 + (rnd() - 0.5) * 0.4
            fruit_tree(x, y, 3.2 + rnd() * 0.7, seed=k, fruit=("#d08830", "#b83c2c")[k % 2])
            limb((x, y, 0), (x, y, 0.9), 0.15, 0.13, mat("#e8e4dc", tex="flat"), n=6)
            k += 1
    for k in range(4):            # crates of fruit at a picking point
        box(7.0 + k * 0.7, 13.0, 0, 7.6 + k * 0.7, 13.6, 0.5, mat("#8c6c44", tex="wood"))
        box(7.05 + k * 0.7, 13.05, 0.5, 7.55 + k * 0.7, 13.55, 0.56, mat("#c87830", tex="flat"))


@ckind()
def kok_saghyz():
    """Rubber the Soviet way: rows of kok-saghyz (the Kazakh rubber dandelion) in flower, a windbreak of
    pyramidal poplars along the aryk."""
    rnd = _rand(9)
    lm = mat("#5c7c30", tex="roof")
    fm = mat("#e0c030", tex="flat")
    for k in range(8):
        yy = 1.2 + k * 1.75
        if yy > 13.6:
            break
        for i in range(11):
            x = 0.8 + i * 1.4 + (rnd() - 0.5) * 0.3
            ball(x, yy + 0.25, 0.18, 0.42, lm, sz=0.45, n=8)
            if rnd() < 0.6:
                ball(x + 0.1, yy + 0.2, 0.42, 0.13, fm, sz=0.6, n=6)
    # a low tamarisk hedge along the aryk (every plantation tile has one, so no tall poplars here)
    hm = [mat(c, tex="roof") for c in ("#5c6c44", "#6c7448", "#4c5c3c")]
    box(-0.5, 14.9, 0.0, 16.5, 15.4, 0.01, mat("#6c7070", rough=0.3, tex="flat"))        # aryk water
    for i in range(12):
        x = 0.6 + i * 1.35 + (rnd() - 0.5) * 0.4
        ball(x, 14.2 + (rnd() - 0.5) * 0.3, 0.7, 0.75 + rnd() * 0.25, hm[i % 3], sz=1.1, n=8)


# ---------------------------------------------------------------- cotton kolkhoz (gfx 33-38, tropic grf)

@ckind()
def cotton_office(part=(0, 0)):
    """Kolkhoz board («ПАХТАКОР», the cotton grower) over two tiles along y: a long whitewashed house with
    an aiwan of carved wooden columns along the +X side, a blue tiled portal, ganch screens, the flag."""
    x0, y0, x1, y1 = 3.5, 3.0, 11.5, 27.0
    top = ca_block(x0, y0, x1, y1, 4.6, screens=False)
    # aiwan: columns, a deep roof with a blue ceiling edge
    for k in range(9):
        yy = y0 + 0.6 + k * (y1 - y0 - 1.2) / 8
        limb((x1 + 2.6, yy, 0), (x1 + 2.6, yy, 4.2), 0.17, 0.13, mat("#8c6c48", tex="wood"), n=8)
        cyl(x1 + 2.6, yy, 3.9, 4.2, 0.3, mat("#8c6c48", tex="wood"), n=8)
    box(x1, y0, 0, x1 + 3.2, y1, 0.35, mat("#a8a090", tex="panel"))
    box(x1, y0 - 0.2, 4.2, x1 + 3.3, y1 + 0.2, 4.6, mat(TILE_T, tex="flat"))
    box(x1, y0 - 0.2, 4.6, x1 + 3.3, y1 + 0.2, 4.9, mat(CHALK, tex="plaster"))
    for k in range(4):
        u = y0 + 2.0 + k * 6.0
        ganch_screen("x", x1, y1, u, u + 2.6, 0.8, 3.6, cell=0.5)
    # portal in the middle
    pc = 15.0
    box(x1 + 3.3, pc - 2.2, 0, x1 + 4.0, pc + 2.2, 7.0, mat(TILE_B, rough=0.25, tex="flat"))
    box(x1 + 4.0, pc - 1.4, 0, x1 + 4.05, pc + 1.4, 5.0, mat("#5c3c20"))
    box(x1 + 4.0, pc - 2.2, 6.2, x1 + 4.1, pc + 2.2, 7.0, mat(TILE_W, tex="flat"))
    text("ПАХТАКОР", x1 + 4.1, pc - 1.9, 6.3, 0.55, mat(TILE_B, tex="flat"), face="x", depth=0.03, width=3.8)
    star(x1 + 4.1, pc, 5.6, 0.4, mat(RED, tex="flat"), face="x")
    flag(7.5, 15.0, top, h=4.5)
    box(x1 + 4.2, 20.0, 0, x1 + 4.4, 23.0, 2.4, mat(CC, tex="flat"))        # honour board
    for k in range(4):
        poplar(1.2, 1.5 + k * 9.0, 13.0 + k % 2, seed=20 + k)


@ckind()
def cotton_barn(stage=3):
    """Long saman (mud brick) barn with a flat earth roof, hay stored on it, a shade on posts, cattle."""
    box(2.5, 1.0, 0, 9.5, 15.0, 3.2, mat("#a88c68", tex="plaster"))
    box(2.3, 0.8, 3.2, 9.7, 15.2, 3.5, mat("#8c7454", tex="roof"))
    for k in range(4):
        box(3.0 + k * 1.6, 2.0, 3.5, 4.4 + k * 1.6, 13.0, 4.4 + (k % 2) * 0.3, mat("#b8a060", tex="roof"))
    for k in range(5):
        box(9.5, 1.8 + k * 2.9, 1.4, 9.55, 2.6 + k * 2.9, 2.2, mat("#3c3c3c", tex="flat"))
    box(9.5, 7.0, 0, 9.58, 9.0, 2.4, mat(CC, tex="flat"))
    for yy in (2.0, 8.0, 14.0):
        box(13.6, yy - 0.1, 0, 13.8, yy + 0.1, 2.8, mat("#7c6448", tex="wood"))
    box(9.5, 1.5, 2.8, 14.2, 14.5, 3.0, mat("#8c8478", metal=0.2, tex="roof"))
    rnd = _rand(4)
    for k in range(4):
        cx, cy = 11.5 + rnd() * 2.5, 3.0 + k * 3.0
        box(cx - 0.7, cy - 0.3, 0.6, cx + 0.7, cy + 0.3, 1.4, mat(("#6c4c34", "#3c3430", "#c8c0b0")[k % 3]))
        box(cx + 0.6, cy - 0.2, 1.0, cx + 1.0, cy + 0.2, 1.5, mat(("#6c4c34", "#3c3430", "#c8c0b0")[k % 3]))
        for (lx, ly) in ((cx - 0.5, cy), (cx + 0.5, cy)):
            box(lx - 0.08, ly - 0.08, 0, lx + 0.08, ly + 0.08, 0.6, mat("#3c3430"))


@ckind()
def cotton_machines():
    """Open machine shed on posts (naves) with tractors under it and a blue cotton picker in the yard."""
    from models.industry_farm import tractor
    for (px_, py_) in ((2.0, 1.5), (9.0, 1.5), (2.0, 7.5), (9.0, 7.5), (2.0, 13.5), (9.0, 13.5)):
        box(px_ - 0.18, py_ - 0.18, 0, px_ + 0.18, py_ + 0.18, 4.2, mat("#a8a090", tex="panel"))
    box(1.5, 1.0, 4.2, 9.5, 14.0, 4.5, mat("#9c9c94", metal=0.3, tex="metal"))
    tractor(5.0, 4.5, facing="x", colour="#3c5c9c")
    tractor(5.0, 10.5, facing="x")
    # cotton picker (Tashkent-built, blue with a big mesh bunker)
    from models.industry_vehicles import put, cotton_picker
    put(cotton_picker, 13.0, 7.5, 0.0, 90.0)


@ckind()
def cotton_khirman():
    """Khirman: the kolkhoz cotton yard, white heaps (bunts) of raw cotton under the sky, a trailer being
    unloaded, the weighing hut."""
    wm = mat("#ece8e0", tex="plaster")
    for (x, y, r, h, s) in ((5.0, 5.0, 3.6, 3.4, 1), (5.5, 12.0, 3.2, 3.0, 2), (12.0, 5.5, 2.6, 2.6, 3)):
        mesh_ = heap(x, y, r, h, wm, seed=s, sx=0.9, sy=1.2)
    box(10.5, 10.5, 0, 14.5, 14.5, 3.0, mat(CHALK, tex="plaster"))
    tile_band(10.5, 10.5, 14.5, 14.5, 2.4, h=0.35, pattern=False)
    box(10.3, 10.3, 3.0, 14.7, 14.7, 3.2, mat(ROOF, tex="roof"))
    box(14.5, 11.5, 0, 14.55, 12.8, 2.2, mat("#5c3c20"))
    box(14.6, 9.0, 0, 16.4, 15.0, 0.15, mat("#6c6c64", metal=0.4))           # weighbridge
    # trailer with cotton
    from models.industry_vehicles import put, cotton_trailer
    put(cotton_trailer, 12.2, 2.3, 0.0, 180.0)


@ckind()
def cotton_water():
    """Pump at the head of the kolkhoz canal: a steel water tank on a trestle, the pump house, poplars."""
    lattice(3.0, 3.0, 7.0, 7.0, 0, 9.0, mat("#5c6c6c", metal=0.4, tex="metal"), t=0.12, step=3.0)
    cyl(5.0, 5.0, 9.0, 12.5, 2.8, mat("#8c9c9c", metal=0.4, tex="metal"), n=20)
    cone(5.0, 5.0, 12.5, 13.4, 2.9, mat("#7c8c8c", metal=0.4), n=20)
    box(9.0, 3.0, 0, 13.5, 8.0, 3.6, mat(CHALK, tex="plaster"))
    tile_band(9.0, 3.0, 13.5, 8.0, 2.9, h=0.35, pattern=False)
    flat_roof(9.0, 3.0, 13.5, 8.0, 3.6, parapet=0.3)
    pipe((9.0, 5.0, 1.0), (5.0, 5.0, 1.0), 0.25, mat(STEEL, metal=0.4))
    pipe((5.0, 5.0, 1.0), (5.0, 5.0, 9.0), 0.25, mat(STEEL, metal=0.4))
    aryk(G0, 11.0, G1, 12.2, along="x", w=0.8)
    for k in range(4):
        poplar(1.5 + k * 4.2, 14.4, 11.0 + (k % 2) * 2.0, seed=30 + k)


# ---------------------------------------------------------------- oil wells (gfx 29-32, tropic grf)

@ckind()
def tropic_pumpjack(phase=0):
    """Master's SK pumpjack in Turkmenia, with a sun shade over the control cabinet."""
    from models.industry import KINDS
    KINDS["pumpjack"](phase=phase)
    for (xx, yy) in ((10.6, 2.4), (12.2, 2.4), (10.6, 4.2), (12.2, 4.2)):
        box(xx - 0.05, yy - 0.05, 0, xx + 0.05, yy + 0.05, 2.4, mat(STEEL_D))
    box(10.3, 2.1, 2.4, 12.5, 4.5, 2.5, mat("#b8b4a8", metal=0.3))
