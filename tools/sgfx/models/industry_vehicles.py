"""Machines parked or working on industry tiles: BelAZ-540 dump truck, EKG-5 rope shovel, MTZ-80
tractor, Niva combine, cotton picker and trailer, TDT-55 skidder, Lvov forklift, wheel loader,
T-130 dozer, truck crane, and the road lorries of models/trucks.py in any colour.

Every builder makes its machine like a road vehicle (models/vparts.py): driving towards +X, centred
on the origin, ground at z = 0, left side (+Y) towards the viewer when it drives +X.
put(builder, x, y, z, heading, scale, **kw) builds one and moves it into place on the tile
(heading in degrees: 0 = +X, 90 = +Y, -90 = -Y, 180 = -X); the transform is baked into the
meshes, so clipping and snow see the real positions.
"""
import math
import bpy
from mathutils import Matrix
import kit
from kit import box, mat, limb, rod, text
from models.vparts import (RUBBER, CHASSIS, LAMP, AMBER, TAIL, acyl, arc, axle, grille_x, headlamp, loft, m_chrome,
                           m_glass, mirror, outline, prism, rect_lamp, sbox, tail_lamps, wheel, louvres, handle, plate)
import models.trucks as trucks


def put(fn, x, y, z=0.0, heading=0.0, scale=1.0, pitch=0.0, **kw):
    """Build fn(**kw) and move it to (x, y, z), turned to heading, nose raised by pitch degrees."""
    before = set(bpy.data.objects)
    fn(**kw)
    M = (Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(heading), 4, "Z") @
         Matrix.Rotation(math.radians(-pitch), 4, "Y") @ Matrix.Scale(scale, 4))
    new = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    for o in new:
        o.data.transform(M @ o.matrix_world)
        o.matrix_world = Matrix.Identity(4)
        o.data.update()
    return new


def join(objs, name="joined"):
    """Merge mesh objects (transforms applied) into one object: thousands of leaf clumps of a landscape
    tree become one mesh, which keeps clipping, snow and the render fast."""
    import numpy as np
    objs = [o for o in objs if o.type == "MESH" and len(o.data.polygons)]
    if not objs:
        return None
    vs, loops, starts, totals, mi, smooth, mats = [], [], [], [], [], [], []
    off, loff = 0, 0
    for o in objs:
        me = o.data
        nv, nl, nf = len(me.vertices), len(me.loops), len(me.polygons)
        co = np.empty(nv * 3)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        M = np.array(o.matrix_world)
        co = co @ M[:3, :3].T + M[:3, 3]
        vi = np.empty(nl, dtype=np.int64)
        me.loops.foreach_get("vertex_index", vi)
        ls = np.empty(nf, dtype=np.int64)
        me.polygons.foreach_get("loop_start", ls)
        lt = np.empty(nf, dtype=np.int64)
        me.polygons.foreach_get("loop_total", lt)
        pm = np.empty(nf, dtype=np.int64)
        me.polygons.foreach_get("material_index", pm)
        sm = np.empty(nf, dtype=bool)
        me.polygons.foreach_get("use_smooth", sm)
        remap = []
        for m in me.materials:
            if m not in mats:
                mats.append(m)
            remap.append(mats.index(m))
        remap = np.array(remap or [0])
        vs.append(co)
        loops.append(vi + off)
        starts.append(ls + loff)
        totals.append(lt)
        mi.append(remap[np.clip(pm, 0, len(remap) - 1)])
        smooth.append(sm)
        off += nv
        loff += nl
    V, L, S, T = np.concatenate(vs), np.concatenate(loops), np.concatenate(starts), np.concatenate(totals)
    faces = [tuple(L[a:a + t]) for a, t in zip(S, T)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(V.tolist(), [], faces)
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", np.concatenate(mi))
    me.polygons.foreach_set("use_smooth", np.concatenate(smooth))
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    meshes = {o.data for o in objs}
    bpy.data.batch_remove(objs)
    bpy.data.batch_remove([m_ for m_ in meshes if m_.users == 0])
    return ob


def tree(x, y, species, h=None, seed=1, snow=False, stage=3):
    """A landscape tree (models/treeplace.py) merged into one object."""
    from models.treeplace import place
    return join(place(x, y, species, h=h, seed=seed, snow=snow, stage=stage), "tree")


def dark(c="#262624"):
    return mat(c, 0.7, 0.2)


def flatm(c):
    return mat(c, 0.8, tex="flat")


def glass_box(x0, y0, z0, x1, y1, z1):
    return box(x0, y0, z0, x1, y1, z1, m_glass())


def xzbeam(p0, p1, w, h0, h1, m, y=0.0):
    """A box girder in the x-z plane from p0 = (x, z) to p1, width w along Y, depth h0 at p0 and h1 at p1."""
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dz)
    nx, nz = -dz / L, dx / L
    vs = []
    for (px, pz), h in ((p0, h0), (p1, h1)):
        for sy in (-1, 1):
            for sn in (-1, 1):
                vs.append((px + nx * sn * h / 2, y + sy * w / 2, pz + nz * sn * h / 2))
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return kit.mesh(vs, f, m, "girder")


def railing(pts, z0, h, m, posts=True):
    """Handrail along the polyline pts (x, y) at height z0 + h, with posts at the points."""
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        rod(ax, ay, z0 + h, bx, by, z0 + h, 0.025, m)
        rod(ax, ay, z0 + h * 0.5, bx, by, z0 + h * 0.5, 0.02, m)
    if posts:
        for (px, py) in pts:
            rod(px, py, z0, px, py, z0 + h, 0.025, m)


def crawler(x0, x1, ya, yb, h, m=None, shoe=0.32, sprocket=True):
    """A crawler track from x0 to x1 between |y| = ya..yb (both sides): stadium side profile, grousers
    on the top run and the outer face, sprocket, idler and rollers on the outside."""
    m = m or dark("#2a2a28")
    r = h / 2
    pts = arc(x1 - r, r, r, -90, 90, 8) + arc(x0 + r, r, r, 90, 270, 8)
    for s in (1, -1):
        lo, hi = (ya, yb) if s > 0 else (-yb, -ya)
        prism("y", pts, lo, hi, m, "track")
        # side frame inside the loop, lighter
        yo = yb if s > 0 else -yb
        y1 = yo + s * 0.03
        lo2, hi2 = min(yo, y1), max(yo, y1)
        box(x0 + r * 0.9, lo2, h * 0.28, x1 - r * 0.9, hi2, h * 0.72, dark("#3a3a36"))
        for k in range(int((x1 - x0 - 2 * r) / 0.75) + 1):          # bottom rollers
            xx = x0 + r + k * 0.75
            acyl("y", (xx, h * 0.24), lo2, hi2 + (0.02 if s > 0 else 0) - (0.02 if s < 0 else 0), h * 0.16,
                 dark("#4a4a46"), n=8)
        for cx in (x0 + r, x1 - r):                                  # idler and sprocket
            acyl("y", (cx, r), lo2 - 0.01, hi2 + 0.01, r * 0.72, dark("#3e3e3a"), n=12)
            acyl("y", (cx, r), lo2 - 0.02, hi2 + 0.02, r * 0.25, dark("#5a5a54"), n=8)
        # grousers: dark ribs across the top run and down the outer face
        gm = flatm("#121212")
        n = int((x1 - x0 - 2 * r) / shoe)
        for k in range(n + 1):
            xx = x0 + r + k * shoe
            box(xx - 0.04, lo, h - 0.005, xx + 0.04, hi, h + 0.04, gm)
            box(xx - 0.03, lo, -0.0, xx + 0.03, hi, 0.04, gm)
            yy = hi if s > 0 else lo
            box(xx - 0.03, min(yy, yy + s * 0.02), h * 0.72, xx + 0.03, max(yy, yy + s * 0.02), h, gm)


# ---------------------------------------------------------------- BelAZ-540 dump truck

BELAZ = "#eca018"


