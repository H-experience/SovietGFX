"""Soviet concrete tunnel portals for rail, road, monorail and maglev.

Local frame: u from the open tile edge (0) towards the hill (16), v across. The entrance tile rises one level
along u.

How OpenTTD draws it (tunnelbridge_cmd.cpp DrawTile_TunnelBridge): the ground sprite, then vehicles and wires, then
the roof sprite (its origin at (15, 15)) over them. A vehicle stays visible until its centre is 12 units into a tunnel
that runs away from the viewer (NE, NW) and 8 units into one that runs towards him (SE, SW); a full-length one then
reaches from 8 to 16 or from 4 to 12. So the portal stands at PORTAL_U < 8 or about 5: at 10.5, as before, trains
vanished while still 2.5 m outside.

- The ground sprite holds the whole scene: hillside, cutting, track or road, portal, mouth and mound. So no seam can
  show between the two sprites.
- The roof sprite repeats what lies between the viewer and a vehicle: the mound, the lintel and the near pier (never
  the far pier, which stands behind the vehicle), or for SE / SW the whole headwall with its mound.

The earth is the game's own ground: surface() maps the climate's painted ground sprite onto the hillside, the floor of
the cutting and the mound (an emission material, so its colours come out exactly as painted), and shades the mound's
slopes with the ground's own slope light (terrain_gen.slope_light). Repaint the ground and the portals must be
rendered again.

COVER (None, "tundra", "snow", "steppe", "desert") and GUIDEWAY (None or a function drawing the monorail / maglev track
in the frame) are set by climate_infra.build() and infra_mono.wrap() around a build.
"""
import json
import math
import os
import bpy
import kit
from kit import mat
from models import site
from models.infra import TILE, LEVEL, new_objs, KINDS, kind
from models.infra_bld import Frame
from models.town import _shift

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
FACING_VIEWER = ("NE", "NW")      # tunnel runs away from the viewer: the mouth faces us
MAPS = {"NE": lambda u, v: (TILE - u, v), "SE": lambda u, v: (v, u),
        "SW": lambda u, v: (u, v), "NW": lambda u, v: (v, TILE - u)}
SLOPE = {"NE": 12, "SE": 6, "SW": 3, "NW": 9}
PORTAL_U = {"NE": 7.5, "NW": 7.5, "SE": 5.0, "SW": 5.0}

COVER, GUIDEWAY = None, None
# cover -> (flat ground sprite, cap of the lit slopes: terrain_gen.LIT_CAP of that ground)
GROUND = {None: (3981, None), "tundra": (103981, None), "snow": (4550, 0.17), "steppe": (203981, 0.42),
          "desert": (204550, 0.42)}


class Shape:
    """Sizes of a portal: mouth (m0, m1) wide and `open` high, wall top, level part of the wall, cutting walls."""
    def __init__(self, road, guideway):
        if road:
            self.m0, self.m1, self.open, self.top = 2.7, 13.3, 5.0, 6.2
            self.c0, self.c1, self.w0, self.w1 = 1.9, 14.1, 1.9, 14.1
        else:
            self.m0, self.m1, self.open, self.top = 4.5, 11.5, 5.2, 6.5
            if guideway:
                self.open, self.top = 5.8, 7.0
            self.c0, self.c1, self.w0, self.w1 = 3.3, 12.7, 3.3, 12.7
        self.arch = 1.5 if road else 1.9           # height of the arch over its springing line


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
    return _outward(kit.mesh(verts, faces, m, name))


