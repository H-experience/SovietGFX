"""The public buildings of the prefab city (1.5): what stood in yellow plaster, red brick and mint is pale concrete now.

One rule for all of them (qa/brief-prefab.md): a wall of one of four pale families, a flat felt roof with a parapet, one muted accent.
They differ by height and by the pattern of the front, which is what 1x shows:
  clinic     1426-1428         three storeys, wide windows with dull green-grey panels under them, a stair window over the porch
  institute  1424 (site), 1425 eight storeys, a sand-coloured egg crate of sun breakers
  hotel      1448-1453         seven storeys, two tiles: rows of loggias, a blank end wall with a mosaic
  culture    1553              house of culture: glass foyer behind concrete fins, the hall behind it, a mosaic
  bakery     1464-1466         three storeys, a glass shop floor, bands of sand panels
  bureau     1467-1469         six storeys of deep window frames cast in one piece, a glazed ground floor
  corner     1537              five storeys of flats in white tile over a set-back Gastronom, one column at the corner
  blockhouse 1500              two-storey house of grey slag blocks from the 1950s with a slate roof (suburbs)
The kinds live in town.KINDS: jobs call them with model "town". Building sites are block()'s panel shells, as tall as the house.
"""
from kit import box, cyl, mat, bands
from models import roofs, town as T
from models.bld import FH, FH_PUBLIC, FH_SHOP, GLASS, GLASS2, CONCRETE, glz, crane, tar_roof, ROOF_OF
from models.town import (kind, GREEN, block, raw_top, put, wins, ribbon, shopfront, sign_text, mosaic, parapet_roof, roof_bits, door, L, B_, P_)

OFFWHITE, SAND, GREY, TILE = "#e4e1d5", "#d9caa6", "#cac9c1", "#d0d7d8"          # wall families
JOINT = {OFFWHITE: "#b8b5aa", SAND: "#ac9f82", GREY: "#a09f98", TILE: "#a9b0b2"}
PALE, PLINTH_C, STEEL = "#dedcd2", "#6e6e6a", "#8c8e8c"
CURTAIN = "#6c7488"                                                               # windows with net curtains: softer than bare glass
GREENGREY, OCHRE, RUST, BLUE = "#a3b8b0", "#b0925c", "#8c5a48", "#7088a0"        # accents, one per house

ROOF_OF.update(clinic="gravel", institute="gravel", hotel="ruberoid", culture="gravel", bakery="bitumen", bureau="aluminium", corner="ruberoid")
GREEN.update({
    ("clinic", None): GREEN[("polyclinic", None)], ("institute", None): GREEN[("ministry", "nii")],
    ("bakery", None): GREEN[("merchant", None)], ("bureau", None): GREEN[("stalin_arch", None)],
    ("corner", None): GREEN[("gastronom_corner", None)],
    ("culture", None): dict(trees=((14.8, 1.2, L, 9.0),), bushes=((14.0, 3.4, 0.6), (14.8, 14.8, 0.8), (12.6, 15.1, 0.7), (6.6, 15.1, 0.7))),
    ("blockhouse", None): dict(trees=((14.4, 14.4, B_, 10.0),), bushes=((14.2, 4.0, 0.9), (14.2, 11.8, 0.8), (6.0, 14.4, 0.8), (10.6, 14.4, 0.7))),
})


def skin(x0, y0, x1, y1, z0, top, wall, fh, pitch, tex="panel", floors=None):
    """A body with the joints of its panels on the two visible faces."""
    box(x0, y0, z0, x1, y1, top, mat(wall, tex=tex))
    j = mat(JOINT.get(wall, "#94948c"), tex="flat")
    n = floors or int(round((top - z0) / fh))
    for k in range(1, n):
        for f in "xy":
            a, b = (y0, y1) if f == "x" else (x0, x1)
            put(f, x0, y0, x1, y1, a, b, z0 + k * fh - 0.06, z0 + k * fh + 0.06, 0, 0.03, j)
    for f in "xy":
        a, b = (y0, y1) if f == "x" else (x0, x1)
        m = max(1, int(round((b - a) / pitch)))
        for i in range(1, m):
            c = a + (b - a) * i / m
            put(f, x0, y0, x1, y1, c - 0.05, c + 0.05, z0, top, 0, 0.03, j)


