"""Sawmill (lesozavod) and logging forest (lespromkhoz)."""
import math
from kit import box, cyl, cone, gable, mat, text, rod, limb, ball, mesh
from models.industry import (kind, gkind, beam, pipe, lattice, ribbon_windows, windows_on, gate, flat_roof, panel_wall,
                             stack, slogan, fence, _rand, _speckle, TILE,
                             CONC, CONC_D, RAW, SILICATE, BRICK, RUST, RUST_D, STEEL, STEEL_D, ROOF, SHIFER,
                             RED, WHITE, YELLOW)
from models.monuments import star

WOOD = "#7c6448"          # weathered boards
WOOD_D = "#5c4834"
LOG = "#946c40"
LOG_END = "#e0b070"
PLANK = "#b89c70"


def shifer_gable(x0, y0, x1, y1, z, h, along="y"):
    gable(x0, y0, x1, y1, z, h, mat(SHIFER, tex="roof"), along=along, over=0.5)


def log_stack(x0, y0, x1, y1, rows, r=0.32, along="y", seed=0, z0=0.0):
    """Round logs stacked in a pyramid; ends show light."""
    rnd = _rand(seed)
    bark, end = mat(LOG, tex="wood"), mat(LOG_END, tex="flat")
    if along == "y":
        w = x1 - x0
        for row in range(rows):
            n = int(w / (2 * r)) - row
            if n <= 0:
                break
            z = z0 + r + row * r * 1.72
            off = x0 + r + row * r + (w - (n + row) * 2 * r) / 2
            for i in range(n):
                x = off + i * 2 * r
                rr = r * (0.85 + rnd() * 0.3)
                ya, yb = y0 + rnd() * 0.4, y1 - rnd() * 0.4
                limb((x, ya, z), (x, yb, z), rr, rr, bark, n=8)
                limb((x, yb, z), (x, yb + 0.03, z), rr * 0.9, rr * 0.9, end, n=8)
    else:
        w = y1 - y0
        for row in range(rows):
            n = int(w / (2 * r)) - row
            if n <= 0:
                break
            z = z0 + r + row * r * 1.72
            off = y0 + r + row * r + (w - (n + row) * 2 * r) / 2
            for i in range(n):
                y = off + i * 2 * r
                rr = r * (0.85 + rnd() * 0.3)
                xa, xb = x0 + rnd() * 0.4, x1 - rnd() * 0.4
                limb((xa, y, z), (xb, y, z), rr, rr, bark, n=8)
                limb((xb, y, z), (xb + 0.03, y, z), rr * 0.9, rr * 0.9, end, n=8)


def plank_stack(x0, y0, x1, y1, h, along="y", roof=False):
    """Sawn timber stacked with spacers (air drying), optionally under a little shifer roof."""
    pm, sm = mat(PLANK, tex="wood"), mat(WOOD_D, tex="flat")
    box(x0, y0, 0, x1, y1, 0.3, mat(CONC_D, tex="panel"))
    z = 0.3
    while z < h:
        box(x0, y0, z, x1, y1, z + 0.32, pm)
        z += 0.32
        if along == "y":
            for k in range(4):
                yy = y0 + 0.2 + (y1 - y0 - 0.4) * k / 3
                box(x0, yy - 0.06, z, x1, yy + 0.06, z + 0.08, sm)
        else:
            for k in range(4):
                xx = x0 + 0.2 + (x1 - x0 - 0.4) * k / 3
                box(xx - 0.06, y0, z, xx + 0.06, y1, z + 0.08, sm)
        z += 0.08
    # plank ends darker lines on the visible faces
    if roof:
        for (px, py) in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
            box(px - 0.08, py - 0.08, 0, px + 0.08, py + 0.08, h + 0.8, mat(WOOD_D))
        gable(x0, y0, x1, y1, h + 0.8, 0.8, mat(SHIFER, tex="roof"), along=along, over=0.3)


# ---------------------------------------------------------------- sawmill

