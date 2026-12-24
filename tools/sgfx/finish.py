#!/usr/bin/env python3
"""finish.py: the last step of the 8bpp / 32bpp output pipeline, applied at BUILD time.

scripts/nmlc_override.py calls finish.image(path, im) for every image NML opens under sprites/soviet/,
so every committed sprite of every branch gets the same treatment, whatever generator made it, and no
committed file changes (branches keep merging cleanly). Sizes, offsets and the set of opaque 1x
pixels never change, so the pnml stays valid and flicker / bbox audits are unaffected.

1. 8bpp = a faithful quantisation of the 32bpp 1x sprite (sprites/soviet/png/<id>.png is re-coloured
   from z1/<id>.png, the graded result the 32bpp blitter shows). Perceptual (OKLab) choice in the DOS
   palette without transparent / animated / company colours, with light ordered dithering between two
   near palette colours where no single colour is close (the palette has hardly any greyed greens and
   reds: nearest-colour alone turned grass a saturated green, green roofs grey and brick pink). The
   Bayer pattern is anchored to the sprite origin, so tiles (origins on the 32 x 16 lattice) join.
   Kept as they are: transparent pixels, company colour (198-205), animated (217-255) and 1-9.
2. Ground outlines at 2x / 4x: a ground sprite whose 2x / 4x alpha is its 1x outline blown up (8 x 4 px
   stairs along every tile edge at 4x) gets the notches of that staircase filled, so its edge is the
   straight line through the stair tips, rasterised at 2x / 4x. The filled outline contains the old
   one (no gap against any neighbour, old or new), the extra pixels repeat the nearest edge pixel.
   1x (8bpp and 32bpp) is untouched, so tiles still join exactly there. Foundations get the same along
   their rim and foot (found_outline).

Standalone: finish.py OUTDIR ID... writes the finished files (png/, z1/, z2/, z4/) to OUTDIR, for sheets.
"""
import json, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SOV = os.path.join(ROOT, "sprites", "soviet")
VERSION = "finish-10"         # bump when the output changes: nmlc_override clears NML's cache on a new version

PAL = np.array(Image.open(os.path.join(ROOT, "sprites", "png", "houses", "temprtbuilds.png")).getpalette()[:768],
               float).reshape(256, 3)
KEEP = np.zeros(256, bool)
KEEP[0:10] = True
KEEP[0xC6:0xCE] = True
KEEP[217:256] = True
ALLOWED = np.array([i for i in range(256) if not KEEP[i]])


# ------------------------------------------------------------------ colour
def lin(c):
    c = np.asarray(c, float) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def oklab_lin(l):
    M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929],
                   [0.2119034982, 0.6806995451, 0.1073969566],
                   [0.0883024619, 0.2817188376, 0.6299787005]])
    M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468],
                   [1.9779984951, -2.4285922050, 0.4505937099],
                   [0.0259040371, 0.7827717662, -0.8086757660]])
    lms = np.cbrt(np.maximum(l @ M1.T, 0.0))
    return lms @ M2.T


def oklab(rgb):
    return oklab_lin(lin(rgb))


PLIN = lin(PAL[ALLOWED])
PLAB = oklab_lin(PLIN)

# dithering: total error = bias^2 + NOISE x variance of the 2-colour pattern (r (1 - r) |a - b|^2), both in
# OKLab. Small NOISE: a mix is only used where it brings the mean much closer than any single colour.
NOISE = 0.3
LEVELS = 16                   # mix ratios n/16, picked by a 4 x 4 Bayer matrix
K_NEAR = 8
WVAR = np.array([1.0, 1.5, 1.5])  # noise weights: a light/dark pattern reads as texture, a hue speckle as noise
WLAB = np.array([1.0, 1.0, 1.0])  # weights of the L, a, b errors
DMAX = 0.09                   # OKLab distance limit between the two mixed colours
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])
_memo = {}                    # 6-bit rgb key -> (a, b, n) palette indices and ratio


