"""Soviet transport buildings: locomotive depot (rail), ATP garage (road depot), bus and lorry stops.

Every building is laid out in a local frame and mapped onto the tile for its direction:
  u runs from the closed end (0) to the open end / entrance (16),
  v runs across, from the back side (0, away from the viewer) to the front side (16).
Only boxes and gables are used, so any mapping (also a mirror) keeps the faces right.
A sprite that is one part of a building (OpenTTD draws a train or bus between the parts) is
built whole and then everything outside that part is dropped; the part's origin (dx, dy) of the
station/depot table becomes the sprite origin.
"""
import math
import random
import bpy
import kit
from kit import box, cyl, mat, gable, text, rod
from models.infra import TILE, gmat, new_objs, KINDS, kind, poly, rect_pts, strip
from models.town import _clip, _shift
from models.bld import glz, GLASS

CC = "#ff00ff"


class Frame:
    """Local (u, v) -> world (x, y) for a direction. open: the side the entrance faces."""
    MAPS = {  # (x, y) from (u, v)
        "SE": lambda u, v: (v, u), "SW": lambda u, v: (u, v),
        "NE": lambda u, v: (TILE - u, v), "NW": lambda u, v: (v, TILE - u),
    }

    def __init__(self, d):
        self.d = d
        self.f = self.MAPS[d]
        self.along = "y" if d in ("SE", "NW") else "x"

    def box(self, u0, v0, z0, u1, v1, z1, m):
        x0, y0 = self.f(u0, v0)
        x1, y1 = self.f(u1, v1)
        return box(min(x0, x1), min(y0, y1), z0, max(x0, x1), max(y0, y1), z1, m)

    def gable(self, u0, v0, u1, v1, z0, h, m, over=0.3):
        x0, y0 = self.f(u0, v0)
        x1, y1 = self.f(u1, v1)
        return gable(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1), z0, h, m, along=self.along, over=over)

    def pt(self, u, v):
        return self.f(u, v)


def keep_only(objs, region):
    """Clip the objects to an x/y region (x0, y0, x1, y1) of the tile (drops the rest)."""
    _clip(objs, *region)


# ---------------------------------------------------------------- locomotive depot

WALL, WALL2, ROOF = "#a8a49a", "#8c887e", "#4c4c4a"
GATE = "#56604e"


