#!/usr/bin/env python3
"""finish.py: the last step of the 8bpp / 32bpp output pipeline, applied at BUILD time.

scripts/nmlc_override.py calls finish.image(path, im) for every image NML opens under sprites/soviet/,
so every committed sprite of every branch gets the same treatment, whatever generator made it, and no
committed file changes (branches keep merging cleanly). Sizes, offsets and the set of opaque 1x
pixels never change, so the pnml stays valid and flicker / bbox audits are unaffected.

1. 8bpp = a faithful quantisation of the 32bpp 1x sprite (sprites/soviet/png/<id>.png is re-coloured
   from z1/<id>.png, the graded result the 32bpp blitter shows). Perceptual (OKLab) choice in the DOS
   palette without transparent / animated / company colours; for ground only, a regular dither between two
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

3. The colour grade and the 1x / 2x clarity pass (grade32, docs/guide/build.md "The build-time grade"): buildings,
   industries and trees get their mid tones lifted, colours that are already there get a hue-preserving
   chroma boost, neutral greys stay neutral. Ground, roads, rail, water, foundations and effects are not
   touched, so every seam stays as it was. The 8bpp sprites are made from the graded 1x sprite.

Standalone: finish.py OUTDIR ID... writes the finished files (png/, z1/, z2/, z4/) to OUTDIR, for sheets.
"""
import json, os, re, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import veh_shadow
ROOT = os.path.dirname(os.path.dirname(HERE))
SOV = os.path.join(ROOT, "sprites", "soviet")
VERSION = "finish-18"         # bump when the output changes: nmlc_override clears NML's cache on a new version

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

LEVELS = 16                   # mix ratios n/16, picked by a 4 x 4 Bayer matrix
WLAB = np.array([1.0, 1.0, 1.0])  # weights of the L, a, b errors
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])
_memo = {}                    # 6-bit rgb key -> (a, b, n) palette indices and ratio


PC = np.hypot(PLAB[:, 1], PLAB[:, 2])
# No colour speckle: flat surfaces (facades, roofs, vehicles, anything not ground) get one palette colour per
# pixel, never a dither. Near-neutral colours (whites, greys, concrete) take the nearest NEUTRAL entry, so
# they stay clean grey instead of picking up a tint. Only ground sprites (DITHER_MODELS) may dither (below).
NEUTRAL_C = 0.02             # target chroma (OKLab) below which a colour counts as neutral
NEUTRAL_P = 0.03              # palette entries this grey or greyer are the neutral ones
DITHER_MODELS = {"terrain_ground", "climate_ground", "water_painted"}
FOLIAGE_MODELS = {"terrain_trees", "climate_trees", "terrain_fences"}
# per class: (weight on chroma above the 32bpp colour's, weight on chroma below a tinted colour's).
# Foliage: the palette's greens are louder than the graded ones, so keep them down. Flat things
# (buildings, vehicles): the palette has few pale tints, so keep cream, pink and brick from going grey.
CLASSES = {"foliage": (0.7, 0.0), "flat": (0.0, 0.5)}
# Ground that covers the map (critic N8, critic 4 M3): earth, grass and tundra are greyed colours between the palette's
# loud ramps, and the nearest entry turned tundra mustard with dark red slopes, ploughed fields slate and green fields
# teal. So the hue is fixed first: a colour may only use entries close to its own hue (GROUND_HUE), none louder
# than GROUND_LOUD and no blue-grey, and its chroma comes from a regular dither of such an entry with a true grey of
# about the same lightness. The mean of the pattern (hue, chroma, lightness) has to match, so a tile's 8bpp
# colour is its 32bpp colour, on every slope. Stones and concrete (chroma below GROUND_GREY) stay plain grey.
GROUND_CLASSES = ("ground", "snowground", "sandground")
GROUND_HUE = ((0, 82, 16, 35), (82, 117, 16, 16), (117, 180, 21, 16))    # hue from, to: degrees below, above. Dark earth
                              # and shaded grass have no entry of their own hue: they mix from either side (brown + olive, olive + green)