def belaz540(load="ore", col=BELAZ):
    """BelAZ-540 (27 t): the cab offset on the left over the front wheel, the engine bonnet with its
    tall grille beside it, a ribbed dump body with a canopy over the cab and a raised tail, huge
    tyres with dual rears. load: 'ore', 'coal', 'gravel' or None."""
    body = mat(col, 0.55, 0.3, tex="metal")
    dk = dark()
    r, w, b = 0.82, 0.56, 1.75
    xfa, xra = 1.95, -1.65
    # frame, axle housings, wheels
    for s in (1, -1):
        sbox(-3.35, 3.3, s, 0.22, 0.5, 0.85, 1.4, dk)
    box(xra - 0.25, -b + 0.4, r - 0.25, xra + 0.25, b - 0.4, r + 0.25, dk)
    box(xfa - 0.15, -b + 0.5, r - 0.15, xfa + 0.15, b - 0.5, r + 0.15, dk)
    for s in (1, -1):
        wheel(xfa, s * (b - w / 2), s, r, w, rim="#6c6c66")
        wheel(xra, s * (b - w / 2), s, r, w, rim="#6c6c66")
        wheel(xra, s * (b - w * 1.5 - 0.06), s, r, w, hub=False)
    # bumper and the ladder up to the deck (left front)
    box(3.3, -b + 0.15, 0.7, 3.62, b - 0.15, 1.25, dk)
    for k in range(5):
        t = k / 4
        box(3.5, 1.55 - t * 0.8 - 0.2, 0.45 + t * 1.45, 3.75, 1.55 - t * 0.8 + 0.2, 0.5 + t * 1.45, flatm("#1a1a1a"))
    rod(3.75, 1.75, 0.45, 3.75, 0.95, 1.9, 0.03, flatm("#1a1a1a"))
    # bonnet on the right with the radiator grille, air cleaners on top
    loft([(1.25, 3.38, 1.9, 0.95, 0.06, 0.05), (2.45, 3.38, 1.9, 0.95, 0.06, 0.05),
          (2.6, 3.28, 1.95, 0.88, 0.1, 0.05)], [body, body, body], n=2)
    grille_x(3.38, -0.9, 0.9, 1.35, 2.4, 11, vertical=True, m_frame=body, m_bar=flatm("#2c2c2a"))
    for y in (-0.55, 0.55):
        acyl("z", (2.35, y), 2.6, 3.05, 0.2, dark("#3a3a36"), n=10)
        acyl("z", (2.35, y), 3.05, 3.12, 0.22, dark("#4a4a46"), n=10)
    louvres(2.1, 3.2, 1.5, 2.3, 1, 0.95, n=6)
    louvres(2.1, 3.2, 1.5, 2.3, -1, 0.95, n=6)
    # fenders and the deck over them
    for s in (1, -1):
        sbox(xfa - 1.05, 3.45, s, 0.95, b + 0.05, 1.85, 1.98, body)
        sbox(xfa - 1.05, xfa - 0.95, s, 0.95, b + 0.05, 1.1, 1.85, body)
        sbox(3.35, 3.45, s, 0.95, b + 0.05, 1.25, 1.85, body)
    # cab on the left deck
    cb = mat(col, 0.5, 0.3, tex="metal")
    box(1.95, 0.98, 1.98, 3.1, 1.72, 2.5, cb)
    box(1.95, 0.98, 3.28, 3.1, 1.72, 3.38, cb)
    for (x, y) in ((1.97, 1.0), (3.08, 1.0), (1.97, 1.7), (3.08, 1.7)):
        box(x - 0.05, y - 0.04, 2.5, x + 0.05, y + 0.04, 3.28, cb)
    glass_box(3.06, 1.04, 2.52, 3.1, 1.66, 3.26)
    glass_box(2.05, 1.7, 2.52, 2.98, 1.73, 3.26)
    glass_box(2.05, 0.96, 2.52, 2.98, 0.99, 3.26)
    glass_box(1.93, 1.06, 2.6, 1.96, 1.64, 3.2)
    outline(2.02, 2.98, 2.02, 3.27, 1, 1.72, t=0.03)
    handle(2.2, 1, 1.725, 2.4)
    rect_lamp(3.12, 1.15, 3.33, 0.08, 0.04, LAMP, 1.5)
    rect_lamp(3.12, 1.55, 3.33, 0.08, 0.04, LAMP, 1.5)
    mirror(3.0, 1, 1.72, 3.15, arm=0.35, h=0.4, w=0.2)
    mirror(3.3, -1, 0.95, 2.75, arm=0.75, h=0.4, w=0.2)
    railing([(3.4, 0.95), (3.4, 1.72)], 1.98, 0.9, flatm("#1a1a1a"))
    # lamps on the bumper
    for y in (-1.25, 1.25):
        headlamp(3.62, y, 1.0, r=0.13)
    rect_lamp(3.62, -0.5, 1.0, 0.07, 0.05, AMBER, 1.0)
    rect_lamp(3.62, 0.5, 1.0, 0.07, 0.05, AMBER, 1.0)
    # exhaust stack between the bonnet and the body
    acyl("z", (1.8, -0.75), 1.9, 3.3, 0.1, dark("#3c3a36"), n=8)
    # dump body: tail raised, vertical ribs, top rail, canopy over the cab
    zt = 3.3
    side = [(-3.7, 2.3), (-2.45, 1.52), (1.8, 1.52), (1.8, zt), (-3.7, zt)]
    for s in (1, -1):
        lo, hi = (b - 0.08, b) if s > 0 else (-b, -b + 0.08)
        prism("y", side, lo, hi, body, "dside")
    box(-2.45, -b, 1.42, 1.8, b, 1.55, body)
    prism("y", [(-2.45, 1.42), (-2.45, 1.55), (-3.7, 2.33), (-3.7, 2.2)], -b, b, body, "tail")
    box(1.7, -b, 1.42, 1.85, b, zt + 0.25, body)
    box(1.7, -b - 0.05, zt + 0.15, 3.48, b + 0.05, zt + 0.28, body)
    for k in range(5):
        xx = 2.0 + k * 0.35
        box(xx - 0.04, -b + 0.05, zt + 0.28, xx + 0.04, b - 0.05, zt + 0.36, body)
    rib = mat(col, 0.6, 0.3, tex="flat")
    for s in (1, -1):
        sbox(-3.72, 1.85, s, b - 0.1, b + 0.11, zt - 0.14, zt + 0.02, rib)
        sbox(-2.45, 1.8, s, b, b + 0.07, 2.15, 2.25, rib)
        for xx in (-3.15, -2.35, -1.4, -0.45, 0.5, 1.4):
            zb = 1.52 if xx > -2.45 else 1.52 + (-2.45 - xx) / 1.25 * 0.78
            sbox(xx - 0.07, xx + 0.07, s, b, b + 0.1, zb, zt - 0.12, rib)
        sbox(1.65, 1.95, s, b - 0.1, b + 0.12, zt + 0.0, zt + 0.25, rib)     # canopy gusset
        sbox(-3.75, -3.5, s, b - 0.3, b - 0.1, 1.2, 1.9, dk)                  # rear hinge bracket
    # hoist cylinders ahead of the rear wheels
    for y in (-0.75, 0.75):
        limb((-0.3, y, 1.0), (-0.1, y, 1.48), 0.12, 0.1, dark("#5a5a54"), n=8, smooth=False)
    tail_lamps(-3.36, 1.1, 1.15, hw=0.08, hh=0.06, inset=0.15, amber=False)
    if load:
        trucks.load_heap(load, -3.35, 1.6, b - 0.12, zt - 0.15, zt + 0.8)
        trucks.load_heap(load, -3.35, -1.0, b - 0.2, zt - 0.15, zt + 0.55)


# ---------------------------------------------------------------- EKG-5 rope shovel

