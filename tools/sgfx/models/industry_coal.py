"""Coal mine (shakhta) and iron ore mine. Kinds register into models.industry.KINDS."""
import math
from kit import box, cyl, cone, gable, mat, text, rod, limb, ball
from models.industry import (kind, gkind, beam, pipe, lattice, wheel, ribbon_windows, windows_on, gate, flat_roof,
                             panel_wall, stack, sign, fence, _speckle, _rand, TILE,
                             CONC, CONC_D, RAW, SILICATE, BRICK, RUST, RUST_D, STEEL, STEEL_D, ROOF, SHIFER, COAL,
                             RED, WHITE, DIRT)

GALLERY_X = 12.0          # where the coal gallery crosses from the headframe tile into the plant tile


def gallery(y0, z0, y1, z1, x=GALLERY_X, w=2.2, h=2.2, wall=SHIFER):
    """An enclosed inclined conveyor gallery along +Y, corrugated sheet walls, a strip of windows."""
    beam((x, y0, z0), (x, y1, z1), w, h, mat(wall, tex="roof"))
    beam((x, y0, z0 + h), (x, y1, z1 + h), w + 0.3, 0.15, mat(ROOF, tex="roof"))
    beam((x, y0, z0 - 0.25), (x, y1, z1 - 0.25), w + 0.1, 0.25, mat(RUST_D, rough=0.7, tex="metal"))
    # small windows along the +X side
    n = max(1, int(abs(y1 - y0) / 1.6))
    for i in range(n):
        t = (i + 0.5) / n
        y, z = y0 + (y1 - y0) * t, z0 + (z1 - z0) * t
        box(x + w / 2, y - 0.3, z + 1.1, x + w / 2 + 0.05, y + 0.3, z + 1.6, mat("#3c4050", tex="flat"))


def trestle(x, y, z, w=2.0, m=None):
    m = m or mat(RUST_D, rough=0.7, metal=0.3, tex="metal")
    lattice(x - w / 2, y - 0.5, x + w / 2, y + 0.5, 0, z, m, t=0.1, step=2.2, faces="XY")


# ---------------------------------------------------------------- coal mine

