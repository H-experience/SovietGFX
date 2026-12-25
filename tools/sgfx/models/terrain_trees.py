"""Temperate trees for a Russian forest: birch, aspen, spruce, pine, poplar, lime, oak, maple.

build(species, stage, seed, autumn=False): stage 0..2 growing, 3 grown, 4 thinning, 5 dying (autumn
colours, sparse), 6 dead (bare branches). autumn=True gives a grown tree already in autumn colours
(a few sets of the forest, so it is not one even green). The tree stands on the origin.

Crowns are not balls: a crown is a few noise-displaced lobes (an irregular dark core that gives the
tree its mass and its light and shadow side at 1x) covered with small leaf cards (flat quads, each
facing its own way), which make a ragged, leafy silhouette and texture at 4x. Conifers are a dark core
cone under tiers of drooping fronds made of needle cards. Bare trees (winter, dead) get thick main
boughs, few twigs and a sparse "haze" of fine grey-brown cards, so they keep a mass at 1x instead of
turning into a scribble.

Leaf colours are given as the final albedo (leafmat() skips kit.grade), so each species keeps its
own hue: birch yellow-green, oak dark olive, aspen grey-green, lime mid green, spruce and pine dark
blue-green; leaf materials have almost no specular, which made the crowns look frosted under the sky.
The landscape's own broadleaves and pine come from wood_trees.py (build(wood=True)); the crowns here are the trees
inside houses, parks and industries (treeplace.py), the roadside lime, and the landscape's spruce.
The helpers (Leaves, lobe, crown, frond, conifer_body, bare_crown) are shared with climate_trees.py.
"""
import math, random
from mathutils import Vector, noise
import kit
from kit import mat, limb, ball, cone, mesh

# size of a grown tree in metres: (height, crown radius)
SIZE = {"birch": (17.0, 4.0), "spruce": (19.0, 3.6), "pine": (19.0, 4.2), "poplar": (20.0, 2.8),
        "lime": (15.5, 5.0), "oak": (15.0, 5.6), "aspen": (17.0, 3.4), "maple": (13.0, 4.8)}
SCALE = {0: 0.36, 1: 0.56, 2: 0.82, 3: 1.12, 4: 1.12, 5: 1.12, 6: 1.12}
# final albedo (after the grade): per-species hue
# (the sky light adds blue and the AO greys them, so they are warmer than they will look)
LEAF = {"birch": ("#8e9e26", "#7e9020", "#9aa834", "#88982a"),
        "aspen": ("#6e8046", "#788a4e", "#647440", "#80905a"),
        "oak": ("#465a1c", "#506222", "#3e4e18", "#566826"),
        "lime": ("#5c7c20", "#668626", "#52721c", "#6e8c2e"),
        "poplar": ("#56722c", "#607c32", "#4c6826", "#6a843a"),
        "maple": ("#5e7c26", "#68862c", "#547022"),
        "spruce": ("#2a4630", "#304c36", "#243c2a", "#365238"),
        "pine": ("#3a5430", "#425c34", "#32482a", "#4a6238")}
# conifers are already dark and muted (more grey and the 8bpp palette has only grey for them)
MUTE_OF = {"spruce": 0.1, "pine": 0.15}
AUTUMN = ("#c09424", "#b07c1e", "#cca62e", "#94701e", "#a05e1c")
AUTUMN_OF = {"birch": ("#ccb02c", "#c0a024", "#d6bc3a", "#ae8e22", "#8e9e26"),
             "aspen": ("#d0a024", "#c07c1c", "#b0601e", "#d4b034"),
             "maple": ("#c46a1c", "#cc8a22", "#a84a1c", "#d0a030", "#b8781e"),
             "oak": ("#8a6a1e", "#7a5a1c", "#9a7a26", "#6a6220"),
             "lime": ("#c0961e", "#cca82a", "#ae8a1e")}
NEEDLES_DYING = ("#7a6c2c", "#6c5c28", "#5c5a2c", "#866a30")
BARK = {"birch": "#d4d0c8", "spruce": "#4a3a2c", "pine": "#8a5a3a", "poplar": "#6c665c",
        "lime": "#4c443c", "oak": "#4a4238", "aspen": "#8c9284", "maple": "#5a5048"}
