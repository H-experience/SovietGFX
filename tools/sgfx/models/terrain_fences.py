"""Field boundaries (sprites 4090-4125): six kinds x six pieces.

Piece 0/2/4: along the tile's SW edge (W corner -> S corner), the W end level / one step higher /
one step lower than the S end. Piece 1/3/5: along the SE edge (S corner -> E corner), the E end
level / higher / lower. The origin is the tile's north corner at the S corner's height
(clear_cmd.cpp DrawClearLandFence), so these run along x = 16 or y = 16 at a small inset.
OpenTTD's fence types 1..6 (clear_cmd.cpp; farms pick 1, 3, 4, 5, 6 at random, 3 is also every
field's edge next to non-field land and the only one in sub-arctic / sub-tropic):
  1 hedge       a birch shelter belt (лесополоса): young birches, a poplar, scrub underneath
  2 hedge_gate  the same belt with a gap and a pipe gate
  3 wire        concrete posts and sagging wire
  4 dryhedge    a low grassed earth bank (вал) with a shallow ditch on the field side
  5 lilac       a poplar shelter belt with elm and wild-rose scrub (green-brown, not flowering)
  6 wall        Soviet prefab concrete fence panels
Kolkhoz fields were open: belts, banks and wire, concrete only round the farm yards.
"""
import math, random
from kit import mat, box, limb, rod, mesh

STEP = 8 / (64 / math.sqrt(2) / 16 * math.cos(math.radians(30)))    # one height step in metres
IN = 0.6                                                              # inset from the tile edge


def _line(piece):
    """Start and end points (x, y, z) of the boundary."""
    dz = {0: 0, 2: STEP, 4: -STEP, 1: 0, 3: STEP, 5: -STEP}[piece]
    if piece % 2 == 0:                       # SW edge: W corner (16, 0) -> S corner (16, 16)
        return (16 - IN, 0.3, dz), (16 - IN, 15.7, 0.0)
    return (15.7, 16 - IN, 0.0), (0.3, 16 - IN, dz)       # SE edge: S -> E


def build(kind="hedge", piece=0, seed=1):
    rnd = random.Random(seed * 7 + piece)
    (x0, y0, z0), (x1, y1, z1) = _line(piece)
    L = math.hypot(x1 - x0, y1 - y0)

    def at(t, h=0.0):
        return x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z0 + (z1 - z0) * t + h

    if kind in ("hedge", "hedge_gate", "lilac"):
        _belt(kind, piece, rnd, at, L)
        return
    if kind == "dryhedge":
        _bank(piece, rnd, at, L)
        return
    if kind == "wire":                       # concrete posts, sagging wire
        post = mat("#8a8882", tex="panel")
        wire = mat("#4c4a46", rough=0.5, metal=0.7)
        n = int(L / 2.6)
        pts = []
        for i in range(n + 1):
            t = i / n
            x, y, z = at(t)
            lean = rnd.uniform(-0.12, 0.12)
            box(x - 0.1, y - 0.1, z - 0.2, x + 0.1, y + 0.1, z + 1.3, post)
            pts.append((x + lean, y, z))
        for h in (0.5, 0.95):
            for (a, b) in zip(pts, pts[1:]):
                mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2 + h - 0.08)
                rod(a[0], a[1], a[2] + h, *mid, 0.025, wire)
                rod(*mid, b[0], b[1], b[2] + h, 0.025, wire)
        # weeds along the fence line
        _weeds(rnd, at, L * 3.5, lambda: (0.0, 0.0, 0.0), 0.6)
        return
    # wall: Soviet prefab concrete fence panels (the diamond-pattern PO-2 kind), weathered
    panel = mat("#8c8a84", tex="panel")
    n = max(1, int(L / 4.0))
    for i in range(n):
        ta, tb = i / n, (i + 1) / n
        xa, ya, za = at(ta)
        xb, yb, zb = at(tb)
        zlo = min(za, zb)
        if piece % 2 == 0:
            box(xa - 0.08, min(ya, yb) + 0.05, zlo - 0.3, xa + 0.08, max(ya, yb) - 0.05, max(za, zb) + 1.8, panel)
            for k in range(3):
                yc = ya + (yb - ya) * (k + 0.5) / 3
                zc = za + (zb - za) * (k + 0.5) / 3
                box(xa + 0.08, yc - 0.35, zc + 0.7, xa + 0.11, yc + 0.35, zc + 1.2, mat("#7c7a74", tex="flat"))
        else:
            box(min(xa, xb) + 0.05, ya - 0.08, zlo - 0.3, max(xa, xb) - 0.05, ya + 0.08, max(za, zb) + 1.8, panel)
            for k in range(3):
                xc = xa + (xb - xa) * (k + 0.5) / 3
                zc = za + (zb - za) * (k + 0.5) / 3
                box(xc - 0.35, ya + 0.08, zc + 0.7, xc + 0.35, ya + 0.11, zc + 1.2, mat("#7c7a74", tex="flat"))




WEEDS = ("#5a7424", "#6c7428", "#4c6620", "#8a7c3c")     # final albedo (terrain_trees.leafmat)