@kind
def coal_headframe(frame=0, ore=False):
    """Shaft head: brick shaft building, steel headframe with two sheave wheels and back-leg struts,
    the coal gallery leaving towards +Y. frame 0..2 turns the wheels (animation)."""
    wall = BRICK if not ore else "#9c5c44"
    # shaft building (x 7.5..16, y 0.5..9)
    x0, y0, x1, y1 = 8.0, 0.5, 15.6, 8.8
    box(x0, y0, 0, x1, y1, 0.6, mat(CONC_D, tex="panel"))
    box(x0, y0, 0.6, x1, y1, 7.5, mat(wall, tex="brick"))
    box(x0 - 0.2, y0 - 0.2, 7.5, x1 + 0.2, y1 + 0.2, 7.9, mat(CONC, tex="panel"))
    box(x0, y0, 7.9, x1, y1, 8.0, mat(ROOF, tex="roof"))
    ribbon_windows("x", x0, y0, x1, y1, 4.6, 2.0, u0=1.4, u1=5.0)
    ribbon_windows("y", x0, y0, x1, y1, 4.6, 2.0, u0=9.0, u1=14.8)
    gate("x", x1, y1, 7.0, 0.6, 2.6, 3.2)
    windows_on("y", x0, y0, x1, y1, 1.6, 1, 3, w=0.9, h=1.4, pitch=2.2, u0=8.8, u1=14.8)
    # the headframe: four-post tower over the shaft, braced
    st = mat(RUST if ore else "#5c5248", rough=0.6, metal=0.4, tex="metal")
    tx0, ty0, tx1, ty1 = 9.4, 2.4, 12.2, 6.8
    top = 19.0
    lattice(tx0, ty0, tx1, ty1, 8.0, top, st, t=0.16, step=2.75, faces="xyXY")
    box(tx0 - 0.3, ty0 - 0.3, top, tx1 + 0.3, ty1 + 0.3, top + 0.4, st)        # sheave platform
    # back legs: two struts from the platform down to the ground at +X
    for y in (ty0 + 0.2, ty1 - 0.2):
        limb((tx1, y, top), (15.3, y, 0.6), 0.28, 0.28, st, n=6, smooth=False)
        for k in range(1, 4):
            t = k / 4
            p = (tx1 + (15.3 - tx1) * t, y, top + (0.6 - top) * t)
            rod(p[0], ty0 + 0.2, p[2], p[0], ty1 - 0.2, p[2], 0.07, st)
    # handrail on the platform
    for y in (ty0 - 0.3, ty1 + 0.3):
        box(tx0 - 0.3, y - 0.03, top + 1.0, tx1 + 0.3, y + 0.03, top + 1.06, mat(STEEL_D, tex="flat"))
    # two sheave wheels side by side, in planes y = const; they turn in opposite directions
    wm = mat("#3c3a38", rough=0.5, metal=0.6, tex="metal")
    a = frame * math.radians(20)
    for k, y in enumerate((ty0 + 1.0, ty1 - 1.0)):
        wheel((tx0 + (tx1 - tx0) / 2, y, top + 2.0), 1.9, wm, plane="y", angle=a if k == 0 else -a, spokes=6, t=0.14)
    # winding ropes going down to the +X (to the winding house beyond the tile)
    for y in (ty0 + 1.0, ty1 - 1.0):
        rod(tx0 + (tx1 - tx0) / 2 + 1.9, y, top + 2.0, 16.0, y, 7.0, 0.03, mat("#202020", tex="flat"))
    # under the platform the hoist beam with its chain block for changing the ropes, a floodlight over the yard
    box(tx1 + 0.1, 4.45, top - 0.45, tx1 + 1.7, 4.75, top - 0.1, mat(STEEL_D, metal=0.4, tex="metal"))
    rod(tx1 + 1.4, 4.6, top - 2.0, tx1 + 1.4, 4.6, top - 0.45, 0.03, mat("#202020", tex="flat"))
    box(tx1 + 1.2, 4.42, top - 2.4, tx1 + 1.6, 4.78, top - 1.9, mat("#c8a030", tex="flat"))
    sign("НЕ КУРИТЬ!", "x", x1, y1, 5.6, 8.4, 4.0, h=0.75, bg="#d8d4c8", fg="#9c2c24")
    # gallery to the plant on the next tile (+Y)
    gy, gz = y1, 6.0
    gallery(gy - 0.5, gz, TILE + 0.3, 9.0)
    trestle(GALLERY_X, 13.0, gz + (9.0 - gz) * (13.0 - gy) / (TILE - gy))


