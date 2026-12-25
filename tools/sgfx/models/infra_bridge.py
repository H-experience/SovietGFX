"""Soviet bridges: concrete beam bridge, steel truss (girder) bridge, steel arch bridge, and the
shared bridge heads (ramps and abutments) for rail and road.

Frame: t runs along the bridge, v across (v grows towards the viewer for both axes).
Middle pieces (tunnelbridge_cmd.cpp DrawBridgeMiddle): the rear sprite sits at the tile's north
corner at height bridge_z - 3 units, so the deck top is 3 units (BRIDGE_Z_START) above the
sprite origin; the front sprite sits 12 units further along v; pillar segments (one height
level each, growing down from the origin) sit at v = 12 (front) and v = 3 (back).
Heads sit at the tile's north corner at the tile's base height.
"""
import math
import bpy
from mathutils import Vector
import kit
from models import site
from kit import box, cyl, mat, rod, limb
from models.infra import TILE, LEVEL, gmat, new_objs, KINDS, kind, A, B, ASPHALT
from models.infra_bld import Frame
from models.infra_rail import SLEEPER, BALLAST, GAUGE, RAIL_SIDE, RAIL_TOP, SLEEPER_LEN, SLEEPER_W, BH, HALF_TOP, HALF_BOTTOM
from models.town import _shift
from models.infra_shade import shade

# bridge side faces darker than other infra (review L7: long spans still read pale next to OpenGFX)
BR_SIDE_X, BR_SIDE_Y = 0.42, 0.6

DECK_UP = 3 * LEVEL / 8          # deck top above the middle sprites' origin
# Middle pieces end (almost) exactly at the tile's edges along the bridge. OpenTTD does not order a
# bridge's front part against a vehicle on the next bridge tile (they are apart along both axes), so
# anything overhanging into that tile (we had 0.5 m, and pylon legs up to 0.75 m) was painted over or
# under a passing train depending on the redraw: parts of the bridge showed only while trains passed.
OV = 0.12
CONCRETE, CONCRETE2 = "#aca89e", "#8c887e"
STEEL = "#5c6466"
# Painted steel of the bridges that OpenTTD recolours by type (jobs with paint=True): magenta here, palettize.py turns
# it into the ramp 0x46-0x4F (red oxide) that PALETTE_TO_STRUCT_* map to another paint (docs/guide/alignment.md).
PAINT = "#ff00ff"


def paint_mat():
    """PAINT that is magenta to the camera only: in other rays it is dull steel, or the deck beside it turns pink."""
    m = bpy.data.materials.get("bridge_paint")
    if m is None:
        m = mat(PAINT, rough=0.6).copy()
        m.name = "bridge_paint"
        nt = m.node_tree
        inp = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"]
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs[6].default_value = (0.07, 0.07, 0.07, 1.0)
        if inp.is_linked:
            src = inp.links[0].from_socket
            nt.links.remove(inp.links[0])
            nt.links.new(src, mix.inputs[7])
        else:
            mix.inputs[7].default_value = tuple(inp.default_value)
        nt.links.new(nt.nodes.new("ShaderNodeLightPath").outputs["Is Camera Ray"], mix.inputs["Factor"])
        nt.links.new(mix.outputs[2], inp)
    return m


class BFrame(Frame):
    def __init__(self, axis, rev=False):
        self.d = axis
        if axis == "x":
            self.f = (lambda t, v: (TILE - t, v)) if rev else (lambda t, v: (t, v))
        else:
            self.f = (lambda t, v: (v, TILE - t)) if rev else (lambda t, v: (v, t))
        self.along = axis


def shear(objs, F, z0, z1, t_of):
    """Raise vertices by z0 + (z1 - z0) * t / 16 (t from the world position), level before t = 0
    (the meshes are cut there first, so what runs on past the head's outer edge stays flat)."""
    import bmesh
    x0, y0 = F.pt(0.0, 0.0)
    x1, y1 = F.pt(1.0, 0.0)
    for o in objs:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(x0, y0, 0.0),
                               plane_no=(x1 - x0, y1 - y0, 0.0))
        bm.to_mesh(o.data)
        bm.free()
    for o in objs:
        for vtx in o.data.vertices:
            t = t_of(vtx.co.x, vtx.co.y)
            vtx.co.z += z0 + (z1 - z0) * min(max(t, 0), 18) / TILE     # level before the head's outer edge
        o.data.update()


def cut_at_edge(objs, F, z=0.0, over=0.06):
    """Cut the track where the camera sees the tile's outer edge (t = 0): along the plane through that edge and the line of
    sight. The neighbour's own sprite ends there too, so straight track runs on without a gap, and a diagonal piece is not
    covered by the ramp's rails. z: height of the ground at that edge. over: how far it may reach past the edge, in metres (a quarter pixel, against a hairline)."""
    import bmesh
    x0, y0 = F.pt(-over, 0.0)
    x1, y1 = F.pt(-over, 1.0)
    edge = Vector((x1 - x0, y1 - y0, 0.0))
    sight = Vector((-1.0, -1.0, -math.sqrt(2.0) / math.tan(math.radians(60))))      # the camera of render.py (60 deg, 0, 135 deg)
    n = edge.cross(sight)
    xi, yi = F.pt(1.0, 0.0)
    if n.dot(Vector((xi - x0, yi - y0, 0.0))) > 0:             # n points away from the head
        n = -n
    for o in objs:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(x0, y0, z), plane_no=n, clear_outer=True)
        bm.to_mesh(o.data)
        bm.free()
        o.data.update()


def t_func(axis, rev):
    if axis == "x":
        return (lambda x, y: TILE - x) if rev else (lambda x, y: x)
    return (lambda x, y: TILE - y) if rev else (lambda x, y: y)


