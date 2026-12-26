"""The landscape's broadleaves, Scots pine and larch (sprites 1576..1946, 4626) and the trees in towns, one grown skeleton per tree.

Reached through terrain_trees.build(wood=True) and climate_trees.build(wood=True) for the landscape, through their street=True
for the roadside trees, and through treeplace.py (town=True, the planted shapes of TOWN) for the trees in house plots, parks,
monuments and industries. Spruce, Siberian pine and juniper have no entry in TREES and stay with conifer_body().

How a tree is made (no lobes, so nothing can read as a ball):
1. A field f(p) says where foliage is: the outline of the species (prof: radius over height, bent and uneven round
   the trunk) cut up by 3D noise. squash > 1 lies the noise down (the storeys of oak and pine), < 1 stands it up
   (poplar, hanging birch and willow). gap opens bays and holes with sky in them.
2. Branches grow from the trunk towards points of that field (space colonisation), so boughs run where leaves are
   and show in the gaps. They are swept tubes, thinner with every fork; the trunk has a root flare and mottled bark.
3. Leaf cards sit on the field's surface and face away from it. Their tone comes from how much foliage lies between
   them and the sun: light tops, dark undersides. This is what keeps a wood calm at 1x: tone follows form and is
   not random per leaf.

stage as in terrain_trees.py: 0..2 growing, 3 grown, 4 thinning, 5 dying, 6 dead."""
import math, random
import numpy as np
from mathutils import Matrix, Vector, kdtree, noise
from kit import mat

SCALE = {0: 0.36, 1: 0.56, 2: 0.82, 3: 1.12, 4: 1.12, 5: 1.12, 6: 1.12}
SUN = Vector((1.0, 0.35, 1.25)).normalized()          # render.py's sun

# H, R: grown size in metres before SCALE (as in terrain_trees.SIZE and climate_trees). z0: where the crown begins.
# fork: how far up the trunk stays one stem. feat: size of the leaf masses in crown radii. hang: hanging sprays.
D = dict(z0=0.3, prof=((0, 0.3), (0.3, 1), (0.7, 0.85), (1, 0.2)), feat=0.62, squash=1.3, gap=0.1, edge=0.8, card=0.36,
         hang=0.0, fork=0.7, rise=0.2, stems=1, lean=0.0, tr=1.0, asym=0.18, cover=2.3, mute=0.35, bark=("#5a5048",),
         thin=1.0, stretch=1.0, goals=230, near=1.15, trim=True, shell=False, tidy=False, skin="")
