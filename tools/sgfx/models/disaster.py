"""Disaster vehicles 3905-3923 (disaster_vehicle.cpp): our own Soviet versions of OpenGFX's zeppelin, fighters,
gunship, submarines and flying saucers. Built driving towards +X, centred on the origin; the jobs turn them
(jobs_small.py: dir, scale), since the game shows each one in its single flight direction (submarines: four).

  airship        3905     semi-rigid airship СССР-В6 "Осоавиахим" (1934): silver hull, keel, gondola, engine pods
  airship_down   3906     the same, going down nose first
  airship_wreck  3907     burnt-out frame on the ground, hangs on its tail fins
  saucer_small   3908/09  small saucer, rim lights on / off (the game blinks between the two)
  sub_small      3910-13  Project 613 submarine: sail and casing awash
  sub_large      3914-17  Project 667 missile submarine: big sail with hydroplanes, missile deck
  fighter        3918/19  Su-24 bomber; 3919 fires its rockets
  saucer_large   3920     large saucer with green panels and a red core
  interceptor    3921     MiG-25 (it hunts the large saucer)
  gunship        3922/23  Mi-24, 3923 fires; the rotor is the game's own sprite 3902-3904, 5 px above
"""
import math
import random

import bpy
from mathutils import Matrix

import kit
from kit import mat, box, cyl, limb, ball
from models import site
from models.planes import body_of_revolution, wing, dark
from models.vparts import prism, acyl

RED = "#c81e18"
KINDS = {}


def kind(f):
    KINDS[f.__name__] = f
    return f


def _paint(c, k=0.45, metal=0.1):
    return mat(c, k, metal, emit=0.001, tex="flat")


def star(cx, cy, cz, r, face, m=None, off=0.0):
    """A red star: face "y+"/"y-" upright on a side at y = cy, "z" lying on top."""
    pts = []
    for k in range(10):
        a = math.pi / 2 + math.pi * k / 5
        rr = r if k % 2 == 0 else r * 0.42
        pts.append((rr * math.cos(a), rr * math.sin(a)))
    if face == "z":
        v = [(cx + v_, cy + u, cz) for u, v_ in pts]
    else:
        v = [(cx + u, cy, cz + w) for u, w in pts]
    v.append((cx, cy, cz))
    f = [(k, (k + 1) % 10, 10) for k in range(10)]
    if face == "y+" or face == "z":
        f = [tuple(reversed(q)) for q in f]
    return kit.mesh(v, f, m or _paint(RED), "star")


# ---------------------------------------------------------------- airship

HULL = [(0.0, 0.25), (0.05, 1.3), (0.14, 2.5), (0.27, 3.55), (0.42, 4.2), (0.58, 4.45), (0.74, 4.2), (0.86, 3.4),
        (0.94, 2.3), (0.985, 1.1), (1.0, 0.25)]
AL = 34.0


def _hull_r(x):
    t = min(1.0, max(0.0, x / AL + 0.5))
    for (t0, r0), (t1, r1) in zip(HULL, HULL[1:]):
        if t <= t1:
            return r0 + (r1 - r0) * (t - t0) / (t1 - t0)
    return HULL[-1][1]


