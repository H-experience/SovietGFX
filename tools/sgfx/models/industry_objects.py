"""Objects: the Soviet TV transmitter mast, the lighthouse, and the company headquarters (a ministry-like
HQ in five sizes, 2 x 2 tiles: N = part (0, 0), W = (1, 0), E = (0, 1), S = (1, 1))."""
import kit
import math
from kit import box, cyl, cone, gable, hip, mat, text, rod, limb, ball, mesh
from models.industry import (kind, gkind, beam, pipe, lattice, ribbon_windows, windows_on, gate, flat_roof, panel_wall,
                             slogan, fence, _rand, _speckle, TILE, CONC, CONC_D, RAW, SILICATE, STEEL, STEEL_D, ROOF,
                             RED, WHITE, CC, GLASS, NOCLIP)
from models.monuments import star

TRIM = "#ece4d0"
STONE = "#c0b4a4"


@kind
def transmitter():
    """TV transmitter: a guyed lattice mast in red and white bands with antenna platforms and red
    obstruction lights, a concrete equipment hut at its foot. Origin at the tile point (7, 7)."""
    cx, cy, h = 8.0, 8.0, 33.0
    w = 1.15
    for k in range(int(h / 3.0)):
        z0, z1 = k * 3.0, (k + 1) * 3.0
        m = mat(RED if k % 2 else WHITE, rough=0.5, metal=0.4)
        lattice(cx - w, cy - w, cx + w, cy + w, z0, z1, m, t=0.07, step=3.0)
    for z in (12.0, 21.0, 29.0):                                   # antenna platforms
        box(cx - 1.6, cy - 1.6, z, cx + 1.6, cy + 1.6, z + 0.15, mat(STEEL_D, metal=0.5))
        for (ax, ay) in ((cx + 1.6, cy), (cx, cy + 1.6), (cx - 1.6, cy), (cx, cy - 1.6)):
            box(ax - 0.25, ay - 0.25, z + 0.15, ax + 0.25, ay + 0.25, z + 1.4, mat("#c8c4bc", metal=0.3))
    cyl(cx, cy, h, h + 6.0, 0.25, mat(WHITE, metal=0.4), n=8)        # top antenna
    for z, k in ((h + 6.0, "red_b"), (21.5, "red_a"), (12.5, "red_b")):
        kit.glow(ball(cx, cy, z + 0.2, 0.3, mat("#ff2010", emit=4.0, tex="flat"), n=8), k, 1.15)
    # guy wires to the tile corners
    gm = mat("#3c3c3c", tex="flat")
    for (gx, gy) in ((0.6, 0.6), (15.4, 0.6), (0.6, 15.4), (15.4, 15.4)):
        rod(cx, cy, 24.0, gx, gy, 0.3, 0.04, gm)
        box(gx - 0.4, gy - 0.4, 0, gx + 0.4, gy + 0.4, 0.4, mat(CONC_D, tex="panel"))
    # equipment hut
    box(10.5, 2.0, 0, 14.5, 6.0, 3.0, mat(SILICATE, tex="brick"))
    flat_roof(10.5, 2.0, 14.5, 6.0, 3.0, parapet=0.3)
    from models.industry_detail import door as sdoor, louvre, window_row, mushroom_vent, m_dark
    sdoor("x", 14.5, 4.6, w=1.0, h=2.1, colour="#5c6058")
    louvre("x", 14.5, 2.5, 3.6, 1.4, 2.4)
    louvre("y", 6.0, 11.2, 12.4, 1.4, 2.4)
    window_row("y", 14.5, 6.0, 1.2, 12.6, 14.2, 1, w=0.9, h=1.0)
    mushroom_vent(12.0, 3.4, 3.1, r=0.3)
    # cable bridge from the hut to the mast foot, and the feeder cables up the mast
    box(9.0, 3.8, 2.2, 10.5, 4.2, 2.3, m_dark())
    for xx in (9.3, 10.2):
        box(xx - 0.05, 3.95, 0, xx + 0.05, 4.05, 2.2, m_dark())
    rod(cx + 0.3, cy - 0.3, 0.5, cx + 0.3, cy - 0.3, 29.0, 0.06, mat("#1c1c1c", tex="flat"))