def depot_building(F, rail=True):
    """The whole shed in local coordinates: side walls at v 1.6..2.4 and 13.6..14.4."""
    H = 6.2 if rail else 4.6
    u0, u1 = (1.4, 15.6) if rail else (0.6, 15.6)
    vb, vf = (1.6, 14.4) if rail else (0.6, 15.4)
    t = 0.8
    mw = mat("#9c5a48", tex="brick") if rail else mat("#cec6ae", tex="brick")
    # plinth and walls (panel concrete)
    F.box(u0, vb, 0, u1, vb + t, H, mw)                           # back side wall
    F.box(u0, vf - t, 0, u1, vf, H, mw)                           # front side wall
    F.box(u0, vb, 0, u0 + t, vf, H, mw)                           # closed end wall
    F.box(u0 - 0.05, vb - 0.05, 0, u1 + 0.05, vf + 0.05, 0.6, mat("#6c6a64", tex="panel"))
    # ribbon windows high on the side walls, panel joints
    glass = mat("#5c6470", rough=0.2, tex="glass")
    for v0, v1 in ((vf, vf + 0.06), (vb - 0.06, vb)):
        for k in range(5 if rail else 4):
            a = u0 + 1.2 + k * ((u1 - u0 - 2.4) / (5 if rail else 4))
            F.box(a, v0, H - 2.6, a + 2.0, v1, H - 1.0, glass)
            F.box(a, v0 - 0.02, H - 1.85, a + 2.0, v1 + 0.02, H - 1.75, mat("#d8d4c8", tex="flat"))
        n = 5 if rail else 4
        step = (u1 - u0 - 2.4) / n
        for k in range(n + 1):
            a = u0 + 1.2 + k * step - (step - 2.0) / 2
            F.box(a - 0.25, v0, 0.6, a + 0.25, v1 + 0.04, H - 0.5, mw)              # pilasters
    # company colour band under the eaves, flat-ish roof
    F.box(u0 - 0.06, vb - 0.06, H - 0.5, u1 + 0.06, vf + 0.06, H - 0.2, mat(CC, tex="flat"))
    if rail:
        F.gable(u0, vb, u1, vf, H, 1.6, mat(ROOF, tex="roof"))
        # skylight lantern along the ridge
        c = (vb + vf) / 2
        F.box(u0 + 1.0, c - 1.4, H + 1.2, u1 - 1.0, c + 1.4, H + 2.3, mat("#6c7480", rough=0.2, tex="glass"))
        F.gable(u0 + 1.0, c - 1.4, u1 - 1.0, c + 1.4, H + 2.3, 0.5, mat(ROOF, tex="roof"), over=0.2)
    else:
        F.box(u0, vb, H, u1, vf, H + 0.15, mat(ROOF, tex="roof"))
        F.box(u0 - 0.05, vb - 0.05, H, u1 + 0.05, vb + 0.25, H + 0.6, mw)          # parapet
        F.box(u0 - 0.05, vf - 0.25, H, u1 + 0.05, vf + 0.05, H + 0.6, mw)
        F.box(u0 - 0.05, vb, H, u0 + 0.25, vf, H + 0.6, mw)
        F.box(u1 - 0.25, vb, H, u1 + 0.05, vf, H + 0.6, mw)
        F.box(u0 + 3, vb + 3, H, u0 + 4.5, vb + 4.5, H + 1.2, mat("#7c7c78", tex="metal"))   # vent
        # which way the gate faces, readable from every side (also in the depot orientation window):
        # a painted white arrow on the roof pointing at the gate, and a sign board above the gate
        white = mat("#ecece4", tex="flat")
        c = (vb + vf) / 2
        zr = H + 0.17
        a0, a1 = F.pt(u0 + 2.5, c), F.pt(u1 - 2.0, c)
        rod(a0[0], a0[1], zr, a1[0], a1[1], zr, 0.32, white)                           # shaft
        for side in (-1, 1):                                                           # head
            h0 = F.pt(u1 - 4.6, c + side * 2.4)
            rod(h0[0], h0[1], zr, a1[0], a1[1], zr, 0.32, white)
        gw0s, gw1s = vb + 2.0, vf - 2.0
        F.box(u1 - 0.45, gw0s, H + 0.6, u1 - 0.2, gw1s, H + 2.1, mat("#b82418", tex="flat"))     # sign board
        F.box(u1 - 0.47, gw0s, H + 0.6, u1 - 0.18, gw1s, H + 0.75, white)
        F.box(u1 - 0.47, gw0s, H + 1.95, u1 - 0.18, gw1s, H + 2.1, white)
        for v in (gw0s + 0.6, gw1s - 0.6):                                                   # its legs
            F.box(u1 - 0.4, v - 0.08, H + 0.15, u1 - 0.25, v + 0.08, H + 0.6, mat("#5c5c58", tex="metal"))
        o0, o1 = F.pt(u1, c), F.pt(u1 + 1.0, c)                                        # outward normal
        nx, ny = o1[0] - o0[0], o1[1] - o0[1]
        if nx > 0.5 or ny > 0.5:                                                       # lettering faces the camera
            face = "x" if nx > 0.5 else "y"
            pa, pb = F.pt(u1 - 0.18, gw0s + 0.4), F.pt(u1 - 0.18, gw1s - 0.4)
            if face == "x":
                text("ГАРАЖ", pa[0], min(pa[1], pb[1]), H + 0.95, 0.9, white, face="x", width=abs(pb[1] - pa[1]), depth=0.04)
            else:
                text("ГАРАЖ", max(pa[0], pb[0]), pa[1], H + 0.95, 0.9, white, face="y", width=abs(pb[0] - pa[0]), depth=0.04)

    # open end: gate frame, open steel gate leaves folded back against the walls
    mg = mat(GATE, rough=0.6, metal=0.3, tex="metal")
    gw0, gw1 = (vb + 1.6, vf - 1.6) if rail else (vb + 1.2, vf - 1.2)
    F.box(u1 - 0.5, vb, 0, u1, gw0, H, mw)
    F.box(u1 - 0.5, gw1, 0, u1, vf, H, mw)
    F.box(u1 - 0.5, gw0, H - 1.3, u1, gw1, H, mw)
    F.box(u1, gw0 - 0.25, 0, u1 + 0.3, gw0, H - 1.3, mat("#3c3c3c", tex="flat"))
    F.box(u1, gw1, 0, u1 + 0.3, gw1 + 0.25, H - 1.3, mat("#3c3c3c", tex="flat"))
    leaf = (gw1 - gw0) / 2
    for v in (gw0 - 0.3, gw1 + 0.05):
        F.box(u1 + 0.3, v, 0.1, u1 + 0.3 + leaf * 0.35, v + 0.25, H - 1.5, mg)
    # lamp over the gate, little red star on the gable
    F.box(u1 + 0.05, (gw0 + gw1) / 2 - 0.3, H - 1.2, u1 + 0.5, (gw0 + gw1) / 2 + 0.3, H - 1.0, mat("#f0d088", emit=1.5, tex="flat"))
    if rail:
        F.box(u1, (vb + vf) / 2 - 0.4, H + 0.2, u1 + 0.12, (vb + vf) / 2 + 0.4, H + 1.0, mat("#c02818", tex="flat"))
    # drainpipes and a ladder on the front wall
    for a in (u0 + 0.4, u1 - 0.9):
        F.box(a, vf, 0, a + 0.18, vf + 0.18, H - 0.2, mat("#5c5c58", tex="metal"))
    return H


