"""Soviet river and coastal ships. build(kind=..., shift=(dx, dy)).

Built pointing towards +X, centred on the origin, waterline at z = 0 (nothing below the water is
modelled: the sprite is drawn on top of the water). Real lengths are squeezed to what OpenGFX's
ship sprites occupy (about two tiles). shift: a world offset applied after the job's rotation
(OpenGFX's axis-direction ship sprites sit half a tile off the ship's position; jobs_rail measures
and passes it), so build() turns it back into model space here.

tanker   Volgoneft-style river-sea tanker: low hull, pipe deck, aft superstructure
cargo    Volgo-Don / Sormovsky dry-cargo ship: long hatch covers, aft bridge, deck crane
river    Moskvich-style river passenger boat: white two-deck superstructure
raketa   Raketa hydrofoil: long low glazed cabin raised on foils
"""
import math
import bpy
from mathutils import Matrix, Vector
import kit
from kit import box, mat
from models import vparts
from models.vparts import LAMP, TAIL, acyl, m_cc, m_glass, pane, prism, sbox

WHITE = "#e4e2da"
HULL = "#2a2c2c"
RED = "#7a1c16"
DECK = "#4a5444"


def dark(c="#141414"):
    return mat(c, 0.8, tex="flat")


def hull(L, b, fh, bow=0.25, stern=0.08, col=HULL, cc_band=True, sheer=0.3):
    """Hull above the waterline: plan with a pointed bow and rounded stern, freeboard fh, bow
    raised by sheer. A company-colour band along the top, a red boot line at the waterline."""
    xb, xs = L / 2, -L / 2
    # stations: dense over the rounded stern and the bow, so both read as shapes, not a blunt wedge
    ts = [stern * k / 5 for k in range(5)] + [stern, 0.5 * (stern + 1 - bow)] + \
         [1 - bow + bow * k / 8 for k in range(9)]
    plan = []
    for t in ts:                                # starboard: stern to bow
        x = xs + (xb - xs) * t
        y = -b
        if t > 1 - bow:
            u = (t - (1 - bow)) / bow
            y = -b * max(0.0, math.cos(u * math.pi / 2)) ** 0.8
        if t < stern:
            u = (stern - t) / stern            # cruiser stern: an elliptic round-off to a narrow transom
            y = -b * math.sqrt(max(0.0, 1 - (0.88 * u) ** 2))
        plan.append((x, y))
    plan = plan + [(x, -y) for x, y in reversed(plan[:-1])]
    verts, faces = [], []
    n = len(plan)
    for z, k in ((0.0, 0.97), (fh, 1.0)):
        for x, y in plan:
            zz = z + (sheer * max(0.0, (x - xb * 0.4) / (xb * 0.6)) ** 2 if z > 0 else 0)
            verts.append((x, y * k, zz))
    faces.append(tuple(range(n - 1, -1, -1)))
    faces.append(tuple(range(n, 2 * n)))
    for i in range(n):
        faces.append((i, (i + 1) % n, n + (i + 1) % n, n + i))
    ob = kit.mesh(verts, faces, mat(col, 0.6, tex="metal"), "hull")
    # boot topping and a company-colour sheer strake as thin shells just outside the hull
    for (z0, z1, m) in ((0.0, 0.25, mat(RED, 0.7)),) + (((fh - 0.45, fh - 0.15, m_cc()),) if cc_band else ()):
        v2 = []
        for z in (z0, z1):
            for x, y in plan:
                zz = z + (sheer * max(0.0, (x - xb * 0.4) / (xb * 0.6)) ** 2 if z0 > 0 else 0)
                v2.append((x * 1.002, y * 1.03, zz))
        f2 = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        kit.mesh(v2, f2, m, "strake")
    # deck
    v3 = [(x * 0.99, y * 0.95, fh - 0.05 + (sheer * max(0.0, (x - xb * 0.4) / (xb * 0.6)) ** 2)) for x, y in plan]
    kit.mesh(v3, [tuple(range(n))], mat(DECK, 0.8), "deck")
    return plan


def rail_line(x0, x1, b, z, m=None):
    m = m or mat("#c8c8c0", 0.5, tex="flat")
    for s in (1, -1):
        sbox(x0, x1, s, b - 0.06, b - 0.02, z + 0.6, z + 0.66, m)
        n = max(2, int((x1 - x0) / 1.2))
        for i in range(n + 1):
            x = x0 + (x1 - x0) * i / n
            sbox(x - 0.03, x + 0.03, s, b - 0.06, b - 0.02, z, z + 0.66, m)


def windows_row(x0, x1, z0, z1, b, n, s_both=True):
    step = (x1 - x0) / n
    for s in (1, -1):
        for i in range(n):
            c = x0 + step * (i + 0.5)
            sbox(c - step * 0.3, c + step * 0.3, s, b, b + 0.03, z0, z1, m_glass())


