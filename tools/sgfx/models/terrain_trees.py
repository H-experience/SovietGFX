"""Temperate trees for a Russian forest: birch, spruce, pine, poplar, lime, oak.

build(species, stage, seed): stage 0..2 growing, 3 grown, 4 thinning, 5 dying (autumn colours,
sparse), 6 dead (bare branches). The tree stands on the origin. Crowns are made of many small
leaf clumps on a branch skeleton, so the silhouette is ragged and the light falls through.
"""
import math, random
from kit import mat, limb, ball, cone, mesh

# size of a grown tree in metres: (height, crown radius)
SIZE = {"birch": (17.0, 4.0), "spruce": (19.0, 3.6), "pine": (19.0, 4.2), "poplar": (20.0, 2.8),
        "lime": (15.5, 5.0), "oak": (15.0, 5.6)}
SCALE = {0: 0.36, 1: 0.56, 2: 0.82, 3: 1.12, 4: 1.12, 5: 1.12, 6: 1.12}
# kit.grade() halves the saturation, so these are greener than they will look
LEAF = {"birch": ("#6c9a1c", "#7ca626", "#5c8818"), "spruce": ("#2c6418", "#346e1c", "#245614"),
        "pine": ("#4c7a14", "#58861a", "#406c10"), "poplar": ("#4e861c", "#5a9222", "#447818"),
        "lime": ("#4a7c18", "#56881e", "#3e6e14"), "oak": ("#44741a", "#50801e", "#3a6614")}
AUTUMN = ("#b08c1c", "#9c6c18", "#c09c24", "#8c7420")
NEEDLES_DYING = ("#7a6c2c", "#6c5c28", "#5c5a2c")
BARK = {"birch": "#d8d4cc", "spruce": "#4a3a2c", "pine": "#8a5a3a", "poplar": "#6c665c",
        "lime": "#4c443c", "oak": "#4a4238"}
DEAD = "#5c5650"


def _leafmats(species, stage, rnd):
    if stage == 5:
        cols = (list(NEEDLES_DYING) if species in ("spruce", "pine") else list(AUTUMN)) + [LEAF[species][0]]
    elif stage == 6:
        return []
    else:
        cols = list(LEAF[species])
    return [mat(c, rough=0.85, tex="roof") for c in cols]


def _clumps(rnd, centre, rx, ry, rz, n, size, mats, keep=1.0, droop=0.0):
    """n leaf clumps in an ellipsoid; keep < 1 thins the crown."""
    cx, cy, cz = centre
    for _ in range(int(n * 2.4)):
        if rnd.random() > keep:
            continue
        while True:
            u, v, w = rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)
            if u * u + v * v + w * w <= 1:
                break
        r = size * 0.68 * rnd.uniform(0.7, 1.25)
        z = cz + w * rz - droop * (u * u + v * v) * rz
        ball(cx + u * rx, cy + v * ry, z, r, rnd.choice(mats), sz=rnd.uniform(0.7, 1.0), n=6)


def _branches(rnd, base, top, length, count, rise, r0, m, z0f=0.35):
    """Branches from the trunk between z0f and the top; returns their tips."""
    tips = []
    (x, y, z0), zt = base, top
    for i in range(count):
        f = z0f + (1 - z0f) * (i + rnd.random() * 0.8) / count
        z = z0 + (zt - z0) * f
        a = rnd.uniform(0, 2 * math.pi)
        L = length * rnd.uniform(0.7, 1.1) * (1.15 - 0.5 * f)
        tip = (x + L * math.cos(a), y + L * math.sin(a), z + L * rise * rnd.uniform(0.6, 1.2))
        limb((x, y, z), tip, max(r0, 0.09), max(r0 * 0.35, 0.05), m, n=6)
        tips.append(tip)
    return tips


