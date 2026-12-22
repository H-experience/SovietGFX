"""Soviet railway station: concrete high platforms, a small Stalin-era vokzal, a concrete
shell train-shed roof with a glazed ridge.

Local frame: u runs along the track (0..16), w across from the rear platform (0) to the front
platform (16); the track lies at w = 8. Axis x: (x, y) = (u, w); axis y: (x, y) = (w, u).
Each sprite is one part of station_land.h's layouts, built in tile coordinates and shifted by
that part's origin (dx, dy, dz).
"""
import math
import random
import bpy
import kit
from kit import box, cyl, mat, text, hip
from models.infra import TILE, LEVEL, gmat, new_objs, KINDS, kind
from models.infra_bld import Frame
from models.town import _shift

CC = "#ff00ff"
PLAT_H = 1.1
REAR, FRONT = (0.0, 5.1), (10.9, 16.0)


class SFrame(Frame):
    def __init__(self, axis):
        self.d = axis
        self.f = (lambda u, w: (u, w)) if axis == "x" else (lambda u, w: (w, u))
        self.along = "x" if axis == "x" else "y"


def platform(F, side, rnd, furniture=True):
    w0, w1 = REAR if side == "rear" else FRONT
    edge = w1 if side == "rear" else w0           # the edge along the track
    mc = mat("#a4a096", tex="panel")
    F.box(0, w0, 0, TILE, w1, PLAT_H, mc)
    # slab joints on top, a white safety line along the edge, darker kerb face
    mj = gmat("#7c7a72", "flat")
    for k in range(1, 8):
        F.box(k * 2.0 - 0.03, w0, PLAT_H, k * 2.0 + 0.03, w1, PLAT_H + 0.004, mj)
    s = 1 if side == "rear" else -1
    F.box(0, edge - s * 0.55, PLAT_H, TILE, edge - s * 0.3, PLAT_H + 0.006, gmat("#e0ddd0", "flat"))
    F.box(0, min(edge, edge - s * 0.25), PLAT_H - 0.15, TILE, max(edge, edge - s * 0.25), PLAT_H + 0.02,
          mat("#8c8a82", tex="panel"))
    if not furniture:
        return
    mid = (w0 + w1) / 2
    # lamp posts, benches, a bin, a station name board
    ml = mat("#7c7c78", tex="panel")
    for u in (3.0, 11.0):
        x, y = F.pt(u, mid)
        cyl(x, y, PLAT_H, PLAT_H + 4.2, 0.12, ml, n=6)
        F.box(u - 0.3, mid - 0.6, PLAT_H + 4.0, u + 0.3, mid + 0.6, PLAT_H + 4.2, ml)
        F.box(u - 0.2, mid - 0.5, PLAT_H + 3.92, u + 0.2, mid + 0.5, PLAT_H + 4.0, mat("#f0d088", emit=1.2, tex="flat"))
    mb = mat("#6c4c30", tex="wood")
    for u in (6.0, 13.5):
        F.box(u - 1.0, mid - 0.25, PLAT_H + 0.42, u + 1.0, mid + 0.25, PLAT_H + 0.5, mb)
        F.box(u - 1.0, mid + (0.2 if side == "rear" else -0.3), PLAT_H + 0.5, u + 1.0, mid + (0.3 if side == "rear" else -0.2), PLAT_H + 0.9, mb)
        for a in (u - 0.8, u + 0.7):
            F.box(a, mid - 0.25, PLAT_H, a + 0.12, mid + 0.25, PLAT_H + 0.42, mat("#5c5c58", tex="metal"))
    F.box(8.6, mid - 0.25, PLAT_H, 9.1, mid + 0.25, PLAT_H + 0.8, mat("#4c5c48", tex="metal"))
    if rnd.random() < 0.6:
        u = rnd.choice((1.2, 15.0))
        for a in (u - 0.9, u + 0.9):
            x, y = F.pt(a, mid)
            cyl(x, y, PLAT_H, PLAT_H + 2.6, 0.06, ml, n=6)
        F.box(u - 1.1, mid - 0.06, PLAT_H + 1.8, u + 1.1, mid + 0.06, PLAT_H + 2.5, mat("#2c4c8c", tex="flat"))
        F.box(u - 0.9, mid - 0.08, PLAT_H + 2.05, u + 0.9, mid + 0.08, PLAT_H + 2.25, mat("#e8e8e0", tex="flat"))


def pillars(F, side):
    w = 0.7 if side == "rear" else 15.3
    mc = mat("#b0aca2", tex="panel")
    for u in (4.0, 12.0):
        F.box(u - 0.3, w - 0.3, PLAT_H, u + 0.3, w + 0.3, ROOF_Z, mc)
        F.box(u - 0.45, w - 0.45, PLAT_H, u + 0.45, w + 0.45, PLAT_H + 0.5, mc)


