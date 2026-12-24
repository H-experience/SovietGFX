#!/usr/bin/env python3
"""water_preview.py OUT.png [ZOOM] - a small hilly island in the sea drawn with our shore sprites.

Tiles with all corners at sea level are OpenGFX's sea tile (8bpp, blown up), tiles with some corner
at sea level our shore sprite for that slope, the rest our grass set (3981), so the joins between
shore, sea and ground can be checked without a build. Water shows the palette's first frame.
"""
import json, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import terrain_preview as TP
import water_gen as WG
import sheet

SOV = WG.SOV
STEEP = TP.STEEP


def load_named(d, name, z, base):
    if z == 1:
        im = Image.open(os.path.join(d, "png", "%s.png" % name)).convert("RGBA")
        return im, base[2], base[3]
    im = Image.open(os.path.join(d, "z%d" % z, "%s.png" % name)).convert("RGBA")
    mp = os.path.join(d, "z%d" % z, "%s_m.png" % name)
    m = Image.open(mp) if os.path.exists(mp) else None
    if m is not None:   # show water pixels in the palette colour, shaded by the 32bpp brightness
        pal = np.array(m.getpalette()[:768]).reshape(256, 3)
        mi = np.array(m)
        a = np.array(im)
        on = mi > 0
        a[on, :3] = np.clip(pal[mi[on]] * (a[on, :3].max(1, keepdims=True) / 128.0), 0, 255)
        im = Image.fromarray(a, "RGBA")
    return im, base[2], base[3]


def shore(k, z):
    inv = {v: s for s, v in WG.BASE_SHORE.items()}
    if k in inv:
        sid = inv[k]
        m = json.load(open(os.path.join(SOV, "meta", "%d.json" % sid)))
        b = m["base"] if z == 1 else m["z%d" % z]
        return load_named(SOV, str(sid), z, b)
    sets = json.load(open(os.path.join(WG.WDIR, "sets.json")))
    name = "shore%d" % k
    ent = {n: (b, zi) for n, b, zi in sets["shore"]}[name]
    b = ent[0] if z == 1 else ent[1][str(z)]
    return load_named(WG.WDIR, name, z, b)


def sea(z):
    e = ("sprites/png/terrain/waterfeatures/seashore_temperate.gimp.png", 1, 1, 64, 31, -31, 0)
    im = sheet.crop(e)
    return im.resize((im.width * z, im.height * z), Image.NEAREST), e[5] * z, e[6] * z


def heights(n=15, seed=5):
    h = TP.heights(n, seed)
    h = np.maximum(h - 1, 0)
    return h


def main():
    out = sys.argv[1]
    z = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    seed = int(sys.argv[3]) if len(sys.argv) > 3 else 5
    hc = heights(seed=seed)
    n = hc.shape[0] - 1
    canvas = Image.new("RGBA", (n * 64 * z + 64 * z, n * 32 * z + 120 * z), (20, 20, 30, 255))
    X0, Y0 = n * 32 * z + 32 * z, 60 * z
    for s in range(2 * n - 1):
        for tx in range(n):
            ty = s - tx
            if not 0 <= ty < n:
                continue
            c = {"N": hc[tx, ty], "W": hc[tx + 1, ty], "E": hc[tx, ty + 1], "S": hc[tx + 1, ty + 1]}
            base = min(c.values())
            rel = tuple(c[k] - base for k in "NWES")
            if max(rel) == 2:
                k = STEEP[rel]
            else:
                k = (rel[1] and 1) | (rel[3] and 2) | (rel[2] and 4) | (rel[0] and 8)
            if base == 0 and k == 0:
                im, xo, yo = sea(z)
            elif base == 0:
                im, xo, yo = shore(k, z)
            else:
                im, xo, yo = TP.load(3981 + k, z)
            px = X0 + (ty - tx) * 32 * z + xo
            py = Y0 + (tx + ty) * 16 * z - base * 8 * z + yo
            canvas.alpha_composite(im, (px, py))
    canvas.save(out)


def edges(out, style, z=4):
    """A flat patch of grass with a winding channel and a pond, water edges drawn like OpenTTD."""
    W = ["..........",
         ".##.......",
         ".##.......",
         "..#####...",
         "......#...",
         "......#...",
         "....###...",
         "....#.....",
         "..........",
         ".........."]
    n = len(W)
    wet = lambda x, y: 0 <= x < n and 0 <= y < n and W[x][y] == "#"
    sets = json.load(open(os.path.join(WG.WDIR, "sets.json")))
    ent = {nm: (b, zi) for nm, b, zi in sets[style]}
    canvas = Image.new("RGBA", (n * 64 * z + 64 * z, n * 32 * z + 64 * z), (20, 20, 30, 255))
    X0, Y0 = n * 32 * z + 32 * z, 16 * z
    for s in range(2 * n - 1):
        for tx in range(n):
            ty = s - tx
            if not 0 <= ty < n:
                continue
            px, py = X0 + (ty - tx) * 32 * z, Y0 + (tx + ty) * 16 * z
            if not wet(tx, ty):
                im, xo, yo = TP.load(3981, z)
                canvas.alpha_composite(im, (px + xo, py + yo))
                continue
            im, xo, yo = sea(z)
            canvas.alpha_composite(im, (px + xo, py + yo))
            wa = wet(tx - 1, ty) | wet(tx, ty + 1) << 1 | wet(tx + 1, ty) << 2 | wet(tx, ty - 1) << 3
            pieces = [i for i in range(4) if not wa & (1 << i)]
            for i, (mask, both, diag) in enumerate(((3, 3, (-1, 1)), (6, 6, (1, 1)), (12, 12, (1, -1)), (9, 9, (-1, -1)))):
                if wa & mask == 0:
                    pieces.append(4 + i)
                elif wa & mask == both and not wet(tx + diag[0], ty + diag[1]):
                    pieces.append(8 + i)
            for p in pieces:
                b, zi = ent["%s_0_%d" % (style, p)]
                bb = b if z == 1 else zi[str(z)]
                im, xo, yo = load_named(WG.WDIR, "%s_0_%d" % (style, p), z, bb)
                canvas.alpha_composite(im, (px + xo, py + yo))
    canvas.save(out)


if __name__ == "__main__" and sys.argv[1] == "--edges":
    edges(sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 4)
elif __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
