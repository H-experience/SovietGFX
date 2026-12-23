"""Steel mill (metallurgical kombinat), machine-building factory and iron ore mine."""
import math
from kit import box, cyl, cone, gable, mat, text, rod, limb, ball, mesh
from models.industry import (kind, gkind, NOCLIP, G0, G1, beam, pipe, lattice, wheel, ribbon_windows, windows_on, gate, flat_roof,
                             panel_wall, stack, slogan, roof_letters, fence, construct, _rand, _speckle, TILE,
                             CONC, CONC_D, RAW, SILICATE, BRICK, RUST, RUST_D, STEEL, STEEL_D, ROOF, SHIFER,
                             RED, WHITE, YELLOW, CC, GLASS)
from models.industry_coal import heap, gallery, stockpile
from models.monuments import star

RUSTWALL = "#ac5430"       # rust-streaked corrugated sheet (warm enough to stay brown in 8bpp)
SOOT = "#4c4844"


def rusty_hall(x0, y0, x1, y1, h, lantern=True, wall=RUSTWALL, cc_band=True):
    """A big steel-shop hall: corrugated walls over a brick plinth, ribbon glazing, a roof lantern."""
    box(x0, y0, 0, x1, y1, 3.0, mat("#7c4c3c", tex="brick"))
    box(x0, y0, 3.0, x1, y1, h, mat(wall, rough=0.85, metal=0.0, tex="metal"))
    # vertical corrugation shading and rust streaks on the visible faces
    sm = mat("#8c5a40", tex="flat")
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
            box(cx - 1.6, y0 + 1.0, h + 0.3, cx + 1.6, y1 - 1.0, h + 2.0, mat("#4c5060", rough=0.12, metal=0.35, tex="metal"))
            box(cx - 2.0, y0 + 0.8, h + 2.0, cx + 2.0, y1 - 0.8, h + 2.3, mat(SOOT, tex="roof"))
        else:
            cy = (y0 + y1) / 2
            box(x0 + 1.0, cy - 1.6, h + 0.3, x1 - 1.0, cy + 1.6, h + 2.0, mat("#4c5060", rough=0.12, metal=0.35, tex="metal"))
            box(x0 + 0.8, cy - 2.0, h + 2.0, x1 - 0.8, cy + 2.0, h + 2.3, mat(SOOT, tex="roof"))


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


# steel mill: models/industry_steel.py


# ---------------------------------------------------------------- factory (2 x 2)

@kind
def factory():
    """Machine-building plant, one bay of it: OpenTTD repeats this 2 x 2 unit three times, so it carries
    nothing unique (no slogans, office tower or chimney). A long prefab production hall along y over
    tiles (0,0)-(0,1), running to the tile edges so bays placed one after another join into one hall;
    a lower annexe along x on (1,0) (compressor and tool shop, with roof ventilators and a pipe bridge
    into the hall). Tile (1,1) is the yard (ground only). Built with part=(px, py)."""
    hx0, hy0, hx1, hy1 = 1.5, 0.0, 14.5, 32.0
    panel_wall(hx0, hy0, hx1, hy1, 0, 12.0, wall="#a8a69e", ph=1.2, pw=6.0)
    for z in (2.4, 7.2):
        ribbon_windows("x", hx0, hy0, hx1, hy1, z, 2.8, u0=1.0, u1=31.0)
    box(hx1, hy0, 10.6, hx1 + 0.1, hy1, 11.4, mat("#7c7a74", tex="flat"))
    # pilasters between the bays of glazing
    for u in (0.4, 8.0, 16.0, 24.0, 31.6):
        box(hx1, u - 0.35, 0, hx1 + 0.25, u + 0.35, 12.0, mat("#9c9a92", tex="panel"))
    # sawtooth roof (north lights) across the hall, continuous over the tile edges
    rm = mat(SOOT, tex="roof")
    gm = mat("#2c3038", rough=0.7, tex="flat")      # the hidden north lights: matte, so no ridge catches light
    box(hx0, hy0, 12.0, hx1, hy1, 12.2, rm)
    y = hy0 + 0.2
    while y + 3.4 <= hy1:
        mesh([(hx0 + 0.3, y, 12.2), (hx1 - 0.3, y, 12.2), (hx1 - 0.3, y + 3.4, 12.2), (hx0 + 0.3, y + 3.4, 12.2),
              (hx0 + 0.3, y, 14.0), (hx1 - 0.3, y, 14.0)],
             [(0, 1, 5, 4), (4, 5, 2, 3), (0, 4, 3), (1, 2, 5)], rm, "saw")
        box(hx0 + 0.32, y - 0.05, 12.25, hx1 - 0.32, y + 0.02, 13.8, gm)
        y += 4.0
    gate("x", hx1, hy1, 20.0, 0, 4.0, 5.0)
    box(hx1 + 0.25, 17.6, 5.0, hx1 + 1.6, 22.4, 5.25, mat("#6c6c66", metal=0.3))          # canopy over the gate
    # annexe along x: two-storey brick tool shop / compressor house joined to the hall
    lx0, ly0, lx1, ly1 = 14.5, 3.0, 30.5, 13.0
    box(lx0, ly0, 0, lx1, ly1, 7.5, mat("#8c5a48", tex="brick"))
    windows_on("y", lx0, ly0, lx1, ly1, 1.2, 2, 3.2, w=1.6, h=1.8, pitch=2.4, frame="#5c5c58")
    windows_on("x", lx0, ly0, lx1, ly1, 1.2, 2, 3.2, w=1.6, h=1.8, pitch=2.4, frame="#5c5c58")
    flat_roof(lx0, ly0, lx1, ly1, 7.5)
    gate("y", lx1, ly1, 26.5, 0, 3.6, 4.0)
    from models.industry_detail import mushroom_vent, vent_unit, roof_hatch, door as sdoor, downpipe
    for (vx, vy) in ((19.0, 6.0), (23.0, 9.5)):                                      # roof ventilators
        mushroom_vent(vx, vy, 7.62, r=0.45)
    vent_unit(25.0, 3.6, 28.5, 6.6, 7.62, h=1.3)                                     # compressor cooling unit
    roof_hatch(17.0, 10.0, 7.62)
    downpipe("y", ly1, 16.0, 0.0, 7.5)
    downpipe("x", lx1, ly0 + 0.4, 0.0, 7.5)
    for z in (9.0, 9.5):                                                             # pipe bridge into the hall
        limb((14.5, 11.8, z), (24.0, 11.8, z), 0.18, 0.18, mat("#5c6c7c", metal=0.4), n=8)
    for xx in (18.0, 22.0):
        box(xx - 0.12, 11.6, 7.5, xx + 0.12, 12.0, 9.6, mat(STEEL_D))
    sdoor("x", lx1, 7.2, w=1.2, h=2.3, colour="#5c4a38")                              # side door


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
    # two lorries backed up to the loading line: a ZIL flatbed with crates, a GAZ box van
    from models.industry_vehicles import put, lorry
    put(lorry, 2.3, 3.0, 0.0, 90.0, scale=0.82, cab="zil130", body="flat", col="#3c5c7c", load="#8c6c44")
    put(lorry, 4.9, 3.0, 0.0, 90.0, scale=0.82, cab="gaz53", body="box", col="#5c6c4c", body_col="#9ca098")
    box(9.5, 1.5, 0, 14.5, 4.0, 1.2, mat(CC))                                 # finished machines under tarp
    box(9.6, 1.6, 1.2, 14.4, 3.9, 1.6, mat("#4c5c40", tex="roof"))