WOOD, WOOD_D, WOOD_L = "#7d5f3e", "#4f3a27", "#9a7c54"       # boards, tarred beams, new or worn boards
W0, W1 = 2.8, 13.2           # edges of the wooden deck (one front railing for rail and road, so one width)


def wood_deck(F, t0, t1, road):
    """The timber deck. Road: cross planks with running boards for the wheels between kerb beams. Track: the sleepers lie
    open on the stringers; a boarded walkway runs on either side of a gap that shows the beams below."""
    md, mw = mat(WOOD_D, tex="wood"), mat(WOOD, tex="wood")
    for v in (3.3, 5.6, 8.0, 10.4, 12.7):                                                   # stringers
        F.box(t0, v - 0.22, -1.0, t1, v + 0.22, -0.3, md)
    F.box(t0, W0 + 0.3, -1.06, t1, W1 - 0.3, -0.96, mat("#2e241b", tex="flat"))              # the dark under them
    F.box(t0, W1 - 0.06, -0.62, t1, W1 + 0.08, -0.1, mw)                                    # edge boards
    F.box(t0, W0 - 0.08, -0.62, t1, W0 + 0.06, -0.1, mw)
    tones = [mat(c, tex="wood") for c in (WOOD, "#876a45", "#745738", WOOD_L, "#7b5e40")]

    def boards(v0, v1, z, w=0.62):
        k = math.floor(t0 / w)
        while k * w < t1:
            a, b = max(k * w + 0.03, t0), min(k * w + w - 0.03, t1)
            if b - a > 0.05:
                F.box(a, v0, z - 0.14, b, v1, z, tones[(k * 7 + k * k) % 5])
            k += 1
    if road:
        F.box(t0, W0, -0.32, t1, W1, -0.12, md)
        boards(W0, W1, 0.0)
        for v in (4.55, 6.45, 9.55, 11.45):                                                 # running boards
            F.box(t0, v - 0.42, 0.0, t1, v + 0.42, 0.07, mat(WOOD_L, tex="wood"))
            F.box(t0, v - 0.02, 0.07, t1, v + 0.02, 0.075, mat(WOOD_D, tex="flat"))
        for v in (3.05, 12.95):
            F.box(t0, v - 0.14, 0.0, t1, v + 0.14, 0.3, md)
    else:
        for v0, v1 in ((W0, 4.5), (11.5, W1)):
            boards(v0, v1, 0.12)
        k = math.floor(t0 / 2.0)
        while k * 2.0 < t1:                                                                  # cross beams that carry them
            a, b = max(k * 2.0 + 0.8, t0), min(k * 2.0 + 1.2, t1)
            if b > a:
                F.box(a, W0, -0.3, b, W1, -0.02, md)
            k += 1


def deck_surface(F, road, t0=-OV, t1=TILE + OV, sides=(True, True), wood=False, track_t0=None):
    """Deck at top z = 0: slab, track or road, kerbs. Built flat (shear it for ramps). track_t0: the
    track (ballast, sleepers, rails) starts there instead, past the deck's end (bridge heads).
    Returns the objects of that track."""
    tt = t0 if track_t0 is None else min(t0, track_t0)
    if not wood:
        F.box(t0, 0.9, -0.7, t1, 15.1, -0.02, mat(CONCRETE, tex="panel"))
    if wood:
        wood_deck(F, t0, t1, road)
        if not road:
            # timber sleepers on two stringers, rails at the plain track's height (infra_rail.py)
            n = 16
            for kk in range(-2, n + 2):
                t = (kk + 0.5) * TILE / n
                if t0 - 0.3 <= t <= t1 + 0.3:
                    F.box(max(t - 0.22, t0), 8 - 2.5, BH - 0.2, min(t + 0.22, t1), 8 + 2.5, BH + 0.08,
                          mat("#4a3a2c" if kk % 3 else "#574634", tex="wood"))
            for v in (5.75, 10.25):                                      # guard timbers on the sleepers' ends
                F.box(t0, v - 0.12, BH + 0.08, t1, v + 0.12, BH + 0.2, mat(WOOD_D, tex="wood"))        # (dark: light ones looked like two more rails)
            before = set(bpy.data.objects)
            if tt < t0:                    # the plain track leading on (concrete sleepers on ballast)
                prism_ballast(F, tt, t0)
                plain_sleepers(F, tt, t0)
            track_rails(F, tt, t1)
            track = new_objs(before)
            for sgn in (-1, 1):
                c = 8 + sgn * GAUGE / 2
                F.box(t0, c - 0.25, -0.35, t1, c + 0.25, BH - 0.2, mat(WOOD_D, tex="wood"))
            return track
        return []
    if road:
        F.box(t0, A, -0.02, t1, B, 0.0, gmat(ASPHALT))
        for k in range(4):                      # each dash once: two boxes in one place render black
            s = 2.5 + (k - 1) * 8.0
            if t0 <= s <= t1 - 3.0:
                F.box(s, 7.92, 0.0, s + 3.0, 8.08, 0.006, gmat("#c8c8bc", "flat"))
        F.box(t0, 1.2, -0.02, t1, A, 0.18, mat("#8e8c84", tex="panel"))      # footpaths
        F.box(t0, B, -0.02, t1, 14.8, 0.18, mat("#8e8c84", tex="panel"))
    else:
        # the plain track's own geometry (infra_rail.py: ballast profile, sleeper pitch and size, rail
        # gauge and heights over the deck top), so rails run on and off the bridge without a step
        F.box(t0, 4.4, -0.02, t1, 11.6, 0.03, gmat(BALLAST, "gravel"))         # gravel trough bed
        before = set(bpy.data.objects)
        prism_ballast(F, tt, t1)
        plain_sleepers(F, tt, t1)
        track_rails(F, tt, t1)
        track = new_objs(before)
        F.box(t0, 1.2, -0.02, t1, 4.4, 0.12, mat("#8e8c84", tex="panel"))      # service walkways
        F.box(t0, 11.6, -0.02, t1, 14.8, 0.12, mat("#8e8c84", tex="panel"))
        return track
    return []