GROUND_LIT = 0.54
GROUND_LOUD, GROUND_GREY = 0.0855, 0.012
GROUND_CALM = 0.92            # aim a little below the 32bpp chroma: single coloured dots read louder than their mean
GROUND_NOISE, GROUND_WVAR = 0.05, np.array([1.6, 0.35, 0.35])      # a lightness step reads as texture sooner than a tint
GROUND_DL = 0.085             # most lightness difference between the two mixed entries
PHUE = np.degrees(np.arctan2(PLAB[:, 2], PLAB[:, 1])) % 360


def _ground_mask(L, C, cls):
    """(n, P) bool: the palette entries each ground colour may use."""
    hue = np.degrees(np.arctan2(L[:, 2], L[:, 1])) % 360
    grey = PC < 0.005
    dh = (PHUE[None, :] - hue[:, None] + 180) % 360 - 180
    near = np.zeros(dh.shape, bool)
    for lo, hi, below, above in GROUND_HUE:
        near |= ((hue >= lo) & (hue < hi))[:, None] & (dh > -below) & (dh < above)
    near &= ~((hue >= 121) & (hue < 180) & (L[:, 0] > GROUND_LIT))[:, None] | (dh > -12)      # sunlit grass has its own green ramp
    ok = grey[None, :] | (near & (PC < GROUND_LOUD) & (C >= GROUND_GREY)[:, None])
    if cls == "snowground":                      # the bluish greys only where the snow is blue (shade, ripples)
        blue = (C > 0.006) & (hue > 200) & (hue < 300)
        ok = np.where(blue[:, None], PC < NEUTRAL_P, ok)
    if cls == "sandground":                      # sand has entries of its own colour, light and shaded: no grey dots in it
        ok = np.where((sandy(L, C, hue) & (near & (PC < GROUND_LOUD)).any(1))[:, None], ok & ~grey[None, :], ok)
    return ok


SAND_NEAR = 0.022             # OKLab distance up to which open sand takes the nearest entry alone
SAND_DL = 0.10                # the steps of the palette's sand ramp (0x22-0x26) are this wide


def sandy(L, C, hue):
    return (L[:, 0] > 0.44) & (C > 0.03) & (hue > 72) & (hue < 114)


def _solve_ground(keys, cls):
    """As _solve, for the ground classes: the best pair of allowed entries and its mix."""
    L = oklab(keys * (255.0 / 63.0))
    C = np.hypot(L[:, 1], L[:, 2])
    may = _ground_mask(L, C, cls)
    L = L * np.array([1.0, GROUND_CALM, GROUND_CALM])
    n = len(keys)
    r = np.arange(0, LEVELS) / LEVELS
    best = np.full(n, np.inf)
    ba, bb, bn = np.zeros(n, int), np.zeros(n, int), np.zeros(n, int)
    use = np.nonzero(may.any(0))[0]
    for i in use:
        for j in use:
            if i == j or PC[i] < PC[j] or (PC[i] == PC[j] and i > j) or abs(PLAB[i, 0] - PLAB[j, 0]) > (GROUND_DL if cls != "sandground" else SAND_DL):
                continue
            k = np.nonzero(may[:, i] & may[:, j])[0]
            if not len(k):
                continue
            mix = oklab_lin(PLIN[i] * (1 - r)[:, None] + PLIN[j] * r[:, None])            # (R, 3)
            err = ((L[k, None, :] - mix[None]) ** 2).sum(-1)
            err += GROUND_NOISE * (r * (1 - r))[None] * (((PLAB[i] - PLAB[j]) ** 2) * GROUND_WVAR).sum()
            q = err.argmin(1)
            e = err[np.arange(len(k)), q]
            better = e < best[k]
            k, q = k[better], q[better]
            best[k], ba[k], bb[k], bn[k] = e[better], i, j, q
    if cls == "sandground":                      # the regular dots of a mix showed as a grid over a whole desert (1.4)
        T = oklab(keys * (255.0 / 63.0))
        d = np.sqrt(((T[:, None] - PLAB[None]) ** 2).sum(-1))
        one = sandy(T, C, np.degrees(np.arctan2(T[:, 2], T[:, 1])) % 360) & (d.min(1) < SAND_NEAR) | np.isinf(best)
        ba[one], bn[one] = d.argmin(1)[one], 0
    return ALLOWED[ba], ALLOWED[bb], bn


