"""Trees of the sub-arctic (Siberian taiga / forest-tundra) and sub-tropical (Soviet Central Asia) climates.

build(species, stage, seed, snow=False): stage 0..2 growing, 3 grown, 4 thinning, 5 dying, 6 dead,
as in terrain_trees.py (whose helpers and Russian birch this reuses). snow=True gives the winter
version that OpenTTD shows on snowy ground: snow caps on conifer branches; birch and larch (which
drops its needles) bare, with snow along the boughs.

Sub-arctic: sib_spruce (narrow, dark, drooping), larch (open, light green; bare in winter),
sib_pine (Siberian "cedar": dense, dark, several leaders), birch.
Sub-tropical: poplar_pyr (Uzbek pyramidal poplar, whitish bark), turanga (tugai poplar), mulberry
(pollarded), chinar (plane tree), apricot (orchard, whitewashed trunk), walnut, karagach (elm),
willow, juniper (archa), pistachio, and the desert shrubs saxaul, tamarisk, camelthorn, oleaster.
"""
import math, random
from models import terrain_trees as TT
from kit import mat, limb, ball

SCALE = TT.SCALE
SNOW = "#eceff2"


class _SnowBall:
    """Stand-in for kit.ball while a snowy tree is built: puts a snow cap on top of foliage."""

    def __init__(self, rnd, amount, snowm):
        self.rnd, self.amount, self.snowm = rnd, amount, snowm
        import kit
        self.ball = kit.ball

    def __call__(self, x, y, z, r, m, sx=1.0, sy=1.0, sz=1.0, n=12):
        self.ball(x, y, z, r, m, sx, sy, sz, n)
        if m is not self.snowm and self.rnd.random() < self.amount:
            self.ball(x, y, z + 0.55 * r * sz, r * 0.92, self.snowm, sx, sy, sz * 0.5, n)


def _with_snow(fn, rnd, amount):
    snowm = mat(SNOW, rough=0.6, tex="flat")
    g = globals()
    old_tt, old_me = TT.ball, g["ball"]
    sb = _SnowBall(rnd, amount, snowm)
    TT.ball = g["ball"] = sb
    try:
        fn()
    finally:
        TT.ball, g["ball"] = old_tt, old_me


def _mats(cols):
    return [mat(c, rough=0.85, tex="roof") for c in cols]


AUTUMN = ("#b8961c", "#a87c18", "#c4a424", "#8c7420")


def _leaf(stage, cols, autumn=AUTUMN):
    if stage == 6:
        return []
    if stage == 5:
        return _mats(list(autumn) + [cols[0]])
    return _mats(cols)


def _keep(stage):
    return {4: 0.75, 5: 0.5}.get(stage, 1.0)


def _twigs(rnd, tips, m, n=3, L=0.9, r=0.05):
    """Fine twigs off branch tips (winter / dead crowns read as a haze, not a few sticks)."""
    out = []
    for t in tips:
        for _ in range(n):
            a = rnd.uniform(0, 2 * math.pi)
            e = (t[0] + L * math.cos(a), t[1] + L * math.sin(a), t[2] + L * rnd.uniform(0.1, 0.8))
            limb(t, e, r, r * 0.5, m, n=4)
            out.append(e)
    return out


# --------------------------------------------------------------------------- conifers

def conifer(rnd, stage, H, R, cols, bark_col, droop=0.45, tiers_per_m=0.9, leaders=1, flat=False):
    """Tiered conifer: drooping branches with needle clumps along them (Siberian spruce, pine, archa)."""
    s = SCALE[stage]
    H, R = H * s * rnd.uniform(0.92, 1.06), R * s * rnd.uniform(0.9, 1.1)
    bark = mat(TT.DEAD if stage == 6 else bark_col, rough=0.9, tex="roof")
    tr = 0.1 + 0.018 * H
    limb((0, 0, 0), (0, 0, H), tr, 0.04, bark, n=8)
    if stage == 6:
        for k in range(int(H / 1.3)):
            z = H * (0.15 + 0.8 * k / (H / 1.3))
            a = rnd.uniform(0, 2 * math.pi)
            L = R * (1 - z / H) * 0.8 + 0.3
            limb((0, 0, z), (L * math.cos(a), L * math.sin(a), z - 0.35 * L), 0.08, 0.03, bark, n=4)
        return
    mats = _leaf(stage, cols, TT.NEEDLES_DYING)
    keep = _keep(stage)
    tops = [(0.0, 0.0)]
    for _ in range(leaders - 1):
        tops.append((rnd.uniform(-0.25, 0.25) * R, rnd.uniform(-0.25, 0.25) * R))
    for li, (ox, oy) in enumerate(tops):
        hh = H * (1 if li == 0 else rnd.uniform(0.8, 0.92))
        z0 = 0.06 if li == 0 else 0.45
        if li:
            limb((0, 0, hh * 0.4), (ox, oy, hh), tr * 0.6, 0.04, bark, n=6)
        tiers = max(5, int(hh * tiers_per_m))
        for k in range(tiers):
            f = k / tiers
            if f < z0 - 0.06:
                continue
            z = hh * (0.06 + 0.9 * f)
            prof = (1 - f) ** (0.6 if flat else 0.95)
            r = R * prof * (1 if li == 0 else 0.7) + 0.2
            nb = max(5, int(11 * r))
            for j in range(nb):
                if rnd.random() > keep:
                    continue
                a = 2 * math.pi * (j + rnd.random() * 0.6) / nb + k
                L = r * rnd.uniform(0.7, 1.05)
                for t in (0.3, 0.55, 0.8, 1.0):
                    ball(ox * f + L * t * math.cos(a) + rnd.uniform(-0.1, 0.1),
                         oy * f + L * t * math.sin(a) + rnd.uniform(-0.1, 0.1),
                         z - droop * t * t * r + 0.15, 0.34 * s ** 0.5 * (1.15 - 0.4 * t),
                         rnd.choice(mats), sz=0.55, n=6)