PC = np.hypot(PLAB[:, 1], PLAB[:, 2])
# No colour speckle: flat surfaces (facades, roofs, vehicles, anything not ground) get one palette colour per
# pixel, never a dither. Near-neutral colours (whites, greys, concrete) take the nearest NEUTRAL entry, so
# they stay clean grey instead of picking up a tint. Only ground sprites (DITHER_MODELS: smooth painted
# shading where single colours would band) may dither, and then only between two entries of nearly the
# same hue (a light/dark dither, HUEMIX), never between hues.
NEUTRAL_C = 0.02             # target chroma (OKLab) below which a colour counts as neutral
NEUTRAL_P = 0.03              # palette entries this grey or greyer are the neutral ones
HUEMIX = 0.025                # max a/b-plane distance of two mixed entries
DITHER_MODELS = {"terrain_ground", "climate_ground", "water_painted"}
FOLIAGE_MODELS = {"terrain_trees", "climate_trees", "terrain_fences"}
# per class: (weight on chroma above the 32bpp colour's, weight on chroma below a tinted colour's).
# Foliage and ground: the palette's greens are louder than the graded ones, so keep them down. Flat things
# (buildings, vehicles): the palette has few pale tints, so keep cream, pink and brick from going grey.
CLASSES = {"ground": (0.7, 0.0), "foliage": (0.7, 0.0), "flat": (0.0, 0.5), "cground": (0.7, 0.0),
           "snowground": (0.7, 0.0)}
# Sub-arctic and sub-tropical ground (critic N8): tundra and steppe are greyed olives between the palette's
# olive, brown, green and grey ramps, and the free choice mixed all four (brown and green speckle, neutral grey
# slopes, brown steppe). Each colour keeps to the ramp of its hue: olive (hue from OLIVE_HUE up) to the olive
# ramp, earth and sand to the khaki and brown ramps, and only really grey things (stones: chroma / lightness
# below GREY_CL; dark shades of olive have little chroma, too) to the greys. Half snow and
# more may also mix its olive with the greys: snow over sedge is exactly that (quarter snow is tundra).
OLIVE_RAMP = {24, 25, 26, 27, 28, 29, 30, 31}
SAND_RAMP = {34, 35, 36, 37, 38, 39, 53, 54, 55, 56, 57, 58, 59, 104, 105, 107, 108, 109, 110, 111}
OLIVE_HUE, GREY_CL = 88.0, 0.035
SNOW_HUEMIX = 0.075
# Quarter snow ("lightsnow") is an olive too grey for the olive ramp alone (it came out mustard) and too olive for
# the greys, and the solver jumps from one to the other with the light: take the tundra's olive and swap a fixed
# share of the pixels for the grey of the same lightness, crumbs of snow that are even on every slope.
LIGHT_SNOW_N = 6              # of 16


def _ramp_mask(L, C, cls):
    """(n, P) bool: the palette entries each colour may use (climate ground classes)."""
    ids = ALLOWED.tolist()
    olive = np.array([i in OLIVE_RAMP for i in ids])
    sand = np.array([i in SAND_RAMP for i in ids])
    grey = PC < NEUTRAL_P
    hue = np.degrees(np.arctan2(L[:, 2], L[:, 1])) % 360
    if cls == "snowground":                      # the bluish greys only where the snow is blue (shade, ripples)
        blue = (C > 0.006) & (hue > 200) & (hue < 300)
        return np.where(blue[:, None], olive | grey, olive | (PC < 0.005))
    is_grey = C < GREY_CL * L[:, 0]
    is_olive = ~is_grey & (hue >= OLIVE_HUE) & (hue < 200)
    return np.where(is_grey[:, None], grey, np.where(is_olive[:, None], olive, sand))