@kind
def saw_shed():
    """The saw frame shed: long open timber shed on a concrete plinth, shifer gable roof, a log
    conveyor running in from the yard, sawdust heap."""
    x0, y0, x1, y1 = 2.0, 0.6, 13.6, 15.4
    wm = mat(WOOD, tex="wood")
    box(x0, y0, 0, x1, y1, 0.8, mat(CONC_D, tex="panel"))
    # back wall closed, front half open on posts
    box(x0, y0, 0.8, x0 + 0.25, y1, 5.6, wm)
    box(x0, y0, 0.8, x1, y0 + 0.25, 5.6, wm)
    box(x0, y1 - 0.25, 0.8, x1, y1, 2.2, wm)              # low boarding on the +Y end
    for k in range(6):
        yy = y0 + 0.2 + k * (y1 - y0 - 0.4) / 5
        box(x1 - 0.25, yy - 0.15, 0.8, x1, yy + 0.15, 5.6, wm)
    box(x1 - 0.3, y0, 5.2, x1, y1, 5.6, wm)
    box(x0, y1 - 0.3, 5.2, x1, y1, 5.6, wm)
    # board seams on the back wall show through the open front
    for k in range(int((y1 - y0) / 0.6)):
        yy = y0 + k * 0.6
        box(x0 + 0.25, yy, 0.8, x0 + 0.28, yy + 0.04, 5.6, mat(WOOD_D, tex="flat"))
    shifer_gable(x0, y0, x1, y1, 5.6, 2.6, along="y")
    # the saw frame (lesopilnaya rama) inside: a heavy steel frame with flywheel
    fm = mat("#4c5c58", rough=0.6, metal=0.4, tex="metal")
    box(6.0, 6.5, 0.8, 9.0, 8.5, 4.2, fm)
    limb((9.2, 7.5, 2.2), (9.6, 7.5, 2.2), 1.3, 1.3, mat("#3c3c38", metal=0.5), n=16)
    # log on the feed conveyor, and the conveyor out to +Y
    beam((7.5, 0.0, 1.3), (7.5, 6.5, 1.3), 0.9, 0.25, mat(RUST_D, tex="metal"))
    limb((7.5, 1.0, 1.9), (7.5, 6.2, 1.9), 0.35, 0.33, mat(LOG, tex="wood"), n=8)
    beam((7.5, 8.5, 1.3), (7.5, 16.0, 1.3), 0.9, 0.25, mat(RUST_D, tex="metal"))
    for k in range(3):
        box(7.0, 9.5 + k * 1.6, 1.55, 8.0, 10.6 + k * 1.6, 1.65, mat(PLANK, tex="wood"))
    # sawdust heap outside the +X side
    from models.industry_coal import heap
    heap(14.8, 4.0, 1.6, 1.3, mat("#c0a070", tex="roof"), seed=3)


@kind
def drying_kilns():
    """Brick drying kilns with steel doors on rails, a stack of planks on a trolley in front."""
    x0, y0, x1, y1 = 0.8, 1.5, 9.5, 14.5
    box(x0, y0, 0, x1, y1, 5.4, mat("#9c6a54", tex="brick"))
    flat_roof(x0, y0, x1, y1, 5.4, parapet=0.4)
    # chamber doors on the +X face
    for k in range(3):
        u = y0 + 2.2 + k * 4.3
        box(x1, u - 1.7, 0.2, x1 + 0.12, u + 1.7, 4.0, mat("#6c7068", rough=0.6, metal=0.4, tex="metal"))
        box(x1 + 0.12, u - 1.7, 3.9, x1 + 0.5, u + 1.7, 4.2, mat(STEEL_D))
        for yy in (u - 1.0, u + 1.0):          # rails out of the chamber
            box(x1, yy - 0.06, 0, 16.0, yy + 0.06, 0.12, mat("#5c5c58", metal=0.6, tex="flat"))
    # fans and vents on the roof
    for k in range(3):
        u = y0 + 2.2 + k * 4.3
        cyl(4.5, u, 5.4, 6.6, 0.5, mat(STEEL, metal=0.4))
        cone(4.5, u, 6.6, 7.0, 0.65, mat(STEEL_D))
    # trolley with stacked planks waiting on the rails
    box(10.5, 9.0, 0.12, 14.5, 12.0, 0.5, mat(STEEL_D, metal=0.5))
    pm, sm = mat(PLANK, tex="wood"), mat(WOOD_D, tex="flat")
    z = 0.5
    while z < 2.9:
        box(10.6, 9.1, z, 14.4, 11.9, z + 0.3, pm)
        z += 0.3
        for k in range(4):
            xx = 10.8 + k * 1.1
            box(xx - 0.06, 9.1, z, xx + 0.06, 11.9, z + 0.08, sm)
        z += 0.08
    slogan("ЛЕС — СТРАНЕ!", "y", 0, y1, x0 + 0.6, x1 - 0.6, 3.6, h=1.1)


