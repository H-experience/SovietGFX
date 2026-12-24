#!/usr/bin/env python3
"""townsheet.py OUT.png ID [ID ...] [--ours] [--z N] - like sheet.py, but also reads the
tmpl_house_too_wide(y) entries of the house pnml files (66 x 87, offset -32, -56), and can draw
a ground sprite under a building: write GND+BLD (e.g. 1530+1531)."""
import os, re, sys
from PIL import Image, ImageDraw
import sheet

TMPL = re.compile(r"base_graphics\s+\w+\((\d+),\s*\"([^\"]+)\"\)\s*\{(.*?)\}", re.S)


def sprites(ours=False):
    s = sheet.sprites()
    for fn in ("sprites/base/base-1440-houses.pnml",):
        txt = open(os.path.join(sheet.ROOT, fn)).read()
        for m in TMPL.finditer(txt):
            first, png, body = int(m.group(1)), m.group(2), m.group(3)
            ys = re.findall(r"tmpl_house_too_wide\((\d+)\)", body)
            for i, y in enumerate(ys):
                s[first + i] = (png, 0, int(y), 66, 87, -32, -56)
    if ours:
        s.update(sheet.sprites("sprites/soviet/soviet.pnml"))
    return s


def image(s, i):
    png = s[i][0]
    if png.startswith("sprites/soviet/"):
        return Image.open(os.path.join(sheet.ROOT, png)).convert("RGBA")
    return sheet.crop(s[i])


def main():
    args = sys.argv[1:]
    ours = "--ours" in args
    z = 4
    if "--z" in args:
        z = int(args[args.index("--z") + 1]); del args[args.index("--z"):args.index("--z") + 2]
    args = [a for a in args if a != "--ours"]
    out, items = args[0], args[1:]
    s = sprites(ours)
    cells = []
    for it in items:
        layers = []
        for p in it.split("+"):
            i = int(p)
            if i not in s:
                print("no entry for", i); continue
            layers.append((image(s, i), s[i][5], s[i][6]))
        if layers:
            cells.append((it, layers))
    xs = [v for _, L in cells for im, xo, yo in L for v in (-xo, im.width + xo)]
    W = max(xs) * 2 + 8
    T = max(-yo for _, L in cells for im, xo, yo in L) + 4
    H = T + max(im.height + yo for _, L in cells for im, xo, yo in L) + 14
    sheet_im = Image.new("RGBA", (W * z * len(cells), H * z), (90, 110, 90, 255))
    d = ImageDraw.Draw(sheet_im)
    for n, (name, layers) in enumerate(cells):
        ox, oy = n * W * z + (W // 2) * z, T * z
        for im, xo, yo in layers:
            big = im.resize((im.width * z, im.height * z), Image.NEAREST)
            sheet_im.alpha_composite(big, (ox + xo * z, oy + yo * z))
        d.rectangle((ox, oy, ox + z - 1, oy + z - 1), fill=(255, 0, 0, 255))
        d.text((n * W * z + 4, H * z - 12), name, fill=(255, 255, 255, 255))
    sheet_im.save(out)


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
