"""Soviet canal locks: cast-concrete chamber walls with a light coping (as our canal edges), steel
lift gate between two gate towers at the lower end, open mitre gates at the upper end, bollards,
ladders, lamp posts, a control cabin.

OpenTTD (water_land.h _lock_display_data): a lock is three tiles, lower (flat), middle (inclined),
upper (flat, one level up); per tile a rear wall (sprite at the tile's north corner) and a front
wall (sprite at (0, 15) for X locks, (15, 0) for Y locks), both at the tile's base height. The
water is the ground sprite under them (our water area), so these sprites hold no water.

Frame: t along the lock from the downstream end (0) to the upstream end (16) of the tile, v across
(0 = the rear edge, 16 = the front edge, towards the viewer). dir = the direction of the upper end.
"""
import math
import random
import bpy
import kit
from kit import mat, box, cyl, limb, ball
from models.infra import TILE, LEVEL, gmat, new_objs, height
from models.town import _shift

KINDS = {}


def kind(f):
    KINDS[f.__name__] = f
    return f


F_BOARD = 0.45            # wall top above the upper water level
H = LEVEL + F_BOARD       # wall top above the lower level (= the lower and middle tiles' base)
WALL = 1.7                # wall thickness
COPING = "#a4a29a"
WALL_COL = "#8c8a82"
STEEL = "#4c5652"         # gate steel, grey-green
SLOPE = {"NE": 12, "SE": 6, "SW": 3, "NW": 9}


def to_xy(d, t, v):
    if d == "NE":
        return TILE - t, v
    if d == "SW":
        return t, v
    if d == "SE":
        return v, t
    return v, TILE - t


class LFrame:
    def __init__(self, d, part):
        self.d, self.part = d, part
        self.slope = SLOPE[d] if part == "middle" else 0

    def xy(self, t, v):
        return to_xy(self.d, t, v)

    def ground(self, t, v):
        """Water / ground surface height at (t, v) above the sprite origin."""
        x, y = self.xy(t, v)
        return height(x, y, self.slope)

    def top(self):
        """Wall top above the sprite origin (the tile's base height)."""
        return F_BOARD if self.part == "upper" else H

    def solid(self, t0, v0, t1, v1, z0, z1, m, name="part"):
        """Box over (t, v) from z0 to z1; z0 / z1 may be callables of (t, v)."""
        pts = [(t0, v0), (t1, v0), (t1, v1), (t0, v1)]
        zb = [z0(t, v) if callable(z0) else z0 for t, v in pts]
        zt = [z1(t, v) if callable(z1) else z1 for t, v in pts]
        verts = [(*self.xy(t, v), z) for (t, v), z in zip(pts, zb)] + [(*self.xy(t, v), z) for (t, v), z in zip(pts, zt)]
        faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        ob = kit.mesh(verts, faces, m, name)
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(ob.data)
        bm.free()
        return ob

    def pt(self, t, v, z):
        x, y = self.xy(t, v)
        return (x, y, z)


