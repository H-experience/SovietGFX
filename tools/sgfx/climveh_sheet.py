#!/usr/bin/env python3
"""climveh_sheet.py OUT.png road|wagons|engines|FIRST[:N] ... [--train] [--z4]

Sheets for the sub-arctic / sub-tropical vehicles (climate_jobs_vehicles.py): OpenGFX's sprite above
ours, 8 directions, red dot = origin. road sets use vehsheet.py, rail sets railsheet.py (plus the
tmpl_train_8view_88length_29px engine template it does not read). --z4: our 4x sprites next to
each other instead (no OpenGFX), for judging detail.
"""
import os, re, sys
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sheet, railsheet, vehsheet, climate_jobs_vehicles as C

_base = railsheet.base_sprites


def base_sprites():
    out = _base()
    fn = os.path.join(sheet.ROOT, "sprites/base/base-3017-rail-vehicles-arctic.pnml")
    for m in re.finditer(r"base_graphics\s+\w+\((\d+),\s*\"([^\"]+)\"\)\s*\{\s*(tmpl_\w+)\(([^)]*)\)", open(fn).read()):
        first, png, t = int(m.group(1)), m.group(2), m.group(3)
        a = [int(v) for v in m.group(4).split(",")]
        if t == "tmpl_train_8view_88length_29px":
            e = railsheet.t_train(a[0], a[1], 29, (4,), (0, 0, 0, 0), (0, 0, 0, 0))
            e += railsheet.t_train(a[0] + 128, a[1], 29, (4,), (0, 0, 0, 0), (0, 0, 0, 0))
        elif t == "tmpl_train_4view_88length_29px":
            e = railsheet.t_train(a[0], a[1], 29, (4,), (0, 0, 0, 0), (0, 0, 0, 0))
        else:
            continue
        for i, ent in enumerate(e):
            out[first + i] = (png,) + ent
    return out


railsheet.base_sprites = base_sprites


def z4sheet(out, ids, cols=8):
    ims = [Image.open(os.path.join(sheet.ROOT, "sprites/soviet/z4/%d.png" % i)).convert("RGBA") for i in ids]
    cw = max(i.width for i in ims) + 8
    ch = max(i.height for i in ims) + 8
    rows = (len(ims) + cols - 1) // cols
    im = Image.new("RGBA", (cols * cw, rows * ch), (96, 104, 92, 255))
    for k, s in enumerate(ims):
        im.alpha_composite(s, ((k % cols) * cw + (cw - s.width) // 2, (k // cols) * ch + (ch - s.height) // 2))
    im.save(out)


def main():
    out, args = sys.argv[1], sys.argv[2:]
    train = "--train" in args
    z4 = "--z4" in args
    args = [a for a in args if not a.startswith("--")]
    road, rail = [], []
    for a in args:
        if a == "road":
            road += [r[0] for r in C.ROAD]
        elif a == "wagons":
            rail += ["%d:4" % w[0] for w in C.WAGONS]
        elif a == "engines":
            rail += ["%d:%d" % (e[0], e[2]) for e in C.ENGINES]
        elif int(a.split(":")[0]) >= 3092:
            road.append(int(a))
        else:
            rail.append(a)
    if z4:
        ids = [f + d for f in road for d in range(8)]
        for r in rail:
            f, _, n = r.partition(":")
            ids += [int(f) + d for d in range(int(n or 8))]
        z4sheet(out, ids)
        return
    if road:
        sys.argv = [sys.argv[0], out if not rail else out.replace(".png", "-road.png")] + [str(r) for r in road]
        vehsheet.main()
    if rail:
        sys.argv = [sys.argv[0], out if not road else out.replace(".png", "-rail.png")] + rail + (["--train"] if train else [])
        railsheet.main()


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
