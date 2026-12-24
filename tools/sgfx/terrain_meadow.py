"""The plants of the temperate grass: tufts and undergrowth painted blade by blade on the screen's pixel lattice.

terrain_grass.grass() calms the picture a little, lays a soft drift of lush and dry grass over it and hands it to
terrain_gen.
"""
import math
import numpy as np
from terrain_gen import N, T, col, even_field, grid

# The meadow is drawn from 1x upwards, blade by blade, on the screen's own pixel lattice. A flat tile repeats every
# (32, 16) and (-32, 16) screen pixels, so a stroke that sits in one 1x column does so on every tile, and the plain box
# average that makes the 2x and 1x sprites (and the ground copied under roads and track) keeps it as a clean
# one-pixel stroke instead of averaging it away. Tufts of many sizes stand over short undergrowth, loosely spread;
# soft drifts (even_field: the same everywhere, no spot that stands out) turn the green a little lighter and drier
# or darker and cooler over a few pixels, and the odd olive and straw tufts are spread evenly over the tile.
MEADOW_Z = 8               # drawing pixels per 1x screen pixel (twice the 4x sprite)
MEADOW_SEED = 75           # of 80 tried the most even one, at 1x and point-sampled for zooming out
TUFTS = 230                # per tile (about 1000 1x pixels)
# kind: (share, foot colour, blade colour, tip colour, height in 1x pixels, blades)
TUFT_KINDS = (
    ("straw", 0.06, "#4d4e34", "#70704a", "#8c8a5f", 2.8, 5),
    ("olive", 0.16, "#434b2f", "#686c40", "#7f8152", 2.6, 8),
    ("cool", 0.26, "#3c4a32", "#546845", "#687d56", 2.4, 8),
    ("fresh", 0.34, "#3f4e30", "#5f7146", "#788a5a", 2.7, 9),
    ("dark", 0.18, "#344129", "#435237", "#516343", 2.2, 8),
)
UNDER = 3000               # short blades of the undergrowth, per tile
FOOT = 0.30                # strength of the dark foot under a tuft
DRIFT, DRIFT_HUE = 0.09, 0.05      # light and warmth of the drifts
STROKE = 1.3               # the 1x strokes, a little bolder than the plain average of their blades
SPOT_MAX = (0.44, 0.10, 0.17)      # most a spot of 1x size may differ: light, red and blue against the green
WAVE_CAP = 1.8             # how far a slow wave may rise above the common strength
MEADOW_MEAN = "#5b6a42"    # mean colour of the flat tile: the old grass's, a touch warmer


def _torus_d2(p, q, ay=1.35):
    """Squared screen distance of point p to the points q on the tile's torus (rows count a little more: strokes stand upright)."""
    d = np.asarray(q, float) - p
    best = np.full(len(d), 1e9)
    for ox, oy in ((0, 0), (32, 16), (-32, 16), (32, -16), (-32, -16), (64, 0), (-64, 0), (0, 32), (0, -32)):
        best = np.minimum(best, (d[:, 0] + ox) ** 2 + (ay * (d[:, 1] + oy)) ** 2)
    return best


def _even_points(n, rng, tries=60):
    """n points in the 64 x 16 screen rectangle that covers one tile, best-candidate blue noise on the torus."""
    pts = np.empty((0, 2))
    for i in range(n):
        c = rng.uniform((0, 0), (64, 16), (tries, 2))
        if i:
            c = c[[int(np.argmax([_torus_d2(q, pts).min() for q in c]))]]
        pts = np.vstack([pts, c[:1]])
    # relax: pull each point to the middle of its cell (Lloyd, by samples)
    smp = np.stack(np.meshgrid(np.arange(0.25, 64, 0.5), np.arange(0.25, 16, 0.5)), -1).reshape(-1, 2)
    for _ in range(4):
        dd = np.stack([_torus_d2(q, smp) for q in pts])
        own = dd.argmin(0)
        for i in range(n):
            d = smp[own == i] - pts[i]
            for _k in range(2):
                d[:, 0] -= 64 * np.round(d[:, 0] / 64)
                d[:, 1] -= 32 * np.round(d[:, 1] / 32)
                far = np.abs(d[:, 0]) / 32 + np.abs(d[:, 1]) / 16 > 1
                d[far] -= np.sign(d[far]) * (32, 16)
            pts[i] += 0.7 * d.mean(0)
    return pts


