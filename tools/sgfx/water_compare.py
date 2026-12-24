#!/usr/bin/env python3
"""water_compare.py OUT_PREFIX LABEL=PREFIX [LABEL=PREFIX ...] - side-by-side crops of water_ingame.sh shots.

The runs must show the same map and view (same seed, tile, window; only the base set or the blitter
differs). For each zoom level L with PREFIX-zLa.png / -zLb.png in every run writes OUT_PREFIX-zL.png:
one column per run, top the frame (a), below the change to the next animation state (b - a, grey =
none, the brighter / darker the more it changes), from a W x H window round the screen centre,
enlarged 2x (nearest neighbour, so the pixels stay visible). Env CROP=WxH (default 360x200).
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw

ZNAME = {0: "4x in", 1: "2x in", 2: "normal", 3: "2x out", 4: "4x out", 5: "8x out"}


def main():
    out = sys.argv[1]
    runs = [a.split("=", 1) for a in sys.argv[2:]]
    cw, ch = (int(v) for v in os.environ.get("CROP", "360x200").split("x"))
    for L in range(6):
        cols = []
        for label, pre in runs:
            fa, fb = "%s-z%da.png" % (pre, L), "%s-z%db.png" % (pre, L)
            if not (os.path.exists(fa) and os.path.exists(fb)):
                break
            a = np.asarray(Image.open(fa).convert("RGB")).astype(int)
            b = np.asarray(Image.open(fb).convert("RGB")).astype(int)
            h, w = a.shape[:2]
            y0, x0 = (h - ch) // 2, (w - cw) // 2
            ca, cb = a[y0:y0 + ch, x0:x0 + cw], b[y0:y0 + ch, x0:x0 + cw]
            d = np.clip(128 + 4 * (cb.mean(2) - ca.mean(2)), 0, 255)
            col = np.concatenate([ca, np.repeat(d[..., None], 3, 2)], 0).astype(np.uint8)
            im = Image.fromarray(col).resize((cw * 2, ch * 4), Image.NEAREST)
            top = Image.new("RGB", (cw * 2, 18), (20, 20, 20))
            ImageDraw.Draw(top).text((4, 3), "%s  %s" % (label, ZNAME[L]), fill=(255, 255, 255))
            c = Image.new("RGB", (cw * 2, ch * 4 + 18))
            c.paste(top, (0, 0))
            c.paste(im, (0, 18))
            cols.append(c)
        else:
            sheet = Image.new("RGB", (sum(c.width + 6 for c in cols), cols[0].height), (90, 90, 90))
            x = 0
            for c in cols:
                sheet.paste(c, (x, 0))
                x += c.width + 6
            sheet.save("%s-z%d.png" % (out, L))
            print("%s-z%d.png" % (out, L))


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