@kind
def lighthouse():
    """Soviet lighthouse (mayak): a round tower in white with red bands on a stone base, windows up the stairs, an iron gallery on
    brackets round the lit lantern; below it the keeper's yard: house, woodpile, boat, beacon mast, picket fence. Origin (4, 4)."""
    from models import industry_detail as D, roofs
    from models.climate_town import picket
    cx, cy, h = 5.6, 5.6, 20.0
    dk, iron = mat("#34383a", tex="flat"), mat(STEEL_D, metal=0.4)
    white, red = mat("#e2ded0", tex="plaster"), mat("#a83428", tex="plaster")
    stone = mat("#8c887c", tex="panel")
    R = lambda z: 2.55 - 1.05 * z / h
    cyl(cx, cy, 0, 0.5, 3.1, stone, n=16)                               # base in two steps, then the bands
    cyl(cx, cy, 0.5, 1.1, 2.8, stone, n=20)
    for k in range(5):
        z0, z1 = 1.0 + k * (h - 1.0) / 5, 1.0 + (k + 1) * (h - 1.0) / 5
        cyl(cx, cy, z0, z1, R(z0), red if k % 2 else white, n=24, r1=R(z1))
        if k:
            cyl(cx, cy, z0 - 0.08, z0 + 0.08, R(z0) + 0.07, stone, n=24)
    glass, frame = mat("#2c3440", rough=0.12, metal=0.35, tex="flat"), mat("#ece8dc", tex="flat")
    for z, f in ((4.4, "y"), (7.6, "x"), (10.8, "y"), (14.0, "x"), (17.0, "y")):        # they follow the stairs round
        r = R(z) - 0.12
        for d, w, zz, m in ((0.2, 0.5, 0.0, frame), (0.26, 0.36, 0.14, glass), (0.3, 0.05, 0.14, frame)):
            if f == "x":
                box(cx + r - 0.4, cy - w, z + zz, cx + r + d, cy + w, z + 1.7 - zz, m)
            else:
                box(cx - w, cy + r - 0.4, z + zz, cx + w, cy + r + d, z + 1.7 - zz, m)
    D.door("x", cx + 2.62, cy, z=0.9, w=1.1, h=2.1, colour="#4c5a54", canopy=False, lamp=False)
    box(cx + 2.4, cy - 0.85, 3.1, cx + 3.5, cy + 0.85, 3.28, stone)     # porch slab over the door, steps
    for k in range(3):
        box(cx + 2.6, cy - 0.9, 0.0, cx + 3.2 + 0.35 * k, cy + 0.9, 0.9 - 0.3 * k, stone)
    # gallery: brackets, deck, railing; a smaller one round the lantern
    for k in range(12):
        a = 2 * math.pi * k / 12
        c, s = math.cos(a), math.sin(a)
        rod(cx + 1.45 * c, cy + 1.45 * s, h - 1.3, cx + 2.35 * c, cy + 2.35 * s, h - 0.05, 0.09, dk)
    cyl(cx, cy, h - 0.05, h + 0.25, 2.55, stone, n=24)
    for k in range(16):
        a, b = 2 * math.pi * k / 16, 2 * math.pi * (k + 1) / 16
        p, q = (cx + 2.42 * math.cos(a), cy + 2.42 * math.sin(a)), (cx + 2.42 * math.cos(b), cy + 2.42 * math.sin(b))
        rod(*p, h + 0.25, *p, h + 1.4, 0.05, dk)
        for z in (h + 0.85, h + 1.4):
            rod(*p, z, *q, z, 0.05, dk)
    cyl(cx, cy, h + 0.25, h + 0.62, 1.3, white, n=18)                   # lantern: parapet, lens, astragals, dome
    cyl(cx, cy, h + 0.3, h + 2.6, 1.1, mat("#ffe8a0", emit=3.0, tex="flat"), n=14)
    a0 = math.pi / 4                                                  # the way to the viewer; the beam goes round
    for k, (a, w) in {"lamp0": (a0, 0.42), "lamp1": (a0 - 1.0, 0.55), "lamp3": (a0 + 1.0, 0.55)}.items():
        pts = [(cx + r * math.cos(a + s * w), cy + r * math.sin(a + s * w)) for r, s in ((1.14, -1), (1.2, 0), (1.14, 1))]
        kit.glow(mesh([(x, y, z) for z in (h + 0.65, h + 2.25) for x, y in pts], [(0, 1, 4, 3), (1, 2, 5, 4)],
                      mat("#ffe8a0", emit=3.0, tex="flat")), k, 1.4, only=True)
    for k in range(8):
        a = 2 * math.pi * k / 8
        p = (cx + 1.18 * math.cos(a), cy + 1.18 * math.sin(a))
        rod(*p, h + 0.6, *p, h + 2.6, 0.05, dk)
    cyl(cx, cy, h + 2.55, h + 2.8, 1.5, iron, n=18)
    cyl(cx, cy, h + 2.8, h + 3.5, 1.4, red, n=18, r1=0.75)
    cyl(cx, cy, h + 3.5, h + 3.9, 0.75, red, n=18, r1=0.28)
    cyl(cx, cy, h + 3.9, h + 4.35, 0.26, iron, n=10)                    # ventilator, lightning rod, weather vane
    cyl(cx, cy, h + 4.35, h + 4.45, 0.4, iron, n=10)
    rod(cx, cy, h + 4.4, cx, cy, h + 6.0, 0.05, dk)
    box(cx - 0.6, cy - 0.03, h + 5.2, cx + 0.5, cy + 0.03, h + 5.45, dk)
    # keeper's house: log-brown boards or whitewash? whitewashed stone, slate roof, a glazed porch
    x0, y0, x1, y1, w = 8.6, 9.6, 14.4, 13.8, 2.9
    box(x0, y0, 0, x1, y1, w, white)
    box(x0 - 0.08, y0 - 0.08, 0, x1 + 0.08, y1 + 0.08, 0.45, stone)
    r = roofs.roof(x0, y0, x1, y1, w, 2.0, cover="tin", paint="red", along="x", over=0.4, og=0.3, seed=5, gable_m=mat("#d8d4c6", tex="plaster"), fascia="#d0ccc0")
    roofs.stack(10.2, 11.0, r.z_at(10.2, 11.0), h=1.3, w=0.7, seed=3)
    D.window_row("y", x1, y1, 0.95, 8.9, 11.9, 2, w=1.0, h=1.25)
    D.window_row("x", x1, y1, 0.95, 9.9, 11.7, 1, w=1.0, h=1.25)
    D.door("y", y1, 13.0, z=0.3, w=1.0, h=2.0, colour="#4a6474", canopy=False, lamp=False)
    box(12.2, y1, 0, 13.8, y1 + 0.8, 0.3, stone)
    box(12.1, y1, 2.45, 13.9, y1 + 0.9, 2.57, mat("#7a3a30", tex="metal"))
    for xx in (12.2, 13.75):
        rod(xx, y1 + 0.8, 0.3, xx, y1 + 0.8, 2.45, 0.06, frame)
    # yard: slab path from the tower to the house and out, woodpile, upturned boat, flag of drying nets
    path = mat("#a09c90", tex="panel")
    for k in range(5):
        box(9.6 + 0.06 * (k % 2), 5.0 + k * 0.9, 0, 10.7, 5.75 + k * 0.9, 0.06, path)
    for k in range(6):
        box(10.9 + k * 0.85, 5.1 + 0.05 * (k % 2), 0, 11.65 + k * 0.85, 6.1, 0.06, path)
    log, cut = mat("#6c5038", tex="wood"), mat("#c0a070", tex="flat")
    for j in range(3):
        for i in range(8 - j):
            limb((14.5, 10.2 + i * 0.36 + j * 0.18, 0.2 + j * 0.32), (15.4, 10.2 + i * 0.36 + j * 0.18, 0.2 + j * 0.32), 0.17, 0.17, log, n=7)
            limb((15.4, 10.2 + i * 0.36 + j * 0.18, 0.2 + j * 0.32), (15.42, 10.2 + i * 0.36 + j * 0.18, 0.2 + j * 0.32), 0.14, 0.14, cut, n=7)
    hull, keel = mat("#4c6e84", tex="wood"), mat("#d8d4c6", tex="flat")
    prof = lambda t: 0.75 * (1 - abs(2 * t - 1) ** 2.6)                 # half width along the boat, keel up
    n, L, bx, by = 8, 4.2, 10.6, 2.6
    v = []
    for i in range(n + 1):
        t = i / n
        q = prof(t)
        v += [(bx + t * L, by - q, 0.1), (bx + t * L, by - q * 0.7, 0.5), (bx + t * L, by, 0.75 - 0.1 * abs(2 * t - 1)), (bx + t * L, by + q * 0.7, 0.5), (bx + t * L, by + q, 0.1)]
    mesh(v, [(i * 5 + j, i * 5 + j + 1, i * 5 + j + 6, i * 5 + j + 5) for i in range(n) for j in range(4)], hull, "boat")
    box(bx, by - 0.05, 0.62, bx + L, by + 0.05, 0.84, keel)
    for x in (11.5, 13.6):
        box(x - 0.1, by - 0.9, 0, x + 0.1, by + 0.9, 0.12, log)
    # signal mast with a yard and storm cones
    mx, my = 14.2, 7.9
    cyl(mx, my, 0, 8.6, 0.13, frame, n=8, r1=0.08)
    rod(mx - 1.2, my, 6.9, mx + 1.2, my, 6.9, 0.06, frame)
    for dx, up in ((-0.9, 1), (0.9, 0)):
        rod(mx + dx, my, 5.4, mx + dx, my, 6.9, 0.03, dk)
        kit.cyl(mx + dx, my, 5.4, 6.1, 0.4 if up else 0.05, dk, n=10, r1=0.05 if up else 0.4)
    for axis, at, a, b in (("y", 15.7, 0.5, 4.7), ("y", 15.7, 6.5, 15.7), ("x", 15.7, 0.5, 15.7)):      # the gate is left open
        picket(axis, at, a, b, h=1.1, color="#b4b0a4")


