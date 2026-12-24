"""Blender-side modelling kit. Units are metres; one tile is TILE x TILE metres.

World axes follow OpenTTD: +X runs down-left on screen, +Y down-right, the tile's
north corner (0, 0) is the top vertex of the diamond. Only the +X and +Y faces
and the top are visible, so detail goes on those.
"""
import math
import bpy
from mathutils import Vector

TILE = 16.0
LOT = False           # render.py: this job stands on the landscape's own ground (lots_spec.py), draw no lawn and no soil
_mats = {}
_tex_of = {}


def reset():
    for o in list(bpy.data.objects):
        if o.type == "MESH":
            bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.meshes):
        bpy.data.meshes.remove(m)


def hexrgb(c):
    c = c.lstrip("#")
    return tuple((int(c[i:i + 2], 16) / 255.0) ** 2.2 for i in (0, 2, 4))


# Surface treatments for mat(tex=...). Coordinates are object space = metres (models are
# built in world coordinates), so a texture keeps its real size on every building.
TEXTURES = ("plain", "brick", "panel", "plaster", "glass", "roof", "wood", "metal", "flat")


def _n(nt, kind, x, y, **inputs):
    node = nt.nodes.new(kind)
    node.location = (x, y)
    for k, v in inputs.items():
        node.inputs[k].default_value = v
    return node


def _vary(nt, l, col, amount, scale, detail=2.0, x=0):
    """col * (1 + amount * (noise - 0.5)): a multiply node fed by noise."""
    tc = nt.nodes.get("tc") or _n(nt, "ShaderNodeTexCoord", -1200, 0)
    tc.name = "tc"
    noise = _n(nt, "ShaderNodeTexNoise", x - 400, -300, Scale=scale, Detail=detail)
    l.new(tc.outputs["Object"], noise.inputs["Vector"])
    ramp = _n(nt, "ShaderNodeMapRange", x - 200, -300)
    ramp.inputs["To Min"].default_value = 1.0 - amount / 2
    ramp.inputs["To Max"].default_value = 1.0 + amount / 2
    l.new(noise.outputs["Fac"], ramp.inputs["Value"])
    mix = _n(nt, "ShaderNodeMix", x, 0)
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    l.new(col, mix.inputs[6])
    l.new(ramp.outputs["Result"], mix.inputs[7])
    return mix.outputs[2]


