"""Steel mill (integrated metallurgical kombinat), redone as one works.

OpenTTD builds the steel mill from two units (table/build_industry.h):
- the blast furnace unit, 2 x 1 along x (gfx 56 at x = 0, gfx 57 at x = 1), placed three or four times
  side by side along y: here one blast furnace with its cast house, furnace tower, skip incline and
  dust catcher on the first tile, its three Cowper stoves, the stove chimney and the turbo-blower house
  on the second, joined by the hot-blast main. Placed in a row, the units read as a blast-furnace line;
- the steel shop, 2 x 2 (gfx 52-55): the oxygen-converter shop over (0, 0)-(0, 1) with its gas cleaning
  stack, the rolling mill over (1, 0), the slab and coil yard on (1, 1) (ground sprite only).
A hot-metal track runs along y through every furnace tile and the converter shop (local x = TRK_X),
so the torpedo cars' line joins from unit to unit and into the converter shop.
Everything stays inside its tiles; multi-tile parts are cut at the tile edges by build(part=...).
"""
import math
from kit import box, cyl, cone, gable, mat, rod, limb, ball, mesh
from models.industry import (kind, gkind, beam, lattice, ribbon_windows, windows_on, gate, flat_roof, stack,
                             slogan, _speckle, _rand, TILE, CONC, CONC_D, BRICK, RUST, RUST_D, STEEL, STEEL_D,
                             SHIFER, RED, WHITE, CC)
from models.industry_heavy import rusty_hall, SOOT

TRK_X = 13.3                   # hot-metal track along y (rail centre), in every furnace and shop-column-0 tile
GAUGE = 1.524
SHELL = "#5a4c44"              # furnace shell: soot-dark rusty steel
STOVE = "#78706a"


def m_shell():
    return mat(SHELL, rough=0.6, metal=0.45, tex="metal")


def m_rust():
    return mat(RUST, rough=0.65, metal=0.35, tex="metal")


def m_frame():
    return mat("#4a4440", rough=0.6, metal=0.5, tex="metal")


def track_y(x, z=0.002, y0=-1.0, y1=TILE + 1.0, sleepers=True):
    """A standard broad-gauge track along y at rail centre x (ground level)."""
    a, b = x - GAUGE / 2, x + GAUGE / 2
    if sleepers:
        box(a - 0.9, y0, z, b + 0.9, y1, z + 0.03, mat("#6c665c", tex="roof"))           # ballast bed
        n = int((y1 - y0) / 0.8)
        for k in range(n):
            yy = y0 + k * 0.8 + 0.2
            box(a - 0.6, yy, z + 0.03, b + 0.6, yy + 0.26, z + 0.12, mat("#4c3c2c", tex="wood"))
    for xx in (a, b):
        box(xx - 0.05, y0, z + 0.12, xx + 0.05, y1, z + 0.26, mat("#8c8c88", metal=0.7, tex="flat"))


def torpedo(x, y, n_len=7.0):
    """Torpedo (mixer) ladle car on the track along y: a long refractory-lined vessel on two bogies."""
    dk = mat("#2c2a28", rough=0.7, metal=0.4)
    for by in (y - n_len / 2 + 0.9, y + n_len / 2 - 0.9):
        box(x - 1.0, by - 0.9, 0.26, x + 1.0, by + 0.9, 0.95, dk)
        for s in (-1, 1):
            limb((x + s * 0.62, by - 0.5, 0.5), (x + s * 0.62, by - 0.5, 0.5001), 0.42, 0.42, dk, n=10)
    box(x - 1.15, y - n_len / 2 + 0.2, 0.95, x + 1.15, y + n_len / 2 - 0.2, 1.25, dk)
    vm = mat("#4c3e36", rough=0.55, metal=0.5, tex="metal")
    limb((x, y - n_len / 2 + 1.0, 2.2), (x, y + n_len / 2 - 1.0, 2.2), 1.25, 1.25, vm, n=16)
    limb((x, y - n_len / 2 + 1.0, 2.2), (x, y - n_len / 2 + 0.1, 2.2), 1.25, 0.6, vm, n=16)
    limb((x, y + n_len / 2 - 1.0, 2.2), (x, y + n_len / 2 - 0.1, 2.2), 1.25, 0.6, vm, n=16)
    for yy in (y - 1.6, y + 1.6):
        limb((x, yy, 2.2), (x, yy + 0.18, 2.2), 1.32, 1.32, mat("#3a302a", metal=0.5), n=16)
    box(x - 0.55, y - 0.6, 3.35, x + 0.55, y + 0.6, 3.5, mat("#ff7428", emit=3.0, tex="flat"))   # hot mouth
    box(x - 0.7, y - 0.75, 3.2, x + 0.7, y + 0.75, 3.36, mat("#2a2420", metal=0.4))


