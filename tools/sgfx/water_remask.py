#!/usr/bin/env python3
"""water_remask.py [--check] - give every water pixel of our sprites the current water pattern.

Water pixels are the animated indices 217..221 in an 8bpp sprite or in a 32bpp sprite's mask
(*_m.png). Their pattern depends only on the pixel's position relative to the sprite origin and the
zoom, so it can be redone in place without repainting anything: for every sprite listed by a meta
file (base, climate and extra-grf sprites: sea, shores, aqueducts, ...) and by the water pnml files
(sprites/soviet/water: coasts, river banks, canal dikes, rapids, lock water) the 217..221 pixels get
water_gen.water_index at 4x / 2x / 1x (8bpp and 32bpp masks) and water_gen.calm_index at the zoom-out
levels (o2 / o4 / o8: 32bpp masks *_m.png and 8bpp *_p.png, see water_zoomout.py); foam (222/223)
and everything else stays. --check only counts the pixels that differ.
"""
import glob, json, os, re, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from water_gen import water_index, calm_index

SOV = os.path.join(ROOT, "sprites", "soviet")
ENTRY = re.compile(r'\[\s*0,\s*0,\s*(\d+),\s*(\d+),\s*(-?\d+),\s*(-?\d+)[^\]"]*"([^"]+)"(?:,\s*"([^"]+)")?\s*\]')


def targets():
    """{file: (pattern, zoom, xoff, yoff)} of every 8bpp image that may hold water indices; pattern
    water_index (zoom 4, 2, 1) or calm_index (zoom-out factor 2, 4, 8)."""
    out = {}
    for f in glob.glob(os.path.join(SOV, "meta", "*.json")):
        sid = os.path.basename(f)[:-5]
        m = json.load(open(f))
        out[os.path.join(SOV, "png", sid + ".png")] = (water_index, 1, m["base"][2], m["base"][3])
        for z in (1, 2, 4):
            info = m.get("z%d" % z)
            if info and info[4]:
                out[os.path.join(SOV, "z%d" % z, sid + "_m.png")] = (water_index, z, info[2], info[3])
        for z in (2, 4, 8):
            info = m.get("o%d" % z)
            if info and info[4]:
                out[os.path.join(SOV, "o%d" % z, sid + "_m.png")] = (calm_index, z, info[2], info[3])
            info = m.get("p%d" % z)
            if info:
                out[os.path.join(SOV, "o%d" % z, sid + "_p.png")] = (calm_index, z, info[2], info[3])
    for pn in glob.glob(os.path.join(SOV, "water", "*.pnml")):
        for e in ENTRY.finditer(open(pn).read()):
            w, h, xo, yo, f, mask = e.groups()
            f = mask or f
            zm = re.search(r"/z(\d)/", f)
            om = re.search(r"/o(\d)/", f)
            if om:
                out[os.path.join(ROOT, f)] = (calm_index, int(om.group(1)), int(xo), int(yo))
            else:
                out[os.path.join(ROOT, f)] = (water_index, int(zm.group(1)) if zm else 1, int(xo), int(yo))
    return out


def main():
    check = "--check" in sys.argv
    files = changed = px = 0
    for f, (pattern, z, xo, yo) in sorted(targets().items()):
        if not os.path.exists(f):
            continue
        im = Image.open(f)
        if im.mode != "P":
            continue
        a = np.asarray(im)
        wat = (a >= 217) & (a <= 221)
        if not wat.any():
            continue
        files += 1
        new = np.where(wat, pattern(a.shape[0], a.shape[1], xo, yo, z), a).astype(np.uint8)
        d = int((new != a).sum())
        if d:
            changed += 1
            px += d
            if not check:
                out = Image.fromarray(new, "P")
                out.putpalette(im.getpalette())
                out.save(f, transparency=0)
    print("%d images with water, %d %s (%d pixels)" % (files, changed, "would change" if check else "changed", px))


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
