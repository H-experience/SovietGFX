"""Temperate iron ore mine: an open pit (karyer) of the Kursk Magnetic Anomaly kind over 4 x 4 ground tiles.

The whole pit is ONE heightfield z(x, y) (numpy, metres, pit corner (0, 0) = north corner of the
industry): benches with smooth crests and toes, a haul road spiralling down the two far walls to
the floor, a muck pile at the shovel, a muddy pool on the floor.
Each sprite builds the tile given by part=(px, py) on the global 0.125 m lattice (so neighbouring
tiles meet exactly) and the rest of the pit on a coarser lattice that only casts shadows (invisible
to the camera), so light and ambient occlusion run on across the tile borders.

Colour comes from one material driven by world position: overburden strata (loam, chalk, sands,
clays) over banded red-brown ferruginous quartzite, vertical gullies on the bench faces, debris on
the bench tops, rubble darkening at the toes, the gravel road with ruts, wet mud on the floor.
"""
import math
import numpy as np
import bpy
import kit
from kit import box, mat, rod, limb, cyl, text
from models.industry import kind, GROUNDS, NOCLIP, TILE, _rand, bake, RED, WHITE
from models.town import _clip, _shift, G0, G1
from models.industry_vehicles import put, belaz540, ekg5, dozer
from models.vparts import acyl

C, R = 32.0, 29.0                  # pit centre and outer radius (superellipse, exponent 3)
BAND, FW = 4.0, 1.5                # bench pitch (face + berm) and face width, metres
STAGES = {0: (1, 1.2), 1: (3, 3.5), 2: (3, 3.5), 3: (5, 3.5)}   # benches, bench height
FULL = 5 * 3.5                     # depth of the finished pit
FINE, COARSE = 0.125, 0.25


def _wob(th):
    return 0.45 * np.sin(3 * th + 1.3) + 0.3 * np.sin(5 * th + 0.4) + 0.18 * np.sin(11 * th + 2.0)


def dfield(X, Y):
    """Metres in from the rim (negative outside the pit), contours slightly wavy."""
    u, v = (X - C) / R, (Y - C) / R
    r = (np.abs(u) ** 3 + np.abs(v) ** 3) ** (1 / 3)
    return (1.0 - r) * R + _wob(np.arctan2(Y - C, X - C))


