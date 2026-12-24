#!/usr/bin/env python3
"""terrain_gen.py [ID|MATERIAL ...] - procedural ground tiles (grass, bare land, rough, rocks, concrete, fields).

Ground tiles repeat on every tile of the map and must join pixel-exactly with their neighbours,
on every slope, so they are not rendered in Blender but painted here from a periodic texture:

* every ground material is a 16 x 16 world-unit texture on a torus (period = one tile), sampled at
  the world (x, y) under each screen pixel, so any two tiles that share an edge show the same
  texture along it, whatever their slopes;
* the screen -> world mapping is OpenTTD's: sx = 2 (y - x), sy = x + y - z, with z from the corner
  heights split into the same two triangles OpenTTD uses (GetPartialPixelZ);
* the outline of every sprite is OpenGFX's own 1x mask for that slope (so the 1x sprite has
  exactly OpenGFX's size and offsets), scaled up 4x without smoothing: the stair-step edges
  interlock with the neighbour tile at every zoom;
* lighting comes from the same sun direction as render.py, soft (overcast), plus micro shading
  of each material's height field and short cast shadows.

Jobs are listed in jobs_terrain.py with model "terrain_ground" (args: mat=..., slope=0..18,
and optional variant); this script writes qa/r/<id>.png (the 4x render canvas palettize.py
reads), runs palettize.py for them, then replaces the 8bpp sprite by an ordered-dithered one
(nearest-colour mapping alone turns a calm gradient into blotches).
"""
import json, math, os, subprocess, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

SS, W, H = 4, 160, 320
RDIR = os.path.join(ROOT, "qa", "r")
N = 512                          # texels per tile edge (16 world units)
T = 16.0

# --------------------------------------------------------------------------- slopes

# corner heights (N, W, E, S) in height steps for the 19 ground sprites of a set
# (sprite index = slope for 0..14; 15..18 = steep N, S, W, E: OpenTTD's _slope_to_sprite_offset)
def _corners(k):
    if k < 15:
        return ((k >> 3) & 1, k & 1, (k >> 2) & 1, (k >> 1) & 1)
    return {15: (2, 1, 1, 0), 16: (0, 1, 1, 2), 17: (1, 2, 0, 1), 18: (1, 0, 2, 1)}[k]


SLOPES = [_corners(k) for k in range(19)]
# OpenGFX's tmpl_groundtiles(1, 1): x of each sprite in a ground strip, size and offsets
TMPL = [(0, 64, 31, -31, 0), (80, 64, 31, -31, 0), (160, 64, 23, -31, 0), (240, 64, 23, -31, 0),
        (320, 64, 31, -31, 0), (398, 64, 31, -31, 0), (478, 64, 23, -31, 0), (558, 64, 23, -31, 0),
        (638, 64, 39, -31, -8), (718, 64, 39, -31, -8), (798, 64, 31, -31, -8), (878, 64, 31, -31, -8),
        (958, 64, 39, -31, -8), (1038, 64, 39, -31, -8), (1118, 64, 31, -31, -8), (1196, 64, 47, -31, -16),
        (1276, 64, 15, -31, 0), (1356, 64, 31, -31, -8), (1436, 64, 31, -31, -8)]
MASK_SRC = os.path.join(ROOT, "sprites", "png", "terrain", "grass-temperate.gimp.png")
_masks = {}


def mask1x(k):
    """OpenGFX's 1x outline of slope sprite k: bool array (h, w), plus (xoff, yoff)."""
    if k not in _masks:
        x, w, h, xo, yo = TMPL[k]
        im = np.array(Image.open(MASK_SRC))[1:1 + h, 1 + x:1 + x + w]
        _masks[k] = ((im != 0) & (im != 255), xo, yo)
    return _masks[k]


def height_z(k, x, y):
    """Surface height in screen pixels (8 per step) at world (x, y), OpenTTD's triangles."""
    hn, hw, he, hs = (8.0 * c for c in SLOPES[k])
    if hw == he and (hn != hs or hw < hn):        # split along the W-E diagonal (x + y = 16)
        a = hn + (hw - hn) * x / T + (he - hn) * y / T
        b = hs + (hw - hs) * (T - y) / T + (he - hs) * (T - x) / T
        return np.where(x + y < T, a, b)
    a = hn + (hw - hn) * (x - y) / T + (hs - hn) * y / T       # split along N-S (x = y)
    b = hn + (he - hn) * (y - x) / T + (hs - hn) * x / T
    return np.where(x > y, a, b)


def screen_to_world(k, sx, sy):
    d = sx / 2.0
    s = sy.copy()
    for _ in range(40):
        x, y = (s - d) / 2, (s + d) / 2
        s = sy + height_z(k, x, y)
    return (s - d) / 2, (s + d) / 2


# --------------------------------------------------------------------------- periodic noise

_rng_cache = {}


def _freq():
    f = np.fft.fftfreq(N) * N            # cycles per tile
    return np.meshgrid(f, f, indexing="ij")   # [x, y]


def noise(seed, f0, f1=None, aniso=1.0, along=(1, 1)):
    """Periodic band noise, unit variance. f0..f1 = cycles per tile; aniso > 1 stretches features
    along the world direction `along`."""
    key = (seed, f0, f1, aniso, along)
    if key in _rng_cache:
        return _rng_cache[key]
    rng = np.random.default_rng(seed)
    wn = rng.standard_normal((N, N))
    kx, ky = _freq()
    ax, ay = along
    l = math.hypot(ax, ay)
    ka = (kx * ax + ky * ay) / l
    kb = (kx * -ay + ky * ax) / l
    k = np.sqrt((ka * aniso) ** 2 + kb ** 2)
    if f1 is None:
        filt = np.exp(-(k / f0) ** 2)
    else:
        filt = np.exp(-(k / f1) ** 2) - np.exp(-(k / f0) ** 2)
    filt[0, 0] = 0
    out = np.real(np.fft.ifft2(np.fft.fft2(wn) * filt))
    out /= out.std() + 1e-9
    _rng_cache[key] = out
    return out


