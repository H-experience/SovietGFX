"""lots_spec.py - every plot that shows the landscape's own ground: what lies on it (see lots.py).

LOTS[sprite id] = Lot(base ground sprite, traces, props, ...). Coordinates are the tile's metres, (0, 0) = north corner, +x runs down
left, +y down right; visible from the street are the strips x > house and y > house, and the corners at the left (x large,
y small) and at the right (x small, y large). Props taller than a metre belong in those two corners: the house is drawn later
and would cut them off elsewhere. Trees, shrubs and picket fences are in the house sprites (models/bld.py, town.py ...).

flat=True: the lot is a ground sprite of its own. False: the house or object sprite brings its whole plot, because the game puts it on
concrete, bare land, or (houses above the snow line) on the summer ground of the same house.
A house that several climates build from one sprite cannot have a lawn: it stands on concrete with planted beds (bld.yard beds=).
"""
from collections import namedtuple

GRASS, TUNDRA, STEPPE, SNOW, BARE, CONCRETE = 3981, 103981, 203981, 4550, 3924, 1420
Lot = namedtuple("Lot", "base traces props foot high at shift area flat src seed")
LOTS = {}


def lot(ids, base, traces=(), props=(), foot=None, high=6.0, at=(0, 0), part=None, tiles=(1, 1), flat=True, src=None, seed=None):
    for sid in (ids if isinstance(ids, (tuple, list, range)) else (ids,)):
        p = part or (0, 0)
        LOTS[sid] = Lot(base, tuple(traces), tuple(props), foot, high, at, (16.0 * p[0], 16.0 * p[1]),
                        (0.0, 0.0, 16.0 * tiles[0], 16.0 * tiles[1]), flat, src, sid % 1000 if seed is None else seed)


# ---------------------------------------------------------------- traces (a = strength, m = material, see lots.painted)
def path(*pts, w=1.3, a=0.85, m="earth", soft=0.7, rough=0.35, end=0.55):
    return dict(t="path", pts=pts, w=w, a=a, m=m, soft=soft, rough=rough, end=end)


def paved(*pts, w=1.6, end=1.0):
    return path(*pts, w=w, a=0.95, m="pave", soft=0.25, rough=0.10, end=end)


def patch(x, y, rx, ry, a=0.8, m="earth", soft=1.1, rough=0.6, end=0.2):
    return dict(t="patch", x=x, y=y, rx=rx, ry=ry, a=a, m=m, soft=soft, rough=rough, end=end)


def puddle(x, y, rx=0.9, ry=0.55):
    return [patch(x, y, rx + 0.5, ry + 0.45, a=0.8, m="mud", soft=0.6, rough=0.3), patch(x, y, rx, ry, a=0.85, m="water", soft=0.3, rough=0.2)]


def rect(x0, y0, x1, y1, a=0.9, m="earth", soft=0.8, rough=0.5, end=0.3):
    return dict(t="rect", r=(x0, y0, x1, y1), a=a, m=m, soft=soft, rough=rough, end=end)


def slab(x0, y0, x1, y1, end=1.0):
    return rect(x0, y0, x1, y1, a=0.95, m="pave", soft=0.25, rough=0.10, end=end)


def rows(x0, y0, x1, y1, axis="y", pitch=0.8, a=0.92):
    return dict(t="rows", r=(x0, y0, x1, y1), axis=axis, pitch=pitch, a=a, m="soil", soft=0.35, rough=0.18, end=0.3)


def ruts(*pts, a=0.75, gauge=1.7, w=0.5, m="mud", end=0.6):
    return dict(t="ruts", pts=pts, gauge=gauge, w=w, a=a, m=m, soft=0.5, rough=0.25, end=end)


def ring(foot, w=0.9, a=0.8, m="earth", soft=0.8, rough=0.5, end=0.3):
    return dict(t="ring", foot=foot, w=w, a=a, m=m, soft=soft, rough=rough, end=end)


def blind(foot, w=0.7):                  # отмостка, the concrete strip round a block
    return ring(foot, w=w, a=0.95, m="pave", soft=0.25, rough=0.10, end=1.0)


def worn(a=0.4, cut=0.25, size=3.0, m="earth"):
    return dict(t="worn", a=a, cut=cut, size=size, m=m, soft=0, rough=0)


def flat_list(*items):
    out = []
    for i in items:
        out += i if isinstance(i, list) else [i]
    return out


F = flat_list

# ---------------------------------------------------------------- temperate villages: five izbas, four larger houses
I = (4.0, 4.0, 11.5, 12.0)
# porch on the right, garden behind the street fence, firewood by the wall
lot(1487, GRASS, F(ring(I), patch(9.2, 14.3, 1.9, 1.1), path((9.2, 14.0), (9.5, 17.0)), path((9.4, 14.4), (12.6, 13.4), (13.0, 8.6), a=0.6, w=1.0),
                   rows(12.5, 1.3, 14.9, 7.6)),
    [("veg", 12.5, 1.3, 14.9, 7.6, 0.8, "potato"), ("wood", 3.0, 13.6, 3.2, "x")], I, 6)
# washing on the line, a potato strip on the right
lot(1489, GRASS, F(ring(I), path((7.4, 12.2), (7.8, 14.4), (8.2, 17.0)), path((7.8, 13.6), (12.6, 13.2), (13.2, 4.6), a=0.6, w=1.0),
                   patch(13.4, 2.6, 1.3, 2.1, a=0.6), rows(1.0, 13.0, 6.0, 15.3, axis="x")),
    [("veg", 1.0, 13.0, 6.0, 15.3, 0.8, "potato", "x"), ("laundry", 13.5, 0.9, 13.5, 4.1)], I, 6)
