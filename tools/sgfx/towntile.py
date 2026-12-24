#!/usr/bin/env python3
"""towntile.py GIANT.png MAPSIZE - tile index of the densest built-up spot of a giant screenshot."""
import sgfx_env; sgfx_env.help(__doc__)
import sys
from PIL import Image

im = Image.open(sys.argv[1]).convert("RGB")
M = int(sys.argv[2])
C = 192
w, h = im.width // C, im.height // C
small = im.resize((w * 6, h * 6), Image.NEAREST).load()
best, at = -1, None
for cy in range(h):
    for cx in range(w):
        s = 0
        for y in range(6):
            for x in range(6):
                r, g, b = small[cx * 6 + x, cy * 6 + y]
                s += abs(r - g) < 14 and abs(g - b) < 16 and 70 < r < 235  # roads, pavements, concrete
        if s > best:
            best, at = s, (cx * C + C // 2, cy * C + C // 2)
px, py = at
# Giant screenshots: tile (tx, ty) is drawn at x = (ty - tx) * 32 + X0, y = (tx + ty) * 16 + Y0,
# where (X0, Y0) is the map's north corner: the first non-black pixel from the top.
pix = im.load()
Y0 = next(y for y in range(im.height) if any(sum(pix[x, y]) > 40 for x in range(0, im.width, 2)))
row = [x for x in range(0, im.width, 2) if sum(pix[x, Y0]) > 40]
X0 = (row[0] + row[-1]) / 2
u, v = (px - X0) / 32, (py - Y0) / 16
tx, ty = int((v - u) / 2), int((v + u) / 2)
tx, ty = max(1, min(M - 2, tx)), max(1, min(M - 2, ty))
print(ty * M + tx)