def wall(L, side, rnd, t0=0.0, t1=TILE):
    """One chamber wall: side -1 rear (v 0..WALL), +1 front (v 16-WALL..16)."""
    v0, v1 = (0.0, WALL) if side < 0 else (TILE - WALL, TILE)
    inner = v1 if side < 0 else v0
    top = L.top()
    mw, mc = mat(WALL_COL, tex="panel"), mat(COPING, tex="panel")
    g = L.ground
    L.solid(t0, v0, t1, v1, lambda t, v: g(t, v) - 0.05, top - 0.25, mw, "wall")
    # coping: a little proud of the inner face, joints every 4 m
    vi0, vi1 = (v0, inner + 0.12) if side < 0 else (inner - 0.12, v1)
    L.solid(t0, vi0, t1, vi1, top - 0.25, top, mc, "coping")
    mj = gmat("#5a5852", "flat")
    k = math.ceil(t0 / 4.0)
    while k * 4.0 < t1:
        t = k * 4.0
        L.solid(t - 0.04, vi0, t + 0.04, vi1, top, top + 0.004, mj, "joint")
        k += 1
    # wet band and algae down the inner face, just above the water
    eps = -0.02 if side < 0 else 0.02
    md, ma = gmat("#4c4a44", "concrete"), gmat("#3e4634", "concrete")
    vf0, vf1 = (inner, inner + 0.03) if side < 0 else (inner - 0.03, inner)
    L.solid(t0, vf0, t1, vf1, lambda t, v: g(t, v), lambda t, v: g(t, v) + 0.55, ma, "algae")
    if L.part != "upper":   # chamber: the upper water level's stain line
        L.solid(t0, vf0, t1, vf1, lambda t, v: max(g(t, v) + 0.55, LEVEL - 0.15), LEVEL + 0.05, md, "stain")
    # rust streaks under drain slots
    for i in range(3):
        t = rnd.uniform(t0 + 1.0, t1 - 1.0)
        z_hi = top - 0.4
        L.solid(t - 0.08, vf0 - 0.005 * side, t + 0.08, vf1 - 0.005 * side,
                lambda tt, vv: max(g(tt, vv) + 0.6, z_hi - rnd.uniform(0.8, 1.6)), z_hi, gmat("#5e4c3c", "concrete"), "rust")
    # bollards on the coping
    mb = mat("#2e2e2c", rough=0.6, metal=0.5, tex="flat")
    vb = inner + (-0.45 if side < 0 else 0.45)
    for t in (3.0, 11.0):
        if t0 < t < t1:
            x, y = L.xy(t, vb)
            cyl(x, y, top, top + 0.45, 0.17, mb, n=8)
            cyl(x, y, top + 0.45, top + 0.52, 0.24, mb, n=8)
    # ladder in a recess on the inner face
    tl = 7.0
    if t0 < tl < t1:
        ms = mat("#5a5650", rough=0.5, metal=0.5, tex="flat")
        for dt in (-0.25, 0.25):
            a = L.pt(tl + dt, inner + 0.08 * -side, g(tl, inner) + 0.1)
            b = L.pt(tl + dt, inner + 0.08 * -side, top)
            limb(a, b, 0.035, 0.035, ms, n=4)
        z = g(tl, inner) + 0.3
        while z < top:
            limb(L.pt(tl - 0.25, inner + 0.08 * -side, z), L.pt(tl + 0.25, inner + 0.08 * -side, z), 0.025, 0.025, ms, n=4)
            z += 0.32
    # railing along the outer edge of the coping
    ms = mat("#6a6a66", rough=0.6, metal=0.4, tex="metal")
    vr = v0 + 0.15 if side < 0 else v1 - 0.15
    for z in (top + 0.55, top + 1.0):
        limb(L.pt(t0, vr, z), L.pt(t1, vr, z), 0.03, 0.03, ms, n=4)
    t = math.ceil(t0 / 2.0) * 2.0 + 1.0
    while t < t1:
        limb(L.pt(t, vr, top), L.pt(t, vr, top + 1.0), 0.035, 0.035, ms, n=4)
        t += 2.0


def lamp(L, t, side):
    v = 0.5 if side < 0 else TILE - 0.5
    x, y = L.xy(t, v)
    top = L.top()
    mp = mat("#9c9a92", tex="panel")
    cyl(x, y, top, top + 3.4, 0.13, mp, n=8, r1=0.09)
    # arm over the chamber
    ix, iy = L.xy(t, v - side * 1.3)
    limb((x, y, top + 3.3), (ix, iy, top + 3.55), 0.05, 0.05, mat("#5c5c5c", rough=0.5, metal=0.5, tex="metal"), n=5)
    box(ix - 0.25, iy - 0.25, top + 3.35, ix + 0.25, iy + 0.25, top + 3.55, mat("#5c5c5c", rough=0.5, metal=0.5, tex="metal"))
    box(ix - 0.2, iy - 0.2, top + 3.28, ix + 0.2, iy + 0.2, top + 3.35, mat("#f0d088", emit=1.8, tex="flat"))


