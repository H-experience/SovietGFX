"""Soviet aircraft in Aeroflot colours. build(kind=...); helicopter rotors: build(kind="rotor", frame=0..3).

Built at real size, nose towards +X, centred on the origin (OpenTTD centres aircraft sprites on
their position); the job's scale shrinks each type to the size of the OpenGFX sprite it replaces.
Livery: white upper fuselage, grey belly, a company-colour cheat line along the windows and a
company-colour band on the fin with the red flag above it. OpenTTD draws the shadow itself.

A plane is a spec: fuselage (length, radius, nose), wing (span, chord, sweep, position), engines
(props / jets under the wing / jets at the tail), tail (conventional or T), gear.
"""
import math
import bpy
from mathutils import Matrix
import kit
from kit import box, mat
from models import vparts
from models.vparts import LAMP, TAIL, acyl, m_cc, m_glass, prism, sbox

WHITE = "#e8e8e2"
BELLY = "#9a9c98"
METAL = "#a4a6a0"        # wings a shade darker than the white fuselage, so the shape reads at 1x
RED = "#b01c16"
NACELLE = "#74766f"     # engines in natural metal / light grey (all-company-colour engines looked toyish)


def dark(c="#141414"):
    return mat(c, 0.8, tex="flat")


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


def fuselage(L, r, nose=0.12, tail=0.25, cz=0.0, glazed_nose=False, upturn=0.0, wide=1.0):
    """White fuselage with grey belly, the cheat line, window row and cockpit glazing.
    Returns the x of nose and tail."""
    x0, x1 = -L / 2, L / 2
    r *= 1.1                     # a little fatter than real: a 1x airliner is only a few pixels thick
    prof = [(0.0, r * 0.15), (tail * 0.4, r * 0.55), (tail, r * 0.95), (tail + 0.05, r)] + \
           [(1 - nose - 0.02, r), (1 - nose * 0.6, r * 0.85), (1 - nose * 0.25, r * 0.55), (1.0, r * 0.1)]
    body_of_revolution(x0, x1, prof, cz, mat(WHITE, 0.45, 0.1), sy=wide)
    # grey belly: a slightly larger lower half shell
    prof_b = [(t, rr * 1.01) for t, rr in prof]
    verts, faces = [], []
    n = 9
    for t, rr in prof_b:
        x = x0 + (x1 - x0) * t
        for j in range(n):
            a = math.pi + math.pi * j / (n - 1) * 1.0
            a = math.pi * (1 + j / (n - 1))
            verts.append((x, rr * wide * math.cos(a), cz + rr * math.sin(a) * 1.0 - 0.0))
    for i in range(len(prof_b) - 1):
        for j in range(n - 1):
            a, b = i * n + j, i * n + j + 1
            faces.append((a, b, b + n, a + n))
    ob = kit.mesh(verts, faces, mat(BELLY, 0.5, 0.2), "belly")
    # cheat line (company colour) with dark edges, windows on it
    xa, xb = x0 + L * tail * 0.9, x1 - L * nose * 0.35
    zc = cz + r * 0.18
    for s in (1, -1):
        y = r * wide * 0.985
        sbox(xa, xb, s, y, y + 0.03, zc - r * 0.36, zc + r * 0.36, dark("#121212"))
        sbox(xa, xb, s, y + 0.005, y + 0.05, zc - r * 0.32, zc + r * 0.32, m_cc())
        nw = int((x1 - L * nose - 0.5 - (xa + 0.5)) / 0.9)
        for i in range(max(0, nw)):
            x = xa + 0.6 + i * 0.9
            sbox(x - 0.2, x + 0.2, s, y + 0.04, y + 0.07, zc - r * 0.07, zc + r * 0.1, m_glass())
    # cockpit windscreen
    xc = x1 - L * nose * 0.6
    for s in (1, -1):
        sbox(xc - 0.5, xc + 0.35, s, r * 0.55, r * 0.85, cz + r * 0.35, cz + r * 0.62, m_glass())
    box(xc + 0.1, -r * 0.5, cz + r * 0.45, xc + 0.45, r * 0.5, cz + r * 0.7, m_glass())
    if glazed_nose:          # the navigator's glass nose of Tu-134 / Il-14 era designs
        body_of_revolution(x1 - L * nose * 0.3, x1 + 0.1, [(0, r * 0.45), (0.6, r * 0.3), (1.0, r * 0.05)],
                           cz - r * 0.15, m_glass(), n=10, name="nose")
    return x0, x1


