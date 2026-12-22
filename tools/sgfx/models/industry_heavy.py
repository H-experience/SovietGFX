"""Steel mill (metallurgical kombinat), machine-building factory and iron ore mine."""
import math
from kit import box, cyl, cone, gable, mat, text, rod, limb, ball, mesh
from models.industry import (kind, gkind, NOCLIP, G0, G1, beam, pipe, lattice, wheel, ribbon_windows, windows_on, gate, flat_roof,
                             panel_wall, stack, slogan, roof_letters, fence, construct, _rand, _speckle, TILE,
                             CONC, CONC_D, RAW, SILICATE, BRICK, RUST, RUST_D, STEEL, STEEL_D, ROOF, SHIFER,
                             RED, WHITE, YELLOW, CC, GLASS)
from models.industry_coal import heap, gallery
from models.monuments import star

RUSTWALL = "#8a6a58"       # rust-streaked corrugated sheet
SOOT = "#4c4844"


def rusty_hall(x0, y0, x1, y1, h, lantern=True, wall=RUSTWALL, cc_band=True):
    """A big steel-shop hall: corrugated walls over a brick plinth, ribbon glazing, a roof lantern."""
    box(x0, y0, 0, x1, y1, 3.0, mat("#7c4c3c", tex="brick"))
    box(x0, y0, 3.0, x1, y1, h, mat(wall, rough=0.7, metal=0.2, tex="metal"))
    # vertical corrugation shading and rust streaks on the visible faces
    sm = mat("#6c5040", tex="flat")
    for face, (a, b) in (("x", (y0, y1)), ("y", (x0, x1))):
        k = 0
        u = a + 0.4
        while u < b - 0.4:
            if face == "x":
                box(x1, u, 3.0, x1 + 0.04, u + 0.12, h, sm)
            else:
                box(u, y1, 3.0, u + 0.12, y1 + 0.04, h, sm)
            u += 0.9 + (k * 37 % 5) * 0.25
            k += 1
    ribbon_windows("x", x0, y0, x1, y1, h - 5.0, 2.6)
    ribbon_windows("y", x0, y0, x1, y1, h - 5.0, 2.6)
    box(x1, y0, h - 0.5, x1 + 0.1, y1, h, mat(CC if cc_band else CONC_D, tex="flat"))
    box(x0, y1, h - 0.5, x1, y1 + 0.1, h, mat(CC if cc_band else CONC_D, tex="flat"))
    box(x0, y0, h, x1, y1, h + 0.3, mat(SOOT, tex="roof"))
    if lantern:
        along_y = (y1 - y0) >= (x1 - x0)
        if along_y:
            cx = (x0 + x1) / 2
            box(cx - 1.6, y0 + 1.0, h + 0.3, cx + 1.6, y1 - 1.0, h + 2.0, mat("#4c5060", rough=0.2, tex="glass"))
            box(cx - 2.0, y0 + 0.8, h + 2.0, cx + 2.0, y1 - 0.8, h + 2.3, mat(SOOT, tex="roof"))
        else:
            cy = (y0 + y1) / 2
            box(x0 + 1.0, cy - 1.6, h + 0.3, x1 - 1.0, cy + 1.6, h + 2.0, mat("#4c5060", rough=0.2, tex="glass"))
            box(x0 + 0.8, cy - 2.0, h + 2.0, x1 - 0.8, cy + 2.0, h + 2.3, mat(SOOT, tex="roof"))


# ---------------------------------------------------------------- steel mill: steel shop (2 x 2)

@kind
def steel_shop():
    """Oxygen-converter shop (tiles 0,0 and 0,1: tall hall), rolling mill (1,0: lower hall with a
    chimney), ingot yard (1,1: ground only). Built with part=(px, py)."""
    rusty_hall(1.5, 1.5, 14.5, 30.5, 22.0)
    # gas cleaning: a stack and ducts at the back of the converter hall
    stack(4.0, 4.0, 34.0, 1.4, 1.0, z0=0.0, m=mat("#8c8478", tex="panel"))
    beam((7.0, 7.0, 24.0), (4.6, 4.6, 26.0), 1.6, 1.6, mat(RUST_D, metal=0.3, tex="metal"))
    slogan("СЛАВА ТРУДУ!", "y", 0, 30.5, 2.5, 13.5, 15.0, h=1.8)
    # rolling mill hall on tile (1, 0), joined to the converter shop
    rusty_hall(14.5, 2.5, 30.5, 13.5, 13.0, lantern=True)
    stack(26.5, 5.0, 26.0, 1.1, 0.8, z0=0.0, m=mat("#7c4c3c", tex="brick"))
    gate("x", 30.5, 13.5, 8.0, 0, 4.0, 5.0)
    slogan("МЕТАЛЛ — РОДИНЕ!", "x", 30.5, 13.5, 3.2, 12.8, 9.0, h=1.5)
    # transfer gallery between the converter shop and the rolling mill, over the yard
    beam((14.5, 20.0, 12.0), (24.0, 20.0, 12.0), 2.0, 2.2, mat(SHIFER, tex="roof"))
    for xx in (18.0, 22.0):
        box(xx - 0.3, 19.7, 0, xx + 0.3, 20.3, 12.0, mat(CONC_D, tex="panel"))
    box(23.0, 18.5, 0, 25.0, 21.5, 14.2, mat(SHIFER, tex="roof"))