def tower(L, side, t0=0.4, t1=3.4):
    """Gate tower on one wall: concrete shaft with recessed panels, flat roof, signal lights."""
    v0, v1 = (-0.2, WALL + 0.5) if side < 0 else (TILE - WALL - 0.5, TILE + 0.2)
    top = L.top()
    ztop = top + 1.75 * LEVEL
    mt, mr = mat("#9a988e", tex="panel"), mat("#6e6c66", tex="panel")
    L.solid(t0, v0, t1, v1, lambda t, v: L.ground(t, v) - 0.05, ztop, mt, "tower")
    L.solid(t0 - 0.15, v0 - 0.15, t1 + 0.15, v1 + 0.15, ztop, ztop + 0.3, mr, "roof")
    # vertical slot windows on the outer face and the downstream face
    mg = mat("#2a2e30", rough=0.2, tex="glass")
    vo = v1 + 0.02 if side > 0 else v0 - 0.02
    for tt in (t0 + 0.8, t1 - 0.8):
        L.solid(tt - 0.18, vo - 0.03, tt + 0.18, vo + 0.03, top + 0.8, ztop - 0.6, mg, "win")
    L.solid(t0 - 0.03, (v0 + v1) / 2 - 0.2, t0 + 0.03, (v0 + v1) / 2 + 0.2, top + 0.8, ztop - 0.6, mg, "win")
    # traffic lights for ships (red / green) on the downstream face
    for k, col in enumerate(("#ff3020", "#30ff60")):
        vv = (v0 + v1) / 2 + (k - 0.5) * 0.6
        x, y = L.xy(t0 - 0.1, vv)
        ball(x, y, top + 0.5, 0.16, mat(col, emit=2.5 if k == 0 else 0.4, tex="flat"), n=8)
    return ztop


def lift_gate(L, ztop):
    """Raised vertical-lift gate and the machine bridge between the towers (front sprite)."""
    ms = mat(STEEL, rough=0.55, metal=0.45, tex="metal")
    v0, v1 = WALL + 0.5, TILE - WALL - 0.5
    top = L.top()
    zb = top + 0.95 * LEVEL
    L.solid(1.2, v0, 2.6, v1, zb, zb + 0.75 * LEVEL, ms, "gate")
    # ribs on the downstream face, a red-white clearance band at the bottom
    for k in range(7):
        v = v0 + (v1 - v0) * (k + 0.5) / 7
        L.solid(1.1, v - 0.07, 1.2, v + 0.07, zb, zb + 0.75 * LEVEL, ms, "rib")
    for k in range(10):
        v = v0 + (v1 - v0) * k / 10
        L.solid(1.08, v, 1.12, v + (v1 - v0) / 10, zb, zb + 0.35,
                mat("#c83a2a" if k % 2 == 0 else "#e8e4dc", tex="flat"), "band")
    # machine bridge
    mb = mat("#8e8c84", tex="panel")
    L.solid(0.6, v0 - 0.4, 3.2, v1 + 0.4, ztop - 0.9, ztop - 0.15, mb, "bridge")
    mg = mat("#2a2e30", rough=0.2, tex="glass")
    k = 0
    v = v0 + 0.6
    while v < v1 - 0.6:
        L.solid(0.56, v, 0.6, v + 0.7, ztop - 0.75, ztop - 0.35, mg, "win")
        v += 1.3
    # Soviet star plate on the bridge's downstream face
    x, y = L.xy(0.5, 8.0)
    ball(x, y, ztop - 0.52, 0.28, mat("#b02818", tex="flat"), sx=0.15 if L.d in ("NE", "SW") else 1.0,
         sy=1.0 if L.d in ("NE", "SW") else 0.15, n=10)


def mitre_leaves(L, side):
    """Open mitre gate leaf lying against the wall in its recess (upper gate)."""
    ms = mat(STEEL, rough=0.55, metal=0.45, tex="metal")
    v0, v1 = (WALL, WALL + 0.45) if side < 0 else (TILE - WALL - 0.45, TILE - WALL)
    top = L.top()
    L.solid(1.0, v0, 7.0, v1, 0.02, top + 0.15, ms, "leaf")
    # balance beam on top of the leaf, reaching out over the wall
    L.solid(0.2, v0 - (0.0 if side > 0 else 1.2), 1.0, v1 + (1.2 if side > 0 else 0.0), top + 0.15, top + 0.5, ms, "beam")
    mw = mat("#e8e4dc", tex="flat")
    L.solid(6.9, v0 - 0.01, 7.05, v1 + 0.01, top - 0.3, top + 0.15, mw, "edge")


