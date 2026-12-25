"""Soviet river and coastal ships. build(kind=..., shift=(dx, dy)).

Built pointing towards +X, centred on the origin, waterline at z = 0 (nothing below the water is
modelled: the sprite is drawn on top of the water). Real lengths are squeezed to what OpenGFX's
ship sprites occupy (about two tiles). shift: a world offset applied after the job's rotation
(OpenGFX's axis-direction ship sprites sit half a tile off the ship's position; jobs_rail measures
and passes it), so build() turns it back into model space here.

tanker   Volgoneft-style river-sea tanker: low hull, pipe deck, aft superstructure
cargo    Volgo-Don / Sormovsky dry-cargo ship: long steel hatch covers, aft bridge, deck crane
river    Moskvich / OM-style river passenger boat: saloon with a round front, promenade deck, wheelhouse
raketa   Raketa hydrofoil: long low glazed cabin raised on foils

Company colour sits where a shipping line paints it: the topsides of the hull (a broad strake), a line round the
superstructure, the funnel. Never on hatch covers or whole decks: a bright company would glow.
"""
import math
import bpy
from mathutils import Matrix, Vector
import kit
from kit import box, mat
from models import vparts
from models.vparts import LAMP, acyl, m_glass, prism, sbox

WHITE = "#e4e2da"
HULL = "#2a2c2c"
RED = "#8a2a1e"
DECK = "#4a5444"
OXIDE = "#8e4434"          # red-lead deck paint of the tankers
COVER = ("#8e9184", "#878b80", "#94958a")       # hatch covers: grey-green steel, no two quite alike
FOAM = "#8fa3ac"


def dark(c="#141414"):
    return mat(c, 0.8, tex="flat")


def paint():
    """Company colour on a hull or a funnel: a shade darker than on trains, the areas here are large and face the light."""
    return mat("#980098", 0.6)      # darker still and kit.grade would take it for a normal colour