def _outward(ob):
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def plate(F, u0, u1, outline, m, name="plate"):
    """A slab across the tunnel: the (v, z) outline (it may be concave) between u0 and u1."""
    n = len(outline)
    verts = [(*F.pt(u, v), z) for u in (u0, u1) for v, z in outline]
    faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    faces += [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    return _outward(kit.mesh(verts, faces, m, name))


# ---------------------------------------------------------------- earth

_ground_mats = {}


def _ground_mat(sid):
    """(material, meta of the 4x sprite) showing ground sprite sid as it is, times the colour attribute "light"."""
    if sid not in _ground_mats:
        base = os.path.join(ROOT, "sprites", "soviet")
        meta = json.load(open(os.path.join(base, "meta", "%d.json" % sid)))["z4"]
        m = bpy.data.materials.new("ground%d" % sid)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        em = nt.nodes.new("ShaderNodeEmission")
        im = nt.nodes.new("ShaderNodeTexImage")
        im.image = bpy.data.images.load(os.path.join(base, "z4", "%d.png" % sid))
        im.interpolation = "Closest"
        im.extension = "EXTEND"
        at = nt.nodes.new("ShaderNodeAttribute")
        at.attribute_name = "light"
        mix = nt.nodes.new("ShaderNodeVectorMath")
        mix.operation = "MULTIPLY"
        nt.links.new(im.outputs["Color"], mix.inputs[0])
        nt.links.new(at.outputs["Vector"], mix.inputs[1])
        nt.links.new(mix.outputs[0], em.inputs["Color"])
        nt.links.new(em.outputs[0], out.inputs["Surface"])
        _ground_mats[sid] = (m, meta[:4])
    return _ground_mats[sid]


def _light(nx, ny, nz, cap):
    """terrain_gen.slope_light for a surface normal: exaggerated, softened on the shaded side."""
    s = math.sqrt(1.0 + 0.35 ** 2 + 1.25 ** 2)
    rel = (nx * 1.0 + ny * 0.35 + nz * 1.25) / s / (1.25 / s) - 1.0
    rel = 0.6 * rel if rel < 0 else 1.5 * rel
    out = 1.0 + 4.4 * rel
    if out < 1:                                     # terrain_gen.shade_floor (SHADE_MAX, SHADE_P)
        d = 1 - out
        out = 1 - d / (1 + (d / 0.63) ** 4) ** 0.25
    else:
        cap = cap or 0.45                           # LIT_MAX
        out = 1 + cap * math.tanh((out - 1) / cap)
    return min(1.5, out)


def _unstretched(u, v, up, base, ax, ay, k):
    """Where the ground sprite takes the grass for a point `up` metres above the hill: at the place where the hill shows on
    screen what the mound shows there, so the blades keep their size on the steep mound (up to 1.4 they were pulled down
    it like hair). Past the tile's edge the pattern is mirrored, so it stays in one piece."""
    d = 0.0
    for _ in range(25):                             # move d metres along x and along y until the screen height is the same
        d = (-up * k + (base(u + d * (ax[0] + ax[1]), v) - base(u, v)) * k) / 2
    out = []
    for q in (u + d * (ax[0] + ax[1]), v + d * (ay[0] + ay[1])):
        t = (q - 0.9) % 28.4
        out.append(0.9 + (t if t < 14.2 else 28.4 - t))
    return out


def surface(F, sid, hgt, base, u0, u1, v0, v1, shade=lambda u, v: 1.0, keep=None, step=0.25, relight=True):
    """A height field z = hgt(u, v) over u0..u1, v0..v1 that shows ground sprite sid as it lies on base(u, v)."""
    m, (iw, ih, xo, yo) = _ground_mat(sid)
    cap = GROUND[COVER][1]
    k = 8.0 / LEVEL
    nu, nv = max(1, round((u1 - u0) / step)), max(1, round((v1 - v0) / step))
    us = [u0 + (u1 - u0) * i / nu for i in range(nu + 1)]
    vs = [v0 + (v1 - v0) * j / nv for j in range(nv + 1)]
    x0, y0 = F.pt(0, 0)
    ax = [b - a for a, b in zip((x0, y0), F.pt(1, 0))]
    ay = [b - a for a, b in zip((x0, y0), F.pt(0, 1))]

    def normal(h, u, v):
        e = 0.45
        du, dv = (h(u + e, v) - h(u - e, v)) / (2 * e), (h(u, v + e) - h(u, v - e)) / (2 * e)
        gx, gy = du * ax[0] + dv * ay[0], du * ax[1] + dv * ay[1]
        L = math.sqrt(gx * gx + gy * gy + 1)
        return -gx / L, -gy / L, 1 / L
    verts, uv, light = [], [], []
    for u in us:
        for v in vs:
            x, y = F.pt(u, v)
            verts.append((x, y, hgt(u, v)))
            # where the ground sprite shows this point (kept off its stair-stepped outline)
            cu, cv = min(max(u, 0.9), 15.1), min(max(v, 0.9), 15.1)
            if hgt is not base:
                cu, cv = _unstretched(u, v, hgt(u, v) - base(u, v), base, ax, ay, k)
            cx, cy = F.pt(cu, cv)
            sx, sy = 2.0 * (cy - cx), cx + cy - base(cu, cv) * k
            uv.append(((4 * sx + 4 - xo) / iw, 1.0 - (4 * sy - yo) / ih))
            f = shade(u, v)
            if relight:
                f *= (_light(*normal(hgt, u, v), cap) / _light(*normal(base, u, v), cap)) ** 0.6     # near the hill's own tone
            light.append(f)
    faces = []
    for i in range(nu):
        for j in range(nv):
            if keep and not keep((us[i] + us[i + 1]) / 2, (vs[j] + vs[j + 1]) / 2):
                continue
            a = i * (nv + 1) + j
            faces.append((a, a + 1, a + nv + 2, a + nv + 1))
    if not faces:
        return None
    ob = kit.mesh(verts, faces, m, "earth")
    layer = ob.data.uv_layers.new(name="g")
    col = ob.data.color_attributes.new("light", "FLOAT_COLOR", "POINT")
    for i, f in enumerate(light):
        col.data[i].color = (f, f, f, 1.0)
    for lp in ob.data.loops:
        layer.data[lp.index].uv = uv[lp.vertex_index]
    return ob


def _smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def wall_top(S, p, v):
    """Top of the earth behind the headwall at v: level over the mouth, then down along the wing walls to the hill."""
    if v < S.c0:
        t = (v - 0.3) / (S.c0 - 0.3)
    else:
        t = (15.7 - v) / (15.7 - S.c1)
    return terrain(p) + (S.top - terrain(p)) * min(1.0, max(0.0, t))


def mound(F, S, p, front):
    """Height function of the earth over the tunnel, meeting the hill at the tile's edges."""
    def h(u, v):
        if front:                                   # its far side is out of sight: keep the top level
            a = 1.0 - _smooth((u - 13.6) / 2.4)
        else:
            t = min(1.0, max(0.0, (u - p - 1.0) / (15.0 - p)))
            a = 1.0 - (0.45 * _smooth(t) + 0.55 * t)
        z = terrain(u)
        rise = max(0.0, wall_top(S, p, v) - terrain(p))
        rise = min(rise, max(0.0, S.top - z))
        return z + rise * a
    return h


# ---------------------------------------------------------------- the parts

def mouth_path(S):
    """The opening from its far foot over the arch to its near foot, (v, z)."""
    mid, half = (S.m0 + S.m1) / 2, (S.m1 - S.m0) / 2
    n = 14
    return [(S.m0, -0.1)] + [(mid - half * math.cos(math.pi * i / n), S.open - S.arch + S.arch * math.sin(math.pi * i / n))
                             for i in range(n + 1)] + [(S.m1, -0.1)]


def headwall(F, S, p, front, roof):
    """The concrete portal in the plane u = p .. p + 0.9. roof: only what may cover a vehicle in the mouth."""
    mc = mat("#aeaaa0", tex="panel")
    mk = mat("#c6c2b8", tex="panel")
    lo = terrain(p) - 0.12
    path = mouth_path(S)
    foot = [(S.w1 + 0.3, -0.1), (S.w1 + 0.3, lo), (15.7, lo)]           # the wings stand in the hill
    over = [(0.3, wall_top(S, p, 0.3) + 0.15), (S.c0, S.top + 0.15), (S.c1, S.top + 0.15), (15.7, wall_top(S, p, 15.7) + 0.15)]
    if front and roof:
        # over the mouth and beside it on the viewer's side; the far pier only above the springing line
        spring = S.open - S.arch
        arch = [q for q in path if q[1] >= spring - 1e-6]
        v_far = S.m0 - 0.9
        line = [(v_far, spring + 0.5), (S.m0, spring + 0.5)] + [q for q in arch if q[1] > spring + 0.5 or q[0] > 8] + [(S.m1, -0.1)] + foot
        t = (v_far - 0.3) / (S.c0 - 0.3)
        left = [] if v_far >= S.c0 else [(S.c0, S.top + 0.15)]
        z_far = wall_top(S, p, v_far) + 0.15
        outline = line + [over[3], over[2]] + left + [(v_far, z_far)]
        # the far wing stands in front of the mound, but in the ground sprite: leave its place open here
        plate(F, p + 0.05, p + 0.85, [(0.3, lo), (v_far + 0.05, lo), (v_far + 0.05, z_far), (0.3, over[0][1])], mc, "far").is_holdout = True
        q = [(0.25, wall_top(S, p, 0.25) + 0.12), (v_far + 0.05, z_far)]
        plate(F, p - 0.28, p + 1.08, q + [(v, z + 0.42) for v, z in reversed(q)], mc, "far").is_holdout = True
    else:
        outline = [(0.3, lo), (S.w0 - 0.3, lo), (S.w0 - 0.3, -0.1)] + path + foot + over[::-1]
    plate(F, p, p + 0.9, outline, mc, "headwall")
    # coping: level over the mouth, raking down the wings
    v0 = S.m0 - 0.9 if (front and roof) else 0.25
    pts = [(v, wall_top(S, p, v) + 0.12) for v in sorted({v0, S.c0, S.c1, 15.75}) if v >= v0]
    plate(F, p - 0.3, p + 1.1, pts + [(v, z + 0.42) for v, z in reversed(pts)], mk, "coping")
    if not front:
        return
    # a proud band round the arch, a cornice line, year stone and star over the mouth
    ring = [q for q in path if not roof or q[1] > S.open - S.arch + 0.5 or q[0] > 8]
    mid, zc = (S.m0 + S.m1) / 2, S.open - S.arch
    outer = [((v - mid) * (1 + 0.55 / ((S.m1 - S.m0) / 2)) + mid, z if z < zc else zc + (z - zc) * (1 + 0.5 / S.arch)) for v, z in ring]
    plate(F, p - 0.14, p + 0.05, ring + outer[::-1], mk, "ring")
    plate(F, p - 0.2, p + 0.04, [(mid - 0.42, S.open - 0.15), (mid - 0.55, S.open + 0.75), (mid + 0.55, S.open + 0.75), (mid + 0.42, S.open - 0.15)],
          mk, "keystone")
    star = []
    for i in range(10):
        r, a = (0.33 if i % 2 == 0 else 0.14), math.pi / 2 + i * math.pi / 5
        star.append((mid + r * math.cos(a), S.open + 0.34 + r * math.sin(a)))
    plate(F, p - 0.26, p - 0.18, star, mat("#a8281c", tex="flat"), "star")


def interior(F, S, p):
    """The dark: lining just inside the mouth and nothing to see behind it."""
    md = mat("#1a1a1a", tex="flat")
    F.box(p + 1.5, S.m0 - 0.6, -0.1, p + 1.7, S.m1 + 0.6, S.open + 0.4, md)
    F.box(p + 0.9, S.m0 - 0.6, -0.1, p + 1.5, S.m0 - 0.02, S.open + 0.4, mat("#3a3936", tex="flat"))


def track(F, S, p, road):
    """Track or road through the cutting: the plain tile's own geometry, with the climate's cover."""
    axis = F.along
    if road:
        from models import infra as I
        bits = 10 if axis == "x" else 5
        I.road(bits=bits)
        cover = lambda CI: CI.road_cover(COVER, bits, 0)
    elif GUIDEWAY:
        GUIDEWAY(F, p + 1.4)
        return
    else:
        from models import infra_rail as R
        R.track(tracks=(axis,))
        cover = lambda CI: CI.track_cover(COVER, (axis,), "all", 0)
    if COVER:
        from models import climate_infra as CI
        cover(CI)


def clip(F, objs, u1, v0, v1):
    """Cut meshes down to u < u1 and v0 < v < v1 of the frame."""
    import bmesh
    for ob in objs:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        for (u, v), (du, dv) in (((u1, 8), (1, 0)), ((0, v0), (0, -1)), ((0, v1), (0, 1))):
            a, b = F.pt(u, v), F.pt(u + du, v + dv)
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(*a, 0),
                                   plane_no=(b[0] - a[0], b[1] - a[1], 0), clear_outer=True)
        bm.to_mesh(ob.data)
        bm.free()


