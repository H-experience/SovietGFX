"""Extra-grf rail pieces: Soviet catenary (wires + concrete masts), semaphores and the
entry/exit/combo/path variants of the colour-light signal of models/infra_rail.py.

Catenary geometry follows OpenTTD's elrail_data.h: a wire sprite's origin is the point
(x_offset, y_offset, z) of its SortableSpriteStruct, a pylon's origin is the mast foot.
Heights in OpenTTD z units (1 px at 1x); ZU converts them to metres.
"""
import math
import bpy
from mathutils import Matrix
import kit
from kit import mat, box, cyl, rod, limb
from models.infra import LEVEL, new_objs
from models import infra_rail

ZU = LEVEL / 8.0
CW = 12.0           # contact wire above the rail head (OpenGFX draws it about here; clears our trains)
MH = 4.2            # messenger wire above the contact wire at a mast
MAST_H = 19.0       # mast top

KINDS = {}


def kind(f):
    KINDS[f.__name__] = f
    return f


def _wire_mats():
    return (mat("#5e5a54", rough=0.45, metal=0.5, tex="flat"),      # contact wire (dark copper)
            mat("#76726a", rough=0.5, metal=0.4, tex="flat"))       # messenger, droppers


def _lerp(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(len(a)))


@kind
def wire(a, b, ha, hb, origin, mast_a=True, mast_b=True, end_b=False):
    """Contact wire from a to b (tile units, track centre line) at CW above the ground heights ha/hb,
    messenger above it, high at a mast end and sagging towards the middle of the span; droppers.
    end_b: the wire ends at b (tunnel portal / depot door), the messenger comes down to it there."""
    cm, mm = _wire_mats()
    ox, oy, oz = origin

    def P(p, h, up=0.0):
        return (p[0] - ox, p[1] - oy, (h + CW + up - oz) * ZU)

    L = math.hypot(b[0] - a[0], b[1] - a[1])
    n = max(2, int(round(L / 2.0)))
    # messenger height above the contact wire along the piece (t = 0..1)
    def mh(t):
        if end_b:
            return MH * (1 - t) + 0.6 * t
        if mast_a and mast_b:                          # one-tile span: sag in the middle
            return MH - (MH - 1.6) * (1 - (2 * t - 1) ** 2)
        if mast_a:                                     # half of a two-tile span: mid-span at b
            return 1.4 + (MH - 1.4) * (1 - t) ** 2
        return 1.4 + (MH - 1.4) * t ** 2
    pts = []
    for i in range(n * 4 + 1):
        t = i / (n * 4)
        pts.append((t, _lerp(a, b, t), ha + (hb - ha) * t))
    ext = 0.25 / max(L, 0.1)                           # run a little past the tile edge so neighbours join
    pa = P(_lerp(a, b, -ext), ha + (hb - ha) * -ext)
    pb = P(_lerp(a, b, 1 + (0 if end_b else ext)), ha + (hb - ha) * (1 + (0 if end_b else ext)))
    limb(pa, pb, 0.08, 0.08, cm, n=6)
    for (t0, p0, h0), (t1, p1, h1) in zip(pts, pts[1:]):
        limb(P(p0, h0, mh(t0)), P(p1, h1, mh(t1)), 0.055, 0.055, mm, n=6)
    for i in range(n + 1):
        t = (i + 0.5) / (n + 1)
        p, h = _lerp(a, b, t), ha + (hb - ha) * t
        limb(P(p, h, 0.0), P(p, h, mh(t)), 0.03, 0.03, mm, n=4)
    if end_b:                                          # tension insulators at the portal
        ins = mat("#6a4a36", rough=0.4, tex="flat")
        limb(P(_lerp(a, b, 0.86), ha + (hb - ha) * 0.86), P(b, hb), 0.09, 0.09, ins, n=6)


