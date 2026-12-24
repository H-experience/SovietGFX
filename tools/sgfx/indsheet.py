#!/usr/bin/env python3
"""indsheet.py OUT.png LAYOUT[:STAGE[:FRAME]] [...] [--z 1|2|4] - preview whole industries from our sprites.

LAYOUT is a tile table of OpenTTD's table/build_industry.h without the prefix (coal_mine_0,
power_station_1, ...). Needs qa/ref/build_industry.h and qa/ref/tiles.txt (parse.py output of
table/industry_land.h). Each tile gets its ground sprite, then its building sprite at the
bounding-box origin; tiles are painted back to front. Our 32bpp sprites at zoom z where we have
them, else OpenGFX's (nearest-scaled). Several layouts are drawn side by side.
FRAME overrides the stage index for animated tiles (gfx whose table rows are animation frames).
"""
import json, os, re, sys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import sheet

REF = os.path.join(ROOT, "qa", "ref")
SOV = os.path.join(ROOT, "sprites", "soviet")
_base = sheet.sprites()
_cache = {}


def tiles():
    t = {}
    for line in open(os.path.join(REF, "tiles.txt")):
        p = line.split()
        gfx, st, g, b, dx, dy = (int(v) for v in p[:6])
        t[gfx, st] = (g, b, dx, dy)
    return t


def layouts():
    txt = open(os.path.join(REF, "build_industry.h")).read()
    out = {}
    for m in re.finditer(r"static const IndustryTileLayout _tile_table_(\w+) \{(.*?)\};", txt, re.S):
        out[m.group(1)] = [(int(x), int(y), int(g)) for x, y, g in re.findall(r"\{\{(-?\d+),\s*(-?\d+)\},\s*(\d+)\}", m.group(2))]
    return out


def sprite(sid, z):
    """(RGBA image, xoff, yoff) at zoom z, ours if we have it."""
    key = (sid, z)
    if key in _cache:
        return _cache[key]
    meta = os.path.join(SOV, "meta", "%d.json" % sid)
    r = None
    if os.path.exists(meta):
        m = json.load(open(meta))
        info = m.get("z%d" % z)
        if info:
            im = Image.open(os.path.join(SOV, "z%d" % z, "%d.png" % sid)).convert("RGBA")
            r = (im, info[2], info[3])
    if r is None and sid in _base:
        e = _base[sid]
        im = sheet.crop(e)
        r = (im.resize((im.width * z, im.height * z), Image.NEAREST), e[5] * z, e[6] * z)
    _cache[key] = r
    return r


HQ = {0: (2603, 0, 2604, 0, 2605, 0, 2606), 1: (2607, 0, 2608, 0, 2609, 0, 2610),
      2: (2611, 2612, 2613, 2614, 2615, 2616, 2617), 3: (2618, 2619, 2620, 2621, 2622, 2623, 2624),
      4: (2625, 2626, 2627, 2628, 2629, 2630, 2631)}


def draw(layout, stage, z, frame=None):
    T = tiles()
    if layout.startswith("hq"):          # company HQ of size stage: N (0,0), E (0,1), W (1,0), S (1,1)
        ids = HQ[stage]
        T = {(900, 0): (ids[0], ids[1], 0, 0), (901, 0): (ids[2], ids[3], 0, 0),
             (902, 0): (ids[4], ids[5], 0, 0), (903, 0): (ids[6], 0, 0, 0)}
        lay, stage = [(0, 0, 900), (0, 1, 901), (1, 0, 902), (1, 1, 903)], 0
    else:
        lay = layouts()[layout]
    W, H = 64 * z * 8, 32 * z * 10
    canvas = Image.new("RGBA", (W, H), (70, 90, 60, 255))
    ox, oy = W // 2, 110 * z
    xs = [x for x, y, g in lay]
    ys = [y for x, y, g in lay]
    ox -= (max(ys) - max(xs)) * 16 * z // 2
    items = []
    for (x, y, g) in lay:
        st = stage if frame is None else frame
        if (g, st) not in T:
            continue
        gs, bs, dx, dy = T[g, st]
        sx, sy = ox + (y - x) * 32 * z, oy + (x + y) * 16 * z
        items.append((x + y, x, gs, bs, sx, sy, dx, dy))
    for it in sorted(items):
        s = sprite(it[2], z)
        if s:
            canvas.alpha_composite(s[0], (it[4] + s[1], it[5] + s[2]))
    for it in sorted(items):
        if not it[3]:
            continue
        s = sprite(it[3], z)
        if s:
            dx, dy = it[6], it[7]
            px, py = it[4] + (dy - dx) * 2 * z, it[5] + (dx + dy) * z
            canvas.alpha_composite(s[0], (px + s[1], py + s[2]))
    bg = Image.new("RGBA", canvas.size, (70, 90, 60, 255))
    from PIL import ImageChops
    bbox = ImageChops.difference(canvas, bg).convert("L").point(lambda v: 255 if v else 0).getbbox()
    if bbox:
        canvas = canvas.crop((max(0, bbox[0] - 8), max(0, bbox[1] - 8), min(W, bbox[2] + 8), min(H, bbox[3] + 8)))
    return canvas


def main():
    args = sys.argv[1:]
    z = 1
    if "--z" in args:
        i = args.index("--z")
        z = int(args[i + 1])
        del args[i:i + 2]
    out, specs = args[0], args[1:]
    ims = []
    for s in specs:
        p = s.split(":")
        ims.append(draw(p[0], int(p[1]) if len(p) > 1 else 3, z, int(p[2]) if len(p) > 2 else None))
    W = sum(i.width for i in ims)
    sheet_im = Image.new("RGBA", (W, max(i.height for i in ims)), (70, 90, 60, 255))
    x = 0
    for i in ims:
        sheet_im.paste(i, (x, 0))
        x += i.width
    sheet_im.save(out)


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
