"""Soviet rolling stock: shared parts, freight wagons and coaches. build(kind=..., dir=..., load=...).

A train vehicle is 8 OpenTTD units long (half a tile = 8 m here). Built driving towards +X,
centred on the origin, rail head at z = 0. OpenTTD places the vehicles of a train 8 units
apart along the track in every direction, so on diagonal track (N, E, S, W views) they are
sqrt(2) further apart on screen; build() stretches the model along its length for those views
(like OpenGFX's own 32 px diagonal sprites).
Soviet stock has central SA-3 automatic couplers, no side buffers.
Locomotives: rail_loco.py; monorail and maglev: rail_future.py.
"""
import math
import bpy
from mathutils import Matrix
import kit
from kit import box, mat
from models import vparts
from models.vparts import CC, RUBBER, LAMP, TAIL, acyl, arc, m_cc, m_glass, pane, prism, sbox

HL = 3.85            # half length over the body ends (couplers reach 4.0)
B = 1.32             # half width of a body
ZF = 1.15            # top of the underframe / floor
GREEN = "#3a9c42"    # coach green
ROOFG = "#464844"
BOGIE = "#3a3a36"
FRAME = "#2a2a28"
GEAR = ["bogie"]     # "skirt": monorail/maglev wagons (rail_future.py) get no bogies or steps


def dark(c="#141414"):
    return mat(c, 0.8, tex="flat")


def m_frame():
    return mat(FRAME, 0.7)


# ---------------------------------------------------------------- running gear

def wheelset(x, r=0.42, gauge=0.76, spokes=False, col="#3a3a36", rim="#8a8a84"):
    """A wheelset: a bright worn tyre round dark wheel discs (the rim catches the light at 4x), axle."""
    tyre = mat("#8e8e88", 0.35, 0.7, tex="flat")
    disc = mat(col, 0.6, 0.3)
    for s in (1, -1):
        acyl("y", (x, r), s * gauge - 0.07, s * gauge + 0.07, r, tyre, n=16, name="wheel")
        for f in (1, -1):
            yf = s * gauge + f * 0.07
            acyl("y", (x, r), min(yf, yf + f * 0.006), max(yf, yf + f * 0.006), r * 0.86, disc, n=16)
        acyl("y", (x, r), s * (gauge + 0.07) - 0.005, s * (gauge + 0.07) + 0.012, r * 0.3, mat(rim, 0.5, 0.4, tex="flat"),
             n=10)
    acyl("y", (x, r), -gauge, gauge, 0.07, dark("#202020"), n=6)


def bogie(x, wb=1.85, r=0.42, b=1.06, col=BOGIE, springs=True):
    """Two-axle bogie (TsNII-Kh3 for wagons, KVZ for coaches): cast side frames out at the axle
    boxes (where the body side can't hide them) with a window for the coil-spring nest in the
    middle, a brake beam between the wheels."""
    if GEAR[0] == "skirt":
        return
    m = mat(col, 0.7)
    hi_m = mat("#5a5a54", 0.6)
    for xa in (x - wb / 2, x + wb / 2):
        wheelset(xa, r)
    for s in (1, -1):
        lo, hi = (b - 0.12, b) if s > 0 else (-b, -b + 0.12)
        # side frame: top chord over the axle boxes, a bottom chord sagging under the springs
        top = [(x - wb / 2 - 0.32, r + 0.12), (x + wb / 2 + 0.32, r + 0.12), (x + wb / 2 + 0.25, r + 0.36),
               (x - wb / 2 - 0.25, r + 0.36)]
        prism("y", top, lo, hi, m, "sideframe")
        for k in (1, -1):
            low = [(x + k * (wb / 2 - 0.05), r + 0.14), (x + k * 0.36, r - 0.16), (x + k * 0.2, r - 0.16),
                   (x + k * 0.2, r - 0.02), (x + k * 0.3, r - 0.02), (x + k * (wb / 2 - 0.25), r + 0.14)]
            low = low if k > 0 else [(px, pz) for px, pz in reversed(low)]
            prism("y", low, lo, hi, m, "sideframe")
        sbox(x - 0.36, x + 0.36, s, b - 0.12, b, r - 0.2, r - 0.08, m)             # spring plank under the window
        sbox(x - 0.25, x + 0.25, s, b - 0.1, b - 0.06, r - 0.08, r + 0.14, dark("#101010"))   # window
        for xa in (x - wb / 2, x + wb / 2):
            sbox(xa - 0.17, xa + 0.17, s, b, b + 0.07, r - 0.16, r + 0.16, hi_m)        # axle box
            sbox(xa - 0.12, xa + 0.12, s, b + 0.07, b + 0.09, r - 0.1, r + 0.1, mat("#6a6a64", 0.5, 0.3))
        if springs:
            for k in (-0.14, 0, 0.14):
                acyl("z", (x + k, s * (b - 0.04)), r - 0.08, r + 0.14, 0.055, mat("#7a7a72", 0.5, 0.4), n=6)
        # brake beam / shoes between the wheels
        sbox(x - 0.04, x + 0.04, s, 0.84, b - 0.12, r - 0.05, r + 0.05, dark("#1e1e1c"))
    box(x - 0.25, -b, r + 0.3, x + 0.25, b, r + 0.5, m)        # bolster


