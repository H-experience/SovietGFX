#!/usr/bin/env python3
"""mono_peek.py OUT.png DIR ID... - crop composites (4x canvases from infra_post / mono_post) around the
tile and lay them side by side at 4x, with a 1x (box-downsampled, nearest blown up 4x) copy below."""
import sgfx_env; sgfx_env.help(__doc__)
import sys
from PIL import Image
out, d, ids = sys.argv[1], sys.argv[2], sys.argv[3:]
SS, W, H = 4, 160, 320
box = (SS * (W // 2 - 40), SS * (H // 2 - 40), SS * (W // 2 + 40), SS * (H // 2 + 40))
tiles = []
for i in ids:
    im = Image.open("%s/%s.png" % (d, i)).convert("RGBA").crop(box)
    bg = Image.new("RGBA", im.size, (90, 110, 90, 255)); bg.alpha_composite(im)
    small = bg.resize((im.width // SS, im.height // SS), Image.BOX).resize(im.size, Image.NEAREST)
    tiles.append((bg, small))
w, h = tiles[0][0].size
sheet = Image.new("RGB", (w * len(tiles), h * 2), (0, 0, 0))
for k, (a, b) in enumerate(tiles):
    sheet.paste(a, (k * w, 0)); sheet.paste(b, (k * w, h))
sheet.save(out)