def house(x0, x1, b, z0, h, decks=2, col=WHITE, front_glass=True, n_win=None):
    """Superstructure: decks stacked with windows, a bridge on top with front glazing."""
    w = mat(col, 0.6, tex="plain")
    z = z0
    for d in range(decks):
        inset = 0.25 * d
        xa, xb, bb = x0 + inset, x1 - inset * 0.5, b - inset * 0.4
        box(xa, -bb, z, xb, bb, z + h, w)
        box(xa - 0.1, -bb - 0.1, z + h, xb + 0.1, bb + 0.1, z + h + 0.08, mat("#9a9a94", 0.6))
        windows_row(xa + 0.2, xb - 0.2, z + h * 0.35, z + h * 0.75, bb, n_win or max(2, int((xb - xa) / 1.1)))
        nw = max(2, int(bb * 2 / 1.1))
        for i in range(nw):                       # portholes / windows on the aft and forward faces
            c = -bb + 2 * bb * (i + 0.5) / nw
            box(xa - 0.03, c - 0.22, z + h * 0.35, xa, c + 0.22, z + h * 0.75, m_glass())
            if d == 0 and not front_glass or d < decks - 1:
                box(xb, c - 0.22, z + h * 0.35, xb + 0.03, c + 0.22, z + h * 0.75, m_glass())
        if d == 0:
            box(xa - 0.04, -0.3, z, xa, 0.3, z + h * 0.85, mat("#5a5c58", 0.6))      # aft door
        z += h + 0.08
    if front_glass:
        box(x1 - 0.5 * (decks - 1) * 0.25 + 0.0, -b * 0.7, z - h * 0.65, x1 - 0.5 * (decks - 1) * 0.25 + 0.03,
            b * 0.7, z - h * 0.25 - 0.08, m_glass())
    return z


def mast(x, z0, h, m=None):
    m = m or mat("#d8d6ce", 0.6, tex="flat")
    acyl("z", (x, 0), z0, z0 + h, 0.08, m, n=6)
    box(x - 0.04, -0.7, z0 + h * 0.75, x + 0.04, 0.7, z0 + h * 0.75 + 0.06, m)
    acyl("z", (x, 0), z0 + h, z0 + h + 0.15, 0.07, mat(LAMP, 0.3, emit=1.5, tex="flat"), n=6)


def funnel(x, z0, h, r=0.55, cc_top=True):
    acyl("z", (x, 0), z0, z0 + h, r, mat("#2a2a2a", 0.6), n=12, r1=r * 0.9)
    if cc_top:
        acyl("z", (x, 0), z0 + h * 0.45, z0 + h * 0.8, r * 0.96, m_cc(), n=12)
        acyl("z", (x, 0), z0 + h * 0.8, z0 + h, r * 0.92, dark("#101010"), n=12)
    # red band with the hammer and sickle is too small to show: a red ring stands for it
    acyl("z", (x, 0), z0 + h * 0.3, z0 + h * 0.42, r * 0.98, mat(RED, 0.6), n=12)


def lifeboat(x, s, y, z):
    from models.trucks import ecyl_x
    sb = 1 if s > 0 else -1
    ecyl_x(sb * y, z, x - 0.9, x + 0.9, 0.35, 0.25, mat("#d87a28", 0.6), n=10)
    box(x - 0.85, sb * y - 0.3, z + 0.12, x + 0.85, sb * y + 0.3, z + 0.28, mat("#e0dcd0", 0.6))


def stern_deck(xs, b, fh, x_house):
    """The aft mooring deck between the transom and the house: a bollard pair and a mooring winch
    each side, fairleads, the stern rail round the transom, the flag staff with the red ensign."""
    bm = mat("#2a2a28", 0.6, 0.4)
    for s_ in (1, -1):
        for dx in (0.5, 1.0):
            acyl("z", (xs + dx, s_ * (b - 0.75)), fh, fh + 0.35, 0.12, bm, n=8)
        box(x_house - 1.1, s_ * 0.5 - 0.3, fh, x_house - 0.3, s_ * 0.5 + 0.3, fh + 0.5, mat("#5a6a5a", 0.6, 0.3))
        acyl("y", (x_house - 0.7, fh + 0.55), s_ * 0.2 - 0.3, s_ * 0.2 + 0.3, 0.22, bm, n=10)
    rm = mat("#c8c8c0", 0.5, tex="flat")
    w = 0.55 * b
    box(xs + 0.02, -w, fh + 0.6, xs + 0.08, w, fh + 0.66, rm)                 # stern rail
    for k in range(5):
        y = -w + 2 * w * k / 4
        box(xs + 0.02, y - 0.03, fh, xs + 0.08, y + 0.03, fh + 0.66, rm)
    acyl("z", (xs + 0.25, 0.0), fh, fh + 1.6, 0.04, rm, n=6)                 # flag staff
    box(xs + 0.27, -0.02, fh + 1.05, xs + 0.95, 0.02, fh + 1.55, mat("#b02818", 0.7, tex="flat"))


