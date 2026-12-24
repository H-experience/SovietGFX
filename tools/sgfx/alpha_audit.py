#!/usr/bin/env python3
"""alpha_audit.py [--min N] [ID ranges] - our opaque pixels where OpenGFX's sprite is transparent.

For each sprite (1x 32bpp, alpha > 24, aligned by the origin) counts the pixels that are opaque in ours
but transparent in OpenGFX's sprite of the same id (and the reverse). An overlay that OpenGFX keeps
transparent around the rails must not carry ground in ours: a large "ours only" count on an overlay
or child sprite is a red flag. Default ids: the infrastructure ranges.
"""
import json, os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import sheet, infra_sprites
from overhang_audit import parse_ids

def main():
    a = sys.argv[1:]
    mn = 40
    if a and a[0] == "--min":
        mn = int(a[1]); a = a[2:]
    ids = parse_ids(a[0]) if a else parse_ids("990-1086,1275-1419,2365-2580,2692-2723,4061-4125")
    s = infra_sprites.sprites()
    for sid in sorted(ids):
        mp = os.path.join(ROOT, "sprites/soviet/meta/%d.json" % sid)
        if sid not in s or not os.path.exists(mp):
            continue
        w, h, xo, yo, _ = json.load(open(mp))["z1"]
        ours = np.asarray(Image.open(os.path.join(ROOT, "sprites/soviet/z1/%d.png" % sid)).convert("RGBA"))[..., 3] > 24
        og = np.asarray(sheet.crop(s[sid]))[..., 3] > 0
        _, _, _, ow, oh, oxo, oyo = s[sid]
        L, T = min(xo, oxo), min(yo, oyo)
        R, B = max(xo + w, oxo + ow), max(yo + h, oyo + oh)
        A = np.zeros((B - T, R - L), bool); O = A.copy()
        A[yo - T:yo - T + h, xo - L:xo - L + w] = ours
        O[oyo - T:oyo - T + oh, oxo - L:oxo - L + ow] = og
        only_ours, only_og = int((A & ~O).sum()), int((O & ~A).sum())
        if only_ours >= mn:
            print("%6d  ours-only %5d  ogfx-only %5d  (ours %5d, ogfx %5d)" % (sid, only_ours, only_og, int(A.sum()), int(O.sum())))

if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
