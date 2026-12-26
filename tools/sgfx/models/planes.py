"""Soviet aircraft in Aeroflot colours. build(kind=...); helicopter rotors: build(kind="rotor", frame=0..3).

Built at real size, nose towards +X, centred on the origin (OpenTTD centres aircraft sprites on
their position); every type has the same scale (PLANE_K in jobs_rail.py). OpenTTD draws the shadow itself.

At 1x a metre is 1.4 px: a fuselage is 4 to 9 px thick, so what tells two types apart is the outline and where the big
areas of white, bare metal and company colour lie. No two types share both (see LIVERY). The paint is on the skin itself
(hull() colours the faces), nothing is stuck on: plates beside the round hull stood off it as slabs and black ears.
"""
import math
import bpy
from mathutils import Matrix
import kit
from kit import box, mat
from models import vparts
from models.vparts import acyl, m_cc, prism, sbox

WHITE = "#e8e8e2"
BELLY = "#9a9c98"
ALU = "#b2b5b2"         # polished sheet of the fifties, bare belly skins
METAL = "#a4a6a0"       # wings a shade darker than the white fuselage, so the shape reads at 1x
FLAP = "#8b8e8a"        # flaps and ailerons, a shade darker again
RED = "#b01c16"
NACELLE = "#74766f"
PANE = "#1b222c"
CC = "cc"               # the company's paint


def dark(c="#141414"):
    return mat(c, 0.8, tex="flat")


def m_white():
    return mat(WHITE, 0.45, 0.1)


def skin(c):
    if c == CC:
        return m_cc()
    if c in (METAL, ALU, FLAP, NACELLE):
        return mat(c, 0.4, 0.4, tex="metal")
    if c in (PANE,) or c.startswith("#1") or c.startswith("#0"):
        return mat(c, 0.7, tex="flat")
    return mat(c, 0.45, 0.1)


def painted(verts, faces, cols, name, smooth=True):
    """A mesh with one colour per face."""
    keys = sorted(set(cols))
    ob = kit.mesh(verts, faces, skin(keys[0]), name)
    for k in keys[1:]:
        ob.data.materials.append(skin(k))
    for p, c in zip(ob.data.polygons, cols):
        p.material_index = keys.index(c)
        p.use_smooth = smooth
    return ob


def moved(objs_before, y=0.0, x=0.0, z=0.0):
    for o in bpy.data.objects:
        if o not in objs_before and o.type == "MESH":
            o.matrix_world = Matrix.Translation((x, y, z)) @ o.matrix_world