TREES = {
    "birch": dict(tidy=True, skin="birch", H=17.0, R=4.0, z0=0.27, prof=((0, 0.5), (0.22, 1), (0.5, 0.84), (0.8, 0.5), (1, 0.12)), squash=0.8, gap=0.24, edge=0.65,
                  feat=0.6, card=0.3, hang=0.5, fork=0.93, tr=0.8, rise=0.45,
                  cols=("#84942a", "#768824", "#8c9a34"), bark=("#d4d0c8", "#c4c0b8", "#3a3632", "#78716a")),
    "aspen": dict(tidy=True, H=17.0, R=3.4, z0=0.38, prof=((0, 0.45), (0.3, 0.95), (0.6, 1), (0.85, 0.62), (1, 0.15)), gap=0.24, edge=0.65, feat=0.72,
                  card=0.3, fork=0.76, tr=0.8, rise=0.4, cols=("#6e8046", "#788a4e", "#647440"), bark=("#8c9284", "#80867a", "#5c5e56")),
    "oak": dict(H=15.0, R=5.7, z0=0.27, prof=((0, 0.75), (0.22, 1), (0.5, 0.97), (0.8, 0.74), (1, 0.35)), squash=1.9, gap=0.24, edge=0.6,
                feat=0.5, fork=0.36, tr=1.3, rise=0.05, cols=("#4a5e1e", "#546624", "#42521a"), bark=("#4a4238", "#3c362e")),
    "maple": dict(H=13.0, R=4.8, z0=0.27, prof=((0, 0.7), (0.25, 1), (0.6, 0.9), (0.85, 0.6), (1, 0.18)), squash=1.7, gap=0.22, edge=0.65, feat=0.52,
                  fork=0.42, rise=0.25, cols=("#5e7c26", "#68862c", "#547022"), bark=("#5a5048", "#4a423c")),
    "lime": dict(H=15.5, R=5.0, z0=0.17, prof=((0, 0.6), (0.25, 1), (0.55, 0.95), (0.82, 0.66), (1, 0.15)), squash=1.4, gap=0.16, edge=0.7,
                 feat=0.5, fork=0.6, rise=0.25, hang=0.12, cols=("#5c7c20", "#668626", "#52721c"), bark=("#4c443c", "#3e3832")),
    "poplar": dict(H=20.0, R=2.8, z0=0.14, prof=((0, 0.5), (0.3, 0.95), (0.6, 1), (0.85, 0.65), (1, 0.15)), squash=0.55, shell=True, gap=0.14, edge=0.75,
                   feat=0.75, fork=0.8, rise=0.9, cols=("#56722c", "#607c32", "#4c6826"), bark=("#6c665c", "#5a544c")),
    "pine": dict(H=19.0, R=4.2, z0=0.47, prof=((0, 0.75), (0.3, 0.9), (0.65, 1), (0.9, 0.8), (1, 0.4)), squash=2.7, gap=0.36, feat=0.6, edge=0.45, goals=110, trim=False,
                 card=0.34, fork=0.9, rise=0.1, tr=0.9, mute=0.15, stretch=1.5, thin=0.7, asym=0.25,
                 cols=("#3a5430", "#425c34", "#32482a"), bark=("#8a5a3a", "#74503a")),
    "larch": dict(H=15.0, R=3.0, bark=("#6a4a34", "#5a4030"), mute=0.3, cols=("#7e8e2e", "#8a9a34", "#74842c")),
    # sub-tropical
    "chinar": dict(skin="blotch", H=17.0, R=5.0, z0=0.27, prof=((0, 0.5), (0.3, 1), (0.6, 1), (0.85, 0.72), (1, 0.3)), squash=1.7, gap=0.22, edge=0.62, feat=0.52,
                   fork=0.4, tr=1.2, cols=("#527e1a", "#5e8a20", "#466e16"), bark=("#8c8256", "#746840", "#684c2c", "#4a3820")),
    "walnut": dict(tidy=True, skin="blotch", H=14.0, R=5.6, z0=0.22, prof=((0, 0.5), (0.3, 1), (0.6, 0.95), (0.85, 0.7), (1, 0.25)), squash=1.8, gap=0.2, edge=0.62, feat=0.5,
                   fork=0.35, tr=1.15, cols=("#4a7a20", "#548422", "#406c1a"), bark=("#7c6c48", "#6a5a38", "#5c462a", "#44341e")),
    "karagach": dict(H=12.0, R=4.4, z0=0.27, prof=((0, 0.3), (0.35, 0.72), (0.7, 1), (0.9, 0.85), (1, 0.45)), squash=1.5, gap=0.18, edge=0.65, feat=0.52,
                     fork=0.32, rise=0.4, cols=("#446c16", "#4e781a", "#3a6012"), bark=("#5a5048", "#4a423c")),
    "mulberry": dict(H=8.0, R=4.0, z0=0.27, prof=((0, 0.55), (0.35, 1), (0.7, 0.85), (1, 0.35)), squash=0.8, gap=0.1, feat=0.45,
                     fork=0.3, rise=0.3, tr=1.3, cols=("#467818", "#52841c", "#3c6a14"), bark=("#6a5a48", "#584a3c")),
    "apricot": dict(H=6.0, R=3.0, z0=0.26, prof=((0, 0.6), (0.3, 1), (0.65, 0.85), (1, 0.3)), squash=1.6, gap=0.24, edge=0.6, asym=0.28, feat=0.5, fork=0.28, tr=1.2,
                    cols=("#628e1e", "#6e9824", "#567e18"), bark=("#5a4a3c", "#4a3e34")),
    "pistachio": dict(H=5.0, R=3.0, z0=0.2, prof=((0, 0.55), (0.35, 1), (0.7, 0.85), (1, 0.35)), squash=1.9, gap=0.26, edge=0.55, asym=0.3, feat=0.5, stems=3,
                      fork=0.35, lean=0.5, cols=("#628c1c", "#6e9824", "#567e18"), bark=("#6a5c4c", "#584c40")),
    "turanga": dict(H=11.0, R=4.2, z0=0.26, prof=((0, 0.45), (0.35, 0.9), (0.7, 1), (1, 0.35)), squash=1.4, gap=0.2, feat=0.52, stems=2,
                    fork=0.45, lean=0.35, cols=("#5e9228", "#6c9c38", "#528420"), bark=("#7a7062", "#645c50")),
    "willow": dict(H=10.0, R=4.4, z0=0.2, prof=((0, 0.85), (0.3, 1), (0.65, 0.88), (0.88, 0.55), (1, 0.25)), squash=0.55, gap=0.12, feat=0.5,
                   hang=1.0, stems=2, fork=0.45, lean=0.25, card=0.3, stretch=1.7, thin=0.65,
                   cols=("#5e9424", "#6c9e34", "#52861e"), bark=("#5e5444", "#4c4438")),
    "poplar_pyr": dict(skin="blotch", H=22.0, R=1.8, z0=0.09, prof=((0, 0.6), (0.18, 1), (0.45, 0.9), (0.75, 0.6), (1, 0.12)), squash=0.4, gap=-0.02,
                       feat=1.0, edge=1.1, trim=False, shell=True, fork=0.9, rise=1.6, card=0.32, asym=0.03, tr=0.85,
                       cols=("#5a8c1c", "#6a9230", "#789848"), bark=("#847448", "#705e38", "#62482a", "#48361e")),
    "oleaster": dict(H=5.5, R=3.0, z0=0.1, prof=((0, 0.6), (0.3, 1), (0.65, 0.85), (1, 0.35)), gap=0.22, edge=0.6, asym=0.3, feat=0.5, stems=4, fork=0.4,
                     lean=0.6, card=0.3, stretch=1.5, thin=0.7, cols=("#7c9c48", "#88a456", "#70903e"), bark=("#5c5044",)),
    "tamarisk": dict(H=4.0, R=2.4, z0=0.12, prof=((0, 0.4), (0.4, 0.85), (0.75, 1), (1, 0.6)), squash=0.6, gap=0.2, feat=0.5, stems=6,
                     fork=0.6, rise=0.8, lean=0.7, card=0.24, stretch=1.8, thin=0.6, bloom="#b08c78",
                     cols=("#6e9030", "#7a9a3c", "#628428"), bark=("#6a4a3c",)),
    "saxaul": dict(H=5.0, R=2.8, z0=0.25, prof=((0, 0.4), (0.4, 0.9), (0.75, 1), (1, 0.55)), gap=0.42, edge=0.5, feat=0.45, stems=3, fork=0.45, lean=0.7,
                   card=0.24, stretch=2.0, thin=0.5, tr=1.5, cols=("#6e8c28", "#7a9630", "#627e22"), bark=("#6a5c4a", "#584c3e")),
    "camelthorn": dict(H=1.8, R=1.8, z0=0.02, prof=((0, 0.8), (0.4, 1), (0.75, 0.8), (1, 0.35)), gap=0.2, feat=0.45, stems=5, fork=0.4, lean=1.0,
                       card=0.2, stretch=1.7, thin=0.6, cols=("#7a9428", "#86a032", "#6c8622"), bark=("#7a6448",)),
}
# The trees people plant: in house plots, parks and along streets (build(town=True), through treeplace.py). The same skeletons and leaves,
# but nursery shapes: a clear trunk pruned up above people's heads, an even crown, and masses large enough to read on a tree only 20
# pixels tall at 1x (feat, card). What is not here stands in a town as it does in the forest.
TOWN = {
    "lime": dict(R=4.5, z0=0.27, prof=((0, 0.55), (0.25, 1), (0.55, 0.9), (0.82, 0.58), (1, 0.15)), feat=0.7, gap=0.2, edge=0.7, fork=0.6),
    "maple": dict(R=4.4, z0=0.3, prof=((0, 0.6), (0.3, 1), (0.65, 0.92), (0.88, 0.6), (1, 0.2)), feat=0.66, gap=0.22),
    "chestnut": dict(H=14.0, R=4.7, z0=0.26, prof=((0, 0.7), (0.25, 1), (0.6, 0.94), (0.85, 0.66), (1, 0.25)), squash=1.9, feat=0.7, gap=0.2, edge=0.66,
                     fork=0.45, tr=1.2, card=0.42, cols=("#4c6a1e", "#587624", "#44601a"), bark=("#54483e", "#443a32")),
    "poplar": dict(H=20.0, R=3.0, z0=0.16, prof=((0, 0.5), (0.2, 0.95), (0.5, 1), (0.8, 0.7), (1, 0.15)), squash=0.55, feat=0.9, gap=0.14, edge=0.8,
                   fork=0.85, rise=1.2, asym=0.08, tr=0.85, cols=("#56722c", "#607c32", "#4c6826"), bark=("#6c665c", "#565048")),
    "rowan": dict(H=9.0, R=2.9, z0=0.28, prof=((0, 0.45), (0.3, 0.95), (0.65, 1), (0.88, 0.65), (1, 0.25)), squash=1.1, feat=0.7, gap=0.24, edge=0.66,
                  fork=0.5, rise=0.5, bloom="#8e4a24", bloomed=0.12, cols=("#66802c", "#728a34", "#5a7226"), bark=("#7a746a", "#645e56")),
    "birch": dict(R=3.7, feat=0.72, gap=0.2),
    "oak": dict(feat=0.62, gap=0.2),
    # the avenue lime (sprite 4626): one sprite, a tree every 8 m on both sides, so slim enough for sky and house between
    # two crowns, clear of the pavement, and without a lean or a bough that the eye finds again in every tree of the row
    "street_lime": dict(H=15.5, R=3.7, z0=0.3, prof=((0, 0.5), (0.25, 0.95), (0.5, 1), (0.8, 0.66), (1, 0.15)), squash=1.4, feat=0.56, gap=0.27, edge=0.75, tr=0.75,
                        asym=0.05, fork=0.75, rise=0.5, cols=("#5c7a24", "#68862c", "#52701e"), bark=("#4c443c", "#3e3832")),
    "chinar": dict(R=4.8, feat=0.66),
    # a yard's low fruit bush on several stems, wider than high, with a broken outline (its smooth forerunner read as a green ball)
    "pomegranate": dict(H=3.8, R=2.0, z0=0.1, prof=((0, 0.5), (0.35, 0.95), (0.7, 1), (1, 0.45)), gap=0.26, edge=0.55, asym=0.3, feat=0.6, stems=4, fork=0.4,
                        lean=0.6, card=0.3, cols=("#567c28", "#64882e", "#4c6e20"), bark=("#6a5a48", "#584a3c")),
    "karagach": dict(feat=0.66),
}
SOUTH = {"pomegranate", "chinar", "walnut", "karagach", "mulberry", "apricot", "pistachio", "turanga", "willow", "poplar_pyr", "oleaster",
         "tamarisk", "saxaul", "camelthorn"}