@kind
def buoy(part=None):
    """Channel buoy, also the waterways' toolbar icon (693, 20 x 20 px from the sprite's origin): a red steel float with a
    deck, a lattice cage with slatted day marks, a yellow lantern and the cone on top; broken foam where the sea laps at it."""
    before = set(__import__("bpy").data.objects)
    red, dk, yl = mat("#b83024", rough=0.5, tex="metal"), mat("#40302c", tex="flat"), mat("#d8a830", tex="flat")
    white = mat("#e8e4d8", tex="flat")
    cyl(0, 0, -0.1, 0.35, 2.0, dk, n=24)                                # wet, weedy waterline
    cyl(0, 0, 0.35, 1.05, 2.0, red, n=24)
    cyl(0, 0, 1.05, 1.5, 2.0, white, n=24, r1=1.75)
    cyl(0, 0, 1.5, 1.6, 1.75, red, n=24)
    for k in range(4):                                                  # lifting eyes, a hatch
        a = math.pi / 4 + k * math.pi / 2
        box(1.5 * math.cos(a) - 0.12, 1.5 * math.sin(a) - 0.12, 1.6, 1.5 * math.cos(a) + 0.12, 1.5 * math.sin(a) + 0.12, 1.9, dk)
    leg = lambda k, z: ((1.15 - 0.17 * (z - 1.6)) * math.cos(k * math.pi / 2), (1.15 - 0.17 * (z - 1.6)) * math.sin(k * math.pi / 2), z)
    for k in range(4):
        limb(leg(k, 1.6), leg(k, 4.5), 0.13, 0.11, red, n=6)
        for z0, z1 in ((1.6, 2.6), (3.7, 4.5)):
            limb(leg(k, z0), leg(k + 1, z1), 0.06, 0.06, red, n=5)
        for i in range(4):                                              # slats of the day mark
            z = 2.65 + i * 0.29
            p, q = leg(k, z), leg(k + 1, z)
            mesh([p, q, (q[0], q[1], z + 0.22), (p[0], p[1], z + 0.22)], [(0, 1, 2, 3)], red, "slat")
    cyl(0, 0, 4.45, 4.6, 0.85, dk, n=14)
    cyl(0, 0, 4.6, 5.15, 0.36, yl, n=12)
    cyl(0, 0, 5.15, 5.3, 0.48, dk, n=12)
    cone(0, 0, 5.4, 6.3, 0.6, red, n=14)
    objs = [o for o in __import__("bpy").data.objects if o not in before]
    from mathutils import Matrix
    lean = Matrix.Translation((5.9, 10.9, 0.0)) @ Matrix.Rotation(math.radians(5), 4, "Y") @ Matrix.Rotation(math.radians(-3), 4, "X")
    for o in objs:                                                      # it nods in the swell
        o.matrix_world = lean @ o.matrix_world
    foam = mat("#9aa8b0", tex="flat")
    for r, w, a0, a1 in ((2.2, 0.28, -0.5, 1.9), (2.25, 0.22, 2.3, 4.6), (2.9, 0.16, 0.1, 1.3), (2.95, 0.14, 3.4, 4.3)):
        n = 10
        pts = [(5.9 + q * math.cos(a0 + (a1 - a0) * i / n), 10.9 + q * math.sin(a0 + (a1 - a0) * i / n), 0.01)
               for q, seq in ((r, range(n + 1)), (r + w, range(n, -1, -1))) for i in seq]
        mesh(pts, [(i, i + 1, 2 * n - i, 2 * n + 1 - i) for i in range(n)], foam, "foam")