def _airship():
    silver, seam = mat("#a9aeb0", 0.35, 0.35, tex="metal"), mat("#7f8588", 0.5, 0.3, tex="flat")
    grey, glass = mat("#6d7376", 0.5, 0.3, tex="metal"), mat("#28343c", 0.15, tex="flat")
    fine = [(k / 40.0, _hull_r((k / 40.0 - 0.5) * AL)) for k in range(41)]
    body_of_revolution(-AL / 2, AL / 2, fine, 0.0, silver, n=32, name="envelope")
    for k in range(1, 9):                                  # frames under the cover
        x = -AL / 2 + AL * k / 9
        r = _hull_r(x) + 0.03
        body_of_revolution(x - 0.07, x + 0.07, [(0, r), (1, r)], 0.0, seam, n=32, name="frame")
    # keel with the gondola under the bow, four engine pods on struts
    prism("y", [(-12.5, -3.2), (12.0, -3.4), (12.0, -4.5), (9.0, -4.9), (-9.0, -4.9), (-12.5, -4.2)], -0.35, 0.35, grey, "keel")
    box(5.0, -0.95, -6.3, 11.0, 0.95, -4.6, silver)
    box(5.2, -1.0, -5.75, 11.05, 1.0, -5.1, glass)
    for x, y in ((1.5, 3.4), (1.5, -3.4), (-6.0, 3.1), (-6.0, -3.1)):
        limb((x, y * 0.7, -3.0), (x, y, -4.7), 0.12, 0.12, grey, n=6)
        limb((x - 1.2, y, -4.7), (x + 1.0, y, -4.7), 0.35, 0.5, grey, n=10)
        limb((x + 1.05, y, -4.7), (x + 1.12, y, -4.7), 1.3, 1.3, mat("#5a5c5c", 0.5, tex="flat"), n=14)
    # tail fins: upper, lower and the two level ones, rudders red
    fin = mat("#959b9d", 0.4, 0.3, tex="metal")
    red = _paint("#b8281f")
    prof = [(-10.0, 2.6), (-15.2, 1.2), (-16.6, 1.2), (-16.6, 6.4), (-14.2, 6.8)]
    rud = [(-16.6, 1.4), (-18.0, 1.8), (-18.0, 5.8), (-16.6, 6.2)]
    for pts, m in ((prof, fin), (rud, red)):
        prism("y", pts, -0.14, 0.14, m, "fin")
        prism("y", [(x, -z) for x, z in reversed(pts)], -0.14, 0.14, m, "fin")
        for s in (1, -1):
            prism("z", [(x, s * z) for x, z in (pts if s > 0 else reversed(pts))], -0.14, 0.14, m, "fin")
    # name on both flanks: letters bent round the hull
    me = kit.text("СССР-В6", 0, 0, 0, 3.0, _paint("#a81c16"), face="x", depth=0.02, width=13.0)
    d = me.data
    import bmesh
    bm = bmesh.new()                                         # fine triangles, or the letters cut into the hull
    bm.from_mesh(d)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    for _ in range(5):
        es = [e for e in bm.edges if e.calc_length() > 0.35]
        if not es:
            break
        bmesh.ops.subdivide_edges(bm, edges=es, cuts=1)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    bm.to_mesh(d)
    bm.free()
    other = bpy.data.objects.new("txt2", d.copy())
    bpy.context.scene.collection.objects.link(other)
    for ob, side in ((me, 1), (other, -1)):                # each flank reads from left to right
        for v in ob.data.vertices:                         # text() gave y = along, z = up
            u, h = v.co.y, v.co.z
            x = 5.5 - u if side > 0 else u - 7.5
            r = _hull_r(x) + 0.09
            a = math.radians(6) + h / r
            v.co = (x, side * r * math.cos(a), r * math.sin(a))
    for x in (-15.6,):
        for s in (1, -1):
            star(x + 0.6, s * 0.2, 4.4, 1.15, "y+" if s > 0 else "y-", m=_paint("#d8201a"))


@kind
def airship():
    _airship()


@kind
def airship_down():
    before = set(bpy.data.objects)
    _airship()
    bpy.context.view_layer.update()
    for o in bpy.data.objects:
        if o not in before and o.type == "MESH":
            o.matrix_world = Matrix.Rotation(math.radians(24), 4, "Y") @ o.matrix_world