@kind
def pylon(dx, dy, seed=0):
    """Soviet catenary mast: tapered spun-concrete pole on a footing, steel cantilever reaching
    (dx, dy) tile units to the wire at CW, a brace above it, insulators; the foot is the origin."""
    conc = mat("#a6a49c", rough=0.85, tex="panel")
    dark = mat("#7c7a74", rough=0.85, tex="plain")
    steel = mat("#5c5a56", rough=0.55, metal=0.6, tex="metal")
    ins = mat("#6a4a36", rough=0.35, tex="flat")
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    cyl(0, 0, -0.4, 0.5, 0.42, dark, n=10)                       # footing
    cyl(0, 0, 0.5, MAST_H * ZU, 0.3, conc, n=12, r1=0.19)          # the pole
    cyl(0, 0, MAST_H * ZU, MAST_H * ZU + 0.12, 0.21, dark, n=12)   # cap
    # earthing wire down the pole on the track side
    limb((ux * 0.3, uy * 0.3, 0.6), (ux * 0.22, uy * 0.22, MAST_H * ZU - 0.3), 0.03, 0.03, steel, n=4)
    zc, zm = CW * ZU, (CW + MH) * ZU
    tip = (dx, dy)
    # top tube: from the mast (high) out over the track, a little past the wire
    z_top = zm + 0.5
    limb((ux * 0.2, uy * 0.2, z_top), (tip[0] + ux * 0.6, tip[1] + uy * 0.6, zm + 0.15), 0.07, 0.07, steel, n=6)
    # bottom tube (the cantilever proper): from low on the mast up to the messenger point
    limb((ux * 0.2, uy * 0.2, zc - 0.6), (tip[0], tip[1], zm), 0.08, 0.08, steel, n=6)
    # steady arm down to the contact wire
    limb((tip[0] - ux * 1.0, tip[1] - uy * 1.0, zc + 0.6), (tip[0], tip[1], zc), 0.045, 0.045, steel, n=4)
    # insulators at the mast end of both tubes
    for z in (z_top, zc - 0.6):
        limb((ux * 0.25, uy * 0.25, z), (ux * 0.9, uy * 0.9, z + (0.05 if z == z_top else 0.25)), 0.13, 0.13, ins, n=8)
    # mast number plate (white, black digits suggested by a dark bar)
    sx, sy = -uy, ux
    pb = box(-0.03, -0.18, 2.2, 0.03, 0.18, 2.55, mat("#dcdcd4", tex="flat"))
    pb.rotation_euler = (0, 0, math.atan2(-uy, -ux))
    pb.location = (-ux * 0.27, -uy * 0.27, 0)


# ------------------------------------------------------------------ signals
# What tells the signal types apart, at 1x and in the signal window: a plate on the mast under the head, in
# OpenGFX's scheme that players know. Each type has its own shape and colour, never a colour alone.
#   block  nothing        entry  yellow lying bar      exit  white standing oval     combo  yellow standing oval
#   path   mast banded red and white, wide sleeve      path1 white board with a red bar, only on the back:
#          no entry from behind (on the front it told the driver to stop), where its bare metal shows
YELLOW, WHITE, RED, INK = "#f2c21c", "#f4f2ea", "#d02818", "#161616"
PLATES = {"entry": ("bar", 0.80, 0.42, YELLOW), "exit": ("oval", 0.48, 0.78, WHITE),
          "combo": ("oval", 0.48, 0.78, YELLOW), "path1": ("bar", 0.80, 0.56, WHITE)}


def _outline(shape, hw, hh):
    if shape == "bar":
        return [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]
    return [(hw * math.cos(2 * math.pi * k / 20), hh * math.sin(2 * math.pi * k / 20)) for k in range(20)]


def _sheet(pts, nx, ny, d, z, m):
    """A flat plate (outline pts in (across, up)) facing (nx, ny), d in front of the mast axis."""
    n = len(pts)
    v = [(nx * dd - ny * u, ny * dd + nx * u, z + w) for dd in (d - 0.012, d + 0.012) for u, w in pts]
    f = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return kit.mesh(v, f, m, "plate")