@kind
def coal_plant(ore=False):
    """Coal preparation plant (obogatitelnaya fabrika): tall stepped hall, the gallery from the shaft
    comes in from -Y high up; a loading bunker over a road on the +X side."""
    wall = SILICATE
    x0, y0, x1, y1 = 1.5, 2.5, 15.5, 10.8
    # main tall block at the back (where the gallery arrives), lower annex in front
    panel_wall(10.0, y0, x1, y1, 0, 15.0, wall=CONC, ph=1.2, pw=5.0)
    box(x0, y0, 0, 10.0, y1, 9.5, mat(wall, tex="brick"))
    flat_roof(x0, y0, 10.0, y1, 9.5)
    flat_roof(10.0, y0, x1, y1, 15.0)
    ribbon_windows("y", x0, y0, x1, y1, 5.5, 2.6, u0=2.2, u1=9.4)
    ribbon_windows("y", x0, y0, x1, y1, 1.6, 2.0, u0=2.2, u1=9.4)
    ribbon_windows("y", x0, y0, x1, y1, 10.5, 2.6, u0=10.6, u1=15.0)
    ribbon_windows("y", x0, y0, x1, y1, 4.0, 3.5, u0=10.6, u1=15.0)
    ribbon_windows("x", x0, y0, x1, y1, 10.5, 2.6, u0=3.2, u1=10.2)
    ribbon_windows("x", x0, y0, x1, y1, 4.0, 3.5, u0=3.2, u1=10.2)
    # dust and soot streaks on the tall block
    for u in (11.5, 13.6):
        box(u - 0.4, y1, 6.0, u + 0.4, y1 + 0.04, 15.0, mat("#4c4a46", tex="flat"))
    # the gallery arriving from the headframe tile
    from models.industry_coal import gallery as g
    g(-0.3, 9.0, y0 + 0.1, 9.4)
    # roof kit: the conveyor head house where the gallery's belt tips into the bins (corrugated, glazed,
    # a door to the roof), extract ventilators, a roof hatch, a caged ladder up the tall block
    from models.industry_detail import (mushroom_vent, roof_hatch, cat_ladder, glazing, door, hopper_bunker,
                                        downpipe, railing)
    hx0, hy0, hx1, hy1 = 10.8, 3.4, 14.2, 7.6
    box(hx0, hy0, 15.0, hx1, hy1, 17.6, mat(SHIFER, tex="roof"))
    k = hy0 + 0.35
    while k < hy1:                                                    # corrugation ribs on +X
        box(hx1, k - 0.04, 15.0, hx1 + 0.05, k + 0.04, 17.6, mat("#7c7c74", tex="flat"))
        k += 0.35
    glazing("x", hx0, hy0, hx1, hy1, 16.2, 0.9, hy0 + 0.5, hy1 - 1.6, pitch=0.9, rows=1)
    gable(hx0, hy0, hx1, hy1, 17.6, 0.6, mat(ROOF, tex="roof"), along="x", over=0.15)
    door("y", hy1, hx1 - 0.8, z=15.0, w=0.9, h=2.0, canopy=False, lamp=True)
    for (vx, vy) in ((3.0, 4.2), (6.0, 8.4)):
        mushroom_vent(vx, vy, 9.62, r=0.45)
    roof_hatch(8.0, 4.4, 9.62)
    mushroom_vent(12.4, 9.6, 15.12, r=0.4)
    cat_ladder("y", y1, 10.4, 9.6, 15.0, cage=True)
    downpipe("y", y1, 2.0, 0.0, 9.5)
    downpipe("x", x1, y0 + 0.4, 0.0, 15.0)
    sign("ЦЕХ ОБОГАЩЕНИЯ", "x", x1, y1, 3.3, 10.1, 8.4, h=1.05, bg=None, fg="#4a4640")
    # loading bunker on braced columns over the loading road at the +Y end, fed by a short belt
    # gallery from the plant: lorries drive under the chute
    zt = hopper_bunker(3.6, 12.0, 8.4, 15.4, 5.4, 2.4, colour="#6e6a62")
    from models.industry_detail import belt_conveyor
    belt_conveyor((6.0, y1 + 0.05, 7.4), (6.0, 13.2, zt + 0.1), w=1.0, load=COAL if not ore else "#5c3428")
    box(5.2, y1, 7.0, 6.8, y1 + 0.35, 8.6, mat(SHIFER, tex="roof"))            # discharge opening in the wall
    for yy in (11.0,):
        box(5.4, yy - 0.12, 0, 5.64, yy + 0.12, 7.9, mat(RUST_D, rough=0.7, metal=0.3, tex="metal"))
        box(6.36, yy - 0.12, 0, 6.6, yy + 0.12, 7.9, mat(RUST_D, rough=0.7, metal=0.3, tex="metal"))
    # road markings under the bunker: a yellow-black kerb and a stop line
    box(3.0, 11.6, 0.0, 9.0, 11.9, 0.03, mat("#c8a030", tex="flat"))