def bays(a, b, pitch):
    n = max(1, int(round((b - a) / pitch)))
    return [(a + (b - a) * i / n, a + (b - a) * (i + 1) / n) for i in range(n)]


def pane(put_, a, b, z0, z1, n=2, d=0.1, glass=GLASS, frame="#dcdad0", rail=None):
    """A window from a to b: glass with n lights in pale frames, on put_(u0, u1, z0, z1, d0, d1, m)."""
    f = mat(frame, tex="flat")
    put_(a, b, z0, z1, 0, d, glz(glass))
    for i in range(n + 1):
        u = a + (b - a) * i / n
        put_(max(a, u - 0.05), min(b, u + 0.05), z0, z1, d, d + 0.05, f)
    for z in (z0, z1 - 0.08) + ((rail,) if rail else ()):
        put_(a, b, z, z + 0.08, d, d + 0.05, f)


def on(face, x0, y0, x1, y1):
    return lambda a, b, z0, z1, d0, d1, m: put(face, x0, y0, x1, y1, a, b, z0, z1, d0, d1, m)


def site_of(x0, y0, x1, y1, floors, fh, wall, stage, z0, pitch, win_w, win_h, crane_at, sill=0.7):
    """Both building stages: storeys of panels lifted by the crane."""
    top = block(x0, y0, x1, y1, floors, fh, wall, stage, tex="panel", plinth_h=z0, pitch=pitch, win_w=win_w, win_h=win_h, sill=sill)
    raw_top(x0, y0, x1, y1, top)
    if crane_at:
        x, y, d, jib, back = crane_at
        crane(x, y, top + (11 if stage == 1 else 5), jib_dir=d, jib=jib, back=back)


def porch(x1, c, w, z0, deep=2.4, h=3.0, posts=True, slab=PALE, steps=3):
    """Steps, glass doors and a concrete canopy on two posts on the +X front."""
    stone = mat("#a4a29a", tex="panel")
    box(x1, c - w / 2, 0, x1 + deep - 0.4, c + w / 2, z0, stone)
    for k in range(steps):
        box(x1 + deep - 0.4 + k * 0.35, c - w / 2 + 0.3, 0, x1 + deep - 0.05 + k * 0.35, c + w / 2 - 0.3, z0 * (steps - k) / (steps + 1), stone)
    box(x1 - 0.1, c - w / 2, z0 + h, x1 + deep, c + w / 2, z0 + h + 0.4, mat(slab, tex="panel"))
    box(x1 - 0.1, c - w / 2 + 0.05, z0 + h + 0.4, x1 + deep - 0.05, c + w / 2 - 0.05, z0 + h + 0.44, mat("#55524c", tex="roof"))
    if posts:
        for y in (c - w / 2 + 0.35, c + w / 2 - 0.35):
            box(x1 + deep - 0.5, y - 0.12, z0, x1 + deep - 0.26, y + 0.12, z0 + h, mat(slab, tex="panel"))