def wing(xr, span, chord, sweep, z, thick=0.35, taper=0.45, dihedral=4.0, col=METAL, tip_cc=False):
    """Wing from the root leading edge at x = xr (both sides), swept back by sweep degrees."""
    m = mat(col, 0.4, 0.4, tex="metal")
    half = span / 2
    for s in (1, -1):
        dz = math.tan(math.radians(dihedral)) * half
        xt = xr - math.tan(math.radians(sweep)) * half
        ct = chord * taper
        root = [(xr, 0.0), (xr - chord, 0.0)]
        tip = [(xt - ct, s * half), (xt, s * half)]
        v = []
        for (x, y), zz in zip(root + tip, (z, z, z + dz, z + dz)):
            v.append((x, y, zz))
        v += [(x, y, zz + (thick if i < 2 else thick * 0.5)) for i, (x, y, zz) in enumerate(v)]
        f = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 3, 7, 4), (1, 0, 4, 5), (2, 1, 5, 6), (3, 2, 6, 7)]
        if s < 0:
            f = [tuple(reversed(q)) for q in f]
        kit.mesh(v, f, m, "wing")
        # navigation lights at the tips
        acyl("z", (xt - ct * 0.5, s * (half + 0.05)), z + dz, z + dz + thick * 0.6, 0.12,
             mat("#20b020" if s > 0 else "#c01818", 0.3, emit=1.5, tex="flat"), n=6)


def tailplane(x, span, chord, sweep, z, col=METAL):
    wing(x, span, chord, sweep, z, thick=0.2, taper=0.5, dihedral=0.0, col=col)


def fin(x, h, chord, sweep, z, t=None, flag=True):
    """Vertical fin with the company-colour band and the red flag near the top. Thicker than the
    real thing (about a tenth of its chord) so a T-tail stays joined to its fin at 1x."""
    t = t or max(0.55, chord * 0.12)
    xt = x - math.tan(math.radians(sweep)) * h
    pts = [(x, z), (x - chord, z), (xt - chord * 0.55, z + h), (xt, z + h)]
    prism("y", pts, -t / 2, t / 2, m_cc(), "fin")
    # a white band low down and the red flag near the top: thin overlays on both sides
    for zz0, zz1, m in ((0.08, 0.2, mat(WHITE, 0.45, 0.1)), (0.66, 0.84, mat(RED, 0.5))):
        za, zb = z + h * zz0, z + h * zz1
        xa0, xa1 = x - math.tan(math.radians(sweep)) * (za - z), x - math.tan(math.radians(sweep)) * (zb - z)
        ch_a = chord - (chord * 0.45) * (za - z) / h
        ch_b = chord - (chord * 0.45) * (zb - z) / h
        p2 = [(xa0, za), (xa0 - ch_a, za), (xa1 - ch_b, zb), (xa1, zb)]
        if m is not None and zz0 > 0.6:            # the flag is a short rectangle, not a full band
            p2 = [(xa0 - ch_a * 0.2, za), (xa0 - ch_a * 0.7, za), (xa1 - ch_b * 0.7, zb), (xa1 - ch_b * 0.2, zb)]
        prism("y", p2, -t / 2 - 0.03, t / 2 + 0.03, m, "finband")
    return xt, z + h


def jet(x, y, z, L, r, col=METAL, pylon=None, intake_dark=True):
    """Jet engine nacelle (intake towards +X)."""
    body_of_revolution(x - L / 2, x + L / 2, [(0, r * 0.75), (0.15, r), (0.85, r), (1.0, r * 0.95)], z,
                       mat(NACELLE, 0.4, 0.3, tex="metal"), n=12, name="nacelle")
    acyl("x", (y, z), x + L / 2 - 0.5, x + L / 2 - 0.01, r * 1.01, mat(col, 0.35, 0.5, tex="metal"), n=12)
    acyl("x", (y, z), x + L / 2 - 0.02, x + L / 2 + 0.02, r * 0.82, dark("#0c0c0c"), n=12)
    if pylon:            # a swept pylon from the top of the nacelle back up into the wing
        prism("y", [(x - L * 0.45, z + r * 0.6), (x + L * 0.05, z + r * 0.6), (x - L * 0.15, pylon),
                    (x - L * 0.55, pylon)], y - 0.1, y + 0.1, mat(col, 0.4, 0.4), "pylon")
    # body_of_revolution builds around y = 0: move it
    return None


def jet_at(x, y, z, L, r, stub=False, **kw):
    """Engine at side offset y. stub: a short horizontal pylon from the fuselage centre line out
    to the nacelle (rear-mounted engines on the Tu-134, Tu-154, Il-62, Yak-40), so the pod stands
    clear of the fuselage in the top-down views."""
    before = set(bpy.data.objects)
    jet(x, 0, z, L, r, **kw)
    for o in bpy.data.objects:
        if o not in before and o.type == "MESH":
            o.matrix_world = Matrix.Translation((0, y, 0)) @ o.matrix_world
    if stub:
        y0, y1 = sorted((0.0, y))
        box(x - L * 0.35, y0, z - r * 0.22, x + L * 0.15, y1, z + r * 0.22, mat(METAL, 0.4, 0.4))


