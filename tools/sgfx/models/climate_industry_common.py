"""Shared parts for the climate industries: snow for the sub-arctic (Norilsk, Yakutsk), sun screens,
tiles and poplars for the sub-tropics (Uzbek and Turkmen SSR), and the build() that places them.

Kinds registered here live in models.industry.KINDS like master's, but every climate kind takes
`stage` (0..3) and `part` itself and is listed in CLIMATE, so climate_industry.build() can clip it at
the ground-sprite edges G0..G1 (a yard drawn in a building sprite then lines up with the ground) and
lay snow on it (SNOWY kinds).
"""
import inspect
import math
import os
import bmesh
import bpy
from mathutils import Vector
import kit
from kit import box, cyl, cone, gable, hip, mat, text, rod, limb, ball, mesh
import models.industry as I
from models.industry import (KINDS, GROUNDS, beam, pipe, lattice, ribbon_windows, windows_on, gate, flat_roof,
                             panel_wall, stack, slogan, fence, tank, _rand, _speckle, _objs, bake, zclip, scaffold,
                             TILE, CONC, CONC_D, RAW, SILICATE, BRICK, RUST, RUST_D, STEEL, STEEL_D, ROOF, SHIFER,
                             GLASS, DIRT, RED, WHITE, YELLOW, CC)
from models.town import _clip, _shift, G0, G1
from models.bld import crane

CLIMATE = {}            # kind name -> dict(snow=bool, ground=bool)

SNOW = "#eef0f2"
SNOW_D = "#c4c8cc"       # trodden, shaded snow
SNOW_DIRT = "#8c8478"    # snow churned with dirt and coal dust
ALU = "#b8bcbc"          # aluminium cladding of heating mains
PANEL_N = "#b4b0a4"      # Norilsk panel (faded beige-grey)
CORR = "#8c9090"         # corrugated sheet
CORR_D = "#6c7070"

OCHRE = "#d0b07c"        # Central Asian ochre concrete / plaster
OCHRE_D = "#a88c60"
CHALK = "#e8e0cc"        # whitewashed concrete
TILE_B = "#2c6cb8"       # glazed blue tiles
TILE_T = "#2c9cb0"       # turquoise tiles
TILE_W = "#e8e8e0"
SAND = "#c8b088"
SAND_D = "#a89068"
POPLAR = "#4c6c28"


def ckind(snow=False, ground=False, window=False):
    """Register a climate kind: f(stage=, part=, **kw) builds the whole structure in industry coordinates.
    window=True: the kind cuts and moves its tile itself (models/industry_pit.py window_terrain)."""
    def deco(f):
        KINDS[f.__name__] = f
        CLIMATE[f.__name__] = dict(snow=snow, ground=ground, window=window)
        if ground:
            GROUNDS.add(f.__name__)
        return f
    return deco


def build(kind, stage=3, part=None, dx=0, dy=0, **kw):
    if kind not in CLIMATE:
        return I.build(kind, stage=stage, part=part, dx=dx, dy=dy, **kw)
    before = set(bpy.data.objects)
    _cbuild(kind, stage, part, dx, dy, **kw)
    if not os.environ.get("SGFX_COPLANAR"):
        objs = _objs(before)
        bake(objs)
        I.decoplanar(objs)
    I.decc(before, kw.get("kind_", kind), KINDS[kind].__module__)


def _cbuild(kind, stage=3, part=None, dx=0, dy=0, **kw):
    before = set(bpy.data.objects)
    f = KINDS[kind]
    ps = inspect.signature(f).parameters
    if "stage" in ps:
        kw["stage"] = stage
    if "part" in ps:
        kw["part"] = part or (0, 0)
    f(**kw)
    if CLIMATE[kind].get("window"):
        return
    objs = _objs(before)
    bake(objs)
    sn = CLIMATE[kind]["snow"]
    if sn:
        snowify(before, **(sn if isinstance(sn, dict) else {}))
    objs = _objs(before)
    px, py = part if part is not None else (0, 0)
    _clip(objs, px * TILE + G0, py * TILE + G0, px * TILE + G1, py * TILE + G1)
    objs = _objs(before)
    if px or py or dx or dy:
        _shift(objs, -px * TILE - dx, -py * TILE - dy)


