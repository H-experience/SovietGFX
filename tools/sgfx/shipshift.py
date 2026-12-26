#!/usr/bin/env python3
"""shipshift.py FIRST [FIRST ...]: compare our rendered ship sprites (sprites/soviet/meta) with
OpenGFX's and print the world shift (x, y) per sprite that puts ours where OpenGFX draws its ship:
same horizontal centre and same bottom edge. For information only: OpenGFX's views are up to 5 units off the
ship's position, each in its own way; ours are placed by the game's bounding box (jobs_rail.ship_shift)."""
import sgfx_env; sgfx_env.help(__doc__)
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sheet, jobs_rail

base = sheet.sprites()
out = {}
for first in map(int, sys.argv[1:]):
    for d in range(8):
        sid = first + d
        _, _, _, w, h, xo, yo = base[sid]
        m = json.load(open(os.path.join(sheet.ROOT, "sprites/soviet/meta/%d.json" % sid)))["base"]
        sx = (xo + w / 2) - (m[2] + m[0] / 2)
        sy = (yo + h) - (m[3] + m[1])
        # one metre (= one OpenTTD unit) along +X moves a sprite 2 px left and 1 px down,
        # along +Y 2 px right and 1 px down
        wx, wy = (sy - sx / 2) / 2, (sy + sx / 2) / 2
        ox, oy = jobs_rail.ship_shift(d)
        out[sid] = (round(ox + wx, 2), round(oy + wy, 2))
print("{")
for sid, v in out.items():
    print("    %d: (%.2f, %.2f)," % (sid, v[0], v[1]))
print("}")
