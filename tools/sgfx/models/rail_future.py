"""Monorail and maglev stock as late-Soviet futurism ("what Gosplan drew for the year 2000"):
smooth bodies on full-length skirts instead of bogies, engines in company colour with white, wagons in light
aluminium with a company-colour band, red stars on the noses. Same conventions as rail.py.

Engines: mono (X2001, a capsule, symmetric), mono_head (Millennium Z1, a bullet-nosed head car), lev1 (an armoured
box, symmetric), lev2 (a barrel with one eye at each end, symmetric), lev3 (a wedge with tail fins), lev4 (the Buran orbiter, head car). Wagons: "f_" + any rail.WAGONS kind (the same bodies on a skirt).
"""
import math
import kit
from kit import box, mat
from models import vparts
from models.vparts import LAMP, TAIL, acyl, arc, m_cc, m_glass, pane, prism, sbox
from models import rail
from models.rail import HL, B, ZF, dark, star, arched_roof
from models.rail_loco import (CREAM, lamp, fbox, windscreen, side_prism, stripe, passenger_windows, pantograph,
                              roof_box, face4, on_face, front_belt, paint, C_WHITE, C_YELLOW)

ALU = "#b4b6b2"
ALU_D = "#8a8c88"
SKIRT = "#4a4c4a"


def skirt(hl=HL, b=B, z0=0.18, z1=ZF, cc_line=True):
    """The full-length skirt hiding the levitation / guide gear, a dark slot along the bottom."""
    pts = [(-hl, z0 + 0.15), (-hl + 0.15, z0), (hl - 0.15, z0), (hl, z0 + 0.15), (hl, z1), (-hl, z1)]
    side_prism(pts, b - 0.04, mat(SKIRT, 0.6, 0.2))
    for s in (1, -1):
        sbox(-hl + 0.2, hl - 0.2, s, b - 0.04, b - 0.02, z0 + 0.05, z0 + 0.18, dark("#121212"))
        if cc_line:
            sbox(-hl, hl, s, b - 0.04, b - 0.025, z1 - 0.2, z1 - 0.1, dark("#141414"))
            sbox(-hl, hl, s, b - 0.04, b - 0.015, z1 - 0.18, z1 - 0.12, m_cc())


def cc_band(x0, x1, z0, z1, b=B):
    for s in (1, -1):
        sbox(x0, x1, s, b, b + 0.012, z0 - 0.04, z1 + 0.04, dark("#141414"))
        sbox(x0, x1, s, b, b + 0.022, z0, z1, m_cc())


# ---------------------------------------------------------------- engines
# Six machines that a player tells apart at 1x by outline first: capsule, bullet, armoured box, barrel, wedge with fins, orbiter.

def ribbon(x0, x1, z0, z1, slant0=0.0, slant1=0.0, y=B, m=None):
    """A black glazed window ribbon along both sides; slant: how far the top edge lies behind the bottom one at each end."""
    for s in (1, -1):
        prism("y", [(x0, z0), (x1, z0), (x1 - slant1, z1), (x0 + slant0, z1)], *vparts.yspan(s, y, y + 0.02), m or dark("#101418"), "ribbon")


def side_paint(pts, col, y=B, line=0.0):
    """A painted area of any outline (side profile points) on both sides."""
    for s in (1, -1):
        prism("y", pts, *vparts.yspan(s, y, y + 0.014), col if not isinstance(col, str) else paint(col), "area")


def mono():
    """X2001 monorail locomotive: a symmetric capsule in company colour under a smooth white roof shell, one black ribbon window
    that runs right round both rounded ends."""
    hl, b = 3.85, B
    end = [(hl - 0.3, ZF)] + arc(hl - 0.75, 2.0, 0.75, -50, 50, 7) + [(hl - 0.7, 3.2)]
    side_prism(end + [(-x, z) for x, z in end[::-1]], b, m_cc())
    arched_roof(-hl + 0.7, hl - 0.7, b, 3.1, 3.5, paint(C_WHITE), over=0.03)
    skirt(hl - 0.1, cc_line=False)
    ribbon(-hl + 0.45, hl - 0.45, 2.36, 2.95, 0.12, 0.12)
    for f in (1, -1):
        for p, q in zip(end[5:], end[6:]):
            on_face(f, p, q, 0.0, 1.0, b, dark("#101418"), off=0.018)
        windscreen(f, hl - 0.28, 2.58, hl - 0.62, 3.0, b - 0.15, gap=0.06, frame=False)
        star(f * (hl + 0.01), 0, 1.9, 0.24, mat("#b81c14", 0.5), face=f)
        for y in (-(b - 0.35), b - 0.35):
            lamp(f, hl - 0.1, y, 1.6, r=0.11)
    for s in (1, -1):
        for x in (-2.4, -1.2, 0.0, 1.2, 2.4):
            pane(x - 0.5, x + 0.5, 2.38, 2.88, s, b + 0.02)
    roof_box(-1.8, 1.8, -0.55, 0.55, 3.4, 3.62, "#3a3c3e")
    for x in (-1.2, 0, 1.2):
        acyl("z", (x, 0), 3.6, 3.68, 0.42, paint("#8a8c88"), n=14)
        acyl("z", (x, 0), 3.67, 3.69, 0.34, dark("#141414"), n=14)


