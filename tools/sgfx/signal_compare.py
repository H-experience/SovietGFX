#!/usr/bin/env python3
"""signal_compare.py OUT.png SHOT_A.png SHOT_B.png [AREA=block] [--side right|left] - side by side crops
of every signal of signal_ingame.sh's 4x shots (OUT_PREFIX-<area>-big.png) of two base sets: one column
per signal slot (the 12 track directions of tools/sgfx/signal_ai), first row A, second row B."""
import sys
from PIL import Image, ImageDraw

SPOT = {"block": (8, 6, 0, 0), "pbs1": (28, 6, 20, 0), "entry": (8, 21, 0, 15), "pbs": (28, 21, 20, 15)}
NAMES = ["X to NE", "X to SW", "Y to NW", "Y to SE", "left to N", "left to S", "right to N", "right to S",
         "upper to W", "upper to E", "lower to W", "lower to E"]
# signal_ai.cell(): the signal's tile (relative to the cell) and the SignalPositions pos (rail_cmd.cpp)
CELL = [((1, 1), 8), ((1, 1), 9), ((1, 1), 11), ((1, 1), 10), ((1, 1), 1), ((1, 1), 0), ((1, 0), 3), ((1, 0), 2),
        ((2, 2), 5), ((2, 2), 4), ((2, 1), 7), ((2, 1), 6)]
POS = {"left": [(8, 5), (14, 1), (1, 14), (9, 11), (1, 0), (3, 10), (11, 4), (14, 14), (11, 3), (4, 13), (3, 4), (11, 13)],
       "right": [(14, 1), (12, 10), (4, 6), (1, 14), (10, 4), (0, 1), (14, 14), (5, 12), (11, 13), (4, 3), (13, 4), (3, 11)]}


def main():
    a = sys.argv[1:]
    out, fa, fb = a[0], a[1], a[2]
    area = a[3] if len(a) > 3 and not a[3].startswith("--") else "block"
    side = a[a.index("--side") + 1] if "--side" in a else "right"
    cx, cy, ox, oy = SPOT[area]
    A, B = Image.open(fa).convert("RGB"), Image.open(fb).convert("RGB")
    W, H = 220, 300
    sheet = Image.new("RGB", (W * 12, H * 2 + 20), (40, 44, 48))
    d = ImageDraw.Draw(sheet)
    for k in range(12):
        (tx, ty), pos = CELL[k]
        x = ox + 4 * (k % 4) + tx + POS[side][pos][0] / 16
        y = oy + 4 * (k // 4) + ty + POS[side][pos][1] / 16
        dx, dy = x - (cx + 0.5), y - (cy + 0.5)
        sx = A.width // 2 + (dy - dx) * 32 * 4
        sy = A.height // 2 + (dx + dy) * 16 * 4
        box = (int(sx - W / 2), int(sy - H * 0.75), int(sx + W / 2), int(sy + H * 0.25))
        sheet.paste(A.crop(box), (k * W, 20))
        sheet.paste(B.crop(box), (k * W, 20 + H))
        d.text((k * W + 4, 4), NAMES[k], fill=(255, 255, 255))
    sheet.save(out)
    print(out, sheet.size)


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