# no fence: a cart track right up to the door, a puddle in it, logs waiting for the saw
lot(1491, GRASS, F(ring(I), ruts((17.0, 9.8), (14.0, 9.9), (12.9, 12.0), (10.4, 14.4)), patch(10.4, 14.2, 2.4, 1.2, a=0.75), puddle(14.6, 9.8),
                   patch(13.4, 2.6, 1.6, 1.8, a=0.55, m="mud")),
    [("logs", 12.4, 1.2, 3.0), ("chopping", 13.9, 5.0), ("wood", 3.6, 13.8, 2.8, "x")], I, 6)
# a draw well on the left, two cabbage beds along the front
lot(1493, GRASS, F(ring(I), path((13.6, 2.6), (12.8, 6.0), (12.6, 12.8), (8.4, 14.2), (8.0, 17.0), w=1.2), patch(13.5, 2.3, 1.7, 1.5),
                   rows(13.6, 5.2, 15.0, 8.4, axis="x"), rows(13.6, 9.2, 15.0, 12.4, axis="x")),
    [("well", 13.3, 2.2), ("veg", 13.6, 5.2, 15.0, 8.4, 0.8, "cabbage", "x"), ("veg", 13.6, 9.2, 15.0, 12.4, 0.8, "cabbage", "x")], I, 6)
# front garden with flowers and a bench by the road
lot(1495, GRASS, F(ring(I), path((9.2, 14.0), (12.8, 13.8), (14.2, 11.6), (17.0, 11.2)), patch(9.4, 14.2, 1.7, 1.0), patch(14.6, 8.4, 0.9, 1.6, a=0.6),
                   rect(12.6, 4.4, 13.7, 7.4, m="soil", soft=0.4, rough=0.25)),
    [("flowers", 12.6, 4.4, 13.7, 7.4), ("bench", 14.4, 7.5, "y"), ("barrel", 12.9, 2.2)], I, 6)
L_ = (5.0, 2.0, 12.0, 14.0)              # the long house
lot(1505, GRASS, F(ring(L_, 0.8), patch(14.0, 8.0, 1.0, 1.4), path((13.9, 8.2), (14.2, 12.4), (12.6, 15.2), (12.0, 17.0)), rows(12.8, 1.2, 14.9, 5.8),
                   patch(2.6, 14.6, 2.0, 0.9, a=0.55)),
    [("veg", 12.8, 1.2, 14.9, 5.8, 0.8, "potato"), ("wood", 1.4, 14.4, 2.8, "x")], L_, 6)
M_ = (3.5, 3.0, 12.5, 13.0)              # the one with the mezzanine
lot(1511, GRASS, F(ring(M_, 0.8), path((8.0, 13.2), (8.4, 17.0)), path((8.2, 14.2), (12.8, 14.0), (13.9, 11.4), (14.0, 4.2), a=0.65, w=1.0),
                   patch(14.0, 2.4, 1.0, 1.9, a=0.6), rows(3.6, 13.9, 6.6, 15.4, axis="x")),
    [("laundry", 14.0, 0.8, 14.0, 3.7), ("veg", 3.6, 13.9, 6.6, 15.4, 0.75, "cabbage", "x"), ("bench", 14.4, 7.4, "y")], M_, 8)
V_ = (4.0, 3.0, 11.0, 14.0)              # the one with the glass veranda
lot(1517, GRASS, F(ring(V_, 0.8), path((10.6, 12.4), (13.2, 12.0), (17.0, 11.4)), rows(12.2, 3.6, 14.8, 7.3, axis="x"),
                   path((12.0, 11.6), (11.8, 7.8), a=0.55, w=0.9), patch(2.4, 14.8, 1.8, 0.9, a=0.5)),
    [("veg", 12.2, 3.6, 14.8, 7.3, 0.8, "cabbage", "x"), ("barrel", 11.9, 8.4), ("wood", 1.2, 14.6, 2.4, "x")], V_, 6)
R_ = (4.0, 4.0, 12.0, 12.5)              # red brick, a car in the family
lot(1574, GRASS, F(ring(R_, 0.8, m="ash"), ruts((13.4, 6.0), (13.6, 10.6), (11.6, 14.2), (10.8, 17.0)), patch(13.4, 6.4, 1.0, 1.8, a=0.6, m="ash"),
                   patch(4.9, 14.2, 1.5, 0.9, a=0.55), rows(12.8, 0.9, 14.9, 1.9, axis="x")),
    [("table", 4.9, 14.2), ("veg", 12.8, 0.9, 14.9, 1.9, 0.7, "potato", "x")], R_, 6)
S_ = (3.0, 3.0, 13.0, 13.0)              # the two-storey stucco house: a clipped front garden
lot(1499, GRASS, F(blind(S_, 0.6), paved((14.6, 8.0), (17.0, 8.0), w=2.0), rect(14.0, 3.6, 15.1, 6.4, m="soil", soft=0.35, rough=0.2),
                   rect(14.0, 9.6, 15.1, 12.4, m="soil", soft=0.35, rough=0.2), path((13.6, 12.9), (14.2, 14.2), (17.0, 14.6), a=0.6, w=1.0),
                   patch(3.4, 14.8, 1.8, 0.8, a=0.5)),
    [("flowers", 14.0, 3.6, 15.1, 6.4), ("flowers", 14.0, 9.6, 15.1, 12.4), ("laundry", 1.0, 14.9, 4.4, 14.9), ("bush", 13.9, 1.6, 0.9),
     ("bush", 8.6, 14.8, 0.8), ("bush", 10.6, 14.9, 0.7)], S_, 8)

# ---------------------------------------------------------------- their building sites: the landscape's bare land, wheel tracks, footings


