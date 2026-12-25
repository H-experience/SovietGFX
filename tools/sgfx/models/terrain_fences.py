"""Field boundaries (sprites 4090-4125, and climate copies of 4102-4107): six kinds x six pieces.

Piece 0/2/4: along the tile's SW edge (W corner -> S corner), the W end level / one step higher /
one step lower than the S end. Piece 1/3/5: along the SE edge (S corner -> E corner), the E end
level / higher / lower. The origin is the tile's north corner at the S corner's height
(clear_cmd.cpp DrawClearLandFence), so these run along x = 16 or y = 16 at a small inset. The game uses the same
pieces for the NE and NW edges, one tile further on: there they stand at the edge of the neighbour's tile.
OpenTTD's fence types 1..6 (clear_cmd.cpp; farms pick 1, 3, 4, 5, 6 at random, 3 is also every
field's edge next to non-field land and the only one in sub-arctic / sub-tropic):
  1 hedge       a birch shelter belt (лесополоса): young birches over a closed thicket of hazel and willow
  2 hedge_gate  the same belt with a cart track through it and a pole gate
  3 wire        concrete posts and wire in uncut grass, a few bushes
    wire_north  (sub-arctic) a fence of larch poles, dwarf birch and sedge
    wire_south  (sub-tropic) an irrigation ditch (арык) with pollarded mulberries, tamarisk and reeds
  4 dryhedge    a thicket on an old balk: dog rose, sallow and elder, no trees
  5 lilac       a row of young poplars over low scrub
  6 wall        a cattle fence of split poles (жерди) with nettles and raspberries. (Up to 1.4 concrete panels: those
                belong round the farm yard, and drew hard grey frames round one field in five.)

Where they may stand. When a field grows the game redraws exactly the 64 pixel columns of its tile, and the row of a
hedge is seen half a tile wide on screen. A piece must therefore stay in its own 32 columns: y - x in SIDE. Bushes that leant
out were cut off until the next full redraw (134 pixels of flicker at one corner, 1.4). The line itself is shifted by the same
bit, so that neighbouring pieces still meet; whole plants slide inwards (treeplace.keep_in_tile), and the grass is cut
by palettize.EDGE_CUT where the next piece goes on.
"""
import math, random
from kit import mat, box, limb, rod, mesh

STEP = 8 / (64 / math.sqrt(2) / 16 * math.cos(math.radians(30)))    # one height step in metres
IN = 0.6                                                              # inset from the tile edge
SIDE = ((-16.45, -0.55), (-0.45, 15.45))                              # y - x of the SW and the SE pieces (metres; 2 pixels each at 1x)

# bushes, grown like the landscape's trees (wood_trees.py: H and R in metres before its SCALE)
_B = dict(z0=0.03, prof=((0, 0.7), (0.3, 1), (0.65, 0.9), (1, 0.35)), stems=5, fork=0.4, lean=0.45, gap=0.06, edge=0.75, feat=0.55,
          asym=0.3, squash=1.1, tr=0.8, goals=150, bark=("#5c5044", "#4c4238"))
BUSHES = {
    "hazel": dict(_B, H=2.6, R=1.55, card=0.27, cols=("#4c6a20", "#587626", "#42601c")),
    "sallow": dict(_B, H=2.9, R=1.6, card=0.25, stretch=1.5, thin=0.7, cols=("#6a8238", "#768c42", "#5e7630")),
    "briar": dict(_B, H=1.7, R=1.5, card=0.22, gap=0.12, cols=("#5c6c26", "#6a742c", "#50601f")),
    "elder": dict(_B, H=3.3, R=1.7, card=0.3, bloom="#b4ae90", cols=("#40601e", "#4c6c26", "#385619")),
    "raspberry": dict(_B, H=1.35, R=1.2, card=0.24, cols=("#62782c", "#707e34", "#566c26")),
    "dwarf_birch": dict(_B, H=1.25, R=1.25, card=0.2, gap=0.14, cols=("#6c6a2c", "#7c6430", "#5a6628")),
    "arctic_willow": dict(_B, H=1.9, R=1.4, card=0.22, stretch=1.5, thin=0.7, gap=0.12, cols=("#6c7c48", "#788654", "#5e6e3e")),
}


