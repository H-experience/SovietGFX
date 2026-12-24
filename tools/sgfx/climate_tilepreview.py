#!/usr/bin/env python3
"""climate_tilepreview.py OUT.png ID_A ID_B ... [--z 1|2] [--n 12] - flat ground sprites laid as a map:
a band per id (from the first id at the top-left to the last at the bottom-right), so tile repeats
and the transitions between densities show as in game."""
import sgfx_env; sgfx_env.help(__doc__)
import json, os, sys
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
a = sys.argv[1:]
z = int(a.pop(a.index("--z") + 1)) if "--z" in a else 1
a.remove("--z") if "--z" in a else None
n = int(a.pop(a.index("--n") + 1)) if "--n" in a else 14
a.remove("--n") if "--n" in a else None
out, ids = a[0], [int(v) for v in a[1:]]
spr = {}
for sid in ids:
    m = json.load(open(os.path.join(ROOT, "sprites/soviet/meta/%d.json" % sid)))
    w, h, xo, yo = (m["z%d" % z][:4] if z > 1 else m["base"][:4])
    p = os.path.join(ROOT, "sprites/soviet", ("z%d" % z) if z > 1 else "png", "%d.png" % sid)
    spr[sid] = (Image.open(p).convert("RGBA"), xo, yo)
W, H = 32 * z * 2 * n + 64 * z, 16 * z * 2 * n + 64 * z
im = Image.new("RGBA", (W, H), (0, 0, 0, 255))
for s in range(2 * n - 1):
    for i in range(n):
        j = s - i
        if not 0 <= j < n:
            continue
        band = min(len(ids) - 1, (i + j) * len(ids) // (2 * n - 1))
        sp, xo, yo = spr[ids[band]]
        x = W // 2 + (i - j) * 32 * z
        y = 16 * z + (i + j) * 16 * z
        im.alpha_composite(sp, (x + xo, y + yo))
im.save(out)
