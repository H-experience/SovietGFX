#!/usr/bin/env python3
"""grass_half.py - make the airport half-grass overlays (extra airport sprites 13 and 14 = jobs 94013
GRASS_RIGHT and 94014 GRASS_LEFT) from the landscape's own flat grass tile 3981, so they match the
grass next to them with no seam: the right (y > x) or left half of the tile diamond, cut at the
vertical diagonal. Writes z1/z2/z4 (32bpp) and png/ (8bpp) in the canvas and offsets the render left
in meta/<id>.json, so the sprite lists stay as they are. Then the grass of the other airport grounds
(REGRASS, below) is swapped for the landscape grass too. Run after rendering 94013/94014 (rebuild_all.sh
does it in its post steps; detail_render.sh too)."""
import json, os
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
S = os.path.join(ROOT, "sprites", "soviet")
GRASS = 3981
APRON = 94000          # the new airports' tarmac the halves lie on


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
            if not covered(x + x0, y + y0):
                continue
            for d in (0, 1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6, -6, 7, -7, 8, -8):
                if 0 <= ly + d < src.height and opaque(sp[lx, ly + d]):
                    op[x, y] = sp[lx, ly + d]
                    break
    return out


def main():
    for sid, right in ((94013, True), (94014, False)):
        meta = json.load(open(os.path.join(S, "meta", "%d.json" % sid)))
        gmeta = json.load(open(os.path.join(S, "meta", "%d.json" % GRASS)))
        ameta = json.load(open(os.path.join(S, "meta", "%d.json" % APRON)))
        for z, f in (("z1", 1), ("z2", 2), ("z4", 4)):
            w, h, x0, y0 = meta[z][:4]
            g = Image.open(os.path.join(S, z, "%d.png" % GRASS)).convert("RGBA")
            gw, gh, gx, gy = gmeta[z][:4]
            am = ameta[z]
            ap = Image.open(os.path.join(S, z, "%d.png" % APRON)).convert("RGBA")
            cut(g, gx, gy, f, w, h, x0, y0, right, (ap, am[2], am[3])).save(os.path.join(S, z, "%d.png" % sid))
        w, h, x0, y0 = meta["base"][:4]
        g = Image.open(os.path.join(S, "png", "%d.png" % GRASS))
        gw, gh, gx, gy = gmeta["base"][:4]
        ap = Image.open(os.path.join(S, "png", "%d.png" % APRON))
        cut(g, gx, gy, 1, w, h, x0, y0, right, (ap, ameta["base"][2], ameta["base"][3])).save(os.path.join(S, "png", "%d.png" % sid), **({"transparency": g.info["transparency"]} if "transparency" in g.info else {}))
        print("grass half", sid)




# ---------------------------------------------------------------- the other airport grounds
# The taxiway edges (2636-2644), the small airfield's grass (2669-2672) and grass strip (2673-2675) are
# rendered with a flat grass colour; their grass pixels (green-dominant) are swapped for the landscape
# grass tile's pixel at the same screen spot, so airport lawns match the fields round them.
REGRASS = list(range(2636, 2645)) + list(range(2669, 2676))


def _green(rgb):
    r, g, b = rgb[:3]
    return g > r + 6 and g > b + 6


def regrass(sid):
    meta = json.load(open(os.path.join(S, "meta", "%d.json" % sid)))
    gmeta = json.load(open(os.path.join(S, "meta", "%d.json" % GRASS)))
    for z, key in (("z1", "z1"), ("z2", "z2"), ("z4", "z4"), ("png", "base")):
        f = os.path.join(S, z, "%d.png" % sid)
        im = Image.open(f)
        pal = im.getpalette() if im.mode == "P" else None
        g = Image.open(os.path.join(S, z, "%d.png" % GRASS))
        if im.mode != "P":
            im, g = im.convert("RGBA"), g.convert("RGBA")
        x0, y0 = meta[key][2], meta[key][3]
        gx, gy = gmeta[key][2], gmeta[key][3]
        ip, gp = im.load(), g.load()

        def rgb(v):
            return tuple(pal[v * 3:v * 3 + 3]) if pal else v

        def opaque(v):
            return v != 0 if pal else v[3] > 0
        n = 0
        for y in range(im.height):
            for x in range(im.width):
                v = ip[x, y]
                if not opaque(v) or not _green(rgb(v)):
                    continue
                lx, ly = x + x0 - gx, y + y0 - gy
                if not 0 <= lx < g.width:
                    continue
                for d in (0, 1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6, -6, 7, -7, 8, -8):
                    if 0 <= ly + d < g.height and opaque(gp[lx, ly + d]):
                        w = gp[lx, ly + d]
                        ip[x, y] = w if pal else (w[0], w[1], w[2], v[3])
                        n += 1
                        break
        im.save(f, **({"transparency": im.info["transparency"]} if "transparency" in im.info else {}))
    print("regrass", sid)


if __name__ == "__main__":
    main()
    for s in REGRASS:
        regrass(s)