def _sm(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def _noise(X, Y, k=1.0):
    return (np.sin(1.7 * k * X + 0.3) * np.sin(1.3 * k * Y + 1.1) * 0.6 + np.sin(0.9 * k * X + 2.1 * k * Y + 0.7) * 0.4)


# ---------------------------------------------------------------- the haul road

def _road_path(stage):
    """Polyline (N, 3) of the road centre: along the rim from the west corner, then down the far
    (north-west and north-east) walls to the floor, grade about 1 : 5."""
    nb, h = STAGES[stage]
    phis = np.radians(np.linspace(-55.0, -215.0, 500))
    ds = np.linspace(-1.6, 20.5, 500)
    rho = R - ds
    c, s = np.cos(phis), np.sin(phis)
    X = C + rho * np.sign(c) * np.abs(c) ** (2 / 3)
    Y = C + rho * np.sign(s) * np.abs(s) ** (2 / 3)
    lead = np.linspace(0, 1, 40)[:-1]
    X = np.concatenate([62.0 + (X[0] - 62.0) * lead, X])
    Y = np.concatenate([8.0 + (Y[0] - 8.0) * lead, Y])
    d = np.concatenate([np.full(len(lead), -2.0), ds])
    Z = np.clip(-(FULL / 20.0) * d, -nb * h, 0.0)
    return np.stack([X, Y, Z], 1)


def _road_dist(X, Y, path, df=None):
    """(df = the depth-in-from-the-rim function of the pit, default the iron pit's) Distance to the road centre, its height there, and which side (+1 = towards the pit centre)."""
    P = path[:, :2]
    dist = np.empty(X.size)
    idx = np.empty(X.size, dtype=int)
    q = np.stack([X.ravel(), Y.ravel()], 1)
    for a in range(0, len(q), 3000):
        dd = ((q[a:a + 3000, None, :] - P[None, :, :]) ** 2).sum(-1)
        i = dd.argmin(1)
        idx[a:a + 3000] = i
        dist[a:a + 3000] = np.sqrt(dd[np.arange(len(i)), i])
    zr = path[idx, 2]
    df = df or dfield
    pd = df(P[idx, 0], P[idx, 1])
    side = np.sign(df(q[:, 0], q[:, 1]) - pd)
    return dist.reshape(X.shape), zr.reshape(X.shape), side.reshape(X.shape), idx.reshape(X.shape)


# ---------------------------------------------------------------- the heightfield

def muck(stage):
    return (30.0, 19.0) if stage == 3 else (30.0, 11.0)


def pool(stage):
    return (27.0, 36.5) if stage == 3 else (30.0, 28.0)


def field(X, Y, stage, path=None):
    """z and the mask channels (road, rut, toe, wet) at the points X, Y."""
    nb, h = STAGES[stage]
    d = dfield(X, Y)
    k = np.floor(np.maximum(d, 0) / BAND)
    f = np.maximum(d, 0) - k * BAND
    z = -(np.minimum(k, nb - 1) + _sm(f / FW)) * h
    z = np.where(k >= nb, -nb * h, z)
    z = np.where(d <= 0, 0.0, z)
    # bench tops undulate a little, faces get rough
    top = (f > FW) | (k >= nb)
    z += np.where(d > 0, np.where(top, 0.06, 0.18) * _noise(X, Y, 1.7), 0.03 * _noise(X, Y, 2.3))
    floor = -nb * h
    toe = np.where((d > 0) & (f > FW) & (k < nb), _sm(1 - (f - FW) / 1.3), 0.0)
    toe = np.where((d > 0) & (k >= 1) & (f < 0.3), 1.0, toe) * (d > FW)
    wet = np.where(d > (nb - 1) * BAND + FW + 0.8, 1.0, 0.0) * (stage > 0)
    if stage > 0:
        # muck pile of blasted ore at the toe the shovel digs, a pool in the lowest corner
        mx, my = muck(stage)
        q = np.hypot(X - mx, (Y - my) * 1.3) / 4.2
        z += np.where(q < 1, 2.4 * (1 - q) ** 1.4, 0.0)
        toe = np.maximum(toe, np.where(q < 1.1, 1.0, 0.0))
        px_, py_ = pool(stage)
        q = np.hypot((X - px_) / 2.8, (Y - py_) / 1.9) + 0.12 * _noise(X, Y, 1.1)
        z += np.where(q < 1, -0.7 * _sm(1 - q), 0.0)
        wet = np.maximum(wet, np.where(q < 1.4, 1.0, 0.0) * (d > (nb - 1) * BAND))
    road = rut = np.zeros_like(z)
    if path is not None:
        dist, zr, side, _ = _road_dist(X, Y, path)
        w = 1 - _sm((dist - 2.4) / 1.1)
        w = np.where(d < -2.5, 0.0, w)
        z = z * (1 - w) + zr * w
        # windrow on the pit side of the road
        t = (dist - 2.9) / 0.45
        z += np.where((side > 0) & (np.abs(t) < 1) & (zr < -0.5), 0.5 * (1 - t * t), 0.0)
        road = np.where(dist < 2.5, 1.0, np.clip(1 - (dist - 2.5) / 0.4, 0, 1)) * (d > -2.5)
        rut = np.exp(-((dist - 1.05) / 0.22) ** 2) * road
        toe = toe * (1 - road)
        wet = wet * (1 - road)
    z = np.minimum(z, -0.004)                     # the rim stays just under the lid (see iron_pit)
    return z, np.stack([road, rut, toe, wet], -1)


# ---------------------------------------------------------------- materials

_M = {}


def _g(c):
    """kit.grade() with a little more colour left in, so the strata keep their browns and reds (also in
    the 8bpp palette, which would turn the plain-graded earth grey)."""
    r, g, b = kit.hexrgb(c)
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    return tuple(max(0.0, (lum + (v - lum) * 0.72) * 0.9) for v in (r, g, b)) + (1.0,)


# colour schemes: strata stops over depth / full depth, debris on the tops, the road, the "wet" channel
# (mud; ice in the north), snow on flat ground, ore banding
PALETTES = {
    "iron": dict(full=FULL, stops=((0.0, "#7a6446"), (0.06, "#6c573c"), (0.1, "#b2ab9c"), (0.3, "#a49e90"),
                                    (0.36, "#a08458"), (0.47, "#8a7458"), (0.52, "#7c766c"), (0.58, "#8c4c36"),
                                    (0.8, "#7c4430"), (1.0, "#6c3c2c")),
                 debris="#7c6c58", road="#8e8676", rut="#5c564c", wet="#4c4034", toe="#5a5048", ore=True, snow=0.0),
    "gold": dict(full=11.0, stops=((0.0, "#6e6248"), (0.07, "#7c6442"), (0.2, "#9c7a4a"), (0.36, "#86694a"),
                                    (0.5, "#6a6054"), (0.75, "#5a5650"), (1.0, "#524e4a")),
                 debris="#7e7466", road="#94897a", rut="#64594c", wet="#6f8286", toe="#4a443c", ore=False, snow=0.75, thin=True),
    "diamond": dict(full=12.0, stops=((0.0, "#c4ac84"), (0.1, "#b89870"), (0.25, "#a87c58"), (0.55, "#8c6040"),
                                      (0.8, "#7c6a5c"), (0.92, "#6c7478"), (1.0, "#646c72")),
                    debris="#b09878", road="#b8a888", rut="#9c8c70", wet="#6c7470", toe="#8c6c50", ore=False,
                    snow=0.0),
}


def terrain_mat(pal="iron"):
    P_ = PALETTES[pal]
    m = _M.get("pit" + pal)
    if m is not None and m.name in bpy.data.materials:
        return m
    m = bpy.data.materials.new("pit_terrain_" + pal)
    m.use_nodes = True
    nt, L = m.node_tree, m.node_tree.links
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.95

    def N(t, **kw):
        n = nt.nodes.new(t)
        for k, v in kw.items():
            n.inputs[k].default_value = v
        return n

    def noise(vec, scale, detail=3.0, mul=None):
        if mul:
            vm = N("ShaderNodeVectorMath")
            vm.operation = "MULTIPLY"
            vm.inputs[1].default_value = mul
            L.new(vec, vm.inputs[0])
            vec = vm.outputs[0]
        n = N("ShaderNodeTexNoise", Scale=scale, Detail=detail)
        L.new(vec, n.inputs["Vector"])
        return n.outputs["Fac"]

    def rng(val, a, b, c, d):
        r = N("ShaderNodeMapRange")
        r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = a, b
        r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = c, d
        L.new(val, r.inputs["Value"])
        return r.outputs["Result"]

    def math_(op, a, b):
        n = N("ShaderNodeMath")
        n.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L.new(v, n.inputs[i])
        return n.outputs[0]

    def mix(a, b, fac, blend="MIX"):
        n = N("ShaderNodeMix")
        n.data_type, n.blend_type = "RGBA", blend
        for sock, v in ((n.inputs[6], a), (n.inputs[7], b), (n.inputs[0], fac)):
            if isinstance(v, (int, float)):
                sock.default_value = v
            elif isinstance(v, tuple):
                sock.default_value = v
            else:
                L.new(v, sock)
        return n.outputs[2]

    uv = N("ShaderNodeUVMap")
    uv.uv_map = "wxy"
    geo = N("ShaderNodeNewGeometry")
    su, sp, sn = N("ShaderNodeSeparateXYZ"), N("ShaderNodeSeparateXYZ"), N("ShaderNodeSeparateXYZ")
    L.new(uv.outputs["UV"], su.inputs[0])
    L.new(geo.outputs["Position"], sp.inputs[0])
    L.new(geo.outputs["True Normal"], sn.inputs[0])
    P = N("ShaderNodeCombineXYZ")
    L.new(su.outputs[0], P.inputs[0])
    L.new(su.outputs[1], P.inputs[1])
    L.new(sp.outputs[2], P.inputs[2])
    P = P.outputs[0]
    z = sp.outputs[2]
    att = N("ShaderNodeAttribute")
    att.attribute_name = "mask"
    sc = N("ShaderNodeSeparateColor")
    L.new(att.outputs["Color"], sc.inputs[0])
    road, rut, toe = sc.outputs[0], sc.outputs[1], sc.outputs[2]
    wet = att.outputs["Alpha"]
    face = rng(sn.outputs[2], 0.86, 0.6, 0.0, 1.0)
    # strata: wavy depth -> colour ramp, banded ore at depth
    zz = math_("ADD", z, rng(noise(P, 0.16, 2.0), 0.3, 0.7, -0.8, 0.8))
    v = math_("DIVIDE", math_("MULTIPLY", zz, -1.0), P_["full"])
    cr = N("ShaderNodeValToRGB")
    e = cr.color_ramp.elements
    stops = P_["stops"]
    e[0].position, e[0].color = stops[0][0], _g(stops[0][1])
    e[1].position, e[1].color = stops[-1][0], _g(stops[-1][1])
    for p, c in stops[1:-1]:
        el = e.new(p)
        el.color = _g(c)
    L.new(v, cr.inputs["Fac"])
    strata = cr.outputs["Color"]
    bands = rng(math_("SINE", math_("ADD", math_("MULTIPLY", zz, 5.5), rng(noise(P, 0.5), 0, 1, 0, 3)), 0.0),
                0.35, 0.9, 0.0, 1.0)
    if P_["ore"]:
        ore = rng(v, 0.55, 0.6, 0.0, 1.0)
        strata = mix(strata, _g("#4a4646"), math_("MULTIPLY", math_("MULTIPLY", bands, ore), 0.75))
    else:
        strata = mix(strata, rng(bands, 0, 1, 0.92, 1.06), 1.0, "MULTIPLY")
    # faces: vertical gullies and rain streaks; tops: loose debris and speckle
    streak = rng(noise(P, 1.0, 3.0, mul=(1.4, 1.4, 0.12)), 0.3, 0.7, 0.7, 1.18)
    facec = mix(strata, streak, 1.0, "MULTIPLY")
    facec = mix(facec, rng(noise(P, 7.0, 2.0), 0.3, 0.7, 0.85, 1.12), 1.0, "MULTIPLY")
    topc = mix(strata, _g(P_["debris"]), 0.45)
    topc = mix(topc, rng(noise(P, 4.0, 3.0), 0.3, 0.7, 0.8, 1.15), 1.0, "MULTIPLY")
    col = mix(topc, facec, face)
    col = mix(col, _g(P_["toe"]), math_("MULTIPLY", toe, 0.45))
    if P_["snow"]:
        # snow lies on everything flat enough, blown thin in patches; faces keep streaks of it
        flat = rng(sn.outputs[2], 0.72, 0.9, 0.0, 1.0)
        if P_.get("thin"):       # thin old snow in patches (rule in climate_industry_common.old_snow)
            patch = rng(noise(P, 0.42, 5.0), 0.585, 0.65, 0.0, 1.0)
            streaks = 0.0
        else:
            patch = rng(noise(P, 1.3, 3.0), 0.38, 0.62, 0.55, 1.0)
            streaks = math_("MULTIPLY", rng(noise(P, 1.6, 3.0, mul=(2.0, 2.0, 0.25)), 0.55, 0.7, 0.0, 0.7), face)
        snowf = math_("MAXIMUM", math_("MULTIPLY", flat, patch), streaks)
        snowc = mix(_g("#dfe2e4"), rng(noise(P, 5.0, 2.0), 0.3, 0.7, 0.9, 1.04), 1.0, "MULTIPLY")
        col = mix(col, snowc, math_("MULTIPLY", snowf, P_["snow"]))
    roadc = mix(_g(P_["road"]), rng(noise(P, 3.0, 2.0), 0.3, 0.7, 0.88, 1.1), 1.0, "MULTIPLY")
    roadc = mix(roadc, _g(P_["rut"]), math_("MULTIPLY", rut, 0.7))
    col = mix(col, roadc, road)
    wetc = mix(_g(P_["wet"]), rng(noise(P, 1.2, 2.0), 0.3, 0.7, 0.8, 1.2), 1.0, "MULTIPLY")
    col = mix(col, wetc, math_("MULTIPLY", wet, 0.8))
    ao = N("ShaderNodeAmbientOcclusion", Distance=1.2)
    ao.samples = 8
    L.new(col, ao.inputs["Color"])
    col = mix(col, rng(ao.outputs["AO"], 0, 1, 0.62, 1.0), 1.0, "MULTIPLY")
    L.new(col, bsdf.inputs["Base Color"])
    # rays from the camera that come in under the ground (through the tile's open sides) see the
    # undersides of the terrain: make those transparent, shadows still fall on them
    out = nt.nodes["Material Output"]
    lp = N("ShaderNodeLightPath")
    tr = N("ShaderNodeBsdfTransparent")
    ms = N("ShaderNodeMixShader")
    L.new(math_("MULTIPLY", lp.outputs["Is Camera Ray"], geo.outputs["Backfacing"]), ms.inputs[0])
    L.new(bsdf.outputs[0], ms.inputs[1])
    L.new(tr.outputs[0], ms.inputs[2])
    L.new(ms.outputs[0], out.inputs["Surface"])
    rough = rng(wet, 0, 1, 0.95, 0.55)
    L.new(rough, bsdf.inputs["Roughness"])
    hgt = math_("ADD", math_("MULTIPLY", noise(P, 2.4, 4.0), rng(face, 0, 1, 0.35, 1.0)),
                math_("MULTIPLY", noise(P, 0.9, 2.0, mul=(1.5, 1.5, 0.2)), face))
    bump = N("ShaderNodeBump", Strength=0.55, Distance=0.25)
    L.new(hgt, bump.inputs["Height"])
    L.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    _M["pit" + pal] = m
    return m


def water_mat():
    m = _M.get("water")
    if m is not None and m.name in bpy.data.materials:
        return m
    m = bpy.data.materials.new("pit_water")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = _g("#56503c")
    b.inputs["Roughness"].default_value = 0.08
    b.inputs["Specular IOR Level"].default_value = 0.7
    _M["water"] = m
    return m


def holdout_mat():
    m = _M.get("hold")
    if m is not None and m.name in bpy.data.materials:
        return m
    m = bpy.data.materials.new("pit_holdout")
    m.use_nodes = True
    nt = m.node_tree
    h = nt.nodes.new("ShaderNodeHoldout")
    nt.links.new(h.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    _M["hold"] = m
    return m


# ---------------------------------------------------------------- mesh building

def _grid(x0, y0, x1, y1, step, skip=None):
    nx, ny = int(round((x1 - x0) / step)), int(round((y1 - y0) / step))
    xs, ys = x0 + np.arange(nx + 1) * step, y0 + np.arange(ny + 1) * step
    X, Y = np.meshgrid(xs, ys)
    i, j = np.meshgrid(np.arange(nx), np.arange(ny))
    a = (j * (nx + 1) + i).ravel()
    faces = np.stack([a, a + 1, a + nx + 2, a + nx + 1], 1)
    if skip is not None:
        cx, cy = (xs[:-1][i.ravel()] + step / 2), (ys[:-1][j.ravel()] + step / 2)
        sx0, sy0, sx1, sy1 = skip
        keep = ~((cx > sx0) & (cx < sx1) & (cy > sy0) & (cy < sy1))
        faces = faces[keep]
    return X, Y, faces


def _mesh(name, X, Y, Z, faces, m, mask=None):
    vs = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
    me = bpy.data.meshes.new(name)
    me.from_pydata(vs.tolist(), [], faces.tolist())
    me.materials.append(m)
    uvl = me.uv_layers.new(name="wxy")
    li = np.empty(len(me.loops), dtype=np.int64)
    me.loops.foreach_get("vertex_index", li)
    uvl.data.foreach_set("uv", vs[li, :2].ravel())
    if mask is not None:
        ca = me.color_attributes.new("mask", "FLOAT_COLOR", "POINT")
        ca.data.foreach_set("color", mask.reshape(-1, 4).ravel().astype(np.float32))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _rocks(pts, rng_, m, name="rocks"):
    """One mesh of many rough rocks: pts = [(x, y, z, r)]."""
    vs, fs = [], []
    oct_ = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -0.4)]
    tri = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]
    for (x, y, z, r) in pts:
        a = rng_() * 6.283
        ca, sa = math.cos(a), math.sin(a)
        base = len(vs)
        for (ox, oy, oz) in oct_:
            k = 0.7 + rng_() * 0.6
            lx, ly = ox * r * k, oy * r * k * (0.7 + rng_() * 0.5)
            vs.append((x + lx * ca - ly * sa, y + lx * sa + ly * ca, z + oz * r * k * 0.75))
        fs += [(base + p, base + q, base + s) for p, q, s in tri]
    if not fs:
        return None
    V = np.array(vs)
    me = bpy.data.meshes.new(name)
    me.from_pydata(vs, [], fs)
    me.materials.append(m)
    uvl = me.uv_layers.new(name="wxy")
    li = np.empty(len(me.loops), dtype=np.int64)
    me.loops.foreach_get("vertex_index", li)
    uvl.data.foreach_set("uv", V[li, :2].ravel())
    ca_ = me.color_attributes.new("mask", "FLOAT_COLOR", "POINT")
    ca_.data.foreach_set("color", np.tile(np.array([0, 0, 1, 0], np.float32), len(vs)))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


