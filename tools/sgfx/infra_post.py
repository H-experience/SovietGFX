#!/usr/bin/env python3
"""infra_post.py RENDERDIR OUTDIR [ID ...] - put ground under infrastructure renders.

For every job with `ground=GID` the render is laid over ground sprite GID (our 4x sprite from
sprites/soviet/z4 if the terrain set made one, else OpenGFX's 1x sprite scaled up), and the
result is cut to that ground sprite's outline. Jobs with only `mask=GID` are cut to the outline
without ground under them (town roads: their pavement covers the tile). Other jobs are copied.
palettize.py then reads OUTDIR. Run it again after the terrain sprites change.

Junction track (models/infra_rail.py): OpenTTD draws a junction ground (1018-1022) and then the
overlays 1005-1010 in the order X, Y, Upper, Lower, Left, Right. Each overlay is composed here from
its sleeper and rail layers (track_layers.py, rendered on demand into RENDERDIR/trk): its sleepers
lose every whole 1x pixel that an earlier piece's rails touch, so no sleeper ever covers a rail, and
those cut-out sleeper pixels go into the junction grounds of the pieces' classes instead (the same
pixels, so a lone piece still shows whole sleepers). The rails go on top. The 4x and 2x sprites of
those get finer cut-outs (whole 4x / 2x pixels): run `infra_post.py --zooms COMPDIR IDS` after
palettize.py (infra_build.sh and climate_infra_build.sh do).
"""
import hashlib, json, os, shutil, subprocess, sys
from PIL import Image, ImageChops, ImageFilter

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


# ------------------------------------------------------------------ junction track layers

PIECES = ("x", "y", "upper", "lower", "left", "right")       # overlay drawing order (rail_cmd.cpp)
BLENDER = os.path.expanduser("~/.local/opt/blender-4.3.2-linux-x64/blender")
_layers = {}


def track_args(job):
    """(parts, tracks) if the job is a track job (temperate or climate copy), else None."""
    a = job.get("args", {})
    if a.get("kind") == "track" and a.get("model", "infra_rail") == "infra_rail" and job["model"] in ("infra_rail", "climate_infra"):
        return a.get("parts", "all"), tuple(a.get("tracks", ("x",)))
    return None