def hull(L, b, fh, bow=0.25, stern=0.08, col=HULL, cc_band=(0.66, 0.14), sheer=0.3, counter=0.0, deck=DECK, lap=True):
    """Hull above the waterline: plan with a pointed bow and rounded stern, freeboard fh, bow
    raised by sheer. A company-colour strake along the top (cc_band: from .. to this far below the deck edge), a red
    boot line at the waterline and, with lap, the broken light line where the water laps at the plates.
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
    for (z0, z1, m) in ((0.0, 0.25, mat(RED, 0.7)),) + (((fh - cc_band[0], fh - cc_band[1], paint()),) if cc_band else ()):
        v2 = []
        for z in (z0, z1):
            for x, y in plan:
                zz = z + (sheer * max(0.0, (x - xb * 0.4) / (xb * 0.6)) ** 2 if z0 > 0 else 0)
                v2.append((under(x, z) * 1.002, y * (1.03 if not counter else 1.012), zz))
        f2 = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        kit.mesh(v2, f2, m, "strake")
    # deck
    v3 = [(x * 0.99, y * 0.95, fh - 0.05 + (sheer * max(0.0, (x - xb * 0.4) / (xb * 0.6)) ** 2)) for x, y in plan]
    kit.mesh(v3, [tuple(range(n))], mat(deck, 0.8), "deck")
    if lap:
        waterline([(under(x, 0.0), y * 0.97) for x, y in plan])
    return plan


def waterline(plan):
    """Water lapping at the hull: a thin flat ribbon round the waterline, uneven in width and broken here and there."""
    pts = []
    n = len(plan)
    for i in range(n):                             # about one point per 0.45 m
        (x0, y0), (x1, y1) = plan[i], plan[(i + 1) % n]
        d = math.hypot(x1 - x0, y1 - y0)
        k = max(1, round(d / 0.45))
        if d > 1e-6:
            nx, ny = (y1 - y0) / d, -(x1 - x0) / d
            pts += [(x0 + (x1 - x0) * j / k, y0 + (y1 - y0) * j / k, nx, ny) for j in range(k)]
    w = [0.13 + 0.09 * math.sin(1.7 * i) + 0.08 * math.sin(0.61 * i + 1.0) for i in range(len(pts))]
    v, f = [], []
    for (x, y, nx, ny), wd in zip(pts, w):
        v += [(x, y, 0.02), (x + nx * max(0.0, wd), y + ny * max(0.0, wd), 0.02)]
    m = len(pts)
    for i in range(m):
        j = (i + 1) % m
        if w[i] > 0.04 or w[j] > 0.04:
            f.append((2 * i, 2 * i + 1, 2 * j + 1, 2 * j))
    kit.mesh(v, f, mat(FOAM, 0.5, tex="flat"), "lap")


def anchor(x, b, z):
    """An anchor in its hawse on both bows: a dark plate, shank and flukes."""
    d = dark("#1a1a1a")
    for s in (1, -1):
        sbox(x - 0.22, x + 0.22, s, b - 0.05, b + 0.05, z - 0.05, z + 0.4, d)
        sbox(x - 0.34, x + 0.34, s, b - 0.02, b + 0.1, z - 0.2, z - 0.06, mat("#4c4e4c", 0.6, tex="flat"))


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


def house(x0, x1, b, z0, h, decks=2, col=WHITE, front_glass=True, n_win=None, stripe=True):
    """Superstructure: decks stacked with windows, a bridge on top with front glazing."""
    w = mat(col, 0.6, tex="plain")
    z = z0
    for d in range(decks):
        inset = 0.25 * d
        xa, xb, bb = x0 + inset, x1 - inset * 0.5, b - inset * 0.4
        box(xa, -bb, z, xb, bb, z + h, w)
        box(xa - 0.1, -bb - 0.1, z + h, xb + 0.1, bb + 0.1, z + h + 0.08, mat("#9a9a94", 0.6))
        if d == decks - 1 and stripe:                       # the line's colour under the bridge deck
            box(xa - 0.03, -bb - 0.03, z + h - 0.24, xb + 0.03, bb + 0.03, z + h, paint())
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
        acyl("z", (x, 0), z0 + h * 0.36, z0 + h * 0.8, r * 1.0, paint(), n=12)
        acyl("z", (x, 0), z0 + h * 0.8, z0 + h, r * 0.92, dark("#101010"), n=12)


def lifeboat(x, s, y, z, half=1.0):
    """A double-ended wooden boat on its chocks, orange, under a grey canvas with the ridge pole showing."""
    sb = 1 if s > 0 else -1
    n = 9
    st = [(x + half * (2 * i / (n - 1) - 1), max(0.04, 0.36 * (1 - abs(2 * i / (n - 1) - 1) ** 2.4))) for i in range(n)]
    v, f = [], []
    for (px, w), i in zip(st, range(n)):
        up = 0.1 * abs(2 * i / (n - 1) - 1) ** 2           # the sheer: bow and stern a little higher
        v += [(px, sb * y - w, z + 0.14 + up), (px, sb * y - w * 0.55, z - 0.2 + up), (px, sb * y + w * 0.55, z - 0.2 + up),
              (px, sb * y + w, z + 0.14 + up)]
    for i in range(n - 1):
        a, b = 4 * i, 4 * i + 4
        f += [(a, a + 1, b + 1, b), (a + 1, a + 2, b + 2, b + 1), (a + 2, a + 3, b + 3, b + 2)]
    kit.mesh(v, f, mat("#d87a28", 0.6), "boat")
    v, f = [], []
    for (px, w), i in zip(st, range(n)):
        up = 0.1 * abs(2 * i / (n - 1) - 1) ** 2
        v += [(px, sb * y - w - 0.02, z + 0.12 + up), (px, sb * y, z + 0.32 + up), (px, sb * y + w + 0.02, z + 0.12 + up)]
    for i in range(n - 1):
        a, b = 3 * i, 3 * i + 3
        f += [(a, b, b + 1, a + 1), (a + 1, b + 1, b + 2, a + 2)]
    kit.mesh(v, f, mat("#b8b4a4", 0.8), "canvas")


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
    L, b, fh, sh = 25.0, 2.6, 1.4, 0.6
    plan = hull(L, b, fh, sheer=sh, counter=0.9, deck=OXIDE)
    anchor(11.0, 1.1, fh - 0.45)
    ox, pipe = mat(OXIDE, 0.8), mat("#a39d8a", 0.55, tex="flat")
    # trunk deck over the tanks: chamfered long edges, seams at the bulkheads
    prism("x", [(-1.55, fh - 0.05), (1.55, fh - 0.05), (1.55, fh + 0.22), (1.3, fh + 0.4), (-1.3, fh + 0.4), (-1.55, fh + 0.22)],
          -6.2, 9.0, ox, "trunk")
    for x in (-6.2, -3.0, 0.0, 3.0, 6.0, 9.0):
        prism("x", [(-1.6, fh), (1.6, fh), (1.6, fh + 0.24), (1.33, fh + 0.45), (-1.33, fh + 0.45), (-1.6, fh + 0.24)],
              x - 0.05, x + 0.05, mat("#5c3128", 0.8), "seam")
    # the cargo pipes, light grey: two pairs along the deck
    for y in (-0.72, -0.48, 0.48, 0.72):
        acyl("x", (y, fh + 0.56), -6.0, 8.6, 0.085, pipe, n=6)
    for x in (-4.6, -1.6, 1.4, 4.4, 7.4):
        for s in (1, -1):
            acyl("z", (x, s * 1.05), fh + 0.38, fh + 0.66, 0.25, mat("#8f9088", 0.7), n=10)     # tank hatches with their wheels
            acyl("z", (x, s * 1.05), fh + 0.66, fh + 0.74, 0.12, dark("#2a2a28"), n=8)
        kit.rod(x + 0.8, 0.98, fh + 0.35, x + 0.8, 0.98, fh + 1.25, 0.05, pipe)                 # vents with their hoods
        box(x + 0.68, 0.88, fh + 1.2, x + 0.92, 1.08, fh + 1.34, pipe)
        for y in (-0.72, 0.48):                                                                  # red valve wheels on the lines
            acyl("z", (x + 1.6, y), fh + 0.6, fh + 0.86, 0.13, mat("#a83020", 0.6), n=8)
    # loading manifold amidships: cross pipes to both sides with drip trays, a derrick for the hoses
    for dx in (-0.36, 0.0, 0.36):
        acyl("y", (dx, fh + 0.68), -2.0, 2.0, 0.095, pipe, n=6)
        for s in (1, -1):
            acyl("y", (dx, fh + 0.68), s * 2.0 - 0.05, s * 2.0 + 0.05, 0.17, mat("#a83020", 0.6), n=8)
    for s in (1, -1):
        box(-0.65, min(s * 1.65, s * 2.2), fh, 0.65, max(s * 1.65, s * 2.2), fh + 0.18, mat("#55534c", 0.7))
    buff = mat("#c8a050", 0.6, tex="flat")
    kit.rod(0.9, 0.0, fh + 0.4, 0.9, 0.0, fh + 2.7, 0.11, buff)
    kit.rod(0.9, 0.0, fh + 1.05, 4.2, 0.0, fh + 2.3, 0.07, buff)
    kit.rod(0.9, 0.0, fh + 2.65, 4.2, 0.0, fh + 2.3, 0.02, dark("#202020"))
    # the catwalk over the pipes, on posts, with its handrails
    grey = mat("#c8c8c0", 0.5, tex="flat")
    box(-6.4, -0.24, fh + 0.86, 9.6, 0.24, fh + 0.92, mat("#84867e", 0.7))
    for y in (-0.24, 0.24):
        kit.rod(-6.4, y, fh + 1.35, 9.6, y, fh + 1.35, 0.03, grey)
        for k in range(9):
            box(-6.4 + 2 * k - 0.03, y - 0.03, fh + 0.3, -6.4 + 2 * k + 0.03, y + 0.03, fh + 1.35, grey)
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


def hatch(x0, x1, w, z, n):
    """A cargo hatch: riveted coaming with stiffeners, over it n rolling covers of ribbed steel sheet, each with a
    slight camber, wheels on the rail and rust at the joints."""
    co = mat("#5e4a40", 0.75)
    box(x0, -w, z - 0.05, x1, w, z + 0.55, co)
    k = x0 + 0.35
    while k < x1 - 0.1:                                        # stiffeners down the coaming
        for s in (1, -1):
            sbox(k - 0.04, k + 0.04, s, w, w + 0.07, z, z + 0.5, mat("#4a3b34", 0.7, tex="flat"))
        k += 0.75
    for s in (1, -1):
        sbox(x0, x1, s, w - 0.02, w + 0.1, z + 0.48, z + 0.56, mat("#787a72", 0.6))              # the rail the covers roll on
    p = (x1 - x0) / n
    for i in range(n):
        a, b = x0 + i * p + 0.05, x0 + (i + 1) * p - 0.05
        m = mat(COVER[(i * 2 + int(abs(x0) * 3)) % 3], 0.65, 0.1, tex="metal")
        zc = z + 0.58
        prism("x", [(-w + 0.03, zc), (w - 0.03, zc), (w - 0.03, zc + 0.16), (0.0, zc + 0.26), (-w + 0.03, zc + 0.16)], a, b, m, "cover")
        for q in (1, 2):                                       # ribs across the sheet
            x = a + (b - a) * q / 3
            prism("x", [(-w + 0.1, zc + 0.1), (w - 0.1, zc + 0.1), (w - 0.1, zc + 0.2), (0.0, zc + 0.305), (-w + 0.1, zc + 0.2)],
                  x - 0.05, x + 0.05, mat("#6e7268", 0.7, tex="flat"), "rib")
        box(b - 0.02, -w + 0.05, zc - 0.05, b + 0.12, w - 0.05, zc + 0.14, mat("#4c4038", 0.8, tex="flat"))     # the joint, dark and rusty


def deck_crane(x, z, reach):
    """A slewing deck crane on its pedestal: machinery house with the driver's window, lattice jib laid forward, hook."""
    oc = mat("#c89a30", 0.6)
    acyl("z", (x, 0), z, z + 1.35, 0.32, mat("#b4b4aa", 0.6), n=12)
    acyl("z", (x, 0), z + 1.35, z + 1.5, 0.5, dark("#3a3a38"), n=12)
    prism("y", [(x - 0.75, z + 1.5), (x + 0.55, z + 1.5), (x + 0.55, z + 2.0), (x + 0.3, z + 2.6), (x - 0.75, z + 2.6)], -0.5, 0.5, oc, "cab")
    prism("y", [(x + 0.57, z + 2.02), (x + 0.6, z + 2.02), (x + 0.36, z + 2.55), (x + 0.33, z + 2.55)], -0.38, 0.38, m_glass(), "screen")
    for s in (1, -1):
        sbox(x - 0.1, x + 0.3, s, 0.5, 0.52, z + 2.05, z + 2.45, m_glass())
    box(x - 0.85, -0.36, z + 1.55, x - 0.75, 0.36, z + 2.2, dark("#4a4a46"))
    # the jib: two chords each side with lacing, held by the topping lift
    xa, za, xb, zb = x + 0.5, z + 1.75, x + reach, z + 2.9
    P = lambda t, y, up: (xa + (xb - xa) * t, y * (1 - 0.6 * t), za + (zb - za) * t + up * (1 - 0.7 * t))
    for y in (-0.3, 0.3):
        kit.rod(*P(0, y, 0), *P(1, y, 0), 0.06, oc)
        kit.rod(*P(0, y, 0.3), *P(1, y, 0.3), 0.045, oc)
        for k in range(8):
            kit.rod(*P(k / 8, y, 0.3 * (k % 2)), *P((k + 1) / 8, y, 0.3 * (1 - k % 2)), 0.03, oc)
    kit.rod(x - 0.2, 0, z + 3.15, xb - 0.1, 0, zb + 0.08, 0.022, dark("#202020"))
    kit.rod(x - 0.45, 0, z + 2.6, x - 0.2, 0, z + 3.2, 0.05, oc)
    kit.rod(xb, 0, zb, xb, 0, zb - 1.1, 0.022, dark("#202020"))
    box(xb - 0.1, -0.08, zb - 1.35, xb + 0.1, 0.08, zb - 1.05, dark("#2a2a28"))


