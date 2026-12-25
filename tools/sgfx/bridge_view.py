#!/usr/bin/env python3
"""bridge_view.py OUT.png [--types 0,1,4] [--lengths 3,4,5] [--height 1] [--kind rail|road|mono|maglev] [--axis x|y|xy] [--z 1|2|4] [--old REV] [--train ID] - whole bridges
without a build: every bridge type at several lengths, put together from the sprites as the game does it (DrawBridgeMiddle), in the
colours it gives them. --height: levels under the deck (1 = ramps on flat ground; more: sloped heads). --train: a vehicle sprite (X, then
Y view) on every bridge. --old: the sprites of that git revision. One row per type, one column per length. It can't show flicker: that needs the game."""
import sgfx_env; sgfx_env.help(__doc__)
import os, re, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cc_sheet as C, finish

# per type: (middle pieces, recolour of the deck pieces, heads recoloured?); lengths in tiles with both heads
SUS = {"A": (2473, 2469, 2461, 2453, 2463, 2455, 2481, 2477), "B": (2474, 2470, 2462, 2454, 2464, 2456, 2482, 2478),
       "C": (2476, 2472, 2466, 2458, 2468, 2460, 2484, 2480), "D": (2475, 2471, 2465, 2457, 2467, 2459, 2483, 2479),
       "E": (2486, 2485, 2488, 2487, 2490, 2489, 2492, 2491), "F": (2493, 2494, 2495, 2496, 0, 0, 0, 0)}
CAN = {"A": (2509, 2510, 2515, 2516, 2521, 2522, 0, 0), "B": (2507, 2512, 2513, 2518, 2519, 2524, 2525, 2528), "m": (2508, 2511, 2514, 2517, 2520, 2523, 2526, 2527)}
TUB = {"A": (2571, 2572, 2577, 2578, 2561, 2562, 0, 0), "B": (2569, 2574, 2575, 2580, 2559, 2564, 2565, 2568), "m": (2570, 2573, 2576, 2579, 2560, 2563, 2566, 2567)}
TYPES = [({"m": (2546, 2545, 2548, 2547, 2550, 2549, 2552, 2551)}, 0), ({"m": (2493, 2494, 2495, 2496, 2497, 2498, 2505, 2506)}, 0),
         ({"m": (2499, 2500, 2501, 2502, 2503, 2504, 2505, 2506)}, 0), (SUS, 800), (SUS, 0), (SUS, 801), (CAN, 0), (CAN, 796), (CAN, 798),
         ({"m": (2553, 2554, 2555, 2556, 2557, 2558, 2505, 2506)}, 0), (TUB, 0), (TUB, 801), (TUB, 800)]
RANGE = [(3, 99), (3, 4), (3, 7), (4, 12), (5, 99), (5, 99), (5, 9), (5, 10), (5, 11), (3, 4), (4, 99), (4, 99), (4, 99)]
NAMES = ["0 wooden", "1 concrete", "2 arch girder", "3 suspension concrete", "4 suspension steel", "5 suspension yellow", "6 cantilever", "7 cantilever brown",
         "8 cantilever red", "9 girder", "10 tubular", "11 tubular yellow", "12 tubular silicon"]


def ramp(pal):
    """Bridge paint 0x46..0x4F through a recolour sprite of sprites/base/base-0775-recolor.pnml."""
    t = {c: c for c in range(0x46, 0x50)}
    if pal:
        s = open(os.path.join(finish.ROOT, "sprites/base/base-0775-recolor.pnml")).read()
        name = {796: "BROWN", 798: "RED", 800: "CONCRETE", 801: "YELLOW"}[pal]
        b = s[s.index("PALETTE_TO_STRUCT_" + name):]
        b = b[:b.index("}")]
        for m in re.finditer(r"0x(\w\w)(?:\.\.0x(\w\w))?:\s*0x(\w\w)", b):
            lo, hi, to = int(m[1], 16), int(m[2] or m[1], 16), int(m[3], 16)
            for c in range(lo, hi + 1):
                if c in t:
                    t[c] = to + c - lo
    return t


def piece(north, south):
    """CalcBridgePiece: the middle tile's distance to both ends."""
    if north == 1: return "A"
    if south == 1: return "B"
    if north < south: return "D" if north & 1 else "C"
    if north > south: return "C" if south & 1 else "D"
    return "F" if north & 1 else "E"


_cache = {}


