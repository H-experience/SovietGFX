"""Soviet concrete aqueduct: a cast-concrete trough on a box girder (as our concrete bridge,
models/infra_bridge.py), steel railings on the trough walls, service walkway on the rear wall.

Sprites (tunnelbridge_cmd.cpp): heads are drawn at the (inclined) head tile's north corner at its
base height, the water one level up; the middle piece is ONE sprite (no front part) at the tile's
north corner, 3 units below the deck (DECK_UP); pillars are our concrete bridge's.
Water is rendered in the key colour (pure cyan, emissive); tools/sgfx/trams_water.py turns those
pixels into OpenTTD's animated water indices (8bpp) and water masks (32bpp) after palettize.
"""
import bpy
import kit
from kit import mat
from models import site
from models.infra import TILE, LEVEL, new_objs
from models.infra_bridge import BFrame, shear, t_func, concrete_beam, DECK_UP, CONCRETE, CONCRETE2, STEEL
from models.infra_tunnel import prism

KINDS = {}


def kind(f):
    KINDS[f.__name__] = f
    return f


WATER_Z = 0.0             # the canal's own level: any lower and the water ends short of the canal tile on screen
WALL_TOP = 0.85


def water_mat():
    m = bpy.data.materials.get("sgfx_water_key")
    if m:
        return m
    m = bpy.data.materials.new("sgfx_water_key")
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    # cyan for the camera only: other rays see dull grey-blue water, so no cyan light spills on the walls
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = (0.0, 1.0, 1.0, 1.0)
    e.inputs["Strength"].default_value = 1.0
    d = nt.nodes.new("ShaderNodeBsdfDiffuse")
    d.inputs["Color"].default_value = (0.05, 0.07, 0.09, 1.0)
    lp = nt.nodes.new("ShaderNodeLightPath")
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0])
    nt.links.new(d.outputs[0], mx.inputs[1])
    nt.links.new(e.outputs[0], mx.inputs[2])
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(mx.outputs[0], o.inputs["Surface"])
    return m


def railing(F, v, t0, t1, z):
    ms = mat(STEEL, rough=0.6, metal=0.4, tex="metal")
    F.box(t0, v - 0.06, z + 0.95, t1, v + 0.06, z + 1.05, ms)
    F.box(t0, v - 0.04, z + 0.5, t1, v + 0.04, z + 0.56, ms)
    t = 1.0
    while t < t1:
        if t > t0:
            F.box(t - 0.06, v - 0.06, z, t + 0.06, v + 0.06, z + 1.05, ms)
        t += 2.0


def trough(F, t0, t1, tw=None):
    """Deck-level trough (z = 0 = deck): floor, two walls, water, railings, walkway joints."""
    mc, mc2 = mat(CONCRETE, tex="panel"), mat(CONCRETE2, tex="panel")
    F.box(t0, 0.9, -0.9, t1, 15.1, -0.6, mc2)                       # floor slab
    for v0, v1 in ((0.9, 2.3), (13.7, 15.1)):
        F.box(t0, v0, -0.9, t1, v1, WALL_TOP, mc)                   # walls
    # coping strip with a darker wet line on the inner faces
    mw = mat("#4e5048", tex="plain")
    F.box(t0, 2.3, WATER_Z - 0.02, t1, 2.33, WATER_Z + 0.25, mw)
    F.box(t0, 13.67, WATER_Z - 0.02, t1, 13.7, WATER_Z + 0.25, mw)
    # expansion joints across the walls
    mj = mat("#5a5852", tex="flat")
    t = 4.0
    while t < t1:
        if t > t0:
            for v0, v1 in ((0.88, 2.32), (13.68, 15.12)):
                F.box(t - 0.05, v0, -0.9, t + 0.05, v1, WALL_TOP + 0.01, mj)
        t += 8.0
    F.box(t0 if tw is None else tw, 2.3, -0.65, t1, 13.7, WATER_Z, water_mat())            # water
    railing(F, 1.05, t0, t1, WALL_TOP)
    railing(F, 14.95, t0, t1, WALL_TOP)


@kind
def aqueduct_mid(axis="x"):
    before = set(bpy.data.objects)
    F = BFrame(axis)
    trough(F, -0.3, 16.3)
    concrete_beam(F)
    for o in new_objs(before):
        for vtx in o.data.vertices:
            vtx.co.z += DECK_UP
        o.data.update()


@kind
def aqueduct_head(axis="x", south=False):
    """Head on the inclined tile: trough at the upper level, side walls down the slope to the
    ground, abutment at the bridge end (t = 16)."""
    before = set(bpy.data.objects)
    F = BFrame(axis, rev=south)
    trough(F, -0.3, 16.0, tw=-1.2)         # the water runs on over the canal tile's edge: no line of ground between them
    for o in new_objs(before):
        for vtx in o.data.vertices:
            vtx.co.z += LEVEL
        o.data.update()
    mc = mat(CONCRETE2, tex="panel")
    gz = lambda t: LEVEL * (1 - t / TILE)
    for v0, v1 in ((0.9, 2.3), (13.7, 15.1)):
        prism(F, [(0.0, v0, gz(0.0) - 0.3, LEVEL - 0.85), (15.0, v0, gz(15.0) - 0.3, LEVEL - 0.85),
                  (15.0, v1, gz(15.0) - 0.3, LEVEL - 0.85), (0.0, v1, gz(0.0) - 0.3, LEVEL - 0.85)], mc, "wall")
    F.box(14.6, 0.9, gz(16.0) - 0.3, 16.0, 15.1, LEVEL - 0.85, mat(CONCRETE, tex="panel"))   # abutment
    F.box(15.6, 1.4, LEVEL - 1.5, 16.0, 14.6, LEVEL - 0.9, mat("#3c3c3c", tex="flat"))      # bearing shelf
    # nothing may hang below the ground at the canal's end: it was painted over the canal tile as a dark line
    tf = t_func(axis, south)
    for o in new_objs(before):
        for vtx in o.data.vertices:
            t = tf(vtx.co.x, vtx.co.y)
            if t < 4.0:
                vtx.co.z = max(vtx.co.z, gz(max(t, 0.0)) - (0.04 if o.data.materials[0].name != "sgfx_water_key" else 0.02))
        o.data.update()


@site.apart
def build(kind, **kw):
    KINDS[kind](**kw)