def cargo():
    L, b, fh, sh = 28.0, 2.9, 1.5, 0.6
    plan = hull(L, b, fh, sheer=sh, counter=1.0, cc_band=(0.74, 0.14))
    anchor(12.3, 1.3, fh - 0.45)
    hatch(-6.5, -0.75, b - 0.6, fh, 4)
    hatch(0.95, 6.2, b - 0.6, fh, 4)
    hatch(6.9, 10.6, 1.65, fh, 3)
    deck_crane(0.1, fh, 5.0)
    for x, s in ((6.55, 1), (6.55, -1), (-6.85, 1), (-6.85, -1)):                      # mushroom ventilators between the hatches
        acyl("z", (x, s * 1.3), fh, fh + 0.75, 0.12, mat("#b4b4aa", 0.6), n=8)
        acyl("z", (x, s * 1.3), fh + 0.72, fh + 0.88, 0.24, mat("#b4b4aa", 0.6), n=10, r1=0.14)
    rail_outline(plan, L, fh, sh, x_max=11.0)
    bulwark(plan, L, fh, sh, 11.0)
    top = house(-11.8, -7.2, b - 0.45, fh, 0.95, decks=2)
    bridge_top(-11.55, -7.25, b - 0.5, top, r=0.6)
    stern_deck(-14.0, b, fh, -11.8)
    aft_text("ВОЛГО-ДОН", -14.02, fh - 1.08, 0.45, 2.1, mat("#d8d6ce", 0.6, tex="flat"), fh, 1.0)
    forecastle(11.2, 13.0, fh, sh, L)