def plain_sleepers(F, t0, t1):
    """The plain track's concrete sleepers (pitch 16/12 m from the tile edge) between t0 and t1."""
    n = round(TILE / 1.33)
    for k in range(-2, n + 2):
        t = (k + 0.5) * TILE / n
        if t0 - 0.3 <= t <= t1 + 0.3:
            F.box(max(t - SLEEPER_W / 2, t0), 8 - SLEEPER_LEN / 2, BH - 0.12, min(t + SLEEPER_W / 2, t1),
                  8 + SLEEPER_LEN / 2, BH + 0.08, gmat(SLEEPER, "concrete"))


def track_rails(F, t0, t1):
    """Rails exactly as models/infra_rail.py rails(): side 0.24 wide BH+0.08..BH+0.26, head 0.20 wide."""
    for s in (-1, 1):
        c = 8 + s * GAUGE / 2
        F.box(t0, c - 0.12, BH + 0.08, t1, c + 0.12, BH + 0.26, mat(RAIL_SIDE, rough=0.7, metal=0.4, tex="metal"))
        F.box(t0, c - 0.10, BH + 0.26, t1, c + 0.10, BH + 0.28, gmat(RAIL_TOP, "flat"))


def prism_ballast(F, t0, t1):
    """The plain track's ballast bed: flat top HALF_TOP either side at BH, shoulders down to HALF_BOTTOM."""
    prof = [(8 - HALF_BOTTOM, 0.0), (8 - HALF_TOP, BH), (8 + HALF_TOP, BH), (8 + HALF_BOTTOM, 0.0)]
    verts = [(*F.pt(t, v), z) for t in (t0, t1) for v, z in prof]
    faces = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)[::-1], (0, 3, 2, 1), (4, 5, 6, 7)]
    o = kit.mesh(verts, faces, gmat(BALLAST, "gravel"), "ballast")
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(o.data)
    bm.free()
    return o


def parapet(F, v, t0=-OV, t1=TILE + OV, style="rail", wood=False):
    """Edge of the deck at v (0.9 or 15.1): concrete cornice and a steel railing (or timber)."""
    s = -1 if v < 8 else 1
    if wood:
        v = W0 if v < 8 else W1
        mw, ml = mat(WOOD, tex="wood"), mat(WOOD_L, tex="wood")
        F.box(t0, v - 0.09, 1.12, t1, v + 0.09, 1.3, ml)
        F.box(t0, v - 0.05, 0.62, t1, v + 0.05, 0.76, mw)
        k = math.floor(t0 / 2.0)
        while k * 2.0 <= t1:
            t = k * 2.0 + 1.0
            if t0 <= t - 0.12 and t + 0.12 <= t1:
                F.box(t - 0.12, v - 0.11, -0.7, t + 0.12, v + 0.11, 1.12, mw)
            k += 1
        return
    mc = mat(CONCRETE, tex="panel")
    F.box(t0, v - 0.35 if s > 0 else v - 0.05, -0.9, t1, v + 0.05 if s > 0 else v + 0.35, 0.3, mc)
    ms = mat(STEEL, rough=0.6, metal=0.4, tex="metal")
    vv = v - 0.15 * s
    F.box(t0, vv - 0.06, 1.05, t1, vv + 0.06, 1.15, ms)
    F.box(t0, vv - 0.04, 0.6, t1, vv + 0.04, 0.66, ms)
    k = math.floor(t0 / 2.0)
    while k * 2.0 <= t1:
        t = k * 2.0 + 1.0
        if t0 <= t <= t1:
            F.box(t - 0.06, vv - 0.06, 0.3, t + 0.06, vv + 0.06, 1.15, ms)
        k += 1


# ---------------------------------------------------------------- middle pieces

def concrete_beam(F):
    """Prestressed concrete box girder under the deck."""
    F.box(-OV, 3.6, -1.6, TILE + OV, 12.4, -0.7, mat(CONCRETE2, tex="panel"))


def haunch(F, v0, v1):
    """The concrete bridge's face girder: deep over the piers at the tile's ends, shallow in mid-span, in one curve."""
    n, mc = 20, mat(CONCRETE, tex="panel")
    ts = [-OV] + [TILE * i / n for i in range(n + 1)] + [TILE + OV]
    low = lambda t: -1.0 - 2.1 * (abs(min(max(t, 0.0), TILE) - 8.0) / 8.0) ** 1.8
    verts = [(*F.pt(t, v), z) for t in ts for v, z in ((v0, -0.6), (v1, -0.6), (v1, low(t)), (v0, low(t)))]
    faces = [(4 * i + a, 4 * i + (a + 1) % 4, 4 * i + 4 + (a + 1) % 4, 4 * i + 4 + a) for i in range(len(ts) - 1) for a in range(4)]
    m = len(verts)
    faces += [(0, 1, 2, 3), (m - 1, m - 2, m - 3, m - 4)]
    ob = kit.mesh(verts, faces, mc, "haunch")
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(ob.data)
    bm.free()
    for t in (4.0, 8.0, 12.0):                              # joints of the cast segments
        F.box(t - 0.05, v1 - 0.02, low(t) + 0.05, t + 0.05, v1 + 0.015, -0.6, mat("#77736a", tex="flat"))
    F.box(-OV, v0 - 0.02, -0.62, TILE + OV, v1 + 0.12, -0.5, mat("#77736a", tex="flat"))          # drip line under the cornice


