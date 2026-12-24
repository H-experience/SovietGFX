#!/usr/bin/env python3
"""water_zoomtest.py - offline checks of the explicit zoom-out water levels (water_zoomout.py).

1. rects: for every sprite with out levels, OpenTTD's PadSprites (spritecache.cpp) is simulated on the
   levels as NML stores them (transparent borders cropped unless NOCROP), for the 32bpp levels
   (4x, 2x, 1x, out 2x / 4x / 8x) and the 8bpp levels (1x, out 2x / 4x / 8x) separately, as OpenTTD
   loads one or the other. The padded root's top-left corner must be the same as without the out
   levels (child sprites are placed against it), and every out level must come back exactly as
   UnScaleByZoom of the padded root (the asserts in ResizeSprites).
2. sea tiling: a 9 x 9 field of flat sea tiles (4061) drawn at every out level at their real screen
   positions must cover the inner area exactly once (no gap, no overlap), and the water index there
   must be calm_index of the absolute position (seamless across tiles), 8bpp and 32bpp mask alike.
3. coverage: for every solid sprite (sea, shores, river / lock water) the 8bpp and 32bpp out levels
   cover exactly the out pixels whose top-left 1x pixel the 1x level covers (so they partition the
   screen as the 1x tiles do).
4. pattern: every water pixel of an out level holds calm_index (or foam 222 / 223), of a 4x / 2x / 1x
   level water_index.
5. sprite_zoom_min: the rect check of 1. again for the 32bpp level subsets OpenTTD loads when the
   sprite_zoom_min setting drops the 4x (and 2x) levels.
6. sources: an out-level water pixel has water in its footprint (foam: foam), an out pixel without any
   water in its footprint is not water; sprites without water have no out levels at all (no keys, no
   files), sprites with water have all six.
7. old water: every 4x / 2x / 1x image that holds water is pixel-identical to 9e84a6c6 (the water before
   18d37e36), where that commit has the file.
Exit status 1 on any failure.
"""
import glob, json, os, re, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from water_gen import water_index, calm_index
import water_zoomout as WZ

SOV = WZ.SOV
WDIR = WZ.WDIR
SHIFT = {"z4": 0, "z2": 1, "z1": 2, "b": 2, "o2": 3, "o4": 4, "o8": 5, "p2": 3, "p4": 4, "p8": 5}
fails = []


def fail(msg):
    fails.append(msg)
    if len(fails) <= 60:
        print("FAIL", msg)


def unscale(v, z):
    return (v + (1 << z) - 1) >> z


def cropped(path, rect, nocrop=False):
    """(w, h, xo, yo) of the sprite as NML stores it (crop_sprite: transparent rows / columns off,
    at least 1 x 1 left)."""
    w, h, xo, yo = rect
    if nocrop:
        return rect
    im = Image.open(path)
    a = np.asarray(im.convert("RGBA"))[..., 3] > 0 if im.mode != "P" else np.asarray(im) > 0
    assert a.shape == (h, w), (path, a.shape, rect)
    rows, cols = np.nonzero(a.any(1))[0], np.nonzero(a.any(0))[0]
    if not len(rows):
        return (1, 1, xo + w - 1, yo + h - 1)
    return (int(cols[-1] - cols[0] + 1), int(rows[-1] - rows[0] + 1), xo + int(cols[0]), yo + int(rows[0]))


def pad(levels):
    """PadSprites: levels {zoom shift: (w, h, xo, yo)} -> (min_x, min_y, max_w, max_h) in 4x units."""
    mx = min(v[2] << z for z, v in levels.items())
    my = min(v[3] << z for z, v in levels.items())
    MW = max((v[0] + v[2] - unscale(mx, z)) << z for z, v in levels.items())
    MH = max((v[1] + v[3] - unscale(my, z)) << z for z, v in levels.items())
    return mx, my, MW, MH