def sprite(sid, z, pal):
    if (sid, z, pal) not in _cache:
        m = finish.meta(sid)["z%d" % z]
        a = np.asarray(finish.image("z%d/%s.png" % (z, sid), finish.load("z%d/%s.png" % (z, sid))).convert("RGBA")).copy()
        if m[4]:
            k = np.asarray(finish.load("z%d/%s_m.png" % (z, sid)))
            for c, to in ramp(pal).items():
                s = k == c
                if s.any():
                    a[s, :3] = C.adjust(C.PAL[to], a[s, :3].max(1).astype(int))
        _cache[sid, z, pal] = Image.fromarray(a, "RGBA"), m[2], m[3]
    return _cache[sid, z, pal]


def bridge(im, z, X, Y, typ, n, h, axis, kind, train):
    """Draw a bridge of n tiles with its north head at pixel X, Y."""
    pieces, pal = TYPES[typ]
    kinds = ("rail", "road", "mono", "maglev")
    i, y = kinds.index(kind), axis == "y"
    from jobs_mono import BRIDGES as MONO                     # rail bridge sprite -> (monorail, maglev)
    def rear(ids):
        s = ids[(2 if kind == "road" else 0) + y]
        return MONO[s][i - 2] if i > 1 else s
    def put(sid, t, v, up, pal=pal):
        px, py = ((v - t) if not y else (t - v)) * 2, t + v - up
        s, xo, yo = sprite(sid, z, pal)
        im.alpha_composite(s, (int(X + px * z + xo), int(Y + py * z + yo)))
    order = (("x", True, True), ("x", False, True), ("y", True, True), ("y", False, True), ("x", True, False), ("x", False, False), ("y", True, False), ("y", False, False))
    wood = {("y", False, True): 2541, ("x", False, True): 2542, ("y", True, True): 2543, ("x", True, True): 2544,
            ("y", False, False): 2537, ("x", False, False): 2538, ("x", True, False): 2539, ("y", True, False): 2540}
    def head(south):
        k = (axis, south, h > 1)
        s = wood[k] if typ == 0 else 2437 + order.index(k)
        return s - 8 if kind == "road" and typ == 0 else s + 8 if kind == "road" else MONO[s][i - 2] if i > 1 else s
    base = (h - 1) * 8
    put(head(False), 0, 0, base)
    for t in range(1, n - 1):
        p = piece(t, n - 1 - t)
        ids = pieces.get("m") if len(pieces) == 1 else pieces.get(p) or pieces["m"]
        if len(pieces) == 3:
            ids = pieces["A" if t == 1 else "B" if t == n - 2 else "m"]
        up = h * 8 - 3
        if ids[6]:
            for k in range(h - 1, 1, -1):
                put(ids[6 + y], 16 * t, 3, up - 8 * k)
        if ids[6]:
            for k in range(h - 1, -1, -1):                      # the game draws the lower lift first
                put(ids[6 + y], 16 * t, 12, up - 8 * k)
        put(rear(ids), 16 * t, 0, up)
        if train and t % 2:
            put(train + (0 if y else 2), 16 * t + 8, 8, h * 8, 0)
        if ids[4]:
            put(ids[4 + y], 16 * t, 12, up)
    put(head(True), 16 * (n - 1), 0, base)


def main():
    a = sys.argv[1:]
    out = a.pop(0)
    opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    z, h, kind, train = int(opt("--z", 4)), int(opt("--height", 1)), opt("--kind", "rail"), int(opt("--train", 0))
    types, lens = [int(t) for t in opt("--types", ",".join(map(str, range(13)))).split(",")], [int(t) for t in opt("--lengths", "3,4,5").split(",")]
    with tempfile.TemporaryDirectory() as tmp:
        if "--old" in a:
            import jobs
            C.use(opt("--old", ""), [j["id"] for j in jobs.JOBS if 2437 <= j["id"] < 2593 or 4324 <= j["id"] < 4404 or train <= j["id"] < train + 8], tmp)
        cells = [(ax, n) for ax in opt("--axis", "xy") for n in lens]
        w, hh = [(16 * n * 2 + 40) * z for _, n in cells], (16 * max(lens) + 75 + 8 * h) * z
        im = Image.new("RGBA", (sum(w), hh * len(types)), (92, 104, 66, 255))
        d = ImageDraw.Draw(im)
        for r, t in enumerate(types):
            x = 0
            for (ax, n), ww in zip(cells, w):
                if RANGE[t][0] <= n <= RANGE[t][1]:
                    X = x + (ww - 40 * z if ax == "x" else 40 * z)
                    bridge(im, z, X if ax == "x" else x + 36 * z, r * hh + (45 + 8 * h) * z, t, n, h, ax, kind, train)
                    d.text((x + 4, r * hh + 4), "%s, %d tiles, %s" % (NAMES[t], n, ax.upper()), fill=(255, 255, 255, 255))
                x += ww
        im.convert("RGB").save(out)
        print(out, im.size)


if __name__ == "__main__":
    main()