GIRDER, GIRDER_L = "#5c6f7b", "#8c9ea8"


def plate_girder(F, v):
    """Riveted plate girder: a solid web from under the deck to breast height, with flanges, stiffeners and splice plates."""
    ms, ml = mat(GIRDER, rough=0.6, metal=0.2, tex="metal"), mat(GIRDER_L, rough=0.6, metal=0.2, tex="metal")
    s = 1 if v > 8 else -1
    F.box(-OV, v - 0.09, -1.75, TILE + OV, v + 0.09, 1.3, ms)
    F.box(-OV, v - 0.38, 1.3, TILE + OV, v + 0.38, 1.46, ml)                # flanges
    F.box(-OV, v - 0.36, -1.9, TILE + OV, v + 0.36, -1.75, ml)
    F.box(-OV, v - 0.15, 0.95, TILE + OV, v + 0.15, 1.3, mat("#677a86", rough=0.6, metal=0.2, tex="metal"))      # flange angles
    F.box(-OV, v - 0.15, -1.75, TILE + OV, v + 0.15, -1.4, mat("#677a86", rough=0.6, metal=0.2, tex="metal"))
    for k in range(8):                                                       # stiffeners; a splice plate in mid-span
        t = 1.0 + 2.0 * k
        F.box(t - 0.07, v - 0.3, -1.75, t + 0.07, v + 0.3, 1.3, ml)
    F.box(7.45, v - 0.13, -1.4, 8.55, v + 0.13, 0.95, mat("#6e818d", rough=0.6, metal=0.2, tex="metal"))
    if s < 0:                                                                # brackets to the cross beams, on the deck side
        for k in range(4):
            t = 1.0 + 4.0 * k
            F.box(t - 0.06, v + 0.1, 0.0, t + 0.06, v + 0.75, 0.5, ml)


def truss(F, v, front, h0=5.6, h1=5.6, col="#a4aaa8"):
    """Steel Warren truss along t at v, panels of 4 m (continuous over tiles); the top chord
    runs from h0 (t = 0) to h1 (t = 16)."""
    ms = paint_mat() if col == PAINT else mat(col, rough=0.6, metal=0.2, tex="metal")
    H = max(h0, h1)
    hh = lambda t: h0 + (h1 - h0) * min(max(t, 0.0), TILE) / TILE
    limb((F.pt(-OV, v)[0], F.pt(-OV, v)[1], 0.3), (F.pt(TILE + OV, v)[0], F.pt(TILE + OV, v)[1], 0.3), 0.27, 0.27, ms, n=4, smooth=False)
    limb((F.pt(-OV, v)[0], F.pt(-OV, v)[1], hh(-OV)), (F.pt(TILE + OV, v)[0], F.pt(TILE + OV, v)[1], hh(TILE + OV)), 0.28, 0.28, ms, n=4, smooth=False)
    for k in range(4):
        t0, t1 = k * 4.0, k * 4.0 + 4.0
        a = F.pt(t0, v)
        b = F.pt(t0 + 2.0, v)
        c = F.pt(t1, v)
        limb((a[0], a[1], 0.3), (b[0], b[1], hh(t0 + 2.0)), 0.19, 0.19, ms, n=4, smooth=False)
        limb((b[0], b[1], hh(t0 + 2.0)), (c[0], c[1], 0.3), 0.19, 0.19, ms, n=4, smooth=False)
        limb((b[0], b[1], 0.3), (b[0], b[1], hh(t0 + 2.0)), 0.12, 0.12, ms, n=4, smooth=False)
    if front:
        # portal bracing on top, across the deck
        for k in range(4):
            t = k * 4.0 + 2.0
            if hh(t) < 4.8:
                continue
            a, b = F.pt(t, 0.9), F.pt(t, 15.1)
            limb((a[0], a[1], hh(t)), (b[0], b[1], hh(t)), 0.14, 0.14, ms, n=4, smooth=False)
        for k in range(2):
            ta, tb = k * 8.0 + 2.0, k * 8.0 + 6.0
            if min(hh(ta), hh(tb)) < 4.8:
                continue
            a, b = F.pt(ta, 0.9), F.pt(tb, 15.1)
            limb((a[0], a[1], hh(ta)), (b[0], b[1], hh(tb)), 0.09, 0.09, ms, n=4, smooth=False)


def swept(pts, r, m, n=12):
    """One round tube swept through pts (mitred rings, smooth sides): no joints or beads. The ends stay open:
    they run into the next piece or a foot, and caps caught the light as bright bands at every tile joint."""
    P = [Vector(p) for p in pts]
    verts, faces = [], []
    side = None
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        if side is None:                                   # the tube lies in a vertical plane: a fixed side vector
            side = d.cross(Vector((0, 0, 1))).normalized()
        up = side.cross(d).normalized()
        for k in range(n):
            a = 2 * math.pi * k / n
            verts.append(p + side * (r * math.cos(a)) + up * (r * math.sin(a)))
    for i in range(len(P) - 1):
        for k in range(n):
            a, b = i * n + k, i * n + (k + 1) % n
            faces.append((a, b, b + n, a + n))
    ob = kit.mesh(verts, faces, m, "tube")
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(ob.data)
    bm.free()
    for poly in ob.data.polygons:
        poly.use_smooth = True
    return ob


# The tubular arch. The north and south pieces are the two halves of one arch: it springs from a bearing block
# at deck level T_FOOT from the bridge's end and is level when it reaches the next tile, so it meets the other
# half (bridges of two middle tiles) or the straight crown of the repeating middle pieces (longer ones).
T_FOOT, FOOT_Z, CROWN = 0.9, 0.55, 8.0
TUBE_R = 0.42