def coupler(hl=HL, z=0.95):
    """SA-3 couplers and end beams at both ends."""
    for s in (1, -1):
        x0, x1 = (hl, hl + 0.2) if s > 0 else (-hl - 0.2, -hl)
        box(x0, -0.14, z - 0.12, x1, 0.14, z + 0.1, dark("#202020"))
        box(min(x0, x1) + (0.12 if s > 0 else 0), -0.22, z - 0.16, max(x0, x1) - (0 if s > 0 else 0.12), 0.22, z + 0.14,
            dark("#262626"))
        # cut lever across the end
        box(x0, -B + 0.1, z + 0.3, x1 - 0.12 * s if s > 0 else x1, B - 0.1, z + 0.34, dark("#3a3a38"))


def underframe(hl=HL, b=B, z1=ZF, h=0.32, col=None, cc=False):
    """Sole bars and centre sill; cc paints the sole bars in company colour (freight wagons)."""
    sm = m_cc() if cc else (col or m_frame())
    box(-hl, -b + 0.05, z1 - h, hl, b - 0.05, z1, m_frame())
    for s in (1, -1):
        sbox(-hl, hl, s, b - 0.08, b + 0.02, z1 - h, z1, sm)
    for s in (1, -1):
        box(s * hl - 0.12, -b, z1 - h - 0.05, s * hl + 0.12, b, z1, m_frame())       # end beams


def end_steps(hl=HL, b=B, z1=ZF):
    m = dark("#2a2a28")
    for sx in (1, -1):
        for s in (1, -1):
            x0 = sx * hl - (0.35 if sx > 0 else -0.05)
            sbox(x0, x0 + 0.3, s, b - 0.05, b + 0.05, z1 - 0.62, z1 - 0.56, m)
            sbox(x0, x0 + 0.03, s, b, b + 0.05, z1 - 0.62, z1, m)
            sbox(x0 + 0.27, x0 + 0.3, s, b, b + 0.05, z1 - 0.62, z1, m)


def running_gear(hl=HL, bogie_x=2.45, wb=1.7, r=0.4, steps=True):
    bogie(bogie_x, wb, r)
    bogie(-bogie_x, wb, r)
    coupler(hl)
    if steps and GEAR[0] != "skirt":
        end_steps(hl)


# ---------------------------------------------------------------- shapes

def roof_profile(b, zs, zt, n=10):
    """Cross section (y, z) of an arched roof from the eaves at zs to the crown zt."""
    return [(b * math.cos(math.pi * i / n), zs + (zt - zs) * math.sin(math.pi * i / n)) for i in range(n + 1)]


def arched_roof(x0, x1, b, zs, zt, m, over=0.06):
    pts = roof_profile(b + over, zs, zt)
    return prism("x", pts, x0, x1, m, "roof")


def ribs_side(x0, x1, z0, z1, n, s, y, m, w=0.07):
    for i in range(n):
        x = x0 + (x1 - x0) * (i + 0.5) / n
        sbox(x - w / 2, x + w / 2, s, y, y + 0.05, z0, z1, m)


def ribs_end(z0, z1, b, m, hl=HL, n=2):
    for sx in (1, -1):
        for i in range(n):
            y = -b + 2 * b * (i + 1) / (n + 1)
            x0, x1 = (hl, hl + 0.05) if sx > 0 else (-hl - 0.05, -hl)
            box(x0, y - 0.05, z0, x1, y + 0.05, z1, m)


