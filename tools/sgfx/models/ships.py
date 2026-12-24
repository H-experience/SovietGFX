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


def hull(L, b, fh, bow=0.25, stern=0.08, col=HULL, cc_band=True, sheer=0.3, counter=0.0):
    """Hull above the waterline: plan with a pointed bow and rounded stern, freeboard fh, bow
    raised by sheer. A company-colour band along the top, a red boot line at the waterline.
    counter: how far the stern overhangs the water (the waterline is that much shorter aft)."""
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
    def under(x, z):                            # the counter stern: slopes in under the deck edge aft
        aft = max(0.0, 1 - (x - xs) / (L * stern * 1.8))
        return x + counter * (1 - min(1.0, z / fh)) * aft

    verts, faces = [], []
    n = len(plan)
    for z, k in ((0.0, 0.97), (fh, 1.0)):
        for x, y in plan:
            zz = z + (sheer * max(0.0, (x - xb * 0.4) / (xb * 0.6)) ** 2 if z > 0 else 0)
            verts.append((under(x, z), y * k, zz))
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
                v2.append((under(x, z) * 1.002, y * (1.03 if not counter else 1.012), zz))
        f2 = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        kit.mesh(v2, f2, m, "strake")
    # deck
    v3 = [(x * 0.99, y * 0.95, fh - 0.05 + (sheer * max(0.0, (x - xb * 0.4) / (xb * 0.6)) ** 2)) for x, y in plan]
    kit.mesh(v3, [tuple(range(n))], mat(DECK, 0.8), "deck")
    return plan


def sheer_z(x, L, sheer):
    """How much hull() raises the deck edge at x."""
    xb = L / 2
    return sheer * max(0.0, (x - xb * 0.4) / (xb * 0.6)) ** 2


def rail_outline(plan, L, fh, sheer, inset=0.14, pitch=1.2, h=0.66, x_max=None, m=None):
    """The deck railing all round the ship, built from hull()'s own plan (starboard stern, round the bow, port
    stern, across the transom): it follows the narrowing bow, the round stern and the sheer, and stands on the
    deck edge everywhere. x_max: the railing ends there (a solid bulwark carries on round the stem)."""
    m = m or mat("#c8c8c0", 0.5, tex="flat")
    n = len(plan)
    # move every plan point inwards along the outline's normal
    pts = []
    for i, (x, y) in enumerate(plan):
        (xa, ya), (xb, yb) = plan[i - 1], plan[(i + 1) % n]
        dx, dy = xb - xa, yb - ya
        d = math.hypot(dx, dy) or 1.0
        pts.append((x - dy / d * inset, y + dx / d * inset))
    ring = pts + pts[:1]
    if x_max is not None:                         # open the ring at the bow: start on the port side
        k = max(range(n), key=lambda i: plan[i][0])
        ring = pts[k:] + pts[:k + 1]
        out = []
        for (x0, y0), (x1, y1) in zip(ring, ring[1:]):
            if x0 > x_max and x1 > x_max:
                continue
            if x0 > x_max or x1 > x_max:          # cut the segment at x_max
                t = (x_max - x0) / (x1 - x0)
                cut = (x_max, y0 + (y1 - y0) * t)
                if x0 > x_max:
                    x0, y0 = cut
                else:
                    x1, y1 = cut
            if not out:
                out.append((x0, y0))
            out.append((x1, y1))
        ring = out
    P = [(x, y, fh + sheer_z(x, L, sheer)) for x, y in ring]
    for (x0, y0, z0), (x1, y1, z1) in zip(P, P[1:]):
        if math.hypot(x1 - x0, y1 - y0) < 1e-3:
            continue
        kit.rod(x0, y0, z0 + h, x1, y1, z1 + h, 0.045, m)
        kit.rod(x0, y0, z0 + h * 0.5, x1, y1, z1 + h * 0.5, 0.022, m)
    # stanchions at an even pitch along the line
    seg = [math.dist(a[:2], b[:2]) for a, b in zip(P, P[1:])]
    total = sum(seg)
    cnt = max(2, round(total / pitch))
    for k in range(cnt + 1):
        s = total * k / cnt
        i = 0
        while i < len(seg) - 1 and s > seg[i]:
            s -= seg[i]
            i += 1
        t = min(1.0, s / seg[i]) if seg[i] else 0.0
        x, y, z = (P[i][j] + (P[i + 1][j] - P[i][j]) * t for j in range(3))
        box(x - 0.035, y - 0.035, z - 0.05, x + 0.035, y + 0.035, z + h, m)