# autumn: straw, ochre, tan and a rest of green. The light of the scene turns a pure yellow albedo peach, so these lean green.
AUTUMN = {"birch": ("#a8a034", "#988f2e", "#8e9430"),
          "aspen": ("#a09434", "#8c8a34", "#94802e"),
          "maple": ("#8a602c", "#907432", "#747032"),
          "oak": ("#70622a", "#7c6a2c", "#5e5e26"),
          "larch": ("#aa9c3c", "#9a9036", "#8e8c3a")}
AUTUMN_ANY = ("#9a8c34", "#8c7e30", "#7e8030")
NEEDLES_DYING = ("#7a6c2c", "#6c5c28", "#5c5a2c")
DEAD = ("#5c5650", "#6a645c", "#4a4540")
TWIG = {"birch": ("#8a766c", "#968278", "#7e6a62"), "larch": ("#806c58", "#8e7a64", "#70604e")}
SNOW = "#c9d0d6"            # duller than fresh snow on the ground: thin lines of pure white flicker at 1x


def _hex(c, k):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(int(c[i:i + 2], 16) * k))) for i in (1, 3, 5))


def _fbm(v):
    return 1.25 * noise.noise(v) + 0.45 * noise.noise(v * 2.3)


class Field:
    """Where the foliage is: f(p) > 0. Small positive values are its surface."""

    def __init__(self, t, H, R, rnd, thin=0.0):
        self.t, self.H, self.R = t, H, R
        self.zb = H * t["z0"]
        self.off = Vector([rnd.uniform(-90, 90) for _ in range(3)])
        self.fq = 1.0 / (R * t["feat"])
        self.gap = t["gap"] + 0.1 + thin
        a = rnd.uniform(0, 2 * math.pi)
        self.sx, self.sy = math.cos(a) * t["asym"] * R, math.sin(a) * t["asym"] * R

    def axis(self, h):
        """The crown's middle at height h: it leans out to one side and comes back at the top."""
        k = math.sin(math.pi * min(1.0, max(0.0, h)) * 0.9)
        return self.sx * k, self.sy * k

    def radius(self, h):
        p = self.t["prof"]
        for (h0, r0), (h1, r1) in zip(p, p[1:]):
            if h <= h1:
                u = (h - h0) / (h1 - h0)
                u = u * u * (3 - 2 * u)
                return r0 + (r1 - r0) * u
        return p[-1][1]

    def __call__(self, p):
        h = (p.z - self.zb) / (self.H - self.zb)
        if not 0 <= h <= 1:
            return -1.0
        ax, ay = self.axis(h)
        x, y = p.x - ax, p.y - ay
        rho = math.hypot(x, y)
        a = math.atan2(y, x)
        r = self.R * self.radius(h) * (0.9 + 0.3 * noise.noise(Vector((math.cos(a), math.sin(a), h * 2)) * 1.1 + self.off))
        e = rho / max(r, 0.05)
        if e > 1.03:
            return -1.0
        q = Vector((p.x, p.y, p.z * self.t["squash"])) * self.fq + self.off
        v = (1 - e) * self.t["edge"] + 0.95 * _fbm(q) - self.gap - 0.25 * max(0.0, h - 0.85) / 0.15
        return min(v, (1.04 - e) * 0.7) if self.t["shell"] else v       # shell: a closed column ends at its outline too

    def normal(self, p, d=0.35):
        g = Vector((self(p + Vector((d, 0, 0))) - self(p - Vector((d, 0, 0))),
                    self(p + Vector((0, d, 0))) - self(p - Vector((0, d, 0))),
                    self(p + Vector((0, 0, d))) - self(p - Vector((0, 0, d)))))
        return -g.normalized() if g.length > 1e-5 else Vector((0, 0, 1))

    def sample(self, rnd):
        """A random point of the outline's volume."""
        z = rnd.random()
        a, r = rnd.uniform(0, 2 * math.pi), self.R * 1.1 * math.sqrt(rnd.random())
        ax, ay = self.axis(z)
        return Vector((ax + r * math.cos(a), ay + r * math.sin(a), self.zb + z * (self.H - self.zb)))


