#!/usr/bin/env python3
"""tilecrop.py GIANT.png MAPSIZE X0 Y0 X1 Y1 OUT.png [SCALE] - crop the part of a giant screenshot that
shows tiles X0..X1, Y0..Y1 (plus 6 tiles of headroom above for tall buildings and hills)."""
import sgfx_env; sgfx_env.help(__doc__)
import sys
from PIL import Image

im = Image.open(sys.argv[1]).convert("RGB")
M = int(sys.argv[2])
x0, y0, x1, y1 = (int(v) for v in sys.argv[3:7])
pix = im.load()
Y0 = next(y for y in range(im.height) if any(sum(pix[x, y]) > 40 for x in range(0, im.width, 2)))
row = [x for x in range(0, im.width, 2) if sum(pix[x, Y0]) > 40]
X0 = (row[0] + row[-1]) / 2
xs = [(ty - tx) * 32 + X0 for tx in (x0, x1) for ty in (y0, y1)]
ys = [(tx + ty) * 16 + Y0 for tx in (x0, x1) for ty in (y0, y1)]
box = (int(min(xs)) - 40, int(min(ys)) - 6 * 32, int(max(xs)) + 40, int(max(ys)) + 48)
out = im.crop(box)
s = float(sys.argv[8]) if len(sys.argv) > 8 else 1.0
if s != 1.0:
    out = out.resize((int(out.width * s), int(out.height * s)), Image.NEAREST if s > 1 else Image.LANCZOS)
out.save(sys.argv[7])
print(box, out.size)
