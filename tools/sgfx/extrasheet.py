#!/usr/bin/env python3
"""extrasheet.py OUT.png ID... - extra-grf jobs side by side: OpenGFX's sprite, ours at 1x (8bpp), both 4x
enlarged, and our 32bpp 4x sprite; red dot = origin. Run from the repo root with .venv/bin/python."""
import json, os, sys
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import extra_sprites

Z = 4


def main():
    out, ids = sys.argv[1], sys.argv[2:]
    allx = extra_sprites.extra_sprites()
    cells = []
    for sid in ids:
        m = json.load(open("sprites/soviet/meta/%s.json" % sid))
        e = m["extra"]
        f, n = (e if isinstance(e[0], str) else e[0])
        og = allx[f][n]
        imgs = []
        if og:
            fn, x, y, w, h, xo, yo = og
            imgs.append((Image.open(fn).convert("RGBA").crop((x, y, x + w, y + h)).resize((w * Z, h * Z), Image.NEAREST), xo * Z, yo * Z))
        w, h, xo, yo, _ = m["base"]
        imgs.append((Image.open("sprites/soviet/png/%s.png" % sid).convert("RGBA").resize((w * Z, h * Z), Image.NEAREST), xo * Z, yo * Z))
        w, h, xo, yo, _ = m["z4"]
        imgs.append((Image.open("sprites/soviet/z4/%s.png" % sid).convert("RGBA"), xo, yo))
        cells.append((sid, f, n, imgs))
    # common frame per cell: bounding box of all images around the origin
    minx = min(min(xo for _, xo, _ in c[3]) for c in cells); maxx = max(max(xo + im.width for im, xo, _ in c[3]) for c in cells)
    miny = min(min(yo for _, _, yo in c[3]) for c in cells); maxy = max(max(yo + im.height for im, _, yo in c[3]) for c in cells)
    cw, ch = maxx - minx + 10, maxy - miny + 24
    cols = 3
    sheet = Image.new("RGB", (cw * cols * len(cells[0][3]) // 3 * 3 if False else cw * 3 * min(len(cells), 2), ch * ((len(cells) + 1) // 2)), (96, 112, 96))
    d = ImageDraw.Draw(sheet)
    for k, (sid, f, n, imgs) in enumerate(cells):
        bx, by = (k % 2) * 3 * cw, (k // 2) * ch
        d.text((bx + 4, by + 2), "%s %s %d" % (sid, f[6:-5], n), fill=(255, 255, 0))
        for j, (im, xo, yo) in enumerate(imgs[-3:] if len(imgs) == 3 else [None] + imgs):
            if im is None:
                continue
            ox, oy = bx + j * cw - minx + 5, by + 18 - miny
            sheet.paste(im, (ox + xo, oy + yo), im)
            d.ellipse((ox - 2, oy - 2, ox + 2, oy + 2), fill=(255, 0, 0))
    sheet.save(out)


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
