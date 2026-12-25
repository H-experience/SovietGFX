#!/usr/bin/env python3
"""climate_terrain.py [ID|MATERIAL ...] - ground tiles of the sub-arctic and sub-tropical climates.

Painted like terrain_gen.py (periodic 16 x 16 textures on OpenTTD's exact slope geometry, OpenGFX's
outlines, ordered dither at 8bpp); this module only adds the climate materials and processes the
jobs with model "climate_ground" (listed in climate_jobs_terrain.py):

* sub-arctic (Norilsk, Yakutsk): tundra grass (olive-brown sedge, moss, pale lichen, dwarf shrub),
  its regrowth stages, rough tundra (tussocks, cotton grass, lichen, dwarf birch, frozen pools), a boulder
  field of granite, and the four snow densities: drifts of one shared field that grow with the height, so
  the stages run into each other on every slope.
* sub-tropical (Uzbek / Turkmen SSR): feather-grass and wormwood steppe, its regrowth stages, rough
  steppe (camel thorn, saxaul on blown sand, a takyr), sandstone outcrops, and the desert: Karakum
  sand, with the steppe's own plants thinning out over the edge tiles (cover_field, cover).

    .venv/bin/python tools/sgfx/climate_terrain.py [ID|MATERIAL ...]     (then it runs climate_pnml.py)
"""
import json, math, os, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import terrain_gen as TG
from terrain_gen import noise, col, mix, sstep, grid, N, T

# --------------------------------------------------------------------------- sub-arctic

TUN_A, TUN_B, TUN_DRY, TUN_DARK = col("#5b5f40"), col("#64643f"), col("#837752"), col("#474a31")
LICHEN, SHRUB, MOSS = col("#a0a188"), col("#64492f"), col("#4f5f36")


def even_points(seed, n, r=0.0):
    """n points spread evenly over the torus (each is the best of several tries, the farthest from the others), so
    small plants stand everywhere alike, across the tile edges too. r > 0: at least r away from the edges."""
    rng = np.random.default_rng(seed)
    pts = np.zeros((0, 2))
    for _ in range(n):
        c = rng.uniform(r, T - r, (14, 2))
        if len(pts):
            d = np.abs(c[:, None] - pts[None])
            d = np.minimum(d, T - d)
            c = c[(d ** 2).sum(-1).min(1).argmax()][None]
        pts = np.vstack([pts, c[:1]])
    return pts, rng


def stamps(pts, radii, wobble=None, el=None):
    """Soft round spots (1 in the middle, 0 at the rim) at pts on the torus, ragged by the field wobble; el: (stretch,
    angle) per spot. Returns the height of the highest spot everywhere and its number."""
    X, Y = grid()
    top, who = np.full((N, N), -1.0), np.zeros((N, N), int)
    w = 0 if wobble is None else wobble
    for i, ((cx, cy), r) in enumerate(zip(pts, radii)):
        dx, dy = (X - cx + T / 2) % T - T / 2, (Y - cy + T / 2) % T - T / 2
        if el is not None:
            s, g = el[i]
            dx, dy = (dx * math.cos(g) + dy * math.sin(g)) / s, -dx * math.sin(g) + dy * math.cos(g)
        m = 1 - np.hypot(dx, dy) / r + w
        m = np.where(np.hypot(dx, dy) < 2 * r, m, -1.0)
        who = np.where(m > top, i, who)
        top = np.maximum(top, m)
    return np.clip(top, 0, 1), who


def even_light(a, h, lo=3.5, lines=48):
    """Albedo a (with height field h) corrected so that the lit tile is evenly bright: no waves longer than 1/lo of a tile,
    and no row of texels brighter than the next along the tile edges and along the screen's vertical and horizontal.
    A chance chain of plants along one of these runs on through every tile of the map as a line."""
    lit = (a @ np.array([0.21, 0.72, 0.07])) * TG.micro_light(h)
    kx, ky = TG._freq()
    k = np.hypot(kx, ky)
    drop = (k < lo) | ((k < lines) & ((kx == 0) | (ky == 0) | (kx == ky) | (kx == -ky)))
    drop[0, 0] = False
    wave = np.real(np.fft.ifft2(np.fft.fft2(lit) * drop))
    return a * np.clip(1 - wave / lit, 0.6, 1.5)[..., None]


def levelled(f):
    """Field f as ranks -1..1: every value as common as any other, so there are no extremes that would stand out as spots."""
    out = np.empty(f.size)
    out[np.argsort(f, axis=None)] = np.linspace(-1, 1, f.size)
    return out.reshape(f.shape)


def tundra():
    """Tundra: sedge, cushions of moss, low dwarf birch (russet) and grey reindeer lichen.

    One sprite covers the land, so nothing in it may be found again on the next tile: the shades of the sedge have no
    waves longer than a quarter tile (even_field), and the plants are many, small and evenly spread
    (even_points). At 1x they melt into a grain of olive, russet and pale green; at 4x each is a plant."""
    g = TG.even_field(1120, ((4.0, 8.0, 0.35), (8.0, 16.0, 0.5), (16.0, 32.0, 0.6)))
    g2 = TG.even_field(1180, ((5.0, 10.0, 0.5), (10.0, 24.0, 0.6)))
    blades = noise(114, 40.0, 120.0, aniso=3.0)
    fine = noise(115, 90.0, 200.0)
    a = mix(TUN_A, TUN_B, 0.5 + 0.3 * g)
    a = mix(a, TUN_DRY, sstep(0.0, 2.4, g + 0.3 * blades) * 0.50)
    a = mix(a, TUN_DARK, sstep(0.0, 2.4, -g) * 0.45)
    ragged = 0.28 * noise(119, 30.0, 80.0)
    pts, rng = even_points(1161, 46)                            # moss cushions
    m, _ = stamps(pts, rng.uniform(0.5, 1.0, len(pts)), ragged)
    a = mix(a, MOSS, sstep(0.0, 0.5, m) * 0.5)
    a = mix(a, LICHEN, sstep(0.9, 2.6, g2 + 0.5 * noise(117, 45.0, 130.0)) * 0.42)
    pts, rng = even_points(1181, 120)                           # dwarf birch, knee-high
    b, who = stamps(pts, rng.uniform(0.22, 0.46, len(pts)), 0.8 * ragged)
    leaf = np.stack([SHRUB, col("#6f5a34"), col("#565433")])[rng.integers(0, 3, len(pts))][who]
    a = mix(a, leaf, sstep(0.0, 0.35, b) * 0.62)
    a = a * (1.0 + 0.10 * blades + 0.05 * fine)[..., None]
    h = 0.03 * g + 0.02 * blades + 0.005 * fine + 0.05 * sstep(0, 0.6, m) + 0.09 * np.sqrt(b)
    return even_light(a, h), h


ROUGH = (   # per variant: tussocks, cotton-grass tufts, lichen mats, dwarf birches, frozen pools (the last two sprites are half as common)
    (34, 12, 7, 3, 0), (26, 34, 4, 2, 0), (30, 8, 13, 3, 0), (24, 18, 5, 2, 1), (26, 14, 6, 3, 2))