def _spread_kinds(pts, shares, rng):
    """A kind for every point: each kind takes points far from its own kind, so each is spread evenly by itself."""
    left = list(range(len(pts)))
    kind = np.zeros(len(pts), int)
    for k in range(len(shares) - 1):
        mine = [left.pop(rng.integers(len(left)))]
        while len(mine) < round(shares[k] * len(pts)):
            d = np.array([_torus_d2(pts[i], pts[mine]).min() for i in left])
            mine.append(left.pop(int(d.argmax())))
        kind[mine] = k
    kind[left] = len(shares) - 1
    return kind


def _calm_waves(img, Z):
    """What the eye finds again on the next tile are the few slow waves that happen to be strong. Every wave longer
    than about 4 pixels at 1x is held to a common, falling envelope, so none stands out, and the single brightest,
    darkest and warmest spots are pressed down (SPOT_MAX); the strokes stay as drawn."""
    h, w = img.shape[:2]
    ky, kx = np.meshgrid(np.fft.fftfreq(h) * Z, np.fft.fftfreq(w) * Z, indexing="ij")       # cycles per 1x pixel
    k = np.hypot(kx, ky)
    mean = img.mean((0, 1))
    rel = img / mean - 1
    parts = np.stack([rel[..., 1], rel[..., 0] - rel[..., 1], rel[..., 2] - rel[..., 1]], -1)     # light, red and blue against it
    for c, most in enumerate(SPOT_MAX):
        F = np.fft.fft2(parts[..., c])
        spot = np.real(np.fft.ifft2(F * np.exp(-(k / 0.42) ** 2)))                  # about one 1x pixel wide
        F = np.fft.fft2(parts[..., c] - spot + most * np.tanh(STROKE * spot / most))
        m = np.abs(F)
        ref = np.median(m[(k > 0.2) & (k < 0.3) & (m > 1e-6 * m.max())])        # (every second wave of the double tile is empty)
        cap = ref * WAVE_CAP * np.clip(k / 0.18, 0, 1) ** 1.2
        F *= np.where((k < 0.32) & (m > cap), cap / np.maximum(m, 1e-9), 1)
        F[0, 0] = 0
        parts[..., c] = np.real(np.fft.ifft2(F))
    g = parts[..., 0]
    return np.clip(mean * (1 + np.stack([g + parts[..., 1], g, g + parts[..., 2]], -1)), 0.004, 1)


_meadow = None


