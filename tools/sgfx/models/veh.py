"""Soviet road vehicles. build(kind=..., load=...).

Every vehicle is centred on the world origin and drives towards +X; render.py rotates it
for the eight directions. All sides are modelled (vehicles turn). Main paint is magenta,
which palettize.py turns into the owner's company colour. Heights are exaggerated like
OpenTTD's own vehicles.

buses:  zis155 (1950s rounded city bus), liaz677 (1970s bus), ikarus260 (rigid Ikarus)
lorries: see trucks.py (zil130 and friends); build() passes those kinds on.
"""
import kit
from models import vparts
from kit import box, mat
from models.vparts import (CC, CREAM, WHITE, RUBBER, LAMP, TAIL, AMBER, arch, axle, both, grille_x, headlamp,
                           loft, louvres, m_cc, m_chrome, m_glass, m_trim, pane, plate, rect_lamp, sbox,
                           tail_lamps)


# ---------------------------------------------------------------- bus fittings

def glazing(xs, z0, z1, b, doors=(), vent=True, pillar=None, t=0.07):
    """Side windows between the pillar positions xs (rear to front) on both sides; panes that
    overlap a door on the right (-Y) side are left out. pillar: material of the posts."""
    pm = pillar or mat(RUBBER, 0.6, tex="flat")
    for s in (1, -1):
        for xa, xb in zip(xs, xs[1:]):
            if s < 0 and any(xa < d1 and xb > d0 for d0, d1 in doors):
                continue
            pane(xa + t, xb - t, z0, z1, s, b, vent=vent and xb - xa > 0.9)
        for x in xs:
            if s < 0 and any(d0 - 0.05 < x < d1 + 0.05 for d0, d1 in doors):
                continue
            sbox(x - t, x + t, s, b, b + 0.03, z0 - 0.02, z1 + 0.02, pm)


def door(x0, x1, z0, z1, b, leaves=2, sill=None):
    """Folding passenger door on the right side: dark frame, glass leaves, a rail across."""
    s = -1
    sbox(x0, x1, s, b, b + 0.02, z0, z1, mat("#121212", tex="flat"))
    n = leaves
    w = (x1 - x0) / n
    for i in range(n):
        a, c = x0 + i * w + 0.05, x0 + (i + 1) * w - 0.05
        sbox(a, c, s, b + 0.02, b + 0.04, z0 + 0.12, z1 - 0.06, m_glass())
        if sill:
            sbox(a, c, s, b + 0.04, b + 0.055, sill - 0.03, sill + 0.03, mat("#9a9a94", 0.4, 0.5, tex="flat"))
    for i in range(1, n):
        x = x0 + i * w
        sbox(x - 0.03, x + 0.03, s, b + 0.02, b + 0.05, z0, z1, mat(RUBBER, tex="flat"))


def roof_hatch(x, y, z, l=0.75, w=0.7, h=0.1, col="#b4b4ac"):
    box(x - l / 2 - 0.08, y - w / 2 - 0.08, z - 0.02, x + l / 2 + 0.08, y + w / 2 + 0.08, z + 0.03, m_trim())
    box(x - l / 2, y - w / 2, z, x + l / 2, y + w / 2, z + h, mat(col, 0.6))
    box(x - l / 2 + 0.08, y - w / 2 + 0.08, z + h, x + l / 2 - 0.08, y + w / 2 - 0.08, z + h + 0.04,
        mat("#5a6068", 0.3, tex="flat"))


def route_board(x, z, hw, hh=0.14):
    """Destination board behind the windscreen top: black with a lit white strip."""
    box(x - 0.03, -hw, z - hh, x + 0.02, hw, z + hh, mat("#101010", tex="flat"))
    box(x + 0.02, -hw + 0.08, z - hh * 0.5, x + 0.04, hw - 0.08, z + hh * 0.5,
        mat("#f4f0dc", 0.5, emit=0.6, tex="flat"))


def bus_mirrors(xf, b, z, arm=0.3):
    """Rabbit-ear mirrors on stalks forward of the front corners."""
    m = mat(RUBBER, 0.5, tex="flat")
    for s in (1, -1):
        sbox(xf - 0.3, xf + 0.25, s, b - 0.1, b - 0.05, z - 0.03, z + 0.03, m)
        sbox(xf + 0.2, xf + 0.26, s, b - 0.1, b + arm, z - 0.03, z + 0.03, m)
        sbox(xf + 0.2, xf + 0.3, s, b + arm - 0.08, b + arm + 0.06, z - 0.55, z - 0.02, m)