def _dim(col, k):
    c = col.lstrip("#")
    return "#" + "".join("%02x" % int(int(c[i:i + 2], 16) * k) for i in (0, 2, 4))


def _paint(col):
    """Signal paint: a trace of emission keeps kit.grade() from greying it (yellow came out tan, like the
    white next to it at 1x)."""
    return mat(col, rough=0.6, emit=0.001, tex="flat")


def _plates(face, sig, z, r=0.16):
    """The type marker round the mast centred at height z: a plate on the front and the same shape,
    darker, on the back, so the type can also be read from behind. path1 has its board only on the back, square
    on the mast; from the front one sees the bare metal of its other side, behind the mast (as in OpenGFX)."""
    if sig == "path":
        for k, col in enumerate((RED, WHITE, RED, WHITE)):
            zz = z + 0.9 - k * 0.45
            cyl(0, 0, zz - 0.45, zz, r + 0.16, _paint(col), n=12)
        return
    if sig not in PLATES:
        return
    shape, hw, hh, col = PLATES[sig]
    ang = math.atan2(*reversed(infra_rail.FACING[face]))
    if face in ("E", "W") and sig != "path1":     # seen edge-on: turned to the viewer (S), or the type could not be read
        ang += math.radians(-32 if face == "E" else 32)
    for back in (False, True):
        nx, ny = math.cos(ang + math.pi * back), math.sin(ang + math.pi * back)
        if nx + ny < 0:                           # never seen; its rim would only thicken the outline
            continue
        k = 0.82 if back and sig != "path1" else 1.0
        d = r + 0.08
        if sig == "path1" and not back:
            # it hangs behind the mast: folded rim, sheet metal, two brackets across
            _sheet(_outline(shape, hw + 0.1, hh + 0.1), nx, ny, -d, z, mat("#2e3234", rough=0.6, tex="flat"))
            _sheet(_outline(shape, hw, hh), nx, ny, -d + 0.03, z, mat("#5e6365", rough=0.7, tex="flat"))
            for w in (-0.3, 0.3):
                _sheet([(-hw, w - 0.06), (hw, w - 0.06), (hw, w + 0.06), (-hw, w + 0.06)], nx, ny, -d + 0.06, z,
                       mat("#8b9092", rough=0.6, tex="flat"))
            continue
        _sheet(_outline(shape, hw + 0.1, hh + 0.1), nx, ny, d, z, mat(INK, rough=0.6, tex="flat"))
        _sheet(_outline(shape, hw, hh), nx, ny, d + 0.03, z, _paint(_dim(col, k)))
        if sig == "path1":
            _sheet(_outline("bar", hw - 0.2, 0.2), nx, ny, d + 0.06, z, _paint(_dim(RED, k)))


@kind
def light(face="SW", green=False, sig="entry"):
    """models/infra_rail.py's colour-light signal with the type marker on the mast."""
    before = set(bpy.data.objects)
    infra_rail._signal(face, green)
    fx, fy = infra_rail.FACING[face]
    _plates(face, sig, 2.45)
    if sig == "path1":                       # one-way path signal: a sighting board behind the head
        L = math.hypot(fx, fy)
        ux, uy = fx / L, fy / L
        # from behind only dark sheet metal shows: a light back hid the train waiting at the signal
        for (d, w, z0, z1, col) in ((0.0, 0.61, 3.49, 6.51, "#34383a"),       # back
                                    (0.05, 0.60, 3.50, 6.50, WHITE),            # white border
                                    (0.09, 0.51, 3.60, 6.40, INK)):             # black board
            b = box(-0.02, -w, z0, 0.02, w, z1, mat(col, rough=0.6, tex="flat"))
            b.rotation_euler = (0, 0, math.atan2(fy, fx))
            b.location = (ux * d, uy * d, 0)
    for o in new_objs(before):
        o.matrix_world = Matrix.Scale(1.45, 4) @ o.matrix_world