def smooth(a, f):
    kx, ky = _freq()
    return np.real(np.fft.ifft2(np.fft.fft2(a) * np.exp(-(kx ** 2 + ky ** 2) / f ** 2)))


def _band(seed, lo, hi, aniso, ang):
    """Periodic noise around lo..hi cycles per tile without the 1-cycle waves, stretched by aniso along ang."""
    wn = np.random.default_rng(seed).standard_normal((N, N))
    kx, ky = _freq()
    ka = kx * math.cos(ang) + ky * math.sin(ang)
    kb = -kx * math.sin(ang) + ky * math.cos(ang)
    k = np.maximum(np.sqrt((ka * aniso) ** 2 + (kb / aniso ** 0.3) ** 2), 1e-6)
    filt = np.exp(-(np.log(k / math.sqrt(lo * hi)) / math.log(hi / lo) * 1.7) ** 2) * (np.hypot(kx, ky) > 1.5)
    f = np.real(np.fft.ifft2(np.fft.fft2(wn) * filt))
    return f / f.std()


def even_field(seed, bands, aniso=1.0, ang=0.0):
    """A field to threshold for patches (snow, regrowing grass) on a ground that repeats on every tile: evened out in
    number and boldness over the tile (local mean and contrast are equalised), so that a hundred tiles
    side by side show no spot that stands out in each. bands: (from, to, weight) in cycles per tile."""
    f = sum(w * _band(seed + 31 * i, lo, hi, aniso, ang) for i, (lo, hi, w) in enumerate(bands))
    for _ in range(6):
        f = f - smooth(f, 2.2)
        f = f / np.sqrt(np.maximum(smooth(f * f, 2.2), 1e-3))
    return f / f.std()


def grid():
    g = (np.arange(N) + 0.5) * T / N
    return np.meshgrid(g, g, indexing="ij")


def srgb2lin(c):
    c = np.asarray(c, dtype=float) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lin2srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055) * 255.0


def col(hexs):
    h = hexs.lstrip("#")
    return srgb2lin([int(h[i:i + 2], 16) for i in (0, 2, 4)])


def mix(a, b, t):
    t = np.clip(t, 0, 1)[..., None]
    return a * (1 - t) + b * t


def sstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


# --------------------------------------------------------------------------- materials
# Each returns (albedo[N, N, 3] linear, height[N, N] in world units); textures are periodic.

GRASS_A, GRASS_B, GRASS_DRY, GRASS_DARK = col("#556540"), col("#5c6a44"), col("#727056"), col("#424e36")
SOIL, SOIL_DRY, SOIL_DARK = col("#654f39"), col("#7d6a4f"), col("#4c3b2b")   # warm enough (OKLab chroma > 0.04) that 8bpp keeps it brown (review M1)


def grass():
    # every grass tile shows the same texture, so anything big inside it would repeat as a grid:
    # keep only small-scale variation (clumps, tussocks, blades) with even statistics
    g2 = noise(12, 4.0, 9.0)                # clumps
    g3 = noise(13, 12.0, 26.0)              # tussocks
    blades = noise(14, 40.0, 120.0, aniso=3.5)
    fine = noise(15, 90.0, 200.0)
    a = mix(GRASS_A, GRASS_B, 0.5 + 0.25 * g2)
    a = mix(a, GRASS_DRY, sstep(0.2, 2.2, 0.5 * g2 + 0.8 * g3) * 0.45)
    a = mix(a, GRASS_DARK, sstep(0.0, 2.0, -0.4 * g2 - 0.7 * g3) * 0.6)
    tone = (1.0 + 0.11 * blades + 0.05 * fine) * 1.14   # a little lighter (review H1): room for the slope shading to read
    a = a * tone[..., None]
    h = 0.07 * g3 + 0.02 * blades + 0.005 * fine
    return a, h


def soil(wet=0.0, calm=1.0):
    """calm < 1 weakens the tile-sized blotches: they repeat on every tile and hide the slope
    shading of cleared land (the owner could not see hills on fresh dirt)."""
    s1 = noise(21, 2.0)
    s2 = noise(22, 6.0, 16.0)
    s3 = noise(23, 30.0, 90.0)
    grit = noise(24, 120.0, 250.0)
    a = mix(SOIL, SOIL_DRY, 0.45 + calm * (0.3 * s1 + 0.15 * s2))
    a = mix(a, SOIL_DARK, sstep(0.4, 1.6, -s2 + wet) * calm)
    if calm < 1:                 # keep the dark fresh-earth tone the blotches gave on average
        a = mix(a, SOIL_DARK, np.full(s1.shape, 0.6 * (1 - calm)))
    a = a * (1.0 + 0.10 * s3 + 0.07 * grit)[..., None]
    rng = np.random.default_rng(25)
    pebble = rng.random((N, N)) > 0.997
    a[pebble] = col("#8a8478") * (0.8 + 0.4 * rng.random((pebble.sum(), 1)))
    h = 0.06 * s2 + 0.04 * s3 + 0.02 * grit
    return a, h