def bulwark(plan, L, fh, sheer, x_min, h=0.5, col=HULL):
    """The solid plating round the stem forward of x_min, on the hull's outline, with a light cap rail."""
    pts = [(x, y) for x, y in plan if x >= x_min]
    for a, b in zip(pts, pts[1:]):
        za, zb = (fh + sheer_z(p[0], L, sheer) for p in (a, b))
        ins = lambda p: (p[0] - 0.1, p[1] * 0.9)
        v = [(*a, za - 0.05), (*b, zb - 0.05), (*b, zb + h), (*a, za + h)]
        i0, i1 = ins(a), ins(b)
        v += [(*i0, za - 0.05), (*i1, zb - 0.05), (*i1, zb + h), (*i0, za + h)]
        kit.mesh(v, [(0, 1, 2, 3), (5, 4, 7, 6), (3, 2, 6, 7), (0, 3, 7, 4), (1, 5, 6, 2)], mat(col, 0.6, tex="metal"),
                 "bulwark")
        kit.rod(a[0], a[1], za + h, b[0], b[1], zb + h, 0.05, mat("#a8a8a0", 0.5, tex="flat"))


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
    kit.rod(xs + 0.2, 0.0, fh, xs - 0.1, 0.0, fh + 1.7, 0.04, rm)             # raked ensign staff
    box(xs + 0.02, -0.02, fh + 1.05, xs + 0.8, 0.02, fh + 1.6, mat("#b02818", 0.7, tex="flat"))
    for s_ in (1, -1):                                                        # a coiled hawser each side
        acyl("z", (xs + 1.5, s_ * (b - 1.0)), fh, fh + 0.22, 0.32, mat("#a08c64", 0.9), n=12)


def aft_text(words, x, z, size, width, m, fh, counter):
    """Letters on the transom, facing aft (-X), lying on the counter's slope (see hull())."""
    o = kit.text(words, 0.0, 0.0, 0.0, size, m, face="x", depth=0.03, width=width)
    for v in o.data.vertices:
        d, u, h = v.co
        v.co = (x - d + counter * (1 - (z + h) / fh), width / 2 - u, z + h)
    return o


def pole_mast(x, z0, h, yard=0.0, radar=False, y=0.0):
    """A buff pole mast with its light; a short thin yard, or a radar scanner on a bracket."""
    m = mat("#a89c78", 0.6, tex="flat")
    acyl("z", (x, y), z0, z0 + h, 0.07, m, n=8, r1=0.045)
    acyl("z", (x, y), z0 + h, z0 + h + 0.14, 0.07, mat(LAMP, 0.3, emit=1.0, tex="flat"), n=6)
    if yard:
        box(x - 0.02, y - yard, z0 + h * 0.62, x + 0.02, y + yard, z0 + h * 0.62 + 0.05, m)
    if radar:
        box(x, y - 0.1, z0 + h * 0.45, x + 0.4, y + 0.1, z0 + h * 0.45 + 0.08, dark("#4a4c4a"))
        box(x + 0.26, y - 0.6, z0 + h * 0.45 + 0.14, x + 0.4, y + 0.6, z0 + h * 0.45 + 0.28, mat("#d8d6ce", 0.6, tex="flat"))


def deck_rail(x0, y0, x1, y1, z, h=0.55, skip=""):
    """A light railing round a rectangular deck. skip: sides left open, out of "fapb" (fore, aft, -y, +y)."""
    m = mat("#c8c8c0", 0.5, tex="flat")
    for side, a, b in (("f", (x1, y0), (x1, y1)), ("a", (x0, y0), (x0, y1)), ("p", (x0, y0), (x1, y0)),
                       ("b", (x0, y1), (x1, y1))):
        if side in skip:
            continue
        kit.rod(*a, z + h, *b, z + h, 0.04, m)
        n = max(1, round(math.dist(a, b) / 1.0))
        for k in range(n + 1):
            x, y = a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n
            box(x - 0.03, y - 0.03, z, x + 0.03, y + 0.03, z + h, m)


