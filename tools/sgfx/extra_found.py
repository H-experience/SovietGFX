#!/usr/bin/env python3
"""extra_found.py OUTDIR [ID ...] - concrete foundations, made in 2D from OpenGFX's stone ones.

Foundation sprites are only wall faces of exactly OpenGFX's shape (OpenTTD clips them with sub-sprites
for half-tile foundations), so instead of modelling 104 walls we keep each sprite's outline and offsets
and fill it with cast concrete: OpenGFX's face shading (heavily smoothed, so the stone texture goes),
a cool grey, fine grain, rain streaks and the darker joints of precast wall panels. Writes OUTDIR/<id>.png
as a render-like SS x canvas (origin as in render.py), so palettize.py takes it as usual.
Jobs: model "extra_found" in jobs_extra.py (do NOT run render.py on them, it would draw nothing).
"""
import os, random, sys
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import jobs, extra_sprites, infra_sprites

SS, W, H = 4, 160, 320
CONCRETE = (168, 166, 158)
RIM = 0.72        # brightness of the thin line along a foundation's back edges. Up to 1.4 it was 1.12: a white wire along every road and track on a slope


def source(job, allx, base):
    if job.get("extra"):
        f, n = job["extra"] if isinstance(job["extra"][0], str) else job["extra"][0]
        return allx[f][n]
    if job["id"] in base:
        return base[job["id"]]
    import re                                   # foundations carry NOCROP, which sheet.py does not parse
    for m in re.finditer(r'base_graphics\s+\w+\(\s*(\d+),\s*"([^"]+)"\)\s*\{\s*\[\s*(-?\d+),\s*(-?\d+),\s*(-?\d+),'
                         r'\s*(-?\d+),\s*(-?\d+),\s*(-?\d+)', open("sprites/base/base-0990-foundations.pnml").read()):
        if int(m.group(1)) == job["id"]:
            return (m.group(2),) + tuple(int(m.group(i)) for i in range(3, 9))
    raise KeyError(job["id"])


