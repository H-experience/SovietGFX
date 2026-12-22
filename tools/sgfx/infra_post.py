#!/usr/bin/env python3
"""infra_post.py RENDERDIR OUTDIR [ID ...] - put ground under infrastructure renders.

For every job with `ground=GID` the render is laid over ground sprite GID (our 4x sprite from
sprites/soviet/z4 if the terrain set made one, else OpenGFX's 1x sprite scaled up), and the
result is cut to that ground sprite's outline. Jobs with only `mask=GID` are cut to the outline
without ground under them (town roads: their pavement covers the tile). Other jobs are copied.
palettize.py then reads OUTDIR. Run it again after the terrain sprites change.
"""
import json, os, shutil, sys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import jobs, sheet, infra_sprites

ROOT = sheet.ROOT
SS, W, H = 4, 160, 320
_cache = {}


def ground_layer(gid):
    """Ground sprite gid on a full SS x canvas (origin as in render.py)."""
    if gid in _cache:
        return _cache[gid]
    canvas = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    meta = os.path.join(ROOT, "sprites/soviet/meta/%d.json" % gid)
    if os.path.exists(meta):
        w, h, xo, yo, _ = json.load(open(meta))["z4"]
        im = Image.open(os.path.join(ROOT, "sprites/soviet/z4/%d.png" % gid)).convert("RGBA")
        canvas.alpha_composite(im, (SS * (W // 2 - 1) + xo, SS * H // 2 + yo))
    else:
        s = infra_sprites.sprites()
        png, x, y, w, h, xo, yo = s[gid]
        im = sheet.crop(s[gid]).convert("RGBA").resize((w * SS, h * SS), Image.NEAREST)
        canvas.alpha_composite(im, (SS * (W // 2 - 1 + xo), SS * (H // 2 + yo)))
    a = canvas.getchannel("A").point(lambda v: 255 if v >= 128 else 0)
    canvas.putalpha(a)
    _cache[gid] = canvas
    return canvas


def process(job, rdir, odir):
    src = os.path.join(rdir, "%s.png" % job["id"])
    dst = os.path.join(odir, "%s.png" % job["id"])
    g, m = job.get("ground"), job.get("mask")
    if g is None and m is None:
        shutil.copy(src, dst)
        return
    im = Image.open(src).convert("RGBA")
    layer = ground_layer(g if g is not None else m)
    if g is not None:
        out = layer.copy()
        out.alpha_composite(im)
    else:
        out = im
    alpha = layer.getchannel("A")
    if job.get("keep_above"):
        # things standing up out of the ground (barriers, buffers) keep their own alpha above the
        # tile's outline (column by column); flat parts running past the tile edges are still cut
        alpha = alpha.copy()
        ap, ra = alpha.load(), im.getchannel("A").load()
        for x in range(alpha.width):
            top = next((y for y in range(alpha.height) if ap[x, y]), None)
            if top is None:
                continue
            for y in range(top):
                if ra[x, y] > 0:
                    ap[x, y] = 255
    out.putalpha(ImageChops_multiply(out.getchannel("A"), alpha))
    out.save(dst)


def ImageChops_multiply(a, b):
    from PIL import ImageChops
    return ImageChops.multiply(a, b)


def main():
    rdir, odir = sys.argv[1], sys.argv[2]
    only = set(sys.argv[3:])
    os.makedirs(odir, exist_ok=True)
    for job in jobs.JOBS:
        if only and str(job["id"]) not in only:
            continue
        if os.path.exists(os.path.join(rdir, "%s.png" % job["id"])):
            process(job, rdir, odir)
            print("post", job["id"])


if __name__ == "__main__":
    main()