def star(x, y, z, r, m, face=1, depth=0.03):
    """A five-pointed star on a face looking towards face*X (y, z centre)."""
    pts = []
    for i in range(10):
        a = math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.4
        pts.append((y + rr * math.cos(a) * face, z + rr * math.sin(a)))
    a0, a1 = (x, x + depth) if face > 0 else (x - depth, x)
    return prism("x", pts, a0, a1, m, "star")


def star_side(x, s, y, z, r, m, depth=0.02):
    """A star on a side face at |y| = y (s = side)."""
    pts = []
    for i in range(10):
        a = math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.4
        pts.append((x + rr * math.cos(a), z + rr * math.sin(a)))
    lo, hi = (y, y + depth) if s > 0 else (-y - depth, -y)
    return prism("y", pts, lo, hi, m, "star")


# ---------------------------------------------------------------- coaches

def coach(kind="pass"):
    """Soviet all-steel coach (TsMV/Ammendorf style): green, grey arched roof, a company-colour
    band under the windows; vestibules with doors at both ends. kind: pass, mail, armour."""
    hl, b = HL, B - 0.12             # a little narrower and taller than freight: the sides show at 1x
    zt, zr = 3.45, 3.78
    body_col = {"pass": GREEN, "mail": "#2e7a40", "armour": "#5e6a54"}[kind]
    body = mat(body_col, 0.55, tex="flat")      # flat: painted steel keeps its green at 1x
    underframe(hl, b, ZF, col=mat("#262624", 0.7))
    box(-hl, -b, ZF, hl, b, zt, body)
    arched_roof(-hl - 0.02, hl + 0.02, b, zt, zr, mat(ROOFG, 0.8, tex="metal"))
    # gangway bellows at the ends
    for sx in (1, -1):
        x0, x1 = (hl, hl + 0.14) if sx > 0 else (-hl - 0.14, -hl)
        box(x0, -0.55, ZF + 0.1, x1, 0.55, zt - 0.05, dark("#1a1a1a"))
    cc = m_cc()
    rub = dark("#161616")
    for s in (1, -1):
        y = b
        # company-colour band with dark lines either side (no lavender seams)
        sbox(-hl, hl, s, y, y + 0.012, 1.9, 2.14, rub)
        sbox(-hl, hl, s, y, y + 0.022, 1.93, 2.11, cc)
        sbox(-hl, hl, s, y, y + 0.012, 3.14, 3.2, rub)          # rain strip
        if kind == "pass":
            n = 6
            x0, x1 = -hl + 0.85, hl - 0.85
            step = (x1 - x0) / n
            for i in range(n):
                c = x0 + step * (i + 0.5)
                pane(c - 0.36, c + 0.36, 2.3, 3.02, s, y, vent=True, frame=0.04)
            for sx in (1, -1):                                   # vestibule doors
                xd = sx * (hl - 0.42)
                vparts.outline(xd - 0.3, xd + 0.3, ZF + 0.05, 2.95, s, y)
                pane(xd - 0.18, xd + 0.18, 2.25, 2.8, s, y + 0.005)
        elif kind == "mail":
            for c in (-2.4, -1.4, 1.4, 2.4):
                pane(c - 0.28, c + 0.28, 2.35, 2.85, s, y, frame=0.04)
            for c in (0.0,):                                       # wide loading door
                vparts.outline(c - 0.6, c + 0.6, ZF + 0.08, 2.95, s, y)
                sbox(c - 0.5, c + 0.5, s, y, y + 0.03, 1.5, 1.62, dark("#d8d4c4"))     # "ПОЧТА" plate
                sbox(c - 0.45, c + 0.45, s, y + 0.03, y + 0.04, 1.53, 1.59, dark("#3a3a3a"))
            for sx in (1, -1):
                xd = sx * (hl - 0.42)
                vparts.outline(xd - 0.3, xd + 0.3, ZF + 0.05, 2.95, s, y)
        else:   # armour: blank steel sides, two tiny barred windows, rivet strips
            for c in (-2.2, 2.2):
                pane(c - 0.2, c + 0.2, 2.45, 2.75, s, y, frame=0.05)
                for k in (-0.1, 0.0, 0.1):
                    sbox(c + k - 0.015, c + k + 0.015, s, y + 0.02, y + 0.05, 2.45, 2.75, dark("#2a2a2a"))
            for z in (1.35, 2.6):
                sbox(-hl, hl, s, y, y + 0.02, z, z + 0.04, mat("#3a4038", 0.6))
            for x in (-hl + 0.05, -1.3, 1.3, hl - 0.05):
                sbox(x - 0.03, x + 0.03, s, y, y + 0.02, ZF, zt, mat("#3a4038", 0.6))
            vparts.outline(-0.5, 0.5, ZF + 0.08, 2.8, s, y)
    # roof: vents along the crown, an end ladder on the armour car
    for x in (-2.6, -1.3, 0.0, 1.3, 2.6):
        acyl("z", (x, 0), zr - 0.05, zr + 0.14, 0.13, mat("#585a56", 0.6), n=8)
    if kind == "armour":
        box(-1.0, -0.6, zr - 0.04, 1.0, 0.6, zr + 0.1, mat("#3a4038", 0.6))
    # underfloor equipment: battery boxes, generator
    box(-1.3, -1.0, ZF - 0.75, 1.0, 1.0, ZF - 0.32, dark("#1e1e1c"))
    acyl("y", (1.5, ZF - 0.55), -0.5, 0.5, 0.22, dark("#242422"), n=8)
    running_gear(hl, 2.65, 1.7, 0.4)