LIFT = 1.3          # low plants in a closed row stand in each other's shade: lighter leaves, so that a hedge is as light as the trees beside it

LIFT_OF = {"birch": 1.08, "aspen": 1.1, "poplar": 1.22, "mulberry": 0.95, "tamarisk": 1.0, "oleaster": 0.9, "dwarf_birch": 1.12, "arctic_willow": 1.0}


def _light(cols, k=LIFT):
    return tuple("#%02x%02x%02x" % tuple(min(255, int(int(c[i:i + 2], 16) * k)) for i in (1, 3, 5)) for c in cols)


def _line(piece):
    """Start and end points (x, y, z) of the boundary."""
    dz = {0: 0, 2: STEP, 4: -STEP, 1: 0, 3: STEP, 5: -STEP}[piece]
    e, (lo, hi) = 16 - IN, SIDE[piece % 2]
    z = lambda along: dz * (1 - along / 16)          # 0 at the S corner
    if piece % 2 == 0:                               # SW edge: W corner (16, 0) -> S corner (16, 16)
        return (e, e + lo, z(e + lo)), (e, e + hi, z(e + hi))
    return (e - lo, e, z(e - lo)), (e - hi, e, z(e - hi))       # SE edge: S -> E


def build(kind="hedge", piece=0, seed=1):
    import bpy
    from models import treeplace
    rnd = random.Random(seed * 7 + piece)
    (x0, y0, z0), (x1, y1, z1) = _line(piece)
    px, py = (-1.0, 0.0) if piece % 2 == 0 else (0.0, -1.0)          # across the boundary, towards the inside of the tile

    def at(t, h=0.0, off=0.0):
        return x0 + (x1 - x0) * t + px * off, y0 + (y1 - y0) * t + py * off, z0 + (z1 - z0) * t + h
    before = set(bpy.data.objects)
    KINDS[kind](rnd, at)
    new = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    treeplace.keep_in_tile(new, *SIDE[piece % 2])


# ------------------------------------------------------------------ plants

def plant(rnd, at, t, species, h, off=0.0, stage=2):
    """A tree or bush of the landscape's kind, h metres high, at t (0..1) along the line."""
    import bpy
    from mathutils import Matrix, Vector
    from models import treeplace, wood_trees
    for k, v in BUSHES.items():
        wood_trees.TREES.setdefault(k, v)
    before = set(bpy.data.objects)
    own = wood_trees.TREES[species]
    wood_trees.TREES[species] = dict(own, cols=_light(("#6a8a24", "#789632", "#5e7c1e") if species == "mulberry" else own["cols"], LIFT_OF.get(species, LIFT)))
    wood_trees.build(species, stage=3 if species in BUSHES else stage, seed=rnd.randrange(1000))
    wood_trees.TREES[species] = own
    new = [o for o in bpy.data.objects if o not in before]
    top = max((o.matrix_world @ Vector(c)).z for o in new for c in o.bound_box)
    m = Matrix.Translation(at(t, -0.05, off)) @ Matrix.Rotation(rnd.uniform(0, 6.28), 4, "Z") @ Matrix.Scale(h / top, 4)
    for o in new:
        o.matrix_world = m @ o.matrix_world
    treeplace._tag(new)