# ---------------------------------------------------------------- rim furniture

def power_pole(x, y, along="y"):
    cm = mat("#9c9a94", tex="panel")
    limb((x, y, 0.0), (x, y, 8.6), 0.15, 0.1, cm, n=6, smooth=False)
    am = mat("#4a4a46", 0.6, 0.4)
    if along == "y":
        box(x - 1.2, y - 0.06, 8.0, x + 1.2, y + 0.06, 8.14, am)
        tips = [(x - 1.0, y), (x + 1.0, y), (x, y)]
    else:
        box(x - 0.06, y - 1.2, 8.0, x + 0.06, y + 1.2, 8.14, am)
        tips = [(x, y - 1.0), (x, y + 1.0), (x, y)]
    ins = mat("#c8c4b4", 0.3, tex="flat")
    for k, (tx, ty) in enumerate(tips):
        z0 = 8.14 if k < 2 else 8.6
        cyl(tx, ty, z0, z0 + 0.3, 0.06, ins, n=6)
    return [(tx, ty, (8.44 if k < 2 else 8.9)) for k, (tx, ty) in enumerate(tips)]


def wires(a, b):
    wm = mat("#1a1a1a", tex="flat")
    for p, q in zip(a, b):
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, (p[2] + q[2]) / 2 - 0.5)
        rod(*p, *mid, 0.018, wm)
        rod(*mid, *q, 0.018, wm)


