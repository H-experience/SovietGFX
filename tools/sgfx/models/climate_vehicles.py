"""Sub-arctic and sub-tropical Soviet vehicles: lorries, wagons and locomotives for the cargos and
engines that only exist in those climates. They are base-grf sprites (the climate grfs never
replace vehicles), see jobs/climate_jobs_vehicles.py for which sprite is which engine.

build(kind=..., ...):
  road:  kind="lorry", cab=gaz51|zil130|gaz53|kamaz|maz, body=..., load=False
         bodies: reefer (food), paper (the temperate steel flatbed with paper reels), copper (the
         temperate tipper with copper ore), water (drinking-water tank), fruit (lattice body, crates),
         rubber (steel dropside on hoops, rubber bales)
  rail:  kind="w_<wagon>" (reefer, paper, copper, water, fruit, rubber; "f_" prefix for the monorail and
         maglev versions) or a locomotive kind (LOCOS); dir=0..7, load=...

Same conventions as veh.py / trucks.py (lorries drive towards +X, centred on the origin; render.py
turns and scales them) and rail.py (8 m long, rail head at z = 0; build() stretches the diagonal
views and applies rail.WORLD_SHIFT). The empty paper / copper lorries and wagons are temperate
sprites (steel flatbed, ore tipper / gondola): the loaded versions here build exactly those through
trucks.py / rail.py and add the load, so empty and loaded always match.
"""
import math
import kit
from kit import box, mat
from models import vparts, trucks, rail
from models.vparts import (CC, RUBBER, LAMP, TAIL, AMBER, CHASSIS, acyl, arc, m_cc, m_glass, pane, prism, sbox,
                           outline, louvres)
from models.rail import HL, B, ZF, dark, star
from models import rail_loco as RL
from models.rail_loco import (CREAM, YELLOW, REDB, BLACK, fbox, lamp, stripe, windscreen, side_prism, headstock,
                              louvres_side, bogie3, frame_skirt, fuel_tank, roof_box, box_loco_body, C_CREAM, C_WHITE,
                              C_YELLOW, C_GREY, paint, belt, front_belt, fan, stack, ends, cab_door, cab_window)

# ---------------------------------------------------------------- shared bits

COPPER = ("#6e6a4c", "#3a9a6c", "#2e8a62", "#9a5a30", "#3aa86a")


def copper_heap(x0, x1, b, z1, top):
    """Copper ore: olive-brown rock studded with green malachite and rusty lumps on its surface."""
    h = top - z1
    trucks.heap(x0, x1, b, z1, top, mat(COPPER[0], 0.85, tex="flat"))

    def surface(fx, a):           # height of trucks.heap's loft at (fraction along x, |y| / b)
        ex = max(0.0, abs(fx - 0.5) - 0.22) / 0.28        # 0 on the ridge, 1 at the ends
        a = max(a, ex)
        if a <= 0.3:
            return top
        if a <= 0.72:
            return top - (top - (z1 + 0.55 * h)) * (a - 0.3) / 0.42
        return z1 + 0.55 * h * (1 - (a - 0.72) / 0.28)
    rock = ("#7e7658", "#5e5a44", "#8c7c5a", "#6a6650")
    k = 0
    for i in range(15):
        for j in range(7):
            k += 1
            h1, h2 = ((k * 37) % 101) / 101.0, ((k * 61) % 97) / 97.0       # fixed jitter
            fx = 0.05 + 0.9 * (i + h1) / 15
            fy = -0.85 + 1.7 * (j + h2) / 7
            z = surface(fx, abs(fy))
            r = 0.07 + 0.06 * h2
            c = (k * 13) % 10
            col = COPPER[1 + c % 2] if c < 3 else (COPPER[3] if c == 3 else rock[c % 4])
            kit.ball(x0 + (x1 - x0) * fx, b * fy, z - r * 0.25, r, mat(col, 0.85, tex="flat"), sz=0.55, n=6)


_orig_load_heap = trucks.load_heap


def _load_heap(kind, x0, x1, b, z1, top):
    if kind == "copper":
        return copper_heap(x0, x1, b, z1, top)
    return _orig_load_heap(kind, x0, x1, b, z1, top)


trucks.load_heap = _load_heap          # rail.gondola("copper") and trucks.tipper(load="copper") use it


def label(s, x0, x1, z, size, col, b, depth=0.03):
    """The word s on both sides of a body (|y| = b), centred between x0 and x1, baseline z,
    reading from the rear forward on the left, from the front back on the right side."""
    m = mat(col, 0.6, tex="flat")
    w = min(x1 - x0, size * 0.62 * len(s))
    xa = (x0 + x1) / 2 + w / 2
    kit.text(s, xa, b, z, size, m, face="y", depth=depth, width=w)
    o = kit.text(s, xa, b, z, size, m, face="y", depth=depth, width=w)
    for v in o.data.vertices:                     # the second copy turned round (180 deg) to the -Y side
        v.co.x, v.co.y = (x0 + x1) - v.co.x, -v.co.y
    o.data.update()


def crate(x, y, z, l, w, h, fruit, k):
    """A wooden fruit crate (slatted), heaped with fruit."""
    wood = mat(("#a07a4a", "#8a6a40", "#b08a58")[k % 3], 0.9, tex="wood")
    box(x - l / 2, y - w / 2, z, x + l / 2, y + w / 2, z + h, wood)
    for zz in (z + h * 0.3, z + h * 0.65):          # the gaps between the slats
        box(x - l / 2 - 0.005, y - w / 2 - 0.005, zz, x + l / 2 + 0.005, y + w / 2 + 0.005, zz + 0.025, dark("#3a2a1a"))
    fm = mat(fruit, 0.6, tex="flat")
    box(x - l / 2 + 0.015, y - w / 2 + 0.015, z + h - 0.02, x + l / 2 - 0.015, y + w / 2 - 0.015, z + h + 0.07, fm)
    for i, (fx, fy) in enumerate(((-0.25, -0.2), (0.2, 0.15), (0.0, -0.05), (-0.1, 0.25), (0.28, -0.22))):
        kit.ball(x + fx * l, y + fy * w, z + h + 0.07, 0.07, fm, n=6)


FRUITS = ("#f08a10", "#e8c020", "#d83a18", "#90c030", "#f47a08", "#e8b018")


def fruit_load(x0, x1, b, z0, layers=2, cl=0.55, cw=0.4, ch=0.3):
    nx = max(1, int((x1 - x0) / (cl + 0.04)))
    ny = max(1, int(2 * b / (cw + 0.03)))
    k = 0
    for j in range(layers):
        for ix in range(nx):
            for iy in range(ny):
                k += 1
                if j == layers - 1 and (ix * 3 + iy * 5) % 7 == 0:
                    continue                              # a few gaps in the top layer
                x = x0 + (ix + 0.5) * (x1 - x0) / nx
                y = -b + (iy + 0.5) * 2 * b / ny
                crate(x, y, z0 + j * (ch + 0.01), cl, cw, ch, FRUITS[(k * 7 + j) % len(FRUITS)], k)
    return z0 + layers * (ch + 0.01)


def bale(x, y, z, l, w, h, k):
    m = mat(("#d8c088", "#c8a460", "#e0cc98", "#b88c48")[k % 4], 0.6, tex="flat")      # pale crepe rubber
    box(x - l / 2, y - w / 2, z, x + l / 2, y + w / 2, z + h, m)
    box(x - l / 2 - 0.01, y - 0.03, z, x + l / 2 + 0.01, y + 0.03, z + h + 0.01, dark("#5a4a32"))     # band


