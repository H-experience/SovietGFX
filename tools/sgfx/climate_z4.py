#!/usr/bin/env python3
"""climate_z4.py OUT.png ITEM ... [--z 4|2] - our 32bpp sprites (GND+BLD stacks) side by side, origins aligned."""
import sgfx_env; sgfx_env.help(__doc__)
import json, os, sys
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
args = sys.argv[1:]
z = 4
if "--z" in args:
    i = args.index("--z"); z = int(args[i + 1]); del args[i:i + 2]
out, items = args[0], args[1:]
cells = []
for it in items:
    layers = []
    for p in it.split("+"):
        m = json.load(open(os.path.join(ROOT, "sprites/soviet/meta/%s.json" % p)))["z%d" % z]
        layers.append((Image.open(os.path.join(ROOT, "sprites/soviet/z%d/%s.png" % (z, p))).convert("RGBA"), m[2], m[3]))
    cells.append(layers)
L = [l for c in cells for l in c]
W = max(max(-xo, im.width + xo) for im, xo, yo in L) * 2 + 8
T = max(-yo for im, xo, yo in L) + 4
H = T + max(im.height + yo for im, xo, yo in L) + 4
o = Image.new("RGBA", (W * len(cells), H), (90, 110, 90, 255))
for n, c in enumerate(cells):
    for im, xo, yo in c:
        o.alpha_composite(im, (n * W + W // 2 + xo, T + yo))
o.save(out); print(out, o.size)