def site_hut(x, y):
    """A builders' wagon (vagonchik) on skids: blue-green sheet walls, windows, a door with steps,
    the stovepipe, the sign of the pit."""
    wm = mat("#5c7c78", 0.6, 0.3, tex="metal")
    x0, x1, y0, y1 = x - 1.2, x + 1.2, y - 3.0, y + 3.0
    for xx in (x0 + 0.3, x1 - 0.3):
        box(xx - 0.12, y0 - 0.3, 0.0, xx + 0.12, y1 + 0.3, 0.25, mat("#4a4038", tex="wood"))
    box(x0, y0, 0.25, x1, y1, 2.75, wm)
    for k in range(13):
        yy = y0 + 0.2 + k * 0.47
        box(x1, yy, 0.3, x1 + 0.03, yy + 0.08, 2.7, mat("#4c6c68", tex="flat"))
    prism_roof = mat("#6c6c66", 0.6, 0.4, tex="roof")
    box(x0 - 0.1, y0 - 0.1, 2.75, x1 + 0.1, y1 + 0.1, 2.95, prism_roof)
    for yy in (y0 + 0.8, y0 + 3.4):
        box(x1, yy, 1.3, x1 + 0.05, yy + 1.0, 2.2, mat("#3c4050", rough=0.12, metal=0.35, tex="flat"))
        box(x1 + 0.02, yy - 0.05, 1.25, x1 + 0.07, yy + 1.05, 1.3, mat("#d8d4c8", tex="flat"))
    box(x1, y1 - 1.6, 0.3, x1 + 0.05, y1 - 0.75, 2.3, mat("#3c4c4c", tex="flat"))
    for k in range(3):
        box(x1 + 0.05 + k * 0.25, y1 - 1.7, 0.25 - k * 0.08, x1 + 0.35 + k * 0.25, y1 - 0.65, 0.3 - k * 0.08,
            mat("#4a4038", tex="wood"))
    box(x0 + 0.1, y1, 1.4, x1 - 0.1, y1 + 0.04, 2.3, mat(RED, tex="flat"))
    text("УЧАСТОК №3", x1 - 0.2, y1 + 0.05, 1.7, 0.42, mat(WHITE, tex="flat"), face="y", depth=0.02, width=2.0)
    acyl("z", (x - 0.5, y0 + 1.0), 2.9, 3.7, 0.08, mat("#3a3a36", 0.6, 0.4), n=6)


