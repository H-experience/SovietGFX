#!/usr/bin/env python3
"""tree_preview.py OUT.png CLIMATE [--z 1|4] [--bpp 8|32] [--n N] [--seed S] - a quick forest patch.

Composites our ground tile and tree sprites (sprites/soviet/) the way OpenTTD places them: an N x N
block of tiles, 1..4 trees per tile on sub-tile positions, random tree sets and mostly grown stages,
drawn back to front. Fast feedback before the in-game check (it shows no seams or palette effects of
the game itself). CLIMATE: temperate | arctic | snow (arctic snowy sets on snow) | tropic | street
(the arctic roadside tree 104626 in a row on snow).
"""
import json, os, random, sys
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SOV = os.path.join(ROOT, "sprites", "soviet")
SETS = {"temperate": (3981, [1576 + 7 * n for n in range(19)]),
        "arctic": (3981 + 100000, [1709 + 7 * n for n in range(8)]),
        "snow": (4550, [1765 + 7 * n for n in range(8)]),
        "tropic": (3981 + 200000, [1821 + 7 * n for n in range(18)]),
        "street": (4550, None)}
POS = [(4, 4), (12, 4), (4, 12), (12, 12), (8, 8)]


def load(sid, z, bpp):
    m = json.load(open(os.path.join(SOV, "meta", "%d.json" % sid)))
    if bpp == 8 and z == 1:
        im = Image.open(os.path.join(SOV, "png", "%d.png" % sid)).convert("RGBA")
        w, h, xo, yo = m["base"][:4]
    else:
        im = Image.open(os.path.join(SOV, "z%d" % z, "%d.png" % sid)).convert("RGBA")
        w, h, xo, yo = m["z%d" % z][:4]
    return im, xo, yo


def main():
    a = sys.argv[1:]
    opt = lambda k, d: (a.pop(a.index(k) + 1), a.remove(k))[0] if k in a else d
    z, bpp, n, seed = int(opt("--z", 1)), int(opt("--bpp", 32)), int(opt("--n", 6)), int(opt("--seed", 1))
    out, clim = a[0], a[1]
    gnd, sets = SETS[clim]
    if not os.path.exists(os.path.join(SOV, "meta", "%d.json" % gnd)):
        gnd = 3981
    rnd = random.Random(seed)
    W, H = (n * 64 + 64) * z, (n * 32 + 80) * z
    img = Image.new("RGBA", (W, H), (40, 40, 40, 255))
    ox, oy = W // 2, 60 * z
    g, gxo, gyo = load(gnd, z, bpp)
    for tx in range(n):
        for ty in range(n):
            sx, sy = ox + (ty - tx) * 32 * z, oy + (tx + ty) * 16 * z
            img.alpha_composite(g, (sx + gxo, sy + gyo))
    items = []
    for tx in range(n):
        for ty in range(n):
            if clim == "street":
                if ty == n // 2:
                    items.append((tx * 16 + 8, ty * 16 + 8, 104626))
                continue
            k = rnd.choice((1, 2, 3, 4, 4))
            st = rnd.choice(sets)
            for (px, py) in rnd.sample(POS, k):
                stage = rnd.choice((3, 3, 3, 3, 3, 2, 4, 5, 6, 1))
                items.append((tx * 16 + px + rnd.randint(-1, 1), ty * 16 + py + rnd.randint(-1, 1), st + stage))
    items.sort(key=lambda t: t[0] + t[1])
    cache = {}
    for wx, wy, sid in items:
        if sid not in cache:
            cache[sid] = load(sid, z, bpp)
        im, xo, yo = cache[sid]
        sx, sy = ox + 2 * (wy - wx) * z, oy + (wx + wy) * z
        img.alpha_composite(im, (sx + xo, sy + yo))
    img.convert("RGB").save(out)


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