def saloon(xf, xr, b, z0, h, rf, rr, z_glass, pitch, col=WHITE, n=5):
    """A deckhouse with a round front: white walls, one long band of windows (z_glass: from .. to, above z0) with
    posts every pitch metres, following the round corners too."""
    w = mat(col, 0.6)
    vparts.loft([(z0, xf, xr, b, rf, rr), (z0 + h, xf - 0.06, xr, b - 0.03, rf, rr)], [w, w], n)
    ga, gb = z_glass
    ring = vparts.rrect(xf + 0.0, xr - 0.03, b + 0.01, rf, rr, n)
    m = len(ring)
    # the glass: one pane per stretch between posts, so that each catches the light in its own way
    run, posts = 0.0, []
    for i in range(m):
        (x0, y0), (x1, y1) = ring[i], ring[(i + 1) % m]
        d = math.hypot(x1 - x0, y1 - y0)
        if d < 1e-4:
            continue
        k = max(1, round(d / pitch))
        for j in range(k):
            p = [(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t) for t in (j / k, (j + 1) / k)]
            kit.mesh([(*p[0], z0 + ga), (*p[1], z0 + ga), (*p[1], z0 + gb), (*p[0], z0 + gb)], [(0, 1, 2, 3)], m_glass(), "glass")
            posts.append(p[0])
    for x, y in posts:
        box(x - 0.07, y - 0.07, z0 + ga, x + 0.07, y + 0.07, z0 + gb, w)