def mono_head():
    """Millennium Z1 monorail head car: a long bullet nose. White body and nose, company colour from the belt line down, sweeping
    up over the cab as a broad sash; dark windows."""
    hl, b = 3.85, B
    front = [(hl - 0.3, ZF), (hl, 1.5), (hl - 0.08, 1.85), (hl - 0.45, 2.3), (hl - 1.1, 2.8), (hl - 1.8, 3.2)]
    rail_loco_mu(hl, b, paint(C_WHITE), front, 3.2, 3.55, roof=m_cc())
    skirt(hl - 0.1, cc_line=False)
    side_paint([(-hl, ZF), (hl - 0.3, ZF), (hl - 0.03, 1.5), (hl - 1.2, 1.5), (hl - 2.05, 2.1), (-hl, 2.1)], dark("#141414"))
    side_paint([(-hl, ZF), (hl - 0.32, ZF), (hl - 0.06, 1.46), (hl - 1.2, 1.46), (hl - 2.08, 2.05), (-hl, 2.05)], m_cc(), y=B + 0.01)
    side_paint([(hl - 2.3, 2.1), (hl - 1.62, 2.1), (hl - 2.0, 3.2), (hl - 2.75, 3.2)], m_cc(), y=B + 0.004)       # the sash up to the roof
    for p, q, t0, t1 in ((front[3], front[4], 0.12, 1.0), (front[4], front[5], 0.0, 0.92)):      # the screen follows the curve
        on_face(1, p, q, t0, t1, b - 0.14, dark("#0c0e10"), off=0.012)
        for y0, y1 in ((-b + 0.22, -0.04), (0.04, b - 0.22)):
            on_face(1, p, q, t0 + 0.05, t1 - 0.03 if q is front[5] else t1, y1, m_glass(), off=0.022, y0=y0)
    ribbon(-hl + 0.25, hl - 2.75, 2.35, 2.95, 0.0, 0.2)
    for s in (1, -1):
        for x in (-3.1, -2.0, -0.9, 0.2):
            pane(x - 0.45, x + 0.45, 2.42, 2.88, s, b + 0.02)
        pane(hl - 1.5, hl - 1.1, 2.3, 2.62, s, b, frame=0.03)
    star(hl + 0.01, 0, 1.58, 0.18, mat("#b81c14", 0.5), face=1)
    for y in (-(b - 0.4), b - 0.4):
        lamp(1, hl - 0.05, y, 1.5, r=0.12)
    roof_box(-2.9, -0.6, -0.5, 0.5, 3.45, 3.65, "#3a3c3e")


def rail_loco_mu(hl, b, body, front, zt, zc, roof=None):
    pts = [(-hl, ZF)] + list(front) + [(-hl, zt)]
    side_prism(pts, b, body)
    arched_roof(-hl, front[-1][0], b, zt, zc, roof or mat(ALU_D, 0.5, 0.3), over=0.0)
    fbox(-1, hl, hl + 0.12, -0.6, 0.6, ZF + 0.1, zt - 0.1, dark("#1a1a1a"))