DEAD = "#5c5650"
HAZE = ("#8a7a70", "#94847a", "#7e7068", "#9e8e84")      # bare crowns: fine twigs read grey-brown


# --------------------------------------------------------------------------- materials

_leaf_cache = {}
MUTE = 0.35          # the set's grey, overcast look: every leaf colour this much towards grey (keeps its hue)


def leafmat(c, spec=0.12, mute=None):
    """A foliage material: the colour c as its final albedo (kit.grade() would grey every species to
    the same mint), with kit's roof texture variation and grime, matte, no frosty sky sheen."""
    mute = MUTE if mute is None else mute
    key = (c, spec, mute)
    m = _leaf_cache.get(key)
    if m is not None and m.name in kit.bpy.data.materials:
        return m
    rgb = kit.hexrgb(c)
    lum = 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]
    rgb = tuple(lum + (v - lum) * (1 - mute) for v in rgb)
    m = mat(tuple(v + 1e-6 for v in rgb), rough=0.951, tex="roof")      # own cache key, never shared
    for nd in m.node_tree.nodes:
        if nd.type == "RGB":
            nd.outputs[0].default_value = rgb + (1.0,)
    b = m.node_tree.nodes.get("Principled BSDF")
    if b is not None:
        b.inputs["Specular IOR Level"].default_value = spec
    m["open_cut"] = True                  # town._clip: foliage is never capped where a tile edge cuts it
    _leaf_cache[key] = m
    return m


def leafmats(cols, mute=None):
    return [leafmat(c, mute=mute) for c in cols]


def barkmat(c):
    return mat(c, rough=0.9, tex="roof")


# --------------------------------------------------------------------------- geometry

class Leaves:
    """Collects leaf cards and lobes per material; flush() makes one object per material."""

    def __init__(self):
        self.buf = {}

    def add(self, m, verts, faces):
        v, f = self.buf.setdefault(m, ([], []))
        o = len(v)
        v.extend(verts)
        f.extend(tuple(i + o for i in face) for face in faces)

    def card(self, m, p, n, size, rnd, stretch=1.0, along=None, thin=1.0):
        """A leaf card: a slightly bent diamond centred on p facing n."""
        n = Vector(n).normalized()
        a = Vector(along) if along is not None else Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)))
        u = (a - n * a.dot(n))
        if u.length < 1e-4:
            u = n.orthogonal()
        u.normalize()
        w = n.cross(u)
        h, k = size * 0.5 * stretch, size * 0.5 * rnd.uniform(0.55, 0.9) * thin
        bend = n * size * 0.12
        p = Vector(p)
        self.add(m, [p + u * h - bend, p + w * k + bend * 0.5, p - u * h * 0.8 - bend, p - w * k + bend * 0.5],
                 [(0, 1, 2, 3)])

    def blob(self, m, c, r, rnd, sx=1.0, sy=1.0, sz=1.0, amp=0.28, n=10):
        """A noise-displaced sphere (a lobe's core)."""
        off = Vector((rnd.uniform(-50, 50), rnd.uniform(-50, 50), rnd.uniform(-50, 50)))
        rings = n // 2
        verts = []
        for i in range(rings + 1):
            t = math.pi * i / rings
            for j in range(n):
                a = 2 * math.pi * j / n
                d = Vector((math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), math.cos(t)))
                k = 1 + amp * noise.noise(d * 1.7 + off) + amp * 0.5 * noise.noise(d * 3.9 + off)
                verts.append(Vector(c) + Vector((d.x * sx, d.y * sy, d.z * sz)) * r * k)
        faces = []
        for i in range(rings):
            for j in range(n):
                a, b = i * n + j, i * n + (j + 1) % n
                faces.append((a, b, b + n, a + n))
        self.add(m, verts, faces)

    def flush(self):
        for m, (v, f) in self.buf.items():
            if f:
                # open_cut: town._clip must not cap foliage cut at a tile edge (capping the cut cards
                # and cores made big dark n-gons: black patches in trees of multi-tile buildings)
                mesh(v, f, m, "leaves")["open_cut"] = True
        self.buf = {}


def _rdir(rnd, up=0.0):
    while True:
        d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)))
        if 0.05 < d.length <= 1:
            d.z += up
            return d.normalized()