@kind
def airship_wreck():
    """The frame lies on its keel, nose crushed, most of the cover burnt off."""
    rnd = random.Random(6)
    dural, soot = mat("#5b5d5c", 0.5, 0.4, tex="metal"), mat("#2b2a28", 0.9, tex="flat")
    ash = mat("#3d3a36", 0.95, tex="roof")
    before = set(bpy.data.objects)
    n = 14
    rings = []
    for k in range(13):
        x = -AL / 2 + 1.0 + (AL - 3.0) * k / 12
        sag = 1.0 - 0.55 * max(0.0, (k - 4) / 8.0) ** 1.2              # collapses towards the bow
        r = max(0.6, _hull_r(x))
        dx = rnd.uniform(-0.4, 0.4) * (k > 3)
        rings.append([(x + dx + 0.35 * (1 - sag) * math.cos(3 * a), r * (1 + 0.25 * (1 - sag)) * math.cos(a),
                       r * sag * (1 + math.sin(a))) for a in [2 * math.pi * j / n for j in range(n)]])
    for k, R in enumerate(rings):
        for j in range(n):
            if k > 3 and rnd.random() < 0.10:
                continue
            limb(R[j], R[(j + 1) % n], 0.13, 0.13, dural if rnd.random() < 0.6 else soot, n=5)
    for A, B in zip(rings, rings[1:]):
        for j in range(n):
            if rnd.random() < 0.18:
                continue
            limb(A[j], B[j], 0.10, 0.10, dural if rnd.random() < 0.5 else soot, n=5)
    # what is left of the cover: most at the tail, scorched rags further on
    tail, scorch = mat("#8d9293", 0.5, 0.2, tex="roof"), mat("#55534f", 0.8, tex="roof")
    for k, (A, B) in enumerate(zip(rings, rings[1:])):
        for j in range(n):
            # coherent rags: whole at the tail, hanging on the flanks further on, gone at the bow
            u = 0.5 + 0.5 * math.sin(k * 0.9 + 1.3 * math.sin(j * 0.9 + 0.6) + 2.1)
            if u > (0.0 if k < 2 else 0.25 + 0.07 * k):
                m = tail if k < 2 else (scorch if k < 6 else ash)
                kit.mesh([A[j], A[(j + 1) % n], B[(j + 1) % n], B[j]], [(0, 1, 2, 3)], m, "rag")
    fin, red = mat("#8f9596", 0.4, 0.3, tex="metal"), _paint("#a02a22")
    for pts, m in (([(-10.0, 5.6), (-15.2, 4.2), (-16.6, 4.2), (-16.6, 9.4), (-14.2, 9.8)], fin),
                   ([(-16.6, 4.4), (-18.0, 4.8), (-18.0, 8.8), (-16.6, 9.2)], red)):
        prism("y", pts, -0.14, 0.14, m, "fin")
        for s in (1, -1):
            q = [(x, s * (z - 3.0)) for x, z in pts]
            prism("z", q if s > 0 else q[::-1], 2.9, 3.15, m, "fin")
    # debris round the bow
    for _ in range(60):
        x, y = rnd.uniform(-9.0, 17.0), rnd.gauss(0, 4.2)
        s = rnd.uniform(0.15, 0.55)
        box(x - s, y - s * rnd.uniform(0.4, 1.0), 0, x + s, y + s * 0.8, rnd.uniform(0.08, 0.4), soot if rnd.random() < 0.6 else ash)
    box(3.5, -1.0, 0.0, 8.5, 0.9, 1.2, ash)                            # the crushed gondola
    # the sprite's anchor is on the ground, a little below the hull's middle
    for o in bpy.data.objects:
        if o not in before and o.type == "MESH":
            o.matrix_world = Matrix.Translation((0, 0, 0.0)) @ o.matrix_world


# ---------------------------------------------------------------- flying saucers

def _disc(prof, m, n=40, z=0.0):
    """Body of revolution about Z: prof = [(r, z)] from the bottom up."""
    v, f = [], []
    for r, zz in prof:
        v += [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), z + zz) for k in range(n)]
    for i in range(len(prof) - 1):
        f += [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for k in range(n)]
    f += [tuple(range(n - 1, -1, -1)), tuple(range((len(prof) - 1) * n, len(prof) * n))]
    ob = kit.mesh(v, f, m, "disc")
    for p in ob.data.polygons:
        p.use_smooth = len(p.vertices) == 4
    return ob