# --------------------------------------------------------------------------- wood

def skeleton(t, H, R, s, rnd, goals):
    """Positions, parents and the number of stem nodes: the stems, then branches growing to the goals (space colonisation)."""
    pos, par = [Vector((0, 0, 0))], [-1]
    step = max(0.22, 0.5 * s)
    for k in range(t["stems"]):
        a = 2 * math.pi * k / t["stems"] + rnd.uniform(-0.5, 0.5)
        out = t["lean"] * rnd.uniform(0.6, 1.2) if t["stems"] > 1 else rnd.uniform(0.0, 0.015 if t["shell"] else 0.05)
        d = Vector((math.cos(a) * out, math.sin(a) * out, 1.0)).normalized()
        n = max(2, int(H * t["fork"] * (1 if k == 0 else rnd.uniform(0.7, 1)) / step))
        cur = 0
        for _ in range(n):
            bend = 0.012 if t["shell"] else 0.035 if t["fork"] > 0.55 else 0.08     # a narrow crown must keep its stem inside
            d = (d + Vector((rnd.gauss(0, bend), rnd.gauss(0, bend), 0.3 if t["stems"] == 1 else 0.03))).normalized()
            pos.append(pos[cur] + d * step)
            par.append(cur)
            cur = len(pos) - 1
    stem = len(pos)
    A = np.array([tuple(g) for g in goals])
    P = np.array([tuple(p) for p in pos])
    first = 1 if P[:, 2].max() < 1.2 else int(np.argmax(P[:, 2] > H * t["z0"] * 0.75))      # no boughs near the ground
    dist = np.full(len(A), 1e9)
    near = np.zeros(len(A), int)
    rho = np.hypot(A[:, 0], A[:, 1])

    def update(idx):
        for i in idx:
            dd = np.linalg.norm(A - np.array(tuple(pos[i])), axis=1)
            # boughs run outwards and up: a goal further in or below is served by another one, not by an arc round the crown
            dd = dd * np.where(rho < math.hypot(pos[i].x, pos[i].y) - step * 0.5, 1.9, 1.0) * np.where(A[:, 2] < pos[i].z - step, 1.35, 1.0)
            m = dd < dist
            dist[m], near[m] = dd[m], i
    update(range(max(1, first), len(pos)))
    alive = np.ones(len(A), bool)
    for _ in range(70):
        alive &= dist > step * 1.25
        if not alive.any():
            break
        new = []
        for i in np.unique(near[alive]):
            v = A[alive & (near == i)] - np.array(tuple(pos[i]))
            v = (v / np.linalg.norm(v, axis=1)[:, None]).sum(0)
            d = Vector(v)
            if d.length < 1e-3:
                continue
            d.normalize()
            back = pos[i] - pos[par[i]] if par[i] >= 0 else Vector((0, 0, 1))
            d = (d + back.normalized() * 0.35 + Vector((rnd.gauss(0, 0.14), rnd.gauss(0, 0.14), rnd.gauss(0, 0.1) + t["rise"] * 0.5))).normalized()
            pos.append(pos[i] + d * step)
            par.append(int(i))
            new.append(len(pos) - 1)
        update(new)
    return pos, par, stem


LOOSE = 1.0          # cards further apart than this many card sizes do not touch
TIP = 0.6            # share of the crown's height above which a bare leader is cut back


def prune(pos, par, f, stem, step):
    """Cuts boughs that run through the open for more than about 3 m (arcs round the outside of the crown)
    and the top of a leader that stands bare above it, with the last tuft on it."""
    n = len(pos)
    low = f.zb + 0.18 * (f.H - f.zb)
    bare, gone = [0] * n, set()
    load = [1] * n
    for i in range(n - 1, 0, -1):
        load[par[i]] += load[i]
    tip = f.zb + (TIP if f.t["trim"] else 9) * (f.H - f.zb)
    for i in range(1, n):
        if i < stem and pos[i].z < tip:
            continue
        bare[i] = 1 + (bare[par[i]] if (par[i] < stem) == (i < stem) else 0) if pos[i].z > low and f(pos[i]) <= 0 else 0
        if par[i] in gone or (i >= stem and bare[i] > max(3, 3.2 / step)) or (i < stem and bare[i] > max(2, 1.2 / step) and load[i] < 0.12 * n):
            gone.add(i)
    if not gone:
        return pos, par
    alive = [0] * n
    for i in range(n - 1, 0, -1):                        # the stubs left in the open go too
        if i not in gone and (i < stem and pos[i].z < tip or alive[i] or not bare[i]):
            alive[i] = 1
            alive[par[i]] = 1
    return subset(pos, par, [i for i in range(n) if i == 0 or alive[i]])


