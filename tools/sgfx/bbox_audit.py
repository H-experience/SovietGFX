#!/usr/bin/env python3
"""bbox_audit.py [--zoom 1|2|4] [ID ...] - pixels of our parent sprites outside their OpenTTD bounding box.

OpenTTD sorts parent sprites by bounding box only. Two boxes that are apart along one axis but not the
other (e.g. a roof above, a train in front) have no defined order; that is harmless as long as each
sprite stays inside the screen projection of its own box, because then they never overlap. Pixels
outside the projection can overlap such a neighbour, and partial redraws then paint the pair in a
different order than a full redraw: flicker. Prints, per sprite with a known box (station_land.h,
track_land.h, road_land.h, rail_cmd.cpp fences), how many opaque pixels lie outside the projection
(1 px tolerance) and where (L/R/T/B = how far beyond on each side), next to OpenGFX's own sprite.
"""
import json, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import sheet, infra_sprites

# id: (extent x, y, z) of the box; the sprite is drawn at the box origin
BOX = {}
for sid, e in ((1301, (16, 1, 4)), (1302, (1, 16, 4)), (1303, (1, 1, 4)), (1304, (1, 1, 4)), (1305, (16, 1, 4)),
               (1306, (1, 16, 4)), (1307, (16, 1, 4)), (1308, (1, 16, 4))):
    BOX[sid] = e
for sid, e in ((1069, (5, 16, 2)), (1070, (16, 5, 2)), (1071, (5, 16, 2)), (1072, (16, 5, 2)), (1073, (16, 5, 15)),
               (1074, (5, 16, 15)), (1075, (5, 16, 2)), (1076, (16, 5, 7)), (1077, (5, 16, 2)), (1078, (16, 5, 2)),
               (1079, (16, 16, 10)), (1080, (16, 16, 10)), (1081, (16, 16, 10)), (1082, (16, 16, 10))):
    BOX[sid] = e
for sid, e in ((1063, (1, 13, 23)), (1064, (1, 13, 23)), (1065, (13, 1, 23)), (1066, (13, 1, 23)), (1067, (13, 1, 23)),
               (1068, (1, 13, 23)), (1408, (1, 16, 20)), (1409, (1, 16, 20)), (1410, (16, 1, 20)), (1411, (16, 1, 20)),
               (1412, (16, 1, 20)), (1413, (1, 16, 20))):
    BOX[sid] = e
# bay road stops: bus 2696-2707, truck 2712-2723 (A, B, C parts per NE, SE, SW, NW)
BUS = {"A": ((11, 1), (1, 11), (11, 1), (1, 11)), "B": ((3, 16), (16, 3), (3, 16), (16, 3)), "C": ((13, 3), (3, 13), (13, 3), (3, 13))}
TRUCK = {"A": ((13, 1), (1, 13), (13, 1), (1, 13)), "B": ((3, 16), (16, 3), (3, 16), (16, 3)), "C": ((11, 1), (1, 11), (11, 1), (1, 11))}
for base, tab in ((2696, BUS), (2712, TRUCK)):
    for k, part in enumerate("ABC"):
        for i in range(4):
            BOX[base + 4 * k + i] = tab[part][i] + (10,)
for sid in range(1275, 1291):
    BOX[sid] = (1, 1, 6)                     # signals: BB_HEIGHT_UNDER_BRIDGE


def inside(w, h, xo, yo, e, z, tol=1.0):
    ex, ey, ez = e
    ys, xs = np.mgrid[0:h, 0:w]
    px, py = (xs + xo + 0.5) / z, (ys + yo + 0.5) / z
    ok = np.zeros((h, w), bool)
    for dx in (-tol, 0, tol):
        for dy in (-tol, 0, tol):
            u = (px + dx) / 2.0
            lo, hi = np.maximum(0, -u), np.minimum(ex, ey - u)
            q = py + dy
            ok |= (lo <= hi) & (q >= 2 * lo + u - ez) & (q <= 2 * hi + u)
    return ok


def outside(a, xo, yo, e, z):
    h, w = a.shape
    out = a & ~inside(w, h, xo, yo, e, z)
    if not out.any():
        return 0, ""
    # how far beyond the projection's bounding rectangle, roughly, per side
    ex, ey, ez = e
    L, R, T, B = -2 * ex * z, 2 * ey * z, -ez * z, (ex + ey) * z
    ys, xs = np.nonzero(out)
    X, Y = xs + xo, ys + yo
    return int(out.sum()), "L%d R%d T%d B%d" % (max(0, L - X.min()), max(0, X.max() + 1 - R), max(0, T - Y.min()), max(0, Y.max() + 1 - B))


def main():
    a = sys.argv[1:]
    z = 1
    if a and a[0] == "--zoom":
        z = int(a[1]); a = a[2:]
    ids = [int(x) for x in a] or sorted(BOX)
    s = infra_sprites.sprites()
    for sid in ids:
        e = BOX[sid]
        mp = os.path.join(ROOT, "sprites/soviet/meta/%d.json" % sid)
        if not os.path.exists(mp):
            continue
        m = json.load(open(mp))
        w, h, xo, yo, _ = m["z%d" % z]
        al = np.asarray(Image.open(os.path.join(ROOT, "sprites/soviet/z%d/%d.png" % (z, sid))).convert("RGBA"))[..., 3] > 24
        n, where = outside(al, xo, yo, e, z)
        on, owhere = 0, ""
        if sid in s:
            og = sheet.crop(s[sid])
            on, owhere = outside(np.asarray(og)[..., 3] > 0, s[sid][5], s[sid][6], e, 1)
        flag = "  <-- more than OpenGFX" if n > max(10, 2 * on * z * z) else ""
        print("%5d box %-11s ours %5d px out %-18s OpenGFX %4d px out %-18s%s" % (sid, "x".join(map(str, e)), n, where, on, owhere, flag))


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