def prop_engine(x, y, z, L, r, blades=4, prop_r=1.7, col=METAL, radial=False):
    """Engine nacelle with a propeller disc (a faint blur plus blades)."""
    before = set(bpy.data.objects)
    body_of_revolution(x - L * 0.7, x + L * 0.3, [(0, r * 0.4), (0.3, r * 0.9), (0.8, r), (1.0, r * 0.75)], z,
                       mat(col if not radial else "#3a3a38", 0.4, 0.4), n=12, name="nacelle")
    acyl("x", (0, z), x + L * 0.3, x + L * 0.3 + 0.35, 0.22, dark("#202020"), n=8)          # spinner
    acyl("x", (0, z), x + L * 0.3 + 0.15, x + L * 0.3 + 0.18, prop_r, mat("#606060", 0.5, tex="flat"), n=16)
    for i in range(blades):
        a = 2 * math.pi * i / blades + 0.3
        kit.rod(x + L * 0.3 + 0.16, 0, z, x + L * 0.3 + 0.16, prop_r * math.cos(a), z + prop_r * math.sin(a), 0.08,
                dark("#1a1a1a"))
    for o in bpy.data.objects:
        if o not in before and o.type == "MESH":
            o.matrix_world = Matrix.Translation((0, y, 0)) @ o.matrix_world


def gear(xs, z, legs=0.8, track=2.5, r=0.4):
    """Landing gear legs with wheels (aircraft fly with it down at this size; it reads as a plane)."""
    for x, y, rr in xs:
        acyl("z", (x, y), z - legs, z, 0.08, dark("#3a3a38"), n=6)
        acyl("y", (x, z - legs), y - 0.2, y + 0.2, rr, dark("#161616"), n=10)


# ---------------------------------------------------------------- types

def li2():
    """Lisunov Li-2 (licence DC-3): rounded fuselage, low straight wing with two radials,
    tail-dragger. Bare metal with the cheat line."""
    L, r = 19.6, 1.25
    fuselage(L, r, nose=0.1, tail=0.32)
    wing(3.6, 29.0, 4.2, 6.0, -0.9, thick=0.5, taper=0.4, dihedral=5)
    for y in (-2.9, 2.9):
        prop_engine(3.3, y, -0.45, 2.5, 0.75, blades=3, prop_r=1.6, radial=True)
    tailplane(-7.2, 8.5, 2.2, 8.0, 0.1)
    fin(-7.6, 3.4, 2.5, 30.0, 0.3)
    gear([(2.6, -2.9, 0.55), (2.6, 2.9, 0.55), (-8.6, 0, 0.2)], -1.0, legs=0.9)


def il14():
    L, r = 22.3, 1.4
    fuselage(L, r, nose=0.1, tail=0.3)
    wing(3.8, 31.7, 4.3, 5.0, -1.0, thick=0.5, taper=0.45, dihedral=4)
    for y in (-3.2, 3.2):
        prop_engine(4.0, y, -0.55, 3.2, 0.8, blades=4, prop_r=1.9, radial=True)
    tailplane(-8.0, 10.0, 2.4, 8.0, 0.0)
    fin(-8.6, 4.0, 3.0, 35.0, 0.3)
    gear([(4.5, -3.2, 0.55), (4.5, 3.2, 0.55), (8.5, 0, 0.4)], -1.1, legs=1.1)


def an24():
    """An-24: high straight wing on top of the fuselage, two turboprops with long nacelles, tall
    swept fin with a ventral fin."""
    L, r = 23.5, 1.45
    fuselage(L, r, nose=0.1, tail=0.3, glazed_nose=True)
    wing(2.8, 29.2, 3.6, 3.0, r * 0.75, thick=0.45, taper=0.42, dihedral=-1.0)
    for y in (-3.8, 3.8):
        prop_engine(3.6, y, r * 0.55, 5.0, 0.75, blades=4, prop_r=1.95)
    tailplane(-8.6, 9.1, 2.4, 10.0, 0.6)
    fin(-8.2, 4.3, 3.8, 40.0, r * 0.6)
    gear([(1.8, -3.8, 0.45), (1.8, 3.8, 0.45), (9.0, 0, 0.35)], -1.2, legs=0.6)


def yak40():
    """Yak-40: short fat fuselage, straight wing, three jets at the tail, T-tail."""
    L, r = 20.4, 1.3
    fuselage(L, r, nose=0.1, tail=0.3)
    wing(2.3, 25.0, 3.6, 2.0, -0.85, thick=0.45, taper=0.45, dihedral=4)
    for y in (-1.65, 1.65):
        jet_at(-5.5, y * 1.15, 0.5, 3.6, 0.62, stub=True)
    jet(-6.5, 0, r + 0.2, 3.0, 0.5)
    xt, zt = fin(-7.0, 4.3, 3.6, 45.0, r * 0.9)
    tailplane(xt + 0.2, 7.5, 1.8, 20.0, zt - 0.2)
    gear([(1.2, -2.2, 0.45), (1.2, 2.2, 0.45), (7.5, 0, 0.35)], -1.0, legs=0.6)