@kind
def clinic(stage=3):
    """Type 1: the district polyclinic, a school or a kindergarten office in other lights: three storeys of off-white panels."""
    x0, y0, x1, y1 = 1.5, 1.5, 11.5, 14.5
    fh, z0, n = FH_PUBLIC, 0.9, 3
    if stage < 3:
        return site_of(x0, y0, x1, y1, n, fh, GREY, stage, z0, 2.6, 1.9, 1.8, None)
    top = z0 + n * fh
    box(x0, y0, 0, x1, y1, z0, mat(PLINTH_C, tex="panel"))
    skin(x0, y0, x1, y1, z0, top, GREY, fh, 2.6)
    acc = mat(GREENGREY, tex="panel")
    for f in "xy":
        p = on(f, x0, y0, x1, y1)
        a, b = (y0, y1) if f == "x" else (x0, x1)
        for i, (u, v) in enumerate(bays(a, b, 2.6)):
            if f == "x" and i == 2:                                                       # the stairs: glass over two storeys above the porch
                p(u + 0.15, v - 0.15, z0 + fh + 0.1, top - 0.35, 0, 0.12, mat(GREY, tex="panel"))
                pane(lambda *q: p(*q[:4], q[4] + 0.12, q[5] + 0.12, q[6]), u + 0.4, v - 0.4, z0 + fh + 0.35, top - 0.6, n=2, glass=CURTAIN, frame="#b4b2aa", rail=z0 + 2 * fh)
                continue
            for k in range(n):
                z = z0 + k * fh
                if k:
                    p(u + 0.2, v - 0.2, z + 0.12, z + 0.85, 0, 0.05, acc)
                pane(p, u + 0.2, v - 0.2, z + 0.85, z + 2.55, n=2, glass=CURTAIN, frame="#b4b2aa")
    porch(x1, 8.0, 5.0, z0, h=2.7)
    p = on("x", x0, y0, x1, y1)
    pane(p, 6.6, 9.4, z0, z0 + 2.5, n=4, glass=GLASS2, frame="#6c6e6c")
    p2 = on("x", x0, y0, x1 + 2.4, y1)
    p2(5.7, 10.3, z0 + 2.62, z0 + 3.18, 0, 0.06, mat("#74828a", tex="flat"))
    sign_text("x", x0, y0, x1 + 2.4, y1, 5.7, 10.3, z0 + 2.62, 0.56, "ПОЛИКЛИНИКА", d=0.06, fill=0.92)
    parapet_roof(x0, y0, x1, y1, top, mat(GREY, tex="panel"), h=0.7, seed=95)
    roofs.machine_room(3.4, 6.6, 6.2, 9.4, top, 2.0, mat(GREY, tex="panel"), seed=16)
    roof_bits(x0, y0, x1, y1, top + 0.13, seed=17, vents=4, ants=1)


@kind
def institute(stage=3):
    """Type 0, second variant: a research institute, eight storeys behind a crate of concrete sun breakers."""
    x0, y0, x1, y1 = 1.5, 1.5, 11.6, 12.1
    fh, z0, n = FH_PUBLIC, 1.2, 8
    if stage < 3:
        return site_of(x0, y0, x1, y1, n, fh, SAND, stage, z0, 2.1, 1.5, 1.8, (14.2, 1.0, "y", 7, 2.2))
    top = z0 + n * fh
    conc, d = mat(SAND, tex="panel"), 0.55
    box(x0, y0, 0, x1, y1, z0, mat(PLINTH_C, tex="panel"))
    box(x0, y0, z0, x1, y1, top, mat("#8a8372", tex="panel"))
    for f in "xy":
        p = on(f, x0, y0, x1, y1)
        a, b = (y0, y1) if f == "x" else (x0, x1)
        ribbon(f, x0, y0, x1, y1, z0 + 0.2, fh - 0.7, glz(GLASS2), mull_pitch=1.7, mull=STEEL)
        bs = bays(a, b, 2.1)
        for k in range(1, n):
            z = z0 + k * fh
            for u, v in bs:
                pane(p, u + 0.1, v - 0.1, z + 0.75, z + fh - 0.3, n=2, d=0.06, frame="#8e8b82")
        for k in range(1, n + 1):
            p(a, b + (d if f == "x" else 0), z0 + k * fh - 0.22, z0 + k * fh + 0.24, 0, d, conc)
        for u in [q[0] for q in bs] + [b]:
            p(max(a, u - 0.16), min(b + d, u + 0.16) if u < b else b + (d if f == "x" else 0), z0 + fh, top, 0, d - 0.03, conc)
    box(x1, y0, z0, x1 + 0.3, y0 + 0.6, z0 + fh, conc)
    box(x0, y1, z0, x0 + 0.6, y1 + 0.3, z0 + fh, conc)
    box(x1 - 0.6, y1 - 0.6, z0, x1 + 0.3, y1 + 0.3, z0 + fh, conc)
    porch(x1 + 0.1, 7.0, 4.6, z0, h=2.6, deep=2.3)
    p2 = on("x", x0, y0, x1 + 2.4, y1)
    p2(4.9, 9.1, z0 + 2.55, z0 + 3.05, 0, 0.06, mat(RUST, tex="flat"))
    sign_text("x", x0, y0, x1 + 2.4, y1, 4.9, 9.1, z0 + 2.55, 0.5, "ИНСТИТУТ", d=0.06, fill=0.9)
    parapet_roof(x0, y0, x1 + d, y1 + d, top + 0.2, conc, h=0.8, seed=13)
    roofs.machine_room(3.0, 3.4, 7.4, 7.6, top + 0.2, 3.0, mat(SAND, tex="panel"), seed=13)
    roof_bits(x0, y0, x1, y1, top + 0.35, seed=12, vents=3, ants=2)


