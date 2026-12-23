"""Kolkhoz (farm) and the Gosbank branch."""
import math
from kit import box, cyl, cone, gable, hip, mat, text, rod, limb, ball, mesh
from models.industry import (kind, gkind, beam, pipe, lattice, ribbon_windows, windows_on, gate, flat_roof, panel_wall,
                             stack, slogan, fence, _rand, _speckle, TILE,
                             CONC, CONC_D, RAW, SILICATE, BRICK, RUST, RUST_D, STEEL, STEEL_D, ROOF, SHIFER,
                             RED, WHITE, YELLOW, CC, GLASS, DIRT)
from models.monuments import star

PLASTER_Y = "#c8b07c"        # ochre plaster
WHITEWASH = "#d4d0c4"
TRIM = "#ece4d0"


def tractor(x, y, facing="x", colour="#a02a1e"):
    """A Belarus MTZ-80 (models/industry_vehicles.py) driving towards +X (facing "x") or +Y."""
    from models.industry_vehicles import put, mtz80
    put(mtz80, x, y, 0.0, 90.0 if facing == "y" else 0.0, col=colour)


def hay(x, y, r=1.4, h=2.2):
    m = mat("#a89058", tex="roof")
    cyl(x, y, 0, h * 0.6, r, m, n=12)
    cone(x, y, h * 0.6, h, r, m, n=12)


@gkind
def farm_ground(v="yard", seed=1):
    """Kolkhoz grounds: muddy yard with tyre tracks (yard), the office's lawn and path (office),
    trampled cattle yard (cattle)."""
    from models.industry import ground
    z = 0.002
    A, B = -1.0, TILE + 1.0
    if v == "office":
        box(A, A, 0, B, B, z, mat("#56702c", tex="roof"))
        box(A, 6.0, 0, B, 10.5, z + 0.001, mat("#8c8a84", tex="panel"))          # paved path to the door
        _speckle(0.5, 0.5, 15.5, 15.5, 8, ("#6c7c38", "#4c6024"), seed, z=z + 0.0008, s=(0.8, 2.0))
        return
    ground(style="farmyard", seed=seed)
    tm = mat("#4c3c24", tex="roof")
    for (a, b) in ((5.0, 5.8), (9.5, 10.3)):          # tyre tracks along x
        box(A, a, 0, B, b, z + 0.0012, tm)
    if v == "cattle":
        _speckle(1.0, 1.0, 15.0, 15.0, 16, ("#3c3020", "#4c3c24"), seed + 2, z=z + 0.0015, s=(0.6, 1.8))


@kind
def kolkhoz_office():
    """Kolkhoz board (pravlenie) over two tiles along y: a two-storey ochre house with a portico,
    the red flag, the honour board and a Belarus tractor at the door. Built with part=(0, 0|1)."""
    x0, y0, x1, y1 = 3.5, 3.0, 12.5, 27.0
    box(x0, y0, 0, x1, y1, 0.7, mat("#7c7468", tex="panel"))
    box(x0, y0, 0.7, x1, y1, 7.0, mat(PLASTER_Y, tex="plaster"))
    for z in (0.7, 3.85):
        box(x1, y0, z - 0.1, x1 + 0.08, y1, z + 0.1, mat(TRIM, tex="flat"))
    windows_on("x", x0, y0, x1, y1, 1.5, 2, 3.15, w=1.2, h=1.6, pitch=2.4, frame=TRIM)
    windows_on("y", x0, y0, x1, y1, 1.5, 2, 3.15, w=1.2, h=1.6, pitch=2.4, frame=TRIM)
    box(x0 - 0.3, y0 - 0.3, 7.0, x1 + 0.3, y1 + 0.3, 7.4, mat(TRIM, tex="plaster"))
    hip(x0, y0, x1, y1, 7.4, 2.6, mat("#6c6c64", tex="roof"), over=0.3)
    # portico with four columns and a pediment in the middle of the +X face
    pc = 15.0
    box(x1, pc - 3.2, 0, x1 + 2.6, pc + 3.2, 0.7, mat("#8c8a84", tex="panel"))
    for k in range(4):
        yy = pc - 2.6 + k * 1.75
        cyl(x1 + 2.1, yy, 0.7, 6.4, 0.3, mat(TRIM, tex="plaster"), n=10)
    box(x1, pc - 3.2, 6.4, x1 + 2.6, pc + 3.2, 7.0, mat(TRIM, tex="plaster"))
    gable(x1, pc - 3.2, x1 + 2.6, pc + 3.2, 7.0, 1.6, mat(TRIM, tex="plaster"), along="x", over=0.1)
    star(x1 + 2.72, pc, 7.55, 0.55, mat(RED, tex="flat"), face="x")
    box(x1, pc - 0.8, 0.7, x1 + 0.08, pc + 0.8, 3.2, mat("#5c3c20"))
    # sign board under the eaves
    box(x1 + 0.08, 6.0, 4.6, x1 + 0.14, 11.5, 5.4, mat(RED, tex="flat"))
    text("КОЛХОЗ «ЗАРЯ»", x1 + 0.14, 6.2, 4.75, 0.55, mat(WHITE, tex="flat"), face="x", depth=0.03, width=5.1)
    # flag on the roof
    box(8.0, 15.0, 10.0, 8.12, 15.12, 14.0, mat(STEEL, metal=0.5))
    box(8.0, 15.12, 12.6, 8.06, 17.2, 13.9, mat(RED, tex="flat"))
    # honour board and a tractor in front
    box(14.6, 22.0, 0, 14.8, 25.0, 2.4, mat("#a83030", tex="flat"))
    tractor(14.0, 6.5, facing="y")
    # garden fence along the +Y end
    for k in range(18):
        xx = 1.0 + k * 0.8
        box(xx, 30.6, 0, xx + 0.12, 30.72, 1.2, mat("#7c6448", tex="wood"))
    box(1.0, 30.6, 0.8, 15.4, 30.7, 0.92, mat("#7c6448", tex="wood"))


