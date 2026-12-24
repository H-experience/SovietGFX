#!/usr/bin/env python3
"""climate_tileat.py GIANT.png MAPSIZE PX PY [HEIGHT_PX] - tile index under pixel (PX, PY) of a giant shot
(roughly: height above sea level shifts it; pass the hill height in pixels if you know it)."""
import sgfx_env; sgfx_env.help(__doc__)
import sys
from PIL import Image
im = Image.open(sys.argv[1]); M = int(sys.argv[2]); px, py = float(sys.argv[3]), float(sys.argv[4])
dz = float(sys.argv[5]) if len(sys.argv) > 5 else 0.0
cx = im.width / 2.0
top = 0
pix = im.convert("RGB").load()
top = next(y for y in range(im.height) if any(sum(pix[x, y]) > 40 for x in range(0, im.width, 4)))
d = (px - cx) / 32.0            # y - x
s = (py - top + dz) / 16.0      # x + y
x, y = (s - d) / 2, (s + d) / 2
x, y = int(max(0, min(M - 1, x))), int(max(0, min(M - 1, y)))
print(y * M + x, "x=%d y=%d" % (x, y))