def motif_waves(s, t):
    """The sea and a sun: what hangs on half the hotels of the Union, in smalt gone dull."""
    if (s - 0.62) ** 2 * 0.35 + (t - 0.72) ** 2 < 0.018:
        return "#c09a54"
    if t > 0.5:
        return "#b9c0bc" if (int(s * 8) + int(t * 26)) % 7 else "#98a8ac"
    import math
    k = int((t + 0.035 * math.sin(s * 11)) * 14)
    return ("#54707c", "#7c949a", "#486270", "#94a6a4")[k % 4]


def motif_labour(s, t):
    """town.motif_workers after thirty winters: every colour drawn half way to a warm grey."""
    c = T.motif_workers(s, t)
    v = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    g = 0.3 * v[0] + 0.55 * v[1] + 0.15 * v[2]
    return "#%02x%02x%02x" % tuple(int(0.45 * a + 0.55 * (0.7 * g + 0.3 * b)) for a, b in zip(v, (176, 166, 148)))


@kind
def hotel(stage=3):
    """Types 7 + 8, two tiles along y: seven storeys, every room with its loggia; the end wall blank but for a mosaic and the corridor's windows."""
    x0, y0, x1, y1 = 1.5, 1.5, 12.4, 30.5
    fh, z0, n = FH_PUBLIC, 0.8, 7
    if stage < 3:
        block(x0, y0, x1, y1, n if stage == 2 else 2, fh, OFFWHITE, 2, tex="panel", plinth_h=z0, pitch=2.9, win_w=1.9, win_h=1.8)
        top = z0 + (n if stage == 2 else 2) * fh
        raw_top(x0, y0, x1, y1, top)
        crane(14.6, 16.0, top + (12 if stage == 1 else 5), jib_dir="y", jib=-9)
        return
    top, g = z0 + n * fh, z0 + fh + 0.6
    box(x0, y0, 0, x1, y1, z0, mat(PLINTH_C, tex="panel"))
    box(x0, y0, z0, x1, y1, g, mat("#4c4e50", tex="panel"))
    ribbon("x", x0, y0, x1, y1, z0 + 0.2, fh, glz(GLASS2), mull_pitch=1.8, mull=STEEL)
    skin(x0, y0, x1, y1, g, top, OFFWHITE, fh, 3.6, floors=6)
    wall, sl = mat(OFFWHITE, tex="panel"), mat(PALE, tex="panel")
    p, d = on("x", x0, y0, x1, y1), 0.95
    bs = bays(y0, y1, 2.9)
    fhr = (top - g) / 6
    for k in range(6):
        z = g + k * fhr
        p(y0, y1, z - 0.16, z + 0.06, 0, d, sl)
        for i, (u, v) in enumerate(bs):
            pane(p, u + 0.3, v - 0.3, z + 0.1, z + 2.35, n=3, d=0.06)
            p(u + 0.12, v - 0.12, z + 0.06, z + 1.0, d - 0.12, d - 0.02, mat(OCHRE if i % 5 == 2 else PALE, tex="panel"))
    for u in [q[0] for q in bs] + [y1]:
        p(max(y0, u - 0.12), min(y1, u + 0.12), g, top, 0, d - 0.04, wall)
    p(y0, y1, top - 0.16, top + 0.1, 0, d, sl)
    # the end wall: the corridor's window on every floor, a mosaic beside it
    q = on("y", x0, y0, x1, y1)
    for k in range(6):
        pane(q, 9.4, 10.9, g + k * fhr + 0.8, g + k * fhr + 2.5, n=2)
    mosaic("y", x1, y1, 7.6, 3.2, g + 1.4, top - 1.6, motif_waves, cell=0.3, seed=7)
    box(x1 + d - 0.2, y1 - 0.1, g, x1 + d, y1, top, wall)
    box(x1, 12.0, z0 + fh - 0.1, x1 + 3.0, 20.0, z0 + fh + 0.25, sl)
    for c in (12.4, 19.6):
        box(x1 + 2.6, c - 0.12, 0, x1 + 2.84, c + 0.12, z0 + fh - 0.1, sl)
    pane(p, 13.6, 18.4, 0.3, z0 + fh - 0.5, n=6, d=0.16, glass=GLASS2, frame="#d0cec4")
    box(x1, 13.0, 0, x1 + 2.6, 19.0, 0.3, mat("#a4a29a", tex="panel"))
    parapet_roof(x0, y0, x1 + 0.1, y1, top + 0.1, wall, h=0.8, seed=41)
    roofs.machine_room(4.0, 13.0, 8.5, 19.0, top + 0.1, 3.0, mat(GREY, tex="panel"), seed=42)
    m = mat("#4c4c4c", rough=0.5, metal=0.6, tex="flat")
    sx = x1 - 0.8
    for c in (6.0, 13.0, 20.0, 26.0):
        box(sx - 0.05, c - 0.05, top, sx + 0.05, c + 0.05, top + 2.9, m)
    box(sx - 0.05, 5.0, top + 0.9, sx + 0.05, 27.0, top + 1.0, m)
    T.kit.text("ГОСТИНИЦА", sx + 0.05, 5.4, top + 1.0, 1.9, mat("#b03028", emit=0.1, tex="flat"), face="x", width=21.2, depth=0.2)
    roof_bits(x0, y0, x1, y1, top + 0.25, seed=41, vents=5, ants=3)