def _solve(keys, cls):
    """keys (n, 3) of 6-bit colours -> (a, b, n) arrays: palette index a, b and mix level n (b where Bayer < n)."""
    if cls in GROUND_CLASSES:
        return _solve_ground(keys, cls)
    L = oklab(keys * (255.0 / 63.0))                       # (n, 3)
    C = np.hypot(L[:, 1], L[:, 2])
    d = (((L[:, None, :] - PLAB[None, :, :]) ** 2) * WLAB).sum(-1)  # (n, P)
    chroma, deficit = CLASSES[cls]
    d += chroma * np.maximum(0.0, PC[None, :] - C[:, None]) ** 2
    d += deficit * (np.maximum(0.0, C[:, None] - PC[None, :]) ** 2) * (C[:, None] >= NEUTRAL_C)
    neutral = C < NEUTRAL_C
    d[np.ix_(neutral, PC >= NEUTRAL_P)] = np.inf
    one = ALLOWED[d.argmin(1)]
    return one, one, np.zeros(len(keys), int)


def quantise(rgb, u, v, cls="flat"):
    """rgb (n, 3) uint8, u/v (n,) pixel positions relative to the sprite origin -> palette indices (n,)."""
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


# Flat things (buildings, vehicles): brick, red tin and green roofs are greyed colours, and the palette's reds and
# greens are three times as strong. Nearest colour alone turned half of a brick wall grey, a red roof orange-brown
# (the brown ramp is nearer than the red one) and a green roof grey with green spots. So the hue counts more than
# the chroma, a surface decides as a whole (its colour is averaged over the neighbours of the same surface before
# the choice, smooth_ab) whether it is tinted or grey, and the limit depends on the hue: low where the palette has
# a fitting ramp (brick, dark green), high for pale mint, which only has loud greens.
FLAT_L, FLAT_LOUD, FLAT_PALE = 0.6, 0.6, 0.6
FLAT_HUE, FLAT_HUE_BLUE = 3.0, 0.6      # the blue ramps change hue with the lightness
TINTED = ((340, 390, 0.009), (30, 55, 0.018), (55, 100, 0.022), (100, 200, 0.014), (200, 340, 0.020))    # hue from, to, least chroma
MINT_L, MINT_C = 0.60, 0.040
DARK_RED_C = 0.045
DUSTY_PINK = 127


def _spread(a, step):
    """The 5 x 5 copies of a shifted by multiples of step, edges repeated."""
    p = np.pad(a, [(2 * step,) * 2] * 2 + [(0, 0)] * (a.ndim - 2), mode="edge")
    h, w = a.shape[:2]
    for dy in range(0, 4 * step + 1, step):
        for dx in range(0, 4 * step + 1, step):
            yield p[dy:dy + h, dx:dx + w]


def smooth_ab(lab, ok):
    """a and b of lab averaged over the neighbours that belong to the same surface (three rounds, up to 14 px away:
    a wall between its windows), and L over those of nearly the same lightness (the palette's steps are 0.08: a
    seam pattern of 0.03 would come out as speckle)."""
    out = lab.copy()
    for step, dl, dc in ((1, 0.10, 0.030), (2, 0.08, 0.022), (4, 0.08, 0.016)):
        s, n = np.zeros(lab.shape[:2] + (2,)), np.full(lab.shape[:2], 1e-9)
        for l, o in zip(_spread(out, step), _spread(ok, step)):
            w = o & (np.abs(l[..., 0] - out[..., 0]) < dl) & (((l[..., 1:] - out[..., 1:]) ** 2).sum(-1) < dc * dc)
            s += l[..., 1:] * w[..., None]
            n += w
        out[..., 1:] = np.where((n > 0.5)[..., None], s / n[..., None], out[..., 1:])
    for step in (1, 2, 4):                       # wide too: a wall's soft gradient across a palette step came out in patches
        L = out[..., 0]
        s, n = np.zeros(lab.shape[:2]), np.full(lab.shape[:2], 1e-9)
        for l, o in zip(_spread(L, step), _spread(ok, step)):
            w = o & (np.abs(l - L) < 0.045)
            s += l * w
            n += w
        out[..., 0] = np.where(n > 0.5, s / n, L)
    return out