def layers(rdir):
    """{piece: (sleepers, rails)} RGBA layers, rendered first if missing or stale."""
    if _layers:
        return _layers
    ldir = os.path.join(rdir, "trk")
    model = os.path.join(HERE, "models", "infra_rail.py")
    stamp = hashlib.md5(open(model, "rb").read() + open(os.path.join(HERE, "track_layers.py"), "rb").read()).hexdigest()
    sf = os.path.join(ldir, "stamp")
    if not (os.path.exists(sf) and open(sf).read() == stamp and
            all(os.path.exists(os.path.join(ldir, "%s_%s.png" % (l, p))) for p in PIECES for l in "SR")):
        os.makedirs(ldir, exist_ok=True)
        lock = os.path.join(ROOT, "qa", ".blender.lock")
        env = dict(os.environ, SGFX_GPU=os.environ.get("SGFX_GPU", "OPTIX"))
        subprocess.run(["flock", lock, BLENDER, "-b", "-P", os.path.join(HERE, "track_layers.py"), "--", ldir],
                       check=True, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        open(sf, "w").write(stamp)
    for p in PIECES:
        _layers[p] = tuple(Image.open(os.path.join(ldir, "%s_%s.png" % (l, p))).convert("RGBA") for l in "SR")
    return _layers


def block_mask(alpha, blk, thresh=8):
    """Grow a mask to whole blk x blk blocks of the SS x canvas (blk = SS: whole 1x pixels, 2: whole
    2x pixels, 1: as it is): a block is in if any of its pixels is above thresh."""
    m = alpha.point(lambda v: 255 if v > thresh else 0)
    if blk == 1:
        return m
    small = m.resize((alpha.width // blk, alpha.height // blk), Image.BOX)
    return small.point(lambda v: 255 if v else 0).resize(alpha.size, Image.NEAREST)


_notch = {}


def notch(rdir, piece, blk=SS):
    """The piece's sleeper pixels that the rails of the earlier pieces touch, grown to whole pixels
    of the zoom level that blk stands for (SS: 1x, 2: 2x, 1: 4x)."""
    if (piece, blk) in _notch:
        return _notch[piece, blk]
    L = layers(rdir)
    k = PIECES.index(piece)
    if k == 0:
        out = Image.new("L", L[piece][0].size, 0)
    else:
        rails = L[PIECES[0]][1].getchannel("A")
        for q in PIECES[1:k]:
            rails = ImageChops.lighter(rails, L[q][1].getchannel("A"))
        out = block_mask(rails, blk)
    _notch[piece, blk] = out
    return out


def overlay(rdir, piece, blk=SS):
    """Junction overlay: the piece's sleepers without the notch, its rails on top."""
    S, R = layers(rdir)[piece]
    out = S.copy()
    out.putalpha(ImageChops.multiply(S.getchannel("A"), ImageChops.invert(notch(rdir, piece, blk))))
    out.alpha_composite(R)
    return out


BACK_COVER = 0.3     # a 1x pixel keeps an overlay pixel when the sleepers/rails cover this much of it


def ballast_backed(rdir, im, piece):
    """The 1x / 8bpp overlay: whole 1x pixels of sleeper or rail blended with the ballast under them,
    as the straight track's are (critic H8: the overlays were downscaled on transparency, so every
    fringe pixel came out as pure sleeper grey or rail white and junctions read brighter and crisper
    than plain track). Pixels the overlay covers less than BACK_COVER are dropped."""
    a = im.getchannel("A")
    cover = a.resize((a.width // SS, a.height // SS), Image.BOX)
    keep = cover.point(lambda v: 255 if v >= 255 * BACK_COVER else 0).resize(a.size, Image.NEAREST)
    back = Image.open(os.path.join(rdir, "1022.png")).convert("RGBA")    # the all-pieces junction ballast
    # no ballast over the earlier pieces' rails (the notch): there only this piece's own rails, as before
    back.putalpha(ImageChops.multiply(ImageChops.multiply(back.getchannel("A"), keep),
                                      ImageChops.invert(notch(rdir, piece, SS))))
    back.alpha_composite(im)
    return back


CORE = 150     # a block counts as hidden under a rail when the rail covers this much of it (of 255)


def core_mask(rdir, piece, tracks, blk=SS):
    """The pixels of `piece` that the rails of the earlier pieces *of this junction ground* hide
    (mostly): only those cut-out sleeper bits go into the ground. Bits under the rails of a piece that
    never shares this ground with `piece` would show as stray specks when it is absent (owner:
    "stray sleeper bits"), and the notch margin beside a rail would show as a speck next to it; there
    the overlay's sleeper simply has a ballast gap beside the rail instead."""
    key = (piece, tuple(sorted(tracks)), blk, "core")
    if key in _notch:
        return _notch[key]
    L = layers(rdir)
    k = PIECES.index(piece)
    rails = Image.new("L", L[piece][0].size, 0)
    for q in PIECES[:k]:
        if q in tracks:
            rails = ImageChops.lighter(rails, L[q][1].getchannel("A"))
    if blk > 1:
        small = rails.resize((rails.width // blk, rails.height // blk), Image.BOX)
        out = small.point(lambda v: 255 if v >= CORE else 0).resize(rails.size, Image.NEAREST)
    else:
        out = rails.point(lambda v: 255 if v >= CORE else 0)
    out = ImageChops.multiply(out, notch(rdir, piece, blk))
    _notch[key] = out
    return out


PHANTOM_FADE = 0.7   # cut-out sleeper bits in the junction grounds: this much towards the ballast colour


def cutouts(rdir, tracks, blk=SS, back=None):
    """What the overlays of these pieces lost to the notch under the rails of the ground's other
    pieces: drawn into their junction ground."""
    out = None
    for p in PIECES:
        if p not in tracks:
            continue
        S = layers(rdir)[p][0]
        # the bits lie under the rails of the earlier pieces, so with those present only their fringe
        # shows; with them absent they are stray specks (review L2). Mostly ballast-coloured, they are
        # hardly seen either way.
        if back is None:
            back = Image.open(os.path.join(rdir, "1022.png")).convert("RGBA")
        bit = Image.blend(S, Image.merge("RGBA", back.convert("RGB").split() + (S.getchannel("A"),)), PHANTOM_FADE)
        bit.putalpha(ImageChops.multiply(S.getchannel("A"), core_mask(rdir, p, tracks, blk)))
        if out is None:
            out = bit
        else:
            out.alpha_composite(bit)
    return out


ZOOM_BLK = ((4, 1), (2, 2))      # 4x and 2x sprites get notches in their own pixels (1x: SS, the default)


def zoom_sprites(cdir, ids):
    """After palettize.py: re-make the 4x and 2x sprites of the junction overlays and grounds from
    the composites with the finer notches (COMPDIR/<id>@<blk>.png), so the cut-out sleeper bits there
    are as small as those zoom levels allow. The 1x and 8bpp sprites keep whole 1x pixels."""
    import palettize
    for job in jobs.JOBS:
        if ids and str(job["id"]) not in ids:
            continue
        meta = os.path.join(ROOT, "sprites/soviet/meta/%s.json" % job["id"])
        if not os.path.exists(meta) or palettize.masked(job) or job.get("rect") or job.get("unify"):
            continue
        m = json.load(open(meta))
        done = False
        for z, blk in ZOOM_BLK:
            f = os.path.join(cdir, "%s@%d.png" % (job["id"], blk))
            if not os.path.exists(f):
                continue
            im = palettize.scaled(Image.open(f).convert("RGBA"), z)
            a = im.getchannel("A").point(lambda v: 0 if v < 24 else (255 if v > 200 else v))
            im.putalpha(a)
            im = Image.composite(im, Image.new("RGBA", im.size, (0, 0, 0, 0)), a.point(lambda v: 255 if v else 0))
            bbox = a.getbbox()
            spr = im.crop(bbox)
            spr.save(os.path.join(ROOT, "sprites/soviet/z%d/%s.png" % (z, job["id"])))
            m["z%d" % z] = [spr.width, spr.height, bbox[0] - z * (W // 2 - 1), bbox[1] - z * H // 2, False]
            done = True
        if done:
            json.dump(m, open(meta, "w"))
            print("zooms", job["id"])


def process(job, rdir, odir):
    src = os.path.join(rdir, "%s.png" % job["id"])
    dst = os.path.join(odir, "%s.png" % job["id"])
    g, m = job.get("ground"), job.get("mask")
    if g is None and m is None:
        shutil.copy(src, dst)
        return
    ta = track_args(job)
    if ta and ta[0] in ("overlay", "ground"):
        # junction track: one composite per notch size (the plain one for 1x and 8bpp)
        for blk in (SS,) + tuple(b for _, b in ZOOM_BLK):
            if ta[0] == "overlay":
                im = overlay(rdir, ta[1][0], blk)
                if blk == SS:
                    im = ballast_backed(rdir, im, ta[1][0])
            else:
                im = Image.open(src).convert("RGBA")
                c = cutouts(rdir, ta[1], blk, im)       # (faded towards this ground's own ballast)
                if c is not None:
                    im.alpha_composite(c)
            finish(job, im, dst if blk == SS else dst[:-4] + "@%d.png" % blk)
        return
    finish(job, Image.open(src).convert("RGBA"), dst)


SLOPE_KINDS = ("road", "track", "crossing")
SLOPE_GAIN = 4.1          # the grass's exaggerated slope shading (terrain_gen.SLOPE_GAIN) less the
                          # true shading the render already has


# critic N10: paving is so light that the exaggerated gain burnt sunlit town streets and snowy roads out to
# near white. Their lit side stops at about 1.15 times the flat street's brightness (on screen); the crest
# and toe creases at the level changes come on top. Country asphalt gets a wider cap, track and ballast none.
LIT_CAP_PAVED, LIT_CAP_ASPHALT = 0.24, 0.45


def lit_cap(job):
    import climate_terrain                              # noqa: F401 (sets the snow entry)
    import terrain_gen as TG
    a = job.get("args", {})
    if a.get("cover") == "snow":
        return TG.LIT_CAP["snow3"]
    if a.get("town") or job["model"] == "trams":        # tram plates lie in town paving
        return LIT_CAP_PAVED
    return LIT_CAP_ASPHALT if a.get("kind") == "road" else None


def slope_shade(job, im):
    """Shade a render lying on a sloped tile like the grass under it (terrain_gen.slope_light): the
    renders only get the true light of a 1-in-2 slope, which is too little to see, so sloped roads and
    track looked flat on hills that the grass showed clearly."""
    a = job.get("args", {})
    k = a.get("slope", 0)
    kind = a.get("kind")
    tram = (job["model"] == "trams" or a.get("model") == "trams") and kind in ("overlay", "ground")
    if not k or (kind not in SLOPE_KINDS and not tram):
        return im
    import numpy as np
    import terrain_gen as TG
    sp = {1: 1, 2: 2, 3: 3, 4: 4, 6: 6, 7: 7, 8: 8, 9: 9, 11: 11, 12: 12, 13: 13, 14: 14}.get(k)
    if sp is None:
        return im
    cap = lit_cap(job)
    key = ("slope", k, cap)
    if key not in _cache:
        jj, ii = np.mgrid[0:im.height, 0:im.width].astype(float)
        sx = (ii + 0.5) / SS - W // 2
        sy = (jj + 0.5) / SS - H // 2
        x, y = TG.screen_to_world(sp, sx, sy)
        _cache[key] = TG.slope_light(sp, x, y, SLOPE_GAIN, cap)
    f = _cache[key]
    arr = np.asarray(im).astype(float)
    lin = TG.srgb2lin(arr[..., :3]) * f[..., None]
    # weeds in the ballast and at the broken edges take the hue of the sunlit grass around them
    r, g, b = (arr[..., c] for c in range(3))
    leaf = np.clip((g - np.maximum(r, b + 8)) / 8, 0, 1)
    lin = lin * (1 - leaf)[..., None] + TG.leaf_light(lin, f) * leaf[..., None]
    arr[..., :3] = TG.lin2srgb(lin)
    return Image.fromarray(arr.round().clip(0, 255).astype("uint8"), "RGBA")


def finish(job, im, dst):
    g, m = job.get("ground"), job.get("mask")
    im = slope_shade(job, im)
    layer = ground_layer(g if g is not None else m)
    if g is not None:
        out = layer.copy()
        out.alpha_composite(im)
    else:
        out = im
    alpha = layer.getchannel("A")
    if g is None:
        out.save(dst[:-4] + "_uncut.png")       # fill_notches(): the overlay before the 1x outline cut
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
    out.putalpha(ImageChops.multiply(out.getchannel("A"), alpha))
    out.save(dst)


def fill_notches(job, cdir):
    """Review L1: an overlay (mask-only job: half-tile track, plates) is cut by its tile's 1x outline,
    so at 2x / 4x its edge along the tile outline shows the 1x stairs (4 px steps at 4x). finish.py
    fills those notches in the ground sprites at build time (straight edges through the stair tips);
    fill the overlay's 2x / 4x pixels in the same notches from the overlay's render before the cut
    (COMPDIR/<id>[@blk]_uncut.png), so the plates get the same straight edge. Only inside the overlay's
    sprite rectangle; nothing is removed, 1x / 8bpp are unchanged."""
    import palettize
    import numpy as np
    import finish as FN
    mid = job.get("mask")
    if mid is None or job.get("ground") is not None:
        return False
    o = FN.outline(mid)
    mm = FN.meta(mid)
    if not o or not mm:
        return False
    sid = job["id"]
    meta = os.path.join(ROOT, "sprites/soviet/meta/%s.json" % sid)
    if not os.path.exists(meta):
        return False
    m = json.load(open(meta))
    done = False
    for z in (2, 4):
        key = "z%d" % z
        if z not in o or key not in m or key not in mm:
            continue
        f = os.path.join(ROOT, "sprites/soviet/%s/%s.png" % (key, sid))
        if not os.path.exists(f) or m[key][4]:
            continue
        w, h, x0, y0 = m[key][:4]
        fw, fh, fx, fy = mm[key][:4]
        arr = np.asarray(Image.open(f).convert("RGBA"))
        if arr.shape[:2] != (h, w):
            continue
        fill = np.zeros((h, w), bool)
        up = np.asarray(FN.load("%s/%s.png" % (key, mid)).convert("RGBA"))[..., 3] > 0
        ys, xs = np.nonzero(o[z] & ~up)                 # the notches only (o[z]: the whole filled outline)
        ox, oy = xs + fx - x0, ys + fy - y0
        ok = (ox >= 0) & (oy >= 0) & (ox < w) & (oy < h)
        fill[oy[ok], ox[ok]] = True
        have = arr[..., 3] > 0
        want = fill & ~have
        blk = SS // z
        src = os.path.join(cdir, "%s@%d_uncut.png" % (sid, blk))
        if not os.path.exists(src):
            src = os.path.join(cdir, "%s_uncut.png" % sid)
        if not want.any() or not os.path.exists(src):
            continue
        un = np.asarray(palettize.scaled(Image.open(src).convert("RGBA"), z))
        cx, cy = x0 + z * (W // 2 - 1), y0 + z * H // 2           # the sprite rect in the canvas
        sub = un[cy:cy + h, cx:cx + w]
        if sub.shape[:2] != (h, w):
            continue
        take = want & (sub[..., 3] >= 128)
        if not take.any():
            continue
        out = arr.copy()
        out[take, :3] = sub[take, :3]
        out[take, 3] = 255
        Image.fromarray(out, "RGBA").save(f)
        done = True
    return done


def main():
    if sys.argv[1] == "--zooms":
        zoom_sprites(sys.argv[2], set(sys.argv[3:]))
        for job in jobs.JOBS:
            if (not sys.argv[3:] or str(job["id"]) in sys.argv[3:]) and fill_notches(job, sys.argv[2]):
                print("notches", job["id"])
        return
    rdir, odir = sys.argv[1], sys.argv[2]
    only = set(sys.argv[3:])
    os.makedirs(odir, exist_ok=True)
    for job in jobs.JOBS:
        if only and str(job["id"]) not in only:
            continue
        ta = track_args(job)
        if os.path.exists(os.path.join(rdir, "%s.png" % job["id"])) or (ta and ta[0] == "overlay"):
            process(job, rdir, odir)
            print("post", job["id"])


if __name__ == "__main__":
    main()