def _build(m, rgb, rough, metal, emit, tex):
    nt, l = m.node_tree, m.node_tree.links
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = rgb + (1.0,)
        b.inputs["Emission Strength"].default_value = emit
    base = _n(nt, "ShaderNodeRGB", -1000, 200)
    base.outputs[0].default_value = rgb + (1.0,)
    col = base.outputs[0]
    if tex == "flat":
        l.new(col, b.inputs["Base Color"])
        return
    tc = _n(nt, "ShaderNodeTexCoord", -1200, 0)
    tc.name = "tc"
    if tex == "brick":
        br = _n(nt, "ShaderNodeTexBrick", -800, 300, Scale=1.0, **{"Mortar Size": 0.03, "Brick Width": 0.5,
                                                                   "Row Height": 0.2, "Bias": 0.0})
        br.offset, br.squash = 0.5, 1.0
        br.inputs["Color1"].default_value = rgb + (1.0,)
        br.inputs["Color2"].default_value = tuple(c * 0.78 for c in rgb) + (1.0,)
        br.inputs["Mortar"].default_value = tuple(min(1.0, c * 1.25 + 0.05) for c in rgb) + (1.0,)
        # bricks on both visible walls: x and y faces use (y, z) and (x, z)
        sep = _n(nt, "ShaderNodeSeparateXYZ", -1050, 450)
        l.new(tc.outputs["Object"], sep.inputs[0])
        add = _n(nt, "ShaderNodeMath", -950, 450, )
        add.operation = "ADD"
        l.new(sep.outputs[0], add.inputs[0])
        l.new(sep.outputs[1], add.inputs[1])
        comb = _n(nt, "ShaderNodeCombineXYZ", -900, 450)
        l.new(add.outputs[0], comb.inputs[0])
        l.new(sep.outputs[2], comb.inputs[1])
        l.new(comb.outputs[0], br.inputs["Vector"])
        col = br.outputs["Color"]
        col = _vary(nt, l, col, 0.12, 0.6, x=-500)
    elif tex == "panel":
        # concrete: fine grain, big blotches and vertical rain streaks
        col = _vary(nt, l, col, 0.18, 0.35, x=-700)
        col = _vary(nt, l, col, 0.08, 6.0, detail=4.0, x=-500)
        mp = _n(nt, "ShaderNodeMapping", -900, -600)
        mp.inputs["Scale"].default_value = (1.6, 1.6, 0.12)
        l.new(tc.outputs["Object"], mp.inputs["Vector"])
        st = _n(nt, "ShaderNodeTexNoise", -700, -600, Scale=2.5, Detail=3.0)
        l.new(mp.outputs[0], st.inputs["Vector"])
        r = _n(nt, "ShaderNodeMapRange", -500, -600)
        r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = 0.45, 0.75
        r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = 1.0, 0.68
        l.new(st.outputs["Fac"], r.inputs["Value"])
        mix = _n(nt, "ShaderNodeMix", -300, 0)
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        l.new(col, mix.inputs[6])
        l.new(r.outputs["Result"], mix.inputs[7])
        col = mix.outputs[2]
    elif tex == "plaster":
        col = _vary(nt, l, col, 0.10, 0.5, x=-700)
        col = _vary(nt, l, col, 0.06, 9.0, detail=3.0, x=-500)
    elif tex == "roof":
        col = _vary(nt, l, col, 0.22, 1.2, x=-700)
        col = _vary(nt, l, col, 0.16, 14.0, detail=2.0, x=-500)
    elif tex == "wood":
        mp = _n(nt, "ShaderNodeMapping", -900, -600)
        mp.inputs["Scale"].default_value = (0.4, 0.4, 7.0)
        l.new(tc.outputs["Object"], mp.inputs["Vector"])
        wn = _n(nt, "ShaderNodeTexNoise", -700, -600, Scale=3.0, Detail=2.0)
        l.new(mp.outputs[0], wn.inputs["Vector"])
        r = _n(nt, "ShaderNodeMapRange", -500, -600)
        r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = 0.75, 1.2
        l.new(wn.outputs["Fac"], r.inputs["Value"])
        mix = _n(nt, "ShaderNodeMix", -300, 0)
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        l.new(col, mix.inputs[6])
        l.new(r.outputs["Result"], mix.inputs[7])
        col = mix.outputs[2]
    elif tex == "glass":
        # every pane differs: sky reflection, dark room, curtains, the odd lit window
        oi = _n(nt, "ShaderNodeObjectInfo", -1000, -200)
        cr = _n(nt, "ShaderNodeValToRGB", -800, -200)
        e = cr.color_ramp.elements
        e[0].position, e[0].color = 0.0, tuple(c * 0.75 for c in rgb) + (1.0,)
        e[1].position, e[1].color = 0.45, rgb + (1.0,)
        for pos, c in ((0.62, hexrgb("#7c8ca4")), (0.80, hexrgb("#a08868")), (0.93, hexrgb("#c8a060"))):
            el = e.new(pos)
            el.color = c + (1.0,)
        cr.color_ramp.interpolation = "CONSTANT"
        l.new(oi.outputs["Random"], cr.inputs["Fac"])
        col = cr.outputs["Color"]
        b.inputs["Roughness"].default_value = 0.08
        b.inputs["Specular IOR Level"].default_value = 0.8
    elif tex == "metal":
        col = _vary(nt, l, col, 0.10, 3.0, x=-500)
    else:  # plain
        col = _vary(nt, l, col, 0.08, 0.4, x=-700)
        col = _vary(nt, l, col, 0.05, 8.0, detail=3.0, x=-500)
    if tex != "glass":
        # grime in corners and under ledges
        ao = _n(nt, "ShaderNodeAmbientOcclusion", -300, 400, Distance=0.9)
        ao.samples = 8
        l.new(col, ao.inputs["Color"])
        r = _n(nt, "ShaderNodeMapRange", -150, 400)
        r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = 0.6, 1.0
        l.new(ao.outputs["AO"], r.inputs["Value"])
        mix = _n(nt, "ShaderNodeMix", 0, 300)
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        l.new(col, mix.inputs[6])
        l.new(r.outputs["Result"], mix.inputs[7])
        col = mix.outputs[2]
    # rounded edges catch the light
    bev = _n(nt, "ShaderNodeBevel", -200, -400, Radius=0.05)
    bev.samples = 4
    l.new(bev.outputs["Normal"], b.inputs["Normal"])
    l.new(col, b.inputs["Base Color"])