# ---------------------------------------------------------------- freight wagons

def boxcar(kind="goods", load=False):
    """Covered goods wagon (4-axle krytyy vagon): brown steel sides with vertical ribs, sliding
    door on rails, arched roof. kind livestock: wooden slatted sides with gaps, cattle inside."""
    hl, b = HL, B
    zt, zr = 3.05, 3.45
    underframe(hl, b, ZF, cc=True)
    if kind == "goods":
        body = mat("#6e3e2c", 0.75, tex="metal")
        rib = mat("#5e3424", 0.75)
        box(-hl, -b, ZF, hl, b, zt, body)
        for s in (1, -1):
            ribs_side(-hl, -0.85, ZF, zt, 4, s, b, rib)
            ribs_side(0.85, hl, ZF, zt, 4, s, b, rib)
            sbox(-0.8, 0.8, s, b + 0.02, b + 0.08, ZF + 0.05, zt - 0.08, mat("#643828", 0.75, tex="metal"))   # door
            sbox(-0.04, 0.04, s, b + 0.08, b + 0.1, ZF + 0.05, zt - 0.08, dark())
            for z in (ZF + 0.6, 2.4):
                sbox(-0.75, 0.75, s, b + 0.08, b + 0.1, z, z + 0.05, rib)
            sbox(-1.7, 1.7, s, b + 0.02, b + 0.12, zt - 0.06, zt, dark("#2a2a28"))            # door rail
            sbox(-1.7, 1.7, s, b + 0.02, b + 0.08, ZF + 0.0, ZF + 0.05, dark("#2a2a28"))
            for x in (-2.6, 2.6):                                                               # vent hatches
                sbox(x - 0.3, x + 0.3, s, b + 0.02, b + 0.05, zt - 0.55, zt - 0.25, mat("#5a3222", 0.75))
            # white stencil block
            sbox(-3.4, -2.9, s, b + 0.05, b + 0.06, 1.5, 1.8, dark("#cfcfc4"))
        ribs_end(ZF, zt, b, rib, hl)
        arched_roof(-hl - 0.03, hl + 0.03, b, zt, zr, mat("#5e5a56", 0.8, tex="metal"))
    else:
        wood = mat("#7a6046", 0.85, tex="wood")
        post = mat("#3a2a22", 0.7)
        box(-hl + 0.05, -b + 0.1, ZF, hl - 0.05, b - 0.1, zt, dark("#100c0a"))        # dark inside
        k = 0
        x = -hl + 0.9
        while x < hl - 0.6:
            for yy in (-0.55, 0.55):
                kit_cow(x, yy, ZF, k, 1 if k % 3 else -1)
                k += 1
            x += 1.3
        for s in (1, -1):
            for j in range(6):
                z = ZF + 0.08 + j * (zt - ZF - 0.1) / 6
                sbox(-hl, hl, s, b - 0.06, b, z, z + 0.2, wood)
            for x in [-hl + i * (2 * hl) / 6 for i in range(7)]:
                sbox(x - 0.06, x + 0.06, s, b, b + 0.05, ZF, zt, post)
            sbox(-hl, hl, s, b, b + 0.05, zt - 0.08, zt, post)
        for sx in (1, -1):
            x0, x1 = (hl - 0.1, hl) if sx > 0 else (-hl, -hl + 0.1)
            box(x0, -b, ZF, x1, b, zt, mat("#6a5038", 0.85, tex="wood"))
        arched_roof(-hl - 0.03, hl + 0.03, b, zt, zr - 0.05, mat("#56524c", 0.8, tex="metal"))
    for x in (-hl + 0.5, hl - 0.5):                                                    # roof walk ends
        box(x - 0.2, -0.3, zr - 0.03, x + 0.2, 0.3, zr + 0.03, dark("#3a3a38"))
    running_gear(hl, 2.6, 1.7, 0.42)