def rubber_load(x0, x1, b, z0, layers=3, bl=0.62, bw=0.45, bh=0.28):
    nx = max(1, int((x1 - x0) / (bl + 0.03)))
    ny = max(1, int(2 * b / (bw + 0.03)))
    k = 0
    for j in range(layers):
        off = 0.5 * (j % 2)
        for ix in range(nx - (j % 2)):
            for iy in range(ny):
                k += 1
                if j == layers - 1 and (ix + iy) % 3 == 0:
                    continue
                x = x0 + (ix + 0.5 + off) * (x1 - x0) / nx
                y = -b + (iy + 0.5) * 2 * b / ny
                bale(x, y, z0 + j * (bh + 0.005), bl, bw, bh, k + j)
    top = z0 + layers * (bh + 0.005)
    net = dark("#3a3226")                                   # rope net over the stack
    for i in range(5):
        x = x0 + 0.1 + i * (x1 - x0 - 0.2) / 4
        box(x - 0.02, -b, top - 0.02, x + 0.02, b, top + 0.02, net)
    box(x0, -0.02, top - 0.02, x1, 0.02, top + 0.02, net)
    return top


def reels(x0, x1, b, z0, standing=False, r=0.42, rows=None):
    """Paper reels: white newsprint with grey cores and a few kraft-wrapped ones."""
    whites = ("#ece8dc", "#e4e0d2", "#f0ece2", "#c8a878")
    core = dark("#5a5650")
    if standing:
        ny = rows or 2
        nx = max(1, int((x1 - x0) / (2 * r + 0.05)))
        h = 1.1
        k = 0
        for ix in range(nx):
            for iy in range(ny):
                k += 1
                x = x0 + (ix + 0.5) * (x1 - x0) / nx
                y = -b + (iy + 0.5) * 2 * b / ny
                m = mat(whites[3 if k % 5 == 3 else k % 3], 0.7, tex="flat")
                acyl("z", (x, y), z0, z0 + h, r, m, n=16)
                acyl("z", (x, y), z0 + h - 0.01, z0 + h + 0.005, 0.12, core, n=8)
                acyl("z", (x, y), z0 + h * 0.45, z0 + h * 0.5, r + 0.01, dark("#8a8478"), n=16)       # band
        return z0 + h
    n = max(1, int((x1 - x0) / (2 * r + 0.06)))
    for i in range(n):
        x = x0 + (i + 0.5) * (x1 - x0) / n
        m = mat(whites[3 if i % 4 == 2 else i % 3], 0.7, tex="flat")
        acyl("y", (x, z0 + r), -b + 0.08, b - 0.08, r, m, n=16)
        for s in (1, -1):
            acyl("y", (x, z0 + r), s * (b - 0.08) - 0.006, s * (b - 0.08) + 0.006, 0.12, core, n=8)
        for xx in (x - r * 0.75, x + r * 0.75):                                   # wooden chocks
            box(xx - 0.07, -b + 0.15, z0, xx + 0.07, b - 0.15, z0 + 0.12, mat("#6a5434", 0.9, tex="wood"))
    for i in range(n):                                                             # straps over the reels
        x = x0 + (i + 0.5) * (x1 - x0) / n
        acyl("y", (x, z0 + r), -0.05, 0.05, r + 0.015, dark("#1a1a1a"), n=16)
    return z0 + 2 * r


# ---------------------------------------------------------------- lorries

def chassis_for(cab):
    """Cab + chassis exactly as trucks.lorry builds them; returns (x0, x1, b, z0, big)."""
    if cab in ("kamaz", "maz"):
        c, xr, z0 = trucks._cabover(cab, None, False)
    else:
        c, xr, z0 = trucks._bonnet(cab, None, False)
    return xr, c.xb - 0.12, c.b + 0.02, z0, cab in ("kamaz", "maz", "zil131")


def temperate_body(cab, body, fname):
    """trucks.lorry(cab, body) unchanged (the empty temperate lorry), capturing the arguments of
    the body function fname so a load can be put on it."""
    orig = getattr(trucks, fname)
    got = []

    def spy(*a, **k):
        got.append((a, k))
        return orig(*a, **k)
    setattr(trucks, fname, spy)
    try:
        trucks.lorry(cab, body, False)
    finally:
        setattr(trucks, fname, orig)
    return got[0]


def reefer_box(x0, x1, b, z0, h, unit=True, big=False):
    """Insulated / refrigerated van: thick cream walls with a company-colour band, a fridge unit on
    the front wall, ПРОДУКТЫ on the sides."""
    z1 = trucks.boxvan(x0, x1, b, z0, h=h, col=mat("#dcd8cc", 0.55, tex="flat"), stripe=None, ribs=True,
                       roof_col=mat("#c4c2b8", 0.6))
    rub = dark("#141414")
    for s in (1, -1):                       # company-colour band low on the sides (dark lines either side)
        sbox(x0 + 0.04, x1 - 0.04, s, b, b + 0.045, z0 + 0.22, z0 + 0.48, rub)
        sbox(x0 + 0.04, x1 - 0.04, s, b + 0.045, b + 0.055, z0 + 0.25, z0 + 0.45, m_cc())
    box(x0 - 0.035, -b + 0.04, z0 + 0.25, x0 - 0.02, b - 0.04, z0 + 0.45, m_cc())
    label("ПРОДУКТЫ", x0 + 0.2, x1 - 0.2, z0 + h * 0.5, 0.36 if not big else 0.42, "#8a2a20", b + 0.04)
    if unit:
        uh = 0.62 if big else 0.5
        box(x1, -0.7, z1 - uh - 0.05, x1 + 0.32, 0.7, z1 - 0.05, mat("#9a9c98", 0.5, 0.3))
        louvres(x1 + 0.02, x1 + 0.3, z1 - uh, z1 - 0.1, 1, 0.7, n=4)
        louvres(x1 + 0.02, x1 + 0.3, z1 - uh, z1 - 0.1, -1, 0.7, n=4)
        acyl("x", (0, z1 - uh / 2 - 0.05), x1 + 0.32, x1 + 0.35, 0.22, dark("#202020"), n=12)   # fan
    return z1