@gkind
def steel_ground(v="slag", seed=1):
    """Steel works grounds: slag-black concrete (slag), the ingot yard with rails and ingot moulds
    on bogies (yard), a construction site (site)."""
    from models.industry import ground
    z = 0.002
    A, B = -1.0, TILE + 1.0
    if v == "site":
        ground(style="dirt", seed=seed)
        return
    box(A, A, 0, B, B, z, mat("#5c5854", tex="panel"))
    _speckle(0.5, 0.5, 15.5, 15.5, 14, ("#3c3834", "#6c5040", "#2c2a28"), seed, z=z + 0.001, s=(0.8, 2.2))
    if v == "yard":
        for (a, b) in ((4.0, 5.435), (10.0, 11.435)):           # two standard-gauge tracks along y
            for k in range(14):
                yy = -0.5 + k * 1.2
                box(a - 0.6, yy, z, b + 0.6, yy + 0.28, z + 0.12, mat("#4c3c2c", tex="wood"))
            for xx in (a, b):
                box(xx - 0.04, A, z + 0.12, xx + 0.04, B, z + 0.24, mat("#8c8c88", metal=0.7, tex="flat"))
        # ingot mould bogies on the first track
        for k in range(3):
            yy = 2.0 + k * 4.4
            box(3.6, yy, 0.24, 5.8, yy + 3.6, 0.8, mat(STEEL_D, metal=0.4))
            for j in range(2):
                box(3.9 + j * 1.0, yy + 0.4, 0.8, 4.6 + j * 1.0, yy + 3.2, 2.2, mat("#3c3634", metal=0.4))
        box(12.5, 12.0, z, 15.5, 15.5, z + 0.002, mat("#c8a050", tex="flat"))     # yellow hatched pad
        for k in range(4):
            box(12.5 + k * 0.8, 12.0, z + 0.002, 12.8 + k * 0.8, 15.5, z + 0.003, mat("#2c2c2c", tex="flat"))


@kind
def foundation_plate(w=None):
    """A flat foundation slab over a whole tile (stage-0 sprites drawn as building over the ground)."""
    box(0.8, 0.8, 0, 15.2, 15.2, 0.3, mat(RAW, tex="panel"))
    box(1.6, 1.6, 0.3, 14.4, 14.4, 0.32, mat("#5c5850", tex="roof"))
    rm = mat(RUST, rough=0.6, tex="flat")
    for i in range(6):
        for j in range(6):
            if i in (0, 5) or j in (0, 5):
                x, y = 1.4 + i * 2.64, 1.4 + j * 2.64
                box(x - 0.04, y - 0.04, 0.3, x + 0.04, y + 0.04, 1.4, rm)


# ---------------------------------------------------------------- steel mill: blast furnace (2 x 1)