# Cleared land growing over (critic 4, M4: one bold patch of soil per tile stood on every tile and read as leopard
# skin). The patches lie in an evened-out field, as the snow does (even_field), with soft edges, and neither side is
# pure: REGROW = {0: (0.05, 0.9, 0.0, 0.35), 1: (0.36, 1.4, 0.12, 0.70), 2: (0.66, 1.4, 0.40, 0.98)}
# patches. So the stages differ in their mean colour (brown, olive brown, dull green) more than in their pattern.
REGROW = {0: (0.05, 0.9, 0.0, 0.35), 1: (0.36, 1.4, 0.12, 0.70), 2: (0.66, 1.4, 0.40, 0.98)}


def regrow_field():
    """Where grass comes back first on cleared land: high = first (all climates, all stages)."""
    g = noise(32, 22.0, 60.0)
    return even_field(631, ((3.0, 5.5, 0.8), (5.5, 11.0, 0.6)), 1.15, 2.1) + 0.8 * g


def regrowth(frac, grassf=None, soilf=None):
    """Cleared land with frac (0, 1/3, 2/3) of it grown over."""
    ga, gh = (grassf or grass)()
    sa, sh = soilf() if soilf else soil(calm=0.5)     # a little more low-frequency colour (review L10); the slope shading still reads
    share, soft, lo, hi = REGROW[round(frac * 3)]
    f = regrow_field()
    q = np.quantile(f, 1 - share)
    t = lo + (hi - lo) * sstep(q - soft, q + soft, f)
    return mix(sa, ga, t), sh * (1 - t) + gh * t


# features that sit inside the tile (rough/rocky): placed away from the edges so they never get
# cut by a neighbour that is plain grass

def _blob_field(points, shape_fn):
    X, Y = grid()
    out = np.zeros((N, N))
    for p in points:
        out = np.maximum(out, shape_fn(X, Y, p))
    return out


def rough(variant=0):
    """Rough land: tussocks, low willow scrub, dead grass, a puddle."""
    a, h = grass()
    rng = np.random.default_rng(100 + variant)
    X, Y = grid()
    # dry dead grass patches, soft
    dead = sstep(0.6, 1.6, noise(41 + variant, 5.0, 12.0)) * _interior(X, Y, 2.0)
    a = mix(a, col("#80784f"), dead * 0.7)
    # tussocks
    for _ in range(26):
        cx, cy = rng.uniform(1.8, 14.2, 2)
        r = rng.uniform(0.35, 0.75)
        d = np.hypot(X - cx, (Y - cy))
        m = np.clip(1 - d / r, 0, 1)
        h = np.maximum(h, 0.35 * r * m ** 0.7 + 0.03 * noise(14, 40.0, 120.0, aniso=3.5) * (m > 0))
        a = mix(a, col("#4f5a34") if rng.random() < 0.6 else col("#77714a"), (m > 0.05) * 0.8)
    # low scrub (willow / alder bushes)
    for _ in range(rng.integers(2, 4)):
        cx, cy = rng.uniform(3, 13, 2)
        r = rng.uniform(0.9, 1.5)
        d = np.hypot(X - cx, Y - cy)
        leaf = noise(45, 25.0, 70.0)
        m = np.clip(1 - d / r + 0.15 * leaf, 0, 1)
        h = np.maximum(h, 1.1 * r * np.sqrt(m))
        a = mix(a, col("#3f4a2e") * (1 + 0.25 * leaf)[..., None], (m > 0.02) * 1.0)
    if variant in (1, 3):           # a muddy puddle
        cx, cy = rng.uniform(5, 11, 2)
        d = np.hypot((X - cx) / 1.6, (Y - cy) / 1.0) + 0.15 * noise(47, 4.0, 10.0)
        w = d < 1.0
        rim = (d >= 1.0) & (d < 1.35)
        a = mix(a, col("#4e463b"), rim * 0.8)
        a[w] = col("#5a6470") * (0.9 + 0.1 * noise(48, 20.0, 60.0)[w])[..., None]
        h = np.where(w, -0.05, h)
    return a, h


def _interior(X, Y, m):
    return sstep(0, m, X) * sstep(0, m, T - X) * sstep(0, m, Y) * sstep(0, m, T - Y)


# critic N11: domes with ribs read as beehives, and one group stood on every rocky tile. The boulders are
# convex polyhedra now (the lowest of a few steep side planes and one or two tilted top planes), in three
# sizes, scattered differently for each slope sprite (ROCKY materials take the slope as their seed).

def _boulder(X, Y, cx, cy, r, rng, rough_s):
    """One angular block: (height field, facet number, 0 = a top facet)."""
    dx, dy = X - cx, Y - cy
    rot, el = rng.uniform(0, math.pi), rng.uniform(1.0, 1.45)
    c, s = math.cos(rot), math.sin(rot)
    u, v = (dx * c + dy * s) / el, -dx * s + dy * c
    planes = []
    ht = r * rng.uniform(0.62, 0.95)
    for _ in range(2 if r > 0.5 else 1):                  # tilted top, broken in two on the larger ones
        t = rng.uniform(0, 2 * math.pi)
        g = rng.uniform(0.15, 0.5)
        planes.append(ht + g * (u * math.cos(t) + v * math.sin(t)))
    n = int(rng.integers(5, 8)) if r > 0.5 else 5
    for i in range(n):
        t = 2 * math.pi * (i + rng.uniform(-0.3, 0.3)) / n
        planes.append((r * rng.uniform(0.78, 1.1) - (u * math.cos(t) + v * math.sin(t))) * rng.uniform(1.5, 3.4))
    P = np.stack(planes)
    ntop = 2 if r > 0.5 else 1
    k = P.argmin(0)
    h = P.min(0)
    two = np.partition(P, 1, axis=0)
    edge = np.clip(1 - (two[1] - two[0]) / (0.10 + 0.10 * r), 0, 1)      # worn, paler along the edges
    h = h + 0.015 * min(r, 1.0) * rough_s * (k < ntop)       # (on the steep sides it drew vertical ribs)
    return np.where(h > 0, h, 0), np.where(k < ntop, 0, k), edge