@kind
def depot(d="SE", part=None, origin=(0, 0), rail=True):
    """part: None (all), 'back' (back side wall only), 'front' (all but the back side wall)."""
    before = set(bpy.data.objects)
    F = Frame(d)
    depot_building(F, rail)
    objs = new_objs(before)
    if part:
        vcut = 2.45 if rail else 1.25
        if F.d in ("SE", "NW"):
            region = (-5, -5, vcut, TILE + 5) if part == "back" else (vcut, -5, TILE + 5, TILE + 5)
        else:
            region = (-5, -5, TILE + 5, vcut) if part == "back" else (-5, vcut, TILE + 5, TILE + 5)
        _clip(objs, *region)
    objs = new_objs(before)
    _shift(objs, -origin[0], -origin[1])


@kind
def depot_ground():
    """Concrete slab yard of the road depot (sprite 2634)."""
    poly(rect_pts((-0.5, -0.5, TILE + 0.5, TILE + 0.5)), 0.0, gmat("#8c8a82", "concrete"), "slab")
    mj = gmat("#6a6862", "flat")
    for i in range(0, 17, 4):
        strip([(i, -0.5), (i, TILE + 0.5)], 0.07, 0.001, 0.002, mj, "joint")
        strip([(-0.5, i), (TILE + 0.5, i)], 0.07, 0.001, 0.002, mj, "joint")
    rnd = random.Random(5)
    for k in range(6):
        x, y = rnd.uniform(1, 13), rnd.uniform(1, 13)
        r = rnd.uniform(0.6, 1.4)
        pts = [(x + r * math.cos(t) * rnd.uniform(0.6, 1.2), y + r * math.sin(t) * rnd.uniform(0.6, 1.2))
               for t in [i * math.pi / 4 for i in range(8)]]
        poly(pts, 0.003 + k * 0.0007, gmat("#5c5a54", "asphalt"), "oil")


# ---------------------------------------------------------------- bus and lorry stops