def tu134():
    """Tu-134: slim swept-wing jet with two engines at the tail, T-tail and glazed nose."""
    L, r = 37.0, 1.45
    fuselage(L, r, nose=0.08, tail=0.25, glazed_nose=True)
    wing(3.5, 29.0, 5.5, 35.0, -0.95, thick=0.5, taper=0.35, dihedral=-1.5)
    for y in (-2.55, 2.55):
        jet_at(-10.5, y, 0.75, 5.8, 0.85, stub=True)
    xt, zt = fin(-13.0, 5.5, 5.0, 45.0, r * 0.9)
    tailplane(xt + 0.2, 11.0, 2.3, 38.0, zt - 0.25)
    # main gear pods trailing the wing
    for y in (-4.6, 4.6):
        box(-3.5, y - 0.4, -1.3, 0.5, y + 0.4, -0.7, mat(METAL, 0.4, 0.4))
    gear([(-1.0, -4.6, 0.5), (-1.0, 4.6, 0.5), (14.0, 0, 0.4)], -1.2, legs=0.7)


def tu154():
    """Tu-154: three jets at the tail (the middle one breathing through an S-duct in the fin
    root), swept wing with the gear pods, T-tail."""
    L, r = 48.0, 1.9
    fuselage(L, r, nose=0.07, tail=0.24)
    wing(4.5, 37.5, 7.0, 35.0, -1.3, thick=0.6, taper=0.3, dihedral=0)
    for y in (-2.6, 2.6):
        jet_at(-17.5, y * 1.25, 0.8, 6.8, 0.95, stub=True)
    jet(-17.0, 0, r + 0.35, 7.0, 0.8)
    xt, zt = fin(-15.8, 6.5, 6.0, 45.0, r + 0.6)
    tailplane(xt + 0.3, 13.4, 3.0, 40.0, zt - 0.3)
    for y in (-5.8, 5.8):
        box(-6.0, y - 0.5, -1.6, 0.0, y + 0.5, -0.9, mat(METAL, 0.4, 0.4))
    gear([(-2.5, -5.8, 0.55), (-2.5, 5.8, 0.55), (19.0, 0, 0.45)], -1.6, legs=0.8)


def il62():
    """Il-62: long slim fuselage, four jets paired at the tail, T-tail, wing far back."""
    L, r = 53.0, 1.9
    fuselage(L, r, nose=0.07, tail=0.24)
    wing(1.0, 43.0, 7.5, 35.0, -1.2, thick=0.6, taper=0.3, dihedral=1)
    for y in (-2.4, 2.4):
        jet_at(-17.0, y * 1.22, 1.0, 6.8, 0.85, stub=True)
        jet_at(-17.0, y * 1.98, 1.0, 6.8, 0.85)
    xt, zt = fin(-18.0, 7.0, 6.5, 40.0, r * 0.9)
    tailplane(xt + 0.3, 12.0, 3.0, 40.0, zt - 0.3)
    gear([(-6.0, -3.3, 0.55), (-6.0, 3.3, 0.55), (21.0, 0, 0.45)], -1.6, legs=0.8)


def il86():
    """Il-86: the first Soviet widebody: fat fuselage, four jets under the wing on pylons,
    conventional tail."""
    L, r = 59.5, 3.05
    fuselage(L, r, nose=0.07, tail=0.25)
    wing(4.5, 48.0, 10.0, 35.0, -1.8, thick=0.8, taper=0.3, dihedral=5)
    for y in (-8.0, 8.0, -15.0, 15.0):
        # on pylons under the wing, intakes ahead of the leading edge, exhausts under it
        le = 4.5 - math.tan(math.radians(35.0)) * abs(y)
        zw = -1.8 + math.tan(math.radians(5.0)) * abs(y)
        jet_at(le + 1.4, y, zw - 1.15, 6.0, 1.15, pylon=zw + 0.2)
    tailplane(-24.0, 20.5, 5.0, 40.0, 0.6)
    fin(-21.5, 9.0, 8.0, 45.0, r * 0.8)
    gear([(-3.0, -4.5, 0.6), (-3.0, 4.5, 0.6), (-3.0, 0, 0.6), (23.0, 0, 0.5)], -2.8, legs=0.7)


