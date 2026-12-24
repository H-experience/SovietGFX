"""The temperate grass: a steppe meadow painted blade by blade for terrain_gen.grass().

OpenTTD draws one sprite on every flat grass tile, so all variation has to lie inside one tile and comes back every
64 x 32 px. What gives the repeat away is not detail but the few longest waves of the texture: the eye joins them
into rows along the tile edges. So the plants are painted freely (paint_plants), and then the slow part of the
picture is set to a budget (BUDGET, shape_spectrum): per group of waves, how strong lightness and hue may vary.
The limits come from looking at ladders of rising strength on a large flat area at 1x:

* waves of 1 to 2 per tile, and all that run along the tile's own directions: almost nothing;
* waves of about 2 to 4 per tile at other angles, like (2, 1) or (3, -1): their crests make a lattice turned
  away from the tile diamond and finer than it, so they may carry the soft drift of dry and lush grass;
* waves of 4 to 8 per tile (clumps of 4 to 8 px): more again;
* hue drifts with less than half the strength of lightness: at the same strength it turned teal and rust;
* every wave of a group gets a similar strength, in all directions, so none of them stands out as a stripe.

The direction in which the wind lays the blades also drifts over the tile. That shows at 4x and costs nothing at 1x.
"""
import math
import numpy as np
import terrain_gen as G
from terrain_gen import N, T

M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566],
               [0.0883024619, 0.2817188376, 0.6299787005]])
M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099],
               [0.0259040371, 0.7827717662, -0.8086757660]])
I1, I2 = np.linalg.inv(M1), np.linalg.inv(M2)

MEAN = "#5c6a42"              # mean colour of the flat tile on screen
# waves per tile from, to; run along the tile's directions?; rms of OKLab lightness; rms of hue (dry - lush)
BUDGET = ((0.0, 1.9, None, 0.0012, 0.0008), (1.9, 4.0, True, 0.0020, 0.0012), (1.9, 4.0, False, 0.0062, 0.0026),
          (4.0, 8.0, True, 0.0020, 0.0008), (4.0, 8.0, False, 0.0105, 0.0024))
DRY = np.array([0.99, -0.14])  # direction of "drier" in OKLab a, b

# kinds of plants. Sizes in screen pixels at 1x; colour = OKLab offset from the meadow's mean.
#          count blades length      spread  lean  thick  L      a       b      tip (a paler, drier tip)
KINDS = {
    "turf":   (1500, 5, (0.7, 1.5), 0.55, 0.25, 0.30, (-0.010, 0.000, 0.000), 0.05),
    "fresh":  (170, 9, (1.0, 2.0), 0.50, 0.25, 0.30, (0.006, -0.006, 0.006), 0.06),
    "fescue": (120, 13, (1.3, 2.4), 0.35, 0.40, 0.24, (0.020, 0.003, -0.006), 0.08),
    "straw":  (110, 4, (1.4, 2.5), 0.30, 0.65, 0.22, (0.038, 0.014, 0.008), 0.10),
    "herb":   (70, 9, (0.5, 0.9), 0.55, 0.00, 0.45, (-0.028, -0.004, 0.000), 0.03),
}
FLOWERS = ((16, (0.13, 0.024, -0.012)), (14, (0.09, 0.026, 0.030)))    # yarrow, tansy


def to_lab(c):
    return np.cbrt(np.maximum(c @ M1.T, 0)) @ M2.T


def to_lin(lab):
    return np.clip((lab @ I2.T) ** 3 @ I1.T, 0, 1)


def _waves():
    kx, ky = G._freq()
    k = np.hypot(kx, ky)
    along = (kx == 0) | (ky == 0) | (np.abs(kx) == np.abs(ky))
    return k, along


def drift(seed):
    """Slow periodic field, unit variance, made only of waves that don't run along the tile's directions."""
    k, along = _waves()
    f = np.fft.fft2(np.random.default_rng(seed).standard_normal((N, N)))
    f = np.where((k > 2.1) & (k < 3.9) & ~along, f / np.maximum(np.abs(f), 1e-9), 0)
    f = np.real(np.fft.ifft2(f))
    return f / f.std()


