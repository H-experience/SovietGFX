#!/usr/bin/env python3
"""signal_sheet.py OUT.png [--side right|left] [--ids BASE] - every base signal slot as OpenTTD places it
(rail_cmd.cpp DrawSignals / DrawSingleSignal: SignalPositions, SignalOffsets), OpenGFX's sprite (top row)
next to ours (bottom row), on our 1x track, scaled 4x. Columns: the 12 positions; each with the red and
the green sprite. Labels: track piece and the way the trains this signal protects travel."""
import sys, json, os
from PIL import Image, ImageDraw
import track_sheet as T

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
# DrawSignals: (track bits for the tile, SignalOffsets image, pos, label)
SLOTS = [(T.X, 0, 8, "X, trains to NE"), (T.X, 1, 9, "X, to SW"), (T.Y, 2, 10, "Y, to SE"), (T.Y, 3, 11, "Y, to NW"),
         (T.LEFT, 7, 0, "left, to S"), (T.LEFT, 6, 1, "left, to N"), (T.RIGHT, 7, 2, "right, to S"), (T.RIGHT, 6, 3, "right, to N"),
         (T.UPPER, 5, 4, "upper, to E"), (T.UPPER, 4, 5, "upper, to W"), (T.LOWER, 5, 6, "lower, to E"), (T.LOWER, 4, 7, "lower, to W")]
POS = {"left": [(8, 5), (14, 1), (1, 14), (9, 11), (1, 0), (3, 10), (11, 4), (14, 14), (11, 3), (4, 13), (3, 4), (11, 13)],
       "right": [(14, 1), (12, 10), (4, 6), (1, 14), (10, 4), (0, 1), (14, 14), (5, 12), (11, 13), (4, 3), (13, 4), (3, 11)]}
OGFX_X = [0, 30, 60, 90, 120, 150, 180, 210, 300, 330, 240, 270, 360, 390, 420, 450]   # tmpl_signals order


def ogfx(n):
    im = Image.open(os.path.join(ROOT, "sprites/png/infrastructure/signals/light-generic.png"))
    rgba = im.convert("RGBA")
    c = rgba.crop((10 + OGFX_X[n], 50, 30 + OGFX_X[n], 80))
    idx = im.crop((10 + OGFX_X[n], 50, 30 + OGFX_X[n], 80))
    a = idx.point(lambda v: 0 if v == 0 else 255) if idx.mode == "P" else None
    import numpy as np
    arr = np.asarray(idx)
    c.putalpha(Image.fromarray(((arr != 0) * 255).astype("uint8"), "L"))
    return c, -9, -28


def ours(n, base=1275):
    im = Image.open(os.path.join(ROOT, "sprites/soviet/png/%d.png" % (base + n)))
    import numpy as np
    rgba = im.convert("RGBA")
    rgba.putalpha(Image.fromarray(((np.asarray(im) != 0) * 255).astype("uint8"), "L"))
    m = json.load(open(os.path.join(ROOT, "sprites/soviet/meta/%d.json" % (base + n))))
    return rgba, m["base"][2], m["base"][3]


def main():
    a = sys.argv[1:]
    out = a[0]
    side = a[a.index("--side") + 1] if "--side" in a else "right"
    Z = 4
    cw, ch = 70, 72
    sheet = Image.new("RGBA", (cw * 12, ch * 4 + 12), (40, 44, 48, 255))
    for k, (bits, image, pos, label) in enumerate(SLOTS):
        for row, src in enumerate((ogfx, ours)):
            for g in (0, 1):
                tile = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
                ox, oy = cw // 2, 30
                T.draw(tile, ox, oy, T.sprites_for(bits)[0][0], 1, 8)
                sx, sy = POS[side][pos]
                im, xo, yo = src(image * 2 + g)
                px, py = ox + (sy - sx) * 2, oy + (sx + sy)
                tile.alpha_composite(im, (px + xo, py + yo))
                sheet.alpha_composite(tile, (k * cw, 12 + (row * 2 + g) * ch))
    sheet = sheet.resize((sheet.width * Z, sheet.height * Z), Image.NEAREST)
    d = ImageDraw.Draw(sheet)
    for k, s in enumerate(SLOTS):
        d.text((k * cw * Z + 4, 4), s[3], fill=(255, 255, 255, 255))
    d.text((4, 30), "OpenGFX", fill=(255, 255, 0, 255))
    d.text((4, 30 + 2 * ch * Z), os.environ.get("SET_NAME", "ours"), fill=(255, 255, 0, 255))
    sheet.save(out)
    print(out, sheet.size)


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
