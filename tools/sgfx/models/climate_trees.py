"""Trees of the sub-arctic (Siberian taiga / forest-tundra) and sub-tropical (Soviet Central Asia) climates.

build(species, stage, seed, snow=False, street=False, autumn=False): stage 0..2 growing, 3 grown,
4 thinning, 5 dying, 6 dead, as in terrain_trees.py, whose crown helpers (leaf cards on noise-displaced
lobes, conifer fronds, bare-crown haze) and Russian birch this reuses. snow=True gives the winter version
that OpenTTD shows on snowy ground: snow on the upper side of conifer fronds; birch and larch (which
drops its needles) bare, with thick boughs carrying the snow and a soft grey-brown haze of twigs (a
scribble of thin black twigs and white snow turned to pixel noise at 1x, especially in 8bpp).

Sub-arctic: sib_spruce (narrow, dark, drooping), larch (open, light yellow-green; bare in winter),
sib_pine (Siberian "cedar": dense, dark, several leaders), birch.
Sub-tropical: poplar_pyr (Uzbek pyramidal poplar, whitish bark), turanga (tugai poplar), mulberry
(pollarded), chinar (plane tree), apricot (orchard, whitewashed trunk), walnut, karagach (elm),
willow, juniper (archa), pistachio, and the desert shrubs saxaul, tamarisk, camelthorn, oleaster;
and kok_saghyz, the crop of the rubber plantation tile.
"""
import math, random
import bpy
from models import terrain_trees as TT
from models.terrain_trees import Leaves, leafmat, leafmats, barkmat, lobe, crown, conifer_body, branches, twigs
from kit import mat, limb

SCALE = TT.SCALE
SNOW = "#e8ebee"
TROPIC_MUTE = 0.45          # the southern colours below were picked for kit.grade(): mute them like it


# one avenue spruce stands in snowy and in green streets: only a bluish bloom on the needles, since lighter cards read as
# snow in summer and up close as white dots (final review)
FROST = "#3f5a4e"


def _snowm(col=SNOW):
    return mat(col, rough=0.6, tex="flat")


AUTUMN = ("#b8961c", "#a87c18", "#c4a424", "#8c7420")


def _cols(stage, cols, autumn=AUTUMN):
    if stage == 6:
        return None
    if stage == 5:                         # sparse, just starting to turn (see terrain_trees._leafcols)
        return list(cols)[:3] + list(autumn)[:1]
    return list(cols)


def _keep(stage):
    return {4: 0.75, 5: 0.5}.get(stage, 1.0)


def _core(cols, mute):
    return leafmat(TT._shade(cols[0], 0.85), mute=mute)


# --------------------------------------------------------------------------- conifers

def conifer(rnd, stage, H, R, cols, bark_col, droop=0.45, tiers_per_m=0.9, leaders=1, flat=False, mute=0.12,
            snow=False, snow_amount=0.85, snow_col=SNOW, z0=0.06):   # (review L3: 0.5 left too little snow to read at 1x / 8bpp)
    """Tiered conifer: a dark core under drooping fronds of needle cards (Siberian spruce, pine, archa)."""
    s = SCALE[stage]
    H, R = H * s * rnd.uniform(0.92, 1.06), R * s * rnd.uniform(0.9, 1.1)
    bark = barkmat(TT.DEAD if stage == 6 else bark_col)
    tr = 0.1 + 0.018 * H
    limb((0, 0, 0), (0, 0, H), tr, 0.04, bark, n=8)
    if stage == 6:
        for k in range(int(H / 1.3)):
            z = H * (0.15 + 0.8 * k / (H / 1.3))
            a = rnd.uniform(0, 2 * math.pi)
            L = R * (1 - z / H) * 0.8 + 0.3
            limb((0, 0, z), (L * math.cos(a), L * math.sin(a), z - 0.35 * L), 0.1, 0.04, bark, n=4)
        return
    cols = _cols(stage, cols, TT.NEEDLES_DYING)
    mats, core = leafmats(cols, mute), _core(cols, mute)
    snowm = _snowm(snow_col) if snow else None
    keep = _keep(stage)
    Lv = Leaves()
    for li in range(leaders):
        if li == 0:
            ox = oy = 0.0
            hh, rr, zb = H, R, z0
        else:
            ox, oy = rnd.uniform(-0.25, 0.25) * R, rnd.uniform(-0.25, 0.25) * R
            hh, rr, zb = H * rnd.uniform(0.8, 0.92), R * 0.7, 0.45
            limb((0, 0, hh * 0.4), (ox, oy, hh), tr * 0.6, 0.04, bark, n=6)
        conifer_body(Lv, rnd, hh, rr, mats, core, s, keep, droop=droop, tiers_per_m=tiers_per_m * 0.85, z0=zb,
                     flat=flat, ox=ox, oy=oy, snow=snowm, snow_amount=snow_amount)
    Lv.flush()


