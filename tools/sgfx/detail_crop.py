#!/usr/bin/env python3
"""detail_crop.py GIANT.png OUT.png TX TY [R] [SCALE] - crop a giant 1x screenshot round map tile (TX, TY)
(R tiles each way, default 4) and enlarge it SCALE times (nearest, default 2) for viewing."""
import sgfx_env; sgfx_env.help(__doc__)
import sys
from PIL import Image
im = Image.open(sys.argv[1]).convert("RGB")
tx, ty = int(sys.argv[3]), int(sys.argv[4])
r = int(sys.argv[5]) if len(sys.argv) > 5 else 4
sc = int(sys.argv[6]) if len(sys.argv) > 6 else 2
W, H = im.size
px, py = W // 2 + (ty - tx) * 32 - 27, (tx + ty) * 16 + 104
c = im.crop((px - r * 64, py - r * 32 - 120, px + r * 64, py + r * 32 + 40))
c.resize((c.width * sc, c.height * sc), Image.NEAREST).save(sys.argv[2])
