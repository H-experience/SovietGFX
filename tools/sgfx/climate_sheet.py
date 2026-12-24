#!/usr/bin/env python3
"""climate_sheet.py OUT.png ITEM [ITEM ...] [--ours] [--z N] [--cols N] - townsheet.py in a grid.

ITEM is a sprite id or GND+BLD (drawn on top of each other). With --ours our sprites
(sprites/soviet/) replace OpenGFX's where we have them. Each cell has a red dot at the origin.
"""
import os, sys
from PIL import Image, ImageDraw
import sheet, townsheet


def main():
    args = sys.argv[1:]
    opt = lambda k, d: (int(args.pop(args.index(k) + 1)), args.remove(k))[0] if k in args else d
    z, cols = opt("--z", 2), opt("--cols", 12)
    ours = "--ours" in args
    args = [a for a in args if a != "--ours"]
    out, items = args[0], args[1:]
    s = townsheet.sprites(ours)
    cells = []
    for it in items:
        layers = []
        for p in it.split("+"):
            i = int(p)
            if i in s:
                layers.append((townsheet.image(s, i), s[i][5], s[i][6]))
            else:
                print("no entry for", i)
        cells.append((it, layers))
    L = [l for _, ls in cells for l in ls] or [(Image.new("RGBA", (1, 1)), 0, 0)]
    W = max(max(-xo, im.width + xo) for im, xo, yo in L) * 2 + 8
    T = max(-yo for im, xo, yo in L) + 4
    H = T + max(im.height + yo for im, xo, yo in L) + 14
    rows = (len(cells) + cols - 1) // cols
    im_out = Image.new("RGBA", (W * z * min(cols, len(cells)), H * z * rows), (90, 110, 90, 255))
    d = ImageDraw.Draw(im_out)
    for n, (name, layers) in enumerate(cells):
        cx, cy = (n % cols) * W * z, (n // cols) * H * z
        ox, oy = cx + (W // 2) * z, cy + T * z
        for im, xo, yo in layers:
            big = im.resize((im.width * z, im.height * z), Image.NEAREST)
            im_out.alpha_composite(big, (ox + xo * z, oy + yo * z))
        d.rectangle((ox, oy, ox + z - 1, oy + z - 1), fill=(255, 0, 0, 255))
        d.text((cx + 4, cy + H * z - 12), name, fill=(255, 255, 255, 255))
    im_out.save(out)
    print(out, im_out.size)


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
