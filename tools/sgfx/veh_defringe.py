#!/usr/bin/env python3
"""veh_defringe.py ID[-ID] ... : remove the lavender fringe round company-colour paint on vehicle sprites.

palettize.py turns pixels that are at least 40 % magenta into company colour (mask) and leaves the
rest as they are, so every edge of company-colour paint keeps a ring of pixels that are partly
magenta: a lavender line round stripes, windows and liveries, at 1x, 2x and 4x alike (and purple
palette colours in the 8bpp sprite). This takes the magenta back out of those pixels:
for an opaque, unmasked pixel near the mask whose red and blue both exceed green by t, it removes
(t, 0, t) and adds a little neutral light for what was taken away, so the pixel keeps the colour
of the paint next to the company colour. Run it after palettize.py on the same ids (rebuild_all /
the vehicle build scripts must call it after palettizing vehicles). Idempotent."""
import json, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "sprites", "soviet")
CC = set(range(0xC6, 0xCE))


def ids_from(args):
    out = []
    for a in args:
        lo, _, hi = a.partition("-")
        out += list(range(int(lo), int(hi or lo) + 1))
    return out


def near(mask, r):
    """mask dilated by r pixels (square)."""
    h, w = mask.shape
    out = np.zeros_like(mask)
    p = np.pad(mask, r)
    for dy in range(2 * r + 1):
        for dx in range(2 * r + 1):
            out |= p[dy:dy + h, dx:dx + w]
    return out


def detint(rgb, t):
    rgb = rgb.astype(np.float32)
    t = t.astype(np.float32)[..., None]
    rgb = rgb - t * np.array([1.0, 0.0, 1.0], np.float32) + 0.35 * t
    return np.clip(rgb + 0.5, 0, 255).astype(np.uint8)


def fix32(sid, z):
    p = os.path.join(OUT, "z%d" % z, "%d.png" % sid)
    mp = os.path.join(OUT, "z%d" % z, "%d_m.png" % sid)
    if not (os.path.exists(p) and os.path.exists(mp)):
        return 0
    im = Image.open(p).convert("RGBA")
    a = np.asarray(im).copy()
    m = np.asarray(Image.open(mp)) > 0
    if m.shape != a.shape[:2]:
        return 0
    r, g, b, al = (a[..., i].astype(int) for i in range(4))
    t = np.minimum(r, b) - g
    sel = (al > 0) & ~m & near(m, 2) & (t > 6) & (np.abs(r - b) < 0.45 * np.maximum(r, b) + 8)
    n = int(sel.sum())
    if n:
        a[..., :3][sel] = detint(a[..., :3][sel], t[sel])
        Image.fromarray(a, "RGBA").save(p)
    return n


def fix8(sid, pal, nearest):
    p = os.path.join(OUT, "png", "%d.png" % sid)
    if not os.path.exists(p):
        return 0
    im = Image.open(p)
    if im.mode != "P":
        return 0
    a = np.asarray(im).copy()
    m = np.isin(a, list(CC))
    if not m.any():
        return 0
    P = np.array(pal, int).reshape(-1, 3)
    rgb = P[a]
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    t = np.minimum(r, b) - g
    sel = (a > 0) & ~m & near(m, 1) & (t > 12) & (np.abs(r - b) < 0.45 * np.maximum(r, b) + 8)
    n = int(sel.sum())
    if n:
        fixed = detint(rgb[sel], t[sel])
        a[sel] = [nearest(tuple(int(v) for v in c)) for c in fixed]
        out = Image.fromarray(a.astype(np.uint8), "P")
        out.putpalette(pal)
        out.save(p, transparency=0)
    return n


def main():
    sys.path.insert(0, HERE)
    import palettize
    allowed = [i for i in range(256) if i not in palettize.NOT_FOR_ART and i not in CC]
    nearest = palettize.nearest_factory(allowed)
    tot = {}
    for sid in ids_from(sys.argv[1:]):
        if not os.path.exists(os.path.join(OUT, "meta", "%d.json" % sid)):
            continue
        for z in (1, 2, 4):
            tot[z] = tot.get(z, 0) + fix32(sid, z)
        tot[8] = tot.get(8, 0) + fix8(sid, palettize.PAL, nearest)
    print("defringed pixels per zoom (8 = 8bpp):", tot)


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