def lifebuoy(x, s, y, z):
    """A red and white ring on the railing."""
    acyl("y", (x, z), s * y - 0.03, s * y + 0.03, 0.27, mat("#c03020", 0.6, tex="flat"), n=12)
    acyl("y", (x, z), s * (y + 0.01) - 0.035, s * (y + 0.01) + 0.035, 0.13, mat("#e4e2da", 0.6, tex="flat"), n=10)


def bench(x, y0, y1, z):
    """A slatted deck bench across the ship, with its back."""
    wd = mat("#8a6238", 0.8, tex="wood")
    box(x - 0.2, y0, z + 0.3, x + 0.2, y1, z + 0.36, wd)
    box(x - 0.24, y0, z + 0.4, x - 0.18, y1, z + 0.72, wd)
    for y in (y0 + 0.1, y1 - 0.1):
        box(x - 0.2, y - 0.04, z, x + 0.2, y + 0.04, z + 0.3, dark("#3a3a38"))


def river():
    """River passenger boat (OM / Moskvich family): white, a long saloon with a round glazed front, above it the
    promenade deck with benches under an awning, the wheelhouse forward and a raked funnel."""
    L, b, fh, sh = 17.6, 2.2, 1.05, 0.6
    plank, roof = "#94764e", mat("#a8aaa4", 0.7)
    plan = hull(L, b, fh, col="#dcdad2", bow=0.32, stern=0.12, sheer=sh, cc_band=(0.62, 0.16), deck=plank)
    anchor(7.0, 1.0, fh - 0.3)
    # main deck: the saloon; its roof is the promenade, planked, running out to the ship's side
    saloon(5.0, -5.6, b - 0.32, fh, 1.45, 1.5, 0.35, (0.5, 1.15), 1.05)
    zp = fh + 1.45
    vparts.loft([(zp, 5.15, -5.9, b - 0.12, 1.5, 0.4), (zp + 0.12, 5.15, -5.9, b - 0.12, 1.5, 0.4)], [mat(WHITE, 0.6), mat(plank, 0.8, tex="plain")], 5)
    zp += 0.12
    vparts.loft([(zp - 0.17, 5.18, -5.93, b - 0.09, 1.5, 0.4), (zp - 0.02, 5.18, -5.93, b - 0.09, 1.5, 0.4)], [paint(), paint()], 5)
    box(-5.63, -0.35, fh, -5.6, 0.35, fh + 1.2, mat("#7a5a38", 0.7))                 # aft door
    # wheelhouse with raked windows all round, on it the searchlight, horn and mast
    w = mat(WHITE, 0.6)
    vparts.loft([(zp, 3.7, 1.5, 1.2, 0.5, 0.2), (zp + 0.62, 3.7, 1.5, 1.2, 0.5, 0.2), (zp + 1.22, 3.98, 1.45, 1.28, 0.5, 0.2)],
                [w, m_glass(1), w], 4)
    for y in (-0.62, 0.0, 0.62):
        kit.rod(3.72, y, zp + 0.62, 4.0, y * 1.05, zp + 1.22, 0.045, w)
    for s in (1, -1):
        for x in (1.62, 2.4, 3.15):
            kit.rod(x, s * 1.21, zp + 0.62, x + 0.02, s * 1.29, zp + 1.22, 0.05, w)
    vparts.loft([(zp + 1.22, 4.15, 1.2, 1.42, 0.5, 0.3), (zp + 1.34, 4.1, 1.25, 1.36, 0.5, 0.3)], [w, roof], 4)
    acyl("x", (0.55, zp + 1.52), 3.2, 3.55, 0.14, mat("#d8d6ce", 0.4), n=10)
    pole_mast(2.2, zp + 1.34, 1.5, yard=0.4)
    # funnel behind the wheelhouse: oval, raked, the line's colour with a black top
    def oval(x0, z0, x1, z1, r0, m):
        n = 14
        v = [(x + rr * 1.35 * math.cos(2 * math.pi * i / n), rr * 0.8 * math.sin(2 * math.pi * i / n), z)
             for x, z, rr in ((x0, z0, r0), (x1, z1, r0 * 0.94)) for i in range(n)]
        kit.mesh(v, [tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], m, "funnel")
    oval(0.45, zp, 0.34, zp + 0.45, 0.5, w)
    oval(0.34, zp + 0.45, 0.16, zp + 1.15, 0.5, paint())
    oval(0.16, zp + 1.15, 0.08, zp + 1.45, 0.48, dark("#181818"))
    # awning over the after half: grey canvas over bent hoops, sagging between them, open at the sides
    hoops = [-5.3, -4.1, -2.9, -1.7, -0.6]
    v, f = [], []
    xs = []
    for a, c in zip(hoops, hoops[1:]):
        xs += [(a, 0.0), (a * 0.5 + c * 0.5, -0.07)]
    xs.append((hoops[-1], 0.0))
    ys = [(-1.75, 1.22), (-1.55, 1.42), (-0.8, 1.58), (0.0, 1.63), (0.8, 1.58), (1.55, 1.42), (1.75, 1.22)]
    for x, dz in xs:
        v += [(x, y, zp + h + dz) for y, h in ys]
    k = len(ys)
    for i in range(len(xs) - 1):
        f += [(i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j) for j in range(k - 1)]
    kit.mesh(v, f, mat("#b9b6a6", 0.9), "awning")
    grey = mat("#c8c8c0", 0.5, tex="flat")
    for x in hoops:
        for s in (1, -1):
            kit.rod(x, s * 1.75, zp, x, s * 1.75, zp + 1.24, 0.04, grey)
    for x in (-4.9, -3.9, -2.9, -1.9):
        bench(x, -1.25, -0.3, zp)
        bench(x, 0.3, 1.25, zp)
    deck_rail(-5.75, -b + 0.22, 1.2, b - 0.22, zp, h=0.62, skip="f")
    for s in (1, -1):
        lifebuoy(-0.1, s, b - 0.2, zp + 0.36)
        lifebuoy(-4.7, s, b - 0.2, zp + 0.36)
        kit.rod(1.2, s * (b - 0.22), zp + 0.62, 4.0, s * (b - 0.55), zp + 0.62, 0.035, grey)
    # foredeck and the after mooring deck
    rail_outline(plan, L, fh, sh, x_max=6.4)
    bulwark(plan, L, fh, sh, 6.4, h=0.35, col="#dcdad2")
    z = fh + sheer_z(6.2, L, sh)
    box(5.9, -0.4, z - 0.2, 6.4, 0.4, z + 0.22, mat("#5a6a5a", 0.6, 0.3))
    acyl("y", (6.15, z + 0.26), -0.55, 0.55, 0.14, dark("#2a2a28"), n=10)
    for s in (1, -1):
        acyl("z", (-7.9, s * 1.1), fh, fh + 0.32, 0.11, dark("#2a2a28"), n=8)
        bench(-6.7, s * 0.95 - 0.55, s * 0.95 + 0.55, fh)
    kit.rod(-8.5, 0, fh, -8.8, 0, fh + 1.5, 0.04, grey)                              # ensign
    box(-8.7, -0.02, fh + 0.95, -8.0, 0.02, fh + 1.45, mat("#b02818", 0.7, tex="flat"))


