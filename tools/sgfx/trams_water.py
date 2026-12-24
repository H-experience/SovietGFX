#!/usr/bin/env python3
"""trams_water.py RENDERDIR [ID ...] - give water to sprites rendered with a water key colour.

Run after palettize.py for jobs with water=True (aqueducts, models/trams_aqueduct.py). The render
shows water as pure emissive cyan; every pixel that is mostly cyan becomes water as OpenTTD's sea:
8bpp: one of the animated water indices 217-221 (the same per-pixel pattern as
tools/sgfx/water_gen.py, fixed to the tile, so the water joins canals and the sea);
32bpp: brightness SEA_BRIGHT grey plus an 8bpp mask holding those indices (has_mask in the meta),
so the palette animation keeps running at every zoom. Out 2x / 4x / 8x get explicit levels with
the calm water pattern (water_zoomout.py), as every sprite that holds water.
"""
import json, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import jobs

SOV = os.path.join(ROOT, "sprites", "soviet")
SS, W, H = 4, 160, 320
WATER_IDX = (217, 218, 219, 220, 221)      # as water_gen.py
SEA_BRIGHT = 112


def water_index(h, w, xo, yo, z):
    """water_gen.water_index: animated index per pixel (detailed, random phases), fixed to the tile."""
    import water_gen
    return water_gen.water_index(h, w, xo, yo, z)


def key_mask(src):
    a = np.asarray(src.convert("RGBA")).astype(int)
    r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    return ((r < 100) & (g > 160) & (b > 160) & (g - r > 90) & (al > 127)).astype(float)


def loose_mask(src):
    """Anti-aliased edge pixels with some of the key colour in them."""
    a = np.asarray(src.convert("RGBA")).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return ((g - r > 25) & (b - r > 25) & (a[..., 3] > 0)).astype(float)


def frac(key, z):
    f = SS // z
    h, w = key.shape[0] // f, key.shape[1] // f
    return key[:h * f, :w * f].reshape(h, f, w, f).mean(axis=(1, 3))


def at_zoom(key, z):
    return frac(key, z) >= 0.5


FRINGE = (66, 68, 64)        # wet concrete: pixels only partly water (no cyan edges)


def fix(sid, rdir):
    src = Image.open(os.path.join(rdir, "%s.png" % sid))
    key, loose = key_mask(src), loose_mask(src)
    mpath = os.path.join(SOV, "meta", "%s.json" % sid)
    m = json.load(open(mpath))
    pal = Image.open(os.path.join(SOV, "png", "%s.png" % sid)).getpalette()
    # 8bpp
    w, h, xo, yo, _ = m["base"]
    fr = frac(key, 1)[yo + H // 2: yo + H // 2 + h, xo + W // 2 - 1: xo + W // 2 - 1 + w]
    wat = fr >= 0.5
    p = os.path.join(SOV, "png", "%s.png" % sid)
    idx = np.asarray(Image.open(p)).copy()
    pr = np.array(pal[:768]).reshape(256, 3)
    grey = min(range(10, 217), key=lambda i: sum((int(pr[i][k]) - FRINGE[k]) ** 2 for k in range(3)))
    lf = frac(loose, 1)[yo + H // 2: yo + H // 2 + h, xo + W // 2 - 1: xo + W // 2 - 1 + w]
    idx = np.where((lf > 0) & ~wat & (idx > 0), grey, idx)
    idx = np.where(wat, water_index(h, w, xo, yo, 1), idx).astype(np.uint8)
    im = Image.fromarray(idx, "P")
    im.putpalette(pal)
    im.save(p, transparency=0)
    n8 = int(wat.sum())
    # 32bpp + masks
    for z in (4, 2, 1):
        w, h, xo, yo, _ = m["z%d" % z]
        fr = frac(key, z)[yo + z * H // 2: yo + z * H // 2 + h, xo + z * (W // 2 - 1): xo + z * (W // 2 - 1) + w]
        wat = fr >= 0.5
        zp = os.path.join(SOV, "z%d" % z, "%s.png" % sid)
        rgba = np.asarray(Image.open(zp).convert("RGBA")).copy()
        lf = frac(loose, z)[yo + z * H // 2: yo + z * H // 2 + h, xo + z * (W // 2 - 1): xo + z * (W // 2 - 1) + w]
        edge = (lf > 0) & ~wat & (rgba[..., 3] > 0)
        rgba[edge, :3] = FRINGE
        wat &= rgba[..., 3] > 0
        rgba[wat, :3] = SEA_BRIGHT
        rgba[wat, 3] = 255
        Image.fromarray(rgba, "RGBA").save(zp)
        mask = np.where(wat, water_index(h, w, xo, yo, z), 0).astype(np.uint8)
        mi = Image.fromarray(mask, "P")
        mi.putpalette(pal)
        mi.save(os.path.join(SOV, "z%d" % z, "%s_m.png" % sid), transparency=0)
        m["z%d" % z][4] = True
    if "ANIM" not in (m["base"][4] or ""):
        m["base"][4] = "ANIM"
    import water_zoomout
    water_zoomout.make(SOV, str(sid), m)          # explicit out 2x / 4x / 8x levels with the calm water pattern
    json.dump(m, open(mpath, "w"))
    print("water", sid, n8, "px")


def main():
    rdir, only = sys.argv[1], set(sys.argv[2:])
    for j in jobs.JOBS:
        if j.get("water") and (not only or str(j["id"]) in only):
            if not os.path.exists(os.path.join(rdir, "%s.png" % j["id"])):
                if only:
                    sys.exit("no render of %s in %s" % (j["id"], rdir))
                continue
            fix(j["id"], rdir)


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
