"""Detail kit for industries, objects, airports and docks: real equipment instead of bare primitives.

Owner rule (1.2): no "geometry without detail or clues what it is". Every part must say what it is:
fans have volutes, inlet bells, motors and flanges; ducts have stiffener ribs and flanges; bunkers have
hoppers, chutes, columns with bracing, ladders and railings; roof plant has louvres, fan guards and
service doors; glazing is uniform industrial glass (no random beige/blue house panes).

Coordinates: metres in tile space, only the +X face (lower left) and +Y face (lower right) and the tops
are visible, so faces "x" / "y" mean the x = x1 / y = y1 planes.
"""
import math
from kit import box, cyl, cone, mat, rod, limb, mesh

# ---------------------------------------------------------------- materials

PAINT_GREY = "#7a7e7a"       # machinery grey-green, faded
PAINT_GREEN = "#5e6e5a"      # Soviet machine green
STEEL_DK = "#3a3a38"
STEEL_MD = "#5e5e5a"
RAIL_Y = "#c8a030"           # safety-yellow handrails
CONC_PL = "#8c8a84"


def m_glass(tone=0):
    """Industrial glazing: one dirty blue-grey glass for the whole band (no per-pane house colours)."""
    return mat(("#3e4452", "#454a52", "#3a3e48")[tone % 3], rough=0.12, metal=0.35, tex="flat")


def m_paint(c=PAINT_GREY):
    return mat(c, rough=0.6, metal=0.3, tex="metal")


def m_dark():
    return mat(STEEL_DK, rough=0.6, metal=0.5, tex="metal")


def m_frame():
    return mat(STEEL_MD, rough=0.55, metal=0.5, tex="metal")


def m_rail():
    return mat(RAIL_Y, rough=0.5, tex="flat")


# ---------------------------------------------------------------- small parts

def flange_x(x, y, z, r, m, t=0.08):
    """A flange ring round a pipe running along x, at x."""
    limb((x - t, y, z), (x + t, y, z), r, r, m, n=14, smooth=False)


def flange_y(x, y, z, r, m, t=0.08):
    limb((x, y - t, z), (x, y + t, z), r, r, m, n=14, smooth=False)


def flange_z(x, y, z, r, m, t=0.08):
    cyl(x, y, z - t, z + t, r, m, n=14)


def hbeam(x0, y0, z0, x1, y1, z1, m, axis="z"):
    """An H-section steel column (axis z) or girder (x / y): web plus two flanges, so it reads as steel."""
    if axis == "z":
        w = min(x1 - x0, y1 - y0)
        if x1 - x0 >= y1 - y0:
            box(x0, y0, z0, x1, y0 + w * 0.22, z1, m); box(x0, y1 - w * 0.22, z0, x1, y1, z1, m)
            box((x0 + x1) / 2 - w * 0.08, y0, z0, (x0 + x1) / 2 + w * 0.08, y1, z1, m)
        else:
            box(x0, y0, z0, x0 + w * 0.22, y1, z1, m); box(x1 - w * 0.22, y0, z0, x1, y1, z1, m)
            box(x0, (y0 + y1) / 2 - w * 0.08, z0, x1, (y0 + y1) / 2 + w * 0.08, z1, m)
    else:
        h = z1 - z0
        box(x0, y0, z1 - h * 0.18, x1, y1, z1, m); box(x0, y0, z0, x1, y1, z0 + h * 0.18, m)
        if axis == "x":
            yc = (y0 + y1) / 2
            box(x0, yc - 0.03, z0, x1, yc + 0.03, z1, m)
        else:
            xc = (x0 + x1) / 2
            box(xc - 0.03, y0, z0, xc + 0.03, y1, z1, m)


def railing(p0, p1, z, h=1.05, m=None, posts=1.5):
    """A handrail (top rail, knee rail, posts) from p0 to p1 (x, y) standing on level z."""
    m = m or m_rail()
    (x0, y0), (x1, y1) = p0, p1
    rod(x0, y0, z + h, x1, y1, z + h, 0.035, m)
    rod(x0, y0, z + h * 0.5, x1, y1, z + h * 0.5, 0.025, m)
    L = math.hypot(x1 - x0, y1 - y0)
    n = max(1, int(L / posts + 0.5))
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        rod(x, y, z, x, y, z + h, 0.03, m)
    # toe board
    if abs(x1 - x0) > abs(y1 - y0):
        box(min(x0, x1), y0 - 0.02, z, max(x0, x1), y0 + 0.02, z + 0.12, m)
    else:
        box(x0 - 0.02, min(y0, y1), z, x0 + 0.02, max(y0, y1), z + 0.12, m)


def cat_ladder(face, x, y, z0, z1, cage=True, m=None, w=0.5):
    """A fixed steel ladder on a wall facing +X (face "x", wall plane at x) or +Y (face "y", plane y),
    centred on y (or x), with a safety cage above 2.5 m."""
    m = m or m_dark()
    off = 0.22
    if face == "x":
        for s in (-1, 1):
            rod(x + off, y + s * w / 2, z0, x + off, y + s * w / 2, z1 + 0.9, 0.03, m)
        k = z0 + 0.3
        while k < z1:
            rod(x + off, y - w / 2, k, x + off, y + w / 2, k, 0.018, m)
            k += 0.35
        if cage and z1 - z0 > 3:
            k = z0 + 2.5
            while k < z1 + 0.5:
                rod(x + off, y - w / 2, k, x + off + 0.7, y - w / 2, k, 0.02, m)
                rod(x + off + 0.7, y - w / 2, k, x + off + 0.7, y + w / 2, k, 0.02, m)
                rod(x + off + 0.7, y + w / 2, k, x + off, y + w / 2, k, 0.02, m)
                k += 0.9
            for u in (-w / 2, 0.0, w / 2):
                rod(x + off + 0.7, y + u, z0 + 2.5, x + off + 0.7, y + u, z1 + 0.5, 0.02, m)
    else:
        for s in (-1, 1):
            rod(x + s * w / 2, y + off, z0, x + s * w / 2, y + off, z1 + 0.9, 0.03, m)
        k = z0 + 0.3
        while k < z1:
            rod(x - w / 2, y + off, k, x + w / 2, y + off, k, 0.018, m)
            k += 0.35
        if cage and z1 - z0 > 3:
            k = z0 + 2.5
            while k < z1 + 0.5:
                rod(x - w / 2, y + off, k, x - w / 2, y + off + 0.7, k, 0.02, m)
                rod(x - w / 2, y + off + 0.7, k, x + w / 2, y + off + 0.7, k, 0.02, m)
                rod(x + w / 2, y + off + 0.7, k, x + w / 2, y + off, k, 0.02, m)
                k += 0.9
            for u in (-w / 2, 0.0, w / 2):
                rod(x + u, y + off + 0.7, z0 + 2.5, x + u, y + off + 0.7, z1 + 0.5, 0.02, m)