def cutting(F, S, p, sid):
    """Floor of the cutting in the hill's own ground, darker into the shade of the portal, and the retaining walls."""
    front = F.d in FACING_VIEWER
    surface(F, sid, lambda u, v: 0.0, lambda u, v: 0.0, 0.0, p + 1.5, S.w0, S.w1, step=0.5, relight=False,
            shade=lambda u, v: 1.0 - 0.45 * _smooth((u - p + 4.0) / 4.0) - 0.12 * _smooth((u - 1.0) / 3.0))
    mw, mk = mat("#a4a096", tex="panel"), mat("#bebab0", tex="panel")
    for v0, v1 in ((S.w0 - 0.5, S.w0), (S.w1, S.w1 + 0.5)):
        a, b = 1.2, p + 0.1
        prism(F, [(a, v0, -0.1, terrain(a) + 0.2), (b, v0, -0.1, terrain(b) + 0.45), (b, v1, -0.1, terrain(b) + 0.45),
                  (a, v1, -0.1, terrain(a) + 0.2)], mw, "wing")
        prism(F, [(a - 0.1, v0 - 0.08, terrain(a) + 0.18, terrain(a) + 0.36), (b, v0 - 0.08, terrain(b) + 0.43, terrain(b) + 0.62),
                  (b, v1 + 0.08, terrain(b) + 0.43, terrain(b) + 0.62), (a - 0.1, v1 + 0.08, terrain(a) + 0.18, terrain(a) + 0.36)],
              mk, "wing_coping")


