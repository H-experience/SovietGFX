#!/usr/bin/env python3
"""towncrop.py SHOT.png OUT.png [N] [ZOOM] - crop the N densest built-up areas of a giant screenshot.

Built-up = pixels that are neither grass, water, nor the black void, in a coarse grid.
"""
import sgfx_env; sgfx_env.help(__doc__)
import sys
from PIL import Image

shot, out = sys.argv[1], sys.argv[2]
n = int(sys.argv[3]) if len(sys.argv) > 3 else 2
zoom = int(sys.argv[4]) if len(sys.argv) > 4 else 2
im = Image.open(shot).convert("RGB")
C = 64
w, h = im.width // C, im.height // C
small = im.resize((w * 8, h * 8), Image.BOX).load()
score = {}
for cy in range(h):
    for cx in range(w):
        s = 0
        for y in range(8):
            for x in range(8):
                r, g, b = small[cx * 8 + x, cy * 8 + y]
                grass = g > r + 8 and g > b + 8
                water = b > r + 30 and b > g
                void = r + g + b < 30
                s += not (grass or water or void)
        score[cx, cy] = s
picked = []
for (cx, cy), s in sorted(score.items(), key=lambda kv: -kv[1]):
    if all(abs(cx - px) > 6 or abs(cy - py) > 4 for px, py in picked):
        picked.append((cx, cy))
    if len(picked) == n:
        break
cw, ch = 640, 400
crops = []
for cx, cy in picked:
    x = min(max(0, cx * C + C // 2 - cw // 2), im.width - cw)
    y = min(max(0, cy * C + C // 2 - ch // 2), im.height - ch)
    crops.append(im.crop((x, y, x + cw, y + ch)).resize((cw * zoom, ch * zoom), Image.NEAREST))
sheet = Image.new("RGB", (cw * zoom, ch * zoom * len(crops)))
for i, c in enumerate(crops):
    sheet.paste(c, (0, i * ch * zoom))
sheet.save(out)
print("crops at", picked)