def body_of_revolution(x0, x1, prof, cz, m, n=16, sy=1.0, name="fus"):
    """A body along X: prof = [(t, r)] with t in 0..1 from x0 to x1, r the radius."""
    verts, faces = [], []
    rings = len(prof)
    for t, r in prof:
        x = x0 + (x1 - x0) * t
        for j in range(n):
            a = 2 * math.pi * j / n
            verts.append((x, r * sy * math.cos(a), cz + r * math.sin(a)))
    for i in range(rings - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            faces.append((a, b, b + n, a + n))
    faces.append(tuple(range(n - 1, -1, -1)))
    faces.append(tuple(range((rings - 1) * n, rings * n)))
    ob = kit.mesh(verts, faces, m, name)
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


# ---------------------------------------------------------------- fuselage

def curve(pts, t):
    """Smooth interpolation through (t, value) points."""
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t <= t1:
            u = (t - t0) / (t1 - t0)
            return v0 + (v1 - v0) * u
    return pts[-1][1]


def hull(L, r, bands, nose=0.1, tail=0.28, up=0.75, drop=0.35, wide=1.0, windows=0.9, win_h=None, screen=(0.42, 0.72),
         nose_col=None, tail_cc=0.0, glass_nose=False, fat=1.1, win_from=None):
    """The fuselage. bands: [(h, colour)] from the keel up, h = the band's upper edge as sin of the angle round the hull (-1 keel,
    0 widest, 1 top); the last one ends at 1. up / drop: how far the tail cone rises and the nose sinks, as a part of the
    radius lost there. windows: pitch in metres (0: none) at height win_h. screen: height of the cockpit windows. nose_col:
    colour of the radome. tail_cc: this part of the length, from the tail, in company colour (cut slanting forward).
    Returns x of tail and nose."""
    x0, x1 = -L / 2, L / 2
    r *= fat                     # a little fatter than real: a 1x airliner is only a few pixels thick
    q = [(1.0, 0.0)]
    nr = [(1 - (1 - k / 7.0) ** 2) for k in range(1, 8)]
    prof = [(0.0, 0.16), (tail * 0.3, 0.45), (tail * 0.62, 0.78), (tail * 0.85, 0.95), (tail, 1.0)]
    tn = 1 - nose
    prof += [(tn + nose * k / 9.0, math.sqrt(max(0.0, 1 - (k / 9.0) ** 2.3)) * 0.98 + 0.02) for k in range(0, 10)]
    ts = sorted({round(k / 60.0, 5) for k in range(61)} | {round(t, 5) for t, _ in prof} | {round(tn + nose * f, 5) for f in (0.36, 0.64, 0.8)} | ({round(tail_cc, 5)} if tail_cc else set()))
    edges = sorted({-1.0, 1.0} | {h for h, _ in bands} | {screen[0], screen[1]})
    angs = []                    # right side from keel to top, then mirrored: every band edge is a row of vertices
    for a, b in zip(edges, edges[1:]):
        aa, bb = math.asin(a), math.asin(b)
        k = max(1, int(math.ceil((bb - aa) / 0.2)))
        angs += [aa + (bb - aa) * i / k for i in range(k)]
    angs.append(math.pi / 2)
    ring = [(math.cos(a), math.sin(a)) for a in angs] + [(-math.cos(a), math.sin(a)) for a in reversed(angs[1:-1])]
    n = len(ring)
    verts, faces, cols = [], [], []
    for t in ts:
        k = curve(prof, t)
        zc = (1 - k) * r * (up if t < 0.5 else -drop)
        slant = 0.9 * r * max(0.0, 1 - abs(t - tail_cc) / 0.12) if tail_cc else 0.0          # the rings lean forward at the cut
        for y, z in ring:
            verts.append((x0 + L * t + slant * z, y * r * k * wide, zc + z * r * k))
    for i in range(len(ts) - 1):
        tm = (ts[i] + ts[i + 1]) / 2
        for j in range(n):
            j2 = (j + 1) % n
            faces.append((i * n + j, i * n + j2, (i + 1) * n + j2, (i + 1) * n + j))
            h = (ring[j][1] + ring[j2][1]) / 2
            c = next(cc for hh, cc in bands if h <= hh + 1e-6)
            if tail_cc and tm < tail_cc:
                c = CC
            if nose_col and tm > 1 - nose * 0.2:
                c = nose_col
            if screen[0] < h < screen[1] and 1 - nose * 0.64 < tm < 1 - nose * 0.36 or h > screen[0] and 1 - nose * 0.36 < tm < 1 - nose * 0.2:
                c = PANE                                     # side panes, and the windscreen across the front
            cols.append(c)
    faces.append(tuple(range(n - 1, -1, -1)))
    cols.append(PANE)
    faces.append(tuple(range((len(ts) - 1) * n, len(ts) * n)))
    cols.append(nose_col or bands[-1][1])
    painted(verts, faces, cols, "hull")
    if windows:                  # single panes on the skin, between the doors
        if win_h is None:
            win_h = 0.3
        y = r * wide * math.sqrt(1 - win_h ** 2)
        xa, xb = x0 + L * (tail + 0.02) if win_from is None else win_from, x1 - L * nose - 1.0
        k = int((xb - xa) / windows)
        for i in range(k):
            x = xa + (i + 0.5) * windows
            if i in (3, k - 3):                              # a door
                continue
            for s in (1, -1):
                sbox(x - 0.2, x + 0.2, s, y - 0.15, y + 0.04, r * win_h - 0.17, r * win_h + 0.2, dark(PANE))
    if glass_nose:               # the navigator's glazed nose with its frames
        body_of_revolution(x1 - L * nose * 0.42, x1 + 0.35, [(0, r * 0.68), (0.35, r * 0.58), (0.75, r * 0.36), (1.0, r * 0.1)],
                           -r * drop * 0.62, dark("#26303c"), n=12, name="nose")
    return x0, x1


# ---------------------------------------------------------------- wings and tails

def surface(sts, thick, cols, name="wing", flap=0.74, sides=(1, -1), gaps=()):
    """A wing or tailplane from span stations [(y, x of the leading edge, chord, z)]: a bright leading edge, the main panel, a dark
    slot and the flaps / ailerons behind it. cols: colour of the main panel per bay (between two stations). gaps: bays that
    are only the dark line between two flaps."""
    cs = ((0.0, 0.0), (0.06, 0.55), (0.32, 1.0), (flap - 0.03, 0.62), (flap, 0.58), (1.0, 0.06))
    for s in sides:
        verts, faces, fc = [], [], []
        for y, xl, ch, z in sts:
            tk = thick * (0.35 + 0.65 * ch / sts[0][2])
            for c, h in cs:
                verts.append((xl - ch * c, s * y, z + tk * h))
            for c, h in reversed(cs[1:-1]):
                verts.append((xl - ch * c, s * y, z - tk * 0.25 * h))
        n = 2 * len(cs) - 2
        for i in range(len(sts) - 1):
            for j in range(n):
                j2 = (j + 1) % n
                q = (i * n + j, i * n + j2, (i + 1) * n + j2, (i + 1) * n + j)
                faces.append(q if s < 0 else q[::-1])
                main = cols[i]
                if j == 0:
                    fc.append("#c6c8c4" if main != CC else CC)
                elif j == 3 or (i in gaps and j == 4):
                    fc.append("#4c4e4c")
                elif j == 4:
                    fc.append(FLAP if main != WHITE else "#b4b6b2")
                else:
                    fc.append(main)
        for i in (0, len(sts) - 1):
            faces.append(tuple(i * n + j for j in range(n)))
            fc.append(cols[min(i, len(cols) - 1)])
        ob = painted(verts, faces, fc, name, smooth=False)
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(ob.data)
        bm.free()


def wing(xr, span, chord, sweep, z, thick=0.5, tip=0.4, dihedral=4.0, crank=0.0, col=METAL, outer=None, fences=(), body=0.0):
    """The wing from the root leading edge at x = xr, swept back by sweep degrees. tip: chord there / root chord. crank: the trailing edge
    runs straight across up to this part of the half span (jets). outer: colour of the outer third."""
    half = span / 2
    tan = math.tan(math.radians(sweep))
    tand = math.tan(math.radians(dihedral))
    ct = chord * tip

    def st(f):
        y = half * f
        xl = xr - tan * y
        c = chord + (ct - chord) * f
        if crank and f < crank:
            fk = crank
            xk = xr - tan * half * fk - (chord + (ct - chord) * fk)          # trailing edge at the crank
            c = xl - xk
        return (y, xl, c, z + tand * y)
    fs = [0.0, crank or 0.3, 0.62, 0.64, 0.95, 1.0]
    cols = [col] * 5
    if outer:
        cols[2:] = [outer] * 3
    sts = [st(f) for f in fs]
    y, xl, c, zz = sts[-1]
    sts[-1] = (y, xl - c * 0.25, c * 0.7, zz)                                # rounded tip
    surface(sts, thick, cols, gaps=(2,))
    for s in (1, -1):
        for f in fences:                                                     # wing fences: the mark of the Soviet jets
            y, xl, c, zz = st(f)
            sbox(xl - c * 0.75, xl + 0.1, s, y - 0.05, y + 0.05, zz + thick * 0.3, zz + thick + 0.3, dark("#80837f"))
        y, xl, c, zz = st(1.0)
        acyl("x", (s * (y + 0.05), zz + thick * 0.2), xl - c * 0.7, xl - c * 0.3, 0.16,
             mat("#20b020" if s < 0 else "#c01818", 0.3, emit=1.5, tex="flat"), n=6)
    return st


def tailplane(x, span, chord, sweep, z, tip=0.45, col=METAL, dihedral=0.0):
    half, tan = span / 2, math.tan(math.radians(sweep))
    tand = math.tan(math.radians(dihedral))
    surface([(0.0, x, chord, z), (half * 0.94, x - tan * half * 0.94, chord * (1 + (tip - 1) * 0.94), z + tand * half),
             (half, x - tan * half - chord * tip * 0.2, chord * tip * 0.7, z + tand * half)], 0.28, [col, col], "tailplane", flap=0.66)


def fin(x, h, chord, sweep, z, bands=((1.0, CC),), tip=0.5, t=None, flag=0.72, fillet=0.0, y=0.0):
    """The fin with its rudder. bands: [(part of the height, colour)] from the foot up; flag: height of the red flag's centre
    (0: none). Thicker than the real thing so a T-tail stays joined to its fin at 1x. fillet: length of the ridge before it."""
    t = t or max(0.5, chord * 0.1)
    tan = math.tan(math.radians(sweep))
    le = lambda f: x - tan * h * f
    ch = lambda f: chord * (1 + (tip - 1) * f)
    f0 = 0.0
    for f1, c in bands:
        za, zb = z + h * f0, z + h * f1
        for k0, k1, dt, cc in ((0.0, 0.7, 0.0, c), (0.7, 0.735, -0.06, "#4c4e4c"), (0.735, 1.0, -0.05, c)):
            pts = [(le(f0) - ch(f0) * k0, za), (le(f0) - ch(f0) * k1, za), (le(f1) - ch(f1) * k1, zb), (le(f1) - ch(f1) * k0, zb)]
            prism("y", pts, y - t / 2 - dt, y + t / 2 + dt, skin(cc), "fin")
        f0 = f1
    if flag:
        c = (le(flag) - ch(flag) * 0.38, z + h * flag)
        w, hh = min(1.15, ch(flag) * 0.27), min(0.65, h * 0.09)
        for k, m in ((1.25, mat("#e8e8e2", 0.5, tex="flat")), (1.0, mat("#d01810", 0.5, tex="flat"))):
            e = 0.03 if k > 1 else 0.05
            box(c[0] - w * k, y - t / 2 - e, c[1] - hh * k, c[0] + w * k, y + t / 2 + e, c[1] + hh * k, m)
    if fillet:
        prism("y", [(x + fillet, z - 0.1), (x - chord * 0.3, z - 0.1), (x - chord * 0.3, z + h * 0.16), (x - tan * h * 0.16, z + h * 0.16)],
              y - t * 0.3, y + t * 0.3, skin(bands[0][1]), "fillet")
    return le(1.0), z + h


# ---------------------------------------------------------------- engines

def jet(x, y, z, L, r, col=NACELLE, pylon=None, stub=0.0, band=None):
    """A jet engine: cowl (colour col, band = colour of its front half), polished lip, dark intake with the bullet, exhaust cone.
    pylon: height of the wing it hangs from. stub: the engine sits on a short wing out from the fuselage (0 to y)."""
    before = set(bpy.data.objects)
    body_of_revolution(x - L * 0.42, x + L * 0.46, [(0, r * 0.72), (0.2, r * 0.92), (0.55, r), (0.9, r), (1.0, r * 0.94)], z, skin(col), n=14, name="cowl")
    if band:
        acyl("x", (0, z), x - L * 0.02, x + L * 0.40, r * 1.03, skin(band), n=16)
    acyl("x", (0, z), x + L * 0.44, x + L * 0.5, r * 0.98, mat("#d0d2ce", 0.3, 0.5, tex="flat"), n=14, r1=r * 0.88)
    acyl("x", (0, z), x + L * 0.49, x + L * 0.505, r * 0.76, dark("#0c0c0c"), n=14)
    acyl("x", (0, z), x + L * 0.5, x + L * 0.54, r * 0.24, mat("#6a6c6a", 0.5, tex="flat"), n=8, r1=0.05)
    acyl("x", (0, z), x - L * 0.5, x - L * 0.41, r * 0.45, dark("#3a3630"), n=10, r1=r * 0.62)
    if pylon is not None:
        prism("y", [(x - L * 0.5, z + r * 0.4), (x + L * 0.2, z + r * 0.7), (x - L * 0.1, pylon), (x - L * 0.75, pylon)], -0.16, 0.16,
              mat("#8e908c", 0.4, 0.3), "pylon")
    moved(before, y)
    if stub:
        y0, y1 = sorted((0.0, y))
        box(x - L * 0.3, y0, z - r * 0.2, x + L * 0.18, y1, z + r * 0.2, skin(stub if isinstance(stub, str) else METAL))


def _blur_mat():
    m = bpy.data.materials.get("rotor_blur")
    if m:
        return m
    m = bpy.data.materials.new("rotor_blur")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.25, 0.25, 0.25, 1)
    b.inputs["Roughness"].default_value = 0.6
    b.inputs["Alpha"].default_value = 0.3
    return m