def quantise_flat(lab):
    """OKLab colours (n, 3) of flat surfaces -> palette indices (n,), one colour each, never a dither."""
    key, back = np.unique(np.round(lab * 400).astype(int), axis=0, return_inverse=True)
    t = key / 400.0
    C = np.hypot(t[:, 1], t[:, 2])
    hue = np.degrees(np.arctan2(t[:, 2], t[:, 1])) % 360
    limit = np.full(len(t), NEUTRAL_C)
    for lo, hi, c in TINTED:
        limit[(hue >= lo) & (hue < hi) | (hue + 360 < hi)] = c
    limit[(hue >= 100) & (hue < 200) & (t[:, 0] > MINT_L)] = MINT_C
    dark = (hue >= 33) & (hue < 60) & (t[:, 0] < 0.50)
    limit[dark | ((hue < 60) & ((t[:, 0] > 0.83) | (t[:, 0] < 0.40)))] = DARK_RED_C  # chocolate, rust, pale skin tones: only oranges are near
    tinted = C >= limit
    dL = (t[:, None, 0] - PLAB[None, :, 0]) ** 2
    dab = ((t[:, None, 1:] - PLAB[None, :, 1:]) ** 2).sum(-1)
    dC = PC[None, :] - C[:, None]
    dh = np.maximum(0.0, dab - dC ** 2) / np.maximum(C, 1e-3)[:, None] * PC[None, :]     # hue error at the palette's chroma
    blue = (hue >= 200) & (hue < 340)
    wh = np.where(blue, FLAT_HUE_BLUE, FLAT_HUE)[:, None]
    loud = np.full(len(t), FLAT_LOUD)
    loud[blue] = 2.0                                                                     # seats and signs: not the neon blues
    loud[dark] = 1.5
    loud = loud[:, None]
    grey = np.where(blue, 0.015, NEUTRAL_P)[:, None] > PC[None, :]                       # no greys for a tinted colour
    d = np.where(tinted[:, None], FLAT_L * dL + wh * dh + np.where(dC > 0, loud, FLAT_PALE) * dC ** 2 + 9.0 * grey,
                 dL + dab + 9.0 * (PC[None, :] >= np.where(blue & (C > 0.010), NEUTRAL_P, 0.012)[:, None]))    # clean greys
    out = ALLOWED[d.argmin(1)]
    out[tinted & (hue < 60) & (t[:, 0] > 0.66) & (C < 0.055)] = DUSTY_PINK    # pale pink plaster: not salmon, not beige
    return out[back.reshape(-1)].astype(np.uint8)


def _ground_class(job):
    """Snow and sand have their own classes; every other ground is "ground"."""
    mat = job.get("args", {}).get("mat", "") if job["model"] == "climate_ground" else ""
    return "snowground" if mat.startswith("snow") else "sandground" if mat.startswith("desert") else None


_models = None


def model_of(sid):
    global _models
    if _models is None:
        try:
            import jobs
            _models = {str(j["id"]): _ground_class(j) or j["model"] for j in jobs.JOBS}
            # the coasts of the other climates (climate_water.shores_base) are painted without a job
            _models.update({str(c + s): "water_painted" for c in (100000, 200000) for s in range(4062, 4070)})
        except Exception:
            _models = {}
    return _models.get(str(sid))


_tunnels = None


def tunnel_earth(sid):
    """For a tunnel portal, the class of the ground its earth is made of (it shows the ground sprites, so its earth
    must get their 8bpp colours); None for anything else."""
    global _tunnels
    if _tunnels is None:
        _tunnels = {}
        try:
            import jobs
            for j in jobs.JOBS:
                a = j.get("args", {})
                if "infra_tunnel" in (j["model"], a.get("model")):
                    cover = a.get("cover")
                    _tunnels[str(j["id"])] = {"snow": "snowground", "desert": "sandground"}.get(cover, "ground")
        except ImportError:
            pass
    return _tunnels.get(str(sid))


_baked = None


