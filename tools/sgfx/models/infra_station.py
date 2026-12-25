"""Soviet railway station, designed to be repeated: a station has only four tile types (sprite-map.md, "Stations"), so nothing here is a
unique building. Concrete platforms with an asphalt middle and little furniture; platform canopies on steel columns; a small ticket
pavilion beside the stairs to the underpass.

Which part the game puts where (RailStationTileLayout in station_cmd.cpp, station_land.h):
  bare tile      plat_rear + plat_front                    ends of long stations, first platform of odd ones, single platforms
  building tile  building + plat_front                     once in the middle of the first platform of an odd station. Whoever builds
                                                           platform by platform gets one on every platform, side by side
  roof A         pillars_rear + plat_front + roof_a        platforms 1, 3, 5 ... of an even station (2, 4, 6 ... of an odd one)
  roof B         plat_rear + pillars_front + roof_b        the platforms between
So the front half of B and the rear half of the next A are one island platform: each carries half of its gable canopy, and the
islands between A and B stay open. The track is never roofed: the train stays visible.

Local frame: u runs along the track (0..16), w across from the rear platform (0) to the front
platform (16); the track lies at w = 8. Axis x: (x, y) = (u, w); axis y: (x, y) = (w, u).
Each sprite is one part of station_land.h's layouts, built in tile coordinates and shifted by
that part's origin (dx, dy, dz).
"""
import random
import bmesh
import bpy
import kit
from models import site
from kit import cyl, mat, text
from models.infra import TILE, LEVEL, gmat, new_objs, KINDS, kind
from models.infra_bld import Frame
from models.town import _shift

CC = "#ff00ff"
PLAT_H = 1.1
REAR, FRONT = (0.0, 5.1), (10.9, 16.0)

# The canopy of one half island, mirrored for the other: the ridge at the tile border, the eave short of the platform edge. On
# screen something z metres up covers what lies 1.22 z further back on the ground, so a low, short eave leaves the train's
# windows free. Everything stays inside the tile (0..16): OpenTTD doesn't sort overhanging parts against the neighbours.
EAVE, EAVE_Z, RIDGE_Z = 4.35, 3.7, 5.3
COL_W = 1.75                  # the column row, metres from the ridge
COLS = (4.0, 12.0)


class SFrame(Frame):
    def __init__(self, axis):
        self.d = axis
        self.f = (lambda u, w: (u, w)) if axis == "x" else (lambda u, w: (w, u))
        self.along = "x" if axis == "x" else "y"


class Side:
    """One half island: d = metres from the tile border (the island's middle) towards the track, on either side of the tile."""

    def __init__(self, F, side):
        self.F, self.rear = F, side == "rear"
        self.w = (lambda d: d) if self.rear else (lambda d: TILE - d)
        self.s = 1 if self.rear else -1

    def box(self, u0, d0, z0, u1, d1, z1, m):
        a, b = sorted((self.w(d0), self.w(d1)))
        return self.F.box(min(u0, u1), a, z0, max(u0, u1), b, z1, m)

    def cyl(self, u, d, z0, z1, r, m, n=8, r1=None):
        x, y = self.F.pt(u, self.w(d))
        return cyl(x, y, z0, z1, r, m, n=n, r1=r1)

    def solid(self, lo, hi, m, name="solid"):
        """A solid between two (u, d, z) polygons with the same number of corners."""
        n = len(lo)
        verts = [(*self.F.pt(u, self.w(d)), z) for u, d, z in list(lo) + list(hi)]
        faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        ob = kit.mesh(verts, faces, m, name)
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(ob.data)
        bm.free()
        return ob

    def prism(self, u0, u1, prof, m):
        """The (d, z) polygon prof, drawn out along the track from u0 to u1."""
        return self.solid([(u0, d, z) for d, z in prof], [(u1, d, z) for d, z in prof], m, "prism")

    def bar(self, a, b, t, m):
        """A thin square bar between two (u, d, z) points."""
        pa, pb = (self.F.pt(p[0], self.w(p[1])) for p in (a, b))
        return kit.rod(*pa, a[2], *pb, b[2], t, m)