@kind
def cow_shed():
    """A long whitewashed brick cowshed (korovnik) with a shifer roof, a manure track and a silage clamp."""
    x0, y0, x1, y1 = 2.5, 1.0, 10.5, 15.0
    box(x0, y0, 0, x1, y1, 3.4, mat(WHITEWASH, tex="brick"))
    gable(x0, y0, x1, y1, 3.4, 2.6, mat(SHIFER, tex="roof"), along="y", over=0.5)
    # ventilation turrets on the ridge
    for yy in (5.0, 11.0):
        box((x0 + x1) / 2 - 0.5, yy - 0.5, 5.6, (x0 + x1) / 2 + 0.5, yy + 0.5, 6.8, mat("#7c6448", tex="wood"))
        gable((x0 + x1) / 2 - 0.6, yy - 0.6, (x0 + x1) / 2 + 0.6, yy + 0.6, 6.8, 0.5, mat(SHIFER, tex="roof"), along="y", over=0.1)
    # small windows and the big doors with dirt below
    for k in range(6):
        yy = y0 + 1.4 + k * 2.3
        box(x1, yy - 0.45, 1.8, x1 + 0.05, yy + 0.45, 2.6, mat("#3c4050", rough=0.12, metal=0.35, tex="metal"))
    box(3.6, y1, 0, 6.4, y1 + 0.08, 2.8, mat(CC))
    box(x1, 7.2, 0, x1 + 0.08, 8.8, 2.6, mat("#6c5438", tex="wood"))
    # stained plaster at the bottom
    box(x1, y0, 0, x1 + 0.03, y1, 0.7, mat("#7c7058", tex="flat"))
    box(x0, y1, 0, x1, y1 + 0.03, 0.7, mat("#7c7058", tex="flat"))
    # silage clamp along the +X side: two low concrete walls with dark silage under black film
    box(11.6, 2.0, 0, 11.9, 14.0, 1.4, mat(CONC, tex="panel"))
    box(15.0, 2.0, 0, 15.3, 14.0, 1.4, mat(CONC, tex="panel"))
    box(11.9, 2.0, 0, 15.0, 14.0, 1.1, mat("#3c3c2c", tex="roof"))
    for k in range(5):
        cyl(13.4, 3.0 + k * 2.5, 1.1, 1.4, 0.4, mat("#8c8c84"), n=8)            # old tyres on the film


@kind
def machine_yard():
    """Machine and tractor shed: corrugated hall with a big door, a Niva combine and a Belarus."""
    x0, y0, x1, y1 = 1.5, 1.5, 10.0, 12.0
    m = mat("#8c8c84", rough=0.5, metal=0.4, tex="metal")
    box(x0, y0, 0, x1, y1, 4.5, m)
    for k in range(int((y1 - y0) / 0.5)):                      # corrugations on the +X face
        yy = y0 + k * 0.5
        box(x1, yy, 0, x1 + 0.05, yy + 0.25, 4.5, mat("#7c7c74", metal=0.4, tex="flat"))
    # arched-ish roof
    gable(x0, y0, x1, y1, 4.5, 1.8, mat("#6c6c64", rough=0.5, metal=0.4, tex="roof"), along="y", over=0.3)
    gate("x", x1, y1, 6.5, 0, 4.0, 3.8, m=mat("#6c7068", rough=0.6, metal=0.4, tex="metal"))
    gate("y", x1, y1, 5.0, 0, 3.5, 3.6)
    # combine harvester (Niva: red, header towards -Y) beside the shed
    from models.industry_vehicles import put, niva
    put(niva, 12.9, 7.6, 0.0, -90.0)
    tractor(5.0, 14.3, facing="x")
    # fuel tank on stands
    for yy in (1.5, 3.5):
        box(12.0, yy, 0, 12.2, yy + 0.2, 1.5, mat(STEEL_D))
    limb((12.1, 1.0, 2.2), (12.1, 4.4, 2.2), 0.8, 0.8, mat("#6c7c58", metal=0.3), n=12)