@kind
def sawmill_hall():
    """The main mill: brick hall with a sawdust boiler house, a tall brick chimney and the cyclone
    separators on their frame, the trademark of every Soviet sawmill."""
    x0, y0, x1, y1 = 1.5, 1.5, 14.5, 14.5
    box(x0, y0, 0, x1, 9.0, 7.0, mat("#8c5444", tex="brick"))
    gable(x0, y0, x1, 9.0, 7.0, 2.2, mat(SHIFER, tex="roof"), along="x", over=0.4)
    ribbon_windows("y", x0, y0, x1, 9.0, 3.0, 2.6, u0=2.2, u1=13.8)
    ribbon_windows("x", x0, y0, x1, 9.0, 3.0, 2.6, u0=2.2, u1=8.4)
    # boiler house on the +Y side, lower, with chimney
    box(x0, 9.0, 0, 9.0, y1, 5.0, mat("#8c5444", tex="brick"))
    flat_roof(x0, 9.0, 9.0, y1, 5.0, parapet=0.4)
    windows_on("y", x0, 9.0, 9.0, y1, 1.2, 1, 3, w=1.4, h=2.0, pitch=2.6)
    gate("y", 9.0, y1, 6.5, 0, 2.4, 2.8)
    stack(4.0, 11.5, 20.0, 0.9, 0.6, bands=False, m=mat("#7c4c3c", tex="brick"))
    # cyclones on a steel frame by the +X end of the boiler house
    fm = mat(RUST_D, rough=0.7, metal=0.3, tex="metal")
    lattice(10.0, 10.0, 13.6, 13.6, 0, 6.0, fm, t=0.1, step=3.0)
    box(9.8, 9.8, 6.0, 13.8, 13.8, 6.2, fm)
    # one squat cyclone on the frame: a short wide drum over its cone, the inlet duct from the hall,
    # the outlet pipe up, the rotary valve down into the bunker
    cm = mat("#9c9c94", rough=0.5, metal=0.4, tex="metal")
    cx, cy = 11.8, 11.8
    cyl(cx, cy, 8.6, 10.0, 1.3, cm, n=18)
    cyl(cx, cy, 6.4, 8.6, 0.3, cm, n=18, r1=1.3)
    cone(cx, cy, 10.0, 10.5, 1.32, mat("#8c8c84", metal=0.4, tex="metal"), n=18)
    cyl(cx, cy, 10.3, 11.2, 0.35, cm, n=10)
    box(cx - 0.35, cy - 0.35, 6.0, cx + 0.35, cy + 0.35, 6.5, mat(STEEL_D))
    beam((cx - 1.1, cy - 0.6, 9.0), (6.0, 6.0, 8.0), 0.7, 0.7, mat("#8c8c84", metal=0.4, tex="metal"))
    # sawdust bunker under the cyclones
    from models.industry_coal import heap
    heap(12.0, 12.0, 1.4, 1.0, mat("#c0a070", tex="roof"), seed=7)


@kind
def log_yard():
    """Round-log stacks under a gantry crane (kozlovoy kran) spanning the yard."""
    log_stack(1.0, 1.0, 6.0, 15.0, 6, seed=1)
    log_stack(9.0, 1.5, 14.0, 14.5, 5, seed=2)
    # gantry crane along x at y = 6: two legs on rails, a girder across
    cm = mat("#c8a030", rough=0.6, metal=0.3, tex="metal")
    gy = 7.2
    for yy in (gy - 0.6, gy + 0.6):
        box(0.0, yy - 0.05, 0, 16.0, yy + 0.05, 0.12, mat("#5c5c58", metal=0.6, tex="flat"))
    for xx in (1.0, 15.0):
        for yy in (gy - 0.6, gy + 0.6):
            limb((xx, yy, 0.3), (xx + (0.4 if xx < 8 else -0.4), gy, 9.0), 0.18, 0.15, cm, n=6, smooth=False)
        box(xx - 0.6, gy - 0.9, 0, xx + 0.6, gy + 0.9, 0.5, mat(STEEL_D, metal=0.4))
    lattice(0.6, gy - 0.5, 15.4, gy + 0.5, 9.0, 10.4, cm, t=0.1, step=1.4, faces="yY")
    box(9.0, gy - 0.8, 10.4, 11.0, gy + 0.8, 11.6, cm)                   # trolley
    box(7.8, gy - 0.7, 7.6, 9.0, gy + 0.7, 9.0, mat("#4c5060", tex="glass"))   # cab
    rod(10.0, gy, 10.4, 10.0, gy, 5.6, 0.03, mat("#202020", tex="flat"))
    limb((10.0, gy - 2.0, 5.4), (10.0, gy + 2.0, 5.4), 0.32, 0.3, mat(LOG, tex="wood"), n=8)


