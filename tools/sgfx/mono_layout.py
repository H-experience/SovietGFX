#!/usr/bin/env python3
"""mono_layout.py OUT.png [--rt mono|maglev|rail] [--zoom 1|4] [--bpp 32|8] [--seed N] [--answer]

Connection-clarity test: a small flat map of track tiles put together from the built sprites
(sprites/soviet, as track_sheet.py draws one tile: combined sprite, or junction ground + overlays) on
our grass. The map holds a connected route (straights, curves, a switch, a crossing) and deliberately
broken pieces next to it (pieces ending at an edge where the neighbour has no matching piece, pieces
side by side that do not meet). --answer marks every piece end without a partner with a red dot.
"""
import os, random, sys
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import track_sheet as T

OFF = {"rail": 0, "mono": 82, "maglev": 164}
X, Y, N, S, W, E = T.X, T.Y, T.UPPER, T.LOWER, T.LEFT, T.RIGHT
# edges a piece reaches: NE (x-1), SW (x+1), NW (y-1), SE (y+1)
ENDS = {X: ("NE", "SW"), Y: ("NW", "SE"), N: ("NE", "NW"), S: ("SW", "SE"), W: ("NW", "SW"), E: ("NE", "SE")}
STEP = {"NE": (-1, 0), "SW": (1, 0), "NW": (0, -1), "SE": (0, 1)}
OPP = {"NE": "SW", "SW": "NE", "NW": "SE", "SE": "NW"}
MID = {"NE": (0, 8), "SW": (16, 8), "NW": (8, 0), "SE": (8, 16)}

# the hand-made map: (x, y) -> bits
MAP = {}
def put(x, y, b):
    MAP[(x, y)] = MAP.get((x, y), 0) | b
# a connected loop-ish route: X straight, curve, Y straight, a switch, a crossing
for x in range(1, 5):
    put(x, 1, X)
put(5, 1, S)          # SW end of (5,1)? S joins SW and SE: comes in from NE? no -> deliberately broken corner
put(0, 1, E)          # E joins NE and SE
put(0, 2, Y)
put(0, 3, Y | X)      # crossing
put(1, 3, X)
put(2, 3, X | W)      # switch: W goes NW -> (2,2) SE
put(2, 2, Y)
put(2, 0, Y)          # Y piece with nothing at its SE neighbour's NW? (2,1) has X only: broken
put(3, 3, X)
put(4, 3, X)
put(5, 3, N)          # N joins NE and NW: from (4,3) SW... (5,3) NE edge meets (4,3) SW: connected; NW -> (5,2)
put(5, 2, Y)          # Y at (5,2): its SE meets (5,3) NW: connected; its NW -> (5,1) SE: (5,1) has S (SW, SE): connected
put(6, 1, X)          # (5,1) S's SW meets (6,1) NE: connected
put(7, 1, W)          # W: NW + SW ; NE edge not reached -> (6,1) X SW end broken
put(1, 5, X); put(2, 5, Y); put(3, 5, X); put(4, 5, E); put(5, 5, N); put(6, 5, X | Y)
put(0, 3, 0); put(-1, 3, X)


def tile_sprites(bits, off):
    return [(sid + off, dy) for sid, dy in T.sprites_for(bits)]


def ends(m):
    """Piece ends without a partner across the edge: [(x, y, edge)]."""
    out = []
    for (x, y), b in m.items():
        for bit, es in ENDS.items():
            if not b & bit:
                continue
            for e in es:
                dx, dy = STEP[e]
                nb = m.get((x + dx, y + dy), 0)
                if not any(nb & bb and OPP[e] in ENDS[bb] for bb in ENDS):
                    out.append((x, y, e))
    return out


def main():
    a = sys.argv[1:]
    out = a[0]
    opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    rt, zoom, bpp, seed = opt("--rt", "mono"), int(opt("--zoom", 1)), int(opt("--bpp", 32)), opt("--seed", None)
    m = dict(MAP)
    if seed is not None:
        rnd = random.Random(int(seed))
        m = {}
        for yy in range(7):
            for xx in range(7):
                if rnd.random() < 0.75:
                    m[(xx, yy)] = rnd.choice([X, Y, X, Y, N, S, W, E, X | Y, X | W, Y | N, X | E, Y | S])
    xs = [p[0] for p in m] + [-1]
    ys = [p[1] for p in m] + [-1]
    x0, x1, y0, y1 = min(xs) - 1, max(xs) + 1, min(ys) - 1, max(ys) + 1
    Wd = ((x1 - x0) + (y1 - y0) + 2) * 32 * zoom
    Hd = ((x1 - x0) + (y1 - y0) + 4) * 16 * zoom
    canvas = Image.new("RGBA", (Wd, Hd), (30, 30, 30, 255))
    ox = (x1 - x0 + 1) * 32 * zoom
    oy = 16 * zoom
    pos = lambda x, y: (ox + (y - y0 - (x - x0)) * 32 * zoom, oy + (x - x0 + y - y0) * 16 * zoom)
    order = sorted(((x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)), key=lambda p: (p[0] + p[1], p[0]))
    for (x, y) in order:
        px, py = pos(x, y)
        b = m.get((x, y), 0)
        if b:
            for sid, dy in tile_sprites(b, OFF[rt]):
                T.draw(canvas, px, py, sid, zoom, bpp, dy)
        else:
            T.draw(canvas, px, py, 3981, zoom, bpp)
    if "--answer" in a:
        d = ImageDraw.Draw(canvas)
        for (x, y, e) in ends(m):
            px, py = pos(x, y)
            mx, my = MID[e]
            sx, sy = px + (my - mx) * 2 * zoom, py + (mx + my) * zoom
            r = 2 * zoom
            d.ellipse((sx - r, sy - r - 3 * zoom, sx + r, sy + r - 3 * zoom), fill=(255, 0, 0, 255))
    canvas.save(out)
    print(out, canvas.size)


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