def thicket(rnd, at, mix, h, gap=1.35, skip=None, wide=0.5):
    """Bushes grown into each other along the whole line: a closed foot, an uneven top. mix: species, the more often named
    the more of it; they stand in groups. h: (low, high) metres. skip: (t0, t1) left open."""
    n = max(3, round(15.9 / gap))
    sp = rnd.choice(mix)
    wave = rnd.uniform(0, 6.28)
    for i in range(n):
        t = (i + 0.5 + rnd.uniform(-0.22, 0.22)) / n
        if skip and skip[0] < t < skip[1]:
            continue
        if rnd.random() < 0.45:
            sp = rnd.choice(mix)
        u = 0.5 + 0.35 * math.sin(wave + 9.5 * t) + rnd.uniform(-0.25, 0.25)              # the top rises and falls in groups
        plant(rnd, at, t, sp, h[0] + (h[1] - h[0]) * min(1, max(0, u)), rnd.uniform(-0.3, 1.0) * wide)


GRASS = ("#5a7424", "#66742a", "#4c6620", "#7c7838")                 # final albedo (terrain_trees.leafmat)
NETTLE = ("#48641e", "#547024", "#3e5a1a", "#6a7430")
SEDGE = ("#5c5e2a", "#6a6232", "#4e5424", "#76703e")
REED = ("#7e8a40", "#8e9450", "#6c7c34", "#a2965c")


def verge(rnd, at, cols, h=0.6, wide=(-0.5, 1.1), n=230, skip=None, patchy=0.5):
    """Uncut grass and weeds along the line: upright blades from a dark sole, higher in patches, thin at the sides."""
    from models.terrain_trees import Leaves, leafmats
    from mathutils import Vector
    ms = leafmats(_light(cols))
    lv = Leaves()
    ph = [rnd.uniform(0, 6.28) for _ in range(3)]
    mid, half = (wide[0] + wide[1]) / 2, (wide[1] - wide[0]) / 2
    for i in range(n):
        t = rnd.uniform(-0.02, 1.02)
        if skip and skip[0] < t < skip[1]:
            continue
        u = max(-1, min(1, rnd.gauss(0, 0.5)))
        lift = 1 + patchy * (0.6 * math.sin(11 * t + ph[0]) + 0.4 * math.sin(23 * t + ph[1]))
        m = ms[min(len(ms) - 1, int(len(ms) * (0.5 + 0.35 * math.sin(7 * t + ph[2]) + rnd.uniform(-0.3, 0.3))))] if rnd.random() < 0.8 else rnd.choice(ms)
        x, y, z = at(t, 0, mid + half * u)
        for _ in range(5):
            hh = h * lift * rnd.uniform(0.55, 1.15) * (1 - 0.45 * abs(u))
            p = (x + rnd.uniform(-0.2, 0.2), y + rnd.uniform(-0.2, 0.2), z + hh * 0.42)
            nrm = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0.35)).normalized()
            lv.card(m, p, nrm, hh, rnd, stretch=1.0, along=(rnd.uniform(-0.35, 0.35), rnd.uniform(-0.35, 0.35), 1), thin=0.4)
    lv.flush()


def ribbon(at, colr, a, b, h=0.02, skip=None, ragged=0.2, seed=0):
    """A strip on the ground from off a to off b along the line, with uneven edges."""
    from models.terrain_trees import leafmat
    r = random.Random(seed)
    n, verts, faces = 40, [], []
    ph = [r.uniform(0, 6.28) for _ in range(4)]
    for i in range(n + 1):
        t = -0.03 + 1.06 * i / n
        w = lambda k: ragged * (0.6 * math.sin(17 * t + ph[k]) + 0.4 * math.sin(39 * t + ph[k + 1]))
        verts += [at(t, h, a + w(0)), at(t, h, b + w(2))]
    for i in range(n):
        t = -0.03 + 1.06 * (i + 0.5) / n
        if not (skip and skip[0] < t < skip[1]):
            faces.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    mesh(verts, faces, leafmat(colr), "ribbon")


SOLE = "#4a5a26"            # the shady ground under a hedge


# ------------------------------------------------------------------ the kinds

