"""terrain_rough.py - what grows and lies on temperate rough land (4000-4022) and rocky land (4023-4060); all climates' stones.

terrain_gen.paint() paints the ground; this module gives it two things per material:
* a ground texture: grass() exactly as next door, with soft patches laid on it (worn earth, wet peat, contact shadows).
  Whatever grass() looks like, the tile edges stay grass, so any two of these tiles, or one and plain grass, join;
* a scene: single plants (blades, leaves, flowers) and boulders, drawn in screen space at their true height,
  back to front. Nothing with an outline is cut by the tile edge: things keep clear of it by their own size (fits()), and
  between them the grass runs through, so neither a diamond nor a lattice of bare edges shows.

OpenTTD draws flat rough land by position: rough0, 1 and 2 on two tiles in eight each, rough3 and 4 on one each. The
calm ones (tussocks, meadow, willow scrub) are the common ones, the ones the eye remembers (bog, old wheel track)
the rare ones. Slopes have one sprite each: tussocks and a little scrub, scattered differently on every slope.
Rocky land has two sets (rocks, rocksb), on alternating tiles: see sprites/extra/extra-rocks.pnml. scatter() lays the stones
out for a whole field, over the tile edges, and boulder(), ledge() and shard() draw them; climate_terrain.py uses these too.
"""
import math
import numpy as np
from PIL import Image, ImageDraw

import terrain_gen as G

T = G.T
AA = 3                      # supersampling of the scene on top of the 4x canvas
UP = 1 / G.Z_M              # 1x screen pixels per metre of height (a world unit is a metre)
VIEW = np.array([1.0, 1.0, 2 * G.Z_M])      # towards the viewer: the line of points one pixel shows
VIEW = VIEW / np.linalg.norm(VIEW)


def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


# ------------------------------------------------------------------ drawing on one slope