def kit_cow(x, y, z, k, face):
    from models import trucks
    trucks.cow(x, y, z + 0.05, k, face)


def gondola(load=None):
    """Open gondola (4-axle poluvagon): steel box with outside stakes, end doors; load is a coal
    or ore heap above the rim."""
    hl, b = HL, B
    zt = 2.75
    steel = mat("#7a6c60", 0.75, tex="metal")
    rib = mat("#5a4e44", 0.75)
    underframe(hl, b, ZF, cc=True)
    box(-hl, -b, ZF, hl, b, ZF + 0.12, steel)
    for s in (1, -1):
        sbox(-hl, hl, s, b - 0.1, b, ZF, zt, steel)
        ribs_side(-hl, hl, ZF, zt - 0.08, 8, s, b, rib, w=0.09)
        sbox(-hl, hl, s, b - 0.1, b + 0.08, zt - 0.1, zt, rib)                  # top chord
        # bottom hatches (the poluvagon's 7 hinged floor doors per side)
        for i in range(7):
            x = -hl + 0.3 + i * (2 * hl - 0.6) / 6
            sbox(x - 0.22, x + 0.22, s, b + 0.04, b + 0.06, ZF + 0.03, ZF + 0.35, rib)
        sbox(-hl + 0.3, -hl + 0.8, s, b + 0.05, b + 0.06, 1.6, 1.85, dark("#cfcfc4"))   # stencil
    for sx in (1, -1):
        x0, x1 = (hl - 0.1, hl) if sx > 0 else (-hl, -hl + 0.1)
        box(x0, -b, ZF, x1, b, zt, steel)
    ribs_end(ZF, zt - 0.05, b, rib, hl)
    if load:
        from models import trucks
        trucks.load_heap(load, -hl + 0.12, hl - 0.12, b - 0.12, zt - 0.05, zt + 0.85)
    else:
        box(-hl + 0.1, -b + 0.1, ZF + 0.12, hl - 0.1, b - 0.1, ZF + 0.16, dark("#1a1816"))
        # rust streaks inside the walls
        for s in (1, -1):
            sbox(-hl + 0.1, hl - 0.1, s, b - 0.12, b - 0.1, ZF + 0.16, zt - 0.1, mat("#4a3a2e", 0.9))
    running_gear(hl, 2.6, 1.7, 0.42)


