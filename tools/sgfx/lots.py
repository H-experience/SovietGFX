#!/usr/bin/env python3
"""lots.py [ID ...] | --store RENDERDIR ID ... | --check [ID ...] - lay house plots, yards and lawns on the landscape's own ground.

RUN IT AGAIN AFTER EVERY CHANGE OF A GROUND TILE (grass, tundra, steppe, desert, snow, bare land, concrete): without
arguments it re-makes every sprite of lots_spec.LOTS from files that are committed; no Blender, no renders (10 s).
rebuild_all.sh calls it, stale_ground.py runs --check, palettize.py calls it for fresh renders (so render.sh does too).

A lot is made of three layers, none of which holds a lawn colour:
  1. the landscape's ground sprite (LOTS[id].base) at the same screen spot, so the lawn joins the tiles next to it;
  2. painted traces (LOTS[id].traces: trodden paths, bare earth, beds, puddles ... with soft ragged edges). Their colours are
     pixels of other landscape grounds too (bare land, concrete, desert sand), so they follow a repaint;
  3. the render: house, fence, bench, woodpile ... with its shadow on the lawn. render.py renders lots on a shadow
     catcher, transparent where there is only ground. sprites/soviet/lots/<id>.png keeps it (4x RGBA + offset in <id>.json).
Each zoom level takes the ground sprite of that zoom. --store takes fresh renders into layer 3 and composes them
(palettize.py calls it for every job with a lot). --check composes in memory and lists the sprites that differ from the files.
"""
import io, json, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from lots_spec import LOTS, PAVED, PITCH, SLABS_ON
S = os.path.join(ROOT, "sprites", "soviet")
STORE = os.path.join(S, "lots")
SS = 4
T = 16.0
CONCRETE = 1420
# what lies under the grass where people walk, per landscape ground: (sprite, brightness r, g, b)
EARTH = {4550: (4550, (0.80, 0.81, 0.83)), 203981: (204550, (0.96, 0.94, 0.90)), 204550: (204550, (0.90, 0.88, 0.85))}
DUST = {203981: ((0.90, 0.90, 0.90), 0.8)}       # dry trodden earth per landscape ground: (gain r, g, b), share of the colour kept
DUST_ELSE = ((1.17, 1.20, 1.10), 0.55)
EARTH_ELSE = (3924, (1.12, 1.10, 1.02))


def spec(sid):
    return LOTS.get(int(sid))


def origin(sid):
    """The tile's north corner in the sprite's own 1x pixels (houses with an offset in the house table)."""
    dx, dy = spec(sid).at
    return 2 * (dx - dy), -(dx + dy)


# ------------------------------------------------------------------ ground pixels
_ground = {}


def ground(gid, z, smooth=False):
    """(rgba float array, x, y) of a flat ground sprite at zoom z; smooth: with finish.py's straight 2x / 4x outline."""
    key = gid, z, smooth
    if key not in _ground:
        im = Image.open(os.path.join(S, "z%d" % z, "%d.png" % gid)).convert("RGBA")
        if smooth and z > 1:
            import finish
            im = finish.smooth_edge(str(gid), z, im, False)
        m = json.load(open(os.path.join(S, "meta", "%d.json" % gid)))["z%d" % z]
        _ground[key] = np.asarray(im).astype(float), m[2], m[3]
    return _ground[key]


# ------------------------------------------------------------------ traces
def _lattice(x, y, seed):
    g = np.random.default_rng(seed).random((64, 64))
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    u, v = x - i, y - j
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    g_ = lambda a, b: g[a % 64, b % 64]
    return (g_(i, j) * (1 - u) + g_(i + 1, j) * u) * (1 - v) + (g_(i, j + 1) * (1 - u) + g_(i + 1, j + 1) * u) * v


def noise(x, y, size, seed):
    """Smooth noise in -1..1, features about `size` metres."""
    n = _lattice(x / size + 7.3, y / size + 3.1, seed) * 0.62 + _lattice(x / size * 2.3, y / size * 2.3, seed + 1) * 0.38
    return np.clip((n - 0.5) * 3.2, -1, 1)