def rough_tundra(variant=0):
    """Rough tundra: sedge tussocks, cotton grass, mats of reindeer lichen, crooked dwarf birches, small frozen pools."""
    a, h = tundra()
    n_tus, n_cot, n_lich, n_birch, n_pool = ROUGH[variant]
    blades = noise(114, 40.0, 120.0, aniso=3.0)
    ragged = noise(119, 30.0, 80.0)
    lumps = noise(306, 8.0, 20.0)
    s = 3000 + 40 * variant
    taken = np.zeros((N, N))                                    # where something already stands
    if n_pool:                                                   # frozen pools: dark peat rim, grey ice, a lick of snow
        pts, rng = even_points(s + 1, n_pool, 5.0 if n_pool == 1 else 4.2)
        r = rng.uniform(1.5, 1.8, n_pool) if n_pool == 1 else rng.uniform(0.95, 1.3, n_pool)
        m, _ = stamps(pts, r * 1.45, 0.07 * noise(311, 3.0, 9.0), [(1.35, rng.uniform(0, math.pi)) for _ in pts])
        rim, ice = sstep(0.02, 0.2, m), sstep(0.27, 0.32, m)
        a = mix(a, col("#46402c"), rim * 0.75)
        ic = mix(col("#7f8b90"), col("#a3adb0"), sstep(-1.0, 1.4, noise(308, 6.0, 16.0)))
        ic = mix(ic, col("#d3d8da"), sstep(0.62, 0.30, m) * sstep(-0.4, 0.8, lumps) * 0.8)
        cr = np.abs(noise(309, 5.0, 12.0))
        ic = mix(ic, col("#c3cacc"), sstep(0.06, 0.02, cr) * 0.5)
        a, h = mix(a, ic, ice), np.where(ice > 0.5, -0.04, h)
        taken = np.maximum(taken, sstep(0.0, 0.15, m))
    pts, rng = even_points(s + 2, n_lich, 1.9)                    # reindeer lichen: pale, spongy
    m, _ = stamps(pts, rng.uniform(0.7, 1.35, n_lich), 0.24 * lumps + 0.1 * ragged,
                  [(rng.uniform(1.0, 1.7), rng.uniform(0, math.pi)) for _ in pts])
    m = m * (1 - taken)
    a = mix(a, col("#a3a488") * (1 + 0.13 * noise(310, 40.0, 110.0))[..., None], sstep(0.0, 0.42, m) * 0.55)
    h = h + 0.05 * sstep(0, 0.3, m)
    pts, rng = even_points(s + 3, n_tus, 0.9)                     # tussocks
    m, who = stamps(pts, rng.uniform(0.32, 0.62, n_tus), 0.15 * ragged)
    m = m * (taken < 0.3)
    c = np.stack([col(x) for x in ("#857a50", "#5b5f38", "#766f48", "#4f5534")])[rng.integers(0, 4, n_tus)][who]
    a = mix(a, c * (1 + 0.16 * blades)[..., None], sstep(0.0, 0.25, m) * 0.8)
    h = np.maximum(h, np.where(m > 0, 0.30 * m ** 0.6 + 0.03 * blades, -1))
    pts, rng = even_points(s + 4, n_cot, 1.0)                     # cotton grass: a green tuft with a few white heads
    m, _ = stamps(pts, np.full(n_cot, 0.42), 0.15 * ragged)
    a = mix(a, col("#6d7144"), sstep(0.0, 0.3, m) * (taken < 0.3) * 0.6)
    heads = np.concatenate([p + rng.normal(0, 0.24, (rng.integers(3, 6), 2)) for p in pts])
    q, _ = stamps(heads, rng.uniform(0.09, 0.14, len(heads)))
    q = q * (taken < 0.3)
    a = mix(a, col("#dcdccb"), sstep(0.0, 0.35, q))
    h = np.maximum(h, np.where(q > 0, 0.34 + 0.05 * q, -1))
    pts, rng = even_points(s + 5, n_birch, 3.0)                   # crooked dwarf birches: a bent row of small crowns
    leafn = noise(305, 25.0, 70.0)
    twigs = []
    for cx, cy in pts:
        ang, bend = rng.uniform(0, 2 * math.pi), rng.uniform(-0.9, 0.9)
        crown, x, y = [], cx, cy
        for i in range(int(rng.integers(5, 8))):
            crown.append((x + rng.normal(0, 0.16), y + rng.normal(0, 0.16)))
            twigs += [(x + f * math.cos(ang), y + f * math.sin(ang)) for f in np.arange(0, 0.6, 0.1)]
            x, y, ang = x + 0.6 * math.cos(ang), y + 0.6 * math.sin(ang), ang + bend
        b, w = stamps(np.array(crown), rng.uniform(0.48, 0.85, len(crown)), 0.16 * leafn)
        tone = np.stack([col(t) for t in ("#625835", "#6e6039", "#525432", "#5c4d32")])[rng.integers(0, 4, len(crown))][w]
        b = b * (taken < 0.2)
        on = b > 0.03
        a = np.where(on[..., None], tone * (1 + 0.20 * leafn)[..., None], a * (1 - 0.30 * sstep(-0.0, 0.03, b))[..., None])
        h = np.where(on, np.maximum(h, 0.10 + (0.30 + 0.06 * (w % 3)) * np.sqrt(b)), h)
    w, _ = stamps(np.array(twigs), np.full(len(twigs), 0.13))   # the pale crooked stems show through the leaves
    a = mix(a, col("#a39d8c"), sstep(0.0, 0.5, w) * (taken < 0.2) * sstep(-0.6, 0.6, leafn) * 0.4)
    return a, h


# Glacial boulders (terrain_rough.boulder), darker than the temperate ones and with snow on their backs. Fewer and larger than
# there: many small blocks with white tops read at 1x as litter. No single large one, it would show how the tile repeats.
BOULDER_SIZES = {"a_rocks": (2.0, 1.6, 1.35, 1.0, 0.8, 0.6, 0.5, 0.45, 0.4), "a_rocksb": (1.8, 1.7, 1.15, 0.95, 0.7, 0.6, 0.5, 0.4, 0.4)}


def boulders(k, name="a_rocks"):
    import terrain_rough as R
    pick = 0 if k else 30000                                       # the flat tile: the best of a dozen, chosen by eye
    if name == "a_rocks":
        return R.scatter(1700 + k + pick, BOULDER_SIZES[name], clear=R.steep(k))
    return R.scatter(1800 + k + (40 if k == 16 else pick), BOULDER_SIZES[name], others=boulders(k), clear=R.steep(k))


def rocks_tundra(k=0, name="a_rocks"):
    """The ground of rocky tundra: thin gravel and contact shade under the boulders, which paint() draws on it."""
    a, h = tundra()
    X, Y = grid()
    n1, n2 = noise(351, 4.0, 11.0), noise(352, 14.0, 40.0)
    bare = np.zeros((N, N))
    for x, y, r, _ in boulders(k, name):
        bare = np.maximum(bare, sstep(r + 1.0, r * 0.9, np.hypot(X - x, Y - y) + 0.3 * n1))
    a = mix(a, col("#6f6a5a") * (1 + 0.12 * n2)[..., None], bare * TG._interior(X, Y, 1.5) * 0.55)
    return a * (1 - contact_shade(boulders(k, name)))[..., None], h


def contact_shade(stones):
    """The dark at the foot of the boulders, longer on the side away from the sun. 0..1 per texel."""
    X, Y = grid()
    out = np.zeros((N, N))
    for x, y, r, high in stones:
        d = np.hypot(X - x + 0.45 * high, Y - y + 0.16 * high) / (1.18 * r)
        out = np.maximum(out, 0.55 * sstep(1.25, 0.45, d))
    return out


