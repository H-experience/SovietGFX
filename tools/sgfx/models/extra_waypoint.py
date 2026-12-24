"""Rail waypoint (SPR_WAYPOINT_X_1 .. Y_2): a small Soviet line-side block post (блокпост) with its
name board, a relay cabinet and a kilometre post on the other side of the track.

OpenTTD (station_land.h _station_display_datas_waypoint_*): the track runs in the middle of the tile
(5..11); part "rear" is the strip 0..5 on the far side (origin at the tile's north corner), part "front"
the strip 11..16 nearer to the viewer (origin at 11), so the front stays low and never hides a train.

Everything is built in (a, v): a along the track, v across it. For the X track a = x, v = y, for the Y
track the other way round; both ways the visible faces are the track side (+v) and the end (+a).
"""
import bpy
import kit
from kit import mat, box, cyl, rod, limb
from models import roofs
from models.infra import new_objs
from models.town import _shift
from models import site

CCOL = "#ff00ff"
BOARD = "ПУТЕВОЙ ПОСТ"


class Strip:
    def __init__(self, axis):
        self.x = axis == "x"

    def p(self, a, v):
        return (a, v) if self.x else (v, a)

    def box(self, a0, v0, z0, a1, v1, z1, m):
        x0, y0 = self.p(a0, v0)
        x1, y1 = self.p(a1, v1)
        return box(x0, y0, z0, x1, y1, z1, m)

    def cyl(self, a, v, z0, z1, r, m, **kw):
        x, y = self.p(a, v)
        return cyl(x, y, z0, z1, r, m, **kw)

    def rod(self, a0, v0, z0, a1, v1, z1, t, m):
        return rod(*self.p(a0, v0), z0, *self.p(a1, v1), z1, t, m)

    def roof(self, a0, v0, a1, v1, z0, h, **kw):
        x0, y0 = self.p(a0, v0)
        x1, y1 = self.p(a1, v1)
        return roofs.roof(x0, y0, x1, y1, z0, h, **kw)

    def text(self, s, a0, a1, v, z, size, m):
        """Letters on the track side (+v) between a0 and a1, readable on screen."""
        if self.x:                                  # face "y" runs along -x
            return kit.text(s, a1, v, z, size, m, face="y", depth=0.05, width=a1 - a0)
        return kit.text(s, v, a0, z, size, m, face="x", depth=0.05, width=a1 - a0)