def wipers(x, z, hw):
    m = mat("#0c0c0c", tex="flat")
    for y in (-hw * 0.5, hw * 0.5):
        box(x, y - 0.35, z, x + 0.03, y + 0.35, z + 0.04, m)


def arches(xs, r, b, y=None):
    for x in xs:
        both(lambda s: arch(x, r, s, b if y is None else y))


# ---------------------------------------------------------------- buses

def zis155():
    """ZIS-155 (1949-57): short, bulbous, two-tone with a cream sweep and cream top, chrome grille."""
    xf, xr, b = 4.4, -4.4, 1.25
    cc, cr, tr = m_cc(), mat(CREAM, 0.6), m_trim()
    dark = mat(RUBBER, 0.7, tex="flat")
    levels = [(0.45, xf - 0.25, xr + 0.15, b - 0.05, 1.0, 0.9),
              (0.75, xf, xr, b, 1.15, 1.0),
              (1.30, xf, xr, b, 1.15, 1.0),
              (1.65, xf, xr, b, 1.15, 1.0),
              (1.95, xf - 0.05, xr + 0.05, b, 1.15, 1.0),
              (3.05, xf - 0.35, xr + 0.25, b - 0.06, 1.2, 1.05),
              (3.35, xf - 0.6, xr + 0.5, b - 0.2, 1.1, 1.0),
              (3.55, xf - 1.0, xr + 0.9, b - 0.55, 0.7, 0.45)]
    loft(levels, [cc, cc, tr, cr, dark, cr, cr, cr], n=6)    # cream top, as most ZIS-155s were
    fr, ra = 2.8, -2.1
    doors = [(1.45, 2.2), (-3.4, -2.55)]
    glazing([-3.35, -2.5, -1.55, -0.6, 0.35, 1.3, 2.25, 3.15], 2.0, 3.0, b - 0.02, doors)
    for d0, d1 in doors:
        door(d0, d1, 0.5, 3.0, b - 0.01, leaves=2)
    arches([fr, ra], 0.5, b - 0.01)
    axle(fr, b + 0.02); axle(ra, b + 0.02, dual=True)
    # front: tall chrome grille between round lamps, split windscreen, route board
    xfr = xf - 0.02
    grille_x(xfr - 0.05, -0.55, 0.55, 0.55, 1.35, 9, vertical=True, m_frame=m_chrome())
    for s in (1, -1):
        headlamp(xfr - 0.25, s * (b - 0.38), 1.05, r=0.15)
        rect_lamp(xfr - 0.3, s * (b - 0.35), 0.7, 0.07, 0.05, AMBER, 1.0)
    box(xfr - 0.08, -0.05, 1.98, xfr + 0.02, 0.05, 3.02, dark)          # windscreen divider
    route_board(xf - 0.32, 2.88, 0.75, 0.12)
    wipers(xf - 0.08, 2.0, b - 0.3)
    vparts.acyl("y", (xf - 0.05, 0.53), -b + 0.2, b - 0.2, 0.09, m_chrome(), n=8)       # bumper: a round bar
    for y in (-0.6, 0.6):
        box(xf - 0.3, y - 0.05, 0.47, xf - 0.05, y + 0.05, 0.58, mat(RUBBER, 0.6, tex="flat"))
    plate(xf + 0.1, 0.52, face=1)
    bus_mirrors(xf - 0.7, b, 2.75, arm=0.25)
    # rear: engine louvres, lamps, bumper, roof hatches
    for s in (1, -1):
        louvres(-4.15, -3.55, 0.85, 1.25, s, b - 0.06, n=4)
    tail_lamps(xr + 0.25, b - 0.15, 1.1, hw=0.08, hh=0.08, inset=0.35)
    vparts.acyl("y", (xr + 0.08, 0.53), -b + 0.25, b - 0.25, 0.09, m_chrome(), n=8)
    plate(xr - 0.08, 0.85, face=-1)
    roof_hatch(1.0, 0, 3.53, col=CREAM); roof_hatch(-1.6, 0, 3.53, col=CREAM)
    # a chrome spear along the side above the skirt
    for s in (1, -1):
        sbox(-3.3, 3.2, s, b, b + 0.03, 0.92, 0.97, m_chrome())