@kind
def culture(stage=3):
    """Type 31 (the theatre's place, built often): a house of culture of the 1970s. The foyer's glass stands behind concrete fins under a
    wide roof slab, the hall rises behind it, its side wall carries the mosaic."""
    x0, y0, x1, y1 = 0.8, 2.0, 10.3, 14.0
    z0, h1, h2, xh = 0.8, 8.6, 12.0, 6.2
    conc, grey, dark = mat(PALE, tex="panel"), mat(GREY, tex="panel"), mat("#5a5c5c", tex="panel")
    stone = mat("#a4a29a", tex="panel")
    box(x0, y0, 0, x1 + 2.6, y1, z0, stone)                                     # the platform, steps along the front
    for i in range(3):
        box(x1 + 2.6 + i * 0.4, y0 + 1.5, 0, x1 + 3.0 + i * 0.4, y1 - 1.5, z0 * (3 - i) / 4, stone)
    box(x0, y0, z0, xh, y1, h2, grey)                                           # the hall: blank panels with ribs
    jo = mat(JOINT[GREY], tex="flat")
    for z in (3.6, 6.4, 9.2):
        box(x0, y1, z - 0.06, xh, y1 + 0.03, z + 0.06, jo)
    for y in range(3, 14):
        box(xh, y - 0.18, h1, xh + 0.22, y + 0.18, h2, conc)
    box(xh, y0, z0, x1 - 0.5, y1 - 0.4, h1 - 1.7, dark)                         # the foyer
    ribbon("x", xh, y0, x1 - 0.5, y1 - 0.4, z0 + 0.1, 3.1, glz(GLASS2), mull_pitch=1.1, mull="#b8b6ac")
    ribbon("x", xh, y0, x1 - 0.5, y1 - 0.4, z0 + 3.6, h1 - 1.9 - z0 - 3.6, glz(GLASS), mull_pitch=1.1, mull="#b8b6ac")
    ribbon("y", xh, y0, x1 - 0.5, y1 - 0.4, z0 + 0.1, 3.1, glz(GLASS2), mull_pitch=1.2, mull="#b8b6ac")
    ribbon("y", xh, y0, x1 - 0.5, y1 - 0.4, z0 + 3.6, h1 - 1.9 - z0 - 3.6, glz(GLASS), mull_pitch=1.2, mull="#b8b6ac")
    box(xh, y0 - 0.2, h1 - 1.7, x1 + 1.5, y1 + 0.2, h1, conc)                   # the roof slab with the name
    for i in range(9):
        c = y0 + 0.2 + i * (y1 - y0 - 0.4) / 8
        box(x1 + 0.55, c - 0.16, z0, x1 + 1.35, c + 0.16, h1 - 1.7, conc)
    sign_text("x", 0, 0, x1 + 1.5, y1, y0 + 0.6, y1 - 0.6, h1 - 1.55, 1.45, "ДОМ КУЛЬТУРЫ", ink="#7c4438", d=0.0, fill=0.9)
    mosaic("y", 0, y1, 5.4, 1.6, 4.0, h2 - 1.6, motif_labour, cell=0.25, seed=9)
    box(2.6, y1, 0, 4.4, y1 + 0.08, 2.6, mat("#54504a", tex="flat"))            # the stage door
    parapet_roof(xh + 0.22, y0 - 0.2, x1 + 1.5, y1 + 0.2, h1, conc, h=0.35, t=0.25, seed=4)
    parapet_roof(x0, y0, xh, y1, h2, grey, h=0.6, seed=5)
    roof_bits(x0 + 0.4, y0 + 0.6, xh - 0.4, y1 - 0.6, h2 + 0.13, seed=5, vents=3, ants=0)
    roofs.vent_stack(8.6, 4.0, h1 + 0.13, h=0.5, w=0.7, brick=False)
    roofs.vent_stack(8.6, 11.6, h1 + 0.13, h=0.5, w=0.7, brick=False)
    pole = mat("#c8c8c4", tex="flat")
    box(5.3, 7.9, h2, 5.45, 8.05, h2 + 4.6, pole)
    box(5.35, 8.05, h2 + 3.2, 5.42, 10.2, h2 + 4.5, mat("#b02820", tex="flat"))
    from models.monuments import flowers, bench
    flowers(13.9, 6.2, 15.0, 9.8)
    bench(14.3, 3.4)
    bench(14.3, 11.2)