# ---------------------------------------------------------------- snow

NOSNOW = "nosnow"


# Snow on the sub-arctic industries (the rule; also in docs/THEMING.md section 4):
#   forest       full snow: the game only founds it well above the snow line;
#   farm         no snow at all: the game only founds it below the snow line;
#   everything else that exists only in the sub-arctic (gold mine, paper mill, printing works) and the arctic
#                oil wells may stand on either side of the line, with one set of sprites: a thin old dusting in
#                patches on the roofs (heated buildings: the roof and its plant show through) over bare, swept
#                yards with a few dirty remains. That fits green tundra as well as snow;
#   sprites shared with the other climates (coal mine, power station, refinery, food plant...) stay bare.

def old_snow(cover=0.45, scale=0.3):
    """Thin old snow: white patches with soft ragged edges, nothing (transparent) between them.
    cover = the share of the surface under snow."""
    key = "old_snow_%.2f_%.2f" % (cover, scale)
    m = bpy.data.materials.get(key)
    if m is not None:
        return m
    m = mat("#d3d7d9", rough=0.95, tex="plaster").copy()
    m.name = key
    nt, L = m.node_tree, m.node_tree.links
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    big = nt.nodes.new("ShaderNodeTexNoise")
    big.inputs["Scale"].default_value, big.inputs["Detail"].default_value = scale, 5.0
    big.inputs["Roughness"].default_value = 0.62
    L.new(tc.outputs["Object"], big.inputs["Vector"])
    r = nt.nodes.new("ShaderNodeMapRange")
    # the noise is bell-shaped round 0.5: shift the threshold by the wanted cover
    t = 0.5 + (0.5 - cover) * 0.42
    r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = t - 0.02, t + 0.05
    L.new(big.outputs["Fac"], r.inputs["Value"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx = nt.nodes.new("ShaderNodeMixShader")
    L.new(r.outputs["Result"], mx.inputs[0])
    L.new(tr.outputs[0], mx.inputs[1])
    L.new(bsdf.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], out.inputs["Surface"])
    return m


def snowify(before, thick=0.14, nz=0.42, zmin=0.25, min_area=0.3, min_width=0.3, m=None, full=False, cover=0.45):
    """Lay snow on every upward face (roofs, ledges, tank tops, pipes) of the meshes made since `before`;
    objects named "nosnow*" (hot stacks, glass) stay bare. Default: a thin patchy dusting (old_snow);
    full=True: a deep closed layer (the forest)."""
    m = m or (mat(SNOW, tex="plaster") if full else old_snow(cover))
    vs, fs = [], []
    up = Vector((0, 0, 1))
    for o in _objs(before):
        if o.name.startswith(NOSNOW) or o.name.startswith("snow") or o.name.startswith("txt"):
            continue
        mats = o.data.materials
        if mats and kit._tex_of.get(mats[0].name) == "glass":
            continue
        me = o.data
        for p in me.polygons:
            n = p.normal
            if n.z < nz or p.area < min_area:
                continue
            cs = [me.vertices[i].co.copy() for i in p.vertices]
            if min(c.z for c in cs) < zmin:
                continue
            longest = max((cs[i] - cs[(i + 1) % len(cs)]).length for i in range(len(cs)))
            if p.area / longest < min_width:          # thin strips (joints, sills, rails) stay bare
                continue
            k = len(cs)
            b = len(vs)
            if not full:                              # one sheet, each at its own height (coplanar ones shade black)
                lift = n * (0.02 + 0.0011 * (len(fs) % 23))
                vs += [tuple(c + lift) for c in cs]
                fs.append(tuple(range(b, b + k)))
                continue
            lift = n * 0.02
            for c in cs:
                vs.append(tuple(c + lift + up * thick))
            for c in cs:
                vs.append(tuple(c + lift))
            fs.append(tuple(range(b, b + k)))
            for i in range(k):                    # the rim of the snow layer
                j = (i + 1) % k
                fs.append((b + k + i, b + k + j, b + j, b + i))
    if fs:
        ob = mesh(vs, fs, m, "snow")
        for p in ob.data.polygons:
            p.use_smooth = False


def snow_sheet(x0=G0, y0=G0, x1=G1, y1=G1, seed=1, dirt=0.5, z=0.02, colour="#87837a", cover=0.2):
    """A swept yard in the north (drawn in building sprites): packed gravel with damp and oily patches, wheel
    tracks, and what is left of the snow in thin dirty patches."""
    from models.industry import blotches
    box(x0, y0, 0, x1, y1, z, mat(colour, tex="roof"))
    blotches(x0 + 0.5, y0 + 0.5, x1 - 0.5, y1 - 0.5, int(6 + 12 * dirt * (x1 - x0) / 16), ("#767268", "#918d82", "#6c685e"), seed, z + 0.001,
             s=(0.4, 1.5))
    mesh([(x0, y0, z + 0.004), (x1, y0, z + 0.004), (x1, y1, z + 0.004), (x0, y1, z + 0.004)], [(0, 1, 2, 3)],
         old_snow(cover, 0.45), "snow")
    return z


def drift(x0, y0, x1, y1, h=0.6, seed=0, m=None):
    """A soft snow drift / plough ridge: a rounded heap stretched over the rectangle."""
    from models.industry_coal import heap
    m = m or mat("#c4c8ca", tex="plaster")
    r = max(x1 - x0, y1 - y0) / 2
    sx, sy = (x1 - x0) / (2 * r), (y1 - y0) / (2 * r)
    ob = heap((x0 + x1) / 2, (y0 + y1) / 2, r, h, m, seed=seed, sx=sx, sy=sy)
    ob.name = "snowdrift"
    return ob


def heat_main(p0, p1, z=1.3, n=2, step=4.0, r=0.32, gap=0.85):
    """Above-ground heating main (permafrost: nothing is buried): n pipes in aluminium cladding on
    concrete T-supports, along the straight line p0 -> p1 (x, y)."""
    p0, p1 = Vector((p0[0], p0[1], 0)), Vector((p1[0], p1[1], 0))
    d = p1 - p0
    L = d.length
    if L < 1e-6:
        return
    u = d / L
    side = Vector((-u.y, u.x, 0))
    am = mat(ALU, rough=0.45, metal=0.6, tex="metal")
    cm = mat(CONC_D, tex="panel")
    for k in range(n):
        off = side * ((k - (n - 1) / 2) * gap)
        a, b = p0 + off, p1 + off
        limb((a.x, a.y, z + r), (b.x, b.y, z + r), r, r, am, n=10)
        for s in range(int(L / 2.0) + 1):             # cladding bands
            c = a + u * min(L, s * 2.0)
            limb((c.x - u.x * 0.04, c.y - u.y * 0.04, z + r), (c.x + u.x * 0.04, c.y + u.y * 0.04, z + r), r + 0.03, r + 0.03,
                 mat("#8c9090", metal=0.5, tex="flat"), n=10)
    ns = max(1, int(L / step))
    w = (n - 1) * gap / 2 + r + 0.15
    for s in range(ns + 1):
        c = p0 + u * (L * s / ns)
        box(c.x - 0.18, c.y - 0.18, 0, c.x + 0.18, c.y + 0.18, z, cm)
        q0, q1 = c - side * w, c + side * w
        box(min(q0.x, q1.x) - 0.12, min(q0.y, q1.y) - 0.12, z - 0.2, max(q0.x, q1.x) + 0.12, max(q0.y, q1.y) + 0.12, z, cm)


def piles(x0, y0, x1, y1, h, pitch=3.0, r=0.22):
    """Concrete piles under a building on permafrost (the ventilated gap keeps the ground frozen)."""
    cm = mat("#8c8a84", tex="panel")
    nx, ny = max(1, int((x1 - x0) / pitch)), max(1, int((y1 - y0) / pitch))
    for i in range(nx + 1):
        for j in range(ny + 1):
            x, y = x0 + 0.4 + (x1 - x0 - 0.8) * i / nx, y0 + 0.4 + (y1 - y0 - 0.8) * j / ny
            box(x - r, y - r, 0, x + r, y + r, h, cm)
    box(x0, y0, h - 0.35, x1, y1, h, mat(CONC_D, tex="panel"))          # grillage


def stilt_block(x0, y0, x1, y1, floors, h0=1.6, fh=3.0, wall=PANEL_N, joint="#7c7870", stripe=None, roof_z=None):
    """A Norilsk-style panel block on piles: ventilated gap, panel walls, windows, entrance stair."""
    piles(x0, y0, x1, y1, h0)
    top = h0 + floors * fh
    box(x0, y0, h0, x1, y1, top, mat(wall, tex="panel"))
    # uniform industrial glass with the white double-window cross and a concrete surround (as temperate)
    kit.windows(x0, y0, x1, y1, h0, floors, fh, mat("#3c4458", rough=0.12, metal=0.35, tex="flat"), w=1.4, h=1.4, sill=0.8,
                pitch=3.0, mull=True, frame=mat("#9a968c", tex="panel"))
    kit.bands(x0, y0, x1, y1, h0, floors - 1, fh, mat(joint), t=0.16, out=0.04)
    if stripe:
        for face in ("x", "y"):
            if face == "x":
                box(x1, y0, top - 0.9, x1 + 0.05, y1, top - 0.4, mat(stripe, tex="flat"))
            else:
                box(x0, y1, top - 0.9, x1, y1 + 0.05, top - 0.4, mat(stripe, tex="flat"))
    box(x0, y0, top, x1, y1, top + 0.5, mat(joint, tex="panel"))
    box(x0 + 0.3, y0 + 0.3, top, x1 - 0.3, y1 - 0.3, top + 0.3, mat(ROOF, tex="roof"))
    return top + 0.5


def stair(face, x1, y1, u, h, w=1.4):
    """Outdoor steel stair up to a raised door (with its little canopy)."""
    sm = mat(STEEL_D, metal=0.4)
    n = max(2, int(h / 0.3))
    for k in range(n):
        z = h * (k + 1) / n
        d = 0.3 * (n - k)
        if face == "x":
            box(x1, u - w / 2, z - 0.08, x1 + d, u + w / 2, z, sm)
        else:
            box(u - w / 2, y1, z - 0.08, u + w / 2, y1 + d, z, sm)
    if face == "x":
        box(x1, u - 0.6, h, x1 + 0.05, u + 0.6, h + 2.2, mat("#5c3c20"))
        box(x1, u - w / 2 - 0.2, h + 2.4, x1 + 1.2, u + w / 2 + 0.2, h + 2.6, mat(CONC_D))
    else:
        box(u - 0.6, y1, h, u + 0.6, y1 + 0.05, h + 2.2, mat("#5c3c20"))
        box(u - w / 2 - 0.2, y1, h + 2.4, u + w / 2 + 0.2, y1 + 1.2, h + 2.6, mat(CONC_D))


def corrugated(face, x0, y0, x1, y1, z0, z1, colour=CORR_D, pitch=0.5):
    """Ribs of profiled sheeting on a visible wall."""
    m = mat(colour, metal=0.3, tex="flat")
    if face == "x":
        n = int((y1 - y0) / pitch)
        for k in range(n):
            yy = y0 + (k + 0.25) * pitch
            box(x1, yy, z0, x1 + 0.05, yy + pitch * 0.4, z1, m)
    else:
        n = int((x1 - x0) / pitch)
        for k in range(n):
            xx = x0 + (k + 0.25) * pitch
            box(xx, y1, z0, xx + pitch * 0.4, y1 + 0.05, z1, m)


def shed(x0, y0, x1, y1, h, colour=CORR, roof=SHIFER, along="y", rise=1.4, ribs=True):
    """A profiled-sheet industrial shed with a low gable roof."""
    box(x0, y0, 0, x1, y1, h, mat(colour, rough=0.6, metal=0.3, tex="metal"))
    if ribs:
        corrugated("x", x0, y0, x1, y1, 0.3, h, colour="#7c8080" if colour == CORR else colour)
        corrugated("y", x0, y0, x1, y1, 0.3, h, colour="#7c8080" if colour == CORR else colour)
    gable(x0, y0, x1, y1, h, rise, mat(roof, tex="roof"), along=along, over=0.3)


def hot_stack(x, y, h, r0, r1=None, bands=True, z0=0.0, m=None):
    """A chimney that keeps its top free of snow (it is warm), with a plume of steam."""
    before = set(bpy.data.objects)
    stack(x, y, h, r0, r1, bands=bands, z0=z0, m=m)
    for o in _objs(before):
        o.name = NOSNOW + o.name


def steam(x, y, z, r=1.0, n=4, seed=0, drift_=(1.2, 0.6)):
    """A puff of white steam (vents of a heated building, cooling of a mill)."""
    rnd = _rand(seed)
    sm = mat("#e4e6e8", rough=1.0, tex="plaster")
    for k in range(n):
        rr = r * (1.0 + 0.35 * k)
        ob = ball(x + drift_[0] * k * r * 0.8, y + drift_[1] * k * r * 0.8, z + k * r * 0.9, rr, sm,
                  sx=1.0 + rnd() * 0.3, sy=0.9 + rnd() * 0.3, sz=0.75, n=10)
        ob.name = NOSNOW + "steam"


# ---------------------------------------------------------------- construction

def construct(objs, stage, crane_=True):
    """Construction stages for climate kinds (like models.industry.construct, but over any extent so
    multi-tile models work): 0 = slab with rebar, 1 = lower third in raw concrete with scaffolding,
    2 = three quarters with a crane."""
    if not objs:
        return []
    x0, y0, z0, x1, y1, z1 = I._bounds(objs)
    if stage == 0:
        for o in objs:
            bpy.data.objects.remove(o, do_unlink=True)
        box(x0, y0, 0, x1, y1, 0.35, mat(RAW, tex="panel"))
        box(x0 + 0.8, y0 + 0.8, 0.35, x1 - 0.8, y1 - 0.8, 0.37, mat("#5c5850", tex="roof"))
        rm = mat(RUST, rough=0.6, tex="flat")
        nx, ny = max(2, int((x1 - x0) / 2.5)), max(2, int((y1 - y0) / 2.5))
        for i in range(nx + 1):
            for j in range(ny + 1):
                if i in (0, nx) or j in (0, ny):
                    x, y = x0 + 0.3 + (x1 - x0 - 0.6) * i / nx, y0 + 0.3 + (y1 - y0 - 0.6) * j / ny
                    box(x - 0.04, y - 0.04, 0.35, x + 0.04, y + 0.04, 1.6, rm)
        box(x0 + 1.0, y1 - 3.0, 0.37, x0 + 3.0, y1 - 1.6, 0.9, mat("#8c6c44", tex="wood"))
        box(x0 + 1.1, y1 - 2.9, 0.9, x0 + 2.9, y1 - 1.7, 1.5, mat(RAW, tex="panel"))
        return []
    h = max(2.5, (z1 - z0) * (0.38 if stage == 1 else 0.75))
    objs = zclip(objs, h)
    raw, rust = mat(RAW, tex="panel"), mat(RUST_D, rough=0.7, metal=0.3)
    for o in objs:
        t = kit._tex_of.get(o.data.materials[0].name, "plain") if o.data.materials else "plain"
        o.data.materials[0] = rust if t == "metal" else raw
    scaffold(x0, y0, x1, y1, h + 1.0)
    if stage == 2 and crane_ and x1 - x0 > 5 and y1 - y0 > 5:
        crane(x0 + 1.0, y0 + 1.0, h + 6, jib=7)
    return objs


def staged(stage, structure, yard=None, site=None):
    """Build `structure()` (the finished buildings), turned into construction stage `stage`, on
    `yard()` (finished) or `site()` (stages 0..2). Grounds are built after, so they are never cut."""
    parts = structure if isinstance(structure, (list, tuple)) else (structure,)
    for f in parts:                     # each building goes up on its own (own slab, scaffold, crane)
        before = set(bpy.data.objects)
        f()
        objs = _objs(before)
        bake(objs)
        if stage < 3:
            construct(objs, stage, crane_=f is parts[0])
    if stage < 3:
        if site:
            site()
    elif yard:
        yard()


# ---------------------------------------------------------------- Central Asia

def ganch_screen(face, x1, y1, u0, u1, z0, z1, m=None, cell=0.5, depth=0.12, out=0.0):
    """Panjara sun screen: a grid of small concrete cells with diagonals (a ganch lattice), standing in
    front of a visible wall (face x: wall at x = x1, u along y; face y: wall at y = y1, u along x)."""
    m = m or mat(CHALK, tex="plaster")
    t = 0.07
    nu, nz = max(1, int((u1 - u0) / cell)), max(1, int((z1 - z0) / cell))
    cu, cz = (u1 - u0) / nu, (z1 - z0) / nz

    def b(ua, ub, za, zb):
        if face == "x":
            box(x1 + out, ua, za, x1 + out + depth, ub, zb, m)
        else:
            box(ua, y1 + out, za, ub, y1 + out + depth, zb, m)
    for i in range(nu + 1):
        u = u0 + i * cu
        b(u - t, u + t, z0, z1)
    for k in range(nz + 1):
        z = z0 + k * cz
        b(u0, u1, z - t, z + t)
    # diagonals: an eight-point star pattern reads as a fine diamond hatch
    for i in range(nu):
        for k in range(nz):
            ua, za = u0 + i * cu, z0 + k * cz
            if (i + k) % 2 == 0:
                if face == "x":
                    rod(x1 + out + depth / 2, ua, za, x1 + out + depth / 2, ua + cu, za + cz, 0.035, m)
                else:
                    rod(ua, y1 + out + depth / 2, za, ua + cu, y1 + out + depth / 2, za + cz, 0.035, m)
            else:
                if face == "x":
                    rod(x1 + out + depth / 2, ua + cu, za, x1 + out + depth / 2, ua, za + cz, 0.035, m)
                else:
                    rod(ua + cu, y1 + out + depth / 2, za, ua, y1 + out + depth / 2, za + cz, 0.035, m)


def tile_band(x0, y0, x1, y1, z, h=0.5, colour=TILE_B, out=0.04, faces="xy", pattern=True):
    """A frieze of glazed tiles round the visible faces (blue with a white zigzag)."""
    m = mat(colour, rough=0.25, tex="flat")
    w = mat(TILE_W, rough=0.3, tex="flat")
    if "x" in faces:
        box(x1, y0, z, x1 + out, y1, z + h, m)
    if "y" in faces:
        box(x0, y1, z, x1, y1 + out, z + h, m)
    if not pattern:
        return
    step = 0.9
    if "x" in faces:
        n = int((y1 - y0) / step)
        for k in range(n):
            u = y0 + (k + 0.5) * step
            box(x1 + out, u - 0.12, z + h * 0.35, x1 + out + 0.02, u + 0.12, z + h * 0.65, w)
    if "y" in faces:
        n = int((x1 - x0) / step)
        for k in range(n):
            u = x0 + (k + 0.5) * step
            box(u - 0.12, y1 + out, z + h * 0.35, u + 0.12, y1 + out + 0.02, z + h * 0.65, w)


def dome(x, y, z, r, colour=TILE_B, drum=0.0, ribs=True):
    """A tiled dome (on a short drum), the blue of Samarkand."""
    m = mat(colour, rough=0.25, tex="flat")
    if drum:
        cyl(x, y, z, z + drum, r * 1.02, mat(OCHRE, tex="plaster"), n=20)
        z += drum
    ball(x, y, z, r, m, sz=1.1, n=20)
    if ribs:
        for k in range(8):
            a = 2 * math.pi * k / 8
            pts = [(x + r * 1.01 * math.cos(t) * math.cos(a), y + r * 1.01 * math.cos(t) * math.sin(a), z + r * 1.11 * math.sin(t))
                   for t in (0.0, 0.5, 1.0, 1.4)]
            for p0, p1 in zip(pts, pts[1:]):
                limb(p0, p1, 0.04, 0.04, mat("#1c4c88", tex="flat"), n=4, smooth=False)
    cyl(x, y, z + r * 1.08, z + r * 1.3, 0.08, mat("#b89838", metal=0.6, tex="flat"), n=6)


def poplar(x, y, h, seed=0):
    """The Uzbek pyramidal poplar of the sub-tropical landscape (models/climate_trees.py), h metres tall."""
    from models.industry_vehicles import tree
    tree(x, y, "poplar_pyr", h=h, seed=seed)


def fruit_tree(x, y, h, seed=0, blossom=False, fruit="#c87830"):
    """An orchard tree of the sub-tropical landscape: apricot (orange fruit) or walnut, h metres tall."""
    from models.industry_vehicles import tree
    tree(x, y, "apricot" if fruit in ("#c87830", "#d08830") else "walnut", h=h, seed=seed)


def aryk(x0, y0, x1, y1, along="x", w=0.8):
    """An irrigation ditch lined with concrete, water in it, running through the rectangle."""
    cm = mat("#a8a090", tex="panel")
    wm = mat("#4c6c74", rough=0.1, tex="flat")
    if along == "x":
        yc = (y0 + y1) / 2
        box(x0, yc - w / 2 - 0.15, -0.02, x1, yc + w / 2 + 0.15, 0.08, cm)
        box(x0, yc - w / 2, 0.081, x1, yc + w / 2, 0.085, wm)
    else:
        xc = (x0 + x1) / 2
        box(xc - w / 2 - 0.15, y0, -0.02, xc + w / 2 + 0.15, y1, 0.08, cm)
        box(xc - w / 2, y0, 0.081, xc + w / 2, y1, 0.085, wm)


def dust_sheet(x0=G0, y0=G0, x1=G1, y1=G1, seed=1, colour=SAND, z=0.02, n=10):
    """Dusty packed earth over a yard (sub-tropical counterpart of snow_sheet)."""
    box(x0, y0, 0, x1, y1, z, mat(colour, tex="roof"))
    _speckle(x0 + 0.5, y0 + 0.5, x1 - 0.5, y1 - 0.5, n, (SAND_D, "#b8a07c", "#8c7c5c"), seed, z=z + 0.002, s=(0.8, 2.4))
    return z


def flag(x, y, z, h=4.0, face="y"):
    box(x, y, z, x + 0.1, y + 0.1, z + h, mat(STEEL, metal=0.5))
    if face == "y":
        box(x + 0.1, y, z + h - 1.3, x + 1.9, y + 0.06, z + h - 0.1, mat(RED, tex="flat"))
    else:
        box(x, y + 0.1, z + h - 1.3, x + 0.06, y + 1.9, z + h - 0.1, mat(RED, tex="flat"))


def truck(x, y, face="x", colour="#5c6c4c", body="#6c7c5c", cargo=None, cab_col=None, kind=None, sign=None,
          sign_col="#2c5c9c", cab="gaz53"):
    """A GAZ-53 lorry of models/trucks.py, scaled to about 5.6 m: a box van in the body colour (sign on
    its sides), or with cargo a dropside with crates; kind="logs" a timber lorry, kind="tipper" a tipper
    with ore."""
    from models.industry_vehicles import put, lorry
    if kind is None:
        kind = "box" if cargo is None else "flat"
    load = {"tipper": "ore", "flat": cargo}.get(kind)
    put(lorry, x, y, 0.0, 90.0 if face == "y" else 0.0, scale=0.88, cab=cab, body=kind, col=cab_col or colour,
        body_col=body, load=load, sign=sign, sign_col=sign_col)
