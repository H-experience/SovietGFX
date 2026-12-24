#!/usr/bin/env python3
"""black_scan.py [--dir SPRITES] [--min N] [--all | ID ...] - count near-black pixels (every channel <= 8, alpha > 200)
in the 4x sprites of the industries, objects, airports and docks (default) or of all sprites.

Faces of two overlapping boxes in the same plane shade pure black in Cycles (each hides the light from the other);
models/industry.py decoplanar() moves them apart. Real dark things (tyres, coal, openings) come out lighter than this.
Prints "id count share kind" sorted by count, then the totals. --dir compares another tree (e.g. an old z4 folder)."""
import sgfx_env; sgfx_env.help(__doc__)
import os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import jobs

args = sys.argv[1:]


def opt(name, default):
    if name in args:
        i = args.index(name)
        v = args[i + 1]
        del args[i:i + 2]
        return v
    return default


d = opt("--dir", os.path.join(HERE, "..", "..", "sprites", "soviet", "z4"))
least = int(opt("--min", 12))
every = "--all" in args
ids = {a for a in args if a != "--all"}
rows, total, px, seen = [], 0, 0, set()
for j in jobs.JOBS:
    sid = str(j["id"])
    if sid in seen or (ids and sid not in ids) or (not ids and not every and j["model"] not in ("industry", "climate_industry")):
        continue
    f = os.path.join(d, sid + ".png")
    if not os.path.exists(f):
        continue
    seen.add(sid)
    a = np.asarray(Image.open(f).convert("RGBA"))
    op = a[..., 3] > 200
    black = op & (a[..., :3].max(-1) <= 8)
    fm = os.path.join(d, sid + "_m.png")           # company-colour pixels take their colour from the mask
    if os.path.exists(fm):
        m = np.asarray(Image.open(fm))
        if m.shape == black.shape:
            black &= m == 0
    n = int(black.sum())
    total, px = total + n, px + int(op.sum())
    if n >= least:
        rows.append((n, sid, 100.0 * n / max(1, op.sum()), j.get("args", {}).get("kind", j["model"])))
for n, sid, p, k in sorted(rows, reverse=True):
    print("%7s %6d %6.2f%%  %s" % (sid, n, p, k))
print("sprites %d, with >= %d near-black pixels: %d, near-black pixels in all: %d of %d (%.3f%%)"
      % (len(seen), least, len(rows), total, px, 100.0 * total / max(1, px)))