LARCH = ("#8a9a34", "#96a43e", "#7e8e2e", "#a0ac48")
LARCH_GOLD = ("#c8a42c", "#d0ac30", "#b8902a", "#c09a34")
HAZE_LARCH = ("#8a7866", "#968472", "#7e6e5e", "#a08e7a")


def larch(rnd, stage, H, R, winter=False, autumn=False):
    """Dahurian larch: crooked trunk, sparse level branches with tufts of soft needles (golden in
    autumn); bare in winter: thick level boughs with snow on top and a brown haze of twigs."""
    s = SCALE[stage]
    H, R = H * s * rnd.uniform(0.9, 1.06), R * s * rnd.uniform(0.85, 1.1)
    bark = barkmat(TT.DEAD if stage == 6 else "#6a4a34")
    twig = barkmat("#7a5a40" if stage != 6 else TT.DEAD)
    lean = (rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5))
    tr = (0.13 if winter else 0.1) + 0.018 * H
    limb((0, 0, 0), (lean[0], lean[1], H), tr, 0.05, bark, n=8)
    cols = None if winter else _cols(stage, LARCH_GOLD if autumn else LARCH, LARCH_GOLD)
    mats = leafmats(cols, 0.3) if cols else []
    snowm = _snowm()
    keep = _keep(stage)
    Lv = Leaves()
    tiers = max(3, int(H * (0.42 if winter else 0.6)))
    tips = []
    for k in range(tiers):
        f = (k + 0.5) / tiers
        if f < 0.12:
            continue
        z = H * (0.08 + 0.88 * f)
        r = R * (1 - f) ** 0.8 + 0.3
        nb = max(2, int(4 * r ** 0.7))
        for j in range(nb):
            if rnd.random() > keep and stage >= 4:
                continue
            a = 2 * math.pi * (j + rnd.random() * 0.8) / nb + 1.7 * k
            L = r * rnd.uniform(0.65, 1.05)
            cx, cy = lean[0] * f, lean[1] * f
            tip = (cx + L * math.cos(a), cy + L * math.sin(a), z + L * rnd.uniform(-0.05, 0.2))
            r0 = (0.11 if winter else 0.07) + 0.02 * s
            limb((cx, cy, z), tip, r0, r0 * 0.4, twig, n=5)
            tips.append(tip)
            if winter and stage != 6:              # snow lying on the inner, thick part of the bough
                limb((cx, cy, z + r0 * 0.9), (cx + (tip[0] - cx) * 0.7, cy + (tip[1] - cy) * 0.7,
                                              z + (tip[2] - z) * 0.7 + r0 * 0.5), r0 * 0.8, r0 * 0.3, snowm, n=5)
            if mats:
                for t in (0.5, 0.85):
                    p = (cx + (tip[0] - cx) * t, cy + (tip[1] - cy) * t, z + (tip[2] - z) * t + 0.1)
                    lobe(Lv, rnd, p, (0.55 + 0.3 * t) * max(0.6, s) ** 0.5, mats, None, 0.4 * max(0.6, s) ** 0.5,
                         1.2 * keep, sz=0.6)
    if winter and stage != 6:
        TT.bare_crown(Lv, rnd, tips, R * 1.1, s, HAZE_LARCH, density=0.4, card=0.3)
    Lv.flush()


