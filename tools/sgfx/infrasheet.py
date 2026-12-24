#!/usr/bin/env python3
"""infrasheet.py OUT.png [--ours] [--z N] [--cols N] [--zoom 1|2|4] ID ... - grid contact sheet.

Like sheet.py but in rows (cols per row), so long runs of road/track sprites stay readable.
--zoom 4 shows our 32bpp 4x sprites (sprites/soviet/z4) where they exist.
"""
import json, os, sys
from PIL import Image, ImageDraw
import sheet, infra_sprites

ROOT = sheet.ROOT


def get(i, s, ours, zoom):
    if ours and zoom > 1:
        meta = os.path.join(ROOT, "sprites/soviet/meta/%d.json" % i)
        if os.path.exists(meta):
            w, h, xo, yo, _ = json.load(open(meta))["z%d" % zoom]
            return Image.open(os.path.join(ROOT, "sprites/soviet/z%d/%d.png" % (zoom, i))).convert("RGBA"), xo, yo
    if i not in s:
        return None
    png, x, y, w, h, xo, yo = s[i]
    im = Image.open(os.path.join(ROOT, png)).convert("RGBA") if png.startswith("sprites/soviet/") else sheet.crop(s[i])
    if zoom > 1:
        im = im.resize((im.width * zoom, im.height * zoom), Image.NEAREST)
    return im, xo * zoom, yo * zoom


def main():
    a = sys.argv[1:]
    out = a.pop(0)
    ours, z, cols, zoom = False, 3, 8, 1
    ids = []
    while a:
        t = a.pop(0)
        if t == "--ours":
            ours = True
        elif t == "--z":
            z = int(a.pop(0))
        elif t == "--cols":
            cols = int(a.pop(0))
        elif t == "--zoom":
            zoom = int(a.pop(0))
        else:
            ids.append(int(t))
    s = infra_sprites.sprites()
    for extra in ("sprites/base/*.pnml",):
        pass
    if ours:
        s.update(sheet.sprites("sprites/soviet/soviet.pnml"))
    cells = [(i,) + get(i, s, ours, zoom) for i in ids if get(i, s, ours, zoom)]
    if zoom > 1:
        z = 1
    CW, TOP, CH = 80 * zoom, 70 * zoom, 120 * zoom
    rows = (len(cells) + cols - 1) // cols
    sheet_im = Image.new("RGBA", (CW * z * cols, CH * z * rows), (90, 110, 90, 255))
    d = ImageDraw.Draw(sheet_im)
    for n, (i, im, xo, yo) in enumerate(cells):
        cx, cy = (n % cols) * CW * z, (n // cols) * CH * z
        ox, oy = cx + CW * z // 2, cy + TOP * z
        big = im.resize((im.width * z, im.height * z), Image.NEAREST)
        sheet_im.alpha_composite(big, (ox + xo * z, oy + yo * z))
        d.rectangle((ox, oy, ox + z - 1, oy + z - 1), fill=(255, 0, 0, 255))
        d.text((cx + 4, cy + 4), str(i), fill=(255, 255, 255, 255))
    sheet_im.save(out)


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