# ---------------------------------------------------------------- blast furnace unit (2 x 1)

@kind
def bf_unit():
    """Blast furnace (tile 0, x 0..16) and its stoves (tile 1, x 16..32). Built with part=(0|1, 0)."""
    sh, rm, fr = m_shell(), m_rust(), m_frame()
    fx, fy = 6.0, 7.6
    # ---- cast house: low corrugated hall round the furnace base, open to the track at +X
    rusty_hall(1.0, 1.4, 11.2, 14.6, 8.0, lantern=False, cc_band=True)
    gable(1.0, 1.4, 11.2, 14.6, 8.3, 1.4, mat(SOOT, tex="roof"), along="y", over=0.2)
    # tapping floor canopy over the track, on steel columns; the runners' glow under it
    box(11.2, 3.0, 6.6, 15.4, 12.2, 6.9, mat(SOOT, tex="roof"))
    for yy in (3.3, 7.6, 11.9):
        box(15.0, yy - 0.15, 0, 15.3, yy + 0.15, 6.6, fr)
    box(11.2, 5.6, 0.6, 11.26, 9.6, 3.2, mat("#ff7020", emit=3.5, tex="flat"))         # tap hole doorway
    box(11.26, 7.2, 0.6, 12.4, 8.0, 0.9, mat("#ff8a30", emit=3.0, tex="flat"))         # iron runner
    # ---- the furnace: bosh, shaft and throat, a rusty shell with cooling-plate rings
    cyl(fx, fy, 8.0, 13.0, 4.0, sh, n=24, r1=4.3)
    cyl(fx, fy, 13.0, 29.0, 4.3, sh, n=24, r1=3.2)
    cyl(fx, fy, 29.0, 31.5, 3.2, rm, n=24, r1=2.4)
    for z in (10.0, 14.0, 18.0, 22.0, 26.0):
        r = 4.3 - (z - 13.0) / 16.0 * 1.1 if z > 13 else 4.0 + (z - 8.0) / 5.0 * 0.3
        cyl(fx, fy, z, z + 0.3, r + 0.08, mat("#3c3430", metal=0.5), n=24)
    # tuyere stocks: the bustle main ring and the blowpipes down to the hearth
    for k in range(16):
        a0, a1 = 2 * math.pi * k / 16, 2 * math.pi * (k + 1) / 16
        limb((fx + 5.0 * math.cos(a0), fy + 5.0 * math.sin(a0), 13.5),
             (fx + 5.0 * math.cos(a1), fy + 5.0 * math.sin(a1), 13.5), 0.5, 0.5, rm, n=8, smooth=False)
    for k in range(10):
        a = 2 * math.pi * (k + 0.5) / 10
        limb((fx + 5.0 * math.cos(a), fy + 5.0 * math.sin(a), 13.3), (fx + 4.1 * math.cos(a), fy + 4.1 * math.sin(a), 10.0),
             0.14, 0.14, rm, n=5, smooth=False)
    # furnace tower: the square steel frame round the shaft carrying the top, with platforms
    t0 = 4.9
    lattice(fx - t0, fy - t0, fx + t0, fy + t0, 8.3, 36.0, fr, t=0.16, step=3.6, faces="XY")
    for z in (17.0, 25.0, 31.5):
        box(fx - t0, fy - t0, z - 0.2, fx + t0, fy + t0, z, mat("#3c3a38", metal=0.5, tex="metal"))
        for (a0, b0, a1, b1) in ((fx + t0 - 0.05, fy - t0, fx + t0, fy + t0), (fx - t0, fy + t0 - 0.05, fx + t0, fy + t0)):
            box(a0, b0, z + 1.0, a1, b1, z + 1.08, mat("#c8a030", tex="flat"))       # yellow handrails
    # top: bell hopper housing, the four uptakes joining into the downcomer, bleeder valves
    cyl(fx, fy, 31.5, 35.0, 1.6, rm, n=16)
    box(fx - 2.0, fy - 2.0, 35.0, fx + 2.0, fy + 2.0, 37.0, mat("#6c645c", rough=0.6, metal=0.4, tex="metal"))
    for a in (0.785, 2.356, 3.927, 5.498):
        px, py = fx + 2.6 * math.cos(a), fy + 2.6 * math.sin(a)
        limb((px, py, 30.0), (fx + 1.2 * math.cos(a), fy + 1.2 * math.sin(a), 40.0), 0.5, 0.5, rm, n=10)
    cyl(fx, fy, 39.5, 41.0, 1.4, rm, n=12)
    for (bx, by) in ((fx + 0.8, fy - 0.6), (fx - 0.6, fy + 0.8)):
        cyl(bx, by, 41.0, 44.0, 0.3, rm, n=8)
        cyl(bx, by, 44.0, 44.4, 0.45, mat(STEEL_D), n=8)
    # downcomer to the dust catcher at the +Y side
    dx_, dy_ = 2.6, 12.6
    limb((fx - 0.4, fy + 0.6, 40.5), (dx_, dy_, 22.5), 0.75, 0.75, rm, n=12)
    cyl(dx_, dy_, 8.3, 20.0, 1.9, mat("#6c5c50", rough=0.6, metal=0.4, tex="metal"), n=18)
    cone(dx_, dy_, 20.0, 22.8, 1.9, mat("#6c5c50", rough=0.6, metal=0.4, tex="metal"), n=18)
    limb((dx_, dy_, 12.0), (dx_ - 2.3, dy_, 12.0), 0.6, 0.6, rm, n=10)                 # clean gas main to the back
    # skip incline: a lattice girder from the stockhouse bunkers at the back (-X) up to the top
    p0, p1 = (fx - 1.6, fy - 0.4, 37.0), (0.2, fy - 0.4, 9.0)
    beam((p0[0], p0[1] - 0.9, p0[2]), (p1[0], p1[1] - 0.9, p1[2]), 0.25, 0.9, fr)
    beam((p0[0], p0[1] + 0.9, p0[2]), (p1[0], p1[1] + 0.9, p1[2]), 0.25, 0.9, fr)
    for k in range(7):
        t = (k + 0.5) / 7
        p = (p0[0] + (p1[0] - p0[0]) * t, p0[1], p0[2] + (p1[2] - p0[2]) * t)
        rod(p[0], p[1] - 0.9, p[2] + 0.9, p[0], p[1] + 0.9, p[2] + 0.9, 0.08, fr)
    box(fx - 2.5, fy - 1.0, 33.0, fx - 1.6, fy + 0.2, 34.4, mat("#8c7c40", metal=0.4))     # the skip car near the top
    # ---- hot-blast main: from the bustle ring across to the stoves on the next tile
    hb = mat("#8c8478", rough=0.6, metal=0.3, tex="metal")                               # insulated, light
    limb((fx + 4.8, fy, 13.5), (18.6, fy, 13.5), 0.85, 0.85, hb, n=14)
    for xx in (12.5, 15.2):
        box(xx - 0.2, fy - 0.2, 6.9 if xx < 15 else 0.0, xx + 0.2, fy + 0.2, 12.7, fr)
    # ---- tile (1, 0): three Cowper stoves in a row along y
    sx = 21.2
    sm = mat(STOVE, rough=0.6, metal=0.4, tex="metal")
    limb((18.6, 2.6, 13.5), (18.6, 13.4, 13.5), 0.85, 0.85, hb, n=14)                   # stove manifold
    for yy in (2.4, 13.6):
        ball(18.6, yy, 13.5, 0.86, hb, n=12)
    for sy in (3.4, 8.0, 12.6):
        cyl(sx, sy, 0, 24.0, 2.05, sm, n=22)
        ball(sx, sy, 24.0, 2.05, sm, sz=0.75, n=20)
        cyl(sx, sy, 22.6, 23.2, 2.09, mat(CC), n=22)
        for z in (5.0, 10.0, 15.0, 20.0):
            cyl(sx, sy, z, z + 0.15, 2.1, mat("#4a4440", metal=0.5, tex="flat"), n=22)
        limb((sx - 2.0, sy, 13.5), (18.6, sy, 13.5), 0.55, 0.55, hb, n=10)              # hot-blast valve branch
        cyl(sx, sy, 26.0, 27.2, 0.35, rm, n=8)                                           # dome vent
        limb((sx + 1.9, sy, 2.2), (25.0, sy, 2.2), 0.55, 0.55, rm, n=10)                  # chimney valve to the flue
        limb((sx + 1.6, sy, 5.5), (24.4, sy, 5.5), 0.4, 0.4, sm, n=8)                     # burner / gas inlet
    # service platforms round the stoves at the hot-blast valves
    box(sx - 2.6, 1.0, 12.0, sx + 2.6, 15.0, 12.15, mat("#3c3a38", metal=0.5, tex="metal"))
    box(sx + 2.55, 1.0, 13.1, sx + 2.6, 15.0, 13.16, mat("#c8a030", tex="flat"))
    for yy in (1.2, 5.7, 10.3, 14.8):
        box(sx + 2.4, yy - 0.12, 0, sx + 2.6, yy + 0.12, 12.0, fr)
    # flue duct along y to the stove chimney
    box(24.6, 1.0, 0, 26.0, 14.0, 3.2, mat(BRICK, tex="brick"))
    stack(28.4, 3.2, 44.0, 1.55, 1.05, z0=0.0, m=mat("#8c8478", tex="panel"))
    box(26.0, 2.4, 0, 28.0, 4.0, 2.6, mat(BRICK, tex="brick"))
    # turbo-blower house: brick, tall windows, gable roof, the cold-blast pipe into the stoves
    bx0, by0, bx1, by1 = 26.6, 6.6, 31.4, 15.2
    box(bx0, by0, 0, bx1, by1, 7.0, mat("#8c5444", tex="brick"))
    gable(bx0, by0, bx1, by1, 7.0, 1.6, mat(SHIFER, tex="roof"), along="y", over=0.25)
    windows_on("x", bx0, by0, bx1, by1, 1.6, 1, 0, w=1.2, h=4.2, pitch=2.1, frame="#5c5c58")
    windows_on("y", bx0, by0, bx1, by1, 1.6, 1, 0, w=1.2, h=4.2, pitch=2.1, frame="#5c5c58")
    limb((bx0, 9.0, 5.0), (sx + 2.0, 9.0, 5.0), 0.5, 0.5, sm, n=10)
    # gravel and a dump of skulls by the blower house
    from models.industry_coal import stockpile
    stockpile(30.0, 3.0, 1.4, 0.8, "#3c3634", seed=7, lumps=10)


