#!/usr/bin/env python3
"""sheet.py OUT.png ID [ID ...] - enlarged contact sheet of base sprites as the pnml files define them.

Only simple entries ([x, y, w, h, xoff, yoff]) are read. Each sprite is drawn on a grey cell
with a red dot at its origin, so offsets can be compared by eye.
Also usable as a module: sprites() returns {id: (png, x, y, w, h, xoff, yoff)}.
"""
import glob, os, re, sys
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ENTRY = re.compile(r"\[\s*(-?\d+)\s*,\s*(-?\d+)\s*,\s*(-?\d+)\s*,\s*(-?\d+)\s*,\s*(-?\d+)\s*,\s*(-?\d+)")


def sprites(pattern="sprites/base/*.pnml"):
    out = {}
    for fn in sorted(glob.glob(os.path.join(ROOT, pattern))):
        for m in re.finditer(r"base_graphics\s+\w+\((\d+),\s*\"([^\"]+)\"\)\s*\{(.*?)\n?\}", open(fn).read(), re.S):
            first, png, body = int(m.group(1)), m.group(2), m.group(3)
            for i, e in enumerate(ENTRY.finditer(body)):
                out[first + i] = (png,) + tuple(int(v) for v in e.groups())
    return out


def crop(entry):
    png, x, y, w, h, xo, yo = entry
    im = Image.open(os.path.join(ROOT, png)).convert("RGBA")
    pal = Image.open(os.path.join(ROOT, png))
    spr = im.crop((x, y, x + w, y + h))
    idx = pal.crop((x, y, x + w, y + h))
    if idx.mode == "P":
        mask = Image.new("L", spr.size)
        mask.putdata([0 if v in (0, 255) else 255 for v in idx.getdata()])
        spr.putalpha(mask)
    return spr


def main():
    ours = "--ours" in sys.argv
    args = [a for a in sys.argv[1:] if a != "--ours"]
    out, ids = args[0], [int(a) for a in args[1:]]
    s, z, cells = sprites(), 4, []
    if ours:
        s.update(sprites("sprites/soviet/soviet.pnml"))
    for i in ids:
        if i not in s:
            print("no simple entry for", i); continue
        png, x, y, w, h, xo, yo = s[i]
        if png.startswith("sprites/soviet/"):
            im = Image.open(os.path.join(ROOT, png)).convert("RGBA")
        else:
            im = crop(s[i])
        cells.append((i, im, xo, yo))
    if not cells:
        return
    W = max(max(-c[2], c[1].width + c[2]) for c in cells) * 2 + 8
    T = max(-c[3] for c in cells) + 4
    H = T + max(c[1].height + c[3] for c in cells) + 14
    sheet = Image.new("RGBA", (W * z * len(cells), H * z), (90, 110, 90, 255))
    d = ImageDraw.Draw(sheet)
    for n, (i, im, xo, yo) in enumerate(cells):
        ox, oy = n * W * z + (W // 2) * z, T * z
        big = im.resize((im.width * z, im.height * z), Image.NEAREST)
        sheet.alpha_composite(big, (ox + xo * z, oy + yo * z))
        d.rectangle((ox, oy, ox + z - 1, oy + z - 1), fill=(255, 0, 0, 255))
        d.text((n * W * z + 4, H * z - 12), str(i), fill=(255, 255, 255, 255))
    sheet.save(out)


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