# The roof parts' box in station_land.h starts 16 units (two height levels, 6.53 m) up and covers exactly the
# tile: every roof and glass pixel must stay inside it. Hanging lower or over the tile edges, the roof
# overlapped trains and roofs of neighbouring tiles that OpenTTD does not order against it, and partial
# redraws (a train entering) painted them in a different order than a full redraw: the roofs flickered.
ROOF_Z = 6.75
EDGE = 0.1


def roof(F, tile="a", glass=False):
    """Shallow concrete barrel vault spanning the tile; the middle strip is glazed (glass sprite)."""
    mc = mat("#a8a49a", tex="panel")
    mg = mat("#7c8894", rough=0.15, tex="glass")
    n = 16
    rise = 1.6
    pts = []
    for i in range(n + 1):
        w = EDGE + (TILE - 2 * EDGE) * i / n
        t = (w - 8.0) / (8.0 - EDGE)
        pts.append((w, ROOF_Z + 0.4 + rise * (1 - t * t)))
    for i in range(n):
        (wa, za), (wb, zb) = pts[i], pts[i + 1]
        middle = 6.0 <= (wa + wb) / 2 <= 10.0
        if glass != middle:
            continue
        m = mg if middle else mc
        th = 0.08 if middle else 0.28
        # a sloped panel between the two profile points, as a thin prism
        verts = []
        for (u, w, z) in ((EDGE, wa, za), (TILE - EDGE, wa, za), (TILE - EDGE, wb, zb), (EDGE, wb, zb)):
            x, y = F.pt(u, w)
            verts.append((x, y, z))
        top = [(x, y, z + th) for x, y, z in verts]
        faces = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
        ob = kit.mesh(verts + top, faces, m, "vault")
        if F.d == "x":
            import bmesh
            bm = bmesh.new()
            bm.from_mesh(ob.data)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
            bm.to_mesh(ob.data)
            bm.free()
        else:
            import bmesh
            bm = bmesh.new()
            bm.from_mesh(ob.data)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
            bm.to_mesh(ob.data)
            bm.free()
    if glass:
        # glazing bars
        for k in range(9):
            u = k * 2.0
            u = min(max(u, EDGE + 0.05), TILE - EDGE - 0.05)
            F.box(u - 0.05, 6.0, ROOF_Z + 1.9, u + 0.05, 10.0, ROOF_Z + 2.1, mat("#3c3c3c", tex="flat"))
        return
    # edge beams on the pillar lines, ribs, company-colour fascia
    F.box(EDGE, 0.3, ROOF_Z, TILE - EDGE, 1.1, ROOF_Z + 0.5, mc)
    F.box(EDGE, 14.9, ROOF_Z, TILE - EDGE, 15.7, ROOF_Z + 0.5, mc)
    F.box(EDGE, EDGE, ROOF_Z + 0.25, TILE - EDGE, EDGE + 0.1, ROOF_Z + 0.55, mat(CC, tex="flat"))
    F.box(EDGE, TILE - EDGE - 0.1, ROOF_Z + 0.25, TILE - EDGE, TILE - EDGE, ROOF_Z + 0.55, mat(CC, tex="flat"))
    ribs = (2.0, 10.0) if tile == "a" else (6.0, 14.0)
    for u in ribs:
        for i in range(n):
            (wa, za), (wb, zb) = pts[i], pts[i + 1]
            F.box(u - 0.18, min(wa, wb), min(za, zb) - 0.35, u + 0.18, max(wa, wb), max(za, zb), mc)