HAZE_BIRCH = ("#8e786c", "#9a8476", "#806c64", "#a49082")


def winter_birch(rnd, stage, seed):
    """Birch in winter: white trunk, a few thick purple-brown boughs with snow lying on top, and a soft
    grey-brown haze of fine twigs around them (mass at 1x, no black-and-white scribble)."""
    s = SCALE[stage]
    H, R = TT.SIZE["birch"][0] * s * rnd.uniform(0.9, 1.04), TT.SIZE["birch"][1] * s * rnd.uniform(0.9, 1.08)
    bark = barkmat("#d4d0c8" if stage != 6 else TT.DEAD)
    bough = barkmat("#6a5650" if stage != 6 else TT.DEAD)
    snowm = _snowm()
    tr = 0.16 + 0.022 * H
    lean = (rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4))
    top = (lean[0], lean[1], H * (0.8 if stage != 6 else 0.62))
    limb((0, 0, 0), top, tr, tr * 0.35, bark, n=8)
    TT.bark_dots(lean, top, H, tr, rnd)
    nb = (6 if stage >= 2 else 3)
    tips = []
    Lv = Leaves()
    for i in range(nb):
        f = 0.42 + 0.55 * (i + rnd.random() * 0.8) / nb
        z = top[2] * f
        a = 2 * math.pi * (i * 0.618 + rnd.uniform(-0.08, 0.08))
        L = R * rnd.uniform(0.75, 1.05) * (1.15 - 0.45 * f)
        b0 = (lean[0] * f, lean[1] * f, z)
        tip = (b0[0] + L * math.cos(a), b0[1] + L * math.sin(a), z + L * 0.75 * rnd.uniform(0.7, 1.2))
        r0 = max(tr * 0.42, 0.13)
        limb(b0, tip, r0, r0 * 0.35, bough, n=6)
        if stage != 6:                     # snow on top of the main boughs only
            d = r0 * 0.85
            limb((b0[0], b0[1], b0[2] + d), (b0[0] + (tip[0] - b0[0]) * 0.75, b0[1] + (tip[1] - b0[1]) * 0.75,
                                            b0[2] + (tip[2] - b0[2]) * 0.75 + d * 0.5), r0 * 0.75, r0 * 0.3, snowm, n=5)
        tips.append(tip)
        mid = tuple(b0[k] + (tip[k] - b0[k]) * 0.6 for k in range(3))
        tips.append(mid)
        # one or two secondary branches, still thick enough to show as 1 px at 1x
        for _ in range(1):
            a2 = a + rnd.uniform(-0.9, 0.9)
            L2 = L * rnd.uniform(0.35, 0.55)
            e = (mid[0] + L2 * math.cos(a2), mid[1] + L2 * math.sin(a2), mid[2] + L2 * rnd.uniform(0.4, 0.9))
            limb(mid, e, r0 * 0.5, r0 * 0.25, bough, n=5)
            tips.append(e)
    if stage == 6:
        return
    TT.bare_crown(Lv, rnd, tips, R * 0.95, s, HAZE_BIRCH,
                  density=0.34, card=0.32)
    # a light haze lobe round the top so the crown is one rounded mass
    lobe(Lv, rnd, (lean[0], lean[1], top[2] + R * 0.1), R * 0.55, leafmats(HAZE_BIRCH),
         None, 0.32 * max(0.7, s) ** 0.5, 0.25, sz=0.9, up=0.4, stretch=2.4, thin=0.3)
    Lv.flush()


# --------------------------------------------------------------------------- broadleaves