def rear(S):
    brick, conc = mat("#94604c", tex="brick"), mat("#8c8a82", tex="panel")
    cream, white = mat("#d2ccb4", tex="plaster"), mat("#e8e6dc", tex="flat")
    glass, steel = mat("#33434e", rough=0.15, tex="flat"), mat("#55585a", rough=0.5, metal=0.5, tex="metal")
    cc, dark = mat(CCOL, rough=0.7, tex="flat"), mat("#2c2a28", tex="flat")
    # block post: brick ground floor (relays), glazed operating room above it
    a0, a1, v0, v1 = 4.6, 11.2, 0.7, 4.1
    z1, z2 = 3.0, 5.7
    S.box(a0 - 0.15, v0 - 0.15, 0, a1 + 0.15, v1 + 0.15, 0.4, conc)
    S.box(a0, v0, 0.4, a1, v1, z1, brick)
    o = 0.3                                        # the upper floor jetties out over the lower one
    S.box(a0 - o, v0 - o, z1, a1 + o, v1 + o, z2, cream)
    S.box(a0 - o - 0.05, v0 - o - 0.05, z1 - 0.12, a1 + o + 0.05, v1 + o + 0.05, z1 + 0.1, conc)
    # ribbon window round the operating room, white posts
    zw0, zw1 = z1 + 1.2, z2 - 0.3
    S.box(a0 - o + 0.3, v1 + o, zw0, a1 + o - 0.1, v1 + o + 0.05, zw1, glass)
    S.box(a1 + o, v0 - o + 0.3, zw0, a1 + o + 0.05, v1 + o - 0.1, zw1, glass)
    n = 5
    for k in range(n + 1):
        a = a0 - o + 0.3 + (a1 - a0 + 2 * o - 0.4) * k / n
        S.box(a - 0.07, v1 + o + 0.05, zw0, a + 0.07, v1 + o + 0.1, zw1, white)
    for k in range(4):
        v = v0 - o + 0.3 + (v1 - v0 + 2 * o - 0.4) * k / 3
        S.box(a1 + o + 0.05, v - 0.07, zw0, a1 + o + 0.1, v + 0.07, zw1, white)
    # company colour: one band under the name board (one whole pixel at 1x)
    S.box(a0 - o, v1 + o, z1 + 0.1, a1 + o, v1 + o + 0.05, z1 + 0.52, cc)
    # name board
    S.box(a0 + 0.1, v1 + o + 0.02, z1 + 0.56, a1 - 0.1, v1 + o + 0.12, z1 + 1.14, white)
    S.text(BOARD, a0 + 0.35, a1 - 0.35, v1 + o + 0.13, z1 + 0.66, 0.5, dark)
    # ground floor: door and barred window on the track side, a window at the end
    S.box(a0 + 0.7, v1, 0.4, a0 + 1.7, v1 + 0.06, 2.55, mat("#4c5a50", tex="flat"))
    S.box(a0 + 0.6, v1, 0.12, a0 + 1.8, v1 + 0.55, 0.4, conc)
    for c in (a0 + 3.1, a0 + 5.1):
        S.box(c - 0.55, v1, 1.15, c + 0.55, v1 + 0.04, 2.35, white)
        S.box(c - 0.45, v1 + 0.04, 1.25, c + 0.45, v1 + 0.07, 2.25, glass)
    # pitched slate roof, stove pipe, aerial
    S.roof(a0 - o, v0 - o, a1 + o, v1 + o, z2, 1.35, cover="tin", shape="hip", paint="red", over=0.45, seed=4)
    S.cyl(a0 + 1.6, v0 + 1.2, z2 + 0.6, z2 + 2.1, 0.16, mat("#54504a", tex="metal"), n=8)
    # steel stairs up the end of the building to the operating room
    s0, s1 = 0.8, 2.0
    S.box(a1 + o, s0 + 0.1, z1 - 0.1, a1 + o + 1.0, s1 + 0.9, z1, steel)
    top, foot = (a1 + o + 1.0, z1), (a1 + o + 3.0, 0.0)
    for v in (s0 + 0.15, s1 - 0.15):
        S.rod(top[0], v, top[1], foot[0], v, foot[1], 0.07, steel)
        S.rod(top[0], v, top[1] + 0.95, foot[0], v, foot[1] + 0.95, 0.04, steel)
        for t in (0.0, 0.5, 1.0):
            a = top[0] + (foot[0] - top[0]) * t
            z = top[1] * (1 - t)
            S.rod(a, v, z, a, v, z + 0.95, 0.035, steel)
    for k in range(1, 9):
        a, z = top[0] + 2.0 * k / 9, z1 * (1 - k / 9)
        S.box(a - 0.12, s0 + 0.15, z - 0.04, a + 0.12, s1 - 0.15, z, steel)
    S.box(a1 + o, s0 + 0.35, z1 + 0.1, a1 + o + 0.06, s1 - 0.1, z1 + 2.1, mat("#4c5a50", tex="flat"))
    # a trodden cinder apron and the lamp
    S.box(2.6, 4.75, 0.0, 14.6, 4.95, 0.14, conc)
    S.cyl(2.4, 2.2, 0, 6.2, 0.14, mat("#9c9a92", tex="panel"), n=8, r1=0.1)
    S.rod(2.4, 2.2, 6.1, 2.4, 3.6, 6.35, 0.05, steel)
    S.box(2.15, 3.3, 6.2, 2.65, 4.1, 6.38, steel)
    # spare sleepers
    for k, (dv, z) in enumerate(((0.0, 0.0), (0.42, 0.0), (0.84, 0.0), (0.2, 0.26), (0.62, 0.26))):
        S.box(12.4, 3.1 + dv, z, 15.0, 3.46 + dv, z + 0.24, mat("#5a4a3c" if k % 2 else "#4e4236", tex="wood"))


def front(S):
    grey, dark = mat("#a8aaa4", rough=0.6, tex="metal"), mat("#2c2a28", tex="flat")
    white, conc = mat("#e8e6dc", tex="flat"), mat("#8c8a82", tex="panel")
    # relay cabinet on concrete feet, doors and a small lid roof
    S.box(6.0, 13.1, 0, 8.4, 14.2, 0.35, conc)
    S.box(6.05, 13.15, 0.35, 8.35, 14.15, 1.95, grey)
    S.box(5.95, 13.05, 1.95, 8.45, 14.28, 2.07, mat("#6c6e6a", tex="metal"))
    S.box(7.17, 14.15, 0.45, 7.23, 14.17, 1.85, dark)
    S.box(8.35, 13.3, 1.2, 8.37, 14.0, 1.7, mat("#c8a030", tex="flat"))       # high-voltage warning plate
    # kilometre post with a plate on both sides
    S.cyl(11.0, 12.7, 0, 2.6, 0.13, white, n=8)
    S.box(10.55, 12.55, 1.9, 11.45, 12.85, 2.6, white)
    S.box(10.7, 12.85, 2.05, 11.3, 12.87, 2.45, dark)
    for k in range(2):
        S.cyl(11.0, 12.7, 0.35 + k * 0.6, 0.65 + k * 0.6, 0.15, dark, n=8)
    # cable duct lids from the cabinet to the track
    for k in range(4):
        S.box(6.7, 11.3 + k * 0.45, 0, 7.5, 11.7 + k * 0.45, 0.08, conc)


@site.apart
def build(axis="x", part="rear", **_):
    before = set(bpy.data.objects)
    S = Strip(axis)
    if part == "rear":
        rear(S)
    else:
        front(S)
        _shift(new_objs(before), *((0.0, -11.0) if axis == "x" else (-11.0, 0.0)))