def check_rects(label, files):
    """files: {key: (path, rect, nocrop)} with key in SHIFT."""
    for depth, keys in (("32bpp", ("z4", "z2", "z1", "o2", "o4", "o8")), ("8bpp", ("b", "p2", "p4", "p8")),
                        ("32bpp zoom_min 2x", ("z2", "z1", "o2", "o4", "o8")), ("32bpp zoom_min 1x", ("z1", "o2", "o4", "o8"))):
        lv = {SHIFT[k]: cropped(*files[k]) for k in keys if k in files}
        base = {z: v for z, v in lv.items() if z <= 2}
        outs = {z: v for z, v in lv.items() if z > 2}
        if not outs:
            fail("%s %s: no out levels" % (label, depth))
            continue
        mx0, my0, _, _ = pad(base)
        mx, my, MW, MH = pad(lv)
        if (mx, my) != (mx0, my0):
            fail("%s %s: out levels move the top-left corner (%d, %d) -> (%d, %d)" % (label, depth, mx0, my0, mx, my))
        for z, v in lv.items():
            # after padding, level z must be UnScaleByZoom(root) (ResizeSprites' asserts)
            pl = max(0, v[2] - unscale(mx, z))
            pt = max(0, v[3] - unscale(my, z))
            pr = max(0, unscale(MW, z) - v[0] - pl)
            pb = max(0, unscale(MH, z) - v[1] - pt)
            w, h, xo, yo = v[0] + pl + pr, v[1] + pt + pb, v[2] - pl, v[3] - pt
            # the root itself (shift 0 if present, else ResizeSpriteIn of the first level)
            if (w, h, xo, yo) != (unscale(MW, z), unscale(MH, z), unscale(mx, z), unscale(my, z)):
                fail("%s %s: level %d is %s after padding, root wants %s" % (label, depth, z, (w, h, xo, yo),
                     (unscale(MW, z), unscale(MH, z), unscale(mx, z), unscale(my, z))))


def sprites():
    """(label, dir, name, info, nocrop8) of every sprite with out levels."""
    out = []
    for f in sorted(glob.glob(os.path.join(SOV, "meta", "*.json"))):
        m = json.load(open(f))
        if "o2" in m:
            sid = os.path.basename(f)[:-5]
            out.append((sid, SOV, sid, m, "NOCROP" in (m["base"][4] or "")))
    seen = set()
    for sf in ("sets.json", "climate_sets.json"):
        p = os.path.join(WDIR, sf)
        if not os.path.exists(p):
            continue
        for key, lst in json.load(open(p)).items():
            for name, base8, zi in lst:
                if name in seen or "o2" not in zi:
                    continue
                seen.add(name)
                info = {"base": base8 + [""]}
                for k, v in zi.items():
                    info[k if k[0] in "op" else "z" + k] = v
                out.append((name, WDIR, name, info, key == "landrocks"))
    return out


def files_of(d, name, info, nocrop8):
    fl = {"b": (os.path.join(d, "png", name + ".png"), info["base"][:4], nocrop8)}
    for z in (4, 2, 1):
        fl["z%d" % z] = (os.path.join(d, "z%d" % z, name + ".png"), info["z%d" % z][:4], False)
    for f in (2, 4, 8):
        if "o%d" % f in info:
            fl["o%d" % f] = (os.path.join(d, "o%d" % f, name + ".png"), info["o%d" % f][:4], False)
            fl["p%d" % f] = (os.path.join(d, "o%d" % f, name + "_p.png"), info["p%d" % f][:4], False)
    return fl


def check_pattern(label, d, name, info):
    def chk(path, pattern, z, xo, yo, what):
        if not os.path.exists(path):
            return
        a = np.asarray(Image.open(path)).astype(np.int64)
        wat = (a >= 217) & (a <= 221)
        if not wat.any():
            return
        want = pattern(a.shape[0], a.shape[1], xo, yo, z)
        bad = int((wat & (a != want)).sum())
        if bad:
            fail("%s %s: %d water pixels off the pattern" % (label, what, bad))
    b = info["base"]
    chk(os.path.join(d, "png", name + ".png"), water_index, 1, b[2], b[3], "8bpp 1x")
    for z in (4, 2, 1):
        v = info["z%d" % z]
        chk(os.path.join(d, "z%d" % z, name + "_m.png"), water_index, z, v[2], v[3], "mask %dx" % z)
    for f in (2, 4, 8):
        v, p = info["o%d" % f], info["p%d" % f]
        chk(os.path.join(d, "o%d" % f, name + "_m.png"), calm_index, f, v[2], v[3], "mask out %dx" % f)
        chk(os.path.join(d, "o%d" % f, name + "_p.png"), calm_index, f, p[2], p[3], "8bpp out %dx" % f)


