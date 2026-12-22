"""Soviet concrete tunnel portals for rail and road.

Local frame: u from the open tile edge (0) towards the hill (16), v across. The entrance tile
rises one level along u. The ground sprite holds the cutting (track or road, wing walls, the
portal piers and the dark mouth); the roof sprite (drawn over vehicles, origin at (15, 15))
holds what must cover a train inside the mouth: the lintel, the coping, the star and the earth
on top. For portals facing away from the viewer the whole headwall goes in the roof sprite.
"""
import math
import random
import bpy
import kit
from kit import box, mat
from models.infra import TILE, LEVEL, gmat, new_objs, KINDS, kind, poly
from models.infra_bld import Frame
from models.town import _shift

FACING_VIEWER = ("NE", "NW")      # tunnel runs away from the viewer: the mouth faces us
MAPS = {"NE": lambda u, v: (TILE - u, v), "SE": lambda u, v: (v, u),
        "SW": lambda u, v: (u, v), "NW": lambda u, v: (v, TILE - u)}

PORTAL_U, OPEN_TOP, WALL_TOP = 10.5, 5.2, 6.8


class TFrame(Frame):
    def __init__(self, d):
        self.d, self.f = d, MAPS[d]
        x0, y0 = self.f(0, 0)
        x1, y1 = self.f(1, 0)
        self.along = "x" if abs(x1 - x0) > abs(y1 - y0) else "y"


def terrain(u):
    return LEVEL * u / TILE


def prism(F, pts_uvz, m, name="prism"):
    """A closed solid from a list of (u, v, z) bottom points extruded to given tops:
    pts_uvz = [(u, v, z_bottom, z_top), ...] around the outline."""
    n = len(pts_uvz)
    verts = []
    for (u, v, zb, zt) in pts_uvz:
        x, y = F.pt(u, v)
        verts.append((x, y, zb))
    for (u, v, zb, zt) in pts_uvz:
        x, y = F.pt(u, v)
        verts.append((x, y, zt))
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    ob = kit.mesh(verts, faces, m, name)
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def cutting(F, road):
    """Floor of the cutting and the retaining walls along it."""
    from models.infra_rail import Mesh, SLEEPER, BALLAST, BH, GAUGE, RAIL_SIDE, RAIL_TOP, SLEEPER_LEN, SLEEPER_W
    from models.infra import ASPHALT, A, B
    out = []
    before = set(bpy.data.objects)
    if road:
        F.box(-1.0, A, -0.02, PORTAL_U + 2.0, B, 0.0, gmat(ASPHALT))
        F.box(-1.0, 1.6, -0.03, PORTAL_U + 2.0, A, -0.01, gmat("#7c7464", "gravel"))
        F.box(-1.0, B, -0.03, PORTAL_U + 2.0, 14.4, -0.01, gmat("#7c7464", "gravel"))
        for k in range(4):
            a = 0.5 + k * 4.0
            if a < PORTAL_U:
                F.box(a, 7.92, 0.0, a + 2.0, 8.08, 0.006, gmat("#c8c8bc", "flat"))
    else:
        F.box(-1.0, 1.6, -0.02, PORTAL_U + 2.0, 14.4, 0.0, gmat("#5a544a", "gravel"))
        F.box(-1.0, 5.6, 0.0, PORTAL_U + 2.0, 10.4, BH, gmat(BALLAST, "gravel"))
        n = 12
        for k in range(-1, n + 1):
            u = (k + 0.5) * TILE / n
            if u > PORTAL_U + 1.5:
                break
            F.box(u - SLEEPER_W / 2, 8 - SLEEPER_LEN / 2, BH - 0.12, u + SLEEPER_W / 2, 8 + SLEEPER_LEN / 2, BH + 0.08,
                  gmat(SLEEPER, "concrete"))
        for s in (-1, 1):
            c = 8 + s * GAUGE / 2
            F.box(-1.4, c - 0.12, BH + 0.08, PORTAL_U + 2.0, c + 0.12, BH + 0.26, mat(RAIL_SIDE, rough=0.7, metal=0.4, tex="metal"))
            F.box(-1.4, c - 0.10, BH + 0.26, PORTAL_U + 2.0, c + 0.10, BH + 0.28, gmat(RAIL_TOP, "flat"))
    # retaining walls: their tops follow the ground and rise to the portal
    mw = mat("#a09c92", tex="panel")
    for v0, v1 in ((0.9, 1.6), (14.4, 15.1)):
        prism(F, [(1.0, v0, -0.1, terrain(1.0) + 0.3), (PORTAL_U, v0, -0.1, terrain(PORTAL_U) + 1.2),
                  (PORTAL_U, v1, -0.1, terrain(PORTAL_U) + 1.2), (1.0, v1, -0.1, terrain(1.0) + 0.3)], mw, "wing")
    return new_objs(before)