def prop(x, z, R, blades, phase=0.3, w=0.11):
    """A turning propeller: a see-through disc (32bpp; below the 8bpp cut-off) with slim blades, yellow at the tips."""
    acyl("x", (0, z), x - 0.01, x + 0.01, R, _blur_mat(), n=24)
    for i in range(blades):
        a = 2 * math.pi * i / blades + phase
        c, s = math.cos(a), math.sin(a)
        kit.rod(x + 0.03, 0, z, x + 0.03, R * 0.86 * c, z + R * 0.86 * s, w, dark("#2a2c2c"))
        kit.rod(x + 0.03, R * 0.86 * c, z + R * 0.86 * s, x + 0.03, R * c, z + R * s, w, mat("#d8a820", 0.6, tex="flat"))


def prop_engine(x, y, z, L, r, blades=4, R=1.9, col=NACELLE, radial=False, spin="#c8c8c0"):
    """A propeller engine in its nacelle (x: front). radial: an open, dark cylinder star behind the cowl ring."""
    before = set(bpy.data.objects)
    body_of_revolution(x - L, x, [(0, r * 0.25), (0.35, r * 0.75), (0.7, r), (0.96, r), (1.0, r * 0.85)], z, skin(col), n=14, name="nacelle")
    if radial:
        acyl("x", (0, z), x - 0.02, x + 0.06, r * 0.74, dark("#1c1c1a"), n=12)
        acyl("x", (0, z), x - 0.75, x - 0.62, r * 1.05, mat("#5c5e5a", 0.5, tex="flat"), n=14)          # cooling flaps
    else:
        box(x - 0.02, -r * 0.45, z - r * 0.85, x + 0.05, r * 0.45, z - r * 0.4, dark("#101010"))         # chin intake
        acyl("z", (x - L * 0.55, -r * 0.6), z + r * 0.35, z + r * 0.86, 0.16, dark("#2e2a26"), n=8)      # exhaust stub
    body_of_revolution(x, x + 0.75, [(0, 0.34), (0.5, 0.26), (1.0, 0.05)], z, mat(spin, 0.4, 0.2, tex="flat"), n=10, name="spinner")
    prop(x + 0.3, z, R, blades, 0.3 + (0.35 if y > 0 else 0))
    moved(before, y)


def gear(xs, z, legs=0.8):
    """Undercarriage: OpenTTD has one sprite for the ground and the air, so the wheels stay out."""
    for x, y, rr in xs:
        acyl("z", (x, y), z - legs, z, 0.09, dark("#6a6c6a"), n=6)
        acyl("y", (x, z - legs), y - 0.22, y + 0.22, rr, dark("#161616"), n=10)


# ---------------------------------------------------------------- types
# How they differ at 1x (white W, bare metal M, company colour C):
#   Li-2 all M, C line, M fin with C rudder           Il-14 W/C/M, C engine cowls, W fin with C band
#   An-24 high wing with C outer panels, C tail       Il-114 W, C keel and cowls, C fin tip
#   An-38 tiny, C body under W roof, twin C fins      An-180 W, propfans at the tail, C fin
#   Yak-40 C lower half, stubby, straight wing        Tu-134 slim, glass nose, thin C line, M engines, C fin
#   Tu-334 fat, C swept up at the tail, C engines     Tu-154 C fin and middle engine, dark gear pods behind the wing
#   Il-62 W fin with C band, four engines in pairs, M lower half, wing far back
#   Il-86 W, C line, four M engines, C fin            Il-96 C lower half, winglets, W engines
#   Tu-304 no line: whole tail C, two huge engines    Tu-144 all W with W delta, thin C line, W fin with C band
#   Tu-244 W, M delta with C fin, long                Tu-444 C back, dark delta

def li2():
    """Lisunov Li-2 (licence DC-3): rounded fuselage, low wing with two radials, tail-dragger, in polished metal."""
    L, r = 19.6, 1.25
    hull(L, r, [(-0.1, ALU), (0.48, CC), (1.0, ALU)], nose=0.16, tail=0.42, up=0.5, win_h=0.6)
    wing(3.9, 29.0, 4.4, 9.0, -0.95, thick=0.55, tip=0.36, dihedral=5, col="#a9aca8")
    for y in (-2.9, 2.9):
        prop_engine(4.7, y, -0.4, 3.4, 0.78, blades=3, R=1.75, radial=True, col=ALU, spin="#7a7c78")
    tailplane(-6.9, 8.5, 2.4, 14.0, 0.35, col="#a9aca8")
    fin(-6.7, 3.5, 3.0, 38.0, 0.6, bands=((0.3, ALU), (1.0, CC)), tip=0.45, flag=0)
    gear([(3.0, -2.9, 0.55), (3.0, 2.9, 0.55), (-8.4, 0, 0.22)], -0.9, legs=0.95)