def site(sid, foot, base=BARE, props=(), side=0, **kw):
    x0, y0, x1, y1 = foot
    tr = [ring(foot, 0.7, a=0.5, m="mud")]
    tr += F(ruts((17.0, 13.9), (8.0, 14.2), (-1.0, 13.8)), puddle(12.4, 14.1)) if side else F(ruts((14.1, 17.0), (14.4, 8.0), (14.0, -1.0)), puddle(14.2, 5.0))
    lot(sid, base, tr, props, **kw)


for sids, foot in (((1501, 1503), L_), ((1507, 1509), M_), ((1513, 1515), V_), ((1570, 1572), R_)):
    for k, sid in enumerate(sids):
        site(sid, foot, props=[("pad", *foot, 0.12), ("planks", 13.0, 1.4)][: 2 - k], side=k)
site(1497, S_, props=[("pad", *S_, 0.15), ("bricks", 13.6, 2.0)])
site(1498, S_, props=[("pad", *S_, 0.15), ("walls", *S_, 1.2), ("bricks", 14.0, 11.0)], side=1)
Q = (2.0, 2.0, 13.2, 13.2)               # stalinka
site(1519, Q, props=[("pad", *Q, 0.12), ("walls", *Q, 1.2), ("bricks", 4.0, 4.0)])
site(1520, Q, props=[("pad", *Q, 0.12)])
site(1524, Q, props=[("pad", *Q, 0.12), ("bricks", 13.9, 2.0)], side=1)
site(1526, Q, props=[("pad", *Q, 0.12)], side=1)


# ---------------------------------------------------------------- temperate blocks of flats and offices
def urban(foot, paths=(), *more, strip=0.6):
    """A block on a lawn: the concrete strip round the walls, paved ways [(x0, y0, x1, y1)], then more traces."""
    out = [blind(foot, strip)] if foot else []
    out += [slab(*(v + (1.5 if v > 15.5 else 0) for v in p)) for p in paths]
    return out + F(*more)


A_ = (1.5, 1.5, 12.0, 12.5)
lot(1424, GRASS, urban(A_, [(12.0, 4.0, 15.7, 10.0)], path((12.6, 11.0), (14.4, 12.2), (17.0, 14.6), a=0.6, w=1.0), worn(0.3)),
    [("flowers", 13.0, 1.6, 13.9, 3.4), ("bench", 14.6, 10.5, "y")], A_, 14)
B_ = (1.5, 1.5, 11.5, 14.5)
lot(1429, GRASS, urban(B_, [(11.5, 5.1, 15.7, 10.9)], path((15.0, 11.0), (13.8, 13.0), (13.4, 17.0), a=0.65, w=1.1), worn(0.25)),
    [("flowers", 12.6, 11.6, 13.4, 12.4), ("bench", 12.6, 3.6, "y"), ("bench", 14.4, 3.2, "y")], B_, 9)
C_ = (1.2, 1.0, 10.6, 11.0)
lot(1433, GRASS, urban(C_, [(10.6, 5.2, 15.7, 6.8)], path((11.4, 6.8), (11.8, 11.4), (9.6, 13.6), (9.0, 17.0), w=1.1, a=0.75),
                       patch(6.4, 14.2, 2.0, 1.1, a=0.6), patch(12.4, 8.2, 1.0, 1.2, a=0.55), worn(0.35)),
    [("sandbox", 5.6, 13.5), ("bench", 7.8, 14.4, "x"), ("bench", 11.9, 7.7, "y"), ("laundry", 1.0, 13.0, 1.0, 15.4)], C_, 9)
D_ = (1.5, 1.0, 13.5, 15.0)              # house of soviets: a paved front, lawns at the corners
lot(1437, GRASS, urban(D_, [(13.5, 3.0, 15.7, 13.0)], strip=0.7), [("flowers", 14.4, 13.4, 15.2, 14.2)], D_, 12)
E_ = (3.0, 2.5, 12.8, 13.0)
lot(1447, GRASS, F(ring(E_, 0.7), path((13.4, 7.8), (17.0, 7.8), w=1.5), path((14.4, 8.0), (13.9, 12.4), (11.0, 14.8), (10.4, 17.0), a=0.7, w=1.1),
                   patch(14.4, 10.2, 1.0, 1.3, a=0.55), worn(0.3)),
    [("bench", 14.6, 9.4, "y"), ("wood", 2.6, 14.6, 1.8, "x"), ("carpet", 13.7, 0.8)], E_, 8)
lot(1522, GRASS, urban(Q, [(13.2, 3.4, 15.7, 5.0), (13.2, 10.2, 15.7, 11.8)], path((14.6, 5.0), (14.2, 10.2), a=0.6, w=1.0),
                       path((9.8, 13.9), (10.2, 17.0), a=0.65, w=1.1), worn(0.3)),
    [("bench", 14.2, 5.6, "y"), ("flowers", 14.0, 8.4, 15.0, 9.6)], Q, 15)
lot(1528, GRASS, urban(Q, [(13.2, 0.5, 15.7, 9.1), (0.5, 13.2, 15.7, 15.7)]), [("bench", 14.6, 5.6, "y")], Q, 13)
P_ = (3.0, 1.0, 13.0, 15.0)
lot(1534, GRASS, urban(P_, [(13.0, 3.0, 15.7, 4.6), (13.0, 11.4, 15.7, 13.0)], path((14.8, 4.6), (15.0, 11.4), a=0.6, w=1.0),
                       patch(1.6, 13.0, 0.9, 1.4, a=0.5), worn(0.3)),
    [("bench", 14.0, 4.9, "y"), ("bench", 14.0, 13.3, "x"), ("laundry", 1.2, 11.8, 1.2, 14.4)], P_, 20)