def liaz677():
    """LiAZ-677 (1967-94): slab sides, big windows, a light band below them, the
    roof-edge skylights. Light areas never touch the magenta directly: mixed pixels would
    turn lavender, so a dark rubber line sits between."""
    xf, xr, b = 4.7, -4.7, 1.25
    cc, cr, tr = m_cc(), mat(CREAM, 0.6), m_trim()
    dark = mat(RUBBER, 0.7, tex="flat")
    levels = [(0.40, xf - 0.05, xr + 0.05, b, 0.45, 0.4),
              (1.05, xf, xr, b, 0.5, 0.45),
              (1.40, xf, xr, b, 0.5, 0.45),
              (1.82, xf, xr, b, 0.5, 0.45),
              (3.12, xf - 0.05, xr, b - 0.04, 0.5, 0.45),
              (3.38, xf - 0.1, xr + 0.05, b - 0.08, 0.5, 0.45),
              (3.62, xf - 0.3, xr + 0.25, b - 0.3, 0.45, 0.4)]
    loft(levels, [cc, tr, cr, dark, cc, cc, cc], n=4)
    fr, ra = 2.55, -2.25
    doors = [(3.2, 4.35), (-1.7, -0.45)]
    glazing([-4.45, -3.3, -2.15, -1.7, -0.45, 0.6, 1.65, 2.7, 3.2], 1.88, 3.08, b - 0.02, doors,
            pillar=mat(CC, 0.5))
    for d0, d1 in doors:
        door(d0, d1, 0.45, 3.08, b - 0.01, leaves=2, sill=1.62)
    # roof-edge skylights (the LiAZ's trademark)
    for s in (1, -1):
        for x0 in (-3.6, -2.35, -1.1, 0.15, 1.4, 2.65):
            sbox(x0, x0 + 1.0, s, b - 0.2, b - 0.05, 3.2, 3.34, m_glass())
    arches([fr, ra], 0.5, b)
    axle(fr, b + 0.02); axle(ra, b + 0.02, dual=True)
    # front
    for s in (1, -1):
        headlamp(xf - 0.02, s * (b - 0.35), 0.78, r=0.13)
        rect_lamp(xf - 0.02, s * (b - 0.35), 1.08, 0.08, 0.05, AMBER, 1.0)
    grille_x(xf - 0.01, -0.5, 0.5, 0.6, 0.95, 4, m_frame=m_chrome())
    box(xf - 0.06, -0.05, 1.85, xf + 0.03, 0.05, 3.1, dark)            # windscreen divider
    route_board(xf - 0.12, 2.95, 0.85, 0.11)
    wipers(xf - 0.02, 1.9, b - 0.3)
    box(xf - 0.1, -b + 0.02, 0.38, xf + 0.1, b - 0.02, 0.62, mat("#3a3a3a", 0.5))   # bumper
    plate(xf + 0.1, 0.5, face=1)
    bus_mirrors(xf, b, 2.85)
    # rear
    tail_lamps(xr + 0.04, b, 1.0, hw=0.09, hh=0.1, inset=0.25)
    box(xr - 0.1, -b + 0.02, 0.38, xr + 0.1, b - 0.02, 0.6, mat("#3a3a3a", 0.5))
    plate(xr - 0.02, 0.9, face=-1)
    box(xr - 0.02, -0.6, 2.95, xr + 0.02, 0.6, 3.15, mat("#101010", tex="flat"))     # rear route number
    roof_hatch(1.4, 0, 3.6); roof_hatch(-1.8, 0, 3.6)


