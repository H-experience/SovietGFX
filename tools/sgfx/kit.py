"""Blender-side modelling kit. Units are metres; one tile is TILE x TILE metres.

World axes follow OpenTTD: +X runs down-left on screen, +Y down-right, the tile's
north corner (0, 0) is the top vertex of the diamond. Only the +X and +Y faces
and the top are visible, so detail goes on those.
"""
import math
import bpy
from mathutils import Vector

TILE = 16.0
_mats = {}


def reset():
    for o in list(bpy.data.objects):
        if o.type == "MESH":
            bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.meshes):
        bpy.data.meshes.remove(m)


def hexrgb(c):
    c = c.lstrip("#")
    return tuple((int(c[i:i + 2], 16) / 255.0) ** 2.2 for i in (0, 2, 4))


def mat(color, rough=0.9, metal=0.0, emit=0.0):
    key = (color, rough, metal, emit)
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new("m%d" % len(_mats))
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    rgb = hexrgb(color) if isinstance(color, str) else color
    b.inputs["Base Color"].default_value = rgb + (1.0,)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = rgb + (1.0,)
        b.inputs["Emission Strength"].default_value = emit
    _mats[key] = m
    return m


def mesh(verts, faces, material, name="part"):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    me.materials.append(material)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def box(x0, y0, z0, x1, y1, z1, m):
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return mesh(v, f, m, "box")


def cyl(x, y, z0, z1, r, m, n=12, r1=None):
    r1 = r if r1 is None else r1
    v = [(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n), z0) for i in range(n)]
    v += [(x + r1 * math.cos(2 * math.pi * i / n), y + r1 * math.sin(2 * math.pi * i / n), z1) for i in range(n)]
    f = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    f += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(v, f, m, "cyl")


def cone(x, y, z0, z1, r, m, n=12):
    v = [(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n), z0) for i in range(n)] + [(x, y, z1)]
    f = [tuple(range(n - 1, -1, -1))] + [(i, (i + 1) % n, n) for i in range(n)]
    return mesh(v, f, m, "cone")


def gable(x0, y0, x1, y1, z0, h, m, along="x", over=0.4):
    """Gable roof over a rectangle; the ridge runs along `along`."""
    x0, y0, x1, y1 = x0 - over, y0 - over, x1 + over, y1 + over
    if along == "x":
        ym = (y0 + y1) / 2
        v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, ym, z0 + h), (x1, ym, z0 + h)]
        f = [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)]
    else:
        xm = (x0 + x1) / 2
        v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (xm, y0, z0 + h), (xm, y1, z0 + h)]
        f = [(1, 2, 5, 4), (3, 0, 4, 5), (0, 1, 4), (2, 3, 5), (0, 3, 2, 1)]
    return mesh(v, f, m, "roof")


def hip(x0, y0, x1, y1, z0, h, m, over=0.4):
    x0, y0, x1, y1 = x0 - over, y0 - over, x1 + over, y1 + over
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    d = min(x1 - x0, y1 - y0) / 2
    if x1 - x0 >= y1 - y0:
        a, b = (x0 + d, cy, z0 + h), (x1 - d, cy, z0 + h)
    else:
        a, b = (cx, y0 + d, z0 + h), (cx, y1 - d, z0 + h)
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), a, b]
    if x1 - x0 >= y1 - y0:
        f = [(0, 1, 5, 4), (2, 3, 4, 5), (3, 0, 4), (1, 2, 5), (0, 3, 2, 1)]
    else:
        f = [(1, 2, 5, 4), (3, 0, 4, 5), (0, 1, 4), (2, 3, 5), (0, 3, 2, 1)]
    return mesh(v, f, m, "roof")


def windows(x0, y0, x1, y1, z0, floors, fh, m, w=1.3, h=1.4, sill=0.8, pitch=3.0, depth=0.08, frame=None, skip=()):
    """Windows on the visible +X face (x = x1) and +Y face (y = y1) of a block."""
    for fl in range(floors):
        if fl in skip:
            continue
        z = z0 + fl * fh + sill
        for face in ("x", "y"):
            a, b = (y0, y1) if face == "x" else (x0, x1)
            n = max(1, int((b - a) / pitch))
            step = (b - a) / n
            for i in range(n):
                c = a + step * (i + 0.5)
                if face == "x":
                    if frame:
                        box(x1, c - w / 2 - 0.15, z - 0.15, x1 + depth, c + w / 2 + 0.15, z + h + 0.15, frame)
                    box(x1, c - w / 2, z, x1 + depth * 2, c + w / 2, z + h, m)
                else:
                    if frame:
                        box(c - w / 2 - 0.15, y1, z - 0.15, c + w / 2 + 0.15, y1 + depth, z + h + 0.15, frame)
                    box(c - w / 2, y1, z, c + w / 2, y1 + depth * 2, z + h, m)


def bands(x0, y0, x1, y1, z0, floors, fh, m, t=0.25, out=0.05):
    """Horizontal panel joints / floor slabs on the visible faces."""
    for fl in range(1, floors + 1):
        z = z0 + fl * fh
        box(x1, y0, z - t / 2, x1 + out, y1 + out, z + t / 2, m)
        box(x0, y1, z - t / 2, x1 + out, y1 + out, z + t / 2, m)


def ground_slab(x0, y0, x1, y1, m, h=0.15):
    return box(x0, y0, 0, x1, y1, h, m)