G_ = (3.5, 3.5, 12.5, 12.5)
lot(1550, GRASS, urban(G_, [(12.5, 2.4, 14.4, 15.7), (2.4, 12.5, 14.4, 14.4), (14.4, 7.2, 15.7, 8.8)], path((2.6, 13.4), (1.4, 15.0), (0.0, 17.0), a=0.6, w=1.0)),
    [("bench", 13.6, 9.6, "y"), ("bush", 15.1, 5.2, 0.6), ("bush", 15.1, 11.4, 0.6), ("bush", 6.0, 15.1, 0.6), ("bush", 9.2, 15.2, 0.6)], G_, 26)
H_ = (0.8, 2.0, 13.0, 14.0)
lot(1552, GRASS, urban(H_, [(13.0, 2.6, 15.7, 13.4)], path((3.0, 14.6), (5.0, 17.0), a=0.5, w=1.0)), [], H_, 9)
J_ = (1.5, 1.5, 13.2, 13.5)
lot(1538, GRASS, urban(J_, [(0.5, 13.5, 9.0, 15.7), (13.2, 5.4, 15.7, 7.0)], path((14.4, 7.2), (14.8, 12.0), (13.4, 17.0), a=0.6, w=1.0)),
    [("bench", 14.0, 7.6, "y")], J_, 12)

# houses the game puts on the common concrete: the house sprite brings the plot
own = dict(flat=False)
for p, sid in (((0, 0), 1450), ((0, 1), 1453)):                                       # hotel, two tiles along y
    lot(sid, GRASS, urban((1.5, 1.5, 13.0, 30.5), [(13.0, 11.5, 15.7, 20.5)], path((14.4, 20.5), (14.0, 27.0), (12.6, 33.0), a=0.55, w=1.0)),
        [("bench", 14.0, 22.4, "y"), ("flowers", 13.9, 9.6, 14.8, 11.2)], part=p, tiles=(1, 2), seed=450, **own)
lot(1463, GRASS, urban((1.5, 3.3, 13.0, 13.3), [(0.5, 13.3, 15.7, 15.7), (13.0, 10.0, 15.7, 11.6)], path((14.2, 10.0), (14.4, 4.0), (17.0, 2.6), a=0.55, w=1.0)),
    at=(1, 3), **own)
lot(1466, GRASS, urban((3.3, 1.3, 13.6, 14.6), [(13.6, 0.4, 15.7, 15.7)]), at=(3, 1), **own)
lot(1469, GRASS, urban((2.5, 1.0, 13.8, 15.0), [(13.8, 0.4, 15.7, 15.7)]), at=(2, 0), **own)
lot(1475, GRASS, urban((1.5, 2.5, 14.0, 13.6), [(14.0, 4.6, 15.7, 10.4)], path((7.0, 14.2), (7.6, 17.0), a=0.6, w=1.1)), at=(1, 2), **own)
lot(1478, GRASS, urban((1.5, 1.0, 13.0, 14.0), [(13.0, 4.0, 15.7, 11.0)], path((14.0, 11.0), (13.4, 17.0), a=0.55, w=1.0)), at=(1, 0), **own)
# the two parks (models/mon_memorial.py): the squares and paths of stone are in the render, here only what feet and weather did to the lawn
lot(1457, GRASS, F(rect(4.6, 6.9, 13.2, 13.9, m="sand", a=0.55, soft=0.7, rough=0.4), ring((9.8, 0.5, 14.2, 7.0), 0.35, a=0.6, m="sand"), worn(0.25)), **own)
lot(1456, GRASS, F(rect(5.4, 4.0, 11.8, 13.6, m="sand", a=0.55, soft=0.7, rough=0.4), patch(2.0, 2.4, 1.0, 1.0, a=0.35), patch(2.4, 12.6, 1.0, 1.0, a=0.35), worn(0.15)), **own)

# the stadiums: the pitch is mown and watered turf in stripes, calm enough for the white lines at 1x (the meadow broke them up)
for ids, (x0, y0, x1, y1) in ((range(1479, 1483), (7.7, 8.0, 24.3, 24.0)), (range(1554, 1558), (8.7, 9.0, 23.3, 23.0))):
    w = (x1 - x0) / 6
    for sid, p in zip(ids, ((0, 0), (0, 1), (1, 0), (1, 1))):
        lot(sid, GRASS, F(worn(0.45, 0.1), [rect(x0 + i * w, y0, x0 + (i + 1) * w, y1, a=1.0, m=("turf", "turf2")[i % 2], soft=0.1, rough=0) for i in range(6)],
                          patch(x0 + 1.5, 16.0, 0.7, 1.4, a=0.35), patch(x1 - 1.5, 16.0, 0.7, 1.4, a=0.35)), part=p, tiles=(2, 2), seed=479)

# houses that every climate builds from one sprite, on concrete: a courtyard of trodden earth (bare land, the same everywhere)
yardy = dict(m="bare", soft=0.5, rough=0.5, end=0.1, a=0.95)
lot(1442, CONCRETE, F(rect(12.8, 0.7, 15.3, 6.4, **yardy), rect(12.8, 9.6, 15.3, 15.3, **yardy), rect(0.7, 14.6, 12.4, 15.3, **yardy)),
    [("bench", 13.0, 9.8, "y")], **own)
