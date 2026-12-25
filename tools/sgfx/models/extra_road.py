"""Extra-grf road pieces: drive-through stops (bus shelters, lorry docks) and one-way arrows.

Drive-through stop parts stand on a 3-unit strip along one side of the road (station_land.h:
X_W on y 0..3, X_E on y 13..16, Y_W on x 13..16, Y_E on x 0..3); the sprite origin is the strip's
TILE_SEQ origin. Built in a local frame: u along the road, v from the strip's outer edge (0)
towards the road (3).
"""
import math
import random
import bpy
import kit
from kit import mat, box, cyl
from models import site
from models.infra import gmat, new_objs, MARK, KERB
from models.infra_bld import Frame, Sub, bus_pavilion, loading_shed, railing, CC

KINDS = {}


def kind(f):
    KINDS[f.__name__] = f
    return f


def _shift(objs, dx, dy):
    for o in objs:
        o.location.x += dx
        o.location.y += dy


STRIPS = {  # part -> (g: (u, v) -> world (x, y), sprite origin)
    "X_W": (lambda u, v: (u, v), (0, 0)),
    "X_E": (lambda u, v: (u, 16 - v), (0, 13)),
    "Y_W": (lambda u, v: (16 - v, u), (13, 0)),
    "Y_E": (lambda u, v: (v, u), (0, 0)),
}


def sign_post(F, u, v, bus):
    """Stop sign: grey pole with a plate (bus: white plate with a black A; lorry: blue plate)."""
    x, y = F.pt(u, v)
    pole = mat("#6c6c66", rough=0.5, metal=0.5, tex="metal")
    cyl(x, y, 0, 2.9, 0.06, pole, n=6)
    x1, y1 = F.pt(u + 0.01, v)
    along = (x1 - x, y1 - y)
    ang = math.atan2(along[1], along[0])
    plate = box(-0.04, -0.4, 2.2, 0.04, 0.4, 3.0, mat("#e8e4d8" if bus else "#3868a8", tex="flat"))
    plate.rotation_euler = (0, 0, ang)
    plate.location = (x, y, 0)
    letter = box(-0.06, -0.14, 2.38, 0.06, 0.14, 2.82, mat("#202020" if bus else "#e8e4d8", tex="flat"))
    letter.rotation_euler = (0, 0, ang)
    letter.location = (x, y, 0)


@kind
def dt_stop(part="X_W", bus=True, seed=0):
    before = set(bpy.data.objects)
    g, origin = STRIPS[part]
    F = Sub(Frame("SW"), g)
    pave = gmat("#a09e96", "concrete")
    # a low kerbed platform under the building, so it does not stand on the asphalt
    F.box(1.0, 0.0, 0.0, 15.0, 2.6, 0.15, pave)
    F.box(1.0, 2.45, 0.0, 15.0, 2.65, 0.2, mat(KERB, tex="flat"))
    if bus:
        bus_pavilion(F, 4.0, 11.0, 0.3, 2.0, seed)
        sign_post(F, 13.0, 2.2, True)
        # litter bin and a lamp
        x, y = F.pt(2.6, 1.6)
        cyl(x, y, 0.15, 0.95, 0.28, mat("#4c5c48", tex="metal"), n=8)
        x, y = F.pt(1.6, 2.0)
        cyl(x, y, 0.15, 6.0, 0.12, mat("#9c988e", tex="panel"), n=8, r1=0.08)
        kit.ball(x, y, 6.05, 0.25, mat("#e8e0c0", emit=1.5, tex="flat"), sz=0.6)
    else:
        loading_shed(F, 4.0, 11.5, 0.2, 2.6, seed)
        sign_post(F, 13.0, 2.2, False)
        railing(F, 11.8, 15.0, 2.3)
        rnd = random.Random(seed)
        for k in range(2):
            x, y = F.pt(2.0 + k * 1.1, 1.0 + rnd.random() * 0.6)
            box(x - 0.45, y - 0.45, 0.15, x + 0.45, y + 0.45, 0.95, mat("#7c6040", tex="wood"))
    _shift(new_objs(before), -origin[0], -origin[1])