@kind
def blast_furnace():
    """Blast furnace (tile 0,0) with downcomer, skip bridge and cast house; three Cowper stoves and a
    banded chimney (tile 1,0); the hot-blast main between them. Built with part=(0|1, 0)."""
    fx, fy = 8.0, 7.5
    sh = mat("#6c5c50", rough=0.6, metal=0.4, tex="metal")
    rm = mat(RUST, rough=0.65, metal=0.35, tex="metal")
    # cast house round the base
    box(2.0, 2.0, 0, 14.0, 13.0, 7.0, mat(RUSTWALL, rough=0.7, metal=0.2, tex="metal"))
    gable(2.0, 2.0, 14.0, 13.0, 7.0, 1.6, mat(SOOT, tex="roof"), along="y", over=0.3)
    for u in (4.5, 9.5):                     # glowing tap-hole openings
        box(14.0, u - 0.9, 0.5, 14.05, u + 0.9, 2.6, mat("#ff7020", emit=4.0, tex="flat"))
    # furnace shell: stack of tapering cylinders
    cyl(fx, fy, 7.0, 12.0, 3.6, sh, n=20, r1=4.0)
    cyl(fx, fy, 12.0, 24.0, 4.0, sh, n=20, r1=3.0)
    cyl(fx, fy, 24.0, 26.0, 3.0, rm, n=20, r1=2.2)
    # top: platform, bell housing, four uptakes joining into the downcomer
    cyl(fx, fy, 26.0, 26.4, 4.2, mat(STEEL_D), n=16)
    cyl(fx, fy, 26.4, 30.0, 1.6, rm, n=14)
    for a in (0.6, 2.2, 3.8, 5.4):
        px, py = fx + 2.2 * math.cos(a), fy + 2.2 * math.sin(a)
        limb((px, py, 24.5), (fx + 0.8 * math.cos(a), fy + 0.8 * math.sin(a), 34.0), 0.45, 0.45, rm, n=8)
    limb((fx, fy, 34.0), (fx + 1.0, fy - 4.5, 20.0), 0.7, 0.7, rm, n=10)       # downcomer to the dust catcher
    cyl(fx + 1.0, fy - 5.0, 8.0, 18.0, 1.6, sh, n=14)
    cone(fx + 1.0, fy - 5.0, 18.0, 20.0, 1.6, sh, n=14)
    # bustle main ring
    for k in range(16):
        a0, a1 = 2 * math.pi * k / 16, 2 * math.pi * (k + 1) / 16
        limb((fx + 4.8 * math.cos(a0), fy + 4.8 * math.sin(a0), 13.0), (fx + 4.8 * math.cos(a1), fy + 4.8 * math.sin(a1), 13.0), 0.45, 0.45, rm, n=8, smooth=False)
    # platforms and stair tower on the +Y side
    lattice(10.5, 11.5, 12.5, 13.5, 7.0, 26.0, mat(STEEL_D, tex="metal"), t=0.1, step=2.4)
    for z in (12.0, 18.0, 24.0):
        cyl(fx, fy, z - 0.15, z, 4.8, mat(STEEL_D, tex="metal"), n=16)
    # skip bridge: a steel truss from the top down to the stockhouse at +Y
    p0, p1 = (fx - 1.0, fy + 1.0, 28.0), (fx - 1.0, 16.0, 6.0)
    beam(p0, p1, 1.8, 1.6, mat("#5c4c40", rough=0.6, metal=0.4, tex="metal"))
    # hot blast main going to the stoves on the next tile (+X)
    limb((fx + 4.8, fy, 13.0), (32.0, fy, 13.0), 0.9, 0.9, rm, n=12)
    # --- tile (1, 0): three Cowper stoves and the chimney
    for k, (sx, sy) in enumerate(((20.5, 3.8), (20.5, 8.0), (20.5, 12.2))):
        cyl(sx, sy, 0, 22.0, 1.9, mat("#7c7064", rough=0.6, metal=0.4, tex="metal"), n=18)
        ball(sx, sy, 22.0, 1.9, mat("#7c7064", rough=0.6, metal=0.4, tex="metal"), sz=0.7, n=16)
        cyl(sx, sy, 21.0, 21.6, 1.93, mat(CC), n=18)
        for z in (6.0, 12.0, 18.0):
            cyl(sx, sy, z, z + 0.15, 1.95, mat(STEEL_D, tex="flat"), n=18)
        limb((sx - 1.9, sy, 13.0), (sx - 3.0, fy, 13.0), 0.5, 0.5, rm, n=10)
    stack(27.0, 8.0, 38.0, 1.6, 1.1, m=mat("#8c8478", tex="panel"))
    limb((20.5, 8.0, 2.0), (27.0, 8.0, 2.0), 0.9, 0.9, mat(RUST_D, metal=0.4), n=12)
    # pig casting / slag ladle car at the front
    box(24.0, 12.0, 0, 30.0, 15.0, 0.8, mat(STEEL_D, metal=0.4))
    ball(27.0, 13.5, 2.0, 1.4, mat("#3c3430", metal=0.4), sz=0.9, n=14)
    ball(27.0, 13.5, 2.9, 1.0, mat("#ff6c20", emit=3.0, tex="flat"), sz=0.25, n=12)


# ---------------------------------------------------------------- factory (2 x 2)