lot(1545, CONCRETE, F(patch(1.2, 15.0, 0.9, 0.9, m="bare", end=0.6), patch(15.0, 0.9, 0.9, 0.9, m="bare", end=0.6), patch(1.4, 5.5, 0.9, 4.0, m="bare")), **own)
lot(1565, CONCRETE, F(rect(12.9, 0.7, 15.4, 6.6, **yardy), rect(12.9, 9.4, 15.4, 15.4, **yardy), rect(0.7, 13.6, 6.6, 15.4, **yardy), rect(9.4, 13.6, 12.6, 15.4, **yardy)),
    [("bench", 13.4, 9.6, "y")], **own)

# ---------------------------------------------------------------- the north, below the snow line
NW = [("fence", "y", 0.4, 0.0, 16.0), ("fence", "x", 0.4, 0.0, 16.0)]
PIPES = [("pipes",)]
K_ = (3.5, 2.5, 12.0, 13.5)
for sid, sn, v in ((1566, 4570, 0), (1568, 4572, 1)):
    w = [("woodn", 1.2, 1.5, 4.0)] + NW
    lot(sid, TUNDRA, F(ring(K_, 0.9), path((12.6, 8.0), (17.0, 8.2), w=1.5), worn(0.45),
                       path((13.6, 8.4), (13.0, 14.0), (8.0, 15.0), a=0.65, w=1.0) if v else ruts((14.4, 17.0), (14.6, 9.6)), puddle(14.6, 13.2) if not v else []),
        w + ([("logs", 13.0, 1.4, 3.0), ("chopping", 14.4, 5.4)] if v else [("laundry", 13.8, 0.9, 13.8, 4.4), ("barrel", 12.9, 11.0)]), K_, 8)
    lot(sn, SNOW, F(ring(K_, 0.7, a=0.5), path((12.4, 8.0), (17.0, 8.2), w=1.4), path((13.6, 8.4), (13.2, 14.4), (8.0, 14.9), a=0.6, w=0.9)),
        w + ([("logs", 13.0, 1.4, 3.0)] if v else [("barrel", 12.9, 11.0)]), K_, 8)
N1 = (2.5, 1.5, 13.5, 14.5)
lot(4418, TUNDRA, F(ring(N1, 0.7, m="ash"), paved((13.5, 7.8), (17.0, 7.8), w=1.5), path((15.0, 7.4), (14.4, 2.0), (15.0, -1.0), a=0.6, w=1.0), worn(0.45)), PIPES, N1, 6)
lot(4419, SNOW, F(ring(N1, 0.6, a=0.5), path((13.6, 7.8), (17.0, 7.8), w=1.5), path((15.0, 7.4), (14.6, 2.0), (15.0, -1.0), a=0.55, w=0.9)), PIPES, N1, 6)
N2 = (4.0, 4.0, 11.5, 14.0)
lot(4428, TUNDRA, F(ring(N2, 0.8), path((11.8, 9.0), (14.6, 9.4), (17.0, 9.0)), rows(12.6, 4.2, 14.8, 7.4, axis="x"), worn(0.4), patch(13.4, 2.0, 1.2, 1.2, a=0.55)),
    NW + [("veg", 12.6, 4.2, 14.8, 7.4, 0.8, "potato", "x"), ("wood", 12.6, 0.9, 2.6, "y")], N2, 6)
lot(4429, SNOW, F(ring(N2, 0.7, a=0.5), path((11.8, 9.0), (14.6, 9.4), (17.0, 9.0), w=1.2)), NW + [("wood", 12.6, 0.9, 2.6, "y")], N2, 6)
N3 = (3.0, 3.0, 13.0, 13.0)
lot(4438, TUNDRA, F(ring(N3, 0.7, m="ash"), paved((13.0, 8.0), (17.0, 8.0), w=1.6), path((14.6, 8.4), (13.8, 13.2), a=0.6, w=1.0), worn(0.45), puddle(14.6, 11.6, 0.7, 0.45)),
    PIPES + [("bench", 14.2, 4.4, "y")], N3, 20)
lot(4446, TUNDRA, F(ring((4.5, 4.0, 11.5, 12.0), 0.9), path((11.8, 8.0), (14.0, 8.4), (17.0, 7.8)), rows(12.6, 1.4, 14.8, 5.4), patch(3.4, 13.8, 2.0, 1.1, a=0.5), worn(0.4)),
    NW + [("woodn", 1.2, 1.5, 4.0), ("veg", 12.6, 1.4, 14.8, 5.4, 0.8, "potato"), ("laundry", 1.4, 13.9, 4.6, 13.9)], (4.5, 4.0, 11.5, 12.0), 6)
lot(4447, SNOW, F(ring((4.5, 4.0, 11.5, 12.0), 0.7, a=0.5), path((11.8, 8.0), (14.0, 8.4), (17.0, 7.8), w=1.2)),
    NW + [("woodn", 1.2, 1.5, 4.0), ("wood", 13.0, 1.4, 2.6, "y")], (4.5, 4.0, 11.5, 12.0), 6)
N4 = (3.5, 3.0, 12.0, 13.0)
lot(4452, TUNDRA, F(ring(N4, 0.8), ruts((17.0, 7.6), (14.0, 7.8), (13.4, 3.6)), worn(0.45), puddle(14.8, 7.0)),
    PIPES + [("woodn", 1.2, 1.5, 4.0), ("logs", 12.8, 1.0, 2.6)], N4, 6)
lot(4453, SNOW, F(ring(N4, 0.7, a=0.5), path((12.2, 7.8), (17.0, 7.8), w=1.3)), PIPES + [("woodn", 1.2, 1.5, 4.0), ("logs", 12.8, 1.0, 2.6)], N4, 6)
N5 = (3.0, 2.0, 12.5, 14.0)
lot(4466, TUNDRA, F(ring(N5, 0.7, m="ash"), paved((12.5, 8.0), (17.0, 8.0), w=1.5), path((14.0, 8.4), (13.6, 12.8), a=0.6, w=1.0), worn(0.45), patch(13.9, 3.6, 0.9, 1.5, a=0.5)),
    PIPES + [("carpet", 13.6, 2.6), ("bench", 13.9, 9.2, "y")], N5, 7)