def boulder_layer(k, w1, h1, xo, yo, amount, name="a_rocks"):
    """The boulders of slope k as a 4x layer: straight linear colour and coverage. amount 0..1: snow on them."""
    import terrain_rough as R
    cv = R.Canvas(k, w1, h1, xo, yo)
    rng = np.random.default_rng((3541 if name == "a_rocks" else 3641) + (k or 4662))
    plain = R.trace
    foot = 0.95 - 0.65 * amount                                    # share of the stone's height that stays bare

    def snowed(cv, x, y, reach, tall, sdf, colour):
        def shade(p, n, up):
            c = colour(p, n, up) * np.array([0.76, 0.78, 0.82])
            nz = 0.6 * R.vnoise(p, 1.4, 281) + 0.4 * R.vnoise(p, 4.0, 282)
            lim = 1.0 - 0.36 * amount + (0.05 if reach < 1.0 else 0)      # how steep a face still holds snow
            t = sstep(lim - 0.05, lim + 0.03, n[..., 2] + 0.05 * nz) * sstep(foot, foot + 0.12, up / tall + 0.14 * nz)
            if amount < 0.4:                                       # below the snow line: a rest on the larger ones only
                t = t * (0.9 if reach >= 1.0 else 0.0) * sstep(-0.35, 0.05, R.vnoise(p, 2.2, 283))
            cap = SNOW * ((0.7 + 0.25 * amount) * np.clip(R.sunlight(n, up), 0.45, 1.05))[..., None]
            return mix(c, cap, t * (amount > 0))
        plain(cv, x, y, reach, tall, sdf, shade)
    R.trace = snowed
    try:
        for x, y, r, high in sorted(boulders(k, name), key=lambda i: i[0] + i[1]):
            R.boulder(cv, rng, x, y, r, high)
    finally:
        R.trace = plain
    return _layer(cv)


def _layer(cv):
    """A terrain_rough canvas as a 4x layer: straight linear colour and coverage."""
    import terrain_rough as R
    A = R.AA
    q = np.array(cv.im).astype(float).reshape(cv.im.height // A, A, cv.im.width // A, A, 4)
    al = q[..., 3:] / 255.0
    cov = al.mean((1, 3))
    return (TG.srgb2lin(q[..., :3]) * al).mean((1, 3)) / np.maximum(cov, 1e-6), cov[..., 0]


def paint(name, k):
    """terrain_gen.paint, and the stones on rocky tundra and rocky steppe."""
    rgba, xo, yo = TG.paint(name, k)
    if name in ("a_rocks", "a_rocksb", "t_rocks", "t_rocksb"):
        size = k, rgba.shape[1] // TG.SS, rgba.shape[0] // TG.SS, xo, yo
        c, cov = boulder_layer(*size, 0.15, name) if name[0] == "a" else sandstone_layer(*size, name)
        under = TG.srgb2lin(rgba[..., :3].astype(float))
        rgba[..., :3] = TG.lin2srgb(mix(under, c, cov)).round().clip(0, 255).astype(np.uint8)
    return rgba, xo, yo


SNOW, SNOW_SH = col("#e4e9ee"), col("#b4c0cd")


def patch_field(seed):
    """Where snow (sand) lies first: thresholded at rising levels for the denser tiles, so every
    density covers the thinner one's patches and the snow line steps instead of flickering.

    The same sprite stands on every tile, so anything at the tile's own scale (a big blob or two,
    1..2 cycles per tile) repeats as a lattice of diagonal rows across the map. The field is
    therefore many irregular patches of mixed sizes, its energy at 3..12 cycles per tile, spread
    evenly over the tile (no corner much snowier than another), with ragged edges."""
    rng = np.random.default_rng(seed)
    X, Y = grid()
    f = 0.62 * noise(seed + 3, 3.0, 6.0) + 0.45 * noise(seed + 4, 6.0, 11.0) + 0.22 * noise(seed + 5, 11.0, 20.0)
    # a few elongated drifts in random directions (not along one axis: that would line up too)
    for _ in range(14):
        cx, cy = rng.uniform(0, T, 2)
        r = rng.uniform(0.5, 1.3)
        ang, el = rng.uniform(0, math.pi), rng.uniform(1.2, 2.4)
        dx = np.abs(X - cx)
        dx = np.minimum(dx, T - dx) * np.sign(X - cx)
        dy = np.abs(Y - cy)
        dy = np.minimum(dy, T - dy) * np.sign(Y - cy)
        u = (dx * math.cos(ang) + dy * math.sin(ang)) / el
        v = -dx * math.sin(ang) + dy * math.cos(ang)
        f = f + rng.uniform(0.5, 0.9) * np.exp(-(u * u + v * v) / (r * r))
    # even out the coverage over the tile: subtract the field's own low-frequency part
    lo = np.real(np.fft.ifft2(np.fft.fft2(f) * _lowpass(2.2)))
    return f - lo + 0.06 * noise(seed + 2, 16.0, 32.0)


def _lowpass(fc):
    k = np.fft.fftfreq(N, 1.0 / N)
    kx, ky = np.meshgrid(k, k, indexing="ij")
    return np.exp(-(kx * kx + ky * ky) / (fc * fc))


# Snow cover per density (critic N2, critic3 M1, ground3). OpenTTD has one sprite per density and slope, so whatever
# has an outline inside the tile is stamped over the whole map: bold patches read as camouflage with a diamond grid, and
# a closed grey three-quarter cover drew a hard band round every hill. Fine crumbs of white and olive average out to the
# grey of concrete, and so did soft half-covered ones; cream snow on straw gave sand. So:
# * the snow lies closed and clean, faintly blue, in connected drifts of 1/4 .. 1/8 of a tile (SNOW_LOOK), and warm straw
#   tips stand out of it. White and straw differ in hue as much as in brightness, and there is clearly more
#   snow than sedge from the half stage on, so the mean is a warm white and never a middle grey;
# * the slow part of the lit picture is held to a budget (SNOW_BUDGET, calm_waves): next to nothing in the waves of 1 to 2 per tile and
#   in those along the tile's own directions, which the eye joins into a grid; a little more for the others;
# * on slopes the cover follows the height (HEIGHT_LEVELS): the foot of a slope has the cover of its own density, its top
#   edge that of the next one, which is exactly what the tiles above show. So the snow line has no edges at all
#   above the first quarter.
SNOW_LOOK = {   # density: (share of the ground under drifts, softness of their edges, snow in their middle, straw, ragged edges)
    0.25: (0.25, 1.7, 0.42, 0.3, 0.15),            # a soft dusting: with crisp edges it looked like gravel
    0.5: (0.55, 1.4, 0.78, 0.7, 0.25),             # half and quarter stay dark: the game keeps roads, track and plots there free
    0.75: (0.98, 0.9, 1.0, 0.9, 1.0),              # of snow, and they stood in white snow like islands. The big step to white is at 3/4
}
# broad drifts with soft edges: in 1.4 half their size and ragged, which was camouflage at 4x and noisy concrete at 1x
SNOW_FIELD = dict(seed=906, bands=((3.0, 4.6, 1.2), (4.6, 7.0, 0.45), (8.0, 16.0, 0.12)), aniso=1.0, ang=-0.62)
STRAW, SNOW_THIN = col("#968c62"), col("#ecf0f4")
# waves per tile from, to; along the tile's directions?; most rms of OKLab lightness; of a and b
SNOW_BUDGET = ((0.0, 1.9, None, 0.0014, 0.0008), (1.9, 4.0, True, 0.0025, 0.0010), (1.9, 4.0, False, 0.0120, 0.0060),
               (4.0, 8.0, True, 0.0070, 0.0040), (4.0, 8.0, False, 0.0330, 0.0150), (8.0, 48.0, True, 0.0090, 0.0050))
LAB1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566],
                 [0.0883024619, 0.2817188376, 0.6299787005]])
LAB2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099],
                 [0.0259040371, 0.7827717662, -0.8086757660]])


