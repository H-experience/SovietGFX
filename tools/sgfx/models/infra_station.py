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
from models import site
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


GUT = 0.85                    # the vault springs from behind a gutter this wide on both eaves
# The glazing covers the slope on the viewer's side. We look down at 39 degrees: a train on the track (w 6.5-9.5, up to
# 4.5 m) shows through the roof at w 10-16, never through the ridge above it, where the glass used to be.
SKY0, SKY1 = 8.3, 15.1
STEEL_R, STEEL_D = "#666c70", "#50565a"


def vault_z(w):
    """Height of the roof skin at w: a shallow arch between the gutters."""
    t = (w - 8.0) / (8.0 - GUT)
    return ROOF_Z + 0.5 + 1.6 * (1 - t * t)


def skin(F, u0, u1, w0, w1, m, lift=0.0, th=0.1, step=1.0):
    """A strip of the vault between u0..u1 and w0..w1, th thick, its top lift + th over the skin line."""
    import bmesh
    n = max(1, math.ceil((w1 - w0) / step - 1e-6))
    ws = [w0 + (w1 - w0) * i / n for i in range(n + 1)]
    verts, faces = [], []
    for w in ws:
        z = vault_z(w) + lift
        for u, zz in ((u0, z), (u1, z), (u1, z + th), (u0, z + th)):
            verts.append((*F.pt(u, w), zz))
    for i in range(n):
        for k in range(4):
            a, c = i * 4 + k, i * 4 + (k + 1) % 4
            faces.append((a, c, c + 4, a + 4))
    faces += [(3, 2, 1, 0), tuple(n * 4 + k for k in range(4))]
    ob = kit.mesh(verts, faces, m, "skin")
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(ob.data)
    bm.free()
    return ob


# What fills each pane (2 m wide, three rows down the slope): "." clear (only the glass sprite: OpenTTD darkens what
# lies under it, in 8bpp too), "s" with a little sky in it, "d" dusty, "t" a sheet of tin. Players must see whether a
# train stands under the roof, so nearly all of them are clear, and s and d are mostly transparent (32bpp only).
PANES = {"a": ("..s.....", "........", "......d."),
         "b": (".....t..", ".s......", "........")}
PANE = {"s": ("#a8bccc", 0.16), "d": ("#8a8878", 0.18)}


