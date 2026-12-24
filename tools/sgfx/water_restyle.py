#!/usr/bin/env python3
"""water_restyle.py ID ... - NOT IN USE (don't run it on aqueducts): give sprites whose water was keyed in by trams_water.py (aqueducts) the
mixed water of water_gen.py: a share P_DEEP of the animated water pixels becomes still STEEL pixels
(plain colour, no mask; 8bpp: the nearest non-animated palette colour), with the same position hash
(water_gen.still_rand), so aqueduct water matches the canals and the sea; then the out levels again
(water_zoomout.make). The sea, canals and aqueducts are all-animated since 1.2, so the set no longer needs it. It was run after
trams_water.py:

    .venv/bin/python tools/sgfx/trams_water.py qa/r 93400 ...   then
    .venv/bin/python tools/sgfx/water_restyle.py 93400 93401 93402 93403 93404 93405
"""
import json, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import water_gen as WG
import water_zoomout as WZ
import palettize as P
import terrain_gen as TG

SOV = WG.SOV


def steel(scale=1.0):
    return np.asarray(TG.lin2srgb(WG.STEEL)) * scale


def restyle(sid):
    mp = os.path.join(SOV, "meta", "%s.json" % sid)
    m = json.load(open(mp))
    for z in (4, 2, 1):
        w, h, xo, yo, has_m = m["z%d" % z]
        if not has_m:
            continue
        zp = os.path.join(SOV, "z%d" % z, "%s.png" % sid)
        mkp = os.path.join(SOV, "z%d" % z, "%s_m.png" % sid)
        rgba = np.asarray(Image.open(zp).convert("RGBA")).copy()
        mi = Image.open(mkp)
        mask = np.asarray(mi).copy()
        wat = (mask >= 217) & (mask <= 221)
        st = wat & (WG.still_rand(h, w, xo, yo, z) < WG.P_DEEP)
        # trams_water writes its own flat brightness: the sea's (SEA_BRIGHT) for the animated pixels
        rgba[wat & ~st, :3] = WG.SEA_BRIGHT
        rgba[st, :3] = np.round(steel()).clip(0, 255).astype(np.uint8)
        mask[st] = 0
        Image.fromarray(rgba, "RGBA").save(zp)
        out = Image.fromarray(mask, "P")
        out.putpalette(mi.getpalette())
        out.save(mkp, transparency=0)
    # 8bpp
    w, h, xo, yo = m["base"][:4]
    pp = os.path.join(SOV, "png", "%s.png" % sid)
    im = Image.open(pp)
    idx = np.asarray(im).copy()
    wat = (idx >= 217) & (idx <= 221)
    st = wat & (WG.still_rand(h, w, xo, yo, 1) < WG.P_DEEP)
    cand = [i for i in range(256) if i not in P.NOT_FOR_ART and i not in P.CC]
    lab = P.lab(tuple(int(v) for v in steel()))
    best = min(cand, key=lambda i: sum((a - b) ** 2 for a, b in zip(P.PLAB[i], lab)))
    idx[st] = best
    out = Image.fromarray(idx, "P")
    out.putpalette(im.getpalette())
    out.save(pp, transparency=0)
    WZ.make(SOV, str(sid), m)
    json.dump(m, open(mp, "w"))
    print("restyled", sid, int(st.sum()), "8bpp still px")


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    for a in sys.argv[1:]:
        restyle(a)