def calm_waves(a, h, budget=None):
    """Albedo a (with height field h) whose lit picture keeps to the budget: groups of slow waves that are stronger are
    weakened, the loudest waves of a group the most; everything finer stays as it is."""
    light = TG.micro_light(h)[..., None]
    lab = np.cbrt(np.maximum((a * light) @ LAB1.T, 0)) @ LAB2.T
    kx, ky = TG._freq()
    k = np.hypot(kx, ky)
    along = (kx == 0) | (ky == 0) | (np.abs(kx) == np.abs(ky))
    # upright waves join up from tile to tile as ribs: they get less than the lying ones
    lying = 0.35 + 0.65 * np.abs(kx + ky) / np.maximum(np.hypot((ky - kx) / 2, kx + ky), 1e-6)
    for c in range(3):
        F = np.fft.fft2(lab[..., c])
        for lo, hi, ax, most_l, most_ab in budget or SNOW_BUDGET:
            sel = (k >= max(lo, 0.5)) & (k < hi) & (True if ax is None else along == ax)
            amp = np.maximum(np.abs(F), 1e-9)
            want = (most_ab if c else most_l) * N * N
            if (amp[sel] ** 2).sum() ** 0.5 > want:
                flat = np.where(sel, amp ** 0.3 * lying, 0)
                F = np.where(sel, F / amp * flat * want / np.sqrt((flat ** 2).sum()), F)
        lab[..., c] = np.real(np.fft.ifft2(F))
    return np.clip((lab @ np.linalg.inv(LAB2).T) ** 3 @ np.linalg.inv(LAB1).T, 0, 1) / light


def warp(f, seed, amp):
    """Periodic field f bent by slow waves of amp units, so that lines in it meander as wind-blown ones do."""
    X, Y = grid()
    return TG.sample(f, X + amp * noise(seed, 2.5, 6.0), Y + amp * noise(seed + 1, 2.5, 6.0))


def snow_tips():
    """Stalks of dry sedge that stand out of the snow: small tufts of upright strokes, evenly spread. 0..1 and their tone."""
    pts, rng = even_points(1191, 150)
    root = np.repeat(pts, 4, 0) + rng.normal(0, 0.16, (4 * len(pts), 2))
    lean = math.pi / 4 + rng.normal(0, 0.16, len(root))            # up the screen
    m, who = stamps(root, rng.uniform(0.085, 0.13, len(root)), None, [(rng.uniform(3.2, 5.5), g) for g in lean])
    return sstep(0.0, 0.45, m), rng.uniform(0.75, 1.2, len(root))[who]


def snow_field(ragged=1.0):
    """Where the first snow lies: connected drifts with edges combed by the sedge (terrain_gen.even_field)."""
    p = SNOW_FIELD
    f = TG.even_field(p["seed"], p["bands"], p["aniso"], p["ang"])
    f = f + ragged * (0.22 * noise(884, 18.0, 44.0) - 0.24 * noise(114, 40.0, 120.0, aniso=3.0))
    return f / f.std()


def full_snow():
    """Closed snow: soft meandering wind ripples in shades of cool white, evenly spread and none much darker than the rest."""
    big = TG.even_field(741, ((4.0, 8.0, 0.6), (8.0, 14.0, 0.6)), 1.8, -0.62)
    rip = warp(TG.even_field(752, ((9.0, 18.0, 0.8), (18.0, 34.0, 0.4)), 2.4, -0.66), 761, 0.4)
    fine = noise(76, 90.0, 220.0)
    shade = levelled(0.7 * big + rip)
    a = mix(SNOW, SNOW_SH, (0.5 - 0.5 * shade) * 0.30)
    a = a * (1.0 + 0.012 * fine)[..., None]
    return a, 0.055 * shade + 0.14


def snow_cover(frac):
    """Snow layer (albedo, height) and its coverage 0..1 for snow density frac."""
    sa, sh = full_snow()
    if frac >= 1:
        return sa, sh, np.ones((N, N))
    share, soft, top = SNOW_LOOK[frac][:3]
    f = snow_field(SNOW_LOOK[frac][4])
    q = np.quantile(f, 1 - share)
    return mix(sa, SNOW_THIN, np.full(f.shape, 0.6)), sh, top * sstep(q - soft, q + soft, f)


def snow(frac):
    ga, gh = tundra()
    sa, sh, t = snow_cover(frac)
    if frac >= 1:
        return even_light(sa, sh), sh
    straw = SNOW_LOOK[frac][3]
    lum = ga.mean(-1, keepdims=True) / ga.mean()
    ga = mix(ga, STRAW * lum, np.full(t.shape, 0.75 * straw))
    a = mix(ga, sa, t)
    tip, tone = snow_tips()
    a = mix(a, STRAW * tone[..., None], tip * (0.30 + 0.38 * straw) * sstep(0.0, 0.5, t))
    h = gh * (1 - 0.6 * t) + sh * t * 0.22 + 0.04 * tip
    return calm_waves(a, h), h


# --------------------------------------------------------------------------- sub-tropical

# Soviet Central Asia: feather-grass steppe, saxaul country, takyr and the Karakum. Two rules hold it together:
# * everything flat is evened out (level): no part of the tile is lighter or darker than another at 1..3 waves per
#   tile, because that is what the eye joins up into a diamond grid over a whole map;
# * steppe, desert edge and sand are cut from ONE field (cover_field) at different levels, and the plants are the same
#   tufts at the same places. A bare spot in the steppe goes on as a larger one in the edge tile beside it and as open
#   sand behind that, so the one tile that OpenTTD gives the border thins out instead of drawing its own pattern.

STP_A, STP_B, STP_DRY, WORM = col("#6a6a42"), col("#737249"), col("#8f8759"), col("#747b5a")
LOESS, LOESS_L, LOESS_D = col("#8a7656"), col("#9e8a66"), col("#6c5c44")
SAND, SAND_L, SAND_D = col("#ab9a77"), col("#b9aa88"), col("#968663")
TAKYR, CRACK = col("#aca285"), col("#7d7258")
FEATHER = ("#a9a47a", "#a09b6e", "#b3ad87", "#949364")     # silvery to straw


def waves(seed, lo, hi):
    """Slow periodic field, unit variance: lo .. hi waves per tile, all about equally strong, none along the tile's own
    directions (those are what joins up into a diamond grid; grass agent's measurements, terrain_grass.BUDGET)."""
    kx, ky = TG._freq()
    k = np.hypot(kx, ky)
    ok = (k >= lo) & (k < hi) & (kx != 0) & (ky != 0) & (np.abs(kx) != np.abs(ky))
    f = np.fft.fft2(np.random.default_rng(seed).standard_normal((N, N)))
    lying = 0.55 + 0.6 * np.abs(kx + ky) / np.maximum(np.hypot((ky - kx) / 2, kx + ky), 1e-6)    # rather long and low
    f = np.real(np.fft.ifft2(np.where(ok, f / np.maximum(np.abs(f), 1e-9) * lying, 0)))
    return f / f.std()


# Quiet life at 1x: how much OKLab lightness drifts (rms) in long waves (2..4 per tile) and in low dune backs (4..8).
# The same two fields lie under steppe, edge and sand, so a drift runs on across the borders.
# On open sand nothing hides them, so they are fainter there (1.4).
DRIFT_SAND, DRIFT_LOOSE, DRIFT_STEPPE = (0.0022, 0.0034), (0.0072, 0.0100), (0.0052, 0.0055)
DRIFT_SEED = 901


def drift(life):
    return life[0] * waves(DRIFT_SEED, 2.1, 4.0) + life[1] * waves(DRIFT_SEED + 1, 4.0, 8.0)


