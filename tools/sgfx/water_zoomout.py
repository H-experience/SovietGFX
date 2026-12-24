#!/usr/bin/env python3
"""water_zoomout.py --all - explicit zoom-OUT sprites (out 2x / 4x / 8x) for the sprites that hold water.

Why: OpenTTD builds the zoomed-out levels of a sprite it has no explicit level for by point-sampling
the 1x level (spritecache.cpp ResizeSpriteOut: every 2nd pixel of the previous level). Our water at
4x / 2x / 1x carries a random animated index per pixel (water_gen.water_index), which looks rich up
close, but subsampled it turns into ever larger blinking patches: the sea sparkles zoomed out. A
smooth phase ramp (water_gen.calm_index) is calm zoomed out but flat up close. So the 4x / 2x / 1x
levels keep the detailed pattern and every sprite that holds water (animated indices 217..223 in its
8bpp image or a 32bpp mask) gets explicit out levels with it (out 2x animated, 4x / 8x frozen). Sprites without water (river
banks, canal dikes, rocks) get none: OpenTTD point-samples them as before.
OpenTTD 16 loads explicit out levels for 32bpp and 8bpp alike (spriteloader/grf.cpp LoadSpriteV2 maps
zoom bytes 3, 4, 5 to Out2x / Out4x / Out8x; NML: ZOOM_LEVEL_OUT_2X / _4X / _8X, BIT_DEPTH_8BPP too).

Geometry (level f = 2, 4, 8; s = 4 f = its pixel size in 4x pixels): out pixel (c, r), counted from
the sprite origin, stands for the 1x pixels [f c, f c + f) x [f r, f r + f). Tile origins sit on
multiples of 8 1x pixels on screen (x: 32 per tile, y: 16 per tile and 8 per height level), so this
grid is the same for all tiles at every out level, and the calm ramp (periodic in the tile lattice,
whose vectors (32, 16) / (-32, 16) are multiples of 8) joins seamlessly across tiles.
* Coverage of solid sprites (binary alpha: sea, shores, rapids, lock water): the out pixel belongs to
  the sprite if the 1x pixel at its top-left corner (f c, f r) does. As 1x tiles partition the screen,
  so do their out pixels: no gaps, no overlaps, no half-transparent seams between tiles. (OpenTTD's
  own subsampling of a diamond at offset -31 samples the same corner pixels.)
* Soft sprites (anti-aliased, e.g. the aqueducts): premultiplied box filter of the 4x level (alpha =
  covered fraction, water pixels too) at 32bpp; at 8bpp (no alpha) top-left point coverage too.
* Colour: box average over the footprint of the 4x level (32bpp) or of the 8bpp 1x level (then mapped
  back to the palette colours that sprite already uses, with the same Bayer dither as water_gen), so
  land parts (grass, sand, concrete) are downscaled properly, not point-sampled.
* Water: an out pixel is water if the 1x pixel at its top-left corner holds an animated water index
  (water_gen mixes animated and still, unmasked water pixels; a still one gives a plain out pixel with
  the footprint's plain colour; soft sprites: most of the covered footprint is water); it gets the old detailed pattern point-sampled: the animated index of the 1x pixel at its
  top-left corner (what OpenTTD's own subsampling shows; calm_index only where that pixel is not water)
  and the mean water brightness at 32bpp. Out 2x keeps it animated; out 4x / 8x are FROZEN (the owner:
  "stop it from moving after 4 clicks of zoom out"): 32bpp RGB = the colour of that index in OpenTTD's
  palette animation frame 0 (FRAME0) at that brightness, no mask; 8bpp: the nearest non-animated colour (alpha: 255 on solid sprites, the covered fraction on soft ones). Company colour mask pixels (198..205) stay company colour the same way.
* Rect: an out level never reaches left of / above the leftmost / topmost content of the other levels
  (soft sprites are clipped to it). OpenTTD's PadSprites pads every level to the union of all levels
  (scaled to 4x units), so a level reaching further left or up would move the sprite's top-left
  corner, which child sprites are placed against; extending right / down only pads harmlessly. Sizes
  and offsets are exact out-level pixels, so UnScaleByZoom of the padded root gives back each level.

Files: <dir>/o<f>/<name>.png (32bpp), <name>_m.png (its 8bpp mask, if it has water / company colour),
<name>_p.png (8bpp); sizes and offsets in the sprite's info as "o<f>": [w, h, xo, yo, has_mask] and
"p<f>": [w, h, xo, yo].

    .venv/bin/python tools/sgfx/water_zoomout.py --all     (re-make the out levels of every sprite with water
                                                         from its 4x / 1x / 8bpp files, then the pnml lists)
"""
import glob, json, os, subprocess, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

