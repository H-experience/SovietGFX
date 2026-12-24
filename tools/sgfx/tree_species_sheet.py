#!/usr/bin/env python3
"""tree_species_sheet.py INDIR OUT.png [--z 1|4] [--cols N] - contact sheet of tree_species_render.py output:
each render (4x supersampled) cropped to its content, shown at 4x (as rendered) or 1x (box-filtered /4),
on a grass-grey background with its name."""
import os, sys
from PIL import Image, ImageDraw


def main():
    a = sys.argv[1:]
    z = int(a[a.index("--z") + 1]) if "--z" in a else 4
    cols = int(a[a.index("--cols") + 1]) if "--cols" in a else 9
    ind, out = a[0], a[1]
    names = sorted(f for f in os.listdir(ind) if f.endswith(".png"))
    tiles = []
    for f in names:
        im = Image.open(os.path.join(ind, f)).convert("RGBA")
        if z == 1:
            im = im.resize((im.width // 4, im.height // 4), Image.BOX)
        bb = im.getbbox()
        tiles.append((f[:-4], im.crop(bb) if bb else im))
    cw = max(t.width for _, t in tiles) + 8
    ch = max(t.height for _, t in tiles) + 20
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGBA", (cw * cols, ch * rows), (92, 98, 78, 255))
    d = ImageDraw.Draw(sheet)
    for i, (n, t) in enumerate(tiles):
        x, y = (i % cols) * cw, (i // cols) * ch
        sheet.alpha_composite(t, (x + (cw - t.width) // 2, y + ch - 14 - t.height))
        d.text((x + 2, y + ch - 12), n, fill=(255, 255, 255, 255))
    sheet.convert("RGB").save(out)


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
