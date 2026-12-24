#!/usr/bin/env python3
"""detail_montage.py OUT.png [--z 1|4] [--bg RRGGBB] ID [ID ...] - our 32bpp sprites side by side (labelled),
for the detail audit. Climate ids (100000+/200000+) work too."""
import sgfx_env; sgfx_env.help(__doc__)
import os, sys
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
args = sys.argv[1:]
z, bg = 4, (70, 90, 60)
if "--z" in args:
    i = args.index("--z"); z = int(args[i + 1]); del args[i:i + 2]
if "--bg" in args:
    i = args.index("--bg"); h = args[i + 1]; bg = tuple(int(h[k:k + 2], 16) for k in (0, 2, 4)); del args[i:i + 2]
sc = 1
if "--scale" in args:
    i = args.index("--scale"); sc = int(args[i + 1]); del args[i:i + 2]
out, ids = args[0], args[1:]
ims = []
for s in ids:
    f = os.path.join(ROOT, "sprites", "soviet", "z%d" % z, "%s.png" % s)
    if os.path.exists(f):
        ims.append((s, Image.open(f).convert("RGBA")))
W = sum(im.width + 8 for _, im in ims) + 8
H = max(im.height for _, im in ims) + 24
sheet = Image.new("RGBA", (W, H), bg + (255,))
d = ImageDraw.Draw(sheet)
x = 8
for s, im in ims:
    sheet.alpha_composite(im, (x, H - im.height - 4))
    d.text((x, 2), str(s), fill=(255, 255, 255, 255))
    x += im.width + 8
if sc > 1:
    sheet = sheet.resize((sheet.width * sc, sheet.height * sc), Image.LANCZOS)
sheet.convert("RGB").save(out)
print(out, sheet.size)