def meadow():
    """The painted meadow on the screen lattice: (rgb linear, height), arrays (32 Z, 64 Z) = two tiles, periodic."""
    global _meadow
    if _meadow is not None:
        return _meadow
    Z = MEADOW_Z
    rng = np.random.default_rng(MEADOW_SEED)
    w, h, pad = 64 * Z, 32 * Z, 6 * Z
    drift = even_field(MEADOW_SEED + 1, ((3.5, 7.0, 0.8), (7.0, 13.0, 0.7)))
    warm = even_field(MEADOW_SEED + 2, ((3.0, 6.0, 0.8), (6.0, 12.0, 0.5)))

    def at(f, sx, sy):                                  # field f under screen point (sx, sy) of a flat tile
        return f[int((sy - sx / 2) / 2 * N / T) % N, int((sy + sx / 2) / 2 * N / T) % N]

    img = np.ones((h + 2 * pad, w, 3)) * col("#44533a")
    hgt = np.zeros((h + 2 * pad, w))
    marks, feet = [], []

    def add(bx, by, lean, ln, wd, foot, mid, tip):
        for ox, oy in ((0, 0), (32, 16)):
            for wrap in (-32, 0, 32):
                y = by + oy + wrap
                if -5 < y < 37:
                    marks.append((y, bx + ox, lean, ln, wd, foot, mid, tip))

    def tone(c, px, py):
        d, q = np.clip(at(drift, px, py), -2, 2), np.clip(at(warm, px, py), -2, 2)
        return c * (1 + DRIFT * d) * (1 + DRIFT_HUE * q * np.array([1.0, 0.0, -1.0]))

    greens = [col(c) for c in ("#586940", "#53663f", "#5e6b42", "#4e6040", "#666c45")]
    for px, py in rng.uniform((0, 0), (64, 16), (UNDER, 2)):
        c = tone(greens[rng.integers(len(greens))] * rng.uniform(0.8, 1.2), px, py)
        add(px, py, rng.normal(0, 0.45), rng.uniform(0.8, 1.9), 0.25, c * 0.62, c, c * 1.22)
    pts = _even_points(TUFTS, rng, 5)
    kinds = _spread_kinds(pts, [k[1] for k in TUFT_KINDS], rng)
    for (px, py), k in zip(pts, kinds):
        _, _, foot, mid, tip, ln, nb = TUFT_KINDS[k]
        px, py = math.floor(px) + 0.5, math.floor(py) + 0.95       # in the middle of a 1x column, foot at the bottom of a 1x row
        size = rng.choice((0.7, 1.0, 1.35), p=(0.35, 0.45, 0.2))
        feet.append((px, py, size))
        foot, mid, tip = (tone(col(c), px, py) for c in (foot, mid, tip))
        ln = ln * size ** 0.6 * rng.uniform(0.9, 1.1)
        side = rng.normal(0, 0.28)
        nb = max(3, round(nb * size))
        for b in range(nb):
            u = (b + 0.5) / nb * 2 - 1
            f = rng.uniform(0.85, 1.15)
            add(px + (0.36 * u + rng.normal(0, 0.05)) * size, py + rng.uniform(-0.3, 0.15), 0.55 * u * size + side + rng.normal(0, 0.18),
                ln * (1 - 0.35 * abs(u)) * rng.uniform(0.7, 1.08), 0.26, foot, mid * f, tip * f)
    # the dark feet lie under all blades
    yy, xx = np.mgrid[0:h + 2 * pad, 0:w]
    dark = np.zeros((h + 2 * pad, w))
    for fx, fy, size in feet:
        for ox, oy in ((0, 0), (32, 16)):
            for wrap in (-32, 0, 32):
                cy = fy + oy + wrap
                if -6 < cy < 38:
                    dx = ((xx + 0.5) / Z - fx - ox + 32) % 64 - 32
                    dark += np.exp(-(dx / (0.7 * size)) ** 2 - (((yy + 0.5 - pad) / Z - cy) / 0.5) ** 2)
    marks.sort(key=lambda m: m[0])
    for y, x, lean, ln, wd, foot, mid, tip in marks:
        n = int(ln * Z * 1.3) + 2
        t = np.linspace(0, 1, n)
        cx = (x + lean * t ** 1.7) * Z
        cy = (y - ln * t) * Z + pad
        r = wd * Z / 2 * (1 - 0.65 * t)
        for i in range(n):
            j0, i0 = int(cy[i]), int(math.floor(cx[i]))
            if not 0 <= j0 < img.shape[0]:
                continue
            a = np.arange(i0 - 2, i0 + 3)
            cov = np.clip(r[i] + 0.5 - np.abs(a + 0.5 - cx[i]), 0, 1)[:, None]
            c = foot + (mid - foot) * t[i] / 0.45 if t[i] < 0.45 else mid + (tip - mid) * (t[i] - 0.45) / 0.55
            a = a % w
            img[j0, a] = img[j0, a] * (1 - cov) + c * cov
            hgt[j0, a] = np.maximum(hgt[j0, a] * (1 - cov[:, 0]), t[i] * ln * cov[:, 0])
    img = img * (1 - FOOT * np.clip(dark, 0, 1))[..., None]
    img, hgt = img[pad:pad + h], hgt[pad:pad + h]
    img = _calm_waves(img, Z)
    _meadow = img, hgt
    return _meadow


def tile():
    """(albedo, height): meadow() laid out in world coordinates, so slopes and joints work as for every ground."""
    img, hgt = meadow()
    X, Y = grid()
    Z = MEADOW_Z
    u = ((2 * (Y - X)) % 64) * Z - 0.5                  # screen x, y of a flat tile
    v = ((X + Y) % 32) * Z - 0.5
    i0, j0 = np.floor(u).astype(int), np.floor(v).astype(int)
    fu, fv = u - i0, v - j0

    def take(t):
        a, b = (fu, fv) if t.ndim == 2 else (fu[..., None], fv[..., None])
        i, j, i1, j1 = i0 % (64 * Z), j0 % (32 * Z), (i0 + 1) % (64 * Z), (j0 + 1) % (32 * Z)
        return (t[j, i] * (1 - a) + t[j, i1] * a) * (1 - b) + (t[j1, i] * (1 - a) + t[j1, i1] * a) * b
    a, h = take(img), take(hgt)
    a = a * (col(MEADOW_MEAN) / a.mean((0, 1)))
    return a, 0.012 * (h - h.mean())