def ikarus260():
    """Ikarus 260 (1971-2002): flat front and sides, huge windows, three double doors,
    white top half, black front panel with square lamps."""
    xf, xr, b = 4.9, -4.9, 1.25
    cc, wh, tr = m_cc(), mat(WHITE, 0.6), m_trim()
    dark = mat(RUBBER, 0.7, tex="flat")
    levels = [(0.40, xf, xr, b, 0.2, 0.2),
              (1.42, xf, xr, b, 0.22, 0.2),
              (1.50, xf, xr, b, 0.22, 0.2),
              (3.15, xf, xr, b, 0.22, 0.2),
              (3.45, xf, xr, b, 0.22, 0.2),
              (3.50, xf - 0.05, xr + 0.05, b - 0.05, 0.2, 0.2)]
    loft(levels, [cc, tr, dark, wh, wh, wh], n=3)       # body colour up to the windows, white above
    fr, ra = 2.45, -2.6
    doors = [(3.3, 4.6), (-0.35, 0.95), (-4.6, -3.35)]
    glazing([-4.6, -3.35, -2.25, -1.3, -0.35, 0.95, 1.9, 2.8, 3.3, 4.6], 1.55, 3.1, b, doors)
    for d0, d1 in doors:
        door(d0, d1, 0.42, 3.1, b, leaves=2, sill=1.45)
    arches([fr, ra], 0.5, b)
    axle(fr, b + 0.02); axle(ra, b + 0.02, dual=True)
    # front: black panel, paired square lamps, big screen with a route box above
    box(xf, -b + 0.08, 0.55, xf + 0.03, b - 0.08, 1.4, mat("#161616", 0.5, tex="flat"))
    for s in (1, -1):
        rect_lamp(xf + 0.03, s * (b - 0.32), 0.95, 0.15, 0.11, LAMP, 2.0)
        rect_lamp(xf + 0.03, s * (b - 0.62), 0.95, 0.1, 0.11, LAMP, 2.0)
        rect_lamp(xf + 0.03, s * (b - 0.32), 0.7, 0.12, 0.05, AMBER, 1.0)
    grille_x(xf + 0.03, -0.35, 0.35, 0.7, 1.25, 5, m_bar=mat("#4a4a4a", tex="flat"))
    box(xf - 0.02, -0.05, 1.5, xf + 0.04, 0.05, 3.15, dark)
    route_board(xf - 0.03, 3.3, 1.0, 0.12)
    wipers(xf + 0.01, 1.55, b - 0.3)
    box(xf - 0.05, -b + 0.02, 0.36, xf + 0.15, b - 0.02, 0.58, mat("#2a2a2a", 0.5))
    plate(xf + 0.15, 0.47, face=1)
    bus_mirrors(xf, b, 3.0)
    # rear: vertical lamp clusters, engine grille, window
    for s in (1, -1):
        y = s * (b - 0.16)
        rect_lamp(xr, y, 0.85, 0.1, 0.18, TAIL, 0.6, face=-1)
        rect_lamp(xr, y, 1.2, 0.1, 0.12, AMBER, 0.6, face=-1)
    box(xr - 0.03, -0.75, 0.6, xr, 0.75, 1.3, mat("#1c1c1c", tex="flat"))
    for i in range(5):
        z = 0.7 + i * 0.13
        box(xr - 0.05, -0.7, z, xr - 0.02, 0.7, z + 0.05, mat("#4a4a4a", tex="flat"))
    box(xr - 0.1, -b + 0.02, 0.36, xr + 0.05, b - 0.02, 0.55, mat("#2a2a2a", 0.5))
    plate(xr - 0.03, 1.42, face=-1)
    # roof: the white hatches and a long vent
    roof_hatch(2.0, 0, 3.48, col="#e8e8e0"); roof_hatch(-0.8, 0, 3.48, col="#e8e8e0")
    box(-4.4, -0.7, 3.48, -3.0, 0.7, 3.66, mat("#b8b8b8"))
    louvres(-4.35, -3.05, 3.5, 3.64, 1, 0.7, n=3)
    louvres(-4.35, -3.05, 3.5, 3.64, -1, 0.7, n=3)


BUSES = {"zis155": zis155, "liaz677": liaz677, "ikarus260": ikarus260}


def build(kind="zis155", **kw):
    """Vehicle loads (coal, ore, gravel) come out as faceted lumps here; the flag is reset afterwards
    so other models in the same Blender process (industry_vehicles) keep their smooth heaps."""
    from models import trucks
    trucks.CHUNKY[0] = True
    try:
        return _build(kind=kind, **kw)
    finally:
        trucks.CHUNKY[0] = False


def _build(kind="zis155", **kw):
    vparts._pane_n[0] = 0                  # same pane colours in every direction
    if kind in BUSES:
        BUSES[kind]()
    else:
        from models import trucks
        trucks.build(kind, **kw)
