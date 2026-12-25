#!/usr/bin/env python3
"""grass_half.py - make the airport half-grass overlays (extra airport sprites 13 and 14 = jobs 94013
GRASS_RIGHT and 94014 GRASS_LEFT) from the landscape's own flat grass tile 3981, so they match the
grass next to them with no seam: the right (y > x) or left half of the tile diamond, cut at the
vertical diagonal, where the turf ends in a ragged edge on the concrete. The left half stops short of the fence in front of it (FENCE). The extra grf serves every climate, so there are
copies with the sub-arctic and sub-tropical grass (194013 ..., 294013 ...), written by climate_pnml.py BY_ACTION_A. Writes z1/z2/z4 (32bpp) and png/ (8bpp) in the canvas and offsets the render left
in meta/<id>.json, so the sprite lists stay as they are. (The other airport lawns are lots: lots.py.) Run after rendering 94013/94014 (rebuild_all.sh
does it in its post steps; render.sh too)."""
import json, math, os
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
S = os.path.join(ROOT, "sprites", "soviet")
GRASS = 3981
HALVES = {off + sid: off + GRASS for off in (0, 100000, 200000) for sid in (94013, 94014)}       # half -> the grass it is cut from
APRON = 94000          # the new airports' tarmac the halves lie on


def ragged(y):
    """How far the turf stays back from the cut at 1x screen row y, in 1x pixels (0 .. about 2)."""
    return max(0.0, 0.9 + 0.55 * math.sin(y * 1.31 + 0.6) + 0.4 * math.sin(y * 2.47 + 2.0) + 0.25 * math.sin(y * 5.3))


FENCE = 4        # rows (1x) left free along the left half's lower edge: the next tile's fence shows there, but the game draws it first


def cut(src, sx0, sy0, f, w, h, x0, y0, right, cover):
    """src: grass tile at screen offset (sx0, sy0); returns a w x h canvas at screen (x0, y0) holding
    the grass pixels of one half (split between screen columns 0 and f, i.e. local column 32 f).
    cover (image, x, y): the apron below; wherever it is opaque in this half the overlay is opaque too
    (the grass tile's transparent edge pixels take the nearest grass pixel of their column), so no
    concrete shows along the edges."""
    cim, cx0, cy0 = cover
    cp = cim.load()

    def covered(sx, sy):
        cx, cy = sx - cx0, sy - cy0
        if not (0 <= cx < cim.width and 0 <= cy < cim.height):
            return False
        v = cp[cx, cy]
        return (v != 0) if cim.mode == "P" else v[3] > 0

    def opaque(v):
        return (v != 0) if src.mode == "P" else v[3] > 0
    out = Image.new(src.mode, (w, h), 0 if src.mode == "P" else (0, 0, 0, 0))
    if src.mode == "P":
        out.putpalette(src.getpalette())
        if "transparency" in src.info:
            out.info["transparency"] = src.info["transparency"]
    sp, op = src.load(), out.load()
    for y in range(h):
        for x in range(w):
            lx, ly = x + x0 - sx0, y + y0 - sy0
            if (lx >= 32 * f) != right or not (0 <= lx < src.width):
                continue
            if (lx - 32 * f if right else 32 * f - 1 - lx) < int(ragged((y + y0) / f) * f):
                continue
            if not covered(x + x0, y + y0) or not right and not covered(x + x0, y + y0 + FENCE * f):
                continue
            for d in (0, 1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6, -6, 7, -7, 8, -8):
                if 0 <= ly + d < src.height and opaque(sp[lx, ly + d]):
                    op[x, y] = sp[lx, ly + d]
                    break
    return out


def main():
    for sid, grass in HALVES.items():
        right = sid % 100000 == 94013
        mf = os.path.join(S, "meta", "%d.json" % sid)
        if sid > 100000:                                                    # the climate copy: same canvas, not an extra slot of its own
            m = json.load(open(os.path.join(S, "meta", "%d.json" % (sid % 100000))))
            m.pop("extra", None)
            json.dump(m, open(mf, "w"))
        meta = json.load(open(mf))
        gmeta = json.load(open(os.path.join(S, "meta", "%d.json" % grass)))
        ameta = json.load(open(os.path.join(S, "meta", "%d.json" % APRON)))
        for z, f in (("z1", 1), ("z2", 2), ("z4", 4)):
            w, h, x0, y0 = meta[z][:4]
            g = Image.open(os.path.join(S, z, "%d.png" % grass)).convert("RGBA")
            gx, gy = gmeta[z][2:4]
            am = ameta[z]
            ap = Image.open(os.path.join(S, z, "%d.png" % APRON)).convert("RGBA")
            cut(g, gx, gy, f, w, h, x0, y0, right, (ap, am[2], am[3])).save(os.path.join(S, z, "%d.png" % sid))
        w, h, x0, y0 = meta["base"][:4]
        g = Image.open(os.path.join(S, "png", "%d.png" % grass))
        gx, gy = gmeta["base"][2:4]
        ap = Image.open(os.path.join(S, "png", "%d.png" % APRON))
        cut(g, gx, gy, 1, w, h, x0, y0, right, (ap, ameta["base"][2], ameta["base"][3])).save(os.path.join(S, "png", "%d.png" % sid), **({"transparency": g.info["transparency"]} if "transparency" in g.info else {}))
        print("grass half", sid)


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