def subset(pos, par, keep):
    new = {o: k for k, o in enumerate(keep)}
    return [pos[i] for i in keep], [-1 if par[i] < 0 else new[par[i]] for i in keep]


def tubes(L, pos, par, tr, bark, rnd, H, r_min, snow=None, bough=None, power=2.2, skin=""):
    """Sweeps the skeleton into tapered tubes. bark: materials, the last of three is the dark one of birch and aspen;
    skin "birch": white with a black, cracked foot; "blotch": plane, poplar, walnut: patches of four tones, darker towards
    the foot; bough: material of the thin branches."""
    n = len(pos)
    kids = [[] for _ in range(n)]
    w = [0.0] * n
    for i in range(n - 1, 0, -1):
        w[i] = w[i] or 1.0
        w[par[i]] += w[i]
        kids[par[i]].append(i)
    rad = [max(r_min, tr * (max(w[i], 1.0) / max(w[0], 1.0)) ** (1 / power)) for i in range(n)]
    rad = [r * (1.12 - 0.42 * min(1.0, max(0.0, p.z / H))) if r > r_min else r for r, p in zip(rad, pos)]
    off = Vector([rnd.uniform(-60, 60) for _ in range(3)])
    starts = [(0, k) for k in sorted(kids[0], key=lambda k: -w[k])]
    while starts:
        a, b = starts.pop()
        ch = [a, b]
        while kids[ch[-1]]:
            ks = sorted(kids[ch[-1]], key=lambda k: -w[k])
            starts += [(ch[-1], k) for k in ks[1:]]
            ch.append(ks[0])
        pts = [pos[i] for i in ch]
        rs = [rad[i] for i in ch]
        rs[0] = min(rs[0], rs[1] * (1.25 if a else 1.05))
        rs[-1] *= 0.6
        thick = rs[1] > 0.2
        if thick:                                        # finer rings, so the bark can have marks
            q, r2 = [], []
            for i in range(len(pts) - 1):
                m = max(1, int((pts[i + 1] - pts[i]).length / 0.22))
                for j in range(m):
                    q.append(pts[i].lerp(pts[i + 1], j / m))
                    r2.append(rs[i] + (rs[i + 1] - rs[i]) * j / m)
            pts, rs = q + [pts[-1]], r2 + [rs[-1]]
        seg = 14 if thick else 5
        rings = []
        u = Vector((1, 0, 0))
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            u = (u - d * u.dot(d))
            u = u.normalized() if u.length > 1e-3 else d.orthogonal().normalized()
            v = d.cross(u)
            ring = []
            for j in range(seg):
                an = 2 * math.pi * j / seg
                r = rs[i]
                if a == 0:                               # roots: the trunk widens in uneven ribs
                    k = math.exp(-p.z / (0.025 * H + 0.08))
                    r *= 1 + k * (0.1 + 0.42 * max(0.0, math.sin(an * 4 + off.x)))
                if thick:
                    r *= 1 + 0.06 * noise.noise(Vector((math.cos(an) * 2, math.sin(an) * 2, p.z * 0.6)) + off)
                ring.append(p + (u * math.cos(an) + v * math.sin(an)) * r)
            rings.append(ring)
        for i in range(len(rings) - 1):
            for j in range(seg):
                c = (rings[i][j] + rings[i + 1][(j + 1) % seg]) * 0.5
                an = 2 * math.pi * j / seg
                foot = 0
                if skin == "birch" and a == 0:           # the foot's ragged upper edge; no single dark mark close above it
                    foot = c.z / (H * (0.05 + 0.04 * noise.noise(Vector((math.cos(an) * 2.4, math.sin(an) * 2.4, 0)) + off)))
                if bough and rs[i] < tr * 0.45:
                    m = bough
                elif skin == "blotch":
                    q = Vector((math.cos(an) * 1.3, math.sin(an) * 1.3, c.z * 0.9)) + off
                    k = noise.noise(q) + 0.6 * noise.noise(q * 2.7) + (0.75 * math.exp(-c.z / (0.05 * H)) if a == 0 else 0)
                    m = bark[3 if k > 0.55 else 2 if k > 0.2 else 1 if k > -0.12 else 0]
                elif 0 < foot < 1.7:
                    k = noise.noise(Vector((math.cos(an) * 3.5, math.sin(an) * 3.5, c.z * 1.1)) + off)
                    m = bark[0 if foot > 1.25 else 1 if foot > 1 else 2 if k > 0.12 else 3]
                elif len(bark) > 2:                      # birch, plane: bands and scars of all sizes, a rough dark foot
                    q = Vector((math.cos(an) * 1.1, math.sin(an) * 1.1, c.z * 2.6)) + off
                    k = noise.noise(q) + 0.5 * noise.noise(q * 2.1) + 0.4 * math.exp(-c.z / (0.035 * H))
                    m = bark[2] if k > 0.5 else bark[1] if k > 0.1 else bark[0]
                else:                                    # furrows running up the trunk
                    k = noise.noise(Vector((math.cos(an) * 2.6, math.sin(an) * 2.6, c.z * 0.5)) + off)
                    m = bark[0 if k > -0.08 else -1]
                L.add(m, [rings[i][j], rings[i][(j + 1) % seg], rings[i + 1][(j + 1) % seg], rings[i + 1][j]], [(0, 1, 2, 3)])
        if snow is not None:                             # snow lies on boughs that are not too steep
            for i in range(len(pts) - 1):
                d = pts[i + 1] - pts[i]
                if a and abs(d.normalized().z) < 0.62 and noise.noise(pts[i] * 0.8 + off) > -0.15:
                    sd = d.cross(Vector((0, 0, 1))).normalized() * rs[i] * 0.7
                    z = Vector((0, 0, rs[i] * 0.75))
                    t0, t1 = Vector((0, 0, rs[i] + 0.05)), Vector((0, 0, rs[i + 1] + 0.05))
                    L.add(snow, [pts[i] - sd + z, pts[i + 1] - sd + z, pts[i + 1] + t1, pts[i] + t0, pts[i + 1] + sd + z, pts[i] + sd + z],
                          [(0, 1, 2, 3), (3, 2, 4, 5)])


