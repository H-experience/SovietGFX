"""Effect sprites: smoke, steam and sparks (OpenTTD's effect vehicles and the power station's sparks).

OpenTTD spawns these at fixed points in its code; the sprite's offsets are ours. Every effect is painted
in 2D (numpy, at 4x) and put on a camera-facing emissive card, so render.py and palettize.py treat it
like any other job: the card sits where the painted image lands exactly on the 4x canvas, with the
effect's anchor (the effect vehicle's position, or for child sprites the point the game draws them
at) on the canvas origin.

build(kind=..., frame=k): kinds
  chimney    3701-3708  power station plume (EV_CHIMNEY_SMOKE, an 8-frame loop that never moves)
  smoke      2040-2044  grey smoke: copper mine chimney (EV_COPPER_MINE_SMOKE), crashes, aircraft
  steam      3079-3083  steam engine puffs
  diesel     3073-3078  diesel exhaust
  breakdown  3737-3740  a broken-down vehicle's smoke (4-frame loop)
  espark     3084-3089  electric train pantograph sparks
  boom_large 3709-3724  large explosion; boom_small 3725-3736 small explosion
  psspark    2055-2060  power station switchyard flashovers (child sprites of 2054)

Run as a script for a preview sheet without Blender: python3 models/effects.py OUT.png
"""
import math
import numpy as np

SS = 4                                   # paint at 4x
PXM = 64 / math.sqrt(2) / 16             # 1x pixels per metre on the screen plane (render.py's PX_PER_M)
ZPX = PXM * math.sin(math.radians(60))   # 1x pixels per metre of height (2.449)

# where the power station plume starts, relative to its effect vehicle (1x px): the chimney lip of
# industry_power.main_building at (CHX, CHY, CHZ) seen from the anchor at tile point (15, 14, 59 px up)
CHX, CHY, CHZ = 3.5, 5.0, 54.3         # industry_power.CHIMNEY_H + lip
CHIMNEY_LIP = (2 * (CHY - CHX) - 2 * (14 - 15), (CHX + CHY - CHZ * ZPX) - (15 + 14 - 59))


# ---------------------------------------------------------------- painting (numpy only)

def _noise(h, w, cell, rng):
    """Smooth value noise in 0..1, cell = feature size in pixels."""
    gh, gw = int(h / cell) + 3, int(w / cell) + 3
    g = rng.random((gh, gw))
    ys, xs = np.mgrid[0:h, 0:w] / cell
    y0, x0 = ys.astype(int), xs.astype(int)
    fy, fx = ys - y0, xs - x0
    fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
    a = g[y0, x0] * (1 - fx) + g[y0, x0 + 1] * fx
    b = g[y0 + 1, x0] * (1 - fx) + g[y0 + 1, x0 + 1] * fx
    return a * (1 - fy) + b * fy


def _fbm(h, w, cell, rng, octaves=3):
    out, amp, tot = np.zeros((h, w)), 1.0, 0.0
    for _ in range(octaves):
        out += amp * _noise(h, w, max(1.0, cell), rng)
        tot += amp
        amp *= 0.5
        cell /= 2.0
    return out / tot