def baked_ground(sid):
    """Id of the ground sprite that sid has copied under it (roads, track, crossings, airport half lawns), or None."""
    global _baked
    if _baked is None:
        _baked = {}
        try:
            import jobs, grass_half
            _baked = {str(j["id"]): j["ground"] for j in jobs.JOBS if "ground" in j}
            _baked.update({str(s): g for s, g in grass_half.HALVES.items()})
        except ImportError:
            pass
    return _baked.get(str(sid))


def on_ground(sid, px, X, Y):
    """Which of the pixels px at (X, Y) from the tile's origin are untouched ground: the same as in the copied ground sprite."""
    g = baked_ground(sid)
    out = np.zeros(len(px), bool)
    im = load("z1/%s.png" % g) if g is not None else None
    if im is None:
        return out
    a = np.asarray(im.convert("RGBA"))
    x, y = X - meta(g)["z1"][2], Y - meta(g)["z1"][3]
    ok = (x >= 0) & (y >= 0) & (x < a.shape[1]) & (y < a.shape[0])
    q = a[y[ok], x[ok]]
    out[ok] = (q[:, 3] > 0) & (np.abs(q[:, :3].astype(int) - px[ok, :3]).max(-1) <= 2)
    return out


_lot = {}


def lot(sid, z=1):
    """For a plot on the landscape's own ground (lots_spec.py): (bool image of the z sprite: the ground shows here, class of
    the ground, tile corner x, y in the sprite's 1x px); None for every other sprite."""
    key = str(sid), z
    if key not in _lot:
        _lot[key] = None
        import lots
        sp, m = lots.LOTS.get(int(sid)), meta(str(sid))
        if sp and m and "z%d" % z in m:
            _lot[key] = (lots.soft(int(sid), z, *m["z%d" % z][:4]), sprite_class(sp.base), *lots.origin(sid))
    return _lot[key]


# The game recolours 0x46-0x4F on most bridges by bridge type: the nearest browns outside that ramp.
OFF_PAINT = np.arange(256)
OFF_PAINT[0x46:0x50] = (0x68, 0x68, 0x70, 0x71, 0x7B, 0x73, 0x74, 0x75, 0x76, 0x77)
_bridges = None


def is_bridge(sid):
    global _bridges
    if _bridges is None:
        try:
            import jobs
            _bridges = {str(j["id"]) for j in jobs.JOBS if "infra_bridge" in (j["model"], j.get("args", {}).get("model"))}
        except ImportError:
            _bridges = set()
    return str(sid) in _bridges