@kind
def factory():
    """Machine-building plant: a long prefab production hall along y over tiles (0,0)-(0,1) with the
    roof sign, a lower hall along x to (1,0) where the five-storey admin block stands, the boiler
    chimney at the corner. Tile (1,1) is the yard (ground only). Built with part=(px, py)."""
    # main hall along y
    hx0, hy0, hx1, hy1 = 1.5, 1.5, 14.5, 30.5
    panel_wall(hx0, hy0, hx1, hy1, 0, 12.0, wall="#a8a69e", ph=1.2, pw=6.0)
    for z in (2.4, 7.2):
        ribbon_windows("x", hx0, hy0, hx1, hy1, z, 2.8, u0=2.2, u1=29.6)
    ribbon_windows("y", hx0, hy0, hx1, hy1, 2.4, 7.6, u0=2.6, u1=13.4)
    box(hx1, hy0, 10.6, hx1 + 0.1, hy1, 11.4, mat(CC, tex="flat"))
    box(hx0, hy1, 10.6, hx1, hy1 + 0.1, 11.4, mat(CC, tex="flat"))
    # sawtooth roof (north lights) across the hall
    rm = mat(SOOT, tex="roof")
    gm = mat("#4c5060", rough=0.2, tex="glass")
    box(hx0, hy0, 12.0, hx1, hy1, 12.2, rm)
    y = hy0 + 0.4
    while y + 3.4 <= hy1:
        mesh([(hx0 + 0.3, y, 12.2), (hx1 - 0.3, y, 12.2), (hx1 - 0.3, y + 3.4, 12.2), (hx0 + 0.3, y + 3.4, 12.2),
              (hx0 + 0.3, y, 14.0), (hx1 - 0.3, y, 14.0)],
             [(0, 1, 5, 4), (4, 5, 2, 3), (0, 4, 3), (1, 2, 5)], rm, "saw")
        box(hx0 + 0.3, y - 0.05, 12.2, hx1 - 0.3, y + 0.02, 14.0, gm)
        y += 3.6
    roof_letters("СЛАВА ТРУДУ!", hx1 - 1.0, 18.0, 29.5, 14.2, h=2.6)
    gate("x", hx1, hy1, 6.0, 0, 4.0, 5.0)
    gate("y", hx1, hy1, 8.0, 0, 4.0, 5.0)
    # lower hall along x towards the admin block
    lx0, ly0, lx1, ly1 = 14.5, 3.0, 22.0, 13.0
    panel_wall(lx0, ly0, lx1, ly1, 0, 8.0, wall="#a8a69e", ph=1.2, pw=4.0)
    ribbon_windows("y", lx0, ly0, lx1, ly1, 3.0, 3.0)
    flat_roof(lx0, ly0, lx1, ly1, 8.0)
    # admin block: five storeys of panels with a canteen ground floor
    ax0, ay0, ax1, ay1 = 22.0, 3.0, 30.5, 13.5
    box(ax0, ay0, 0, ax1, ay1, 16.0, mat("#b8b4aa", tex="panel"))
    for k in range(5):
        z = k * 3.2
        box(ax1, ay0, z + 3.05, ax1 + 0.05, ay1, z + 3.2, mat("#7c7a74", tex="flat"))
        box(ax0, ay1, z + 3.05, ax1, ay1 + 0.05, z + 3.2, mat("#7c7a74", tex="flat"))
    from models.industry import windows_on as wo
    wo("x", ax0, ay0, ax1, ay1, 4.1, 4, 3.2, w=1.5, h=1.5, pitch=1.9)
    wo("y", ax0, ay0, ax1, ay1, 4.1, 4, 3.2, w=1.5, h=1.5, pitch=1.9)
    ribbon_windows("x", ax0, ay0, ax1, ay1, 0.8, 2.0)
    flat_roof(ax0, ay0, ax1, ay1, 16.0)
    box(ax1, 6.5, 0, ax1 + 0.06, 9.0, 2.6, mat("#5c3c20"))
    box(ax1, 6.0, 2.8, ax1 + 1.8, 9.5, 3.05, mat(CC))
    star(ax1 + 0.06, 11.8, 13.6, 1.2, mat(RED, tex="flat"), face="x")
    slogan("ПЯТИЛЕТКУ — ДОСРОЧНО!", "y", 0, ay1, ax0 + 0.4, ax1 - 0.4, 16.4, h=1.3)
    # boiler house chimney at the back corner
    stack(3.0, 3.0, 30.0, 1.3, 0.9, z0=0.0, m=mat("#8c5444", tex="brick"))