def build(species="birch", stage=3, seed=1):
    rnd = random.Random(seed * 31 + stage)
    H, R = SIZE[species]
    s = SCALE[stage]
    H, R = H * s * rnd.uniform(0.93, 1.05), R * s * rnd.uniform(0.92, 1.08)
    mats = _leafmats(species, stage, rnd)
    keep = {4: 0.75, 5: 0.5}.get(stage, 1.0)
    bark = mat(DEAD if stage == 6 else BARK[species], rough=0.9, tex="roof")
    tr = 0.12 + 0.02 * H                                   # trunk radius
    if species == "birch":
        lean = (rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4))
        top = (lean[0], lean[1], H * 0.92)
        limb((0, 0, 0), top, tr, tr * 0.3, bark, n=8)
        dark = mat("#2c2a28", tex="flat")
        for k in range(int(H / 1.6)):                       # black lenticels on the white bark
            z = 0.6 + k * 1.4 + rnd.uniform(0, 0.5)
            if z > H * 0.6:
                break
            f = z / top[2]
            ball(lean[0] * f + tr * 0.6, lean[1] * f + tr * 0.4, z, tr * 0.7, dark, sz=0.25, n=6)
        tips = _branches(rnd, (0, 0, 0), H * 0.9, R * 0.9, 9 if stage >= 2 else 4, 0.35, tr * 0.35, bark, 0.4)
        if mats:
            for t in tips:                                  # drooping, airy clumps
                _clumps(rnd, (t[0] * 0.8, t[1] * 0.8, t[2] - 0.6 * s), R * 0.45, R * 0.45, H * 0.13,
                        int(26 * s + 6), 0.42 * max(0.6, s), mats, keep, droop=0.6)
            _clumps(rnd, (lean[0], lean[1], H * 0.72), R * 0.7, R * 0.7, H * 0.22, int(60 * s + 10),
                    0.45 * max(0.6, s), mats, keep)
    elif species in ("spruce", "pine"):
        if species == "spruce":
            limb((0, 0, 0), (0, 0, H), tr, 0.05, bark, n=8)
            if mats:
                tiers = max(5, int(H / 1.1))
                for k in range(tiers):
                    f = k / tiers
                    z = H * (0.06 + 0.9 * f)
                    r = R * (1 - f) ** 0.95 + 0.25
                    nb = max(6, int(13 * r))
                    for j in range(nb):
                        if rnd.random() > keep:
                            continue
                        a = 2 * math.pi * (j + rnd.random() * 0.6) / nb + k
                        L = r * rnd.uniform(0.75, 1.05)
                        # drooping branch with clumps along it
                        for t in (0.25, 0.45, 0.65, 0.82, 0.98):
                            ball(L * t * math.cos(a) + rnd.uniform(-0.1, 0.1), L * t * math.sin(a) + rnd.uniform(-0.1, 0.1),
                                 z - 0.45 * t * t * r + 0.15, 0.36 * s ** 0.5 * (1.15 - 0.4 * t),
                                 rnd.choice(mats), sz=0.5, n=6)
            else:
                for k in range(int(H / 1.2)):
                    z = H * (0.1 + 0.85 * k / (H / 1.2))
                    a = rnd.uniform(0, 2 * math.pi)
                    L = R * (1 - z / H) + 0.3
                    limb((0, 0, z), (L * math.cos(a), L * math.sin(a), z - 0.3 * L), 0.09, 0.04, bark, n=4)
        else:                                               # Scots pine: tall bare red trunk, flat crown
            lean = (rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5))
            limb((0, 0, 0), (lean[0], lean[1], H), tr, 0.06, bark, n=8)
            tips = _branches(rnd, (0, 0, 0), H, R * 1.0, 7 if stage >= 2 else 4, 0.25, tr * 0.3, bark, 0.55)
            if mats:
                for t in tips:
                    _clumps(rnd, t, R * 0.42, R * 0.42, H * 0.07, int(16 * s + 5), 0.5 * max(0.6, s), mats, keep)
                _clumps(rnd, (lean[0], lean[1], H * 0.9), R * 0.5, R * 0.5, H * 0.08, int(20 * s + 5),
                        0.5 * max(0.6, s), mats, keep)
    else:
        trunk_h = {"poplar": 0.95, "lime": 0.7, "oak": 0.55}[species]
        limb((0, 0, 0), (0, 0, H * trunk_h), tr * (1.3 if species == "oak" else 1.0), tr * 0.4, bark, n=8)
        if species == "poplar":
            tips = _branches(rnd, (0, 0, 0), H * 0.95, R * 0.6, 8, 1.6, tr * 0.25, bark, 0.15)
            crown = ((0, 0, H * 0.58), R * 0.85, R * 0.85, H * 0.42, int(150 * s + 15), 0.48)
        elif species == "lime":
            tips = _branches(rnd, (0, 0, 0), H * 0.7, R * 0.8, 8, 0.7, tr * 0.35, bark, 0.3)
            crown = ((0, 0, H * 0.6), R, R, H * 0.38, int(170 * s + 15), 0.55)
        else:
            tips = _branches(rnd, (0, 0, 0), H * 0.6, R * 0.95, 7, 0.45, tr * 0.45, bark, 0.4)
            crown = ((0, 0, H * 0.62), R, R, H * 0.33, int(170 * s + 15), 0.6)
        if mats:
            c, rx, ry, rz, n, size = crown
            _clumps(rnd, c, rx, ry, rz, n, size * max(0.6, s), mats, keep)
            for t in tips:
                _clumps(rnd, t, R * 0.35, R * 0.35, R * 0.3, int(10 * s + 3), size * max(0.6, s), mats, keep)