# --------------------------------------------------------------------------- foliage

LEVELS = (0.6, 0.74, 0.88, 1.02, 1.14)
DARK = (0.82, 0.9, 0.98, 1.08, 1.2)      # dark species: calmer at 1x; and below the palette's darkest green comes brown, so 8bpp crowns got brown holes


class Tones:
    """Leaf materials by tone (0 dark .. 1 light) and by a slow noise over the crown for the hue."""

    def __init__(self, cols, mute, rnd, turn=None, share=0.0, levels=LEVELS):
        from models import terrain_trees as TT
        self.m = [[TT.leafmat(_hex(c, k), mute=mute) for k in levels] for c in cols]
        self.turn = [[TT.leafmat(_hex(c, k), mute=mute) for k in levels] for c in turn] if turn else None
        self.share = share
        self.off = Vector([rnd.uniform(-60, 60) for _ in range(3)])

    def __call__(self, p, tone, rnd, feat=2.0):
        lv = max(0, min(len(LEVELS) - 1, int(tone * len(LEVELS) + rnd.uniform(-0.3, 0.3))))
        n = noise.noise(p / feat + self.off)
        ms = self.turn if self.turn and n + rnd.gauss(0, 0.1) > 0.45 - self.share else self.m
        i = int((noise.noise(p / feat * 1.3 - self.off) * 0.9 + 0.5) * len(ms) + rnd.uniform(-0.3, 0.3))
        return ms[max(0, min(len(ms) - 1, i))][lv]


def _rdir(rnd):
    return Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()


def foliage(L, f, t, s, rnd, tones, pos, bloom=None):
    """Leaf cards on the surface of the field f, toned by the foliage between them and the sun."""
    card = t["card"] * max(0.72, s ** 0.5)
    h = f.H - f.zb
    rm = f.R * sum(r for _, r in t["prof"]) / len(t["prof"])
    area = 2 * math.pi * rm * h + 2 * math.pi * rm * rm
    want = int(t["cover"] * 1.5 * area / (card * card * t["thin"] * t["stretch"]))
    reach = 0.28 * f.R + 0.35
    got = tries = 0
    tree = kdtree.KDTree(len(pos))                       # leaves hang on wood: none floats, and sky shows between the boughs
    for i, p in enumerate(pos):
        tree.insert(p, i)
    tree.balance()
    near = t["near"] * max(0.45, s ** 0.8)
    up = Vector((0, 0, 1))
    while got < want and tries < want * 14:
        tries += 1
        p = f.sample(rnd)
        v = f(p)
        if v <= 0 or (v > 0.24 and rnd.random() > 0.2):
            continue
        if tree.find(p)[2] > near * (1 + 0.35 * noise.noise(p * 1.6)):
            continue
        shade = sum(max(0.0, min(1.0, f(p + SUN * reach * k) * 4 + 0.5)) * w for k, w in ((0.45, 0.4), (1.0, 0.35), (1.9, 0.25)))
        top = (p.z - f.zb) / h
        nrm = f.normal(p)
        tone = 0.78 - 0.62 * shade + 0.16 * top + 0.14 * nrm.dot(SUN)
        size = card * rnd.uniform(0.75, 1.3)
        if v > 0.24:                                     # inside: larger and dark, closes the mass
            tone, size = min(tone, 0.12), size * 1.7
        nrm = (nrm + up * 0.35 + _rdir(rnd) * 0.55).normalized()
        along = None
        if t["hang"] and rnd.random() < 0.7:
            along = Vector((rnd.gauss(0, 0.25), rnd.gauss(0, 0.25), -1))
        m = bloom if bloom is not None and tone > 0.6 and rnd.random() < t.get("bloomed", 0.28) else tones(p, tone, rnd, f.R * 0.7)
        L.card(m, p, nrm, size, rnd, stretch=t["stretch"], thin=t["thin"], along=along)
        got += 1
        if t["hang"] and v < 0.16 and nrm.z < 0.62 and rnd.random() < 0.09 * t["hang"]:
            q, sway = p.copy(), Vector((rnd.gauss(0, 0.1), rnd.gauss(0, 0.1), 0))     # a hanging twig with leaves
            for i in range(int(rnd.uniform(3, 6 + 5 * t["hang"]) * max(0.5, s))):
                q = q + Vector((0, 0, -card * 0.62)) + sway * card
                if q.z < 0.07 * f.H:
                    break
                L.card(tones(q, tone - 0.03 * i, rnd, f.R * 0.7), q, (Vector((nrm.x, nrm.y, 0.15)) + _rdir(rnd) * 0.4).normalized(),
                       card * 0.85, rnd, stretch=1.4, thin=0.75, along=(sway.x, sway.y, -1))