# ---------------------------------------------------------------- steel shop (2 x 2)

@kind
def steel_works():
    """Oxygen-converter shop over (0, 0)-(0, 1), rolling mill over (1, 0), the slab yard on (1, 1) is a
    ground sprite. Built with part=(px, py)."""
    rm, fr = m_rust(), m_frame()
    # converter shop: the tall converter bay with a lower charging bay at the front (+X)
    rusty_hall(1.0, 1.0, 10.8, 31.0, 27.0, lantern=True)
    rusty_hall(10.8, 1.0, 15.2, 31.0, 17.0, lantern=False)
    box(15.1, 1.2, 0.0, 15.2, 31.0, 0.01, mat(CONC_D))
    gate("y", 15.2, 31.0, TRK_X, 0, 3.4, 5.6)                                          # hot-metal track in
    gate("x", 15.2, 31.0, 24.0, 0, 4.0, 6.0)
    slogan("СЛАВА ТРУДУ!", "x", 10.8, 31.0, 3.0, 14.5, 18.2, h=2.4)
    slogan("МЕТАЛЛ — РОДИНЕ!", "x", 15.2, 31.0, 16.0, 29.5, 8.6, h=1.8)
    # gas cleaning: the converter hoods' ducts out of the roof to the scrubber towers and the stack
    for yy in (8.0, 16.0):
        cyl(5.0, yy, 27.3, 32.0, 1.0, rm, n=12)
        ball(5.0, yy, 32.0, 1.0, rm, n=12)
    limb((5.0, 8.0, 32.0), (5.0, 22.6, 32.0), 0.9, 0.9, rm, n=12)
    cyl(5.0, 24.5, 27.3, 36.0, 2.0, mat("#7c7064", rough=0.6, metal=0.4, tex="metal"), n=18)    # scrubber
    cone(5.0, 24.5, 36.0, 37.5, 2.0, mat("#7c7064", rough=0.6, metal=0.4, tex="metal"), n=18)
    limb((5.0, 24.5, 34.0), (3.6, 28.6, 34.0), 0.7, 0.7, rm, n=10)
    stack(3.6, 28.6, 52.0, 1.6, 1.1, z0=0.0, m=mat("#8c8478", tex="panel"))
    # oxygen plant pipes on gantries along the +X wall of the charging bay
    for z in (6.0, 6.6):
        limb((15.7, 1.0, z), (15.7, 31.0, z), 0.22, 0.22, mat("#5c7c9c", metal=0.4), n=8)
    for yy in (4.0, 12.0, 20.0, 28.0):
        box(15.4, yy - 0.1, 0, 15.6, yy + 0.1, 7.0, fr)
        box(15.2, yy - 0.1, 6.9, 16.0, yy + 0.1, 7.05, fr)
    # rolling mill on (1, 0): a long hall along x joined to the converter shop, a lower motor room
    rusty_hall(15.2, 2.0, 31.0, 11.0, 15.0, lantern=True)
    box(15.2, 11.0, 0, 31.0, 14.6, 7.0, mat(SILICATE_D, tex="brick"))
    flat_roof(15.2, 11.0, 31.0, 14.6, 7.0)
    ribbon_windows("y", 15.2, 11.0, 31.0, 14.6, 3.2, 2.4)
    ribbon_windows("x", 15.2, 11.0, 31.0, 14.6, 3.2, 2.4)
    gate("x", 31.0, 11.0, 6.5, 0, 3.6, 5.0)
    stack(27.0, 4.2, 32.0, 1.2, 0.85, z0=15.0, bands=False, m=mat("#7c4c3c", tex="brick"))   # reheating furnace
    limb((20.0, 12.8, 7.6), (30.6, 12.8, 7.6), 0.3, 0.3, mat("#5c7c9c", metal=0.4), n=8)
    # roll-down gate from the mill to the slab yard (the yard track starts there)
    gate("y", 31.0, 14.6, 20.0, 0, 3.0, 4.0)


