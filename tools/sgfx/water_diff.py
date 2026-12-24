#!/usr/bin/env python3
"""water_diff.py PREFIX [PREFIX ...] - how water_ingame.sh's water changes between two animation frames.

For each zoom level L with PREFIX-zLa.png and PREFIX-zLb.png: over the pixels that are water in both
(blue), the mean absolute brightness change (how much the water animates at all) and the sparkle:
the mean absolute change left after removing its 5x5 local average, i.e. the part of the change that
differs from pixel to pixel instead of moving as a smooth wave (per-pixel flicker). Also writes
PREFIX-zLcrop.png: a, b and the change (grey = none) of a 200 x 120 water patch, 3x enlarged.
"""
import sys
import numpy as np
from PIL import Image


def box(a, r=2):
    p = np.pad(a, r, mode="edge")
    out = np.zeros_like(a)
    for dy in range(2 * r + 1):
        for dx in range(2 * r + 1):
            out += p[dy:dy + a.shape[0], dx:dx + a.shape[1]]
    return out / (2 * r + 1) ** 2


def water(im):
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    return (b > r + 15) & (b >= g)


def main():
    for pre in sys.argv[1:]:
        print(pre)
        for L in range(6):
            try:
                a = np.asarray(Image.open("%s-z%da.png" % (pre, L)).convert("RGB")).astype(float)
                b = np.asarray(Image.open("%s-z%db.png" % (pre, L)).convert("RGB")).astype(float)
            except FileNotFoundError:
                continue
            m = water(a) & water(b)
            m[:30] = m[-30:] = False
            la, lb = a.mean(2), b.mean(2)
            d = la - lb
            hf = np.abs(d - box(d))
            # only judge pixels whose whole 5x5 neighbourhood is water (no shore edges)
            core = box(m.astype(float)) > 0.999
            n = int(core.sum())
            if not n:
                print("  zoom %d: no water" % L)
                continue
            print("  zoom %d: %6d water px, change %5.2f, sparkle %5.2f" % (L, n, np.abs(d)[core].mean(), hf[core].mean()))
            ys, xs = np.nonzero(core)
            cy, cx = int(np.median(ys)), int(np.median(xs))
            y0, x0 = max(0, cy - 60), max(0, cx - 100)
            dv = np.clip(128 + 4 * d, 0, 255)
            tiles = [a[y0:y0 + 120, x0:x0 + 200], b[y0:y0 + 120, x0:x0 + 200], np.repeat(dv[y0:y0 + 120, x0:x0 + 200, None], 3, 2)]
            im = Image.fromarray(np.concatenate(tiles, 1).astype(np.uint8))
            im.resize((im.width * 3, im.height * 3), Image.NEAREST).save("%s-z%dcrop.png" % (pre, L))


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
