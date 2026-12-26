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
import jobs, veh_shadow

SS = 4
# The canvas is jobs.canvas(job) (160 x 320, town buildings 160 x 480); convert() and hires() read it from
# the render itself, so the origin is always pixel edge (W/2, H/2) of whatever canvas the job was rendered on.
W, H = jobs.CANVAS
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


PCHROMA = [(p[1] ** 2 + p[2] ** 2) ** 0.5 for p in PLAB]
# chroma_penalty (CHROMA_PENALTY x the chroma above the wanted colour's, squared) is off: a global penalty
# greyed out the 8bpp town sprites (review: ochre, pink and terracotta lost, sub-tropic worst). The 8bpp
# sprites the game shows are re-made at build time from the 32bpp 1x sprite by tools/sgfx/finish.py
# (OKLab, light ordered dither, measured per group and climate with depth_table.py); these png/ files are
# what sheets show and what finish falls back on.
CHROMA_PENALTY = 0.0


def nearest_factory(allowed, chroma_penalty=CHROMA_PENALTY):
    cache = {}

    def nearest(rgb):
        key = (rgb[0] >> 2, rgb[1] >> 2, rgb[2] >> 2)
        if key not in cache:
            L = lab(rgb)
            cs = (L[1] ** 2 + L[2] ** 2) ** 0.5
            cache[key] = min(allowed, key=lambda i: (PLAB[i][0] - L[0]) ** 2 + (PLAB[i][1] - L[1]) ** 2 + (PLAB[i][2] - L[2]) ** 2
                             + chroma_penalty * max(0.0, PCHROMA[i] - cs) ** 2)
        return cache[key]
    return nearest


def is_magenta(r, g, b):
    """Company-colour paint is rendered magenta (#ff00ff), which nothing else uses."""
    return r > g * 1.6 + 12 and b > g * 1.6 + 12 and abs(r - b) < 0.35 * max(r, b)


CC_LUM = sorted(CC, key=lambda i: sum(PAL[3 * i:3 * i + 3]))


# Painted bridge steel (jobs with paint=True), rendered magenta like company colour: OpenTTD recolours the ramp
# 0x46-0x4F by bridge type (PALETTE_TO_STRUCT_*, sprites/base/base-0775-recolor.pnml)
PAINT_RAMP, PAINT_MID = range(0x46, 0x50), 0x4A
PAINT_REF = 235        # as CC_REF, but darker: old paint, not a fresh coat


def paint_by_light(v):
    """The ramp step whose own red is the one that brightness v gives the middle step in 32bpp."""
    v = v * 128 // PAINT_REF
    return min(PAINT_RAMP, key=lambda i: abs(PAL[3 * i] - v))


def clean_paint(im):
    """The render's anti-aliased pixels between painted steel and something else are lavender: make each one either
    paint (at least half of it is) or what is beside it (the green channel, which the paint does not have)."""
    import numpy as np
    a = np.asarray(im.convert("RGBA")).copy()
    r, g, b = (a[..., i].astype(int) for i in range(3))
    m = (r + b) // 2
    tint = (a[..., 3] > 0) & (r - g > 6) & (b - g > 6) & (abs(r - b) < 0.35 * np.maximum(r, b))
    paint = tint & (g < 0.5 * m)
    a[..., 1][paint] = 0
    for i in (0, 2):
        a[..., i][paint] = np.maximum(m, 14)[paint]
        a[..., i][tint & ~paint] = g[tint & ~paint]
    return Image.fromarray(a, "RGBA")


def render_of(job, renderdir):
    im = Image.open(os.path.join(renderdir, "%s.png" % job["id"]))
    if job.get("steady"):
        im = steady(im, os.path.join(renderdir, "%s.png" % job["steady"]))
    return trim_tile(job["id"], clean_paint(im) if job.get("paint") else im)


def steady(im, first, tol=12):
    """An animation's frame (steady=ID of its first frame): what stands still becomes exactly the first frame's pixels. The turning part
    changes the light on the rest by a shade or two, and in 8bpp a wall then jumps between two palette colours."""
    import numpy as np
    if not os.path.exists(first):
        print("WARNING: no render of the first frame, %s: this frame may shimmer" % first)
        return im
    a, b = (np.asarray(i.convert("RGBA")).astype(int) for i in (im, Image.open(first)))
    same = (np.abs(a - b).max(-1) <= tol) & (a[..., 3] == b[..., 3])
    return Image.fromarray(np.where(same[..., None], b, a).astype("uint8"), "RGBA")