def level(a, h, amb=TG.AMBIENT, f=3.4, life=None):
    """Even out a flat material: the slow light and dark waves of its lit colour over the tile are divided away, and
    the drifts of `life` put in their place (lighter = paler, darker = warmer)."""
    lit = a * TG.micro_light(h, amb)[..., None]
    lo = np.stack([TG.smooth(lit[..., i], f) for i in range(3)], -1)
    a = a * (lit.mean((0, 1)) / lo)
    if life:
        L = np.cbrt(lit.mean())                              # about OKLab's lightness
        a = a * np.exp(3.0 / L * drift(life)[..., None] * np.array([0.92, 1.0, 1.18]))
    return a


def press(a, h, f, limit, dark=None):
    """No spot of the tile may be the lightest or darkest: zoomed out, or at 4x, those line up as rows of dots. The
    brightness of spots up to f per tile is pressed softly under limit times its rms (dark: another limit for the
    darker side; in 8bpp the few darkest pixels of the sand came out as rows of orange dots)."""
    L = np.log((a * TG.micro_light(h)[..., None]).mean(-1))
    slow = TG.smooth(L, f) - L.mean()
    s = np.where(slow < 0, dark or limit, limit) * slow.std()
    return a * np.exp(s * np.tanh(slow / s) - slow)[..., None]


class Strokes:
    """Blades and twigs, painted as they stand on the screen (u to the right, up = away from the viewer), later ones
    over earlier ones, periodic over the tile. Lengths in 1x screen pixels."""
    def __init__(self):
        self.i, self.j, self.c = [], [], []

    def add(self, x, y, du, up, c, w=0.3, bend=0.0):
        """From world (x, y) by du sideways and up upwards; bend: how far the middle bows sideways."""
        n = max(4, int(math.hypot(du, up) / 0.05))
        t = np.linspace(0, 1, n)[:, None]
        s = np.linspace(-0.5, 0.5, max(3, int(w / 0.05)))[None, :] * w * (1 - 0.6 * t)
        u = du * t + bend * 4 * t * (1 - t) + s
        v = -up * t + 0 * s
        self.i.append(((x + (v - u / 2) / 2) * N / T).astype(int).ravel() % N)
        self.j.append(((y + (v + u / 2) / 2) * N / T).astype(int).ravel() % N)
        self.c.append(np.repeat(np.asarray(c)[None], n * s.shape[1], 0))

    def lay(self, a, amount=1.0):
        m, k = np.zeros((N, N)), np.zeros((N, N, 3))
        if self.i:
            i, j = np.concatenate(self.i), np.concatenate(self.j)
            k[i, j] = np.concatenate(self.c)
            m[i, j] = 1.0
        return mix(a, k, m * amount), m


def spread_points(seed, n):
    """n points spread evenly but without a lattice over the torus (best of several candidates)."""
    rng = np.random.default_rng(seed)
    P = np.zeros((n, 2))
    for i in range(n):
        q = rng.uniform(0, T, (12, 2))
        if i:
            d = np.abs(q[:, None] - P[None, :i])
            d = np.minimum(d, T - d)
            q = q[(d ** 2).sum(-1).min(1).argmax()][None]
        P[i] = q[0]
    return P


_field = {}


def cover_field():
    """Where plants hold the ground (high) and where the sand comes through first (low); ragged at the rims."""
    if 0 not in _field:
        f = TG.even_field(881, ((4.0, 8.0, 0.8), (8.0, 17.0, 0.7)), 1.0, 0.0)
        g = noise(882, 18.0, 50.0, aniso=1.8) + 0.6 * noise(214, 40.0, 120.0, aniso=3.5)
        f = f + 0.95 * g / g.std()
        _field[0] = f / f.std()
    return _field[0]


def at(f, x, y):
    return f[int(x * N / T) % N, int(y * N / T) % N]


def steppe_grass():
    """The closed sward: wormwood grey-green and olive, drier patches; quiet, small scales only."""
    g2 = TG.even_field(212, ((3.5, 7.0, 0.6), (7.0, 14.0, 0.8)), 1.3, 2.4)
    g3 = noise(213, 14.0, 32.0)
    blades = noise(214, 40.0, 120.0, aniso=3.5)
    fine = noise(215, 90.0, 200.0)
    a = mix(STP_A, STP_B, 0.5 + 0.25 * g3)
    a = mix(a, STP_DRY, sstep(-0.3, 2.0, g2 + 0.4 * g3) * 0.65)
    a = mix(a, WORM, sstep(0.0, 2.0, -g2 + 0.4 * noise(216, 10.0, 24.0)) * 0.6)
    a = a * (1.0 + 0.09 * blades + 0.05 * fine)[..., None]
    return a, 0.05 * g3 + 0.02 * blades + 0.005 * fine


def feather_grass(a, keep, n=380, seed=221, size=1.0):
    """Tufts of feather grass, all leaning a little with the wind, at fixed places wherever keep(x, y) allows."""
    st = Strokes()
    rng = np.random.default_rng(seed)
    pts = spread_points(seed, n)
    for x, y in pts[np.argsort(pts.sum(1))]:
        s = size * rng.uniform(0.7, 1.25)
        c = col(rng.choice(FEATHER))
        lean, r = rng.uniform(0.2, 0.7), rng.random()
        ok = keep(x, y) > r
        for _ in range(8):
            du, up, b, q = rng.uniform(-0.9, 0.9) + lean, rng.uniform(0.9, 2.0), rng.uniform(-0.2, 0.1), rng.uniform(0.7, 1.08)
            if ok:
                st.add(x + rng.uniform(-0.05, 0.05), y, du * s, up * s, c * q, 0.24, b * s)
    return st.lay(a, 0.58)[0]


def steppe():
    """Dry Central Asian steppe: feather grass over wormwood, loess showing in a few thin places."""
    return cover(0.92)


def loess():
    s2 = noise(222, 6.0, 16.0)
    s3 = noise(223, 30.0, 90.0)
    grit = noise(224, 120.0, 250.0)
    a = mix(LOESS, LOESS_L, 0.45 + 0.12 * s2)
    a = mix(a, LOESS_D, sstep(0.5, 1.7, -s2) * 0.3)
    a = a * (1.0 + 0.08 * s3 + 0.07 * grit)[..., None]
    rng = np.random.default_rng(225)
    pebble = rng.random((N, N)) > 0.997
    a[pebble] = col("#a09888") * (0.8 + 0.4 * rng.random((pebble.sum(), 1)))
    h = 0.05 * s2 + 0.04 * s3 + 0.02 * grit
    return level(a, h), h


def ripples(seed, kx, ky, spread):
    """Wind ripples: waves of about (kx, ky) crests per tile that wander, fork and run on over the tile edges. Only the
    phase of a narrow band of noise is used, so they are equally strong everywhere. -1..1, the lee side steeper."""
    fx, fy = TG._freq()
    w = np.random.default_rng(seed).standard_normal((N, N))
    z = np.fft.ifft2(np.fft.fft2(w) * np.exp(-((fx - kx) ** 2 + (fy - ky) ** 2) / (2 * spread ** 2)))
    p = np.angle(z)
    return (np.cos(p) + 0.35 * np.sin(2 * p)) / 1.2 * np.clip(np.abs(z) / np.abs(z).mean() * 2.0, 0, 1)