def barrier(x, y):
    """Red and white barrier pole at the top of the haul road with a warning board."""
    box(x - 0.1, y - 0.1, 0, x + 0.1, y + 0.1, 1.1, mat("#5a5a54", 0.6, 0.4))
    for k in range(6):
        c = RED if k % 2 == 0 else WHITE
        box(x - 0.06 - k * 0.7, y - 0.06, 0.95, x - 0.06 - (k + 1) * 0.7, y + 0.06, 1.07, mat(c, tex="flat"))
    box(x + 0.4, y - 0.05, 0, x + 0.48, y + 0.05, 2.0, mat("#5a5a54", 0.6, 0.4))
    box(x + 0.1, y + 0.05, 1.3, x + 1.6, y + 0.09, 2.2, mat(WHITE, tex="flat"))
    box(x + 0.15, y + 0.09, 1.95, x + 1.55, y + 0.1, 2.12, mat(RED, tex="flat"))


# ---------------------------------------------------------------- the kind

_CACHE = {}


def _whole(stage):
    """The pit of one stage on the fine lattice (cached: every tile of a stage renders the same pit)."""
    if stage not in _CACHE:
        path = _road_path(stage)
        X, Y, faces = _grid(-1.375, -1.375, 65.375, 65.375, FINE)
        Z, M = field(X, Y, stage, path)
        _CACHE[stage] = (path, X, Y, faces, Z, M)
    return _CACHE[stage]