# The look: grey, worn, overcast ("doomer" panel-block towns). Every colour is pulled towards grey
# and a little darker; company colour (magenta) and lights are left alone.
SATURATION, DARKEN, FLAT_SATURATION = 0.5, 0.86, 0.7


def grade(rgb, tex, emit):
    r, g, b = rgb
    if emit or (g < 0.02 and r > 0.3 and b > 0.3):          # lights, company-colour magenta
        return rgb
    sat = FLAT_SATURATION if tex == "flat" else SATURATION
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    k = 1.0 if tex == "flat" else DARKEN
    return tuple(max(0.0, (lum + (c - lum) * sat) * k) for c in rgb)


def mat(color, rough=0.9, metal=0.0, emit=0.0, tex="plain"):
    """A material. tex picks the surface: plain (default: slight variation and grime), brick,
    panel (concrete with rain streaks), plaster, glass (each pane different), roof, wood,
    metal, flat (exactly this colour, for small details and markings)."""
    key = (color, rough, metal, emit, tex)
    if key in _mats:
        return _mats[key]
    assert tex in TEXTURES, tex
    m = bpy.data.materials.new("m%d" % len(_mats))
    m.use_nodes = True
    rgb = grade(hexrgb(color) if isinstance(color, str) else tuple(color), tex, emit)
    _build(m, rgb, rough, metal, emit, tex)
    _mats[key] = m
    _tex_of[m.name] = tex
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


MULLION = "#d8d4c8"


def windows(x0, y0, x1, y1, z0, floors, fh, m, w=1.3, h=1.4, sill=0.8, pitch=3.0, depth=0.08, frame=None, skip=(),
            mull=None):
    """Windows on the visible +X face (x = x1) and +Y face (y = y1) of a block. Every pane is its
    own object, so glass materials (tex="glass") vary from window to window. mull adds the white
    frame cross of a Soviet double window (default: on for glass, off for empty openings; or
    pass a material)."""
    if mull is None:
        mull = _tex_of.get(m.name) == "glass"
    bar = mull if not isinstance(mull, bool) else (mat(MULLION, tex="flat") if mull else None)
    t = 0.07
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
                # (u0, u1) along the wall, (z0, z1) height, d0..d1 out of the wall
                def put(u0, u1, za, zb, d0, d1, mm):
                    if face == "x":
                        box(x1 + d0, u0, za, x1 + d1, u1, zb, mm)
                    else:
                        box(u0, y1 + d0, za, u1, y1 + d1, zb, mm)
                if frame:
                    put(c - w / 2 - 0.15, c + w / 2 + 0.15, z - 0.15, z + h + 0.15, 0, depth, frame)
                put(c - w / 2, c + w / 2, z, z + h, 0, depth * 2, m)
                if bar:
                    d0, d1 = depth * 2, depth * 2 + 0.03
                    put(c - t / 2, c + t / 2, z, z + h, d0, d1, bar)
                    put(c - w / 2, c + w / 2, z + h * 0.68 - t / 2, z + h * 0.68 + t / 2, d0, d1, bar)
                    for u in (c - w / 2, c + w / 2 - t):
                        put(u, u + t, z, z + h, d0, d1, bar)
                    for zz in (z, z + h - t):
                        put(c - w / 2, c + w / 2, zz, zz + t, d0, d1, bar)