def loose_sand():
    """Blown sand between the plants of the steppe: long soft ripples with finer ones on them. (Over a whole desert they
    drew a wallpaper of streaks: that is sand().)"""
    r1 = ripples(233, 6, 4, 1.6)
    r2 = ripples(234, 14, 9, 2.2)
    tone = TG.even_field(232, ((4.0, 9.0, 0.7), (9.0, 18.0, 0.5)), 1.8, 2.5)
    grit = noise(235, 120.0, 250.0)
    a = mix(SAND, SAND_L, 0.45 + 0.27 * r1 + 0.13 * r2)
    a = mix(a, SAND_D, sstep(0.0, 2.2, -tone) * 0.35)
    coarse = sstep(0.0, 1.6, -drift(DRIFT_LOOSE) / 0.0123)                  # coarser, darker grains in the hollows
    a = a * (1.0 + (0.03 + 0.05 * coarse) * grit + (0.015 + 0.035 * coarse) * noise(236, 40.0, 100.0))[..., None]
    h = 0.04 * r1 + 0.02 * r2 + 0.004 * grit
    a = level(a, h, life=DRIFT_LOOSE)
    return press(a, h, 64.0, 1.7, 1.15), h


def sand():
    """Karakum sand: calm and pale. Fine wind ripples in soft patches that are finer than a pixel at 1x, coarser
    grains here and there, and no wave that is long or bold enough to be found again on the next tile."""
    fade = TG.even_field(237, ((3.0, 6.0, 0.7), (6.0, 12.0, 0.6)), 1.5, 2.0)
    r = 0.7 * warp(ripples(233, 17, 11, 2.4), 238, 0.30) + 0.3 * warp(ripples(234, 25, 9, 3.0), 240, 0.25)
    r = r * (0.65 + 0.35 * sstep(-1.0, 1.2, fade))
    tone = TG.even_field(232, ((4.0, 9.0, 0.6), (9.0, 20.0, 0.6)), 1.4, 2.5)
    grit = noise(235, 120.0, 250.0)
    grain = noise(241, 12.0, 34.0)                                          # about a 1x pixel: keeps the flat alive there
    a = mix(SAND, SAND_L, 0.42 + 0.21 * r + 0.15 * grain)
    a = mix(a, SAND_D, sstep(0.4, 2.6, -tone) * 0.10)
    coarse = sstep(0.0, 1.6, -fade)                                        # coarser, darker grains between the ripples
    a = a * (1.0 + (0.025 + 0.035 * coarse) * grit + (0.012 + 0.018 * coarse) * noise(236, 40.0, 100.0))[..., None]
    h = 0.018 * r + 0.004 * grit
    a = level(a, h, life=DRIFT_SAND)
    return press(a, h, 64.0, 1.7, 1.15), h


def cover(share):
    """Ground with this share of it under plants, the rest sand: 0.94 steppe, less for the desert's edge, 0 desert."""
    if share <= 0:
        return sand()
    closed = share > 0.9                                # the steppe; below that the edge of the desert
    sa, sh = loose_sand() if closed else sand()
    ga, gh = steppe_grass()
    f = cover_field()
    q = np.quantile(f, 1 - share)
    edge = 1 - sstep(0.75, 0.92, share)                 # 1 in the edge tiles: drier plants, in sand
    soil = mix(loess()[0], sa, np.full((N, N), 0.25 + 0.75 * edge))
    ga = mix(ga, STP_DRY * (ga.mean(-1, keepdims=True) / ga.mean()), np.full((N, N), 0.35 * edge))
    t = sstep(q - 0.7, q + 0.7, f) * (1 - 0.12 * edge)
    a, h = mix(soil, ga, t), sh * (1 - t) + gh * t
    a = feather_grass(a, lambda x, y: float(np.clip((at(TG.smooth(f, 24.0), x, y) - q) * 0.8 + 0.6, 0, 1)))
    k = sstep(0.0, 1.0, share)
    a = press(a, h, 26.0, 1.4)
    return level(a, h, life=[(1 - k) * p + k * q for p, q in zip(DRIFT_LOOSE if closed else DRIFT_SAND, DRIFT_STEPPE)]), h


def _in(rng, m=2.2):
    """A foot for a plant m units from the far edges; what stands there rises up the screen, so the near ones may be close."""
    return rng.uniform(m, T - 0.7 - 0.35 * m, 2)


def shade_spot(a, x, y, r, amt):
    """Soft shade at a plant's foot and a little behind it."""
    X, Y = grid()
    u, v = 2 * ((Y - y) - (X - x)), (X - x) + (Y - y)
    d = np.hypot((u - 0.35 * r) / (1.25 * r), (v + 0.05 * r) / (0.55 * r))
    return mix(a, a * np.array([0.36, 0.37, 0.42]), np.clip(1.25 - d, 0, 1) ** 1.2 * amt)


SAXAUL = ("#4f4a33", "#6f6b48", "#918d63", "#aca67d")          # shade to light: grey-green twigs
THORN = ("#4b4e2b", "#656938", "#83854c", "#9c9b64")           # camel thorn: greener, low


def bush(st, rng, x, y, r, kind):
    """A shrub of radius r (1x px): stems, then twigs from the back and the shade to the front and the light."""
    ramp = [col(c) for c in kind]
    high = 1.25 if kind is SAXAUL else 0.75
    wood = col("#5b4c3a")
    for _ in range(int(3 + r)):
        st.add(x, y, rng.uniform(-0.6, 0.6) * r, rng.uniform(0.4, 0.8) * r * high, wood * rng.uniform(0.8, 1.4), 0.34, rng.uniform(-0.3, 0.3))
    tw = []
    for _ in range(int(34 * r)):
        t, s = rng.uniform(0, 2 * math.pi), math.sqrt(rng.random())
        u, v = r * s * math.cos(t), r * high * (0.62 + 0.5 * s * math.sin(t))
        light = np.clip(0.5 * (v / (r * high)) - 0.34 * u / r + 0.30 + rng.normal(0, 0.16) + 0.1, 0, 0.999)
        tw.append((light, u, v))
    for light, u, v in sorted(tw):
        # (u, v) on the screen to a foot in the world
        st.add(x + (-v - u / 2) / 2, y + (-v + u / 2) / 2, 0.45 * u / r + rng.uniform(-0.4, 0.4), rng.uniform(0.35, 0.9),
               ramp[int(light * 4)] * rng.uniform(0.9, 1.1), 0.26, rng.uniform(-0.1, 0.1))


ROUGH_STEPPE = {   # variant: (saxaul, camel thorn, big tufts, bare ground): 0, 1 and 2 come twice as often, 0 is on every slope
    0: (0, 5, 26, 0.35), 1: (2, 2, 20, 0.55), 2: (1, 6, 34, 0.25), 3: (3, 3, 16, 0.7), 4: (0, 3, 14, 0.0)}