def cabin(L, side):
    """Lock keeper's control cabin on the wall: brick base, glazed upper storey, flat roof."""
    v0, v1 = (0.0, WALL + 0.2) if side < 0 else (TILE - WALL - 0.2, TILE)
    top = L.top()
    t0, t1 = 9.5, 14.0
    L.solid(t0, v0, t1, v1, top, top + 1.4, mat("#8a6a5a", tex="brick"), "base")
    L.solid(t0, v0, t1, v1, top + 1.4, top + 2.6, mat("#b8b4a8", tex="plaster"), "upper")
    mg = mat("#3a4448", rough=0.15, tex="glass")
    vi = v0 - 0.02 if side < 0 else v1 + 0.02
    vin = v1 + 0.02 if side < 0 else v0 - 0.02
    for vv in (vi, vin):
        L.solid(t0 + 0.3, vv - 0.02, t1 - 0.3, vv + 0.02, top + 1.6, top + 2.35, mg, "glass")
    L.solid(t0 - 0.02, v0 + 0.3, t0 + 0.02, v1 - 0.3, top + 1.6, top + 2.35, mg, "glass")
    L.solid(t0 - 0.25, v0 - 0.25, t1 + 0.25, v1 + 0.25, top + 2.6, top + 2.85, mat("#6c6a64", tex="panel"), "roof")


# ---------------------------------------------------------------- snow (sub-arctic, near and above the snow line)
# snow = 1..4 as OpenGFX's sets: a tile just below the line (1/4) .. two levels above it (4/4). Level 1 leaves
# old snow in the corners, 4 covers every top; from 3 on it also lies thick along the outer edge of the walls
# and on the roofs. The ground around a lock is the game's own ground sprite, so nothing of it is baked in.
SNOW_COL = "#bcc1c6"
SNOW_FROM = {1: 0.60, 2: 0.50, 3: 0.40, 4: 0.20}        # noise above this is snow
_snow_mats = {}


def _snowy(m, level):
    """A copy of material m with snow on its upward faces: patches of noise, wider with the level."""
    key = (m.name, level)
    if key in _snow_mats:
        return _snow_mats[key]
    c = m.copy()
    nt, l = c.node_tree, c.node_tree.links
    b = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if b is None or b.inputs["Emission Strength"].default_value > 0:
        _snow_mats[key] = m
        return m
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    l.new(geo.outputs["True Normal"], sep.inputs[0])
    up = nt.nodes.new("ShaderNodeMapRange")
    up.inputs["From Min"].default_value, up.inputs["From Max"].default_value = 0.55, 0.8
    l.new(sep.outputs[2], up.inputs["Value"])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 0.55, 4.0
    l.new(geo.outputs["Position"], noise.inputs["Vector"])
    cover = nt.nodes.new("ShaderNodeMapRange")
    t = SNOW_FROM[level]
    cover.inputs["From Min"].default_value, cover.inputs["From Max"].default_value = t - 0.02, t + 0.03
    l.new(noise.outputs["Fac"], cover.inputs["Value"])
    f = nt.nodes.new("ShaderNodeMath")
    f.operation = "MULTIPLY"
    l.new(up.outputs["Result"], f.inputs[0])
    l.new(cover.outputs["Result"], f.inputs[1])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    l.new(f.outputs[0], mix.inputs["Factor"])
    inp = b.inputs["Base Color"]
    if inp.is_linked:
        l.new(inp.links[0].from_socket, mix.inputs[6])
    else:
        mix.inputs[6].default_value = tuple(inp.default_value)
    mix.inputs[7].default_value = kit.grade(kit.hexrgb(SNOW_COL), "flat", 0) + (1.0,)
    l.new(mix.outputs[2], inp)
    _snow_mats[key] = c
    return c