lot(4580, SNOW, F(ring(N5, 0.6, a=0.5), path((12.6, 8.0), (17.0, 8.0), w=1.4)), PIPES + [("carpet", 13.6, 2.6)], N5, 7)
N6 = (3.5, 3.0, 13.0, 12.5)
lot(4483, TUNDRA, F(ring(N6, 0.7, m="ash"), paved((13.0, 7.8), (17.0, 7.8), w=1.6), path((14.4, 7.4), (14.6, 2.6), (13.4, -1.0), a=0.6, w=1.0), worn(0.45)),
    PIPES + [("bench", 14.6, 9.4, "y")], N6, 24)
N7 = (1.5, 3.0, 30.5, 13.0)
for p, sid in (((0, 0), 4485), ((1, 0), 4486)):
    lot(sid, TUNDRA, F(ring(N7, 0.7, m="ash"), *[paved((x, 13.0), (x, 17.0), w=1.5) for x in (6.8, 17.8, 23.3)], path((3.0, 14.4), (28.0, 14.2), a=0.55, w=0.9),
                       worn(0.45)), PIPES, N7, 18, part=p, tiles=(2, 1), seed=485)
# 4442, the tower on the shop podium, is built in the north and in the south: concrete with planted beds
lot(4442, CONCRETE, F(rect(14.9, 2.2, 15.8, 5.4, m="bare", soft=0.3, rough=0.15, end=1), rect(14.9, 10.6, 15.8, 13.8, m="bare", soft=0.3, rough=0.15, end=1)), [], (1.5, 1.5, 14.0, 14.5), 12)
# building sites
for k, sid, foot in ((0, 4459, (2.0, 2.0, 13.5, 14.0)), (1, 4463, (2.0, 1.5, 12.0, 14.5)), (0, 4471, (1.5, 2.0, 13.0, 13.0)), (1, 4472, (1.5, 2.0, 13.0, 13.0)),
                     (0, 4480, (3.5, 3.0, 13.0, 12.5))):
    site(sid, foot, props=[("pad", *foot, 0.05)] if sid != 4480 else [], side=k)

# houses that bring their plot: on bare land below the snow line ...
lot(4470, TUNDRA, urban((2.0, 2.0, 14.0, 14.0), [(13.4, 0.4, 15.7, 15.7), (0.4, 13.4, 15.7, 15.7)], worn(0.4)), **own)
for p, sid in (((0, 0), 4475), ((0, 1), 4476)):
    lot(sid, TUNDRA, urban((1.5, 1.5, 13.0, 30.5), [(13.0, 8.0, 15.7, 24.0)], worn(0.4), path((14.0, 8.0), (14.6, 2.0), (13.6, -1.0), a=0.55, w=1.0)),
        part=p, tiles=(1, 2), seed=475, **own)
# ... and above it, where the game keeps the summer ground or the concrete under the snowy house
ALL_ROUND = lambda f: F(ring(f, 0.7, a=0.5), path((f[2], (f[1] + f[3]) / 2), (17.0, (f[1] + f[3]) / 2), w=1.9), path((14.8, 8.0), (14.8, 14.8), (8.0, 15.0), a=0.5, w=0.9))
for sid, foot, props in ((4569, (3.0, 1.5, 12.5, 14.5), []), (4574, (2.0, 2.0, 14.0, 14.0), []), (4575, N3, PIPES), (4576, (1.5, 1.5, 14.0, 14.5), []),
                         (4577, (1.5, 1.5, 14.0, 14.0), []), (4578, (2.0, 2.0, 13.5, 14.0), []), (4579, (2.0, 1.5, 12.0, 14.5), []), (4585, N6, PIPES),
                         (4582, (2.0, 2.0, 14.0, 14.0), [])):
    lot(sid, SNOW, ALL_ROUND(foot), props, **own)
for p, sid in (((0, 0), 4583), ((0, 1), 4584)):
    lot(sid, SNOW, F(ring((1.5, 1.5, 13.0, 30.5), 0.7, a=0.5), rect(13.0, 12.0, 17.5, 20.0, end=0.8)), part=p, tiles=(1, 2), seed=583, **own)
for p, sid in (((0, 0), 4586), ((1, 0), 4587)):
    lot(sid, SNOW, F(ring(N7, 0.7, a=0.5), *[path((x, 13.0), (x, 17.0), w=1.4) for x in (6.8, 17.8, 23.3)], path((3.0, 14.4), (28.0, 14.2), a=0.5, w=0.9)),
        PIPES, part=p, tiles=(2, 1), seed=586, **own)

# ---------------------------------------------------------------- the south: sandy yards that fit the steppe and the desert alike
def south(ids, foot=None, *more, a=0.9, built=None, pave=False):
    r = rect(-0.5, -0.5, 13.6, 13.4, a=a, m="earth", soft=1.6, rough=1.0, end=0.75)
    for k, sid in enumerate(ids):
        if built and k < 2:                                                             # the building site
            lot(sid, STEPPE, F(rect(-0.5, -0.5, 16.5, 16.5, a=0.95, soft=1.0, rough=0.8, end=0.8), ruts((14.6, 17.0), (14.9, 8.0), (14.6, -1.0)), worn(0.35, m="mud")), **own)
            continue
        lot(sid, STEPPE, F(r, blind(foot, 0.6) if foot and pave else ring(foot, 0.7, m="mud", a=0.5) if foot else [], worn(0.55, 0.15), *more), **own)