def tube_z(t, piece):
    """Height of the tube's axis over the deck at t (0..16) of a piece; None before the foot."""
    if piece == "middle":
        return CROWN
    d = t if piece == "north" else TILE - t                 # distance from the bridge's end
    if d < T_FOOT:
        return None
    a = min(1.0, (d - T_FOOT) / (TILE - T_FOOT))
    return FOOT_Z + (CROWN - FOOT_Z) * (1 - (1 - a) ** 2)


def tube(F, v, front, piece):
    """Tubular steel arch: one swept tube, its foot fixed on the deck, straight hangers every 2 m."""
    ms = paint_mat()
    md = mat("#565e60", rough=0.6, metal=0.4, tex="metal")
    if piece == "middle":
        ts = [-OV] + [k * 2.0 for k in range(9)] + [TILE + OV]
    else:
        n = 28
        ts = [T_FOOT + (TILE - T_FOOT) * i / n for i in range(n + 1)] + [TILE + OV]
        if piece == "south":
            ts = [TILE - t for t in reversed(ts)]
    pt = lambda t, z: (*F.pt(t, v), z)
    zz = lambda t: tube_z(min(max(t, 0.0), TILE), piece)
    swept([pt(t, zz(t)) for t in ts], TUBE_R, ms)
    # the tie girder at deck level that takes the arch's thrust
    # (it stops short of the tile's edge at the bridge's end: nothing may stick out into the head's tile)
    F.box(0.12 if piece == "north" else -OV, v - 0.16, 0.0,
          TILE - 0.12 if piece == "south" else TILE + OV, v + 0.16, 0.42, md)
    if piece != "middle":                                  # bearing block and base plate under the foot
        c = T_FOOT if piece == "north" else TILE - T_FOOT
        F.box(c - 0.75, v - 0.5, -0.5, c + 0.75, v + 0.5, 0.45, mat(CONCRETE, tex="panel"))
        F.box(c - 0.55, v - 0.42, 0.45, c + 0.55, v + 0.42, 0.62, md)
    for k in range(8):                                     # hangers with their sockets
        t = k * 2.0 + 1.0
        z = zz(t)
        if z is None or z < 1.9:
            continue
        x, y = F.pt(t, v)
        rod(x, y, 0.4, x, y, z - TUBE_R * 0.8, 0.08, ms)
        F.box(t - 0.12, v - 0.2, 0.42, t + 0.12, v + 0.2, 0.75, md)
        F.box(t - 0.14, v - 0.1, z - TUBE_R - 0.28, t + 0.14, v + 0.1, z - TUBE_R * 0.7, md)
    if front:                                              # wind bracing between the two arches
        for k in range(4):
            t = k * 4.0 + 2.0
            z = zz(t)
            if z is None or z < 5.4:
                continue
            a, b = F.pt(t, 0.6), F.pt(t, 15.4)
            limb((a[0], a[1], z), (b[0], b[1], z), 0.15, 0.15, ms, n=8)


PROFILE = {"north": (2.6, 8.0), "middle": (8.0, 8.0), "south": (8.0, 2.6)}       # cantilever truss heights


def arch(F, v):
    """Steel arch over the deck, one per tile, springing from the piers at the joints: two ribs with lacing between them,
    hangers and a tie girder."""
    ms = mat("#929ea3", rough=0.6, metal=0.1, tex="metal")
    md = mat("#78858b", rough=0.6, metal=0.2, tex="metal")
    n, foot = 16, 0.75
    span = TILE - 2 * foot
    out = lambda i: (*F.pt(foot + span * i / n, v), 0.35 + 5.6 * (1 - (2.0 * i / n - 1) ** 2))
    inn = lambda i: (*F.pt(foot + 0.9 + (span - 1.8) * i / n, v), 0.35 + 4.45 * (1 - (2.0 * i / n - 1) ** 2))
    for i in range(n):
        limb(out(i), out(i + 1), 0.3, 0.3, ms, n=4, smooth=False)
        limb(inn(i), inn(i + 1), 0.2, 0.2, ms, n=4, smooth=False)
    for i in range(1, n, 1):
        limb(out(i), inn(i + 1 if i % 2 else i - 1), 0.09, 0.09, md, n=4, smooth=False)
    F.box(-OV, v - 0.2, -0.25, TILE + OV, v + 0.2, 0.42, md)                       # tie girder
    for i in range(3, n - 2, 2):
        x, y, z = inn(i)
        limb((x, y, 0.4), (x, y, z), 0.09, 0.09, md, n=4, smooth=False)
    for t in (foot, TILE - foot):                                                  # bearing shoes over the piers
        F.box(t - 0.7, v - 0.42, -0.35, t + 0.7, v + 0.42, 0.62, md)


# Suspension bridge. The engine picks the middle pieces by their distance to the ends (tunnelbridge_cmd.cpp
# CalcBridgePiece): A next to the north end, B next to the south end, C / D by turns between them, in the middle E
# or, for total lengths 7, 11, 15, 19 ..., the plain concrete deck F (no pillars, no cable):
#   3 A E B    4 A C D B    5 A C F D B    6 A C D C D B    7 A C D E C D B    9 A C D C F D C D B
# So the pylons stand on the joints A|C, D|C, D|E, E|C, D|B, A|E, E|B and A|B (where the engine puts the pillars: the
# south end of A and D, the north end of B and C, both ends of E), and the cable is down at the deck at the joints
# C|D, C|F, F|D. A and B stand only at the bridge's ends: there the side span runs nearly straight, as real ones do, into
# an anchor block on the deck's edge, or its end would hang beside the bridge head as a hook in the air. F has no cable (other
# bridges use it too), so C and D end theirs in a steel clamp on the deck edge; at C|D the two halves make one, like the
# centre clamp of a real main span. (The other way round, as before, the cables ended in the air on both sides of F.)
# Each piece has its half of a pylon: (north end up?, south end up?).
SUSP = {"A": (False, True), "B": (True, False), "C": (True, False), "D": (False, True), "E": (True, True)}
SADDLE, LOW = 13.9, 0.3
ANCHOR_Z = -0.3              # where the side span's cable would reach the tile's edge, inside the anchor block


