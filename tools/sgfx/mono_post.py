#!/usr/bin/env python3
"""mono_post.py RENDERDIR OUTDIR [ID ...] - composite the monorail / maglev sprites (jobs_mono.py).

Like infra_post.py (whose ground compositing and cutting it uses), plus the junction track:
OpenTTD draws a junction ground and then the overlays of its pieces in the order X, Y, Upper, Lower,
Left, Right. A later overlay must not paint its beam's flank (or piers) over the top of a beam drawn
earlier, so each overlay is composed from its layers (mono_layers.py, rendered on demand into
RENDERDIR/mtrk): its top (T) whole, its body (S) without the pixels where an earlier piece's top lies
(the notch, in whole pixels of each zoom level). The junction grounds are the plain ground: whatever
they held of a piece would also show where that piece isn't built. With the earlier piece absent the
notch stays open, so the model keeps it tiny (haunched beams, infra_mono.haunch; mono_check.py counts
it as "open"). Grounds and overlays also get 2x / 4x composites with finer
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
    names = ["%s_%s_%s.png" % (rt, l, p) for rt in ("mono", "monodark", "maglev") for l in "STDCGE" for p in PIECES]
    if not (os.path.exists(sf) and open(sf).read() == stamp and all(os.path.exists(os.path.join(ldir, n)) for n in names)):
        os.makedirs(ldir, exist_ok=True)
        lock = os.path.join(P.ROOT, "qa", ".blender.lock")
        env = dict(os.environ, SGFX_GPU=os.environ.get("SGFX_GPU", "OPTIX"))
        subprocess.run(["flock", lock, P.BLENDER, "-b", "-P", os.path.join(HERE, "mono_layers.py"), "--", ldir],
                       check=True, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        open(sf, "w").write(stamp)
    for rt in ("mono", "monodark", "maglev"):
        for p in PIECES:
            _layers[rt, p] = tuple(Image.open(os.path.join(ldir, "%s_%s_%s.png" % (rt, l, p))).convert("RGBA") for l in "STDCGE")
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


_joined = {}
FAINT = 0.35                                  # how much of its own edges and joints a piece keeps on earlier pieces
# How strongly a piece shows the running lanes of the earlier pieces that may cross it. Full strength joins real crossings
# perfectly, but leaves dark stubs where the other piece isn't built (each sprite serves both cases).
LANE = {"mono": 0.7, "monodark": 0.7, "maglev": 0.5}


def joined_top(rdir, rt, piece):
    """The piece's top for a junction. Where it lies on another piece's top (whether that one is built or not: the sprite
    can't know) it is bare concrete with its own running lanes, the other one's (LANE) and only a trace of
    edge angles, edge lines and joints (FAINT). So the drawing order hardly shows, and the outline runs round the junction.
    Only the pieces drawn before count: a later one paints over this one anyway."""
    if (rt, piece) in _joined:
        return _joined[rt, piece]
    L = layers(rdir)
    C, G, E = L[rt, piece][3:]
    mine = C.getchannel("A")
    before = PIECES[:PIECES.index(piece)]
    others = Image.new("L", C.size, 0)
    for q in before:
        others = ImageChops.lighter(others, L[rt, q][3].getchannel("A"))
    keep = others.point([255 - int(v * (1 - FAINT)) for v in range(256)])
    masked = lambda im, m: Image.merge("RGBA", im.split()[:3] + (ImageChops.multiply(im.getchannel("A"), m),))
    out = C.copy()
    for q in before:
        out.alpha_composite(masked(L[rt, q][4], mine.point([int(v * LANE[rt]) for v in range(256)])))
    out.alpha_composite(G)
    out.alpha_composite(masked(E, keep))
    _joined[rt, piece] = out
    return out


def overlay(rdir, rt, piece, blk):
    S, T, D = layers(rdir)[rt, piece][:3]
    T = joined_top(rdir, rt, piece)
    out = D.copy()
    out.putalpha(ImageChops.multiply(D.getchannel("A"), ImageChops.invert(full_notch(rdir, rt, piece, blk))))
    body = S.copy()
    body.putalpha(ImageChops.multiply(S.getchannel("A"), ImageChops.invert(notch(rdir, rt, piece, blk))))
    out.alpha_composite(body)
    out.alpha_composite(T)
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
        rt = "monodark" if a.get("dark") else a["rt"]
        for blk in (SS,) + tuple(b for _, b in P.ZOOM_BLK):
            if parts == "overlay":
                im = overlay(rdir, rt, a["tracks"][0], blk)
            else:
                im = Image.open(os.path.join(rdir, "%s.png" % job["id"])).convert("RGBA")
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