def louvre(face, x, y0, y1, z0, z1, m=None, pitch=0.22, depth=0.12):
    """A louvred grille on a face (face "x": plane x, spanning y0..y1; face "y": plane y=x arg, spanning
    x = y0..y1): frame plus angled blades that shade darker below each one."""
    m = m or m_frame()
    dk = mat("#1e1e1e", tex="flat")
    if face == "x":
        box(x, y0, z0, x + 0.02, y1, z1, dk)
        box(x, y0 - 0.06, z0 - 0.06, x + depth, y0, z1 + 0.06, m); box(x, y1, z0 - 0.06, x + depth, y1 + 0.06, z1 + 0.06, m)
        box(x, y0, z1, x + depth, y1, z1 + 0.06, m); box(x, y0, z0 - 0.06, x + depth, y1, z0, m)
        k = z0 + pitch * 0.6
        while k < z1 - 0.05:
            mesh([(x, y0, k + 0.1), (x, y1, k + 0.1), (x + depth, y1, k), (x + depth, y0, k)], [(0, 1, 2, 3)], m, "blade")
            k += pitch
    else:
        y = x
        x0, x1 = y0, y1
        box(x0, y, z0, x1, y + 0.02, z1, dk)
        box(x0 - 0.06, y, z0 - 0.06, x0, y + depth, z1 + 0.06, m); box(x1, y, z0 - 0.06, x1 + 0.06, y + depth, z1 + 0.06, m)
        box(x0, y, z1, x1, y + depth, z1 + 0.06, m); box(x0, y, z0 - 0.06, x1, y + depth, z0, m)
        k = z0 + pitch * 0.6
        while k < z1 - 0.05:
            mesh([(x0, y, k + 0.1), (x1, y, k + 0.1), (x1, y + depth, k), (x0, y + depth, k)], [(3, 2, 1, 0)], m, "blade")
            k += pitch


def door(face, x, u, z=0.0, w=1.0, h=2.1, colour="#5a5048", canopy=True, lamp=True):
    """A steel service door with frame, handle, a small concrete canopy and a lamp over it.
    face "x": wall plane x, centred at y = u; face "y": wall plane y = x arg, centred at x = u."""
    dm = mat(colour, rough=0.6, metal=0.3, tex="metal")
    fr = mat("#4a4a46", tex="flat")
    cm = mat(CONC_PL, tex="panel")
    if face == "x":
        box(x, u - w / 2 - 0.08, z, x + 0.05, u + w / 2 + 0.08, z + h + 0.08, fr)
        box(x + 0.05, u - w / 2, z, x + 0.09, u + w / 2, z + h, dm)
        box(x + 0.09, u + w / 2 - 0.2, z + 1.0, x + 0.13, u + w / 2 - 0.1, z + 1.08, fr)
        if canopy:
            box(x, u - w / 2 - 0.3, z + h + 0.3, x + 0.9, u + w / 2 + 0.3, z + h + 0.42, cm)
        if lamp:
            box(x + 0.05, u - 0.1, z + h + 0.48, x + 0.22, u + 0.1, z + h + 0.62, mat("#e8dcb0", emit=0.6, tex="flat"))
    else:
        y = x
        box(u - w / 2 - 0.08, y, z, u + w / 2 + 0.08, y + 0.05, z + h + 0.08, fr)
        box(u - w / 2, y + 0.05, z, u + w / 2, y + 0.09, z + h, dm)
        box(u - w / 2 + 0.1, y + 0.09, z + 1.0, u - w / 2 + 0.2, y + 0.13, z + 1.08, fr)
        if canopy:
            box(u - w / 2 - 0.3, y, z + h + 0.3, u + w / 2 + 0.3, y + 0.9, z + h + 0.42, cm)
        if lamp:
            box(u - 0.1, y + 0.05, z + h + 0.48, u + 0.1, y + 0.22, z + h + 0.62, mat("#e8dcb0", emit=0.6, tex="flat"))


def downpipe(face, x, u, z0, z1, m=None):
    """Rainwater downpipe with a hopper head on a wall."""
    m = m or mat("#5c5c58", rough=0.5, metal=0.4, tex="flat")
    if face == "x":
        box(x, u - 0.18, z1 - 0.35, x + 0.25, u + 0.18, z1, m)
        cyl(x + 0.12, u, z0, z1 - 0.35, 0.07, m, n=6)
    else:
        box(u - 0.18, x, z1 - 0.35, u + 0.18, x + 0.25, z1, m)
        cyl(u, x + 0.12, z0, z1 - 0.35, 0.07, m, n=6)


def glazing(face, x0, y0, x1, y1, z, h, u0, u1, pitch=1.2, rows=2, tone=0, frame="#4c4e4c", sill=True):
    """Factory glazing band of uniform glass with a steel mullion/transom grid and a concrete sill."""
    g = m_glass(tone)
    fm = mat(frame, tex="flat")
    sm = mat("#8a8882", tex="panel")
    n = max(1, int((u1 - u0) / pitch + 0.5))
    if face == "x":
        box(x1 - 0.04, u0, z, x1 + 0.02, u1, z + h, g)
        for i in range(n + 1):
            u = u0 + (u1 - u0) * i / n
            box(x1 + 0.02, u - 0.045, z, x1 + 0.07, u + 0.045, z + h, fm)
        for r in range(rows + 1):
            zz = z + h * r / rows
            box(x1 + 0.02, u0, zz - 0.035, x1 + 0.07, u1, zz + 0.035, fm)
        if sill:
            box(x1, u0 - 0.1, z - 0.12, x1 + 0.16, u1 + 0.1, z, sm)
    else:
        box(u0, y1 - 0.04, z, u1, y1 + 0.02, z + h, g)
        for i in range(n + 1):
            u = u0 + (u1 - u0) * i / n
            box(u - 0.045, y1 + 0.02, z, u + 0.045, y1 + 0.07, z + h, fm)
        for r in range(rows + 1):
            zz = z + h * r / rows
            box(u0, y1 + 0.02, zz - 0.035, u1, y1 + 0.07, zz + 0.035, fm)
        if sill:
            box(u0 - 0.1, y1, z - 0.12, u1 + 0.1, y1 + 0.16, z, sm)


def window_row(face, x1, y1, z, u0, u1, n, w=1.3, h=1.5, tone=0, frame="#d8d4c8", sill=True):
    """n single windows (uniform glass, white mullion cross, sill) evenly along a face."""
    g = m_glass(tone)
    fm = mat(frame, tex="flat")
    sm = mat("#8a8882", tex="panel")
    for i in range(n):
        c = u0 + (u1 - u0) * (i + 0.5) / n
        if face == "x":
            box(x1 - 0.03, c - w / 2, z, x1 + 0.02, c + w / 2, z + h, g)
            box(x1 + 0.02, c - 0.04, z, x1 + 0.06, c + 0.04, z + h, fm)
            box(x1 + 0.02, c - w / 2, z + h * 0.68, x1 + 0.06, c + w / 2, z + h * 0.68 + 0.07, fm)
            if sill:
                box(x1, c - w / 2 - 0.08, z - 0.1, x1 + 0.14, c + w / 2 + 0.08, z, sm)
        else:
            box(c - w / 2, y1 - 0.03, z, c + w / 2, y1 + 0.02, z + h, g)
            box(c - 0.04, y1 + 0.02, z, c + 0.04, y1 + 0.06, z + h, fm)
            box(c - w / 2, y1 + 0.02, z + h * 0.68, c + w / 2, y1 + 0.06, z + h * 0.68 + 0.07, fm)
            if sill:
                box(c - w / 2 - 0.08, y1, z - 0.1, c + w / 2 + 0.08, y1 + 0.14, z, sm)


# ---------------------------------------------------------------- roof plant

def mushroom_vent(x, y, z, r=0.4, m=None):
    """A roof extract ventilator: curb, stem, a mushroom cap with a dark gap under it."""
    m = m or mat("#8c8c86", rough=0.5, metal=0.45, tex="metal")
    box(x - r - 0.15, y - r - 0.15, z, x + r + 0.15, y + r + 0.15, z + 0.3, mat("#6c6a64", tex="panel"))
    cyl(x, y, z + 0.3, z + 0.9, r * 0.75, m, n=12)
    cyl(x, y, z + 0.9, z + 1.05, r * 0.72, mat("#1c1c1c", tex="flat"), n=12)
    cyl(x, y, z + 1.05, z + 1.15, r * 1.25, m, n=14)
    cone(x, y, z + 1.15, z + 1.15 + r * 0.6, r * 1.25, m, n=14)


