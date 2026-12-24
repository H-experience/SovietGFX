#!/usr/bin/env python3
"""vehz4.py OUT.png FIRSTID [FIRSTID ...]: our 4x zoom 32bpp sprites (directions NE, E, SE, S, W),
one vehicle per row, company colour masks shown in a blue ramp."""
import sgfx_env; sgfx_env.help(__doc__)
import os, sys
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DIRS = (1, 2, 3, 4, 6)


def load(sid):
    d = os.path.join(ROOT, "sprites", "soviet", "z4")
    p = os.path.join(d, "%d.png" % sid)
    if not os.path.exists(p):
        return None
    im = Image.open(p).convert("RGBA")
    mp = os.path.join(d, "%d_m.png" % sid)
    if os.path.exists(mp):
        m = Image.open(mp).convert("P").load()
        px = im.load()
        for y in range(im.height):
            for x in range(im.width):
                if m[x, y]:
                    v = px[x, y][0]
                    px[x, y] = (v * 40 // 128, v * 90 // 128, min(255, v * 210 // 128), px[x, y][3])
    return im


def main():
    out, firsts = sys.argv[1], [int(a) for a in sys.argv[2:]]
    rows = [[load(f + d) for d in DIRS] for f in firsts]
    cw = max((i.width for r in rows for i in r if i), default=1) + 8
    ch = max((i.height for r in rows for i in r if i), default=1) + 8
    sheet = Image.new("RGBA", (cw * len(DIRS), ch * len(rows)), (90, 110, 90, 255))
    for r, row in enumerate(rows):
        for c, im in enumerate(row):
            if im:
                sheet.alpha_composite(im, (c * cw + 4, r * ch + 4))
    sheet.save(out)


main()