def ekg5(boom_col="#c49a34", house_col="#a8a8a0"):
    """EKG-5A electric rope shovel: crawlers, the revolving machinery house with the operator's cab
    on the front left, A-frame gantry, boom with stay ropes and point sheaves, twin dipper stick
    through the saddle block, the dipper with its teeth, the hoist rope, and the trailing cable."""
    hm = mat(house_col, 0.6, 0.2, tex="metal")
    bm = mat(boom_col, 0.55, 0.3, tex="metal")
    dk = dark()
    crawler(-3.3, 3.3, 1.6, 2.65, 1.3)
    box(-2.0, -1.65, 0.45, 2.0, 1.65, 1.35, dk)                       # lower frame
    acyl("z", (0.0, 0.0), 1.35, 1.75, 2.3, dark("#3a3a36"), n=20)     # roller circle
    # machinery house
    x0, x1, yh = -4.2, 1.9, 2.55
    zb, zh = 1.75, 5.7
    box(x0, -yh, zb, x1, yh, zh, hm)
    box(x0 - 0.05, -yh - 0.05, zb, x0 + 1.0, yh + 0.05, zb + 1.6, dark("#4a4a46"))   # counterweight box
    box(x0 - 0.02, -yh - 0.02, zb + 2.4, x1 + 0.02, yh + 0.02, zb + 2.75, flatm("#a02c24"))  # red band
    # panel seams and louvres on the visible sides
    for s in (1, -1):
        for xx in (-3.2, -2.2, -1.2, -0.2, 0.8):
            sbox(xx - 0.02, xx + 0.02, s, yh, yh + 0.015, zb + 0.1, zh - 0.1, flatm("#6c6c66"))
        louvres(-3.0, -1.4, zb + 0.6, zb + 1.9, s, yh, n=6)
        for xx in (-0.9, 0.5):
            glass_box(xx, s * yh - 0.01 if s > 0 else -yh - 0.01, zb + 2.9, xx + 0.8,
                      s * yh + 0.015 if s > 0 else -yh + 0.015, zb + 3.5)
    box(x0, -yh, zh, x1, yh, zh + 0.15, dark("#5a5a54"))              # roof
    for (vx, vy) in ((-3.0, -1.2), (-3.0, 1.2), (-0.5, -1.5)):
        box(vx - 0.4, vy - 0.4, zh + 0.15, vx + 0.4, vy + 0.4, zh + 0.65, hm)
        box(vx - 0.45, vy - 0.45, zh + 0.65, vx + 0.45, vy + 0.45, zh + 0.72, dark("#4a4a46"))
    railing([(x0 + 0.1, -yh + 0.1), (x0 + 0.1, yh - 0.1), (x1 - 0.1, yh - 0.1)], zh + 0.15, 0.8, flatm("#c8b040"))
    # operator's cab on the front left
    cx0, cx1, cy0, cy1 = x1, x1 + 1.25, 0.75, 2.45
    box(cx0, cy0, zb + 1.0, cx1, cy1, zb + 1.9, hm)
    box(cx0, cy0, zb + 3.6, cx1 + 0.1, cy1 + 0.05, zb + 3.8, hm)
    for (px, py) in ((cx1 - 0.05, cy0 + 0.05), (cx1 - 0.05, cy1 - 0.05), (cx0 + 0.3, cy1 - 0.05)):
        box(px - 0.05, py - 0.05, zb + 1.9, px + 0.05, py + 0.05, zb + 3.6, hm)
    glass_box(cx1 - 0.04, cy0 + 0.1, zb + 1.95, cx1 - 0.01, cy1 - 0.1, zb + 3.55)
    glass_box(cx0 + 0.35, cy1 - 0.03, zb + 1.95, cx1 - 0.1, cy1, zb + 3.55)
    glass_box(cx0 + 0.1, cy0 - 0.01, zb + 2.3, cx1 - 0.1, cy0 + 0.02, zb + 3.55)
    rect_lamp(cx1 + 0.1, cy0 + 0.4, zb + 3.7, 0.12, 0.06, LAMP, 1.5)
    rect_lamp(cx1 + 0.1, cy1 - 0.4, zb + 3.7, 0.12, 0.06, LAMP, 1.5)
    # boom foot on the front right, boom at 45 degrees, point sheaves at the tip
    fx, fz = x1 + 0.3, zb + 0.6
    L = 10.5
    a = math.radians(45)
    tx, tz = fx + L * math.cos(a), fz + L * math.sin(a)
    xzbeam((fx, fz), (tx, tz), 1.0, 1.0, 0.6, bm)
    for k in range(1, 7):                                            # stiffener ribs on the girder sides
        t = k / 7
        px_, pz_ = fx + (tx - fx) * t, fz + (tz - fz) * t
        for y in (-0.52, 0.52):
            rod(px_ - 0.35, y, pz_ + 0.35, px_ + 0.3, y, pz_ - 0.3, 0.025, dark("#8c7428"))
    acyl("y", (tx, tz), -0.42, 0.42, 0.75, dark("#3c3c38"), n=14)
    acyl("y", (tx, tz), -0.48, 0.48, 0.2, dark("#6c6c66"), n=8)
    # A-frame gantry and the stay ropes to the boom tip
    ax, az = x0 + 2.2, zh + 4.4
    for y in (-1.3, 1.3):
        limb((ax - 1.6, y, zh + 0.15), (ax, y * 0.4, az), 0.14, 0.12, bm, n=6, smooth=False)
        limb((ax + 1.6, y, zh + 0.15), (ax, y * 0.4, az), 0.14, 0.12, bm, n=6, smooth=False)
    rod(ax, -0.6, az, ax, 0.6, az, 0.1, bm)
    rope = flatm("#141414")
    for y in (-0.35, 0.35):
        rod(ax, y, az, tx - 0.3, y * 0.8, tz + 0.3, 0.035, rope)
    # saddle block and the twin dipper stick, dipper down at the toe of the face
    sx, sz = fx + 4.3 * math.cos(a), fz + 4.3 * math.sin(a)
    box(sx - 0.45, -0.75, sz - 0.45, sx + 0.45, 0.75, sz + 0.45, dark("#4a4a46"))
    dxp, dzp = tx + 0.6, 1.2                       # dipper centre
    ux, uz = dxp - sx, dzp - sz
    n = math.hypot(ux, uz)
    ux, uz = ux / n, uz / n
    xzbeam((sx - ux * 2.4, sz - uz * 2.4), (dxp - ux * 0.9, dzp - uz * 0.9), 0.55, 0.55, 0.5, bm)
    box(sx - ux * 2.4 - 0.2, -0.32, sz - uz * 2.4 - 0.2, sx - ux * 2.4 + 0.2, 0.32, sz - uz * 2.4 + 0.2, dk)
    # the dipper: a box with a sloped back, a front lip with teeth, a bail to the rope
    dm = mat("#5a5852", 0.6, 0.4, tex="metal")
    px_, pz_ = -uz, ux                               # perpendicular in the x-z plane (towards the front)
    w = 0.95
    c0 = (dxp - ux * 0.9, dzp - uz * 0.9)
    pts = [(c0[0] - px_ * 0.2, c0[1] - pz_ * 0.2), (c0[0] + ux * 2.0 - px_ * 0.3, c0[1] + uz * 2.0 - pz_ * 0.3),
           (c0[0] + ux * 2.2 + px_ * 1.6, c0[1] + uz * 2.2 + pz_ * 1.6), (c0[0] + px_ * 1.7, c0[1] + pz_ * 1.7)]
    prism("y", pts, -w, w, dm, "dipper")
    lx, lz = pts[2]
    for k in range(5):
        yy = -0.75 + k * 0.375
        limb((lx, yy, lz), (lx + px_ * 0.35 + ux * 0.15, yy, lz + pz_ * 0.35 + uz * 0.15), 0.08, 0.03, flatm("#3a3a36"),
             n=4, smooth=False)
    bx, bz = (pts[2][0] + pts[3][0]) / 2, (pts[2][1] + pts[3][1]) / 2
    for y in (-0.15, 0.15):
        rod(tx + 0.5, y, tz - 0.6, bx, y, bz + 0.2, 0.04, rope)
    # trailing cable from the back of the lower frame, snaking off behind
    cm = flatm("#0c0c0c")
    pts = [(-2.0, -0.6, 0.6), (-3.6, -0.9, 0.12), (-5.0, -0.4, 0.1), (-6.8, -1.4, 0.1), (-8.5, -1.0, 0.1)]
    for p, q in zip(pts, pts[1:]):
        limb(p, q, 0.07, 0.07, cm, n=5, smooth=False)