def vent_unit(x0, y0, x1, y1, z, h=1.4, fan=True, colour="#8e908a"):
    """A roof air-handling unit: casing on a steel curb, panel seams, louvred intake on +X, an access
    door on +Y, a guarded exhaust fan on top and a duct dropping into the roof."""
    m = mat(colour, rough=0.55, metal=0.35, tex="metal")
    sm = mat("#5c5e5a", tex="flat")
    box(x0 + 0.1, y0 + 0.1, z, x1 - 0.1, y1 - 0.1, z + 0.25, m_dark())                 # curb
    box(x0, y0, z + 0.25, x1, y1, z + 0.25 + h, m)
    box(x0 - 0.05, y0 - 0.05, z + 0.25 + h, x1 + 0.05, y1 + 0.05, z + 0.33 + h, sm)    # top rim
    k = y0 + 0.9
    while k < y1 - 0.4:                                                                  # seams on +X
        box(x1, k - 0.02, z + 0.25, x1 + 0.03, k + 0.02, z + 0.25 + h, sm)
        k += 0.9
    k = x0 + 0.9
    while k < x1 - 0.4:
        box(k - 0.02, y1, z + 0.25, k + 0.02, y1 + 0.03, z + 0.25 + h, sm)
        k += 0.9
    lw = min(1.4, (y1 - y0) * 0.45)
    louvre("x", x1, y0 + 0.25, y0 + 0.25 + lw, z + 0.45, z + 0.1 + h, pitch=0.18, depth=0.1)
    dw = min(0.8, (x1 - x0) * 0.35)
    box(x1 - 0.3 - dw, y1, z + 0.35, x1 - 0.3, y1 + 0.04, z + 0.15 + h, mat("#7c7e78", rough=0.5, metal=0.35, tex="metal"))
    box(x1 - 0.42, y1 + 0.04, z + 0.2 + h * 0.5, x1 - 0.36, y1 + 0.1, z + 0.3 + h * 0.5, sm)
    if fan:
        r = min(x1 - x0, y1 - y0) * 0.28
        cx, cy = (x0 + x1) / 2 - 0.1, y0 + r + 0.2
        zt = z + 0.33 + h
        cyl(cx, cy, zt, zt + 0.35, r, m, n=16)
        cyl(cx, cy, zt + 0.35, zt + 0.37, r * 0.92, mat("#181818", tex="flat"), n=16)
        for a in (0.0, math.pi / 2):
            rod(cx - r * math.cos(a), cy - r * math.sin(a), zt + 0.39, cx + r * math.cos(a), cy + r * math.sin(a), zt + 0.39, 0.025, sm)
        for k_ in range(3):
            a = k_ * 2 * math.pi / 3 + 0.3
            rod(cx, cy, zt + 0.37, cx + r * 0.85 * math.cos(a), cy + r * 0.85 * math.sin(a), zt + 0.37, 0.06, m_dark())
    # duct into the roof
    box(x0 + 0.3, y0 - 0.6, z, x0 + 1.0, y0, z + 0.7, m)
    box(x0 + 0.25, y0 - 0.65, z + 0.7, x0 + 1.05, y0 - 0.55, z + 0.78, sm)


def roof_hatch(x, y, z, s=0.9):
    """A roof access hatch: upstand with a ribbed steel lid."""
    box(x - s / 2, y - s / 2, z, x + s / 2, y + s / 2, z + 0.45, mat("#76746e", tex="panel"))
    box(x - s / 2 - 0.05, y - s / 2 - 0.05, z + 0.45, x + s / 2 + 0.05, y + s / 2 + 0.05, z + 0.52, m_paint("#5e625c"))
    for k in (-0.2, 0.0, 0.2):
        box(x - s / 2, y + k - 0.02, z + 0.52, x + s / 2, y + k + 0.02, z + 0.55, m_dark())


def skylight_strip(x0, y0, x1, y1, z, along="x", h=0.7):
    """A ridge skylight (glazed lantern) on a flat roof: upstands, two glazed slopes, ribs."""
    g = m_glass(1)
    cm = mat("#76746e", tex="panel")
    fm = mat("#4c4e4c", tex="flat")
    box(x0, y0, z, x1, y1, z + 0.35, cm)
    if along == "x":
        ym = (y0 + y1) / 2
        mesh([(x0, y0, z + 0.35), (x1, y0, z + 0.35), (x1, ym, z + 0.35 + h), (x0, ym, z + 0.35 + h)], [(0, 1, 2, 3)], g, "sky")
        mesh([(x0, y1, z + 0.35), (x0, ym, z + 0.35 + h), (x1, ym, z + 0.35 + h), (x1, y1, z + 0.35)], [(0, 1, 2, 3)], g, "sky")
        k = x0
        while k <= x1 + 1e-3:
            rod(k, y0, z + 0.36, k, ym, z + 0.36 + h, 0.03, fm); rod(k, y1, z + 0.36, k, ym, z + 0.36 + h, 0.03, fm)
            k += 1.0
        rod(x0, ym, z + 0.37 + h, x1, ym, z + 0.37 + h, 0.05, fm)
    else:
        xm = (x0 + x1) / 2
        mesh([(x0, y0, z + 0.35), (xm, y0, z + 0.35 + h), (xm, y1, z + 0.35 + h), (x0, y1, z + 0.35)], [(0, 1, 2, 3)], g, "sky")
        mesh([(x1, y0, z + 0.35), (x1, y1, z + 0.35), (xm, y1, z + 0.35 + h), (xm, y0, z + 0.35 + h)], [(0, 1, 2, 3)], g, "sky")
        k = y0
        while k <= y1 + 1e-3:
            rod(x0, k, z + 0.36, xm, k, z + 0.36 + h, 0.03, fm); rod(x1, k, z + 0.36, xm, k, z + 0.36 + h, 0.03, fm)
            k += 1.0
        rod(xm, y0, z + 0.37 + h, xm, y1, z + 0.37 + h, 0.05, fm)


def lift_room(x0, y0, x1, y1, z, h=2.6, wall="#a8a49c"):
    """A stair/lift head house on a roof: rendered walls, a door on +Y, a louvre on +X, a flat lid."""
    box(x0, y0, z, x1, y1, z + h, mat(wall, tex="plaster"))
    box(x0 - 0.1, y0 - 0.1, z + h, x1 + 0.1, y1 + 0.1, z + h + 0.18, mat("#6c6a64", tex="panel"))
    box(x0, y0, z + h + 0.18, x1, y1, z + h + 0.22, mat("#3c3c3a", tex="roof"))
    door("y", y1, (x0 + x1) / 2, z=z, w=0.9, h=2.0, canopy=False, lamp=True)
    louvre("x", x1, (y0 + y1) / 2 - 0.4, (y0 + y1) / 2 + 0.4, z + h - 1.2, z + h - 0.4)


# ---------------------------------------------------------------- process plant

def duct_x(x0, x1, y, z, w, h, m, rib=1.2, flanges=True):
    """A rectangular steel duct along x (bottom at z), stiffener ribs round it every `rib` metres."""
    box(x0, y - w / 2, z, x1, y + w / 2, z + h, m)
    dk = m_dark()
    k = x0 + rib / 2
    while k < x1:
        box(k - 0.05, y - w / 2 - 0.06, z - 0.06, k + 0.05, y + w / 2 + 0.06, z + h + 0.06, dk)
        k += rib
    if flanges:
        for xx in (x0, x1):
            box(xx - 0.06, y - w / 2 - 0.12, z - 0.12, xx + 0.06, y + w / 2 + 0.12, z + h + 0.12, dk)


def duct_y(y0, y1, x, z, w, h, m, rib=1.2, flanges=True):
    box(x - w / 2, y0, z, x + w / 2, y1, z + h, m)
    dk = m_dark()
    k = y0 + rib / 2
    while k < y1:
        box(x - w / 2 - 0.06, k - 0.05, z - 0.06, x + w / 2 + 0.06, k + 0.05, z + h + 0.06, dk)
        k += rib
    if flanges:
        for yy in (y0, y1):
            box(x - w / 2 - 0.12, yy - 0.06, z - 0.12, x + w / 2 + 0.12, yy + 0.06, z + h + 0.12, dk)