def sprite_class(sid):
    model = model_of(sid)
    if model in ("snowground", "sandground"):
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
    z1 = grade32(sid, 1, cc_fringe(sid, 1, z1))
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
        cls = sprite_class(sid)
        shade = "body" in m and (px[:, 3] < 255) & (px[:, :3].max(1) < 60)       # a road vehicle's contact shadow
        if shade is not False and shade.any():
            px = px.astype(float)
            px[shade, :3] = veh_shadow.Shadow.on_road(px[shade])
        if cls == "flat" and family(sid) in ("build", "vehicle"):      # grounds must match the tiles round them
            keep = src[..., 3] > 0
            if lot(sid):
                keep = keep & ~lot(sid)[0]
            if zmask is not None:
                keep = keep & (zmask == 0)
            if shade is not False:
                keep = keep & ~((src[..., 3] < 255) & (src[..., :3].max(-1) < 60))
            lab = smooth_ab(oklab(src[..., :3].astype(float)), keep)[ys + yo - zy, xs + xo - zx]
            if shade is not False and shade.any():
                lab[shade] = oklab(px[shade, :3])
            new = quantise_flat(lab)
            if family(sid) == "build":
                # trees as in the landscape; lawns near the tile's edge as in the ground sprites
                hue = np.degrees(np.arctan2(lab[:, 2], lab[:, 1])) % 360
                c = np.hypot(lab[:, 1], lab[:, 2])
                low = 32.0 - np.abs(xs + xo + 0.5) / 2.0 - (ys + yo + 0.5) < 14
                lawn = low & (c > 0.015) & (hue > 128) & (hue < 175)
                leaf = ~lawn & (c > np.where(low, 0.02, 0.035)) & (hue > 95) & (hue < 138)
                for sel, k in ((lawn, "flat"), (leaf, "foliage")):
                    if sel.any():
                        new[sel] = quantise(px[sel, :3], xs[sel] + xo, ys[sel] + yo, k)
        else:
            new = quantise(px[:, :3], xs + xo, ys + yo, cls)
            earth = tunnel_earth(sid)
            if earth:
                lab = oklab(px[:, :3].astype(float))
                c, hue = np.hypot(lab[:, 1], lab[:, 2]), np.degrees(np.arctan2(lab[:, 2], lab[:, 1])) % 360
                # greener or browner than concrete, or anything lying in the snow
                sel = (c > 0.022) & (hue > 60) & (hue < 160) | (earth == "snowground") & (lab[:, 0] > 0.45)
                if sel.any():
                    new[sel] = quantise(px[sel, :3], xs[sel] + xo, ys[sel] + yo, earth)
        same = on_ground(sid, px, xs + xo, ys + yo)
        if same.any():                           # the ground round a road or track: the colours of the tile next to it
            new[same] = quantise(px[same, :3], xs[same] + xo, ys[same] + yo, sprite_class(baked_ground(sid)))
        plot = lot(sid)
        if plot:                                 # lawns, paths and shadows on them: as the ground tiles, dither in step with them
            soft, k, ox, oy = plot
            sel = soft[ys + yo - zy, xs + xo - zx]
            if sel.any():
                new[sel] = quantise(px[sel, :3], xs[sel] + xo - ox, ys[sel] + yo - oy, k)
            if family(sid) is None:              # plants in the beds
                lab = oklab(px[:, :3].astype(float))
                hue = np.degrees(np.arctan2(lab[:, 2], lab[:, 1])) % 360
                sel = ~sel & (np.hypot(lab[:, 1], lab[:, 2]) > 0.025) & (hue > 95) & (hue < 150)
                if sel.any():
                    new[sel] = quantise(px[sel, :3], xs[sel] + xo, ys[sel] + yo, "foliage")
        if is_bridge(sid):                       # only the painted steel may lie on the ramp the game recolours
            new = OFF_PAINT[new]
        idx[ys, xs] = new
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


def lot_outline(sid, sp):
    """outline() of a lot that is a ground sprite: its base ground's, whatever stands on the plot."""
    out = {}
    m, b, o = meta(str(sid)), meta(str(sp.base)), outline(str(sp.base)) or {}
    for z, fill in o.items():
        w, h, x, y = m["z%d" % z][:4]
        g = np.zeros((h, w), bool)
        dx, dy = b["z%d" % z][2] - x, b["z%d" % z][3] - y
        if min(dx, dy) < 0 or dy + fill.shape[0] > h or dx + fill.shape[1] > w:
            return None                                    # not composed yet
        g[dy:dy + fill.shape[0], dx:dx + fill.shape[1]] = fill
        im = np.asarray(load("z%d/%s.png" % (z, sid)).convert("RGBA"))
        out[z] = g | (im[..., 3] > 0)
    return out


def smooth_edge(sid, z, im, is_mask):
    import lots
    sp = lots.LOTS.get(int(sid))
    o = lot_outline(sid, sp) if sp and sp.flat and meta(str(sid)) else outline(sid)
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


# ------------------------------------------------------------------ the 32bpp grade and clarity pass
# strength: (lift of the mid tones' OKLab lightness, chroma gain) per family. SGFX_GRADE picks another strength for
# a comparison build ("off" = none); nmlc_override's cache stamp contains it.
GRADES = {
    "soft": {"build": (0.020, 0.25), "tree": (0.012, 0.00)},
    "mid": {"build": (0.035, 0.45), "tree": (0.022, 0.05)},
    "full": {"build": (0.050, 0.75), "tree": (0.030, 0.12)},
}
GRADE = os.environ.get("SGFX_GRADE", "mid")
CLARITY = {1: 0.45, 2: 0.25}         # sharpening of lightness per zoom (4x stays as rendered)
if os.environ.get("SGFX_CLARITY"):   # comparison builds: SGFX_CLARITY=0 switches it off
    CLARITY = {1: float(os.environ["SGFX_CLARITY"]), 2: float(os.environ["SGFX_CLARITY"]) * 0.55}