class Canvas:
    """Premultiplied RGBA float image at 4x; (ox, oy) = the anchor's pixel edge in it."""

    def __init__(self, w1, h1, ox1, oy1):
        self.w, self.h = int(w1 * SS), int(h1 * SS)
        self.ox, self.oy = ox1 * SS, oy1 * SS
        self.c = np.zeros((self.h, self.w, 4))

    def over(self, rgb, a, x0, y0):
        """Composite a premultiplied layer (rgb h x w x 3 straight colour, a h x w) at pixel (x0, y0)."""
        h, w = a.shape
        X0, Y0 = max(0, x0), max(0, y0)
        X1, Y1 = min(self.w, x0 + w), min(self.h, y0 + h)
        if X1 <= X0 or Y1 <= Y0:
            return
        sa = a[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0, None]
        sc = rgb[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0] * sa
        dst = self.c[Y0:Y1, X0:X1]
        dst[..., :3] = sc + dst[..., :3] * (1 - sa)
        dst[..., 3:] = sa + dst[..., 3:] * (1 - sa)

    def add(self, rgb, a, x0, y0):
        """Additive glow (for sparks): adds light and coverage."""
        h, w = a.shape
        X0, Y0 = max(0, x0), max(0, y0)
        X1, Y1 = min(self.w, x0 + w), min(self.h, y0 + h)
        if X1 <= X0 or Y1 <= Y0:
            return
        sa = a[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0, None]
        dst = self.c[Y0:Y1, X0:X1]
        dst[..., :3] = np.minimum(1.0, dst[..., :3] + rgb * sa)
        dst[..., 3:] = np.minimum(1.0, dst[..., 3:] + sa)

    def straight(self):
        out = self.c.copy()
        a = out[..., 3:]
        out[..., :3] = np.where(a > 1e-4, out[..., :3] / np.maximum(a, 1e-4), 0)
        return np.clip(out, 0, 1)