def round_duct(p0, p1, r, m, rib=1.5, n=16):
    """A round duct / flue between two points with flange rings every `rib` metres."""
    from mathutils import Vector
    a, b = Vector(p0), Vector(p1)
    limb(a, b, r, r, m, n=n)
    L = (b - a).length
    d = (b - a).normalized()
    dk = m_dark()
    k = 0.0
    while k <= L + 1e-3:
        c = a + d * min(max(k, 0.06), L - 0.06)
        limb(c - d * 0.07, c + d * 0.07, r + 0.08, r + 0.08, dk, n=n, smooth=False)
        k += rib


def pipe_rack_y(x, y0, y1, z, pipes=((0.0, 0.22),), m=None, step=4.0, col=None):
    """Pipes along y at height z on T-supports to the ground (pipes = ((dx, r), ...))."""
    m = m or mat("#7c7c74", rough=0.5, metal=0.4, tex="metal")
    col = col or m_frame()
    for dx, r in pipes:
        limb((x + dx, y0, z), (x + dx, y1, z), r, r, m, n=10)
        k = y0 + 1.0
        while k < y1:
            flange_y(x + dx, k, z, r + 0.06, m_dark(), t=0.05)
            k += 3.0
    k = y0 + 0.6
    span = max(abs(d) + r for d, r in pipes) + 0.2
    while k < y1:
        box(x - 0.08, k - 0.08, 0, x + 0.08, k + 0.08, z - 0.3, col)
        box(x - span, k - 0.06, z - 0.42, x + span, k + 0.06, z - 0.28, col)
        k += step


def pipe_rack_x(y, x0, x1, z, pipes=((0.0, 0.22),), m=None, step=4.0, col=None):
    m = m or mat("#7c7c74", rough=0.5, metal=0.4, tex="metal")
    col = col or m_frame()
    for dy, r in pipes:
        limb((x0, y + dy, z), (x1, y + dy, z), r, r, m, n=10)
        k = x0 + 1.0
        while k < x1:
            flange_x(k, y + dy, z, r + 0.06, m_dark(), t=0.05)
            k += 3.0
    k = x0 + 0.6
    span = max(abs(d) + r for d, r in pipes) + 0.2
    while k < x1:
        box(k - 0.08, y - 0.08, 0, k + 0.08, y + 0.08, z - 0.3, col)
        box(k - 0.06, y - span, z - 0.42, k + 0.06, y + span, z - 0.28, col)
        k += step


def motor(x, y, z, axis="x", L=1.4, r=0.42, colour=PAINT_GREEN):
    """An electric motor on feet: finned body, end shields, terminal box, shaft stub, base frame."""
    m = m_paint(colour)
    dk = m_dark()
    if axis == "x":
        box(x - L / 2, y - r * 0.9, z, x + L / 2, y + r * 0.9, z + 0.12, dk)            # base frame
        limb((x - L / 2, y, z + 0.12 + r), (x + L / 2, y, z + 0.12 + r), r, r, m, n=16)
        for k in range(7):
            xx = x - L / 2 + 0.15 + k * (L - 0.3) / 6
            limb((xx - 0.025, y, z + 0.12 + r), (xx + 0.025, y, z + 0.12 + r), r + 0.06, r + 0.06, m, n=16, smooth=False)
        limb((x - L / 2 - 0.2, y, z + 0.12 + r), (x - L / 2, y, z + 0.12 + r), r * 0.8, r, dk, n=16)   # fan cowl
        box(x - 0.2, y - 0.25, z + 0.12 + 2 * r - 0.05, x + 0.2, y + 0.25, z + 0.12 + 2 * r + 0.28, m)  # terminal box
        limb((x + L / 2, y, z + 0.12 + r), (x + L / 2 + 0.35, y, z + 0.12 + r), 0.08, 0.08, dk, n=8)
    else:
        box(x - r * 0.9, y - L / 2, z, x + r * 0.9, y + L / 2, z + 0.12, dk)
        limb((x, y - L / 2, z + 0.12 + r), (x, y + L / 2, z + 0.12 + r), r, r, m, n=16)
        for k in range(7):
            yy = y - L / 2 + 0.15 + k * (L - 0.3) / 6
            limb((x, yy - 0.025, z + 0.12 + r), (x, yy + 0.025, z + 0.12 + r), r + 0.06, r + 0.06, m, n=16, smooth=False)
        limb((x, y - L / 2 - 0.2, z + 0.12 + r), (x, y - L / 2, z + 0.12 + r), r * 0.8, r, dk, n=16)
        box(x - 0.25, y - 0.2, z + 0.12 + 2 * r - 0.05, x + 0.25, y + 0.2, z + 0.12 + 2 * r + 0.28, m)
        limb((x, y + L / 2, z + 0.12 + r), (x, y + L / 2 + 0.35, z + 0.12 + r), 0.08, 0.08, dk, n=8)