def _solve(keys, cls):
    """keys (n, 3) of 6-bit colours -> (a, b, n) arrays: palette index a, b and mix level n (b where Bayer < n)."""
    rgb = keys * (255.0 / 63.0)
    L = oklab(rgb)                                         # (n, 3)
    C = np.hypot(L[:, 1], L[:, 2])
    d = (((L[:, None, :] - PLAB[None, :, :]) ** 2) * WLAB).sum(-1)  # (n, P)
    chroma, deficit = CLASSES[cls]
    ramps = cls in ("cground", "snowground")
    dither = cls == "ground" or ramps
    huemix = SNOW_HUEMIX if cls == "snowground" else HUEMIX
    d += chroma * np.maximum(0.0, PC[None, :] - C[:, None]) ** 2
    d += deficit * (np.maximum(0.0, C[:, None] - PC[None, :]) ** 2) * (C[:, None] >= NEUTRAL_C)
    if ramps:
        d[~_ramp_mask(L, C, cls)] = np.inf
    else:
        neutral = C < NEUTRAL_C
        d[np.ix_(neutral, PC >= NEUTRAL_P)] = np.inf
    near = np.argsort(d, axis=1)[:, :K_NEAR]               # (n, K)
    best = d[np.arange(len(keys)), near[:, 0]]
    ba, bb, bn = near[:, 0].copy(), near[:, 0].copy(), np.zeros(len(keys), int)
    if not dither:
        return ALLOWED[ba], ALLOWED[bb], bn
    r = np.arange(1, LEVELS) / LEVELS                      # (R,)
    for i in range(K_NEAR):
        for j in range(i + 1, K_NEAR):
            a, b = near[:, i], near[:, j]
            mix = PLIN[a][:, None, :] * (1 - r)[None, :, None] + PLIN[b][:, None, :] * r[None, :, None]
            ml = oklab_lin(mix)                            # (n, R, 3)
            bias = (((ml - L[:, None, :]) ** 2) * WLAB).sum(-1)
            bias += chroma * np.maximum(0.0, np.hypot(ml[..., 1], ml[..., 2]) - C[:, None]) ** 2
            ab = (((PLAB[a] - PLAB[b]) ** 2) * WVAR).sum(-1)
            err = bias + NOISE * (r * (1 - r))[None, :] * ab[:, None]
            bad = (((PLAB[a] - PLAB[b]) ** 2).sum(-1) > DMAX ** 2) | (((PLAB[a, 1:] - PLAB[b, 1:]) ** 2).sum(-1) > huemix ** 2)
            bad |= ~np.isfinite(d[np.arange(len(keys)), a]) | ~np.isfinite(d[np.arange(len(keys)), b])
            err[bad] = np.inf
            k = err.argmin(1)
            e = err[np.arange(len(keys)), k]
            better = e < best
            best = np.where(better, e, best)
            ba = np.where(better, a, ba)
            bb = np.where(better, b, bb)
            bn = np.where(better, k + 1, bn)
    return ALLOWED[ba], ALLOWED[bb], bn