def il96():
    """Il-96-300 (1988): the last Soviet widebody: long fuselage, a big swept wing with tall
    winglets, four high-bypass engines on pylons under the wing, conventional tail."""
    L, r = 55.3, 3.0
    fuselage(L, r, nose=0.07, tail=0.25)
    span, sweep, xr = 57.7, 30.0, 4.0
    wing(xr, span, 10.5, sweep, -1.7, thick=0.8, taper=0.28, dihedral=5)
    for sgn in (1, -1):                                       # winglets
        half = span / 2
        xt = xr - math.tan(math.radians(sweep)) * half
        zt = -1.7 + math.tan(math.radians(5.0)) * half
        pts = [(xt, zt), (xt - 2.9, zt), (xt - 3.6, zt + 3.0), (xt - 2.4, zt + 3.0)]
        prism("y", pts, sgn * half - 0.1, sgn * half + 0.1, m_cc(), "winglet")
    for y in (-7.5, 7.5, -14.5, 14.5):
        le = xr - math.tan(math.radians(sweep)) * abs(y)
        zw = -1.7 + math.tan(math.radians(5.0)) * abs(y)
        jet_at(le + 1.6, y, zw - 1.25, 6.2, 1.25, pylon=zw + 0.2)
    tailplane(-22.5, 20.0, 5.0, 38.0, 0.7)
    fin(-20.5, 9.0, 8.0, 45.0, r * 0.8)
    gear([(-3.0, -4.5, 0.6), (-3.0, 4.5, 0.6), (-3.0, 0, 0.6), (22.0, 0, 0.5)], -2.8, legs=0.7)


def tu144():
    """Tu-144: slender fuselage on a big ogival delta wing, four engines in two boxes under the
    wing, drooped nose and canards."""
    L, r = 65.5, 1.65
    fuselage(L, r, nose=0.12, tail=0.12, upturn=0.0)
    m = mat(METAL, 0.4, 0.4, tex="metal")
    for s in (1, -1):
        pts = [(16.0, 0.0), (-30.0, 0.0), (-31.5, s * 14.4), (-24.0, s * 14.4), (-4.0, s * 5.0)]
        v = [(x, y, -0.9) for x, y in pts] + [(x, y, -0.5 if abs(y) < 1 else -0.75) for x, y in pts]
        n = len(pts)
        f = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        if s < 0:
            f = [tuple(reversed(q)) for q in f]
        kit.mesh(v, f, m, "delta")
    for y in (-3.2, 3.2):
        box(-29.0, y - 1.9, -2.3, -12.0, y + 1.9, -0.9, mat(METAL, 0.4, 0.4))
        for yy in (y - 0.95, y + 0.95):
            acyl("x", (yy, -1.6), -12.0, -11.9, 0.75, dark("#0c0c0c"), n=10)
    fin(-22.0, 6.5, 12.0, 45.0, r * 0.8)
    for s in (1, -1):                                  # retractable canards
        sbox(22.0, 24.0, s, r, r + 3.0, 0.8, 0.95, m)
    gear([(-15.0, -5.5, 0.7), (-15.0, 5.5, 0.7), (16.0, 0, 0.5)], -2.3, legs=1.4)


def mi8():
    """Mi-8 helicopter body (the rotor is a separate sprite): a big pod fuselage (cabin about 60 %
    of the fuselage), the engine hump with twin intakes, a tapering tail boom with the tail rotor,
    fixed tricycle gear, side fuel tanks, clamshell doors at the back."""
    from models.trucks import ecyl_x
    wm = mat(WHITE, 0.45, 0.1)
    body_of_revolution(-3.6, 7.6, [(0, 1.0), (0.12, 1.3), (0.7, 1.32), (0.86, 1.15), (0.95, 0.85), (1.0, 0.4)], 0.0,
                       wm, sy=1.0, name="cabin")
    body_of_revolution(-3.6, 6.4, [(0, 1.05), (0.12, 1.34), (0.75, 1.36), (1.0, 1.0)], -0.25,
                       m_cc(), sy=0.98, n=16, name="lower")                       # company-colour lower half
    body_of_revolution(-0.6, 5.6, [(0, 0.3), (0.15, 0.75), (0.8, 0.8), (1.0, 0.55)], 1.25,
                       mat(METAL, 0.4, 0.3), sy=1.15, n=14, name="hump")          # engine hump
    for y in (-0.45, 0.45):
        acyl("x", (y, 1.35), 5.4, 5.75, 0.33, dark("#0c0c0c"), n=8)               # intakes
    for s_ in (1, -1):
        acyl("y", (0.2, 1.25), s_ * 0.85 - 0.12, s_ * 0.85 + 0.12, 0.28, dark("#1a1a1a"), n=8)   # exhausts
    acyl("z", (2.4, 0), 1.9, 2.4, 0.22, dark("#2a2a2a"), n=8)                    # rotor mast
    body_of_revolution(-10.8, -3.3, [(0, 0.28), (0.25, 0.36), (1.0, 0.8)], 0.55, wm, n=12, name="boom")
    prism("y", [(-9.9, 0.7), (-11.0, 0.7), (-11.6, 2.5), (-10.8, 2.5)], -0.12, 0.12, wm, "tailfin")
    acyl("y", (-11.0, 2.0), 0.15, 0.2, 1.5, mat("#606060", 0.5, tex="flat"), n=12)   # tail rotor disc
    box(-9.6, -1.2, 0.5, -8.9, 1.2, 0.6, wm)                                        # stabiliser
    for s in (1, -1):
        sbox(-3.2, 6.6, s, 1.3, 1.36, 0.0, 0.2, dark("#121212"))
        for x in (-2.4, -1.3, -0.2, 0.9, 2.0):
            acyl("y", (x, 0.6), s * 1.28 - 0.03, s * 1.28 + 0.05, 0.24, m_glass(), n=10)   # round windows
        if s < 0:
            sbox(3.4, 4.6, s, 1.28, 1.34, -0.9, 0.95, dark("#2a2a2a"))                # sliding door
        ecyl_x(s * 1.6, -0.75, 0.0, 3.6, 0.45, 0.5, mat(BELLY, 0.5, 0.2), n=10)    # side tanks
    for s in (1, -1):                                                                # cockpit glazing
        sbox(6.2, 7.3, s, 0.6, 1.05, 0.25, 0.95, m_glass())
    box(7.2, -0.6, 0.0, 7.5, 0.6, 0.8, m_glass())
    box(-3.7, -0.9, -0.9, -3.55, 0.9, 0.7, dark("#3a3a38"))                          # clamshell doors seam
    box(-11.4, -0.05, 1.9, -11.1, 0.05, 2.5, mat(RED, 0.5))
    gear([(6.2, 0, 0.3), (0.3, -1.9, 0.42), (0.3, 1.9, 0.42)], -1.25, legs=0.45)