CLARITY_CORE = (0.02, 0.07)          # local contrast below the first is texture (left alone), above the second an edge
BUILD_MODELS = {"bld", "cityblock", "town", "monuments", "climate_town", "climate_south", "industry", "climate_industry"}
TREE_MODELS = {"terrain_trees", "climate_trees"}
VEHICLE_MODELS = {"veh", "rail", "planes", "ships", "trams", "climate_vehicles"}
# kinds of the building modules that are ground: they must keep matching the tiles round them
GROUND_KIND = re.compile("ground(?!ed)|yard|_pit|plate|floor|paved|helipad|heliport|apt_fence|fence|orchard|felled|well_pad|square|"
                         "north_pit|excavation|dock|windsock|khirman|site$")
FOREST_KIND = re.compile("forest_trees|arctic_forest$")


_family = None


def family(sid):
    """"build", "tree", "vehicle" or None (ground, infrastructure, water, effects: never graded)."""
    global _family
    if _family is None:
        _family = {}
        try:
            import jobs
            for j in jobs.JOBS:
                model, kind = j["model"], str(j.get("args", {}).get("kind", ""))
                fam = None
                if model in BUILD_MODELS:
                    fam = "tree" if FOREST_KIND.search(kind) else None if GROUND_KIND.search(kind) else "build"
                elif model in TREE_MODELS:
                    fam = "tree"
                elif model in VEHICLE_MODELS and kind not in ("wires", "overlay", "ground", "tunnel_wires"):
                    fam = "vehicle"
                sid_ = str(j["id"])
                _family[sid_] = fam if _family.get(sid_, fam) == fam else None      # a shared slot: leave it alone
        except ImportError:
            pass
        for sid_, fam in _family.items():
            if fam == "build" and _yard(sid_):
                _family[sid_] = None
    return _family.get(str(sid))


YARDS = {"2168"}                    # the printing works' paper yard: tall racks, but all ground


def _yard(sid):
    """True for a sprite that is mostly its tile's ground (a works yard, a building site's slab): it has to match
    the tiles next to it like any ground sprite."""
    m, base = meta(sid), load("png/%s.png" % sid)
    if str(sid) in YARDS:
        return True
    if not m or base is None:
        return False
    a = np.asarray(base) != 0
    X, Y = np.meshgrid(np.arange(a.shape[1]) + m["base"][2] + 0.5, np.arange(a.shape[0]) + m["base"][3] + 0.5)
    tile = (Y >= np.abs(X) / 2) & (Y <= 32 - np.abs(X) / 2)
    return (a & tile).sum() > 0.85 * 992 and (a & (Y < np.abs(X) / 2)).sum() < 0.50 * 992


def _step(x, lo, hi):
    t = np.clip((x - lo) / (hi - lo), 0.0, 1.0)
    return t * t * (3 - 2 * t)


M1I = np.linalg.inv(np.array([[0.4122214708, 0.5363325363, 0.0514459929],
                              [0.2119034982, 0.6806995451, 0.1073969566],
                              [0.0883024619, 0.2817188376, 0.6299787005]]))
M2I = np.linalg.inv(np.array([[0.2104542553, 0.7936177850, -0.0040720468],
                              [1.9779984951, -2.4285922050, 0.4505937099],
                              [0.0259040371, 0.7827717662, -0.8086757660]]))


def from_oklab(lab):
    """OKLab -> linear rgb (not clipped)."""
    return ((lab @ M2I.T) ** 3) @ M1I.T


def _to_srgb(l):
    l = np.clip(l, 0.0, 1.0)
    return np.where(l <= 0.0031308, l * 12.92, 1.055 * l ** (1 / 2.4) - 0.055) * 255.0


def _window(a, r):
    """The (2r+1)^2 shifted copies of a, edges repeated."""
    p = np.pad(a, [(r, r), (r, r)] + [(0, 0)] * (a.ndim - 2), mode="edge")
    h, w = a.shape[:2]
    for dy in range(2 * r + 1):
        for dx in range(2 * r + 1):
            yield p[dy:dy + h, dx:dx + w]