ZL = 0.004          # height of the holdout lid (just over the ground)


def tile_bounds(px, py):
    return px * TILE + G0, py * TILE + G0, px * TILE + G1, py * TILE + G1


def window_terrain(px, py, X, Y, faces, Z, M, tm):
    """The terrain of a multi-tile ground industry for the sprite of tile (px, py).

    OpenTTD draws a ground sprite only down to 16 px (1x) below its tile's diamond, so a tile cannot
    show the deep parts of a pit that lie in its own column. Instead every tile shows the WHOLE terrain
    through its own diamond: a holdout lid at ground level covers everything except this tile's square,
    so the camera sees down into the pit only where its rays cross ground level inside this tile. The
    sprites together paint each screen pixel once. Ground above the lid (dumps, embankments) belongs to
    the tile under it; the other tiles' share of it is holdout (it still casts shadows)."""
    vx0, vy0, vx1, vy1 = tile_bounds(px, py)
    zc = np.stack([Z[:-1, :-1], Z[1:, 1:], Z[:-1, 1:], Z[1:, :-1]]).max(0).ravel()
    xs, ys = X[0], Y[:, 0]
    nx = len(xs) - 1
    ci = np.arange(len(zc))
    cx, cy = xs[:-1][ci % nx] + (xs[1] - xs[0]) / 2, ys[:-1][ci // nx] + (ys[1] - ys[0]) / 2
    up = zc > ZL
    own = (cx > vx0) & (cx < vx1) & (cy > vy0) & (cy < vy1)
    _mesh("pit", X, Y, np.minimum(Z, -ZL), faces[~up], tm, M)
    if (up & own).any():
        _mesh("pit_up", X, Y, Z, faces[up & own], tm, M)
    if (up & ~own).any():
        _mesh("pit_upx", X, Y, Z, faces[up & ~own], tm, M).is_holdout = True
    hm = holdout_mat()
    for (a, b2, c, d) in ((-40, -40, 104, vy0), (-40, vy1, 104, 104), (-40, vy0, vx0, vy1), (vx1, vy0, 104, vy1)):
        me = bpy.data.meshes.new("pit_lid")
        me.from_pydata([(a, b2, ZL), (c, b2, ZL), (c, d, ZL), (a, d, ZL)], [], [(0, 1, 2, 3)])
        me.materials.append(hm)
        ob = bpy.data.objects.new("pit_lid", me)
        bpy.context.scene.collection.objects.link(ob)
        ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False     # only the camera sees it
        ob.visible_transmission = ob.visible_volume_scatter = False


def window_finish(before, px, py):
    """Objects standing above the lid: inside this tile -> keep; another tile's -> holdout (that tile
    draws it); across the border -> cut. Then move the tile to the origin."""
    vx0, vy0, vx1, vy1 = tile_bounds(px, py)
    new = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    bake(new)
    for o in new:
        if o.name.startswith(("pit", "water")):
            continue
        vs = [v.co for v in o.data.vertices]
        if not vs or max(v.z for v in vs) <= ZL:
            continue
        lx, hx = min(v.x for v in vs), max(v.x for v in vs)
        ly, hy = min(v.y for v in vs), max(v.y for v in vs)
        if lx >= vx0 and hx <= vx1 and ly >= vy0 and hy <= vy1:
            continue
        if hx <= vx0 or lx >= vx1 or hy <= vy0 or ly >= vy1:
            o.is_holdout = True          # still casts its shadow, hides what is behind it
            continue
        _clip([o], vx0, vy0, vx1, vy1)
    objs = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    _shift(objs, -px * TILE, -py * TILE)


@kind
def iron_pit(stage=3, part=(0, 0)):
    """One tile of the open pit (ground sprite, palettize alpha=200), drawn through its window (see
    window_terrain); things standing above ground belong to the tile under them."""
    px, py = part
    before = set(bpy.data.objects)
    path, X, Y, faces, Z, M = _whole(stage)
    tm = terrain_mat()
    window_terrain(px, py, X, Y, faces, Z, M, tm)
    nb, h = STAGES[stage]
    if stage > 0:                                   # water in the pool, below the floor level
        wl = -nb * h - 0.22
        Zc = (Z[:-1, :-1] + Z[1:, 1:] + Z[:-1, 1:] + Z[1:, :-1]) / 4
        wf = faces[(Zc.ravel() < wl + 0.15)]
        if len(wf):
            _mesh("water", X, Y, np.full(Z.shape, wl), wf, water_mat())
    rnd = _rand(11 + stage)
    # rubble along the toes and on the muck pile
    pts = []
    if stage > 0:
        n = 2600 if stage == 3 else 1600
        cand = np.array([(-1 + rnd() * 66, -1 + rnd() * 66, rnd(), rnd()) for i in range(n)])
        z, m = field(cand[:, 0], cand[:, 1], stage, path)
        ok = (m[:, 2] > 0.35) & (m[:, 0] < 0.2) & (cand[:, 2] < m[:, 2])
        for (x, y, _, r), zz in zip(cand[ok], z[ok]):
            pts.append((x, y, float(zz) + 0.05, 0.18 + r * 0.45))
    _rocks(pts, rnd, tm)
    # machines
    floor = -nb * h
    if stage == 3:
        put(ekg5, 30.0, 29.0, floor + 0.05, -90.0, scale=0.62)
        put(belaz540, 36.5, 25.5, floor + 0.08, 0.0, load="ore", scale=0.62)
        # a laden BelAZ climbing the ramp on the north-east wall
        i = 300
        p, q = path[i], path[i - 25]
        hd = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        g = (q[2] - p[2]) / math.hypot(q[0] - p[0], q[1] - p[1])
        put(belaz540, p[0], p[1], p[2] + 0.05, hd, pitch=math.degrees(math.atan(g)), load="ore", scale=0.62)
    elif stage in (1, 2):
        put(ekg5, 30.0, 20.5, floor + 0.05, -90.0, scale=0.62)
        put(belaz540, 38.0, 16.5, floor + 0.08, 0.0, load="ore", scale=0.62)
    else:
        put(dozer, 36.0, 34.0, floor + 0.02, 30.0, scale=0.62)
    # rim: power line along the two far rims, the site wagon, the barrier at the road
    poles = []
    for k in range(5):
        poles.append(power_pole(0.9, 6.0 + k * 12.5, "x"))
    corner = power_pole(0.9, 0.9, "x")
    row2 = [power_pole(6.0 + k * 12.5, 0.9, "y") for k in range(5)]
    for a, b2 in zip([corner] + poles[:-1], poles):
        wires(a, b2)
    for a, b2 in zip([corner] + row2[:-1], row2):
        wires(a, b2)
    site_hut(4.6, 59.2)
    barrier(60.5, 10.2)
    window_finish(before, px, py)


GROUNDS.add("iron_pit")
NOCLIP.add("iron_pit")