def _scatter_stones(rng, n_big, n_mid, n_small):
    """(x, y, r) of blocks in three sizes: scree gathers round the big ones; nothing at the tile edges
    (a neighbour that is plain grass would cut it)."""
    out = []

    def place(r, near=None):
        for _ in range(60):
            if near is not None:
                bx, by, br = near
                d, a = br + rng.uniform(0.2, 1.8), rng.uniform(0, 2 * math.pi)
                x, y = bx + d * math.cos(a), by + d * math.sin(a)
            else:
                x, y = rng.uniform(1.6 + r, 14.4 - r, 2)
            m = 1.5 + 1.1 * r
            if min(x, y) < m or max(x, y) > T - m or x + y < 4 + 2.2 * r:
                continue
            if all(math.hypot(x - q[0], y - q[1]) > 0.8 * (r + q[2]) for q in out):
                out.append((x, y, r))
                return
    for _ in range(n_big):
        place(rng.uniform(1.15, 1.6))
    big = list(out)
    for i in range(n_mid):
        place(rng.uniform(0.5, 0.85), big[i % len(big)] if i % 3 else None)
    for i in range(n_small):
        place(rng.uniform(0.16, 0.34), out[int(rng.integers(0, len(big) + 2))] if i % 4 else None)
    return out


def granite(a, h, stones, rng, light, dark, moss, moss_amt=1.0, seed=53, foot=0.35):
    """Lay angular blocks on ground (albedo a, height h). moss: colour(s) on the tops and at the foot."""
    X, Y = grid()
    rough_s = noise(seed, 30.0, 80.0)
    patch = noise(seed + 1, 7.0, 18.0)
    crack = noise(seed + 2, 14.0, 40.0, aniso=4.0, along=(1, 2))
    H, A, M = np.zeros((N, N)), np.zeros((N, N, 3)), np.zeros((N, N))
    for cx, cy, r in stones:
        hb, facet, edge = _boulder(X, Y, cx, cy, r, rng, rough_s)
        top = hb > H
        tone = rng.uniform(0.82, 1.18)
        ft = rng.uniform(0.78, 1.10, 12)[np.minimum(facet, 11)]
        ft = np.where(facet == 0, 1.14, ft)
        grain = np.where(facet == 0, 0.3, 0.1) * rough_s         # the sides are seen squeezed: keep them plain
        c = mix(col(dark), col(light), np.clip(0.5 + grain + 0.25 * patch, 0, 1)) * (tone * ft)[..., None]
        c = c * (1 + 0.22 * edge - 0.22 * sstep(1.3, 2.0, crack) * (r > 0.5) * (facet == 0))[..., None]
        A = np.where(top[..., None], c, A)
        M = np.where(top, (facet == 0) * min(1.0, r / 0.8), M)
        H = np.where(top, hb, H)
    on = H > 0.02
    # moss on the flatter tops, in patches, and creeping up the foot
    ms = sstep(0.1, 1.0, patch + 0.35 * rough_s) * M + 0.7 * sstep(0.22, 0.04, H) * sstep(-0.3, 0.8, patch)
    for i, mc in enumerate(moss):
        A = mix(A, col(mc) * (1 + 0.12 * rough_s)[..., None], ms * moss_amt * (0.85 if i == 0 else 0.35 * (patch > 1.6)))
    # the ground is darker and bare right round the blocks (contact shade)
    near = np.clip(smooth(on.astype(float), 14.0) * 1.6, 0, 1)
    a = a * (1 - foot * near)[..., None]
    return np.where(on[..., None], A, a), np.where(on, np.maximum(H, h), h)


GRANITE, GRANITE_DK, MOSS_COL = "#87857f", "#5f5e5b", ("#59663a", "#8f8d62")


def rocks(k=0):
    """Rocky land: angular granite boulders with some moss, and scree, in thin grass."""
    a, h = grass()
    sa, _ = soil()
    X, Y = grid()
    rng = np.random.default_rng(520 + k)
    st = _scatter_stones(rng, 2 + k % 2, 6, 30)
    talus = np.zeros((N, N))                                # thin, stony earth round the blocks
    for cx, cy, r in st:
        talus = np.maximum(talus, np.clip(1.25 - np.hypot(X - cx, Y - cy) / (r + 1.1), 0, 1))
    bare = sstep(0.1, 0.9, talus + 0.22 * noise(51, 5.0, 12.0)) * _interior(X, Y, 2.2)
    a = mix(a, mix(sa, col("#7a766c"), np.full(bare.shape, 0.5)), bare * 0.55)
    return granite(a, h, st, rng, GRANITE, GRANITE_DK, MOSS_COL)


