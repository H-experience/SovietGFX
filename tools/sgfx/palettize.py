#!/usr/bin/env python3
"""palettize.py RENDERDIR [ID ...] | --pnml - turn renders into 8bpp DOS-palette sprites and write the pnml.

Each RENDERDIR/<id>.png (RGBA, SS x game size) is box-downsampled, mapped to the nearest
allowed palette colour, cropped, and saved as sprites/soviet/png/<id>.png. The offsets
follow from the origin convention in render.py. sprites/soviet/soviet.pnml then replaces
those base sprites; it is included after OpenGFX's own lists, so ours win.
"""
import json, os, sys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import jobs

SS, W, H = 4, 160, 320
OUT = os.path.join(ROOT, "sprites", "soviet")
REF = os.path.join(ROOT, "sprites", "png", "houses", "temprtbuilds.png")

PAL = Image.open(REF).getpalette()[:768]
# transparent, placeholders, animated (NML with -p DOS treats 217-244 as animated, OpenTTD 227-254)
NOT_FOR_ART = set(range(0, 10)) | set(range(217, 256))
CC = set(range(0xC6, 0xCE))                                 # company colour (also house recolouring)


def lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def lab(rgb):
    r, g, b = (lin(v) for v in rgb)
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.9505
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.089
    f = lambda t: t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    fx, fy, fz = f(x), f(y), f(z)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


PLAB = [lab(PAL[3 * i:3 * i + 3]) for i in range(256)]


def nearest_factory(allowed):
    cache = {}

    def nearest(rgb):
        key = (rgb[0] >> 2, rgb[1] >> 2, rgb[2] >> 2)
        if key not in cache:
            L = lab(rgb)
            cache[key] = min(allowed, key=lambda i: (PLAB[i][0] - L[0]) ** 2 + (PLAB[i][1] - L[1]) ** 2 + (PLAB[i][2] - L[2]) ** 2)
        return cache[key]
    return nearest


def is_magenta(r, g, b):
    """Company-colour paint is rendered magenta (#ff00ff), which nothing else uses."""
    return r > g * 1.6 + 12 and b > g * 1.6 + 12 and abs(r - b) < 0.35 * max(r, b)


CC_LUM = sorted(CC, key=lambda i: sum(PAL[3 * i:3 * i + 3]))


def cc_by_light(r, g, b):
    """Pick a step of the 8-step company colour ramp from how lit the magenta is."""
    v = max(r, b) / 255.0
    return CC_LUM[min(7, max(0, int(v * 8.5) - 1))]