def _rim_lights(r, z, n, lit, cols, size, phase=0.0):
    for k in range(n):
        a = 2 * math.pi * (k + phase) / n
        c = cols[k % len(cols)]
        m = mat(c, emit=5.0, tex="flat") if lit else mat("#4a4a3c", 0.4, tex="flat")
        ob = ball(r * math.cos(a), r * math.sin(a), z, size, m, n=8)
        if lit:                                               # yellow ones run round the rim, red ones blink in turn
            kit.glow(ob, "lamp%d" % (k % 4) if c == "#ffd23c" else "red_a" if k % 4 < 2 else "red_b", 1.2)


@kind
def saucer_small(lit=True):
    hull, under = mat("#aab4bc", 0.25, 0.6, tex="metal"), mat("#5c666e", 0.35, 0.5, tex="metal")
    R = 4.45
    _disc([(1.6, -0.95), (3.2, -0.75), (R, 0.0), (R, 0.22)], under)
    _disc([(R, 0.23), (3.2, 0.85), (1.9, 1.15)], hull)
    for k in range(16):                                       # panel seams
        a = 2 * math.pi * k / 16
        limb((1.9 * math.cos(a), 1.9 * math.sin(a), 1.17), ((R - 0.1) * math.cos(a), (R - 0.1) * math.sin(a), 0.27),
             0.035, 0.035, under, n=4)
    ball(0, 0, 1.05, 1.75, mat("#7fb2c8" if lit else "#6b8fa0", 0.08, 0.1, emit=0.25 if lit else 0.001, tex="flat"), sz=0.95, n=24)
    _disc([(1.95, 1.1), (1.95, 1.35), (1.75, 1.4)], under)
    _rim_lights(R + 0.02, 0.1, 14, lit, ("#ffd23c",), 0.34)


@kind
def saucer_large():
    hull, side = mat("#8b9196", 0.3, 0.5, tex="metal"), mat("#474c50", 0.4, 0.5, tex="metal")
    green, dk = mat("#7fd04a", 0.3, emit=0.35, tex="flat"), mat("#2a2d30", 0.5, tex="flat")
    R = 8.1
    _disc([(5.2, -2.5), (7.4, -1.9), (R, -0.7), (R, 0.5)], side, n=48)
    _disc([(R, 0.52), (7.5, 0.95), (2.6, 1.7)], hull, n=48)
    for q in range(4):                                        # four green panels between dark spokes
        a0 = math.pi / 4 + q * math.pi / 2 - 0.42
        pts = []
        for r in (3.1, 6.6):
            z = 1.7 + (0.95 - 1.7) * (r - 2.6) / 4.9 + 0.05
            arc = [(r * math.cos(a0 + 0.84 * k / 8), r * math.sin(a0 + 0.84 * k / 8), z) for k in range(9)]
            pts.append(arc)
        kit.mesh(pts[0] + pts[1], [(k, k + 9, k + 10, k + 1) for k in range(8)], green, "panel")
    for q in range(4):
        a = q * math.pi / 2
        limb((2.4 * math.cos(a), 2.4 * math.sin(a), 1.74), (7.6 * math.cos(a), 7.6 * math.sin(a), 0.98), 0.2, 0.2, dk, n=6)
    _disc([(2.7, 1.62), (2.7, 1.95), (2.3, 2.1)], dk, n=32)
    ball(0, 0, 1.95, 2.05, mat("#d02018", 0.15, emit=0.8, tex="flat"), sz=0.62, n=24)
    ball(0, 0, 2.95, 0.4, mat("#ffb060", emit=3.0, tex="flat"), n=10)
    _rim_lights(R + 0.02, 0.1, 20, True, ("#ffd23c", "#ff4030"), 0.36)
    _rim_lights(6.2, -2.15, 10, True, ("#ff4030",), 0.3)


# ---------------------------------------------------------------- submarines (what shows above the water)

FOAM, SUBGREY, SUBDARK = "#c4cfd4", "#5d666c", "#33393d"