def water_tank(x0, x1, b, z0, rz=0.62):
    """Drinking-water tanker (ATsPT): pale blue-grey tank, blue band, ВОДА on the sides."""
    tm = mat("#a4b4ba", 0.45, 0.3, tex="metal")
    ry = b - 0.05
    cz = z0 + rz + 0.08
    trucks.ecyl_x(0, cz, x0 + 0.08, x1 - 0.08, ry, rz, tm)
    for x in (x0, x1 - 0.08):
        trucks.ecyl_x(0, cz, x, x + 0.08, ry - 0.06, rz - 0.06, tm)
    hoop = mat("#3a4448", 0.6)
    for x in [x0 + 0.1 + i * (x1 - x0 - 0.2) / 3 for i in range(4)]:
        trucks.ecyl_x(0, cz, x - 0.03, x + 0.03, ry + 0.02, rz + 0.02, hoop)
        box(x - 0.08, -b + 0.15, z0 - 0.15, x + 0.08, b - 0.15, cz - rz * 0.6, mat(CHASSIS, 0.7))
    # a blue band along the belt line with ВОДА over it
    for s in (1, -1):
        sbox(x0 + 0.15, x1 - 0.15, s, ry * 0.92, ry + 0.015, cz - 0.2, cz - 0.08, mat("#2a4a7a", 0.5))
    label("ВОДА", x0 + 0.4, x1 - 0.4, cz - 0.02, 0.34, "#22406e", ry + 0.0, depth=0.04)
    acyl("z", ((x0 + x1) / 2, 0), cz + rz - 0.05, cz + rz + 0.16, 0.24, mat("#6a7478", 0.5, 0.4), n=10)   # manhole
    box(x0 + 0.3, -0.25, cz + rz - 0.04, x1 - 0.3, 0.25, cz + rz + 0.02, mat("#3a3a38", 0.6))
    # hose box under the tank on the side, tap and ladder at the rear
    for s in (1, -1):
        sbox(x0 + 0.3, x1 - 0.6, s, b - 0.25, b - 0.02, z0 - 0.35, z0 - 0.05, mat("#3a4448", 0.6))
    acyl("x", (0, z0 + 0.1), x0 - 0.25, x0, 0.07, mat("#9a9a94", 0.4, 0.5, tex="flat"), n=8)
    box(x0 - 0.3, -0.1, z0 + 0.02, x0 - 0.22, 0.1, z0 + 0.18, mat("#b01c18", 0.6))
    rail_m = mat("#9a9a94", 0.4, 0.5, tex="flat")
    for z in [z0 + 0.15 + i * 0.22 for i in range(5)]:
        box(x0 - 0.06, 0.25, z, x0, 0.6, z + 0.03, rail_m)
    for y in (0.25, 0.6):
        box(x0 - 0.06, y - 0.02, z0 + 0.1, x0, y + 0.02, cz + rz, rail_m)
    box(x0 + 0.08, -b, z0 - 0.15, x1 - 0.08, b, z0, mat(CHASSIS, 0.7))


def lattice_body(x0, x1, b, z0, h=1.15, wood="#b8945e"):
    """Fruit and vegetable body (ovoshchevoz): dropside base with a tall slatted lattice on top."""
    top = trucks.dropside(x0, x1, b, z0, h=0.5, front_h=h)
    wm = trucks.wood_m(wood)
    post = mat("#2c2c2a", 0.6, tex="flat")
    z1 = z0 + h
    for s in (1, -1):
        n = max(4, int((x1 - x0) / 0.32))
        for i in range(n + 1):                     # vertical slats with gaps between
            xx = x0 + 0.04 + i * (x1 - x0 - 0.08) / n
            sbox(xx - 0.04, xx + 0.04, s, b - 0.05, b, top, z1, wm)
        sbox(x0, x1, s, b - 0.06, b + 0.01, z1 - 0.06, z1, wm)
        sbox(x0, x1, s, b - 0.06, b + 0.01, (top + z1) / 2 - 0.03, (top + z1) / 2 + 0.03, wm)
        for xx in (x0 + 0.05, (x0 + x1) / 2, x1 - 0.05):
            sbox(xx - 0.035, xx + 0.035, s, b, b + 0.04, top - 0.05, z1, post)
    for x, f in ((x0 - 0.08, 0), (x1, 1)):         # lattice tailgate and headboard
        for i in range(7):
            y = -b + 0.08 + i * (2 * b - 0.16) / 6
            box(x, y - 0.04, top, x + 0.08, y + 0.04, z1, wm)
        box(x, -b, z1 - 0.06, x + 0.08, b, z1, wm)
    return top


def rubber_body(x0, x1, b, z0, h=0.6, big=False):
    """Steel dropside (grey-green) with bare tilt hoops: rubber bales go under a net."""
    st = mat("#7a8670", 0.6, 0.2, tex="metal")
    rib = mat("#4e5646", 0.6)
    trucks.bed(x0, x1, b, z0, mat("#4a4a42", 0.8))
    z1 = z0 + h
    for s in (1, -1):
        sbox(x0, x1, s, b - 0.06, b, z0, z1, st)
        for i in range(5):
            xx = x0 + 0.1 + i * (x1 - x0 - 0.2) / 4
            sbox(xx - 0.04, xx + 0.04, s, b, b + 0.04, z0, z1, rib)
        sbox(x0, x1, s, b, b + 0.05, z1 - 0.05, z1, rib)
    box(x0 - 0.06, -b, z0, x0, b, z1, st)
    box(x1, -b, z0, x1 + 0.08, b, z1 + 0.4, st)
    hz = z1 + (0.85 if big else 0.7)
    hm = mat("#2e2e2c", 0.6, tex="flat")
    for i in range(4):                               # tilt hoops: two posts and a bow across
        xx = x0 + 0.15 + i * (x1 - x0 - 0.3) / 3
        for s in (1, -1):
            sbox(xx - 0.03, xx + 0.03, s, b - 0.04, b + 0.01, z1 - 0.1, hz, hm)
        box(xx - 0.03, -b + 0.02, hz - 0.03, xx + 0.03, b - 0.02, hz + 0.03, hm)
    for s in (1, -1):
        sbox(x0 + 0.15, x1 - 0.15, s, b - 0.04, b, hz - 0.03, hz + 0.02, hm)
    return z1


def lorry(cab, body, load=False):
    if body == "paper":                       # the temperate steel flatbed plus paper reels
        a, k = temperate_body(cab, "steel", "steel_flat")
        x0, x1, b, z0 = a[:4]
        if load:
            reels(x0 + 0.05, x1 - 0.05, b - 0.02, z0 + 0.14, r=0.42 if cab != "gaz51" else 0.4)
        return
    if body == "copper":                      # the temperate ore tipper heaped with copper ore
        a, k = temperate_body(cab, "tipper", "tipper")
        x0, x1, b, z0 = a[:4]
        h = k.get("h", a[4] if len(a) > 4 else 0.9)
        if load:
            copper_heap(x0 + 0.1, x1 - 0.1, b - 0.1, z0 + h, z0 + h + 0.85)
        return
    x0, x1, b, z0, big = chassis_for(cab)
    if body == "reefer":
        reefer_box(x0, x1, b, z0, h=1.75 if not big else 1.95, unit=cab != "gaz51", big=big)
    elif body == "water":
        water_tank(x0, x1, b, z0, rz=0.62 if not big else 0.72)
    elif body == "fruit":
        top = lattice_body(x0, x1, b, z0, h=1.15 if not big else 1.3)
        if load:
            fruit_load(x0 + 0.05, x1 - 0.05, b - 0.1, z0 + 0.14, layers=3 if big else 2)
    elif body == "rubber":
        rubber_body(x0, x1, b, z0, h=0.6, big=big)
        if load:
            rubber_load(x0 + 0.05, x1 - 0.05, b - 0.1, z0 + 0.14, layers=4 if big else 3)
    else:
        raise ValueError(body)


# ---------------------------------------------------------------- wagons (4-view: symmetric end to end)

