#!/usr/bin/env python3
"""station_sheet.py OUT.png [--rt 0|82|164] [--z 1|2|4] [--cc blue|orange|red|white] [--raw] [--sov DIR] SPEC ... - whole stations from
the sprites, as the game lays them out, in a second and without a build.

SPEC: AXIS:PLATFORMSxLENGTH[:one][:empty], for example x:4x5 y:1x3:empty x:8x5:one. "one": every platform built on its own, as many
players do (each gets the building in its middle). "empty": no trains. --rt: 82 monorail, 164 maglev. --raw: without finish.py's grade.
--sov DIR: another sprites/soviet folder (the old sprites). The layouts are RailStationTileLayout (station_cmd.cpp, docs/guide/sprite-map.md)."""
import sgfx_env; sgfx_env.help(__doc__)
import json, os, sys
import numpy as np
from PIL import Image
import finish

a = sys.argv[1:]
opt = lambda k, d: (a.pop(a.index(k) + 1), a.remove(k))[0] if k in a else d
flag = lambda k: k in a and (a.remove(k) or True)
RT, Z, CC = int(opt("--rt", 0)), int(opt("--z", 4)), opt("--cc", "blue")
SOV = opt("--sov", os.path.join(finish.ROOT, "sprites", "soviet"))
RAW = flag("--raw")
RAMP = {"blue": ((8, 24, 88), (60, 84, 172)), "orange": ((128, 68, 0), (252, 188, 40)), "red": ((104, 4, 0), (244, 72, 60)),
        "white": ((120, 120, 120), (252, 252, 252))}[CC]
BG = np.array((82, 100, 58), float)


def layout(plats, length, one):
    """gfx per (platform, position along the track): 0 bare, 2 building, 4 pillars rear + roof A, 6 pillars front + roof B."""
    if one:
        return [layout(1, length, False)[0] for _ in range(plats)]
    g = {}
    for p in range(plats * length):
        r, k = divmod(p, length)
        if length == 1:
            v = 2 if p == (plats - 1) // 2 else 0
        elif p < length and plats % 2:
            v = 2 if p == (length - 1) // 2 else 0
        elif length > 4 and k in (0, length - 1):
            v = 0
        else:
            v = 4 if r % 2 == plats % 2 else 6
        g[r, k] = v
    return [[g[r, k] for k in range(length)] for r in range(plats)]


#        rear, front, roof, glass   (offsets from the first station sprite)
PARTS = {("x", 0): (1070, 1072), ("y", 0): (1071, 1069), ("x", 2): (1073, 1072), ("y", 2): (1074, 1069),
         ("x", 4): (1076, 1072, 1079, 1083), ("y", 4): (1077, 1069, 1080, 1084), ("x", 6): (1070, 1078, 1081, 1085),
         ("y", 6): (1071, 1075, 1082, 1086)}
TRACK = {"x": 1012, "y": 1011}
TRAIN = {"x": 2973 + 5, "y": 2973 + 7}                      # the ER2 car, heading SW and SE
cache = {}


def sprite(sid):
    if sid not in cache:
        m = json.load(open(os.path.join(SOV, "meta/%d.json" % sid)))["z%d" % Z]
        p = os.path.join(SOV, "z%d/%d.png" % (Z, sid))
        im = Image.open(p).convert("RGBA")
        if not RAW:
            im = finish.image("sprites/soviet/z%d/%d.png" % (Z, sid), im)
        rgba = np.asarray(im.convert("RGBA"), float)
        if m[4]:
            mk = np.asarray(Image.open(p[:-4] + "_m.png"), int)
            on = (mk >= 0xC6) & (mk <= 0xCD)
            t = np.clip((mk - 0xC6) / 7.0, 0, 1)[..., None]
            c = (np.array(RAMP[0]) * (1 - t) + np.array(RAMP[1]) * t) * rgba[..., :3].max(-1, keepdims=True) / 128
            rgba = rgba.copy()
            rgba[..., :3] = np.where(on[..., None], np.clip(c, 0, 255), rgba[..., :3])
        cache[sid] = rgba, m[2], m[3], m
    return cache[sid]


class Canvas:
    def __init__(self, w, h, ox, oy):
        self.a, self.ox, self.oy = np.ones((h, w, 3)) * BG, ox, oy

    def put(self, sid, x, y, z=0, dark=False, at=None):
        rgba, xo, yo, _ = sprite(sid)
        px, py = self.ox + Z * 2 * (y - x) + xo, self.oy + Z * (x + y - z) + yo
        if at:
            px, py = at[0] + xo, at[1] + yo
        h, w = rgba.shape[:2]
        x0, y0, x1, y1 = max(px, 0), max(py, 0), min(px + w, self.a.shape[1]), min(py + h, self.a.shape[0])
        if x0 < x1 and y0 < y1:
            s, d = rgba[y0 - py:y1 - py, x0 - px:x1 - px], self.a[y0:y1, x0:x1]
            al = s[..., 3:] / 255
            d[:] = d * (1 - 0.35 * (al > 0.5)) if dark else s[..., :3] * al + d * (1 - al)
        return px, py


def station(spec):
    p = spec.split(":")
    ax, (n, ln) = p[0], (int(v) for v in p[1].split("x"))
    g = layout(n, ln, "one" in p)
    nx, ny = (ln, n) if ax == "x" else (n, ln)
    W, H = Z * 32 * (nx + ny + 2) + 8, Z * (16 * (nx + ny + 2) + 34)
    c = Canvas(W, H, Z * 32 * (nx + 1), Z * 40)
    ground, seq = [], []
    for r in range(n):
        for k in range(-1, ln + 1):
            tx, ty = (k, r) if ax == "x" else (r, k)
            c.put(TRACK[ax] + RT if RT == 0 else 1012 + (ax == "y" and -1) + RT, 16 * tx, 16 * ty)
            seq.append((tx + ty, tx, ty, r, k))
    for _, tx, ty, r, k in sorted(seq):
        q = PARTS[ax, g[r][k]] if 0 <= k < ln else ()
        if q:
            c.put(q[0] + RT, 16 * tx, 16 * ty)
        if "empty" not in p and 0 <= k < ln and r % 3 != 2 and k < ln - (r % 2):
            for half in (0, 1):
                u = 16 * k + 4 + 8 * half
                sid = TRAIN[ax]
                c.put(sid, *((u, 16 * ty + 8) if ax == "x" else (16 * tx + 8, u)))
        if q:
            dx, dy = (0, 11) if ax == "x" else (11, 0)
            c.put(q[1] + RT, 16 * tx + dx, 16 * ty + dy)
            if len(q) > 2:
                at = c.put(q[2] + RT, 16 * tx, 16 * ty, 16)
                c.put(q[3] + RT, 0, 0, dark=True, at=at)
    return Image.fromarray(c.a.clip(0, 255).astype("uint8"))


out, ims = a[0], [station(s) for s in a[1:]]
# rows of at most about 2400 px
rows, row = [], []
for i in ims:
    if row and sum(j.width for j in row) + i.width > 2400:
        rows.append(row); row = []
    row.append(i)
rows.append(row)
sheet = Image.new("RGB", (max(sum(i.width for i in r) for r in rows), sum(max(i.height for i in r) for r in rows)), tuple(int(v) for v in BG))
y = 0
for r in rows:
    x = 0
    for i in r:
        sheet.paste(i, (x, y)); x += i.width
    y += max(i.height for i in r)
sheet.save(out)