def _drift(L, t0, t1, v_out, v_in, z, h, rnd):
    """Snow lying along the outer edge v_out of a wall top, its inner edge wandering about v_in."""
    n = max(4, int((t1 - t0) / 0.6))
    ts = [t0 + (t1 - t0) * k / n for k in range(n + 1)]
    ends = v_in
    vs = [ends if k in (0, n) else v_in + rnd.uniform(-0.28, 0.28) for k in range(n + 1)]   # tiles join
    mid = [v_out + (v - v_out) * 0.55 for v in vs]
    verts, faces = [], []
    for t, v, m in zip(ts, vs, mid):
        verts += [(*L.xy(t, v_out), z), (*L.xy(t, v_out), z + h), (*L.xy(t, m), z + h * 1.1), (*L.xy(t, v), z + 0.015)]
    for k in range(n):
        a, b = 4 * k, 4 * k + 4
        faces += [(a + j, a + j + 1, b + j + 1, b + j) for j in range(3)]
    faces += [(0, 1, 2, 3), (4 * n + 3, 4 * n + 2, 4 * n + 1, 4 * n)]
    ob = kit.mesh(verts, faces, mat(SNOW_COL, tex="flat"), "snowdrift")
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if max(bm.faces, key=lambda f: abs(f.normal.z)).normal.z < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bm.to_mesh(ob.data)
    bm.free()


def snow_on(L, objs, part, side, level, rnd):
    for o in objs:
        for k, m in enumerate(o.data.materials):
            o.data.materials[k] = _snowy(m, level)
    if level < 3:
        return
    h = 0.10 if level == 3 else 0.2
    v_out, v_in = (0.0, 0.62) if side < 0 else (TILE, TILE - 0.62)
    if level == 4:
        v_in = 0.95 if side < 0 else TILE - 0.95
    top = L.top()
    spans = {"lower": ((3.6, TILE),), "middle": ((0.0, TILE),),
             "upper": ((0.0, 9.2), (14.3, TILE)) if side > 0 else ((0.0, TILE),)}[part]
    for t0, t1 in spans:
        _drift(L, t0, t1, v_out, v_in, top, h, rnd)
    m = mat(SNOW_COL, tex="flat")
    if part == "lower":
        v0, v1 = (-0.2, WALL + 0.5) if side < 0 else (TILE - WALL - 0.5, TILE + 0.2)
        z = top + 1.75 * LEVEL + 0.3
        L.solid(0.35, v0 - 0.05, 3.45, v1 + 0.05, z, z + h, m, "snowcap")
        if side > 0:                                       # the machine bridge between the towers
            zb = top + 1.75 * LEVEL - 0.15
            L.solid(0.7, WALL + 0.45, 3.1, TILE - WALL - 0.7, zb, zb + h, m, "snowcap")
    if part == "upper" and side > 0:
        L.solid(9.35, TILE - WALL - 0.35, 14.15, TILE + 0.15, top + 2.85, top + 2.85 + h, m, "snowcap")


@kind
def lock(d="NE", part="middle", side="rear", seed=0, snow=0):
    before = set(bpy.data.objects)
    L = LFrame(d, part)
    s = -1 if side == "rear" else 1
    rnd = random.Random(seed * 7 + (3 if part == "upper" else 1 if part == "lower" else 2) + (s > 0))
    if part == "lower":
        wall(L, s, rnd, t0=0.0)
        ztop = tower(L, s)
        if s > 0:
            lift_gate(L, ztop)
        lamp(L, 9.0, s)
    elif part == "middle":
        wall(L, s, rnd)
        lamp(L, 8.0, s)
    else:
        wall(L, s, rnd)
        mitre_leaves(L, s)
        if s > 0:
            cabin(L, s)
        lamp(L, 13.0 if s < 0 else 4.0, s)
    if snow:
        snow_on(L, new_objs(before), part, s, snow, random.Random(seed * 5 + s + len(part)))
    if s > 0:
        objs = new_objs(before)
        _shift(objs, *((0.0, -15.0) if d in ("NE", "SW") else (-15.0, 0.0)))


def build(kind, **kw):
    KINDS[kind](**kw)