def w_reefer(load=False):
    """Ice-bunker refrigerator wagon (vagon-lednik): cream insulated body with a company-colour band,
    plug doors, ice hatches on the roof at both ends."""
    hl, b = HL, B
    zt, zr = 3.1, 3.42
    rail.underframe(hl, b, ZF, cc=True)
    body = mat("#d8d4c6", 0.55, tex="flat")
    box(-hl, -b, ZF, hl, b, zt, body)
    rub = dark("#141414")
    edge = mat("#a8a69c", 0.6, tex="flat")
    for s in (1, -1):
        sbox(-hl, hl, s, b, b + 0.012, 1.78, 2.08, rub)
        sbox(-hl, hl, s, b, b + 0.022, 1.82, 2.04, m_cc())
        sbox(-hl, hl, s, b, b + 0.015, zt - 0.08, zt, edge)
        for x in (-hl + 0.03, hl - 0.03):
            sbox(x - 0.03, x + 0.03, s, b, b + 0.02, ZF, zt, edge)
        # plug door with heavy hinges and two locking bars
        outline(-0.75, 0.75, ZF + 0.08, zt - 0.12, s, b + 0.01)
        sbox(-0.7, 0.7, s, b + 0.01, b + 0.04, ZF + 0.12, zt - 0.16, mat("#ccc8ba", 0.55, tex="flat"))
        for x in (-0.25, 0.25):
            sbox(x - 0.025, x + 0.025, s, b + 0.04, b + 0.07, ZF + 0.2, zt - 0.25, mat("#6a6a64", 0.4, 0.5, tex="flat"))
        for z in (ZF + 0.35, zt - 0.4):
            for x in (-0.7, 0.7):
                sbox(x - 0.08, x + 0.08, s, b + 0.04, b + 0.07, z - 0.05, z + 0.05, dark("#3a3a38"))
        # thermometer box and stencil
        sbox(-3.0, -2.6, s, b, b + 0.03, 2.35, 2.6, dark("#4a4a46"))
        sbox(2.5, 3.2, s, b, b + 0.01, 2.4, 2.65, dark("#3a3a3a"))
    rail.ribs_end(ZF, zt, b, edge, hl)
    rail.arched_roof(-hl - 0.03, hl + 0.03, b, zt, zr, mat("#8a8a84", 0.7, tex="metal"))
    for sx in (1, -1):                                  # two ice hatches over each bunker
        for y in (-0.55, 0.55):
            x = sx * (hl - 0.7)
            box(x - 0.3, y - 0.28, zr - 0.06, x + 0.3, y + 0.28, zr + 0.06, mat("#9a9890", 0.6))
            box(x - 0.24, y - 0.22, zr + 0.06, x + 0.24, y + 0.22, zr + 0.08, dark("#3a3a38"))
        box(sx * (hl - 1.25) - 0.04, -0.9, zr - 0.05, sx * (hl - 1.25) + 0.04, 0.9, zr + 0.03, dark("#3a3a38"))
    box(-1.0, -0.3, zr - 0.03, 1.0, 0.3, zr + 0.03, dark("#3a3a38"))      # roof walk
    rail.running_gear(hl, 2.6, 1.7, 0.42)


def w_paper(load=False):
    """The temperate steel flat (empty paper sprite), loaded with standing paper reels."""
    rail.flatcar("steel", False)
    if load:
        zd = ZF + 0.12
        reels(-HL + 0.15, HL - 0.15, B - 0.1, zd, standing=True, r=0.58, rows=2)
        for x in (-2.2, 0.0, 2.2):                       # wire straps round each pair of rows
            box(x - 0.03, -B + 0.08, zd + 1.08, x + 0.03, B - 0.08, zd + 1.13, dark("#1a1a1a"))


def w_copper(load=False):
    rail.gondola("copper" if load else None)


def w_water(load=False):
    """Water cistern: the oil tank's frame and barrel, pale grey-blue, a blue band and ВОДА."""
    hl, b = HL, B
    tm = mat("#9cacb2", 0.45, 0.3, tex="metal")
    r = 1.38
    cz = ZF + r - 0.05
    box(-hl, -0.35, ZF - 0.3, hl, 0.35, ZF, rail.m_frame())
    for sx in (1, -1):
        x0, x1 = (hl - 0.7, hl) if sx > 0 else (-hl, -hl + 0.7)
        box(x0, -b, ZF - 0.12, x1, b, ZF, dark("#2a2a28"))
        box(sx * hl - 0.1, -b, ZF - 0.32, sx * hl + 0.1, b, ZF - 0.08, m_cc())
    trucks.ecyl_x(0, cz, -hl + 0.35, hl - 0.35, r, r, tm, n=20)
    for sx in (1, -1):
        x0 = sx * (hl - 0.35)
        trucks.ecyl_x(0, cz, min(x0, x0 + sx * 0.15), max(x0, x0 + sx * 0.15), r * 0.92, r * 0.92, tm, n=20)
    for x in (-2.0, 2.0):
        trucks.ecyl_x(0, cz, x - 0.04, x + 0.04, r + 0.02, r + 0.02, dark("#2a3236"))
        box(x - 0.15, -1.1, ZF - 0.05, x + 0.15, 1.1, cz - r * 0.55, rail.m_frame())
    for s in (1, -1):                                  # blue band along the barrel, ВОДА above it
        sbox(-hl + 0.5, hl - 0.5, s, r - 0.05, r + 0.012, cz - 0.42, cz - 0.28, mat("#2a4a7a", 0.5))
    label("ВОДА", -1.6, 1.6, cz - 0.15, 0.55, "#22406e", r - 0.02, depth=0.05)
    acyl("z", (0, 0), cz + r - 0.1, cz + r + 0.35, 0.4, tm, n=14)
    acyl("z", (0, 0), cz + r + 0.35, cz + r + 0.42, 0.44, dark("#3a4246"), n=14)
    box(-1.2, -0.75, cz + r - 0.08, 1.2, 0.75, cz + r - 0.03, dark("#3a3a38"))
    rm = mat("#9a9a92", 0.5, 0.4, tex="flat")
    for s in (1, -1):
        sbox(-1.2, 1.2, s, 0.72, 0.76, cz + r + 0.4, cz + r + 0.45, rm)
        for x in (-1.15, 0, 1.15):
            sbox(x - 0.02, x + 0.02, s, 0.72, 0.76, cz + r - 0.05, cz + r + 0.45, rm)
        for z in [ZF + 0.2 + i * 0.35 for i in range(7)]:
            if z < cz:
                sbox(-0.25, 0.25, s, r + 0.02, r + 0.05, z, z + 0.04, rm)
    acyl("z", (0, 0), ZF - 0.45, ZF + 0.2, 0.12, dark("#2a2a28"), n=8)
    rail.coupler(hl)
    rail.bogie(2.65, 1.7, 0.42)
    rail.bogie(-2.65, 1.7, 0.42)