def mi38():
    """A late-Soviet "Mi-38" style helicopter: longer, smoother cabin, engines faired in, a
    T-shaped stabiliser and retractable gear."""
    body_of_revolution(-2.0, 8.5, [(0, 1.0), (0.2, 1.35), (0.75, 1.35), (0.92, 1.0), (1.0, 0.35)], 0.0,
                       mat(WHITE, 0.45, 0.1), name="cabin")
    box(-2.0, -1.25, -1.25, 6.0, 1.25, 0.0, m_cc())
    body_of_revolution(0.0, 6.0, [(0, 0.4), (0.2, 0.9), (0.8, 0.9), (1.0, 0.5)], 1.4, mat(WHITE, 0.45, 0.1), n=12,
                       name="hump")
    acyl("z", (3.0, 0), 2.2, 2.6, 0.2, dark("#2a2a2a"), n=8)
    body_of_revolution(-12.0, -2.0, [(0, 0.25), (0.2, 0.4), (1.0, 0.95)], 0.6, mat(WHITE, 0.45, 0.1), n=10, name="boom")
    prism("y", [(-11.0, 0.7), (-12.3, 0.7), (-12.8, 2.7), (-11.9, 2.7)], -0.12, 0.12, mat(WHITE, 0.45, 0.1), "tailfin")
    box(-12.6, -1.6, 2.6, -11.8, 1.6, 2.75, mat(WHITE, 0.45, 0.1))
    acyl("y", (-12.1, 2.1), 0.15, 0.2, 1.4, mat("#606060", 0.5, tex="flat"), n=12)
    for s in (1, -1):
        sbox(-2.0, 7.5, s, 1.33, 1.38, -0.1, 0.2, dark("#121212"))
        sbox(-2.0, 7.5, s, 1.36, 1.41, -0.05, 0.15, m_cc())
        for x in (-1.0, 0.4, 1.8, 3.2, 4.6):
            sbox(x - 0.35, x + 0.35, s, 1.33, 1.4, 0.35, 0.85, m_glass())
    box(7.0, -1.0, 0.25, 7.8, 1.0, 1.0, m_glass())
    box(-12.7, -0.05, 2.0, -12.4, 0.05, 2.6, mat(RED, 0.5))


def _blur_mat():
    import bpy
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


def rotor(frame=0):
    """Main rotor: five blades (stopped) or a blur disc with blades at different angles."""
    R = 10.6
    hub = acyl("z", (0, 0), -0.15, 0.15, 0.5, dark("#2a2a2a"), n=10)
    if frame:                    # the blur: see-through (32bpp), below the 8bpp cut-off so only blades remain
        acyl("z", (0, 0), -0.02, 0.02, R, _blur_mat(), n=28)
    for i in range(5):
        a = 2 * math.pi * i / 5 + 0.3 + frame * 0.42
        kit.rod(0, 0, 0.0, R * math.cos(a), R * math.sin(a), -0.1, 0.25, dark("#1a1a1a"))


# ---------------------------------------------------------------- futurism

