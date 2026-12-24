#!/usr/bin/env python3
"""icons.py [ID ...] - toolbar icons, cursors, the bridge list and the airport previews, made from our own sprites.

    python3 tools/sgfx/icons.py          (then make; a few seconds)

Every icon is a small tile scene put together from the 4x sprites that are in sprites/soviet right now (tile layouts as
in OpenTTD's table/*.h), scaled down to the size of OpenGFX's icon and outlined. So run it again whenever a
depot, station, bridge, tunnel, airport, lighthouse, HQ or dock changed. It needs no Blender.
Company colour and bridge paint (the _m.png masks) are carried over: the game recolours the airport previews by
company and the bridge list by bridge type.

Output: sprites/soviet/{png,z1,z2,z4,meta}/<id> and soviet.pnml. Ids: the base ids below, and 97120-97199 for
those of the extra grf (extra-openttd-gui.pnml, extra-erails.pnml, extra-openttd-airport-preview.pnml).
"""
import glob
import json
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import glow
import palettize as P

SOV, META = P.OUT, P.META
PAL = np.array(P.PAL, float).reshape(256, 3)
RAMPS = {0xCA: range(0xC6, 0xCE), 0x4A: range(0x46, 0x50)}       # mask index: the ramp the game recolours


# ---------------------------------------------------------------- sprites and scenes

_extra = {}


def by_extra(name, n):
    """Our id for the n-th real sprite of an extra-grf file."""
    if not _extra:
        for f in glob.glob(os.path.join(META, "9*.json")):
            e = json.load(open(f)).get("extra")
            for a in ([e] if e and isinstance(e[0], str) else e or []):
                _extra[a[0], a[1]] = int(os.path.basename(f)[:-5])
    return _extra[name, n]


def resolve(ref):
    if isinstance(ref, int):
        return ref
    return by_extra({"A": "extra-openttd-airport.pnml", "G": "extra-openttd-gui.pnml", "W": "extra-openttd-gui.pnml"}[ref[0]], int(ref[1:]))


def load(ref):
    """(RGBA 4x image, mask index image or None, xoff, yoff) of one of our sprites."""
    sid = resolve(ref)
    m = json.load(open(os.path.join(META, "%d.json" % sid)))["z4"]
    im = Image.open(os.path.join(SOV, "z4", "%d.png" % sid)).convert("RGBA")
    mk = Image.open(os.path.join(SOV, "z4", "%d_m.png" % sid)) if m[4] else None
    if mk:
        im, mk = glow.lit(im, mk)                                # an icon's lamps are on, not animated
    return im, mk, m[2], m[3]


class Scene:
    """Sprites at tile positions (1 tile = 16 units, as in the tile layouts), composited at 4x."""

    def __init__(self):
        self.items = []

    def put(self, ref, x=0, y=0, z=0, below=None, top=None):
        """below: keep only the part on the viewer's side of the line y = below on the level z = 0;
        top: and nothing more than that high above this line."""
        self.items.append(((ref, below, top), 4 * 2 * (y - x), 4 * (x + y - z)))
        return self

    def tile(self, tx, ty, ground, seq=()):
        if ground:
            self.put(ground, 16 * tx, 16 * ty)
        for r, x, y in seq:
            self.put(r, 16 * tx + x, 16 * ty + y)
        return self

    def layers(self):
        """(straight RGB float, alpha 0..1, mask index array)"""
        got = []
        for (r, below, top), x, y in self.items:
            im, m, xo, yo = load(r)
            if below is not None or top is not None:
                a = np.asarray(im).copy()
                yy, xx = np.mgrid[0:im.height, 0:im.width]
                a[(yy + yo + y) + (xx + xo + x) / 2 < (8 * below if top is None else 8 * DECK - 4 * top)] = 0
                im = Image.fromarray(a, "RGBA")
            got.append(((im, m, xo, yo), x, y))
        L = min(x + s[2] for s, x, y in got)
        T = min(y + s[3] for s, x, y in got)
        R = max(x + s[2] + s[0].width for s, x, y in got)
        B = max(y + s[3] + s[0].height for s, x, y in got)
        rgb, al, mk = np.zeros((B - T, R - L, 3)), np.zeros((B - T, R - L)), np.zeros((B - T, R - L), int)
        for (im, m, xo, yo), x, y in got:
            a = np.asarray(im, float)
            sa = a[..., 3] / 255
            sl = (slice(y + yo - T, y + yo - T + im.height), slice(x + xo - L, x + xo - L + im.width))
            oa = sa + al[sl] * (1 - sa)
            w = np.where(oa > 0, sa / np.maximum(oa, 1e-6), 0)[..., None]
            rgb[sl] = a[..., :3] * w + rgb[sl] * (1 - w)
            al[sl] = oa
            mk[sl] = np.where(sa > 0.5, np.asarray(m, int) if m else 0, mk[sl])
        return rgb, al, mk