def w_fruit(load=False):
    """Open wagon with tall wooden lattice sides in a company-colour frame: crates of fruit."""
    hl, b = HL, B
    zt = 2.65
    rail.underframe(hl, b, ZF, cc=True)
    box(-hl, -b, ZF, hl, b, ZF + 0.12, mat("#5a4a38", 0.85, tex="wood"))
    wood = mat("#b8945e", 0.85, tex="wood")
    frame = m_cc()
    for s in (1, -1):
        sbox(-hl, hl, s, b - 0.08, b, ZF + 0.12, ZF + 0.55, wood)           # solid lower boards
        n = 22
        for i in range(n + 1):                                             # lattice slats
            x = -hl + 0.05 + i * (2 * hl - 0.1) / n
            sbox(x - 0.05, x + 0.05, s, b - 0.06, b, ZF + 0.55, zt, wood)
        for z in (ZF + 0.55, (ZF + 0.55 + zt) / 2, zt - 0.08):
            sbox(-hl, hl, s, b - 0.06, b + 0.01, z - 0.04, z + 0.04, wood)
        for x in (-hl + 0.06, -1.9, 0.0, 1.9, hl - 0.06):                     # company-colour posts
            sbox(x - 0.07, x + 0.07, s, b, b + 0.06, ZF - 0.1, zt, frame)
        sbox(-hl, hl, s, b, b + 0.06, zt - 0.08, zt, frame)
    for sx in (1, -1):
        x0, x1 = (hl - 0.08, hl) if sx > 0 else (-hl, -hl + 0.08)
        box(x0, -b, ZF + 0.12, x1, b, ZF + 0.55, wood)
        for i in range(9):
            y = -b + 0.1 + i * (2 * b - 0.2) / 8
            box(x0, y - 0.05, ZF + 0.55, x1, y + 0.05, zt, wood)
        box(x0, -b, zt - 0.08, x1, b, zt, frame)
    if load:
        fruit_load(-hl + 0.15, hl - 0.15, b - 0.15, ZF + 0.12, layers=4, cl=0.6, cw=0.45, ch=0.32)
    else:
        box(-hl + 0.1, -b + 0.1, ZF + 0.12, hl - 0.1, b - 0.1, ZF + 0.15, mat("#4a3a2a", 0.9))
    rail.running_gear(hl, 2.6, 1.7, 0.42)


def w_rubber(load=False):
    """Open wagon with low ribbed steel sides (grey-green), rubber bales stacked under a net."""
    hl, b = HL, B
    zt = ZF + 0.95
    rail.underframe(hl, b, ZF, cc=True)
    box(-hl, -b, ZF, hl, b, ZF + 0.12, mat("#4a4a42", 0.8, tex="wood"))
    st = mat("#7a8670", 0.65, 0.2, tex="metal")
    rib = mat("#4e5646", 0.65)
    for s in (1, -1):
        sbox(-hl, hl, s, b - 0.08, b, ZF + 0.12, zt, st)
        rail.ribs_side(-hl, hl, ZF + 0.12, zt - 0.06, 10, s, b, rib, w=0.08)
        sbox(-hl, hl, s, b - 0.08, b + 0.07, zt - 0.08, zt, rib)
        for x in (-2.6, 0.0, 2.6):                                         # side door hinges
            sbox(x - 0.4, x + 0.4, s, b + 0.05, b + 0.07, ZF + 0.35, ZF + 0.42, dark("#2a2a28"))
        sbox(-hl + 0.3, -hl + 0.8, s, b + 0.05, b + 0.06, ZF + 0.5, ZF + 0.75, dark("#cfcfc4"))
    for sx in (1, -1):
        x0, x1 = (hl - 0.08, hl) if sx > 0 else (-hl, -hl + 0.08)
        box(x0, -b, ZF + 0.12, x1, b, zt, st)
    rail.ribs_end(ZF + 0.12, zt, b, rib, hl)
    if load:
        rubber_load(-hl + 0.12, hl - 0.12, b - 0.12, ZF + 0.12, layers=5, bl=0.66, bw=0.5, bh=0.3)
    else:
        for s in (1, -1):
            sbox(-hl + 0.1, hl - 0.1, s, b - 0.1, b - 0.08, ZF + 0.12, zt - 0.1, mat("#3a3a30", 0.9))
    rail.running_gear(hl, 2.6, 1.7, 0.42)


WAGONS = {"reefer": w_reefer, "paper": w_paper, "copper": w_copper, "water": w_water, "fruit": w_fruit,
          "rubber": w_rubber}


def future_wagon(kind, load=False):
    """Monorail / maglev version: the same body on rail_future's skirt (no bogies)."""
    from models import rail_future
    old = rail.GEAR[0]
    rail.GEAR[0] = "skirt"
    try:
        WAGONS[kind](load=load)
    finally:
        rail.GEAR[0] = old
    rail_future.skirt(HL)


# ---------------------------------------------------------------- locomotives

def handrails(x0, x1, z, b=B - 0.02, posts=6):
    """Walkway handrails along both sides (hood units)."""
    m = paint("#d8b030")
    for s in (1, -1):
        sbox(x0, x1, s, b - 0.03, b, z, z + 0.04, m)
        for i in range(posts + 1):
            x = x0 + i * (x1 - x0) / posts
            sbox(x - 0.02, x + 0.02, s, b - 0.03, b, z - 0.75, z, m)


def chme3():
    """ChME3 (1964) shunter: low narrow long hood in front, the tall cab near the rear with a short
    hood behind it, walkways with yellow handrails, company colour with a broad yellow belt round hood and cab, a light cab roof; Co-Co."""
    cc = m_cc()
    hl = 3.85
    zf = ZF + 0.05
    frame_skirt(hl, zf - 0.35, zf, b=B)
    for s in (1, -1):                                           # yellow sole-bar stripe
        sbox(-hl, hl, s, B - 0.04, B + 0.01, zf - 0.25, zf - 0.12, paint(C_YELLOW))
    hb, hz = 0.88, 2.75
    xh0, xh1 = -0.9, 3.55                                       # long hood
    prism("y", [(xh0, zf), (xh1, zf), (xh1, hz - 0.18), (xh1 - 0.18, hz), (xh0, hz)], -hb, hb, cc, "hood")
    louvres_side(0.2, 3.2, 1.75, 2.55, 5, b=hb)
    for s in (1, -1):
        for x in (-0.6, 3.25):
            outline(x - 0.18, x + 0.18, zf + 0.1, hz - 0.15, s, hb)
    fbox(1, xh1, xh1 + 0.02, -hb, hb, 1.95, 2.5, dark("#1c1c1c"))         # radiator front grille
    for i in range(5):
        z = 2.0 + i * 0.1
        fbox(1, xh1 + 0.02, xh1 + 0.035, -hb + 0.05, hb - 0.05, z, z + 0.04, mat("#5a5a56", 0.5, tex="flat"))
    for x in (0.8, 2.2):                                        # fans on the hood top
        acyl("z", (x, 0), hz - 0.02, hz + 0.06, 0.45, dark("#2a2a2a"), n=12)
    acyl("z", (-0.4, 0), hz, hz + 0.35, 0.1, dark("#1a1a1a"), n=8)            # exhaust
    # cab: full width, windows all round, arched roof
    xc0, xc1, zc = -2.95, -0.9, 3.7
    box(xc0, -B + 0.02, zf, xc1, B - 0.02, zc - 0.25, cc)
    rail.arched_roof(xc0 - 0.08, xc1 + 0.08, B - 0.02, zc - 0.25, zc, mat(RL.R_ALU, 0.6, tex="metal"), over=0.04)
    for s in (1, -1):
        pane(xc0 + 0.25, xc0 + 0.9, 2.65, 3.3, s, B - 0.02, frame=0.04)
        outline(xc1 - 0.85, xc1 - 0.2, zf + 0.15, 3.35, s, B - 0.02)
        pane(xc1 - 0.75, xc1 - 0.3, 2.65, 3.25, s, B - 0.02)
    for y0, y1 in ((-B + 0.15, -0.1), (0.1, B - 0.15)):
        box(xc1, y0, 2.65, xc1 + 0.02, y1, 3.3, m_glass())
        box(xc0 - 0.02, y0, 2.65, xc0, y1, 3.3, m_glass())
    belt(xc0, xc1, 2.1, 2.5, C_YELLOW, y=B - 0.02)
    belt(xh0, xh1, 1.3, 1.66, C_YELLOW, y=hb)                    # a broad belt round hood and cab
    front_belt(1, xh1, 1.4, 1.8, C_YELLOW, w=hb)
    # short hood behind the cab
    prism("y", [(-3.75, zf), (xc0, zf), (xc0, 2.6), (-3.6, 2.6), (-3.75, 2.45)], -hb, hb, cc, "hood2")
    for f in (1, -1):
        headstock(f, hl, ZF - 0.12, col="#2a2a28")
        # yellow-black chevrons on the end beams
        for k in range(4):
            y = -B + 0.15 + k * (2 * B - 0.3) / 3
            fbox(f, hl + 0.08, hl + 0.1, y - 0.12, y + 0.12, ZF - 0.32, ZF + 0.02, paint(C_YELLOW))
    lamp(1, xh1, 0, hz - 0.3, r=0.12)
    lamp(-1, 3.75, 0, 2.3, r=0.11)
    for y in (-0.55, 0.55):
        lamp(1, hl + 0.06, y, ZF + 0.25, r=0.07, col=TAIL, emit=0.8)
        lamp(-1, hl + 0.06, y, ZF + 0.25, r=0.07)
    star(xh1 + 0.04, 0, 1.6, 0.17, mat("#b81c14", 0.5), face=1)
    handrails(-3.75, xc0, zf + 0.8, posts=2)
    handrails(xc1, xh1 + 0.15, zf + 0.8, posts=5)
    fuel_tank(-1.2, 1.4, 0.55, 0.95)
    bogie3(2.4, r=0.4)
    bogie3(-2.4, r=0.4)