def quantise(rgb, u, v, cls="flat"):
    """rgb (n, 3) uint8, u/v (n,) pixel positions relative to the sprite origin -> palette indices (n,)."""
    if cls == "lightsnow":
        lum = oklab(rgb.astype(float))[:, 0]
        olive = quantise(rgb, u, v, "cground")
        greys = ALLOWED[PC < 0.005]
        gl = PLAB[PC < 0.005][:, 0]
        grey = greys[np.abs(lum[:, None] - gl[None, :]).argmin(1)]
        crumb = BAYER[np.mod(v + 1, 4), np.mod(u + 2, 4)]
        return np.where(crumb < LIGHT_SNOW_N, grey, olive)
    keys = (rgb.astype(int) * 63 + 127) // 255
    flat = keys[:, 0] * 4096 + keys[:, 1] * 64 + keys[:, 2]
    memo = _memo.setdefault(cls, {})
    uniq = np.unique(flat)
    miss = [k for k in uniq.tolist() if k not in memo]
    for s in range(0, len(miss), 2048):
        chunk = np.array(miss[s:s + 2048])
        a, b, n = _solve(np.stack([chunk // 4096, chunk // 64 % 64, chunk % 64], 1).astype(float), cls)
        for k, x, y, z in zip(chunk.tolist(), a.tolist(), b.tolist(), n.tolist()):
            memo[k] = (x, y, z)
    tab = np.array([memo[k] for k in flat.tolist()]).reshape(-1, 3)
    thr = BAYER[np.mod(v, 4), np.mod(u, 4)]
    return np.where(thr < tab[:, 2], tab[:, 1], tab[:, 0]).astype(np.uint8)


def _ground_class(job):
    """The climate grounds' own classes (the farm fields, also painted by climate_ground, stay "ground")."""
    mat = job.get("args", {}).get("mat", "") if job["model"] == "climate_ground" else ""
    if mat == "snow0":
        return "lightsnow"
    return "snowground" if mat in ("snow1", "snow2", "snow3") else "cground" if mat.startswith(("a_", "t_", "desert", "snow")) else None


_models = None


def model_of(sid):
    global _models
    if _models is None:
        try:
            import jobs
            _models = {str(j["id"]): _ground_class(j) or j["model"] for j in jobs.JOBS}
        except Exception:
            _models = {}
    return _models.get(str(sid))


def sprite_class(sid):
    model = model_of(sid)
    if model in ("cground", "lightsnow", "snowground"):
        return model
    return "ground" if model in DITHER_MODELS else "foliage" if model in FOLIAGE_MODELS else "flat"


# ------------------------------------------------------------------ sprite files
_meta = {}


def meta(sid):
    if sid not in _meta:
        f = os.path.join(SOV, "meta", "%s.json" % sid)
        _meta[sid] = json.load(open(f)) if os.path.exists(f) else None
    return _meta[sid]


def load(rel):
    f = os.path.join(SOV, rel)
    return Image.open(f) if os.path.exists(f) else None


def requant8(sid, im):
    """The 8bpp sprite of sid re-coloured from its 32bpp 1x sprite (same size, offsets, opaque pixels)."""
    m = meta(sid)
    if not m or "z1" not in m or im.mode != "P":
        return im
    z1 = load("z1/%s.png" % sid)
    if z1 is None:
        return im
    z1 = cc_fringe(sid, 1, z1)
    w, h, xo, yo = m["base"][:4]
    if im.size != (w, h):
        return im
    zw, zh, zx, zy = m["z1"][:4]
    idx = np.asarray(im).copy()
    src = np.asarray(z1.convert("RGBA"))
    zm = load("z1/%s_m.png" % sid) if m["z1"][4] else None
    zmask = np.asarray(zm) if zm is not None else None
    ys, xs = np.nonzero(~KEEP[idx])                        # pixels we may re-colour
    sx, sy = xs + xo - zx, ys + yo - zy
    ok = (sx >= 0) & (sy >= 0) & (sx < src.shape[1]) & (sy < src.shape[0])
    ys, xs, sx, sy = ys[ok], xs[ok], sx[ok], sy[ok]
    px = src[sy, sx]
    ok = px[:, 3] > 0
    if zmask is not None:
        ok &= zmask[sy, sx] == 0
    ys, xs, px = ys[ok], xs[ok], px[ok]
    if len(ys):
        idx[ys, xs] = quantise(px[:, :3], xs + xo, ys + yo, sprite_class(sid))
    out = im.copy()                              # keeps the file's palette exactly (NML checks it)
    out.frombytes(np.ascontiguousarray(idx, np.uint8).tobytes())
    return out


def cc_fringe(sid, z, im):
    """Company-colour sprites at 1x / 2x: a pixel only partly covered by the magenta paint (too little to be
    in the colour mask) was a blend of magenta and its surroundings, a lavender fringe round every
    company-colour panel. Its colour is re-made from the 4x sprite's subpixels outside the mask."""
    m = meta(sid)
    if not m or "z4" not in m or not m["z4"][4] or "z%d" % z not in m:
        return im
    m4 = load("z4/%s_m.png" % sid)
    i4 = load("z4/%s.png" % sid)
    if m4 is None or i4 is None:
        return im
    k = 4 // z
    W4, H4, X4, Y4 = m["z4"][:4]
    w, h, xo, yo = m["z%d" % z][:4]
    a = np.asarray(im.convert("RGBA")).astype(float)
    if a.shape[:2] != (h, w):
        return im
    mz = load("z%d/%s_m.png" % (z, sid)) if m["z%d" % z][4] else None
    mzz = np.asarray(mz) if mz is not None else np.zeros((h, w), np.uint8)
    # the z4 data on the z grid: block (y, x) of the z sprite covers z4 pixels k*(yo+y)-Y4 .. +k
    big = np.zeros((h * k, w * k, 4))
    bm = np.zeros((h * k, w * k), bool)
    p4 = np.asarray(i4.convert("RGBA")).astype(float)
    q4 = np.asarray(m4) != 0
    ox, oy = k * xo - X4, k * yo - Y4
    x0, y0 = max(0, -ox), max(0, -oy)
    x1, y1 = min(w * k, W4 - ox), min(h * k, H4 - oy)
    if x1 <= x0 or y1 <= y0:
        return im
    big[y0:y1, x0:x1] = p4[y0 + oy:y1 + oy, x0 + ox:x1 + ox]
    bm[y0:y1, x0:x1] = q4[y0 + oy:y1 + oy, x0 + ox:x1 + ox]
    op = big[..., 3] > 0
    frac = (bm & op).reshape(h, k, w, k).sum((1, 3))
    keep = (op & ~bm)
    n = keep.reshape(h, k, w, k).sum((1, 3))
    wgt = (big[..., 3] * keep)[..., None]
    col = (big[..., :3] * wgt).reshape(h, k, w, k, 3).sum((1, 3)) / np.maximum((wgt.reshape(h, k, w, k, 1).sum((1, 3))), 1e-9)
    fix = (frac > 0) & (n > 0) & (mzz == 0) & (a[..., 3] > 0)
    if not fix.any():
        return im
    a[fix, :3] = col[fix]
    return Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8), "RGBA")


def _hull(points):
    """Convex hull (counter-clockwise) of integer points (monotone chain)."""
    pts = sorted(set(points))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], p) <= 0:
            hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]