@kind
def plank_yard():
    """Sawn timber drying in stacks, two under shifer roofs."""
    plank_stack(1.0, 2.0, 5.0, 7.0, 2.6, along="y", roof=True)
    plank_stack(1.0, 9.0, 5.0, 14.0, 2.6, along="y", roof=True)
    plank_stack(7.5, 2.0, 10.5, 6.5, 2.0, along="x")
    plank_stack(7.5, 8.5, 10.5, 13.5, 2.4, along="x")
    plank_stack(12.5, 3.0, 15.0, 7.0, 1.6, along="y")
    # forklift (Lvov) with planks
    from models.industry_vehicles import put, lvov
    put(lvov, 13.0, 10.1, 0.0, 0.0)


# ---------------------------------------------------------------- forest

def ragged_cone(x, y, z0, z1, r, m, n=12, seed=0, droop=0.35):
    """A star-edged cone: alternate long and short rays give a branchy spruce tier; the tips droop."""
    rnd = _rand(seed)
    vs = []
    for i in range(n):
        a = 2 * math.pi * i / n + rnd() * 0.2
        rr = r * (1.0 if i % 2 == 0 else 0.55) * (0.85 + rnd() * 0.3)
        vs.append((x + rr * math.cos(a), y + rr * math.sin(a), z0 - (droop if i % 2 == 0 else 0.0)))
    vs.append((x, y, z1))
    faces = [(i, (i + 1) % n, n) for i in range(n)] + [tuple(range(n - 1, -1, -1))]
    ob = mesh(vs, faces, m, "tier")
    return ob


def spruce(x, y, h, seed=0, m=None):
    """The landscape's spruce (models/terrain_trees.py, through treeplace), h metres tall."""
    from models.industry_vehicles import tree
    tree(x, y, "spruce", h=h, seed=seed)


def birch(x, y, h, seed=0):
    """The landscape's birch, h metres tall."""
    from models.industry_vehicles import tree
    tree(x, y, "birch", h=h, seed=seed)


@kind
def forest_trees(age=3, seed=1):
    """Taiga: mostly spruce with some birches; age 0..3 grows them from saplings to mature forest."""
    rnd = _rand(seed * 13 + 1)
    hmax = (2.5, 6.0, 10.0, 14.0)[age]
    n = (14, 16, 18, 20)[age]
    pts = []
    tries = 0
    while len(pts) < n and tries < 400:
        tries += 1
        e = 0.3 + hmax * 0.21
        x, y = e + rnd() * (16 - 2 * e), e + rnd() * (16 - 2 * e)
        if all((x - a) ** 2 + (y - b) ** 2 > (2.6 if age >= 2 else 2.0) ** 2 for a, b in pts):
            pts.append((x, y))
    for i, (x, y) in enumerate(pts):
        h = hmax * (0.7 + rnd() * 0.3)
        if rnd() < 0.1:
            birch(x, y, h * 0.95, seed=i)
        else:
            spruce(x, y, h, seed=i)


@kind
def forest_felled():
    """A logging cut: stumps, slash, stacked logs ready for the lorries and a TDT-55 skidder."""
    rnd = _rand(5)
    for i in range(14):
        x, y = 0.8 + rnd() * 14.4, 0.8 + rnd() * 14.4
        cyl(x, y, 0, 0.4, 0.22, mat("#6c5438", tex="wood"), n=7)
        cyl(x, y, 0.4, 0.42, 0.2, mat("#b89c70", tex="flat"), n=7)
    for i in range(10):          # slash: branches on the ground
        x, y = 0.8 + rnd() * 14.4, 0.8 + rnd() * 14.4
        a = rnd() * math.pi
        rod(x, y, 0.1, x + 1.2 * math.cos(a), y + 1.2 * math.sin(a), 0.15, 0.06, mat("#4c4430", tex="flat"))
    log_stack(3.0, 4.0, 7.0, 13.0, 4, r=0.28, seed=4)
    log_stack(9.5, 8.0, 13.0, 14.0, 3, r=0.26, seed=6)
    # TDT-55 skidder dragging a hitch of logs
    from models.industry_vehicles import put, tdt55
    put(tdt55, 12.6, 2.2, 0.0, 0.0)


@gkind
def forest_floor():
    from models.industry import ground
    ground(style="forest", seed=4)
