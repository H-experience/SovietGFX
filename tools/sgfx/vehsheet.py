#!/usr/bin/env python3
"""vehsheet.py OUT.png FIRSTID [FIRSTID ...]: per vehicle a row of the 8 OpenGFX sprites and
a row of ours below, enlarged, red dot = origin."""
import os, sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sheet

Z, CW, CH = 4, 40, 34


def main():
    out, firsts = sys.argv[1], [int(a) for a in sys.argv[2:]]
    base, ours = sheet.sprites(), sheet.sprites("sprites/soviet/soviet.pnml")
    im = Image.new("RGBA", (8 * CW * Z, 2 * len(firsts) * CH * Z), (90, 110, 90, 255))
    d = ImageDraw.Draw(im)
    for r, f in enumerate(firsts):
        for k, src in enumerate((base, ours)):
            row = 2 * r + k
            for dd in range(8):
                sid = f + dd
                ox, oy = (dd * CW + CW // 2) * Z, (row * CH + CH // 2 + 2) * Z
                if k and sid not in src:
                    continue
                e = src[sid]
                spr = Image.open(os.path.join(sheet.ROOT, e[0])).convert("RGBA") if k else sheet.crop(e)
                big = spr.resize((spr.width * Z, spr.height * Z), Image.NEAREST)
                im.alpha_composite(big, (ox + e[5] * Z, oy + e[6] * Z))
                d.rectangle((ox, oy, ox + Z - 1, oy + Z - 1), fill=(255, 0, 0, 255))
                d.text((dd * CW * Z + 3, row * CH * Z + 3), "%d %s %dx%d" % (sid, "ours" if k else "ogfx", e[3], e[4]), fill=(255, 255, 255, 255))
    im.save(out)


main()