def anchor(F, v, t):
    """The concrete block at a bridge end (t = 0 or 16) that takes the main cable: a sloping face with the cable's
    steel collar, on a foot reaching down beside the deck."""
    mc, mh = mat(CONCRETE, tex="panel"), mat(CONCRETE2, tex="panel")
    s = 1 if t < 8 else -1
    p = lambda d: t + s * d
    v0, v1 = v - 0.6, v + 0.55
    prof = ((0.0, -1.5), (2.5, -1.5), (2.5, 0.75), (1.35, 1.75), (0.0, 1.75))
    n = len(prof)
    verts = [(*F.pt(p(d), vv), z) for vv in (v0, v1) for d, z in prof]
    faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    ob = kit.mesh(verts, faces, mc, "anchor")
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(ob.data)
    bm.free()
    F.box(min(p(0.0), p(1.4)), v0 - 0.04, 1.75, max(p(0.0), p(1.4)), v1 + 0.04, 1.93, mh)      # cap slab
    tile = "A" if t < 8 else "B"
    a, b = (F.pt(p(d), v) for d in (1.7, 2.45))                                                # the collar
    limb((*a, cable_z(p(1.7), tile)), (*b, cable_z(p(2.45), tile)), 0.4, 0.4, mat("#565e60", rough=0.6, metal=0.4, tex="metal"), n=10)


def cable_z(t, tile):
    """Height of the main cable over the deck at t: a parabola from pylon top to deck level (E: a sag)."""
    north, south = SUSP[tile]
    a = min(1.0, max(0.0, t / TILE))
    if north and south:
        return SADDLE - 5.5 * 4 * a * (1 - a)
    a = a if south else 1 - a
    if tile in "AB":
        return ANCHOR_Z + (SADDLE - ANCHOR_Z) * (0.7 * a + 0.3 * a * a)
    return LOW + (SADDLE - LOW) * a * a


def suspension(F, v, tile, front):
    ms = paint_mat()
    md = mat("#565e60", rough=0.6, metal=0.4, tex="metal")
    n = 24
    ts = [-OV] + [TILE * i / n for i in range(n + 1)] + [TILE + OV]
    if tile in "AB":                                       # it ends in the anchor block
        ts = [t for t in ts if (t if tile == "A" else TILE - t) > 1.3]
        anchor(F, v, 0.0 if tile == "A" else TILE)
    if tile in "CD":                                       # and here in the clamp
        ts = [t for t in ts if 0.4 < t < TILE + OV and (tile == "D" or t < TILE - 0.4) or (tile == "C" and t <= 0.4)]
        a, b = (TILE - 1.5, TILE) if tile == "C" else (0.0, 1.5)
        F.box(a, v - 0.42, -0.35, b, v + 0.42, 0.72, md)
        for u in (0.3, 0.75, 1.2):                         # its bolted straps
            c = a + (u if tile == "D" else 1.5 - u)
            F.box(c - 0.12, v - 0.5, -0.4, c + 0.12, v + 0.5, 0.86, mat("#6e777a", rough=0.6, metal=0.4, tex="metal"))
    swept([(*F.pt(t, v), cable_z(t, tile)) for t in ts], 0.24, ms)
    for k in range(8):                                     # hangers at the plain sleepers' rhythm, mid-way between posts
        t = k * 2.0 + 1.0
        z = cable_z(t, tile)
        if z > (3.2 if tile in "AB" else 1.8):
            x, y = F.pt(t, v)
            rod(x, y, 0.3, x, y, z, 0.07, ms)
    for up, sgn, edge in ((SUSP[tile][0], 1, 0.0), (SUSP[tile][1], -1, TILE)):
        if not up:
            continue

        def half(w, v0, z0, v1, z1, m):                    # a block of half length w, cut at the tile's edge
            F.box(min(edge, edge + sgn * w), v0, z0, max(edge, edge + sgn * w), v1, z1, m)
        k = 6
        for i in range(k):                                 # riveted steel leg, tapering
            z0, z1 = -2.5 + i * 16.3 / k, -2.5 + (i + 1) * 16.3 / k
            w = 1.05 - 0.1 * i
            half(w, v - w * 0.8, z0, v + w * 0.8, z1, ms)
        half(1.3, v - 1.05, -2.5, v + 1.05, 0.9, mat("#b4b0a6", tex="panel"))        # concrete plinth
        half(0.75, v - 0.55, 13.8, v + 0.55, 14.3, md)                               # saddle
        if front:
            half(0.55, 0.6, 12.3, 15.4, 13.4, ms)                                    # portal beam with haunches
            for va, vb in ((0.6, 2.4), (13.6, 15.4)):
                half(0.5, va, 11.4, vb, 12.3, ms)
            half(0.4, 0.6, 7.4, 15.4, 8.1, ms)                                       # lower strut
            if edge == 0.0:                                # the half whose outside faces the viewer
                F.box(0.5, 7.2, 12.5, 0.6, 8.8, 13.2, mat("#a8281c", tex="flat"))    # star plate


