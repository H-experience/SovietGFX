#!/usr/bin/env python3
"""mono_post.py RENDERDIR OUTDIR [ID ...] - composite the monorail / maglev sprites (jobs_mono.py).

Like infra_post.py (whose ground compositing and cutting it uses), plus the junction track:
OpenTTD draws a junction ground and then the overlays of its pieces in the order X, Y, Upper, Lower,
Left, Right. A later overlay must not paint its beam's flank (or piers) over the top of a beam drawn
earlier, so each overlay is composed from its layers (mono_layers.py, rendered on demand into
RENDERDIR/mtrk): its top (T) whole, its body (S) without the pixels where an earlier piece's top lies
(the notch, in whole pixels of each zoom level). The cut-out body bits go into the junction grounds
of the pieces' classes (drawn first, so a present earlier piece covers them again; with it absent
they are the piece's own pixels). Grounds and overlays also get 2x / 4x composites with finer
notches (OUTDIR/<id>@<blk>.png); `infra_post.py --zooms OUTDIR IDS` after palettize.py uses them.
"""
import hashlib, os, subprocess, sys
from PIL import Image, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import jobs
import infra_post as P

PIECES = ("x", "y", "upper", "lower", "left", "right")
SS = P.SS
_layers = {}


def layers(rdir):
    if _layers:
        return _layers
    ldir = os.path.join(rdir, "mtrk")
    stamp = hashlib.md5(open(os.path.join(HERE, "models", "infra_mono.py"), "rb").read() +
                        open(os.path.join(HERE, "mono_layers.py"), "rb").read()).hexdigest()
    sf = os.path.join(ldir, "stamp")
    names = ["%s_%s_%s.png" % (rt, l, p) for rt in ("mono", "maglev") for l in "STD" for p in PIECES]
    if not (os.path.exists(sf) and open(sf).read() == stamp and all(os.path.exists(os.path.join(ldir, n)) for n in names)):
        os.makedirs(ldir, exist_ok=True)
        lock = os.path.join(P.ROOT, "qa", ".blender.lock")
        env = dict(os.environ, SGFX_GPU=os.environ.get("SGFX_GPU", "OPTIX"))
        subprocess.run(["flock", lock, P.BLENDER, "-b", "-P", os.path.join(HERE, "mono_layers.py"), "--", ldir],
                       check=True, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        open(sf, "w").write(stamp)
    for rt in ("mono", "maglev"):
        for p in PIECES:
            _layers[rt, p] = tuple(Image.open(os.path.join(ldir, "%s_%s_%s.png" % (rt, l, p))).convert("RGBA") for l in "STD")
    return _layers


_notch = {}


def notch(rdir, rt, piece, blk):
    """Where the tops of the pieces drawn before `piece` lie, grown to whole pixels of the zoom level."""
    key = (rt, piece, blk)
    if key in _notch:
        return _notch[key]
    L = layers(rdir)
    k = PIECES.index(piece)
    tops = Image.new("L", L[rt, piece][0].size, 0)
    for q in PIECES[:k]:
        tops = ImageChops.lighter(tops, L[rt, q][1].getchannel("A"))
    out = P.block_mask(tops, blk, thresh=40)
    _notch[key] = out
    return out


_full = {}


def full_notch(rdir, rt, piece, blk):
    """Where anything of the pieces drawn before `piece` lies (its shadow on the ground goes under them)."""
    key = (rt, piece, blk)
    if key not in _full:
        L = layers(rdir)
        m = Image.new("L", L[rt, piece][0].size, 0)
        for q in PIECES[:PIECES.index(piece)]:
            for im in L[rt, q][:2]:
                m = ImageChops.lighter(m, im.getchannel("A"))
        _full[key] = P.block_mask(m, blk, thresh=40)
    return _full[key]


def overlay(rdir, rt, piece, blk):
    S, T, D = layers(rdir)[rt, piece]
    out = D.copy()
    out.putalpha(ImageChops.multiply(D.getchannel("A"), ImageChops.invert(full_notch(rdir, rt, piece, blk))))
    body = S.copy()
    body.putalpha(ImageChops.multiply(S.getchannel("A"), ImageChops.invert(notch(rdir, rt, piece, blk))))
    out.alpha_composite(body)
    out.alpha_composite(T)
    return out


def bits(rdir, rt, tracks, blk):
    """The body pixels the overlays of these pieces lost to their notches (into the junction ground)."""
    out = None
    for p in PIECES:
        if p not in tracks:
            continue
        S = layers(rdir)[rt, p][0]
        b = S.copy()
        b.putalpha(ImageChops.multiply(S.getchannel("A"), notch(rdir, rt, p, blk)))
        if out is None:
            out = b
        else:
            out.alpha_composite(b)
    return out


def kind_of(job):
    a = job.get("args", {})
    if job["model"] != "infra_mono" or a.get("kind") != "track":
        return None
    return a.get("parts", "all")


def process(job, rdir, odir):
    a = job["args"]
    parts = kind_of(job)
    dst = os.path.join(odir, "%s.png" % job["id"])
    if parts in ("overlay", "ground"):
        rt = a["rt"]
        for blk in (SS,) + tuple(b for _, b in P.ZOOM_BLK):
            if parts == "overlay":
                im = overlay(rdir, rt, a["tracks"][0], blk)
            else:
                im = Image.open(os.path.join(rdir, "%s.png" % job["id"])).convert("RGBA")
                c = bits(rdir, rt, a["tracks"], blk)
                if c is not None:
                    im.alpha_composite(c)
            P.finish(job, im, dst if blk == SS else dst[:-4] + "@%d.png" % blk)
        return
    P.process(job, rdir, odir)


def main():
    rdir, odir = sys.argv[1], sys.argv[2]
    only = set(sys.argv[3:])
    os.makedirs(odir, exist_ok=True)
    for job in jobs.JOBS:
        if job["model"] != "infra_mono" or (only and str(job["id"]) not in only):
            continue
        if kind_of(job) == "overlay" or os.path.exists(os.path.join(rdir, "%s.png" % job["id"])):
            process(job, rdir, odir)
            print("post", job["id"])


if __name__ == "__main__":
    main()