def lev1():
    """Lev1 'Leviathan': the heavy one, an armoured box in company colour with black ribs, a flat black roof with two huge cooling
    grilles, and cut-off yellow ends. Symmetric."""
    hl, b = 3.85, B
    cc = m_cc()
    prof = [(-hl + 0.2, 0.35), (hl - 0.2, 0.35), (hl, 1.0), (hl, 2.2), (hl - 0.55, 3.25), (-hl + 0.55, 3.25),
            (-hl, 2.2), (-hl, 1.0)]
    side_prism(prof, b, cc)
    prism("x", [(-b, 3.25), (b, 3.25), (b - 0.35, 3.5), (-b + 0.35, 3.5)], -hl + 0.6, hl - 0.6, mat("#34373a", 0.6, tex="metal"), "roof")
    for s in (1, -1):
        for i in range(6):                                    # vertical ribs
            x = -2.25 + i * 0.9
            prism("x", [(s * b, 0.95), (s * (b + 0.09), 1.05), (s * (b + 0.09), 3.05), (s * b, 3.2)], x - 0.13, x + 0.13, dark("#1c1e20"), "rib")
        sbox(-hl + 0.25, hl - 0.25, s, b, b + 0.02, 0.5, 0.86, dark("#1c1e20"))
    for f in (1, -1):
        windscreen(f, hl - 0.06, 2.3, hl - 0.48, 3.12, b - 0.2, gap=0.25)
        front_belt(f, hl, 1.05, 1.95, C_YELLOW)
        for s in (1, -1):                                       # the yellow turns the corner, cut on the slant
            prism("y", [(f * hl, 1.05), (f * hl, 1.95), (f * (hl - 0.55), 1.95), (f * (hl - 0.95), 1.05)],
                  *vparts.yspan(s, b, b + 0.018), paint(C_YELLOW), "corner")
        star(f * (hl + 0.03), 0, 1.5, 0.32, mat("#b81c14", 0.5), face=f)
        for y in (-(b - 0.25), b - 0.25):
            lamp(f, hl + 0.02, y, 1.3, r=0.13)
    for x in (-1.45, 1.45):
        box(x - 1.05, -0.72, 3.5, x + 1.05, 0.72, 3.6, paint("#a4a8a6"))
        box(x - 0.95, -0.62, 3.6, x + 0.95, 0.62, 3.62, dark("#0e0e0e"))
        for i in range(6):
            box(x - 0.86 + i * 0.32, -0.62, 3.62, x - 0.76 + i * 0.32, 0.62, 3.7, paint("#8a8e8c"))
    box(-hl + 0.2, -b + 0.1, 0.15, hl - 0.2, b - 0.1, 0.35, dark("#1a1a1a"))


def lev2():
    """Lev2 'Cyclops': a barrel, round in section, in company colour, with riveted joints and a black window ribbon; both domed ends
    are white with one big headlamp in a black ring, the cyclops eye. A walkway along the top. Symmetric."""
    hl, b = 3.85, B
    cz, rz = 1.85, 1.6
    n = 28
    sect = lambda k: [(b * 1.04 * k * math.cos(2 * math.pi * i / n), cz + rz * k * math.sin(2 * math.pi * i / n)) for i in range(n)]

    def shell(rings, m, name):
        v = [(x, y, z) for x, k in rings for y, z in sect(k)]
        f = [(r * n + i, r * n + (i + 1) % n, (r + 1) * n + (i + 1) % n, (r + 1) * n + i) for r in range(len(rings) - 1) for i in range(n)]
        kit.mesh(v, f + [tuple(range(n)), tuple(range((len(rings) - 1) * n, len(rings) * n))], m, name)
    shell([(-hl + 0.95, 1.0), (hl - 0.95, 1.0)], m_cc(), "barrel")
    for e in (1, -1):
        shell([(e * (hl - 1.0), 1.0), (e * (hl - 0.9), 1.015)], dark("#141414"), "joint")
        shell([(e * (hl - 0.93), 1.0), (e * (hl - 0.5), 0.95), (e * (hl - 0.2), 0.83), (e * (hl - 0.05), 0.7), (e * hl, 0.58)], paint(C_WHITE), "dome")
        acyl("x", (0, 1.9), *sorted((e * (hl - 0.05), e * (hl + 0.04))), 0.62, dark("#101010"), n=22)
        lamp(e, hl + 0.04, 0, 1.9, r=0.4)
        # the drivers sit above it, behind a dark brow
        on_face(e, (hl - 0.3, 2.66), (hl - 0.78, 3.24), 0.0, 1.0, 0.72, dark("#121820"), off=0.16)
        star(e * (hl - 0.02), 0, 1.0, 0.16, mat("#b81c14", 0.5), face=e)
    for x in (-1.45, 0.0, 1.45):                              # joints of the barrel
        prism("x", sect(1.012), x - 0.04, x + 0.04, dark("#2a2c2c"), "joint")
    for s in (1, -1):                                          # the ribbon lies on the curve of the barrel
        for x0, x1, m, o in [(-hl + 1.15, hl - 1.15, dark("#101418"), 0.05)] + [(x - 0.5, x + 0.5, m_glass(), 0.07) for x in (-2.0, -0.73, 0.73, 2.0)]:
            t = [math.radians(a) for a in ((12, 40) if o == 0.05 else (15, 37))]
            p = [(s * (b * 1.04 * math.cos(q) + o + 0.02), cz + rz * math.sin(q) + o) for q in t]
            q = [(s * (b * 1.04 * math.cos(q) - 0.12), cz + rz * math.sin(q) - 0.05) for q in t[::-1]]
            prism("x", p + q, x0, x1, m, "ribbon")
        sbox(-hl + 0.7, hl - 0.7, s, b - 0.5, b - 0.12, 0.3, 0.72, dark("#26282a"))
    box(-2.4, -0.4, cz + rz - 0.1, 2.4, 0.4, cz + rz + 0.03, mat(ALU_D, 0.6, 0.2))
    box(-hl + 0.9, -b + 0.05, 0.15, hl - 0.9, b - 0.05, 0.4, dark("#1a1a1a"))
    pantograph(0, 3.38, up=0.6, w=0.5)          # current collector arm