@gkind
def factory_ground(v="hall", seed=1):
    """Grounds of the factory: concrete with a kerb (hall), the yard with crates, pallets and parked
    lorries trailers (yard)."""
    from models.industry import ground
    ground(style="concrete", seed=seed)
    if v != "yard":
        return
    z = 0.002
    # painted parking lines and stacked goods: crates, pallets, cable drums, a container
    for k in range(5):
        box(1.0 + k * 2.6, 1.0, z, 1.08 + k * 2.6, 5.0, z + 0.002, mat(WHITE, tex="flat"))
    wm = mat("#8c6c44", tex="wood")
    for (x, y, n) in ((2.0, 8.0, 3), (5.0, 8.0, 2), (2.0, 11.5, 2), (5.0, 11.5, 3)):
        for k in range(n):
            box(x, y, k * 0.8, x + 2.2, y + 2.6, k * 0.8 + 0.75, wm)
    for (x, y) in ((10.0, 9.0), (12.5, 9.0)):
        limb((x, y - 0.6, 1.0), (x, y + 0.6, 1.0), 1.0, 1.0, mat("#7c5c3c", tex="wood"), n=14)
    box(9.0, 12.0, 0, 15.0, 14.4, 2.5, mat("#5c7c8c", rough=0.6, metal=0.3, tex="metal"))   # container
    for k in range(10):
        box(9.0 + k * 0.6, 14.4, 0.1, 9.1 + k * 0.6, 14.45, 2.4, mat("#4c6c7c", tex="flat"))
    box(9.5, 1.5, 0, 14.5, 4.0, 1.2, mat(CC))                                 # finished machines under tarp
    box(9.6, 1.6, 1.2, 14.4, 3.9, 1.6, mat("#4c5c40", tex="roof"))


@kind
def site_crane():
    """The yard tile under construction: a dug pit and a mobile crane (2160)."""
    box(3.0, 3.0, 0, 13.0, 13.0, 0.05, mat("#4c3c28", tex="roof"))
    cm = mat("#c8a030", rough=0.6, metal=0.3, tex="metal")
    cx, cy = 9.0, 9.0
    box(cx - 1.2, cy - 2.6, 0, cx + 1.2, cy + 2.6, 1.6, mat("#5c5c58", metal=0.3))
    box(cx - 1.0, cy - 1.0, 1.6, cx + 1.0, cy + 1.4, 3.0, cm)
    box(cx - 1.0, cy + 1.4, 1.6, cx + 0.2, cy + 2.6, 3.2, mat("#4c5060", tex="glass"))
    beam((cx, cy - 0.5, 2.8), (cx - 4.0, cy - 4.0, 22.0), 0.6, 0.6, cm)
    rod(cx - 4.0, cy - 4.0, 22.0, cx - 4.0, cy - 4.0, 8.0, 0.03, mat("#202020", tex="flat"))
    box(cx - 4.6, cy - 4.6, 6.0, cx - 3.4, cy - 3.4, 8.0, mat(RAW, tex="panel"))


# ---------------------------------------------------------------- iron ore mine