def il14():
    """Ilyushin Il-14: white back, bare belly, two radials with painted cowls, one tall rounded fin."""
    L, r = 22.3, 1.4
    hull(L, r, [(-0.12, ALU), (0.44, CC), (1.0, WHITE)], nose=0.15, tail=0.36, win_h=0.56)
    wing(4.2, 31.7, 4.4, 5.0, -1.05, thick=0.55, tip=0.42, dihedral=4)
    for y in (-3.3, 3.3):
        prop_engine(5.6, y, -0.5, 4.6, 0.86, blades=4, R=1.95, radial=True, col=CC, spin="#8c8c84")
    tailplane(-8.0, 10.0, 2.5, 10.0, 0.4)
    fin(-7.6, 4.2, 3.6, 38.0, 0.7, bands=((0.36, WHITE), (0.62, CC), (1.0, WHITE)), flag=0.8, fillet=1.6)
    gear([(3.6, -3.3, 0.55), (3.6, 3.3, 0.55), (8.4, 0, 0.4)], -1.1, legs=1.1)


def an24():
    """Antonov An-24 in the colours of the polar air service: painted tail and outer wings that can be found on the ice."""
    L, r = 23.5, 1.45
    hull(L, r, [(-0.12, BELLY), (0.42, CC), (1.0, WHITE)], nose=0.13, tail=0.36, up=0.85, win_h=0.55)
    wing(3.2, 29.2, 3.7, 4.0, r * 0.98, thick=0.5, tip=0.42, dihedral=-1.0, crank=0.36, col="#b2b4b0", outer=CC)
    for y in (-3.9, 3.9):
        prop_engine(5.4, y, r * 0.72, 7.4, 0.74, blades=4, R=1.95, col=WHITE, spin="#d8d8d0")
    tailplane(-8.7, 9.1, 2.4, 14.0, 1.0)
    fin(-7.6, 4.6, 4.0, 38.0, r * 0.9, flag=0.7, fillet=2.4)
    prism("y", [(-8.6, 0.1), (-10.8, 0.7), (-10.6, -0.9), (-9.4, -1.0)], -0.1, 0.1, m_white(), "ventral")
    gear([(1.6, -3.9, 0.45), (1.6, 3.9, 0.45), (9.0, 0, 0.35)], -0.9, legs=0.9)


def yak40():
    """Yakovlev Yak-40: short and stubby, straight wing, three jets at the tail, the middle one fed over the back."""
    L, r = 20.4, 1.35
    hull(L, r, [(0.24, CC), (1.0, WHITE)], nose=0.15, tail=0.36, up=0.8, win_h=0.44)
    wing(2.7, 25.0, 3.7, 3.0, -0.95, thick=0.5, tip=0.45, dihedral=5.0, col="#b2b4b0")
    for y in (-2.0, 2.0):
        jet(-5.3, y, 0.75, 4.0, 0.66, col=WHITE, stub=WHITE)
    jet(-6.0, 0, r + 0.55, 3.4, 0.6, col=WHITE)
    xt, zt = fin(-6.6, 4.4, 3.9, 46.0, r * 1.15, bands=((0.22, WHITE), (1.0, CC)), flag=0.62)
    tailplane(xt + 0.4, 7.6, 2.0, 18.0, zt - 0.15, col=WHITE)
    gear([(1.0, -2.2, 0.5), (1.0, 2.2, 0.5), (7.2, 0, 0.35)], -1.1, legs=0.65)


def tu134():
    """Tupolev Tu-134: slim, glazed nose, two engines at the tail, undercarriage pods sticking out behind the wing."""
    L, r = 37.0, 1.45
    hull(L, r, [(0.0, BELLY), (0.5, CC), (1.0, WHITE)], nose=0.09, tail=0.27, win_h=0.62, glass_nose=True)
    wing(4.0, 29.0, 6.6, 36.0, -1.0, thick=0.5, tip=0.36, dihedral=-1.5, crank=0.32, fences=(0.45, 0.7))
    for y in (-2.6, 2.6):
        jet(-10.6, y, 0.85, 6.2, 0.86, col="#8c8e8a", stub=True)
    xt, zt = fin(-12.2, 5.6, 5.6, 44.0, r * 1.0, bands=((0.14, WHITE), (1.0, CC)), flag=0.6)
    tailplane(xt + 0.6, 11.6, 2.8, 38.0, zt - 0.2)
    pods(4.7, -6.8, -0.4, -1.05)
    gear([(-2.6, -4.7, 0.5), (-2.6, 4.7, 0.5), (13.0, 0, 0.4)], -1.3, legs=0.7)


def pods(y, xa, xb, z, r=0.55, col="#6c6f6c"):
    """Undercarriage fairings of the Tupolevs: they reach out behind the wing."""
    for s in (1, -1):
        b = set(bpy.data.objects)
        body_of_revolution(xa, xb, [(0, 0.05), (0.25, r * 0.7), (0.6, r), (1.0, r * 0.5)], z, mat(col, 0.45, 0.3, tex="metal"), n=10, name="pod")
        moved(b, s * y)


def tu154():
    """Tupolev Tu-154: three jets at the tail. The middle one breathes through the big round mouth before the fin, which carries the
    paint of the fin on: one coloured block. Undercarriage pods, low swept wing that hangs a little."""
    L, r = 48.0, 1.9
    hull(L, r, [(-0.08, BELLY), (0.46, CC), (1.0, WHITE)], nose=0.085, tail=0.25, win_h=0.58)
    wing(6.4, 37.5, 9.4, 37.0, -1.35, thick=0.65, tip=0.3, dihedral=-1.0, crank=0.34, fences=(0.5, 0.75))
    for y in (-3.35, 3.35):
        jet(-16.6, y, 0.85, 7.0, 1.02, col="#83857f", stub=True)
    body_of_revolution(-19.5, -9.6, [(0, 0.5), (0.3, 1.1), (0.85, 1.22), (1.0, 1.12)], r + 0.85, m_cc(), n=16, name="duct")      # middle intake
    acyl("x", (0, r + 0.85), -9.7, -9.45, 1.16, mat("#d0d2ce", 0.3, 0.5, tex="flat"), n=16)
    acyl("x", (0, r + 0.85), -9.5, -9.4, 0.92, dark("#0c0c0c"), n=16)
    acyl("x", (0, 0.85), -25.4, -22.6, 0.7, dark("#3a3630"), n=12)                                                             # its exhaust
    xt, zt = fin(-13.6, 7.0, 7.2, 45.0, r + 0.9, flag=0.66)
    tailplane(xt + 0.8, 13.6, 3.6, 40.0, zt - 0.2)
    pods(5.9, -8.6, 0.2, -1.4, r=0.72)
    gear([(-3.0, -5.9, 0.6), (-3.0, 5.9, 0.6), (16.5, 0, 0.45)], -1.7, legs=0.8)


