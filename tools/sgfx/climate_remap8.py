#!/usr/bin/env python3
"""climate_remap8.py [--sat S] [ID|MODEL ...] - re-pick the 8bpp colours of climate sprites from their 4x sprite.

palettize.py maps every pixel to the nearest palette colour (CIE Lab). Our renders are graded towards
grey, and the TTD palette has few muted colours, so the nearest entry of a dusty red brick, a faded
ochre panel or a green-grey roof is often a plain grey or beige: at 1x 8bpp the climate houses came
out grey-beige. Like terrain_gen.remap8 (which does this for trees), this keeps palettize's pixels
and outline but picks each colour again from the 4x sprite (sprites/soviet/z4, box-filtered to 1x),
with the chroma raised by S in CIE Lab (default 1.4; less towards white) and without the teal ramp (grey-green and blue-grey would
turn turquoise). Company-colour pixels stay. Works without the renders (they live in another
worktree's qa/r), so it can run on any committed sprite. Default: every climate_town / climate_south job.
"""
import json, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
SOV = os.path.join(ROOT, "sprites", "soviet")
TEAL = set(range(96, 104))


def one(sid, sat, near, P):
    m = json.load(open(os.path.join(SOV, "meta", "%d.json" % sid)))
    w1, h1, xo1, yo1 = m["base"][:4]
    w4, h4, xo4, yo4 = m["z4"][:4]
    # 4x sprite on a canvas whose origin sits on a multiple of 4, so 4 x 4 blocks are 1x pixels
    ox = 4 * (-min(xo4 // 4, xo1) + 2)
    oy = 4 * (-min(yo4 // 4, yo1) + 2)
    cw = ox + max(xo4 + w4, 4 * (xo1 + w1)) + 8
    ch = oy + max(yo4 + h4, 4 * (yo1 + h1)) + 8
    canvas = Image.new("RGBA", (cw + (-cw) % 4, ch + (-ch) % 4), (0, 0, 0, 0))
    canvas.alpha_composite(Image.open(os.path.join(SOV, "z4", "%d.png" % sid)).convert("RGBA"), (ox + xo4, oy + yo4))
    small = np.array(canvas.convert("RGBa").resize((canvas.width // 4, canvas.height // 4), Image.BOX).convert("RGBA"))
    path = os.path.join(SOV, "png", "%d.png" % sid)
    spr = Image.open(path)
    idx = np.array(spr)
    bx, by = ox // 4 + xo1, oy // 4 + yo1
    changed = 0
    for y in range(h1):
        for x in range(w1):
            i = idx[y, x]
            if not i or i in P.CC:
                continue
            r, g, b, a = small[by + y, bx + x]
            if a < 40:
                continue
            L, A, B = P.lab((int(r), int(g), int(b)))
            # chroma boost in Lab (hue kept); none on near-whites (snow, white paint and sky
            # reflections would turn ice-blue), a little more on dark colours (wood, brick in shade)
            k = 1.0 + (sat - 1.0) * min(1.0, max(0.0, (86.0 - L) / 14.0)) * (1.25 if L < 40 else 1.0)
            c = near(L, A * k, B * k)
            if c != i:
                changed += 1
            idx[y, x] = c
    out = Image.fromarray(idx, "P")
    out.putpalette(P.PAL)
    out.save(path, transparency=0)
    return changed


def main():
    import jobs, palettize as P
    a = sys.argv[1:]
    sat = float(a.pop(a.index("--sat") + 1)) if "--sat" in a else 1.4
    a = [v for v in a if v != "--sat"]
    want = set(a) or {"climate_town", "climate_south"}
    allowed = [i for i in range(256) if i not in P.NOT_FOR_ART and i not in P.CC and i not in TEAL]
    plab = np.array([P.PLAB[i] for i in allowed])
    cache = {}

    def near(L, A, B):
        key = (round(L), round(A), round(B))
        if key not in cache:
            cache[key] = allowed[int((((plab - np.array(key)) ** 2) * (1.0, 1.0, 1.0)).sum(1).argmin())]
        return cache[key]
    n = 0
    for j in jobs.JOBS:
        if str(j["id"]) in want or j["model"] in want:
            if not os.path.exists(os.path.join(SOV, "meta", "%d.json" % j["id"])):
                continue
            c = one(j["id"], sat, near, P)
            n += 1
            print("remap8", j["id"], c, flush=True)
    print("done", n)


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