@kind
def semaphore(face="SW", green=False, sig="block", side=1):
    """Soviet semaphore: lattice steel mast, red arm with a white band pivoting at the top
    (level = stop, raised 45 degrees = clear), spectacle lamp, ladder; side = +1: the arm
    points to the driver's right (right-hand traffic), -1: left."""
    before = set(bpy.data.objects)
    fx, fy = infra_rail.FACING[face]
    L = math.hypot(fx, fy)
    fx, fy = fx / L, fy / L
    sx, sy = -fy * side, fx * side                     # towards the arm
    steel = mat("#6c6c66", rough=0.55, metal=0.5, tex="metal")
    black = mat("#1c1c1c", rough=0.6, tex="flat")
    box(-0.32, -0.32, 0, 0.32, 0.32, 0.35, mat("#9c988e", tex="panel"))
    H = 6.0
    # lattice mast: four corner angles with cross bracing on the visible faces
    c = 0.14
    corners = [(-c, -c), (c, -c), (c, c), (-c, c)]
    for x, y in corners:
        rod(x * 1.6, y * 1.6, 0.35, x, y, H, 0.03, steel)
    for k in range(9):
        z0, z1 = 0.35 + k * (H - 0.35) / 9, 0.35 + (k + 1) * (H - 0.35) / 9
        for (x0, y0), (x1, y1) in zip(corners, corners[1:] + corners[:1]):
            rod(x0, y0, z0, x1, y1, z1, 0.015, steel)
    cyl(0, 0, H, H + 0.25, 0.08, steel, n=8)
    ball(0, 0, H + 0.32, 0.1, black)
    # arm: pivot on the face side of the mast top
    pz = H - 0.35
    px, py = fx * 0.22, fy * 0.22
    ang = math.radians(45 if green else 0)
    alen = 2.1
    ex, ey, ez = sx * alen * math.cos(ang), sy * alen * math.cos(ang), alen * math.sin(ang)
    red, white = mat("#c02818", rough=0.6, tex="flat"), mat("#ecece4", rough=0.6, tex="flat")
    def arm_box(t0, t1, m, w=0.32):
        a = (px + ex * t0, py + ey * t0, pz + ez * t0)
        b = (px + ex * t1, py + ey * t1, pz + ez * t1)
        o = box(0, -0.035, -w / 2, math.dist(a, b), 0.035, w / 2, m)
        yaw = math.atan2(sy, sx)
        o.matrix_world = Matrix.Translation(a) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(-ang, 4, "Y")
        return o
    arm_box(0.12, 0.62, red)
    arm_box(0.62, 0.78, white)
    arm_box(0.78, 1.0, red)
    # spectacle: the counterweight side of the pivot carries the lamp glass
    lit = mat("#40d060" if green else "#ff3020", emit=8.0, tex="flat")
    lx, ly = px - sx * 0.35, py - sy * 0.35
    limb((lx, ly, pz - 0.05), (lx + fx * 0.06, ly + fy * 0.06, pz - 0.05), 0.2, 0.2, black, n=10)
    limb((lx + fx * 0.06, ly + fy * 0.06, pz - 0.05), (lx + fx * 0.1, ly + fy * 0.1, pz - 0.05), 0.13, 0.13, lit, n=10)
    limb((px, py, pz), (lx, ly, pz - 0.05), 0.05, 0.05, black, n=4)
    # ladder on the back
    for k in range(8):
        z = 0.8 + k * 0.6
        rod(-fx * 0.3 - fy * 0.16, -fy * 0.3 + fx * 0.16, z, -fx * 0.3 + fy * 0.16, -fy * 0.3 - fx * 0.16, z, 0.022, steel)
    _plates(face, sig, 2.6, r=0.24)
    for o in new_objs(before):
        o.matrix_world = Matrix.Scale(1.45, 4) @ o.matrix_world


from kit import ball  # noqa: E402  (used by semaphore)


def build(kind, **kw):
    KINDS[kind](**kw)