def hopper(load=False):
    """Covered grain hopper (zernovoz): sloping ends, ribbed sides, roof hatches; full: two hatches
    open over the golden grain."""
    hl, b = HL, B
    zt, zr = 3.15, 3.4
    body = mat("#8a8470", 0.7, tex="metal")
    rib = mat("#6e6a5a", 0.7)
    underframe(hl, b, ZF, cc=True)
    # the body with sloping ends down to the discharge chutes
    pts = [(-hl + 0.9, ZF - 0.3), (hl - 0.9, ZF - 0.3), (hl, ZF + 0.6), (hl, zt), (-hl, zt), (-hl, ZF + 0.6)]
    prism("y", pts, -b, b, body, "hopper")
    for s in (1, -1):
        ribs_side(-hl + 0.2, hl - 0.2, ZF + 0.1, zt, 7, s, b, rib)
        sbox(-hl, hl, s, b, b + 0.05, zt - 0.1, zt, rib)
        sbox(-hl + 0.4, -hl + 1.0, s, b + 0.05, b + 0.06, 2.3, 2.6, dark("#cfcfc4"))
        sbox(-0.4, 0.4, s, b + 0.05, b + 0.06, 2.5, 2.75, dark("#d0d0c4"))
        sbox(-0.35, 0.35, s, b + 0.06, b + 0.065, 2.56, 2.69, dark("#7a6a3a"))     # grain ear mark
    for xc in (-1.6, 1.6):                                                          # chutes
        box(xc - 0.35, -0.6, ZF - 0.6, xc + 0.35, 0.6, ZF - 0.3, dark("#2e2e2c"))
    arched_roof(-hl, hl, b, zt, zr, mat("#7a766a", 0.7, tex="metal"), over=0.03)
    box(-hl + 0.2, -0.32, zr - 0.02, hl - 0.2, 0.32, zr + 0.04, dark("#3a3a36"))      # roof walk
    for i, x in enumerate((-2.7, -0.9, 0.9, 2.7)):
        if load and i in (1, 2):
            box(x - 0.35, -0.28, zr, x + 0.35, 0.28, zr + 0.06, mat("#c4a050", 0.9))     # grain in the hatch
            box(x - 0.38, 0.3, zr, x + 0.38, 0.34, zr + 0.55, mat("#6e6a5a", 0.7))     # lid standing open
        else:
            box(x - 0.38, -0.3, zr, x + 0.38, 0.3, zr + 0.1, mat("#6e6a5a", 0.7))
    running_gear(hl, 2.65, 1.7, 0.42)


def tankcar(col="#1c1c1c", word=None):
    """Black 4-axle oil tank (cistern) on a short frame: dome, walkway with rails, ladders.
    col / word: other liquids (water: light grey with ВОДА, latex: brown)."""
    hl, b = HL, B
    from models.trucks import ecyl_x
    blk = mat(col, 0.45, tex="metal")
    r = 1.38
    cz = ZF + r - 0.05
    # frame: only the centre sill and end platforms, company-colour end beams
    box(-hl, -0.35, ZF - 0.3, hl, 0.35, ZF, m_frame())
    for sx in (1, -1):
        x0, x1 = (hl - 0.7, hl) if sx > 0 else (-hl, -hl + 0.7)
        box(x0, -b, ZF - 0.12, x1, b, ZF, dark("#2a2a28"))
        box(sx * hl - 0.1, -b, ZF - 0.32, sx * hl + 0.1, b, ZF - 0.08, m_cc())
    ecyl_x(0, cz, -hl + 0.35, hl - 0.35, r, r, blk, n=20)
    for sx in (1, -1):                                       # dished heads
        x0 = sx * (hl - 0.35)
        ecyl_x(0, cz, min(x0, x0 + sx * 0.15), max(x0, x0 + sx * 0.15), r * 0.92, r * 0.92, blk, n=20)
    for x in (-2.0, 2.0):                                    # hoops / cradles
        ecyl_x(0, cz, x - 0.04, x + 0.04, r + 0.02, r + 0.02, dark("#0e0e0e"))
        box(x - 0.15, -1.1, ZF - 0.05, x + 0.15, 1.1, cz - r * 0.55, m_frame())
    acyl("z", (0, 0), cz + r - 0.1, cz + r + 0.4, 0.42, blk, n=14)              # dome
    acyl("z", (0, 0), cz + r + 0.4, cz + r + 0.48, 0.46, dark("#2a2a2a"), n=14)
    box(-1.2, -0.75, cz + r - 0.08, 1.2, 0.75, cz + r - 0.03, dark("#3a3a38"))     # platform around the dome
    rail = mat("#9a9a92", 0.5, 0.4, tex="flat")
    for s in (1, -1):
        sbox(-1.2, 1.2, s, 0.72, 0.76, cz + r + 0.45, cz + r + 0.5, rail)
        for x in (-1.15, 0, 1.15):
            sbox(x - 0.02, x + 0.02, s, 0.72, 0.76, cz + r - 0.05, cz + r + 0.5, rail)
        # side ladder to the platform and a white "НЕФТЬ" stencil band
        for z in [ZF + 0.2 + i * 0.35 for i in range(7)]:
            if z < cz:
                sbox(-0.25, 0.25, s, r + 0.02, r + 0.05, z, z + 0.04, rail)
        sbox(1.6, 3.0, s, r * 0.98, r * 1.0, cz + 0.15, cz + 0.45, dark("#c8c8bc"))
        sbox(1.65, 2.95, s, r * 1.0, r * 1.01, cz + 0.22, cz + 0.38, dark("#2a2a2a"))
    if word:
        from models.trucks import side_text
        side_text(word, -1.6, cz - 0.2, r + 0.0, 0.42, dark("#2a4a7a"))
    # bottom drain valve
    acyl("z", (0, 0), ZF - 0.45, ZF + 0.2, 0.12, dark("#2a2a28"), n=8)
    coupler(hl)
    bogie(2.65, 1.7, 0.42)
    bogie(-2.65, 1.7, 0.42)