def larch(rnd, stage, H, R, winter=False):
    """Dahurian larch: thin crooked trunk, sparse level branches with tufts; bare in winter."""
    s = SCALE[stage]
    H, R = H * s * rnd.uniform(0.9, 1.06), R * s * rnd.uniform(0.85, 1.1)
    bark = mat(TT.DEAD if stage == 6 else "#6a4a34", rough=0.9, tex="roof")
    twig = mat("#7a5232" if stage != 6 else TT.DEAD, rough=0.9, tex="roof")
    lean = (rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5))
    tr = 0.1 + 0.016 * H
    limb((0, 0, 0), (lean[0], lean[1], H), tr, 0.04, bark, n=8)
    mats = [] if winter else _leaf(stage, ("#6c9826", "#78a230", "#5c8820"), ("#c8a42c", "#d0ac30", "#b8902a"))
    keep = _keep(stage)
    tiers = max(4, int(H * 0.7))
    tips = []
    for k in range(tiers):
        f = k / tiers
        if f < 0.12:
            continue
        z = H * (0.05 + 0.92 * f)
        r = R * (1 - f) ** 0.8 + 0.2
        nb = max(3, int(5 * r))
        for j in range(nb):
            if rnd.random() > keep and stage >= 4:
                continue
            a = 2 * math.pi * (j + rnd.random() * 0.8) / nb + 1.7 * k
            L = r * rnd.uniform(0.6, 1.05)
            cx, cy = lean[0] * f, lean[1] * f
            tip = (cx + L * math.cos(a), cy + L * math.sin(a), z + L * rnd.uniform(-0.05, 0.25))
            limb((cx, cy, z), tip, 0.06 + 0.02 * s, 0.03, twig, n=4)
            tips.append(tip)
            for t in (0.45, 0.75, 1.0):
                p = (cx + (tip[0] - cx) * t, cy + (tip[1] - cy) * t, z + (tip[2] - z) * t)
                if mats:
                    ball(p[0], p[1], p[2] + 0.1, 0.42 * s ** 0.5, rnd.choice(mats), sz=0.6, n=6)
                elif winter and stage != 6:
                    ball(p[0], p[1], p[2], 0.25 * s ** 0.5, twig, sz=0.5, n=6)
    if winter and stage != 6:
        _twigs(rnd, tips, twig, 2, 0.6 * s ** 0.5, 0.03)


