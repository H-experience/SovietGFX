#!/usr/bin/env python3
"""terrain_preview.py OUT.png FIRST_ID [ZOOM] [--mix=FIRST2] - lay out one ground set on a small hilly map.

Builds a 14 x 14 tile landscape with every slope (and steep slopes), draws each tile with the
sprite of its slope from the set starting at FIRST_ID (our sprites/soviet output, 8bpp at zoom 1,
32bpp z2/z4 at zoom 2/4), so seams between tiles and slopes can be checked. --mix=ID paints a
checkerboard-ish patch with a second set (e.g. grass next to rough land).
"""
import sgfx_env; sgfx_env.help(__doc__)
import json, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SOV = os.path.join(ROOT, "sprites", "soviet")
STEEP = {(2, 1, 1, 0): 15, (0, 1, 1, 2): 16, (1, 2, 0, 1): 17, (1, 0, 2, 1): 18}


def heights(n=15, seed=3):
    rng = np.random.default_rng(seed)
    h = np.zeros((n, n), int)
    for _ in range(9):
        cx, cy = rng.integers(2, n - 2, 2)
        r = rng.integers(2, 5)
        for x in range(n):
            for y in range(n):
                d = max(abs(x - cx), abs(y - cy))
                h[x, y] = max(h[x, y], r - d)
    # make it legal: neighbours differ by at most 1, tiles by at most 2 (steep)
    for _ in range(20):
        for x in range(n):
            for y in range(n):
                for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
                    a, b = x + dx, y + dy
                    if 0 <= a < n and 0 <= b < n:
                        lim = 1 if dx == 0 or dy == 0 else 2
                        if h[x, y] > h[a, b] + lim:
                            h[x, y] = h[a, b] + lim
    return h


def load(sid, z):
    m = json.load(open(os.path.join(SOV, "meta", "%d.json" % sid)))
    if z == 1:
        im = Image.open(os.path.join(SOV, "png", "%d.png" % sid)).convert("RGBA")
        w, h, xo, yo = m["base"][:4]
    else:
        im = Image.open(os.path.join(SOV, "z%d" % z, "%d.png" % sid)).convert("RGBA")
        w, h, xo, yo = m["z%d" % z][:4]
    return im, xo, yo


def main():
    out, first = sys.argv[1], int(sys.argv[2])
    z = int(sys.argv[3]) if len(sys.argv) > 3 and not sys.argv[3].startswith("--") else 1
    mix = [int(a.split("=")[1]) for a in sys.argv if a.startswith("--mix=")]
    hc = heights()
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
            sid = first + k
            if mix and (tx // 3 + ty // 4) % 3 == 1:
                sid = mix[0] + k
            im, xo, yo = load(sid, z)
            px = X0 + (ty - tx) * 32 * z + xo
            py = Y0 + (tx + ty) * 16 * z - base * 8 * z + yo
            canvas.alpha_composite(im, (px, py))
    canvas.save(out)


if __name__ == "__main__" and sys.argv[1] != "--flat":
    main()


def flat(out, ids, z=4, base=3981, n=5):
    """A flat n x n patch of grass with the given flat sprites on the inner tiles (in turn)."""
    canvas = Image.new("RGBA", (n * 64 * z + 64 * z, n * 32 * z + 64 * z), (20, 20, 30, 255))
    X0, Y0 = n * 32 * z + 32 * z, 16 * z
    i = 0
    for s in range(2 * n - 1):
        for tx in range(n):
            ty = s - tx
            if not 0 <= ty < n:
                continue
            sid = base
            if 0 < tx < n - 1 and 0 < ty < n - 1:
                sid = ids[i % len(ids)]
                i += 1
            im, xo, yo = load(sid, z)
            canvas.alpha_composite(im, (X0 + (ty - tx) * 32 * z + xo, Y0 + (tx + ty) * 16 * z + yo))
    canvas.save(out)


if __name__ == "__main__" and sys.argv[1] == "--flat":
    flat(sys.argv[2], [int(a) for a in sys.argv[4:]], int(sys.argv[3]))