def _inside(hull, X, Y):
    """Boolean grid: points (X, Y) inside or on the convex polygon hull (ccw)."""
    ins = np.ones(X.shape, bool)
    n = len(hull)
    for i in range(n):
        (x0, y0), (x1, y1) = hull[i], hull[(i + 1) % n]
        ins &= (x1 - x0) * (Y - y0) - (y1 - y0) * (X - x0) >= -1e-9
    return ins


_outline = {}


def outline(sid):
    """For a ground-like sprite: {z: filled boolean mask in the z sprite's own rect}, else None.

    Ground-like: the 1x 8bpp outline is solid and convex up to its 1x stair notches, and the z2 / z4
    alpha is exactly that outline blown up (binary). The filled mask = pixels whose centre lies in the
    convex hull of the stair's outer corners, plus the old outline."""
    if sid in _outline:
        return _outline[sid]
    _outline[sid] = None
    if model_of(sid) == FOUND_MODEL:
        _outline[sid] = found_outline(sid)
        return _outline[sid]
    m = meta(sid)
    base = load("png/%s.png" % sid)
    if not m or base is None or "z4" not in m:
        return None
    w, h, xo, yo = m["base"][:4]
    s1 = np.asarray(base) != 0
    if s1.shape != (h, w) or s1.sum() < 64:
        return None
    # the 1x squares' outer corners -> hull (in 1x units relative to the origin)
    ys, xs = np.nonzero(s1)
    corners = set()
    for dx in (0, 1):
        for dy in (0, 1):
            corners.update(zip((xs + xo + dx).tolist(), (ys + yo + dy).tolist()))
    hull = _hull(list(corners))
    if len(hull) < 3:
        return None
    # solid + convex up to notches: the hull adds at most ~1 1x pixel per boundary pixel
    X, Y = np.meshgrid(np.arange(w) + xo + 0.5, np.arange(h) + yo + 0.5)
    hin = _inside(hull, X, Y)
    if (s1 & ~hin).any():
        return None
    boundary = s1 & ~(np.roll(s1, 1, 0) & np.roll(s1, -1, 0) & np.roll(s1, 1, 1) & np.roll(s1, -1, 1))
    if (hin & ~s1).sum() > 1.0 * boundary.sum():
        return None
    out = {}
    for z in (2, 4):
        key = "z%d" % z
        if key not in m:
            continue
        zw, zh, zx, zy = m[key][:4]
        zim = load("%s/%s.png" % (key, sid))
        if zim is None:
            continue
        a = np.asarray(zim.convert("RGBA"))[..., 3]
        if a.shape != (zh, zw):
            continue
        up = np.zeros((zh, zw), bool)              # the 1x outline blown up to zoom z, in the z rect
        Yz, Xz = np.nonzero(np.ones((zh, zw), bool))
        bx, by = np.floor_divide(Xz + zx, z) - xo, np.floor_divide(Yz + zy, z) - yo
        okb = (bx >= 0) & (by >= 0) & (bx < w) & (by < h)
        up[Yz[okb], Xz[okb]] = s1[by[okb], bx[okb]]
        if not np.array_equal(a > 0, up) or not ((a == 0) | (a == 255)).all():
            continue                               # not a blown-up 1x outline (rendered edge, overlay...)
        Xc, Yc = np.meshgrid((np.arange(zw) + zx + 0.5) / z, (np.arange(zh) + zy + 0.5) / z)
        fill = _inside(hull, Xc, Yc) | up
        if fill.sum() > up.sum():
            out[z] = fill
    _outline[sid] = out or None
    return _outline[sid]