@kind
def silage_towers():
    """Two concrete tower silos with domed caps and a loading elevator, a hay stack."""
    cm = mat("#b0aca0", tex="panel")
    for (cx, cy) in ((6.0, 5.0), (6.0, 10.5)):
        cyl(cx, cy, 0, 13.0, 2.4, cm, n=20)
        for z in range(1, 13, 2):                                   # steel hoops
            cyl(cx, cy, z, z + 0.12, 2.43, mat("#6c5c4c", metal=0.4), n=20)
        ball(cx, cy, 13.0, 2.4, mat("#8c8c84", metal=0.4, tex="metal"), sz=0.45, n=20)
        box(cx + 2.3, cy - 0.3, 0.5, cx + 2.45, cy + 0.3, 12.8, mat(STEEL_D, tex="flat"))   # ladder chute
    # elevator / blower pipe up to the tops
    pipe((10.0, 7.8, 0.5), (6.5, 7.8, 14.0), 0.25, mat("#8c8c84", metal=0.4))
    box(9.5, 7.0, 0, 11.5, 8.6, 1.6, mat("#6c7c58", metal=0.3))
    hay(12.5, 12.5)
    hay(13.2, 3.0, r=1.2, h=2.0)


@kind
def grain_dryer():
    """Grain drying and cleaning complex (ZAV): a tall dryer tower, bucket elevator, hoppers over a
    drive-through, a tarpaulin-covered grain heap."""
    from models.industry_detail import (louvre, cat_ladder, hopper_bunker, centrifugal_fan, railing, m_dark,
                                        flange_x, round_duct)
    tm = mat("#9c9c94", rough=0.5, metal=0.4, tex="metal")
    dk = m_dark()
    # column dryer: a steel tower whose visible walls are louvred grain columns, a hot-air plenum and the
    # furnace/fan unit at the foot, a roof cap with a walkway, a caged ladder
    box(2.0, 2.0, 0, 6.0, 6.0, 0.4, mat("#8c8a84", tex="panel"))
    box(2.0, 2.0, 0.4, 6.0, 6.0, 12.0, tm)
    for z in range(2, 12, 2):
        louvre("x", 6.0, 2.3, 5.7, z - 0.2 + 0.25, z + 1.5, pitch=0.25, depth=0.12)
        louvre("y", 6.0, 2.3, 5.7, z - 0.2 + 0.25, z + 1.5, pitch=0.25, depth=0.12)
    for k in (2.0, 6.0):                                                     # corner angles
        box(6.0 - 0.12, k - 0.12, 0.4, 6.0 + 0.12, k + 0.12, 12.0, dk)
        box(k - 0.12, 6.0 - 0.12, 0.4, k + 0.12, 6.0 + 0.12, 12.0, dk)
    box(1.8, 1.8, 12.0, 6.2, 6.2, 12.3, dk)
    gable(2.0, 2.0, 6.0, 6.0, 12.3, 1.0, mat(STEEL_D, metal=0.4, tex="metal"), along="x", over=0.15)
    railing((6.2, 1.8), (6.2, 6.2), 12.3)
    cat_ladder("y", 6.0, 3.0, 0.4, 12.3, cage=True)
    # furnace and fan at the foot, blowing into the plenum
    box(0.4, 6.4, 0, 3.8, 9.0, 2.6, mat("#7c5444", tex="brick"))
    cyl(1.2, 8.2, 2.6, 6.0, 0.25, dk, n=10)
    round_duct((3.8, 7.6, 1.6), (4.6, 6.0, 1.6), 0.45, tm, rib=0.6)
    # bucket elevator: a lattice leg with the boot at the bottom, the head housing on top, spouts
    lattice(7.0, 2.5, 8.2, 3.7, 0, 15.0, mat(RUST_D, metal=0.3, tex="metal"), t=0.08, step=2.5)
    box(7.25, 2.75, 0, 7.95, 3.45, 15.0, tm)                                 # the casing inside the leg
    box(6.9, 2.4, 0, 8.3, 3.8, 1.2, tm)                                      # boot
    box(7.0, 2.4, 15.0, 8.3, 3.8, 16.2, tm)                                  # head
    gable(7.0, 2.4, 8.3, 3.8, 16.2, 0.5, mat(STEEL_D, metal=0.4, tex="metal"), along="y", over=0.1)
    from models.industry_detail import motor
    motor(7.6, 4.2, 15.0, axis="y", L=0.7, r=0.2)
    round_duct((7.6, 3.1, 15.3), (4.2, 4.0, 12.6), 0.18, tm, rib=0.9)
    round_duct((7.6, 3.4, 15.3), (11.5, 8.6, 9.0), 0.18, tm, rib=0.9)
    # two holding bins over the drive-through for the lorries
    hopper_bunker(9.0, 8.3, 11.4, 10.7, 5.6, 2.2, colour="#8c8c86")
    hopper_bunker(12.0, 8.3, 14.4, 10.7, 5.6, 2.2, colour="#8c8c86")
    # grain heap under tarpaulin
    from models.industry_coal import heap
    heap(4.0, 12.0, 3.0, 1.8, mat("#4c5c4c", tex="roof"), seed=9, sx=1.0, sy=0.9)