@kind
def site_crane():
    """The yard tile under construction: a dug pit and a mobile crane (2160)."""
    box(3.0, 3.0, 0, 13.0, 13.0, 0.05, mat("#4c3c28", tex="roof"))
    from models.industry_vehicles import put, truck_crane
    put(truck_crane, 9.6, 9.6, 0.0, 225.0)
    cx, cy = 9.0, 9.0
    box(cx - 4.6, cy - 4.6, 6.0, cx - 3.4, cy - 3.4, 8.0, mat(RAW, tex="panel"))


# ---------------------------------------------------------------- iron ore mine

@kind
def ore_tower(frame=0):
    """Concrete tower headframe (bashennyi kopyor): a tall shaft tower with the winder room on top,
    two deflection sheaves turning in the open on its roof. frame 0..2."""
    x0, y0, x1, y1 = 3.5, 2.5, 10.5, 9.5
    box(x0, y0, 0, x1, y1, 22.0, mat("#a09c94", tex="panel"))
    # vertical window strip (stairs) and horizontal bands
    box(x1, 5.2, 2.0, x1 + 0.06, 6.8, 20.0, mat("#4c5060", rough=0.12, metal=0.35, tex="metal"))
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
    beam((12.0, y1, 8.0), (12.0, 15.8, 2.0), 1.6, 1.6, mat(SHIFER, tex="roof"))
    box(11.5, 14.0, 0, 12.5, 14.6, 3.0, mat(RUST_D, metal=0.3))
    # drying-kiln stack: OpenTTD's copper mine smoke (EV_COPPER_MINE_SMOKE) starts at tile point
    # (6, 6), 43 px up; the lip sits on that view ray, at (9.4, 9.4) and 20.3 m
    box(8.6, 8.6, 0, 10.4, 10.2, 3.2, mat("#7c4c3c", tex="brick"))
    stack(9.4, 9.4, 20.0, 1.0, 0.62, bands=False, m=mat("#8a5444", tex="brick"))
    stockpile(13.5, 13.5, 2.0, 1.4, "#7c4434", seed=3, lumps=14)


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
    stockpile(14.5, 4.0, 1.6, 1.4, "#7c4434", seed=5, lumps=12)
    stockpile(14.0, 12.0, 1.8, 1.6, "#7c4434", seed=6, lumps=12)
    # red dust
    box(x1, y0, 0, x1 + 0.03, y1, 1.5, mat("#7c4c3c", tex="flat"))


# ---------------------------------------------------------------- iron ore mine: open pit (models/industry_pit.py)

def shovel(x, y, z, heading=0.0):
    """EKG-5 rope shovel at (x, y) on ground z, boom towards heading (models/industry_vehicles.py)."""
    from models.industry_vehicles import put, ekg5
    put(ekg5, x, y, z, heading)


def belaz(x, y, z, face="y", load="ore"):
    """BelAZ-540 dump truck driving towards +X (face "x") or +Y (face "y"), laden."""
    from models.industry_vehicles import put, belaz540
    put(belaz540, x, y, z, 90.0 if face == "y" else 0.0, load=load)
