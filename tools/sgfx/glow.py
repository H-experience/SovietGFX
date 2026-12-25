#!/usr/bin/env python3
"""glow.py [--render] ID|A-B|MODEL ... - put the animated light (flames, molten metal, blinking lamps) into sprites.

OpenTTD animates the palette colours 227-244. In 8bpp a pixel simply has such an index; in 32bpp the mask (z*/ID_m.png) holds
it and the pixel's grey is the brightness, 128 = the palette's own. A model marks its glowing parts with kit.glow();
render.py makes a picture of only these parts (qa/r/glow/ID.png: which kind, where in the colour wave, how bright), and this
script turns it into such pixels. render.sh and rebuild_all.sh run it after everything else, so a re-render keeps the light.
--render: make those pictures first (Blender, a second each) and leave the rest of the sprites as they are, for when only
the light changed. Lamps that moved or shrank need render.sh: the old pixels are not known any more.
Sprites that must glow, and why some don't although OpenGFX's do: STATIC, OURS. set_check.py glow checks it. docs/guide/glow.md
"""
import io, json, os, subprocess, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
SOV = os.path.join(ROOT, "sprites", "soviet")
PASS = os.path.join(ROOT, "qa", "r", "glow")
SS = 4
FIRST, LAST = 227, 244                             # animated and not water (that is 245-254, in OpenGFX's DOS numbers 217-223)
FIRE, STEPS = 232, 7                               # OpenTTD: "oil refinery"; the bright step moves to higher numbers
INDEX = {2: 239, 3: 240, 4: 241, 5: 242, 6: 243, 7: 244}                             # code in kit.GLOW_CODES + 1 -> index
COVER = {1: 0.5}                                   # part of a pixel that must glow; lamps (below) are small, so less
COVER_LAMP = 0.3
DIM_8BPP = 72                                      # 8bpp has no brightness: what is darker than this stays a normal pixel there

# OpenGFX animates these, we don't: {first id: (last id, why)}
STATIC = {
    693: (693, "toolbar icon of the buoy"),
    1553: (1553, "OpenGFX's theatre has a lit marquee; ours is a palace of culture with columns"),
    2645: (2649, "runway edge lights: OpenTTD's running lamps are pure black three quarters of the time, pepper on concrete; ours are steady"),
    94001: (94005, "the same, runway along y"),
    2633: (2633, "helipad edge lights: steady, for the same reason"),
    94015: (94015, "helipad edge lights: steady"),
    2160: (2160, "two stray pixels on OpenGFX's crane hook, no lamp"),
    3709: (3736, "explosions: ours are 16 and 12 different frames of rolling fire already"),
}
# OpenGFX's are static, ours glow: checked as well
OURS = (1457, 2092, 2119, 2121, 2124, 2346)          # eternal flame, furnace peep doors, steel shop, water tower


def index_of(code, phase):
    if code == 1:
        return FIRE + min(STEPS - 1, int(phase * STEPS / 255.0))
    return INDEX[code]


def labels(mask):
    """8-connected components of a boolean picture: (label picture, count)."""
    out, n = np.zeros(mask.shape, int), 0
    for y, x in zip(*np.nonzero(mask)):
        if out[y, x]:
            continue
        n += 1
        todo = [(y, x)]
        out[y, x] = n
        while todo:
            a, b = todo.pop()
            for c in range(max(0, a - 1), min(mask.shape[0], a + 2)):
                for d in range(max(0, b - 1), min(mask.shape[1], b + 2)):
                    if mask[c, d] and not out[c, d]:
                        out[c, d] = n
                        todo.append((c, d))
    return out, n