@kind
def tunnel(d="NE", road=False, part="ground"):
    before = set(bpy.data.objects)
    F, p, front = TFrame(d), PORTAL_U[d], d in FACING_VIEWER
    S = Shape(road, GUIDEWAY)
    flat = GROUND[COVER][0]
    hill = flat + SLOPE[d]
    base = lambda u, v: terrain(min(max(u, 0.0), TILE))
    h = mound(F, S, p, front)
    contact = lambda u, v: 1.0 - 0.22 * (1.0 - _smooth((u - p - 1.0) / 1.2)) * (1 if h(u, v) - base(u, v) > 0.3 else 0)
    if part == "ground":
        # the hill beside the cutting, then the mound
        surface(F, hill, base, base, 0.0, p + 0.5, 0.0, S.w0 - 0.25, relight=False)
        surface(F, hill, base, base, 0.0, p + 0.5, S.w1 + 0.25, TILE, relight=False)
        cutting(F, S, p, flat)
        old = set(bpy.data.objects)
        track(F, S, p, road)
        clip(F, new_objs(old), p + 1.4, S.w0, S.w1)
        interior(F, S, p)
    surface(F, hill, h, base, p + 0.5, TILE, 0.0, TILE, shade=contact,
            keep=None if part == "ground" else (lambda u, v: h(u, v) - base(u, v) > 0.05))
    headwall(F, S, p, front, part != "ground")
    if part != "ground":
        _shift(new_objs(before), -15.0, -15.0)


@site.apart
def build(kind, **kw):
    KINDS[kind](**kw)