def tidy(G, f, t, pos, par):
    """Takes loose tufts off the top of a crown: small groups of cards in its upper half that touch nothing else, and
    the bare wood that carried them. Returns the skeleton, or None if there was nothing to take off."""
    cards = [(m, fc, sum((v[i] for i in fc), Vector()) / 4) for m, (v, fs) in G.buf.items() for fc in fs]
    n = len(cards)
    tree = kdtree.KDTree(n)
    for i, c in enumerate(cards):
        tree.insert(c[2], i)
    tree.balance()
    group, groups = [-1] * n, []
    for i in range(n):
        if group[i] >= 0:
            continue
        group[i], todo, got = len(groups), [i], []
        while todo:
            k = todo.pop()
            got.append(k)
            for _, j, _ in tree.find_range(cards[k][2], t["card"] * LOOSE):
                if group[j] < 0:
                    group[j] = group[i]
                    todo.append(j)
        groups.append(got)
    lost = {i for g in groups if len(g) < 0.06 * n and sum(cards[i][2].z for i in g) / len(g) > f.zb + 0.55 * (f.H - f.zb) for i in g}
    if not lost:
        return None
    keep, gone = kdtree.KDTree(n - len(lost)), kdtree.KDTree(len(lost))
    for i, c in enumerate(cards):
        (gone if i in lost else keep).insert(c[2], i)
    keep.balance()
    gone.balance()
    drop = {}
    for i in lost:
        drop.setdefault(cards[i][0], set()).add(cards[i][1])
    for m, fs in drop.items():
        G.buf[m] = (G.buf[m][0], [fc for fc in G.buf[m][1] if fc not in fs])
    kids, cut = [[] for _ in pos], set()
    for i in range(len(pos) - 1, 0, -1):
        k = keep.find(pos[i])[2]
        if all(j in cut for j in kids[i]) and (gone.find(pos[i])[2] < k or kids[i] and k > 0.5):
            cut.add(i)
        kids[par[i]].append(i)
    print("tidy: %d of %d cards, %d wood nodes" % (len(lost), n, len(cut)))
    return subset(pos, par, [i for i in range(len(pos)) if i not in cut])


def haze(L, pos, par, s, rnd, cols, n=6, length=1.0, droop=0.0, z0=0.0, thin=0.1):
    """The fine twigs of a bare crown: long thin sprays off every thin branch, along it and hanging a little, so the
    crown keeps a soft mass at 1x."""
    from models import terrain_trees as TT
    mats = TT.leafmats(cols)
    k = max(0.5, s ** 0.8)
    kids = [0] * len(pos)
    for i in range(len(pos) - 1, 0, -1):
        kids[par[i]] += kids[i] + 1
    for i in range(1, len(pos)):
        if kids[i] > 7 or pos[i].z < z0:
            continue
        d = (pos[i] - pos[par[i]]).normalized()
        for _ in range(n if kids[i] else n + 4):
            e = (d + _rdir(rnd) * 0.55 + Vector((0, 0, 0.15 - droop * rnd.random()))).normalized()
            ln = length * k * rnd.uniform(0.6, 1.3)
            p = pos[i].lerp(pos[par[i]], rnd.random())
            L.card(rnd.choice(mats), p + e * ln * 0.45, _rdir(rnd), ln, rnd, stretch=1.0, thin=thin, along=e)


# --------------------------------------------------------------------------- the trees

def larch(L, t, H, R, s, stage, rnd, tones, bark, snow, winter):
    """Larch: a straight leader with level, slightly hanging boughs in uneven whorls, each a flat feathery spray of
    needle tufts, sky between them. Bare in winter."""
    tr = 0.1 + 0.017 * H
    pos, par = [Vector((0, 0, 0))], [-1]
    step = 0.45 * max(0.6, s)
    d = Vector((rnd.uniform(-0.04, 0.04), rnd.uniform(-0.04, 0.04), 1))
    while pos[-1].z < H * 0.97:
        d = (d + Vector((rnd.gauss(0, 0.03), rnd.gauss(0, 0.03), 0.4))).normalized()
        pos.append(pos[-1] + d * step)
        par.append(len(pos) - 2)
    trunk = len(pos)
    sprays = []
    z, k = H * 0.13, 0
    miss = {4: 0.22, 5: 0.45, 6: 0.3}.get(stage, 0.05)
    while z < H * 0.965:
        f = z / H
        r = R * (1 - f) ** 0.8 * min(1.0, 0.72 + f * 1.6) + 0.2 * s
        for j in range(max(3, int(4.6 * max(r, 0.5) ** 0.55))):
            if rnd.random() < miss:
                continue
            a = 2.4 * k + 2 * math.pi * j / 4.6 + rnd.uniform(-0.5, 0.5)
            i0 = min(trunk - 1, int((z + rnd.uniform(-0.25, 0.25) * s) / step))
            ln, cur = r * rnd.uniform(0.62, 1.08), i0
            n = max(2, int(ln / (0.45 * max(0.6, s))))
            pts = [pos[i0]]
            for q in range(1, n + 1):
                u = q / n
                pts.append(pos[i0] + Vector((math.cos(a) * ln * u, math.sin(a) * ln * u, ln * (0.12 * u - 0.42 * u * u + 0.18 * u ** 4))))
                pos.append(pts[-1])
                par.append(cur)
                cur = len(pos) - 1
            sprays.append((pts, a, ln, f))
        z += rnd.uniform(0.45, 0.8) * max(0.5, s)
        k += 1
    bough = bark[0] if stage != 6 else bark[1]
    tubes(L, pos, par, tr, bark, rnd, H, 0.045 if stage != 6 else 0.055, snow=snow, bough=bough, power=1.9)
    if stage == 6:
        return
    if winter:
        haze(L, pos, par, s, rnd, TWIG["larch"], n=9, length=0.85, droop=0.7)
        return
    card = 0.32 * max(0.72, s ** 0.5)
    keep = {4: 0.8, 5: 0.5}.get(stage, 1.0)
    for pts, a, ln, f in sprays:
        side = Vector((-math.sin(a), math.cos(a), 0))
        lit = Vector((math.cos(a), math.sin(a), 0)).dot(SUN)
        for i in range(len(pts) - 1):
            for c in range(int(24 * keep)):
                u = (i + rnd.random()) / (len(pts) - 1)
                p = pts[i].lerp(pts[i + 1], rnd.random())
                w = (0.2 + 0.32 * ln * (1 - u) * min(1, 0.3 + 2 * u)) * rnd.uniform(-1, 1)
                hang = rnd.random() ** 2
                p = p + side * w + Vector((0, 0, 0.1 - hang * 0.5 * max(0.5, s) - abs(w) * 0.25))
                tone = 0.36 + 0.36 * u + 0.2 * lit - 0.42 * hang + 0.1 * f
                nrm = (Vector((math.cos(a) * 0.5, math.sin(a) * 0.5, 1)) + _rdir(rnd) * 0.6).normalized()
                L.card(tones(p, tone, rnd, R), p, nrm, card * rnd.uniform(0.7, 1.2), rnd, stretch=1.3, thin=0.8)