class StopFrame(Frame):
    """Road stop frame: u from the entrance edge (0) inwards, v across from the A side (0)."""
    MAPS = {"NE": lambda u, v: (u, v), "SW": lambda u, v: (TILE - u, TILE - v),
            "SE": lambda u, v: (v, TILE - u), "NW": lambda u, v: (TILE - v, u)}

    def __init__(self, d):
        self.d, self.f = d, self.MAPS[d]
        self.along = "x" if d in ("NE", "SW") else "y"


MOSAIC = ("#c03828", "#d8a838", "#3868a8", "#e8e0d0", "#4c8848", "#a85c30")


def mosaic(F, u0, u1, v, z0, z1, seed, out=0.05):
    """A Soviet mosaic panel: a sun and stripes of small coloured squares on the wall face v."""
    rnd = random.Random(seed)
    n_u, n_z = int((u1 - u0) / 0.35), int((z1 - z0) / 0.35)
    for i in range(n_u):
        for j in range(n_z):
            uu, zz = u0 + i * (u1 - u0) / n_u, z0 + j * (z1 - z0) / n_z
            cu, cz = (i + 0.5) / n_u, (j + 0.5) / n_z
            r = math.hypot((cu - 0.7) * 2.2, cz - 0.62)
            if r < 0.22:
                c = MOSAIC[1]
            elif r < 0.3:
                c = MOSAIC[0]
            elif cz < 0.35 + 0.15 * math.sin(cu * 7):
                c = MOSAIC[2] if (i + j) % 3 else MOSAIC[4]
            else:
                c = MOSAIC[3] if rnd.random() < 0.8 else MOSAIC[5]
            F.box(uu, v, zz, uu + (u1 - u0) / n_u - 0.03, v + out, zz + (z1 - z0) / n_z - 0.03, mat(c, tex="flat"))


def bus_pavilion(F, u0, u1, v0, v1, seed=0):
    """Concrete bus shelter along u, the open side facing the bay (v towards the road)."""
    mc = mat("#b4b0a6", tex="panel")
    # back wall with the mosaic on its road side, end walls, cantilevered roof slab
    F.box(u0, v0, 0, u1, v0 + 0.35, 2.9, mc)
    mosaic(F, u0 + 0.3, u1 - 0.3, v0 + 0.35, 0.5, 2.6, seed)
    mosaic(F, u0 + 0.3, u1 - 0.3, v0, 0.5, 2.6, seed + 1, out=-0.05)
    F.box(u0, v0, 0, u0 + 0.3, v1 - 0.6, 2.9, mc)
    F.box(u1 - 0.3, v0, 0, u1, v1 - 0.6, 2.9, mc)
    F.box(u0 - 0.3, v0 - 0.2, 2.9, u1 + 0.3, v1 + 0.3, 3.25, mc)
    F.box(u0 - 0.32, v1 + 0.3, 3.0, u1 + 0.32, v1 + 0.34, 3.2, mat(CC, tex="flat"))
    # bench, bin
    F.box(u0 + 0.8, v0 + 0.5, 0.45, u1 - 0.8, v0 + 0.95, 0.55, mat("#6c4c30", tex="wood"))
    for a in (u0 + 1.0, u1 - 1.2):
        F.box(a, v0 + 0.55, 0, a + 0.2, v0 + 0.9, 0.45, mc)
    F.box(u1 + 0.3, v1 - 0.4, 0, u1 + 0.8, v1 + 0.1, 0.8, mat("#4c5c48", tex="metal"))
    # bus stop sign: post with the yellow 'A' plate
    su, sv = u1 + 0.6, v1 + 0.2
    x, y = F.pt(su, sv)
    cyl(x, y, 0, 2.8, 0.07, mat("#7c7c78", tex="metal"), n=6)
    F.box(su - 0.35, sv - 0.05, 2.2, su + 0.35, sv + 0.05, 2.9, mat("#e0c030", tex="flat"))
    F.box(su - 0.12, sv - 0.07, 2.35, su + 0.12, sv + 0.07, 2.75, mat("#202020", tex="flat"))