def concrete():
    """Soviet prefab concrete slabs (PAG airfield-type plates, 2 x 6 m-ish): grey, worn, calm.
    Joints every 4 units one way and 8 the other, tar-filled cracks, stains, weeds in the joints."""
    X, Y = grid()
    rng = np.random.default_rng(61)
    s1 = noise(62, 2.0)
    s2 = noise(63, 8.0, 20.0)
    grit = noise(64, 120.0, 250.0)
    base = col("#7e7d78")
    # per-slab tone: slabs 8 x 4 units, staggered rows
    row = np.floor(Y / 4.0)
    off = (row % 2) * 4.0
    slab = np.floor((X + off) / 8.0) % 2 + 2 * (row % 4)
    tones = rng.uniform(0.92, 1.06, 8)
    tone = tones[slab.astype(int) % 8]
    a = base * (tone * (1 + 0.05 * s1 + 0.05 * s2 + 0.05 * grit))[..., None]
    # stains (oil, damp)
    stain = sstep(1.0, 2.2, noise(65, 3.0, 9.0))
    a = mix(a, col("#6c6b67"), stain * 0.5)
    # joints
    jx = np.abs(((X + off) % 8.0) - 0.0)
    jx = np.minimum(jx, 8.0 - jx)
    jy = np.abs((Y % 4.0))
    jy = np.minimum(jy, 4.0 - jy)
    joint = (np.minimum(jx, jy) < 0.09)
    a[joint] = a[joint] * 0.62
    weeds = joint & (noise(66, 10.0, 30.0) > 1.0)
    a[weeds] = mix(a[weeds], col("#5c6440"), np.full(weeds.sum(), 0.7))
    # hairline cracks: thin ridges of band noise
    cr = np.abs(noise(67, 4.0, 14.0))
    crack = (cr < 0.035) & (noise(68, 2.0) > 0.0)
    a[crack] = a[crack] * 0.7
    h = 0.01 * s2 - 0.03 * joint
    return a, h


MATERIALS = {
    "grass": grass,
    "bare0": lambda: regrowth(0.0),
    "bare1": lambda: regrowth(1 / 3),
    "bare2": lambda: regrowth(2 / 3),
    "rough0": lambda: rough(0), "rough1": lambda: rough(1), "rough2": lambda: rough(2),
    "rough3": lambda: rough(3), "rough4": lambda: rough(4),
    "rocks": rocks,
    "concrete": concrete,
}
ROCKY = {"rocks"}         # materials with a different scatter on every slope sprite
_mat_cache = {}


def material(name):
    if name not in _mat_cache:
        if name.startswith("field"):
            import terrain_fields
            _mat_cache[name] = terrain_fields.field(name)
        else:
            base, _, seed = name.partition("@")             # "rocks@5": the scatter of slope sprite 5
            _mat_cache[name] = MATERIALS[base](*([int(seed)] if seed else []))
    return _mat_cache[name]


# --------------------------------------------------------------------------- lighting

SUN = np.array([1.0, 0.35, 1.25])
SUN /= np.linalg.norm(SUN)
Z_M = 3.27 / 8.0          # metres per screen pixel of height (8 px = one step = 3.27 m in render.py's camera)
SLOPE_GAIN = 4.4          # slopes need to read like OpenGFX's (owner, review H1): exaggerate their shading a lot
LIT_BOOST = 1.5           # ... the sunlit side more (its true light gain is small next to the shade's loss)
AMBIENT = 0.5


AMB = {"field0": 0.35, "field1": 0.4, "field8": 0.35, "rocks": 0.25, "rough0": 0.35, "rough1": 0.35, "rough2": 0.35, "rough3": 0.35, "rough4": 0.35}


