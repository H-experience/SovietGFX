#!/usr/bin/env python3
"""redraw_scan.py [--strict] [--ogfx] [--all] [ID ...] - house, construction, industry, object and roadside tree sprites wider than the area the game redraws.

When a tile changes (a house reaches its next building stage, an industry tile animates, the HQ grows), OpenTTD calls
MarkTileDirtyByTile (viewport.cpp), which redraws only this box round the tile's north corner, in 1x pixels:
    left -32, right +32, top -200, bottom +48      (MAX_TILE_EXTENT_*; the screen adds one pixel right and bottom)
A pixel outside it stays on the screen until something else redraws that spot. The sprite is drawn at the box
origin (dx, dy) of its tile table, which is 2 * (dy - dx) px across and dx + dy px down from the north corner, so
an offset in the table uses up part of the room. Another 8 px (16 on a steep slope) of height go to the foundation.

Checks every sprite of the tables in all climates (base, 100000+ arctic, 200000+ tropic) at 1x, 2x, 4x and 8bpp and prints
    id  (dx, dy)  L R T B = px outside on each side, in 1x pixels   number of 4x pixels outside
Exit code 1 if one of our sprites reaches outside. --strict: no allowance for walls on the tile's east corner (see
outside()). --ogfx also lists OpenGFX sprites we still use; --all prints every extent.
Offsets come from tile_boxes.json; make it again with: redraw_scan.py --tables OPENTTD_SRC/src
"""
import json, os, re, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
TABLE = os.path.join(HERE, "tile_boxes.json")
LEFT, RIGHT, TOP, BOTTOM = -32, 32, -200, 48
FOUNDATION = 8


def tables(src):
    """{sprite id: sorted [[dx, dy], ...]} from town_land.h, industry_land.h, object_land.h and the trees of road_land.h."""
    const = {}
    for m in re.finditer(r"SpriteID\s+(\w+)\s*=\s*([^;]+);", open(os.path.join(src, "table/sprites.h")).read()):
        try:
            const[m.group(1)] = eval(m.group(2), {"__builtins__": {}}, dict(const))
        except Exception:
            pass
    num = lambda t: eval(re.sub(r"\|.*", "", t), {"__builtins__": {}}, const)
    out = {}
    def put(t, dx, dy, kind):
        sid = num(t)
        if sid:
            e = out.setdefault(sid, {"kind": kind, "at": []})
            if [dx, dy] not in e["at"]:
                e["at"].append([dx, dy])
    for fn, kind in (("town_land.h", "house"), ("industry_land.h", "industry")):
        for m in re.finditer(r"^\s*M\((.*)\)\s*,", open(os.path.join(src, "table", fn)).read(), re.M):
            f = [x.strip() for x in m.group(1).split(",")]
            put(f[0], 0, 0, "ground")
            put(f[2], int(f[4]), int(f[5]), kind)
    t = open(os.path.join(src, "table/object_land.h")).read()
    for m in re.finditer(r"\{\s*(\d+),\s*(\d+),\s*\d+,\s*\d+,\s*\d+,\s*\d+,\s*\{(SPR_\w+)", t):
        put(m.group(3), int(m.group(1)), int(m.group(2)), "object")
    for m in re.finditer(r"TILE_(?:SEQ_LINE\(\d+,\s*|SPRITE_LINE(?:_NOTHING)?\()(SPR_\w+)", t):
        put(m.group(1), 0, 0, "object")
    for m in re.finditer(r"MAKELINE\((0x1212),\s*(\d+),\s*(\d+)\)", open(os.path.join(src, "table/road_land.h")).read()):
        put(m.group(1), int(m.group(2)), int(m.group(3)), "roadside")
    return out


def alpha(path, z):
    im = Image.open(path)
    if z == 0:                                  # 8bpp: index 0 (and white 255) are transparent
        a = np.asarray(im)
        return (a != 0) & (a != 255) if im.mode == "P" else np.asarray(im.convert("RGBA"))[..., 3] > 0
    return np.asarray(im.convert("RGBA"))[..., 3] > 0