# ---------------------------------------------------------------- ships

def tanker():
    L, b, fh = 25.0, 2.6, 1.4
    hull(L, b, fh, sheer=0.5)
    # trunk deck with the pipe run and valves
    box(-6.5, -1.2, fh - 0.05, 9.5, 1.2, fh + 0.35, mat(DECK, 0.8))
    for y in (-0.5, -0.2, 0.2, 0.5):
        acyl("x", (y, fh + 0.5), -6.0, 9.0, 0.08, mat("#8a3a24", 0.6), n=6)
    for x in (-4.5, -1.5, 1.5, 4.5, 7.5):
        acyl("z", (x, 0.8), fh + 0.35, fh + 0.9, 0.15, mat("#8a3a24", 0.6), n=8)
        box(x - 0.6, -1.1, fh + 0.35, x + 0.6, 1.1, fh + 0.45, dark("#2a2a28"))
    box(-6.5, -0.2, fh + 0.8, 9.5, 0.2, fh + 0.86, mat("#c8c8c0", 0.5, tex="flat"))    # catwalk
    rail_line(-10.6, 11.5, b - 0.05, fh)
    # aft superstructure set in from the round stern, funnel, mast; the mooring deck behind it
    top = house(-10.4, -6.4, b - 0.45, fh, 0.95, decks=2)
    funnel(-9.7, top, 1.3, r=0.5)
    mast(-7.2, top, 1.6)
    stern_deck(-12.5, b, fh, -10.4)
    mast(10.5, fh + 0.3, 2.0)
    box(10.0, -0.8, fh, 11.3, 0.8, fh + 0.5, mat(DECK, 0.8))                         # forecastle
    for s in (1, -1):
        lifeboat(-8.8, s, b - 0.65, top - 0.5)


def cargo():
    L, b, fh = 28.0, 2.9, 1.5
    hull(L, b, fh, sheer=0.5)
    # hatch coamings with company-colour folding covers
    for x0, x1 in ((-6.5, -0.4), (0.0, 6.0), (6.4, 11.0)):
        box(x0, -b + 0.35, fh - 0.05, x1, b - 0.35, fh + 0.55, mat("#3a3c3a", 0.7))
        box(x0 + 0.05, -b + 0.4, fh + 0.55, x1 - 0.05, b - 0.4, fh + 0.75, m_cc())
        for k in range(1, 4):
            x = x0 + (x1 - x0) * k / 4
            box(x - 0.04, -b + 0.4, fh + 0.55, x + 0.04, b - 0.4, fh + 0.78, dark("#141414"))
    # a deck crane between the hatches
    acyl("z", (-0.2, 0), fh, fh + 2.6, 0.25, mat("#c8a020", 0.6), n=8)
    kit.rod(-0.2, 0, fh + 2.4, 4.5, 0.0, fh + 3.4, 0.08, mat("#c8a020", 0.6))
    kit.rod(4.5, 0, fh + 3.4, 4.5, 0.0, fh + 1.2, 0.015, dark("#202020"))
    rail_line(-12.2, 13.0, b - 0.05, fh)
    top = house(-12.0, -7.2, b - 0.45, fh, 0.95, decks=2)
    funnel(-11.2, top, 1.4, r=0.55)
    mast(-7.6, top, 1.8)
    stern_deck(-14.0, b, fh, -12.0)
    mast(12.0, fh + 0.4, 2.2)
    box(11.5, -1.0, fh, 13.2, 1.0, fh + 0.55, mat(DECK, 0.8))
    for s in (1, -1):
        lifeboat(-10.2, s, b - 0.65, top - 0.5)