def railing(F, u0, u1, v, cc=True):
    m = mat(CC if cc else "#5c6c58", rough=0.6, metal=0.3, tex="flat" if cc else "metal")
    F.box(u0, v - 0.05, 0.85, u1, v + 0.05, 0.95, m)
    F.box(u0, v - 0.04, 0.35, u1, v + 0.04, 0.42, m)
    n = max(1, int((u1 - u0) / 1.5))
    for k in range(n + 1):
        a = u0 + k * (u1 - u0) / n
        F.box(a - 0.05, v - 0.05, 0, a + 0.05, v + 0.05, 0.95, mat("#5c5c58", tex="metal"))


def concrete_fence(F, u0, u1, v, h=2.2):
    """Soviet PO-2 concrete fence: panels with the rhombus relief, posts between them."""
    mc = mat("#a8a498", tex="panel")
    n = max(1, round((u1 - u0) / 4.0))
    for k in range(n):
        a, b = u0 + k * (u1 - u0) / n, u0 + (k + 1) * (u1 - u0) / n
        F.box(a, v - 0.08, 0, b, v + 0.08, h, mc)
        # relief: raised diamonds (rendered as small raised squares in a lattice)
        for i in range(int((b - a) / 0.6)):
            for j in range(int((h - 0.4) / 0.6)):
                uu, zz = a + 0.3 + i * 0.6, 0.3 + j * 0.6
                if (i + j) % 2 == 0:
                    F.box(uu, v + 0.08, zz, uu + 0.32, v + 0.13, zz + 0.32, mc)
                    F.box(uu, v - 0.13, zz, uu + 0.32, v - 0.08, zz + 0.32, mc)
        F.box(b - 0.15, v - 0.15, 0, b + 0.15, v + 0.15, h + 0.15, mat("#8c887e", tex="panel"))


def loading_shed(F, u0, u1, v0, v1, seed=0):
    """Small brick goods shed with a loading platform and a roller door, facing the bay."""
    mb = mat("#9c5a48", tex="brick")
    H = 3.6
    F.box(u0, v0, 0, u1, v1 - 1.2, H, mb)
    F.box(u0, v0, H, u1, v1 - 1.2, H + 0.3, mat(ROOF, tex="roof"))
    F.box(u0 - 0.2, v0, H + 0.3, u1 + 0.2, v1 + 0.2, H + 0.5, mat("#9c9a92", tex="panel"))  # canopy over the dock
    F.box(u0 - 0.2, v1 + 0.0, H + 0.3, u1 + 0.2, v1 + 0.2, H + 0.5, mat(CC, tex="flat"))
    F.box(u0, v1 - 1.2, 0, u1, v1, 1.1, mat("#8c887e", tex="panel"))                  # loading platform
    F.box(u0 + 0.8, v1 - 1.25, 1.1, u1 - 0.8, v1 - 1.2, 3.1, mat("#6c7464", rough=0.6, metal=0.3, tex="metal"))
    for k in range(int((u1 - u0 - 1.6) / 0.25)):
        a = u0 + 0.8 + k * 0.25
        F.box(a, v1 - 1.21, 1.1, a + 0.04, v1 - 1.19, 3.1, mat("#4c544c", tex="flat"))
    # crates and a sack trolley on the platform
    rnd = random.Random(seed)
    for k in range(3):
        a = rnd.uniform(u0 + 0.5, u1 - 1.5)
        F.box(a, v1 - 1.0, 1.1, a + 0.9, v1 - 0.2, 1.1 + rnd.uniform(0.5, 0.9), mat("#8c6c44", tex="wood"))