@kind
def bakery(stage=3):
    """Type 15: three storeys on a small plot, a bakery behind glass, two floors of offices in bands of panels and windows."""
    x0, y0, x1, y1 = 3.3, 1.3, 13.6, 14.6
    fh, z0, n = FH_PUBLIC, 0.4, 3
    if stage < 3:
        return site_of(x0, y0, x1, y1, n, fh, SAND, stage, z0, 2.6, 1.9, 1.6, None)
    top, g = z0 + n * fh + 0.4, z0 + fh + 0.4
    box(x0, y0, 0, x1, y1, z0, mat(PLINTH_C, tex="panel"))
    box(x0, y0, z0, x1 - 0.7, y1 - 0.7, g, mat("#4c4e50", tex="panel"))
    for f in "xy":
        ribbon(f, x0, y0, x1 - 0.7, y1 - 0.7, z0 + 0.3, fh - 0.5, glz(GLASS2), mull_pitch=1.9, mull="#a8a8a2")
    skin(x0, y0, x1, y1, g, top, SAND, fh, 3.3, floors=2)
    for f in "xy":
        p = on(f, x0, y0, x1, y1)
        a, b = (y0, y1) if f == "x" else (x0, x1)
        for k in range(2):
            z = g + k * fh
            for i, (u, v) in enumerate(bays(a + 0.5, b - 0.5, 1.75)):
                if i % 3 == 2:
                    p(u, v, z + 0.9, z + 2.6, 0, 0.06, mat("#8f8a7c", tex="panel"))
                else:
                    pane(p, u + 0.02, v - 0.02, z + 0.9, z + 2.6, n=2)
    p = on("x", x0, y0, x1, y1)
    p(y0 + 0.3, y1 - 0.3, g - 0.05, g + 0.6, 0, 0.1, mat("#5c7c6c", tex="flat"))
    sign_text("x", x0, y0, x1, y1, y0 + 0.6, y1 - 0.6, g - 0.05, 0.65, "БУЛОЧНАЯ", d=0.1, fill=0.7)
    for (x, y) in ((x1 - 0.35, y1 - 0.35), (x1 - 0.35, y0 + 0.35), (x1 - 0.35, 8.0), (x0 + 0.35, y1 - 0.35), (8.4, y1 - 0.35)):
        box(x - 0.2, y - 0.2, z0, x + 0.2, y + 0.2, g, mat(PALE, tex="panel"))
    parapet_roof(x0, y0, x1, y1, top, mat(SAND, tex="panel"), h=0.6, seed=97)
    roofs.machine_room(5.0, 4.0, 7.6, 7.0, top, 1.9, mat(GREY, tex="panel"), seed=9)
    roof_bits(x0, y0, x1, y1, top + 0.13, seed=33, vents=4, ants=2)