def bridge_top(x0, x1, b, z, r=0.55):
    """On the superstructure's roof (x0..x1, half width b, height z): the wheelhouse forward with windows all
    round and open bridge wings, the funnel in its casing, lifeboats under davits, ventilators, the mast."""
    w = mat(WHITE, 0.6)
    roof = mat("#7c7e78", 0.7)
    wx = x1 - 1.75
    box(wx, -b + 0.55, z, x1 - 0.3, b - 0.55, z + 1.0, w)                                 # wheelhouse
    for s in (1, -1):
        for k in range(2):
            sbox(wx + 0.12 + k * 0.68, wx + 0.66 + k * 0.68, s, b - 0.55, b - 0.52, z + 0.45, z + 0.85, m_glass())
        box(wx + 0.35, min(s * (b - 0.55), s * (b + 0.12)), z + 0.02, x1 - 0.35, max(s * (b - 0.55), s * (b + 0.12)),
            z + 0.1, roof)                                                                 # bridge wing
        box(x1 - 0.4, min(s * (b - 0.55), s * (b + 0.12)), z + 0.1, x1 - 0.35, max(s * (b - 0.55), s * (b + 0.12)),
            z + 0.6, w)
    n = 5
    for k in range(n):
        c = -b + 0.55 + (2 * b - 1.1) * (k + 0.5) / n
        box(x1 - 0.3, c - 0.17, z + 0.45, x1 - 0.27, c + 0.17, z + 0.85, m_glass())
        if k in (0, 4):
            box(wx - 0.03, c - 0.15, z + 0.45, wx, c + 0.15, z + 0.85, m_glass())
    box(wx - 0.03, -0.25, z + 0.02, wx, 0.25, z + 0.8, mat("#5a4a38", 0.7))               # aft door
    box(wx - 0.15, -b + 0.4, z + 1.0, x1 - 0.12, b - 0.4, z + 1.08, roof)
    pole_mast(wx + 0.75, z + 1.08, 1.7, yard=0.45, radar=True)
    # the funnel on its casing, company colour band
    fx = x0 + 1.05
    box(fx - 0.75, -0.75, z, fx + 0.75, 0.75, z + 0.4, w)
    funnel(fx, z + 0.4, 1.45, r=r)
    box(fx - 0.79, -0.3, z + 0.1, fx - 0.75, 0.3, z + 0.32, dark("#3a3c3a"))              # engine-room louvre
    for s in (1, -1):                                                                     # boats and ventilators
        lifeboat(fx + 0.1, s, b - 0.38, z + 0.4)
        for dx in (-0.65, 0.75):
            kit.rod(fx + dx, s * (b - 0.72), z, fx + dx, s * (b - 0.6), z + 0.95, 0.04, mat("#c8c8c0", 0.5, tex="flat"))
            kit.rod(fx + dx, s * (b - 0.6), z + 0.95, fx + dx, s * (b - 0.25), z + 1.0, 0.04,
                    mat("#c8c8c0", 0.5, tex="flat"))
        acyl("z", (wx - 0.35, s * (b - 0.95)), z, z + 0.45, 0.13, w, n=8)
    deck_rail(x0 + 0.1, -b + 0.05, wx - 0.05, b - 0.05, z, skip="f")


# ---------------------------------------------------------------- ships

def tanker():
    L, b, fh, sh = 25.0, 2.6, 1.4, 0.5
    plan = hull(L, b, fh, sheer=sh, counter=0.9)
    # trunk deck with the pipe run and valves
    box(-6.2, -1.35, fh - 0.05, 9.0, 1.35, fh + 0.35, mat(DECK, 0.8))
    for y in (-0.75, -0.5, 0.5, 0.75):
        acyl("x", (y, fh + 0.5), -6.0, 8.6, 0.08, mat("#8a3a24", 0.6), n=6)
    for x in (-4.5, -1.5, 1.5, 4.5, 7.5):
        for s in (1, -1):
            acyl("z", (x, s * 1.05), fh + 0.35, fh + 0.62, 0.24, mat("#6a7264", 0.7), n=10)     # tank hatches
        acyl("z", (x + 0.8, 0.95), fh + 0.35, fh + 0.95, 0.09, mat("#8a3a24", 0.6), n=8)        # vents
        box(x - 0.06, -1.3, fh + 0.35, x + 0.06, 1.3, fh + 0.46, dark("#2a2a28"))
    # loading manifold amidships: cross pipes out to both sides, a hose boom
    for dx in (-0.35, 0.0, 0.35):
        acyl("y", (dx, fh + 0.62), -1.9, 1.9, 0.09, mat("#8a3a24", 0.6), n=6)
    kit.rod(0.8, 0.0, fh + 0.4, 0.8, 0.0, fh + 2.3, 0.1, mat("#a89c78", 0.6, tex="flat"))
    kit.rod(0.8, 0.0, fh + 0.9, 3.6, 0.0, fh + 2.2, 0.06, mat("#a89c78", 0.6, tex="flat"))
    # the catwalk over the pipes, on posts, with its handrails
    box(-6.4, -0.22, fh + 0.86, 9.6, 0.22, fh + 0.92, mat("#90928a", 0.7))
    for y in (-0.22, 0.22):
        kit.rod(-6.4, y, fh + 1.3, 9.6, y, fh + 1.3, 0.025, mat("#c8c8c0", 0.5, tex="flat"))
        for k in range(9):
            box(-6.4 + 2 * k - 0.025, y - 0.025, fh + 0.3, -6.4 + 2 * k + 0.025, y + 0.025, fh + 1.3,
                mat("#c8c8c0", 0.5, tex="flat"))
    rail_outline(plan, L, fh, sh, x_max=9.6)
    bulwark(plan, L, fh, sh, 9.6)
    # aft superstructure set in from the round stern; the mooring deck behind it
    top = house(-10.3, -6.4, b - 0.45, fh, 0.95, decks=2)
    bridge_top(-10.05, -6.45, b - 0.5, top)
    stern_deck(-12.5, b, fh, -10.3)
    aft_text("ВОЛГОНЕФТЬ", -12.52, fh - 0.98, 0.42, 2.1, mat("#d8d6ce", 0.6, tex="flat"), fh, 0.9)
    forecastle(9.9, 11.4, fh, sh, L)