_boxes = {}
EDGE_CUT = {2663: (-1, 33), 2664: (-32, 1)}     # airport fences along y / x: the 1x columns of their tile's edge
for _i in range(4090, 4126):                    # field hedges and fences: exactly the half tile the game redraws (terrain_fences.SIDE)
    for _c in (0, 100000, 200000):
        EDGE_CUT[_c + _i] = (0, 32) if _i % 2 else (-32, 0)
SLABS = {2634, 2635, *range(2645, 2650), *range(94000, 94006)}      # airport concrete: exactly the outline of the grass tile


def trim_tile(sid, im):
    """Houses, industries and objects: drop the soft edge that spills over the tile's own 64 px columns, where the game
    does not redraw when the tile changes (redraw_scan.py). This is for fractions of a pixel; whatever sticks out
    further is moved in the model (treeplace.keep_in_tile, bld.crane back=), so more than a pixel gets a warning."""
    if not _boxes:
        _boxes.update(json.load(open(os.path.join(HERE, "tile_boxes.json"))))
    if int(sid) in EDGE_CUT:
        o, (l, r) = im.width // 2 - SS, EDGE_CUT[int(sid)]
        out = Image.new("RGBA", im.size, (0, 0, 0, 0))
        out.paste(im.convert("RGBA").crop((o + l * SS, 0, o + r * SS, im.height)), (o + l * SS, 0))
        return out
    e = _boxes.get(str(int(sid) % 100000)) if int(sid) < 300000 else None
    if not e:
        return im
    at = [2 * (dy - dx) for dx, dy in e["at"]]
    o = im.width // 2 - SS                                     # the sprite origin (convert(): W // 2 - 1)
    l, r = o + (-32 - min(at)) * SS, o + (33 - max(at)) * SS
    box = im.convert("RGBA").getchannel("A").getbbox()
    if not box or (box[0] >= l and box[2] <= r):
        return im
    if max(l - box[0], box[2] - r) > SS:
        print("WARNING: sprite %s leaves the redrawn area by %.2f px, cut off" % (sid, max(l - box[0], box[2] - r) / SS))
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    part = (max(l, 0), 0, min(r, im.width), im.height)
    out.paste(im.convert("RGBA").crop(part), part[:2])
    return out


def masked(job):
    return job.get("cc") or job.get("paint")


def cc_by_light(r, g, b):
    """Pick a step of the 8-step company colour ramp from how lit the magenta is."""
    v = max(r, b) / 255.0
    return CC_LUM[min(7, max(0, int(v * 8.5) - 1))]