def bands(x0, y0, x1, y1, z0, floors, fh, m, t=0.25, out=0.05):
    """Horizontal panel joints / floor slabs on the visible faces."""
    for fl in range(1, floors + 1):
        z = z0 + fl * fh
        box(x1, y0, z - t / 2, x1 + out, y1 + out, z + t / 2, m)
        box(x0, y1, z - t / 2, x1 + out, y1 + out, z + t / 2, m)


def ground_slab(x0, y0, x1, y1, m, h=0.15):
    return box(x0, y0, 0, x1, y1, h, m)


# ---- lettering and sculpture -------------------------------------------------------------

_fonts = {}
FONT_FILES = ("/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")


def _font():
    if "f" not in _fonts:
        import os
        path = next((p for p in FONT_FILES if os.path.exists(p)), None)
        _fonts["f"] = bpy.data.fonts.load(path) if path else None
    return _fonts["f"]


def text(s, x, y, z, size, m, face="x", depth=0.12, width=None):
    """Upright letters standing on a visible face, readable on screen.
    face "x": the letters face +X (lower left) and run along +Y from (x, y, z);
    face "y": they face +Y (lower right) and run along -X from (x, y, z).
    z is the baseline. width squeezes the line to that many metres."""
    cu = bpy.data.curves.new("txt", "FONT")
    cu.body = s
    f = _font()
    if f:
        cu.font = f
    cu.size = size
    cu.extrude = depth / 2
    cu.align_x = "LEFT"
    ob = bpy.data.objects.new("txt", cu)
    bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.curves.remove(cu)
    xs = [v.co.x for v in me.vertices]
    span = (max(xs) - min(xs)) if xs else 1.0
    k = (width / span) if width else 1.0
    for v in me.vertices:
        u, h, d = (v.co.x - min(xs)) * k, v.co.y, v.co.z + depth / 2
        v.co = (x + d, y + u, z + h) if face == "x" else (x - u, y + d, z + h)
    me.materials.append(m)
    o = bpy.data.objects.new("txt", me)
    bpy.context.scene.collection.objects.link(o)
    return o