def rough_steppe(variant=0):
    """Rough steppe: tussocks of feather grass, camel thorn, saxaul on blown sand, and (variant 4) a takyr: a flat
    of pale clay, cracked into plates."""
    a, h = steppe()
    X, Y = grid()
    rng = np.random.default_rng(400 + variant)
    nsax, nthorn, ntuft, bare = ROUGH_STEPPE[variant]
    inside = TG._interior(X, Y, 1.4)
    sa, sh = loose_sand()
    b = sstep(0.0, 1.5, noise(401 + variant, 3.0, 8.0)) * inside * bare
    a, h = mix(a, sa, b), h * (1 - b) + sh * b
    pan = np.zeros((N, N))
    if variant == 4:
        d = np.hypot((X - 8.2) / 6.6, (Y - 7.6) / 5.4) + 0.24 * noise(407, 2.5, 6.0) + 0.09 * noise(408, 9.0, 24.0)
        d = np.where(inside > 0.7, d, 2.0)
        pan = sstep(1.06, 0.90, d)
        cr = _voronoi_cracks(87, 190)
        ta = TAKYR * (1 + 0.035 * noise(88, 8.0, 24.0) + 0.03 * noise(89, 60.0, 160.0))[..., None]
        ta = mix(ta, CRACK, sstep(0.16, 0.05, cr) * 0.8)
        a = mix(a, sa, sstep(1.3, 0.95, d) * 0.6)
        a, h = mix(a, ta, pan * 0.72), h * (1 - pan) - 0.03 * sstep(0.12, 0.03, cr) * pan
    st, spots = Strokes(), []
    def free(m=1.9):
        for _ in range(40):
            x, y = _in(rng, m)
            if at(pan, x, y) < 0.05 and all(math.hypot(x - p[0], y - p[1]) > 1.8 for p in spots):
                break
        return x, y
    for n, kind, lo, hi in ((nsax, SAXAUL, 3.2, 4.8), (nthorn, THORN, 1.5, 2.6)):
        for _ in range(n):
            r = rng.uniform(lo, hi)
            x, y = free(2.0 + 0.55 * r)
            spots.append((x, y, r, kind))
    for x, y, r, kind in spots:
        a = shade_spot(a, x, y, r, 0.7)
    todo = [(x + y, x, y, r, kind) for x, y, r, kind in spots]
    for _ in range(ntuft):
        x, y = free()
        todo.append((x + y, x, y, 0, None))
    for _, x, y, r, kind in sorted(todo, key=lambda e: e[0]):
        if kind:
            bush(st, rng, x, y, r, kind)
            continue
        c = col(rng.choice(FEATHER))
        s = rng.uniform(1.0, 1.7)
        for i in range(16):
            st.add(x + rng.uniform(-0.1, 0.1), y + rng.uniform(-0.1, 0.1), (rng.uniform(-1.1, 1.1) + 0.4) * s,
                   rng.uniform(0.8, 1.7) * s, c * (0.55 if i < 5 else rng.uniform(0.8, 1.15)), 0.26, rng.uniform(-0.25, 0.1) * s)
    return st.lay(a, 0.95)[0], h


# Rocky land of the south: low ledges of layered sandstone, half sunk in blown sand, with their scree (terrain_rough.ledge, shard).
# The desert has one picture per slope (the overlay on the sand), the steppe two; so no ledge is much larger than the others.
# All beds of the land rise the same way, as they do in nature: that ties the outcrops of a field together.
RISE = 0.45
LEDGE = 0.85                                                       # stones from this radius on are outcrops, below it scree
SANDSTONE = {"desert": (1.35, 1.3, 1.3, 1.25, 1.2, 1.15, 1.1, 1.0, 0.9, 0.65, 0.55, 0.5, 0.45, 0.4, 0.4, 0.35, 0.3, 0.3, 0.25, 0.25, 0.22, 0.22, 0.2, 0.2),
             "t_rocks": (1.45, 1.4, 1.3, 1.2, 1.05, 0.9, 0.65, 0.55, 0.5, 0.4, 0.4, 0.35, 0.3, 0.3, 0.25, 0.22, 0.2),
             "t_rocksb": (1.45, 1.35, 1.25, 1.15, 1.0, 0.9, 0.6, 0.5, 0.45, 0.45, 0.35, 0.35, 0.3, 0.25, 0.25, 0.22, 0.2)}



FLAT_PICK = {"desert": (61700, 13986), "t_rocks": (100800, 15540), "t_rocksb": (100600, 15540)}     # seeds of the flat tiles: best of 18 at 1x (terrain_rough.stones)


def outcrops(k, name):
    import terrain_rough as R
    seed = {"desert": 1900, "t_rocks": 2000, "t_rocksb": 2100}[name] + (k or FLAT_PICK[name][0])
    return R.scatter(seed, SANDSTONE[name], (0.55, 0.80), 1.3, outcrops(k, "t_rocks") if name == "t_rocksb" else (), 0.3, R.steep(k))


def sandstone_layer(k, w1, h1, xo, yo, name):
    """The outcrops and scree of slope k as a 4x layer: straight linear colour and coverage."""
    import terrain_rough as R
    cv = R.Canvas(k, w1, h1, xo, yo)
    rng = np.random.default_rng(3741 + 100 * len(name) + (k or FLAT_PICK[name][1]))
    near = R._near([(x, y) for x, y, r, _ in outcrops(k, name) if r > 0.5], 2.4)
    for x, y in R._spots(rng, 70, 0.15, 0.15, 0.4, where=lambda x, y: 0.25 + 0.75 * near(x, y)):
        R.pebble(cv, rng, x, y, rng.uniform(0.08, 0.20))
    for x, y, r, high in sorted(outcrops(k, name), key=lambda i: i[0] + i[1]):
        if r >= LEDGE:
            R.ledge(cv, rng, x, y, r, high, RISE)
        else:
            R.shard(cv, rng, x, y, r, high)
    return _layer(cv)


def sand_skirt(k, name):
    """The sand the wind heaps against the outcrops: a soft apron, widest in front. 0..1 per texel."""
    X, Y = grid()
    rag = 0.20 * noise(455, 5.0, 14.0) + 0.06 * noise(456, 20.0, 50.0)
    out = np.zeros((N, N))
    for x, y, r, high in outcrops(k, name):
        d = np.hypot((X - x - 0.25 * r) + 0.25 * (Y - y), Y - y - 0.35 * r) / (1.15 * r + 0.55)
        out = np.maximum(out, sstep(1.25, 0.6, d + rag) * min(1.0, 0.45 + 0.5 * r))
    return out * TG._interior(X, Y, 1.0)


def rocks_steppe(k=0, name="t_rocks"):
    """The ground of rocky steppe: blown sand and thin loess round the outcrops, which paint() draws on it."""
    a, h = steppe()
    la, _ = loess()
    t = sand_skirt(k, name)
    a = mix(a, mix(la, sand()[0], np.full((N, N), 0.75)), t * 0.8)
    return a * (1 - 0.8 * contact_shade(outcrops(k, name)))[..., None], h * (1 - t)


def _voronoi_cracks(seed, n=70):
    """Periodic polygon crack network: distance to the second nearest minus the nearest seed."""
    rng = np.random.default_rng(seed)
    pts = rng.uniform(0, T, (n, 2))
    X, Y = grid()
    d1 = np.full((N, N), 1e9)
    d2 = np.full((N, N), 1e9)
    for px, py in pts:
        dx = np.abs(X - px)
        dx = np.minimum(dx, T - dx)
        dy = np.abs(Y - py)
        dy = np.minimum(dy, T - dy)
        d = np.hypot(dx, dy)
        d2 = np.where(d < d1, d1, np.minimum(d2, d))
        d1 = np.minimum(d1, d)
    return d2 - d1


DESERT_COVER = (0.7, 0.5, 0.24, 0.0)       # plants on desert 1/4 .. 4/4 (the game shows 2/4 along every border, 4/4 inside)


def desert(d):
    return cover(DESERT_COVER[d])


TG.MATERIALS.update({
    "a_grass": tundra,
    "a_bare1": lambda: TG.regrowth(1 / 3, tundra, lambda: TG.soil(calm=0.35)),
    "a_bare2": lambda: TG.regrowth(2 / 3, tundra, lambda: TG.soil(calm=0.35)),
    "a_rocks": rocks_tundra, "a_rocksb": lambda k=0: rocks_tundra(k, "a_rocksb"),
    "t_grass": steppe,
    "t_bare1": lambda: TG.regrowth(1 / 3, steppe, loess),
    "t_bare2": lambda: TG.regrowth(2 / 3, steppe, loess),
    "t_rocks": rocks_steppe, "t_rocksb": lambda k=0: rocks_steppe(k, "t_rocksb"),
})
for _i in range(5):
    TG.MATERIALS["a_rough%d" % _i] = (lambda v: lambda: rough_tundra(v))(_i)
    TG.MATERIALS["t_rough%d" % _i] = (lambda v: lambda: rough_steppe(v))(_i)
    TG.AMB["a_rough%d" % _i] = TG.AMB["t_rough%d" % _i] = 0.35
