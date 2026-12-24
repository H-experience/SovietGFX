#!/usr/bin/env python3
"""flicker_diff.py PREFIX [N ...] - compare flicker_ingame.sh's screenshot pairs.

PREFIX-vpN.png is the screen buffer (partial redraws), PREFIX-nmN.png a full render of the same tick.
Prints the number of differing pixels per pair (toolbar and status bar rows ignored) and writes
PREFIX-diffN.png: the screen with every differing pixel in magenta, and PREFIX-diffcropN.png, a 3x crop
round the largest cluster of differences.
"""
import glob, sys
import numpy as np
from PIL import Image

TOP, BOTTOM = 32, 30          # the main toolbar is 30 rows plus a 2-row shadow line


def main():
    pre = sys.argv[1]
    ns = sys.argv[2:] or sorted(f[len(pre) + 3:-4] for f in glob.glob(pre + "-vp*.png"))
    for n in ns:
        a = np.asarray(Image.open("%s-vp%s.png" % (pre, n)).convert("RGB")).astype(int)
        b = np.asarray(Image.open("%s-nm%s.png" % (pre, n)).convert("RGB")).astype(int)
        h, w = min(a.shape[0], b.shape[0]), min(a.shape[1], b.shape[1])
        a, b = a[:h, :w], b[:h, :w]
        d = np.abs(a - b).sum(axis=2) > 24
        d[:TOP] = False
        d[h - BOTTOM:] = False
        out = a.copy().astype(np.uint8)
        out[d] = (255, 0, 255)
        Image.fromarray(out).save("%s-diff%s.png" % (pre, n))
        cnt = int(d.sum())
        msg = "pair %s: %d px differ" % (n, cnt)
        if cnt:
            ys, xs = np.nonzero(d)
            cy, cx = int(np.median(ys)), int(np.median(xs))
            x0, y0 = max(0, cx - 120), max(0, cy - 80)
            crop = np.concatenate([a[y0:y0 + 160, x0:x0 + 240], b[y0:y0 + 160, x0:x0 + 240]], axis=1).astype(np.uint8)
            im = Image.fromarray(crop)
            im.resize((im.width * 3, im.height * 3), Image.NEAREST).save("%s-diffcrop%s.png" % (pre, n))
            msg += " (box x%d..%d y%d..%d)" % (xs.min(), xs.max(), ys.min(), ys.max())
        print(msg)


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