# ---------------------------------------------------------------- MTZ-80 Belarus tractor

def mtz80(col="#a02a1e", cab_col="#d8d4c8"):
    """MTZ-80 'Belarus': red bonnet and fenders, big rear wheels with light rims, the glazed cab with
    a white roof, front weights, exhaust stack and three-point hitch."""
    bm = mat(col, 0.5, 0.3, tex="metal")
    cm = mat(cab_col, 0.5, 0.2, tex="metal")
    dk = dark()
    # wheels
    for s in (1, -1):
        wheel(-0.85, s * 0.82, s, 0.78, 0.42, rim="#c8c0a8")
        wheel(1.35, s * 0.7, s, 0.47, 0.26, rim="#c8c0a8")
    box(1.3, -0.62, 0.38, 1.4, 0.62, 0.56, dk)                       # front axle beam
    box(-0.95, -0.62, 0.68, -0.75, 0.62, 0.88, dk)                    # rear axle housing
    # engine and transmission block, bonnet
    box(-1.0, -0.36, 0.55, 1.62, 0.36, 1.0, dk)
    loft([(0.98, 1.72, 0.05, 0.38, 0.05, 0.04), (1.5, 1.72, 0.05, 0.38, 0.08, 0.04),
          (1.64, 1.66, 0.05, 0.3, 0.1, 0.04)], [bm, bm, bm], n=3)
    grille_x(1.72, -0.3, 0.3, 1.05, 1.55, 6, m_frame=bm, m_bar=flatm("#3c3c38"))
    for y in (-0.2, 0.2):
        headlamp(1.75, y, 1.42, r=0.07)
    box(1.72, -0.42, 0.55, 1.98, 0.42, 0.95, dark("#3a3a36"))          # front weights
    for k in range(4):
        xx = 1.76 + k * 0.06
        box(xx, -0.43, 0.56, xx + 0.02, 0.43, 0.94, flatm("#1c1c1c"))
    for s in (1, -1):
        louvres(0.55, 1.45, 1.12, 1.45, s, 0.38, n=5)
    acyl("z", (0.25, -0.22), 1.6, 2.75, 0.045, dark("#3a3a36"), n=6)   # exhaust
    acyl("z", (0.25, 0.22), 1.6, 2.1, 0.09, dark("#4a4a46"), n=8)      # air cleaner
    # rear fenders over the big wheels
    for s in (1, -1):
        sbox(-1.62, -0.1, s, 0.55, 1.08, 1.62, 1.68, bm)
        prism("y", [(-0.1, 1.68), (-0.1, 1.62), (0.15, 1.25), (0.15, 1.31)], *sorted((s * 0.55, s * 1.08)), bm)
        sbox(-1.62, -1.55, s, 0.55, 1.08, 1.0, 1.68, bm)
    # cab: red lower panels, four posts, glass on every side, white roof
    x0, x1, yc = -1.5, -0.15, 0.62
    box(x0, -yc, 1.25, x1, yc, 1.66, bm)
    for (px, py) in ((x0, -yc), (x0, yc), (x1, -yc), (x1, yc)):
        box(px - 0.04, py - 0.04, 1.66, px + 0.04, py + 0.04, 2.7, dk)
    glass_box(x1 - 0.02, -yc + 0.05, 1.68, x1 + 0.0, yc - 0.05, 2.66)
    glass_box(x0 + 0.05, yc - 0.01, 1.68, x1 - 0.05, yc + 0.01, 2.66)
    glass_box(x0 + 0.05, -yc - 0.01, 1.68, x1 - 0.05, -yc + 0.01, 2.66)
    glass_box(x0 - 0.01, -yc + 0.05, 1.8, x0 + 0.01, yc - 0.05, 2.66)
    box(x0 - 0.08, -yc - 0.08, 2.7, x1 + 0.1, yc + 0.08, 2.84, cm)
    for y in (-0.45, 0.45):
        rect_lamp(x1 + 0.1, y, 2.76, 0.05, 0.035, LAMP, 1.2)
        mirror(x1 + 0.02, 1 if y > 0 else -1, yc, 2.45, arm=0.25, h=0.22, w=0.12)
    rect_lamp(x0 + 0.5, 0.0, 2.88, 0.08, 0.05, AMBER, 1.2)
    # three-point hitch
    for y in (-0.35, 0.35):
        rod(-1.25, y, 0.75, -1.75, y * 1.2, 0.5, 0.04, dk)
    rod(-1.4, 0.0, 1.3, -1.75, 0.0, 0.9, 0.04, dk)


# ---------------------------------------------------------------- Niva SK-5 combine

def niva(col="#a83428", header_col="#c8c0ac"):
    """SK-5 Niva: drive wheels at the front, small steered wheels behind, the thresher body with its
    grain tank, the cab over the feeder, the header with the reel, the folded unloading auger."""
    bm = mat(col, 0.5, 0.3, tex="metal")
    hm = mat(header_col, 0.55, 0.3, tex="metal")
    dk = dark()
    for s in (1, -1):
        wheel(1.0, s * 1.25, s, 0.78, 0.5, rim="#c8c0a8")
        wheel(-2.5, s * 0.95, s, 0.45, 0.3, rim="#c8c0a8")
    # thresher body
    box(-3.3, -1.0, 0.85, 1.55, 1.0, 2.75, bm)
    for s in (1, -1):
        for (a, b2) in ((-3.0, -1.9), (-1.6, -0.3), (0.0, 1.3)):
            outline(a, b2, 1.05, 2.5, s, 1.0, t=0.03)
        louvres(-3.0, -1.9, 1.4, 2.3, s, 1.0, n=6)
        handle(-0.5, s, 1.005, 1.8)
    text("НИВА", -0.1, 1.02, 1.95, 0.32, flatm("#e8e4d8"), face="y", depth=0.02, width=1.1)
    # grain tank and engine housing on top
    box(-0.9, -1.1, 2.75, 1.25, 1.1, 3.7, bm)
    box(-0.8, -1.0, 3.7, 1.15, 1.0, 3.74, flatm("#3c3428"))
    box(-3.1, -0.85, 2.75, -1.1, 0.85, 3.35, bm)
    acyl("y", (-2.1, 3.05), 0.86, 0.95, 0.42, dark("#3c3c38"), n=14)   # rotary radiator screen
    acyl("z", (-2.6, -0.5), 3.35, 3.9, 0.06, dk, n=6)                   # exhaust
    # straw hood at the back
    prism("y", [(-3.3, 0.85), (-3.3, 2.75), (-3.7, 2.5), (-3.7, 1.1)], -0.95, 0.95, bm, "hood")
    # cab over the feeder, ladder and platform on the left
    box(1.35, -0.8, 2.35, 2.45, 0.8, 2.6, bm)
    for (px, py) in ((2.42, -0.77), (2.42, 0.77), (1.4, 0.77), (1.4, -0.77)):
        box(px - 0.04, py - 0.04, 2.6, px + 0.04, py + 0.04, 3.7, dk)
    glass_box(2.42, -0.72, 2.62, 2.45, 0.72, 3.66)
    glass_box(1.45, 0.76, 2.62, 2.38, 0.79, 3.66)
    glass_box(1.45, -0.79, 2.62, 2.38, -0.76, 3.66)
    box(1.3, -0.88, 3.7, 2.55, 0.88, 3.82, mat("#e0dcd0", 0.5, tex="metal"))
    rect_lamp(2.56, -0.5, 3.76, 0.07, 0.04, LAMP, 1.2)
    rect_lamp(2.56, 0.5, 3.76, 0.07, 0.04, LAMP, 1.2)
    mirror(2.4, 1, 0.8, 3.4, arm=0.3, h=0.25, w=0.12)
    box(1.4, 0.8, 2.3, 2.4, 1.45, 2.38, dk)                              # platform
    railing([(1.45, 1.42), (2.4, 1.42)], 2.38, 0.8, flatm("#1a1a1a"))
    for k in range(4):
        zz = 0.55 + k * 0.45
        box(1.55, 1.3, zz, 1.95, 1.48, zz + 0.05, flatm("#1a1a1a"))
    # feeder house down to the header
    prism("y", [(1.5, 1.0), (1.5, 2.2), (2.9, 1.25), (2.9, 0.45)], -0.6, 0.6, bm, "feeder")
    # header: back wall, floor, cutter bar, crop dividers, the reel on its arms
    hw = 2.7
    box(2.85, -hw, 0.3, 3.0, hw, 1.3, hm)
    box(2.85, -hw, 0.25, 3.75, hw, 0.33, hm)
    box(3.75, -hw, 0.2, 3.9, hw, 0.28, flatm("#2a2a28"))
    for s in (1, -1):
        prism("x", [(s * hw, 0.25), (s * hw, 1.1), (s * (hw - 0.05), 0.25)], 2.85, 3.95, hm, "divider")
        prism("y", [(2.85, 0.25), (2.85, 1.1), (4.05, 0.25)], *sorted((s * hw, s * (hw - 0.06))), hm)
    acyl("y", (3.2, 1.0), -hw + 0.2, hw - 0.2, 0.15, dark("#4a4a46"), n=8)       # auger in the trough
    rx, rz, rr = 3.35, 1.75, 0.55
    for k in range(6):
        t = 2 * math.pi * k / 6
        acyl("y", (rx + rr * math.cos(t), rz + rr * math.sin(t)), -hw + 0.15, hw - 0.15, 0.035, hm, n=5)
    for yy in (-hw + 0.2, 0.0, hw - 0.2):
        for k in range(3):
            t = 2 * math.pi * k / 6
            rod(rx - rr * math.cos(t), yy, rz - rr * math.sin(t), rx + rr * math.cos(t), yy, rz + rr * math.sin(t),
                0.03, hm)
    for s in (1, -1):
        limb((2.0, s * 1.1, 2.0), (rx, s * (hw - 0.1), rz), 0.06, 0.06, bm, n=6, smooth=False)
    # unloading auger folded back along the left side of the tank
    limb((0.9, 1.0, 3.5), (-3.2, 1.25, 3.5), 0.15, 0.15, bm, n=8, smooth=False)
    limb((-3.2, 1.25, 3.5), (-3.5, 1.25, 3.2), 0.15, 0.12, bm, n=8, smooth=False)
    tail_lamps(-3.32, 0.9, 1.2, hw=0.06, hh=0.05)