for _d in range(4):
    TG.MATERIALS["snow%d" % _d] = (lambda f: lambda: snow(f))((_d + 1) / 4 if _d < 3 else 1.0)
    TG.MATERIALS["desert%d" % _d] = (lambda d: lambda: desert(d))(_d)
# sunlit snow slopes: capped short of white, with blue-grey wind ripples (critic N10)
TG.LIT_CAP.update({"snow0": 0.3, "snow1": 0.3, "snow2": 0.28, "snow3": 0.17})
# sunlit sand would burn out to white, and sunlit steppe came out as pale as sand, which means desert
TG.LIT_CAP.update({m: 0.42 for m in ["t_grass", "t_bare1", "t_bare2"] + ["t_rough%d" % _i for _i in range(5)]
                   + ["%s@%d" % (_m, _i) for _m in ("t_rocks", "t_rocksb") for _i in range(19)]})
TG.LIT_CAP.update({"desert%d" % _i: 0.42 for _i in range(4)})
TG.CAP_CREASE.update({0.3: 0.6, 0.28: 0.5, 0.17: 0.42})
_BLUE = (0.70, 0.77, 0.86)
TG.SLOPE_STREAKS.update({"snow1": (0.2, _BLUE), "snow2": (0.4, _BLUE), "snow3": (0.55, _BLUE)})
# the snow stages in the order of height: on a slope each height level brings the next one (terrain_gen.HEIGHT_LEVELS)
_LEVELS = ["snow0", "snow1", "snow2", "snow3"]
TG.HEIGHT_LEVELS.update({m: _LEVELS[i:] for i, m in enumerate(_LEVELS[:3])})
TG.ROCKY.update(("a_rocks", "a_rocksb", "t_rocks", "t_rocksb"))


# --------------------------------------------------------------------------- 8bpp: pattern dither

def _lab(rgb):
    """CIE Lab of sRGB rows (n, 3), as palettize.lab."""
    c = np.clip(rgb, 0, 255) / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    x = (c @ np.array([0.4124, 0.3576, 0.1805])) / 0.9505
    y = c @ np.array([0.2126, 0.7152, 0.0722])
    z = (c @ np.array([0.0193, 0.1192, 0.9505])) / 1.089
    f = lambda t: np.where(t > 0.008856, np.cbrt(t), 7.787 * t + 16 / 116)
    fx, fy, fz = f(x), f(y), f(z)
    return np.stack([116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)], -1)


def dither_pattern(sid, rgba, xo, yo, mult=0.5, max_chroma=40, min_chroma=0, hues=None):
    """8bpp sprite by Knoll pattern dithering on the screen-aligned 4x4 Bayer matrix: each pixel
    picks from a mix of palette colours whose average is its colour, so an olive that the DOS
    palette lacks comes out as olive (green + khaki + brown) instead of the nearest brown. Ordered
    and aligned to the screen like terrain_gen.dither8, so neighbouring tiles continue the pattern.
    hues=(lo, hi): only palette colours of that Lab hue angle (degrees), so a dark
    shaded brown is not mixed from orange and teal (fields)."""
    import palettize as P
    from PIL import Image
    allowed = np.array([i for i in range(256) if i not in P.NOT_FOR_ART and i not in P.CC
                        and min_chroma <= math.hypot(P.PLAB[i][1], P.PLAB[i][2]) < max_chroma
                        and (hues is None
                             or hues[0] <= math.degrees(math.atan2(P.PLAB[i][2], P.PLAB[i][1])) % 360 <= hues[1])])
    pal = np.array(P.PAL, dtype=float).reshape(256, 3)[allowed]
    plab = _lab(pal)
    plum = pal @ np.array([0.299, 0.587, 0.114])
    small = Image.fromarray(rgba, "RGBA").convert("RGBa").resize((rgba.shape[1] // TG.SS, rgba.shape[0] // TG.SS),
                                                                 Image.BOX).convert("RGBA")
    s = np.array(small).astype(float)
    h, w = s.shape[:2]
    tgt = s[..., :3].reshape(-1, 3)
    err = np.zeros_like(tgt)
    K = 16
    cand = np.zeros((tgt.shape[0], K), int)
    for k in range(K):
        att = np.clip(tgt + err * mult, 0, 255)
        d = ((_lab(att)[:, None, :] - plab[None, :, :]) ** 2).sum(-1)
        c = d.argmin(1)
        cand[:, k] = c
        err += tgt - pal[c]
    order = np.argsort(plum[cand], 1, kind="stable")
    cand = np.take_along_axis(cand, order, 1)
    jj, ii = np.mgrid[0:h, 0:w]
    bay = (TG.BAYER[(jj + yo) % 4, (ii + xo) % 4] + 0.47) * 16       # 0..15
    pick = cand[np.arange(cand.shape[0]), bay.reshape(-1).astype(int)]
    idx = allowed[pick].reshape(h, w)
    idx[s[..., 3] < 128] = 0
    out = Image.fromarray(idx.astype(np.uint8), "P")
    out.putpalette(P.PAL)
    out.save(os.path.join(ROOT, "sprites", "soviet", "png", "%d.png" % sid), transparency=0)
    return w, h


def main():
    import jobs
    want = set(sys.argv[1:])
    G = [j for j in jobs.JOBS if j["model"] == "climate_ground"]
    import sgfx_env
    sgfx_env.known(want, (j["id"] for j in G), (j["args"]["mat"] for j in G))
    todo = [j for j in jobs.JOBS if j["model"] == "climate_ground" and
            (not want or str(j["id"]) in want or j["args"]["mat"] in want)]
    done = []
    for j in todo:
        rgba, xo, yo = paint(j["args"]["mat"], j["args"]["slope"])
        TG.write_canvas(j["id"], rgba, xo, yo)
        done.append((j, rgba, xo, yo))
        print("painted", j["id"], j["args"], flush=True)
    if not done:
        return
    py = sys.executable
    subprocess.run([py, os.path.join(HERE, "palettize.py"), TG.RDIR] + [str(j["id"]) for j, *_ in done],
                   check=True, stdout=subprocess.DEVNULL)
    for j, rgba, xo, yo in done:
        m = json.load(open(os.path.join(ROOT, "sprites", "soviet", "meta", "%d.json" % j["id"])))
        # dust and loess: no neutral greys (shaded sand would turn blue-grey)
        tropic = j["args"]["mat"].startswith(("t_", "desert"))
        if j["args"]["mat"].startswith("field"):     # farmland: browns and khaki, greens for the crop
            green = j["args"]["mat"] in ("field1", "field2", "field3", "field4")
            w, h = dither_pattern(j["id"], rgba, xo, yo, mult=0.35, hues=(40, 135 if green else 95), min_chroma=10)
        else:
            w, h = dither_pattern(j["id"], rgba, xo, yo, min_chroma=10 if tropic else 0)
        assert tuple(m["base"][:4]) == (w, h, xo, yo), (j["id"], m["base"], (w, h, xo, yo))
    subprocess.run([py, os.path.join(HERE, "climate_pnml.py")], check=True)
    print("done", len(done))


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
