#!/usr/bin/env python3
"""stale_ground.py [--find REV] - is any copy of a ground tile, baked into another sprite, out of date?

Roads, track, crossings, tunnel portals, airport lawns ... contain pixels of the ground sprites (docs/THEMING.md section 6).
Without arguments: every sprite that is known to hold a ground copy (jobs with ground=, plus grass_half.py's
airport grounds) is compared at the same screen spot with the current ground sprite, at 1x, 2x and 4x.
It lists each sprite's share of pixels identical to its ground and, with REV (a commit from before the repaint), the share
identical to that old ground: a stale copy shows old pixels and hardly any new ones. Tunnel portals are
compared by averaged colour (only with REV).
--find REV: look for unknown dependents. Every sprite of the set is compared with every ground sprite as it was in REV;
whatever still has a good share of REV's exact pixels, although that ground has changed since, is listed.
Plots, yards and lawns (lots_spec.py) are composed again in memory and compared exactly (lots.py --check).
Exit code 1 if anything is stale.
"""
import io, json, os, subprocess, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import jobs, grass_half

S = "sprites/soviet/"
GROUND_MODELS = ("terrain_ground", "climate_ground")
ZOOMS = ("z1", "z2", "z4")
_c = {}


def _file(rel, rev):
    if rev is None:
        f = os.path.join(ROOT, rel)
        return open(f, "rb").read() if os.path.exists(f) else None
    r = subprocess.run(["git", "show", "%s:%s" % (rev, rel)], cwd=ROOT, capture_output=True)
    return r.stdout if r.returncode == 0 else None


def sprite(sid, z, rev=None):
    """(rgba int array, x offset, y offset) or None."""
    key = (sid, z, rev)
    if key not in _c:
        im, m = _file(S + "%s/%s.png" % (z, sid), rev), _file(S + "meta/%s.json" % sid, rev)
        _c[key] = None
        if im and m and z in json.loads(m):
            v = json.loads(m)[z]
            _c[key] = np.asarray(Image.open(io.BytesIO(im)).convert("RGBA")).astype(np.int16), v[2], v[3]
    return _c[key]


def same(a, b):
    """(pixels of a that equal b's at the same screen spot, pixels where both are opaque)"""
    A, ax, ay = a
    B, bx, by = b
    x0, y0 = max(ax, bx), max(ay, by)
    x1, y1 = min(ax + A.shape[1], bx + B.shape[1]), min(ay + A.shape[0], by + B.shape[0])
    if x1 <= x0 or y1 <= y0:
        return 0, 0
    P, Q = A[y0 - ay:y1 - ay, x0 - ax:x1 - ax], B[y0 - by:y1 - by, x0 - bx:x1 - bx]
    o = (P[..., 3] > 0) & (Q[..., 3] > 0)
    return int((o & (P[..., :3] == Q[..., :3]).all(-1)).sum()), int(o.sum())


def _mask(a, b):
    """Bool image of a: opaque pixels that equal b's at the same screen spot."""
    A, ax, ay = a
    B, bx, by = b
    out = np.zeros(A.shape[:2], bool)
    x0, y0 = max(ax, bx), max(ay, by)
    x1, y1 = min(ax + A.shape[1], bx + B.shape[1]), min(ay + A.shape[0], by + B.shape[0])
    if x1 > x0 and y1 > y0:
        P, Q = A[y0 - ay:y1 - ay, x0 - ax:x1 - ax], B[y0 - by:y1 - by, x0 - bx:x1 - bx]
        out[y0 - ay:y1 - ay, x0 - ax:x1 - ax] = (Q[..., 3] > 0) & (P[..., :3] == Q[..., :3]).all(-1)
    return out


def ground_ids():
    return [j["id"] for j in jobs.JOBS if j["model"] in GROUND_MODELS]


def known():
    out = [(j["id"], j["ground"]) for j in jobs.JOBS if "ground" in j and not is_portal(j)]
    return out + [(s, grass_half.GRASS) for s in (94013, 94014)]


# ground under each set of water edges (climate_water.VARIANTS, water_gen): first sprite of the ground set
BANKS = {"river": 3981, "canal": 3981, "tundra": 103981, "snowquarter": 4493, "snowhalf": 4512, "snowthree": 4531, "snow": 4550,
         "steppe": 203981, "desert": 204550}


def banks(rev):
    """River banks (sprites/soviet/water, by name): pixels within 1 of the ground of the same slope, now and as in rev."""
    bad = 0
    d = os.path.join(ROOT, S, "water", "z4")
    for land, first in BANKS.items():
        sets = json.load(open(os.path.join(ROOT, S, "water", "sets.json" if land == "river" else "climate_sets.json")))
        now = old = tot = 0
        for name, _, info in sets.get("river" if land == "river" else "river_" + land, []):
            k = int(name.split("_")[-2])
            v = info.get("4") or info.get(4)
            im = np.asarray(Image.open(os.path.join(d, name + ".png")).convert("RGBA")).astype(np.int16), v[2], v[3]
            for r in (None, rev):
                b = sprite(first + k, "z4", r)
                x, y = im[1] - b[1], im[2] - b[2]
                w, h = im[0].shape[1], im[0].shape[0]
                q = b[0][y:y + h, x:x + w]
                if q.shape != im[0].shape:
                    raise SystemExit("bank %s does not lie on its ground sprite" % name)
                n = int(((im[0][..., 3] > 0) & (np.abs(q - im[0])[..., :3].max(-1) <= 1)).sum())
                now, old = (now + n, old) if r is None else (now, old + n)
            tot += int((im[0][..., 3] > 0).sum())
        if tot:
            stale = old > now or now < 0.05 * tot
            bad += stale
            print("banks %-12s on %6d: %4.1f %% of the pixels are the ground of today, %4.1f %% the old one %s" %
                  (land, first, 100 * now / tot, 100 * old / tot, "STALE" if stale else ""))
    return bad