def lsteam():
    """L 'Pobeda' (1945) 2-10-0 freight steam: five drivers, pony truck, a big boiler with a long
    sand/steam dome casing and smoke deflectors, a roomy cab; four-axle tender. Compressed into 8 m."""
    cc = m_cc()
    blk = mat(BLACK, 0.45)
    r = 0.48
    xs = [2.75, 2.0, 1.25, 0.5, -0.25]
    cz, br = 2.38, 0.78
    RL.small_wheels(3.5, 0.3)
    for x in xs:
        RL.driver(x, r, counter=False)
    RL.rods(xs, r, r)
    RL.cylinders(3.3, 0.95, r=0.34)
    box(-0.7, -0.62, 0.55, 3.75, 0.62, 1.5, dark("#1a1a1a"))
    RL.footplate(-0.7, 3.88, 1.5)
    RL.boiler(-0.5, 3.05, cz, br, blk)
    RL.smokebox(3.05, 3.72, cz, br)
    RL.underboiler(-0.45, 3.65, 1.5, cz, br)
    RL.chimney(3.4, cz + br - 0.1, cz + br + 0.5, r=0.22)
    # long dome casing (sand box + steam dome in one housing)
    prism("y", [(0.4, cz + br - 0.15), (2.6, cz + br - 0.15), (2.45, cz + br + 0.22), (0.55, cz + br + 0.22)],
          -0.3, 0.3, blk, "casing")
    # smoke deflectors either side of the smokebox
    for s in (1, -1):
        sbox(2.85, 3.75, s, br + 0.12, br + 0.17, 1.7, 3.0, blk)
        sbox(2.85, 3.75, s, br + 0.17, br + 0.18, 2.75, 2.85, mat("#e0dccc", 0.6, tex="flat"))
        acyl("x", (s * 0.8, cz - 0.15), 0.0, 3.0, 0.05, mat("#8a8a84", 0.4, 0.5, tex="flat"), n=6)
        acyl("z", (1.9, s * 0.95), 1.55, 2.4, 0.15, mat("#2a2a2a", 0.5), n=8)            # air pumps
        sbox(-0.7, 3.88, s, B + 0.04, B + 0.06, 1.38, 1.46, mat("#e0dccc", 0.6, tex="flat"))   # white edge
    RL.headstock(1, 3.88, 1.12)
    # cab: bigger than the Er's, two side windows, overhanging roof
    RL.cab_steam(-1.55, -0.45, B, 1.5, 3.8, cc)
    for s in (1, -1):
        sbox(-1.55, -0.45, s, B, B + 0.022, 2.05, 2.15, mat(YELLOW, 0.6))
        sbox(-1.55, -0.45, s, B, B + 0.012, 2.01, 2.19, dark("#141414"))
    # four-axle tender on two bogies
    RL.tender(-3.85, -1.68, B - 0.05, 1.3, 2.85, cc)
    for s in (1, -1):
        sbox(-3.8, -1.73, s, B - 0.05, B - 0.03, 2.1, 2.22, mat(YELLOW, 0.6))
    star(3.8, 0, cz + 0.28, 0.17, mat("#b81c14", 0.5), face=1)


def nose_section(prof, roof_x1, b=B, zc=3.65, roofcol=None):
    """A one-cab section body: side profile prof (front at +X), arched roof from the rear to roof_x1,
    rear end flat with gangway bellows."""
    side_prism(prof, b, m_cc())
    rail.arched_roof(-HL, roof_x1, b, max(z for _, z in prof), zc, roofcol or mat("#5e605c", 0.7, tex="metal"),
                     over=0.02)
    headstock(-1, HL, ZF - 0.15, col="#2a2a28")
    fbox(-1, HL, HL + 0.06, -0.4, 0.4, ZF + 0.05, 3.15, dark("#1a1a1a"))


def te3():
    """TE3 (1953) section: the bonnet nose with the big headlamp in front of an upright cab, a riveted body with the roof in
    company colour too, a broad yellow belt that wraps the bonnet. Rear flat (two-section pair)."""
    hl, b = HL, B
    z0, ze = ZF, 3.35
    frame_skirt(hl, z0 - 0.3, z0)
    xn = hl - 1.15                                   # the cab front; the bonnet sits ahead of it
    prof = [(-hl, z0), (xn, z0), (xn, 2.45), (xn - 0.12, ze), (-hl, ze)]
    nose_section(prof, xn - 0.12, roofcol=m_cc())
    nb = b - 0.3
    nose = [(xn - 0.02, z0), (hl, z0), (hl, 1.85)] + [(hl - 0.34 + 0.34 * math.cos(math.radians(a)),
                                                        1.85 + 0.34 * math.sin(math.radians(a))) for a in (25, 50, 75, 90)]
    nose += [(xn - 0.02, 2.26)]
    prism("y", nose, -nb, nb, m_cc(), "nose")
    for s in (1, -1):                                  # the walkway beside the bonnet
        sbox(xn, hl, s, nb, b, z0 - 0.02, z0 + 0.05, paint("#d8d4c8"))
        vparts.louvres(xn + 0.25, hl - 0.4, 1.95, 2.12, s, nb, n=2)
    windscreen(1, xn + 0.02, 2.5, xn - 0.09, ze - 0.12, b - 0.16)
    lamp(1, hl - 0.02, 0, 1.98, r=0.2)
    lamp(1, xn - 0.14, 0, ze + 0.06, r=0.12)
    star(hl + 0.03, 0, 1.6, 0.16, mat("#b81c14", 0.5), face=1)
    ends(1, hl, ZF - 0.15, 1.25, red=False, lamp_r=0.08)
    front_belt(1, hl, 1.38, 1.78, C_YELLOW, w=nb)
    fbox(1, xn, xn + 0.012, -b, b, 1.38, 1.85, paint(C_YELLOW))
    belt(-hl, xn, 1.38, 1.86, C_YELLOW)
    belt(xn, hl, 1.38, 1.78, C_YELLOW, y=nb)
    cab_window(1, hl, hl - xn + 0.6, 2.6, ze - 0.15)
    cab_door(1, hl, hl - xn + 1.25, z0, ze - 0.1)
    for s in (1, -1):
        for x in (-3.0, -1.8, -0.6):                      # portholes
            acyl("y", (x, 2.72), s * (b + 0.02) - 0.015, s * (b + 0.02) + 0.015, 0.3, paint("#b8b4a4"), n=14)
            acyl("y", (x, 2.72), s * (b + 0.035) - 0.015, s * (b + 0.035) + 0.015, 0.23, m_glass(), n=14)
    fan(-2.9, 3.62, 0.5)
    for x in (-1.6, -0.6):
        box(x - 0.35, -0.5, 3.55, x + 0.35, 0.5, 3.7, dark("#2a2c2c"))
    stack(0.5, 3.6, 0.25, 0.22, 0.3)
    fuel_tank(-1.3, 1.1, 0.55, 1.0)
    bogie3(2.4)
    bogie3(-2.4)


