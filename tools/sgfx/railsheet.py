#!/usr/bin/env python3
"""railsheet.py OUT.png [--train] FIRSTID[:N] ... : trains, ships and aircraft, OpenGFX vs ours.

Per vehicle set two rows of 8 directions (N..NW): OpenGFX on top, ours below, 4x enlarged,
red dot = origin. N = 4 for 4-view train sets (directions 4..7 reuse 0..3), default 8.
--train: also draw each set as a 3-vehicle train (spacing 8 units, as OpenTTD places them),
which shows gaps and overlaps between wagons.
The train/aircraft templates of the base pnml files are expanded here (sheet.py only reads
plain entries)."""
import os, re, sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sheet

ROOT = sheet.ROOT
Z = 4


def t_pikka29(x, y, n):
    r = [(x, y, 8, 28, -3, -18), (16 + x, y, 20, 22, -14, -15), (48 + x, y, 29, 18, -16, -14), (96 + x, y, 20, 22, -6, -15)]
    return r + [(a + 128, b, w, h, xo, yo) for a, b, w, h, xo, yo in r] if n == 8 else r


def t_pikka32(x, y, n, z=0, x2=9, x3=32, x4=65, step=88):
    r = [(x, y, 8, 24 + z, -3, -12 - z), (x2 + x, y, 22, 17 + z, -14, -9 - z), (x3 + x, y, 32, 12 + z, -16, -8 - z),
         (x4 + x, y, 22, 17 + z, -6, -9 - z)]
    return r + [(a + step, b, w, h, xo, yo) for a, b, w, h, xo, yo in r] if n == 8 else r


def t_train(x, y, w, h1, ox, oy):
    return [(x, y, 8, 18 + h1[0], -3 + ox[0], -12 + oy[0]), (16 + x, y, 20, 16, -14 + ox[1], -9 + oy[1]),
            (48 + x, y, w, 12, -16 + ox[2], -8 + oy[2]), (96 + x, y, 20, 16, -6 + ox[3], -9 + oy[3])]


def t_air(x, y, kind):
    if kind == "40x18":
        r = [(0, 40, 18, -20, -8), (48, 36, 15, -18, -6), (96, 42, 22, -21, -10), (144, 36, 29, -18, -13),
             (192, 40, 32, -20, -15), (240, 36, 29, -18, -13), (288, 42, 22, -21, -10), (336, 36, 15, -18, -6)]
    else:
        r = [(0, 66, 32, -33, -15), (80, 60, 32, -30, -15), (160, 68, 34, -34, -16), (240, 58, 42, -29, -20),
             (304, 64, 43, -32, -20), (384, 58, 42, -29, -20), (448, 68, 34, -34, -16), (528, 60, 32, -30, -15)]
    return [(x + dx, y, w, h, xo, yo) for dx, w, h, xo, yo in r]


def base_sprites():
    out = sheet.sprites()
    for fn in os.listdir(os.path.join(ROOT, "sprites/base")):
        txt = open(os.path.join(ROOT, "sprites/base", fn)).read()
        for m in re.finditer(r"base_graphics\s+\w+\((\d+),\s*\"([^\"]+)\"\)\s*\{\s*(tmpl_\w+)\(([^)]*)\)", txt):
            first, png, t = int(m.group(1)), m.group(2), m.group(3)
            try:
                a = [int(v) for v in m.group(4).split(",")]
            except ValueError:
                continue
            if t == "tmpl_pikka_8view_88length_29px_plus6height":
                e = t_pikka29(a[0], a[1], 8)
            elif t == "tmpl_pikka_4view_88length_29px_plus6height":
                e = t_pikka29(a[0], a[1], 4)
            elif t == "tmpl_pikka_8view_88length_32px_compact":
                e = t_pikka32(a[0], a[1], 8)
            elif t == "tmpl_pikka_4view_88length_32px_compact":
                e = t_pikka32(a[0], a[1], 4)
            elif t == "tmpl_pikka_4view_88length_32px_high_compact":
                e = t_pikka32(a[0], a[1], 4, a[2])
            elif t == "tmpl_train_4view_88length_29px":
                e = t_train(a[0], a[1], 29, (4,), (0, 0, 0, 0), (0, 0, 0, 0))
            elif t == "tmpl_train_4view_88length_28px":
                e = t_train(a[0], a[1], 28, (0,), (0, 1, 1, 1), (2, 0, 0, 0))
            elif t in ("tmpl_aircraft_40x18", "tmpl_aircraft_66x32"):
                e = t_air(a[0], a[1], t[-5:])
            else:
                continue
            for i, ent in enumerate(e):
                out[first + i] = (png,) + ent
    return out


def load(src, sid, ours):
    if sid not in src:
        return None
    e = src[sid]
    spr = Image.open(os.path.join(ROOT, e[0])).convert("RGBA") if ours else sheet.crop(e)
    return spr, e[5], e[6]


DV = [(-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1)]


def main():
    args = sys.argv[2:]
    train = "--train" in args
    args = [a for a in args if a != "--train"]
    sets = []
    for a in args:
        f, _, n = a.partition(":")
        sets.append((int(f), int(n or 8)))
    base, ours = base_sprites(), sheet.sprites("sprites/soviet/soviet.pnml")
    CW, CH = (96, 64) if train else (64, 48)
    im = Image.new("RGBA", (8 * CW * Z, 2 * len(sets) * CH * Z), (90, 110, 90, 255))
    d = ImageDraw.Draw(im)
    for r, (f, n) in enumerate(sets):
        for k, src in enumerate((base, ours)):
            row = 2 * r + k
            for dd in range(8):
                sid = f + (dd % n)
                got = load(src, sid, k)
                if not got:
                    continue
                spr, xo, yo = got
                ox, oy = (dd * CW + CW // 2), (row * CH + CH // 2 + 4)
                big = spr.resize((spr.width * Z, spr.height * Z), Image.NEAREST)
                pos = [(0, 0)]
                if train:
                    vx, vy = DV[dd]
                    pos = [(-8 * i * (-2 * vx + 2 * vy), -8 * i * (vx + vy)) for i in range(3)]
                    pos.sort(key=lambda p: p[1])
                for px, py in pos:
                    im.alpha_composite(big, ((ox + px + xo) * Z, (oy + py + yo) * Z))
                d.rectangle((ox * Z, oy * Z, ox * Z + Z - 1, oy * Z + Z - 1), fill=(255, 0, 0, 255))
                d.text((dd * CW * Z + 3, row * CH * Z + 3), "%d %s %dx%d" % (sid, "ours" if k else "ogfx", spr.width, spr.height),
                       fill=(255, 255, 255, 255))
    im.save(sys.argv[1])


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