def check_coverage(label, d, name, info):
    a1 = np.asarray(Image.open(os.path.join(d, "z1", name + ".png")).convert("RGBA"))[..., 3]
    if not np.isin(a1, (0, 255)).all():
        return False
    a4 = np.asarray(Image.open(os.path.join(d, "z4", name + ".png")).convert("RGBA"))[..., 3]
    if not np.isin(a4, (0, 255)).all():
        return False
    p1 = np.asarray(Image.open(os.path.join(d, "png", name + ".png")))
    X1, Y1 = info["z1"][2], info["z1"][3]
    XP, YP = info["base"][2], info["base"][3]
    for f in (2, 4, 8):
        for key, img, ref, rx, ry in (("o%d" % f, name + ".png", a1 == 255, X1, Y1), ("p%d" % f, name + "_p.png", p1 > 0, XP, YP)):
            w, h, xo, yo = info[key][:4]
            im = Image.open(os.path.join(d, "o%d" % f, img))
            got = (np.asarray(im.convert("RGBA"))[..., 3] > 0) if im.mode != "P" else (np.asarray(im) > 0)
            jj, ii = np.mgrid[0:h, 0:w]
            x, y = f * (ii + xo) - rx, f * (jj + yo) - ry
            ok = (x >= 0) & (y >= 0) & (x < ref.shape[1]) & (y < ref.shape[0])
            want = np.zeros((h, w), bool)
            want[ok] = ref[y[ok], x[ok]]
            # outside the out level's rect the reference must be empty too
            n_ref = sum(1 for yy in range(0, ref.shape[0]) for xx in range(0, ref.shape[1])
                        if ref[yy, xx] and (xx + rx) % f == 0 and (yy + ry) % f == 0)
            if (got != want).any() or int(want.sum()) != n_ref:
                fail("%s %s: coverage differs from the 1x top-left samples (%d px, %d outside)" % (
                    label, key, int((got != want).sum()), n_ref - int(want.sum())))
    return True


def check_sources(label, d, name, info):
    """6.: out-level water only where the footprint has water (foam only where it has foam), and the
    other way round no water where the footprint has none."""
    def load(path):
        return np.asarray(Image.open(path)).astype(np.int64) if os.path.exists(path) else None
    W8 = lambda a: (a >= 217) & (a <= 223)
    F8 = lambda a: (a >= 222) & (a <= 223)
    srcs = []
    m4 = load(os.path.join(d, "z4", name + "_m.png"))
    if m4 is not None:
        srcs.append(("o", m4, info["z4"][2], info["z4"][3], 4))
    p1 = load(os.path.join(d, "png", name + ".png"))
    srcs.append(("p", p1, info["base"][2], info["base"][3], 1))
    for kind, src, sx, sy, k in srcs:
        for f in (2, 4, 8):
            v = info["%s%d" % (kind, f)]
            img = load(os.path.join(d, "o%d" % f, name + ("_m.png" if kind == "o" else "_p.png")))
            if img is None:
                if kind == "o" and v[4]:
                    fail("%s o%d: mask missing" % (label, f))
                continue
            s_ = f * k                       # out pixel size in source pixels
            h, w = img.shape
            for (yy, xx) in zip(*np.nonzero(img >= 0)):
                X0, Y0 = (xx + v[2]) * s_ - sx, (yy + v[3]) * s_ - sy
                fp = src[max(0, Y0):max(0, Y0 + s_), max(0, X0):max(0, X0 + s_)]
                wat, foam = W8(img[yy, xx]), F8(img[yy, xx])
                if wat and not W8(fp).any():
                    fail("%s %s%d: water at (%d, %d) without water in its footprint" % (label, kind, f, xx, yy))
                if foam and not F8(fp).any():
                    fail("%s %s%d: foam at (%d, %d) without foam in its footprint" % (label, kind, f, xx, yy))
                if not wat and img[yy, xx] and fp.size and W8(fp).all():
                    fail("%s %s%d: (%d, %d) is not water but its footprint is all water" % (label, kind, f, xx, yy))


def check_no_water_no_levels():
    """6.: no out levels (keys or files) on sprites without water, all six on those with it."""
    n = 0
    for f in sorted(glob.glob(os.path.join(SOV, "meta", "*.json"))):
        sid = os.path.basename(f)[:-5]
        if not os.path.exists(os.path.join(SOV, "png", sid + ".png")):
            continue
        m = json.load(open(f))
        keys = [k for k in ("o2", "o4", "o8", "p2", "p4", "p8") if k in m]
        if WZ.has_water(SOV, sid):
            if len(keys) != 6:
                fail("%s: water but out levels %s" % (sid, keys))
        elif keys:
            fail("%s: no water but out levels %s" % (sid, keys))
        n += 1
    for sf in ("sets.json", "climate_sets.json"):
        for key, lst in json.load(open(os.path.join(WDIR, sf))).items():
            for name, _, zi in lst:
                keys = [k for k in ("o2", "o4", "o8", "p2", "p4", "p8") if k in zi]
                if WZ.has_water(WDIR, name) != (len(keys) == 6) or keys not in ([], ["o2", "o4", "o8", "p2", "p4", "p8"]):
                    fail("%s %s: water %s, out levels %s" % (sf, name, WZ.has_water(WDIR, name), keys))
                n += 1
    files = 0
    for base in (SOV, WDIR):
        for f in (2, 4, 8):
            for fn in glob.glob(os.path.join(base, "o%d" % f, "*.png")):
                name = os.path.basename(fn)[:-4]
                for suf in ("_m", "_p"):
                    if name.endswith(suf):
                        name = name[:-2]
                files += 1
                if not WZ.has_water(base, name):
                    fail("stale out-level file %s" % fn)
    print("water / out-level consistency: %d sprites, %d out-level files" % (n, files))