def micro_light(h, ambient=AMBIENT):
    """Shading factor of a material's height field on a flat tile (periodic), with cast shadows."""
    dx = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * T / N)
    dy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * T / N)
    n = np.stack([-dx, -dy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    lam = np.clip(n @ SUN, 0, None) / SUN[2]
    # short cast shadows: march towards the sun
    lit = np.ones_like(h)
    step = T / N
    hor = SUN[:2] / np.linalg.norm(SUN[:2])
    rise = SUN[2] / np.linalg.norm(SUN[:2])
    for i in range(1, 40):
        dist = i * step * 1.5
        sx, sy = hor * dist / step
        hh = _shift(h, sx, sy)
        lit = np.minimum(lit, np.clip(1 - (hh - h - dist * rise) * 6, 0, 1))
    return (ambient + (1 - ambient) * lam) * (0.72 + 0.28 * lit)


def _shift(a, sx, sy):
    """a sampled at (i + sx, j + sy), periodic, bilinear."""
    ix, fx = int(math.floor(sx)), sx - math.floor(sx)
    iy, fy = int(math.floor(sy)), sy - math.floor(sy)
    a00 = np.roll(np.roll(a, -ix, 0), -iy, 1)
    a10 = np.roll(a00, -1, 0)
    a01 = np.roll(a00, -1, 1)
    a11 = np.roll(a10, -1, 1)
    return a00 * (1 - fx) * (1 - fy) + a10 * fx * (1 - fy) + a01 * (1 - fx) * fy + a11 * fx * fy


# bare dirt: dark brown takes a multiplied shade less visibly than grass, and fresh earth has no
# grass pattern that bends over the hill, so it gets a stronger slope gain and erosion rills
# running down the slope (owner: "freshly landscaped land does not show elevation")
BARE = {"bare0": 1.0, "bare1": 0.75, "bare2": 0.5, "a_bare1": 0.75, "a_bare2": 0.5,
        "t_bare1": 0.75, "t_bare2": 0.5}
BARE_GAIN = 0.6           # extra slope gain at full bareness
RILL_DEPTH = 0.18
BARE_FLOOR = 0.045        # the rills take light, too: a little less shade under them, so the steepest stays near 0.67


def _rills():
    """Two periodic streak fields: thin dark rills stretched along world x and along world y."""
    rx = noise(71, 10.0, 40.0, aniso=7.0, along=(1, 0))
    ry = noise(72, 10.0, 40.0, aniso=7.0, along=(0, 1))
    f = lambda r: sstep(0.5, 1.6, -r)          # thin dark lines
    return f(rx), f(ry)


def _streaks():
    """Two periodic fields of soft wind ripples lying across the slope: for slopes along world x and y."""
    f = lambda n: sstep(-0.2, 1.5, n)
    return f(noise(73, 9.0, 26.0, aniso=3.5, along=(0, 1))), f(noise(78, 9.0, 26.0, aniso=3.5, along=(1, 0)))


def slope_grad(k, x, y):
    e = 0.05
    z0 = height_z(k, x, y) * Z_M
    zx = (height_z(k, x + e, y) * Z_M - z0) / e
    zy = (height_z(k, x, y + e) * Z_M - z0) / e
    return zx, zy


FOLD_SOFT = 1.2           # world units either side of a slope's fold over which its two planes blend
# creases (owner: height differences must read across tile edges): a tile only knows its own slope, so
# its top edges (the surface rises towards them) get a soft crest highlight and its bottom edges a
# darker toe, its convex folds a highlight and concave folds a shade. Side edges (no rise across them)
# get nothing, so equal tiles side by side join without a seam; up a long hill the level steps show
# as faint terraces, the way OpenTTD builds hills.
CREST, TOE, CREASE_W = 0.09, 0.10, 1.6
FOLD_CREASE = 0.06
G_ONE = 8.0 * Z_M / T     # height gradient of a one-level slope (metres per world unit)
# bright grounds (critic N10: sunlit snow slopes burnt out to flat white): material -> how far above flat
# ground the lit side may go. Softly compressed, before the crest and toe creases, so the edges between
# levels stay as marked as on the other grounds. climate_terrain.py sets the snow entries.
LIT_CAP = {}
# material -> (strength, colour factor of the streaks): wind streaks that only show on its slopes, so a
# capped slope still differs from the flat ground beside it
SLOPE_STREAKS = {}
# material -> the materials its slopes pass through, one per height level, starting with itself: the snow stages of
# climate_terrain.py, whose tiles one level up carry the next density. At any height all slopes show the same mix.
HEIGHT_LEVELS = {}
EDGES = ((lambda x, y: x, (-1, 0)), (lambda x, y: T - x, (1, 0)), (lambda x, y: y, (0, -1)), (lambda x, y: T - y, (0, 1)))


def _plane_rel(k, x, y):
    e = 0.05
    z0 = height_z(k, x, y) * Z_M
    zx = (height_z(k, x + e, y) * Z_M - z0) / e
    zy = (height_z(k, x, y + e) * Z_M - z0) / e
    n = np.stack([-zx, -zy, np.ones_like(np.asarray(x, float))], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    rel = (n @ SUN) / SUN[2] - 1.0
    return np.where(rel < 0, 0.6 * rel, rel)         # overcast: slopes facing away stay readable


# ... and the shade stops short of black (critic 4, M2: the steepest slopes stood at 0.58 of the flat brightness and
# read as black wedges in fields). Soft limit on the light lost: the gentle shades keep their value, the
# steep ones are pressed together, still in order, so every slope direction has its own tone: screen
# brightness about 0.90, 0.80, 0.76 and 0.70 of the flat tile. infra_tunnel._light has the same formula.
SHADE_MAX, SHADE_P = 0.63, 4.0


def shade_floor(out, most=SHADE_MAX):
    """Light factor out with its loss below 1 (flat ground) limited to `most`."""
    d = np.maximum(0.0, 1.0 - out)
    return np.where(out < 1, 1.0 - d / (1.0 + (d / most) ** SHADE_P) ** (1 / SHADE_P), out)


def slope_light(k, x, y, gain=SLOPE_GAIN, cap=None, shade=SHADE_MAX):
    """Shading of the slope's planes at (x, y) relative to flat ground. A slope sprite is two
    triangles; shading each one flat drew hard-edged dark triangles that read as cast shadows (art
    critic: "slope shading draws hard-edged dark bands"), so the two planes blend softly across the
    fold. Tile edges keep their values (the fold meets them only at the corners)."""
    hn, hw, he, hs = (8.0 * c for c in SLOPES[k])
    we = hw == he and (hn != hs or hw < hn)
    if we:                                   # fold along x + y = 16: side a has x + y < 16
        ra = _plane_rel(k, np.array(4.0), np.array(4.0))
        rb = _plane_rel(k, np.array(12.0), np.array(12.0))
        d = (x + y - T) / math.sqrt(2)
    else:                                    # fold along x = y: side a has x > y
        ra = _plane_rel(k, np.array(12.0), np.array(4.0))
        rb = _plane_rel(k, np.array(4.0), np.array(12.0))
        d = (y - x) / math.sqrt(2)
    t = sstep(-FOLD_SOFT, FOLD_SOFT, d)
    rel = ra * (1 - t) + rb * t
    rel = np.where(rel > 0, LIT_BOOST * rel, rel)   # sunlit slopes gain as much as shaded ones lose (OpenGFX-like)
    out = shade_floor(1.0 + gain * rel, shade)
    if cap:
        out = np.where(out > 1, 1 + cap * np.tanh((out - 1) / cap), out)
    if not k:
        return out
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    zx, zy = slope_grad(k, x, y)
    for dist, (ox, oy) in EDGES:
        rise = (zx * ox + zy * oy) / G_ONE          # +1: one level up towards this edge
        band = 1 - sstep(0.0, CREASE_W, dist(x, y))
        amt = np.where(rise > 0, CREST * rise, TOE * rise)
        out = out * (1 + np.clip(amt, -0.2, 0.2) * band)
    # convex (ridge) or concave (valley) fold
    if we:
        c = (hw + he) / 2 - (hn + hs) / 2
    else:
        c = (hn + hs) / 2 - (hw + he) / 2
    c = np.clip(c / 8.0, -1, 1)
    out = out * (1 + FOLD_CREASE * c * (1 - sstep(0.0, CREASE_W, np.abs(d))))
    return out


def sample(tex, x, y):
    """Bilinear periodic sampling of tex[N, N, ...] at world coords."""
    u = x / T * N - 0.5
    v = y / T * N - 0.5
    i0 = np.floor(u).astype(int)
    j0 = np.floor(v).astype(int)
    fu = (u - i0)
    fv = (v - j0)
    i0 %= N
    j0 %= N
    i1 = (i0 + 1) % N
    j1 = (j0 + 1) % N
    if tex.ndim == 3:
        fu, fv = fu[..., None], fv[..., None]
    return (tex[i0, j0] * (1 - fu) * (1 - fv) + tex[i1, j0] * fu * (1 - fv) +
            tex[i0, j1] * (1 - fu) * fv + tex[i1, j1] * fu * fv)


def slope_streaks(name, k, x, y):
    """Colour factor (..., 3) of a material's wind streaks on slope k (SLOPE_STREAKS); 1.0 if it has none."""
    if not k or name not in SLOPE_STREAKS:
        return 1.0
    amt, tint = SLOPE_STREAKS[name]
    zx, zy = slope_grad(k, x, y)
    rx, ry = _streaks()
    gx, gy = np.abs(zx), np.abs(zy)
    st = (sample(rx, x, y) * gx + sample(ry, x, y) * gy) / (gx + gy + 1e-9)
    return 1 + (np.array(tint) - 1) * (amt * st * np.clip((gx + gy) / G_ONE, 0, 1))[..., None]


_lit_cache = {}


def lit_texture(name, amb):
    if name not in _lit_cache:
        a, hf = material(name)
        if "@" in name:                          # hard light on the blocks only: the grass between them as next door
            amb = AMBIENT + (amb - AMBIENT) * sstep(0.18, 0.32, hf)
        _lit_cache[name] = a * micro_light(hf, amb)[..., None]
    return _lit_cache[name]


def level_colour(name, k, x, y):
    """Shaded colour of a HEIGHT_LEVELS material on slope k: between the stages by the height over the tile's foot."""
    stages = HEIGHT_LEVELS[name]
    z = np.clip(height_z(k, x, y) / 8.0, 0, len(stages) - 1)
    out = 0.0
    for i, m in enumerate(stages):
        w = np.clip(1 - np.abs(z - i), 0, 1)
        if w.any():
            c = sample(lit_texture(m, AMB.get(m, AMBIENT)), x, y) * slope_light(k, x, y, cap=LIT_CAP.get(m))[..., None]
            out = out + w[..., None] * c * slope_streaks(m, k, x, y)
    return out


def paint(name, k, aa=3):
    """RGBA (4x) of material `name` on slope sprite k, exactly OpenGFX's outline."""
    m, xo, yo = mask1x(k)
    h1, w1 = m.shape
    amb = AMB.get(name, AMBIENT)
    if name in ROCKY:
        name = "%s@%d" % (name, k)
    lit = lit_texture(name, amb)
    # parallax: boulders, bushes and ricks stand up from the ground (a flat painting of a dome
    # reads as a crater). Raised points show higher on screen; march down each pixel's ray.
    pop = np.clip(material(name)[1] - 0.15, 0, None) / Z_M
    hmax = pop.max()
    w4, h4 = w1 * SS, h1 * SS
    acc = np.zeros((h4, w4, 3))
    jj, ii = np.mgrid[0:h4, 0:w4].astype(float)
    for a_ in range(aa):
        for b_ in range(aa):
            X = (ii + (a_ + 0.5) / aa) / SS
            Y = (jj + (b_ + 0.5) / aa) / SS
            sx = X + xo - 1.0
            sy = Y + yo
            x, y = screen_to_world(k, sx, sy)
            if hmax > 0.5:
                found = np.zeros(sx.shape, bool)
                steps = int(math.ceil(hmax / 0.2))
                for i in range(steps, 0, -1):
                    t = i * hmax / steps
                    xt, yt = screen_to_world(k, sx, sy + t)
                    hit = ~found & (sample(pop, xt, yt) >= t)
                    x = np.where(hit, xt, x)
                    y = np.where(hit, yt, y)
                    found |= hit
            if k and name in HEIGHT_LEVELS:
                acc += level_colour(name, k, x, y)
                continue
            bare = BARE.get(name, 0.0)
            shade = slope_light(k, x, y, SLOPE_GAIN + BARE_GAIN * bare, LIT_CAP.get(name),
                                SHADE_MAX - BARE_FLOOR * bare)
            if bare and k:
                rx, ry = _rills()
                zx, zy = slope_grad(k, x, y)
                gx, gy = np.abs(zx), np.abs(zy)
                tot = gx + gy + 1e-9
                # rills run downhill: along x where the slope falls along x, and so on
                rill = (sample(rx, x, y) * gx + sample(ry, x, y) * gy) / tot
                steep = np.clip(tot / 0.2, 0, 1)
                shade = shade * (1 - RILL_DEPTH * bare * steep * rill)
            c = sample(lit, x, y) * shade[..., None]
            if k and name in SLOPE_STREAKS:
                c = c * slope_streaks(name, k, x, y)
            acc += c
    rgb = lin2srgb(acc / (aa * aa))
    alpha = np.kron(m, np.ones((SS, SS))) * 255
    return np.dstack([rgb, alpha]).round().clip(0, 255).astype(np.uint8), xo, yo


def write_canvas(sid, rgba, xo, yo):
    canvas = np.zeros((H * SS, W * SS, 4), np.uint8)
    left = (W // 2 - 1 + xo) * SS
    top = (H // 2 + yo) * SS
    canvas[top:top + rgba.shape[0], left:left + rgba.shape[1]] = rgba
    os.makedirs(RDIR, exist_ok=True)
    Image.fromarray(canvas, "RGBA").save(os.path.join(RDIR, "%d.png" % sid))


# --------------------------------------------------------------------------- 8bpp with ordered dither

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 - 0.47


MAX_CHROMA = 36


def dither8(sid, rgba, xo, yo, strength=7.0):
    """8bpp sprite from the 1x image: Bayer dither in screen space (so it lines up across tiles)."""
    import palettize as P
    # calm ground: no saturated colours (they would turn up as orange or red specks)
    allowed = [i for i in range(256) if i not in P.NOT_FOR_ART and i not in P.CC
               and math.hypot(P.PLAB[i][1], P.PLAB[i][2]) < MAX_CHROMA]
    pal = np.array(P.PAL, dtype=float).reshape(256, 3)[allowed]
    plab = np.array([P.lab(tuple(c)) for c in pal])
    small = Image.fromarray(rgba, "RGBA").convert("RGBa").resize((rgba.shape[1] // SS, rgba.shape[0] // SS), Image.BOX).convert("RGBA")
    s = np.array(small).astype(float)
    h, w = s.shape[:2]
    jj, ii = np.mgrid[0:h, 0:w]
    # screen position of the pixel modulo 4: tiles sit at multiples of (32, 16) and steps of 8
    d = BAYER[(jj + yo) % 4, (ii + xo) % 4]
    rgb = np.clip(s[..., :3] + d[..., None] * strength, 0, 255)
    lab = np.array([P.lab(tuple(c)) for c in rgb.reshape(-1, 3)])
    dist = ((lab[:, None, :] - plab[None, :, :]) ** 2).sum(-1)
    idx = np.array(allowed)[dist.argmin(1)].reshape(h, w)
    idx[s[..., 3] < 128] = 0
    out = Image.fromarray(idx.astype(np.uint8), "P")
    out.putpalette(P.PAL)
    out.save(os.path.join(ROOT, "sprites", "soviet", "png", "%d.png" % sid), transparency=0)
    return w, h


TEAL = set(range(96, 104))           # blue-green ramp: turns grey-green foliage turquoise


def remap8(sid, exclude=TEAL, sat=1.45):
    """Re-pick the colours of palettize.py's 8bpp sprite (keeping its pixels and outline) from
    the render, without the excluded palette entries."""
    import palettize as P
    allowed = [i for i in range(256) if i not in P.NOT_FOR_ART and i not in P.CC and i not in exclude]
    near = P.nearest_factory(allowed)
    path = os.path.join(ROOT, "sprites", "soviet", "png", "%d.png" % sid)
    spr = Image.open(path)
    m = json.load(open(os.path.join(ROOT, "sprites", "soviet", "meta", "%d.json" % sid)))
    w, h, xo, yo = m["base"][:4]
    small = P.downsample(Image.open(os.path.join(RDIR, "%d.png" % sid)))
    sp, op = small.load(), spr.load()
    x0, y0 = W // 2 - 1 + xo, H // 2 + yo
    for y in range(h):
        for x in range(w):
            if op[x, y]:
                r, g, b, a = sp[x0 + x, y0 + y]
                l = 0.3 * r + 0.59 * g + 0.11 * b       # the palette is coarse: help foliage stay green
                op[x, y] = near(tuple(int(max(0, min(255, l + (c - l) * sat))) for c in (r, g, b)))
    spr.save(path, transparency=0)


def main():
    import jobs
    if sys.argv[1:2] == ["--remap"]:
        for a in sys.argv[2:]:
            remap8(int(a))
        return
    want = set(sys.argv[1:])
    todo = [j for j in jobs.JOBS if j["model"] == "terrain_ground" and
            (not want or str(j["id"]) in want or j["args"]["mat"] in want)]
    done = []
    for j in todo:
        rgba, xo, yo = paint(j["args"]["mat"], j["args"]["slope"])
        write_canvas(j["id"], rgba, xo, yo)
        done.append((j, rgba, xo, yo))
        print("painted", j["id"], j["args"], flush=True)
    if not done:
        return
    py = os.path.join(ROOT, ".venv", "bin", "python")
    subprocess.run([py, os.path.join(HERE, "palettize.py"), RDIR] + [str(j["id"]) for j, *_ in done],
                   check=True, stdout=subprocess.DEVNULL)
    for j, rgba, xo, yo in done:
        meta = os.path.join(ROOT, "sprites", "soviet", "meta", "%d.json" % j["id"])
        m = json.load(open(meta))
        w, h = dither8(j["id"], rgba, xo, yo)
        bw, bh, bxo, byo = m["base"][:4]
        assert (bw, bh, bxo, byo) == (w, h, xo, yo), (j["id"], m["base"], (w, h, xo, yo))
    print("done", len(done))


if __name__ == "__main__":
    main()