def il62():
    """Ilyushin Il-62: long and slender, wing far back, four jets in two pairs at the tail, white T-tail with a broad band. Bare metal up
    to the windows, as the first ones flew."""
    L, r = 53.0, 1.9
    hull(L, r, [(0.1, ALU), (0.56, CC), (1.0, WHITE)], nose=0.085, tail=0.24, win_h=0.67, up=0.6)
    wing(3.6, 43.0, 9.6, 35.0, -1.3, thick=0.65, tip=0.3, dihedral=1.0, crank=0.32, col="#b4b7b3")
    for s in (-1, 1):
        for y in (2.95, 4.75):
            jet(-17.4, s * y, 1.0, 7.6, 0.93, col=WHITE, stub=ALU if y > 4 else 0, band=CC)
    xt, zt = fin(-16.4, 7.4, 7.4, 40.0, r * 1.0, bands=((0.4, WHITE), (0.66, CC), (1.0, WHITE)), flag=0.82, fillet=3.0)
    tailplane(xt + 0.8, 12.6, 3.7, 38.0, zt - 0.2, col=WHITE)
    body_of_revolution(xt - 3.4, xt + 1.4, [(0, 0.05), (0.4, 0.42), (0.8, 0.42), (1.0, 0.1)], zt - 0.1, m_white(), n=10, name="bullet")
    gear([(-6.4, -3.3, 0.6), (-6.4, 3.3, 0.6), (19.0, 0, 0.45)], -1.7, legs=0.8)


def il86():
    """Ilyushin Il-86: the first Soviet widebody: fat fuselage, four jets under the wing on pylons, low tailplane."""
    L, r = 59.5, 3.05
    hull(L, r, [(-0.14, BELLY), (0.34, CC), (1.0, WHITE)], nose=0.095, tail=0.29, win_h=0.44, windows=1.0, screen=(0.5, 0.74), fat=1.04)
    wing(8.0, 48.0, 13.0, 35.0, -2.0, thick=1.0, tip=0.26, dihedral=5, crank=0.36, fences=(0.33, 0.63))
    for y in (-8.0, 8.0, -14.6, 14.6):
        le = 8.0 - math.tan(math.radians(35.0)) * abs(y)
        zw = -2.0 + math.tan(math.radians(5.0)) * abs(y)
        jet(le + 1.6, y, zw - 1.35, 6.6, 1.25, col="#8c8e8a", pylon=zw + 0.25)
    tailplane(-21.0, 20.5, 6.4, 38.0, 1.4, dihedral=4)
    fin(-18.6, 9.4, 9.6, 43.0, r * 0.85, bands=((0.16, WHITE), (1.0, CC)), flag=0.62, fillet=3.0)
    gear([(-2.5, -5.0, 0.65), (-2.5, 5.0, 0.65), (-2.5, 0, 0.65), (21.0, 0, 0.5)], -3.0, legs=0.7)


def il96():
    """Ilyushin Il-96-300 (1988): big swept wing with tall winglets, four high-bypass engines, painted belly."""
    L, r = 55.3, 3.0
    hull(L, r, [(0.14, CC), (0.22, "#6a6c6a"), (1.0, WHITE)], nose=0.1, tail=0.29, win_h=0.36, windows=1.0, screen=(0.5, 0.74), fat=1.04)
    span, sweep, xr = 57.7, 30.0, 7.0
    wing(xr, span, 13.0, sweep, -1.9, thick=1.0, tip=0.22, dihedral=5, crank=0.36, col="#b2b4b0")
    for sgn in (1, -1):                                       # winglets
        half = span / 2
        xt = xr - math.tan(math.radians(sweep)) * half
        zt = -1.9 + math.tan(math.radians(5.0)) * half
        pts = [(xt - 0.2, zt), (xt - 2.9, zt), (xt - 4.2, zt + 3.2), (xt - 2.9, zt + 3.2)]
        prism("y", pts, sgn * half - 0.14, sgn * half + 0.14, m_cc(), "winglet")
    for y in (-7.8, 7.8, -14.8, 14.8):
        le = xr - math.tan(math.radians(sweep)) * abs(y)
        zw = -1.9 + math.tan(math.radians(5.0)) * abs(y)
        jet(le + 1.8, y, zw - 1.55, 6.4, 1.5, col=WHITE, pylon=zw + 0.25)
    tailplane(-19.6, 20.0, 6.2, 37.0, 1.4, dihedral=4)
    fin(-16.8, 9.8, 9.6, 42.0, r * 0.85, bands=((0.12, WHITE), (0.4, CC), (0.48, WHITE), (1.0, CC)), flag=0.72, fillet=3.0)
    gear([(-2.5, -4.5, 0.6), (-2.5, 4.5, 0.6), (-2.5, 0, 0.6), (20.0, 0, 0.5)], -2.9, legs=0.7)