# ---------------------------------------------------------------- KhVS-1.8 cotton picker (Tashkent)

def cotton_picker(col="#3c6cac"):
    """Tashkent self-propelled cotton picker: tractor chassis driven cab-forward, two picking units at
    the front, the big mesh bunker of raw cotton on top."""
    bm = mat(col, 0.5, 0.3, tex="metal")
    dk = dark()
    for s in (1, -1):
        wheel(0.9, s * 0.95, s, 0.78, 0.4, rim="#c8c0a8")
        wheel(-1.9, s * 0.75, s, 0.45, 0.26, rim="#c8c0a8")
    box(-2.4, -0.45, 0.6, 1.4, 0.45, 1.25, dk)
    loft([(0.95, -0.5, -2.4, 0.45, 0.05, 0.05), (1.65, -0.5, -2.4, 0.45, 0.08, 0.05)], [bm, bm], n=2)
    grille_x(-2.45, -0.35, 0.35, 1.0, 1.55, 5, m_bar=flatm("#2c2c2a"))
    # picking units at the front
    for y in (-0.7, 0.7):
        box(1.6, y - 0.42, 0.25, 2.9, y + 0.42, 1.7, bm)
        prism("y", [(2.9, 0.25), (2.9, 1.4), (3.4, 0.25)], y - 0.38, y + 0.38, bm, "nose")
        for k in range(4):
            box(1.7 + k * 0.3, y + 0.42, 0.4, 1.78 + k * 0.3, y + 0.44, 1.6, flatm("#2a3a5a"))
    acyl("z", (2.0, 0.0), 1.7, 3.1, 0.18, bm, n=8)                      # air duct to the bunker
    # cab
    box(0.5, -0.75, 1.65, 1.55, 0.75, 2.0, bm)
    for (px, py) in ((1.52, -0.72), (1.52, 0.72), (0.53, 0.72), (0.53, -0.72)):
        box(px - 0.04, py - 0.04, 2.0, px + 0.04, py + 0.04, 3.1, dk)
    glass_box(1.52, -0.68, 2.02, 1.55, 0.68, 3.06)
    glass_box(0.58, 0.71, 2.02, 1.48, 0.74, 3.06)
    glass_box(0.58, -0.74, 2.02, 1.48, -0.71, 3.06)
    box(0.45, -0.82, 3.1, 1.62, 0.82, 3.2, mat("#e0dcd0", 0.5, tex="metal"))
    mirror(1.5, 1, 0.75, 2.8, arm=0.3, h=0.25, w=0.12)
    # bunker: frame and mesh sides, the cotton heaped inside
    x0, x1, yb, z0, z1 = -2.5, 0.35, 1.3, 1.75, 4.1
    box(x0, -yb, z0, x1, yb, z0 + 0.15, bm)
    fm = mat(col, 0.5, 0.3, tex="flat")
    for s in (1, -1):
        for k in range(6):
            xx = x0 + k * (x1 - x0) / 5
            sbox(xx - 0.04, xx + 0.04, s, yb - 0.04, yb + 0.02, z0, z1, fm)
        for zz in (z0 + 0.8, z0 + 1.6, z1 - 0.06):
            sbox(x0, x1, s, yb - 0.04, yb + 0.02, zz - 0.04, zz + 0.04, fm)
        sbox(x0 + 0.05, x1 - 0.05, s, yb - 0.06, yb - 0.04, z0 + 0.1, z1 - 0.1, mat("#9ca0a0", 0.6, 0.4, tex="flat"))
    for xx in (x0, x1):
        box(xx - 0.04, -yb, z0, xx + 0.04, yb, z1, fm)
    cot = mat("#ece8e0", tex="plaster")
    trucks.heap(x0 + 0.1, x1 - 0.1, yb - 0.1, z1 - 0.4, z1 + 0.5, cot,
                lumps=((0.3, 0.3, 0.4, 0), (0.7, -0.3, 0.35, 0.1)))


def cotton_trailer(col="#6c7c5c"):
    """2PTS-4 tractor trailer with tall mesh sides for raw cotton, heaped full."""
    bm = mat(col, 0.55, 0.3, tex="metal")
    dk = dark()
    x0, x1, b = -2.6, 2.6, 1.2
    for xx in (-1.5, 1.4):
        for s in (1, -1):
            wheel(xx, s * 0.95, s, 0.48, 0.3, rim="#8c8c84")
    box(x0, -0.5, 0.6, x1, 0.5, 0.82, dk)
    rod(x1, 0, 0.7, x1 + 1.2, 0, 0.6, 0.05, dk)                         # drawbar
    box(x0, -b, 0.82, x1, b, 1.0, bm)
    for s in (1, -1):
        sbox(x0, x1, s, b - 0.05, b, 1.0, 1.5, bm)
        sbox(x0, x1, s, b - 0.04, b + 0.01, 1.5, 3.2, mat("#8c9090", 0.6, 0.4, tex="flat"))
        for k in range(7):
            xx = x0 + k * (x1 - x0) / 6
            sbox(xx - 0.04, xx + 0.04, s, b, b + 0.04, 1.0, 3.2, bm)
        sbox(x0, x1, s, b, b + 0.05, 3.15, 3.25, bm)
    box(x1 - 0.05, -b, 1.0, x1, b, 3.2, mat("#8c9090", 0.6, 0.4, tex="flat"))
    box(x0, -b, 1.0, x0 + 0.05, b, 3.2, mat("#8c9090", 0.6, 0.4, tex="flat"))
    cot = mat("#ece8e0", tex="plaster")
    trucks.heap(x0 + 0.1, x1 - 0.1, b - 0.1, 2.8, 3.8, cot, lumps=((0.3, 0.3, 0.4, 0), (0.7, -0.2, 0.4, 0.1)))
    tail_lamps(x0 - 0.02, 1.0, 0.75, hw=0.06, hh=0.05, amber=False)