def even_points(rng, n, near=None, tries=14):
    """n points on the torus, evenly spread as seen on screen (best candidate); also away from the points `near`."""
    pts = np.zeros((0, 2))
    for _ in range(n):
        c = rng.uniform(0, T, (tries, 2))
        d = np.full(tries, 1e9)
        for p, w in ((pts, 1.0), (near, 1.6)):
            if p is not None and len(p):
                e = (c[:, None] - p[None] + T / 2) % T - T / 2
                sx, sy = 2 * (e[..., 1] - e[..., 0]), e[..., 0] + e[..., 1]
                d = np.minimum(d, w * np.sqrt(sx ** 2 + (1.6 * sy) ** 2).min(1))
        pts = np.vstack([pts, c[d.argmax()]])
    return pts


def paint_plants(seed=1):
    """(lab offsets [N, N, 3], cover height [N, N] in screen px): blades standing up from their roots. Whatever roots
    nearest to the viewer hides what is behind it: at one point that is the blade reaching highest there."""
    rng = np.random.default_rng(seed)
    wind, dry = drift(seed + 100), drift(seed + 200)
    at = lambda f, p: f[(p[:, 0] / T * N).astype(int) % N, (p[:, 1] / T * N).astype(int) % N]
    out_i, out_pri, out_c = [], [], []

    def splat(root, sx, up, pri, c):
        s, d = -up, sx / 2
        i = np.floor((root[:, 0] + (s - d) / 2) / T * N).astype(int) % N
        j = np.floor((root[:, 1] + (s + d) / 2) / T * N).astype(int) % N
        out_i.append(i * N + j)
        out_pri.append(pri)
        out_c.append(c)

    big = None
    for name, (n, blades, (l0, l1), spread, lean, thick, colour, tip) in KINDS.items():
        if name == "turf":
            pts = even_points(rng, n, tries=3)
        else:
            pts = even_points(rng, n, big)
            big = pts if big is None else np.vstack([big, pts])
        m = n * blades
        root = np.repeat(pts, blades, 0)
        tuft = np.repeat(rng.standard_normal((n, 3)) * np.array([0.012, 0.003, 0.003]), blades, 0)
        fan = rng.uniform(-1, 1, m)
        base = fan * spread * 0.6
        length = rng.uniform(l0, l1, m) * (1 - 0.35 * np.abs(fan))
        bend = fan * spread + lean * (1 + 0.6 * at(wind, root)) + rng.normal(0, 0.15, m)
        col = np.array(colour) + tuft + rng.standard_normal((m, 3)) * np.array([0.020, 0.003, 0.003])
        d = at(dry, root)[:, None]
        col[:, 1:] += 0.004 * d * DRY
        steps, across = 40, 5
        t = (np.arange(steps) + 0.5) / steps
        for q in range(across):
            off = ((q + 0.5) / across - 0.5) * thick
            tt = np.tile(t, m)
            r = lambda v: np.repeat(v, steps, 0)
            sx = r(base) + r(bend) * r(length) * tt ** 1.6 + off * (1 - 0.75 * tt ** 2)
            up = r(length) * tt * (1 - 0.18 * np.abs(r(bend)) * tt)
            c = r(col)
            c[:, 0] += -0.050 * (1 - tt) ** 1.5 + tip * tt ** 2 + (0.014 if off < 0 else -0.010)
            c[:, 1] += 0.006 * tt ** 2
            splat(r(root), sx, up, up + r(rng.uniform(0, 0.05, m)), c)
    for n, colour in FLOWERS:
        pts = even_points(rng, n, big)
        big = np.vstack([big, pts])
        for _ in range(3):                                   # a few small heads per plant
            hx, hy = rng.normal(0, 0.55, n), rng.uniform(1.1, 1.9, n)
            size = rng.uniform(0.14, 0.24, n)
            for a in np.linspace(-1, 1, 9):
                for b in np.linspace(-1, 1, 9):
                    if a * a + b * b <= 1:
                        c = np.tile(np.array(colour), (n, 1)) + np.array([-0.03 * b - 0.02 * a, 0, 0])
                        splat(pts, hx + a * size * 1.2, hy - b * size, 5 + 0 * hx, c)
    i, pri, c = np.concatenate(out_i), np.concatenate(out_pri), np.concatenate(out_c)
    o = np.argsort(pri, kind="stable")
    lab = np.zeros((N * N, 3)) + np.array([-0.075, 0.004, -0.004])        # the dark between the plants
    top = np.zeros(N * N)
    lab[i[o]] = c[o]
    top[i[o]] = pri[o]
    return lab.reshape(N, N, 3), np.minimum(top, 2.5).reshape(N, N)