SILICATE_D = "#b0a898"


@gkind
def steel_ground(v="bf", seed=1):
    """Steel works grounds, worn concrete: bf (furnace tile: hot-metal track, slag spills), stoves,
    hall (converter shop column, track), mill, yard (slab and coil yard), site (construction)."""
    from models.industry import ground
    if v == "site":
        ground(style="dirt", seed=seed)
        return
    ground(style="concrete", seed=seed)
    z = 0.003
    # soot and rust round the works
    _speckle(0.5, 0.5, 15.5, 15.5, 7, ("#5c5650", "#6c5444", "#4c4844"), seed + 11, z=z, s=(0.8, 2.4))
    if v in ("bf", "hall"):
        track_y(TRK_X, z=z + 0.001)
    if v == "bf":
        _speckle(11.5, 1.0, 15.5, 15.0, 6, ("#3c3430", "#2c2826"), seed + 5, z=z + 0.002, s=(0.6, 1.4))
    if v == "yard":
        yard(seed)


def yard(seed):
    """The slab and coil yard: a track along y from the rolling mill's gate, stacks of slabs,
    bundles of billets, steel coils on saddles, a magnet-crane path painted on the concrete."""
    z = 0.006
    track_y(4.0, z=z)
    rnd = _rand(seed)
    sl = [mat(c, rough=0.55, metal=0.5, tex="metal") for c in ("#5c5450", "#6c5a4c", "#4c4644", "#74604c")]
    # slab stacks: ragged piles of thick plates, each a little offset
    for (x, y) in ((7.0, 1.5), (7.0, 5.0), (10.8, 1.5), (10.8, 5.0)):
        n = 4 + int(rnd() * 3)
        for k in range(n):
            ox, oy = (rnd() - 0.5) * 0.3, (rnd() - 0.5) * 0.3
            box(x + ox, y + oy, k * 0.32, x + 2.9 + ox, y + 2.9 + oy, k * 0.32 + 0.3, sl[int(rnd() * 4)])
            box(x + 0.2, y + 0.2, k * 0.32 + 0.3, x + 0.5, y + 2.7, k * 0.32 + 0.32, mat("#5c4c3c", tex="wood"))
    # billet bundles on timber, along y
    for (x, y) in ((7.0, 9.0), (9.2, 9.0)):
        box(x - 0.1, y, 0, x + 2.0, y + 0.3, 0.2, mat("#5c4c3c", tex="wood"))
        box(x - 0.1, y + 4.8, 0, x + 2.0, y + 5.1, 0.2, mat("#5c4c3c", tex="wood"))
        for i in range(4):
            for j in range(3):
                box(x + i * 0.5, y - 0.2, 0.2 + j * 0.45, x + i * 0.5 + 0.42, y + 5.3, 0.2 + j * 0.45 + 0.42, sl[(i + j) % 4])
    # steel coils on saddles, two rows
    cm = mat("#6c6a66", rough=0.4, metal=0.7, tex="metal")
    for k in range(4):
        cx = 12.2 + (k % 2) * 2.2
        cy = 9.6 + (k // 2) * 2.6
        limb((cx - 0.8, cy, 0.95), (cx + 0.8, cy, 0.95), 0.9, 0.9, cm, n=18)
        limb((cx - 0.81, cy, 0.95), (cx + 0.81, cy, 0.95), 0.35, 0.35, mat("#1c1c1c", tex="flat"), n=10)
        box(cx - 0.7, cy - 0.7, 0, cx + 0.7, cy + 0.7, 0.18, mat("#5c4c3c", tex="wood"))
    # yellow walkway lines and a rail-mounted ingot bogie by the gate
    for xx in (6.2, 15.4):
        box(xx, 0.0, z, xx + 0.15, 16.0, z + 0.002, mat("#c8a050", tex="flat"))
    box(3.0, 1.0, 0.26, 5.0, 4.4, 0.8, mat(STEEL_D, metal=0.4))
    for k in range(2):
        box(3.3, 1.4 + k * 1.6, 0.8, 4.7, 2.6 + k * 1.6, 1.9, mat("#3c3634", metal=0.5, tex="metal"))