@kind
def ore_tower(frame=0):
    """Concrete tower headframe (bashennyi kopyor): a tall shaft tower with the winder room on top,
    two deflection sheaves turning in the open on its roof. frame 0..2."""
    x0, y0, x1, y1 = 3.5, 2.5, 10.5, 9.5
    box(x0, y0, 0, x1, y1, 22.0, mat("#a09c94", tex="panel"))
    # vertical window strip (stairs) and horizontal bands
    box(x1, 5.2, 2.0, x1 + 0.06, 6.8, 20.0, mat("#4c5060", rough=0.2, tex="glass"))
    for z in range(3, 22, 3):
        box(x1, 5.1, z, x1 + 0.1, 6.9, z + 0.2, mat("#8c8a84", tex="flat"))
    # winder room, wider, glazed
    box(x0 - 0.6, y0 - 0.6, 22.0, x1 + 0.6, y1 + 0.6, 27.0, mat("#b0aca4", tex="panel"))
    ribbon_windows("x", x0 - 0.6, y0 - 0.6, x1 + 0.6, y1 + 0.6, 23.4, 2.4)
    ribbon_windows("y", x0 - 0.6, y0 - 0.6, x1 + 0.6, y1 + 0.6, 23.4, 2.4)
    flat_roof(x0 - 0.6, y0 - 0.6, x1 + 0.6, y1 + 0.6, 27.0)
    # rust streaks down the tower
    for u in (4.2, 8.4):
        box(x1, u - 0.2, 6.0, x1 + 0.03, u + 0.2, 22.0, mat("#7c5c44", tex="flat"))
        box(u - 0.2, y1, 4.0, u + 0.2, y1 + 0.03, 22.0, mat("#7c5c44", tex="flat"))
    # sheaves on the roof
    wm = mat(RUST_D, rough=0.5, metal=0.6, tex="metal")
    a = frame * math.radians(20)
    for k, y in enumerate((4.6, 7.4)):
        box(5.8, y - 0.4, 27.2, 6.2, y + 0.4, 28.6, wm)
        box(8.8, y - 0.4, 27.2, 9.2, y + 0.4, 28.6, wm)
        wheel((7.5, y, 28.8), 1.5, wm, plane="y", angle=a if k == 0 else -a, spokes=6, t=0.12)
    # entrance hall at the foot with the conveyor gallery out to +Y
    box(x0, y1, 0, x1, 14.5, 6.0, mat(BRICK, tex="brick"))
    flat_roof(x0, y1, x1, 14.5, 6.0)
    gate("x", x1, 14.5, 12.0, 0, 3.0, 3.6)
    star(x1 + 0.62, 4.0, 24.6, 1.0, mat(RED, tex="flat"), face="x")


@kind
def ore_crusher():
    """Crushing and screening house: a tall brick building with stepped roofs and a dusty conveyor."""
    x0, y0, x1, y1 = 3.5, 2.5, 13.0, 9.0
    box(x0, y0, 0, 8.5, y1, 16.0, mat("#8c5a48", tex="brick"))
    flat_roof(x0, y0, 8.5, y1, 16.0)
    box(8.5, y0, 0, x1, y1, 10.0, mat("#8c5a48", tex="brick"))
    flat_roof(8.5, y0, x1, y1, 10.0)
    ribbon_windows("y", x0, y0, 8.5, y1, 11.0, 3.0)
    ribbon_windows("y", 8.5, y0, x1, y1, 5.0, 3.0)
    ribbon_windows("x", 8.5, y0, x1, y1, 5.0, 3.0)
    ribbon_windows("x", x0, y0, 8.5, y1, 11.0, 3.0)
    # red ore dust on everything
    box(x1, y0, 0, x1 + 0.03, y1, 2.5, mat("#7c4c3c", tex="flat"))
    box(x0, y1, 0, x1, y1 + 0.03, 2.5, mat("#7c4c3c", tex="flat"))
    for (vx, vy) in ((5.0, 4.0), (7.0, 7.0)):
        cyl(vx, vy, 16.0, 18.5, 0.4, mat(STEEL, metal=0.4))
    beam((10.5, y1, 8.0), (10.5, 15.8, 2.0), 1.8, 1.6, mat(SHIFER, tex="roof"))
    box(10.0, 14.0, 0, 11.0, 14.6, 3.0, mat(RUST_D, metal=0.3))
    heap(13.5, 13.5, 2.0, 1.4, mat("#7c4434", tex="roof"), seed=3)


@kind
def ore_fan():
    """Main ventilation fan house: a squat brick building with the big diffuser duct rising out of it."""
    x0, y0, x1, y1 = 4.5, 4.5, 10.5, 11.5
    box(x0, y0, 0, x1, y1, 4.5, mat(SILICATE, tex="brick"))
    flat_roof(x0, y0, x1, y1, 4.5)
    windows_on("x", x0, y0, x1, y1, 1.4, 1, 3, w=1.2, h=1.6, pitch=2.2)
    gate("y", x1, y1, 7.5, 0, 2.0, 2.6)
    dm = mat("#7c6c5c", rough=0.6, metal=0.4, tex="metal")
    # diffuser: an expanding square duct angled up and out to +X
    mesh([(7.0, 6.0, 4.5), (9.0, 6.0, 4.5), (9.0, 10.0, 4.5), (7.0, 10.0, 4.5),
          (8.5, 5.0, 10.0), (13.0, 5.0, 10.0), (13.0, 11.0, 10.0), (8.5, 11.0, 10.0)],
         [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], dm, "duct")
    box(8.6, 5.1, 10.0, 12.9, 10.9, 10.05, mat("#202020", tex="flat"))
    # air shaft cap and fan motor
    box(3.0, 12.5, 0, 5.5, 15.0, 2.0, mat(CONC, tex="panel"))
    cyl(12.5, 13.0, 0, 1.6, 0.8, mat("#5c6c50", metal=0.3), n=12)