def limb(p0, p1, r0, r1, m, n=10, smooth=True):
    """A tapered round bar from point p0 (radius r0) to p1 (radius r1): arms, legs, poles."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    ob = cyl(0, 0, 0, d.length, r0, m, n=n, r1=r1)
    ob.matrix_world = __import__("mathutils").Matrix.Translation(p0) @ \
        d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    if smooth:
        for poly in ob.data.polygons:
            poly.use_smooth = True
    return ob


def ball(x, y, z, r, m, sx=1.0, sy=1.0, sz=1.0, n=12):
    """A (squashed) sphere: heads, domes, shrubs."""
    verts, faces = [], []
    rings = n // 2
    for i in range(rings + 1):
        t = math.pi * i / rings
        for j in range(n):
            a = 2 * math.pi * j / n
            verts.append((x + r * sx * math.sin(t) * math.cos(a), y + r * sy * math.sin(t) * math.sin(a), z + r * sz * math.cos(t)))
    for i in range(rings):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            faces.append((a, b, b + n, a + n))
    ob = mesh(verts, faces, m, "ball")
    for poly in ob.data.polygons:
        poly.use_smooth = True
    return ob


def rod(x0, y0, z0, x1, y1, z1, t, m):
    """A thin square bar between two points (lattice frames, railings)."""
    return limb((x0, y0, z0), (x1, y1, z1), t, t, m, n=4, smooth=False)


# ---- light that moves ----------------------------------------------------------------------
# OpenTTD animates some palette colours (docs/guide/glow.md). A model says which of its parts take part; render.py
# then renders a second, exact picture of only those parts (glow_pass) and glow.py turns it into animated pixels.

GLOW_CODES = ("fire", "red_a", "red_b", "lamp0", "lamp1", "lamp2", "lamp3")


def glow(obs, kind, bright=1.0, only=False, axis=(0, 0, 1), wave=4.0, noise=0.0, grain=0.5):
    """Mark an object (or a list of them) as light that the game animates; returns it.
    kind    fire: flames and molten metal, seven steps from red-orange to yellow that run along `axis`, one round per
            `wave` metres (noise: how much a random pattern with `grain` metres per blob breaks up the front, 0..1);
            red_a, red_b: red lamps that blink in turn; lamp0 .. lamp3: yellow lamps lit one after the other, 3 2 1 0, dark in between
    bright  1.0 = the palette's own colour, less is darker, up to 2.0 goes towards white
    only    the part exists only as light: the normal render does not show it (a lamp drawn larger, to be readable at 1x)"""
    assert kind in GLOW_CODES, kind
    for ob in (obs if isinstance(obs, (list, tuple)) else (obs,)):
        ob["glow"] = [GLOW_CODES.index(kind) + 1, bright, wave, noise, grain, *axis]
        if only:
            ob["glow_only"] = 1
            ob.hide_render = True
    return obs


def blinker(x, y, z, r, kind, bright=1.1):
    """A lamp that only exists as light (glow only=True), a ball of radius r."""
    return glow(ball(x, y, z, r, mat("#ff2010", emit=1.0, tex="flat"), n=8), kind, bright, only=True)


def glow_pass(path):
    """Render only the glow parts, unlit and without anti-aliasing, hidden by whatever stands before them:
    red = 30 x kind, green = the place in the colour wave, blue = brightness (128 = 1.0). No glow parts: no file."""
    sc = bpy.context.scene
    parts = [o for o in bpy.data.objects if o.type == "MESH" and "glow" in o]
    if not parts:
        import os
        if os.path.exists(path):
            os.remove(path)
        return False

    def emission(name):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        em, out = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(em.outputs[0], out.inputs["Surface"])
        return m, nt, em

    def math_node(nt, op, a, b=0.0):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                nt.links.new(v, n.inputs[i])
        return n.outputs[0]

    dark, _, em = emission("glow_dark")
    em.inputs["Color"].default_value = (0, 0, 0, 1)
    made = {}
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        m = dark
        if "glow" in o:
            o.hide_render = False
            key = tuple(round(float(v), 4) for v in o["glow"])
            if key not in made:
                code, bright, wave, noise, grain, *axis = key
                m, nt, em = emission("glow")
                pos = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
                dot = nt.nodes.new("ShaderNodeVectorMath")
                dot.operation = "DOT_PRODUCT"
                nt.links.new(pos, dot.inputs[0])
                dot.inputs[1].default_value = axis
                ph = math_node(nt, "DIVIDE", dot.outputs["Value"], wave)
                if noise:
                    tx = nt.nodes.new("ShaderNodeTexNoise")
                    tx.inputs["Scale"].default_value = 1.0 / grain
                    tx.inputs["Detail"].default_value = 1.0
                    nt.links.new(pos, tx.inputs["Vector"])
                    ph = math_node(nt, "ADD", ph, math_node(nt, "MULTIPLY", tx.outputs["Fac"], 2.5 * noise))
                ph = math_node(nt, "MULTIPLY", math_node(nt, "FRACT", ph), 0.996)
                col = nt.nodes.new("ShaderNodeCombineColor")
                col.inputs[0].default_value = 30.0 * code / 255.0
                nt.links.new(ph, col.inputs[1])
                col.inputs[2].default_value = min(1.0, bright * 128.0 / 255.0)
                nt.links.new(col.outputs[0], em.inputs["Color"])
                made[key] = m
            m = made[key]
        if o.data.users > 1:
            o.data = o.data.copy()
        o.data.materials.clear()
        o.data.materials.append(m)
        for p in o.data.polygons:
            p.material_index = 0
    c, v, r = sc.cycles, sc.view_settings, sc.render
    old = c.samples, c.pixel_filter_type, c.filter_width, v.view_transform, r.film_transparent, r.filter_size
    c.samples, c.pixel_filter_type, c.filter_width, v.view_transform = 1, "BOX", 0.01, "Raw"
    r.filepath = path
    bpy.ops.render.render(write_still=True)
    c.samples, c.pixel_filter_type, c.filter_width, v.view_transform, r.film_transparent, r.filter_size = old
    return True