def lobe(L, rnd, c, r, mats, core=None, card=0.55, density=1.0, sx=1.0, sy=1.0, sz=1.0, snow=None,
         snow_amount=0.0, droop=0.0, up=0.25, stretch=1.0, thin=1.0):
    """One lobe of a crown: an irregular core (core material, None: no core, see-through) covered with
    leaf cards. density 1 covers the surface about twice; droop pulls the lower cards down (birch)."""
    if core is not None:
        L.blob(core, c, r * 0.8, rnd, sx, sy, sz)
    area = 4 * math.pi * (r * r) * (sx * sy + sx * sz + sy * sz) / 3
    count = int(density * 2.2 * area / (card * card * stretch * thin)) + 2
    off = Vector((rnd.uniform(-50, 50), rnd.uniform(-50, 50), rnd.uniform(-50, 50)))
    c = Vector(c)
    for _ in range(count):
        d = _rdir(rnd, up)
        k = (0.8 + 0.35 * rnd.random()) * (1 + 0.3 * noise.noise(d * 1.7 + off))
        p = c + Vector((d.x * sx, d.y * sy, d.z * sz)) * r * k
        if droop and d.z < 0.3:
            p.z -= droop * r * (0.3 - d.z) * rnd.uniform(0.3, 1.0)
        nrm = (d + _rdir(rnd) * 0.7).normalized()
        if snow is not None and nrm.z > 0.35 and d.z > -0.1 and rnd.random() < snow_amount:
            m = snow
        else:
            m = rnd.choice(mats)
        L.card(m, p, nrm, card * rnd.uniform(0.7, 1.3), rnd, stretch=stretch, thin=thin)


CARD = 0.8           # crown leaf cards: finer than the lobe default, so 4x reads as foliage, not confetti


def crown(L, rnd, centre, R, Rz, lobes, mats, core, card, keep=1.0, tips=(), tip_r=0.5, density=1.0,
          snow=None, snow_amount=0.0, droop=0.0, sz=1.0):
    """An irregular broadleaf crown: lobes inside the ellipsoid (centre, R, R, Rz) and on branch tips.
    keep < 1 thins it (fewer lobes, sparser cards, the core gaps open)."""
    cx, cy, cz = centre
    card *= CARD
    n = max(1, int(round(lobes * (0.5 + 0.5 * keep))))
    pts = [(cx, cy, cz + Rz * 0.25)]
    for _ in range(n - 1):
        while True:
            u, v, w = rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)
            if u * u + v * v + w * w <= 1:
                break
        pts.append((cx + u * R * 0.62, cy + v * R * 0.62, cz + w * Rz * 0.6))
    for t in tips:
        if rnd.random() < keep:
            pts.append(t)
    for i, p in enumerate(pts):
        r = (R * rnd.uniform(0.42, 0.58)) if i < n else R * tip_r * rnd.uniform(0.7, 1.1)
        lobe(L, rnd, p, r, mats, core if keep >= 0.7 or rnd.random() < keep else None, card,
             density * (0.55 + 0.45 * keep), sz=sz * rnd.uniform(0.75, 1.0), snow=snow, snow_amount=snow_amount,
             droop=droop)


def frond(L, rnd, base, a, length, droop, width, mats, snow=None, snow_amount=0.0, card=0.6, tufts=True):
    """A drooping conifer branch: needle cards along it, lying on it, plus a few hanging tufts; on a
    snowy tree the upper side of the inner part carries snow."""
    bx, by, bz = base
    dx, dy = math.cos(a), math.sin(a)
    steps = max(2, int(length / (card * 0.55)))
    for i in range(steps):
        t = (i + 0.5) / steps
        p = Vector((bx + dx * length * t, by + dy * length * t, bz - droop * t * t * length))
        slope = Vector((dx, dy, -2 * droop * t))
        side = Vector((-dy, dx, 0))
        nrm = slope.cross(side).normalized()
        if nrm.z < 0:
            nrm = -nrm
        wd = width * (1.0 - 0.55 * t)
        for s in (-1, 1):
            q = p + side * s * wd * 0.35 * rnd.uniform(0.6, 1.2)
            L.card(rnd.choice(mats), q, (nrm + _rdir(rnd) * 0.45).normalized(), card * (1.1 - 0.4 * t), rnd,
                   stretch=1.4, along=slope)
        if tufts and rnd.random() < 0.6:
            q = p + Vector((0, 0, -card * 0.35))
            L.card(rnd.choice(mats), q, (Vector((dx, dy, 0.1)) + _rdir(rnd) * 0.5).normalized(), card * 0.8, rnd,
                   along=(0, 0, 1))
        if snow is not None and t < 0.85 and rnd.random() < snow_amount:
            L.card(snow, p + nrm * card * 0.18, (nrm + _rdir(rnd) * 0.15).normalized(), card * 0.95 * (1.1 - 0.4 * t),
                   rnd, stretch=1.3, along=slope)