def vokzal(F, axis, rnd):
    """Small Stalin-era station building on the rear platform, facade towards the track."""
    platform(F, "rear", rnd, furniture=False)
    z0 = PLAT_H
    wall = mat("#d4bc80", tex="plaster")
    white = mat("#ece6d6", tex="plaster")
    roofm = mat("#5c6858", tex="roof")
    u0, u1, w0, w1 = 0.6, 15.4, 0.0, 3.6
    H = 4.6
    F.box(u0, w0, z0, u1, w1, z0 + H, wall)
    F.box(u0 - 0.1, w0, z0, u1 + 0.1, w1 + 0.1, z0 + 0.6, mat("#8c847a", tex="panel"))     # plinth
    F.box(u0 - 0.15, w0, z0 + H - 0.45, u1 + 0.15, w1 + 0.25, z0 + H, white)              # cornice
    # tall arched windows between white pilasters
    glass = mat("#4c5464", rough=0.1, tex="glass")
    for k in range(6):
        u = u0 + 1.0 + k * 2.3
        if 6.4 < u < 9.6:
            continue
        F.box(u - 0.55, w1, z0 + 0.9, u + 0.55, w1 + 0.06, z0 + 3.3, glass)
        F.box(u - 0.55, w1, z0 + 3.3, u + 0.55, w1 + 0.06, z0 + 3.6, white)                # arch head
        F.box(u + 0.9, w1, z0 + 0.6, u + 1.25, w1 + 0.12, z0 + H - 0.45, white)            # pilaster
    # central risalit: portico with four columns, pediment, clock, spire with a star
    cu0, cu1 = 6.2, 9.8
    F.box(cu0, w0, z0, cu1, w1 + 0.4, z0 + H + 1.6, wall)
    F.box(cu0 - 0.1, w0, z0 + H + 1.2, cu1 + 0.1, w1 + 0.55, z0 + H + 1.6, white)
    for u in (cu0 + 0.3, cu0 + 1.3, cu1 - 1.5, cu1 - 0.5):
        x, y = F.pt(u + 0.1, w1 + 1.1)
        cyl(x, y, z0, z0 + H + 1.2, 0.2, white, n=10)
    F.box(cu0, w1 + 0.4, z0 + H + 1.0, cu1, w1 + 1.4, z0 + H + 1.35, white)                # entablature
    F.box(7.3, w1 + 0.4, z0, 8.7, w1 + 0.46, z0 + 2.6, mat("#4c3424", tex="wood"))          # door
    # the name on the entablature, the clock above
    if axis == "x":
        text("ВОКЗАЛ", cu1 - 0.3, w1 + 1.42, z0 + H + 1.04, 0.32, mat("#3c3c3c", tex="flat"), face="y", depth=0.04, width=3.0)
    else:
        text("ВОКЗАЛ", w1 + 1.42, cu0 + 0.3, z0 + H + 1.04, 0.32, mat("#3c3c3c", tex="flat"), face="x", depth=0.04, width=3.0)
    cx, cy = F.pt(8.0, w1 + 0.42)
    F.box(7.4, w1 + 0.4, z0 + H + 2.0, 8.6, w1 + 0.5, z0 + H + 3.2, white)
    F.box(7.6, w1 + 0.5, z0 + H + 2.2, 8.4, w1 + 0.54, z0 + H + 3.0, mat("#f0ece0", tex="flat"))
    # hipped roofs
    x0, y0 = F.pt(u0, w0)
    x1, y1 = F.pt(u1, w1)
    hip(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1), z0 + H, 1.3, roofm, over=0.3)
    x0, y0 = F.pt(cu0, w0)
    x1, y1 = F.pt(cu1, w1 + 0.4)
    hip(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1), z0 + H + 1.6, 1.4, roofm, over=0.2)
    # little tower with spire and star
    F.box(7.4, 1.2, z0 + H + 2.6, 8.6, 2.4, z0 + H + 4.4, wall)
    F.box(7.3, 1.1, z0 + H + 4.4, 8.7, 2.5, z0 + H + 4.6, white)
    tx, ty = F.pt(8.0, 1.8)
    kit.cone(tx, ty, z0 + H + 4.6, z0 + H + 7.2, 0.6, mat("#8c9468", rough=0.4, metal=0.5, tex="metal"), n=8)
    F.box(7.85, 1.7, z0 + H + 7.2, 8.15, 1.9, z0 + H + 7.7, mat("#c02818", emit=0.4, tex="flat"))
    platform_edge_only(F)


def platform_edge_only(F):
    """Safety line and lamp in front of the building."""
    mc = mat("#7c7c78", tex="panel")
    x, y = F.pt(12.5, 4.4)
    cyl(x, y, PLAT_H, PLAT_H + 4.0, 0.12, mc, n=6)
    F.box(12.2, 3.8, PLAT_H + 3.8, 12.8, 5.0, PLAT_H + 4.0, mc)


@kind
def station(axis="x", part="plat_rear", origin=(0, 0, 0), seed=0):
    """parts: plat_rear, plat_front, building, pillars_rear, pillars_front, roof_a, roof_b,
    glass_a, glass_b."""
    before = set(bpy.data.objects)
    F = SFrame(axis)
    rnd = random.Random(seed)
    if part == "plat_rear":
        platform(F, "rear", rnd)
    elif part == "plat_front":
        platform(F, "front", rnd)
    elif part == "building":
        vokzal(F, axis, rnd)
    elif part == "pillars_rear":
        platform(F, "rear", rnd, furniture=False)
        pillars(F, "rear")
    elif part == "pillars_front":
        platform(F, "front", rnd, furniture=False)
        pillars(F, "front")
    elif part in ("roof_a", "roof_b"):
        roof(F, part[-1])
    else:
        roof(F, part[-1], glass=True)
    objs = new_objs(before)
    _shift(objs, -origin[0], -origin[1])
    dz = origin[2] * LEVEL / 8.0
    if dz:
        for o in objs:
            for v in o.data.vertices:
                v.co.z -= dz
            o.data.update()


def build(kind, **kw):
    KINDS[kind](**kw)
