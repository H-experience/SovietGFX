#!/usr/bin/env python3
"""bridge_joints.py [--check] - no pixel of a bridge's joints in two sprites.

OpenTTD can't sort a bridge's front girder against the southern ramp, nor against the far girder of the next piece:
their boxes don't settle which is in front, so the order depends on what else is redrawn. Where both sprites have a
pixel, it flickers while a vehicle passes. The overlap that closes the seams makes a few such pixels at every joint; this
gives each of them to one sprite, at every zoom level, without opening a hole. Can run any number of times;
infra_build.sh and mono_build.sh run it last. --check only counts and exits 1 if any are left.
"""
import json, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import jobs

SOV = os.path.join(os.path.dirname(os.path.dirname(HERE)), "sprites", "soviet")
LEVELS = (("z4", 4), ("z2", 2), ("z1", 1), ("png", 1))
NEXT = {"A": "BCE", "B": "", "C": "D", "D": "BCE", "E": "BC"}     # suspension: rear pieces that can follow (infra_bridge.py)


def pieces():
    heads, fronts, rears = [], [], []
    for j in jobs.JOBS:
        a = j.get("args", {})
        a = a["args"] if a.get("kind") == "wrap" else a
        if a.get("kind") == "bridge_head" and a.get("south"):
            heads.append((j["id"], a))
        elif a.get("kind") == "bridge_mid" and a.get("part") in ("front", "rear"):
            (fronts if a["part"] == "front" else rears).append((j["id"], a))
    return heads, fronts, rears


def load(sid, z):
    m = json.load(open(f"{SOV}/meta/{sid}.json"))["base" if z == "png" else z]
    im = Image.open(f"{SOV}/{z}/{sid}.png")
    a = np.asarray(im) > 0 if im.mode == "P" else np.asarray(im.convert("RGBA"))[..., 3] > 0
    return a, m


def overlap(a, m, sid, z, dx, dy):
    b, n = load(sid, z)
    out = np.zeros_like(a)
    ys, xs = np.nonzero(b)
    ys, xs = ys + dy + n[3] - m[3], xs + dx + n[2] - m[2]
    k = (ys >= 0) & (xs >= 0) & (ys < a.shape[0]) & (xs < a.shape[1])
    out[ys[k], xs[k]] = True
    return out & a


def cut_out(sid, z, cut):
    for p in (f"{SOV}/{z}/{sid}.png", f"{SOV}/{z}/{sid}_m.png"):
        if not os.path.exists(p):
            continue
        im = Image.open(p)
        if im.mode == "P":
            d = np.array(im)
            d[cut] = 0
            o = Image.fromarray(d, "P")
            o.putpalette(im.getpalette())
            o.save(p, **({"transparency": im.info["transparency"]} if "transparency" in im.info else {}))
        else:
            d = np.array(im.convert("RGBA"))
            d[cut] = 0
            Image.fromarray(d).save(p)


def main():
    check = "--check" in sys.argv
    heads, fronts, rears = pieces()
    total = 0

    def clear(sid, z, cut):
        nonlocal total
        n = int(cut.sum())
        total += n
        if n and not check:
            cut_out(sid, z, cut)

    # DrawBridgeMiddle: the front sprite stands 12 units into its tile, 5 px above the ramp's level, 1x offsets (56, 9);
    # the next far girder is on the front sprite's own level (56, 4)
    for z, k in LEVELS:
        for sid, f in fronts:                                          # 1. against the next piece's far girder
            s = 56 * k * (1 if f["axis"] == "y" else -1)
            a, m = load(sid, z)
            cut = np.zeros_like(a)
            for r, b in rears:
                if b["axis"] == f["axis"] and b["style"] == f["style"] and (not f.get("tile") or b["tile"] in NEXT[f["tile"]]):
                    cut |= overlap(a, m, r, z, s, 4 * k)
            clear(sid, z, cut)
        ends = [(sid, f) for sid, f in fronts if f.get("tile", "B") == "B" and f.get("piece") != "middle"]
        mates = lambda h: [(sid, f) for sid, f in ends if f["axis"] == h["axis"] and (f["style"] == "wood") == bool(h.get("wood"))]
        for sid, h in heads:                                           # 2. the ramp gives way where every front girder covers it
            s = -56 * k * (1 if h["axis"] == "y" else -1)
            a, m = load(sid, z)
            clear(sid, z, np.all([overlap(a, m, i, z, s, -9 * k) for i, _ in mates(h)], 0))
        for sid, f in ends:                                            # 3. what is left goes from the girder
            s = 56 * k * (1 if f["axis"] == "y" else -1)
            a, m = load(sid, z)
            cut = np.zeros_like(a)
            for i, h in heads:
                if (sid, f) in mates(h):
                    cut |= overlap(a, m, i, z, s, 9 * k)
            clear(sid, z, cut)
    print(f"bridge joints: {total} px {'shared by two sprites' if check else 'cleared'}")
    return 1 if check and total else 0


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    sys.exit(main())