def conifer_body(L, rnd, H, R, mats, core, s, keep=1.0, droop=0.45, tiers_per_m=0.9, z0=0.06, flat=False,
                 ox=0.0, oy=0.0, snow=None, snow_amount=0.0, core_f=0.55):
    """Spruce / fir shape: a dark core cone (mass at 1x) under tiers of drooping fronds."""
    if core is not None and keep > 0.6:
        n = 10
        zb = H * (z0 + 0.04)
        rb = R * core_f
        prof = [(zb + (H * 0.97 - zb) * k / 6, rb * (1 - k / 6) ** (0.6 if flat else 0.95)) for k in range(7)]
        verts, faces = [], []
        for zi, (z, r) in enumerate(prof):
            for j in range(n):
                aa = 2 * math.pi * j / n + zi * 0.3
                rr = r * (1 + 0.18 * noise.noise(Vector((j * 0.9, zi * 0.7, rnd.random()))))
                verts.append((ox + rr * math.cos(aa), oy + rr * math.sin(aa), z))
        for zi in range(len(prof) - 1):
            for j in range(n):
                a0, b0 = zi * n + j, zi * n + (j + 1) % n
                faces.append((a0, b0, b0 + n, a0 + n))
        faces.append(tuple(range(n - 1, -1, -1)))
        L.add(core, verts, faces)
    tiers = max(5, int(H * tiers_per_m))
    for k in range(tiers):
        f = k / tiers
        z = H * (z0 + (0.96 - z0) * f)
        prof = (1 - f) ** (0.6 if flat else 0.95)
        r = R * prof + 0.25 * s
        nb = max(4, int(7 * r ** 0.8))
        for j in range(nb):
            if rnd.random() > keep:
                continue
            a = 2 * math.pi * (j + rnd.random() * 0.7) / nb + k * 2.4
            Lb = r * rnd.uniform(0.75, 1.05)
            frond(L, rnd, (ox * (1 - f), oy * (1 - f), z), a, Lb, droop * rnd.uniform(0.7, 1.2),
                  0.5 + 0.3 * s, mats, snow, snow_amount, card=0.55 * max(0.6, s) ** 0.6)


def branches(rnd, base, top, length, count, rise, r0, m, z0f=0.35, r_min=0.09):
    """Branches from the trunk between z0f and the top; returns their tips."""
    tips = []
    (x, y, z0), zt = base, top
    for i in range(count):
        f = z0f + (1 - z0f) * (i + rnd.random() * 0.8) / count
        z = z0 + (zt - z0) * f
        a = rnd.uniform(0, 2 * math.pi)
        L = length * rnd.uniform(0.7, 1.1) * (1.15 - 0.5 * f)
        tip = (x + L * math.cos(a), y + L * math.sin(a), z + L * rise * rnd.uniform(0.6, 1.2))
        limb((x, y, z), tip, max(r0, r_min), max(r0 * 0.35, 0.05), m, n=6)
        tips.append(tip)
    return tips


_branches = branches


def twigs(rnd, tips, m, n=3, L=0.9, r=0.05):
    """Fine twigs off branch tips."""
    out = []
    for t in tips:
        for _ in range(n):
            a = rnd.uniform(0, 2 * math.pi)
            e = (t[0] + L * math.cos(a), t[1] + L * math.sin(a), t[2] + L * rnd.uniform(0.1, 0.8))
            limb(t, e, r, r * 0.5, m, n=4)
            out.append(e)
    return out


