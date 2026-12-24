#!/usr/bin/env python3
"""climate_terrain.py [ID|MATERIAL ...] - ground tiles of the sub-arctic and sub-tropical climates.

Painted like terrain_gen.py (periodic 16 x 16 textures on OpenTTD's exact slope geometry, OpenGFX's
outlines, ordered dither at 8bpp); this module only adds the climate materials and processes the
jobs with model "climate_ground" (listed in climate_jobs_terrain.py):

* sub-arctic (Norilsk, Yakutsk): tundra grass (olive-brown sedge, moss, pale lichen, dwarf shrub),
  its regrowth stages, rough tundra (tussocks, dwarf birch and willow, peat pools), lichen-covered
  granite, and the four snow densities. Quarter and half snow lie in the hollows of one shared field:
  half snow covers everything quarter snow does, so the snow line steps rather than flickers.
* sub-tropical (Uzbek / Turkmen SSR): feather-grass and wormwood steppe, its regrowth stages, rough
  steppe (camel thorn, saxaul on blown sand, a takyr), limestone rubble, and the desert: rippled Karakum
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

TUN_A, TUN_B, TUN_DRY, TUN_DARK = col("#5b5f40"), col("#636445"), col("#7e7657"), col("#43462f")
LICHEN, SHRUB, MOSS = col("#a2a38a"), col("#5a4538"), col("#55623a")


def tundra():
    """Tundra sedge and moss: browner and patchier than the temperate steppe grass, pale lichen
    specks and dark dwarf-shrub dots; small-scale only (it repeats on every tile)."""
    g2 = noise(112, 4.0, 9.0)
    g3 = noise(113, 12.0, 26.0)
    blades = noise(114, 40.0, 120.0, aniso=3.0)
    fine = noise(115, 90.0, 200.0)
    a = mix(TUN_A, TUN_B, 0.5 + 0.25 * g2)
    a = mix(a, TUN_DRY, sstep(0.1, 2.0, 0.5 * g2 + 0.8 * g3) * 0.55)
    a = mix(a, TUN_DARK, sstep(0.0, 2.0, -0.4 * g2 - 0.7 * g3) * 0.6)
    a = mix(a, MOSS, sstep(0.6, 1.8, noise(116, 6.0, 14.0)) * 0.45)
    lich = noise(117, 45.0, 130.0)
    a = mix(a, LICHEN, sstep(1.5, 2.3, lich) * 0.75)
    shrub = noise(118, 16.0, 40.0)
    a = mix(a, SHRUB, sstep(1.6, 2.3, shrub) * 0.7)
    a = a * (1.0 + 0.10 * blades + 0.05 * fine)[..., None]
    h = 0.07 * g3 + 0.02 * blades + 0.005 * fine + 0.06 * np.clip(shrub - 1.6, 0, None)
    return a, h


def _scatter(rng, n, lo=1.8, hi=14.2):
    return [(rng.uniform(lo, hi), rng.uniform(lo, hi)) for _ in range(n)]


def rough_tundra(variant=0):
    """Rough tundra: cotton-grass tussocks, dwarf birch / willow scrub, a peat pool."""
    a, h = tundra()
    rng = np.random.default_rng(300 + variant)
    X, Y = grid()
    wet = sstep(0.6, 1.6, noise(301 + variant, 5.0, 12.0)) * TG._interior(X, Y, 2.0)
    a = mix(a, col("#4a4632"), wet * 0.55)                    # boggy dark patches
    blades = noise(114, 40.0, 120.0, aniso=3.0)
    for cx, cy in _scatter(rng, 30):
        r = rng.uniform(0.3, 0.65)
        m = np.clip(1 - np.hypot(X - cx, Y - cy) / r, 0, 1)
        h = np.maximum(h, 0.4 * r * m ** 0.7 + 0.03 * blades * (m > 0))
        c = rng.choice(["#857c58", "#4c4e30", "#9a9884"])     # straw sedge, green, cotton-grass
        a = mix(a, col(c), (m > 0.05) * 0.8)
    leaf = noise(305, 25.0, 70.0)
    for _ in range(rng.integers(3, 5)):                        # dwarf birch: rusty; willow: grey-green
        cx, cy = rng.uniform(3, 13, 2)
        r = rng.uniform(0.8, 1.4)
        m = np.clip(1 - np.hypot(X - cx, Y - cy) / r + 0.2 * leaf, 0, 1)
        h = np.maximum(h, 0.8 * r * np.sqrt(m))
        c = col("#4c3e2e") if rng.random() < 0.5 else col("#44502e")
        a = mix(a, c * (1 + 0.25 * leaf)[..., None], (m > 0.02) * 1.0)
    if variant in (1, 3, 4):                                   # peat pool
        cx, cy = rng.uniform(5, 11, 2)
        d = np.hypot((X - cx) / 1.7, (Y - cy) / 1.1) + 0.15 * noise(307, 4.0, 10.0)
        w = d < 1.0
        rim = (d >= 1.0) & (d < 1.4)
        a = mix(a, col("#3c3628"), rim * 0.85)
        a[w] = col("#4c5660") * (0.9 + 0.1 * noise(308, 20.0, 60.0)[w])[..., None]
        h = np.where(w, -0.05, h)
    return a, h


def rocks_tundra(k=0):
    """Frost-shattered granite, grey with moss and pale map lichen, in thin tundra."""
    a, h = tundra()
    sa, _ = TG.soil()
    X, Y = grid()
    bare = sstep(0.5, 1.6, noise(351, 4.0, 9.0)) * TG._interior(X, Y, 2.5)
    a = mix(a, mix(sa, col("#77746c"), np.full(bare.shape, 0.6)), bare * 0.5)
    rng = np.random.default_rng(3520 + k)
    st = TG._scatter_stones(rng, 2 + k % 2, 6, 34)
    return TG.granite(a, h, st, rng, "#83817d", "#595856", ("#646a48", "#a3a37e"), seed=353)


SNOW, SNOW_SH, SNOW_DIRTY = col("#dfe2e4"), col("#aeb8c4"), col("#c3c1b8")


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


# Snow cover per density (critic N2, critic3 M1). OpenTTD has one sprite per density and slope, so whatever has
# an outline inside the tile is stamped over the whole map: bold patches read as camouflage, and crumbs too fine
# for the eye average out to the grey of concrete. Two things avoid both:
# * hue, not brightness: the sedge that sticks out is dry and straw-olive (STRAW), the snow slightly blue
#   (SNOW_THIN) and not quite covering, so the two stay apart at 1x although their brightness differs little;
# * quarter, half and three-quarter snow lie in soft drifts of one shared field (snow_field), 1/10 .. 1/5 of a tile across, which run on
#   over the tile edges and are equally many and equally bold everywhere on the tile, so no spot shows as a motif.
# Three-quarter snow is the same field again, filled up until only the last gaps show sedge, with nearly the full
# snow's own texture between them, so it fades into both neighbours (critic 4, M1: a closed grey cover drew hard bands
# round every hilltop and looked like concrete on plateaus).
SNOW_LOOK = {   # density: (share of the ground under drifts, softness of their edges, snow in their middle, straw, thinness)
    0.25: (0.14, 1.0, 0.36, 0.3, 0.8),
    0.5: (0.42, 1.3, 0.68, 0.7, 0.8),
    0.75: (0.82, 1.4, 0.94, 1.0, 0.35),
}
SNOW_FIELD = dict(seed=874, bands=((2.6, 5.0, 0.85), (5.0, 10.0, 0.55)), aniso=1.1, ang=0.8, ragged=0.9)
STRAW, SNOW_THIN = col("#86834a"), col("#d3dbe4")


def snow_field():
    """Where the first snow lies: terrain_gen.even_field, with ragged edges: the snow is caught by the sedge."""
    p = SNOW_FIELD
    g = 0.8 * noise(177, 24.0, 60.0) - 0.5 * noise(114, 40.0, 120.0, aniso=3.0)
    return TG.even_field(p["seed"], p["bands"], p["aniso"], p["ang"]) + p["ragged"] * g / g.std()


def snow_cover(frac):
    """Snow layer (albedo, height) and its coverage 0..1 for snow density frac."""
    if frac >= 1:
        t = np.ones((N, N))
    else:
        share, soft, top = SNOW_LOOK[frac][:3]
        f = snow_field()
        q = np.quantile(f, 1 - share)
        t = top * sstep(q - soft, q + soft, f)
    drift = noise(74, 5.0, 14.0, aniso=3.0, along=(1, -1))           # wind-packed drifts
    ripple = noise(75, 30.0, 70.0, aniso=4.0, along=(1, -1))         # sastrugi
    fine = noise(76, 90.0, 220.0)
    sa = mix(SNOW, SNOW_SH, sstep(0.3, 2.2, -drift) * 0.45)
    sa = mix(sa, SNOW_DIRTY, sstep(0.8, 2.2, noise(77, 2.0, 6.0)) * 0.35)   # grimy, wind-blown dust
    sa = sa * (1.0 + 0.018 * ripple + 0.02 * fine)[..., None]
    sh = 0.06 * drift + 0.015 * ripple + 0.14
    return sa, sh, t


def snow(frac):
    ga, gh = tundra()
    sa, sh, t = snow_cover(frac)
    if frac in SNOW_LOOK:
        lum = ga.mean(-1, keepdims=True) / ga.mean()
        ga = mix(ga, STRAW * lum ** 0.8, np.full(t.shape, SNOW_LOOK[frac][3]))
        sa = mix(sa, SNOW_THIN, np.full(t.shape, SNOW_LOOK[frac][4]))       # thin snow: no wind-packed ripples yet
    a = mix(ga, sa, t)
    h = gh * (1 - 0.6 * t) + sh * t
    return a, h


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
DRIFT_SAND, DRIFT_STEPPE = (0.0072, 0.0100), (0.0052, 0.0055)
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


def even_points(seed, n):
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
    pts = even_points(seed, n)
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


def sand():
    """Karakum sand: pale warm grey-yellow, long soft ripples with finer ones on them."""
    r1 = ripples(233, 6, 4, 1.6)
    r2 = ripples(234, 14, 9, 2.2)
    tone = TG.even_field(232, ((4.0, 9.0, 0.7), (9.0, 18.0, 0.5)), 1.8, 2.5)
    grit = noise(235, 120.0, 250.0)
    a = mix(SAND, SAND_L, 0.45 + 0.27 * r1 + 0.13 * r2)
    a = mix(a, SAND_D, sstep(0.0, 2.2, -tone) * 0.35)
    coarse = sstep(0.0, 1.6, -drift(DRIFT_SAND) / 0.0123)                  # coarser, darker grains in the hollows
    a = a * (1.0 + (0.03 + 0.05 * coarse) * grit + (0.015 + 0.035 * coarse) * noise(236, 40.0, 100.0))[..., None]
    h = 0.04 * r1 + 0.02 * r2 + 0.004 * grit
    a = level(a, h, life=DRIFT_SAND)
    return press(a, h, 64.0, 1.7, 1.15), h


def cover(share):
    """Ground with this share of it under plants, the rest sand: 0.94 steppe, less for the desert's edge, 0 desert."""
    sa, sh = sand()
    if share <= 0:
        return sa, sh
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
    return level(a, h, life=[(1 - k) * p + k * q for p, q in zip(DRIFT_SAND, DRIFT_STEPPE)]), h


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