NOCLIP.add("buoy")


# ---------------------------------------------------------------- company headquarters

def hq_size(size):
    """(floors, footprint of the main block in the 32 x 32 m area) per HQ size 0..4."""
    return size


@gkind
def hq_ground(size=0):
    """The HQ's plaza over its 2 x 2 tiles: granite paving, lawns with clipped bushes, a fountain on the
    forecourt (south tile), the company's flags; for the tiny and small HQ the office itself (_small_plaza)."""
    z = 0.002
    # lawns along the outer edges, right to the rim: a strip of paving left there shows as white chips at the tile corners
    lawns = [(29.0, 1.0, 33.0, 33.0), (1.0, 29.0, 29.0, 33.0)]
    if size == 0:
        lawns += [(1.0, 1.0, 6.4, 27.0), (6.4, 21.6, 20.6, 28.0)]
    elif size == 1:
        lawns += [(1.0, 1.0, 7.4, 27.0)]
    xs = sorted({-1.0, 33.0} | {v for l in lawns for v in (l[0], l[2])})
    ys = sorted({-1.0, 33.0} | {v for l in lawns for v in (l[1], l[3])})
    pm, jm = mat("#9c9890", tex="panel"), mat("#7c7a74", tex="flat")
    for a0, a1 in zip(xs, xs[1:]):
        for b0, b1 in zip(ys, ys[1:]):
            if any(l[0] <= a0 and a1 <= l[2] and l[1] <= b0 and b1 <= l[3] for l in lawns):
                continue
            box(a0, b0, 0, a1, b1, z, pm)
            for k in range(1, 16):
                c = k * 2.0
                if a0 < c < a1:
                    box(c - 0.03, b0, z, c + 0.03, b1, z + 0.0005, jm)
                if b0 < c < b1:
                    box(a0, c - 0.03, z, a1, c + 0.03, z + 0.0005, jm)
    if not kit.LOT:                       # the big HQs are one sprite in every climate: planted beds, no lawn (lots_spec.HQ)
        for l in lawns:
            box(l[0], l[1], 0, l[2], l[3], z, mat("#6a5a44", tex="roof"))
    from models.treeplace import shrub
    for k, u in enumerate((3.0, 7.0, 11.0, 20.0, 24.0, 28.0)):
        shrub(30.2, u, r=0.8, seed=11 + k)
        shrub(u, 30.2, r=0.8, seed=31 + k)
    if size < 2:
        _small_plaza(size)
        return
    # forecourt: fountain and flagpoles on the south tile
    cyl(24.0, 24.0, 0, 0.6, 2.6, mat(STONE, tex="plaster"), n=20)
    cyl(24.0, 24.0, 0.55, 0.62, 2.3, mat("#4c5c64", rough=0.1, tex="flat"), n=20)
    cyl(24.0, 24.0, 0.6, 1.6, 0.3, mat(STONE, tex="plaster"), n=10)
    for k in range(3):                    # their tops too must stay inside the south tile on screen: the wings are drawn over it
        fx, fy = 20.4 + k * 2.6, 28.0
        box(fx, fy, 0, fx + 0.1, fy + 0.1, 5.0, mat(STEEL, metal=0.5))
        box(fx + 0.1, fy, 4.0, fx + 1.4, fy + 0.06, 4.9, mat(CC if k != 1 else RED, tex="flat"))