def elevation(lay):
    """An X-axis scene sheared until the axis lies level: a bridge seen from the side, as OpenGFX draws the list."""
    rgb, al, mk = lay
    h, w = al.shape
    ext = w // 2
    o = np.zeros((h + ext, w, 3)), np.zeros((h + ext, w)), np.zeros((h + ext, w), int)
    for x in range(w):                          # NE end (right) is higher on the screen: push it down
        d = x // 2
        for a, b in zip(o, lay):
            a[d:d + h, x] = b[:, x]
    ys = np.where(o[1].max(1) > 0.1)[0]
    return tuple(a[ys[0]:ys[-1] + 1] for a in o)


# ---------------------------------------------------------------- scaling

def crop(lay, box):
    """box = (left, top, right, bottom) as fractions of the opaque part."""
    rgb, al, mk = lay
    ys, xs = np.where(al > 0.1)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    l, t, r, b = box
    s = (slice(int(y0 + (y1 - y0) * t), int(y0 + (y1 - y0) * b)), slice(int(x0 + (x1 - x0) * l), int(x0 + (x1 - x0) * r)))
    return rgb[s], al[s], mk[s]


def fatten(lay, n):
    """Thicken the shapes by n px (4x): thin steel would fade away in a small picture."""
    rgb, al, mk = (np.pad(a, ((n, n), (n, n)) + ((0, 0),) * (a.ndim - 2)) for a in lay)
    for k in range(n):
        R, A_, M_ = rgb.copy(), al.copy(), mk.copy()
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            sa = np.roll(al, (dy, dx), (0, 1))
            on = (sa > 0.4) & (A_ < sa)
            A_ = np.where(on, sa, A_)
            R = np.where(on[..., None], np.roll(rgb, (dy, dx), (0, 1)), R)
            M_ = np.where(on, np.roll(mk, (dy, dx), (0, 1)), M_)
        rgb, al, mk = R, A_, M_
    return rgb, al, mk


def resize(a, size):
    return np.asarray(Image.fromarray(a.astype(np.float32), "F").resize(size, Image.BOX if size[0] <= a.shape[1] else Image.BILINEAR), float)


def shrink(lay, w, h):
    """Scale to w x h. Masked pixels: {index: (share of the pixel, their mean brightness)}."""
    rgb, al, mk = lay
    A = resize(al, (w, h))
    out = np.stack([resize(rgb[..., c] * al, (w, h)) for c in range(3)], -1) / np.maximum(A, 1e-6)[..., None]
    masks = {}
    for i in RAMPS:
        sel = (mk == i) & (al > 0.5)
        if sel.any():
            S = resize(sel.astype(float), (w, h))
            masks[i] = (S / np.maximum(A, 1e-6), resize(rgb[..., 0] * sel, (w, h)) / np.maximum(S, 1e-6))
    # what is masked but too thin to be recoloured keeps the ramp's own colour (it is stored grey)
    if masks:
        true = rgb.copy()
        for i in RAMPS:
            true = np.where((mk == i)[..., None], np.clip(PAL[i] * rgb[..., :1] / 128, 0, 255), true)
        out = np.stack([resize(true[..., c] * al, (w, h)) for c in range(3)], -1) / np.maximum(A, 1e-6)[..., None]
    return out, A, masks


def sharpen(rgb, al, amount):
    """Unsharp mask inside the shape: small pictures need more contrast than the 4x sprite."""
    if not amount:
        return rgb

    def blur(a):
        p = np.pad(a, 1)
        h, w = a.shape
        return sum(p[i:i + h, j:j + w] for i in range(3) for j in range(3)) / 9
    B = np.maximum(blur(al), 1e-6)
    L = np.stack([blur(rgb[..., c] * al) / B for c in range(3)], -1)
    return np.clip(rgb + amount * (rgb - L), 0, 255)