def flatcar(cargo="steel", load=False):
    """Flat wagon: deep side sills in company colour, wooden deck with stake pockets.
    cargo steel: low drop sides, load = I-beams, plates and coils; cargo wood: tall stakes
    (lesovoz), load = a log stack."""
    hl, b = HL, B
    zd = ZF + 0.12
    underframe(hl, b, ZF, h=0.45, cc=True)
    box(-hl, -b, ZF, hl, b, zd, mat("#5a4a38", 0.85, tex="wood"))
    for s in (1, -1):
        for i in range(8):
            x = -hl + 0.3 + i * (2 * hl - 0.6) / 7
            sbox(x - 0.07, x + 0.07, s, b + 0.02, b + 0.08, ZF - 0.35, ZF - 0.05, dark("#1e1e1c"))
    steel = mat("#6a6e70", 0.5, 0.5, tex="metal")
    if cargo == "steel":
        for s in (1, -1):
            sbox(-hl, hl, s, b - 0.06, b, zd, zd + 0.38, mat("#4a4a46", 0.7, tex="metal"))
        for sx in (1, -1):
            box(sx * hl - 0.06 - (0.0 if sx > 0 else -0.06), -b, zd, sx * hl + (0 if sx > 0 else 0.06), b, zd + 0.38,
                mat("#4a4a46", 0.7))
        if load:
            # bundles of I-beams on dunnage, steel plates, two coils
            for x in (-3.2, -0.6):
                box(x - 0.05, -b + 0.15, zd, x + 0.05, b - 0.15, zd + 0.08, mat("#6a5a40", 0.9, tex="wood"))
            for j, y in enumerate((-0.85, -0.2, 0.45)):
                for k in range(2):
                    z = zd + 0.08 + k * 0.32
                    box(-3.6, y - 0.25, z, -0.2, y + 0.25, z + 0.04, steel)
                    box(-3.6, y - 0.25, z + 0.28, -0.2, y + 0.25, z + 0.32, steel)
                    box(-3.6, y - 0.03, z + 0.04, -0.2, y + 0.03, z + 0.28, steel)
            for x in (0.9, 2.6):
                acyl("y", (x, zd + 0.62), -0.55, 0.55, 0.62, mat("#7a7e80", 0.35, 0.7, tex="metal"), n=16)
                acyl("y", (x, zd + 0.62), -0.56, 0.56, 0.25, dark("#1a1a1a"), n=10)
                box(x - 0.5, -0.6, zd, x + 0.5, 0.6, zd + 0.12, mat("#6a5a40", 0.9, tex="wood"))
            for x in (-2.8, -1.0):                                          # straps over the beams
                box(x - 0.03, -b + 0.12, zd + 0.7, x + 0.03, b - 0.12, zd + 0.76, dark("#1a1a1a"))
    else:
        # timber: tall steel stakes in pairs, headboards
        st = mat("#3a3a38", 0.6)
        xs = [-hl + 0.4 + i * (2 * hl - 0.8) / 4 for i in range(5)]
        for x in xs:
            for s in (1, -1):
                sbox(x - 0.06, x + 0.06, s, b - 0.12, b, zd, zd + 2.0, st)
        for sx in (1, -1):
            x0 = sx * (hl - 0.1)
            box(min(x0, x0 + sx * 0.1), -b + 0.05, zd, max(x0, x0 + sx * 0.1), b - 0.05, zd + 1.9, st)
            for i in range(3):
                y = -b + 0.3 + i * (2 * b - 0.6) / 2
                box(min(x0, x0 + sx * 0.12), y - 0.05, zd, max(x0, x0 + sx * 0.12), y + 0.05, zd + 1.9,
                    mat("#4a4a48", 0.6))
        if load:
            bark = ("#5a4030", "#6a4a32", "#4e3a2c", "#665040", "#73563a")
            endc = ("#c8a070", "#d4b080", "#bc9466")
            r = 0.24
            z = zd
            k = 0
            for cnt in (6, 6, 5, 5, 4):
                width = cnt * 2 * r
                for j in range(cnt):
                    y = -width / 2 + r + j * 2 * r
                    xa = -hl + 0.12 + 0.1 * ((k * 37) % 3)
                    xb = hl - 0.12 - 0.1 * ((k * 13) % 3)
                    acyl("x", (y, z + r), xa, xb, r * 0.97, mat(bark[k % 5], 0.9), n=8)
                    for xe in (xa, xb - 0.02):
                        acyl("x", (y, z + r), xe - 0.01, xe + 0.03, r * 0.85, mat(endc[k % 3], 0.9, tex="flat"), n=8)
                    k += 1
                z += 2 * r * 0.87
            for x in xs[1:-1]:
                box(x - 0.02, -b + 0.05, z - 0.03, x + 0.02, b - 0.05, z + 0.03, dark("#121212"))
    running_gear(hl, 2.65, 1.7, 0.42)


