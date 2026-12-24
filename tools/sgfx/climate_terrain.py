#!/usr/bin/env python3
"""climate_terrain.py [ID|MATERIAL ...] - ground tiles of the sub-arctic and sub-tropical climates.

Painted like terrain_gen.py (periodic 16 x 16 textures on OpenTTD's exact slope geometry, OpenGFX's
outlines, ordered dither at 8bpp); this module only adds the climate materials and processes the
jobs with model "climate_ground" (listed in climate_jobs_terrain.py):

* sub-arctic (Norilsk, Yakutsk): tundra grass (olive-brown sedge, moss, pale lichen, dwarf shrub),
  its regrowth stages, rough tundra (tussocks, dwarf birch and willow, peat pools), lichen-covered
  granite, and the four snow densities. Quarter and half snow lie in the hollows of one shared field:
  half snow covers everything quarter snow does, so the snow line steps rather than flickers.
* sub-tropical (Uzbek / Turkmen SSR): dry wormwood steppe grass on loess, its regrowth stages,
  rough steppe (feather grass, camel thorn), ochre limestone rubble, and semi-desert .. desert:
  sand (with wind ripples) eats into the steppe in the same shared-field way, and the full desert
  has pale takyr clay pans with polygon cracks.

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


def regrow(frac, grassf, soilf, young_col, seed=31):
    """Cleared land with frac (1/3, 2/3) grown over (terrain_gen.regrowth with other materials)."""
    ga, gh = grassf()
    sa, sh = soilf()
    amt = 0.75 * noise(seed, 3.0) + 0.45 * noise(seed + 1, 8.0, 20.0) + 0.15 * noise(seed + 2, 30.0, 60.0)
    q = np.quantile(amt, 1 - frac)
    t = sstep(q - 0.18, q + 0.18, amt)
    a = mix(sa, ga, t)
    young = sstep(q - 0.6, q, amt) * (1 - t) * 0.45
    a = mix(a, mix(ga, young_col, np.full(t.shape, 0.4)), young)
    return a, sh * (1 - t) + gh * t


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
WINTER_GROUND = col("#878070")       # dead sedge under the snow: frost-greyed, grey-brown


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
# * quarter and half snow lie in soft drifts of one shared field (snow_field), 1/10 .. 1/5 of a tile across, which run on
#   over the tile edges and are equally many and equally bold everywhere on the tile, so no spot shows as a motif.
# Three-quarter snow is a closed cover with sedge poking through in small crumbs (SNOW_GRAIN).
SNOW_LOOK = {   # density: (share of the ground under drifts, softness of their edges, snow in their middle, straw)
    0.25: (0.14, 1.0, 0.36, 0.3),
    0.5: (0.42, 1.3, 0.68, 0.7),
}
SNOW_FIELD = dict(seed=623, bands=((2.6, 5.0, 0.85), (5.0, 10.0, 0.55)), aniso=1.1, ang=0.8, ragged=0.9)
SNOW_COVER, SNOW_DRIFT, SNOW_GRAIN = 0.63, 0.065, 0.24          # three-quarter snow
STRAW, SNOW_THIN = col("#86834a"), col("#d3dbe4")


def snow_drifts():
    """Soft drift field, unit variance and bounded (no lone peaks that would show as a spot per tile).
    The 1-cycle waves are weak: they are what lines up as a lattice across the map."""
    f = 0.5 * noise(171, 1.5, 3.2) + 0.5 * noise(172, 2.5, 5.0) + 0.25 * noise(176, 5.0, 11.0)
    f = f / f.std()
    f = np.tanh(0.8 * f)
    f = f - f.mean()
    return f / f.std()


def _band(seed, lo, hi, aniso, ang):
    """Periodic noise around lo..hi cycles per tile without the 1-cycle waves, stretched by aniso along ang."""
    wn = np.random.default_rng(seed).standard_normal((N, N))
    kx, ky = TG._freq()
    ka = kx * math.cos(ang) + ky * math.sin(ang)
    kb = -kx * math.sin(ang) + ky * math.cos(ang)
    k = np.maximum(np.sqrt((ka * aniso) ** 2 + (kb / aniso ** 0.3) ** 2), 1e-6)
    filt = np.exp(-(np.log(k / math.sqrt(lo * hi)) / math.log(hi / lo) * 1.7) ** 2) * (np.hypot(kx, ky) > 1.5)
    f = np.real(np.fft.ifft2(np.fft.fft2(wn) * filt))
    return f / f.std()


def snow_field():
    """Where the first snow lies: drifts evened out in number and boldness over the tile (local mean and
    contrast are equalised), so that a hundred tiles side by side show no spot that stands out in each."""
    p = SNOW_FIELD
    f = sum(w * _band(p["seed"] + 31 * i, lo, hi, p["aniso"], p["ang"]) for i, (lo, hi, w) in enumerate(p["bands"]))
    for _ in range(6):
        f = f - TG.smooth(f, 2.2)
        f = f / np.sqrt(np.maximum(TG.smooth(f * f, 2.2), 1e-3))
    f = f / f.std()
    # ragged edges: the snow is caught by the sedge
    g = 0.8 * noise(177, 24.0, 60.0) - 0.5 * noise(114, 40.0, 120.0, aniso=3.0)
    return f + p["ragged"] * g / g.std()


def snow_cover(frac):
    """Snow layer (albedo, height) and its coverage 0..1 for snow density frac."""
    if frac >= 1:
        t = np.ones((N, N))
    elif frac in SNOW_LOOK:
        share, soft, top, _ = SNOW_LOOK[frac]
        f = snow_field()
        q = np.quantile(f, 1 - share)
        t = top * sstep(q - soft, q + soft, f)
    else:
        # crumbs: caught by the tundra's own sedge and tussocks, a little longer across the wind
        grain = noise(177, 24.0, 60.0, aniso=1.8, along=(1, -1)) - 0.5 * noise(114, 40.0, 120.0, aniso=3.0)
        t = np.clip(SNOW_COVER + SNOW_DRIFT * snow_drifts() + SNOW_GRAIN * np.tanh(1.2 * grain), 0, 1)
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
        sa = mix(sa, SNOW_THIN, np.full(t.shape, 0.8))       # thin snow: no wind-packed ripples yet
    elif frac < 1:
        # the ground under the snow is winter tundra: the sedge a little frost-greyed
        ga = mix(ga, WINTER_GROUND, np.full(t.shape, 0.4 * frac))
        sa = mix(sa, SNOW, np.full(t.shape, 0.5))
    a = mix(ga, sa, t)
    h = gh * (1 - 0.6 * t) + sh * t
    return a, h


# --------------------------------------------------------------------------- sub-tropical

STP_A, STP_B, STP_DRY, WORM = col("#6a6743"), col("#736e49"), col("#8e8259"), col("#71765c")
LOESS, LOESS_L, LOESS_D = col("#8a7656"), col("#9e8a66"), col("#6c5c44")


def steppe():
    """Dry Central Asian steppe: wormwood grey-green, straw, sparse enough to show loess."""
    g2 = noise(212, 4.0, 9.0)
    g3 = noise(213, 12.0, 26.0)
    blades = noise(214, 40.0, 120.0, aniso=3.5)
    fine = noise(215, 90.0, 200.0)
    a = mix(STP_A, STP_B, 0.5 + 0.25 * g2)
    a = mix(a, STP_DRY, sstep(-0.6, 1.8, 0.5 * g2 + 0.8 * g3) * 0.65)
    a = mix(a, WORM, sstep(0.4, 1.8, noise(216, 7.0, 16.0)) * 0.55)
    a = mix(a, LOESS_L, sstep(1.4, 2.4, noise(217, 20.0, 50.0) - 0.4 * g3) * 0.6)
    a = a * (1.0 + 0.10 * blades + 0.05 * fine)[..., None]
    h = 0.06 * g3 + 0.02 * blades + 0.005 * fine
    return a, h


def loess():
    s1 = noise(221, 2.0)
    s2 = noise(222, 6.0, 16.0)
    s3 = noise(223, 30.0, 90.0)
    grit = noise(224, 120.0, 250.0)
    a = mix(LOESS, LOESS_L, 0.45 + 0.3 * s1 + 0.15 * s2)
    a = mix(a, LOESS_D, sstep(0.5, 1.7, -s2) * 0.7)
    a = a * (1.0 + 0.08 * s3 + 0.07 * grit)[..., None]
    rng = np.random.default_rng(225)
    pebble = rng.random((N, N)) > 0.997
    a[pebble] = col("#a09888") * (0.8 + 0.4 * rng.random((pebble.sum(), 1)))
    h = 0.05 * s2 + 0.04 * s3 + 0.02 * grit
    return a, h


def rough_steppe(variant=0):
    """Rough steppe: feather-grass tussocks, camel thorn and wormwood bushes, a dry wash."""
    a, h = steppe()
    rng = np.random.default_rng(400 + variant)
    X, Y = grid()
    la, _ = loess()
    bare = sstep(0.6, 1.6, noise(401 + variant, 5.0, 12.0)) * TG._interior(X, Y, 2.0)
    a = mix(a, la, bare * 0.6)
    blades = noise(214, 40.0, 120.0, aniso=3.5)
    for cx, cy in _scatter(rng, 26):
        r = rng.uniform(0.3, 0.6)
        m = np.clip(1 - np.hypot(X - cx, Y - cy) / r, 0, 1)
        h = np.maximum(h, 0.35 * r * m ** 0.7 + 0.03 * blades * (m > 0))
        c = rng.choice(["#9a8e60", "#7f7a50", "#a49c78"])      # straw, olive, silvery feather grass
        a = mix(a, col(c), (m > 0.05) * 0.8)
    leaf = noise(405, 25.0, 70.0)
    for _ in range(rng.integers(3, 6)):                        # camel thorn / wormwood bushes
        cx, cy = rng.uniform(3, 13, 2)
        r = rng.uniform(0.6, 1.1)
        m = np.clip(1 - np.hypot(X - cx, Y - cy) / r + 0.25 * leaf, 0, 1)
        h = np.maximum(h, 0.8 * r * np.sqrt(m))
        c = col("#505638") if rng.random() < 0.5 else col("#4a4630")
        a = mix(a, c * (1 + 0.3 * leaf)[..., None], (m > 0.02) * 1.0)
    if variant in (1, 3):                                      # dry wash: pale silt with a few stones
        cx, cy = rng.uniform(5, 11, 2)
        d = np.hypot((X - cx) / 2.0, (Y - cy) / 0.9) + 0.15 * noise(407, 4.0, 10.0)
        w = d < 1.0
        a[w] = col("#b0a080") * (0.92 + 0.08 * noise(408, 20.0, 60.0)[w])[..., None]
        h = np.where(w, -0.03, h)
    return a, h


SANDSTONE, SANDSTONE_DK = "#a8906a", "#6f5c42"


def rocks_steppe(k=0):
    """Ochre limestone and sandstone blocks on bare loess, sparse steppe in between."""
    a, h = steppe()
    la, _ = loess()
    X, Y = grid()
    bare = sstep(0.0, 1.2, noise(451, 4.0, 9.0)) * TG._interior(X, Y, 2.5)
    a = mix(a, la, bare * 0.7)
    rng = np.random.default_rng(4520 + k)
    st = TG._scatter_stones(rng, 2 + k % 2, 6, 30)
    return TG.granite(a, h, st, rng, "#94846a", "#625644", ("#7a7656",), 0.6, seed=453)


SAND, SAND_L, SAND_D = col("#a28e6a"), col("#b09e7a"), col("#8a7756")
TAKYR, CRACK = col("#b4ab94"), col("#6e6452")


def sand():
    s1 = noise(231, 2.0)
    s2 = noise(232, 6.0, 16.0)
    ripple = noise(233, 28.0, 60.0, aniso=6.0, along=(1, -1))
    grit = noise(234, 120.0, 250.0)
    a = mix(SAND, SAND_L, 0.5 + 0.3 * s1 + 0.15 * s2)
    a = mix(a, SAND_D, sstep(0.6, 1.8, -s2) * 0.5)
    a = a * (1.0 + 0.06 * ripple + 0.05 * grit)[..., None]
    rng = np.random.default_rng(235)
    pebble = rng.random((N, N)) > 0.9985
    a[pebble] = col("#6c6052") * (0.8 + 0.4 * rng.random((pebble.sum(), 1)))
    h = 0.05 * s2 + 0.02 * ripple + 0.01 * grit
    return a, h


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


def desert(frac):
    """Steppe with frac of it turned to sand; the full desert also gets takyr clay pans."""
    ga, gh = steppe()
    sa, sh = sand()
    amt = patch_field(81)
    if frac >= 1:
        t = np.ones((N, N))
    else:
        q = np.quantile(amt, 1 - frac)
        t = sstep(q - 0.1, q + 0.1, amt)
        # sparse tufts survive on the sand near the edges
        blades = noise(214, 40.0, 120.0, aniso=3.5)
        tuft = (t > 0.1) & (t < 0.9) & (blades > 1.0)
        t = np.where(tuft, t * 0.3, t)
    a = mix(ga, sa, t)
    h = gh * (1 - t) + sh * t
    if frac >= 0.75:
        # small pans scattered evenly (big ones, 2..5 per tile, lined up as a lattice across the desert)
        tk = 0.7 * noise(85, 4.0, 8.0) + 0.4 * noise(86, 8.0, 16.0)
        tk = tk - np.real(np.fft.ifft2(np.fft.fft2(tk) * _lowpass(3.0)))
        q = np.quantile(tk, 0.84 if frac >= 1 else 0.9)
        pan = sstep(q - 0.1, q + 0.1, tk) * t * 0.8
        cr = _voronoi_cracks(87)
        ta = TAKYR * (1 + 0.04 * noise(88, 30.0, 80.0))[..., None]
        ta = mix(ta, CRACK, (cr < 0.07) * 0.75)
        a = mix(a, ta, pan)
        h = h * (1 - pan) + (-0.02) * pan
    return a, h


TG.MATERIALS.update({
    "a_grass": tundra,
    "a_bare1": lambda: regrow(1 / 3, tundra, lambda: TG.soil(calm=0.35), col("#77744a")),
    "a_bare2": lambda: regrow(2 / 3, tundra, lambda: TG.soil(calm=0.35), col("#77744a")),
    "a_rocks": rocks_tundra,
    "t_grass": steppe,
    "t_bare1": lambda: regrow(1 / 3, steppe, loess, col("#8a8458"), seed=231),
    "t_bare2": lambda: regrow(2 / 3, steppe, loess, col("#8a8458"), seed=231),
    "t_rocks": rocks_steppe,
})
for _i in range(5):
    TG.MATERIALS["a_rough%d" % _i] = (lambda v: lambda: rough_tundra(v))(_i)
    TG.MATERIALS["t_rough%d" % _i] = (lambda v: lambda: rough_steppe(v))(_i)
    TG.AMB["a_rough%d" % _i] = TG.AMB["t_rough%d" % _i] = 0.35
for _d in range(4):
    TG.MATERIALS["snow%d" % _d] = (lambda f: lambda: snow(f))((_d + 1) / 4 if _d < 3 else 1.0)
    TG.MATERIALS["desert%d" % _d] = (lambda f: lambda: desert(f))((0.3, 0.55, 0.8, 1.0)[_d])
# sunlit snow slopes: capped short of white, with blue-grey wind ripples (critic N10)
TG.LIT_CAP.update({"snow0": 0.75, "snow1": 0.38, "snow2": 0.28, "snow3": 0.17})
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