ARROW = [(0.7, 0.6), (0.7, 14.2), (3.9, 11.4), (6.3, 16.6), (9.0, 15.4), (6.7, 10.4), (11.2, 10.2)]


def arrow(z):
    k = 8
    im = Image.new("RGBA", (13 * z * k, 18 * z * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    p = [(x * z * k, y * z * k) for x, y in ARROW]
    d.line(p + p[:2], fill=(24, 18, 10, 255), width=int(1.5 * z * k), joint="curve")
    d.polygon(p, fill=(240, 160, 32, 255))
    lit = [p[0], p[1], (p[2][0] * 0.75, p[2][1] * 0.95)]
    d.polygon(lit, fill=(255, 206, 96, 255))
    return im.convert("RGBa").resize((13 * z, 18 * z), Image.BOX).convert("RGBA")


def compose(lay, size, area, z, outline, gain, sharp):
    """One zoom of an icon: the picture fitted into area = (x, y, w, h), standing on its bottom edge."""
    W, H = size
    x, y, w, h = area
    o = 1 if outline else 0
    ih, iw = lay[1].shape
    f = min((w - 2 * o) / iw, (h - 2 * o) / ih) * z
    pw, ph = max(1, round(iw * f)), max(1, round(ih * f))
    rgb, al, masks = shrink(lay, pw, ph)
    rgb = sharpen(rgb, al, sharp)
    if outline:                                  # stronger colours and contrast than on the map: a sign, not a view
        grey = rgb.mean(-1, keepdims=True)
        rgb = 118 + (grey + (rgb - grey) * 1.7 - 118) * 1.3
    rgb = np.clip(rgb * gain, 0, 255)
    px, py = round(x * z + (w * z - pw) / 2), round((y + h - o) * z) - ph
    RGB, A, V, M = np.zeros((H * z, W * z, 3)), np.zeros((H * z, W * z)), np.zeros((H * z, W * z)), np.zeros((H * z, W * z), int)
    s = (slice(py, py + ph), slice(px, px + pw))
    RGB[s], A[s] = rgb, al
    for i, (share, val) in masks.items():
        on = share >= 0.4
        M[s] = np.where(on & (al > 0.35), i, M[s])
        V[s] = np.where(on, np.clip(val * gain, 0, 255), V[s])
    if outline:                                                       # dark rim, or it drowns in the green buttons
        big = np.asarray(Image.fromarray((A * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3 if z < 4 else 5)), float) / 255
        rim = np.clip(big * 0.85, 0, 1)
        oa = A + rim * (1 - A)
        RGB = (RGB * A[..., None] + np.array([22, 20, 18]) * (rim * (1 - A))[..., None]) / np.maximum(oa, 1e-6)[..., None]
        A = oa
    return RGB, A, V, M


def near8(rgb):
    return NEAR((int(rgb[0]), int(rgb[1]), int(rgb[2])))


NEAR = P.nearest_factory([i for i in range(256) if i not in P.NOT_FOR_ART and i not in P.CC and i not in RAMPS[0x4A]])


def write(sid, size, extra, cursor, lay, area, outline, gain, sharp):
    W, H = size
    m = {"base": [W, H, 0, 0, "NOCROP"]}
    if extra:
        m["extra"] = list(extra)
    for z in (4, 2, 1):
        RGB, A, V, M = compose(lay, size, area, z, outline, gain, sharp if z < 4 else sharp * 0.4)
        out = np.zeros((H * z, W * z, 4), np.uint8)
        a = np.where(A < 0.12, 0, np.where(A > 0.8, 1, A))
        out[..., :3] = np.where((M > 0)[..., None], V[..., None], RGB).round()
        out[..., 3] = (a * 255).round()
        out[a == 0] = 0
        M = np.where(a > 0.3, M, 0)
        im = Image.fromarray(out, "RGBA")
        if cursor:
            ar = arrow(z)
            im.alpha_composite(ar)
            aa = np.zeros(M.shape, bool)
            aa[:ar.height, :ar.width] = np.asarray(ar)[..., 3] > 60
            M = np.where(aa, 0, M)
        im.save(os.path.join(SOV, "z%d" % z, "%d.png" % sid))
        mf = os.path.join(SOV, "z%d" % z, "%d_m.png" % sid)
        if M.any():
            k = Image.fromarray(M.astype(np.uint8), "P")
            k.putpalette(P.PAL)
            k.save(mf, transparency=0)
        elif os.path.exists(mf):
            os.remove(mf)
        m["z%d" % z] = [W * z, H * z, 0, 0, bool(M.any())]
    px, idx = np.asarray(im), np.zeros((H, W), np.uint8)
    for y in range(H):
        for x in range(W):
            if px[y, x, 3] >= 110:
                if M[y, x]:
                    want = PAL[M[y, x]] * px[y, x, 0] / 128
                    idx[y, x] = min(RAMPS[M[y, x]], key=lambda i: ((PAL[i] - want) ** 2).sum())
                else:
                    idx[y, x] = near8(px[y, x])
    b = Image.fromarray(idx, "P")
    b.putpalette(P.PAL)
    b.save(os.path.join(SOV, "png", "%d.png" % sid), transparency=0)
    json.dump(m, open(os.path.join(META, "%d.json" % sid), "w"))


# ---------------------------------------------------------------- the scenes

def rail_depot(off=0):
    return Scene().put(1063 + off, 2, 2).put(1064 + off, 13, 2)


def road_depot():
    return Scene().put(1408, 0, 0).put(1409, 15, 0)


def station():
    s = Scene()
    for t, (rear, front) in enumerate(((1070, 1072), (1073, 1072))):
        s.tile(t, 0, 1012, [(rear, 0, 0)])
    s.put(2973 + 1, 13, 8).put(2973 + 5, 21, 8)                      # an ER2 at the platform
    for t in (0, 1):
        s.put(1072, 16 * t, 11)
    return s


def tunnel(base):
    """The portal whose mouth faces the viewer (into the hill to the NW)."""
    return Scene().put(base + 6).put(base + 7, 15, 15)


DECK = 12.5


def bridge(pieces, top=None):
    """top: height of the bridge above its deck; what sticks out higher are the cross braces to the far side.
    pieces: per tile (rear and floor, front, pillar) for the X axis, from the NE end."""
    s = Scene()
    for t, (rear, front, pil) in enumerate(pieces):
        if pil:
            s.put(pil, 16 * t, 12, 0, below=DECK)
    for t, (rear, front, pil) in enumerate(pieces):
        s.put(rear, 16 * t, 0, 0, below=DECK)          # the deck's edge only: from the side one sees no floor
    for t, (rear, front, pil) in enumerate(pieces):
        if front:
            s.put(front, 16 * t, 12, 0, top=top)
    return s


def ship_depot():
    return Scene().put(4075, 16, 0).put(4072, 0, 15).put(4070, 16, 15)


def hq():
    s = Scene().put(2625).put(2629, 16, 0).put(2627, 0, 16)
    return s.put(2626).put(2630, 16, 0).put(2628, 0, 16).put(2631, 16, 16)


def airport(name):
    s, tiles = Scene(), json.load(open(os.path.join(HERE, "icon_airports.json")))[name]
    for x, y, g, seq in tiles:
        s.put(g, 16 * x, 16 * y)
        for k, dx, dy, dz, r in seq:
            if k == "G":
                s.put(r, 16 * x + dx, 16 * y + dy, dz)
    for x, y, g, seq in sorted(tiles, key=lambda t: t[0] + t[1]):
        for k, dx, dy, dz, r in sorted(seq, key=lambda q: q[1] + q[2]):
            if k == "L":
                s.put(r, 16 * x + dx, 16 * y + dy, dz)
    return s


A, C, D, B = (2473, 2463, 2481), (2476, 2468, 2484), (2475, 2467, 2483), (2474, 2464, 2482)
WOOD, ARCH, CONCRETE, GIRDER = (2546, 2550, 2552), (2499, 2503, 2505), (2493, 2497, 2505), (2553, 2557, 2505)
CANT = [(2509, 2521, 0), (2508, 2520, 2526), (2507, 2519, 2525)]
TUBE = [(2571, 2561, 0), (2570, 2560, 2566), (2569, 2559, 2565)]
TOP = {2594: 32, 2595: 18.5, 2599: 15.5, 2600: 20}
BRIDGES = {2594: [A, B], 2595: CANT, 2596: [WOOD] * 2, 2597: [ARCH] * 2, 2598: [CONCRETE] * 2, 2599: [GIRDER] * 2, 2600: TUBE}

GUI, ELR, AIR = "extra-openttd-gui.pnml", "extra-erails.pnml", "extra-openttd-airport-preview.pnml"
AIRPORTS = ("country", "city", "heliport", "metropolitan", "international", "commuter", "helidepot", "intercontinental", "helistation")
WHOLE = (0, 0, 1, 1)


def icons():
    """[(id, (w, h), extra, cursor, scene function, crop, options)]"""
    out = []

    def add(sid, size, scene, crop_=WHOLE, extra=None, cursor=False, **kw):
        out.append((sid, size, extra, cursor, scene, crop_, kw))

    def pair(tool, cur, scene, crop_=WHOLE, wide=False, **kw):
        """Toolbar button (20 x 20, or 40 x 20) and cursor (32 x 32). An id or (id, extra grf file, n)."""
        for t, size, c in ((tool, (40 if wide else 20, 20), False), (cur, (32, 32), True)):
            for one in t if isinstance(t, list) else [t]:
                sid, ex = (one[0], one[1:]) if isinstance(one, tuple) else (one, None)
                add(sid, size, scene, crop_, ex, c, **kw)

    pair([1294, (97120, GUI, 61)], [1296, (97121, GUI, 62)], rail_depot)
    pair((97122, GUI, 67), (97123, GUI, 68), lambda: rail_depot(82))
    pair((97124, GUI, 73), (97125, GUI, 74), lambda: rail_depot(164))
    pair(1295, 1297, road_depot)
    pair(1298, 1300, station, wide=True)
    add(1299, (20, 20), station, (0.45, 0, 1, 0.75))
    pair([2430, (97126, ELR, 44)], [2434, (97127, ELR, 45)], lambda: tunnel(2365), (0.1, 0, 1, 1))
    pair(2429, 2433, lambda: tunnel(2389), (0.1, 0, 1, 1))
    pair(2431, 2435, lambda: tunnel(2373), (0.1, 0, 1, 1))
    pair(2432, 2436, lambda: tunnel(2381), (0.1, 0, 1, 1))
    pair(749, 2725, lambda: Scene().put(2705, 13, 3).put(3476 + 3, 19, 13))      # shelter and bus, no yard: it is all grey
    pair(750, 2726, lambda: Scene().put(2717, 0, 0).put(3100 + 3, 16, 7))         # loading ramp and lorry
    pair(748, 721, ship_depot)
    pair(744, 2724, lambda: Scene().put(2650, 2, 0).put(2651, 3, 19).put(3741 + 5, 22, 12), wide=True)
    pair(746, 3668, lambda: Scene().put(2728, 4, 0).put(2732, 4, 16))
    add(720, (32, 32), hq, (0, 0, 1, 0.62), cursor=True)
    pair(4085, 4088, lambda: Scene().put(2602))
    pair(4086, 4089, lambda: Scene().put(2601), (0.1, 0.35, 0.9, 1), fat=2)
    pair((97128, GUI, 76), (97129, GUI, 77), lambda: Scene().put("W78", 0, 0))
    for sid, pieces in BRIDGES.items():
        add(sid, (43, 20), lambda p=pieces, h=TOP.get(sid): bridge(p, h), side=True, fat=2)
    add(2593, (52, 32), lambda: bridge(BRIDGES[2594], TOP[2594]), cursor=True, side=True, fat=2)
    for n, name in enumerate(AIRPORTS):
        add(97130 + n, (230, 140), lambda a=name: airport(a), extra=(AIR, n), plain=True)
    return out


def main():
    only = {int(a) for a in sys.argv[1:]}
    cache = {}
    for sid, size, extra, cursor, scene, crop_, kw in icons():
        if only and sid not in only:
            continue
        lay = scene().layers()
        if kw.get("side"):
            lay = elevation(lay)
        lay = crop(lay, crop_)
        if kw.get("fat"):
            lay = fatten(lay, kw["fat"])
        W, H = size
        if kw.get("plain"):                       # airport previews: at most the game's own size, centred
            ih, iw = lay[1].shape
            k = min(1.0, (W - 6) / (iw / 4), (H - 6) / (ih / 4))
            w, h = iw / 4 * k, ih / 4 * k
            area, outline, gain, sharp = ((W - w) / 2, (H - h) / 2, w, h), False, 1.0, 0.25
        else:
            area = (8 if W == 32 else 4, 9, W - (8 if W == 32 else 4), H - 9) if cursor else (0, 0, W, H)
            outline, gain, sharp = True, 1.12, 0.55
        write(sid, size, extra, cursor, lay, area, outline, gain, sharp)
    P.write_pnml()


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