south((4588, 4589, 4590), None, path((14.0, 3.0), (17.0, 3.2)))
south((4591, 4592, 4593), None, path((13.0, 8.0), (17.0, 8.0)))
south((4594, 4595, 4596), None, path((12.6, 8.0), (17.0, 8.4)), rows(12.8, 2.0, 14.6, 5.4, axis="x"))
south((4597,), None, path((8.8, 7.0), (8.8, 17.0)), patch(11.5, 10.0, 3.0, 2.6, a=0.6))
south((4598,), None, patch(13.0, 11.0, 2.6, 3.4, a=0.7), path((13.0, 10.5), (17.0, 11.0)), path((8.0, 3.4), (12.0, 6.6), (13.2, 9.6), a=0.6, w=1.0))
south((4599,), None, path((9.6, 3.4), (17.0, 3.8), w=1.8), path((8.4, 8.6), (11.6, 6.0), (12.4, 4.2), a=0.6, w=1.0))
south((4600,), None, path((9.4, 7.0), (17.0, 7.0), w=1.6), path((9.2, 2.0), (9.4, 14.0), a=0.7, w=1.2))
south((4601, 4602, 4603), (3.0, 2.5, 13.0, 14.0), slab(13.0, 6.6, 17.0, 8.4), built=True, pave=True)
south((4605, 4606, 4607), None, path((13.0, 8.0), (17.0, 8.0)))
south((4608, 4609, 4610), (2.5, 2.0, 13.5, 14.0), slab(13.5, 7.0, 17.0, 8.8), built=True, pave=True)
south((4611, 4612, 4613), (3.0, 2.0, 13.0, 14.0), slab(13.0, 7.0, 17.0, 8.8), built=True, pave=True)
south((4620, 4621, 4622), (2.5, 2.5, 13.0, 13.5), slab(13.0, 7.0, 17.0, 8.6), built=True, pave=True)
south((4623, 4624), built=True)

# ---------------------------------------------------------------- industry grounds
for base, off in ((GRASS, 0), (TUNDRA, 100000), (STEPPE, 200000)):
    earth = 0.88 if base != TUNDRA else 0.8
    if base == STEPPE:                                                                          # the cotton kolkhoz's office, two tiles along y
        for k, sid in enumerate((2106, 2107)):                                                      # the kolkhoz office, two tiles along y
            lot(off + sid, base, F(blind((3.5, 3.0, 12.5, 27.0), 0.7), slab(12.5, 11.8, 17.5, 18.2), path((14.4, 18.0), (14.0, 24.0), (14.8, 33.0), a=0.65, w=1.2),
                                   ruts((17.0, 8.8), (14.0, 7.6), (13.8, 4.0)), worn(0.35)),
                [("flowers", 13.4, 9.0, 14.4, 11.2), ("flowers", 13.4, 18.8, 14.4, 21.0), ("bench", 14.9, 19.4, "y")], (3.5, 3.0, 12.5, 27.0), 7,
                part=(0, k), tiles=(1, 2), seed=106)
    else:                                                                                       # the board, the grain point (models/industry_kolkhoz.py)
        lot(off + 2106, base, F(blind((3.0, 2.6, 11.2, 14.0), 0.6), slab(13.4, 7.2, 17.0, 9.4), path((13.6, 8.3), (13.8, 12.0), (12.6, 15.0), (12.6, 17.0), a=0.65, w=1.1),
                                patch(13.4, 12.2, 1.3, 1.9, a=0.5), worn(0.35)),
            [("flowers", 12.0, 3.2, 12.8, 6.4), ("bench", 14.6, 9.9, "y")], (3.0, 2.6, 11.2, 14.0), 6, seed=106)
        lot(off + 2107, base, F(rect(0.7, 0.7, 15.3, 15.3, a=earth, soft=2.0, rough=1.3, end=0.0), worn(0.5, 0.2, 2.4, "mud"),
                                ruts((15.4, 17.0), (15.3, 8.0), (15.4, -1.0), gauge=1.5, w=0.45, end=0.7), worn(0.35, 0.3, 1.2, "dust")), [], None, seed=107)
    for sid, x in ((2110, 1), (2112, 0), (2114, 2), (2116, 3)):                                  # cattle yard, machine shed, barn, hay yard; cotton farm
        lot(off + sid, base, F(rect(0.7, 0.7, 15.3, 15.3, a=earth, soft=2.0, rough=1.3, end=0.0), worn(0.5, 0.2, 2.4, "mud"),
                               ruts((17.0, 5.4), (8.0, 5.6), (-1.0, 5.2), gauge=1.9, end=0.7), ruts((17.0, 9.8), (8.0, 9.6), (-1.0, 10.0), gauge=1.9, end=0.7) if x != 2 else [],
                               puddle(13.0, 12.2) if x in (0, 3) else [], worn(0.6, 0.1, 1.2, "soil") if x == 1 else []), [], None, seed=sid % 100)
    lot(off + 2173, base, F(rect(1.0, 0.6, 16.4, 15.8, a=0.85, soft=1.6, rough=1.0, end=0.3), rect(2.6, 2.0, 14.6, 14.8, a=0.8, m="ash", soft=0.8, rough=0.5),
                            ruts((15.6, 17.0), (15.6, -1.0), gauge=1.4, w=0.4, end=0.8), worn(0.4, 0.3, 1.5, "mud")), [("oil",)], None, seed=173)