def broadleaf(rnd, stage, H, R, cols, bark_col, trunk_h=0.6, crown_z=0.6, crown_rz=0.35, nbr=7, rise=0.6,
              density=160, size=0.55, stems=1, whitewash=False, droop=0.0, autumn=AUTUMN, lean=0.0):
    """A broadleaf tree with an irregular leaf-card crown. density (the old clump count) sets the
    number of lobes; size their leaf card size."""
    s = SCALE[stage]
    H, R = H * s * rnd.uniform(0.92, 1.06), R * s * rnd.uniform(0.9, 1.1)
    bark = barkmat(TT.DEAD if stage == 6 else bark_col)
    cols = _cols(stage, cols, autumn)
    keep = _keep(stage)
    tr = (0.12 + 0.022 * H) / math.sqrt(stems)
    tips = []
    for k in range(stems):
        a = 2 * math.pi * k / stems + rnd.uniform(0, 1)
        off = 0.0 if stems == 1 else R * 0.25
        lx, ly = lean * math.cos(a) * H * 0.15, lean * math.sin(a) * H * 0.15
        base = (off * math.cos(a) * 0.3, off * math.sin(a) * 0.3, 0)
        top = (base[0] + off * math.cos(a) + lx, base[1] + off * math.sin(a) + ly, H * trunk_h)
        limb(base, top, tr, tr * 0.45, bark, n=8)
        tips += branches(rnd, (top[0] * 0.5, top[1] * 0.5, 0), H * trunk_h * 1.1, R * 0.85,
                         max(3, nbr // stems + 1), rise, tr * 0.4, bark, 0.35, r_min=0.1)
    if whitewash and stage != 6:          # Soviet orchards: lime-washed trunk base
        limb((0, 0, 0), (0, 0, 1.1 * min(1, s * 1.4)), tr * 1.12, tr * 1.06, mat("#e4e2da", tex="plaster"), n=8)
    if not cols:
        twigs(rnd, tips, bark, 2, 0.6 * s ** 0.5 + 0.2, 0.05)
        return
    Lv = Leaves()
    mats, core = leafmats(cols, TROPIC_MUTE), _core(cols, TROPIC_MUTE)
    nl = max(3, int(round(density / 28)))
    crown(Lv, rnd, (0, 0, H * crown_z), R, H * crown_rz, nl, mats, core, size * max(0.6, s), keep,
          [(t[0], t[1], t[2] - droop * R * 0.3) for t in tips], tip_r=0.32, droop=droop * 1.2,
          sz=1.0 + droop * 0.4)
    Lv.flush()


def poplar_pyr(rnd, stage):
    """Uzbek pyramidal poplar (Populus bolleana): narrow column, whitish bark, silvery leaves."""
    s = SCALE[stage]
    H, R = 22.0 * s * rnd.uniform(0.92, 1.06), 1.8 * s * rnd.uniform(0.9, 1.1)
    bark = barkmat(TT.DEAD if stage == 6 else "#c4c0b4")
    tr = 0.12 + 0.02 * H
    limb((0, 0, 0), (0, 0, H * 0.84), tr, tr * 0.3, bark, n=8)   # (inside the top lobes: no white tip)
    branches(rnd, (0, 0, 0), H * 0.85, R * 0.55, 12, 2.0, tr * 0.25, bark, 0.12, r_min=0.08)
    cols = _cols(stage, ("#5a8c1c", "#729638", "#849c50"), ("#c4ac2c", "#b89c28", "#cbb440"))
    if not cols:
        return
    keep = _keep(stage)
    mats, core = leafmats(cols, TROPIC_MUTE), _core(cols, TROPIC_MUTE)
    Lv = Leaves()
    n = max(4, int(9 * keep))
    for i in range(n):                     # a column of lobes, widest a third of the way up
        w = (i + rnd.uniform(0.2, 0.8)) / n
        z = H * (0.16 + 0.8 * w)
        rr = R * (1.0 - 0.7 * w ** 2) * (0.7 + 0.3 * math.sin(math.pi * min(1, w * 1.6 + 0.2)))
        a = rnd.uniform(0, 2 * math.pi)
        lobe(Lv, rnd, (rr * 0.3 * math.cos(a), rr * 0.3 * math.sin(a), z), max(0.5, rr * 0.95), mats,
             core if rnd.random() < keep else None, 0.42 * max(0.6, s), keep, sz=1.6)
    Lv.flush()


def shrub(rnd, stage, H, R, cols, bark_col, stems=5, twisted=0.0, sparse=1.0, size=0.35, bloom=None, domes=1,
          autumn=("#a08a4c", "#8c7a44")):
    """Multi-stem desert / tugai shrubs: saxaul, tamarisk, oleaster, camel thorn."""
    s = SCALE[stage]
    H, R = H * s * rnd.uniform(0.9, 1.1), R * s * rnd.uniform(0.9, 1.1)
    bark = barkmat(TT.DEAD if stage == 6 else bark_col)
    cols = list(cols) + ([bloom] if bloom and stage in (2, 3) else [])
    cols = _cols(stage, cols, autumn)
    keep = _keep(stage) * sparse
    Lv = Leaves()
    mats = leafmats(cols, TROPIC_MUTE) if cols else []
    core = _core(cols, TROPIC_MUTE) if cols else None
    for d in range(domes):
        dx, dy = (0, 0) if d == 0 else (rnd.uniform(-1, 1) * R * 0.8, rnd.uniform(-1, 1) * R * 0.8)
        hh = H * (1 if d == 0 else rnd.uniform(0.5, 0.8))
        tips = []
        for k in range(stems):
            a = 2 * math.pi * k / stems + rnd.uniform(-0.4, 0.4)
            L = R * rnd.uniform(0.5, 0.95)
            mid = (dx + L * 0.35 * math.cos(a) + twisted * rnd.uniform(-0.6, 0.6) * s,
                   dy + L * 0.35 * math.sin(a) + twisted * rnd.uniform(-0.6, 0.6) * s, hh * rnd.uniform(0.35, 0.55))
            tip = (dx + L * math.cos(a), dy + L * math.sin(a), hh * rnd.uniform(0.75, 1.0))
            r0 = (0.06 + 0.03 * H) * (1.6 if twisted else 1.0)
            limb((dx, dy, 0), mid, r0, r0 * 0.7, bark, n=5)
            limb(mid, tip, r0 * 0.7, r0 * 0.3, bark, n=5)
            tips.append(tip)
        if not mats:
            twigs(rnd, tips, bark, 2, 0.4 * s ** 0.5 + 0.1, 0.035)
            continue
        cs = size * max(0.6, s)
        for t in tips:
            if rnd.random() < max(0.35, keep):
                lobe(Lv, rnd, (t[0], t[1], t[2] - 0.1 * hh), R * 0.36, mats,
                     core if sparse >= 0.8 else None, cs, keep, sz=0.7)
        lobe(Lv, rnd, (dx, dy, hh * 0.6), R * 0.55, mats, core if sparse >= 0.8 else None, cs, keep, sz=0.6)
    Lv.flush()


def kok_saghyz(rnd):
    """The rubber plantation tile (industry sprite 2343, on plantation_ground): kok-saghyz, the Kazakh rubber
    dandelion, in broken rows of low leaf tufts with a few yellow heads, and a ragged tamarisk hedge along the
    irrigation ditch. (Critic N25: equal balls in equal steps read as strings of beads.)"""
    Lv = Leaves()
    leaf = leafmats(("#62802c", "#6e8a34", "#547226", "#7c9040"), TROPIC_MUTE)
    head = leafmats(("#d8b828", "#c8a424"), 0.15)
    for k in range(7):                                  # rows on the ridges between plantation_ground's furrows
        yy = 1.95 + k * 1.75
        x = 0.7 + rnd.uniform(0, 0.4)
        while x < 15.3:
            w = rnd.uniform(0.5, 1.0)
            if rnd.random() < 0.9:                      # now and then a plant is missing
                r = rnd.uniform(0.32, 0.46)
                lobe(Lv, rnd, (min(x + w / 2, 15.0), yy + rnd.uniform(-0.08, 0.08), 0.1), r, leaf, None, 0.42, 0.9,
                     sx=1.25 * w / 0.75, sz=0.8, up=0.6, stretch=1.7, thin=0.7)
                if rnd.random() < 0.3:
                    Lv.card(rnd.choice(head), (x + rnd.uniform(0.1, w), yy + rnd.uniform(-0.2, 0.2), 0.52),
                            (0.3, 0.3, 1), 0.26, rnd)
            x += w * rnd.uniform(0.8, 1.05)
    hedge = leafmats(("#66803a", "#5a7232", "#74884a"), TROPIC_MUTE)
    core = _core(("#5a7232",), TROPIC_MUTE)
    bark = barkmat("#6a4a3c")
    x = 0.9
    while x < 15.2:
        r = rnd.uniform(0.45, 0.85)
        h = r * rnd.uniform(1.3, 2.0)
        y = 14.15 + rnd.uniform(-0.15, 0.1)
        limb((x, y, 0), (x + rnd.uniform(-0.2, 0.2), y, h * 0.7), 0.07, 0.04, bark, n=4)
        lobe(Lv, rnd, (x, y, h * 0.62), r, hedge, core if r > 0.6 else None, 0.36, 0.9, sz=h / (2 * r) * 1.3, up=0.35)
        x += r * rnd.uniform(1.1, 2.3)
    Lv.flush()


# --------------------------------------------------------------------------- species

def _build(species, stage, rnd, seed, snow, street=False, autumn=False):
    if species == "sib_spruce" and street:
        # the avenue tree of the north (critic N3: the bare birch was a grey-white wire tangle that hid whole
        # streets): a young, narrow, dark spruce with frosted fronds. One sprite stands on every
        # street, two trees per tile side, so it has to be small and solid: road and houses show between them. The lowest
        # boughs are cut off, so a trunk stands on the pavement.
        conifer(rnd, stage, 10.5, 2.15, ("#26422e", "#2c4834", "#203826", "#32503a"), "#463a2e", droop=0.5,
                tiers_per_m=1.1, snow=snow, snow_amount=0.6, snow_col=FROST, z0=0.25)
    elif species == "sib_spruce":
        conifer(rnd, stage, 17.0, 2.4, ("#26422e", "#2c4834", "#203826", "#32503a"), "#463a2e", droop=0.55,
                tiers_per_m=1.0, snow=snow)
    elif species == "sib_pine":
        conifer(rnd, stage, 17.0, 3.6, ("#2e4c2a", "#34542e", "#284424", "#3c5a34"), "#5a4434", droop=0.2,
                tiers_per_m=0.75, leaders=3, flat=True, mute=0.15, snow=snow)
    elif species == "larch":
        larch(rnd, stage, 15.0, 3.0, winter=snow, autumn=autumn)
    elif species == "birch":
        if snow:
            winter_birch(rnd, stage, seed)
        else:
            TT.build("birch", stage, seed, autumn=autumn)
    elif species == "juniper":
        conifer(rnd, stage, 8.0, 2.4, ("#2c6a1c", "#347420", "#245c18"), "#6a5444", droop=0.15, tiers_per_m=1.6,
                leaders=2, flat=True, mute=TROPIC_MUTE)
    elif species == "poplar_pyr":
        poplar_pyr(rnd, stage)
    elif species == "turanga":
        broadleaf(rnd, stage, 11.0, 4.2, ("#5e9228", "#6c9c38", "#528420"), "#7a7062", trunk_h=0.5, crown_z=0.62,
                  crown_rz=0.3, stems=2, lean=1.0, density=110, size=0.5)
    elif species == "mulberry":
        broadleaf(rnd, stage, 8.0, 4.0, ("#467818", "#52841c", "#3c6a14"), "#6a5a48", trunk_h=0.35, crown_z=0.62,
                  crown_rz=0.36, nbr=6, rise=1.0, density=190, size=0.5)
    elif species == "chinar":
        broadleaf(rnd, stage, 17.0, 5.0, ("#527e1a", "#5e8a20", "#466e16"), "#b4ac94", trunk_h=0.5, crown_z=0.62,
                  crown_rz=0.3, nbr=9, rise=0.5, density=170, size=0.58, stems=2, lean=0.4)
    elif species == "apricot":
        broadleaf(rnd, stage, 6.0, 3.0, ("#628e1e", "#6e9824", "#567e18"), "#5a4a3c", trunk_h=0.3, crown_z=0.62,
                  crown_rz=0.34, nbr=5, rise=0.8, density=120, size=0.45, whitewash=True)
    elif species == "walnut":
        broadleaf(rnd, stage, 14.0, 5.6, ("#4a7a20", "#548422", "#406c1a"), "#9a948a", trunk_h=0.45, crown_z=0.64,
                  crown_rz=0.32, density=200, size=0.6)
    elif species == "karagach":
        broadleaf(rnd, stage, 12.0, 4.4, ("#446c16", "#4e781a", "#3a6012"), "#5a5048", trunk_h=0.45, crown_z=0.62,
                  crown_rz=0.38, density=210, size=0.45)
    elif species == "willow":
        broadleaf(rnd, stage, 10.0, 4.4, ("#5e9424", "#6c9e34", "#52861e"), "#5e5444", trunk_h=0.4, crown_z=0.6,
                  crown_rz=0.34, density=170, size=0.45, droop=0.6, stems=2, lean=0.6)
    elif species == "pistachio":
        broadleaf(rnd, stage, 5.0, 3.0, ("#628c1c", "#6e9824", "#567e18"), "#6a5c4c", trunk_h=0.3, crown_z=0.6,
                  crown_rz=0.32, nbr=5, rise=0.5, density=90, size=0.45, stems=2, lean=0.8)
    elif species == "saxaul":
        shrub(rnd, stage, 5.0, 2.8, ("#6e8c28", "#7a9630", "#627e22"), "#6a5c4a", stems=4, twisted=1.0,
              sparse=0.5, size=0.3)
    elif species == "tamarisk":
        shrub(rnd, stage, 4.0, 2.4, ("#6e9030", "#7a9a3c", "#628428"), "#6a4a3c", stems=7, sparse=0.8, size=0.3,
              bloom="#c09078")
    elif species == "oleaster":
        shrub(rnd, stage, 5.5, 3.0, ("#7c9c48", "#88a456", "#70903e"), "#5c5044", stems=5, sparse=0.9, size=0.38,
              domes=2)
    elif species == "kok_saghyz":
        kok_saghyz(rnd)
    elif species == "camelthorn":
        shrub(rnd, stage, 1.8, 1.6, ("#7a9428", "#86a032", "#6c8622"), "#7a6448", stems=6, sparse=1.0, size=0.28,
              domes=3)
    else:
        raise ValueError(species)


def build(species="sib_spruce", stage=3, seed=1, snow=False, street=False, autumn=False, wood=False):
    """wood=True: the landscape's sprites (wood_trees.py; its conifers are still the ones here)."""
    from models import wood_trees
    if street and species == "poplar_pyr":
        return wood_trees.street(species, seed, 14.0)
    if wood:
        if species in wood_trees.TREES:
            return wood_trees.build(species, stage, seed, autumn=autumn, winter=snow)
    rnd = random.Random(seed * 37 + stage)
    before = set(bpy.data.objects)
    _build(species, stage, rnd, seed, snow, street, autumn)
    if street:
        wood_trees.to_kerb(before)