@kind
def gosbank():
    """Gosbank branch over two tiles along x: Stalinist neoclassical house of grey-pink stone, a row of
    columns, the State emblem and the name in bronze letters. Built with part=(0|1, 0)."""
    x0, y0, x1, y1 = 2.0, 2.5, 30.0, 13.5
    stone = mat("#b8a898", tex="plaster")
    rust_ = mat("#8c8478", tex="panel")
    box(x0, y0, 0, x1, y1, 1.2, rust_)                     # rusticated base
    box(x0, y0, 1.2, x1, y1, 9.0, stone)
    box(x0 - 0.4, y0 - 0.4, 9.0, x1 + 0.4, y1 + 0.4, 9.8, mat(TRIM, tex="plaster"))      # cornice
    box(x0, y0, 9.8, x1, y1, 10.8, stone)                  # attic
    box(x0 + 0.3, y0 + 0.3, 10.8, x1 - 0.3, y1 - 0.3, 11.0, mat(ROOF, tex="roof"))
    # columns along the +Y face, central portico
    for k in range(10):
        xx = x0 + 2.0 + k * 2.8
        cyl(xx, y1 + 0.9, 1.2, 9.0, 0.42, mat(TRIM, tex="plaster"), n=12)
    box(x0 + 1.0, y1, 0, x1 - 1.0, y1 + 1.8, 1.2, rust_)                         # steps
    for k in range(3):
        box(x0 + 1.0, y1 + 1.8 + k * 0.4, 0, x1 - 1.0, y1 + 2.2 + k * 0.4, 1.0 - k * 0.35, rust_)
    box(x0 + 0.6, y1 + 0.4, 9.0, x1 - 0.6, y1 + 1.4, 9.8, mat(TRIM, tex="plaster"))  # entablature over columns
    # tall windows behind the columns, two rows
    windows_on("y", x0, y0, x1, y1, 2.2, 1, 3.6, w=1.4, h=2.6, pitch=2.8, glass="#3c3c50")
    windows_on("y", x0, y0, x1, y1, 6.0, 1, 3.6, w=1.4, h=2.0, pitch=2.8, glass="#3c3c50")
    windows_on("x", x0, y0, x1, y1, 2.2, 2, 3.8, w=1.4, h=2.2, pitch=2.8, glass="#3c3c50", frame=TRIM)
    # name in bronze on the attic and the emblem in the middle
    text("ГОСУДАРСТВЕННЫЙ  БАНК  СССР", x1 - 1.5, y1 + 0.02, 10.05, 0.65, mat("#a08030", metal=0.6, tex="flat"), face="y", depth=0.06, width=x1 - x0 - 3.0)
    ball(16.0, y1 - 0.2, 12.2, 1.1, mat("#a08030", metal=0.6, tex="flat"), sy=0.2, n=14)
    star(16.0, y1 + 0.05, 13.5, 0.45, mat(RED, tex="flat"), face="y")
    # skylight lantern over the banking hall, the emblem's pedestal at the front, roof hatches and vents
    from models.industry_detail import skylight_strip, roof_hatch, mushroom_vent
    skylight_strip(12.5, y0 + 2.0, 19.5, y1 - 3.2, 11.0, along="x", h=0.9)
    box(15.2, y1 - 1.6, 10.8, 16.8, y1 - 0.2, 11.4, stone)
    roof_hatch(x0 + 3.0, y0 + 2.5, 11.0)
    for xx in (x0 + 6.0, x1 - 6.0):
        mushroom_vent(xx, y0 + 2.5, 11.0, r=0.35)
    # flagpoles at the corners
    for xx in (x0 + 1.0, x1 - 1.0):
        box(xx, y1 + 2.0, 0, xx + 0.1, y1 + 2.1, 8.0, mat(STEEL, metal=0.5))
        box(xx + 0.1, y1 + 2.0, 6.6, xx + 1.8, y1 + 2.06, 7.9, mat(RED, tex="flat"))


@gkind
def paved():
    import models.town
    models.town.ground(style="paved")