def river():
    """Moskvich-type river passenger boat: white hull, long two-deck cabin with windows all
    round, open stern deck with benches, company colour on the hull band."""
    L, b, fh = 17.0, 2.2, 1.0
    hull(L, b, fh, col="#d8d6ce", bow=0.3, sheer=0.35)
    w = mat(WHITE, 0.6)
    box(-6.0, -b + 0.2, fh, 5.5, b - 0.2, fh + 1.5, w)
    windows_row(-5.8, 5.3, fh + 0.5, fh + 1.25, b - 0.2, 9)
    box(-6.1, -b + 0.1, fh + 1.5, 5.6, b - 0.1, fh + 1.6, mat("#9a9a94", 0.6))
    box(-3.5, -b + 0.35, fh + 1.6, 4.0, b - 0.35, fh + 2.8, w)                    # upper deck saloon
    windows_row(-3.3, 3.8, fh + 2.0, fh + 2.55, b - 0.35, 6)
    box(4.0, -b + 0.35, fh + 1.9, 4.05, b - 0.35, fh + 2.6, m_glass())
    box(-3.6, -b + 0.25, fh + 2.8, 4.1, b - 0.25, fh + 2.9, mat("#7a7c78", 0.6))  # awning roof
    for s in (1, -1):
        sbox(-6.0, 5.5, s, b - 0.2, b - 0.17, fh + 1.38, fh + 1.5, m_cc())
    rail_line(-8.0, -6.1, b, fh)
    rail_line(-3.5, 4.0, b - 0.35, fh + 2.9, mat("#c8c8c0", 0.5, tex="flat"))
    for x in (-7.5, -7.0):
        box(x - 0.15, -1.2, fh, x + 0.15, 1.2, fh + 0.45, dark("#5a4030"))       # benches
    mast(4.5, fh + 2.9, 1.2)
    acyl("z", (-2.5, 0), fh + 2.9, fh + 3.6, 0.3, mat("#2a2a2a", 0.6), n=10)
    acyl("z", (-2.5, 0), fh + 3.3, fh + 3.5, 0.31, m_cc(), n=10)
    lifeboat(-1.0, 1, b - 0.5, fh + 3.0)


def raketa():
    """Raketa hydrofoil (1957): a long low cigar of a hull with a glazed saloon roof, the
    wheelhouse hump forward, standing on its foils just clear of the water."""
    L, b = 18.0, 2.1
    lift = 0.7
    # foils and struts
    for x, w in ((5.5, 2.4), (-6.0, 1.8)):
        box(x - 0.4, -w, 0.05, x + 0.4, w, 0.15, dark("#2a2a2a"))
        for s in (1, -1):
            sbox(x - 0.08, x + 0.08, s, w - 0.15, w - 0.05, 0.05, lift + 0.2, dark("#2a2a2a"))
    # hull: a pointed boat hull lifted onto the foils, light grey with the company colour band
    before = set(bpy.data.objects)
    hull(L, b, 1.25, bow=0.4, stern=0.1, col="#c8c8c0", sheer=0.25)
    for o in bpy.data.objects:
        if o not in before and o.type == "MESH":
            o.matrix_world = Matrix.Translation((0, 0, lift)) @ o.matrix_world
    # saloon: a low rounded glazed cabin along most of the length
    from models.trucks import ecyl_x
    alu = mat("#d4d2ca", 0.5, tex="metal")
    box(-7.0, -b + 0.3, lift + 1.2, 4.6, b - 0.3, lift + 1.7, alu)
    ecyl_x(0, lift + 1.7, -7.0, 4.6, b - 0.3, 0.55, alu, n=16)
    for s in (1, -1):
        for i in range(10):
            x = -6.6 + i * 1.12
            sbox(x, x + 0.85, s, b - 0.3, b - 0.26, lift + 1.35, lift + 1.85, m_glass())
    # wheelhouse forward on the roof, mast and a short exhaust aft
    prism("y", [(2.6, lift + 2.55), (4.0, lift + 2.55), (5.2, lift + 1.2), (2.6, lift + 1.2)], -1.0, 1.0,
          alu, "wheelhouse")
    prism("y", [(4.02, lift + 2.5), (5.18, lift + 1.25), (5.24, lift + 1.3), (4.08, lift + 2.56)], -0.85, 0.85,
          m_glass(), "screen")
    mast(3.0, lift + 2.55, 0.9)
    acyl("z", (-7.6, 0.8), lift + 1.2, lift + 2.0, 0.15, dark("#2a2a2a"), n=8)
    # spray thrown up by the foils
    for x in (5.5, -6.0):
        for s in (1, -1):
            kit.ball(x - 0.6, s * 2.3, 0.15, 0.4, mat("#e8f0f0", 0.3), sx=2.0, sy=0.6, sz=0.5, n=8)


SHIPS = {"tanker": tanker, "cargo": cargo, "river": river, "raketa": raketa}
DIRS = [(-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1)]


def build(kind="cargo", dir=2, shift=(0.0, 0.0), length=None, **kw):
    vparts._pane_n[0] = 0
    before = set(bpy.data.objects)
    SHIPS[kind]()
    # render.py rotates by the direction's angle afterwards: undo that for the world shift
    vx, vy = DIRS[dir]
    a = -math.atan2(vy, vx)
    sx, sy = shift
    T = Matrix.Translation((sx * math.cos(a) - sy * math.sin(a), sx * math.sin(a) + sy * math.cos(a), 0))
    for o in bpy.data.objects:
        if o not in before and o.type == "MESH":
            o.matrix_world = T @ o.matrix_world