# ---------------------------------------------------------------- dispatch

WAGONS = {
    "coach": lambda load=False: coach("pass"),
    "mail": lambda load=False: coach("mail"),
    "armour": lambda load=False: coach("armour"),
    "goods": lambda load=False: boxcar("goods"),
    "livestock": lambda load=False: boxcar("livestock"),
    "coal": lambda load=False: gondola("coal" if load else None),
    "ore": lambda load=False: gondola("ore" if load else None),
    "grain": lambda load=False: hopper(load),
    "oil": lambda load=False: tankcar(),
    "steel": lambda load=False: flatcar("steel", load),
    "wood": lambda load=False: flatcar("wood", load),
}


def stretch_and_place(objs_before, dir, k=math.sqrt(2), offset=(0, 0, 0)):
    """Stretch the new objects along X by k (diagonal views) and lift/shift them."""
    S = Matrix.Diagonal((k, 1.0, 1.0, 1.0))
    T = Matrix.Translation(offset)
    for o in bpy.data.objects:
        if o not in objs_before and o.type == "MESH":
            o.matrix_world = T @ S @ o.matrix_world


# Where OpenTTD wants a train sprite relative to the vehicle position, as a world shift (x, y) per
# direction: measured against OpenGFX's train sprites (same horizontal centre, same bottom edge) and
# checked in game (tools/sgfx/railgame.sh): wheels on the rails in every direction.
WORLD_SHIFT = {0: (1.5, 1.5), 1: (2.5, 0.5), 2: (1.75, 1.25), 3: (0.5, 2.5),
               4: (1.5, 1.5), 5: (2.5, 0.5), 6: (1.75, 1.25), 7: (0.5, 2.5)}
DIRS = [(-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1)]


def model_shift(dir, shift):
    """A world-space shift turned back into model space (render.py rotates the model afterwards)."""
    vx, vy = DIRS[dir]
    a = -math.atan2(vy, vx)
    sx, sy = shift
    return (sx * math.cos(a) - sy * math.sin(a), sx * math.sin(a) + sy * math.cos(a), 0.0)


def build(kind="coach", dir=2, load=False, **kw):
    """Vehicle loads (coal, ore, gravel) come out as faceted lumps here; the flag is reset afterwards
    so other models in the same Blender process (industry_vehicles) keep their smooth heaps."""
    from models import trucks
    trucks.CHUNKY[0] = True
    try:
        return _build(kind=kind, dir=dir, load=load, **kw)
    finally:
        trucks.CHUNKY[0] = False


def _build(kind="coach", dir=2, load=False, **kw):
    vparts._pane_n[0] = 0
    before = set(bpy.data.objects)
    if kind in WAGONS:
        WAGONS[kind](load=load)
    else:
        from models import rail_loco
        rail_loco.build(kind, load=load, **kw)
    k = math.sqrt(2) if dir % 2 == 0 else 1.0
    stretch_and_place(before, dir, k, model_shift(dir, WORLD_SHIFT[dir]))