def magenta_votes(im):
    """For company-colour jobs: per 1x pixel, the brightness of its magenta subpixels if they are
    at least 40% of the opaque ones, else None. Box-averaging alone turns magenta next to light
    paint into lavender, which is not a company colour."""
    im = im.convert("RGBA")
    px, out = im.load(), {}
    for y in range(im.height // SS):
        for x in range(im.width // SS):
            mag, opaque = [], 0
            for dy in range(SS):
                for dx in range(SS):
                    r, g, b, a = px[x * SS + dx, y * SS + dy]
                    if a > 127:
                        opaque += 1
                        if is_magenta(r, g, b):
                            mag.append(max(r, b))
            if mag and len(mag) * 10 >= opaque * 4:
                out[x, y] = sum(mag) // len(mag)
    return out


def downsample(im):
    """Premultiplied box filter from SS x to 1x."""
    im = im.convert("RGBA")
    w, h = im.width // SS, im.height // SS
    px = im.load()
    out = Image.new("RGBA", (w, h))
    o = out.load()
    n = SS * SS
    for y in range(h):
        for x in range(w):
            r = g = b = a = 0
            for dy in range(SS):
                for dx in range(SS):
                    pr, pg, pb, pa = px[x * SS + dx, y * SS + dy]
                    r += pr * pa; g += pg * pa; b += pb * pa; a += pa
            o[x, y] = (r // a, g // a, b // a, a // n) if a else (0, 0, 0, 0)
    return out


def convert(job, renderdir):
    src = Image.open(os.path.join(renderdir, "%s.png" % job["id"]))
    small = downsample(src)
    votes = magenta_votes(src) if job.get("cc") else {}
    allowed = [i for i in range(256) if i not in NOT_FOR_ART and (job.get("cc") or i not in CC)]
    near_all = nearest_factory([i for i in allowed if i not in CC])
    out = Image.new("P", small.size, 0)
    out.putpalette(PAL)
    sp, op = small.load(), out.load()
    for y in range(small.height):
        for x in range(small.width):
            r, g, b, a = sp[x, y]
            if a < job.get("alpha", 110):
                continue
            if (x, y) in votes:
                v = votes[x, y]
                op[x, y] = cc_by_light(v, 0, v)
            else:
                op[x, y] = near_all((r, g, b))
    bbox = out.point(lambda v: 255 if v else 0).getbbox()
    if not bbox:                           # an empty sprite: keep one transparent pixel
        out, bbox = Image.new("P", (1, 1), 0), (W // 2 - 1, H // 2, W // 2, H // 2 + 1)
        out.putpalette(PAL)
        spr = out
    else:
        spr = out.crop(bbox)
    left, top = bbox[0], bbox[1]
    xoff, yoff = left - (W // 2 - 1), top - H // 2
    os.makedirs(os.path.join(OUT, "png"), exist_ok=True)
    spr.save(os.path.join(OUT, "png", "%s.png" % job["id"]), transparency=0)
    return spr.width, spr.height, xoff, yoff


ZOOMS = ((4, "ZOOM_LEVEL_IN_4X"), (2, "ZOOM_LEVEL_IN_2X"), (1, "ZOOM_LEVEL_NORMAL"))
CC_MID = 0xCA          # 32bpp company colour: mask index, brightness carries the shading
CC_REF = 168           # paint brightness that means "this ramp step unchanged" (128 in OpenTTD)


def scaled(im, z):
    """The SS x render at zoom z (z = 4 is the render itself), premultiplied box filter."""
    f = SS // z
    if f == 1:
        return im
    return im.convert("RGBa").resize((im.width // f, im.height // f), Image.BOX).convert("RGBA")


def hires(job, src):
    """32bpp sprites for 4x, 2x and 1x zoom (+ 8bpp company colour masks). Returns {z: (w, h, xoff, yoff, mask?)}."""
    src = src.convert("RGBA")
    mag = Image.new("L", src.size, 0)
    if job.get("cc"):
        sp, mp = src.load(), mag.load()
        for y in range(src.height):
            for x in range(src.width):
                r, g, b, a = sp[x, y]
                if a > 127 and is_magenta(r, g, b):
                    mp[x, y] = 255
    out = {}
    for z, _ in ZOOMS:
        im, m = scaled(src, z), (mag if z == SS else mag.resize((mag.width * z // SS, mag.height * z // SS), Image.BOX))
        px, mp = im.load(), m.load()
        for y in range(im.height):
            for x in range(im.width):
                r, g, b, a = px[x, y]
                if a < 24:
                    px[x, y] = (0, 0, 0, 0)
                elif a > 200:
                    px[x, y] = (r, g, b, 255)
        bbox = im.getchannel("A").getbbox() or (z * (W // 2 - 1), z * H // 2, z * (W // 2 - 1) + 1, z * H // 2 + 1)
        spr = im.crop(bbox)
        base = os.path.join(OUT, "z%d" % z)
        os.makedirs(base, exist_ok=True)
        has_mask = False
        if job.get("cc"):
            mask = Image.new("P", spr.size, 0)
            mask.putpalette(PAL)
            mk, sp2, mm = mask.load(), spr.load(), m.crop(bbox).load()
            for y in range(spr.height):
                for x in range(spr.width):
                    if mm[x, y] >= 102 and sp2[x, y][3]:
                        r, g, b, a = sp2[x, y]
                        v = max(0, min(255, max(r, b) * 128 // CC_REF))
                        sp2[x, y] = (v, v, v, a)
                        mk[x, y] = CC_MID
                        has_mask = True
            if has_mask:
                mask.save(os.path.join(base, "%s_m.png" % job["id"]), transparency=0)
        spr.save(os.path.join(base, "%s.png" % job["id"]))
        out[z] = (spr.width, spr.height, bbox[0] - z * (W // 2 - 1), bbox[1] - z * H // 2, has_mask)
    return out


META = os.path.join(OUT, "meta")      # one file per sprite, so parallel branches merge cleanly


def write_pnml():
    """soviet.pnml from sprites/soviet/meta/*.json (run with --pnml after merging branches)."""
    tests = {str(j["id"]) for j in jobs.JOBS if j.get("test")}
    lines = ["// Generated by tools/sgfx/palettize.py: our sprites, replacing OpenGFX's one by one.", ""]
    ids = sorted((f[:-5] for f in os.listdir(META) if f.endswith(".json")), key=int)
    for sid in ids:
        if sid in tests:
            continue
        m = json.load(open(os.path.join(META, sid + ".json")))
        if int(sid) >= 90000 or m.get("extra"):     # extra-grf sprites: not part of the base grf
            continue
        w, h, xo, yo, flags = m["base"]
        f = ", " + flags if flags else ""
        lines.append('base_graphics sov%s(%s, "sprites/soviet/png/%s.png") { [0, 0, %d, %d, %d, %d%s] }' % (sid, sid, sid, w, h, xo, yo, f))
        for z, zname in ZOOMS:
            info = m.get("z%d" % z)
            if not info:
                continue
            w, h, xo, yo, has_mask = info
            files = '"sprites/soviet/z%d/%s.png"' % (z, sid) + (', "sprites/soviet/z%d/%s_m.png"' % (z, sid) if has_mask else "")
            lines.append('alternative_sprites(sov%s, %s, BIT_DEPTH_32BPP, %s) { [0, 0, %d, %d, %d, %d] }' % (sid, zname, files, w, h, xo, yo))
    open(os.path.join(OUT, "soviet.pnml"), "w").write("\n".join(lines) + "\n")
    print("soviet.pnml:", len(ids), "sprites")


def main():
    os.makedirs(META, exist_ok=True)
    if sys.argv[1] == "--pnml":
        write_pnml()
        return
    renderdir = sys.argv[1]
    only = set(sys.argv[2:])
    for job in jobs.JOBS:
        if only and str(job["id"]) not in only:
            continue
        if os.path.exists(os.path.join(renderdir, "%s.png" % job["id"])):
            m = {"base": list(convert(job, renderdir)) + [job.get("flags", "")]}
            if job.get("extra"):           # ("extra-signals.pnml", n): n-th real sprite of sprites/extra/<file>
                e = job["extra"]               # or a list of such pairs: the same sprite in several places
                m["extra"] = [e[0], int(e[1])] if isinstance(e[0], str) else [[f, int(n)] for f, n in e]
            src = Image.open(os.path.join(renderdir, "%s.png" % job["id"]))
            for z, info in hires(job, src).items():
                m["z%d" % z] = list(info)
            json.dump(m, open(os.path.join(META, "%s.json" % job["id"]), "w"))
            print("sprite", job["id"], m["base"])
    write_pnml()


if __name__ == "__main__":
    main()