@kind
def coal_abk(ore=False):
    """Main ventilation fan station (gfx 3; OpenTTD places two or three per mine, and real mines do run
    a working and a standby fan). Real plant, every part recognisable: the brick fan house with
    multi-pane windows and a service door, the concrete fan drift coming up from the shaft, the big
    centrifugal fan (volute with ribs and rim flanges, inlet bell and ribbed inlet box, shaft through
    two bearing pedestals, a finned motor), the evase diffuser rising from the volute throat with
    stiffener bands, a caged ladder and a lip, the reversing-door channel, and the transformer in its
    fence."""
    from models.industry_detail import (centrifugal_fan, evase, door, downpipe, window_row, cat_ladder,
                                        duct_y, m_paint, m_dark, mushroom_vent)
    x0, y0, x1, y1 = 5.6, 3.0, 13.2, 8.2
    bm = mat("#b44c2c", tex="brick")          # saturated so the brick stays red in 8bpp
    box(x0, y0, 0, x1, y1, 0.5, mat(CONC_D, tex="panel"))
    box(x0, y0, 0.5, x1, y1, 5.0, bm)
    box(x0 - 0.05, y0 - 0.05, 4.6, x1 + 0.05, y1 + 0.05, 4.85, mat(CONC, tex="panel"))       # lintel band
    gable(x0 - 0.2, y0 - 0.2, x1 + 0.2, y1 + 0.2, 5.0, 1.5, mat(SHIFER, tex="roof"), along="x", over=0.1)
    window_row("x", x1, y1, 2.0, y0 + 0.6, y1 - 2.0, 2, w=1.3, h=1.8)
    window_row("y", x1, y1, 2.0, x0 + 0.6, x1 - 2.2, 3, w=1.3, h=1.8)
    door("y", y1, x1 - 1.2, z=0.5, w=1.1, h=2.1, colour="#4e5a50")
    downpipe("x", x1, y0 + 0.3, 0.5, 5.0)
    mushroom_vent(x0 + 2.0, (y0 + y1) / 2 + 0.6, 5.6, r=0.35)
    # the fan drift: a concrete channel from the shaft (-X, off the tile) rising out of the ground
    dm = mat(CONC_D, tex="panel")
    cy = 12.2
    box(-0.1, cy - 1.5, 0, 3.2, cy + 1.5, 2.4, dm)
    box(-0.1, cy - 1.65, 2.4, 3.3, cy + 1.65, 2.6, mat(CONC, tex="panel"))
    for xx in (0.6, 1.8):                                             # inspection hatches on the drift
        box(xx, cy - 0.5, 2.6, xx + 0.8, cy + 0.5, 2.72, m_paint("#5e625c"))
    # the reversing-door channel: a low steel box beside the drift with a hand winch
    duct_y(cy + 1.5, 15.6, 2.0, 0.0, 1.8, 1.6, m_paint("#6a7470"), rib=0.9)
    box(1.5, 14.6, 1.6, 2.5, 15.2, 2.3, m_dark())
    # the main fan on its plinth, axis along x, drawing from the drift
    mouth = centrifugal_fan(5.2, cy, r=1.55, w=1.3, colour="#6a7470", outlet="up", inlet_len=1.2)
    mx, my, mz, mw, md = mouth
    evase(mx, my, mz, mw, md, 5.2, lean=(0.6, -0.4), flare=1.7)
    cat_ladder("x", mx + mw / 2 + 0.05, my, 0.6, mz + 1.5, cage=True)
    # transformer on its plinth with a mesh fence, at the +Y/+X corner
    tx, ty = 11.6, 12.6
    box(tx - 1.4, ty - 1.4, 0, tx + 1.4, ty + 1.4, 0.35, mat(CONC, tex="panel"))
    tm = mat("#5c6c58", rough=0.5, metal=0.3, tex="metal")
    box(tx - 0.8, ty - 0.7, 0.35, tx + 0.6, ty + 0.7, 2.1, tm)
    for k in range(5):                                                # radiator fins
        yy = ty - 0.6 + k * 0.3
        box(tx + 0.6, yy, 0.5, tx + 1.0, yy + 0.08, 1.9, tm)
    limb((tx - 0.5, ty - 0.6, 2.45), (tx - 0.5, ty + 0.6, 2.45), 0.25, 0.25, tm, n=10)     # conservator
    for k in range(3):
        cyl(tx, ty - 0.4 + k * 0.4, 2.1, 2.9, 0.08, mat("#8c5c3c", rough=0.3, tex="flat"), n=6)
    fm = mat("#6c6c68", metal=0.4, tex="flat")
    for (a, b_) in (((tx - 1.6, ty + 1.6), (tx + 1.6, ty + 1.6)), ((tx + 1.6, ty - 1.6), (tx + 1.6, ty + 1.6))):
        rod(a[0], a[1], 1.8, b_[0], b_[1], 1.8, 0.03, fm)
        rod(a[0], a[1], 0.1, b_[0], b_[1], 0.1, 0.03, fm)
        for k in range(5):
            t = k / 4
            px, py = a[0] + (b_[0] - a[0]) * t, a[1] + (b_[1] - a[1]) * t
            rod(px, py, 0, px, py, 1.85, 0.035, fm)
    box(tx + 1.62, ty - 0.3, 0.9, tx + 1.66, ty + 0.3, 1.4, mat("#d8d0b0", tex="flat"))       # danger plate
    rod(tx - 0.2, ty - 1.4, 0.05, tx - 0.2, y1 + 0.1, 0.05, 0.06, mat("#1c1c1c", tex="flat"))   # cable