def hedge(rnd, at, gate=False):
    open_ = (0.40, 0.62) if gate else None
    ribbon(at, SOLE, -0.5, 1.2, skip=open_, seed=rnd.random())
    verge(rnd, at, GRASS, 0.6, (-0.7, 1.4), 170, open_)
    thicket(rnd, at, ("hazel", "hazel", "sallow", "briar"), (1.5, 2.9), skip=(0.34, 0.68) if gate else None)
    ts = [0.09, 0.24, 0.36, 0.60, 0.72, 0.90] if not gate else [0.10, 0.25, 0.76, 0.92]
    for i, t in enumerate(ts):
        if rnd.random() < 0.88:
            plant(rnd, at, t + rnd.uniform(-0.05, 0.05), "birch" if rnd.random() < 0.8 else "aspen",
                  rnd.uniform(4.8, 7.2), rnd.uniform(-0.1, 0.8), stage=rnd.choice((1, 2)))
    if gate:
        cart_gate(rnd, at)


def cart_gate(rnd, at):
    """A gate of poles between two posts, half open wheel ruts under it."""
    for a in (-0.1, 0.0):
        for t0 in (0.462, 0.545):
            ribbon(lambda t, h=0, off=0, t0=t0: at(t0 + (off - 0.5) * 0.028, h, -1.0 + 2.6 * t), "#5a4a34", 0.0, 1.0, ragged=0.12, seed=rnd.random())
        break
    m = mat("#6e665a", tex="wood")
    for t in (0.415, 0.605):
        limb(at(t, -0.2), at(t, 1.75), 0.13, 0.11, m, n=7)
    for hh in (0.45, 0.85, 1.3):
        rod(*at(0.42, hh), *at(0.60, hh - 0.06), 0.055, m)
    rod(*at(0.425, 0.42), *at(0.595, 1.25), 0.05, m)


def wire(rnd, at):
    """Concrete posts, two sagging wires, the strip nobody mows."""
    ribbon(at, "#46541f", -0.3, 0.7, seed=rnd.random())
    verge(rnd, at, GRASS, 0.75, (-0.55, 1.0), 260)
    post, line = mat("#8e8c84", tex="panel"), mat("#4c4a46", rough=0.5, metal=0.7)
    n, tops = 6, []
    for i in range(n):
        t = (i + 0.5) / n
        x, y, z = at(t)
        lx, ly = rnd.uniform(-0.1, 0.1), rnd.uniform(-0.1, 0.1)
        limb((x, y, z - 0.2), (x + lx, y + ly, z + 1.6), 0.11, 0.09, post, n=4)
        tops.append((x + lx * 0.8, y + ly * 0.8, z))
    ends = [at(0.0)] + tops + [at(1.0)]
    for h in (0.75, 1.3):
        for a, b in zip(ends, ends[1:]):
            mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2 + h - 0.09)
            rod(a[0], a[1], a[2] + h, *mid, 0.03, line)
            rod(*mid, b[0], b[1], b[2] + h, 0.03, line)
    for t, sp, h in ((rnd.uniform(0.08, 0.22), "briar", 1.3), (rnd.uniform(0.27, 0.36), "hazel", 1.9), (rnd.uniform(0.66, 0.9), "sallow", 1.7)):
        plant(rnd, at, t, sp, h * rnd.uniform(0.85, 1.15), rnd.uniform(0, 0.6))


def poles(rnd, at, wood, high=1.35, rails=3, n=5):
    """Split poles between posts: every length a little crooked, the ends sticking out past the post."""
    m = [mat(c, tex="wood") for c in wood]
    for i in range(n):
        t = (i + 0.5) / n
        x, y, z = at(t)
        limb((x, y, z - 0.2), (x + rnd.uniform(-0.12, 0.12), y + rnd.uniform(-0.12, 0.12), z + high * rnd.uniform(1.12, 1.3)), 0.11, 0.08, rnd.choice(m), n=6)
    for i in range(-1, n):
        a, b = max(0.0, (i + 0.5) / n - 0.018), min(1.0, (i + 1.5) / n + 0.018)
        for k in range(rails):
            h = high * (k + 0.75) / (rails - 0.1)
            if rnd.random() < 0.08:
                continue
            rod(*at(a, h + rnd.uniform(-0.09, 0.09), 0.08), *at(b, h + rnd.uniform(-0.09, 0.09), 0.08), rnd.uniform(0.055, 0.075), rnd.choice(m))


