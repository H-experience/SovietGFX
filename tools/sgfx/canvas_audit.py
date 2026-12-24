#!/usr/bin/env python3
"""canvas_audit.py [RENDERDIR] - sprites cut by the render canvas.

With RENDERDIR: every RENDERDIR/<id>.png render whose opaque pixels touch the image border.
Without: every committed sprite (meta) whose 4x rect reaches the border of the canvas its job renders on
now (jobs.canvas) or of the old 160 x 320 canvas (sprites rendered before the tall canvas came in).
Jobs that pad or move their rect (rect=, unify, child_of) are skipped there."""
import glob, json, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import jobs

ROOT = os.path.dirname(os.path.dirname(HERE))


def renders(d):
    bad = []
    for f in sorted(glob.glob(os.path.join(d, "*.png"))):
        a = np.asarray(Image.open(f).convert("RGBA"))[..., 3] > 8
        if not a.any():
            continue
        sides = [s for s, v in (("top", a[0].any()), ("bottom", a[-1].any()), ("left", a[:, 0].any()), ("right", a[:, -1].any())) if v]
        if sides:
            bad.append((os.path.basename(f)[:-4], a.shape[1] // 4, a.shape[0] // 4, sides))
    return bad


def committed():
    byid = {str(j["id"]): j for j in jobs.JOBS}
    bad = []
    for f in sorted(glob.glob(os.path.join(ROOT, "sprites/soviet/meta/*.json"))):
        sid = os.path.basename(f)[:-5]
        j = byid.get(sid)
        if not j or j.get("rect") or j.get("unify") or j.get("child_of") or j["model"] in ("empty",):
            continue
        m = json.load(open(f))
        if "z4" not in m:
            continue
        w, h, xo, yo = m["z4"][:4]
        for W, H in {jobs.canvas(j), jobs.CANVAS}:
            L, T = xo + 4 * (W // 2 - 1), yo + 4 * (H // 2)
            sides = [s for s, v in (("top", T <= 0), ("bottom", T + h >= 4 * H), ("left", L <= 0), ("right", L + w >= 4 * W)) if v]
            if sides:
                bad.append((sid, j["model"], (W, H), sides))
                break
    return bad


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    out = renders(sys.argv[1]) if len(sys.argv) > 1 else committed()
    for b in out:
        print(*b)
    print(len(out), "cut by the canvas")
