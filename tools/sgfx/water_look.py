#!/usr/bin/env python3
"""water_look.py OUT.png ZOOM [DIR] [--frame N] [--edges river|canal] [--32bpp] - water_preview.py with OUR sea tile.

water_preview.py's island (or, with --edges, its river / canal channel), but the flat sea is our 4061
(or the flat river water), and water pixels show OpenTTD's water palette animation frame N (0..4;
32bpp: the frame colour at the pixel's brightness, as AdjustBrightness does). DIR: a sprites/soviet
style directory (default sprites/soviet), e.g. one written by water_gen.py with WG_OUT set.
--32bpp: at zoom 1 the 32bpp sprites (what most people see) instead of the 8bpp ones.
"""
import sgfx_env; sgfx_env.help(__doc__)
import json, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import water_preview as WP
import water_gen as WG
import water_zoomout as WZ

args = sys.argv[1:]
frame = 0
if "--frame" in args:
    i = args.index("--frame"); frame = int(args[i + 1]); del args[i:i + 2]
edges = None
if "--edges" in args:
    i = args.index("--edges"); edges = args[i + 1]; del args[i:i + 2]
full = "--32bpp" in args
if full:
    args.remove("--32bpp")
out, z = args[0], int(args[1])
d = os.path.abspath(args[2]) if len(args) > 2 else WG.SOV
WG.SOV, WG.WDIR, WP.SOV = d, os.path.join(d, "water"), d
RAMP = [WZ.FRAME0[217 + i] for i in range(5)]


def colour(m, v):
    if 217 <= m <= 221:
        return WZ._adjust(RAMP[(m - 217 + frame) % 5], v)
    return WZ._adjust(WZ.FRAME0[m], v)


def load_named(dd, name, zz, base):
    if zz == 1 and not full:
        im = Image.open(os.path.join(dd, "png", "%s.png" % name))
        a = np.array(im.convert("RGBA"))
        p = np.array(im)
        for k in range(217, 224):
            on = p == k
            if on.any():
                a[on, :3] = colour(k, 128)
        return Image.fromarray(a, "RGBA"), base[2], base[3]
    im = Image.open(os.path.join(dd, "z%d" % zz, "%s.png" % name)).convert("RGBA")
    mp = os.path.join(dd, "z%d" % zz, "%s_m.png" % name)
    a = np.array(im)
    if os.path.exists(mp):
        mi = np.array(Image.open(mp))
        ys, xs = np.nonzero(mi)
        for y, x in zip(ys, xs):
            a[y, x, :3] = colour(int(mi[y, x]), int(a[y, x, :3].max()))
    return Image.fromarray(a, "RGBA"), base[2], base[3]


def sea(zz):
    m = json.load(open(os.path.join(d, "meta", "4061.json")))
    return load_named(d, "4061", zz, m["base"] if zz == 1 else m["z%d" % zz])


def flat(zz):
    sets = json.load(open(os.path.join(WG.WDIR, "sets.json")))
    ent = {n: (b, zi) for n, b, zi in sets["riverwater"]}["flatwater"]
    return load_named(WG.WDIR, "flatwater", zz, ent[0] if zz == 1 else ent[1][str(zz)])


WP.load_named = load_named
if edges:
    WP.sea = flat
    WP.edges(out, edges, z)
else:
    WP.sea = sea
    sys.argv = [sys.argv[0], out, str(z)]
    WP.main()