def cattle_fence(rnd, at):
    ribbon(at, "#43521f", -0.4, 0.9, seed=rnd.random())
    verge(rnd, at, NETTLE, 0.8, (-0.6, 1.2), 250, patchy=0.8)
    poles(rnd, at, ("#857c6e", "#787062", "#928876"))
    thicket(rnd, at, ("raspberry", "briar"), (0.9, 1.5), gap=2.6, wide=0.9)
    plant(rnd, at, rnd.uniform(0.25, 0.75), rnd.choice(("elder", "hazel")), rnd.uniform(2.2, 2.8), 0.7)


def balk(rnd, at):
    ribbon(at, SOLE, -0.6, 1.4, seed=rnd.random())
    verge(rnd, at, GRASS + ("#8a7c3c",), 0.75, (-0.8, 1.7), 220)
    thicket(rnd, at, ("briar", "briar", "sallow", "elder", "hazel"), (1.1, 3.0), gap=1.3, wide=0.8)


def poplars(rnd, at):
    ribbon(at, SOLE, -0.5, 1.1, seed=rnd.random())
    verge(rnd, at, GRASS, 0.6, (-0.7, 1.3), 200)
    thicket(rnd, at, ("briar", "hazel", "raspberry"), (0.9, 1.8), gap=1.6)
    for i in range(5):                               # planted at even distances, all about as high: an odd one would show the tile's repeat
        t = (i + 0.5) / 5 + rnd.uniform(-0.012, 0.012)
        h = rnd.uniform(6.6, 7.7)
        plant(rnd, at, t, "poplar", h, 0.3, stage=2)


def north(rnd, at):
    """Sub-arctic: larch poles gone silver, sedge, dwarf birch and creeping willow."""
    ribbon(at, "#4c4a2a", -0.3, 0.8, seed=rnd.random())
    verge(rnd, at, SEDGE, 0.6, (-0.6, 1.1), 240, patchy=0.7)
    poles(rnd, at, ("#8c877c", "#7e786c", "#999386"), high=1.25, rails=2)
    thicket(rnd, at, ("dwarf_birch", "dwarf_birch", "arctic_willow"), (0.8, 1.7), gap=2.0, wide=0.9)


def aryk(rnd, at):
    """Sub-tropical: the irrigation ditch along the field, mulberries cut back every year for the silkworms, tamarisk, reeds."""
    ribbon(at, "#83704c", -0.75, 1.5, 0.02, seed=rnd.random())
    ribbon(at, "#4e4a34", 0.62, 1.22, 0.05, ragged=0.08, seed=rnd.random())
    ribbon(at, "#66766c", 0.74, 1.10, 0.08, ragged=0.05, seed=rnd.random())
    verge(rnd, at, REED, 0.9, (0.9, 1.7), 90, patchy=1.0)
    verge(rnd, at, ("#7e8038", "#8c8644", "#6c7430"), 0.5, (-0.7, 0.5), 130)
    for t in (0.12, 0.33, 0.55, 0.80):
        plant(rnd, at, t + rnd.uniform(-0.03, 0.03), "mulberry", rnd.uniform(3.0, 4.1), 0.05, stage=2)
    for t in (0.22, 0.44, 0.67, 0.92):
        if rnd.random() < 0.8:
            plant(rnd, at, t + rnd.uniform(-0.03, 0.03), rnd.choice(("tamarisk", "oleaster")), rnd.uniform(1.4, 2.2), 0.1)


KINDS = {"hedge": hedge, "hedge_gate": lambda rnd, at: hedge(rnd, at, True), "wire": wire, "wire_north": north, "wire_south": aryk,
         "dryhedge": balk, "lilac": poplars, "wall": cattle_fence}