def platform(F, side, well=None):
    """The bare platform: concrete edge slabs with the white line, an asphalt middle that runs on over the whole island.
    well = (u0, u1, d0, d1): an opening for stairs."""
    S, z = Side(F, side), PLAT_H
    W = REAR[1]
    mc, ma = mat("#a4a096", tex="panel"), mat("#7a776e", tex="panel")
    parts = [(0.0, 0.0, TILE, 3.6)]
    if well:
        a, b, c, d = well
        parts = [(0.0, 0.0, a, 3.6), (b, 0.0, TILE, 3.6), (a, 0.0, b, c), (a, d, b, 3.6)]
    for u0, d0, u1, d1 in parts:
        if u1 - u0 > 0.01 and d1 - d0 > 0.01:
            S.box(u0, d0, 0, u1, d1, z, ma)
    S.box(0, 3.6, 0, TILE, W - 0.02, z, mc)
    mj = gmat("#84817a", "flat")
    for k in range(1, 8):                                          # joints of the edge slabs
        S.box(k * 2.0 - 0.03, 3.6, z, k * 2.0 + 0.03, W - 0.25, z + 0.004, mj)
    S.box(0, W - 0.62, z, TILE, W - 0.34, z + 0.006, gmat("#e0ddd0", "flat"))
    S.box(0, W - 0.25, z - 0.18, TILE, W, z + 0.02, mat("#8c8a82", tex="panel"))
    return S


def lamp(S, u, d=0.9, arms=(-1, 1), h=4.6):
    """A concrete lamp post with steel arms across the platform."""
    z, mp, ms = PLAT_H, mat("#5d625e", tex="panel"), mat("#4a4e4c", rough=0.6, metal=0.4, tex="metal")
    S.cyl(u, d, z, z + 0.35, 0.24, mp, n=8)
    S.cyl(u, d, z, z + h, 0.16, mp, n=8, r1=0.12)
    for s in arms:
        S.bar((u, d, z + h - 0.35), (u, d + s * 0.55, z + h), 0.05, ms)
        S.box(u - 0.2, d + s * 0.4, z + h - 0.03, u + 0.2, d + s * 0.88, z + h + 0.13, ms)
        S.box(u - 0.12, d + s * 0.46, z + h - 0.08, u + 0.12, d + s * 0.8, z + h - 0.03, mat("#f0dca8", emit=0.8, tex="flat"))


def bench(S, u, d, back=-1, length=2.2):
    """A slatted wooden bench on cast legs; back: on which side the backrest is (-1 = away from the track)."""
    z, mb, ml = PLAT_H, mat("#7a5838", tex="wood"), mat("#4c504e", rough=0.6, metal=0.4, tex="metal")
    a, b = u - length / 2, u + length / 2
    for k in range(3):
        S.box(a, d - 0.27 + k * 0.19, z + 0.42, b, d - 0.27 + k * 0.19 + 0.15, z + 0.48, mb)
    for k in range(2):
        S.box(a, d + back * 0.3, z + 0.6 + k * 0.2, b, d + back * 0.36, z + 0.75 + k * 0.2, mb)
    for c in (a + 0.2, b - 0.2):
        S.box(c - 0.05, d - 0.26, z, c + 0.05, d + 0.26, z + 0.42, ml)
        S.box(c - 0.05, d + back * 0.24, z + 0.42, c + 0.05, d + back * 0.32, z + 0.95, ml)


def litter_bin(S, u, d):
    """The concrete urn with a tin insert."""
    S.cyl(u, d, PLAT_H, PLAT_H + 0.6, 0.17, mat("#9a978f", tex="panel"), n=8, r1=0.27)
    S.cyl(u, d, PLAT_H + 0.6, PLAT_H + 0.61, 0.2, mat("#30322f", tex="flat"), n=8)


# ---------------------------------------------------------------- the canopy

IRON, IRON_D = "#4e5a54", "#414b46"          # painted steel
# Sheet iron in red lead, the usual paint of Soviet railway roofs. Tried in green and slate grey too: at 1x those disappear
# against the platforms and the trains. Hardly any difference between the sheets, or it reads as brickwork at 1x.
TONES, SEAM = ("#8c4632", "#894431", "#8f4934"), "#6c3526"


def eave_z(d):
    return RIDGE_Z + (EAVE_Z - RIDGE_Z) * d / EAVE


def sheet(S, u0, u1, d0, d1, m, lift=0.0, th=0.08):
    """A piece of roof between d0 and d1, following the slope."""
    return S.prism(u0, u1, [(d0, eave_z(d0) + lift), (d1, eave_z(d1) + lift), (d1, eave_z(d1) + lift + th), (d0, eave_z(d0) + lift + th)], m)


LIGHT = (0.45, 1.45)          # the strip of wired glass along the ridge