def te116():
    """2TE116 (1971) section: a tall blunt nose under a big screen, the roof dark with a raised light radiator chamber with
    three fans at the rear, and the cream arrow: a wedge of paint that is as high as the nose and runs out towards the rear."""
    hl, b = HL, B
    z0, zw, ze = ZF, 2.45, 3.4
    frame_skirt(hl, z0 - 0.32, z0)
    prof = [(-hl, z0), (hl, z0), (hl, 1.95), (hl - 0.3, zw), (hl - 0.55, ze), (-hl, ze)]
    nose_section(prof, hl - 0.55, roofcol=mat(RL.R_DARK, 0.7, tex="metal"))
    windscreen(1, hl - 0.31, zw + 0.04, hl - 0.53, ze - 0.1, b - 0.16)
    RL.on_face(1, prof[2], prof[3], 0.0, 0.94, b, paint(C_CREAM))
    front_belt(1, hl, 1.5, 1.95, C_CREAM)
    for s in (1, -1):                                     # the arrow
        for g, o, m in ((0.04, 0.01, dark("#141414")), (0.0, 0.018, paint(C_CREAM))):
            prism("y", [(-1.7 - 4 * g, 1.5 - g), (hl, 1.5 - g), (hl, 1.95 + g), (hl - 0.3, 2.42 + g), (1.0, 2.42 + g)],
                  *vparts.yspan(s, b, b + o), m, "arrow")
    star(hl + 0.03, 0, 1.74, 0.17, mat("#b81c14", 0.5), face=1)
    lamp(1, hl - 0.56, 0, ze + 0.06, r=0.13)
    ends(1, hl, ZF - 0.15, 1.34)
    cab_window(1, hl, 0.95, zw + 0.12, ze - 0.14)
    cab_door(1, hl, 1.7, z0, ze - 0.1)
    louvres_side(-3.75, -1.3, 2.05, 3.1, 3)
    louvres_side(0.2, 1.6, 2.6, 3.15, 2)
    # radiator chamber: straight aluminium walls up to three fans
    box(-hl - 0.015, -b + 0.02, ze - 0.05, -1.15, b - 0.02, ze + 0.25, mat(RL.R_ALU, 0.6, tex="metal"))
    for x in (-3.3, -2.5, -1.7):
        fan(x, ze + 0.24, 0.42)
    stack(-0.1, 3.62, 0.25, 0.25, 0.35)
    fuel_tank(-1.3, 1.1, 0.55, 1.0)
    bogie3(2.4)
    bogie3(-2.4)


def te121():
    """2TE121 (1979) section, the angular one: a flat chamfered roof instead of an arched one, a huge black screen over the whole
    front, the lower half of the body light grey, four fans in a row. Rear flat (two-section pair)."""
    hl, b = HL, B
    z0, ze = ZF, 3.4
    frame_skirt(hl, z0 - 0.35, z0)
    prof = [(-hl, z0), (hl - 0.06, z0), (hl, 1.4), (hl - 0.12, 2.1), (hl - 0.8, ze), (-hl, ze)]
    side_prism(prof, b, m_cc())
    roof = mat("#50545a", 0.7, tex="metal")                 # flat roof with chamfered edges
    prism("x", [(-b, ze), (b, ze), (b - 0.42, 3.72), (-b + 0.42, 3.72)], -hl, hl - 0.95, roof, "roof")
    headstock(-1, HL, ZF - 0.15, col="#2a2a28")
    fbox(-1, HL, HL + 0.06, -0.4, 0.4, ZF + 0.05, 3.15, dark("#1a1a1a"))
    RL.on_face(1, prof[3], prof[4], 0.02, 1.0, b - 0.01, dark("#0e1012"))
    windscreen(1, hl - 0.2, 2.24, hl - 0.74, ze - 0.12, b - 0.12, gap=0.06, frame=False)
    belt(-hl, hl - 0.1, z0 + 0.04, 1.8, C_GREY)
    front_belt(1, hl - 0.02, z0 + 0.04, 1.8, C_GREY)
    for y in (-(b - 0.3), b - 0.3):
        fbox(1, hl, hl + 0.03, y - 0.24, y + 0.24, 1.42, 1.66, dark("#101010"))
        vparts.rect_lamp(hl + 0.03, y, 1.54, 0.13, 0.09, LAMP, 2.0)
    star(hl + 0.03, 0, 1.6, 0.2, mat("#b81c14", 0.5), face=1)
    lamp(1, hl - 0.92, 0, ze + 0.12, r=0.13)
    headstock(1, hl, ZF - 0.15, col="#2a2a28")
    cab_window(1, hl, 1.35, 2.3, ze - 0.2, w=0.36)
    cab_door(1, hl, 2.05, z0, ze - 0.1)
    louvres_side(-3.6, 1.0, 2.7, 3.2, 5)
    for x in (-3.2, -2.2, -1.2, -0.2):
        fan(x, 3.72, 0.46)
    stack(1.0, 3.72, 0.22, 0.25, 0.4)
    box(-1.4, -1.05, 0.5, 1.2, 1.05, z0 - 0.35, dark("#222220"))        # equipment boxes under the frame
    fuel_tank(-1.2, 1.0, 0.55, 0.95)
    bogie3(2.4)
    bogie3(-2.4)