KERB = 1.7           # metres along x and y


def to_kerb(before):
    """Moves the objects that are not in before, a roadside tree, onto the pavement: OpenTTD puts the trees of a road at 0 and 12 m
    across it (road_land.h), on the back edge of one pavement and on the asphalt beside the other; ours are 0..3 and 12.5..16 m."""
    import bpy
    for o in bpy.data.objects:
        if o not in before:
            o.matrix_world = Matrix.Translation((KERB, KERB, 0)) @ o.matrix_world


def street(species, seed, h):
    """A roadside tree (sprites 4626, 204626): one sprite, two on each side of every road tile."""
    import bpy
    before = set(bpy.data.objects)
    build(species, 3, seed, town=True, h=h)
    to_kerb(before)


def build(species, stage=3, seed=1, autumn=False, winter=False, town=False, h=None):
    """town: the planted shapes of TOWN. h: the height wanted in metres; the leaves keep their size, so a small tree does not turn to dust."""
    from models import terrain_trees as TT
    t = dict(D, **TREES.get(species, {}))
    if town:
        t.update(TOWN.get(species, {}))
    rnd = random.Random(seed * 31 + stage)
    s = h / t["H"] if h else SCALE[stage]
    H, R = t["H"] * s * rnd.uniform(0.93, 1.05), t["R"] * s * rnd.uniform(0.92, 1.05)
    L = TT.Leaves()
    mute = 0.45 if species in SOUTH else t["mute"]
    bark = [TT.barkmat(c) for c in (DEAD if stage == 6 else t["bark"])]
    snow = mat(SNOW, rough=0.6, tex="flat") if winter and stage != 6 else None
    cols = AUTUMN.get(species, AUTUMN_ANY) if autumn else t["cols"]
    turn = None if stage != 5 or autumn else NEEDLES_DYING if species == "pine" else AUTUMN.get(species, AUTUMN_ANY)
    tones = Tones(cols, mute, rnd, turn, 0.4, DARK if species in ("oak", "pine", "chestnut", "chinar", "walnut", "karagach", "mulberry") else LEVELS)
    if species == "larch":
        larch(L, t, H, R, s, stage, rnd, tones, bark, snow, winter)
        L.flush()
        return
    if stage < 2:                                        # young trees are slim and not yet forked
        t["fork"] = max(t["fork"], 0.55)
    f = Field(t, H, R, rnd, {4: 0.1, 5: 0.24}.get(stage, 0.0))
    bare = winter or stage == 6
    goals, tries = [], 0                                  # the boughs of a dying tree are those of its healthy days
    gap, f.gap = f.gap, t["gap"] + 0.1
    n = int((150 if stage == 6 else 330 if winter else t["goals"]) * min(1.0, 0.25 + 0.75 * s))
    while len(goals) < n and tries < 9000:
        tries += 1
        p = f.sample(rnd)
        if f(p) > (0.02 if bare else 0.12):
            goals.append(p)
    pos, par, stem = skeleton(t, H, R, s, rnd, goals)
    if stage != 6:
        pos, par = prune(pos, par, f, stem, max(0.22, 0.5 * s))
    f.gap = gap
    if stage == 6:                                       # dead: broken off, the fine wood gone
        lost, load = set(), [1] * len(pos)
        for i in range(len(pos) - 1, 0, -1):
            load[par[i]] += load[i]
        for i in range(1, len(pos)):
            hrel = pos[i].z / H
            if par[i] in lost or (load[i] < 0.3 * load[0] and hrel > t["z0"] and rnd.random() < 0.03 + 0.05 * hrel):
                lost.add(i)
        keep = [i for i in range(len(pos)) if i not in lost]
        pos, par = subset(pos, par, keep)
    tr = (0.12 * (min(1.0, h / 9.0) if h else 1.0) + 0.0185 * H) * t["tr"] / t["stems"] ** 0.4
    bough = {"birch": "#6a5650", "poplar_pyr": "#66705a"}.get(species)       # only the trunk and the thick limbs are white
    bough = TT.barkmat(bough) if bough and stage != 6 else None
    dice = rnd.getstate()

    def wood(rnd):
        tubes(L, pos, par, tr, bark, rnd, H, 0.05 if bare else 0.045, snow=snow, bough=bough, skin=t["skin"] if stage != 6 else "")
    wood(rnd)
    if winter and stage != 6:
        haze(L, pos, par, s, rnd, TWIG.get(species, TWIG["birch"]), n=11, length=1.6, droop=1.3, z0=f.zb, thin=0.055)
    elif not bare:
        bloom = TT.leafmat(t["bloom"], mute=0.45) if t.get("bloom") and stage in (2, 3) else None
        G = TT.Leaves()
        foliage(G, f, t, s, rnd, tones, pos, bloom)
        less = tidy(G, f, t, pos, par) if t["tidy"] else None
        if less:                                         # the same trunk again without the wood of the loose tufts
            (pos, par), L.buf = less, {}
            rnd.setstate(dice)
            wood(rnd)
        G.flush()
    L.flush()