def _casing(x0, x1, b, h, m, foam=True):
    """The top of the hull awash: long, round-ended, with a thin line of foam along the waterline."""
    n = 14
    pts = []
    for k in range(n):
        a = math.pi / 2 - math.pi * k / (n - 1)
        pts.append((x1 - 2.2 * b + 2.2 * b * math.cos(a), b * math.sin(a)))
    for k in range(n):
        a = -math.pi / 2 - math.pi * k / (n - 1)
        pts.append((x0 + 2.6 * b + 2.6 * b * math.cos(a), b * math.sin(a)))
    pts = pts[::-1]
    if foam:
        big = [(x * 1.0 + (0.35 if x > 0 else -0.5) * (abs(y) < b * 0.9), y * (1 + 0.3 / b)) for x, y in pts]
        prism("z", big, 0.0, 0.03, mat(FOAM, 0.9, tex="flat"), "foam")
    prism("z", pts, 0.03, h * 0.7, m, "casing")
    prism("z", [(x * 0.985, y * 0.72) for x, y in pts], h * 0.7, h, m, "deck")


def _sail(x0, x1, b, z0, z1, m, rake=0.25):
    pts = []
    n = 8
    for k in range(n):
        a = math.pi / 2 - math.pi * k / (n - 1)
        pts.append((x1 - 1.3 * b + 1.3 * b * math.cos(a), b * math.sin(a)))
    pts += [(x0 + 1.0 * b, -b), (x0, -b * 0.18), (x0, b * 0.18), (x0 + 1.0 * b, b)]
    pts = pts[::-1]
    N = len(pts)
    v = [(x, y, z0) for x, y in pts] + [(x - rake * (x > 0), y * 0.88, z1) for x, y in pts]
    f = [tuple(range(N - 1, -1, -1)), tuple(range(N, 2 * N))] + [(i, (i + 1) % N, N + (i + 1) % N, N + i) for i in range(N)]
    import bmesh
    ob = kit.mesh(v, f, m, "sail")
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(ob.data)
    bm.free()


@kind
def sub_small():
    grey, dk = mat(SUBGREY, 0.6, 0.2, tex="metal"), mat(SUBDARK, 0.7, 0.2, tex="metal")
    _casing(-5.4, 5.6, 0.95, 0.55, dk)
    _sail(-1.5, 1.6, 0.62, 0.5, 2.9, grey)
    box(-1.0, -0.42, 2.9, 1.0, 0.42, 2.95, dk)
    limb((0.35, 0, 2.9), (0.35, 0, 5.3), 0.10, 0.09, dark("#1c1e20"), n=8)                # periscope
    limb((-0.45, 0, 2.9), (-0.45, 0, 4.2), 0.13, 0.13, dark("#24282a"), n=8)                 # snorkel
    box(0.3, -0.1, 5.2, 0.6, 0.1, 5.4, dark("#1c1e20"))
    for s in (1, -1):
        star(0.25, s * 0.63, 1.85, 0.42, "y+" if s > 0 else "y-")
    for x in (3.0, -3.6):
        limb((x, 0, 0.55), (x, 0, 1.0), 0.05, 0.05, grey, n=5)
    limb((1.3, 0, 2.7), (5.0, 0, 0.6), 0.03, 0.03, dark("#2a2c2e"), n=4)                   # net wire