def tu244():
    """'Tu-244': a second-generation Soviet SST: longer, thinner delta, engines in a single box."""
    L, r = 88.0, 1.9
    fuselage(L, r, nose=0.12, tail=0.1)
    m = mat(METAL, 0.4, 0.4, tex="metal")
    for s in (1, -1):
        pts = [(22.0, 0.0), (-42.0, 0.0), (-44.0, s * 22.5), (-34.0, s * 22.5), (-6.0, s * 6.0)]
        v = [(x, y, -1.0) for x, y in pts] + [(x, y, -0.6) for x, y in pts]
        n = len(pts)
        f = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        if s < 0:
            f = [tuple(reversed(q)) for q in f]
        kit.mesh(v, f, m, "delta")
        box(-41.0, s * 4.0 - 1.6, -2.6, -20.0, s * 4.0 + 1.6, -1.0, mat(METAL, 0.4, 0.4))
        acyl("x", (s * 4.0, -1.8), -20.0, -19.9, 0.7, dark("#0c0c0c"), n=10)
    fin(-30.0, 9.0, 14.0, 50.0, r * 0.8)


def flying_wing():
    """'Tu-404': a 1990s blended-wing giant for 400 passengers: a fat lifting centre body melting
    into swept wings, six engines over the back, twin fins."""
    m = mat(WHITE, 0.45, 0.1)
    for s in (1, -1):
        pts = [(18.0, 0.0), (-16.0, 0.0), (-18.0, s * 9.0), (-14.0, s * 34.0), (-10.0, s * 34.0), (6.0, s * 9.0)]
        v = [(x, y, -1.0 - (0 if abs(y) > 9.5 else 1.2)) for x, y in pts] + \
            [(x, y, 1.4 - (0 if abs(y) < 9.5 else 2.0)) for x, y in pts]
        n = len(pts)
        f = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        if s < 0:
            f = [tuple(reversed(q)) for q in f]
        kit.mesh(v, f, m, "bwb")
        sbox(-15.0, 14.0, s, 8.9, 9.05, -0.6, -0.1, m_cc())
        for k in range(3):
            jet_at(-12.0, s * (2.0 + k * 2.6), 2.2, 6.0, 1.0)
        prism("y", [(-13.0, 1.2), (-19.0, 1.2), (-21.0, 7.5), (-17.0, 7.5)],
              s * 9.0 - 0.15 * s if s > 0 else s * 9.0 - 0.15, s * 9.0 + 0.15 if s > 0 else s * 9.0 + 0.15,
              mat(WHITE, 0.45, 0.1), "fin")
        prism("y", [(-15.5, 4.0), (-18.5, 4.0), (-19.7, 6.0), (-17.0, 6.0)], s * 9.0 - 0.2, s * 9.0 + 0.2, m_cc(), "fband")
    box(14.0, -2.0, 1.0, 17.0, 2.0, 1.6, m_glass())


def propfan():
    """'An-180' propfan airliner (a real 1980s Antonov project): T-tail, two contra-rotating
    propfans on the rear fuselage."""
    L, r = 32.0, 1.7
    fuselage(L, r, nose=0.08, tail=0.25)
    wing(3.0, 30.0, 4.5, 18.0, -1.0, thick=0.5, taper=0.4, dihedral=3)
    for y in (-3.0, 3.0):
        prop_engine(-8.5, y, 0.8, 4.5, 0.9, blades=8, prop_r=2.2)
        prop_engine(-9.4, y, 0.8, 0.1, 0.9, blades=8, prop_r=2.2)
    xt, zt = fin(-11.0, 5.0, 4.5, 40.0, r * 0.9)
    tailplane(xt + 0.2, 11.0, 2.3, 30.0, zt - 0.25)


def il114():
    """Il-114 (1990): twin turboprop on a low straight wing, six-bladed props."""
    L, r = 26.9, 1.45
    fuselage(L, r, nose=0.09, tail=0.28)
    wing(3.0, 30.0, 3.8, 3.0, -0.9, thick=0.45, taper=0.42, dihedral=4)
    for y in (-3.6, 3.6):
        prop_engine(4.2, y, -0.4, 4.2, 0.8, blades=6, prop_r=1.8)
    tailplane(-10.0, 11.0, 2.4, 10.0, 0.3)
    fin(-9.8, 4.6, 3.8, 35.0, r * 0.7)


def tu334():
    """Tu-334 regional jet: short fat fuselage, two engines at the tail, T-tail."""
    L, r = 31.3, 1.8
    fuselage(L, r, nose=0.09, tail=0.26)
    wing(3.0, 29.8, 5.2, 24.0, -1.1, thick=0.5, taper=0.35, dihedral=3)
    for y in (-2.5, 2.5):
        jet_at(-9.0, y * 1.15, 0.9, 5.2, 0.9, stub=True)
    xt, zt = fin(-10.5, 5.2, 4.8, 45.0, r * 0.9)
    tailplane(xt + 0.2, 12.0, 2.3, 35.0, zt - 0.25)