def centrifugal_fan(cx, cy, r=1.6, w=1.2, colour="#6a7470", outlet="up", z0=0.0, inlet_len=1.6):
    """A big centrifugal fan (mine main fan, boiler ID fan) with its axis along x:
    a volute casing on a concrete plinth with radial stiffeners and a flanged rim, the inlet bell and
    inlet box on -x, the shaft through bearing pedestals to a motor on +x, the outlet throat going up
    (outlet="up") or out to +y ("y"). Returns (x, y, z) of the outlet mouth centre and its size."""
    m = m_paint(colour)
    dk = m_dark()
    cz = z0 + 0.6 + r * 1.1
    # plinth
    box(cx - w / 2 - 1.2, cy - r * 1.35, z0, cx + w / 2 + 3.4, cy + r * 1.35, z0 + 0.6, mat(CONC_PL, tex="panel"))
    # volute: a casing whose radius grows round the turn (spiral), plus side plates
    n = 28
    vs, fs = [], []
    for i in range(n + 1):
        a = -math.pi / 2 + 2 * math.pi * i / n * 0.86
        rr = r * (0.78 + 0.34 * i / n)
        for s in (-1, 1):
            vs.append((cx + s * w / 2, cy + rr * math.cos(a), cz + rr * math.sin(a)))
    for i in range(n):
        a0, a1, b0, b1 = 2 * i, 2 * i + 1, 2 * i + 2, 2 * i + 3
        fs.append((a0, b0, b1, a1))                                     # scroll band
    mesh(vs, fs, m, "volute")
    for s in (-1, 1):                                                    # side plates
        xs = cx + s * w / 2
        pv = [(xs, cy, cz)] + [(xs, cy + r * (0.78 + 0.34 * i / n) * math.cos(-math.pi / 2 + 2 * math.pi * i / n * 0.86),
                                cz + r * (0.78 + 0.34 * i / n) * math.sin(-math.pi / 2 + 2 * math.pi * i / n * 0.86))
                               for i in range(n + 1)]
        pf = [(0, i + 1, i + 2) if s > 0 else (0, i + 2, i + 1) for i in range(n)]
        mesh(pv, pf, m, "side")
        # radial stiffeners on the visible (+x) side plate
        if s > 0:
            for k in range(8):
                a = 2 * math.pi * k / 8
                rr = r * 0.9
                rod(xs + 0.06, cy + 0.5 * math.cos(a), cz + 0.5 * math.sin(a),
                    xs + 0.06, cy + rr * math.cos(a), cz + rr * math.sin(a), 0.05, dk)
    # rim flanges along both edges of the scroll
    for s in (-1, 1):
        for i in range(n):
            a0 = -math.pi / 2 + 2 * math.pi * i / n * 0.86
            a1 = -math.pi / 2 + 2 * math.pi * (i + 1) / n * 0.86
            r0, r1 = r * (0.78 + 0.34 * i / n) + 0.04, r * (0.78 + 0.34 * (i + 1) / n) + 0.04
            rod(cx + s * w / 2, cy + r0 * math.cos(a0), cz + r0 * math.sin(a0),
                cx + s * w / 2, cy + r1 * math.cos(a1), cz + r1 * math.sin(a1), 0.05, dk)
    # outlet throat: continues the scroll's last radius tangentially
    rE = r * 1.12
    if outlet == "up":
        ox0, oy0 = cx, cy - rE
        box(cx - w / 2, cy - rE, cz - 0.2, cx + w / 2, cy - rE + rE * 0.95, cz + 1.2, m)
        mouth = (cx, cy - rE / 2 - 0.05, cz + 1.2, w, rE * 0.95)
    else:
        box(cx - w / 2, cy, cz + rE - rE * 0.95, cx + w / 2, cy + r * 1.5, cz + rE, m)
        mouth = (cx, cy + r * 1.5, cz + rE - rE * 0.475, w, rE * 0.95)
    # legs under the volute
    for yy in (cy - r * 0.7, cy + r * 0.7):
        box(cx - w / 2 - 0.1, yy - 0.15, z0 + 0.6, cx + w / 2 + 0.1, yy + 0.15, cz - r * 0.75, dk)
    # inlet bell and inlet box on -x
    limb((cx - w / 2, cy, cz), (cx - w / 2 - 0.5, cy, cz), r * 0.55, r * 0.75, m, n=16)
    flange_x(cx - w / 2 - 0.5, cy, cz, r * 0.8, dk, t=0.06)
    if inlet_len > 0:
        box(cx - w / 2 - 0.5 - inlet_len, cy - r * 0.8, cz - r * 0.8, cx - w / 2 - 0.5, cy + r * 0.8, cz + r * 0.8, m)
        for k in range(int(inlet_len / 0.8)):
            xx = cx - w / 2 - 0.5 - 0.4 - k * 0.8
            box(xx - 0.04, cy - r * 0.8 - 0.05, cz - r * 0.8 - 0.05, xx + 0.04, cy + r * 0.8 + 0.05, cz + r * 0.8 + 0.05, dk)
    # shaft, bearing pedestals, coupling guard, motor
    sx0, sx1 = cx + w / 2, cx + w / 2 + 1.4
    limb((sx0, cy, cz), (sx1, cy, cz), 0.12, 0.12, mat("#9a9a94", metal=0.7, tex="flat"), n=10)
    for xx in (cx + w / 2 + 0.45, cx + w / 2 + 1.1):
        box(xx - 0.22, cy - 0.35, z0 + 0.6, xx + 0.22, cy + 0.35, cz - 0.15, dk)
        cyl(xx, cy, cz - 0.15, cz + 0.25, 0.3, m_paint("#5c6460"), n=10)
    motor(sx1 + 0.95, cy, z0 + 0.6, axis="x", L=1.6, r=min(0.7, cz - z0 - 0.72 - 0.12), colour=PAINT_GREEN)
    return mouth


def evase(x, y, z, w, d, h, lean=(0.0, 0.0), flare=1.6, m=None):
    """The fan diffuser (evase): a rectangular stack widening upwards, with ribbed plating and a lip.
    Bottom centred at (x, y, z), w along x, d along y; the top shifts by lean (dx, dy)."""
    m = m or m_paint("#6a7470")
    dk = m_dark()
    wx, wy = w * flare / 2, d * flare / 2
    tx, ty = x + lean[0], y + lean[1]
    vs = [(x - w / 2, y - d / 2, z), (x + w / 2, y - d / 2, z), (x + w / 2, y + d / 2, z), (x - w / 2, y + d / 2, z),
          (tx - wx, ty - wy, z + h), (tx + wx, ty - wy, z + h), (tx + wx, ty + wy, z + h), (tx - wx, ty + wy, z + h)]
    fs = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    mesh(vs, fs, m, "evase")
    mesh([(tx - wx * 0.95, ty - wy * 0.95, z + h - 0.3), (tx + wx * 0.95, ty - wy * 0.95, z + h - 0.3),
          (tx + wx * 0.95, ty + wy * 0.95, z + h - 0.3), (tx - wx * 0.95, ty + wy * 0.95, z + h - 0.3)], [(0, 1, 2, 3)],
         mat("#141414", tex="flat"), "throat")
    for k in range(1, 6):                                       # horizontal stiffener bands
        t = k / 6
        zz = z + h * t
        cx_, cy_ = x + lean[0] * t, y + lean[1] * t
        hx, hy = (w / 2) + (wx - w / 2) * t + 0.05, (d / 2) + (wy - d / 2) * t + 0.05
        box(cx_ - hx, cy_ - hy, zz - 0.06, cx_ + hx, cy_ + hy, zz + 0.06, dk)
    # top lip
    for (a0, b0, a1, b1) in ((tx - wx - 0.1, ty - wy - 0.1, tx + wx + 0.1, ty - wy + 0.05),
                             (tx - wx - 0.1, ty + wy - 0.05, tx + wx + 0.1, ty + wy + 0.1),
                             (tx - wx - 0.1, ty - wy - 0.1, tx - wx + 0.05, ty + wy + 0.1),
                             (tx + wx - 0.05, ty - wy - 0.1, tx + wx + 0.1, ty + wy + 0.1)):
        box(a0, b0, z + h - 0.12, a1, b1, z + h + 0.05, dk)
    return (tx, ty, z + h)


