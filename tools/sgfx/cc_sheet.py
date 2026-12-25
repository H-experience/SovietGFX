#!/usr/bin/env python3
"""cc_sheet.py OUT.png [options] FIRST[:VIEWS] ... - vehicles in company colours, exactly as the game shows them (finish.py applied).

One column per vehicle and view, one row per company colour; with --old REV also a row with the sprites of that git revision above.
--cc red,blue,white   company colours (names below; default red,green,cream)      --view 3,2   which of the 8 views (default 3 = SE)
--z 1|2|4             zoom level of the sprite (default 1)                        --big K      enlarge K times, hard pixels
--8bpp                the 8bpp sprites                                            --bg R,G,B   background (default grass)
--gap N               pixels round each vehicle at 1x (default 4)                 --cols N     vehicles per line (default all)
Colours: dkblue palegreen pink yellow red ltblue green dkgreen blue cream mauve purple orange brown grey white."""
import sgfx_env; sgfx_env.help(__doc__)
import io, json, os, subprocess, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import finish

r8 = lambda a: list(range(a, a + 8))
COMPANY = dict(dkblue=r8(0xC6), palegreen=r8(0x60), pink=r8(0x2A), yellow=r8(0x3E), red=[0xB3, 0xB4, 0xB5, 0xB6, 0xB7, 0xA4, 0xA5, 0xA6],
               ltblue=r8(0x9A), green=[0x52, 0x53, 0x54, 0x55, 0xCE, 0xCF, 0xD0, 0xD1], dkgreen=r8(0x58), blue=r8(0x92), cream=r8(0x72),
               mauve=r8(0x80), purple=r8(0x88), orange=[0x40, 0xC0, 0xC1, 0xC2, 0xC3, 0xC4, 0xC5, 0x27], brown=r8(0x20), grey=r8(0x04),
               white=r8(0x08))
PAL = np.array(Image.open(os.path.join(finish.ROOT, "sprites/png/houses/temprtbuilds.png")).getpalette()[:768], int).reshape(256, 3)
PAL[1:10] = [[v] * 3 for v in (16, 32, 48, 64, 80, 100, 116, 132, 148)]          # the file has placeholders there


def adjust(c, v):
    """OpenTTD's AdjustBrightness: colour c at brightness v (128 = as it is); what runs over 255 spreads to the other channels."""
    c = c[None, :] * v[:, None] // 128
    over = np.maximum(c - 255, 0).sum(1) // 2
    return np.where((over > 0)[:, None], np.where(c >= 255, 255, np.minimum(c + over[:, None] * (255 - c) // 256, 255)), c)


def sprite(sid, z, cc, eight=False):
    """(RGBA image, xoff, yoff) as drawn in the game for company colour cc."""
    m, ramp = finish.meta(sid), COMPANY[cc]
    if eight:
        a = np.asarray(finish.image("sprites/soviet/png/%s.png" % sid, finish.load("png/%s.png" % sid)))
        a = np.where((a >= 0xC6) & (a <= 0xCD), np.array(ramp)[np.clip(a.astype(int) - 0xC6, 0, 7)], a)
        out = np.dstack([PAL[a], np.where(a > 0, 255, 0)]).astype(np.uint8)
        return Image.fromarray(out, "RGBA"), m["base"][2], m["base"][3]
    a = np.asarray(finish.image("sprites/soviet/z%d/%s.png" % (z, sid), finish.load("z%d/%s.png" % (z, sid))).convert("RGBA")).copy()
    if m["z%d" % z][4]:
        k = np.asarray(finish.load("z%d/%s_m.png" % (z, sid)))
        for i in range(8):
            s = k == 0xC6 + i
            if s.any():
                a[s, :3] = adjust(PAL[ramp[i]], a[s, :3].max(1).astype(int))
    return Image.fromarray(a, "RGBA"), m["z%d" % z][2], m["z%d" % z][3]


def use(rev, sids, tmp):
    """Point finish.py at the sprites of a git revision (None: the working copy)."""
    finish._meta.clear()
    finish.SOV = os.path.join(finish.ROOT, "sprites/soviet")
    if not rev:
        return
    paths = ["sprites/soviet/%s/%s%s" % (d, s, x) for s in sids for d, x in (("meta", ".json"), ("png", ".png"), ("z1", ".png"), ("z2", ".png"),
             ("z4", ".png"), ("z1", "_m.png"), ("z2", "_m.png"), ("z4", "_m.png"))]
    have = set(subprocess.run(["git", "ls-tree", "-r", "--name-only", rev, "sprites/soviet"], cwd=finish.ROOT, capture_output=True, text=True,
                              check=True).stdout.split())
    tar = subprocess.run(["git", "archive", rev] + [p for p in paths if p in have], cwd=finish.ROOT, capture_output=True, check=True).stdout
    import tarfile
    tarfile.open(fileobj=io.BytesIO(tar)).extractall(tmp, filter="data")
    finish.SOV = os.path.join(tmp, "sprites/soviet")


def main():
    a = sys.argv[1:]
    opt = lambda k, d: (a.pop(a.index(k) + 1), a.remove(k))[0] if k in a else d
    old, z, big, gap = opt("--old", None), int(opt("--z", 1)), int(opt("--big", 1)), int(opt("--gap", 4))
    ccs, views = opt("--cc", "red,green,cream").split(","), [int(v) for v in opt("--view", "3").split(",")]
    bg, cols, eight = tuple(int(v) for v in opt("--bg", "86,104,60").split(",")), int(opt("--cols", 0)), "--8bpp" in a
    if eight:
        a.remove("--8bpp")
        z = 1
    sets = [(int(s.split(":")[0]), int((s + ":8").split(":")[1])) for s in a[1:]]
    ids = [f + v % n for f, n in sets for v in views]
    cols = (cols or len(sets)) * len(views)
    import tempfile
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for rev in ([old] if old else []) + [None]:
            use(rev, ids, tmp)
            rows += [[sprite(i, z, cc, eight) for i in ids] for cc in ccs]
    every = [s for r in rows for s in r]
    L, T = min(s[1] for s in every) - gap * z, min(s[2] for s in every) - gap * z
    w = max(s[1] + s[0].width for s in every) + gap * z - L
    h = max(s[2] + s[0].height for s in every) + gap * z - T
    lines = -(-len(ids) // cols)
    im = Image.new("RGBA", (w * min(cols, len(ids)), h * len(rows) * lines), bg + (255,))
    for r, row in enumerate(rows):
        for c, (s, x, y) in enumerate(row):
            im.alpha_composite(s, (c % cols * w - L + x, (c // cols * len(rows) + r) * h - T + y))
    im.convert("RGB").resize((im.width * big, im.height * big), Image.NEAREST).save(a[0])
    print(a[0], im.width * big, im.height * big)


if __name__ == "__main__":
    main()