@kind
def sub_large():
    grey, dk = mat(SUBGREY, 0.6, 0.2, tex="metal"), mat(SUBDARK, 0.7, 0.2, tex="metal")
    _casing(-10.5, 9.0, 1.7, 0.75, dk)
    # raised missile deck with hatches behind the sail
    prism("y", [(-8.2, 0.7), (-1.2, 0.7), (-1.2, 1.6), (-6.6, 1.6)], -1.15, 1.15, dk, "missile_deck")
    for k in range(5):
        for s in (1, -1):
            cyl(-1.9 - k * 0.95, s * 0.5, 1.6, 1.68, 0.34, grey, n=12)
    _sail(-1.4, 3.6, 0.95, 0.7, 4.9, grey, rake=0.35)
    box(-0.6, -0.62, 4.9, 2.2, 0.62, 4.96, dk)
    box(2.3, -0.5, 4.2, 3.28, 0.5, 4.55, dark("#1a2226"))                                    # bridge windows
    for s in (1, -1):                                                                         # sail planes
        prism("z", [(0.8, s * 0.8), (2.4, s * 0.8), (2.1, s * 2.7), (1.1, s * 2.7)][::s], 3.05, 3.25, grey, "plane")
        star(0.4, s * 0.96, 2.35, 0.7, "y+" if s > 0 else "y-")
    limb((1.5, 0.15, 4.9), (1.5, 0.15, 7.9), 0.12, 0.10, dark("#1c1e20"), n=8)
    limb((0.5, -0.1, 4.9), (0.5, -0.1, 7.0), 0.15, 0.15, dark("#24282a"), n=8)
    limb((-0.3, 0, 4.9), (-0.3, 0, 8.3), 0.09, 0.09, dark("#2a2e30"), n=8)                    # radar mast
    box(-0.42, -0.75, 7.7, -0.18, 0.75, 8.2, dark("#3a4044"))


# ---------------------------------------------------------------- aircraft

def _flash(x, y, z, L):
    limb((x, y, z), (x + L, y, z), 0.42, 0.05, mat("#ff9a20", emit=4.0, tex="flat"), n=8)
    limb((x, y, z), (x + L * 0.6, y, z), 0.24, 0.03, mat("#fff2b0", emit=7.0, tex="flat"), n=8)


def _smoke_trail(x, y, z, L, seed):
    rnd = random.Random(seed)
    m = mat("#c8c6c0", 0.95, tex="flat")
    for k in range(6):
        ball(x - L * k / 5, y + rnd.uniform(-0.1, 0.1), z, 0.22 + 0.05 * k, m, n=8)


@kind
def fighter(fire=False):
    """Su-24: big side intakes, shoulder wing swept back, twin nozzles, one tall fin. Grey over white."""
    top, low = mat("#8794a0", 0.45, 0.2, tex="metal"), mat("#b9c0c4", 0.5, 0.1, tex="metal")
    glass = mat("#22303a", 0.1, tex="flat")
    body_of_revolution(-1.0, 11.4, [(0, 1.15), (0.45, 1.15), (0.68, 0.98), (0.86, 0.6), (1.0, 0.05)], 0.15, top, sy=0.95, name="nose")
    body_of_revolution(9.6, 11.6, [(0, 0.55), (0.5, 0.33), (1.0, 0.03)], 0.15, mat("#e2e2da", 0.4, tex="flat"), name="radome")
    for s in (1, -1):                                         # intake trunks and engines
        prism("y", [(4.6, 0.75), (4.9, -0.85), (-9.0, -0.75), (-9.6, 0.65), (-2.0, 1.05)], *sorted((s * 0.55, s * 1.75)), top, "trunk")
        acyl("y", (4.75, -0.05), *sorted((s * 1.0, s * 1.7)), 0.5, dark("#101214"), n=10)
        limb((-9.2, s * 1.1, -0.05), (-10.6, s * 1.1, -0.05), 0.72, 0.6, dark("#3a3a3a"), n=12)
        limb((-10.55, s * 1.1, -0.05), (-10.65, s * 1.1, -0.05), 0.5, 0.5, mat("#ff8a30", emit=1.6, tex="flat"), n=12)
        prism("z", [(2.6, s * 1.6), (-0.6, s * 7.4), (-2.9, s * 7.4), (-3.0, s * 1.6)][::s], 0.75, 1.0, top, "wing")
        prism("z", [(-6.6, s * 1.6), (-9.6, s * 4.9), (-11.0, s * 4.9), (-10.4, s * 1.6)][::s], 0.1, 0.28, top, "stab")
        star(-1.6, s * 5.1, 1.02, 1.0, "z")
        limb((-0.9, s * 4.2, 0.35), (2.0, s * 4.2, 0.35), 0.26, 0.1, low, n=8)         # rocket under the wing
        if fire:
            _flash(2.2, s * 4.2, 0.35, 3.2)
            _smoke_trail(-1.2, s * 4.2, 0.35, 4.5, 3 + s)
    box(-6.5, -0.9, -0.95, 4.0, 0.9, -0.6, low)
    prism("y", [(-4.6, 1.0), (-8.8, 5.6), (-10.9, 5.6), (-10.4, 0.8)], -0.16, 0.16, top, "fin")
    prism("y", [(-8.4, 5.1), (-8.8, 5.6), (-10.9, 5.6), (-10.8, 5.1)], -0.18, 0.18, low, "fintip")
    for s in (1, -1):
        star(-8.9, s * 0.2, 3.3, 0.8, "y+" if s > 0 else "y-")
    ball(5.0, 0, 1.15, 0.95, glass, sx=2.2, sy=0.72, sz=0.65, n=14)
    box(4.85, -0.7, 1.1, 5.0, 0.7, 1.78, top)