# ---------------------------------------------------------------- TDT-55 skidder

def tdt55(col="#4c6c5c", logs=True):
    """TDT-55 crawler skidder: engine and radiator in front, the cab, the sloping rear shield with
    the winch roller, and a hitch of logs dragged behind."""
    bm = mat(col, 0.55, 0.3, tex="metal")
    dk = dark()
    crawler(-2.0, 1.7, 0.62, 1.12, 0.8)
    box(-1.9, -0.62, 0.35, 1.6, 0.62, 0.85, dk)
    # bonnet and radiator
    loft([(0.82, 2.0, 0.35, 0.55, 0.05, 0.05), (1.55, 2.0, 0.35, 0.55, 0.06, 0.05),
          (1.62, 1.95, 0.35, 0.48, 0.06, 0.05)], [bm, bm, bm], n=2)
    grille_x(2.0, -0.45, 0.45, 0.9, 1.52, 7, m_frame=bm, m_bar=flatm("#2a2a28"))
    for y in (-0.42, 0.42):
        headlamp(2.02, y, 1.62, r=0.07)
    for s in (1, -1):
        louvres(0.6, 1.8, 1.0, 1.45, s, 0.55, n=5)
    acyl("z", (1.2, -0.3), 1.6, 2.45, 0.05, dark("#3a3a36"), n=6)
    # cab
    x0, x1, yc = -0.75, 0.35, 0.72
    box(x0, -yc, 0.82, x1, yc, 1.5, bm)
    box(x0 - 0.05, -yc - 0.05, 2.5, x1 + 0.08, yc + 0.05, 2.62, bm)
    for (px, py) in ((x0, -yc), (x0, yc), (x1, -yc), (x1, yc)):
        box(px - 0.04, py - 0.04, 1.5, px + 0.04, py + 0.04, 2.5, bm)
    glass_box(x1 - 0.02, -yc + 0.05, 1.52, x1 + 0.01, yc - 0.05, 2.46)
    glass_box(x0 + 0.06, yc - 0.01, 1.52, x1 - 0.06, yc + 0.02, 2.46)
    glass_box(x0 + 0.06, -yc - 0.02, 1.52, x1 - 0.06, -yc + 0.01, 2.46)
    rect_lamp(x1 + 0.08, 0.4, 2.56, 0.05, 0.035, LAMP, 1.2)
    # rear shield from the cab roof down to the ground, roller on top, winch below
    sm = mat(col, 0.6, 0.3, tex="metal")
    prism("y", [(-0.8, 2.2), (-0.95, 2.35), (-2.65, 0.4), (-2.5, 0.25)], -0.95, 0.95, sm, "shield")
    for y in (-0.6, 0.0, 0.6):
        prism("y", [(-0.95, 2.2), (-2.55, 0.35), (-2.5, 0.25), (-0.85, 2.1)], y - 0.05, y + 0.05, dk, "rib")
    acyl("y", (-0.9, 2.4), -0.8, 0.8, 0.16, dark("#4a4a46"), n=10)
    acyl("y", (-1.2, 0.95), -0.55, 0.55, 0.3, dark("#3a3a36"), n=10)
    if logs:
        bark = (mat("#5a4030", 0.9), mat("#6a4a32", 0.9), mat("#4e3a2c", 0.9))
        endc = mat("#c8a070", 0.9, tex="flat")
        rope = flatm("#141414")
        for k, (y, l, r) in enumerate(((-0.35, 6.5, 0.22), (0.1, 7.0, 0.2), (0.45, 6.2, 0.21), (-0.05, 6.8, 0.19))):
            z = 1.0 + (0.3 if k == 3 else 0.0)
            limb((-2.2, y, z + 0.6), (-2.2 - l, y * 1.6, r), r, r * 0.8, bark[k % 3], n=8, smooth=False)
            limb((-2.2 + 0.02, y, z + 0.6), (-2.2, y, z + 0.6), r * 0.85, r * 0.85, endc, n=8, smooth=False)
        rod(-0.95, 0, 2.4, -2.2, 0.0, 1.55, 0.03, rope)


# ---------------------------------------------------------------- Lvov 4045 forklift

def lvov(col="#c89c30", load=True):
    """Lvov forklift: counterweighted body, overhead guard, mast with the carriage and forks, a bundle
    of sawn planks on the forks."""
    bm = mat(col, 0.55, 0.3, tex="metal")
    dk = dark()
    for s in (1, -1):
        wheel(0.55, s * 0.5, s, 0.34, 0.24, rim="#8c8c84")
        wheel(-0.8, s * 0.45, s, 0.28, 0.2, rim="#8c8c84")
    loft([(0.25, 0.35, -1.15, 0.58, 0.08, 0.2), (1.0, 0.35, -1.15, 0.58, 0.08, 0.2),
          (1.08, 0.3, -1.1, 0.52, 0.08, 0.2)], [bm, bm, bm], n=3)
    loft([(0.25, -0.75, -1.32, 0.6, 0.15, 0.3), (1.25, -0.75, -1.32, 0.6, 0.15, 0.3)], [dark("#4a4a42"), bm], n=3)
    box(-0.7, -0.25, 1.08, -0.2, 0.25, 1.5, flatm("#1c1c1c"))                # seat
    limb((0.1, 0.0, 1.1), (-0.05, 0.0, 1.55), 0.03, 0.03, dk, n=4)
    acyl("x", (0.0, 1.55), -0.07, -0.02, 0.16, flatm("#1c1c1c"), n=10)       # steering wheel
    for (px, py) in ((0.3, -0.5), (0.3, 0.5), (-1.0, -0.5), (-1.0, 0.5)):
        box(px - 0.035, py - 0.035, 1.0, px + 0.035, py + 0.035, 2.15, dk)
    for k in range(5):
        xx = -1.0 + k * 0.325
        box(xx - 0.02, -0.52, 2.15, xx + 0.02, 0.52, 2.2, dk)
    box(-1.04, -0.54, 2.12, 0.34, -0.48, 2.2, dk)
    box(-1.04, 0.48, 2.12, 0.34, 0.54, 2.2, dk)
    # mast, carriage, forks
    for y in (-0.38, 0.38):
        box(0.7, y - 0.06, 0.15, 0.82, y + 0.06, 2.4, dark("#3a3a36"))
        box(0.84, y * 0.8 - 0.05, 0.3, 0.94, y * 0.8 + 0.05, 1.9, dark("#4a4a46"))
    for z in (0.5, 1.5, 2.35):
        box(0.7, -0.38, z, 0.82, 0.38, z + 0.08, dark("#3a3a36"))
    box(0.94, -0.5, 0.25, 1.0, 0.5, 1.0, dk)
    for y in (-0.28, 0.28):
        box(1.0, y - 0.06, 0.22, 2.1, y + 0.06, 0.28, dk)
    rect_lamp(0.84, -0.45, 2.3, 0.05, 0.05, LAMP, 1.2)
    tail_lamps(-1.33, 0.5, 0.9, hw=0.05, hh=0.04, amber=False)
    if load:
        wm = mat("#a88a5c", 0.85, tex="wood")
        box(1.0, -0.6, 0.3, 2.3, 0.6, 1.05, wm)
        line = flatm("#5a4428")
        for k in range(1, 5):
            z = 0.3 + k * 0.15
            box(1.0, 0.6, z - 0.01, 2.3, 0.61, z + 0.01, line)
            box(2.3, -0.6, z - 0.01, 2.31, 0.6, z + 0.01, line)
        for k in range(1, 8):
            y = -0.6 + k * 0.15
            box(2.3, y - 0.008, 0.3, 2.31, y + 0.008, 1.05, line)
        for xx in (1.3, 2.0):
            box(xx - 0.02, -0.61, 0.3, xx + 0.02, 0.61, 1.06, flatm("#2a2a28"))


# ---------------------------------------------------------------- wheel loader, dozer, truck crane