def canopy(F, tile, glass=False):
    """Half a gable canopy: long standing-seam sheets on rafters, a strip of wired glass along the ridge, the company colour on the
    board under the eave. Nothing in it stands out: any single pane or patch would come back every 16 metres.
    glass=True: the sprite OpenTTD lays over the roof as a transparent darkening. We need none, but it has to exist: one dot on the ridge."""
    S = Side(F, "rear" if tile == "a" else "front")
    if glass:
        sheet(S, 0, 0.1, 0.0, 0.1, mat("#7c8894", rough=0.15, tex="flat"), lift=0.19, th=0.01)
        return
    rnd = random.Random(7 if tile == "a" else 23)
    ms, md = mat(IRON, rough=0.6, metal=0.3, tex="metal"), mat(IRON_D, rough=0.6, metal=0.3, tex="metal")
    for k in range(0, 16, 2):
        sheet(S, k, k + 2, LIGHT[1], EAVE, mat(rnd.choice(TONES), rough=0.8, metal=0.1, tex="metal"), lift=0.003 * (k % 4 // 2))
        for u in (k, k + 1):
            if u:
                sheet(S, u - 0.045, u + 0.045, LIGHT[1], EAVE, mat(SEAM, tex="flat"), lift=0.08, th=0.07)
    sheet(S, 0, TILE, 0.0, LIGHT[0], mat(TONES[0], rough=0.8, metal=0.1, tex="metal"))
    # the glass: panes of two shades under one curb, a bar every metre
    for u in range(16):
        sheet(S, u, u + 1, *LIGHT, mat(rnd.choice(("#93a3a6", "#8d9da1", "#97a6a8")), rough=0.4, tex="flat"), lift=0.04, th=0.05)
        sheet(S, u - 0.04 if u else 0, u + 0.04, *LIGHT, md, lift=0.06, th=0.07)
    for d in LIGHT:
        sheet(S, 0, TILE, d - 0.05, d + 0.05, md, lift=0.05, th=0.12)
    # ridge cap, eave gutter, the end boards; the company colour only on the board that faces the viewer (of the other one its end
    # would show as a stray dot)
    cc = mat(CC, tex="flat")
    sheet(S, 0, TILE, 0.0, 0.25, mat(SEAM, tex="metal"), lift=0.09, th=0.08)
    S.box(0, EAVE - 0.1, EAVE_Z - 0.05, TILE, EAVE + 0.08, EAVE_Z + 0.12, ms)
    S.box(0, EAVE - 0.08, EAVE_Z - 0.36, TILE, EAVE + 0.02, EAVE_Z - 0.05, cc if S.rear else ms)
    S.box(0, 0.0, RIDGE_Z - 0.34, TILE, 0.1, RIDGE_Z + 0.02, ms if S.rear else cc)
    for u0, u1 in ((0.0, 0.1), (TILE - 0.1, TILE)):
        sheet(S, u0, u1, 0.0, EAVE, ms, lift=-0.26, th=0.36)


def columns(F, side):
    """The platform under a canopy: riveted steel columns with brackets, rafters and a longitudinal beam, benches round the columns."""
    S = platform(F, side)
    z, ms, md = PLAT_H, mat(IRON, rough=0.6, metal=0.3, tex="metal"), mat(IRON_D, rough=0.6, metal=0.3, tex="metal")
    top = eave_z(COL_W)
    for u in COLS:
        S.box(u - 0.3, COL_W - 0.3, z, u + 0.3, COL_W + 0.3, z + 0.3, mat("#9a978f", tex="panel"))
        S.box(u - 0.15, COL_W - 0.15, z + 0.3, u + 0.15, COL_W + 0.15, top - 0.3, ms)
        S.box(u - 0.2, COL_W - 0.2, top - 0.75, u + 0.2, COL_W + 0.2, top - 0.6, md)
        S.bar((u, COL_W, top - 0.9), (u, EAVE - 0.6, eave_z(EAVE - 0.6) - 0.3), 0.07, md)       # brackets
        S.bar((u, COL_W, top - 0.9), (u, 0.4, eave_z(0.4) - 0.3), 0.07, md)
        sheet(S, u - 0.08, u + 0.08, 0.05, EAVE - 0.1, ms, lift=-0.3, th=0.26)
    S.box(0, COL_W - 0.09, top - 0.42, TILE, COL_W + 0.09, top - 0.2, ms)
    if side == "rear":
        bench(S, 7.2, 1.9)
        litter_bin(S, 9.2, 1.9)
    else:
        bench(S, 14.6, 2.0)
        # timetable board on two legs
        for u in (7.0, 8.8):
            S.cyl(u, 2.0, z, z + 2.1, 0.05, md, n=6)
        S.box(6.95, 1.95, z + 0.8, 8.85, 2.05, z + 2.0, mat("#a8a598", tex="flat"))
        S.box(6.95, 1.93, z + 1.8, 8.85, 2.07, z + 2.1, mat("#3c5a80", tex="flat"))


# ---------------------------------------------------------------- the building tile

def stairs(S, u0, u1, d0, d1, m_wall, m_cap, h=0.95):
    """Stairs to the underpass, going down towards the viewer, with a parapet on three sides."""
    z, dark = PLAT_H, mat("#4a4844", tex="panel")
    n = 12
    L = (u1 - u0) / n
    for i in range(n):
        S.box(u0 + i * L, d0, z - 0.17 * (i + 1) - 0.3, u0 + (i + 1) * L, d1, z - 0.17 * (i + 1), mat("#a09d94" if i < 7 else "#7c7972", tex="panel"))
    S.box(u0, d0 - 0.02, z - 3, u1, d0, z, dark)
    S.box(u0, d1, z - 3, u1, d1 + 0.02, z, dark)
    for a, b, c, d in ((u0, u1 + 0.22, d0 - 0.22, d0), (u0, u1 + 0.22, d1, d1 + 0.22), (u1, u1 + 0.22, d0, d1)):
        S.box(a, c, z, b, d, z + h, m_wall)
        S.box(a - 0.04, c - 0.04, z + h, b + 0.04, d + 0.04, z + h + 0.1, m_cap)
    mr = mat(IRON_D, rough=0.6, metal=0.3, tex="metal")
    mid = (d0 + d1) / 2                                            # the handrail in the middle
    S.bar((u0 + 0.1, mid, z + 0.95), (u0 + 7 * L, mid, z - 0.25), 0.04, mr)
    S.cyl(u0 + 0.1, mid, z, z + 0.95, 0.04, mr, n=6)


WELL = (9.9, 14.6, 1.0, 3.0)          # u0, u1, d0, d1


def underpass(S, axis, well, m_wall, m_cap):
    """The stairs and beside them the sign ПЕРЕХОД (passage) under a band in the company colour."""
    stairs(S, *well, m_wall, m_cap)
    z, a, b, w = PLAT_H, well[0] + 0.5, well[1] - 0.5, well[2] - 0.11
    for u in (a + 0.15, b - 0.15):
        S.box(u - 0.06, w - 0.06, z + 0.9, u + 0.06, w + 0.04, z + 2.95, mat(IRON_D, tex="metal"))
    S.box(a, w - 0.05, z + 2.0, b, w + 0.08, z + 2.6, mat("#e4e1d6", tex="flat"))
    S.box(a, w - 0.06, z + 2.6, b, w + 0.1, z + 3.0, mat(CC, tex="flat"))
    m = mat("#2c3440", tex="flat")
    if axis == "x":
        text("ПЕРЕХОД", b - 0.2, w + 0.09, z + 2.09, 0.42, m, face="y", depth=0.02, width=b - a - 0.4)
    else:
        text("ПЕРЕХОД", w + 0.09, a + 0.2, z + 2.09, 0.42, m, face="x", depth=0.02, width=b - a - 0.4)


def pavilion(F, axis):
    """A small ticket and waiting pavilion of the local lines, and beside it the stairs to the underpass. It stands in the middle of
    every platform that is built alone, so it must look right next to its own copies: low, plain, one more hut on the platform."""
    S = platform(F, "rear", well=WELL)
    z = PLAT_H
    wall, white = mat("#c9b27c", tex="plaster"), mat("#e4dfd0", tex="plaster")
    plinth, glass = mat("#8c847a", tex="panel"), mat("#465260", rough=0.1, tex="glass")
    wood = mat("#5c4a36", tex="wood")
    u0, u1, d0, d1, H = 1.0, 8.4, 0.45, 3.3, 2.75
    S.box(u0, d0, z, u1, d1, z + H, wall)
    S.box(u0 - 0.06, d0 - 0.06, z, u1 + 0.06, d1 + 0.06, z + 0.4, plinth)
    S.box(u0 - 0.1, d0 - 0.1, z + H - 0.28, u1 + 0.1, d1 + 0.1, z + H, white)
    for u in (u0, u1 - 0.32):                                      # corner strips
        S.box(u - 0.04, d1, z + 0.4, u + 0.36, d1 + 0.05, z + H - 0.28, white)
    S.box(u1, d1 - 0.32, z + 0.4, u1 + 0.05, d1 + 0.04, z + H - 0.28, white)
    S.box(u1, d0, z + 0.4, u1 + 0.05, d0 + 0.32, z + H - 0.28, white)
    # front: a window, the door, the ticket window with its shelf, a window
    for a, b, lo, hi in ((1.75, 2.85, 0.95, 2.15), (5.3, 6.1, 1.05, 2.05), (6.55, 7.65, 0.95, 2.15)):
        S.box(a - 0.1, d1, z + lo - 0.1, b + 0.1, d1 + 0.05, z + hi + 0.12, white)
        S.box(a, d1 + 0.05, z + lo, b, d1 + 0.07, z + hi, glass)
        S.box((a + b) / 2 - 0.03, d1 + 0.07, z + lo, (a + b) / 2 + 0.03, d1 + 0.09, z + hi, white)
    S.box(5.2, d1, z + 0.88, 6.2, d1 + 0.32, z + 0.95, wood)
    S.box(3.4, d1, z, 4.6, d1 + 0.05, z + 2.25, white)
    S.box(3.52, d1 + 0.05, z, 4.48, d1 + 0.08, z + 2.12, wood)
    S.box(3.65, d1 + 0.08, z + 1.2, 4.35, d1 + 0.1, z + 1.95, glass)
    # the gable end: a window
    S.box(u1, 1.35, z + 0.85, u1 + 0.05, 2.45, z + 2.27, white)
    S.box(u1 + 0.05, 1.45, z + 0.95, u1 + 0.07, 2.35, z + 2.15, glass)
    # hipped iron roof like the canopies, 
    e0, e1, f0, f1, zr = u0 - 0.5, u1 + 0.5, 0.0, d1 + 0.55, z + H
    S.box(e0 + 0.12, f0 + 0.05, zr, e1 - 0.12, f1 - 0.12, zr + 0.14, white)
    mid, top, r0, r1 = (f0 + f1) / 2, zr + 1.05, e0 + 1.9, e1 - 1.9
    mr = [mat(c, rough=0.8, metal=0.1, tex="metal") for c in TONES]
    zb = zr + 0.14
    base = [(e0, f0, zb), (e1, f0, zb), (e1, f1, zb), (e0, f1, zb)]
    S.solid(base, [(p[0], p[1], zb + 0.08) for p in base], mr[1], "eave")
    S.solid([(p[0], p[1], zb + 0.08) for p in base], [(r0, mid - 0.02, top), (r1, mid - 0.02, top), (r1, mid + 0.02, top), (r0, mid + 0.02, top)], mr[0], "hip")
    ms = mat(SEAM, tex="flat")
    k = r0
    while k <= r1 + 0.01:                                           # standing seams on the front slope, the ridge
        S.bar((k, mid, top + 0.02), (k, f1, zb + 0.1), 0.045, ms)
        k += (r1 - r0) / 5
    for a, b in ((e1, r1), (e0, r0)):
        S.bar((b, mid, top + 0.03), (a, f1, zb + 0.1), 0.06, ms)
        S.bar((b, mid, top + 0.03), (a, f0, zb + 0.1), 0.06, ms)
    S.bar((r0, mid, top + 0.03), (r1, mid, top + 0.03), 0.07, ms)
    # the board over the ticket window
    w = d1 + 0.12
    F.box(4.9, w - 0.02, z + 2.18, 6.5, w + 0.04, z + 2.46, mat("#3c5a80", tex="flat"))
    underpass(S, axis, WELL, wall, white)


# ---------------------------------------------------------------- parts

@kind
def station(axis="x", part="plat_rear", origin=(0, 0, 0), seed=0):
    """parts: plat_rear, plat_front, building, pillars_rear, pillars_front, roof_a, roof_b,
    glass_a, glass_b."""
    before = set(bpy.data.objects)
    F = SFrame(axis)
    if part == "plat_rear":
        S = platform(F, "rear")
        lamp(S, 4.0)
    elif part == "plat_front":
        S = platform(F, "front")
        bench(S, 9.5, 1.5)
        litter_bin(S, 11.4, 1.5)
    elif part == "building":
        pavilion(F, axis)
    elif part in ("pillars_rear", "pillars_front"):
        columns(F, part.split("_")[1])
    else:
        canopy(F, part[-1], glass=part.startswith("glass"))
    place(new_objs(before), origin)


def place(objs, origin):
    """Move the part to its origin in station_land.h."""
    _shift(objs, -origin[0], -origin[1])
    dz = origin[2] * LEVEL / 8.0
    if dz:
        for o in objs:
            for v in o.data.vertices:
                v.co.z -= dz
            o.data.update()


@site.apart
def build(kind, **kw):
    KINDS[kind](**kw)