def hopper_bunker(x0, y0, x1, y1, zb, h, colour="#6e6a62", legs=True, chute_to=None, gallery_side=None):
    """A steel loading bunker on columns over a road or track: a bin with vertical stiffeners and a
    girth band, a pyramid hopper with a flap-gate chute, braced H-columns, a top walkway with yellow
    railings and a caged ladder. zb = bottom of the bin walls (top of the hopper)."""
    m = m_paint(colour)
    dk = m_dark()
    fr = m_frame()
    # bin
    box(x0, y0, zb, x1, y1, zb + h, m)
    k = x0 + 0.8
    while k < x1 - 0.2:
        box(k - 0.06, y1, zb, k + 0.06, y1 + 0.1, zb + h, dk)
        k += 0.8
    k = y0 + 0.8
    while k < y1 - 0.2:
        box(x1, k - 0.06, zb, x1 + 0.1, k + 0.06, zb + h, dk)
        k += 0.8
    box(x0 - 0.12, y0 - 0.12, zb + h * 0.55, x1 + 0.12, y1 + 0.12, zb + h * 0.55 + 0.18, dk)   # girth
    box(x0 - 0.15, y0 - 0.15, zb + h, x1 + 0.15, y1 + 0.15, zb + h + 0.15, dk)                 # top ring
    # hopper (pyramid frustum) and chute with a flap gate
    hx, hy = (x0 + x1) / 2, (y0 + y1) / 2
    hd = min(x1 - x0, y1 - y0) * 0.45
    vs = [(x0, y0, zb), (x1, y0, zb), (x1, y1, zb), (x0, y1, zb),
          (hx - 0.4, hy - 0.4, zb - hd), (hx + 0.4, hy - 0.4, zb - hd), (hx + 0.4, hy + 0.4, zb - hd), (hx - 0.4, hy + 0.4, zb - hd)]
    mesh(vs, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, "hopper")
    for (a, b) in ((1, 5), (2, 6), (3, 7)):
        rod(*vs[a], *vs[b], 0.06, dk)
    cz = zb - hd
    box(hx - 0.35, hy - 0.35, cz - 0.9, hx + 0.35, hy + 0.35, cz, m)
    box(hx - 0.45, hy - 0.45, cz - 0.3, hx + 0.45, hy + 0.45, cz - 0.15, dk)                   # gate frame
    mesh([(hx + 0.35, hy - 0.35, cz - 0.9), (hx + 0.35, hy + 0.35, cz - 0.9), (hx + 0.75, hy + 0.35, cz - 1.25),
          (hx + 0.75, hy - 0.35, cz - 1.25)], [(0, 1, 2, 3)], dk, "flap")
    limb((hx + 0.35, hy - 0.5, cz - 0.6), (hx + 0.35, hy - 0.5, cz - 0.6 + 0.01), 0.12, 0.12, dk, n=8)   # gate cylinder stub
    rod(hx + 0.45, hy + 0.4, cz - 0.3, hx + 0.9, hy + 0.4, cz + 0.6, 0.05, mat("#9a9a94", metal=0.6, tex="flat"))
    # columns and bracing
    if legs:
        cols = [(x0 + 0.15, y0 + 0.15), (x1 - 0.15, y0 + 0.15), (x0 + 0.15, y1 - 0.15), (x1 - 0.15, y1 - 0.15)]
        for (cx_, cy_) in cols:
            hbeam(cx_ - 0.17, cy_ - 0.17, 0, cx_ + 0.17, cy_ + 0.17, zb + h * 0.55, fr)
            box(cx_ - 0.3, cy_ - 0.3, 0, cx_ + 0.3, cy_ + 0.3, 0.25, mat(CONC_PL, tex="panel"))
        zt = zb - 0.2
        for (a, b) in ((cols[1], cols[3]), (cols[0], cols[2])):
            rod(a[0], a[1], 0.6, b[0], b[1], zt * 0.55, 0.05, fr); rod(b[0], b[1], 0.6, a[0], a[1], zt * 0.55, 0.05, fr)
        for (a, b) in ((cols[2], cols[3]), (cols[0], cols[1])):
            rod(a[0], a[1], zt * 0.55, b[0], b[1], zt, 0.05, fr); rod(b[0], b[1], zt * 0.55, a[0], a[1], zt, 0.05, fr)
            rod(a[0], a[1], zt, b[0], b[1], zt, 0.07, fr)
        for (a, b) in ((cols[1], cols[3]), (cols[0], cols[2])):
            rod(a[0], a[1], zt, b[0], b[1], zt, 0.07, fr)
    # top walkway grating and railings, caged ladder on +X
    zt = zb + h + 0.15
    box(x0 - 0.15, y0 - 0.15, zt, x1 + 0.15, y1 + 0.15, zt + 0.05, mat("#4a4a46", metal=0.5, tex="metal"))
    railing((x1 + 0.1, y0 - 0.1), (x1 + 0.1, y1 + 0.1), zt)
    railing((x0 - 0.1, y1 + 0.1), (x1 + 0.1, y1 + 0.1), zt)
    cat_ladder("x", x1 + 0.1, y0 + 0.6, 0.0, zt, cage=True)
    return zt


def belt_conveyor(p0, p1, w=1.0, load="#202022", hood=True, m=None):
    """An open inclined belt conveyor between p0 and p1 (bottom chord points): two side trusses with
    diagonals, the troughed belt with its load on top, a walkway with a handrail on one side and a
    rain hood (half-round sheets) over the belt."""
    from mathutils import Vector
    m = m or m_frame()
    a, b = Vector(p0), Vector(p1)
    d = b - a
    L = d.length
    side = Vector((-d.y, d.x, 0)).normalized() * (w / 2)
    hgt = 0.7
    up = Vector((0, 0, hgt))
    n = max(2, int(L / 1.2))
    for s in (-1, 1):
        o = side * s
        rod(*(a + o), *(b + o), 0.05, m)
        rod(*(a + o + up), *(b + o + up), 0.05, m)
        for i in range(n + 1):
            t = i / n
            p = a + d * t + o
            rod(*p, *(p + up), 0.03, m)
            if i < n:
                q = a + d * ((i + 1) / n) + o
                rod(*p, *(q + up), 0.025, m)
    # belt and its load
    bz = up * 0.95
    beam(tuple(a + bz), tuple(b + bz), w * 0.8, 0.06, mat("#1c1c1c", tex="flat"))
    if load:
        beam(tuple(a + bz + Vector((0, 0, 0.06))), tuple(b + bz + Vector((0, 0, 0.06))), w * 0.5, 0.1, mat(load, tex="roof"))
    if hood:
        for i in range(n):
            t0, t1 = (i + 0.08) / n, (i + 0.92) / n
            p, q = a + d * t0 + up * 1.15, a + d * t1 + up * 1.15
            beam(tuple(p - side * 0.9), tuple(q - side * 0.9), 0.05, 0.25, mat("#8c8c86", rough=0.5, metal=0.4, tex="metal"))
            beam(tuple(p - side * 0.6 + Vector((0, 0, 0.25))), tuple(q - side * 0.6 + Vector((0, 0, 0.25))), w * 0.6, 0.05,
                 mat("#8c8c86", rough=0.5, metal=0.4, tex="metal"))


def beam(p0, p1, w, h, m):
    from models.industry import beam as _b
    return _b(p0, p1, w, h, m)


def crane_cab(x0, y0, x1, y1, z, h=1.9, colour="#c8a030", door_face="y"):
    """An operator's cab: steel frame, glazing on all sides with mullions, a solid lower panel, a
    door, a roof with an overhang and a roof light."""
    m = mat(colour, rough=0.55, metal=0.3, tex="metal")
    g = m_glass(0)
    fm = m_dark()
    box(x0, y0, z, x1, y1, z + 0.8, m)                                   # lower panel
    box(x0 + 0.05, y0 + 0.05, z + 0.8, x1 - 0.05, y1 - 0.05, z + h - 0.15, g)
    for (px, py) in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):           # corner posts
        box(px - 0.06, py - 0.06, z + 0.8, px + 0.06, py + 0.06, z + h - 0.15, fm)
    for u in (x0 + (x1 - x0) / 2,):
        box(u - 0.03, y1 - 0.05, z + 0.8, u + 0.03, y1 + 0.02, z + h - 0.15, fm)
    for u in (y0 + (y1 - y0) / 2,):
        box(x1 - 0.05, u - 0.03, z + 0.8, x1 + 0.02, u + 0.03, z + h - 0.15, fm)
    box(x0 - 0.15, y0 - 0.15, z + h - 0.15, x1 + 0.15, y1 + 0.15, z + h, m)   # roof
    box(x0 + 0.2, y0 + 0.2, z + h, x0 + 0.45, y0 + 0.45, z + h + 0.12, mat("#ffb040", emit=1.0, tex="flat"))
    if door_face == "y":
        box(x0 + 0.15, y1 - 0.02, z + 0.05, x0 + 0.75, y1 + 0.03, z + h - 0.2, mat("#8c7428", rough=0.6, tex="metal"))
    else:
        box(x1 - 0.02, y0 + 0.15, z + 0.05, x1 + 0.03, y0 + 0.75, z + h - 0.2, mat("#8c7428", rough=0.6, tex="metal"))