def check_old_water():
    """7.: the 4x / 2x / 1x water images are those of 9e84a6c6."""
    import io, subprocess
    n = same = 0
    for pat in ("png/*.png", "z[124]/*_m.png", "water/png/*.png", "water/z[124]/*_m.png"):
        for fn in sorted(glob.glob(os.path.join(SOV, pat))):
            a = np.asarray(Image.open(fn))
            if Image.open(fn).mode != "P" or not ((a >= 217) & (a <= 223)).any():
                continue
            rel = os.path.relpath(fn, ROOT)
            r = subprocess.run(["git", "-C", ROOT, "show", "9e84a6c6:" + rel], capture_output=True)
            if r.returncode:
                continue
            n += 1
            b = np.asarray(Image.open(io.BytesIO(r.stdout)))
            if a.shape == b.shape and (a == b).all():
                same += 1
            else:
                fail("%s differs from 9e84a6c6" % rel)
    print("old water: %d of %d 4x / 2x / 1x water images identical to 9e84a6c6" % (same, n))


def check_sea_tiling():
    m = json.load(open(os.path.join(SOV, "meta", "4061.json")))
    N = 9
    for f in (2, 4, 8):
        for key, img in (("o%d" % f, "4061_m.png"), ("p%d" % f, "4061_p.png")):
            w, h, xo, yo = m[key][:4]
            spr = np.asarray(Image.open(os.path.join(SOV, "o%d" % f, img))).astype(np.int64)
            if key[0] == "o":       # coverage from the 32bpp image, index from the mask
                cov = np.asarray(Image.open(os.path.join(SOV, "o%d" % f, "4061.png")).convert("RGBA"))[..., 3] > 0
            else:
                cov = spr > 0
            Wd, Hd = (64 * N) // f + 2 * w, (32 * N) // f + 2 * h
            ox, oy = Wd // 2, h          # screen position of the top tile's origin, in out pixels
            cnt = np.zeros((Hd, Wd), int)
            idx = np.zeros((Hd, Wd), np.int64)
            for tx in range(N):
                for ty in range(N):
                    sx, sy = 32 * (ty - tx), 16 * (tx + ty)
                    assert sx % f == 0 and sy % f == 0
                    X, Y = ox + sx // f + xo, oy + sy // f + yo
                    cnt[Y:Y + h, X:X + w] += cov
                    idx[Y:Y + h, X:X + w] = np.where(cov, spr, idx[Y:Y + h, X:X + w])
            # inner diamond: tiles 1..N-2 in both directions -> test the pixels inside their union
            inner = np.zeros_like(cnt, bool)
            for tx in range(1, N - 1):
                for ty in range(1, N - 1):
                    sx, sy = 32 * (ty - tx), 16 * (tx + ty)
                    X, Y = ox + sx // f + xo, oy + sy // f + yo
                    inner[Y:Y + h, X:X + w] |= cov
            if (cnt[inner] != 1).any():
                fail("sea tiling %s: %d gaps / overlaps" % (key, int((cnt[inner] != 1).sum())))
            jj, ii = np.mgrid[0:Hd, 0:Wd]
            want = calm_index(Hd, Wd, -ox, -oy, f)
            if (idx[inner] != want[inner]).any():
                fail("sea tiling %s: %d pixels break the calm pattern" % (key, int((idx[inner] != want[inner]).sum())))
            print("sea tiling out %dx %s: %d px inside, coverage %s, pattern %s" % (
                f, "32bpp" if key[0] == "o" else "8bpp", int(inner.sum()),
                "exact" if (cnt[inner] == 1).all() else "BROKEN", "seamless" if (idx[inner] == want[inner]).all() else "BROKEN"))


def main():
    sp = sprites()
    print(len(sp), "sprites with out levels")
    solid = 0
    for label, d, name, info, nocrop8 in sp:
        check_rects(label, files_of(d, name, info, nocrop8))
        check_pattern(label, d, name, info)
        solid += check_coverage(label, d, name, info)
        check_sources(label, d, name, info)
    print(solid, "solid sprites checked for coverage")
    check_no_water_no_levels()
    check_old_water()
    check_sea_tiling()
    print("FAILED: %d" % len(fails) if fails else "all checks passed")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