def views(sid):
    """(zoom, mask, xoff, yoff) of every file of one of our sprites."""
    m = json.load(open(os.path.join(ROOT, "sprites/soviet/meta/%d.json" % sid)))
    for key, d, z in (("base", "png", 0), ("z1", "z1", 1), ("z2", "z2", 2), ("z4", "z4", 4)):
        p = os.path.join(ROOT, "sprites/soviet/%s/%d.png" % (d, sid))
        if key in m and os.path.exists(p):
            yield z, alpha(p, z), m[key][2], m[key][3]


def outside(mask, xo, yo, z, at, strict=False):
    """((left, right, top, bottom) px outside at 1x, count, extent) for one zoom."""
    z = max(z, 1)
    ys, xs = np.nonzero(mask)
    if not len(xs):
        return (0, 0, 0, 0), 0, None
    dx, dy = at
    X, Y = xs + xo + 2 * (dy - dx) * z, ys + yo + (dx + dy) * z
    # last redrawn column and row: RIGHT * z and BOTTOM * z (the screen adds one pixel). The ground diamond, and any wall
    # that stands on the tile's edge, is one 1x px wide there: that is column 32 at 1x, and up to 3 columns past
    # the edge at 4x, for OpenGFX too. Cutting them would open a gap to the next tile, so they pass unless --strict.
    l, r = LEFT * z, RIGHT * z + 1 if strict else (RIGHT + 1) * z
    t, b = (TOP + FOUNDATION) * z, BOTTOM * z + 1
    bad = (X < l) | (X >= r) | (Y < t) | (Y >= b)
    # soft edge of the diamond's own east tip: ground on ground, not counted
    bad &= ~((X >= r) & (X < (RIGHT + 2) * z) & (np.abs(Y + 0.5 - 15.75 * z) <= ((RIGHT + 2) * z - X) / 2 + 0.75 * z))
    ext = (X.min() / z, (X.max() + 1) / z, Y.min() / z, (Y.max() + 1) / z)
    if not bad.any():
        return (0, 0, 0, 0), 0, ext
    X, Y = X[bad], Y[bad]
    c = lambda v: round(max(0, int(v)) / z, 2)
    return (c(l - X.min()), c(X.max() + 1 - r), c(t - Y.min()), c(Y.max() + 1 - b)), int(bad.sum()), ext


def main():
    a = sys.argv[1:]
    if a and a[0] == "--tables":
        t = tables(a[1])
        with open(TABLE, "w") as f:
            f.write("{\n" + ",\n".join('"%d": %s' % (k, json.dumps(t[k])) for k in sorted(t)) + "\n}\n")
        print(len(t), "sprites ->", TABLE)
        return 0
    every, ogfx, strict = "--all" in a, "--ogfx" in a, "--strict" in a
    ids = {int(x) for x in a if not x.startswith("--")}
    tab = {int(k): v for k, v in json.load(open(TABLE)).items()}
    base = {}
    if ogfx:
        import infra_sprites, sheet
        base = infra_sprites.sprites()
    seen = bad = 0
    for sid in sorted(tab):
        for c in (0, 100000, 200000):
            n = sid + c
            if ids and n not in ids:
                continue
            if os.path.exists(os.path.join(ROOT, "sprites/soviet/meta/%d.json" % n)):
                vs, who = list(views(n)), ""
            elif c == 0 and sid in base:
                e = base[sid]
                vs, who = [(1, np.asarray(sheet.crop(e))[..., 3] > 0, e[5], e[6])], "OpenGFX"
            else:
                continue
            seen += 1
            for at in tab[sid]["at"]:
                side, cnt, ext = [0] * 4, 0, None
                for z, mask, xo, yo in vs:
                    s, k, e = outside(mask, xo, yo, z, at, strict)
                    side = [max(p, q) for p, q in zip(side, s)]
                    cnt, ext = (k if z in (4, 1) and k > cnt else cnt), e or ext
                if any(side) or every:
                    bad += any(side) and not who
                    print("%6d %-8s at %-8s L%-4g R%-4g T%g B%g  %5d px   x %.1f..%.1f  y %.1f..%.1f %s" % (
                        (n, tab[sid]["kind"], "%d,%d" % tuple(at)) + tuple(side) + (cnt,) + (ext or (0, 0, 0, 0)) + (who,)))
    print("%d sprites checked, %d of ours reach outside the redrawn area" % (seen, bad))
    return 1 if bad else 0


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    sys.exit(main())
