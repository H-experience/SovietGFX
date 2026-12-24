#!/usr/bin/env python3
"""overhang_audit.py [--min N] [--ids A-B,C ...] [--extra] - where do our sprites paint outside OpenGFX's?

OpenTTD only redraws a sprite when its tile is visited for a dirty rectangle and sorts parent sprites by
their bounding boxes; pixels far outside the area the original sprite covered make partial redraws
(a moving train, an animation) paint neighbouring tiles in a different order each frame: flicker.

For every sprite we replace, compares the pixel extent of our sprite (8bpp png and every 32bpp zoom z1/z2/z4
scaled to 1x, any alpha > 0, relative to the sprite origin) with the opaque extent of OpenGFX's sprite for the same id, and prints
the ids whose pixels reach more than N px (default 2) beyond OpenGFX's on any side:
    id  left right top bottom (px beyond OpenGFX's extent; + = ours reaches further)
Climate ids (100000+ / 200000+) are compared with the base id's OpenGFX sprite. --extra also compares
extra-grf sprites (needs sgfxe_extra.nml from `make`).
"""
import glob, json, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import sheet, infra_sprites


def extent_rgba(im, xo, yo, thr=24):
    a = np.asarray(im.convert("RGBA"))[..., 3]
    ys, xs = np.nonzero(a > thr)
    if not len(xs):
        return None
    return (xo + xs.min(), xo + xs.max() + 1, yo + ys.min(), yo + ys.max() + 1)


def extent_8bpp(path, xo, yo):
    im = Image.open(path)
    a = np.asarray(im)
    if im.mode != "P":
        return extent_rgba(im, xo, yo)
    ys, xs = np.nonzero((a != 0) & (a != 255))
    if not len(xs):
        return None
    return (xo + xs.min(), xo + xs.max() + 1, yo + ys.min(), yo + ys.max() + 1)


def union(a, b):
    if a is None:
        return b
    if b is None:
        return a
    return (min(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), max(a[3], b[3]))


def ours(sid):
    m = json.load(open(os.path.join(ROOT, "sprites/soviet/meta/%d.json" % sid)))
    e = None
    p = os.path.join(ROOT, "sprites/soviet/png/%d.png" % sid)
    if "base" in m and os.path.exists(p):
        e = extent_8bpp(p, m["base"][2], m["base"][3])
    for z in (1, 2, 4):                 # every zoom, soft (any alpha) edges included, in 1x pixels
        p = os.path.join(ROOT, "sprites/soviet/z%d/%d.png" % (z, sid))
        if "z%d" % z in m and os.path.exists(p):
            ez = extent_rgba(Image.open(p), m["z%d" % z][2], m["z%d" % z][3], 0)
            if ez:
                e = union(e, (ez[0] // z, -(-ez[1] // z), ez[2] // z, -(-ez[3] // z)))
    return e, m


def ogfx_extent(entry):
    png, x, y, w, h, xo, yo = entry
    spr = sheet.crop(entry)
    return extent_rgba(spr, xo, yo, 0)


def parse_ids(s):
    out = set()
    for part in s.split(","):
        if "-" in part:
            a, b = part.split("-")
            out.update(range(int(a), int(b) + 1))
        elif part:
            out.add(int(part))
    return out


def main():
    a = sys.argv[1:]
    mn, ids, extra = 2, None, False
    while a:
        t = a.pop(0)
        if t == "--min":
            mn = int(a.pop(0))
        elif t == "--ids":
            ids = parse_ids(a.pop(0))
        elif t == "--extra":
            extra = True
    base = infra_sprites.sprites()
    xs = None
    if extra:
        import extra_sprites
        cwd = os.getcwd()
        xs = extra_sprites.extra_sprites()
        os.chdir(cwd)
    rows = []
    for f in sorted(glob.glob(os.path.join(ROOT, "sprites/soviet/meta/*.json"))):
        sid = int(os.path.basename(f)[:-5])
        if ids is not None and sid not in ids:
            continue
        e, m = ours(sid)
        if e is None:
            continue
        ref = None
        if m.get("extra"):
            if not xs:
                continue
            ex = m["extra"] if isinstance(m["extra"][0], list) else [m["extra"]]
            fl, n = ex[0]
            lst = xs.get(fl)
            if not lst or n >= len(lst) or lst[n] is None:
                continue
            fpng, x, y, w, h, xo, yo = lst[n]
            im = Image.open(os.path.join(ROOT, fpng) if not os.path.isabs(fpng) else fpng).crop((x, y, x + w, y + h))
            ref = extent_8bpp_img(im, xo, yo)
        else:
            b = sid % 100000
            if b in base:
                ref = ogfx_extent(base[b])
        if ref is None:
            continue
        d = (ref[0] - e[0], e[1] - ref[1], ref[2] - e[2], e[3] - ref[3])
        if max(d) > mn:
            rows.append((sid, d, e, ref))
    KINDS = [(990, 1004, "foundations"), (1005, 1036, "track"), (1063, 1068, "rail depots"), (1069, 1086, "rail station"),
             (1275, 1290, "signals"), (1301, 1308, "rail fences"), (1313, 1350, "roads"), (1370, 1377, "level crossings"),
             (1406, 1419, "street lights, road depots, road works"), (1420, 1575, "houses"), (1576, 1946, "trees"),
             (2011, 2364, "industries"), (2365, 2404, "tunnels"), (2437, 2580, "bridges"), (2601, 2732, "objects, airports, stops"),
             (2733, 3904, "vehicles"), (3924, 4060, "ground"), (4061, 4069, "water"), (4070, 4089, "ship depots etc."),
             (4090, 4125, "field fences"), (4126, 4296, "fields"), (4297, 4999, "other base"),
             (90000, 90999, "extra: water"), (91000, 91999, "extra: rail/road"), (92000, 92999, "extra: foundations"),
             (93000, 99999, "extra: trams, locks, aqueducts")]
    def kind(sid):
        b = sid % 100000 if sid >= 100000 else sid
        for a, z, k in KINDS:
            if a <= b <= z:
                return ("climate " if sid >= 100000 else "") + k
        return "other"
    rows.sort(key=lambda r: (kind(r[0]), r[0]))
    last = None
    for sid, d, e, ref in rows:
        if kind(sid) != last:
            last = kind(sid)
            print("== " + last)
        print("%6d  L%+4d R%+4d T%+4d B%+4d   ours x%d..%d y%d..%d  ogfx x%d..%d y%d..%d" % ((sid,) + d + e + ref))
    print("%d sprites beyond OpenGFX's extent by more than %d px" % (len(rows), mn), file=sys.stderr)


def extent_8bpp_img(im, xo, yo):
    a = np.asarray(im)
    if im.mode != "P":
        return extent_rgba(im, xo, yo, 0)
    ys, xs = np.nonzero((a != 0) & (a != 255))
    if not len(xs):
        return None
    return (xo + xs.min(), xo + xs.max() + 1, yo + ys.min(), yo + ys.max() + 1)


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