ROUGH = {   # variant: (saxaul, camel thorn, big tufts, bare ground): 0, 1 and 2 come twice as often, 0 is on every slope
    0: (0, 5, 26, 0.35), 1: (2, 2, 20, 0.55), 2: (1, 6, 34, 0.25), 3: (3, 3, 16, 0.7), 4: (0, 3, 14, 0.0)}


def rough_steppe(variant=0):
    """Rough steppe: tussocks of feather grass, camel thorn, saxaul on blown sand, and (variant 4) a takyr: a flat
    of pale clay, cracked into plates."""
    a, h = steppe()
    X, Y = grid()
    rng = np.random.default_rng(400 + variant)
    nsax, nthorn, ntuft, bare = ROUGH[variant]
    inside = TG._interior(X, Y, 1.4)
    sa, sh = sand()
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


SANDSTONE, SANDSTONE_DK = "#a8906a", "#6f5c42"


def rocks_steppe(k=0):
    """Ochre limestone and sandstone blocks on bare loess, sparse steppe in between."""
    a, h = steppe()
    la, _ = loess()
    X, Y = grid()
    bare = sstep(0.0, 1.2, noise(451, 4.0, 9.0)) * TG._interior(X, Y, 2.5)
    a = mix(a, mix(la, sand()[0], np.full((N, N), 0.6)), bare * 0.6)
    rng = np.random.default_rng(4520 + k)
    st = TG._scatter_stones(rng, 3 + k % 2, 7, 34)
    return TG.granite(a, h, st, rng, "#a69a76", "#6f654b", ("#7c7a50",), 0.6, seed=453)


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
    "a_rocks": rocks_tundra,
    "t_grass": steppe,
    "t_bare1": lambda: TG.regrowth(1 / 3, steppe, loess),
    "t_bare2": lambda: TG.regrowth(2 / 3, steppe, loess),
    "t_rocks": rocks_steppe,
})
for _i in range(5):
    TG.MATERIALS["a_rough%d" % _i] = (lambda v: lambda: rough_tundra(v))(_i)
    TG.MATERIALS["t_rough%d" % _i] = (lambda v: lambda: rough_steppe(v))(_i)
    TG.AMB["a_rough%d" % _i] = TG.AMB["t_rough%d" % _i] = 0.35