@kind
def ore_bins():
    """Ore storage bins over a loading road: concrete hopper cells, rusty hoods, red ore piles."""
    x0, y0, x1, y1 = 2.5, 1.5, 12.5, 13.5
    for k in range(3):
        cy = y0 + 2.0 + k * 4.0
        for (lx, ly) in ((x0, cy - 1.8), (x0, cy + 1.8), (x1, cy - 1.8), (x1, cy + 1.8)):
            box(lx - 0.3, ly - 0.3, 0, lx + 0.3, ly + 0.3, 4.0, mat(CONC_D, tex="panel"))
        box(x0 - 0.3, cy - 2.0, 4.0, x1 + 0.3, cy + 2.0, 7.0, mat("#9c9890", tex="panel"))
        gable(x0 - 0.3, cy - 2.0, x1 + 0.3, cy + 2.0, 7.0, 1.2, mat("#7c5c4c", metal=0.3, tex="roof"), along="x", over=0.2)
        cone((x0 + x1) / 2, cy, 3.0, 4.0, 1.2, mat(RUST_D, metal=0.3), n=4)
    heap(14.5, 4.0, 1.6, 1.4, mat("#7c4434", tex="roof"), seed=5)
    heap(14.0, 12.0, 1.8, 1.6, mat("#7c4434", tex="roof"), seed=6)
    # red dust
    box(x1, y0, 0, x1 + 0.03, y1, 1.5, mat("#7c4c3c", tex="flat"))


# ---------------------------------------------------------------- iron ore mine: open pit (4 x 4 ground tiles)

PIT = 64.0


def pit_depth(x, y, stage):
    """Terraced open pit (karyer) over the 4 x 4 tiles: a superellipse, benches 3 m high and 4.5 m
    wide; the outer 2 m stay at ground level so the pit meets the neighbouring tiles."""
    u, v = (x - PIT / 2) / (PIT / 2 - 2.0), (y - PIT / 2) / (PIT / 2 - 2.0)
    r = (abs(u) ** 3 + abs(v) ** 3) ** (1 / 3)
    d = (1.0 - r) * (PIT / 2 - 2.0)               # metres in from the rim
    if d <= 0:
        return 0.0
    benches = (1, 3, 3, 5)[stage]
    step_h = 0.8 if stage == 0 else 3.0
    band = 4.5
    k = int(d / band)
    f = d - k * band
    if k >= benches:
        return -benches * step_h
    wall = min(1.0, f / 1.6)                      # the first 1.6 m of every band is the bench face
    return -(k + wall) * step_h


@kind
def iron_pit(stage=3, part=(0, 0)):
    """One tile of the open pit: a heightfield of benches (faces dark and rusty, benches red-brown,
    the rim scraped dirt), plus BelAZ dump trucks and an EKG rope shovel on the tiles they sit on."""
    px, py = part
    x0, y0 = px * TILE + G0, py * TILE + G0
    n = 36
    step = (G1 - G0) / n
    vs, flat, steep, rim = [], [], [], []
    for j in range(n + 1):
        for i in range(n + 1):
            x, y = x0 + i * step, y0 + j * step
            vs.append((x - px * TILE, y - py * TILE, pit_depth(x, y, stage)))
    for j in range(n):
        for i in range(n):
            a = j * (n + 1) + i
            q = (a, a + 1, a + n + 2, a + n + 1)
            zs = [vs[k][2] for k in q]
            if max(zs) >= -0.01 and min(zs) >= -0.01:
                rim.append(q)
            elif max(zs) - min(zs) > step * 0.9:
                steep.append(q)
            else:
                flat.append(q)
    for faces, m in ((rim, mat("#7c5c30", tex="flat")), (flat, mat("#8a5a34", tex="flat")),
                     (steep, mat("#643820", tex="flat"))):
        if faces:
            ob = mesh(vs, faces, m, "pit")
    import bpy
    # drop unused vertices is not needed: they are harmless for rendering
    if stage == 0:
        return
    floor = -(1, 3, 3, 5)[stage] * 3.0

    def here(x, y):          # world point -> this tile's coordinates if it lies inside the tile
        lx, ly = x - px * TILE, y - py * TILE
        return (lx, ly) if 1.0 <= lx <= 15.0 and 1.0 <= ly <= 15.0 else None
    if stage == 3:
        # rain water in the deepest corner
        p = here(36.0, 36.0)
        if p:
            box(p[0] - 4.0, p[1] - 3.0, floor + 0.02, p[0] + 3.0, p[1] + 3.0, floor + 0.05, mat("#4c5c58", rough=0.15, tex="flat"))
        # EKG rope shovel on the floor
        p = here(28.0, 28.0)
        if p:
            shovel(p[0], p[1], floor)
        for (wx, wy, face) in ((26.0, 37.0, "y"), (11.0, 30.0, "y"), (40.0, 10.5, "x")):
            p = here(wx, wy)
            if p:
                belaz(p[0], p[1], min(pit_depth(wx + dx_, wy + dy_, stage) for dx_ in (-1.5, 1.5) for dy_ in (-1.5, 1.5)), face)
    else:
        p = here(26.0, 26.0)
        if p:
            shovel(p[0], p[1], floor)


