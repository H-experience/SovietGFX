#!/usr/bin/env python3
"""ind_shipz4.py OUT.png FIRSTID [...] [--z 1|2|4]: our ship sprites, all 8 directions per row, on sea blue."""
import sgfx_env; sgfx_env.help(__doc__)
import os, sys
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
a = sys.argv[1:]
z = 4
if "--z" in a:
    i = a.index("--z"); z = int(a[i + 1]); del a[i:i + 2]
out, firsts = a[0], [int(v) for v in a[1:]]
rows = [[Image.open(os.path.join(ROOT, "sprites/soviet/z%d/%d.png" % (z, f + d))).convert("RGBA") for d in range(8)] for f in firsts]
cw = max(i.width for r in rows for i in r) + 8
ch = max(i.height for r in rows for i in r) + 8
s = Image.new("RGBA", (cw * 8, ch * len(rows)), (40, 70, 110, 255))
for r, row in enumerate(rows):
    for c, im in enumerate(row):
        s.alpha_composite(im, (c * cw + 4, r * ch + 4))
if z == 1:
    s = s.resize((s.width * 3, s.height * 3), Image.NEAREST)
s.save(out)