def bare_crown(L, rnd, tips, R, s, cols=HAZE, density=0.35, card=0.32):
    """The haze of fine twigs of a bare tree: sparse grey-brown twig sprays (long thin cards) around
    the branch tips (no core), so the crown has a soft mass at 1x and reads as twigs at 4x."""
    mats = leafmats(cols)
    for t in tips:
        lobe(L, rnd, t, R * rnd.uniform(0.3, 0.42), mats, None, card * max(0.7, s) ** 0.5, density, sz=0.8, up=0.4,
             stretch=2.4, thin=0.3)


def bark_dots(lean, top, H, tr, rnd):
    """Black lenticels on white birch bark."""
    dark = mat("#2c2a28", tex="flat")
    for k in range(int(H / 1.6)):
        z = 0.6 + k * 1.4 + rnd.uniform(0, 0.5)
        if z > H * 0.6:
            break
        f = z / top[2]
        ball(lean[0] * f + tr * 0.6, lean[1] * f + tr * 0.4, z, tr * 0.7, dark, sz=0.25, n=6)


def _leafcols(species, stage, autumn):
    if stage == 6:
        return None
    # dying (stage 5, a seventh of all trees on a new map) is a sparse crown just starting to turn: the
    # forest's autumn colour comes from the two autumn sets (~10 %), not from every dying tree
    if species in ("spruce", "pine"):
        return LEAF[species][:3] + NEEDLES_DYING[:2] if stage == 5 else LEAF[species]
    if autumn:
        return AUTUMN_OF.get(species, AUTUMN)
    if stage == 5:
        return LEAF[species][:3] + AUTUMN_OF.get(species, AUTUMN)[:1]
    return LEAF[species]


# --------------------------------------------------------------------------- the trees