def _small_plaza(size):
    """The yard and building of the tiny and small HQ. OpenTTD has no building sprite for these two sizes,
    everything is in the ground sprites, and what stands on the tiles behind is drawn over ground sprites:
    so the house stands towards the middle, where its roof stays inside the 2 x 2 tiles' outline on screen."""
    from models.industry_vehicles import tree
    z = 0.005
    asph, wl = mat("#5c5c5a", tex="roof"), mat("#c8c4b8", tex="flat")
    box(22.2, -1.0, 0, 28.6, 27.6, z, asph)                          # drive and parking bays
    box(28.6, 14.0, 0, 33.0, 17.4, z, asph)                          # the exit across the lawn
    box(22.05, -1.0, 0, 22.2, 27.6, 0.14, mat("#a8a49a", tex="panel"))        # kerb
    for k in range(6):
        box(24.0, 3.4 + k * 3.0, 0, 28.4, 3.5 + k * 3.0, z + 0.001, wl)
    _speckle(22.6, 1.0, 28.2, 27.0, 7, ("#4a4a48", "#545452"), 5, z=z + 0.0007, s=(0.5, 1.6))
    if size == 0:
        _small_office(8.0, 8.0, 17.0, 19.0, floors=1)
        _volga(26.2, 4.9)
        trees = ((12.0, 25.0, "birch", 7.0, 3), (18.6, 26.2, "lime", 6.0, 2), (4.6, 24.0, "birch", 6.0, 6))
    else:
        _small_office(9.0, 9.4, 18.2, 27.4, floors=2)
        _volga(26.2, 4.9)
        _volga(26.2, 7.9, colour="#a8a498")
        trees = ((17.0, 30.0, "birch", 7.0, 3), (30.2, 1.6, "lime", 5.0, 2))
    for (x, y, sp, h, sd) in trees:
        tree(x, y, sp, h=h, seed=sd)
    fx, fy = 20.4, 5.0                                                 # one flagpole, the state's red flag
    cyl(fx, fy, 0, 0.3, 0.5, mat(CONC_D, tex="panel"), n=10)
    box(fx - 0.05, fy - 0.05, 0.3, fx + 0.05, fy + 0.05, 7.0, mat(STEEL, metal=0.5))
    box(fx - 0.02, fy + 0.05, 5.7, fx + 0.03, fy + 2.0, 6.9, mat(RED, tex="flat"))