def shape_spectrum(lab):
    """Set the slow waves of a lit picture (OKLab) to BUDGET, keeping their positions."""
    k, along = _waves()
    kx, ky = G._freq()
    fx, fy = np.abs(ky - kx) / 2, np.abs(kx + ky)            # on screen
    # upright waves join up from tile to tile as columns, level ones as rows; favouring the slanted ones gave a
    # herringbone. So all directions take part, the upright ones a little less
    lying = 0.65 + 0.45 * fy / np.maximum(np.hypot(fx, fy), 1e-6)
    out = lab.copy()
    a, b = lab[..., 1], lab[..., 2]
    dry, rest = a * DRY[0] + b * DRY[1], b * DRY[0] - a * DRY[1]
    new = []
    for f, col in ((lab[..., 0], 3), (dry, 4), (rest, None)):
        F = np.fft.fft2(f)
        for row in BUDGET:
            lo, hi, ax = row[:3]
            sel = (k >= max(lo, 0.5)) & (k < hi) & (True if ax is None else along == ax)
            want = row[col] if col else 0.25 * row[4]
            amp = np.maximum(np.abs(F), 1e-12)
            ref = np.sqrt((amp[sel] ** 2).mean())
            flat = (amp / ref) ** 0.4 * lying                        # nearly equal strength: no wave stands out
            flat = flat / np.sqrt((flat[sel] ** 2).sum()) * want * N * N
            F = np.where(sel, F / amp * flat, F)
        F = np.where(along & (k >= 8) & (k < 48), 0.35 * F, F)       # each pass again: next to nothing is left
        new.append(np.real(np.fft.ifft2(F)))
    out[..., 0] = new[0]
    out[..., 1] = new[1] * DRY[0] - new[2] * DRY[1]
    out[..., 2] = new[1] * DRY[1] + new[2] * DRY[0]
    return out


def even_out(lab, limit=(1.7, 0.85, 1.4), size=(20.0, 32.0, 32.0)):
    """Press the extremes of the spots one sees at 1x (waves up to 20 per tile) together: no spot of the tile may be
    the darkest, lightest or greenest one, the eye would find it again on every tile. Red - green is pressed most and
    down to the single 1x pixel: the few brownest ones came out of the 8bpp palette as rows of brown dots."""
    out = lab.copy()
    for c in range(3):
        f = lab[..., c] - lab[..., c].mean()
        slow = G.smooth(f, size[c])
        s = limit[c] * slow.std()
        fine = f - slow
        near = np.sqrt(np.maximum(G.smooth(fine ** 2, 9.0), 1e-9))           # and the detail equally crisp everywhere
        out[..., c] += s * np.tanh(slow / s) - slow + fine * ((near.mean() / near) ** 0.8 - 1)
    return out


def natural(lab, want):
    """Keep single blades between straw and leaf green: no blue-green, no orange."""
    out = lab.copy()
    da, db = lab[..., 1] - want[1], lab[..., 2] - want[2]
    out[..., 1] = want[1] + np.where(da < 0, 0.014 * np.tanh(da / 0.014), 0.020 * np.tanh(da / 0.020))
    out[..., 2] = want[2] + np.where(db < 0, 0.018 * np.tanh(db / 0.018), 0.022 * np.tanh(db / 0.022))
    return out


_done = {}


def grass(seed=18):
    """(albedo, height). The seed is the calmest of 40 looked through at 4x: no curl or tuft one finds again."""
    if seed not in _done:
        lab, top = paint_plants(seed)
        h = 0.05 * G.smooth(top - top.mean(), 60.0) + 0.02 * G.noise(14, 40.0, 120.0, aniso=3.5)
        light = G.micro_light(h)[..., None]
        want = to_lab(G.col(MEAN))
        a = to_lin(want + lab - lab.mean((0, 1)))
        for i in range(5):
            lit = to_lab(a * light)
            lit = shape_spectrum(even_out(natural(lit, want)) if i in (0, 2) else even_out(lit) if i == 4 else lit)
            m = to_lab((to_lin(lit)).mean((0, 1)))
            a = to_lin(lit + want - m) / light
        _done[seed] = a, h
    a, h = _done[seed]
    return a.copy(), h.copy()