def _step(a, lo, hi):
    t = np.clip((a - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def _rect(x, y, x0, y0, x1, y1):
    """Distance outside the rectangle (negative inside)."""
    dx, dy = np.maximum(x0 - x, x - x1), np.maximum(y0 - y, y - y1)
    return np.where((dx > 0) & (dy > 0), np.hypot(dx, dy), np.maximum(dx, dy))


def _line(x, y, pts):
    d = np.full(x.shape, 1e9)
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        l2 = (bx - ax) ** 2 + (by - ay) ** 2 or 1e-9
        t = np.clip(((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / l2, 0, 1)
        d = np.minimum(d, np.hypot(x - ax - t * (bx - ax), y - ay - t * (by - ay)))
    return d


def trace(t, x, y, seed):
    """(alpha 0..1, brightness factor) of one trace on the world grid x, y (metres)."""
    kind = t["t"]
    if kind == "path":
        d = _line(x, y, t["pts"]) - t["w"] / 2
    elif kind == "patch":
        d = (np.hypot((x - t["x"]) / t["rx"], (y - t["y"]) / t["ry"]) - 1) * min(t["rx"], t["ry"])
    elif kind == "ruts":
        d = np.abs(_line(x, y, t["pts"]) - t["gauge"] / 2) - t["w"] / 2
    elif kind == "ring":
        d = np.maximum(_rect(x, y, *t["foot"]) - t["w"], -9)
    elif kind in ("rect", "rows"):
        d = _rect(x, y, *t["r"])
    elif kind == "worn":                                     # scattered thin spots all over
        n = noise(x, y, t["size"], seed) * 0.8 + noise(x, y, t["size"] / 3, seed + 5) * 0.35
        return t["a"] * _step(n, t["cut"], t["cut"] + 0.45), 1.0
    else:
        raise ValueError(kind)
    soft, rough = t["soft"], t["rough"]
    if rough:
        n = noise(x, y, 1.6, seed) * 0.7 + noise(x, y, 0.45, seed + 9) * 0.45
        if t.get("run"):                                     # goes on along x: near both ends the noise that every tile shares
            u, e = np.where(x > T / 2, x - T, x), 1 - _step(np.minimum(x, T - x), 0.0, 3.0)
            n = n * (1 - e) + e * (noise(u, y, 1.6, 5 + seed % 31) * 0.7 + noise(u, y, 0.45, 14 + seed % 31) * 0.45)
        d = d + rough * n
    a = t["a"] * (1 - _step(d, -soft / 2, soft / 2))
    f = 1.0
    if kind == "rows":                                       # hoed ridges
        u = y if t["axis"] == "x" else x
        f = 1 + 0.17 * np.sin(2 * np.pi * (u - (t["r"][1] if t["axis"] == "x" else t["r"][0])) / t["pitch"] - np.pi / 2)
    return a, f


def painted(sp, sid, z, smooth):
    """Layers 1 + 2 at zoom z: (rgba float array, x, y), x / y as in the ground sprite's offsets."""
    img, gx, gy = ground(sp.base, z, smooth)
    out = img.copy()
    if not sp.traces:
        return out, gx, gy
    h, w = img.shape[:2]
    k = SS // z
    ii, jj = np.meshgrid(np.arange(w * k), np.arange(h * k))                       # always computed at 4x, then averaged
    sx, sy = (ii + 0.5) / SS + gx / z - 1.0, (jj + 0.5) / SS + gy / z                 # palettize.py: the origin is drawn 1 px right
    ox, oy = sp.shift                                                                # multi-tile plots: where this tile lies
    lx, ly = (sy - sx / 2) / 2, (sy + sx / 2) / 2
    x, y = lx + ox, ly + oy
    ax0, ay0, ax1, ay1 = sp.area
    rim = np.minimum(np.minimum(x - ax0, ax1 - x), np.minimum(y - ay0, ay1 - y))
    rim = rim + 0.35 * noise(x, y, 1.3, 77)
    down = lambda a: a.reshape(h, k, w, k).mean((1, 3)) if k > 1 else a
    earth, gain = EARTH.get(sp.base, EARTH_ELSE)
    src = {"earth": (earth, gain), "soil": (earth, tuple(0.70 * g for g in gain)), "mud": (earth, tuple(0.82 * g for g in gain)),
           "dust": (earth, tuple(a * b for a, b in zip(DUST.get(sp.base, DUST_ELSE)[0], gain))), "sand": (earth, tuple(1.12 * g for g in gain)), "pave": (CONCRETE, (0.93, 0.93, 0.93)), "asphalt": (CONCRETE, (0.66, 0.66, 0.68)),
           "ash": (CONCRETE, (0.72, 0.69, 0.66)), "lush": (sp.base, (0.86, 0.90, 0.84)), "dry": (sp.base, (1.12, 1.06, 1.0)),
           "water": (CONCRETE, (0.60, 0.64, 0.70)), "snow": (4550, (0.90, 0.91, 0.94)), "bare": (3924, (1.0, 1.0, 1.0)),
           "turf": (sp.base, (0.86, 1.07, 1.04)), "turf2": (sp.base, (0.75, 0.95, 0.92))}         # mown and watered: the meadow's texture, much calmer
    for n, t in enumerate(sp.traces):
        a, f = trace(t, x, y, sp.seed * 31 + n * 7)
        end = t.get("end", 0.0)                                                       # share left at the plot's rim (paths to a road)
        a = a * (end + (1 - end) * _step(rim, 0.1, 1.5))
        gid, m = src[t["m"]]
        c = ground(gid, z, smooth)[0]
        if t["m"].startswith("turf"):
            rgb = c[..., :3]
            mean = rgb[c[..., 3] > 128].mean(0)
            c = np.concatenate([mean + 0.25 * (rgb - mean), c[..., 3:]], -1)
        if t["m"] == "dust":                                                          # dry: less colour, the same light
            lum = c[..., :3] @ np.array([0.30, 0.59, 0.11])
            c = np.concatenate([lum[..., None] + DUST.get(sp.base, DUST_ELSE)[1] * (c[..., :3] - lum[..., None]), c[..., 3:]], -1)
        a1 = down(a)[..., None]
        f1 = (down(a * f) / np.maximum(down(a), 1e-6))[..., None] if not np.isscalar(f) else 1.0
        out[..., :3] = out[..., :3] * (1 - a1) + np.clip(c[..., :3] * np.array(m) * f1, 0, 255) * a1
    return out, gx, gy


# ------------------------------------------------------------------ layer 3
def overlay(sid):
    """(4x RGBA image, x, y) as stored, x / y in 4x px from the sprite origin; None for a lot without a render (paint only)."""
    src = LOTS[int(sid)].src or sid
    f = os.path.join(STORE, "%s.png" % src)
    if not os.path.exists(f):
        return None
    x, y = json.load(open(f[:-4] + ".json"))
    return Image.open(f).convert("RGBA"), x, y


def _put(w, h, x0, y0, a, ax, ay):
    """Array a (offset ax, ay) on a w x h canvas with offset x0, y0."""
    out = np.zeros((h, w, 4))
    x, y = ax - x0, ay - y0
    out[y:y + a.shape[0], x:x + a.shape[1]] = a
    return out


def layers(sid, z):
    """(ground rgba, render rgba, x, y) at zoom z on one canvas, x / y = its offset from the sprite origin."""
    sp = spec(sid)
    g, gx, gy = painted(sp, sid, z, not sp.flat or sid in PITCH)
    ox, oy = origin(sid)
    gx, gy = gx + ox * z, gy + oy * z
    ov = pitch(sid) if sid in PITCH else overlay(sid)
    if ov is None:
        return g, np.zeros(g.shape), gx, gy
    im, x, y = ov
    k = SS // z
    X, Y = min(x // k, gx) - 1, min(y // k, gy) - 1                                    # canvas in whole z pixels
    w = max(-(-(x + im.width) // k), gx + g.shape[1]) + 1 - X
    h = max(-(-(y + im.height) // k), gy + g.shape[0]) + 1 - Y
    big = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0))
    big.paste(im, (x - X * k, y - Y * k))
    if k > 1:
        big = big.convert("RGBa").resize((w, h), Image.BOX).convert("RGBA")
    return _put(w, h, X, Y, g, gx, gy), np.asarray(big).astype(float), X, Y


def pitch(sid):
    """overlay() of a stadium tile with what its three neighbours show: one scene, so the white lines and the goals run
    through the joints, where finish.py would otherwise have to guess the pixels of the straightened edge."""
    first = min(i for i in PITCH if sid - i < 4 and i <= sid)
    u, v = divmod(sid - first, 2)
    parts = []
    for n in range(4):
        im, x, y = overlay(first + n)
        a, b = n // 2 - u, n % 2 - v
        parts.append((im.convert("RGBA"), x + (b - a) * 32 * SS, y + (a + b) * 16 * SS))
    X, Y = min(p[1] for p in parts), min(p[2] for p in parts)
    all_ = Image.new("RGBA", (max(p[1] + p[0].width for p in parts) - X, max(p[2] + p[0].height for p in parts) - Y), (0, 0, 0, 0))
    for im, x, y in parts:
        all_.alpha_composite(im, (x - X, y - Y))
    return all_, X, Y


def compose(sid, z):
    """The finished sprite at zoom z: (uint8 rgba, x, y, soft), soft = pixels in which the ground shows."""
    sp = spec(sid)
    g, o, X, Y = layers(sid, z)
    tile = g[..., 3] > 0
    if sp.flat and sp.foot:                         # under the house (another sprite) it is pitch dark: a sliver that shows must not be black
        o[..., 3] = np.where(o[..., :3].max(-1) < 24, np.minimum(o[..., 3], 150), o[..., 3])
    if sid % 100000 in SLABS_ON:                    # concrete runs on into the next tile: the outermost pixels take what lies just inside
        i = np.arange(o.shape[0])[:, None]
        top, end = np.where(tile.any(0), tile.argmax(0), 0), o.shape[0] - 1 - tile[::-1].argmax(0)
        k = np.clip(i, np.minimum(top + z, (top + end) // 2), np.maximum(end - z, (top + end + 1) // 2))
        inside = np.take_along_axis(o, np.broadcast_to(k[..., None], o.shape), 0)
        thin = tile & (o[..., 3] < 250) & (inside[..., 3] >= 250)
        o[thin] = inside[thin]
        cols = np.nonzero(tile.any(0))[0]
        for tip, c in ((slice(cols[0], cols[0] + z), cols[0] + z), (slice(cols[-1] - z + 1, cols[-1] + 1), cols[-1] - z)):       # left, right
            if z > 1:
                thin = tile[:, tip] & (o[:, tip, 3] < 250) & (o[:, c:c + 1, 3] >= 250)
                o[:, tip] = np.where(thin[..., None], o[:, c:c + 1], o[:, tip])
    if sid in PITCH:
        o[~tile] = 0
    elif sp.flat:                                   # only what stands up may cross the tile's upper edges (a fence, a roof)
        op = (o[..., 3] > 127) & ((o[..., :3].max(-1) >= 24) | (o[..., 3] > 250))         # no shadow out there
        top = np.where(tile.any(0), tile.argmax(0), -1)[None]
        i = np.arange(o.shape[0])[:, None]
        if sid in PAVED or sp.src in PAVED:         # paving runs on under the edge: a pixel next to it counts if something goes on above
            op &= (i < top - z) | np.take_along_axis(op, np.maximum(top - z - 1, 0), 0)
        o[~tile & ~((i < top) & op)] = 0
        o[~tile & (o[..., 3] > 0), 3] = 255
    else:                                           # no shadow beyond the tile
        o[~tile & (o[..., :3].max(-1) < 24) & (o[..., 3] < 235)] = 0
    a = o[..., 3:] / 255.0
    rgb = np.where(tile[..., None], o[..., :3] * a + g[..., :3] * (1 - a), o[..., :3])
    alpha = np.where(tile, 255.0, o[..., 3])
    alpha = np.where(alpha < 24, 0, np.where(alpha > 200, 255, alpha))
    out = np.dstack([rgb, alpha])
    out[alpha == 0] = 0
    return (out + 0.5).clip(0, 255).astype(np.uint8), X, Y, tile & (o[..., 3] < 250)


def _crop(a, x, y):
    ys, xs = np.nonzero(a[..., 3] > 0)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    return a[y0:y1, x0:x1], x + int(x0), y + int(y0)


def soft(sid, z, w, h, x, y):
    """Bool (h, w) for finish.py: pixels of the sprite rect (w, h, x, y) in which the landscape's ground shows."""
    _, X, Y, s = compose(sid, z)
    i, j = np.arange(h) + y - Y, np.arange(w) + x - X
    out = s[np.clip(i, 0, s.shape[0] - 1)][:, np.clip(j, 0, s.shape[1] - 1)]
    out[(i < 0) | (i >= s.shape[0])] = False
    out[:, (j < 0) | (j >= s.shape[1])] = False
    return out


def _nearest8(rgb):
    import finish as F
    lab = F.oklab(rgb.reshape(-1, 3).astype(float))
    key, back = np.unique(np.round(lab * 200).astype(int), axis=0, return_inverse=True)
    d = ((key[:, None] / 200.0 - F.PLAB[None]) ** 2).sum(-1)
    return F.ALLOWED[d.argmin(1)][back.reshape(-1)].reshape(rgb.shape[:2]).astype(np.uint8)


def make(sid, job):
    """{relative path: file bytes} and the meta entry of a lot sprite."""
    import palettize as P
    files, m = {}, {}

    def png(im, **kw):
        b = io.BytesIO()
        im.save(b, "PNG", **kw)
        return b.getvalue()
    full = {}
    masks = {}
    if job.get("cc"):                           # company colour: palettize.py's own rules, on the 4x picture
        a, x, y, _ = compose(sid, 4)
        W, H = 160, 320
        can = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
        can.paste(Image.fromarray(a, "RGBA"), (SS * (W // 2 - 1) + x, SS * H // 2 + y))
        n = np.asarray(can).astype(int)
        r, g, b = n[..., 0], n[..., 1], n[..., 2]
        mag = (n[..., 3] > 127) & (r > g * 1.6 + 12) & (b > g * 1.6 + 12) & (np.abs(r - b) < 0.35 * np.maximum(r, b))
        for z in (1, 2, 4):
            k = SS // z
            share = mag.reshape(H * z, k, W * z, k).mean((1, 3))
            rest = (n[..., :3] * ~mag[..., None]).reshape(H * z, k, W * z, k, 3).sum((1, 3)) / np.maximum((~mag).reshape(H * z, k, W * z, k).sum((1, 3)), 1)[..., None]
            masks[z] = share, rest, -z * (W // 2 - 1), -z * H // 2
        votes = P.magenta_votes(can)
    for z in (4, 2, 1):
        a, x, y, _ = compose(sid, z)
        a, x, y = _crop(a, x, y)
        a = a.copy()
        has = False
        if z in masks:
            sh, rest, mx, my = masks[z]
            cut = np.s_[y - my:y - my + a.shape[0], x - mx:x - mx + a.shape[1]]
            sel = (sh[cut] >= 0.4) & (a[..., 3] > 0)
            if job.get("cc_clean") and z < 4:   # a little paint in a pixel: only its surroundings
                few = (sh[cut] > 0) & ~sel & (a[..., 3] == 255)
                a[few, :3] = rest[cut][few]
            if sel.any():
                has = True
                v = np.minimum(255, a[..., :3].max(-1).astype(int) * 128 // P.CC_REF)
                a[sel, :3] = v[sel][:, None]
                mk = Image.fromarray(np.where(sel, P.CC_MID, 0).astype(np.uint8), "P")
                mk.putpalette(P.PAL)
                files["z%d/%s_m.png" % (z, sid)] = png(mk, transparency=0)
        files["z%d/%s.png" % (z, sid)] = png(Image.fromarray(a, "RGBA"))
        m["z%d" % z] = [a.shape[1], a.shape[0], x, y, has]
        full[z] = a, x, y
    a, x, y = full[1]
    lim = 1 if spec(sid).flat else job.get("alpha", 110)
    idx = np.where(a[..., 3] >= lim, _nearest8(a[..., :3]), 0).astype(np.uint8)
    if job.get("cc"):
        for (px, py), v in votes.items():
            i, j = px - 79 - x, py - 160 - y
            if 0 <= i < a.shape[1] and 0 <= j < a.shape[0] and idx[j, i]:
                idx[j, i] = P.cc_by_light(v, 0, v)
    ys, xs = np.nonzero(idx)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    im = Image.fromarray(idx[y0:y1, x0:x1], "P")
    im.putpalette(P.PAL)
    files["png/%s.png" % sid] = png(im, transparency=0)
    m["base"] = [int(x1 - x0), int(y1 - y0), x + int(x0), y + int(y0), job.get("flags", "")]
    return files, m


def _same(path, data):
    if not os.path.exists(path):
        return False
    a, b = Image.open(path), Image.open(io.BytesIO(data))
    return a.size == b.size and a.mode == b.mode and a.tobytes() == b.tobytes()


def write(sid, job, check=False, fresh=False):
    """fresh: from a new render; glow.py adds the animated light afterwards. Otherwise the light of the old sprite stays."""
    files, m = make(sid, job)
    if not fresh:
        import glow
        glow.keep(sid, files, m)
    stale = [f for f, d in files.items() if not _same(os.path.join(S, f), d)]
    mf = os.path.join(S, "meta", "%s.json" % sid)
    old = json.load(open(mf)) if os.path.exists(mf) else {}
    if any(old.get(k) != v for k, v in m.items()):
        stale.append("meta/%s.json" % sid)
    if check:
        return stale
    for f in stale:
        if f in files:
            open(os.path.join(S, f), "wb").write(files[f])
    for z in (1, 2, 4):
        f = os.path.join(S, "z%d/%s_m.png" % (z, sid))
        if not m["z%d" % z][4] and os.path.exists(f):
            os.remove(f)
    if "extra" in old:
        m["extra"] = old["extra"]
    json.dump(m, open(mf, "w"))
    return stale


def store(job, renderdir):
    """Keep a fresh render as layer 3 (cropped, clean of the soft edge outside the redrawn area)."""
    import palettize as P
    im = P.render_of(job, renderdir).convert("RGBA")
    if job.get("cc_clean"):                     # no purple rim round cloths and letters (palettize.settle_cc)
        im = P.settle_cc(im, 1)
    a = np.asarray(im).copy()
    a[a[..., 3] < 6] = 0
    os.makedirs(STORE, exist_ok=True)
    f = os.path.join(STORE, "%s.png" % job["id"])
    W, H = im.width // SS, im.height // SS
    if not a[..., 3].any():
        a[0, 0, 3] = 0
        c, x, y = a[:1, :1], 0, 0
    else:
        c, x, y = _crop(a, -SS * (W // 2 - 1), -SS * H // 2)
    Image.fromarray(c, "RGBA").save(f, optimize=True)
    json.dump([x, y], open(f[:-4] + ".json", "w"))


def _one(a):
    sid, job, check = a
    return sid, write(sid, job, check)


def main():
    import jobs
    from concurrent.futures import ProcessPoolExecutor
    args = sys.argv[1:]
    J = {j["id"]: j for j in jobs.JOBS if j.get("lot")}
    check = args[:1] == ["--check"]
    if check:
        args = args[1:]
    if args[:1] == ["--store"]:
        rdir, args = args[1], args[2:]
        for i in args:
            if os.path.exists(os.path.join(rdir, i + ".png")):
                store(J[int(i)], rdir)
    ids = [int(i) for i in args] or sorted(J)
    ids += [i for i in J if LOTS[i].src in ids and i not in ids]                       # copies for other climates
    with ProcessPoolExecutor(4) as ex:
        res = list(ex.map(_one, [(i, J[i], check) for i in ids], chunksize=4))
    n = [i for i, st in res if st]
    if check:
        print("lots: %d sprites, %d out of date%s" % (len(ids), len(n), ": run tools/sgfx/lots.py " + " ".join(map(str, n[:40])) if n else ""))
        sys.exit(1 if n else 0)
    print("lots: %d sprites, %d changed" % (len(ids), len(n)))


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