@kind
def bureau(stage=3):
    """Type 16: an office of the 1970s, six storeys: every window sits in a deep pale frame cast in one piece, blue-grey panels between them."""
    x0, y0, x1, y1 = 2.5, 1.0, 13.4, 14.6
    fh, z0, n = FH_PUBLIC, 0.6, 6
    if stage < 3:
        return site_of(x0, y0, x1, y1, n, fh, GREY, stage, z0, 2.3, 1.5, 1.8, (2.4, 15.45, "x", 6, 1.7))
    top, g = z0 + n * fh, z0 + fh + 0.5
    fhr = (top - g) / 5
    box(x0, y0, 0, x1, y1, z0, mat(PLINTH_C, tex="panel"))
    box(x0, y0, z0, x1, y1, g, mat("#4c4e50", tex="panel"))
    box(x0, y0, g, x1, y1, top, mat("#a09f98", tex="panel"))
    fr = mat(GREY, tex="panel")
    for f in "xy":
        p = on(f, x0, y0, x1, y1)
        a, b = (y0, y1) if f == "x" else (x0, x1)
        ribbon(f, x0, y0, x1, y1, z0 + 0.2, fh - 0.4, glz(GLASS2), mull_pitch=1.6, mull=STEEL)
        bs = bays(a, b, 2.27)
        for u in [q[0] for q in bs] + [b]:
            p(max(a, u - 0.25), min(b, u + 0.25), 0, g, 0, 0.3, fr)
        p(a, b, g - 0.45, g, 0, 0.42, fr)
        for k in range(5):
            z = g + k * fhr
            for i, (u, v) in enumerate(bs):
                pane(p, u + 0.42, v - 0.42, z + 0.85, z + 2.75, n=2, d=0.05)
                p(u + 0.42, v - 0.42, z + 0.3, z + 0.85, 0, 0.12, mat(BLUE, tex="panel"))
                p(u + 0.08, u + 0.42, z + 0.05, z + fhr - 0.05, 0, 0.4, fr)
                p(v - 0.42, v - 0.08, z + 0.05, z + fhr - 0.05, 0, 0.4, fr)
                p(u + 0.42, v - 0.42, z + 0.05, z + 0.3, 0, 0.4, fr)
                p(u + 0.42, v - 0.42, z + 2.75, z + fhr - 0.05, 0, 0.4, fr)
    box(x1, 5.4, z0 + 2.6, x1 + 1.9, 10.2, z0 + 2.9, mat(PALE, tex="panel"))
    parapet_roof(x0, y0, x1 + 0.35, y1 + 0.35, top, fr, h=0.9, seed=31)
    roofs.machine_room(x0 + 2.0, 6.0, x0 + 6.0, 10.0, top, 2.8, mat(GREY, tex="panel"), seed=32)
    roof_bits(x0 + 1, y0 + 1, x1 - 1, y1 - 1, top + 0.13, seed=31, vents=3, ants=2)