for _d in range(4):
    TG.MATERIALS["snow%d" % _d] = (lambda f: lambda: snow(f))((_d + 1) / 4 if _d < 3 else 1.0)
    TG.MATERIALS["desert%d" % _d] = (lambda d: lambda: desert(d))(_d)
# sunlit snow slopes: capped short of white, with blue-grey wind ripples (critic N10)
TG.LIT_CAP.update({"snow0": 0.75, "snow1": 0.38, "snow2": 0.28, "snow3": 0.17})
# sunlit sand would burn out to white, and sunlit steppe came out as pale as sand, which means desert
TG.LIT_CAP.update({m: 0.66 for m in ["t_grass", "t_bare1", "t_bare2"] + ["t_rough%d" % _i for _i in range(5)]
                   + ["t_rocks@%d" % _i for _i in range(19)]})
TG.LIT_CAP.update({"desert0": 0.6, "desert1": 0.52, "desert2": 0.46, "desert3": 0.42})
_BLUE = (0.70, 0.77, 0.86)
TG.SLOPE_STREAKS.update({"snow1": (0.4, _BLUE), "snow2": (0.7, _BLUE), "snow3": (0.9, _BLUE)})
TG.ROCKY.update(("a_rocks", "t_rocks"))
TG.AMB.update({"a_rocks": 0.25, "t_rocks": 0.25})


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
    todo = [j for j in jobs.JOBS if j["model"] == "climate_ground" and
            (not want or str(j["id"]) in want or j["args"]["mat"] in want)]
    done = []
    for j in todo:
        rgba, xo, yo = TG.paint(j["args"]["mat"], j["args"]["slope"])
        TG.write_canvas(j["id"], rgba, xo, yo)
        done.append((j, rgba, xo, yo))
        print("painted", j["id"], j["args"], flush=True)
    if not done:
        return
    py = os.path.join(ROOT, ".venv", "bin", "python")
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
    main()