def is_portal(job):
    return "infra_tunnel" in (job["model"], job.get("args", {}).get("model"))


def _blur(a, r=6):
    """Colour averaged over (2 r + 1)^2 opaque pixels."""
    w = (a[..., 3] > 0).astype(float)
    v = np.dstack([a[..., :3] * w[..., None], w])
    c = np.pad(v, ((r + 1, r), (r + 1, r), (0, 0))).cumsum(0).cumsum(1)
    k = 2 * r + 1
    t = c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]
    return t[..., :3] / np.maximum(t[..., 3:], 1e-9)


def portals(rev):
    """Portals show the ground through a render, never pixel for pixel: compare averaged colours at 4x instead. Stale =
    clearly more pixels fit the ground as it was in rev than fit the ground of today."""
    bad = 0
    for j in jobs.JOBS:
        if not is_portal(j) or "ground" not in j:
            continue
        a, g = sprite(j["id"], "z4"), sprite(j["ground"], "z4")
        o = sprite(j["ground"], "z4", rev)
        A = _blur(a[0])
        n = []
        for b in (g, o):
            dx, dy = b[1] - a[1], b[2] - a[2]
            B = np.full(A.shape, 999.0)
            y0, x0 = max(0, dy), max(0, dx)
            y1, x1 = min(A.shape[0], dy + b[0].shape[0]), min(A.shape[1], dx + b[0].shape[1])
            B[y0:y1, x0:x1] = _blur(b[0])[y0 - dy:y1 - dy, x0 - dx:x1 - dx]
            n.append(int(((np.abs(A - B).max(-1) < 5) & (a[0][..., 3] > 0)).sum()))
        stale = n[1] > 1.2 * n[0] + 200
        bad += stale
        print("portal %6d on %6d: %6d px fit the ground of today, %6d the old one %s" % (j["id"], j["ground"], *n, "STALE" if stale else ""))
    return bad


def check(rev):
    bad = 0
    rows = []
    for sid, g in known():
        for z in ZOOMS:
            a, b = sprite(sid, z), sprite(g, z)
            if a is None or b is None:
                continue
            n, t = same(a, b)
            old = same(a, sprite(g, z, rev))[0] if rev else 0
            stale = old > n and old > 0.02 * max(t, 1)
            bad += stale
            rows.append((n / max(t, 1), old / max(t, 1), sid, g, z, "STALE" if stale else ""))
    rows.sort()
    print("%d sprite levels with a baked ground, %d stale; the lowest shares of current ground pixels:" % (len(rows), bad))
    print("  now   old   sprite  ground zoom")
    for r in rows[:25]:
        print("%5.3f %5.3f  %6d  %6d  %s %s" % r)
    bad += subprocess.run([sys.executable, os.path.join(HERE, "lots.py"), "--check"]).returncode
    return bad + (portals(rev) + banks(rev) if rev else 0)


def find(rev):
    grounds = [g for g in ground_ids() if sprite(g, "z1", rev)]
    changed = [g for g in grounds if not np.array_equal(sprite(g, "z1", rev)[0], sprite(g, "z1")[0])]
    skip = set(ground_ids())
    print("%d ground sprites, %d changed since %s" % (len(grounds), len(changed), rev))
    # coincidences: a pixel counts only if the ground has clearly another colour at that spot now
    olds = []
    for g in changed:
        o, n = sprite(g, "z1", rev), sprite(g, "z1")
        if o[0].shape == n[0].shape:
            A = o[0].copy()
            A[np.abs(o[0] - n[0])[..., :3].max(-1) <= 2, 3] = 0
            olds.append((g, (A, o[1], o[2])))
    bad = 0
    for j in jobs.JOBS:
        sid = j["id"]
        a = None if sid in skip else sprite(sid, "z1")
        if a is None:
            continue
        best = max((same(a, o)[0], g) for g, o in olds)
        if best[0] > 12:                         # leave out what today's grounds explain, and look again
            left = a[0].copy()
            for g in grounds:
                left[_mask(a, sprite(g, "z1")), 3] = 0
            best = max((same((left, a[1], a[2]), o)[0], g) for g, o in olds)
        if best[0] > 30:                         # (fewer is chance: mud and sand along a waterline)
            bad += 1
            print("OLD GROUND in %d (%s %s): %d pixels of old %d" % (sid, j["model"], j.get("args", {}).get("kind", ""), best[0], best[1]))
    print("%d sprites with old ground pixels" % bad)
    return bad


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    a = sys.argv[1:]
    sys.exit(1 if (find(a[1]) if a[:1] == ["--find"] else check(a[0] if a else None)) else 0)
