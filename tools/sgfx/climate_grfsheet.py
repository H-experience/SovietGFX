#!/usr/bin/env python3
"""climate_grfsheet.py OUT.png arctic|tropical FIRST LAST [--z N] - contact sheet of OpenGFX's climate grf
sprites by their position in that grf (simple [x, y, w, h, xo, yo] entries only)."""
import os, sys
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import glob, re
import sheet


def grf_sprites(clim):
    out = {}
    for fn in sorted(glob.glob(os.path.join(sheet.ROOT, "sprites/%s/*.pnml" % clim))):
        for m in re.finditer(r"base_graphics\s+\w+\(\s*(\d+),\s*\"([^\"]+)\"\)\s*\{(.*?)\n?\}", open(fn).read(), re.S):
            first, png, body = int(m.group(1)), m.group(2), m.group(3)
            for i, e in enumerate(sheet.ENTRY.finditer(body)):
                out[first + i] = (png,) + tuple(int(v) for v in e.groups())
    return out


def main():
    a = sys.argv[1:]
    z = int(a[a.index("--z") + 1]) if "--z" in a else 2
    out, clim, first, last = a[0], a[1], int(a[2]), int(a[3])
    s = grf_sprites(clim)
    ids = [i for i in range(first, last + 1) if i in s]
    cw, ch, cols = 80 * z, 80 * z, 10
    im = Image.new("RGBA", (cw * cols, ch * ((len(ids) + cols - 1) // cols)), (90, 110, 90, 255))
    d = ImageDraw.Draw(im)
    for n, i in enumerate(ids):
        spr = sheet.crop(s[i])
        _, x, y, w, h, xo, yo = s[i]
        cx, cy = (n % cols) * cw + cw // 2, (n // cols) * ch + ch // 2 - 10 * z
        im.alpha_composite(spr.resize((w * z, h * z), Image.NEAREST), (cx + xo * z, cy + yo * z))
        d.text(((n % cols) * cw + 2, (n // cols) * ch + ch - 12), str(i), fill=(255, 255, 255, 255))
    im.save(out)
    print(out, len(ids))


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