def gp1():
    """GP1 (1964) gas-turbine passenger section: a round streamlined nose with a wide cream moustache that thins out along the
    side, the roof in company colour with the long aluminium turbine housing and its black exhausts. Rear flat."""
    hl, b = HL, B
    z0, ze = ZF, 3.3
    frame_skirt(hl, z0 - 0.35, z0)
    nose = [(hl - 0.62 + 0.62 * math.cos(math.radians(a)), 1.9 + 0.62 * math.sin(math.radians(a))) for a in (0, 20, 40, 60)]
    prof = [(-hl, z0), (hl - 0.12, z0), (hl, 1.45)] + nose + [(hl - 0.6, 2.56), (hl - 1.0, ze), (-hl, ze)]
    nose_section(prof, hl - 1.0, zc=3.6, roofcol=m_cc())
    windscreen(1, hl - 0.6, 2.56, hl - 0.98, ze - 0.08, b - 0.2)
    for p, q in zip(nose, nose[1:]):
        RL.on_face(1, p, q, 0.0, 1.0, b, paint(C_CREAM), off=0.016)
    RL.on_face(1, (hl, 1.45), nose[0], 0.35, 1.0, b, paint(C_CREAM), off=0.016)
    for s in (1, -1):                                     # the moustache
        for g, o, m in ((0.04, 0.01, dark("#141414")), (0.0, 0.018, paint(C_CREAM))):
            prism("y", [(-hl, 1.62 - g), (1.0, 1.62 - g), (hl, 1.6 - g)] + [(x, z) for x, z in nose] + [(1.7, 2.1 + g), (0.6, 1.92 + g), (-hl, 1.92 + g)],
                  *vparts.yspan(s, b, b + o), m, "moustache")
    lamp(1, hl - 0.02, 0, 2.02, r=0.2)
    star(hl + 0.02, 0, 1.42, 0.16, mat("#b81c14", 0.5), face=1)
    ends(1, hl - 0.05, ZF - 0.15, 1.36, col="#2a2a28")
    cab_door(1, hl, 1.75, z0, ze - 0.1)
    for s in (1, -1):
        for x in (-3.1, -2.2, -1.3, -0.4, 0.5):
            pane(x - 0.3, x + 0.3, 2.4, 2.9, s, b, frame=0.04)
    # the turbine housing and its exhausts
    prism("y", [(-3.5, ze + 0.2), (1.3, ze + 0.2), (0.9, ze + 0.42), (-3.3, ze + 0.42)], -0.72, 0.72, mat(RL.R_ALU, 0.45, 0.3, tex="metal"), "housing")
    for x in (-2.6, -1.4, -0.2):
        box(x - 0.42, -0.5, ze + 0.42, x + 0.42, 0.5, ze + 0.5, dark("#1a1a1a"))
        for i in range(4):
            box(x - 0.36 + i * 0.22, -0.46, ze + 0.5, x - 0.3 + i * 0.22, 0.46, ze + 0.54, paint("#5a5a56"))
    fuel_tank(-1.4, 1.2, 0.5, 0.95)
    bogie3(2.35)
    bogie3(-2.35)


def te109():
    """TE109 'Ludmilla' (1970) twin-cab freight diesel: tall and square with a bright aluminium roof, a very broad cream belt in
    the middle of the side and round both fronts, company colour above and below. Symmetric (4-view)."""
    hl, b = HL, B
    z0, zw, ze, zc = ZF, 2.5, 3.38, 3.62
    frame_skirt(hl, z0 - 0.32, z0)
    box_loco_body(hl, b, z0, zw, ze, zc, nose=0.18, roofcol=mat("#c2c6c4", 0.6, tex="metal"))
    belt(-hl, hl, 1.64, 2.18, C_CREAM)
    for f in (1, -1):
        windscreen(f, hl - 0.02, zw + 0.06, hl - 0.15, ze - 0.1, b - 0.1, gap=0.08)
        front_belt(f, hl, 1.64, 2.18, C_CREAM)
        star(f * (hl + 0.03), 0, 1.91, 0.2, mat("#b81c14", 0.5), face=f)
        lamp(f, hl - 0.2, 0, ze + 0.06, r=0.13)
        ends(f, hl, ZF - 0.15, 1.42, col="#2a2a28")
        cab_window(f, hl, 0.55, zw + 0.08, ze - 0.14)
        cab_door(f, hl, 1.25, z0, ze - 0.1)
    louvres_side(-2.2, 2.2, 2.5, 3.2, 5)
    for x in (-1.9, 1.9):
        box(x - 0.55, -0.75, zc - 0.12, x + 0.55, 0.75, zc + 0.05, dark("#1e2022"))
        for i in range(4):
            box(x - 0.5, -0.66 + i * 0.4, zc + 0.05, x + 0.5, -0.58 + i * 0.4, zc + 0.08, paint("#6a6c6a"))
    fan(0, zc, 0.55)
    fuel_tank(-1.2, 1.2, 0.55, 1.0)
    bogie3(2.4)
    bogie3(-2.4)


def tep70():
    """TEP70 (1973) twin-cab passenger diesel: white upper body with a long black window strip, company colour below, and at both
    ends a raked white beak under a wide screen; light grey roof with four fans. Symmetric (4-view)."""
    hl, b = HL, B
    z0, ze, zc = ZF, 3.4, 3.65
    frame_skirt(hl, z0 - 0.35, z0)
    prof = [(-hl, z0), (hl, z0), (hl, 1.6), (hl - 0.42, 2.35), (hl - 0.66, ze), (-hl + 0.66, ze), (-hl + 0.42, 2.35),
            (-hl, 1.6)]
    side_prism(prof, b, m_cc())
    rail.arched_roof(-hl + 0.66, hl - 0.66, b, ze, zc, mat("#9a9e9e", 0.7, tex="metal"), over=0.02)
    belt(-hl + 0.7, hl - 0.7, 2.2, 3.37, C_WHITE)
    for s in (1, -1):
        sbox(-hl + 0.75, hl - 0.75, s, b + 0.018, b + 0.026, 2.46, 3.02, dark("#15181b"))
        for x in (-2.35, -1.4, -0.47, 0.47, 1.4, 2.35):
            pane(x - 0.38, x + 0.38, 2.51, 2.97, s, b + 0.026)
    for f in (1, -1):
        RL.on_face(f, prof[3], prof[4], 0.0, 1.0, b, dark("#101418"), off=0.01)
        windscreen(f, hl - 0.44, 2.42, hl - 0.63, ze - 0.08, b - 0.14, gap=0.07)
        RL.on_face(f, prof[2], prof[3], 0.02, 0.97, b, paint(C_WHITE))
        for s in (1, -1):
            prism("y", [(f * (hl - 0.73), 2.2), (f * (hl - 0.36), 2.2), (f * (hl - 0.42), 2.36), (f * (hl - 0.65), 3.37), (f * (hl - 0.73), 3.37)],
                  *vparts.yspan(s, b, b + 0.018), paint(C_WHITE), "cheek")
        star(f * (hl + 0.02), 0, 1.38, 0.17, mat("#b81c14", 0.5), face=f)
        lamp(f, hl - 0.68, 0, ze + 0.05, r=0.13)
        ends(f, hl, ZF - 0.15, 1.4, col="#2a2a28")
        cab_door(f, hl, 1.05, z0, 2.2)
    louvres_side(-1.7, 1.7, 1.5, 1.85, 4)
    for x in (-1.8, -0.6, 0.6, 1.8):
        fan(x, zc, 0.42)
    fuel_tank(-1.2, 1.2, 0.5, 0.95)
    bogie3(2.35)
    bogie3(-2.35)


LOCOS = {"chme3": chme3, "l": lsteam, "te3": te3, "te116": te116, "te121": te121, "gp1": gp1, "te109": te109,
         "tep70": tep70}


# ---------------------------------------------------------------- dispatch

def build(kind, load=False, cab=None, body=None, dir=2, **kw):
    vparts._pane_n[0] = 0
    if kind == "lorry":
        lorry(cab, body, load)            # render.py turns and scales it (job dir / scale / wshift)
        return
    before = set(__import__("bpy").data.objects)
    if kind.startswith("w_"):
        WAGONS[kind[2:]](load=load)
    elif kind.startswith("f_"):
        future_wagon(kind[2:], load=load)
    else:
        LOCOS[kind]()
    k = math.sqrt(2) if dir % 2 == 0 else 1.0
    rail.stretch_and_place(before, dir, k, rail.model_shift(dir, rail.WORLD_SHIFT[dir]))