def at_zoom(p, z):
    """The glow picture p (H, W, 3 at 4x) at zoom z: (index, brightness) pictures, index 0 where nothing glows."""
    f = SS // z
    h, w = p.shape[0] // f, p.shape[1] // f
    code = (p[..., 0].astype(int) + 15) // 30
    idx, bright = np.zeros((h, w), np.uint8), np.zeros((h, w), np.uint8)
    blocks = lambda a: a.reshape(h, f, w, f).swapaxes(1, 2).reshape(h, w, f * f)
    cb, pb, bb = blocks(code), blocks(p[..., 1]), blocks(p[..., 2])

    def light(y, x, k):
        sel = cb[y, x] == k
        phase = np.sort(pb[y, x][sel])[sel.sum() // 2]
        idx[y, x], bright[y, x] = index_of(k, int(phase)), int(bb[y, x][sel].mean() + 0.5)
    for k in np.unique(code):
        if not k:
            continue
        cover = (cb == k).mean(-1)
        for y, x in zip(*np.nonzero(cover >= (COVER.get(k, COVER_LAMP)))):
            light(y, x, k)
        if k != 1:                                 # a lamp never disappears: at least its best pixel
            lab, n = labels(code == k)
            for i in range(1, n + 1):
                c = blocks(lab == i).mean(-1)
                if not (c[idx == INDEX[k]] > 0).any():
                    light(*np.unravel_index(c.argmax(), c.shape), k)
    return idx, bright


def lit(im, mask):
    """(RGBA picture, mask) of a sprite with its animated light turned into ordinary lit pixels, for icons and previews made from it."""
    a, m = np.asarray(im).copy(), np.asarray(mask).copy()
    on = (m >= FIRST) & (m <= LAST)
    fire = lambda i: (252, 60 + 23 * min(6, max(0, i - FIRE)), 0)
    for i in np.unique(m[on]):
        c = fire(int(i)) if i < FIRE + STEPS else (225, 40, 30) if i <= 240 else (255, 246, 205)
        s = m == i
        a[s, :3] = np.clip(a[s, :1] / 128.0 * np.array(c), 0, 255)
    m[on] = 0
    return Image.fromarray(a, "RGBA"), Image.fromarray(m)


def _save_p(a, pal, path):
    im = Image.fromarray(a, "P")
    im.putpalette(pal)
    im.save(path, transparency=0)


def apply(sid, passdir=PASS):
    """Light up sprite sid from its glow picture. Only the glowing pixels change. Returns the pixels at 1x (None: no picture)."""
    f = os.path.join(passdir, "%s.png" % sid)
    mf = os.path.join(SOV, "meta", "%s.json" % sid)
    if not os.path.exists(f) or not os.path.exists(mf):
        return None
    p = np.asarray(Image.open(f).convert("RGB"))
    m = json.load(open(mf))
    W, H = p.shape[1] // SS, p.shape[0] // SS      # the origin is pixel edge (W/2 - 1, H/2), as in palettize.py
    png = os.path.join(SOV, "png", "%s.png" % sid)
    pal = Image.open(png).getpalette()
    count = 0

    def cut(a, z, w, h, xo, yo):
        """The part of canvas picture a (zoom z) that the sprite's rectangle covers."""
        out = np.zeros((h, w), a.dtype)
        x0, y0 = z * (W // 2 - 1) + xo, z * H // 2 + yo
        a = a[max(0, y0):y0 + h, max(0, x0):x0 + w]
        out[max(0, -y0):max(0, -y0) + a.shape[0], max(0, -x0):max(0, -x0) + a.shape[1]] = a
        return out
    for z in (4, 2, 1):
        idx, bright = at_zoom(p, z)
        key = "z%d" % z
        w, h, xo, yo, has = m[key]
        file, mask = os.path.join(SOV, key, "%s.png" % sid), os.path.join(SOV, key, "%s_m.png" % sid)
        im = np.asarray(Image.open(file).convert("RGBA")).copy()
        i, v = cut(idx, z, w, h, xo, yo), cut(bright, z, w, h, xo, yo)
        on = (i > 0) & ((im[..., 3] > 0) | (i >= FIRE + STEPS))        # a lamp may stand free, a flame keeps its render's outline
        if on.any():
            im[on, :3] = v[on][:, None]
            im[on, 3] = 255
            Image.fromarray(im, "RGBA").save(file)
            mk = np.asarray(Image.open(mask)).copy() if has else np.zeros((h, w), np.uint8)
            mk[on] = i[on]
            _save_p(mk, pal, mask)
            m[key][4] = True
        if z == 1:
            w, h, xo, yo = m["base"][:4]
            i, v = cut(idx, 1, w, h, xo, yo), cut(bright, 1, w, h, xo, yo)
            a = np.asarray(Image.open(png)).copy()
            on = (i > 0) & ((a > 0) | (i >= FIRE + STEPS)) & (v >= DIM_8BPP)
            a[on] = i[on]
            _save_p(a, pal, png)
            count = int(on.sum())
    if "ANIM" not in m["base"][4]:
        m["base"][4] = (m["base"][4] + " | " if m["base"][4] else "") + "ANIM"
    json.dump(m, open(mf, "w"))
    return count


def keep(sid, files, m):
    """For lots.py, which composes a sprite again without a render: carry the light of the committed sprite sid over into the
    new {path: picture bytes} and meta entry m."""
    mf = os.path.join(SOV, "meta", "%s.json" % sid)
    old = json.load(open(mf)) if os.path.exists(mf) else {}
    if "ANIM" not in old.get("base", [""])[-1]:
        return
    pal = Image.open(os.path.join(SOV, "png", "%s.png" % sid)).getpalette()
    new = lambda f: np.asarray(Image.open(io.BytesIO(files[f]))).copy()

    def put(f, im, **kw):
        b = io.BytesIO()
        im.save(b, "PNG", **kw)
        files[f] = b.getvalue()

    def pal_im(a):
        im = Image.fromarray(a, "P")
        im.putpalette(pal)
        return im
    for key, f, mask in [("base", "png/%s.png" % sid, None)] + [(z, "%s/%s.png" % (z, sid), "%s/%s_m.png" % (z, sid)) for z in ("z1", "z2", "z4")]:
        if mask and not old[key][4]:
            continue
        light = np.asarray(Image.open(os.path.join(SOV, mask or f)))
        ys, xs = np.nonzero((light >= FIRST) & (light <= LAST))
        w, h, xo, yo = m[key][:4]
        y2, x2 = ys + old[key][3] - yo, xs + old[key][2] - xo
        ok = (y2 >= 0) & (y2 < h) & (x2 >= 0) & (x2 < w)
        ys, xs, y2, x2 = ys[ok], xs[ok], y2[ok], x2[ok]
        if not len(ys):
            continue
        a = new(f)
        if mask:
            a[y2, x2] = np.asarray(Image.open(os.path.join(SOV, f)).convert("RGBA"))[ys, xs]
            put(f, Image.fromarray(a, "RGBA"))
            mk = new(mask) if mask in files else np.zeros((h, w), np.uint8)
            mk[y2, x2] = light[ys, xs]
            put(mask, pal_im(mk), transparency=0)
            m[key][4] = True
        else:
            a[y2, x2] = light[ys, xs]
            put(f, pal_im(a), transparency=0)
    m["base"][4] = old["base"][4]


# ---------------------------------------------------------------- the check

def animated(a):
    return {int(i): int(n) for i, n in zip(*np.unique(a, return_counts=True)) if FIRST <= i <= LAST}


def originals():
    """{our id: {index: pixels}} of the sprites we replaced whose OpenGFX original uses the animated colours."""
    import climate_grfsheet, climate_pnml, jobs, sheet
    from extra_sprites import extra_sprites
    ours, extra = set(), {}
    for j in jobs.JOBS:
        ours.add(j["id"])
        e = j.get("extra")
        for k in ([e] if e and isinstance(e[0], str) else e or ()):
            extra[k[0], int(k[1])] = j["id"]
    files, out = {}, {}

    def look(sid, e):
        if sid not in ours or not e:
            return
        if e[0] not in files:
            im = Image.open(os.path.join(ROOT, e[0]))
            files[e[0]] = np.asarray(im) if im.mode == "P" else np.zeros((1, 1), np.uint8)
        a = animated(files[e[0]][e[2]:e[2] + e[4], e[1]:e[1] + e[3]])
        if a:
            out[sid] = a
    for i, e in sheet.sprites().items():
        look(i, e)
    for (_, off, table), folder in zip(climate_pnml.CLIMATES, ("arctic", "tropical")):
        base = [i for a, b in table for i in range(a, b + 1)]
        for k, e in climate_grfsheet.grf_sprites(folder).items():
            look(off + base[k], e)
    for f, l in extra_sprites().items():
        for n, e in enumerate(l):
            look(extra.get((f, n)), e)
    return out


def check():
    """What is wrong: sprites that should glow and have no animated pixel in the finished 8bpp sprite or in a 32bpp mask."""
    import finish
    bad = []
    want = {i for i in originals() if not any(a <= i <= b for a, (b, _) in STATIC.items())} | set(OURS)
    for i in sorted(want):
        got = {"png": finish.image("sprites/soviet/png/%d.png" % i, finish.load("png/%d.png" % i))}
        for z in (1, 2, 4):
            got["z%d" % z] = finish.load("z%d/%d_m.png" % (z, i)) if finish.meta(i)["z%d" % z][4] else None
        none = [k for k, im in got.items() if im is None or not animated(np.asarray(im))]
        if none:
            bad.append("sprite %d: no animated pixels in %s (OpenGFX's has them): render.sh %d, kit.glow in its model, or glow.py STATIC"
                       % (i, " ".join(none), i))
    return bad


def main():
    args = [a for a in sys.argv[1:] if a != "--render"]
    if not args:
        sys.exit(__doc__)
    ids = subprocess.run([sys.executable, os.path.join(HERE, "rebuild_plan.py"), "all", "--ids"] + args,
                         capture_output=True, text=True)
    if ids.returncode:
        sys.exit(ids.stderr)
    ids = ids.stdout.split()
    if "--render" in sys.argv:
        subprocess.run([os.path.join(HERE, "blend.sh"), os.path.join(HERE, "render.py"), os.path.dirname(PASS), "--glow"] + ids, check=True)
    n = 0
    for sid in ids:
        c = apply(sid)
        if c is not None:
            n += 1
            print("glow", sid, c, "px")
    print(n, "sprites glow")


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