def lev3():
    """Lev3 'Pegasus': a long wedge that rises to two swept tail fins at the rear, company colour on the back, the fins and the
    skirt, a white flank between, a long black screen."""
    hl, b = 3.85, B
    cc = m_cc()
    front = [(hl - 0.2, 0.3), (hl, 0.65), (hl - 0.35, 1.2), (hl - 1.5, 2.05), (hl - 3.1, 2.95)]
    side_prism([(-hl, 0.3)] + front + [(-hl, 2.95)], b, cc)
    arched_roof(-hl, front[-1][0], b, 2.95, 3.14, cc, over=0.0)
    fbox(-1, hl, hl + 0.12, -0.6, 0.6, 0.5, 2.8, dark("#1a1a1a"))
    on_face(1, front[3], front[4], 0.06, 0.98, b - 0.16, dark("#0e1216"))
    windscreen(1, hl - 1.62, 2.13, hl - 2.95, 2.88, b - 0.24, gap=0.05, frame=False)
    side_paint([(-hl, 1.1), (hl - 0.33, 1.1), (hl - 1.4, 1.98), (-hl, 1.95)], dark("#141414"))
    side_paint([(-hl, 1.15), (hl - 0.36, 1.18), (hl - 1.36, 1.93), (-hl, 1.9)], C_WHITE, y=B + 0.006)
    on_face(1, front[2], front[3], 0.0, 0.94, b, paint(C_WHITE))
    ribbon(-hl + 0.3, hl - 2.4, 2.12, 2.65, 0.0, 0.75)
    for s in (1, -1):
        for x in (-3.0, -2.0, -1.0, 0.0):
            pane(x - 0.4, x + 0.4, 2.18, 2.6, s, b + 0.02)
        prism("y", [(-hl, 2.7), (-1.6, 2.7), (-3.1, 3.38), (-hl, 3.38)], *vparts.yspan(s, b - 0.12, b + 0.02), cc, "fin")
        prism("y", [(-hl, 3.2), (-2.6, 3.2), (-3.1, 3.38), (-hl, 3.38)], *vparts.yspan(s, b + 0.02, b + 0.035), paint(C_WHITE), "fin tip")
        sbox(-hl, hl - 0.3, s, b - 0.05, b + 0.01, 0.3, 0.5, dark("#1a1a1a"))
    star(hl + 0.0, 0, 0.88, 0.16, mat("#b81c14", 0.5), face=1)
    for y in (-(b - 0.35), b - 0.35):
        lamp(1, hl - 0.08, y, 0.86, r=0.12)