def loader(col="#c8a030"):
    """Articulated wheel loader (TO-18 kind): bucket on lift arms in front, the cab and engine behind."""
    bm = mat(col, 0.55, 0.3, tex="metal")
    dk = dark()
    for xx in (1.2, -1.3):
        for s in (1, -1):
            wheel(xx, s * 0.92, s, 0.68, 0.46, rim="#8c8c84")
            sbox(xx - 0.75, xx + 0.75, s, 0.65, 1.2, 1.42, 1.5, bm)       # fenders
    box(0.2, -0.5, 0.55, 1.9, 0.5, 1.3, bm)                               # front frame
    box(-0.25, -0.3, 0.7, 0.25, 0.3, 1.1, dk)                             # articulation
    box(-2.6, -0.6, 0.55, -0.25, 0.6, 1.35, bm)                           # rear frame
    loft([(1.3, -0.55, -2.55, 0.58, 0.06, 0.1), (2.0, -0.55, -2.55, 0.58, 0.08, 0.1),
          (2.1, -0.6, -2.5, 0.5, 0.08, 0.1)], [bm, bm, bm], n=2)
    for s in (1, -1):
        louvres(-2.3, -0.9, 1.45, 1.95, s, 0.58, n=5)
    box(-2.75, -0.62, 0.6, -2.55, 0.62, 1.4, dark("#3a3a36"))
    grille_x(-2.76, -0.45, 0.45, 0.7, 1.3, 5, m_bar=flatm("#2a2a28"))
    acyl("z", (-1.2, -0.3), 2.1, 2.7, 0.05, dk, n=6)
    # cab
    x0, x1, yc = -0.55, 0.45, 0.62
    box(x0, -yc, 1.3, x1, yc, 1.7, bm)
    for (px, py) in ((x0, -yc), (x0, yc), (x1, -yc), (x1, yc)):
        box(px - 0.04, py - 0.04, 1.7, px + 0.04, py + 0.04, 2.85, dk)
    glass_box(x1 - 0.02, -yc + 0.05, 1.72, x1 + 0.01, yc - 0.05, 2.8)
    glass_box(x0 + 0.05, yc - 0.01, 1.72, x1 - 0.05, yc + 0.02, 2.8)
    glass_box(x0 + 0.05, -yc - 0.02, 1.72, x1 - 0.05, -yc + 0.01, 2.8)
    box(x0 - 0.08, -yc - 0.08, 2.85, x1 + 0.1, yc + 0.08, 2.97, bm)
    rect_lamp(x1 + 0.1, 0.45, 2.92, 0.05, 0.035, LAMP, 1.2)
    rect_lamp(x1 + 0.1, -0.45, 2.92, 0.05, 0.035, LAMP, 1.2)
    rect_lamp(x0, 0.0, 3.0, 0.07, 0.05, AMBER, 1.2)
    # lift arms and the bucket resting low
    for y in (-0.6, 0.6):
        limb((0.6, y, 1.55), (2.45, y, 0.75), 0.12, 0.1, bm, n=4, smooth=False)
    limb((0.9, 0.0, 1.3), (2.3, 0.0, 1.05), 0.09, 0.09, dark("#5a5a54"), n=6, smooth=False)
    bk = mat("#5a5852", 0.6, 0.4, tex="metal")
    prism("y", [(2.25, 0.15), (3.25, 0.12), (3.28, 0.22), (2.6, 0.45), (2.45, 1.25), (2.25, 1.3)], -1.25, 1.25, bk, "bucket")
    for s in (1, -1):
        prism("y", [(2.25, 0.15), (3.25, 0.12), (2.45, 1.25), (2.25, 1.3)], *sorted((s * 1.25, s * 1.3)), bm)


def dozer(col="#b89838"):
    """T-130 bulldozer: crawlers, bonnet, cab behind, the curved blade on push arms, a ripper."""
    bm = mat(col, 0.55, 0.3, tex="metal")
    dk = dark()
    crawler(-1.9, 1.9, 0.75, 1.3, 0.95)
    box(-1.8, -0.75, 0.4, 1.8, 0.75, 0.95, dk)
    loft([(0.95, 1.85, 0.1, 0.62, 0.05, 0.05), (1.85, 1.85, 0.1, 0.62, 0.08, 0.05),
          (1.95, 1.8, 0.1, 0.55, 0.08, 0.05)], [bm, bm, bm], n=2)
    grille_x(1.85, -0.5, 0.5, 1.0, 1.8, 7, m_frame=bm, m_bar=flatm("#2a2a28"))
    for s in (1, -1):
        louvres(0.4, 1.6, 1.2, 1.7, s, 0.62, n=5)
    acyl("z", (1.2, -0.3), 1.95, 2.8, 0.06, dk, n=6)
    x0, x1, yc = -1.45, 0.1, 0.78
    box(x0, -yc, 0.95, x1, yc, 1.55, bm)
    for (px, py) in ((x0, -yc), (x0, yc), (x1, -yc), (x1, yc)):
        box(px - 0.05, py - 0.05, 1.55, px + 0.05, py + 0.05, 2.85, bm)
    glass_box(x1 - 0.02, -yc + 0.05, 1.58, x1 + 0.01, yc - 0.05, 2.8)
    glass_box(x0 + 0.06, yc - 0.01, 1.58, x1 - 0.06, yc + 0.02, 2.8)
    glass_box(x0 + 0.06, -yc - 0.02, 1.58, x1 - 0.06, -yc + 0.01, 2.8)
    box(x0 - 0.05, -yc - 0.05, 2.85, x1 + 0.08, yc + 0.05, 2.98, bm)
    rect_lamp(x1 + 0.08, 0.5, 2.93, 0.05, 0.035, LAMP, 1.2)
    # blade
    prof = [(2.35, 0.0), (2.55, 0.0), (2.45, 0.5), (2.5, 1.0), (2.65, 1.35), (2.5, 1.38), (2.3, 1.0), (2.25, 0.5)]
    prism("y", prof, -1.75, 1.75, bm, "blade")
    box(2.5, -1.75, 0.0, 2.62, 1.75, 0.08, flatm("#3a3a36"))
    for s in (1, -1):
        limb((0.0, s * 1.35, 0.5), (2.3, s * 1.35, 0.6), 0.1, 0.1, bm, n=4, smooth=False)
        limb((1.6, s * 0.65, 1.6), (2.3, s * 0.9, 1.2), 0.07, 0.07, dark("#5a5a54"), n=6, smooth=False)
    # ripper
    box(-2.3, -0.6, 0.6, -2.0, 0.6, 0.85, dk)
    prism("y", [(-2.3, 0.85), (-2.2, 0.85), (-2.25, 0.0), (-2.45, 0.1)], -0.08, 0.08, dk, "ripper")


def truck_crane(col="#c8a030"):
    """KS-3577 truck crane on a MAZ chassis: outriggers down, the slewing cab and a telescopic boom
    raised high, hook block on the rope."""
    old = trucks.m_cc
    trucks.m_cc = lambda: mat(col, 0.5)
    try:
        c = trucks.cabover_cab("maz", 4.0)
        zt = trucks.chassis(c, -3.8, [-1.5, -2.7], zt=c.r * 2 + 0.12)
    finally:
        trucks.m_cc = old
    cm = mat(col, 0.55, 0.3, tex="metal")
    dk = dark()
    box(-3.8, -1.2, zt, 1.9, 1.2, zt + 0.25, dk)                          # deck
    for xx in (1.6, -3.5):
        for s in (1, -1):
            sbox(xx - 0.15, xx + 0.15, s, 1.2, 2.1, zt - 0.2, zt, cm)       # outrigger beam
            sbox(xx - 0.1, xx + 0.1, s, 1.95, 2.05, 0.1, zt - 0.2, dk)       # jack
            sbox(xx - 0.25, xx + 0.25, s, 1.8, 2.2, 0.0, 0.1, flatm("#5a4a38"))
    acyl("z", (-1.2, 0.0), zt + 0.25, zt + 0.5, 0.9, dk, n=14)
    box(-2.9, -1.0, zt + 0.5, -0.2, 0.3, zt + 1.6, cm)                     # superstructure
    box(-3.1, -1.0, zt + 0.5, -2.7, 1.0, zt + 1.3, dark("#4a4a46"))       # counterweight
    box(-0.6, 0.35, zt + 0.5, 0.4, 1.15, zt + 2.1, cm)                     # crane cab
    glass_box(0.38, 0.42, zt + 1.0, 0.41, 1.08, zt + 2.0)
    glass_box(-0.5, 1.14, zt + 1.0, 0.3, 1.17, zt + 2.0)
    # telescopic boom in three sections, hook block below the tip
    foot = (-1.6, 0.0, zt + 1.5)
    tip = (6.0, 0.0, 19.0)
    secs = ((1.0, 0.36, cm), (0.68, 0.3, cm), (0.42, 0.24, mat("#d8d4c8", 0.5, 0.2, tex="metal")))
    p = foot
    for k, (f, r, m) in enumerate(secs):
        q = tuple(foot[i] + (tip[i] - foot[i]) * (k + 1) / 3 for i in range(3))
        limb(p, q, r, r, m, n=4, smooth=False)
        p = q
    limb((-0.8, 0.0, zt + 1.2), (1.4, 0.0, 8.0), 0.14, 0.12, dark("#6c6c66"), n=6, smooth=False)
    rope = flatm("#141414")
    rod(tip[0], 0.0, tip[2], tip[0], 0.0, 9.0, 0.025, rope)
    box(tip[0] - 0.25, -0.2, 8.4, tip[0] + 0.25, 0.2, 9.0, flatm("#d8b030"))
    limb((tip[0], 0, 8.4), (tip[0], 0, 8.0), 0.05, 0.02, dk, n=5)