def widetwin():
    """'Tu-304': a long widebody twin of the future, two huge engines under the wing."""
    L, r = 63.0, 2.9
    fuselage(L, r, nose=0.07, tail=0.24)
    wing(4.0, 60.0, 9.5, 32.0, -1.6, thick=0.8, taper=0.28, dihedral=5)
    for y in (-9.5, 9.5):
        le = 4.0 - math.tan(math.radians(32.0)) * abs(y)
        zw = -1.6 + math.tan(math.radians(5.0)) * abs(y)
        jet_at(le + 1.8, y, zw - 1.6, 7.5, 1.6, pylon=zw + 0.2)
    tailplane(-25.0, 22.0, 5.0, 38.0, 0.8)
    fin(-22.0, 9.5, 8.5, 45.0, r * 0.8)


def spaceplane():
    """'Tu-2000': hypersonic aerospace plane: a black-bellied wedge body with small delta wings
    and a scramjet box underneath."""
    m = mat(WHITE, 0.4, 0.2)
    pts_side = [(30.0, 0.0), (10.0, 1.6), (-28.0, 2.0), (-30.0, 0.0), (-28.0, -1.4), (10.0, -1.2)]
    prism("y", pts_side, -3.0, 3.0, m, "body")
    for s in (1, -1):
        pts = [(5.0, s * 3.0), (-28.0, s * 3.0), (-30.0, s * 11.0), (-22.0, s * 11.0)]
        v = [(x, y, -0.8) for x, y in pts] + [(x, y, -0.4) for x, y in pts]
        n = 4
        f = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        if s < 0:
            f = [tuple(reversed(q)) for q in f]
        kit.mesh(v, f, mat(METAL, 0.4, 0.4), "wing")
        sbox(-26.0, 20.0, s, 3.0, 3.08, -0.1, 1.2, m_cc())   # thick enough to stay company colour at 1x
        prism("y", [(-22.0, 1.8), (-29.0, 1.8), (-31.0, 7.0), (-26.5, 7.0)], s * 2.6 - 0.12, s * 2.6 + 0.12, m, "fin")
    box(-26.0, -2.5, -3.0, 4.0, 2.5, -1.3, dark("#1e1e1e"))
    box(16.0, -1.2, 1.2, 21.0, 1.2, 1.5, m_glass())


def an38():
    """Small high-wing twin turboprop commuter ('An-38' style) with a twin-boom-less square body."""
    L, r = 15.7, 1.2
    fuselage(L, r, nose=0.1, tail=0.3)
    wing(1.8, 22.0, 2.0, 0.0, r * 0.8, thick=0.35, taper=0.8, dihedral=0)
    for y in (-2.7, 2.7):
        prop_engine(2.6, y, r * 0.55, 3.2, 0.6, blades=5, prop_r=1.4)
    for s in (1, -1):                                       # wing struts
        kit.rod(0.5, s * 1.1, -0.6, 0.6, s * 4.5, r * 0.8, 0.06, mat(METAL, 0.4, 0.4))
    tailplane(-6.0, 7.0, 1.6, 0.0, 0.5)
    for y in (-1.8, 1.8):
        prism("y", [(-5.6, 0.5), (-7.0, 0.5), (-7.2, 2.4), (-6.1, 2.4)], y - 0.08, y + 0.08, mat(WHITE, 0.45, 0.1), "fin")
    gear([(0.0, -1.6, 0.35), (0.0, 1.6, 0.35), (5.5, 0, 0.3)], -1.0, legs=0.5)


def sst_small():
    """'Tu-444' supersonic business jet: needle fuselage, small delta, two engines over the tail."""
    L, r = 36.0, 1.15
    fuselage(L, r, nose=0.15, tail=0.12)
    m = mat(METAL, 0.4, 0.4, tex="metal")
    for s in (1, -1):
        pts = [(5.0, 0.0), (-15.0, 0.0), (-16.5, s * 8.5), (-11.0, s * 8.5), (-2.0, s * 2.5)]
        v = [(x, y, -0.6) for x, y in pts] + [(x, y, -0.35) for x, y in pts]
        n = len(pts)
        f = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        if s < 0:
            f = [tuple(reversed(q)) for q in f]
        kit.mesh(v, f, m, "delta")
        jet_at(-12.5, s * 1.4, 1.0, 6.0, 0.7)
    fin(-12.0, 4.0, 6.0, 55.0, r * 0.8)


PLANES = {"li2": li2, "il14": il14, "an24": an24, "yak40": yak40, "tu134": tu134, "tu154": tu154,
          "il62": il62, "il86": il86, "tu144": tu144, "mi8": mi8, "mi38": mi38, "tu244": tu244,
          "bwb": flying_wing, "il96": il96, "propfan": propfan, "il114": il114, "tu334": tu334, "widetwin": widetwin,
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
    T = Matrix.Translation((-c[0], -c[1], -c[2]))
    for o in objs:
        o.matrix_world = T @ o.matrix_world
