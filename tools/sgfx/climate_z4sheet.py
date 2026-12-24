#!/usr/bin/env python3
"""climate_z4sheet.py OUT.png ID ... [--cols N] [--z 1|2|4] [--bg R,G,B] - our sprites (sprites/soviet/zN) in a grid, origin aligned."""
import sgfx_env; sgfx_env.help(__doc__)
import json, os, sys
from PIL import Image, ImageDraw
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
a = sys.argv[1:]
opt = lambda k, d: (a.pop(a.index(k) + 1), a.remove(k))[0] if k in a else d
cols, z, bg = int(opt("--cols", 6)), int(opt("--z", 4)), tuple(int(v) for v in opt("--bg", "70,90,70").split(","))
out, ids = a[0], [int(v) for v in a[1:]]
cw, ch = 72 * z, 114 * z
im = Image.new("RGBA", (cw * min(cols, len(ids)), ch * ((len(ids) + cols - 1) // cols)), bg + (255,))
d = ImageDraw.Draw(im)
for n, sid in enumerate(ids):
    m = json.load(open(os.path.join(ROOT, "sprites/soviet/meta/%d.json" % sid)))
    w, h, xo, yo = m["z%d" % z][:4] if z > 1 else m["base"][:4]
    p = os.path.join(ROOT, "sprites/soviet", "z%d" % z if z > 1 else "png", "%d.png" % sid)
    spr = Image.open(p).convert("RGBA")
    ox, oy = (n % cols) * cw + cw // 2, (n // cols) * ch + 80 * z
    im.alpha_composite(spr, (ox + xo, oy + yo))
    d.text(((n % cols) * cw + 3, (n // cols) * ch + 3), str(sid), fill=(255, 255, 255, 255))
im.save(out)