def pane_mat(c):
    if c == "t":
        return mat("#868a87", rough=0.7, metal=0.2, tex="metal")
    col, alpha = PANE[c]
    name = "pane_" + c
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out, mix = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeMixShader")
        a, b = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeEmission")
        b.inputs["Color"].default_value = (*kit.hexrgb(col), 1.0)
        mix.inputs[0].default_value = alpha
        nt.links.new(a.outputs[0], mix.inputs[1])
        nt.links.new(b.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return m


def roof(F, tile="a", glass=False):
    """A steel train-shed roof over one track: a shallow vault of standing-seam sheets on steel ribs every 4 m,
    a glazed front slope, gutters on both eaves with the company-colour fascia outside them.
    glass=True: only the clear panes (the glass sprite); everything else is in the roof sprite."""
    rnd = random.Random(7 if tile == "a" else 23)
    rows = PANES[tile]
    pw = (SKY1 - SKY0 - 0.35) / len(rows)
    a0, a1 = EDGE, TILE - EDGE
    pane = lambda k, r: (max(2 * k + 0.05, a0), min(2 * k + 1.95, a1), SKY0 + 0.25 + r * pw + 0.04, SKY0 + 0.25 + (r + 1) * pw - 0.04)
    if glass:
        mg = mat("#7c8894", rough=0.15, tex="flat")
        for r, row in enumerate(rows):
            for k, c in enumerate(row):
                if c == ".":
                    # (reaches under the glazing bars' edges, so no bright gap shows between glass and bar)
                    u0, u1, w0, w1 = pane(k, r)
                    skin(F, max(u0 - 0.02, a0), min(u1 + 0.02, a1), w0 - 0.02, w1 + 0.02, mg, lift=0.2, th=0.04)
        return
    ms = mat(STEEL_R, rough=0.6, metal=0.4, tex="metal")
    md = mat(STEEL_D, rough=0.6, metal=0.4, tex="metal")
    # the sheets: 1 m wide, three lengths up each slope, each with its own weathering
    tones = ["#929692"] * 6 + ["#8a8e8b"] * 4 + ["#9b9f9b"] * 3 + ["#88827b", "#8a786a"]
    for w0, w1, rows_ in ((GUT, SKY0, 3),):                       # (the front slope is all glass, down to the gutter)
        L = (w1 - w0) / rows_
        for k in range(16):
            u0, u1 = max(k + 0.0, a0), min(k + 1.0, a1)
            for j in range(rows_):
                upper = rows_ == 3 and j == 2                     # next to the glazing: engine soot
                c = rnd.choice(tones) if not upper else rnd.choice(("#7f827e", "#7a7c78", "#858782"))
                skin(F, u0, u1, w0 + j * L, w0 + (j + 1) * L, mat(c, rough=0.75, metal=0.15, tex="metal"),
                     lift=0.004 * ((k + j) % 2))
            if k:                                                 # standing seam
                skin(F, k - 0.04, k + 0.04, w0, w1, mat("#7a7e7b", rough=0.7, metal=0.2, tex="flat"), lift=0.1, th=0.09,
                     step=1.7)
    # one replaced sheet, still bright, and a rust run below a leaking lap
    q = 3 if tile == "a" else 11
    skin(F, q + 0.06, q + 0.94, 2.4, 4.2, mat("#a0a4a2", rough=0.5, metal=0.3, tex="metal"), lift=0.1, th=0.03)
    q = 9 if tile == "a" else 5
    skin(F, q + 0.25, q + 0.7, 1.0, 3.6, mat("#7c5c48", rough=0.9, tex="roof"), lift=0.1, th=0.02)
    # steel ribs every 4 m from gutter to gutter, over the glazing too (half a rib on each tile border)
    for u in (0.0, 4.0, 8.0, 12.0, 16.0):
        skin(F, max(u - 0.14, a0), min(u + 0.14, a1), GUT - 0.1, TILE - GUT + 0.1, ms, lift=0.06, th=0.26)
    # the glazed strip: curbs, glazing bars every 2 m, purlins between the rows
    for w in (SKY0, SKY1):
        skin(F, a0, a1, w - 0.14, w + 0.25 if w == SKY0 else w + 0.14, md, lift=0.0, th=0.38) if w == SKY0 else \
            skin(F, a0, a1, w - 0.1, w + 0.06, md, lift=0.0, th=0.3)
    for k in range(2, 16, 2):
        skin(F, k - 0.05, k + 0.05, SKY0 + 0.25, SKY1 - 0.1, md, lift=0.18, th=0.12)
    for r in range(1, len(rows)):
        w = SKY0 + 0.25 + r * pw
        skin(F, a0, a1, w - 0.05, w + 0.05, md, lift=0.18, th=0.12)
    for r, row in enumerate(rows):
        for k, c in enumerate(row):
            if c != ".":
                u0, u1, w0, w1 = pane(k, r)
                skin(F, u0, u1, w0, w1, pane_mat(c), lift=0.2, th=0.05)
    # a plank walkway for the glaziers along the ridge
    for k in range(4):
        skin(F, k * 4 + 0.25, k * 4 + 3.75, SKY0 - 0.95, SKY0 - 0.45, mat("#6e6250", tex="wood"), lift=0.22, th=0.06)
    # gutters: an open trough with lips behind the fascia, a rain hopper where the pillar's downpipe starts
    mg = mat("#767a78", rough=0.6, metal=0.3, tex="metal")
    for g0, g1 in ((EDGE + 0.1, GUT), (TILE - GUT, TILE - EDGE - 0.1)):
        F.box(a0, g0, ROOF_Z, a1, g1, ROOF_Z + 0.3, mat("#30322f", tex="flat"))
        F.box(a0, g0, ROOF_Z + 0.3, a1, g0 + 0.09, ROOF_Z + 0.56, mg)
        F.box(a0, g1 - 0.09, ROOF_Z + 0.3, a1, g1, ROOF_Z + 0.56, mg)
        for u in (4.0, 12.0):
            F.box(u - 0.35, g0 + 0.12, ROOF_Z + 0.3, u + 0.35, g1 - 0.12, ROOF_Z + 0.4, mat("#4c4238", tex="flat"))
    # company-colour fascia, exactly where it always was
    F.box(a0, EDGE, ROOF_Z + 0.25, a1, EDGE + 0.1, ROOF_Z + 0.55, mat(CC, tex="flat"))
    F.box(a0, TILE - EDGE - 0.1, ROOF_Z + 0.25, a1, TILE - EDGE, ROOF_Z + 0.55, mat(CC, tex="flat"))
    # a drip flashing over the fascia's top edge: only its face shows, a thin line as before
    F.box(a0, EDGE, ROOF_Z + 0.55, a1, EDGE + 0.12, ROOF_Z + 0.62, mg)
    F.box(a0, TILE - EDGE - 0.12, ROOF_Z + 0.55, a1, TILE - EDGE, ROOF_Z + 0.62, mg)
    if tile == "b":                                               # smoke ventilators on the rear slope
        for u in (6.0, 10.0):
            x, y = F.pt(u, 4.2)
            z = vault_z(4.2)
            cyl(x, y, z, z + 0.75, 0.24, mg, n=10)
            cyl(x, y, z + 0.75, z + 0.95, 0.4, ms, n=10, r1=0.12)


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


@site.apart
def build(kind, **kw):
    KINDS[kind](**kw)