SOV = os.path.join(ROOT, "sprites", "soviet")
WDIR = os.path.join(SOV, "water")
OUTS = ((2, "ZOOM_LEVEL_OUT_2X"), (4, "ZOOM_LEVEL_OUT_4X"), (8, "ZOOM_LEVEL_OUT_8X"))
WATER = (217, 222)            # [217, 222): the animated water ramp
FOAM = (222, 224)             # 222, 223: foam (lighter animated colours)
CCR = (198, 206)              # company colour
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 - 0.47   # terrain_gen.BAYER
DITHER = 7.0                  # water_gen.write_8bpp's strength
FROZEN = (4, 8)               # out levels whose water does not move (no animated indices)
# OpenTTD's water palette animation at counter 0 (palette.cpp DoPaletteAnimations, table/palettes.h):
# our 217..221 become DOS 245..249 = dark_water[0..4], 222 / 223 become 250 / 251 = glitter_water[0 / 3]
FRAME0 = {217: (32, 68, 112), 218: (36, 72, 116), 219: (40, 76, 120), 220: (44, 80, 124),
          221: (48, 84, 128), 222: (216, 244, 252), 223: (100, 132, 168)}


def _adjust(c, b):
    """OpenTTD's AdjustBrightness (palette_func.h): palette colour c (r, g, b) at 32bpp brightness b."""
    if b == 128:
        return c
    v = [x * b // 128 for x in c]
    ob = sum(max(0, x - 255) for x in v)
    if ob == 0:
        return v
    return [255 if x >= 255 else min(x + ob * (255 - x) // 256, 255) for x in v]


def _frozen8(pal):
    """animated index -> nearest non-animated palette index of its frame-0 colour (8bpp frozen levels)."""
    import palettize as P
    cand = [i for i in range(256) if i not in P.NOT_FOR_ART and i not in P.CC]
    plab = np.array([P.PLAB[i] for i in cand])
    return {k: cand[int(((plab - np.array(P.lab(v))) ** 2).sum(-1).argmin())] for k, v in FRAME0.items()}


def _cdiv(a, b):
    return -(-a // b)


def _in(a, rng):
    return (a >= rng[0]) & (a < rng[1])


def _load_p(path):
    im = Image.open(path)
    assert im.mode == "P", path
    return np.asarray(im).astype(np.int64), im.getpalette()


def _place(arr, x0, y0, L, T, W, H, fill=0):
    """arr (h, w, ...) at (x0, y0) pasted into a (H, W, ...) canvas whose top-left is (L, T)."""
    out = np.full((H, W) + arr.shape[2:], fill, arr.dtype)
    h, w = arr.shape[:2]
    ys, xs = y0 - T, x0 - L
    sy0, sx0 = max(0, -ys), max(0, -xs)
    dy0, dx0 = max(0, ys), max(0, xs)
    hh, ww = min(h - sy0, H - dy0), min(w - sx0, W - dx0)
    if hh > 0 and ww > 0:
        out[dy0:dy0 + hh, dx0:dx0 + ww] = arr[sy0:sy0 + hh, sx0:sx0 + ww]
    return out


def _blocks(a, s):
    """(H*s, W*s, ...) -> (H, W, s*s, ...)"""
    H, W = a.shape[0] // s, a.shape[1] // s
    a = a.reshape((H, s, W, s) + a.shape[2:])
    a = np.swapaxes(a, 1, 2)
    return a.reshape((H, W, s * s) + a.shape[4:])


def _bbox(mask):
    ys, xs = np.nonzero(mask)
    if not len(ys):
        return None
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def _calm(h, w, xo, yo, f):
    import water_gen
    return water_gen.calm_index(h, w, xo, yo, f)


def has_water(base, name):
    """True if the sprite's 8bpp image or one of its 4x / 2x / 1x masks holds animated water (217..223)."""
    paths = [os.path.join(base, "png", name + ".png")] + [os.path.join(base, "z%d" % z, name + "_m.png") for z in (4, 2, 1)]
    for p in paths:
        if os.path.exists(p):
            im = Image.open(p)
            a = np.asarray(im)
            if im.mode == "P" and ((a >= WATER[0]) & (a < FOAM[1])).any():
                return True
    return False


def drop(base, name, info):
    """Remove the out levels of a sprite (files and info keys)."""
    for f, _ in OUTS:
        for suf in ("", "_m", "_p"):
            p = os.path.join(base, "o%d" % f, name + suf + ".png")
            if os.path.exists(p):
                os.remove(p)
        info.pop("o%d" % f, None)
        info.pop("p%d" % f, None)
    return info


def make(base, name, info):
    """Write <base>/o<f>/<name>*.png for one sprite and put "o<f>" / "p<f>" into info (its meta dict or
    water set entry: "z4" / "z1" / "base" or 4 / 1 keys are read from it). Returns info. A sprite
    without water gets no out levels (any old ones are removed)."""
    if not has_water(base, name):
        return drop(base, name, info)
    z4 = info.get("z4") or info.get(4) or info.get("4")
    z1 = info.get("z1") or info.get(1) or info.get("1")
    z2 = info.get("z2") or info.get(2) or info.get("2")
    b8 = info.get("base") or info.get("b")
    # ---------------- 32bpp sources (4x level and 1x alpha)
    A4 = np.asarray(Image.open(os.path.join(base, "z4", name + ".png")).convert("RGBA")).astype(np.float64)
    m4p = os.path.join(base, "z4", name + "_m.png")
    M4 = _load_p(m4p)[0] if z4[4] and os.path.exists(m4p) else np.zeros(A4.shape[:2], np.int64)
    X4, Y4 = z4[2], z4[3]
    A1 = np.asarray(Image.open(os.path.join(base, "z1", name + ".png")).convert("RGBA"))[..., 3].astype(np.int64)
    X1, Y1 = z1[2], z1[3]
    m1p = os.path.join(base, "z1", name + "_m.png")
    M1 = _load_p(m1p)[0] if z1[4] and os.path.exists(m1p) else np.zeros(A1.shape, np.int64)
    A2 = np.asarray(Image.open(os.path.join(base, "z2", name + ".png")).convert("RGBA"))[..., 3]
    X2, Y2 = z2[2], z2[3]
    solid = bool(np.isin(A1, (0, 255)).all() and np.isin(A4[..., 3], (0, 255)).all())
    # leftmost / topmost content of the 32bpp levels, in 4x pixels
    # (an empty level is stored by NML as one transparent pixel at its bottom-right corner)
    ext = []
    for a, x, y, k in ((A4[..., 3] > 0, X4, Y4, 1), (A2 > 0, X2, Y2, 2), (A1 > 0, X1, Y1, 4)):
        bb = _bbox(a) or (a.shape[1] - 1, a.shape[0] - 1, a.shape[1], a.shape[0])
        ext.append(((x + bb[0]) * k, (y + bb[1]) * k, (x + bb[2]) * k, (y + bb[3]) * k))
    # ---------------- 8bpp source
    P1, pal = _load_p(os.path.join(base, "png", name + ".png"))
    XP, YP = b8[2], b8[3]
    for f, _ in OUTS:
        s = 4 * f
        CL = _cdiv(min(e[0] for e in ext), s)
        RT = _cdiv(min(e[1] for e in ext), s)
        CR = _cdiv(max(e[2] for e in ext), s)
        RB = _cdiv(max(e[3] for e in ext), s)
        CR, RB = max(CR, CL + 1), max(RB, RT + 1)         # content narrower than one out pixel: 1 empty pixel
        info["o%d" % f] = out32(base, name, f, A4, M4, X4, Y4, A1, M1, X1, Y1, solid, CL, RT, CR, RB, pal)
        info["p%d" % f] = out8(base, name, f, P1, XP, YP, pal)
    return info


def _class_weights(wts, masks):
    """wts (..., n) per sub-pixel weights; masks: list of (..., n) bools -> list of (...) sums."""
    return [np.where(m, wts, 0).sum(-1) for m in masks]


def out32(base, name, f, A4, M4, X4, Y4, A1, M1, X1, Y1, solid, CL, RT, CR, RB, pal):
    s = 4 * f
    W, H = CR - CL, RB - RT
    L, T = CL * s, RT * s                         # canvas top-left in 4x pixels
    rgba = _place(A4, X4, Y4, L, T, W * s, H * s)
    m = _place(M4, X4, Y4, L, T, W * s, H * s)
    B = _blocks(rgba, s)                          # (H, W, s*s, 4)
    Bm = _blocks(m, s)
    a = B[..., 3] / 255.0
    isw, isf, isc = _in(Bm, WATER), _in(Bm, FOAM), _in(Bm, CCR)
    plain = ~(isw | isf | isc)
    ww, wf, wc, wp = _class_weights(a, [isw, isf, isc, plain])
    at = a.sum(-1)
    # top-left 1x pixel of each out pixel: 1x (f c, f r) -> z1 array (f c - X1, f r - Y1)
    cc_, rr_ = np.meshgrid(np.arange(CL, CR), np.arange(RT, RB))
    xi, yi = f * cc_ - X1, f * rr_ - Y1
    ok = (xi >= 0) & (yi >= 0) & (xi < A1.shape[1]) & (yi < A1.shape[0])
    m1 = np.zeros((H, W), np.int64)                # the 1x mask index there (the old pattern, point-sampled)
    m1[ok] = M1[yi[ok], xi[ok]]
    if solid:
        on = np.zeros((H, W), bool)
        on[ok] = A1[yi[ok], xi[ok]] == 255
        on &= at > 0
        alpha = np.where(on, 255.0, 0.0)
    else:
        alpha = at / (s * s) * 255.0
        alpha = np.where(alpha < 24, 0, np.where(alpha > 230, 255, alpha))
        on = alpha > 0
    water = on & (ww + wf > 0.5 * at) & (ww + wf >= wc)
    if solid:
        # water_gen mixes animated and still (plain, unmasked) water pixels: the out pixel takes the
        # kind of the 1x pixel at its top-left corner, as OpenTTD's own point-sampling would
        water = on & _in(m1, (WATER[0], FOAM[1])) & (ww + wf > 0)
    ccm = on & ~water & (wc > 0.5 * at)
    out = np.zeros((H, W, 4), np.float64)

    def avg(sel, wsum):
        num = (B[..., :3] * np.where(sel, a, 0)[..., None]).sum(-2)
        return num / np.maximum(wsum, 1e-9)[..., None]
    rgb_plain = avg(plain, wp)
    rgb_any = avg(np.ones_like(plain), at)
    rgb_plain = np.where((wp > 0)[..., None], rgb_plain, rgb_any)
    out[..., :3] = np.where(water[..., None], avg(isw | isf, ww + wf), np.where(ccm[..., None], avg(isc, wc), rgb_plain))
    out[..., 3] = np.where(water & solid, 255, alpha)      # soft sprites: water keeps its coverage
    out[~on] = 0
    mask = np.zeros((H, W), np.int64)
    calm = _calm(H, W, CL, RT, f)
    foam = water & (wf > ww)
    widx = np.where(foam, np.where(calm % 2 == 0, 222, 223), calm)
    widx = np.where(_in(m1, (WATER[0], FOAM[1])), m1, widx)      # the 1x pattern where it has water
    if f in FROZEN:
        # frozen: the colour widx shows in animation frame 0 at the water's brightness, no mask
        ys, xs = np.nonzero(water)
        for y, x in zip(ys, xs):
            out[y, x, :3] = _adjust(FRAME0[int(widx[y, x])], int(round(out[y, x, :3].max())))
    else:
        mask = np.where(water, widx, mask)
    if ccm.any():
        # the most common company colour index of the footprint
        vals = np.stack([np.where(isc & (Bm == v), a, 0).sum(-1) for v in range(*CCR)], -1)
        mask = np.where(ccm, CCR[0] + vals.argmax(-1), mask)
    has_mask = bool(mask.any())
    d = os.path.join(base, "o%d" % f)
    os.makedirs(d, exist_ok=True)
    Image.fromarray(out.round().clip(0, 255).astype(np.uint8), "RGBA").save(os.path.join(d, name + ".png"))
    mp = os.path.join(d, name + "_m.png")
    if has_mask:
        mi = Image.fromarray(mask.astype(np.uint8), "P")
        mi.putpalette(pal)
        mi.save(mp, transparency=0)
    elif os.path.exists(mp):
        os.remove(mp)
    return [int(W), int(H), int(CL), int(RT), has_mask]


def out8(base, name, f, P1, XP, YP, pal):
    """8bpp out level from the 8bpp 1x sprite: top-left point coverage, box-averaged colour."""
    h1, w1 = P1.shape
    bb = _bbox(P1 > 0)
    if bb is None:
        bb = (w1 - 1, h1 - 1, w1, h1)
    CL, RT = _cdiv(XP + bb[0], f), _cdiv(YP + bb[1], f)
    CR, RB = _cdiv(XP + bb[2], f), _cdiv(YP + bb[3], f)
    W, H = max(CR - CL, 1), max(RB - RT, 1)               # at least one (maybe empty) pixel
    p = _place(P1, XP, YP, CL * f, RT * f, W * f, H * f)
    Bp = _blocks(p, f)                                   # (H, W, f*f)
    on = Bp[..., 0] > 0                                  # top-left pixel of the footprint
    pr = np.array(pal[:768], np.float64).reshape(256, 3)
    isw, isf, isc = _in(Bp, WATER), _in(Bp, FOAM), _in(Bp, CCR)
    nz = Bp > 0
    plain = nz & ~(isw | isf | isc)
    nw, nf, nc, npl = isw.sum(-1), isf.sum(-1), isc.sum(-1), plain.sum(-1)
    n = nz.sum(-1)
    water = on & _in(Bp[..., 0], (WATER[0], FOAM[1]))     # the 1x pixel's kind (animated or still water)
    ccm = on & ~water & (nc > 0.5 * n)
    out = np.zeros((H, W), np.int64)
    calm = _calm(H, W, CL, RT, f)
    widx = np.where(nf > nw, np.where(calm % 2 == 0, 222, 223), calm)
    widx = np.where(_in(Bp[..., 0], (WATER[0], FOAM[1])), Bp[..., 0], widx)   # the 1x pattern, point-sampled
    if f in FROZEN:
        lut = np.arange(256)
        for k, v in _frozen8(pal).items():
            lut[k] = v
        widx = lut[widx]
    out = np.where(water, widx, out)
    if ccm.any():
        cmean = np.where(isc, Bp, 0).sum(-1) / np.maximum(nc, 1)
        out = np.where(ccm, np.clip(np.round(cmean), CCR[0], CCR[1] - 1), out)
    rest = on & ~water & ~ccm
    if rest.any():
        import palettize as P
        used = sorted(set(np.unique(P1[(P1 > 0) & ~_in(P1, WATER) & ~_in(P1, FOAM) & ~_in(P1, CCR)]).tolist()))
        if not used:
            used = [i for i in range(256) if i not in P.NOT_FOR_ART and i not in P.CC]
        sel = np.where(npl > 0, 0, 1)                     # no plain pixel: average whatever is there
        cols = pr[Bp]                                     # (H, W, f*f, 3)
        wsel = np.where(sel[..., None] == 0, plain, nz).astype(np.float64)
        rgb = (cols * wsel[..., None]).sum(-2) / np.maximum(wsel.sum(-1), 1)[..., None]
        jj, ii = np.mgrid[0:H, 0:W]
        dth = BAYER[(jj + RT) % 4, (ii + CL) % 4]
        rgb = np.clip(rgb + dth[..., None] * DITHER, 0, 255)
        plab = np.array([P.PLAB[i] for i in used])
        ys, xs = np.nonzero(rest)
        lab = np.array([P.lab(tuple(c)) for c in rgb[ys, xs]])
        k = ((lab[:, None, :] - plab[None, :, :]) ** 2).sum(-1).argmin(1)
        out[ys, xs] = np.array(used)[k]
    d = os.path.join(base, "o%d" % f)
    os.makedirs(d, exist_ok=True)
    im = Image.fromarray(out.astype(np.uint8), "P")
    im.putpalette(pal)
    im.save(os.path.join(d, name + "_p.png"), transparency=0)
    return [int(W), int(H), int(CL), int(RT)]


# --------------------------------------------------------------------------- pnml helpers

def alt_lines(block, info, path_of, flags="ANIM", nml_entry=False):
    """alternative_sprites lines for the out levels of one sprite. path_of(f, suffix) -> file path in
    the pnml. nml_entry: a spriteset-style entry line (no files in the block header)."""
    L = []
    for f, zname in OUTS:
        v = info.get("o%d" % f)
        if v:
            w, h, xo, yo, has_m = v
            files = '"%s"' % path_of(f, "") + (', "%s"' % path_of(f, "_m") if has_m else "")
            L.append('alternative_sprites(%s, %s, BIT_DEPTH_32BPP, %s) { [0, 0, %d, %d, %d, %d, %s] }' % (block, zname, files, w, h, xo, yo, flags))
        v = info.get("p%d" % f)
        if v:
            w, h, xo, yo = v
            L.append('alternative_sprites(%s, %s, BIT_DEPTH_8BPP, "%s") { [0, 0, %d, %d, %d, %d, %s] }' % (block, zname, path_of(f, "_p"), w, h, xo, yo, flags))
    return L


# --------------------------------------------------------------------------- all water sprites

def meta_ids():
    """Ids (sprites/soviet/meta) to look at: the water jobs' base and extra ids (sea, shores, their
    climate copies, the extra-grf exports), every sprite that has out levels already and every sprite
    with water in its 8bpp image or a mask; make() gives out levels only to those with water."""
    out = []
    for f in sorted(glob.glob(os.path.join(SOV, "meta", "*.json"))):
        sid = os.path.basename(f)[:-5]
        if not os.path.exists(os.path.join(SOV, "png", sid + ".png")):
            continue
        n = int(sid)
        if (4061 <= n <= 4069 or 90000 <= n <= 90999 or n - 100000 in range(4061, 4070)
                or n - 200000 in range(4061, 4070) or "o2" in json.load(open(f)) or has_water(SOV, sid)):
            out.append(sid)
    return out


def main():
    if "--all" not in sys.argv:
        print(__doc__)
        return
    n = 0
    for sid in meta_ids():
        mp = os.path.join(SOV, "meta", sid + ".json")
        m = json.load(open(mp))
        make(SOV, sid, m)
        json.dump(m, open(mp, "w"))
        n += "o2" in m
    print("meta sprites with water (out levels):", n, flush=True)
    for sets_file in (os.path.join(WDIR, "sets.json"), os.path.join(WDIR, "climate_sets.json")):
        if not os.path.exists(sets_file):
            continue
        sets = json.load(open(sets_file))
        done = {}
        for key, lst in sets.items():
            for ent in lst:
                name, base8, zi = ent
                if name not in done:
                    zi["base"] = base8
                    make(WDIR, name, zi)
                    del zi["base"]
                    done[name] = zi
                else:
                    ent[2] = done[name]
        json.dump(sets, open(sets_file, "w"))
        withw = sum(1 for zi in done.values() if "o2" in zi)
        print(os.path.basename(sets_file), len(done), "sprites,", withw, "with water (out levels)", flush=True)
        for key, lst in sets.items():
            have = {"o2" in e[2] for e in lst}
            if len(have) > 1:      # _alts writes a block's out levels only if every sprite has them
                print("WARNING: set %s mixes sprites with and without water: no out levels for it" % key)
    py = sys.executable
    import water_gen, climate_water
    water_gen.write_extra_pnml(json.load(open(os.path.join(WDIR, "sets.json"))))
    if os.path.exists(climate_water.SETS):
        climate_water.write_pnml(json.load(open(climate_water.SETS)))
    subprocess.run([py, os.path.join(HERE, "palettize.py"), "--pnml"], check=True)
    subprocess.run([py, os.path.join(HERE, "climate_pnml.py")], check=True)


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