def hexc(c):
    c = c.lstrip("#")
    return np.array([int(c[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])


LIGHT = np.array([-0.55, -0.65, 0.52])          # from the upper left and in front, like the renders' sun
LIGHT /= np.linalg.norm(LIGHT)


def puff(cv, x1, y1, r1, alpha, lit, shade, seed, lumps=5, rough=0.55, spread=0.55):
    """A billowy smoke puff centred at (x1, y1) (1x px from the anchor), radius r1 (1x px):
    a cluster of soft lit spheres eroded by noise at the edge."""
    rng = np.random.default_rng(seed)
    r = r1 * SS
    cx, cy = cv.ox + x1 * SS, cv.oy + y1 * SS
    lit, shade = hexc(lit), hexc(shade)
    blobs = [(0.0, 0.0, 1.0)]
    for k in range(lumps - 1):
        a = rng.random() * 2 * math.pi
        d = spread * (0.5 + 0.5 * rng.random())
        blobs.append((math.cos(a) * d, math.sin(a) * d * 0.85 - 0.12, 0.5 + 0.35 * rng.random()))
    ext = int(r * (1 + spread) * 1.25) + 3
    x0, y0 = int(cx) - ext, int(cy) - ext
    n = 2 * ext
    ys, xs = np.mgrid[0:n, 0:n] + 0.5
    xs, ys = xs + x0 - cx, ys + y0 - cy
    dens = np.zeros((n, n))
    nx, ny, nz = np.zeros((n, n)), np.zeros((n, n)), np.zeros((n, n))
    for bx, by, br in blobs:
        rr = r * br
        dx, dy = (xs - bx * r) / rr, (ys - by * r) / rr
        d2 = dx * dx + dy * dy
        m = np.clip(1 - d2, 0, 1)
        w = m * m
        dens = np.maximum(dens, w)
        z = np.sqrt(m)
        sel = w > 0
        nx = np.where(sel & (w >= dens - 1e-9), dx, nx)
        ny = np.where(sel & (w >= dens - 1e-9), dy, ny)
        nz = np.where(sel & (w >= dens - 1e-9), z, nz)
    tex = _fbm(n, n, max(2.0, r * 0.45), rng)
    # erode the rim with the noise: soft, wispy edge, dense core
    d = np.clip((dens - (1 - tex) * rough) / (1 - rough * 0.6), 0, 1)
    d = d * d * (3 - 2 * d)
    lam = np.clip(nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2], 0, 1)
    lam = 0.35 + 0.65 * lam + 0.18 * (tex - 0.5)
    col = shade[None, None, :] * (1 - lam[..., None]) + lit[None, None, :] * lam[..., None]
    cv.over(np.clip(col, 0, 1), d * alpha, x0, y0)


def glow(cv, x1, y1, r1, col, strength=1.0):
    r = max(0.6, r1) * SS
    ext = int(r * 2.5) + 2
    cx, cy = cv.ox + x1 * SS, cv.oy + y1 * SS
    x0, y0 = int(cx) - ext, int(cy) - ext
    ys, xs = np.mgrid[0:2 * ext, 0:2 * ext] + 0.5
    d2 = ((xs + x0 - cx) ** 2 + (ys + y0 - cy) ** 2) / (r * r)
    a = np.exp(-d2 * 1.6) * strength
    cv.add(hexc(col), np.clip(a, 0, 1), x0, y0)


def bolt(cv, pts1, width1, col, core, seed, jitter=0.25, branches=2):
    """A jagged lightning arc through pts1 (1x px), with a glow and a white-hot core."""
    rng = np.random.default_rng(seed)
    pts = []
    for (ax, ay), (bx, by) in zip(pts1, pts1[1:]):
        L = math.hypot(bx - ax, by - ay)
        steps = max(2, int(L / 1.2))
        nxp, nyp = -(by - ay) / (L or 1), (bx - ax) / (L or 1)
        for i in range(steps):
            t = i / steps
            j = (rng.random() - 0.5) * 2 * jitter * min(L, 6) * (math.sin(math.pi * t) if len(pts1) == 2 else 1)
            pts.append((ax + (bx - ax) * t + nxp * j, ay + (by - ay) * t + nyp * j))
    pts.append(pts1[-1])
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        _seg(cv, ax, ay, bx, by, width1 * 2.6, col, 0.35)
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        _seg(cv, ax, ay, bx, by, width1, core, 1.0)
    for _ in range(branches):
        k = rng.integers(1, max(2, len(pts) - 1))
        ax, ay = pts[k]
        ang = rng.random() * 2 * math.pi
        L = 1.5 + rng.random() * 3.0
        bx, by = ax + math.cos(ang) * L, ay + math.sin(ang) * L
        _seg(cv, ax, ay, bx, by, width1 * 1.8, col, 0.3)
        _seg(cv, ax, ay, bx, by, width1 * 0.6, core, 0.8)


def _seg(cv, ax, ay, bx, by, w1, col, strength):
    w = w1 * SS
    ax, ay, bx, by = (cv.ox + ax * SS, cv.oy + ay * SS, cv.ox + bx * SS, cv.oy + by * SS)
    x0, y0 = int(min(ax, bx) - 2 * w) - 1, int(min(ay, by) - 2 * w) - 1
    x1, y1 = int(max(ax, bx) + 2 * w) + 2, int(max(ay, by) + 2 * w) + 2
    ys, xs = np.mgrid[y0:y1, x0:x1] + 0.5
    vx, vy = bx - ax, by - ay
    L2 = vx * vx + vy * vy or 1.0
    t = np.clip(((xs - ax) * vx + (ys - ay) * vy) / L2, 0, 1)
    d = np.hypot(xs - (ax + t * vx), ys - (ay + t * vy)) / max(w, 0.5)
    a = np.clip(1.2 - d, 0, 1) ** 1.5 * strength
    cv.add(hexc(col), a, x0, y0)


# ---------------------------------------------------------------- the effects

SMOKE_LIT, SMOKE_SHADE = "#e4e2dc", "#8a8a88"


def chimney(frame):
    """Power station plume: puffs leave the chimney lip, rise and lean away with the wind, grow and
    thin out; 8 frames, seamless loop (the effect vehicle never moves)."""
    lx, ly = CHIMNEY_LIP
    cv = Canvas(90, 190, 30, 160)
    N = 18
    for k in reversed(range(N)):
        t = ((k / N) + frame / 8.0) % 1.0          # age along the plume, 0 = at the lip
        if t < 0.02:
            continue
        # path: straight up out of the stack, then bending downwind (screen right, a little up)
        up = 46 * (1 - (1 - t) ** 1.6)
        side = 38 * t ** 1.5
        x, y = lx + side + 0.6, ly - 1.2 - up
        r = 1.8 + 10.0 * t ** 0.8
        a = 0.95 * min(1.0, t / 0.06) * (1 - t) ** 1.3
        puff(cv, x, y, r, a, SMOKE_LIT, SMOKE_SHADE, seed=101 + k, lumps=5 + int(4 * t), rough=0.45 + 0.35 * t)
    # the fresh smoke always sitting on the lip, so the plume never leaves the stack
    puff(cv, lx + 0.2, ly - 1.6, 1.9, 0.95, SMOKE_LIT, SMOKE_SHADE, seed=90 + frame, lumps=4, rough=0.35)
    return cv


def smoke(frame):
    """Grey smoke puff (copper mine stack, crashes): grows and thins as the effect rises."""
    t = frame / 4.0
    cv = Canvas(40, 40, 20, 24)
    r = 2.6 + 3.6 * t
    a = 0.92 - 0.42 * t
    puff(cv, 0.2 * t, -r * 0.55 - 0.5, r, a, "#b4b2ac", "#5c5c5a", seed=7, lumps=4 + frame, rough=0.5 + 0.1 * t)
    return cv


def steam(frame):
    """Steam engine puffs: dense white steam with a grey underside, growing and fading."""
    t = frame / 4.0
    cv = Canvas(40, 40, 20, 20)
    r = 3.2 + 4.2 * t
    a = 0.97 - 0.45 * t
    puff(cv, 0, 0, r, a, "#f4f4f0", "#a8a8a6", seed=3 + frame, lumps=5 + frame, rough=0.45 + 0.15 * t)
    return cv


def diesel(frame):
    """Diesel exhaust: small dark puffs."""
    t = frame / 5.0
    cv = Canvas(24, 24, 12, 12)
    r = 1.8 + 2.6 * t
    a = 0.97 - 0.4 * t
    puff(cv, 0, 0, r, a, "#7c7c78", "#363634", seed=11 + frame, lumps=3 + frame // 2, rough=0.5)
    return cv


def breakdown(frame):
    """Broken-down vehicle: thick black smoke rolling up from the bonnet; 4-frame loop. It tells the player
    that a vehicle stands still, so it stays opaque and near black to the end (a thinning grey wisp was
    invisible at 1x) and breaks up into balls, whose lighter rims also show it on asphalt."""
    cv = Canvas(60, 60, 12, 50)
    N = 6
    for k in reversed(range(N)):
        t = ((k / N) + frame / (4.0 * 1.0)) % 1.0
        side = (1 if k % 2 else -1) * 1.6 * math.sin(math.pi * t)
        x, y = 1.5 + 19 * t ** 1.15 + side, -2 - 27 * t ** 0.95
        r = 2.6 + 3.9 * math.sin(math.pi * min(1.0, 0.18 + t * 0.62))
        a = min(1.0, t / 0.05) * min(1.0, (1.0 - t) / 0.16)
        puff(cv, x, y, r, a, "#5e5c58", "#0d0d0c", seed=51 + k, lumps=6, rough=0.34, spread=0.5)
    return cv


# ---------------------------------------------------------------- explosions

FIRE = ((0.00, "#1c1814"), (0.16, "#4a2a18"), (0.30, "#a8320c"), (0.46, "#ee6a10"), (0.62, "#ffa51e"), (0.78, "#ffdc58"),
        (0.92, "#fff6c8"), (1.01, "#ffffff"))


def _ramp(t):
    out = np.zeros(t.shape + (3,))
    t = np.clip(t, 0, 1)
    for (t0, c0), (t1, c1) in zip(FIRE, FIRE[1:]):
        m = (t >= t0) & (t < t1)
        f = ((t - t0) / (t1 - t0))[..., None]
        out = np.where(m[..., None], hexc(c0) * (1 - f) + hexc(c1) * f, out)
    return out


def _sample(field, x, y):
    """Bilinear, wrapping."""
    h, w = field.shape
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - x0, y - y0
    a = field[y0 % h, x0 % w] * (1 - fx) + field[y0 % h, (x0 + 1) % w] * fx
    b = field[(y0 + 1) % h, x0 % w] * (1 - fx) + field[(y0 + 1) % h, (x0 + 1) % w] * fx
    return a * (1 - fy) + b * fy


def explosion(frame, frames, R1, seed, embers):
    """A fireball in `frames` steps: white flash, rolling orange fire that swells and cools through red into
    sooty smoke, which thins out and drifts up. One noise field is stretched outwards with the ball and slides
    slowly, so the same billows can be followed from frame to frame."""
    t = (frame + 0.5) / frames
    size = int(R1 * 2.7) // 2 * 2 + 8
    cv = Canvas(size, size, size / 2, size / 2)
    n = cv.w
    rng = np.random.default_rng(seed)
    F = _fbm(512, 512, 34.0, rng, octaves=5)
    G = _fbm(512, 512, 60.0, rng, octaves=4)
    F = (F - F.min()) / (F.max() - F.min())
    G = (G - G.min()) / (G.max() - G.min())
    grow = 0.70 + 0.30 * (1 - math.exp(-5.0 * t))                 # fast at first
    R = R1 * SS * grow
    rise = 0.16 * R1 * SS * t ** 1.3
    ys, xs = np.mgrid[0:n, 0:n] + 0.5
    X, Y = (xs - cv.ox) / R, (ys - cv.oy + rise) / R
    rr = np.hypot(X, Y)
    k = 78.0
    big = _sample(G, X * k + 250 + 14 * t, Y * k + 240 + 34 * t)
    fine = _sample(F, X * k * 1.25 + 256 - 10 * t, Y * k * 1.25 + 230 + 46 * t)
    edge = 0.90 + 0.44 * (big - 0.5) + 0.36 * (fine - 0.5)                # lumpy outline
    d = np.clip((edge - rr) / 0.26, 0, 1)                               # 0 outside .. 1 inside
    # heat: core hotter than rim, billows hotter than the gaps, all cooling with time
    heat = (1.38 - 1.85 * t ** 0.72) + (0.40 + 1.3 * math.exp(-9.0 * t)) * (d - 0.65) - 0.42 * math.exp(-9.0 * t) + 0.85 * (fine - 0.5) + 0.35 * (big - 0.5) - 0.18 * rr
    col = _ramp(heat)
    lam = np.clip(0.5 - 0.4 * Y - 0.25 * X + 1.0 * (fine - 0.5), 0, 1)        # the smoke is lit from above
    smoke = hexc("#23211f") * (1 - lam[..., None]) + hexc("#85807a") * lam[..., None]
    cold = np.clip((0.26 - heat) / 0.16, 0, 1)[..., None]
    col = col * (1 - cold) + smoke * cold
    a = d * d * (3 - 2 * d)
    # late frames: the smoke tears open and thins
    tear = np.clip((t - 0.42) / 0.58, 0, 1)
    a = a * np.clip(1.3 - 1.7 * tear ** 1.6 * (0.45 + 1.1 * (1 - fine)), 0, 1)
    cv.over(np.clip(col, 0, 1), a, 0, 0)
    if t < 0.16:                                                       # the flash
        glow(cv, 0, 0, R1 * (0.5 - 1.3 * t), "#fff4c0", 0.8 - 3.5 * t)
    for _ in range(embers):                                            # burning bits thrown out, falling back
        ang, v = rng.random() * 2 * math.pi, 0.75 + 0.6 * rng.random()
        life = 0.45 + 0.45 * rng.random()
        if t > life:
            continue
        dist = R1 * v * (1 - math.exp(-3.2 * t))
        x, y = math.cos(ang) * dist, math.sin(ang) * dist * 0.85 + 0.55 * R1 * t * t
        if math.hypot(x, y) < R1 * grow * 0.5:
            continue
        f = 1 - t / life
        glow(cv, x, y, 0.55 + 0.35 * f, "#ff9a28", 0.95 * min(1.0, 0.35 + f))
    return cv


def boom_large(frame):
    """EV_EXPLOSION_LARGE, 16 frames (3709-3724), 47 px across like OpenGFX's."""
    return explosion(frame, 16, 23.0, 77, 26)


def boom_small(frame):
    """EV_EXPLOSION_SMALL, 12 frames (3725-3736), 28 px across."""
    return explosion(frame, 12, 14.0, 8, 12)


SPARK, SPARK_CORE = "#5ab4ff", "#f4faff"


def espark(frame):
    """Pantograph spark: a blue-white flash that grows, crackles and dies."""
    cv = Canvas(48, 40, 24, 22)
    size = (1.2, 2.5, 4.2, 6.5, 9.0, 10.5)[frame]
    fade = (1.0, 1.0, 1.0, 0.9, 0.6, 0.35)[frame]
    glow(cv, 0, 0, size * 0.45, SPARK, 0.9 * fade)
    glow(cv, 0, 0, max(0.6, size * 0.15), SPARK_CORE, fade)
    rng = np.random.default_rng(200 + frame)
    for k in range(2 + frame):
        ang = rng.random() * 2 * math.pi
        L = size * (0.6 + 0.6 * rng.random())
        bolt(cv, [(0, 0), (math.cos(ang) * L, math.sin(ang) * L * 0.75)], 0.35 * fade + 0.15, SPARK,
             SPARK_CORE, seed=300 + 10 * frame + k, branches=1 if frame > 2 else 0)
    return cv


# power station sparks: OpenTTD draws frame i at (_coal_plant_sparks[i]) from the switchyard sprite's
# top-left. Our switchyard (2054, origin at tile point (1, 2)) has its top-left at 1x screen (-28.8, -25.5)
# from the tile's north corner (z4 meta). Each flash below is placed in tile metres on our model.
PS_CHILD = ((11, 23), (11, 11), (14, 6), (13, 3), (18, 1), (15, 0))
PS_PARENT = (2 + (-123 / 4.0), 3 + (-114 / 4.0))


def _scr(x, y, z):
    return 2 * (y - x), (x + y) - z * ZPX


def psspark(frame):
    """Switchyard flashover: an arc jumps from a conductor of the front portal to the steelwork and
    flickers along the insulator strings, frame by frame."""
    cx, cy = PS_CHILD[frame]
    base = (PS_PARENT[0] + cx, PS_PARENT[1] + cy)       # where the game puts this sprite's origin

    def rel(p):
        sx, sy = _scr(*p)
        return sx - base[0], sy - base[1]
    cv = Canvas(110, 110, 55, 55)
    # front portal (y = 13): conductors hang at z 9.9 below the insulator strings at x = 5, 8, 11
    flashes = [
        [((8.0, 13.0, 9.9), (8.0, 13.0, 11.2))],
        [((8.0, 13.0, 9.9), (8.0, 13.0, 11.2)), ((11.0, 13.0, 9.9), (11.0, 13.0, 11.2))],
        [((11.0, 13.0, 9.9), (11.0, 13.0, 11.3)), ((11.0, 13.0, 11.3), (14.0, 13.0, 11.6))],
        [((5.0, 13.0, 9.9), (5.0, 13.0, 11.3)), ((5.0, 13.0, 11.3), (2.0, 13.0, 11.6)), ((8.0, 13.0, 9.9), (5.0, 13.0, 9.9))],
        [((11.4, 8.0, 5.6), (11.4, 8.9, 5.6)), ((11.0, 13.0, 9.9), (11.4, 8.9, 5.6))],
        [((5.9, 7.1, 5.6), (5.9, 8.9, 5.6))],
    ][frame]
    strength = (0.8, 1.0, 1.0, 0.9, 1.0, 0.6)[frame]
    for k, (p, q) in enumerate(flashes):
        a, b = rel(p), rel(q)
        glow(cv, *a, 1.6, SPARK, strength)
        glow(cv, *b, 1.2, SPARK, strength * 0.8)
        bolt(cv, [a, b], 0.45 * strength + 0.1, SPARK, SPARK_CORE, seed=500 + 10 * frame + k, jitter=0.35, branches=2)
    return cv


KINDS = dict(chimney=chimney, smoke=smoke, steam=steam, diesel=diesel, breakdown=breakdown, espark=espark,
             psspark=psspark, boom_large=boom_large, boom_small=boom_small)


def paint(kind, frame=0):
    return KINDS[kind](frame)


# ---------------------------------------------------------------- Blender: the emissive card

def build(kind, frame=0, **_):
    import bpy
    from mathutils import Euler, Vector
    cv = paint(kind, frame)
    img = cv.straight()
    h, w = img.shape[:2]
    im = bpy.data.images.new("fx_%s_%d" % (kind, frame), w, h, alpha=True, float_buffer=True)
    im.colorspace_settings.name = "Linear Rec.709" if "Linear Rec.709" in [
        c.name for c in bpy.types.ColorManagedInputColorspaceSettings.bl_rna.properties["name"].enum_items] else "Linear"
    lin = img.copy()
    rgb = lin[..., :3]
    lin[..., :3] = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    im.pixels.foreach_set(np.flipud(lin).astype(np.float32).ravel())
    im.pack()

    m = bpy.data.materials.new("fx")
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    tx = nt.nodes.new("ShaderNodeTexImage")
    tx.image = im
    tx.interpolation = "Closest"
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.0
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(tx.outputs["Color"], em.inputs["Color"])
    nt.links.new(tx.outputs["Alpha"], mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    m.blend_method = "BLEND" if hasattr(m, "blend_method") else None

    # the card: camera right/up axes; 1x pixel = 1 / PXM metres on the screen plane
    rot = Euler((math.radians(60), 0, math.radians(135))).to_matrix()
    right, up = rot @ Vector((1, 0, 0)), rot @ Vector((0, 1, 0))
    s = 1.0 / (PXM * SS)                       # metres per 4x pixel
    # canvas pixel (0, 0) top-left sits at 4x screen (-ox, -oy) from the origin
    tl = right * (-cv.ox * s) + up * (cv.oy * s)
    corners = [tl, tl + right * (w * s), tl + right * (w * s) - up * (h * s), tl - up * (h * s)]
    me = bpy.data.meshes.new("fx")
    me.from_pydata([tuple(c) for c in corners], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for li, (u, v) in zip(range(4), ((0, 1), (1, 1), (1, 0), (0, 0))):
        uv.data[li].uv = (u, v)
    me.materials.append(m)
    ob = bpy.data.objects.new("fx", me)
    bpy.context.scene.collection.objects.link(ob)
    ob.visible_shadow = False
    return ob


if __name__ == "__main__":
    import sys
    from PIL import Image
    rows = [("chimney", 8), ("smoke", 5), ("steam", 5), ("diesel", 6), ("breakdown", 4), ("espark", 6), ("psspark", 6), ("boom_large", 16), ("boom_small", 12)]
    tiles = []
    for k, n in rows:
        row = []
        for f in range(n):
            im = (paint(k, f).straight() * 255).astype(np.uint8)
            row.append(Image.fromarray(im, "RGBA"))
        tiles.append(row)
    W = max(sum(t.width for t in row) + 8 * len(row) for row in tiles)
    H = sum(max(t.height for t in row) + 8 for row in tiles)
    sheet = Image.new("RGBA", (W, H), (96, 112, 88, 255))
    y = 0
    for row in tiles:
        x = 0
        for t in row:
            sheet.alpha_composite(t, (x, y))
            x += t.width + 8
        y += max(t.height for t in row) + 8
    sheet.save(sys.argv[1])