def settle_cc(im, f):
    """Jobs with cc_clean=True: no mix of company-colour paint and its surroundings in any f x f block of the render, as those
    pixels stay purple in every company's colour. A block that is at least 40% paint becomes all paint, any other none."""
    import numpy as np
    a = np.asarray(clean_paint(im)).astype(np.float64)
    h, w = a.shape[0] // f * f, a.shape[1] // f * f
    b = a[:h, :w].reshape(h // f, f, w // f, f, 4).transpose(0, 2, 1, 3, 4).reshape(h // f, w // f, f * f, 4)
    al = b[..., 3]
    paint = (al > 0) & (b[..., 0] > b[..., 1] * 1.6 + 12) & (b[..., 2] > b[..., 1] * 1.6 + 12) & \
        (np.abs(b[..., 0] - b[..., 2]) < 0.35 * np.maximum(b[..., 0], b[..., 2]))
    wp, wo = al * paint, al * ~paint
    sp, so = wp.sum(-1), wo.sum(-1)
    mean = lambda k, n: (b[..., :3] * k[..., None]).sum(2) / np.maximum(n, 1)[..., None]
    most = (sp > 0) & (sp >= 0.4 * (sp + so))
    b[..., :3] = np.where((most[..., None] & ~paint)[..., None], mean(wp, sp)[:, :, None], b[..., :3])
    b[..., :3] = np.where((~most[..., None] & paint)[..., None], mean(wo, so)[:, :, None], b[..., :3])
    a[:h, :w] = b.reshape(h // f, w // f, f, f, 4).transpose(0, 2, 1, 3, 4).reshape(h, w, 4)
    return Image.fromarray(a.round().astype("uint8"), "RGBA")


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
    src = render_of(job, renderdir)
    if job.get("cc_clean"):
        src = settle_cc(src, SS)
    small = downsample(src)
    W, H = small.size                      # the job's canvas (jobs.canvas): origin at (W/2, H/2)
    votes = magenta_votes(src) if masked(job) else {}
    allowed = [i for i in range(256) if i not in NOT_FOR_ART and (job.get("cc") or i not in CC)]
    near_all = nearest_factory([i for i in allowed if i not in CC and not (job.get("paint") and i in PAINT_RAMP)])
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
                op[x, y] = paint_by_light(v) if job.get("paint") else cc_by_light(v, 0, v)
            else:
                op[x, y] = near_all((r, g, b))
    body = out.point(lambda v: 255 if v else 0).getbbox()
    if job.get("shadow"):                  # the dark gap under a road vehicle (veh_shadow.py)
        import numpy as np
        dark = near_all((58, 58, 60))
        a = np.asarray(out)
        a = np.where((a == 0) & veh_shadow.Shadow(job["id"], renderdir, W, H).solid(), dark, a).astype(np.uint8)
        out.frombytes(a.tobytes())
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
    if job.get("shadow"):                  # the vehicle alone, for the tools that measure where it stands (roadshift.py)
        job["body"] = [body[2] - body[0], body[3] - body[1], body[0] - (W // 2 - 1), body[1] - H // 2]
    return spr.width, spr.height, xoff, yoff


ZOOMS = ((4, "ZOOM_LEVEL_IN_4X"), (2, "ZOOM_LEVEL_IN_2X"), (1, "ZOOM_LEVEL_NORMAL"))
# explicit zoom-out levels, only for sprites whose meta has them (water: tools/sgfx/water_zoomout.py):
# "o<f>": [w, h, xoff, yoff, has_mask] -> o<f>/<id>.png (+ _m.png), "p<f>": [w, h, xoff, yoff] -> o<f>/<id>_p.png (8bpp)
# palettize itself never makes them: converting a job writes a fresh meta without them (they would show
# the old render), so the aqueducts (water=True jobs) need trams_water.py after palettize.py, as
# rebuild_all.sh / render.sh run them, to get their water and their out levels back.
OUT_ZOOMS = ((2, "ZOOM_LEVEL_OUT_2X"), (4, "ZOOM_LEVEL_OUT_4X"), (8, "ZOOM_LEVEL_OUT_8X"))
CC_MID = 0xCA          # 32bpp company colour: mask index, brightness carries the shading
CC_REF = 168           # paint brightness that means "this ramp step unchanged" (128 in OpenTTD)


def scaled(im, z):
    """The SS x render at zoom z (z = 4 is the render itself), premultiplied box filter."""
    f = SS // z
    if f == 1:
        return im
    return im.convert("RGBa").resize((im.width // f, im.height // f), Image.BOX).convert("RGBA")


def hard_edge(im, x, y, z):
    """im (its top left corner at offset x, y) cut to the outline of the flat grass tile, without half-transparent pixels: a
    partial redraw paints those again and again at the tile's left and right tip, they flicker."""
    import numpy as np
    import finish
    m = json.load(open(os.path.join(META, "3981.json")))["z%d" % z]
    g = np.asarray(Image.open(os.path.join(OUT, "z%d" % z, "3981.png")).convert("RGBA"))[..., 3] > 0
    g = (finish.outline("3981") or {}).get(z, g)                 # as finish.py smooths the grass
    a = np.asarray(im).copy()
    on = np.zeros(a.shape[:2], bool)
    dx, dy = m[2] - x, m[3] - y
    on[dy:dy + g.shape[0], dx:dx + g.shape[1]] = g
    a = finish._extend(a, a[..., 3] >= 24, on)                    # a few pixels at the tips lie outside the render
    a[..., 3] = np.where(on, 255, 0)
    a[~on] = 0
    return Image.fromarray(a, "RGBA").copy()


def hires(job, src, shadow=None):
    """32bpp sprites for 4x, 2x and 1x zoom (+ 8bpp company colour masks). Returns {z: (w, h, xoff, yoff, mask?)}."""
    src = src.convert("RGBA")
    W, H = src.width // SS, src.height // SS      # the job's canvas, as in convert()
    def magenta(src):
        mag = Image.new("L", src.size, 0)
        if masked(job):
            sp, mp = src.load(), mag.load()
            for y in range(src.height):
                for x in range(src.width):
                    r, g, b, a = sp[x, y]
                    if a > 23 and is_magenta(r, g, b):      # faint edge pixels too, else they stay pink
                        mp[x, y] = 255
        return mag
    render, mag = src, magenta(src)
    out = {}
    for z, _ in ZOOMS:
        if job.get("cc_clean"):
            src = settle_cc(render, SS // z)
            mag = magenta(src)
        im, m = scaled(src, z).copy(), (mag if z == SS else mag.resize((mag.width * z // SS, mag.height * z // SS), Image.BOX))
        if job["id"] in SLABS:
            im = hard_edge(im, -z * (W // 2 - 1), -z * H // 2, z)
        px, mp = im.load(), m.load()
        for y in range(im.height):
            for x in range(im.width):
                r, g, b, a = px[x, y]
                if a < 24:
                    px[x, y] = (0, 0, 0, 0)
                elif a > 200:
                    px[x, y] = (r, g, b, 255)
        full = shadow.under(im, z) if shadow else im
        bbox = full.getchannel("A").getbbox() or (z * (W // 2 - 1), z * H // 2, z * (W // 2 - 1) + 1, z * H // 2 + 1)
        spr = im.crop(bbox)
        base = os.path.join(OUT, "z%d" % z)
        os.makedirs(base, exist_ok=True)
        has_mask = False
        if masked(job):
            mask = Image.new("P", spr.size, 0)
            mask.putpalette(PAL)
            mk, sp2, mm = mask.load(), spr.load(), m.crop(bbox).load()
            for y in range(spr.height):
                for x in range(spr.width):
                    # (paint: of what is opaque there, so thin hangers against the sky do not stay magenta)
                    if sp2[x, y][3] and mm[x, y] >= (102 * sp2[x, y][3] // 255 if z == SS or job.get("paint") else 102):
                        r, g, b, a = sp2[x, y]
                        v = max(0, min(255, max(r, b) * 128 // (PAINT_REF if job.get("paint") else CC_REF)))
                        sp2[x, y] = (v, v, v, a)
                        mk[x, y] = PAINT_MID if job.get("paint") else CC_MID
                        has_mask = True
            if has_mask:
                mask.save(os.path.join(base, "%s_m.png" % job["id"]), transparency=0)
        if shadow:                             # under the finished sprite, so its own pixels stay as they are
            whole = Image.new("RGBA", im.size, (0, 0, 0, 0))
            whole.paste(spr, bbox[:2])
            spr = shadow.under(whole, z).crop(bbox)
        if not has_mask and os.path.exists(os.path.join(base, "%s_m.png" % job["id"])):
            os.remove(os.path.join(base, "%s_m.png" % job["id"]))         # left from a render with company colour
        spr.save(os.path.join(base, "%s.png" % job["id"]))
        out[z] = (spr.width, spr.height, bbox[0] - z * (W // 2 - 1), bbox[1] - z * H // 2, has_mask)
    return out


META = os.path.join(OUT, "meta")      # one file per sprite, so parallel branches merge cleanly


def pad_to_rect(sid, m, rect):
    """Grow the cropped sprite of every zoom to at least rect = (w, h, xoff, yoff) at 1x (scaled for 2x/4x).

    OpenTTD culls a parent sprite by its sprite rectangle, not by its pixels, and drops the parent's
    child sprites with it. A foundation's top is mostly transparent, so cropping it shrank the rectangle
    below the track/road drawn on it as a child: partial redraws (a passing train) then skipped the child
    and the junction flickered. Jobs with rect= (and flags="NOCROP", so NML keeps it) keep OpenGFX's rect."""
    w0, h0, x0, y0 = rect
    for key, z, path in (("base", 1, "png/%s.png"), ("z1", 1, "z1/%s.png"), ("z2", 2, "z2/%s.png"), ("z4", 4, "z4/%s.png")):
        if key not in m:
            continue
        w, h, xo, yo = m[key][:4]
        L, T = min(xo, x0 * z), min(yo, y0 * z)
        R, B = max(xo + w, (x0 + w0) * z), max(yo + h, (y0 + h0) * z)
        if (L, T, R, B) == (xo, yo, xo + w, yo + h):
            continue
        files = [path % sid] + (["z%d/%s_m.png" % (z, sid)] if key != "base" and m[key][4] else [])
        for f in files:
            fn = os.path.join(OUT, f)
            im = Image.open(fn)
            if im.mode == "P":
                big = Image.new("P", (R - L, B - T), 0)
                big.putpalette(im.getpalette())
                big.paste(im, (xo - L, yo - T))
                big.save(fn, transparency=0)
            else:
                big = Image.new(im.mode, (R - L, B - T), (0, 0, 0, 0) if im.mode == "RGBA" else 0)
                big.paste(im, (xo - L, yo - T))
                big.save(fn)
        m[key][:4] = [R - L, B - T, L, T]


def unify_rect(sid, m, rect=None):
    """Pad every zoom level (8bpp 1x, 32bpp 1x/2x/4x) to one common rectangle, in whole 1x pixels
    (scaled exactly for 2x/4x), that also contains rect = (w, h, xoff, yoff) if given. OpenTTD pads
    the zoom levels to their union anyway (spritecache PadSprites); doing it here makes the sprite's
    top-left corner, which child sprites are placed against, known exactly."""
    lv = [("base", 1)] + [("z%d" % z, z) for z in (1, 2, 4) if "z%d" % z in m]
    L = min(m[k][2] // z for k, z in lv)
    T = min(m[k][3] // z for k, z in lv)
    R = max(-(-(m[k][2] + m[k][0]) // z) for k, z in lv)
    B = max(-(-(m[k][3] + m[k][1]) // z) for k, z in lv)
    if rect:
        L, T, R, B = min(L, rect[2]), min(T, rect[3]), max(R, rect[2] + rect[0]), max(B, rect[3] + rect[1])
    pad_to_rect(sid, m, (R - L, B - T, L, T))
    return L, T


def place_child(m, parent):
    """Child sprites of a tile layout (TILE_SEQ_CHILD, e.g. the station roof glass on the roof) are
    drawn relative to the parent sprite's top-left corner, not its origin: shift the child's offsets
    by the parent's (unified) top-left so it lands where it was rendered."""
    pm = json.load(open(os.path.join(META, "%d.json" % parent)))
    L, T = pm["base"][2], pm["base"][3]
    m["base"][2] -= L
    m["base"][3] -= T
    for z in (1, 2, 4):
        if "z%d" % z in m:
            m["z%d" % z][2] -= L * z
            m["z%d" % z][3] -= T * z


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
        lines += out_alts("sov" + sid, sid, m)
    have = {int(i) for i in ids if i not in tests}
    for sid, src in sorted(ground_aliases(have).items()):
        m = json.load(open(os.path.join(META, "%d.json" % src)))
        w, h, xo, yo, flags = m["base"]
        f = ", " + flags if flags else ""
        lines.append('base_graphics sov%d(%d, "sprites/soviet/png/%d.png") { [0, 0, %d, %d, %d, %d%s] }  // = sov%d'
                     % (sid, sid, src, w, h, xo, yo, f, src))
        for z, zname in ZOOMS:
            info = m.get("z%d" % z)
            if info:
                w, h, xo, yo, has_mask = info
                files = '"sprites/soviet/z%d/%d.png"' % (z, src) + (', "sprites/soviet/z%d/%d_m.png"' % (z, src) if has_mask else "")
                lines.append('alternative_sprites(sov%d, %s, BIT_DEPTH_32BPP, %s) { [0, 0, %d, %d, %d, %d] }' % (sid, zname, files, w, h, xo, yo))
    open(os.path.join(OUT, "soviet.pnml"), "w").write("\n".join(lines) + "\n")
    print("soviet.pnml:", len(ids), "sprites")


def ground_aliases(have):
    """{OpenGFX id: our id} for flat ground tiles we never replaced that are pixel for pixel a copy of an
    OpenGFX ground we did replace (OpenGFX repeats SPR_CONCRETE_GROUND as the plot of the palace, the
    cinema, offices...; left alone they show OpenGFX's 1x pavement, blown up with staircase edges at 4x,
    next to our grounds). They get our sprite of the lowest such id. A job for the id always wins."""
    import hashlib
    import sheet
    spr = sheet.sprites()
    ims, keys = {}, {}

    def key(i):
        png, x, y, w, h, xo, yo = spr[i]
        if w != 64 or xo != -31 or h > 47:             # ground tiles only (never vehicles, buildings)
            return None
        if png not in ims:
            ims[png] = Image.open(os.path.join(ROOT, png))
        im = ims[png].crop((x, y, x + w, y + h))
        if im.width * im.height - im.histogram()[0] < 64:
            return None
        return (w, h, xo, yo, hashlib.md5(im.tobytes()).hexdigest())
    for i in sorted(have):
        if i in spr and i < 90000:
            k = key(i)
            if k:
                keys.setdefault(k, i)
    out = {}
    for i in spr:
        if i not in have and i < 90000:
            k = key(i)
            if k in keys:
                out[i] = keys[k]
    return out


def out_alts(block, src, m, root="sprites/soviet/"):
    """alternative_sprites lines for the explicit zoom-out levels in meta m (none if it has none);
    the files are those of sprite src, the flags those of its 8bpp sprite."""
    flags = m["base"][4]
    f_ = ", " + flags if flags else ""
    lines = []
    for f, zname in OUT_ZOOMS:
        info = m.get("o%d" % f)
        if info:
            w, h, xo, yo, has_mask = info
            files = '"%so%d/%s.png"' % (root, f, src) + (', "%so%d/%s_m.png"' % (root, f, src) if has_mask else "")
            lines.append('alternative_sprites(%s, %s, BIT_DEPTH_32BPP, %s) { [0, 0, %d, %d, %d, %d%s] }' % (block, zname, files, w, h, xo, yo, f_))
        info = m.get("p%d" % f)
        if info:
            w, h, xo, yo = info
            lines.append('alternative_sprites(%s, %s, BIT_DEPTH_8BPP, "%so%d/%s_p.png") { [0, 0, %d, %d, %d, %d%s] }' % (block, zname, root, f, src, w, h, xo, yo, f_))
    return lines


def main():
    os.makedirs(META, exist_ok=True)
    if sys.argv[1] == "--pnml":
        write_pnml()
        return
    renderdir = sys.argv[1]
    only = set(sys.argv[2:])
    import sgfx_env
    sgfx_env.known(only, (j["id"] for j in jobs.JOBS))
    for job in jobs.JOBS:
        if only and str(job["id"]) not in only:
            continue
        if job.get("lot"):                 # plots on the landscape's ground: lots.py makes the sprite
            if not job.get("lot_copy") and os.path.exists(os.path.join(renderdir, "%s.png" % job["id"])):
                import lots
                lots.store(job, renderdir)
                for i in [job["id"]] + [k for k, l in lots.LOTS.items() if l.src == job["id"]]:
                    lots.write(i, next(j for j in jobs.JOBS if j["id"] == i), fresh=True)
                print("lot", job["id"])
            continue
        if os.path.exists(os.path.join(renderdir, "%s.png" % job["id"])):
            m = {"base": list(convert(job, renderdir)) + [job.get("flags", "")]}
            if job.get("extra"):           # ("extra-signals.pnml", n): n-th real sprite of sprites/extra/<file>
                e = job["extra"]               # or a list of such pairs: the same sprite in several places
                m["extra"] = [e[0], int(e[1])] if isinstance(e[0], str) else [[f, int(n)] for f, n in e]
            src = render_of(job, renderdir)
            shadow = veh_shadow.Shadow(job["id"], renderdir, src.width // SS, src.height // SS) if job.get("shadow") else None
            for z, info in hires(job, src, shadow).items():
                m["z%d" % z] = list(info)
            if shadow:
                m["body"] = job["body"]
            if job.get("rect"):
                pad_to_rect(job["id"], m, job["rect"])
            if job.get("unify"):
                unify_rect(job["id"], m)
            if job.get("child_of"):
                place_child(m, job["child_of"])
            json.dump(m, open(os.path.join(META, "%s.json" % job["id"]), "w"))
            print("sprite", job["id"], m["base"])
    write_pnml()


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