def make(src, seed):
    fn, x, y, w, h, xo, yo = src
    im = Image.open(fn)
    pal = im.getpalette()
    crop = im.crop((x, y, x + w, y + h))
    idx = list(crop.getdata())
    rgba = crop.convert("RGBA")
    px = rgba.load()
    for k, i in enumerate(idx):                 # palette index 0 is transparent
        if i == 0:
            px[k % w, k // w] = (0, 0, 0, 0)
    big = rgba.resize((w * SS, h * SS), Image.NEAREST)
    # a straight lower outline at 4x instead of OpenGFX's 1x stairs (critic #6: jagged seawalls at 4x):
    # the nearest-neighbour mask blurred over about a 1x pixel and cut at half turns the 2:1 stairs into
    # straight lines. Pixels are only ever ADDED, and only just below the foot of the walls (the stair
    # notches under the lowest run of each column, inside the sprite rectangle): taking pixels away made
    # partial redraws differ from full ones (flicker), filling the notches does not.
    import numpy as np
    hard = rgba.getchannel("A").point(lambda a: 255 if a else 0).resize((w * SS, h * SS), Image.NEAREST)
    soft = np.asarray(hard.filter(ImageFilter.GaussianBlur(1.1 * SS))) >= 128
    hm = np.asarray(hard) > 0
    fill = np.zeros(hm.shape, bool)
    for xx in range(hm.shape[1]):
        ys = np.nonzero(hm[:, xx])[0]
        if not len(ys):
            continue
        y1 = ys[-1]
        y0 = y1
        while y0 - 1 >= 0 and hm[y0 - 1, xx]:
            y0 -= 1
        if y1 - y0 + 1 > 3 * SS:                         # a wall, not a thin rim
            fill[y1 + 1:min(hm.shape[0], y1 + 1 + SS), xx] = True
    alpha = Image.fromarray(((hm | (fill & soft)) * 255).astype("uint8"), "L")
    lum = big.convert("L")
    # face shading: blur the luminance inside the mask (normalised convolution)
    r = 6 * SS
    blur_l = Image.composite(lum, Image.new("L", lum.size, 0), alpha).filter(ImageFilter.BoxBlur(r))
    blur_a = alpha.filter(ImageFilter.BoxBlur(r))
    out = Image.new("RGBA", big.size, (0, 0, 0, 0))
    op, bl, ba, al, lu = out.load(), blur_l.load(), blur_a.load(), alpha.load(), lum.load()
    run, runs = {}, {}                          # vertical thickness of the mask through each pixel
    for xx in range(big.width):
        yy = 0
        while yy < big.height:
            if al[xx, yy] < 128:
                yy += 1
                continue
            y0 = yy
            while yy < big.height and al[xx, yy] >= 128:
                yy += 1
            for k in range(y0, yy):
                run[xx, k] = yy - y0
            runs.setdefault(xx, []).append((y0, yy))
    # thin runs are the rim along the tile's back edges (the top 16 rows; on steep slopes it runs on below,
    # touching, away from the middle), or the last bit of a wall that tapers off on a slope: that one is
    # wall, not a white patch
    rim = {}
    mid = max(0, min(big.width - 1, -xo * SS))
    for cols in (range(mid, -1, -1), range(mid, big.width)):
        prev = []
        for xx in cols:
            now = [(y0, y1) for y0, y1 in runs.get(xx, ()) if y1 - y0 <= 2 * SS + 1
                   and (y0 < 16 * SS or any(p0 <= y0 <= p1 for p0, p1 in prev))]
            rim.setdefault(xx, []).extend(now)
            prev = now
    back_rim = lambda xx, yy: any(y0 <= yy < y1 for y0, y1 in rim.get(xx, ()))
    vals = [lu[xx, yy] for yy in range(big.height) for xx in range(big.width) if al[xx, yy] >= 128]
    mean = max(1.0, sum(vals) / max(1, len(vals)))
    rnd = random.Random(seed)
    streak = [rnd.random() for _ in range(big.width)]
    for yy in range(big.height):
        for xx in range(big.width):
            if al[xx, yy] < 128:
                continue
            sx = xx / SS + xo                                            # screen x from the origin (S corner side)
            shade = 0.97 if sx < 0 else 0.74                             # SW face lit, SE face in shade
            shade *= max(0.85, min(1.1, 0.75 + 0.25 * (bl[xx, yy] / max(1, ba[xx, yy])) / mean))
            v = shade * (0.94 + 0.12 * rnd.random())
            if streak[xx] > 0.86:                                        # rain streaks down from the top
                v *= 0.9 + 0.06 * streak[(xx * 7) % big.width]
            if (xx + 3 * seed) % (16 * SS) < 2:                          # vertical panel joints
                v *= 0.78
            if run[xx, yy] <= 2 * SS + 1 and back_rim(xx, yy):
                v = RIM * (0.94 + 0.12 * rnd.random())                   # the far edge: only its weathered top shows
            op[xx, yy] = tuple(max(0, min(255, int(c * v))) for c in CONCRETE) + (255,)
    canvas = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    canvas.alpha_composite(out, (SS * (W // 2 - 1 + xo), SS * (H // 2 + yo)))
    return canvas


def main():
    outdir = sys.argv[1]
    only = set(sys.argv[2:])
    import sgfx_env
    sgfx_env.known(only, (j["id"] for j in jobs.JOBS if j["model"] == "extra_found"))
    os.makedirs(outdir, exist_ok=True)
    allx, base = extra_sprites.extra_sprites(), infra_sprites.sprites()
    for job in jobs.JOBS:
        if job["model"] != "extra_found" or (only and str(job["id"]) not in only):
            continue
        make(source(job, allx, base), job["id"] % 97).save(os.path.join(outdir, "%d.png" % job["id"]))
        print("made", job["id"])


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