def gantry_crane(xa, xb, gy, h=9.0, colour="#c8a030", rails_y=(0.0, 16.0), load="log", trolley_x=None, cab_left=True):
    """A gantry (portal) crane spanning x = xa..xb, travelling along y on two rails: end carriages
    with wheels and buffers, A-frame box legs with stiffeners, twin box girders with stiffener ribs,
    trolley rails and a walkway with railings, the trolley (frame, four wheels, hoist drum, motor),
    ropes down to a log grapple (or a hook), the operator cab under the girder with its ladder."""
    m = mat(colour, rough=0.6, metal=0.3, tex="metal")
    dk = m_dark()
    rm = mat("#8c8c88", metal=0.7, tex="flat")
    # rails along y on concrete strips
    for xx in (xa, xb):
        box(xx - 0.35, rails_y[0], 0.0, xx + 0.35, rails_y[1], 0.1, mat("#7c7a72", tex="panel"))
        box(xx - 0.05, rails_y[0], 0.1, xx + 0.05, rails_y[1], 0.22, rm)
    zc = 0.22
    for xx in (xa, xb):
        # end carriage with two wheels and buffers
        box(xx - 0.3, gy - 1.6, zc + 0.35, xx + 0.3, gy + 1.6, zc + 0.95, m)
        for yy in (gy - 1.1, gy + 1.1):
            limb((xx - 0.22, yy, zc + 0.35), (xx + 0.22, yy, zc + 0.35), 0.35, 0.35, dk, n=12)
        for yy in (gy - 1.75, gy + 1.75):
            box(xx - 0.12, yy - 0.15, zc + 0.5, xx + 0.12, yy + 0.15, zc + 0.8, dk)
        box(xx + 0.3, gy - 0.4, zc + 0.4, xx + 0.55, gy + 0.4, zc + 0.85, m_paint(PAINT_GREEN))    # travel drive
        # A-frame legs (box section) with stiffener bands and a tie
        inward = 0.5 if xx < (xa + xb) / 2 else -0.5
        for yy in (gy - 1.3, gy + 1.3):
            limb((xx, yy, zc + 0.95), (xx + inward, gy + (yy - gy) * 0.25, h), 0.2, 0.16, m, n=4, smooth=False)
            for t in (0.3, 0.6):
                p = (xx + inward * t, yy + (gy + (yy - gy) * 0.25 - yy) * t, zc + 0.95 + (h - zc - 0.95) * t)
                limb((p[0], p[1], p[2] - 0.06), (p[0], p[1], p[2] + 0.06), 0.25, 0.25, dk, n=4, smooth=False)
        rod(xx + inward * 0.45, gy - 1.3 + 0.97 * 0.45, zc + 0.95 + (h - zc - 0.95) * 0.45,
            xx + inward * 0.45, gy + 1.3 - 0.97 * 0.45, zc + 0.95 + (h - zc - 0.95) * 0.45, 0.07, m)
    # twin box girders across, stiffener ribs, trolley rails on top
    for yy in (gy - 0.55, gy + 0.55):
        box(xa - 0.4, yy - 0.22, h, xb + 0.4, yy + 0.22, h + 1.1, m)
        k = xa
        while k < xb:
            box(k - 0.03, yy + 0.22, h, k + 0.03, yy + 0.25, h + 1.1, dk)
            k += 0.9
        box(xa - 0.4, yy - 0.04, h + 1.1, xb + 0.4, yy + 0.04, h + 1.2, rm)
    for xx in (xa - 0.4, xb + 0.4):                                   # end ties
        box(xx - 0.15, gy - 0.8, h, xx + 0.15, gy + 0.8, h + 1.1, m)
    # walkway outside the +Y girder with a railing
    box(xa - 0.4, gy + 0.77, h + 0.05, xb + 0.4, gy + 1.37, h + 0.1, mat("#4a4a46", metal=0.5, tex="metal"))
    railing((xa - 0.4, gy + 1.35), (xb + 0.4, gy + 1.35), h + 0.1, h=0.9, m=dk, posts=1.4)
    # trolley
    tx = trolley_x if trolley_x is not None else (xa + xb) / 2 + 0.8
    box(tx - 1.0, gy - 0.85, h + 1.2, tx + 1.0, gy + 0.85, h + 1.45, m)
    for xx in (tx - 0.7, tx + 0.7):
        for yy in (gy - 0.55, gy + 0.55):
            limb((xx, yy - 0.1, h + 1.38), (xx, yy + 0.1, h + 1.38), 0.18, 0.18, dk, n=10)
    limb((tx - 0.2, gy - 0.7, h + 1.85), (tx - 0.2, gy + 0.7, h + 1.85), 0.38, 0.38, m_paint("#6a6a64"), n=14)  # hoist drum
    for yy in (gy - 0.72, gy + 0.72):
        limb((tx - 0.2, yy - 0.04, h + 1.85), (tx - 0.2, yy + 0.04, h + 1.85), 0.45, 0.45, dk, n=14, smooth=False)
    motor(tx + 0.55, gy - 0.3, h + 1.45, axis="y", L=0.8, r=0.22, colour=PAINT_GREEN)
    box(tx - 0.9, gy - 0.8, h + 2.35, tx + 0.2, gy + 0.8, h + 2.42, m)                     # drum cover
    # ropes and the load handling
    zl = 4.6
    rope = mat("#1e1e1e", tex="flat")
    for yy in (gy - 0.25, gy + 0.25):
        rod(tx - 0.2, yy, h + 1.5, tx - 0.2, yy, zl + 1.1, 0.025, rope)
    box(tx - 0.5, gy - 0.5, zl + 0.8, tx + 0.1, gy + 0.5, zl + 1.1, dk)                    # hook block / beam
    if load == "log":
        for s in (-1, 1):                                                                # grapple claws
            for yy in (gy - 0.35, gy + 0.35):
                limb((tx - 0.2, yy, zl + 0.8), (tx - 0.2 + s * 0.75, yy, zl + 0.2), 0.06, 0.06, dk, n=4, smooth=False)
                limb((tx - 0.2 + s * 0.75, yy, zl + 0.2), (tx - 0.2 + s * 0.45, yy, zl - 0.6), 0.06, 0.05, dk, n=4, smooth=False)
        from kit import mat as _m
        for k, (dx, dz) in enumerate(((-0.25, -0.1), (0.25, -0.1), (0.0, 0.3))):
            limb((tx - 0.2 + dx, gy - 2.0, zl + dz), (tx - 0.2 + dx, gy + 2.0, zl + dz), 0.22, 0.2, _m("#946c40", tex="wood"), n=8)
    # operator cab hung under the girder next to one leg, with a ladder from the walkway
    cx = xa + 1.6 if cab_left else xb - 3.0
    for (px, py) in ((cx + 0.1, gy - 0.5), (cx + 1.3, gy - 0.5), (cx + 0.1, gy + 0.5), (cx + 1.3, gy + 0.5)):
        rod(px, py, h - 0.6, px, py, h, 0.05, dk)
    crane_cab(cx, gy - 0.7, cx + 1.4, gy + 0.7, h - 2.5, h=1.9, colour=colour)
    box(cx - 0.2, gy - 0.9, h - 0.62, cx + 1.6, gy + 0.9, h - 0.55, dk)
    cat_ladder("y", gy + 0.9, cx + 1.1, h - 2.5, h + 0.1, cage=False, m=dk, w=0.4)


def swap_xy(before):
    """Mirror everything made since `before` across the x = y plane (turns a model built facing +X into
    the same model facing +Y); faces are flipped so normals stay outward. Text is mirrored too: add
    lettering after the swap."""
    import bpy
    from mathutils import Matrix
    for o in list(bpy.data.objects):
        if o in before or o.type != "MESH":
            continue
        if o.matrix_world != Matrix.Identity(4):
            o.data.transform(o.matrix_world)
            o.matrix_world = Matrix.Identity(4)
        for v in o.data.vertices:
            v.co.x, v.co.y = v.co.y, v.co.x
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        bm.to_mesh(o.data)
        bm.free()
        o.data.update()