# the forest floor: needle litter, moss and bare spots right up to the edges. No road: all tiles of a forest show this sprite, a road
# through it ruled lines across the whole wood
lot(2077, GRASS, F(rect(-2.0, -2.0, 18.0, 18.0, a=0.42, m="lush", soft=0.5, rough=0.2, end=0.7), worn(0.6, 0.0, 2.6, "mud"), worn(0.45, 0.25, 1.1, "lush"), worn(0.4, 0.35, 0.9, "earth")), [])
# the northern forest stands in snow: one ski track winding from tile to tile
lot(102077, SNOW, F(path((-1.0, 4.2), (3.0, 4.6), (8.0, 7.4), (13.0, 4.8), (17.0, 4.2), w=0.6, a=0.45, end=1.0), worn(0.35, 0.3, 2.0)), [])

# ---------------------------------------------------------------- airfield lawns, with copies for the other climates, HQ
def verge(*lines):
    """Trodden earth where a lawn meets the airfield's concrete, so that the edge is not a ruled line."""
    return [path(a, b, w=1.2, a=0.5, soft=1.1, rough=1.1, end=1.0) for a, b in lines]


def strip(x0=-3.0, x1=19.0):
    """The country airfield's runway: dry trodden earth, worn bare in two wheel tracks, grass coming back between them and along the edges."""
    t = [rect(x0, 3.4, x1, 12.6, a=0.25, m="dust", soft=2.4, rough=2.0, end=1.0), rect(x0, 4.2, x1, 6.7, a=0.92, m="dust", soft=1.5, rough=1.1, end=1.0),
         rect(x0, 9.2, x1, 11.7, a=0.92, m="dust", soft=1.5, rough=1.1, end=1.0)]
    return [dict(k, run=True) for k in t]


NS, SN = ((7.5, -1.0), (17.0, 8.5)), ((-1.0, 7.5), (8.5, 17.0))
AIRFIELD = {2636: verge(((6.5, -1.0), (17.0, 9.5))), 2637: verge(((3.0, 17.0), (17.0, 3.0))), 2638: verge(NS, SN), 2640: verge(NS, SN),
            2639: verge(((5.0, -1.0), (-1.0, 5.0)), ((3.0, 17.0), (17.0, 3.0))), 2641: verge(((5.0, -1.0), (-1.0, 5.0)), ((3.0, 17.0), (17.0, 3.0))),
            2642: verge(((-1.0, 6.5), (9.5, 17.0))), 2643: verge(((5.0, -1.0), (-1.0, 5.0))),
            2644: verge(((5.0, -1.0), (-1.0, 5.0)), ((3.0, 17.0), (17.0, 3.0))),
            2665: F(ring((2.8, 2.8, 12.2, 9.2), 0.7), path((9.0, 9.4), (9.6, 13.0), (13.4, 14.0), a=0.65, w=1.0), worn(0.3), verge(((12.4, -1.0), (12.4, 17.0)))),
            2666: F(ring((1.6, 2.6, 8.6, 12.4), 0.6, m="mud"), ruts((17.0, 9.8), (12.0, 9.6), (9.8, 12.8)), patch(10.6, 9.6, 1.4, 1.8, a=0.55, m="mud"),
                    worn(0.3), verge(((13.4, -1.0), (13.4, 17.0)))),
            2667: verge(((1.9, -1.0), (1.9, 17.0))), 2669: F(worn(0.3)), 2670: F(worn(0.35)), 2671: F(worn(0.3)), 2672: F(worn(0.35)),
            2673: strip(x1=14.6), 2674: strip(), 2675: strip(x0=1.4)}
for sid, t in AIRFIELD.items():
    props = [("bench", 6.0, 11.4, "x"), ("wood", 1.6, 10.4, 1.6, "x")] if sid == 2665 else []
    for base, off in ((GRASS, 0), (TUNDRA, 100000), (STEPPE, 200000)):     # these are not in the climate grfs: climate_pnml.py BY_ACTION_A
        lot(off + sid, base, t, props, src=sid if off else None)
HQ = {2603: (0, 0), 2604: (0, 1), 2605: (1, 0), 2606: (1, 1), 2607: (0, 0), 2608: (0, 1), 2609: (1, 0), 2610: (1, 1), 2613: (0, 1), 2615: (1, 0), 2617: (1, 1)}
for sid, p in HQ.items():
    t = F(worn(0.25), path((30.6, 6.0), (30.2, 12.6), a=0.45, w=0.9), path((24.8, 28.0), (25.4, 34.0), a=0.6, w=1.1)) if sid < 2611 else F(worn(0.25))
    for base, off in ((GRASS, 0), (TUNDRA, 100000), (STEPPE, 200000)):             # the larger HQs have no climate copies: planted beds there
        lot(off + sid, base, t, part=p, tiles=(2, 2), seed=603, src=sid if off else None)

# ground sprites that a model of their own renders, with paving (the others have nothing flat in their render)
SLABS_ON = set(range(2636, 2645))                                          # taxiways: the concrete goes on over the tile's edge
PAVED = set(HQ) | {o + i for o in (100000, 200000) for i in HQ} | set(range(1479, 1483)) | set(range(1554, 1558)) | set(range(2636, 2676))


def apply(jobs):
    """Called at the end of jobs.py: marks the jobs of these sprites (job["lot"] = base ground), adds the ground sprites that
    have no job of their own (models/lots.py renders their props) and the climate copies (same render, other ground)."""
    J = {j["id"]: j for j in jobs}
    for sid, l in LOTS.items():
        if l.src:
            jobs.append(dict(J[l.src], id=sid, test=True, lot=l.base, lot_copy=l.src))
        elif sid in J:
            J[sid]["lot"] = l.base
        elif l.flat:
            jobs.append(dict(id=sid, model="lots", args=dict(of=sid), alpha=200, test=sid >= 100000, lot=l.base))
        else:
            raise SystemExit("lots_spec.py: no job for %d" % sid)