def heap(x, y, r, h, m, seed=0, n=18, sx=1.0, sy=1.0):
    """A rough conical pile (coal, ore, spoil)."""
    rnd = _rand(seed + 5)
    verts = [(x, y, h)]
    rings = 4
    for i in range(1, rings + 1):
        rr = r * i / rings
        zz = h * (1 - (i / rings) ** 1.4)
        for j in range(n):
            a = 2 * math.pi * j / n
            jit = 1.0 + (rnd() - 0.5) * 0.25
            verts.append((x + rr * jit * sx * math.cos(a), y + rr * jit * sy * math.sin(a), max(0.0, zz * (0.85 + rnd() * 0.3)) if i < rings else 0.0))
    faces = [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)]
    for i in range(rings - 1):
        for j in range(n):
            a, b = 1 + i * n + j, 1 + i * n + (j + 1) % n
            faces.append((a, a + n, b + n, b))
    from kit import mesh
    ob = mesh(verts, faces, m, "heap")
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def _tones(c, k=(0.8, 1.0, 1.16)):
    r, g, b = (int(c[i:i + 2], 16) for i in (1, 3, 5))
    return ["#%02x%02x%02x" % tuple(min(255, int(v * f)) for v in (r, g, b)) for f in k]


def stockpile(x, y, r, h, col, seed=0, sx=1.0, sy=1.0, density=11.0):
    """A stockpile of rock, ore, slag or scrap in one colour, r metres wide (times sx, sy) and h high, on whatever ground the
    model has: loose_heap() in tones of col."""
    d = max(0.0, r - h / REPOSE)                  # wider than one tipped load: several side by side
    if d < 0.3:
        tips = [(x, y, h)]
    else:
        rnd = _rand(seed * 31 + 7)
        tips = [(x + d * sx * math.cos(a), y + d * sy * math.sin(a), h * (0.8 + 0.2 * rnd()))
                for a in (0.5 + 6.283 * k / 4 + rnd() * 0.6 for k in range(4))] + [(x, y, h)]
    return loose_heap(tips, _tones(col, (0.8, 1.12, 0.8)), seed=seed, density=density)


def _loose_mat():
    """Dry broken rock or coal: fully matte (no sheen at all), its colour comes from the mesh's "tint" attribute."""
    import bpy
    m = bpy.data.materials.get("loose")
    if m is None:
        m = bpy.data.materials.new("loose")
        m.use_nodes = True
        nt = m.node_tree
        b = nt.nodes["Principled BSDF"]
        b.inputs["Roughness"].default_value = 1.0
        b.inputs["Specular IOR Level"].default_value = 0.0
        at = nt.nodes.new("ShaderNodeAttribute")
        at.attribute_name = "tint"
        nt.links.new(at.outputs["Color"], b.inputs["Base Color"])
    return m