def winter_birch(rnd, stage, seed, street=False):
    """Birch in winter: white trunk, bare purple-brown boughs with snow lying along them, a haze of twigs.
    street: the town roadside tree, a full grown one with a denser, rounder crown of twigs (it stands in
    for a tree in leaf, so it must not read as a dead stick)."""
    s = SCALE[stage]
    H, R = TT.SIZE["birch"][0] * s * rnd.uniform(0.9, 1.04), TT.SIZE["birch"][1] * s * rnd.uniform(0.9, 1.08)
    if street:
        H, R = H * 0.95, R * 1.35
    bark = mat("#d8d4cc" if stage != 6 else TT.DEAD, rough=0.9, tex="roof")
    twig = mat("#5a4038" if stage != 6 else TT.DEAD, rough=0.9, tex="roof")
    snowm = mat(SNOW, rough=0.6, tex="flat")
    twig_st = mat("#4e4440", rough=0.9, tex="roof")      # street tree haze: greyer, not autumn leaves
    tr = 0.12 + 0.02 * H
    lean = (rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4))
    top = (lean[0], lean[1], H * (0.92 if stage != 6 else 0.65))
    limb((0, 0, 0), top, tr, tr * 0.3, bark, n=8)
    dark = mat("#2c2a28", tex="flat")
    for k in range(int(H / 1.6)):
        z = 0.6 + k * 1.4 + rnd.uniform(0, 0.5)
        if z > H * 0.6:
            break
        f = z / top[2]
        ball(lean[0] * f + tr * 0.6, lean[1] * f + tr * 0.4, z, tr * 0.7, dark, sz=0.25, n=6)
    nb = (11 if stage >= 2 else 5) + (7 if street else 0)
    tips = []
    for i in range(nb):
        f = 0.4 + 0.6 * (i + rnd.random() * 0.8) / nb
        z = top[2] * f
        a = rnd.uniform(0, 2 * math.pi)
        L = R * 0.95 * rnd.uniform(0.7, 1.1) * (1.15 - 0.5 * f)
        b0 = (lean[0] * f, lean[1] * f, z)
        tip = (b0[0] + L * math.cos(a), b0[1] + L * math.sin(a), z + L * 0.55 * rnd.uniform(0.6, 1.2))
        r0 = max(tr * 0.3, 0.07)
        limb(b0, tip, r0, r0 * 0.4, twig, n=6)
        if stage != 6:
            d = r0 * 0.9
            limb((b0[0], b0[1], b0[2] + d), (tip[0], tip[1], tip[2] + d * 0.5), r0 * 0.8, r0 * 0.25, snowm, n=5)
        tips.append(tip)
        tips.append(tuple(b0[k] + (tip[k] - b0[k]) * 0.6 for k in range(3)))
    if stage == 6:
        return
    if street:
        # a fuller crown made of branching, not of blobs: two more orders of ever finer twigs off
        # every bough (purple-brown haze at 1x), snow lying only along the stronger branches
        sub = []
        for t in tips:
            for _ in range(3):
                a = rnd.uniform(0, 2 * math.pi)
                L = rnd.uniform(0.9, 1.5) * s ** 0.5
                e = (t[0] + L * math.cos(a), t[1] + L * math.sin(a), t[2] + L * rnd.uniform(0.2, 0.9))
                limb(t, e, 0.06, 0.035, twig_st, n=5)
                if rnd.random() < 0.35:
                    limb((t[0], t[1], t[2] + 0.05), (e[0], e[1], e[2] + 0.04), 0.05, 0.02, snowm, n=4)
                sub.append(e)
        _twigs(rnd, sub, twig_st, 6, 0.8 * s ** 0.5, 0.04)
        return
    tw = _twigs(rnd, tips, twig, 4, 0.9 * s ** 0.5 + 0.2, 0.04)
    for p in tw:                          # twig haze: small, dark, here and there frosted
        ball(p[0], p[1], p[2] - 0.15, 0.3 * s ** 0.5, twig if rnd.random() < 0.8 else snowm, sz=0.7, n=6)


# --------------------------------------------------------------------------- broadleaves