FOUND_MODEL = "extra_found"


def _chain_fill(edge, valid, sign, X, Y):
    """Notches of one contour of a 1x mask. edge[c]: the contour's y in column c (sign +1: lower edge, filled
    downwards; -1: upper edge, filled upwards), valid[c]: column used. Every monotone stretch of the stairs
    is filled up to the straight line through its outer tips (their hull), at most one 1x pixel deep."""
    fill = np.zeros(X.shape, bool)
    n = len(edge)
    c = 0
    while c < n:
        if not valid[c]:
            c += 1
            continue
        e, way = c, 0
        while e + 1 < n and valid[e + 1] and abs(edge[e + 1] - edge[e]) <= 1:
            d = int(edge[e + 1]) - int(edge[e])
            if d and way and d != way:
                break
            way = way or d
            e += 1
        if way and e - c >= 3:
            pts = [(q + k, sign * int(edge[q])) for q in range(c, e + 1) for k in (0, 1)]
            top = []                                               # upper hull of (x, sign * y)
            for p in sorted(set(pts)):
                while len(top) >= 2 and ((top[-1][0] - top[-2][0]) * (p[1] - top[-2][1])
                                         - (top[-1][1] - top[-2][1]) * (p[0] - top[-2][0])) >= 0:
                    top.pop()
                top.append(p)
            cols = np.floor(X).astype(int)
            inx = (cols >= c) & (cols <= e)
            line = np.interp(X, [p[0] for p in top], [p[1] for p in top])
            here = sign * np.asarray(edge)[np.clip(cols, 0, n - 1)]
            fill |= inx & (sign * Y > here) & (sign * Y < line) & (sign * Y < here + 1)
        c = max(e, c + 1) if way else e + 1
    return fill