def _clarity(L, ok, k):
    """Lightness sharpened by k where there is an edge, limited to the lightest / darkest neighbour: steps get
    steeper, but nothing gets lighter or darker than what is already there (no halo), and fine texture stays."""
    s, n = np.zeros(L.shape), np.zeros(L.shape)
    lo, hi = np.where(ok, L, 9.0), np.where(ok, L, -9.0)
    for l, o in zip(_window(L, 1), _window(ok, 1)):
        s += np.where(o, l, 0.0)
        n += o
        lo = np.minimum(lo, np.where(o, l, 9.0))
        hi = np.maximum(hi, np.where(o, l, -9.0))
    d = L - s / np.maximum(n, 1)
    edge = _step(hi - lo, *CLARITY_CORE)
    return np.where(ok, np.clip(L + k * 2.0 * d * edge, lo, hi), L)


def grade32(sid, z, im):
    fam = family(sid)
    if fam is None or GRADE == "off":
        return im
    m = meta(sid)
    a = np.asarray(im.convert("RGBA"))
    if not m or "z%d" % z not in m or a.shape[:2] != (m["z%d" % z][1], m["z%d" % z][0]):
        return im
    ok = a[..., 3] > 0
    mz = load("z%d/%s_m.png" % (z, sid)) if m["z%d" % z][4] else None
    if mz is not None:                                        # company colour and animated pixels
        ok &= np.asarray(mz) == 0
    if lot(sid, z):                                           # the landscape's ground keeps its colours
        ok &= ~lot(sid, z)[0]
    rgb = a[..., :3].astype(float)
    ok &= ~((rgb[..., 0] > 120) & (rgb[..., 2] > 120) & (rgb[..., 1] < 0.55 * np.minimum(rgb[..., 0], rgb[..., 2])))
    if not ok.any():
        return im
    lab = oklab(rgb)
    L, C = lab[..., 0], np.hypot(lab[..., 1], lab[..., 2])
    hue = np.degrees(np.arctan2(lab[..., 2], lab[..., 1])) % 360
    newL, gain = L.copy(), np.ones(L.shape)
    if fam in ("build", "tree"):
        lift, boost = GRADES[GRADE][fam]
        mid = _step(L, 0.30, 0.50) * (1.0 - _step(L, 0.72, 0.90))      # not the bitumen, not the whites
        col = _step(C, 0.012, 0.030) * (1.0 - _step(C, 0.05, 0.10))    # not the greys, not the signs and lamps
        if fam == "build":
            green = _step(C, 0.02, 0.035) * _step(hue, 90, 105) * (1.0 - _step(hue, 138, 146))
            # lawns, yards and paving in a building sprite continue the ground tile: fade the grade out
            # towards the tile's lower edge, and leave grass and leaves alone
            zx, zy = m["z%d" % z][2:4]
            X, Y = np.meshgrid((np.arange(a.shape[1]) + zx + 0.5) / z, (np.arange(a.shape[0]) + zy + 0.5) / z)
            up = 32.0 - np.abs(X) / 2.0 - Y                             # 1x px above the tile's lower edge
            w = _step(up, 3.0, 14.0) * (1.0 - green)
        else:
            w = 1.0
        newL = L + lift * mid * w
        gain = 1.0 + boost * col * w
    if z in CLARITY and fam in ("build", "vehicle"):
        newL = _clarity(newL, ok, CLARITY[z])
    ab = lab[..., 1:] * gain[..., None]
    out = from_oklab(np.concatenate([newL[..., None], ab], -1))
    for _ in range(6):                                        # out of gamut: less chroma, never another hue
        bad = ((out > 1.0) | (out < 0.0)).any(-1) & (gain > 1.0)
        if not bad.any():
            break
        ab[bad] *= 0.93
        out = from_oklab(np.concatenate([newL[..., None], ab], -1))
    res = a.copy()
    res[ok, :3] = np.floor(_to_srgb(out) + 0.5).astype(np.uint8)[ok]
    return Image.fromarray(res, "RGBA")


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
    if d in ("z1", "z2", "z4") and not is_mask:
        im = grade32(sid, int(d[1]), im)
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
    import sgfx_env; sgfx_env.help(__doc__)
    main()