def build(species="birch", stage=3, seed=1, autumn=False, street=False, wood=False):
    """wood=True: the landscape's sprites, whose broadleaves and pine come from wood_trees.py; trees inside buildings
    (treeplace.py) keep the crowns below. street=True: the avenue lime along town roads (sprite 4626): a taller, closed oval crown whose
    side lobes merge into the mass (free-standing side lobes read as a row of balls along a street)."""
    if wood:
        from models import wood_trees
        if species in wood_trees.TREES:
            return wood_trees.build(species, stage, seed, autumn=autumn)
    rnd = random.Random(seed * 31 + stage)
    H, R = SIZE[species]
    s = SCALE[stage]
    H, R = H * s * rnd.uniform(0.93, 1.05), R * s * rnd.uniform(0.92, 1.08)
    cols = _leafcols(species, stage, autumn)
    mute = MUTE_OF.get(species)
    mats = leafmats(cols, mute) if cols else []
    core = leafmat(_shade(cols[0], 0.85), mute=mute) if cols else None
    keep = {4: 0.75, 5: 0.5}.get(stage, 1.0)
    bark = barkmat(DEAD if stage == 6 else BARK[species])
    tr = 0.12 + 0.02 * H                                   # trunk radius
    sm = max(0.6, s)
    L = Leaves()
    if species in ("birch", "aspen"):
        lean = (rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4))
        top = (lean[0], lean[1], H * 0.84)
        limb((0, 0, 0), top, tr * (0.9 if species == "aspen" else 1.0), tr * 0.3, bark, n=8)
        if species == "birch":
            bark_dots(lean, top, H, tr, rnd)
        nb = 7 if stage >= 2 else 3
        # birch boughs are dark (only the trunk is white: white stubs poked out of the crowns)
        bough = barkmat("#5c544e") if species == "birch" and stage != 6 else bark
        tips = branches(rnd, (0, 0, 0), H * 0.9, R * 0.85, nb, 0.4 if species == "birch" else 0.8,
                        tr * 0.4, bough, 0.4, r_min=0.1)
        if mats:
            if species == "birch":                         # airy: drooping lobes on the boughs, gaps between
                tips2 = [(t[0] * 0.85, t[1] * 0.85, t[2] - 0.5 * s) for t in tips]
                crown(L, rnd, (lean[0], lean[1], H * 0.72), R * 0.9, H * 0.22, 5, mats, core, 0.5 * sm, keep,
                      tips2, tip_r=0.4, droop=0.5, sz=1.35, density=0.9)
            else:                                          # aspen: narrow oval, dense
                crown(L, rnd, (lean[0], lean[1], H * 0.68), R * 0.85, H * 0.26, 5, mats, core, 0.48 * sm, keep,
                      tips, tip_r=0.3, sz=1.35)
        else:
            twigs(rnd, tips, bark, 2, 0.7 * s ** 0.5, 0.05)
    elif species == "spruce":
        limb((0, 0, 0), (0, 0, H), tr, 0.05, bark, n=8)
        if mats:
            conifer_body(L, rnd, H, R, mats, core, s, keep, droop=0.45, tiers_per_m=0.75)
        else:
            for k in range(int(H / 1.2)):
                z = H * (0.1 + 0.85 * k / (H / 1.2))
                a = rnd.uniform(0, 2 * math.pi)
                Lb = R * (1 - z / H) + 0.3
                limb((0, 0, z), (Lb * math.cos(a), Lb * math.sin(a), z - 0.3 * Lb), 0.1, 0.04, bark, n=4)
    elif species == "pine":                                 # Scots pine: tall bare red trunk, flat clumpy crown
        lean = (rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5))
        limb((0, 0, 0), (lean[0], lean[1], H), tr, 0.06, bark, n=8)
        tips = branches(rnd, (0, 0, 0), H * 0.95, R * 0.95, 6 if stage >= 2 else 3, 0.25, tr * 0.35, bark, 0.5, r_min=0.1)
        if mats:
            crown(L, rnd, (lean[0], lean[1], H * 0.88), R * 0.75, H * 0.08, 3, mats, core, 0.55 * sm, keep,
                  tips, tip_r=0.5, sz=0.6)
        else:
            twigs(rnd, tips, bark, 2, 0.6 * s ** 0.5, 0.05)
    else:
        trunk_h = {"poplar": 0.95, "lime": 0.7, "oak": 0.55, "maple": 0.6}[species]
        limb((0, 0, 0), (0, 0, H * trunk_h), tr * (1.35 if species == "oak" else 1.0), tr * 0.4, bark, n=8)
        if species == "poplar":
            tips = branches(rnd, (0, 0, 0), H * 0.95, R * 0.6, 7, 1.6, tr * 0.3, bark, 0.15, r_min=0.1)
            args = ((0, 0, H * 0.6), R * 0.85, H * 0.4, 7, 0.45, 1.5)
        elif species == "lime" and street:
            tips = branches(rnd, (0, 0, 0), H * 0.74, R * 0.7, 8, 0.9, tr * 0.4, bark, 0.35, r_min=0.1)
            tips = [(t[0] * 0.62, t[1] * 0.62, t[2] + 0.4) for t in tips]      # tip lobes inside the crown
            args = ((0, 0, H * 0.64), R * 0.88, H * 0.4, 10, 0.55, 1.05)
        elif species == "lime":
            tips = branches(rnd, (0, 0, 0), H * 0.7, R * 0.8, 7, 0.7, tr * 0.4, bark, 0.3, r_min=0.1)
            args = ((0, 0, H * 0.62), R, H * 0.36, 7, 0.55, 1.0)
        elif species == "maple":
            tips = branches(rnd, (0, 0, 0), H * 0.62, R * 0.85, 7, 0.6, tr * 0.4, bark, 0.35, r_min=0.1)
            args = ((0, 0, H * 0.63), R, H * 0.33, 6, 0.55, 0.95)
        else:                                              # oak: broad, lumpy, dark
            tips = branches(rnd, (0, 0, 0), H * 0.6, R * 0.95, 7, 0.45, tr * 0.5, bark, 0.4, r_min=0.12)
            args = ((0, 0, H * 0.62), R, H * 0.32, 8, 0.6, 0.9)
        if mats:
            c, rr, rz, nl, card, sz = args
            crown(L, rnd, c, rr, rz, nl, mats, core, card * sm, keep, tips, tip_r=0.4 if street else 0.32, sz=sz)
        else:
            twigs(rnd, tips, bark, 2, 0.7 * s ** 0.5, 0.05)
    L.flush()


def _shade(c, k):
    r, g, b = (int(c[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % (int(r * k), int(g * k), int(b * k))