def forecastle(x0, x1, fh, sh, L):
    """The bow deck: a windlass, two bollards, a hatch, the foremast with its light."""
    z = fh + sheer_z(x0, L, sh)
    bm = mat("#2a2a28", 0.6, 0.4)
    box(x0, -0.55, z - 0.3, x0 + 0.7, 0.55, z + 0.3, mat("#5a6a5a", 0.6, 0.3))
    acyl("y", (x0 + 0.35, z + 0.35), -0.8, 0.8, 0.18, bm, n=10)
    for s in (1, -1):
        acyl("z", (x0 + 1.1, s * 0.5), z - 0.2, z + 0.5, 0.1, bm, n=8)
    pole_mast(x0 + 0.9, z, 1.9)


def cargo():
    L, b, fh, sh = 28.0, 2.9, 1.5, 0.5
    plan = hull(L, b, fh, sheer=sh, counter=1.0)
    # hatch coamings with company-colour folding covers
    for x0, x1 in ((-6.5, -0.4), (0.0, 6.0), (6.4, 10.6)):
        w = b - 0.55 if x1 < 10 else 1.65
        box(x0, -w, fh - 0.05, x1, w, fh + 0.55, mat("#3a3c3a", 0.7))
        box(x0 + 0.05, -w + 0.05, fh + 0.55, x1 - 0.05, w - 0.05, fh + 0.75, m_cc())
        for k in range(1, 4):
            x = x0 + (x1 - x0) * k / 4
            box(x - 0.04, -w + 0.05, fh + 0.55, x + 0.04, w - 0.05, fh + 0.78, dark("#141414"))
    # a deck crane between the hatches
    acyl("z", (-0.2, 0), fh, fh + 2.6, 0.25, mat("#c8a020", 0.6), n=8)
    kit.rod(-0.2, 0, fh + 2.4, 4.5, 0.0, fh + 3.4, 0.08, mat("#c8a020", 0.6))
    kit.rod(4.5, 0, fh + 3.4, 4.5, 0.0, fh + 1.2, 0.015, dark("#202020"))
    rail_outline(plan, L, fh, sh, x_max=11.0)
    bulwark(plan, L, fh, sh, 11.0)
    top = house(-11.8, -7.2, b - 0.45, fh, 0.95, decks=2)
    bridge_top(-11.55, -7.25, b - 0.5, top, r=0.6)
    stern_deck(-14.0, b, fh, -11.8)
    aft_text("ВОЛГО-ДОН", -14.02, fh - 1.08, 0.45, 2.1, mat("#d8d6ce", 0.6, tex="flat"), fh, 1.0)
    forecastle(11.2, 13.0, fh, sh, L)


def river():
    """Moskvich-type river passenger boat: white hull, long two-deck cabin with windows all
    round, open stern deck with benches, company colour on the hull band."""
    L, b, fh = 17.0, 2.2, 1.0
    plan = hull(L, b, fh, col="#d8d6ce", bow=0.3, sheer=0.35)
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
    rail_outline(plan, L, fh, 0.35, x_max=-6.1)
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
