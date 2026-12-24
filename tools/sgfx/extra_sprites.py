#!/usr/bin/env python3
"""extra_sprites.py [FILE [SHEET.png]] - the real sprites of the extra grf, numbered as jobs' extra=(FILE, n).

Parses sgfxe_extra.nml (makes it first if there is none) the way
scripts/nmlc_override.py counts: per sprites/extra/<FILE>, real sprites in file order, recolour sprites
not counted. Without FILE: sprite counts per file. With FILE: one line per sprite (n, png, x, y, w, h,
xrel, yrel). With SHEET.png also a contact sheet of them, 4x enlarged, numbered, red dot = origin.
"""
import os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
os.chdir(ROOT)
import nmlc_override as ov                   # its SpriteContainer hook records the parse order
from nml import parser, generic, grfstrings
from nml.actions import real_sprite


def extra_sprites():
    if not (os.path.exists("custom_tags.txt") and os.path.exists("sgfxe_extra.nml")):       # fresh clone: a few seconds
        subprocess.run(["make", "-s", "custom_tags.txt", "sgfxe_extra.nml"], check=True, stdout=subprocess.DEVNULL)
    generic.print_info = lambda *a, **k: None
    grfstrings.read_extra_commands("custom_tags.txt")
    grfstrings.read_lang_files("lang", "english.lng")
    script = open("sgfxe_extra.nml", encoding="utf-8").read()
    result = parser.NMLParser().parse(script, "sgfxe_extra.nml")
    result.register_names()
    result.pre_process()
    out = {}
    for c in ov._containers:
        f = ov._extra_file(c)
        if f is None or (0, 8) not in c.sprite_data:
            continue
        sl, df, dm, pos = c.sprite_data[(0, 8)]
        for s in real_sprite.parse_sprite_list(sl, df, dm, [pos]):
            if not isinstance(s, real_sprite.RealSprite):
                continue
            if s.is_empty:
                out.setdefault(f, []).append(None)
                continue
            s.validate_size()
            out.setdefault(f, []).append((s.file.value, s.xpos.value, s.ypos.value, s.xsize.value, s.ysize.value,
                                          s.xrel.value, s.yrel.value))
    return out


def sheet(sprites, path, z=4):
    from PIL import Image, ImageDraw
    cell_w = max([s[3] for s in sprites if s] + [20]) * z + 16
    cell_h = max([s[4] for s in sprites if s] + [20]) * z + 30
    cols = max(1, min(len(sprites), 2400 // cell_w))
    rows = (len(sprites) + cols - 1) // cols
    im = Image.new("RGB", (cols * cell_w, rows * cell_h), (90, 110, 90))
    d = ImageDraw.Draw(im)
    for n, s in enumerate(sprites):
        cx, cy = (n % cols) * cell_w, (n // cols) * cell_h
        d.text((cx + 4, cy + 2), str(n), fill=(255, 255, 0))
        if not s:
            continue
        f, x, y, w, h, xo, yo = s
        spr = Image.open(f).convert("RGBA").crop((x, y, x + w, y + h)).resize((w * z, h * z), Image.NEAREST)
        ox, oy = cx + 8, cy + 18
        im.paste(spr, (ox, oy), spr)
        px, py = ox - xo * z, oy - yo * z
        d.ellipse((px - 3, py - 3, px + 3, py + 3), fill=(255, 0, 0))
    im.save(path)


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    allx = extra_sprites()
    if len(sys.argv) < 2:
        for f, l in sorted(allx.items()):
            print("%-40s %4d" % (f, len(l)))
    else:
        l = allx[sys.argv[1]]
        for n, s in enumerate(l):
            print(n, *(s or ("empty",)))
        if len(sys.argv) > 2:
            sheet(l, sys.argv[2])