@kind
def corner(stage=3):
    """Type 29: four storeys of flats faced with small white tiles over a Gastronom that steps back under the corner, one round column there."""
    x0, y0, x1, y1 = 1.0, 1.0, 13.6, 13.6
    g, n = 4.6, 4
    top, s = g + n * FH, 1.5
    box(x0, y0, 0, x1 - 0.3, y1 - 0.3, 0.25, mat(PLINTH_C, tex="panel"))
    box(x0, y0, 0.25, x1 - s, y1 - s, g, mat("#4c4e50", tex="panel"))
    for f in "xy":
        ribbon(f, x0, y0, x1 - s, y1 - s, 0.6, 3.1, glz(GLASS2), mull_pitch=1.9, mull="#a8a8a2")
    for (x, y) in ((x1 - 0.55, y1 - 0.55), (x1 - 0.55, 1.6), (x1 - 0.55, 7.3), (1.6, y1 - 0.55), (7.3, y1 - 0.55)):
        cyl(x, y, 0, g, 0.3, mat(PALE, tex="panel"), n=14)
    skin(x0, y0, x1, y1, g, top, TILE, FH, 3.15, tex="panel")
    sign = mat("#8c4438", tex="flat")
    for f, label in (("x", "ГАСТРОНОМ"), ("y", "КУЛИНАРИЯ")):
        p = on(f, x0, y0, x1, y1)
        p(x0, x1, g - 0.25, g + 0.5, 0, 0.16, sign)
        sign_text(f, x0, y0, x1, y1, x0 + 0.6, x1 - 0.6, g - 0.25, 0.75, label, d=0.16, fill=0.7)
        for k in range(n):
            z = g + k * FH
            for i, (u, v) in enumerate(bays(x0, x1, 3.15)):
                c = (u + v) / 2
                pane(p, c - 0.75, c + 0.75, z + 0.85, z + 2.3, n=2)
                if i in (1, 2) and k:                                          # a pair of balconies in the middle of each front
                    T.put(f, x0, y0, x1, y1, u + 0.15, v - 0.15, z - 0.1, z + 0.06, 0, 1.05, mat(CONCRETE, tex="panel"))
                    p(u + 0.15, v - 0.15, z + 0.06, z + 0.95, 0.93, 1.05, mat("#7f95a6" if (k + i) % 3 else PALE, tex="panel"))
                    if (k * 5 + i * 3 + (f == "x")) % 3 == 0:                      # glazed in by the owners
                        pane(lambda a, b, za, zb, d0, d1, m: p(a, b, za, zb, 0.93 + d0, 0.93 + d1, m), u + 0.15, v - 0.15, z + 0.95, z + 2.3, n=4, d=0.06)
    parapet_roof(x0, y0, x1, y1, top, mat(TILE, tex="panel"), h=0.6, seed=98)
    roofs.roof_hatch(6.0, 6.0, top + 0.13)
    roof_bits(x0, y0, x1, y1, top + 0.13, seed=36, vents=5, ants=2)


@kind
def blockhouse(stage=3):
    """The suburbs' better house: two storeys of grey slag blocks for eight families, 1950s, slate on a hipped roof."""
    x0, y0, x1, y1, z0 = 3.0, 3.0, 13.0, 13.0, 0.8
    top = z0 + 2 * FH
    wall, trim = "#b4afa2", "#d2cec2"
    box(x0, y0, 0, x1, y1, z0, mat("#6c6860", tex="panel"))
    box(x0, y0, z0, x1, y1, top, mat(wall, tex="brick"))
    for f in "xy":
        wins(f, x0, y0, x1, y1, z0, 2, FH, glz(GLASS), w=1.1, h=1.45, sill=0.85, pitch=2.5, frame=mat(trim))
        put(f, x0, y0, x1, y1, x0, x1, z0 + FH - 0.08, z0 + FH + 0.1, 0, 0.06, mat("#99948a", tex="panel"))
    r = roofs.roof(x0, y0, x1, y1, top, 2.7, cover="slate", old=True, shape="hip", over=0.45, seed=71, fascia="#8c8474", gutter=True)
    roofs.dormer(r, "x", 10.4, cover="tin", paint="grey", frame=trim, seed=72)
    box(x1, 7.0, 0, x1 + 1.5, 9.0, z0 - 0.1, mat("#9c9890", tex="panel"))
    box(x1 + 1.5, 7.1, 0, x1 + 1.9, 8.9, 0.35, mat("#9c9890", tex="panel"))
    box(x1, 7.4, z0 - 0.1, x1 + 0.1, 8.6, z0 + 2.1, mat("#5c5040", tex="wood"))
    for c in (7.1, 8.9):
        box(x1 + 1.3, c - 0.06, z0 - 0.1, x1 + 1.42, c + 0.06, z0 + 2.4, mat("#7c7468", tex="wood"))
    roofs.roof(x1, 6.9, x1 + 1.6, 9.1, z0 + 2.4, 0.45, cover="slate", shape="shed", along="y", over=0.08, seed=74, fascia="#7c7468")
    for k, (cx, cy) in enumerate(((5.5, 5.5), (10.0, 6.0))):
        roofs.stack(cx, cy, r.z_at(cx, cy), h=1.2, w=0.7, d=0.6, color="#8c6c5c", cap="slab" if k else "hood", seed=k)
    roofs.tv_mast(6.2, 9.4, r.z_at(6.2, 9.4), h=2.6, along="x", seed=11)