def shovel(x, y, z):
    """EKG-type electric rope shovel: crawlers, a grey machinery house with a red stripe, boom, dipper."""
    tm, hm = mat("#2c2c2c"), mat("#8c8c84", rough=0.6, metal=0.3, tex="metal")
    for s in (-1, 1):
        box(x - 2.4, y + s * 1.6 - 0.6, z, x + 2.4, y + s * 1.6 + 0.6, z + 1.2, tm)
    cyl(x, y, z + 1.2, z + 1.8, 2.0, hm, n=14)
    box(x - 3.2, y - 1.8, z + 1.8, x + 1.4, y + 1.8, z + 5.2, hm)
    box(x + 1.4, y - 0.8, z + 2.8, x + 2.6, y + 1.2, z + 5.2, mat("#4c5060", tex="glass"))
    box(x - 3.22, y - 1.82, z + 4.0, x + 1.42, y + 1.82, z + 4.4, mat(RED, tex="flat"))
    limb((x + 1.0, y, z + 2.4), (x + 7.0, y, z + 11.0), 0.35, 0.25, hm, n=6, smooth=False)
    limb((x + 2.0, y, z + 3.5), (x + 5.5, y, z + 3.0), 0.25, 0.25, hm, n=6, smooth=False)
    box(x + 5.0, y - 1.0, z + 1.6, x + 7.0, y + 1.0, z + 3.6, mat("#4c4c48", metal=0.5))
    rod(x + 7.0, y, z + 11.0, x + 6.5, y, z + 3.6, 0.04, mat("#202020", tex="flat"))


def belaz(x, y, z, face="y"):
    """A BelAZ dump truck (yellow-orange body, dark tyres), laden with red ore."""
    bm, km = mat("#c89430", rough=0.6, metal=0.3, tex="metal"), mat("#202020")
    if face == "y":
        box(x - 1.6, y - 3.4, z + 1.0, x + 1.6, y + 1.4, z + 3.0, bm)
        box(x - 1.4, y - 3.2, z + 2.8, x + 1.4, y + 1.0, z + 3.4, mat("#7c4434", tex="roof"))
        box(x - 1.5, y + 1.4, z + 1.0, x + 1.5, y + 3.2, z + 2.4, bm)
        box(x - 1.0, y + 2.2, z + 2.4, x + 0.2, y + 3.2, z + 3.4, mat("#4c5060", tex="glass"))
        for (wy, r) in ((y - 2.2, 0.95), (y + 2.4, 0.9)):
            for s in (-1, 1):
                limb((x + s * 1.3, wy, z + r), (x + s * 1.8, wy, z + r), r, r, km, n=12)
    else:
        box(x - 3.4, y - 1.6, z + 1.0, x + 1.4, y + 1.6, z + 3.0, bm)
        box(x - 3.2, y - 1.4, z + 2.8, x + 1.0, y + 1.4, z + 3.4, mat("#7c4434", tex="roof"))
        box(x + 1.4, y - 1.5, z + 1.0, x + 3.2, y + 1.5, z + 2.4, bm)
        box(x + 2.2, y - 1.0, z + 2.4, x + 3.2, y + 0.2, z + 3.4, mat("#4c5060", tex="glass"))
        for (wx, r) in ((x - 2.2, 0.95), (x + 2.4, 0.9)):
            for s in (-1, 1):
                limb((wx, y + s * 1.3, z + r), (wx, y + s * 1.8, z + r), r, r, km, n=12)


GROUNDS_ = __import__("models.industry", fromlist=["GROUNDS"]).GROUNDS
GROUNDS_.add("iron_pit")
NOCLIP.add("iron_pit")