class Canvas:
    """The scene layer of slope sprite k: straight sRGB colours + coverage, AA times the 4x canvas."""

    def __init__(self, k, w1, h1, xo, yo):
        self.k, self.xo, self.yo = k, xo, yo
        self.S = G.SS * AA
        self.im = Image.new("RGBA", (w1 * self.S, h1 * self.S), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def z(self, x, y):
        return float(G.height_z(self.k, np.array(float(x)), np.array(float(y))))

    def at(self, x, y):
        """1x sprite position of the ground at world (x, y)."""
        return 2 * (y - x) - self.xo + 1, x + y - self.z(x, y) - self.yo

    def light(self, x, y):
        return self.slope(x, y) ** (1 / 2.2)  # the light factor is linear, the plants' colours are sRGB

    def slope(self, x, y):
        """Light factor of the hillside; what stands on it stands upright and takes less of the extra sun than the ground."""
        s = float(G.slope_light(self.k, np.array(float(x)), np.array(float(y))))
        return 1 + 0.35 * (s - 1) if s > 1 else s

    def poly(self, pts, c, f=1.0):
        c = tuple(int(max(0, min(255, v * f))) for v in c)
        self.d.polygon([(x * self.S, y * self.S) for x, y in pts], fill=c + (255,))


def fits(x, y, half, high):
    """May something `half` metres to each side and `high` metres tall stand at (x, y) without the tile edge cutting it?"""
    up = high * UP / 2 + 0.15                 # the top shows further north, over both northern edges
    side = half * 0.75 + 0.15
    return x - max(up, side) > 0 and y - max(up, side) > 0 and x + side < T and y + side < T


def blade(cv, px, py, lean, high, wide, dark, light, f):
    """One curved blade of grass from (px, py): lean and high in 1x pixels, darker at its foot."""
    n = 3
    P = [(px + lean * (i / n) ** 1.7, py - high * (i / n) * (1 - 0.12 * abs(lean) / (high + 0.1) * i / n)) for i in range(n + 1)]
    for i in range(n):
        w0, w1 = wide * (1 - i / n) / 2 + 0.02, wide * (1 - (i + 1) / n) / 2 + 0.02
        (x0, y0), (x1, y1) = P[i], P[i + 1]
        cv.poly([(x0 - w0, y0), (x0 + w0, y0), (x1 + w1, y1), (x1 - w1, y1)], dark + (light - dark) * ((i + 0.8) / n), f)


GREEN = (rgb("#46532f"), rgb("#75824c"))
OLIVE = (rgb("#4c5431"), rgb("#87854f"))
STRAW = (rgb("#6a6540"), rgb("#a89c68"))
SEDGE = (rgb("#3c4a2b"), rgb("#7d8b48"))
RUST = (rgb("#5a4c2e"), rgb("#a08048"))


def tuft(cv, rng, x, y, high, r, n, cols, spread=0.55):
    """A tussock: n blades fanning out from a foot of radius r, `high` metres tall."""
    f = cv.light(x, y)
    a, q = rng.uniform(0, 2 * math.pi, n), np.sqrt(rng.random(n)) * r
    bx, by = x + q * np.cos(a), y + q * np.sin(a)
    for i in np.argsort(bx + by):
        px, py = cv.at(bx[i], by[i])
        side = (by[i] - y - (bx[i] - x)) / (r + 1e-6)                  # -1 left .. 1 right on screen
        h = high * UP * rng.uniform(0.55, 1.05) * (1 - 0.25 * abs(side))
        dark, light = cols[int(rng.integers(len(cols)))]
        blade(cv, px, py, h * (spread * side + rng.normal(0, 0.22)), h, rng.uniform(0.24, 0.42), dark, light,
              f * rng.uniform(0.86, 1.1) * (1 - 0.08 * side))


def flower(cv, rng, x, y, kind):
    f = cv.light(x, y) * rng.uniform(0.9, 1.06)
    px, py = cv.at(x, y)
    if kind == "fireweed":                                              # a leafy stem with a spike of dull magenta
        h = rng.uniform(1.0, 1.6) * UP
        ln = rng.normal(0, 0.08) * h
        blade(cv, px, py, ln, h, 0.34, rgb("#47502f"), rgb("#6f5a4a"), f)
        for i in range(4):
            u = rng.uniform(0.1, 0.5)
            s = rng.choice((-1, 1))
            cv.poly([(px + ln * u * u, py - h * u), (px + ln * u + s * 0.75, py - h * u - 0.35), (px + ln * u, py - h * u - 0.22)], rgb("#66713f"), f)
        for i in range(11):
            u = i / 10
            w = 0.55 * (1 - u) + 0.12
            qx, qy = px + ln * (0.5 + 0.5 * u) ** 1.7 + rng.uniform(-w, w) * 0.8, py - h * (0.5 + 0.5 * u)
            c = rgb("#946a80") if rng.random() < 0.6 else rgb("#7c566c")
            cv.poly([(qx - 0.2, qy), (qx, qy - 0.2), (qx + 0.2, qy), (qx, qy + 0.18)], c, f)
        return
    h = {"camomile": 0.5, "cornflower": 0.6, "buttercup": 0.45, "yarrow": 0.6}[kind] * UP * rng.uniform(0.7, 1.15)
    ln = rng.normal(0, 0.15) * h
    blade(cv, px, py, ln, h, 0.16, rgb("#4a5632"), rgb("#6d7a45"), f)
    qx, qy = px + ln, py - h
    if kind == "camomile":
        cv.poly([(qx + 0.29 * math.cos(t), qy + 0.2 * math.sin(t)) for t in np.arange(8) * math.pi / 4], rgb("#cdc9b6"), f)
        cv.poly([(qx - 0.1, qy), (qx, qy - 0.08), (qx + 0.1, qy), (qx, qy + 0.08)], rgb("#b39a45"), f)
    elif kind == "yarrow":
        cv.poly([(qx - 0.36, qy), (qx - 0.15, qy - 0.15), (qx + 0.15, qy - 0.15), (qx + 0.36, qy), (qx, qy + 0.12)], rgb("#b9b49c"), f)
    else:
        c = rgb("#66749c") if kind == "cornflower" else rgb("#b5a04c")
        cv.poly([(qx - 0.25, qy), (qx, qy - 0.2), (qx + 0.25, qy), (qx, qy + 0.17)], c, f)


WILLOW = (rgb("#2f3c24"), rgb("#54653b"), rgb("#828f60"))
SALLOW = (rgb("#364024"), rgb("#5f6939"), rgb("#8d8d56"))              # a yellower one


def bush(cv, rng, x, y, w, high, cols):
    """Low willow scrub: thin stems fanning out of one stool, lance-shaped leaves along them; open, uneven outline."""
    f = cv.light(x, y)
    px, py = cv.at(x, y)
    n = int(8 + 4 * w)
    leaves = []
    W1 = w * 1.41 * 2 / 2                                               # half width in 1x pixels
    for s in range(n):
        u = (s + rng.uniform(0.1, 0.9)) / n * 2 - 1
        depth = rng.uniform(-0.5, 0.5) * w
        tipx = u * W1 * rng.uniform(0.75, 1.15)
        tiph = high * UP * (1 - 0.55 * abs(u) ** 1.6) * rng.uniform(0.55, 1.3)
        base = (px + u * 0.25 * W1, py + depth * 0.9)
        tip = (px + tipx, base[1] - tiph)
        mid = (base[0] + 0.35 * (tip[0] - base[0]), base[1] - 0.6 * tiph)
        pts = []
        for t in np.linspace(0, 1, 7):
            pts.append(((1 - t) ** 2 * base[0] + 2 * t * (1 - t) * mid[0] + t * t * tip[0],
                        (1 - t) ** 2 * base[1] + 2 * t * (1 - t) * mid[1] + t * t * tip[1]))
        for a, b in zip(pts, pts[1:]):
            cv.poly([(a[0] - 0.1, a[1]), (a[0] + 0.1, a[1]), (b[0] + 0.07, b[1]), (b[0] - 0.07, b[1])], rgb("#5b4a36"), f)
        for _ in range(int(16 + 9 * high)):
            t = 1 - 0.85 * rng.random() ** 1.3
            i = min(5, int(t * 6))
            fr = t * 6 - i
            lx = pts[i][0] * (1 - fr) + pts[i + 1][0] * fr + rng.normal(0, 0.42)
            ly = pts[i][1] * (1 - fr) + pts[i + 1][1] * fr + rng.normal(0, 0.3)
            up = (base[1] - ly) / (high * UP)
            lit = 0.58 * up - 0.09 * (lx - px) / W1 + 0.12 * depth / w + rng.normal(0.08, 0.22)
            leaves.append((lit, lx, ly))
    leaves.sort()
    for lit, lx, ly in leaves:
        lit = min(1.0, max(0.0, lit)) * 2
        c = cols[0] + (cols[1] - cols[0]) * lit if lit < 1 else cols[1] + (cols[2] - cols[1]) * (lit - 1)
        a = rng.uniform(-0.2, 1.1) * (1 if lx > px else -1)
        L, B = rng.uniform(0.5, 0.95), rng.uniform(0.16, 0.26)
        dx, dy = L * math.cos(a) * (1 if lx > px else -1), -L * math.sin(abs(a)) * (1 if a * (lx - px) > 0 else -1)
        nx, ny = -dy / L * B, dx / L * B
        cv.poly([(lx - dx / 2, ly - dy / 2), (lx + nx, ly + ny), (lx + dx / 2, ly + dy / 2), (lx - nx, ly - ny)], c, f)


# ------------------------------------------------------------------ solid things: traced, one patch each

def _hash3(i, j, k, seed):
    n = (i * 374761393 + j * 668265263 + k * 2147483647 + seed * 1274126177) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
    return ((n ^ (n >> 16)) & 0xffff) / 32767.5 - 1.0


def vnoise(p, f, seed):
    """Smooth 3D value noise, -1..1, at points p (..., 3)."""
    q = p * f
    i = np.floor(q).astype(np.int64)
    t = q - i
    t = t * t * (3 - 2 * t)
    out = 0.0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (t[..., 0] if a else 1 - t[..., 0]) * (t[..., 1] if b else 1 - t[..., 1]) * (t[..., 2] if c else 1 - t[..., 2])
                out = out + w * _hash3(i[..., 0] + a, i[..., 1] + b, i[..., 2] + c, seed)
    return out


SUN = G.SUN


def trace(cv, x, y, reach, high, sdf, shade_fn):
    """Draw the solid sdf(p) (metres, p relative to the ground at (x, y)) with colours shade_fn(p, n) (linear)."""
    px, py = cv.at(x, y)
    S = cv.S
    x0, x1 = int((px - reach * 3.1 - 0.5) * S), int((px + reach * 3.1 + 0.5) * S)
    y0, y1 = int((py - high * UP - reach * 2.0 - 0.5) * S), int((py + reach * 2.3 + 0.5) * S)      # (more in front: downhill the foot lies lower)
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(cv.im.width, x1), min(cv.im.height, y1)
    if x1 <= x0 or y1 <= y0:
        return
    jj, ii = np.mgrid[y0:y1, x0:x1].astype(float)
    sx, sy = (ii + 0.5) / S - px, (jj + 0.5) / S - py
    o = np.stack([(sy - sx / 2) / 2, (sy + sx / 2) / 2, np.zeros_like(sx)], -1)     # on the level plane through (x, y)
    t = np.full(sx.shape, reach * 1.6 + high)
    for _ in range(46):
        t = t - 0.8 * sdf(o + VIEW * t[..., None])
        t = np.maximum(t, -reach * 2)
    p = o + VIEW * t[..., None]
    z0 = cv.z(x, y)
    ground = (G.height_z(cv.k, np.clip(p[..., 0] + x, 0, T), np.clip(p[..., 1] + y, 0, T)) - z0) * G.Z_M
    hit = (np.abs(sdf(p)) < 0.03) & (p[..., 2] > ground)
    if not hit.any():
        return
    frame = [hit[:, 0].any() and x0 > 0, hit[:, -1].any() and x1 < cv.im.width, hit[0].any() and y0 > 0, hit[-1].any() and y1 < cv.im.height]
    assert not any(frame), "stone at (%.1f, %.1f) is cut by its own frame: give trace() more reach %s" % (x, y, frame)
    e = 0.03
    n = np.stack([sdf(p + e * np.eye(3)[i]) - sdf(p - e * np.eye(3)[i]) for i in range(3)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
    c = shade_fn(p, n, p[..., 2] - ground)
    out = np.dstack([G.lin2srgb(c * cv.slope(x, y)), hit * 255.0]).round().clip(0, 255).astype(np.uint8)
    cv.im.alpha_composite(Image.fromarray(out, "RGBA"), (x0, y0))
    cv.d = ImageDraw.Draw(cv.im)


def sunlight(n, up):
    """Overcast light: mostly the sky, some sun, dark where the thing meets the ground."""
    sky = 0.5 + 0.5 * n[..., 2]
    lam = np.clip(n @ SUN, 0, None) / SUN[2]
    return (0.10 + 0.40 * sky + 0.62 * lam) * (0.55 + 0.45 * G.sstep(0.0, 0.45, up))


STONE, STONE_DK, STONE_PINK = G.col("#827f74"), G.col("#504f4b"), G.col("#7f7064")
LICHEN, OCHRE, MOSS = G.col("#989a80"), G.col("#a08c4e"), G.col("#5c6a37")


def boulder(cv, rng, x, y, r, tall):
    """A glacial granite boulder, half sunk: a worn ellipsoid with a few flattened sides, lichen and a mossy foot."""
    seed = int(rng.integers(1 << 20))
    rad = np.array([r * rng.uniform(1.05, 1.35), r * rng.uniform(0.8, 1.0), tall * 1.45])
    ang = rng.uniform(0, math.pi)
    ca, sa = math.cos(ang), math.sin(ang)
    planes = []
    n = int(rng.integers(5, 8))
    for i in range(n):
        t = 2 * math.pi * (i + rng.uniform(-0.38, 0.38)) / n
        up = rng.uniform(0.05, 0.9)
        v = np.array([math.cos(t), math.sin(t), up])
        planes.append((v / np.linalg.norm(v), rng.uniform(0.66, 0.90)))
    for lo, hi in ((0.60, 0.70), (0.66, 0.78)):                 # a broad back, broken in two
        v = np.array([rng.uniform(-0.45, 0.45), rng.uniform(-0.45, 0.45), 1.0])
        planes.append((v / np.linalg.norm(v), rng.uniform(lo, hi)))
    small = r < 0.6
    tone = rng.uniform(0.86, 1.1)
    pink = rng.uniform(0, 0.8)

    def local(p):
        return np.stack([p[..., 0] * ca + p[..., 1] * sa, -p[..., 0] * sa + p[..., 1] * ca, p[..., 2]], -1)

    def sdf(p):
        q = local(p) / rad
        l = np.linalg.norm(q, axis=-1) + 1e-9
        d = l - 1
        for v, at in planes:                                  # smooth intersection with the flat sides
            e = q @ v - at
            m = np.clip(0.5 + 0.5 * (e - d) / 0.05, 0, 1)
            d = d * (1 - m) + e * m + 0.05 * m * (1 - m)
        d = d + 0.05 * vnoise(p, 1.6 / r, seed)
        if not small:
            d = d + 0.022 * vnoise(p, 5.0 / r, seed + 1)
        return d * rad.min() * 0.95

    def colour(p, n, up):
        g1, g2 = vnoise(p, 1.3, seed + 2), vnoise(p, 9.0, seed + 3)
        c = G.mix(STONE_DK, STONE, 0.72 + 0.2 * g1 + 0.22 * g2)
        c = G.mix(c, STONE_PINK, np.clip(pink * (0.5 + 0.7 * g1), 0, 0.7))
        li = G.sstep(0.18, 0.4, vnoise(p, 2.6, seed + 4) + 0.35 * vnoise(p, 8.0, seed + 5)) * np.clip(0.3 + n[..., 2], 0, 1)
        c = G.mix(c, LICHEN, 0.55 * li)
        c = G.mix(c, OCHRE, 0.45 * G.sstep(0.45, 0.6, vnoise(p, 4.0, seed + 6)) * np.clip(n[..., 2] + 0.2, 0, 1))
        crack = 1 - G.sstep(0.0, 0.05, np.abs(vnoise(p, 0.9 / max(r, 0.6), seed + 7) + 0.12 * vnoise(p, 4.0, seed + 8)))
        c = c * (1 - 0.35 * crack * (not small))[..., None]
        moss = G.sstep(0.55, 0.05, up / max(tall, 0.4) - 0.22 * vnoise(p, 3.0, seed + 9)) * 0.75
        moss = np.maximum(moss, 0.6 * G.sstep(0.35, 0.55, vnoise(p, 1.5, seed + 10)) * G.sstep(0.6, 0.95, n[..., 2]))
        c = G.mix(c, MOSS * 1.1, moss)
        return c * (tone * sunlight(n, up))[..., None]
    trace(cv, x, y, max(rad[0], rad[1]), tall, sdf, colour)


# Weathered sandstone of the south: low ledges of layered rock, half sunk in the sand, and the scree that fell off them.
SST, SST_L, SST_D, SST_RED = G.col("#a08762"), G.col("#bba680"), G.col("#6a523a"), G.col("#8f6f50")
SST_SAND = G.col("#b3a27e")


def _sunk(c, p, up, seed, high):
    """Sand blown against the foot of a stone, so that it comes out of the ground without an edge."""
    line = high * (1 + 0.8 * vnoise(p, 1.1, seed)) + 0.05 * vnoise(p, 5.0, seed + 1)
    return G.mix(c, SST_SAND, 0.9 * G.sstep(line + 0.10, line - 0.06, up))


def _daylight(n, up):
    """sunlight() with less dark at the foot: bright sand lights the rock from below."""
    sky = 0.5 + 0.5 * n[..., 2]
    lam = np.clip(n @ SUN, 0, None) / SUN[2]
    return (0.10 + 0.30 * sky + 0.72 * lam) * (0.78 + 0.22 * G.sstep(0.0, 0.4, up))


def ledge(cv, rng, x, y, r, tall, rise):
    """An outcrop: beds of sandstone that come out of the sand at a slant, rise towards the direction `rise` and break off
    there in a crumbling face. Several lobes, worn edges; the hard beds stand out a little over the soft ones."""
    seed = int(rng.integers(1 << 20))
    ang = rise + rng.normal(0, 0.28)
    ca, sa = math.cos(ang), math.sin(ang)
    dip = rng.uniform(0.20, 0.36)
    el = rng.uniform(1.1, 1.4)                               # longer along the face than along the dip
    lobes = []
    for i in range(3):
        cx, cy, q = (0.0, 0.0, 0.80) if not i else (rng.uniform(-0.35, 0.25), (-1) ** i * rng.uniform(0.35, 0.55), rng.uniform(0.40, 0.58))
        n = int(rng.integers(5, 8))
        sides = [(2 * math.pi * (j + rng.uniform(-0.36, 0.36)) / n, q * r * rng.uniform(0.74, 1.0)) for j in range(n)]
        lobes.append((cx * r, cy * r, [(math.cos(t), math.sin(t), at) for t, at in sides], tall * (1.0 if not i else rng.uniform(0.55, 0.9))))
    zs, back, beds = [], [], []
    w, b = -2.0, 0.0
    while w < tall + 0.8:
        th = rng.uniform(0.20, 0.55)
        nick = rng.uniform(0.02, 0.10)
        zs += [w + 0.05, w + 0.7 * th, w + 0.88 * th]
        back += [b, b + 0.02, b + nick]
        beds.append((w, rng.uniform(-1, 1)))
        w += th
        b += rng.uniform(0.0, 0.10) * r * (w > 0)
    bw, bt = np.array([q[0] for q in beds]), np.array([q[1] for q in beds])
    warm, tone = rng.uniform(0.2, 0.6), rng.uniform(0.94, 1.03)

    def local(p):
        u, v = p[..., 0] * ca + p[..., 1] * sa, -p[..., 0] * sa + p[..., 1] * ca       # u: up the dip, v: along the face
        return u, v / el, p[..., 2] - dip * (u - 0.3 * r) - 0.10 * vnoise(p, 0.8, seed + 11)

    def sdf(p):
        u, v, w = local(p)
        flat = np.stack([p[..., 0], p[..., 1], 0.5 * p[..., 2]], -1)
        wear = 0.17 * r * vnoise(flat, 1.4 / r, seed) + 0.10 * vnoise(flat, 2.6, seed + 1) + 0.045 * vnoise(p, 6.0, seed + 12)
        cut = np.abs(vnoise(flat, 0.8, seed + 2) + 0.2 * vnoise(p, 3.0, seed + 13))                                         # joints, weathered open
        wear = wear + np.interp(w, zs, back) + 0.09 * G.sstep(0.09, 0.0, cut)
        crown = 0.16 * vnoise(p, 1.2, seed + 3) + 0.05 * vnoise(p, 4.0, seed + 4) + 0.06 * G.sstep(0.09, 0.0, cut)
        out = np.full(u.shape, 9.0)
        for cu, cv_, sides, high in lobes:
            d = np.hypot(u - cu, v - cv_) - 1.12 * max(q[2] for q in sides)
            for a, b_, at in sides:
                d = np.maximum(d, (u - cu) * a + (v - cv_) * b_ - at)
            d = d + wear + 0.22 * np.clip(p[..., 2], 0, None)                          # the face leans back
            top = w - high + crown
            k = 0.20
            m = np.clip(0.5 + 0.5 * (top - d) / k, 0, 1)
            out = np.minimum(out, d * (1 - m) + top * m + k * m * (1 - m))
        return 0.66 * out

    def colour(p, n_, up):
        u, v, w = local(p)
        t = np.interp(w, bw, bt)
        thin = vnoise(np.stack([0.4 * u, 0.4 * v, 7.0 * w], -1), 1.0, seed + 5)
        g, g2 = vnoise(p, 9.0, seed + 6), vnoise(p, 2.2, seed + 7)
        c = G.mix(SST, SST_L, np.clip(0.36 + 0.24 * t + 0.16 * thin + 0.14 * g + 0.2 * g2, 0, 1))
        c = G.mix(c, SST_RED, np.clip(warm * (0.35 - 0.4 * t) + 0.2 * g2, 0, 0.6))
        wall = G.sstep(0.80, 0.35, n_[..., 2])
        c = G.mix(c, SST_D, wall * np.clip(0.34 - 0.25 * t + 0.35 * g2 - 0.2 * thin, 0, 0.75))
        nick = np.interp(w, zs, back) - np.interp(w - 0.10, zs, back)
        c = c * (1 - 0.22 * G.sstep(0.02, 0.08, nick) * wall)[..., None]           # shade in the soft beds
        lies = G.sstep(0.80, 0.97, n_[..., 2]) * G.sstep(-0.3, 0.5, vnoise(p, 1.3, seed + 8) + 0.3 * g)
        c = G.mix(c, SST_SAND, 0.65 * lies)                                          # sand lying on the flat tops
        c = _sunk(c, p, up, seed + 9, 0.12)
        return c * (tone * _daylight(n_, up))[..., None]
    trace(cv, x, y, 1.15 * el * r + 0.15, tall * 1.3 + 0.1, sdf, colour)


def shard(cv, rng, x, y, r, tall):
    """A fallen piece of a bed: a flat angular block, lying a little askew."""
    seed = int(rng.integers(1 << 20))
    ang, tx, ty = rng.uniform(0, math.pi), rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3)
    ca, sa = math.cos(ang), math.sin(ang)
    n = int(rng.integers(4, 7))
    sides = []
    for i in range(n):
        t = 2 * math.pi * (i + rng.uniform(-0.3, 0.3)) / n
        sides.append((math.cos(t), math.sin(t), r * rng.uniform(0.68, 1.0)))
    tone, red = rng.uniform(0.86, 1.02), rng.uniform(0.0, 0.3)

    def sdf(p):
        u, v = p[..., 0] * ca + p[..., 1] * sa, -p[..., 0] * sa + p[..., 1] * ca
        d = np.hypot(0.8 * u, v) - 1.12 * r                     # (four sides alone may run out into a spike)
        for a, b, at in sides:
            d = np.maximum(d, 0.8 * u * a + v * b - at + 0.25 * p[..., 2])
        top = p[..., 2] - tx * u - ty * v - tall
        k = 0.12 * r
        m = np.clip(0.5 + 0.5 * (top - d) / k, 0, 1)
        return 0.75 * (d * (1 - m) + top * m + k * m * (1 - m) + 0.10 * r * vnoise(p, 1.6 / r, seed))

    def colour(p, n_, up):
        g = vnoise(p, 5.0, seed + 1)
        c = G.mix(SST, SST_L, np.clip(0.45 + 0.35 * g, 0, 1))
        c = G.mix(c, SST_RED, np.full(up.shape, red))
        c = G.mix(c, SST_D, 0.35 * G.sstep(0.7, 0.3, n_[..., 2]))
        c = _sunk(c, p, up, seed + 2, 0.16 * tall)
        return c * (tone * _daylight(n_, up))[..., None]
    trace(cv, x, y, 1.9 * r + 0.1, 1.5 * tall, sdf, colour)


def pebble(cv, rng, x, y, r):
    """A stone too small to trace: a lit top, a dark side and a speck of shadow."""
    f = cv.light(x, y) * rng.uniform(0.9, 1.08)
    px, py = cv.at(x, y)
    w, h = r * 2.6, r * 2.0
    a = rng.uniform(-0.25, 0.25)
    cv.poly([(px - 0.2 * w, py), (px + 0.9 * w, py - 0.35 * h), (px + 0.4 * w, py + 0.15 * h)], rgb("#8d7a5a"), f)
    top = [(px - 0.5 * w, py - 0.35 * h), (px - 0.1 * w, py - (0.8 + a) * h), (px + 0.45 * w, py - (0.6 - a) * h), (px + 0.5 * w, py - 0.2 * h), (px, py)]
    cv.poly([(q, v + 0.3 * h) for q, v in top], rgb("#7a6548"), f)
    cv.poly(top, rgb("#b19a74") if rng.random() < 0.6 else rgb("#a08763"), f)


# ------------------------------------------------------------------ where the stones of a rocky tile lie

_scat = {}


def scatter(seed, sizes, squat=(0.70, 0.86), wide=1.25, others=(), join=0.0, clear=0.0, tries=240):
    """Places (x, y, r, high) for stones of the given radii, largest first. The game repeats one or two pictures over a whole
    rocky field, so the stones have to join into a field: no gap along the tile edges, no middle, and nothing that is
    much larger than the rest. Of many random tiles this takes the one whose slow waves (up to 3 per tile, what the eye
    joins into rows) are the faintest. others: the tile next door, whose large stones it keeps away from.
    join: how often a larger stone leans on another one instead of standing for itself.
    clear: extra room to the tile edges."""
    key = (seed, tuple(sizes), squat, wide, tuple(others), join, clear)
    if key in _scat:
        return _scat[key]
    def away(x, y, Q):                                      # (tries, stones): distances over the tile edges
        dx, dy = np.abs(x[:, None] - Q[:, 0]), np.abs(y[:, None] - Q[:, 1])
        return np.hypot(np.minimum(dx, T - dx), np.minimum(dy, T - dy))
    gx, gy = (g.ravel() for g in np.meshgrid(np.arange(0.5, T), np.arange(0.5, T)))
    waves = [(i, j) for i in range(-3, 4) for j in range(0, 4) if 0 < i * i + j * j < 10 and (j or i > 0)]
    rng = np.random.default_rng(seed)
    big = np.array([o[:3] for o in others if o[2] > 0.7]).reshape(-1, 3)
    best, low = None, 1e9
    for _ in range(tries):
        out = np.zeros((0, 4))
        for n, r in enumerate(sizes):
            h = r * rng.uniform(*squat)
            m = 26
            x, y = rng.uniform(0.3, T - 0.3, (2, m))
            lean = len(out) > 0 and r > 0.7 and rng.random() < join
            if len(out) and (lean or n > 3):                     # leaning on a stone, or scree round the larger ones
                q = out[rng.integers(0, len(out) if lean else min(len(out), 5), m)]
                a = rng.uniform(0, 2 * math.pi, m)
                d = (q[:, 2] + r) * (rng.uniform(0.8, 1.0, m) if lean else wide * rng.uniform(0.95, 1.3, m))
                near = np.full(m, lean) | (rng.random(m) < 0.5)
                x = np.where(near, (q[:, 0] + d * np.cos(a)) % T, x)
                y = np.where(near, (q[:, 1] + d * np.sin(a)) % T, y)
            far, side = max(h * UP / 2, wide * r * 0.75) + 0.2 + clear * r, wide * r * 0.75 + 0.2 + clear * r         # as fits()
            ok = (np.minimum(x, y) > far) & (np.maximum(x, y) < T - side)
            if len(out):
                ok &= (away(x, y, out) >= (0.75 if lean else 0.95 * wide) * (r + out[:, 2])).all(1)
            if not ok.any():
                continue
            score = rng.random(m)
            if r > 0.7 and not lean:                              # large ones as far from each other as they can be
                Q = np.vstack([out[:, :3], big])
                if len(Q):
                    score = (away(x, y, Q) / (r + Q[:, 2])).min(1)
            i = int(np.where(ok, score, -1).argmax())
            out = np.vstack([out, (x[i], y[i], r, h)])
        P = out
        m = P[:, 2] ** 1.5
        f = [abs((m * np.exp(2j * math.pi * (i * P[:, 0] + j * P[:, 1]) / T)).sum()) / m.sum() / (i * i + j * j) ** 0.35 for i, j in waves]
        cost = float(np.mean(np.square(f)) ** 0.5 + 0.35 * max(f)) + 0.05 * (len(sizes) - len(out))
        dx, dy = np.abs(gx[:, None] - P[None, :, 0]), np.abs(gy[:, None] - P[None, :, 1])
        gap = (np.hypot(np.minimum(dx, T - dx), np.minimum(dy, T - dy)) - 1.5 * P[None, :, 2]).min(1).max()
        cost += 0.09 * float(gap)                                       # the widest bare patch
        if cost < low:
            best, low = [tuple(map(float, q)) for q in out], cost
    _scat[key] = best
    return best


def _spots(rng, n, half, high, gap, taken=(), where=None):
    """Up to n places at least `gap` apart (from `taken` (x, y, r) too), as near to the tile edges as their size allows.
    where(x, y) = how likely a place is kept, 0..1."""
    out = []
    for _ in range(n * 40):
        if len(out) >= n:
            break
        x, y = rng.uniform(0, T, 2)
        if not fits(x, y, half, high) or (where and rng.random() > where(x, y)):
            continue
        if any(math.hypot(x - q[0], y - q[1]) < gap for q in out) or any(math.hypot(x - q[0], y - q[1]) < gap / 2 + q[2] for q in taken):
            continue
        out.append((x, y))
    return out


def _tufts(rng, n, cols, high, r, blades, gap, **kw):
    return [("tuft", x, y, (rng.uniform(*high), rng.uniform(*r), int(rng.integers(*blades)), cols))
            for x, y in _spots(rng, n, r[1] + 0.3 * high[1], high[1], gap, **kw)]


def _near(pts, d):
    """Likelihood falling off with the distance from the nearest of pts."""
    return lambda x, y: math.exp(-(min(math.hypot(x - a, y - b) for a, b in pts) / d) ** 2)


BOG = (8.6, 7.6)
TRACK = lambda x: 9.6 + 1.5 * math.sin(x * 0.27 - 0.4) - 0.16 * x         # y of the middle of the old track


def scene(name, k):
    rng = np.random.default_rng(900 + 40 * SEEDS[name] + k)
    if name == "rough0":
        it = _tufts(rng, 30, (GREEN, GREEN, OLIVE), (0.4, 0.7), (0.2, 0.45), (8, 16), 1.5)
        it += _tufts(rng, 13, (STRAW, OLIVE, OLIVE) if k else (STRAW, STRAW, OLIVE), (0.55, 1.2), (0.25, 0.7), (14, 34), 2.6)
        return it
    if name == "rough1":
        it = _tufts(rng, 26, (GREEN, GREEN, OLIVE, SEDGE), (0.4, 0.75), (0.2, 0.5), (8, 16), 1.6)
        for kind, n, cc, d in (("camomile", 34, ((4, 12), (9.0, 9.5), (12.5, 8), (7, 4)), 3.2), ("yarrow", 14, ((9, 5), (3, 6)), 4.0),
                               ("cornflower", 20, ((11.5, 5), (7, 13.0)), 2.2), ("buttercup", 16, ((8, 8), (13, 13)), 4.0),
                               ("fireweed", 13, ((5.0, 6.4), (12.8, 12.2), (11.6, 5.4)), 1.5)):
            it += [(kind, x, y, ()) for x, y in _spots(rng, n, 0.2, 1.6 if kind == "fireweed" else 0.6, 0.35, where=_near(cc, d))]
        return it
    if name == "rough2":
        b = []                                      # thickets: stools of different height in a crooked line, grown into each other
        for pts, cols in ((((8.4, 8.0, 1.0), (7.4, 8.7, 1.6), (6.6, 9.9, 2.2), (5.4, 10.4, 1.6), (5.0, 11.6, 1.9), (3.9, 12.3, 1.0), (6.6, 11.2, 0.9)), WILLOW),
                          (((13.7, 5.0, 0.9), (12.9, 5.4, 1.5), (12.0, 6.6, 1.1), (11.0, 7.0, 0.8)), WILLOW),
                          (((13.1, 11.9, 1.0), (12.3, 12.9, 1.2)), SALLOW), (((6.6, 3.0, 0.9), (5.5, 3.6, 1.2), (4.4, 4.3, 0.8)), SALLOW)):
            b += [(x, y, 0.75 + 0.55 * q, q, cols if (i + 1) % 4 else SALLOW) for i, (x, y, q) in enumerate(pts)]
        it = [("bush", x, y, (w, h, c)) for x, y, w, h, c in b]
        taken = [(x, y, w) for x, y, w, h, c in b]
        return it + _tufts(rng, 24, (GREEN, OLIVE, STRAW), (0.4, 0.8), (0.2, 0.45), (8, 18), 1.4, taken=taken)
    if name == "rough3":
        f = _bog()

        def rim(x, y):
            v = f[int(x / T * G.N) % G.N, int(y / T * G.N) % G.N]
            return 1.0 if 0.85 < v < 1.45 else 0.12 if v >= 1.45 else 0.35 if v > 0.58 else 0.05
        it = _tufts(rng, 46, (SEDGE, SEDGE, RUST), (0.7, 1.25), (0.25, 0.5), (14, 26), 0.75, where=rim)
        it += _tufts(rng, 14, (GREEN, OLIVE), (0.4, 0.7), (0.2, 0.4), (8, 14), 1.8, where=lambda x, y: 1.0 if f[int(x / T * G.N), int(y / T * G.N)] > 1.6 else 0)
        it += [("yarrow", x, y, ()) for x, y in _spots(rng, 9, 0.2, 0.6, 0.5, where=rim)]       # cotton grass
        return it
    if name == "rough4":
        off = lambda x, y: abs(y - TRACK(x))
        # (no log or other single object: two such tiles side by side showed it twice)
        return _tufts(rng, 26, (GREEN, OLIVE, STRAW), (0.4, 0.85), (0.2, 0.45), (8, 20), 1.3,
                      where=lambda x, y: 0.7 if off(x, y) < 0.35 or off(x, y) > 1.9 else 0.0)
    if name in ("rocks", "rocksb"):
        st = stones(name, k)
        it = [("stone", x, y, (r, h)) for x, y, r, h in st]
        taken = [(x, y, r) for x, y, r, h in st]
        big = [(x + 0.5 * r, y + 0.7 * r) for x, y, r, h in st if r > 0.7]
        it += _tufts(rng, 12, (GREEN, OLIVE, STRAW), (0.45, 0.85), (0.2, 0.4), (9, 18), 0.8, taken=[(x, y, 0.75 * r) for x, y, r in taken], where=_near(big, 1.7))
        it += _tufts(rng, 9, (GREEN, OLIVE), (0.4, 0.65), (0.2, 0.4), (8, 14), 2.0, taken=taken)
        return it
    raise KeyError(name)


SEEDS = {"rough0": 0, "rough1": 1, "rough2": 2, "rough3": 3, "rough4": 4, "rocks": 5, "rocksb": 6}


def steep(k):
    """Extra room to the edges on the steep slopes, which are seen nearly from the side."""
    return 0.45 if k > 14 else 0.0


# radii of the stones on a rocky tile: many of middling size, the largest hardly larger than the next five. Up to 1.4 one or
# two led (1.7), and from far away a rocky field was a grid of those two
SIZES = {"rocks": (1.3, 1.25, 1.2, 1.1, 1.05, 0.95, 0.85, 0.75, 0.65, 0.55, 0.5, 0.45, 0.45, 0.4, 0.35, 0.35, 0.3, 0.3, 0.25, 0.25),
         "rocksb": (1.35, 1.25, 1.15, 1.1, 1.0, 0.9, 0.8, 0.7, 0.6, 0.55, 0.45, 0.45, 0.4, 0.35, 0.35, 0.3, 0.3, 0.25, 0.25)}


def stones(name, k):
    pick = 0 if k else {"rocks": 50300, "rocksb": 50800}[name]      # the flat tile: of 18 the one where no spot stands out at 1x
    if name == "rocksb":
        pick = {3: 40, 7: 120, 16: 80}.get(k, pick)         # on these slopes a stone hung over the tile's outline
    if name == "rocks":
        return scatter(1500 + k + pick, SIZES[name], clear=steep(k))
    return scatter(1600 + k + pick, SIZES[name], others=stones("rocks", k), clear=steep(k))      # the tiles next door: keep out of line with them


# ------------------------------------------------------------------ the ground under them

def _bog():
    """Distance measure of the boggy hollow: < 1 wet, below 0.55 open water."""
    X, Y = G.grid()
    d = np.hypot((X - BOG[0] + 0.5 * (Y - BOG[1])) / 4.6, (Y - BOG[1]) / 4.2)
    return d + 0.24 * G.noise(47, 3.0, 8.0) + 0.05 * G.noise(48, 8.0, 20.0)


def _soft(name, k):
    """Contact shade of everything that stands in the scene: 0..1 per texel."""
    X, Y = G.grid()
    out = np.zeros(X.shape)
    for kind, x, y, a in scene(name, k):
        if kind == "tuft":
            r, amt, sh = a[1] + 0.35, 0.30, 0.25 * a[0]
        elif kind == "bush":
            r, amt, sh = a[0] * 1.25, 0.45, 0.35 * a[1]
        elif kind == "stone":
            r, amt, sh = a[0] * 1.18, 0.55, 0.45 * a[1]
        else:
            continue
        d = np.hypot(X - x + sh, Y - y + 0.35 * sh) / r             # it falls away from the sun
        out = np.maximum(out, amt * G.sstep(1.25, 0.45, d))
    return out


def ground(name, k=0):
    a, h = G.grass()
    X, Y = G.grid()
    inner = G._interior(X, Y, 2.2)
    n1, n2 = G.noise(41 + SEEDS[name], 4.0, 11.0), G.noise(141 + SEEDS[name], 14.0, 40.0)
    if name in ("rough0", "rough2"):                                # last year's grass lying between the tussocks
        a = G.mix(a, a * 0.35 + G.col("#807a50") * 0.65, G.sstep(0.5, 1.7, n1 + 0.4 * n2) * inner * 0.55)
    elif name == "rough1":                                          # lusher
        a = G.mix(a, a * G.col("#6a8048") / G.col("#6a7848"), G.sstep(-0.3, 1.2, n1) * inner)
    elif name == "rough3":
        d = _bog()
        a = G.mix(a, G.col("#4c4a30") * (1 + 0.12 * n2)[..., None], G.sstep(1.35, 0.85, d) * inner * 0.85)
        w = G.sstep(0.58, 0.53, d)
        sky = G.mix(G.col("#424c50"), G.col("#69757a"), 0.45 + 0.22 * G.noise(49, 2.0, 6.0, aniso=3.0, along=(1, -1)))
        a = G.mix(a, G.col("#38331f"), G.sstep(0.76, 0.58, d))
        a = G.mix(a, sky, w)
        h = h * (1 - w)
    elif name == "rough4":
        d = Y - np.vectorize(TRACK)(X)
        ends = G.sstep(0.2, 4.0, X + 0.7 * n1) * G.sstep(0.2, 4.0, T - X + 0.7 * n1)      # it is lost in the grass both ways
        sand = G.mix(G.col("#7b6e52"), G.col("#918462"), 0.5 + 0.3 * n1 + 0.15 * n2)
        patch = G.sstep(3.0, 1.0, np.abs(d) + 0.6 * n1 + 0.25 * n2) * ends
        a = G.mix(a, sand, patch * 0.6 * (1 - 0.6 * G.sstep(0.55, 0.2, np.abs(d))))
        for s in (-0.95, 0.95):                                     # two ruts, with damp earth in them
            rut = G.sstep(0.62, 0.22, np.abs(d - s) + 0.09 * n1 + 0.05 * n2) * ends
            a = G.mix(a, sand * 0.93, rut * 0.8)
            a = G.mix(a, G.col("#6e5b3f"), G.sstep(0.28, 0.08, np.abs(d - s - 0.12)) * ends * 0.6)
            h = h * (1 - rut) - 0.06 * rut
    else:                                                           # thin stony earth round the boulders
        t = np.zeros(X.shape)
        for x, y, r, _h in stones(name, k):
            t = np.maximum(t, G.sstep(r + 0.9, r * 0.9, np.hypot(X - x, Y - y) + 0.25 * n1))
        a = G.mix(a, G.col("#766f55") * (1 + 0.1 * n2)[..., None], t * inner * 0.5)
    return a * (1 - _soft(name, k))[..., None], h


def draw(name, k, rgb4, xo, yo):
    """Lay the scene of `name` on the painted ground rgb4 (sRGB floats, 4x) of slope k."""
    h4, w4 = rgb4.shape[:2]
    cv = Canvas(k, w4 // G.SS, h4 // G.SS, xo, yo)
    rng = np.random.default_rng(7000 + 40 * SEEDS[name] + k + (9324 if name in SIZES and not k else 0))
    for kind, x, y, a in sorted(scene(name, k), key=lambda i: i[1] + i[2]):
        if kind == "tuft":
            tuft(cv, rng, x, y, *a)
        elif kind == "bush":
            bush(cv, rng, x, y, *a)
        elif kind == "stone":
            boulder(cv, rng, x, y, *a)
        else:
            flower(cv, rng, x, y, kind)
    s = np.array(cv.im).astype(float).reshape(h4, AA, w4, AA, 4)
    al = s[..., 3:] / 255.0
    cov = al.mean((1, 3))
    c = G.lin2srgb((G.srgb2lin(s[..., :3]) * al).mean((1, 3)) + G.srgb2lin(rgb4) * (1 - cov))
    return c