@kind
def interceptor():
    """MiG-25: slab fuselage with huge raked intakes, twin fins, light grey."""
    top, dk = mat("#a9adad", 0.4, 0.25, tex="metal"), mat("#74797a", 0.5, 0.3, tex="metal")
    body_of_revolution(1.0, 12.0, [(0, 1.05), (0.5, 0.98), (0.78, 0.62), (1.0, 0.04)], 0.25, top, name="nose")
    body_of_revolution(9.8, 12.1, [(0, 0.52), (0.5, 0.3), (1.0, 0.03)], 0.25, dk, name="radome")
    box(-9.0, -1.2, -0.8, 2.0, 1.2, 1.0, top)
    for s in (1, -1):
        prism("y", [(5.2, 1.0), (3.6, -1.1), (-10.4, -1.0), (-10.8, 0.95)], *sorted((s * 0.95, s * 2.2)), top, "trunk")
        prism("y", [(5.22, 0.95), (3.66, -1.02), (3.5, -1.02), (5.06, 0.95)], *sorted((s * 1.08, s * 2.08)), dark("#121416"), "intake")
        limb((-10.5, s * 1.35, 0.0), (-11.6, s * 1.35, 0.0), 0.92, 0.8, dark("#343434"), n=14)
        limb((-11.55, s * 1.35, 0.0), (-11.65, s * 1.35, 0.0), 0.66, 0.66, mat("#ff8a30", emit=2.0, tex="flat"), n=12)
        prism("z", [(1.6, s * 2.1), (-4.2, s * 7.2), (-6.6, s * 7.2), (-6.4, s * 2.1)][::s], 0.7, 0.92, top, "wing")
        prism("z", [(-8.0, s * 2.1), (-11.0, s * 5.0), (-12.0, s * 5.0), (-11.2, s * 2.1)][::s], -0.1, 0.1, top, "stab")
        prism("y", [(-5.2, 0.9), (-9.2, 4.9), (-11.2, 4.9), (-10.8, 0.9)], *sorted((s * 1.75, s * 2.05)), top, "fin")
        star(-9.3, s * 2.08, 2.8, 0.75, "y+" if s > 0 else "y-")
        star(-9.3, s * 1.72, 2.8, 0.75, "y-" if s > 0 else "y+")
        star(-4.2, s * 5.2, 0.95, 0.95, "z")
        limb((-4.0, s * 4.4, 0.25), (0.4, s * 4.4, 0.25), 0.27, 0.1, mat("#e4e4dc", 0.5, tex="flat"), n=8)
    ball(5.6, 0, 1.0, 0.8, mat("#1f2c36", 0.1, tex="flat"), sx=2.3, sy=0.7, sz=0.62, n=14)
    prism("y", [(4.4, 1.0), (4.4, 1.55), (-4.0, 1.05)], -0.35, 0.35, top, "spine")