def _tinted(verts, faces, cols, name):
    """A flat-shaded mesh of loose material with one linear colour per vertex."""
    from kit import mesh
    ob = mesh(verts, faces, _loose_mat(), name)
    at = ob.data.color_attributes.new("tint", "FLOAT_COLOR", "POINT")
    at.data.foreach_set("color", [v for c in cols for v in (c[0], c[1], c[2], 1.0)])
    return ob


def _mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(p + (q - p) * t for p, q in zip(a, b))


def _smooth(a, b, v):
    t = max(0.0, min(1.0, (v - a) / (b - a)))
    return t * t * (3 - 2 * t)


# (fresh broken faces, dusty weathered surface, dust on the ground)
COAL_TONES = ("#2d2f33", "#524e49", "#44403c")
YARD = "#6c6458"
REPOSE = 0.76             # tan of the angle of repose of broken coal, about 37 degrees


def loose_heap(tips, tones=COAL_TONES, seed=0, yard=False, tracks=(), size=(0.1, 0.5), density=11.0, cell=0.11, rough=1.0):
    """Tipped bulk material (coal, ore, rubble). tips = [(x, y, height)]: every load tipped there stands at the angle of
    repose, and together they make an uneven crest. The surface is a fine crumbly height field with run-off streaks of dust
    and fresh material, under broken angular pieces in a natural size mix: most are small, the big ones have rolled to the
    foot and a little beyond. yard=True: the mesh is the whole tile's floor too, with dust thinning out from the foot and
    the wheel tracks: [((x0, y0), (x1, y1), gauge, width)]. Without it the heap ends at its foot.
    Matte on purpose: any sheen or big smooth facet makes coal look like moulded plastic."""
    from kit import grade, hexrgb
    from mathutils import Vector, noise
    rnd = _rand(seed * 37 + 11)
    fresh, dusty, spill = (grade(hexrgb(c), "roof", 0) for c in tones)
    floor = grade(hexrgb(YARD), "roof", 0)
    off = seed * 13.7

    def fbm(x, y, s, o=3):
        return noise.fractal(Vector((x * s + off, y * s - off, off * 0.37)), 0.9, 2.1, o)

    def base(x, y):
        """(height, nearest tip's distance over its foot radius, streak noise); negative heights lie outside the foot."""
        # warp the plan a little, so that no outline is a circle
        wx, wy = x + 0.55 * fbm(x, y, 0.42), y + 0.55 * fbm(x + 40, y, 0.42)
        best, acc, st = -9.0, 0.0, 0.0
        for i, (tx, ty, h) in enumerate(tips):
            dx, dy = wx - tx, wy - ty
            d = math.hypot(dx, dy)
            a = math.atan2(dy, dx)
            # shallow run-off gullies: noise along the angle, hardly changing down the slope
            g = noise.noise(Vector((math.cos(a) * 2.6 + i * 7 + off, math.sin(a) * 2.6, d * 0.16)))
            rr = math.sqrt(d * d + 0.18) - 0.42                    # the tip is blunt, not a needle
            z = h - REPOSE * rr + 0.30 * g * min(1.0, d / 1.5)
            acc += math.exp(z * 5.0)
            if z > best:
                best, st = z, g
        return math.log(acc) / 5.0, st

    def surf(x, y):
        z, st = base(x, y)
        if z > 0.0:
            k = min(1.0, z / 0.5)
            z += rough * k * (0.16 * fbm(x, y, 1.1, 2) + 0.07 * noise.noise(Vector((x * 3.4, y * 3.4, off))))
            z = max(0.0, z)
        elif z > -0.4:                                             # the toe runs out flat instead of cutting the floor
            pass
        return z, st

    def coal_col(x, y, z, st):
        dust = 0.20 + 0.9 * st + 0.6 * fbm(x + 9, y, 0.55, 2) + 0.25 * noise.noise(Vector((x * 2.1, y * 2.1, 5 + off)))
        # broad light and shade a little stronger than the overcast sky gives, or the heap is one flat dark patch at 1x
        lit = ((base(x - 0.5, y)[0] - base(x + 0.5, y)[0]) - 0.6 * (base(x, y - 0.5)[0] - base(x, y + 0.5)[0])) / REPOSE
        k = 1.0 + 0.42 * max(-1.0, min(1.0, lit))
        return tuple(v * k for v in _mix(fresh, dusty, dust))

    if yard:
        x0, y0, x1, y1 = -1.0, -1.0, TILE + 1.0, TILE + 1.0
    else:
        r = [1.35 * h / REPOSE + 0.6 for _, _, h in tips]
        x0, x1 = min(t[0] - q for t, q in zip(tips, r)), max(t[0] + q for t, q in zip(tips, r))
        y0, y1 = min(t[1] - q for t, q in zip(tips, r)), max(t[1] + q for t, q in zip(tips, r))
    nx, ny = int((x1 - x0) / cell) + 1, int((y1 - y0) / cell) + 1
    verts, cols, high = [], [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            edge = i in (0, nx) or j in (0, ny)
            x = x0 + (x1 - x0) * i / nx + (0 if edge else (rnd() - 0.5) * cell * 0.6)
            y = y0 + (y1 - y0) * j / ny + (0 if edge else (rnd() - 0.5) * cell * 0.6)
            z, st = surf(x, y)
            on = z > 0.02
            if on:
                c = coal_col(x, y, z, st)
                c = tuple(v * (0.86 + 0.28 * rnd()) for v in c)
                zz = z + (rnd() - 0.5) * 0.05 * min(1.0, z / 0.2) * rough
            else:
                c = floor
                if yard:
                    n = fbm(x, y, 0.5, 3)
                    c = tuple(v * (1.0 + 0.10 * n + 0.06 * (rnd() - 0.5)) for v in floor)
                    rim = _smooth(0.0, 2.2, min(x, y, TILE - x, TILE - y))       # calm, equal edges from tile to tile
                    d = max(0.0, -z / REPOSE)                                      # metres from the foot
                    k = 0.95 * math.exp(-max(0.0, d - 0.1) / 0.6) + 0.35 * _smooth(0.05, 0.6, fbm(x + 70, y, 0.38, 3)) * math.exp(-d / 5.0)
                    for (a, b, gauge, w) in tracks:
                        ux, uy = b[0] - a[0], b[1] - a[1]
                        ln = math.hypot(ux, uy)
                        ux, uy = ux / ln, uy / ln
                        s, q = (x - a[0]) * ux + (y - a[1]) * uy, (x - a[0]) * -uy + (y - a[1]) * ux
                        q += 0.25 * math.sin(s * 0.5 + off)
                        if -0.2 < s < ln + 0.2:
                            t = 1 - _smooth(w * 0.42, w * 0.58, abs(abs(q) - gauge / 2))
                            k += 0.6 * t * _smooth(0, 1.0, s) * _smooth(0, 1.0, ln - s) * (0.8 + 0.5 * fbm(x, y, 1.3, 2))
                    c = _mix(c, spill, k * (0.35 + 0.65 * rim) if d < 0.5 else k * rim)
                zz = 0.003
            verts.append((x, y, zz if on or yard else 0.0))
            cols.append(c)
            high.append(on)
    faces = []
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            q = (a, a + 1, a + nx + 2, a + nx + 1)
            if yard or any(high[k] for k in q):
                faces += [(q[0], q[1], q[2]), (q[0], q[2], q[3])] if (i + j) % 2 else [(q[0], q[1], q[3]), (q[1], q[2], q[3])]
    ob = _tinted(verts, faces, cols, "heap_field")

    # the pieces: broken blocks, not balls
    area = sum(math.pi * (h / REPOSE) ** 2 for _, _, h in tips)
    vs, fs, cs = [], [], []
    hmax = max(h for _, _, h in tips)
    want, tries = int(area * density), 0
    while want > 0 and tries < 200000:
        tries += 1
        x, y = x0 + (x1 - x0) * rnd(), y0 + (y1 - y0) * rnd()
        z, st = surf(x, y)
        if z <= -1.3 * REPOSE or not (0.4 < x < TILE - 0.4 and 0.4 < y < TILE - 0.4 or not yard):
            continue
        s = min(size[1], size[0] * max(rnd(), 1e-3) ** -0.5)         # many small, few big
        low = 1.0 - max(0.0, z) / hmax                             # 0 at the crest, 1 at the foot
        if z <= 0.02:                                              # rolled out on to the yard: thinning out fast
            if rnd() > math.exp(z / REPOSE / 0.38) * 0.75:
                continue
            z = 0.0
        elif rnd() > 0.25 + 0.75 * low ** 2 and s > size[0] * 1.4:  # big ones roll down
            continue
        want -= 1
        a = Vector((rnd() - 0.5, rnd() - 0.5, rnd() - 0.5)).normalized()
        b = a.cross(Vector((rnd() - 0.5, rnd() - 0.5, rnd() + 0.1))).normalized()
        c_ = a.cross(b)
        la, lb, lc = s * (0.5 + 0.25 * rnd()), s * (0.36 + 0.2 * rnd()), s * (0.24 + 0.2 * rnd())
        o = Vector((x, y, z + s * 0.12))
        n0 = len(vs)
        t = coal_col(x, y, z, st)
        t = _mix(t, dusty if rnd() < 0.35 else fresh, 0.5)
        k = 0.75 + 0.95 * rnd() ** 2          # a few fresh faces are lighter: grey, never shiny
        for (p, q, r_) in ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)):
            j_ = [0.62 + 0.5 * rnd() for _ in range(3)]
            v = o + a * (p * la * j_[0]) + b * (q * lb * j_[1]) + c_ * (r_ * lc * j_[2])
            vs.append((v.x, v.y, max(0.001, v.z)))
            cs.append(tuple(w * k for w in t))
        fs += [tuple(n0 + w for w in f) for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
    if vs:
        _tinted(vs, fs, cs, "heap_lumps")
    return ob


@gkind
def coal_yard(v=0):
    """Coal stockyard: tipped heaps of loose, dusty coal on trodden dirt, coal dust and wheel tracks round them,
    a lorry or a bulldozer at work."""
    from models import trucks
    from models.industry_vehicles import put, lorry, dozer
    if v == 0:          # one long windrow along y, tipped load by load
        loose_heap([(8.2, 3.9, 2.5), (7.6, 6.6, 3.3), (8.3, 9.4, 2.9), (7.7, 11.9, 2.3)], seed=1, yard=True,
                   tracks=[((13.6, 0.5), (13.2, 15.5), 2.0, 0.6)])
    elif v == 1:        # two piles
        loose_heap([(4.9, 5.4, 2.9), (5.6, 7.6, 2.1), (11.0, 11.2, 2.7), (9.2, 12.0, 1.9)], seed=2, yard=True,
                   tracks=[((13.4, 0.5), (13.4, 8.0), 1.7, 0.5)])
        was, trucks.CHUNKY[0] = trucks.CHUNKY[0], True
        try:
            put(lorry, 13.4, 3.8, 0.0, 90.0, scale=0.9, cab="zil130", body="tipper", col="#3c5c7c", load="coal")
        finally:
            trucks.CHUNKY[0] = was
    else:               # a heap being dozed together, the cleared floor with a T-130 dozer
        loose_heap([(5.3, 7.6, 3.0), (5.0, 10.6, 2.5), (7.6, 9.4, 1.9)], seed=4, yard=True,
                   tracks=[((6.5, 4.8), (15.5, 4.8), 1.9, 0.6), ((9.0, 12.6), (15.5, 11.0), 1.9, 0.6)])
        put(dozer, 12.0, 4.8, 0.0, 0.0)
    if v == 0:          # sprite 2023 (gfx 5) stands at most once in a mine: its only flag. 2025 (v=2) repeats up to three times
        box(14.5, 3.0, 0, 14.6, 3.1, 8.0, mat(STEEL, metal=0.5))
        box(14.5, 3.1, 6.6, 14.56, 5.0, 7.9, mat(RED, tex="flat"))