def _volga(x, y, colour="#1c1c1c"):
    """A GAZ-24 Volga (black: the director's), parked along x with its nose to +X: sills, bonnet, cabin with
    pillars and glass, chrome bumpers and grille, lamps, wheels with hub caps."""
    m = mat(colour, rough=0.25, metal=0.4, tex="metal")
    g = mat("#3c4450", rough=0.12, metal=0.35, tex="flat")
    ch = mat("#c4c4c0", rough=0.3, metal=0.7, tex="flat")
    box(x - 2.35, y - 0.88, 0.32, x + 2.35, y + 0.88, 0.72, m)
    mesh([(x - 2.3, y - 0.85, 0.72), (x + 2.3, y - 0.85, 0.72), (x + 2.3, y + 0.85, 0.72), (x - 2.3, y + 0.85, 0.72),
          (x - 2.25, y - 0.8, 0.98), (x + 2.2, y - 0.8, 0.94), (x + 2.2, y + 0.8, 0.94), (x - 2.25, y + 0.8, 0.98)],
         [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, "body")

    def cabin(xa, xb, xc, xd, w0, w1, z0, z1, mm):
        mesh([(xa, y - w0, z0), (xb, y - w0, z0), (xb, y + w0, z0), (xa, y + w0, z0),
              (xc, y - w1, z1), (xd, y - w1, z1), (xd, y + w1, z1), (xc, y + w1, z1)],
             [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mm, "cabin")
    cabin(x - 1.45, x + 0.95, x - 1.0, x + 0.4, 0.78, 0.64, 0.96, 1.42, g)
    cabin(x - 1.05, x + 0.45, x - 1.0, x + 0.38, 0.67, 0.62, 1.42, 1.5, m)                     # roof
    for t in (-0.38,):                                                                      # centre pillar
        box(x + t - 0.05, y + 0.66, 0.96, x + t + 0.05, y + 0.79, 1.42, m)
    box(x - 2.42, y - 0.86, 0.42, x - 2.33, y + 0.86, 0.56, ch)
    box(x + 2.33, y - 0.86, 0.42, x + 2.42, y + 0.86, 0.56, ch)
    box(x + 2.28, y - 0.5, 0.62, x + 2.36, y + 0.5, 0.82, ch)                                 # grille
    for s_ in (-0.68, 0.68):
        limb((x + 2.28, y + s_, 0.76), (x + 2.38, y + s_, 0.76), 0.12, 0.12, mat("#f0ecd8", tex="flat"), n=8)
    box(x - 2.2, y + 0.86, 0.7, x + 2.2, y + 0.9, 0.74, ch)                                   # side moulding
    for (wx, wy) in ((x - 1.42, y - 0.8), (x + 1.42, y - 0.8), (x - 1.42, y + 0.8), (x + 1.42, y + 0.8)):
        limb((wx, wy - 0.1, 0.33), (wx, wy + 0.1, 0.33), 0.33, 0.33, mat("#1a1a1a"), n=12)
        limb((wx, wy + 0.1, 0.33), (wx, wy + 0.12, 0.33), 0.15, 0.15, ch, n=8)


def _small_office(x0, y0, x1, y1, floors):
    """The first office of a small enterprise (a trust's management house of the 1950s-70s): red brick with
    white brick trim on a rendered plinth, a hipped iron roof with chimney, dormer and aerial, a porch with
    steps, double doors and a lamp, the enterprise's enamel board beside the door and one sign board in
    company colour; a notice board, a bench and a bicycle rack in the front yard. It stands in the ground
    sprites of the HQ's north (and east) tiles, front to +X."""
    from models.industry_detail import window_row, door as sdoor, downpipe, mushroom_vent
    br, tr = mat("#92503e", tex="brick"), mat("#d2ccbe", tex="brick")
    pl, dk = mat("#8c887e", tex="panel"), mat(STEEL_D, metal=0.4)
    fh, z0 = 3.2, 0.7
    top = z0 + floors * fh
    yc = (y0 + y1) / 2
    box(x0 - 0.1, y0 - 0.1, 0, x1 + 0.1, y1 + 0.1, z0, pl)
    box(x0, y0, z0, x1, y1, top, br)
    # white quoins at the visible corners, a string course per floor, a dentilled cornice
    for k in range(int((top - z0) / 0.8)):
        zz = z0 + k * 0.8
        w = 0.6 if k % 2 else 0.4
        box(x1 - w, y1 - w, zz, x1 + 0.06, y1 + 0.06, zz + 0.4, tr)
        box(x1 - 0.1, y0 - 0.02, zz, x1 + 0.06, y0 + w, zz + 0.4, tr)
        box(x0 - 0.02, y1 - 0.1, zz, x0 + w, y1 + 0.06, zz + 0.4, tr)
    for f in range(1, floors + 1):
        zz = z0 + f * fh - (0.0 if f < floors else 0.25)
        box(x1, y0, zz - 0.12, x1 + 0.1, y1 + 0.1, zz + 0.13, tr)
        box(x0, y1, zz - 0.12, x1, y1 + 0.1, zz + 0.13, tr)
    k = y0 + 0.3
    while k < y1:
        box(x1, k, top - 0.62, x1 + 0.08, k + 0.2, top - 0.38, tr)
        k += 0.55
    k = x0 + 0.3
    while k < x1:
        box(k, y1, top - 0.62, k + 0.2, y1 + 0.08, top - 0.38, tr)
        k += 0.55
    # windows: white surrounds with a keystone
    wm = mat("#e4e0d4", tex="flat")
    for f in range(floors):
        zz = z0 + f * fh + 0.85
        n = 2 if floors == 1 else 4
        for (ua, ub) in ((y0 + 0.5, yc - 1.5), (yc + 1.5, y1 - 0.5)):
            for i in range(n):
                c = ua + (ub - ua) * (i + 0.5) / n
                box(x1, c - 0.72, zz - 0.12, x1 + 0.05, c + 0.72, zz + 1.72, tr)
                box(x1, c - 0.14, zz + 1.72, x1 + 0.07, c + 0.14, zz + 1.98, tr)
            window_row("x", x1 + 0.05, y1, zz, ua, ub, n, w=1.1, h=1.6)
        ny = 3
        for i in range(ny):
            c = x0 + 0.5 + (x1 - x0 - 1.0) * (i + 0.5) / ny
            box(c - 0.72, y1, zz - 0.12, c + 0.72, y1 + 0.05, zz + 1.72, tr)
            box(c - 0.14, y1, zz + 1.72, c + 0.14, y1 + 0.07, zz + 1.98, tr)
        window_row("y", x1, y1 + 0.05, zz, x0 + 0.5, x1 - 0.5, ny, w=1.1, h=1.6)
        if f:
            box(x1, yc - 0.75, zz - 0.12, x1 + 0.05, yc + 0.75, zz + 1.72, tr)
            window_row("x", x1 + 0.05, y1, zz, yc - 0.7, yc + 0.7, 1, w=1.2, h=1.6)
    # hipped iron roof, standing seams, eaves gutter, chimneys, dormer, aerial
    rh = 2.6
    rm = mat("#5e6a5c", rough=0.55, metal=0.3, tex="metal")
    seam = mat("#4c574b", tex="flat")
    o = 0.55
    X0, Y0, X1, Y1 = x0 - o, y0 - o, x1 + o, y1 + o
    box(X0, Y0, top, X1, Y1, top + 0.16, wm)
    hip(x0, y0, x1, y1, top + 0.16, rh, rm, over=o)
    d, xc = (X1 - X0) / 2, (X0 + X1) / 2
    zr = top + 0.19
    k = Y0 + 0.7
    while k < Y1 - 0.3:                                              # seams down the +X slope
        t = min(1.0, (k - Y0) / d, (Y1 - k) / d)
        rod(X1, k, zr, X1 - d * t, k, zr + rh * t, 0.035, seam)
        k += 0.9
    k = X0 + 0.7
    while k < X1 - 0.3:                                              # and down the +Y hip
        t = min(1.0, (k - X0) / d, (X1 - k) / d)
        rod(k, Y1, zr, k, Y1 - d * t, zr + rh * t, 0.035, seam)
        k += 0.9
    rod(xc, Y0 + d, zr + rh, xc, Y1 - d, zr + rh, 0.07, seam)
    rod(X1, Y1, zr, xc, Y1 - d, zr + rh, 0.06, seam)
    rod(X1, Y0, zr, xc, Y0 + d, zr + rh, 0.06, seam)
    for cy in ((y0 + 4.0,) if floors == 1 else (y0 + 5.0, y1 - 5.5)):
        box(xc - 0.45, cy - 0.35, top + 1.0, xc + 0.45, cy + 0.35, top + rh + 1.2, br)
        box(xc - 0.55, cy - 0.45, top + rh + 1.2, xc + 0.55, cy + 0.45, top + rh + 1.38, tr)
        for q in (-0.2, 0.2):
            cyl(xc + q, cy, top + rh + 1.38, top + rh + 1.7, 0.12, mat("#5c4034"), n=8)
    # dormer over the porch
    zd = top + 0.75
    box(x1 - 2.6, yc - 0.9, zd, x1 - 0.7, yc + 0.9, zd + 1.0, wm)
    gable(x1 - 3.0, yc - 0.9, x1 - 0.7, yc + 0.9, zd + 1.0, 0.8, rm, along="x", over=0.18)
    box(x1 - 0.7, yc - 0.5, zd + 0.15, x1 - 0.66, yc + 0.5, zd + 0.9, mat("#3e4452", rough=0.12, metal=0.35, tex="flat"))
    ay = y1 - 2.4
    rod(xc, ay - 1.0, top + rh * 0.6, xc, ay - 1.0, top + rh + 3.2, 0.045, dk)                 # wireless aerial
    for q in (0.0, 0.5, 1.0):
        rod(xc, ay - 1.7 + q * 0.2, top + rh + 3.1 - q, xc, ay - 0.3 - q * 0.2, top + rh + 3.1 - q, 0.03, dk)
    for u in (y0 + 0.25, y1 - 0.5):
        downpipe("x", x1, u, 0.2, top)
    downpipe("y", y1, x0 + 0.8, 0.2, top)
    # porch: steps, slab, two posts, a gabled canopy whose fascia carries the company colour, doors, lamp
    for k in range(3):
        box(x1 + 0.1, yc - 1.7, 0, x1 + 3.1 - k * 0.4, yc + 1.7, z0 * (k + 1) / 3, pl)
    for s_ in (-1.35, 1.35):
        box(x1 + 1.75, yc + s_ - 0.13, z0, x1 + 2.01, yc + s_ + 0.13, z0 + 2.7, wm)
        rod(x1 + 0.1, yc + s_, z0 + 0.95, x1 + 1.9, yc + s_, z0 + 0.95, 0.04, dk)
        for q in range(5):
            rod(x1 + 0.3 + q * 0.36, yc + s_, z0, x1 + 0.3 + q * 0.36, yc + s_, z0 + 0.95, 0.025, dk)
    box(x1, yc - 1.6, z0 + 2.7, x1 + 2.1, yc + 1.6, z0 + 2.9, wm)
    box(x1 + 2.1, yc - 1.6, z0 + 2.62, x1 + 2.16, yc + 1.6, z0 + 3.0, mat(CC, tex="flat"))
    gable(x1 - 0.2, yc - 1.6, x1 + 2.0, yc + 1.6, z0 + 2.9, 0.85, rm, along="x", over=0.14)
    for s_ in (-0.42, 0.42):
        box(x1, yc + s_ - 0.4, z0, x1 + 0.08, yc + s_ + 0.4, z0 + 2.25, mat("#6a4a30", tex="wood"))
        box(x1 + 0.08, yc + s_ - 0.24, z0 + 1.1, x1 + 0.1, yc + s_ + 0.24, z0 + 2.05, mat("#3e4452", rough=0.12, tex="flat"))
    box(x1 + 0.05, yc - 0.12, z0 + 2.38, x1 + 0.3, yc + 0.12, z0 + 2.6, mat("#ffe8b0", emit=0.9, tex="flat"))
    box(x1, yc + 1.05, z0 + 1.2, x1 + 0.08, yc + 1.55, z0 + 1.95, mat(RED, tex="flat"))         # enamel board
    box(x1 + 0.08, yc + 1.15, z0 + 1.45, x1 + 0.09, yc + 1.45, z0 + 1.52, mat("#d8b860", tex="flat"))
    # the sign over the windows, white on company colour, on the wall right of the porch
    w = 4.9 if floors == 1 else 7.8
    ys = yc + 1.6 if floors == 2 else y1 - w - 0.35
    zs = z0 + fh - 0.42 if floors == 2 else top - 0.68
    slogan("ПРАВЛЕНИЕ" if floors == 2 else "КОНТОРА", "x", x1 + 0.12, y1, ys, ys + w, zs - 0.3, h=1.2, bg=CC)
    # front yard: notice board with posters, bench, litter bin, bicycle rack, kerbed flower bed
    nx, ny = x1 + 2.4, y1 - 1.5 if floors == 1 else y1 - 4.6
    for s_ in (-1.25, 1.25):
        box(nx - 0.06, ny + s_ - 0.06, 0, nx + 0.06, ny + s_ + 0.06, 2.5, dk)
    box(nx - 0.05, ny - 1.25, 0.8, nx + 0.08, ny + 1.25, 2.3, mat("#5c4430", tex="wood"))
    gable(nx - 0.3, ny - 1.4, nx + 0.35, ny + 1.4, 2.4, 0.3, rm, along="y", over=0.02)
    for q, (c, z_, h_) in enumerate((("#e4dcc4", 1.0, 1.1), (RED, 1.25, 0.85), ("#d8d0b8", 1.0, 0.7), ("#c8b888", 1.15, 0.95))):
        box(nx + 0.08, ny - 1.12 + q * 0.58, z_, nx + 0.1, ny - 0.66 + q * 0.58, z_ + h_, mat(c, tex="flat"))
    by = y0 + 1.6
    wd = mat("#7c5c3c", tex="wood")
    for q in range(3):
        box(x1 + 1.1 + q * 0.2, by - 1.0, 0.45, x1 + 1.24 + q * 0.2, by + 1.0, 0.5, wd)
        box(x1 + 0.95, by - 1.0, 0.6 + q * 0.17, x1 + 1.0, by + 1.0, 0.72 + q * 0.17, wd)
    for s_ in (-0.8, 0.8):
        box(x1 + 0.95, by + s_ - 0.05, 0, x1 + 1.65, by + s_ + 0.05, 0.45, mat(CONC_D, tex="panel"))
    cyl(x1 + 1.3, by + 1.6, 0, 0.7, 0.2, dk, n=8)
    from models.treeplace import shrub
    box(x0 + 0.8, y1 + 1.0, 0, x1 - 0.4, y1 + 2.0, 0.14, pl)
    box(x0 + 0.95, y1 + 1.15, 0.1, x1 - 0.55, y1 + 1.85, 0.16, mat("#4c3c28", tex="roof"))
    k = x0 + 1.4
    q = 0
    while k < x1 - 0.8:
        shrub(k, y1 + 1.5, r=0.5, seed=50 + q)
        k, q = k + 1.35, q + 1


def _ministry(size):
    """The building of the medium, large and huge HQ: an L of office blocks over the N, W and E tiles,
    open to the forecourt on the S tile."""
    floors, fh = {2: 4, 3: 9, 4: 11}[size], 3.2
    top = 0.8 + floors * fh
    stone = mat("#c8bcac" if size == 4 else "#b8b4aa", tex="plaster" if size == 4 else "panel")
    # wing along y over the N and E tiles, wing along x over the N and W tiles
    wings = ((2.0, 2.0, 14.0, 30.0), (14.0, 2.0, 30.0, 14.0))
    for (x0, y0, x1, y1) in wings:
        box(x0, y0, 0, x1, y1, 0.8, mat("#8c8478", tex="panel"))
        box(x0, y0, 0.8, x1, y1, top, stone)
        for k in range(floors):
            z = 0.8 + k * fh
            windows_on("x", x0, y0, x1, y1, z + 0.9, 1, fh, w=1.3, h=1.6, pitch=2.0, glass="#3c4050")
            windows_on("y", x0, y0, x1, y1, z + 0.9, 1, fh, w=1.3, h=1.6, pitch=2.0, glass="#3c4050")
        if size == 4:
            for u in range(4, 30, 4):                                       # pilasters
                if x1 > 20:
                    box(u - 0.25, y1, 0.8, u + 0.25, y1 + 0.2, top - 1.0, mat(TRIM, tex="plaster"))
                if y1 > 20:
                    box(x1, u - 0.25, 0.8, x1 + 0.2, u + 0.25, top - 1.0, mat(TRIM, tex="plaster"))
        box(x0 - 0.3, y0 - 0.3, top, x1 + 0.3, y1 + 0.3, top + 0.6, mat(CC, tex="flat"))   # cornice in company colour
        box(x0, y0, top + 0.6, x1, y1, top + 0.8, mat(ROOF, tex="roof"))
    # entrance: a portico in the inner corner, facing the forecourt
    box(14.0, 14.0, 0, 17.0, 17.0, 0.8, mat("#8c8478", tex="panel"))
    for (cx, cy) in ((16.4, 9.0), (16.4, 11.5), (9.0, 16.4), (11.5, 16.4)):
        cyl(cx, cy, 0.8, 7.0, 0.35, mat(TRIM, tex="plaster"), n=10)
    box(14.0, 7.5, 7.0, 17.0, 13.0, 7.6, mat(TRIM, tex="plaster"))
    box(7.5, 14.0, 7.0, 13.0, 17.0, 7.6, mat(TRIM, tex="plaster"))
    if size >= 3:
        # roof sign in company colour letters
        text("ПРАВЛЕНИЕ", 13.0, 29.0, top + 1.0, 1.6, mat(CC, tex="flat"), face="y", depth=0.15, width=9.0)
    if size == 4:
        # the Stalinist tower with a spire over the N tile
        tx0, ty0, tx1, ty1 = 3.0, 3.0, 12.0, 12.0
        t2 = top + 9.0
        box(tx0, ty0, top, tx1, ty1, t2, stone)
        windows_on("x", tx0, ty0, tx1, ty1, top + 1.2, 3, 2.8, w=1.2, h=1.6, pitch=1.8, glass="#3c4050")
        windows_on("y", tx0, ty0, tx1, ty1, top + 1.2, 3, 2.8, w=1.2, h=1.6, pitch=1.8, glass="#3c4050")
        box(tx0 - 0.3, ty0 - 0.3, t2, tx1 + 0.3, ty1 + 0.3, t2 + 0.6, mat(TRIM, tex="plaster"))
        box(tx0 + 1.5, ty0 + 1.5, t2 + 0.6, tx1 - 1.5, ty1 - 1.5, t2 + 5.0, stone)
        cone((tx0 + tx1) / 2, (ty0 + ty1) / 2, t2 + 5.0, t2 + 13.0, 2.0, mat("#a08030", rough=0.3, metal=0.7, tex="flat"), n=8)
        star((tx0 + tx1) / 2, (ty0 + ty1) / 2, t2 + 13.8, 0.9, mat(RED, emit=0.6, tex="flat"))
    from models.industry_detail import lift_room, vent_unit, mushroom_vent, roof_hatch, door as sdoor
    if size == 3:
        lift_room(5.0, 5.0, 10.0, 10.0, top + 0.8, h=2.6, wall="#b8b4aa")       # lift machine room
    # roof plant on the wings: air handling units, extractors, hatches
    vent_unit(4.0, 18.0, 8.0, 21.0, top + 0.8, h=1.2)
    vent_unit(18.0, 4.0, 21.0, 8.0, top + 0.8, h=1.2)
    for (vx, vy) in ((10.0, 24.0), (24.0, 10.5), (11.0, 13.0)):
        mushroom_vent(vx, vy, top + 0.8, r=0.4)
    roof_hatch(5.5, 26.0, top + 0.8)
    roof_hatch(26.0, 5.5, top + 0.8)
    # entrance doors in the inner corner under the portico
    for u in (9.4, 11.6):
        sdoor("x", 14.0, u, z=0.8, w=1.2, h=3.0, colour="#4c3c2c", canopy=False, lamp=False)
        sdoor("y", 14.0, u, z=0.8, w=1.2, h=3.0, colour="#4c3c2c", canopy=False, lamp=False)
    for (ax, ay) in ((8.0, 24.0), (24.0, 8.0)):
        box(ax - 0.05, ay - 0.05, top + 0.8, ax + 0.05, ay + 0.05, top + 3.5, mat(STEEL, metal=0.5))


@kind
def hq_building(size=2):
    _ministry(size)