def slag_car(hot=True):
    """Slag ladle car on two rail bogies: the cast-steel pot in its tilting cradle, crust glowing."""
    dk = dark("#2c2a28")
    for bx in (-2.0, 2.0):
        for ax in (bx - 0.85, bx + 0.85):
            for s in (1, -1):
                acyl("y", (ax, 0.47), s * 0.66 - 0.07, s * 0.66 + 0.07, 0.47, dark("#3a3836"), n=14)
                acyl("y", (ax, 0.47), s * 0.74 - 0.03, s * 0.74 + 0.03, 0.5, dark("#2a2826"), n=14)
        for s in (1, -1):
            sbox(bx - 1.25, bx + 1.25, s, 0.8, 0.95, 0.3, 0.85, dk)                  # bogie side frame
            for ax in (bx - 0.85, bx + 0.85):
                sbox(ax - 0.18, ax + 0.18, s, 0.78, 0.98, 0.3, 0.65, dark("#4a4844"))   # axle box
    box(-3.5, -1.15, 0.95, 3.5, 1.15, 1.35, dk)
    for x in (-3.5, 3.5):
        for y in (-0.8, 0.8):
            acyl("x", (y, 1.05), x - 0.35 if x < 0 else x, x if x < 0 else x + 0.35, 0.12, dark("#5a5854"), n=8)
        box(x - 0.1, -0.15, 0.95, x + 0.1, 0.15, 1.15, dk)
    # cradle and the pot
    cr = mat("#4a4440", 0.6, 0.4, tex="metal")
    for x in (-1.9, 1.9):
        box(x - 0.2, -1.2, 1.35, x + 0.2, 1.2, 2.4, cr)
    acyl("y", (0.0, 2.5), -1.35, 1.35, 0.18, dark("#5a5854"), n=10)
    pot = mat("#3c3430", 0.55, 0.5, tex="metal")
    acyl("z", (0.0, 0.0), 1.45, 3.7, 1.15, pot, n=20, r1=1.75)
    acyl("z", (0.0, 0.0), 3.6, 3.8, 1.85, dark("#2a2624"), n=20)
    for k in range(8):
        a = 2 * math.pi * k / 8
        limb((1.2 * math.cos(a), 1.2 * math.sin(a), 1.5), (1.8 * math.cos(a), 1.8 * math.sin(a), 3.6), 0.06, 0.06, pot,
             n=4, smooth=False)
    if hot:
        acyl("z", (0.0, 0.0), 3.62, 3.72, 1.68, mat("#ff6c20", emit=3.0, tex="flat"), n=20)
        for (x, y, r) in ((0.4, 0.3, 0.5), (-0.5, -0.2, 0.4), (0.1, -0.7, 0.3)):
            acyl("z", (x, y), 3.72, 3.76, r, mat("#3c2a20", 0.9, tex="flat"), n=8)
    box(-0.5, 1.15, 1.5, 0.5, 1.4, 2.2, dark("#4a4844"))                          # tilting gear


# ---------------------------------------------------------------- lorries from models/trucks.py

def lorry(cab="gaz53", body="box", col="#5c6c4c", body_col=None, load=None, sign=None, sign_col="#2c5c9c"):
    """A road lorry of models/trucks.py with its cab in col (no company colour on industry tiles).
    body: 'box' (closed van in body_col, sign on both sides), 'flat' (dropside with crates), 'logs',
    'tipper' (load = 'ore', 'coal', 'gravel'), 'tank'."""
    old = trucks.m_cc
    trucks.m_cc = lambda: mat(col, 0.5)
    try:
        if cab in ("kamaz", "maz"):
            c, xr, z0 = trucks._cabover(cab, body, load)
        else:
            c, xr, z0 = trucks._bonnet(cab, body, load)
        x0, x1, b = xr, c.xb - 0.12, c.b + 0.02
        if body == "box":
            z1 = trucks.boxvan(x0, x1, b, z0, h=1.75, col=mat(body_col or "#b4b6b0", 0.5, 0.3, tex="metal"))
            if sign:
                sm = flatm(sign_col)
                w = min(2.8, (x1 - x0) - 0.6)
                xm = (x0 + x1) / 2
                text(sign, xm + w / 2, b + 0.05, z0 + 0.7, 0.55, sm, face="y", depth=0.02, width=w)
                t = text(sign, xm + w / 2, 0.0, z0 + 0.7, 0.55, sm, face="y", depth=0.02, width=w)
                t.data.transform(Matrix.Translation((xm, -b - 0.03, 0)) @ Matrix.Rotation(math.pi, 4, "Z")
                                 @ Matrix.Translation((-xm, 0, 0)))
        elif body == "flat":
            trucks.dropside(x0, x1, b, z0, h=0.55)
            wm = mat(load or "#8c6c44", 0.85, tex="wood")
            n = max(2, int((x1 - x0) / 1.25))
            for k in range(n):
                xa = x0 + 0.15 + k * (x1 - x0 - 0.3) / n
                xb = xa + (x1 - x0 - 0.3) / n - 0.12
                box(xa, -b + 0.2, z0 + 0.14, xb, b - 0.2, z0 + 1.0 + 0.2 * (k % 2), wm)
                box(xa, b - 0.21, z0 + 0.5, xb, b - 0.19, z0 + 0.55, flatm("#3a2a1a"))
        elif body == "logs":
            trucks.logs(x0 + 0.5, x1, b, z0, loaded=True, overhang=1.0)
        elif body == "tipper":
            trucks.tipper(x0, x1, b, z0, h=0.9, load=load, ribs=4 if (x1 - x0) > 3 else 3)
        elif body == "tank":
            trucks.tank(x0, x1, b, z0, rz=0.62)
        else:
            raise ValueError(body)
    finally:
        trucks.m_cc = old


# ---------------------------------------------------------------- preview (SGFX_INDPREVIEW=1)

PREVIEW = {"belaz": belaz540, "ekg": ekg5, "mtz": mtz80, "niva": niva, "picker": cotton_picker,
           "trailer": cotton_trailer, "tdt": tdt55, "lvov": lvov, "loader": loader, "dozer": dozer,
           "crane": truck_crane, "lorry": lorry, "slag": slag_car}


from models.industry import kind as _kind, NOCLIP as _NOCLIP     # noqa: E402


@_kind
def veh_preview(which="belaz", heading=0.0, part=None, **kw):
    box(-4.0, -4.0, -0.05, 20.0, 20.0, 0.0, mat("#7c7a70", tex="flat"))
    put(PREVIEW[which], 8.0, 8.0, 0.0, heading, **kw)


_NOCLIP.add("veh_preview")