@kind
def bridge_mid(axis="x", road=False, style="concrete", part="rear", tile=None, piece="middle"):
    before = set(bpy.data.objects)
    F = BFrame(axis)
    wood = style == "wood"
    if part == "rear":
        deck_surface(F, road, wood=wood)
        if style != "girder":
            parapet(F, 0.9, wood=wood)
        if wood:
            for t in (4.0, 12.0):
                F.box(t - 0.32, W0 - 0.2, -1.5, t + 0.32, W1 + 0.2, -1.0, mat(WOOD_D, tex="wood"))      # cap beams on the bents
        if style == "concrete":
            concrete_beam(F)
        elif style == "girder":
            F.box(-OV, 1.6, -1.6, TILE + OV, 14.4, -0.7, mat(STEEL, rough=0.6, metal=0.4, tex="metal"))
            plate_girder(F, 0.75)
        elif style == "arch":
            F.box(-OV, 1.6, -1.4, TILE + OV, 14.4, -0.7, mat(STEEL, rough=0.6, metal=0.4, tex="metal"))
            arch(F, 0.6)
        elif style == "suspension":
            F.box(-OV, 1.6, -1.5, TILE + OV, 14.4, -0.7, mat(STEEL, rough=0.6, metal=0.4, tex="metal"))
            suspension(F, 0.6, tile, False)
        elif style == "cantilever":
            F.box(-OV, 1.6, -1.6, TILE + OV, 14.4, -0.7, mat(STEEL, rough=0.6, metal=0.4, tex="metal"))
            truss(F, 0.6, False, *PROFILE[piece], col=PAINT)
        elif style == "tubular":
            F.box(-OV, 1.6, -1.4, TILE + OV, 14.4, -0.7, mat(STEEL, rough=0.6, metal=0.4, tex="metal"))
            tube(F, 0.6, False, piece)
    elif part == "front":
        if style != "girder":
            parapet(F, 15.1, wood=wood)
        if wood:
            # the visible side of the trestle: edge stringer, cap ends and the struts from the bents to the deck
            mw, ml = mat(WOOD_D, tex="wood"), mat(WOOD, tex="wood")
            F.box(-OV, W1 - 0.45, -1.02, TILE + OV, W1 - 0.12, -0.6, ml)
            for t in (4.0, 12.0):
                F.box(t - 0.32, W1 - 0.4, -1.5, t + 0.32, W1 + 0.35, -1.0, mw)
                for d in (-1, 1):
                    limb((*F.pt(t + d * 0.2, W1 - 0.15), -2.95), (*F.pt(t + d * 2.9, W1 - 0.15), -1.0), 0.17, 0.17, ml, n=4, smooth=False)
        elif style == "concrete":
            haunch(F, 13.7, 14.6)
        elif style == "girder":
            plate_girder(F, 15.25)
        elif style == "arch":
            arch(F, 15.4)
        elif style == "suspension":
            suspension(F, 15.4, tile, True)
        elif style == "cantilever":
            truss(F, 15.4, True, *PROFILE[piece], col=PAINT)
        elif style == "tubular":
            tube(F, 15.4, True, piece)
    elif part == "pillar" and wood:
        # one level of two timber bents (t = 4 and 12): two posts, a diagonal and a waler; the engine shows only one of
        # them where the ground slopes, so each has to stand on its own half of the tile
        mw, ml = mat(WOOD_D, tex="wood"), mat(WOOD, tex="wood")
        for t in (4.0, 12.0):
            for v in (-1.35, 1.0):
                F.box(t - 0.25, v - 0.25, -LEVEL, t + 0.25, v + 0.25, 0.0, ml)
            limb((*F.pt(t + 0.28, -1.3), -LEVEL + 0.35), (*F.pt(t + 0.28, 0.95), -0.45), 0.1, 0.1, mw, n=4, smooth=False)
            F.box(t - 0.32, -1.7, -0.42, t + 0.32, 1.3, -0.05, mw)
        for v in (1.18,):                                  # a rail from bent to bent keeps them upright
            F.box(4.0, v - 0.07, -LEVEL * 0.62, 12.0, v + 0.07, -LEVEL * 0.62 + 0.22, mw)
    elif part == "pillar":
        # one level of a pier: a column under each deck edge line (drawn at v = 12 and v = 3)
        mc = mat(CONCRETE2, tex="panel")
        if tile is None:
            # Piers stand at the joints, under the ends of the spans (and where the engine cuts the sprite in two on a slope).
            # Cantilever and tubular bridges draw only one sprite per joint: the whole pier, at the tile's north end.
            for a, b in ((0.0, 2.3),) if piece == "joint" else ((0.0, 1.25), (TILE - 1.25, TILE)):
                F.box(a, -1.15, -LEVEL, b, 1.15, 0.0, mc)
                F.box(a, -1.17, -LEVEL + 0.02, b, 1.165, -LEVEL + 0.12, mat("#77736a", tex="flat"))      # the joint between two lifts
                F.box((a + b) / 2 - 0.05, 1.15, -LEVEL, (a + b) / 2 + 0.05, 1.17, 0.0, mat("#77736a", tex="flat"))
        else:                                              # suspension: half a pier under each half pylon
            north, south = SUSP[tile]
            mj = mat("#77736a", tex="flat")
            for up, a, b in ((north, 0.0, 1.5), (south, TILE, TILE - 1.5)):
                if up:
                    # from under the deck out to the pylon's plinth (v 14.35 to 16.45), which hung in the air beside a narrower pier
                    F.box(min(a, b), -1.3, -LEVEL, max(a, b), 4.42, 0.0, mc)
                    F.box(min(a, b), -1.32, -LEVEL + 0.02, max(a, b), 4.435, -LEVEL + 0.12, mj)
    objs = new_objs(before)
    if part == "front":
        _shift(objs, *((0.0, -12.0) if axis == "x" else (-12.0, 0.0)))
    elif part == "pillar":
        _shift(objs, *((0.0, -12.0 + 12.0) if axis == "x" else (0.0, 0.0)))
    if part in ("rear", "front"):
        for o in objs:
            for vtx in o.data.vertices:
                vtx.co.z += DECK_UP
            o.data.update()
    shade(objs, side_x=BR_SIDE_X, side_y=BR_SIDE_Y)