@kind
def gunship(fire=False):
    """Mi-24: tandem bubble canopies, engine hump, stub wings with rocket pods, tail boom; sand and green."""
    green, sand, low = mat("#3f4b34", 0.6, tex="flat"), mat("#a08f5c", 0.6, tex="flat"), mat("#8fa3ad", 0.6, tex="flat")
    glass, dk = mat("#24333c", 0.08, tex="flat"), dark("#1a1c1c")
    body_of_revolution(-3.2, 7.4, [(0, 0.9), (0.2, 1.25), (0.62, 1.2), (0.85, 0.85), (1.0, 0.3)], 0.0, green, sy=0.82, n=18, name="body")
    body_of_revolution(-3.0, 6.4, [(0, 0.8), (0.2, 1.18), (0.7, 1.1), (1.0, 0.45)], -0.28, low, sy=0.8, n=18, name="belly")
    body_of_revolution(-0.8, 4.4, [(0, 0.35), (0.2, 0.8), (0.8, 0.78), (1.0, 0.5)], 1.25, green, sy=1.05, n=14, name="hump")
    for y in (-0.42, 0.42):
        acyl("x", (y, 1.35), 4.2, 4.6, 0.33, dk, n=8)
    acyl("z", (1.4, 0), 1.9, 2.5, 0.2, dk, n=8)
    ball(4.7, 0, 0.95, 0.72, glass, sx=1.25, sy=0.85, n=14)                     # pilot
    ball(6.3, 0, 0.45, 0.62, glass, sx=1.3, sy=0.85, n=14)                      # gunner
    body_of_revolution(-10.6, -2.8, [(0, 0.28), (0.3, 0.42), (1.0, 0.95)], 0.45, green, n=12, name="boom")
    prism("y", [(-9.4, 0.7), (-10.8, 0.7), (-11.9, 3.2), (-10.9, 3.2)], -0.16, 0.16, green, "tailfin")
    acyl("y", (-11.2, 2.9), -0.32, -0.24, 1.7, mat("#4a4a48", 0.6, tex="flat"), n=16)
    box(-9.8, -1.7, 0.45, -8.9, 1.7, 0.58, green)
    for x, s0 in ((-1.8, 1.0), (2.6, 0.9), (-6.4, 0.7)):                      # sand patches over the back
        body_of_revolution(x - s0, x + s0, [(0, 0.55), (0.5, 0.75), (1.0, 0.55)] if x < -3 else [(0, 1.2), (0.5, 1.3), (1.0, 1.2)],
                           0.45 if x < -3 else 0.03, sand, sy=0.84, n=18, name="camo")
    for s in (1, -1):
        prism("z", [(1.9, s * 0.8), (0.9, s * 3.3), (-0.7, s * 3.3), (-0.7, s * 0.8)][::s], -0.25, -0.05, green, "stub")
        for y in (1.9, 3.0):
            limb((-1.0, s * y, -0.62), (1.7, s * y, -0.62), 0.33, 0.36, mat("#6d7260", 0.6, tex="flat"), n=10)
            limb((1.68, s * y, -0.62), (1.74, s * y, -0.62), 0.29, 0.29, dk, n=10)
        star(-1.0, s * 1.06, 0.15, 0.5, "y+" if s > 0 else "y-")
        star(-6.2, s * 0.72, 0.5, 0.42, "y+" if s > 0 else "y-")
        if fire:
            for y in (1.9, 3.0):
                _flash(1.9, s * y, -0.62, 3.0)
    limb((6.2, 0, -0.75), (7.7, 0, -0.85), 0.13, 0.1, dk, n=8)                  # chin gun
    if fire:
        _flash(7.6, 0, -0.85, 2.0)


@site.apart
def build(kind, lift=(0.0, 0.0, 0.0), **kw):
    """lift: world-independent shift in the model's own axes, to put the sprite where OpenGFX's sits."""
    before = set(bpy.data.objects)
    KINDS[kind](**kw)
    if any(lift):
        bpy.context.view_layer.update()
        for o in bpy.data.objects:
            if o not in before and o.type == "MESH":
                o.matrix_world = Matrix.Translation(lift) @ o.matrix_world