def headwall(F, road, lintel_only=None):
    """Concrete portal: piers beside the mouth (lintel_only False), or the parts above the
    opening (lintel_only True), or everything (None)."""
    before = set(bpy.data.objects)
    mc = mat("#b0aca2", tex="panel")
    u0, u1 = PORTAL_U, PORTAL_U + 1.0
    m0, m1 = (4.6, 11.4) if not road else (3.0, 13.0)      # mouth
    if lintel_only is not True:
        F.box(u0, 0.6, 0, u1, m0, OPEN_TOP, mc)
        F.box(u0, m1, 0, u1, 15.4, OPEN_TOP, mc)
        # dark mouth and the first metres of the tube (only seen from the mouth side)
        if lintel_only is False:
            F.box(u0 + 0.3, m0, 0, TILE + 0.5, m1, OPEN_TOP, mat("#0c0c0c", tex="flat"))
        # pilasters framing the mouth
        for a in (m0 - 0.6, m1):
            F.box(u0 - 0.25, a, 0, u0, a + 0.6, OPEN_TOP, mc)
    if lintel_only is not False:
        # arch: the opening's top corners are filled in steps (a flattened arch), then the lintel
        steps = 6
        for i in range(steps):
            t = (i + 0.5) / steps
            z = OPEN_TOP - 1.4 + 1.4 * math.sin(t * math.pi / 2)
            w = (m1 - m0) / 2 * (1 - math.cos(t * math.pi / 2)) * 0.35
            F.box(u0, m0, z, u1, m0 + 0.6 + w * 2, OPEN_TOP, mc)
            F.box(u0, m1 - 0.6 - w * 2, z, u1, m1, OPEN_TOP, mc)
        F.box(u0, 0.6, OPEN_TOP, u1, 15.4, WALL_TOP, mc)
        F.box(u0 - 0.3, 0.4, WALL_TOP, u1 + 0.2, 15.6, WALL_TOP + 0.35, mat("#c4c0b6", tex="panel"))   # coping
        F.box(u0 - 0.06, 6.6, OPEN_TOP + 0.35, u0, 9.4, WALL_TOP - 0.25, mat("#8c887e", tex="panel"))  # date panel
        F.box(u0 - 0.1, 7.5, OPEN_TOP + 0.5, u0 - 0.06, 8.5, WALL_TOP - 0.4, mat("#c02818", tex="flat"))  # star
        # earth over the portal, falling back to the hill level at the far edge
        mg = gmat("#4c6430", "grass")
        prism(F, [(u1 - 0.2, -0.4, terrain(u1) - 0.5, WALL_TOP + 0.3), (TILE + 0.4, -0.4, terrain(TILE) - 0.5, LEVEL + 0.4),
                  (TILE + 0.4, 16.4, terrain(TILE) - 0.5, LEVEL + 0.4), (u1 - 0.2, 16.4, terrain(u1) - 0.5, WALL_TOP + 0.3)],
              mg, "mound")
        rnd = random.Random(3)
        for k in range(7):
            u, v = rnd.uniform(u1 + 0.5, 15.5), rnd.uniform(1, 15)
            top = WALL_TOP + 0.3 + (LEVEL + 0.4 - WALL_TOP - 0.3) * (u - u1 + 0.2) / (TILE + 0.6 - u1)
            x, y = F.pt(u, v)
            kit.ball(x, y, top + 0.3, rnd.uniform(0.5, 0.9), gmat("#3c5428", "grass"), sz=0.7)
    return new_objs(before)


@kind
def tunnel(d="NE", road=False, part="ground"):
    before = set(bpy.data.objects)
    F = TFrame(d)
    if part == "ground":
        cutting(F, road)
        headwall(F, road, lintel_only=False if d in FACING_VIEWER else None) if d in FACING_VIEWER else None
        if d not in FACING_VIEWER:
            pass
    else:
        headwall(F, road, lintel_only=True if d in FACING_VIEWER else None)
        objs = new_objs(before)
        _shift(objs, -15.0, -15.0)


def build(kind, **kw):
    KINDS[kind](**kw)