# ---------------------------------------------------------------- heads

@kind
def bridge_head(axis="x", south=False, sloped=False, road=False, wood=False):
    """Bridge head: south = the end where the bridge runs back towards the north (t reversed);
    sloped = the head tile is inclined (deck level, ground falling under it), else the deck
    ramps up over flat ground."""
    before = set(bpy.data.objects)
    F = BFrame(axis, rev=south)
    tf = t_func(axis, south)
    # The head is a sortable sprite drawn after the neighbouring tile's ground sprite: anything past
    # the outer tile edge or below the ground there would cover the plain track or road it joins.
    track = deck_surface(F, road, 0.0, 16.5, wood=wood, track_t0=-1.4) or []      # (infra_mono.py's own deck returns none)
    parapet(F, 0.9, 0.0, 16.5, wood=wood)
    parapet(F, 15.1, 0.0, 16.5, wood=wood)
    deck = new_objs(before)
    b2 = set(bpy.data.objects)
    if road:
        # the road's asphalt runs on half a metre past the outer edge (no seam at the tile outline)
        F.box(-0.5, A, -0.024, 0.2, B, -0.004, gmat(ASPHALT))     # (ends under the deck: no shared face)
    if sloped:
        for o in new_objs(b2):
            for vtx in o.data.vertices:
                vtx.co.z += LEVEL
            o.data.update()
    if sloped:
        for o in deck:
            for vtx in o.data.vertices:
                vtx.co.z += LEVEL
            o.data.update()
    else:
        shear(deck, F, 0.0, LEVEL, tf)
    # at the far edge (north heads) the neighbour's sprite ends two 4x pixels short of the line: reach half a metre further
    cut_at_edge(track, F, LEVEL if sloped else 0.0, 0.06 if south else 0.6)
    # substructure: side walls under the deck edges down to the ground, abutment at the bridge end
    mc = mat(CONCRETE2, tex="panel")
    from models.infra_tunnel import prism
    gz = (lambda t: LEVEL * (1 - t / TILE)) if sloped else (lambda t: 0.0)
    dz = (lambda t: LEVEL) if sloped else (lambda t: LEVEL * t / TILE)
    if wood:
        # an open timber trestle under the ramp: bents where the deck is high enough, braced, with a boarded end wall
        mw, ml = mat(WOOD_D, tex="wood"), mat(WOOD, tex="wood")
        t = 3.5
        while t < 14.0:
            top, bot = dz(t) - 1.0, gz(t) - 0.3
            if top - bot > 0.7:
                for v in (W0 + 0.3, 6.0, 10.0, W1 - 0.3):
                    F.box(t - 0.22, v - 0.22, bot, t + 0.22, v + 0.22, top, ml)
                if top - bot > 1.4:
                    limb((*F.pt(t + 0.25, W1 - 0.3), bot + 0.3), (*F.pt(t + 0.25, 10.0), top - 0.2), 0.09, 0.09, mw, n=4, smooth=False)
                    limb((*F.pt(t + 0.25, W0 + 0.3), bot + 0.3), (*F.pt(t + 0.25, 6.0), top - 0.2), 0.09, 0.09, mw, n=4, smooth=False)
                F.box(t - 0.28, W0 - 0.1, top - 0.36, t + 0.28, W1 + 0.1, top, mw)          # cap beam
            t += 3.0
        ts = [t for t in (3.5, 6.5, 9.5, 12.5) if dz(t) - gz(t) > 2.0]
        for v in (W0 + 0.3, W1 - 0.05):                                                 # braces along both sides
            for ta, tb in zip(ts, ts[1:]):
                limb((*F.pt(ta, v), gz(ta) + 0.2), (*F.pt(tb, v), dz(tb) - 1.3), 0.09, 0.09, mw, n=4, smooth=False)
        k, z = 0, gz(16.0) - 0.3                                                       # end wall: squared logs, one on the other
        while z < LEVEL - 1.05:
            F.box(14.9, W0 + 0.05 * (k % 2), z, 16.0, W1 - 0.05 * (k % 2), min(z + 0.4, LEVEL - 1.0) - 0.05, ml if k % 2 else mw)
            z += 0.4
            k += 1
    else:
        for v0, v1 in ((1.0, 1.5), (14.5, 15.0)):
            prism(F, [(0.0, v0, gz(0.0) - 0.3, dz(0.0) - 0.6), (15.0, v0, gz(15.0) - 0.3, dz(15.0) - 0.6),
                      (15.0, v1, gz(15.0) - 0.3, dz(15.0) - 0.6), (0.0, v1, gz(0.0) - 0.3, dz(0.0) - 0.6)], mc, "wall")
    if not wood:
        F.box(14.6, 0.9, gz(16.0) - 0.3, 16.0, 15.1, LEVEL - 0.6, mat(CONCRETE, tex="panel"))  # abutment
        F.box(15.6, 1.4, LEVEL - 1.2, 16.0, 14.6, LEVEL - 0.6, mat("#3c3c3c", tex="flat"))         # bearing shelf
    # lift whatever lies under the ground near the outer edge (slab underside, wall feet) up to it
    for o in new_objs(before):
        for vtx in o.data.vertices:
            t = tf(vtx.co.x, vtx.co.y)
            if t < 4.0:
                vtx.co.z = max(vtx.co.z, gz(max(t, 0.0)) - 0.03)     # (just under the deck top: no flipped faces)
        o.data.update()
    shade(new_objs(before), side_x=BR_SIDE_X, side_y=BR_SIDE_Y)


@site.apart
def build(kind, **kw):
    KINDS[kind](**kw)