def broadleaf(rnd, stage, H, R, cols, bark_col, trunk_h=0.6, crown_z=0.6, crown_rz=0.35, nbr=7, rise=0.6,
              density=160, size=0.55, stems=1, whitewash=False, droop=0.0, autumn=AUTUMN, lean=0.0):
    s = SCALE[stage]
    H, R = H * s * rnd.uniform(0.92, 1.06), R * s * rnd.uniform(0.9, 1.1)
    bark = mat(TT.DEAD if stage == 6 else bark_col, rough=0.9, tex="roof")
    mats = _leaf(stage, cols, autumn)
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
        tips += TT._branches(rnd, (top[0] * 0.5, top[1] * 0.5, 0), H * trunk_h * 1.1, R * 0.85,
                             max(3, nbr // stems + 1), rise, tr * 0.4, bark, 0.35)
    if whitewash and stage != 6:          # Soviet orchards: lime-washed trunk base
        limb((0, 0, 0), (0, 0, 1.1 * min(1, s * 1.4)), tr * 1.12, tr * 1.06, mat("#e4e2da", tex="plaster"), n=8)
    if not mats:
        _twigs(rnd, tips, bark, 2, 0.6 * s ** 0.5 + 0.2, 0.04)
        return
    size = size * max(0.6, s)
    TT._clumps(rnd, (0, 0, H * crown_z), R, R, H * crown_rz, int(density * s + 15), size, mats, keep, droop=droop)
    for t in tips:
        TT._clumps(rnd, t, R * 0.35, R * 0.35, R * 0.3, int(10 * s + 3), size, mats, keep, droop=droop)


def poplar_pyr(rnd, stage):
    """Uzbek pyramidal poplar (Populus bolleana): narrow column, whitish bark, silvery leaves."""
    s = SCALE[stage]
    H, R = 22.0 * s * rnd.uniform(0.92, 1.06), 1.8 * s * rnd.uniform(0.9, 1.1)
    bark = mat(TT.DEAD if stage == 6 else "#c4c0b4", rough=0.9, tex="roof")
    tr = 0.12 + 0.02 * H
    limb((0, 0, 0), (0, 0, H * 0.97), tr, tr * 0.3, bark, n=8)
    tips = TT._branches(rnd, (0, 0, 0), H * 0.85, R * 0.55, 12, 2.0, tr * 0.25, bark, 0.12)
    mats = _leaf(stage, ("#5a8c1c", "#729638", "#849c50"), ("#c4ac2c", "#b89c28", "#cbb440"))
    if not mats:
        return
    keep = _keep(stage)
    n = int(170 * s + 20)
    for _ in range(int(n * 2.4)):
        if rnd.random() > keep:
            continue
        w = rnd.uniform(0, 1)
        z = H * (0.12 + 0.86 * w)
        rr = R * (1.0 - 0.75 * w ** 2) * math.sqrt(rnd.random()) * (0.55 + 0.45 * math.sin(math.pi * min(1, w * 1.6 + 0.2)))
        a = rnd.uniform(0, 2 * math.pi)
        ball(rr * math.cos(a), rr * math.sin(a), z, 0.4 * max(0.6, s) * rnd.uniform(0.8, 1.2), rnd.choice(mats),
             sz=rnd.uniform(0.8, 1.2), n=6)


def shrub(rnd, stage, H, R, cols, bark_col, stems=5, twisted=0.0, sparse=1.0, size=0.35, bloom=None, domes=1,
          autumn=("#a08a4c", "#8c7a44")):
    """Multi-stem desert / tugai shrubs: saxaul, tamarisk, oleaster, camel thorn."""
    s = SCALE[stage]
    H, R = H * s * rnd.uniform(0.9, 1.1), R * s * rnd.uniform(0.9, 1.1)
    bark = mat(TT.DEAD if stage == 6 else bark_col, rough=0.9, tex="roof")
    cols = list(cols) + ([bloom] if bloom and stage in (2, 3) else [])
    mats = _leaf(stage, cols, autumn)
    keep = _keep(stage) * sparse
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
            r0 = (0.05 + 0.03 * H) * (1.6 if twisted else 1.0)
            limb((dx, dy, 0), mid, r0, r0 * 0.7, bark, n=5)
            limb(mid, tip, r0 * 0.7, r0 * 0.3, bark, n=5)
            tips.append(tip)
            tips.append(mid)
        if not mats:
            _twigs(rnd, tips, bark, 2, 0.4 * s ** 0.5 + 0.1, 0.025)
            continue
        for t in tips:
            TT._clumps(rnd, (t[0], t[1], t[2] - 0.1 * hh), R * 0.4, R * 0.4, hh * 0.22, int(14 * s + 4),
                       size * max(0.6, s), mats, keep)
        TT._clumps(rnd, (dx, dy, hh * 0.6), R * 0.7, R * 0.7, hh * 0.3, int(30 * s + 6), size * max(0.6, s), mats, keep)


# --------------------------------------------------------------------------- species

def _build(species, stage, rnd, seed, snow, street=False):
    if species == "sib_spruce":
        conifer(rnd, stage, 17.0, 2.4, ("#245a1a", "#2a621e", "#1e4e16"), "#463a2e", droop=0.55, tiers_per_m=1.0)
    elif species == "sib_pine":
        conifer(rnd, stage, 17.0, 3.6, ("#2a5a1a", "#30641e", "#244e16"), "#5a4434", droop=0.2, tiers_per_m=0.75,
                leaders=3, flat=True)
    elif species == "larch":
        larch(rnd, stage, 15.0, 3.0, winter=snow)
    elif species == "birch":
        if snow:
            winter_birch(rnd, stage, seed, street=street)
        else:
            TT.build("birch", stage, seed)
    elif species == "juniper":
        conifer(rnd, stage, 8.0, 2.4, ("#2c6a1c", "#347420", "#245c18"), "#6a5444", droop=0.15, tiers_per_m=1.6,
                leaders=2, flat=True)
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
    elif species == "camelthorn":
        shrub(rnd, stage, 1.8, 1.6, ("#7a9428", "#86a032", "#6c8622"), "#7a6448", stems=6, sparse=1.0, size=0.28,
              domes=3)
    else:
        raise ValueError(species)


def build(species="sib_spruce", stage=3, seed=1, snow=False, street=False):
    rnd = random.Random(seed * 37 + stage)
    if snow and stage != 6:
        amount = {"birch": 0.0, "larch": 0.35}.get(species, 0.5)
        if species == "birch":
            _build(species, stage, rnd, seed, snow, street)
        else:
            _with_snow(lambda: _build(species, stage, rnd, seed, snow), random.Random(seed), amount)
    else:
        _build(species, stage, rnd, seed, snow)