@kind
def waypoint(part="X_W"):
    """Road waypoint: a gravel lay-by along the road side with striped concrete bollards and a blue road sign,
    with a strip of company colour under it. (Bollards alone, one pixel each, could not be found at 1x.)"""
    before = set(bpy.data.objects)
    g, origin = STRIPS[part]
    F = Sub(Frame("SW"), g)
    white, black = mat("#e4e2da", tex="flat"), mat("#262626", tex="flat")
    F.box(0.4, 0.5, 0.0, 15.6, 2.9, 0.05, gmat("#8c7c62", "gravel"))
    F.box(0.4, 0.4, 0.0, 15.6, 0.56, 0.09, gmat("#6e6250", "gravel"))
    for k in range(6):
        u = 1.3 + k * 2.68
        x, y = F.pt(u, 0.95)
        cyl(x, y, 0.0, 0.6, 0.2, white, n=8, r1=0.18)
        cyl(x, y, 0.6, 0.85, 0.18, black, n=8)
        cyl(x, y, 0.85, 1.1, 0.18, white, n=8, r1=0.14)
    # the sign stands across the road's direction, so one of its faces is always towards the viewer
    u, v = 8.0, 1.6
    pole = mat("#77776f", rough=0.5, metal=0.4, tex="metal")
    for dv in (-0.75, 0.75):
        x, y = F.pt(u, v + dv)
        cyl(x, y, 0.0, 4.1, 0.09, pole, n=6)
    F.box(u - 0.07, v - 1.35, 2.35, u + 0.07, v + 1.35, 4.15, white)
    F.box(u - 0.1, v - 1.18, 2.52, u + 0.1, v + 1.18, 3.98, mat("#2350a0", tex="flat", emit=0.001))
    F.box(u - 0.13, v - 0.8, 3.1, u + 0.13, v + 0.8, 3.4, white)
    F.box(u - 0.09, v - 1.35, 1.7, u + 0.09, v + 1.35, 2.2, mat("#ff00ff", tex="flat"))
    _shift(new_objs(before), -origin[0], -origin[1])


@kind
def oneway(axis="x", way=1):
    """Worn white paint on the asphalt, around the tile centre (the sprite origin): way = +1 / -1:
    arrows towards +x/+y or -x/-y, one per lane; 0: both ways closed (lines and no-entry marks)."""
    paint = gmat("#d4d4c8", "asphalt")
    red = gmat("#b83828", "asphalt")
    obs = []

    def poly(pts, z, m):
        me = bpy.data.meshes.new("paint")
        me.from_pydata([(x, y, z) for x, y in pts], [], [tuple(range(len(pts)))])
        me.materials.append(m)
        ob = bpy.data.objects.new("paint", me)
        bpy.context.scene.collection.objects.link(ob)
        obs.append(ob)

    def P(a, b):           # a along the road, b across, from the tile centre
        return (a, b) if axis == "x" else (b, a)
    if way:
        for lane, a0 in ((-2.6, -1.5), (2.6, 1.5)):
            s = way
            shaft = [P(a0 - s * 2.6, lane - 0.3), P(a0 + s * 0.6, lane - 0.3), P(a0 + s * 0.6, lane + 0.3), P(a0 - s * 2.6, lane + 0.3)]
            head = [P(a0 + s * 0.6, lane - 0.95), P(a0 + s * 2.4, lane), P(a0 + s * 0.6, lane + 0.95)]
            poly(shaft, 0.02, paint)
            poly(head, 0.02, paint)
    else:
        poly([P(-7.5, -0.3), P(7.5, -0.3), P(7.5, 0.3), P(-7.5, 0.3)], 0.02, paint)   # solid centre line
        for a, b in ((-3.0, -3.2), (3.0, 3.2)):            # no-entry discs painted on each lane
            n = 16
            poly([P(a + 1.3 * math.cos(2 * math.pi * k / n), b + 1.3 * math.sin(2 * math.pi * k / n)) for k in range(n)], 0.02, red)
            poly([P(a - 0.25, b - 0.85), P(a + 0.25, b - 0.85), P(a + 0.25, b + 0.85), P(a - 0.25, b + 0.85)], 0.03, paint)


@site.apart
def build(kind, **kw):
    KINDS[kind](**kw)