def delta(pts, z, thick, col, hinge, elevon=FLAP, edge="#c6c8c4"):
    """A slender wing: pts = outline of the right half [(x, y)] from the leading edge at the root round to the tip and back along the
    trailing edge's outer end; the elevons are the strip behind x = hinge(y). Thick at the root, sharp at the edge."""
    y_max = max(p[1] for p in pts)
    lead = pts
    n = 18
    rows = []
    for i in range(n + 1):
        y = y_max * i / n
        for (xa, ya), (xb, yb) in zip(lead, lead[1:]):
            if ya <= y <= yb + 1e-9:
                xl = xa + (xb - xa) * ((y - ya) / (yb - ya) if yb > ya else 0)
                break
        rows.append((y, xl, hinge(y)))
    for s in (1, -1):
        verts, faces, cols = [], [], []
        for y, xl, (xh, xt) in rows:
            k = (1 - y / y_max) ** 0.7
            xh = min(xh, xl - 0.2)
            for x, h in ((xl, 0.0), (xl - min(1.0, (xl - xh) * 0.3), 0.35), (xl - (xl - xh) * 0.45, 1.0), (xh, 0.75), (xh - 0.35, 0.7), (min(xt, xh - 0.4), 0.0)):
                verts.append((x, s * y, z + 0.05 + thick * k * h))
        for i in range(n):
            for j in range(5):
                q = (i * 6 + j, i * 6 + j + 1, (i + 1) * 6 + j + 1, (i + 1) * 6 + j)
                faces.append(q[::-1] if s > 0 else q)
                cols.append(edge if j == 0 else "#4c4e4c" if j == 3 or (j == 4 and i in (n // 3, 2 * n // 3)) else elevon if j == 4 else col)
        ob = painted(verts, faces, cols, "delta", smooth=False)
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        for f in bm.faces:
            if f.normal.z < 0:
                f.normal_flip()
        bm.to_mesh(ob.data)
        bm.free()


def engine_box(x0, x1, y, w, z0, z1, n=2):
    """Engines side by side in one box under the wing: intake mouths in front, exhausts behind."""
    prism("y", [(x1, z0 + 0.1), (x1 - 1.2, z1), (x0, z1), (x0 - 0.8, z0 + 0.5), (x0, z0)], y - w, y + w, mat("#8c8e8a", 0.4, 0.4, tex="metal"), "engines")
    for k in range(n):
        yy = y - w + (2 * k + 1) * w / n
        box(x1 - 0.3, yy - w / n * 0.75, z0 + 0.25, x1 + 0.06, yy + w / n * 0.75, z1 - 0.12, dark("#0c0c0c"))
        acyl("x", (yy, (z0 + z1) / 2), x0 - 1.3, x0, w / n * 0.72, dark("#4a443c"), n=10)


def tu144():
    """Tupolev Tu-144: all white, slender fuselage on a double delta, drooping nose, canards behind the cockpit."""
    L, r = 65.5, 1.65
    hull(L, r, [(0.02, WHITE), (0.54, CC), (1.0, WHITE)], nose=0.15, tail=0.16, up=0.2, drop=0.6, win_h=0.66, screen=(0.3, 0.8))
    delta([(17.0, 0.0), (15.0, 1.6), (-6.0, 5.6), (-25.0, 14.4)], -1.0, 1.0, "#dcdcd6", lambda y: (-27.6 - y * 0.05, -31.0 - y * 0.06), elevon="#b4b6b2",
          edge="#e8e8e2")
    for y in (-3.4, 3.4):
        engine_box(-30.0, -13.0, y, 2.0, -2.7, -0.9)
    fin(-19.0, 7.0, 12.5, 48.0, r * 0.95, bands=((0.34, WHITE), (0.66, CC), (1.0, WHITE)), tip=0.36, flag=0.8)
    surface([(1.0, 20.2, 2.2, 1.1), (4.0, 18.6, 1.2, 1.2)], 0.2, [WHITE], "canard")
    gear([(-15.0, -5.8, 0.75), (-15.0, 5.8, 0.75), (14.0, 0, 0.5)], -1.8, legs=1.7)


def tu244():
    """'Tu-244': the second supersonic airliner the bureau drew up: longer, bare-metal delta with four separate engines."""
    L, r = 88.0, 1.9
    hull(L, r, [(-0.06, BELLY), (0.48, CC), (1.0, WHITE)], nose=0.14, tail=0.14, up=0.2, drop=0.5, win_h=0.6, screen=(0.3, 0.8), nose_col="#3c4044")
    delta([(24.0, 0.0), (21.0, 1.8), (-10.0, 7.0), (-36.0, 22.5)], -1.1, 1.3, METAL, lambda y: (-38.0 - y * 0.07, -42.5 - y * 0.08))
    for y in (-5.0, 5.0, -10.0, 10.0):
        engine_box(-40.0, -26.0 - abs(y) * 0.2, y, 1.25, -3.0, -1.0, n=1)
    fin(-25.0, 9.4, 16.0, 50.0, r * 0.95, tip=0.34, flag=0.66)


def sst_small():
    """'Tu-444' supersonic business jet: needle fuselage with a painted back, small dark delta, two engines over the tail."""
    L, r = 36.0, 1.15
    hull(L, r, [(0.16, WHITE), (1.0, CC)], nose=0.2, tail=0.2, up=0.3, drop=0.5, win_h=0.0, windows=1.3, win_from=2.0, screen=(0.35, 0.8), fat=1.2)
    delta([(6.0, 0.0), (5.0, 1.0), (-3.0, 2.8), (-12.6, 8.5)], -0.6, 0.7, "#6e716e", lambda y: (-13.6 - y * 0.05, -15.6 - y * 0.06), elevon="#5a5d5a", edge="#b4b6b2")
    for y in (-1.75, 1.75):
        jet(-12.0, y, 1.1, 6.4, 0.75, col=WHITE, stub=WHITE)
    xt, zt = fin(-10.6, 4.2, 6.4, 52.0, r * 1.0, tip=0.4, flag=0)
    tailplane(xt + 0.4, 5.0, 1.8, 45.0, zt - 0.1, col=WHITE)


def propfan():
    """'An-180' propfan airliner (a real Antonov project of the late 1980s): contra-rotating propfans on the rear fuselage."""
    L, r = 32.0, 1.8
    hull(L, r, [(-0.1, BELLY), (0.36, CC), (1.0, WHITE)], nose=0.12, tail=0.32, win_h=0.5, up=0.8)
    wing(4.6, 30.0, 5.6, 20.0, -1.2, thick=0.55, tip=0.36, dihedral=4, crank=0.3, col="#b2b4b0")
    for s in (-1, 1):
        b = set(bpy.data.objects)
        body_of_revolution(-12.6, -5.4, [(0, 0.35), (0.2, 0.8), (0.6, 1.0), (0.92, 0.95), (1.0, 0.8)], 1.0, m_white(), n=14, name="gondola")
        acyl("x", (0, 1.0), -5.45, -5.36, 0.7, dark("#0c0c0c"), n=12)
        for x, ph in ((-11.4, 0.2), (-10.5, 0.5)):
            acyl("x", (0, 1.0), x - 0.3, x + 0.3, 0.86, mat("#5c5e5a", 0.5, tex="flat"), n=14)
            prop(x, 1.0, 2.3, 8, ph, w=0.15)
        moved(b, s * 3.6)
    box(-9.4, -3.4, 0.75, -6.6, 3.4, 1.15, m_white())
    xt, zt = fin(-10.4, 5.4, 5.4, 40.0, r * 0.95, flag=0.55)
    tailplane(xt + 0.6, 11.0, 2.8, 28.0, zt - 0.15, col=WHITE)
    gear([(-0.5, -2.8, 0.5), (-0.5, 2.8, 0.5), (11.5, 0, 0.4)], -1.6, legs=0.7)


def il114():
    """Ilyushin Il-114 (1990): slender twin turboprop on a low straight wing, painted keel and cowls."""
    L, r = 26.9, 1.45
    hull(L, r, [(0.2, CC), (1.0, WHITE)], nose=0.13, tail=0.32, win_h=0.42, up=0.8)
    wing(3.4, 30.0, 3.9, 4.0, -1.0, thick=0.5, tip=0.4, dihedral=5, crank=0.3, col=WHITE)
    for y in (-3.7, 3.7):
        prop_engine(5.9, y, -0.35, 6.0, 0.78, blades=6, R=1.85, col=CC, spin="#303232")
    tailplane(-9.9, 11.0, 2.6, 12.0, 0.7, col=WHITE)
    fin(-9.0, 5.0, 4.4, 34.0, r * 0.85, bands=((0.5, WHITE), (0.86, CC), (1.0, WHITE)), flag=0.3, fillet=2.4)
    gear([(1.8, -3.7, 0.45), (1.8, 3.7, 0.45), (10.4, 0, 0.35)], -1.2, legs=0.8)


def tu334():
    """Tupolev Tu-334: short and fat, two painted engines, the colour sweeping up the rear fuselage into the fin."""
    L, r = 31.3, 1.95
    hull(L, r, [(0.12, CC), (1.0, WHITE)], nose=0.13, tail=0.32, win_h=0.36, tail_cc=0.26, up=0.8)
    wing(4.6, 29.8, 6.4, 26.0, -1.3, thick=0.55, tip=0.32, dihedral=4, crank=0.32, col="#b2b4b0")
    for y in (-3.1, 3.1):
        jet(-8.6, y, 0.95, 5.6, 1.05, col=WHITE, stub=CC, band=CC)
    xt, zt = fin(-9.6, 5.6, 5.6, 44.0, r * 0.95, flag=0.62)
    tailplane(xt + 0.6, 12.0, 2.9, 34.0, zt - 0.15, col=WHITE)
    gear([(-1.2, -2.8, 0.5), (-1.2, 2.8, 0.5), (11.0, 0, 0.4)], -1.7, legs=0.7)


def widetwin():
    """'Tu-304': the long twin the bureau planned for the 1990s: two huge engines, no cheat line, the whole tail painted."""
    L, r = 63.0, 2.9
    hull(L, r, [(-0.35, BELLY), (1.0, WHITE)], nose=0.1, tail=0.28, win_h=0.2, windows=1.0, screen=(0.5, 0.74), tail_cc=0.24, fat=1.04)
    wing(7.6, 60.0, 12.0, 31.0, -1.8, thick=1.0, tip=0.2, dihedral=6, crank=0.34, col="#b2b4b0")
    for y in (-9.8, 9.8):
        le = 7.6 - math.tan(math.radians(31.0)) * abs(y)
        zw = -1.8 + math.tan(math.radians(6.0)) * abs(y)
        jet(le + 2.2, y, zw - 2.0, 7.8, 2.0, col=WHITE, pylon=zw + 0.25, band=CC)
    tailplane(-22.0, 22.0, 6.4, 36.0, 1.4, col=WHITE, dihedral=5)
    fin(-18.6, 10.4, 10.0, 42.0, r * 0.85, flag=0.64, fillet=3.0)
    gear([(-2.5, -4.8, 0.65), (-2.5, 4.8, 0.65), (22.0, 0, 0.5)], -2.8, legs=0.8)


def spaceplane():
    """'Tu-2000' aerospace plane: a flat-bellied wedge with black tiles below and on every leading edge, engine row
    underneath, twin painted fins."""
    st = [(31.0, 0.25, 0.1, -0.2), (24.0, 1.3, 0.9, -0.8), (12.0, 2.6, 1.7, -1.2), (-6.0, 3.6, 2.2, -1.4), (-27.0, 3.6, 2.2, -1.4), (-31.0, 3.0, 1.3, -0.6)]
    verts, faces, cols = [], [], []
    ring = [(-1.0, -1.0), (-1.02, -0.2), (-0.86, 0.5), (-0.45, 0.94), (0.0, 1.0), (0.45, 0.94), (0.86, 0.5), (1.02, -0.2), (1.0, -1.0)]
    n = len(ring)
    for x, w, t, b in st:
        for y, z in ring:
            verts.append((x, y * w, z * t if z > 0 else -z * b))
    for i in range(len(st) - 1):
        for j in range(n):
            j2 = (j + 1) % n
            faces.append((i * n + j, i * n + j2, (i + 1) * n + j2, (i + 1) * n + j))
            cols.append("#1e2022" if j in (0, 7, 8) or i == 0 else CC if j in (1, 6) and i < 4 else WHITE)
    for i, c in ((0, "#1e2022"), (len(st) - 1, "#1e2022")):
        faces.append(tuple(i * n + j for j in range(n)))
        cols.append(c)
    ob = painted(verts, faces, cols, "body", smooth=False)
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(ob.data)
    bm.free()
    delta([(14.0, 0.0), (12.0, 2.7), (-6.0, 5.0), (-22.0, 12.0)], -0.9, 0.7, "#dcdcd6", lambda y: (-26.5, -29.5 - y * 0.05), elevon="#8b8e8a", edge="#1e2022")
    for y in (-2.6, 2.6):
        fin(-19.0, 6.0, 8.5, 48.0, 1.7, bands=((0.25, WHITE), (1.0, CC)), tip=0.45, t=0.4, flag=0.0, y=y)
    engine_box(-28.0, -8.0, 0.0, 2.8, -3.0, -1.3, n=3)
    for s in (1, -1):                                          # cockpit panes on the slope of the nose
        prism("y", [(18.6, 1.5), (16.4, 1.75), (15.2, 1.8), (15.2, 1.2), (18.6, 0.9)], *sorted((s * 0.25, s * 1.5)), dark(PANE), "pane")
    for x in (-24.0, -12.0, 2.0):                              # seams of the cargo bay doors
        box(x - 0.08, -1.7, 2.1, x + 0.08, 1.7, 2.26, dark("#8b8e8a"))


def an38():
    """Antonov An-38: a small box of a commuter: high strutted wing, two turboprops, twin fins, fixed wheels."""
    L, r = 15.7, 1.25
    hull(L, r, [(0.26, CC), (1.0, WHITE)], nose=0.2, tail=0.4, win_h=0.5, up=0.95, windows=1.1)
    wing(2.3, 22.0, 2.4, 0.0, r * 0.95, thick=0.42, tip=0.8, dihedral=1.0, col=WHITE)
    for y in (-2.9, 2.9):
        prop_engine(4.2, y, r * 0.8, 4.0, 0.6, blades=5, R=1.45, col=WHITE, spin="#303232")
    for s in (1, -1):                                       # wing struts down to the wheel stubs
        kit.rod(0.8, s * 1.4, -1.0, 1.0, s * 5.2, r * 0.95, 0.09, skin(METAL))
    tailplane(-6.2, 6.4, 1.9, 0.0, 1.0, tip=0.9, col=WHITE)
    for y in (-3.0, 3.0):
        fin(-6.0, 2.6, 2.0, 16.0, 0.3, tip=0.7, t=0.3, flag=0, y=y)
    gear([(0.4, -1.7, 0.42), (0.4, 1.7, 0.42), (5.4, 0, 0.34)], -1.0, legs=0.7)


# ---------------------------------------------------------------- helicopters

def heli_body(x0, x1, prof, bands, wide=1.0, zc=0.0, screen=None):
    """A cabin painted like hull(): prof = [(t, radius, centre height)]. screen: (t from, h from, h to) of the cockpit glazing."""
    edges = sorted({-1.0, 1.0} | {h for h, _ in bands} | (set(screen[1:]) if screen else set()))
    angs = []
    for a, b in zip(edges, edges[1:]):
        aa, bb = math.asin(a), math.asin(b)
        k = max(1, int(math.ceil((bb - aa) / 0.25)))
        angs += [aa + (bb - aa) * i / k for i in range(k)]
    angs.append(math.pi / 2)
    ring = [(math.cos(a), math.sin(a)) for a in angs] + [(-math.cos(a), math.sin(a)) for a in reversed(angs[1:-1])]
    n = len(ring)
    verts, faces, cols = [], [], []
    for t, r, z in prof:
        for y, h in ring:
            verts.append((x0 + (x1 - x0) * t, y * r * wide, zc + z + h * r))
    for i in range(len(prof) - 1):
        tm = (prof[i][0] + prof[i + 1][0]) / 2
        for j in range(n):
            j2 = (j + 1) % n
            faces.append((i * n + j, i * n + j2, (i + 1) * n + j2, (i + 1) * n + j))
            h = (ring[j][1] + ring[j2][1]) / 2
            c = next(cc for hh, cc in bands if h <= hh + 1e-6)
            if screen and tm > screen[0] and screen[1] < h < screen[2]:
                c = PANE
            cols.append(c)
    faces.append(tuple(range(n - 1, -1, -1)))
    faces.append(tuple(range((len(prof) - 1) * n, len(prof) * n)))
    cols += [bands[0][1], bands[0][1]]
    return painted(verts, faces, cols, "cabin")


def mi8():
    """Mil Mi-8: big pod with clamshell doors, painted below the windows and along the boom, two turbines with round
    mouths over the cockpit, orange fuel drums on both sides, fixed wheels. The rotor is a separate sprite."""
    P = [(0, 0.7, 0.15), (0.1, 1.15, 0.05), (0.22, 1.36, 0.0), (0.72, 1.36, 0.0), (0.84, 1.24, -0.08), (0.93, 0.95, -0.22), (1.0, 0.45, -0.4)]
    heli_body(-4.0, 7.6, P, [(-0.08, CC), (0.05, "#30343a"), (1.0, WHITE)], screen=(0.76, 0.05, 0.8))
    heli_body(-11.2, -2.6, [(0, 0.3, 0.75), (0.4, 0.42, 0.65), (1.0, 0.85, 0.45)], [(0.1, CC), (1.0, WHITE)])
    body_of_revolution(-1.6, 5.4, [(0, 0.3), (0.2, 0.72), (0.75, 0.82), (1.0, 0.62)], 1.55, m_white(), sy=1.25, n=14, name="turbines")
    for y in (-0.5, 0.5):
        acyl("x", (y, 1.6), 5.0, 5.75, 0.42, mat("#c8cac6", 0.4, 0.4, tex="flat"), n=10)
        acyl("x", (y, 1.6), 5.7, 5.8, 0.3, dark("#0c0c0c"), n=8)
    for s in (1, -1):
        acyl("y", (0.4, 1.55), *sorted((s * 0.75, s * 1.2)), 0.32, dark("#2e2a26"), n=8)                  # exhausts
        for x in (-2.0, -0.9, 0.2, 1.3, 2.4):
            acyl("y", (x, 0.42), *sorted((s * 1.1, s * 1.35)), 0.26, dark(PANE), n=10)
        b = set(bpy.data.objects)
        body_of_revolution(-0.6, 3.6, [(0, 0.3), (0.12, 0.44), (0.9, 0.44), (1.0, 0.3)], -0.7, mat("#c8641e", 0.5), n=10, name="drum")
        moved(b, s * 1.75)
    acyl("z", (2.4, 0), 2.2, 2.75, 0.24, dark("#2a2a2a"), n=8)
    prism("y", [(-10.0, 0.9), (-11.4, 0.7), (-12.4, 2.9), (-11.3, 2.9)], -0.16, 0.16, m_cc(), "tailfin")
    acyl("y", (-11.9, 2.6), 0.2, 0.22, 1.7, _blur_mat(), n=16)
    for k in range(3):
        a = 0.4 + 2 * math.pi * k / 3
        kit.rod(-11.9, 0.24, 2.6, -11.9 + 1.7 * math.cos(a), 0.24, 2.6 + 1.7 * math.sin(a), 0.1, dark("#1a1a1a"))
    box(-9.6, -1.4, 0.75, -8.8, 1.4, 0.87, m_white())
    gear([(6.0, 0, 0.32), (-0.2, -2.0, 0.44), (-0.2, 2.0, 0.44)], -1.05, legs=0.7)


def mi38():
    """Mil Mi-38: longer and smoother, engines behind the rotor head, wheels in, painted back and boom over a white cabin."""
    P = [(0, 0.8, 0.2), (0.12, 1.2, 0.05), (0.26, 1.4, 0.0), (0.7, 1.4, 0.0), (0.84, 1.18, -0.12), (0.94, 0.78, -0.32), (1.0, 0.3, -0.5)]
    heli_body(-3.4, 9.0, P, [(0.52, WHITE), (1.0, CC)], screen=(0.76, 0.0, 0.7))
    heli_body(-12.4, -2.2, [(0, 0.3, 0.95), (0.4, 0.45, 0.75), (1.0, 0.95, 0.45)], [(0.0, WHITE), (1.0, CC)])
    body_of_revolution(-2.4, 5.0, [(0, 0.3), (0.25, 0.8), (0.7, 0.86), (0.92, 0.55), (1.0, 0.2)], 1.6, m_cc(), sy=1.35, n=14, name="hump")
    for s in (1, -1):
        sbox(3.4, 4.1, s, 0.5, 1.05, 1.4, 1.95, dark("#0c0c0c"))
        acyl("x", (s * 0.75, 1.7), -2.9, -1.6, 0.34, dark("#3a3630"), n=8)
        for x in (-1.2, 0.2, 1.6, 3.0, 4.4):
            sbox(x - 0.42, x + 0.42, s, 1.2, 1.4, 0.02, 0.62, dark(PANE))
    acyl("z", (2.4, 0), 2.3, 2.75, 0.24, dark("#2a2a2a"), n=8)
    prism("y", [(-10.8, 1.1), (-12.6, 0.9), (-13.8, 3.6), (-12.5, 3.6)], -0.17, 0.17, m_cc(), "tailfin")
    box(-13.7, -1.9, 3.5, -12.6, 1.9, 3.64, m_white())
    acyl("y", (-12.7, 2.5), 0.2, 0.22, 1.5, _blur_mat(), n=16)
    for k in range(4):
        a = 0.4 + math.pi * k / 2
        kit.rod(-12.7, 0.24, 2.5, -12.7 + 1.5 * math.cos(a), 0.24, 2.5 + 1.5 * math.sin(a), 0.1, dark("#1a1a1a"))


MAST_X, ROTOR_DOWN = 2.4, -2.6       # where both helicopters have their mast; the game lifts the rotor 5 px, too much for these cabins


def rotor(frame=0):
    """Main rotor: five blades (stopped) or a blur disc with blades at different angles."""
    R = 10.6
    acyl("z", (0, 0), ROTOR_DOWN - 0.15, ROTOR_DOWN + 0.15, 0.5, dark("#2a2a2a"), n=10)
    if frame:                    # the blur: see-through (32bpp), below the 8bpp cut-off so only blades remain
        acyl("z", (0, 0), ROTOR_DOWN - 0.02, ROTOR_DOWN + 0.02, R, _blur_mat(), n=28)
    for i in range(5):
        a = 2 * math.pi * i / 5 + 0.3 + frame * 0.42
        kit.rod(0, 0, ROTOR_DOWN, R * math.cos(a), R * math.sin(a), ROTOR_DOWN - 0.1, 0.25, dark("#1a1a1a"))


PLANES = {"li2": li2, "il14": il14, "an24": an24, "yak40": yak40, "tu134": tu134, "tu154": tu154,
          "il62": il62, "il86": il86, "tu144": tu144, "mi8": mi8, "mi38": mi38, "tu244": tu244,
          "il96": il96, "propfan": propfan, "il114": il114, "tu334": tu334, "widetwin": widetwin,
          "spaceplane": spaceplane, "an38": an38, "sst_small": sst_small}


def build(kind="tu154", frame=0, **kw):
    vparts._pane_n[0] = 0
    before = set(bpy.data.objects)
    if kind == "rotor":
        rotor(frame)
        return
    PLANES[kind]()
    # centre the whole aircraft on the origin (OpenGFX centres its aircraft sprites)
    objs = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    bpy.context.view_layer.update()
    lo = [1e9] * 3
    hi = [-1e9] * 3
    for o in objs:
        for v in o.data.vertices:
            w = o.matrix_world @ v.co
            for i in range(3):
                lo[i] = min(lo[i], w[i])
                hi[i] = max(hi[i], w[i])
    c = [(lo[i] + hi[i]) / 2 for i in range(3)]
    if kind in ("mi8", "mi38"):          # the game draws the one rotor sprite over the vehicle's centre in every direction: the mast must be there
        c[0] = MAST_X
    T = Matrix.Translation((-c[0], -c[1], -c[2]))
    for o in objs:
        o.matrix_world = T @ o.matrix_world
