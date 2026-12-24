#!/usr/bin/env python3
"""water_table.py LABEL=PREFIX [LABEL=PREFIX ...] - sparkle per zoom level for several water_ingame.sh runs.

Two numbers per run and zoom level (lower = calmer), over the water pixels whose whole 5 x 5
neighbourhood is water:
* sparkle (all steps): the animated water colour of every pixel is read back from frame a (OpenTTD's
  five water colours differ in their red / blue and green / blue ratios, so the 32bpp brightness does
  not hide them), and water_diff.py's sparkle (mean absolute 5 x 5 high-pass of the brightness change)
  is computed for all 5 animation states of the first frame x 4 steps to the second and averaged. So
  it measures the pattern itself, not which state the animation happened to be in at the screenshots.
* sparkle (a -> b): water_diff.py's number for the one step between the screenshots a and b.
Prints a markdown table, one column per run.
"""
import os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from water_diff import box, water

ZNAME = {0: "4x in", 1: "2x in", 2: "normal", 3: "2x out", 4: "4x out", 5: "8x out"}
COL = np.array([[32, 68, 112], [36, 72, 116], [40, 76, 120], [44, 80, 124], [48, 84, 128]], float)   # water ramp
RB, GB, BRIGHT = COL[:, 0] / COL[:, 2], COL[:, 1] / COL[:, 2], COL.mean(1)


def phase(a):
    """Animated water colour 0..4 per pixel of a screenshot, -1 where it is not one of them."""
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    rb, gb = r / np.maximum(b, 1), g / np.maximum(b, 1)
    p = np.abs(rb[..., None] - RB).argmin(-1)
    ok = (b > r + 15) & (b >= g) & (b > 60) & (np.abs(rb - RB[p]) < 0.012) & (np.abs(gb - GB[p]) < 0.02)
    p = np.where(ok, p, -1)
    p[:30] = p[-30:] = -1
    return p


def all_steps(a):
    p = phase(a)
    ok = p >= 0
    core = box(ok.astype(float)) > 0.999
    if not core.any():
        return None
    vals = []
    for k in range(5):                 # every animation state of frame a ...
        q = np.where(ok, (p + k) % 5, 0)
        for s in (1, 2, 3, 4):         # ... and every step to the next frame
            d = np.where(ok, BRIGHT[q] - BRIGHT[(q + s) % 5], 0)
            vals.append(np.abs(d - box(d))[core].mean())
    return float(np.mean(vals)), int(core.sum())


def one_step(a, b):
    m = water(a) & water(b)
    m[:30] = m[-30:] = False
    d = a.mean(2) - b.mean(2)
    core = box(m.astype(float)) > 0.999
    if not core.any():
        return None
    return float(np.abs(d - box(d))[core].mean())


def main():
    runs = [x.split("=", 1) for x in sys.argv[1:]]
    print("| zoom | " + " | ".join(l for l, _ in runs) + " |")
    print("|---" * (1 + len(runs)) + "|")
    for L in range(6):
        cells = []
        for _, pre in runs:
            try:
                a = np.asarray(Image.open("%s-z%da.png" % (pre, L)).convert("RGB")).astype(float)
                b = np.asarray(Image.open("%s-z%db.png" % (pre, L)).convert("RGB")).astype(float)
            except FileNotFoundError:
                cells.append("-")
                continue
            al, one = all_steps(a), one_step(a, b)
            cells.append("no water" if al is None else "%.2f (%.2f)" % (al[0], one if one is not None else float("nan")))
        print("| %s | %s |" % (ZNAME[L], " | ".join(cells)))
    print("\nsparkle averaged over all four animation steps (in brackets: the one step between the two "
          "screenshots, water_diff.py); lower = calmer")


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