def tank_detail(x, y, r, h, z0=0.0, courses=6, foam=True):
    """Fittings for a vertical storage tank already built with industry.tank(): shell plate courses,
    a wind girder with a walkway ring, a roof handrail, breather valves and a gauge hatch on the roof,
    foam chambers at the top of the shell, a flanged manhole and a valved nozzle at the foot,
    earthing lugs."""
    dk = m_dark()
    sm = mat("#6c6c68", tex="flat")
    for k in range(1, courses):                                         # plate seams
        zz = z0 + h * k / courses
        cyl(x, y, zz - 0.03, zz + 0.03, r + 0.015, sm, n=32)
    zg = z0 + h - 0.9                                                   # wind girder / walkway
    cyl(x, y, zg - 0.08, zg, r + 0.55, dk, n=32)
    n = 28
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        rr = r + 0.5
        rod(x + rr * math.cos(a0), y + rr * math.sin(a0), zg + 0.9, x + rr * math.cos(a1), y + rr * math.sin(a1), zg + 0.9, 0.025, m_rail())
        if k % 2 == 0:
            rod(x + rr * math.cos(a0), y + rr * math.sin(a0), zg, x + rr * math.cos(a0), y + rr * math.sin(a0), zg + 0.9, 0.02, m_rail())
    zr = z0 + h + r * 0.09                                              # roof handrail round the gauging point
    for a in (0.3, 0.9):
        px, py = x + r * 0.55 * math.cos(a), y + r * 0.55 * math.sin(a)
        cyl(px, py, zr - 0.1, zr + 0.5, 0.18, mat("#8c8c86", metal=0.4, tex="metal"), n=8)       # breather valve
        cyl(px, py, zr + 0.5, zr + 0.65, 0.3, dk, n=8)
    box(x - 0.5, y - 0.5, z0 + h + r * 0.17, x + 0.5, y + 0.5, z0 + h + r * 0.17 + 0.35, m_paint("#7c7e78"))   # gauge hatch
    rr = r * 0.85
    for k in range(10):
        a0, a1 = 0.2 + 1.2 * k / 10, 0.2 + 1.2 * (k + 1) / 10
        rod(x + rr * math.cos(a0), y + rr * math.sin(a0), zr + 1.0, x + rr * math.cos(a1), y + rr * math.sin(a1), zr + 1.0, 0.025, m_rail())
    if foam:
        for a in (0.45, 1.15):                                          # foam chambers
            px, py = x + (r + 0.25) * math.cos(a), y + (r + 0.25) * math.sin(a)
            cyl(px, py, z0 + h - 1.6, z0 + h - 0.3, 0.25, mat("#b03028", tex="flat"), n=10)
            cyl(px, py, z0 + 0.3, z0 + h - 1.6, 0.07, mat("#b03028", tex="flat"), n=6)
    a = 0.75                                                            # manhole and nozzle
    px, py = x + r * math.cos(a), y + r * math.sin(a)
    limb((px, py, z0 + 1.0), (px + 0.25 * math.cos(a), py + 0.25 * math.sin(a), z0 + 1.0), 0.45, 0.45, dk, n=14)
    a = 0.15
    px, py = x + r * math.cos(a), y + r * math.sin(a)
    limb((px, py, z0 + 0.6), (px + 1.2 * math.cos(a), py + 1.2 * math.sin(a), z0 + 0.6), 0.2, 0.2, dk, n=10)
    cyl(px + 0.8 * math.cos(a), py + 0.8 * math.sin(a), z0 + 0.6, z0 + 1.3, 0.06, dk, n=6)        # valve stem
    limb((px + 0.8 * math.cos(a), py + 0.8 * math.sin(a) - 0.25, z0 + 1.3), (px + 0.8 * math.cos(a), py + 0.8 * math.sin(a) + 0.25, z0 + 1.3),
         0.03, 0.03, mat("#b03028", tex="flat"), n=6)                 # hand wheel


def horizontal_tank(x, y, half, r, z=0.0, colour="#a8a8a0", axis="x"):
    """A lying fuel tank (axis along x or y) on concrete saddles: dished heads, girth seams, a manhole
    dome with a vent pipe and flame arrester, a level gauge, a ladder and an outlet with a valve."""
    m = mat(colour, rough=0.5, metal=0.4, tex="metal")
    dk = m_dark()
    cz = z + r + 0.5
    if axis == "x":
        a, b = (x - half, y, cz), (x + half, y, cz)
    else:
        a, b = (x, y - half, cz), (x, y + half, cz)
    limb(a, b, r, r, m, n=18)
    from kit import ball
    for p_ in (a, b):
        ball(p_[0], p_[1], p_[2], r, m, sx=0.4 if axis == "x" else 1.0, sy=0.4 if axis == "y" else 1.0, n=14)
    for t in (-0.5, 0.0, 0.5):                                         # girth seams and saddles
        if axis == "x":
            px, py = x + half * t, y
            limb((px - 0.04, py, cz), (px + 0.04, py, cz), r + 0.02, r + 0.02, mat("#6c6c68", tex="flat"), n=18, smooth=False)
            if t:
                box(px - 0.2, py - r * 0.8, z, px + 0.2, py + r * 0.8, cz - r * 0.6, mat(CONC_PL, tex="panel"))
        else:
            px, py = x, y + half * t
            limb((px, py - 0.04, cz), (px, py + 0.04, cz), r + 0.02, r + 0.02, mat("#6c6c68", tex="flat"), n=18, smooth=False)
            if t:
                box(px - r * 0.8, py - 0.2, z, px + r * 0.8, py + 0.2, cz - r * 0.6, mat(CONC_PL, tex="panel"))
    cyl(x, y, cz + r - 0.1, cz + r + 0.3, 0.35, m, n=12)              # manhole dome
    cyl(x, y, cz + r + 0.3, cz + r + 0.36, 0.42, dk, n=12)
    vx, vy = (x + half * 0.6, y) if axis == "x" else (x, y + half * 0.6)
    cyl(vx, vy, cz + r - 0.1, cz + r + 1.1, 0.05, dk, n=6)             # vent pipe
    cyl(vx, vy, cz + r + 1.1, cz + r + 1.3, 0.12, dk, n=8)
    if axis == "x":
        cat_ladder("y", y + r, x - half * 0.3, z, cz + r, cage=False, m=dk, w=0.4)
        limb((x + half + r * 0.4, y, z + 0.6), (x + half + r * 0.4 + 0.6, y, z + 0.6), 0.08, 0.08, dk, n=8)
    else:
        cat_ladder("x", x + r, y - half * 0.3, z, cz + r, cage=False, m=dk, w=0.4)
        limb((x, y + half + r * 0.4, z + 0.6), (x, y + half + r * 0.4 + 0.6, z + 0.6), 0.08, 0.08, dk, n=8)


def curtain(x0, y0, x1, y1, z0, z1, colour="#3e4652", pitch=1.2, row=1.5, frame="#5c5e5c"):
    """A glazed curtain wall block (stair tower, shop front): plain glass, not metallic (metallic glass
    picks up the brown ground and reads as a slab), with a mullion and transom grid on the visible
    +X and +Y faces."""
    box(x0, y0, z0, x1, y1, z1, mat(colour, rough=0.1, tex="flat"))
    fm = mat(frame, rough=0.5, metal=0.4, tex="flat")
    nx = max(1, int((x1 - x0) / pitch + 0.5))
    ny = max(1, int((y1 - y0) / pitch + 0.5))
    for i in range(ny + 1):                                   # mullions on +X
        u = y0 + (y1 - y0) * i / ny
        box(x1, u - 0.05, z0, x1 + 0.05, u + 0.05, z1, fm)
    for i in range(nx + 1):                                   # mullions on +Y
        u = x0 + (x1 - x0) * i / nx
        box(u - 0.05, y1, z0, u + 0.05, y1 + 0.05, z1, fm)
    nz = max(1, int((z1 - z0) / row + 0.5))
    for k in range(nz + 1):                                   # transoms
        zz = z0 + (z1 - z0) * k / nz
        box(x1, y0, zz - 0.04, x1 + 0.06, y1 + 0.06, zz + 0.04, fm)
        box(x0, y1, zz - 0.04, x1 + 0.06, y1 + 0.06, zz + 0.04, fm)