def found_outline(sid):
    """{z: filled mask} for a foundation sprite (critic N22: 4 px stairs along the concrete rim and the foot of
    the walls at 4x): the stair notches of its upper and lower contours at 2x / 4x. Pixels are only added,
    inside the sprite's own rectangle, and 1x stays as it is, as for the ground tiles."""
    m = meta(sid)
    base = load("png/%s.png" % sid)
    if not m or base is None:
        return None
    w, h, xo, yo = m["base"][:4]
    s1 = np.asarray(base) != 0
    if s1.shape != (h, w) or not s1.any():
        return None
    valid = s1.any(0)
    upper = s1.argmax(0)
    lower = h - s1[::-1].argmax(0)
    out = {}
    for z in (2, 4):
        key = "z%d" % z
        zim = load("%s/%s.png" % (key, sid))
        if key not in m or zim is None:
            continue
        zw, zh, zx, zy = m[key][:4]
        have = np.asarray(zim.convert("RGBA"))[..., 3] > 0
        if have.shape != (zh, zw):
            continue
        X, Y = np.meshgrid((np.arange(zw) + zx + 0.5) / z - xo, (np.arange(zh) + zy + 0.5) / z - yo)
        out[z] = have | _chain_fill(lower, valid, 1, X, Y) | _chain_fill(upper, valid, -1, X, Y)
    return out or None


def _extend(arr, have, want):
    """Fill pixels want & ~have of arr (h, w[, c]) with the value of a nearest pixel in have."""
    arr, have = arr.copy(), have.copy()
    todo = want & ~have
    for _ in range(16):
        if not todo.any():
            break
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            src_have = np.roll(np.roll(have, dy, 0), dx, 1)
            src_val = np.roll(np.roll(arr, dy, 0), dx, 1)
            take = todo & src_have
            if dy == 1:
                take[0, :] = False
            if dy == -1:
                take[-1, :] = False
            if dx == 1:
                take[:, 0] = False
            if dx == -1:
                take[:, -1] = False
            arr[take] = src_val[take]
            have |= take
            todo &= ~take
    return arr


def smooth_edge(sid, z, im, is_mask):
    o = outline(sid)
    if not o or z not in o:
        return im
    fill = o[z]
    if is_mask:
        a = np.asarray(im)
        rgba = load("z%d/%s.png" % (z, sid))
        have = np.asarray(rgba.convert("RGBA"))[..., 3] > 0
        out = im.copy()
        out.frombytes(np.ascontiguousarray(_extend(a, have, fill), np.uint8).tobytes())
        return out
    a = np.asarray(im.convert("RGBA"))
    have = a[..., 3] > 0
    ext = _extend(a, have, fill)
    ext[fill & ~have, 3] = 255
    return Image.fromarray(ext, "RGBA")


def image(path, im):
    """The finished image for file path (any NML-opened path); unchanged if it is not one of ours."""
    p = path.replace("\\", "/")
    i = p.find("sprites/soviet/")
    if i < 0 or os.environ.get("SGFX_NO_FINISH"):
        return im
    rel = p[i + len("sprites/soviet/"):]
    d, _, f = rel.partition("/")
    if not f.endswith(".png"):
        return im
    stem = f[:-4]
    is_mask = stem.endswith("_m")
    sid = stem[:-2] if is_mask else stem
    if not sid.isdigit():
        return im
    if d == "png":
        return requant8(sid, im)
    if d in ("z1", "z2") and not is_mask:
        im = cc_fringe(sid, int(d[1]), im)
    if d in ("z2", "z4"):
        return smooth_edge(sid, int(d[1]), im, is_mask)
    return im


def main():
    out, ids = sys.argv[1], sys.argv[2:]
    for sid in ids:
        for d, suf in (("png", ""), ("z1", ""), ("z2", ""), ("z4", ""), ("z2", "_m"), ("z4", "_m")):
            rel = "%s/%s%s.png" % (d, sid, suf)
            im = load(rel)
            if im is None:
                continue
            os.makedirs(os.path.join(out, d), exist_ok=True)
            r = image("sprites/soviet/" + rel, im)
            r.save(os.path.join(out, rel), **({"transparency": 0} if r.mode == "P" else {}))


if __name__ == "__main__":
    main()