def stop_ground(F, bus=True):
    """Bay: asphalt where vehicles stand, kerbed concrete strips under the buildings."""
    from models.infra import ASPHALT, PAVE, KERB
    rnd = random.Random(7)
    pts = lambda u0, v0, u1, v1: [F.pt(u0, v0), F.pt(u1, v0), F.pt(u1, v1), F.pt(u0, v1)]

    def rect(u0, v0, u1, v1, z, m, name):
        (xa, ya), (xb, yb) = F.pt(u0, v0), F.pt(u1, v1)
        poly(rect_pts((min(xa, xb), min(ya, yb), max(xa, xb), max(ya, yb))), z, m, name)
    rect(-0.5, -0.5, 16.5, 16.5, 0.0, gmat(PAVE, "concrete"), "pave")
    vb = 3.0 if bus else 1.0
    rect(-0.5, 1.0, 13.0, 16.0 - vb, 0.01, gmat(ASPHALT), "bay")
    m = gmat("#c8c8bc" if bus else "#d0b040", "flat")
    for a in (3.0, 8.0):
        (xa, ya), (xb, yb) = F.pt(a, 2.0), F.pt(a + 0.15, 16.0 - vb - 1.0)
        poly(rect_pts((min(xa, xb), min(ya, yb), max(xa, xb), max(ya, yb))), 0.014, m, "line")
    mk = mat(KERB, tex="panel")
    for (u0, v0, u1, v1) in ((-0.5, 0.85, 13.0, 1.15), (-0.5, 16.0 - vb - 0.15, 13.0, 16.0 - vb + 0.15),
                             (12.85, 0.85, 13.15, 16.0 - vb + 0.15)):
        (xa, ya), (xb, yb) = F.pt(u0, v0), F.pt(u1, v1)
        box(min(xa, xb), min(ya, yb), -0.01, max(xa, xb), max(ya, yb), 0.15, mk)


class Sub(Frame):
    """A frame inside a frame: f(a, b) = parent.f(*g(a, b))."""

    def __init__(self, parent, g):
        self.d, self.p = parent.d, parent
        self.f = lambda a, b: parent.f(*g(a, b))
        x0, y0 = self.f(0, 0)
        x1, y1 = self.f(1, 0)
        self.along = "x" if abs(x1 - x0) > abs(y1 - y0) else "y"


@kind
def road_stop(d="NE", bus=True, part="ground", origin=(0, 0), seed=0):
    """part: ground, a (thin side), b (far end building), c (other side)."""
    before = set(bpy.data.objects)
    F = StopFrame(d)
    if part == "ground":
        stop_ground(F, bus)
    elif bus:
        if part == "b":
            bus_pavilion_end(F, seed)
        elif part == "c":
            bus_pavilion(Sub(F, lambda a, b: (a, TILE - b)), 1.5, 11.0, 0.4, 2.6, seed)
        else:
            railing(F, 1.0, 12.5, 0.6)
    else:
        if part == "b":
            shed_end(F, seed)
        else:
            concrete_fence(F, 0.0, 13.0, 15.6 if part == "a" else 0.4)
    objs = new_objs(before)
    _shift(objs, -origin[0], -origin[1])


def bus_pavilion_end(F, seed):
    """Far end (u 13..16): kiosk 'Soyuzpechat' and a lamp."""
    mc = mat("#b4b0a6", tex="panel")
    F.box(13.6, 2.0, 0, 15.8, 6.5, 2.6, mat("#5c7c8c", tex="panel"))
    F.box(13.55, 2.2, 1.0, 13.6, 6.3, 2.1, mat("#6c7c90", rough=0.2, tex="glass"))
    F.box(13.4, 1.8, 2.6, 16.0, 6.7, 2.9, mat("#d8d4c8", tex="flat"))
    F.box(13.35, 1.8, 2.25, 13.45, 6.7, 2.55, mat("#3868a8", tex="flat"))         # sign band
    F.box(13.6, 8.0, 0, 15.8, 15.6, 0.45, mc)                                        # planter
    F.box(13.8, 8.2, 0.45, 15.6, 15.4, 0.6, mat("#4c5c34", tex="roof"))
    for k in range(3):
        x, y = F.pt(14.7, 9.5 + k * 2.2)
        kit.ball(x, y, 1.2, 0.7, mat("#4c6c34", tex="roof"), sz=1.2)
    x, y = F.pt(13.8, 7.2)
    cyl(x, y, 0, 6.0, 0.15, mc, n=8)