def lev4():
    """Lev4 'Chimaera': the Buran orbiter on rails: black heat-shield belly and nose tip, a white back with a dorsal spine, a broad
    company-colour flank, a black cockpit hump well behind the needle nose."""
    hl, b = 3.85, B
    front = [(hl - 0.25, 0.4), (hl, 0.85), (hl - 0.25, 1.15), (hl - 1.2, 1.7), (hl - 2.1, 2.15), (hl - 2.9, 2.85)]
    side_prism([(-hl, 0.3), (hl - 0.35, 0.3)] + front + [(-hl, 2.85)], b, paint(C_WHITE))
    arched_roof(-hl, front[-1][0], b, 2.85, 3.18, paint(C_WHITE), over=0.0)
    fbox(-1, hl, hl + 0.12, -0.6, 0.6, 0.5, 2.8, dark("#1a1a1a"))
    side_paint([(-hl, 0.3), (hl - 0.3, 0.3), (hl - 0.02, 0.85), (hl - 0.28, 1.13), (hl - 1.0, 0.95), (-hl, 0.95)], dark("#16181a"))
    for p, q in ((front[0], front[1]), (front[1], front[2])):
        on_face(1, p, q, 0.0, 1.0, b, dark("#16181a"), off=0.012)
    side_paint([(-hl, 0.95), (hl - 1.0, 0.95), (hl - 0.62, 1.36), (hl - 1.6, 1.94), (-hl, 1.94)], dark("#141414"), y=B + 0.004)
    side_paint([(-hl, 1.0), (hl - 1.05, 1.0), (hl - 0.72, 1.34), (hl - 1.63, 1.88), (-hl, 1.88)], m_cc(), y=B + 0.01)
    on_face(1, front[3], front[4], 0.0, 0.8, b, m_cc())
    on_face(1, front[4], front[5], 0.0, 0.98, b - 0.14, dark("#0e1216"))              # cockpit
    windscreen(1, hl - 2.2, 2.24, hl - 2.82, 2.78, b - 0.24, gap=0.12, frame=False)
    ribbon(-hl + 0.3, hl - 3.1, 2.1, 2.6, 0.0, 0.2)
    for s in (1, -1):
        for x in (-3.1, -2.1, -1.1, -0.1):
            pane(x - 0.38, x + 0.38, 2.16, 2.54, s, b + 0.02)
    # payload-bay doors and the spine with its intake
    for x in (-3.4, -2.2, -1.0):
        box(x - 0.03, -0.9, 3.0, x + 0.03, 0.9, 3.17, dark("#9a9c9a"))
    prism("y", [(-hl, 3.1), (0.2, 3.1), (-0.3, 3.3), (-hl, 3.3)], -0.2, 0.2, m_cc(), "spine")
    lamp(1, hl - 0.02, 0, 0.9, r=0.16)
    star(hl - 0.62, 0, 1.45, 0.13, mat("#b81c14", 0.5), face=1)


ENGINES = {"mono": mono, "mono_head": mono_head, "lev1": lev1, "lev2": lev2, "lev3": lev3, "lev4": lev4}


# ---------------------------------------------------------------- wagons

def future_coach(kind="coach"):
    """Monorail/maglev coach (and mail / armoured van): aluminium body, company-colour band,
    rounded roof. Mail: three small windows and a loading door; armour: slit windows."""
    hl, b = HL, B
    alu = mat(ALU, 0.45, 0.3)
    box(-hl, -b, ZF, hl, b, 3.25, alu)
    arched_roof(-hl, hl, b, 3.25, 3.6, mat(ALU_D, 0.5, 0.3), over=0.02)
    cc_band(-hl, hl, 2.2, 2.95)
    for s in (1, -1):
        if kind == "coach":
            for i in range(5):
                c = -hl + 0.8 + i * (2 * hl - 1.6) / 4
                pane(c - 0.4, c + 0.4, 2.28, 2.87, s, b + 0.02, frame=0.03)
        elif kind == "mail":
            for c in (-2.6, 2.6):
                pane(c - 0.3, c + 0.3, 2.35, 2.8, s, b + 0.02, frame=0.03)
            vparts.outline(-0.7, 0.7, ZF + 0.1, 3.1, s, b + 0.022)
            sbox(-0.5, 0.5, s, b + 0.022, b + 0.04, 2.45, 2.7, dark("#d8d4c4"))
        else:
            for c in (-2.4, 0.0, 2.4):
                pane(c - 0.4, c + 0.4, 2.5, 2.65, s, b + 0.02, frame=0.03)
    for sx in (1, -1):
        fbox(sx, hl, hl + 0.12, -0.6, 0.6, ZF + 0.1, 3.15, dark("#1a1a1a"))
    skirt(hl)


def build(kind, load=False, **kw):
    if kind in ENGINES:
        ENGINES[kind]()
        return
    base = kind[2:]
    if base in ("coach", "mail", "armour"):
        future_coach(base)
        return
    old = rail.GEAR[0]
    rail.GEAR[0] = "skirt"
    rail.WAGONS[base](load=load)
    rail.GEAR[0] = old
    skirt(HL)