# the Raketa's cabin: half widths and heights over the deck, from the sill to the middle of the roof
CAB = [(1.0, 0.0), (1.0, 0.12), (0.93, 0.62), (0.76, 0.84), (0.42, 1.0), (0.0, 1.05)]


def raketa():
    """Raketa hydrofoil (1957): a long low arrow of a hull on its foils; a glazed cabin that starts as a teardrop on the
    foredeck, windows round into the roof, the wheelhouse as a blister on top, engine deck with grilles aft."""
    L, b, lift, dk = 19.0, 2.05, 0.5, 1.15
    wht, alu = mat("#dcdad4", 0.5), mat("#b2b8bb", 0.45, 0.3, tex="metal")
    # foils: a broad arched wing under the bow, one under the stern, on raked struts
    for x, w in ((5.2, 2.3), (-6.2, 2.0)):
        for s in (1, -1):
            kit.rod(x + 0.5, s * (w - 0.35), lift + 0.35, x, s * (w - 0.1), 0.04, 0.1, dark("#3c4042"))
            kit.rod(x - 0.5, s * (w - 0.5), lift + 0.3, x - 0.3, s * (w - 0.2), 0.04, 0.07, dark("#3c4042"))
        box(x - 0.45, -w, 0.04, x + 0.25, w, 0.12, dark("#3c4042"))
    before = set(bpy.data.objects)
    plan = hull(L, b, dk, bow=0.46, stern=0.1, col="#d4d2ca", sheer=0.45, cc_band=(0.66, 0.22), deck="#a4a8a6", lap=False)
    for o in bpy.data.objects:
        if o not in before and o.type == "MESH":
            o.matrix_world = Matrix.Translation((0, 0, lift)) @ o.matrix_world
    z = lift + dk
    # the cabin: width and height along the ship; a gap amidships is the open boarding platform
    W = 1.72
    def size(x):
        if x > 2.6:                                      # the nose tapers to a point
            t = min(1.0, (x - 2.6) / 4.1)
            return math.cos(t * math.pi / 2) ** 0.75, math.cos(t * math.pi / 2) ** 0.6
        if x < -5.6:
            t = min(1.0, (-5.6 - x) / 1.4)
            return 1 - 0.18 * t * t, 1 - 0.55 * t * t
        return 1.0, 1.0
    def at(x, j, out=0.0):
        w, h = size(x)
        i = min(len(CAB) - 2, int(j)); t = j - i
        y = CAB[i][0] + (CAB[i + 1][0] - CAB[i][0]) * t
        zz = CAB[i][1] + (CAB[i + 1][1] - CAB[i][1]) * t
        return (x + (out if x > 3.2 else 0), W * w * y + out * (y > 0.1), z + sheer_z(x, L, 0.45) * 0.6 + 1.28 * h * zz + out * 0.8)
    def strip(xs, j0, j1, m, out, name):
        for s in (1, -1):
            v = []
            js = [j0] + [j for j in range(len(CAB)) if j0 < j < j1] + [j1]
            for x in xs:
                v += [(p[0], s * p[1], p[2]) for p in (at(x, j, out) for j in js)]
            k = len(js)
            f = []
            for i in range(len(xs) - 1):
                for q in range(k - 1):
                    a, c = i * k + q, (i + 1) * k + q
                    f.append((a, c, c + 1, a + 1) if s > 0 else (a, a + 1, c + 1, c))
            o = kit.mesh(v, f, m, name)
            for p in o.data.polygons:
                p.use_smooth = name == "roof"
    span = lambda a, c, n: [a + (c - a) * i / n for i in range(n + 1)]
    for a, c, n in ((-7.0, -1.9, 12), (-0.7, 6.68, 22)):
        strip(span(a, c, n), 0, 2.15, wht, 0.0, "wall")
        strip(span(a, c, n), 2.15, 5, alu, 0.0, "roof")
        for x in (a, c):                                 # the bulkheads at the platform and aft
            w = [at(x, j) for j in range(len(CAB))]
            v = [(p[0], p[1], p[2]) for p in w] + [(p[0], -p[1], p[2]) for p in reversed(w[:-1])]
            if w[0][1] > 0.1:
                kit.mesh(v, [tuple(range(len(v)))], wht, "bulkhead")
                box(x - 0.03, -0.3, z, x + 0.03, 0.3, z + 0.85, mat("#5a6468", 0.6))
    # windows: tall side panes, over them the small ones that curve into the roof
    for a, c, n in ((-6.7, -2.1, 5), (-0.5, 2.7, 3), (2.75, 5.6, 4)):
        p = (c - a) / n
        for i in range(n):
            xs = span(a + i * p + 0.07, a + (i + 1) * p - 0.07, 3)
            strip(xs, 1.12, 1.98, m_glass(), 0.025, "pane")
            strip(xs, 2.3, 3.2, mat("#46586a", 0.4, tex="flat"), 0.02, "skylight")
    # boarding platform: a rail with buoys each side, a canopy over it
    box(-2.0, -1.2, z + 1.26, -0.6, 1.2, z + 1.34, alu)
    grey = mat("#c8c8c0", 0.5, tex="flat")
    for s in (1, -1):
        for zz in (0.35, 0.7):
            kit.rod(-1.9, s * 1.68, z + zz, -0.7, s * 1.68, z + zz, 0.035, grey)
        lifebuoy(-1.3, s, 1.7, z + 0.42)
    # the wheelhouse: a low blister with a raked wrap-round screen
    zr = z + 1.2
    vparts.loft([(zr, 3.05, -0.1, 0.98, 0.7, 0.3), (zr + 0.2, 2.95, -0.1, 0.96, 0.7, 0.3), (zr + 0.62, 2.35, 0.0, 0.84, 0.6, 0.3),
                 (zr + 0.72, 2.1, 0.1, 0.74, 0.5, 0.3)], [wht, m_glass(0), alu, alu], 4)
    for y in (-0.42, 0.42):
        kit.rod(2.98, y, zr + 0.2, 2.37, y * 0.9, zr + 0.63, 0.035, wht)
    for s in (1, -1):
        for x in (0.55, 1.45):
            kit.rod(x, s * 0.97, zr + 0.2, x, s * 0.85, zr + 0.63, 0.04, wht)
    pole_mast(0.7, zr + 0.7, 1.15, yard=0.35)
    acyl("x", (0.0, zr + 0.83), 1.7, 1.95, 0.11, mat("#d8d6ce", 0.4), n=8)
    # engine deck aft: casing with grilles, twin exhausts, rail and ensign
    vparts.loft([(z, -7.0, -8.4, 1.2, 0.2, 0.4), (z + 0.35, -7.0, -8.3, 1.1, 0.2, 0.4)], [wht, mat("#84898a", 0.7)], 3)
    for k in range(4):
        box(-7.3 - k * 0.24, -0.75, z + 0.35, -7.2 - k * 0.24, 0.75, z + 0.39, dark("#2c2e2e"))
    for s in (1, -1):
        acyl("x", (s * 1.45, z + 0.22), -8.3, -7.1, 0.12, dark("#34302c"), n=8)
    kit.rod(-9.1, 0, z, -9.4, 0, z + 1.2, 0.035, grey)
    box(-9.3, -0.02, z + 0.72, -8.7, 0.02, z + 1.14, mat("#b02818", 0.7, tex="flat"))
    # foredeck: rail round the bow, mooring bitts
    for s in (1, -1):
        acyl("z", (7.4, s * 0.35), z + 0.1, z + 0.5, 0.08, dark("#2a2a28"), n=8)
    spray((5.0, 2.35), 3.2)
    spray((-6.4, 2.05), 2.6)


def spray(at, length):
    """The water a foil throws up: two flat ragged tongues trailing aft from the struts, and the disturbed water between."""
    x0, y0 = at
    fm, thin = mat("#c4d0d6", 0.5, tex="flat"), mat("#7d93a4", 0.5, tex="flat")
    for s in (1, -1):
        for m, y, w, l, h in ((thin, y0 + 0.02, 0.34, 1.0, 0.02), (fm, y0, 0.2, 0.72, 0.05)):
            n = 12
            v, f = [], []
            for i in range(n + 1):
                t = i / n
                ww = w * (0.25 + 1.6 * t) * (1 - t) ** 0.55 + 0.03 * math.sin(5.1 * i + s)
                c = y + 0.35 * t + 0.05 * math.sin(2.3 * i + s)
                x = x0 + 0.3 - length * l * t
                v += [(x, s * (c - max(ww, 0.02)), h), (x, s * (c + max(ww, 0.02)), h)]
            for i in range(n):
                a = 2 * i
                f.append((a, a + 1, a + 3, a + 2) if s > 0 else (a, a + 2, a + 3, a + 1))
            kit.mesh(v, f, m, "spray")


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