def shed_end(F, seed):
    loading_shed(Sub(F, lambda a, b: (TILE - b, a)), 1.0, 15.0, 0.3, 2.9, seed)


# ---------------------------------------------------------------- road works

@kind
def excavation(axis="x"):
    """Road works: a dug-up strip of the road with earth, a sand heap and striped boards."""
    F = Sub(Frame("SW"), (lambda a, b: (a, b)) if axis == "x" else (lambda a, b: (b, a)))
    dirt, sand = gmat("#6c5434", "gravel"), gmat("#b49c6c", "gravel")
    F.box(4.0, 5.0, -0.02, 12.0, 11.0, 0.02, gmat("#3c2c1c", "gravel"))                  # the pit
    F.box(4.5, 5.5, 0.02, 11.5, 6.6, 0.5, dirt)                                         # spoil heaps
    F.box(5.0, 9.6, 0.02, 9.0, 10.6, 0.45, dirt)
    x, y = F.pt(10.0, 9.6)
    kit.ball(x, y, 0.0, 1.1, sand, sz=0.55)
    mr, mw = mat("#c02818", tex="flat"), mat("#e8e8e0", tex="flat")
    for (a0, b0, a1, b1) in ((3.6, 4.5, 12.4, 4.6), (3.6, 11.4, 12.4, 11.5)):
        n = 8
        for k in range(n):
            ua, ub = a0 + (a1 - a0) * k / n, a0 + (a1 - a0) * (k + 1) / n
            F.box(ua, b0 - 0.05, 0.5, ub, b1 + 0.05, 0.8, mr if k % 2 == 0 else mw)
        for ua in (a0, (a0 + a1) / 2, a1):
            F.box(ua - 0.06, b0 - 0.06, 0.0, ua + 0.06, b1 + 0.06, 0.8, mat("#3c3c3c", tex="flat"))
    for (b0, b1) in ((4.5, 11.5),):
        for ua in (3.6, 12.4):
            for k in range(4):
                bb0, bb1 = b0 + (b1 - b0) * k / 4, b0 + (b1 - b0) * (k + 1) / 4
                F.box(ua - 0.05, bb0, 0.5, ua + 0.05, bb1, 0.8, mr if k % 2 == 0 else mw)
    # a warning lamp on a stand
    x, y = F.pt(3.6, 4.5)
    box(x - 0.15, y - 0.15, 0.8, x + 0.15, y + 0.15, 1.1, mat("#ff9020", emit=3.0, tex="flat"))


@kind
def bulldozer():
    """Yellow crawler bulldozer (T-130 style), built driving towards +X, centred on the origin."""
    my = mat("#d09028", rough=0.6, tex="metal")
    mt = mat("#2c2a28", rough=0.8, tex="flat")
    for s in (-1, 1):
        box(-2.0, s * 1.05 - 0.4, 0.0, 1.6, s * 1.05 + 0.4, 0.9, mt)
    box(-1.8, -0.75, 0.5, 1.2, 0.75, 1.5, my)                                           # engine hood
    box(-2.1, -0.85, 0.5, -0.6, 0.85, 2.6, my)                                          # cab
    box(-1.95, -0.86, 1.6, -0.75, 0.86, 2.4, mat("#40404c", rough=0.1, tex="glass"))
    box(-2.15, -0.9, 2.6, -0.55, 0.9, 2.7, my)
    cyl(0.6, 0.35, 1.5, 2.3, 0.08, mt, n=6)                                             # exhaust
    box(1.8, -1.6, 0.0, 2.1, 1.6, 1.1, my)                                              # blade
    for s in (-1, 1):
        rod(1.1, s * 1.0, 0.6, 1.85, s * 1.0, 0.7, 0.07, my)


def build(kind, **kw):
    KINDS[kind](**kw)