def _weeds(rnd, at, n, off, h):
    """Tufts of tall grass and weeds: a few upright blade cards each (smooth ellipsoids read as pills)."""
    from models.terrain_trees import Leaves, leafmats
    from mathutils import Vector
    ms = leafmats(WEEDS)
    lv = Leaves()
    for _ in range(int(n)):
        x, y, z = at(rnd.random())
        ox, oy, oz = off()
        m = rnd.choice(ms)
        for _k in range(4):
            hh = h * rnd.uniform(0.6, 1.2)
            p = (x + ox + rnd.uniform(-0.12, 0.12), y + oy + rnd.uniform(-0.12, 0.12), z + oz + hh * 0.5)
            nrm = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0.15)).normalized()
            lv.card(m, p, nrm, hh, rnd, stretch=1.0, along=(rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3), 1),
                    thin=0.35)
    lv.flush()


def _perp(piece):
    """Unit vector across the boundary towards the tile's inside."""
    return (-1.0, 0.0) if piece % 2 == 0 else (0.0, -1.0)


def _belt(kind, piece, rnd, at, L):
    from models import treeplace
    px, py = _perp(piece)
    gate = kind == "hedge_gate"
    # trees: a staggered double row, birch (hedge) or poplar (lilac) with a few of the other
    main, other = ("birch", "poplar") if kind != "lilac" else ("poplar", "birch")
    n = 6
    for i in range(n):
        t = (i + 0.2 + 0.6 * rnd.random()) / n
        if gate and 0.36 < t < 0.64:
            continue
        x, y, z = at(t)
        off = rnd.uniform(0.0, 0.6) + (0.5 if i % 2 else 0.0)
        sp = other if rnd.random() < 0.2 else main
        h = rnd.uniform(4.2, 5.6) if sp == "poplar" else rnd.uniform(3.4, 4.6)
        for o in treeplace.place(x + px * off, y + py * off, sp, h=h, stage=rnd.choice((2, 3)),
                                 seed=rnd.randrange(1000)):
            o.location.z += z
    # undergrowth: low scrub along the whole line (elm suckers, wild rose, dog-wood): leaf-card bushes
    # like the trees above them (smooth balls read as a row of green bubbles at 4x)
    from models.terrain_trees import Leaves
    lv = Leaves()
    n = int(L * 1.3)
    for i in range(n):
        t = (i + rnd.random()) / n
        if gate and 0.4 < t < 0.6:
            continue
        x, y, z = at(t)
        off = rnd.uniform(-0.1, 0.8)
        treeplace.shrub(x + px * off, y + py * off, z, rnd.uniform(0.6, 0.95), seed=rnd.randrange(1000),
                        h=rnd.uniform(0.8, 1.3), dry=0.15, leaves=lv)
    lv.flush()
    if gate:                                 # a sagging field gate of steel pipe
        m = mat("#5c5a54", rough=0.5, metal=0.6)
        for t in (0.43, 0.57):
            x, y, z = at(t)
            limb((x, y, z), (x, y, z + 1.4), 0.07, 0.07, m, n=6)
        for hh in (0.5, 1.2):
            rod(*at(0.43, hh), *at(0.57, hh - 0.1), 0.04, m)
        rod(*at(0.43, 0.5), *at(0.57, 1.1), 0.03, m)


def _bank(piece, rnd, at, L):
    """A low earth bank along the boundary, grassed over, with a wet ditch on the field side."""
    px, py = _perp(piece)
    # cross-sections: offset towards the inside (m) and height (m)
    bank = ((-0.3, 0.0), (0.0, 0.3), (0.35, 0.62), (0.75, 0.66), (1.1, 0.36), (1.4, 0.05))
    ditch = ((1.3, 0.03), (1.6, -0.1), (1.95, -0.14), (2.3, 0.02))
    n = 24
    for prof, colr, name in ((bank, "#4c6424", "bank"), (ditch, "#4a4632", "ditch")):
        verts, faces = [], []
        for i in range(n + 1):
            t = -0.02 + 1.04 * i / n             # a little past the ends: banks of neighbouring tiles meet
            x, y, z = at(t)
            w = 1 + 0.06 * math.sin(i * 1.7 + piece)
            for o, hgt in prof:
                verts.append((x + px * o * w, y + py * o * w, z + hgt * (1 + 0.15 * math.sin(i * 2.3))))
        k = len(prof)
        for i in range(n):
            for j in range(k - 1):
                a = i * k + j
                faces.append((a, a + 1, a + k + 1, a + k))
        ob = mesh(verts, faces, mat(colr, tex="roof"), name)
        for poly in ob.data.polygons:
            poly.use_smooth = True
    # tall weeds and dry grass along the crest, a willow or elder bush or two
    _weeds(rnd, at, L * 9, lambda: (px * rnd.uniform(0.1, 1.0), py * rnd.uniform(0.1, 1.0), 0.6), 0.5)
    from models import treeplace
    for _ in range(rnd.choice((1, 2))):                  # a willow or elder bush on the crest
        x, y, z = at(rnd.uniform(0.15, 0.85))
        treeplace.shrub(x + px * 0.5, y + py * 0.5, z + 0.55, 1.3, seed=rnd.randrange(1000), h=1.6)
