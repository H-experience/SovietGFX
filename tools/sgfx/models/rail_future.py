"""Monorail and maglev stock as late-Soviet futurism ("what Gosplan drew for the year 2000"):
smooth bodies on full-length skirts instead of bogies, light aluminium paint with the company
colour as a broad band, red stars on the noses. Same conventions as rail.py.

Engines: mono (X2001, symmetric), mono_head (Millennium Z1 head car), lev1 (heavy maglev,
symmetric), lev2 (double-ended maglev, symmetric), lev3 (wedge-nosed maglev), lev4 (needle-nosed
maglev head car). Wagons: "f_" + any rail.WAGONS kind (the same bodies on a skirt).
"""
import math
import kit
from kit import box, mat
from models import vparts
from models.vparts import LAMP, TAIL, acyl, arc, m_cc, m_glass, pane, prism, sbox
from models import rail
from models.rail import HL, B, ZF, dark, star, arched_roof
from models.rail_loco import (CREAM, lamp, fbox, windscreen, side_prism, stripe, passenger_windows, pantograph,
                              roof_box, face4)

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

def mono():
    """X2001 monorail locomotive: a symmetric capsule, rounded ends with wrap-round screens."""
    hl, b = 3.85, B
    alu = mat(ALU, 0.45, 0.3)
    prof = [(-hl + 0.3, ZF), (hl - 0.3, ZF)] + arc(hl - 0.6, 2.2, 0.6, -60, 60, 6) + \
           [(hl - 0.55, 3.2), (-hl + 0.55, 3.2)] + arc(-hl + 0.6, 2.2, 0.6, 120, 240, 6)
    side_prism(prof, b, alu)
    arched_roof(-hl + 0.55, hl - 0.55, b, 3.2, 3.5, mat(ALU_D, 0.5, 0.3), over=0.0)
    skirt(hl - 0.1)
    cc_band(-hl + 0.4, hl - 0.4, 1.5, 2.0)
    for f in (1, -1):
        windscreen(f, hl - 0.12, 2.45, hl - 0.4, 3.05, b - 0.2, gap=0.06)
        star(f * (hl + 0.0), 0, 1.75, 0.2, mat("#b81c14", 0.5), face=f)
        lamp(f, hl - 0.1, b - 0.4, 1.45, r=0.08)
        lamp(f, hl - 0.1, -b + 0.4, 1.45, r=0.08)
    for s in (1, -1):
        for x in (-1.6, -0.55, 0.55, 1.6):
            pane(x - 0.35, x + 0.35, 2.45, 2.95, s, b, frame=0.03)
    roof_box(-1.8, 1.8, -0.5, 0.5, 3.45, 3.62, "#6a6c68")
    for x in (-1.2, 0, 1.2):
        acyl("z", (x, 0), 3.6, 3.68, 0.3, dark("#2a2a2a"), n=12)


def mono_head():
    """Millennium Z1 monorail head car: a long rounded nose, glazed cab, passenger windows."""
    hl, b = 3.85, B
    alu = mat(ALU, 0.45, 0.3)
    front = [(hl - 0.3, ZF), (hl, 1.6), (hl - 0.25, 2.2), (hl - 0.8, 2.85), (hl - 1.3, 3.2)]
    rail_loco_mu(hl, b, alu, front, 3.2, 3.55)
    skirt(hl - 0.1)
    windscreen(1, hl - 0.3, 2.25, hl - 1.2, 3.12, b - 0.3, gap=0.04)
    cc_band(-hl, hl - 0.2, 1.55, 1.95)
    passenger_windows(-hl + 0.3, hl - 1.6, 5, 2.3, 2.95)
    star(hl - 0.05, 0, 1.75, 0.17, mat("#b81c14", 0.5), face=1)
    for y in (-(b - 0.45), b - 0.45):
        lamp(1, hl - 0.2, y, 1.4, r=0.08)
    roof_box(-2.8, -0.8, -0.5, 0.5, 3.5, 3.65, "#6a6c68")


def rail_loco_mu(hl, b, body, front, zt, zc):
    pts = [(-hl, ZF)] + list(front) + [(-hl, zt)]
    side_prism(pts, b, body)
    arched_roof(-hl, front[-1][0], b, zt, zc, mat(ALU_D, 0.5, 0.3), over=0.0)
    fbox(-1, hl, hl + 0.12, -0.6, 0.6, ZF + 0.1, zt - 0.1, dark("#1a1a1a"))


def lev1():
    """Lev1 'Leviathan': a heavy angular maglev locomotive, chamfered ends at both sides, ribbed
    flanks, a roof spine. Symmetric."""
    hl, b = 3.85, B
    cc = m_cc()
    prof = [(-hl + 0.2, 0.35), (hl - 0.2, 0.35), (hl, 1.0), (hl, 2.3), (hl - 0.5, 3.25), (-hl + 0.5, 3.25),
            (-hl, 2.3), (-hl, 1.0)]
    side_prism(prof, b, cc)
    box(-hl + 0.6, -b + 0.2, 3.25, hl - 0.6, b - 0.2, 3.5, mat(ALU_D, 0.5, 0.3))
    for s in (1, -1):
        sbox(-hl + 0.2, hl - 0.2, s, b, b + 0.012, 0.86, 1.14, dark("#141414"))
        sbox(-hl + 0.2, hl - 0.2, s, b, b + 0.022, 0.9, 1.1, mat(ALU, 0.45, 0.3))
        for i in range(9):                                    # vertical ribs
            x = -2.4 + i * 0.6
            sbox(x - 0.05, x + 0.05, s, b, b + 0.05, 1.3, 3.0, dark("#262626"))
    for f in (1, -1):
        windscreen(f, hl - 0.05, 2.38, hl - 0.45, 3.15, b - 0.25, gap=0.2)
        star(f * hl, 0, 1.7, 0.24, mat("#b81c14", 0.5), face=f)
        for y in (-(b - 0.3), b - 0.3):
            lamp(f, hl, y, 1.35, r=0.1)
    box(-1.8, -0.3, 3.5, 1.8, 0.3, 3.7, dark("#2a2a2a"))
    box(-hl + 0.2, -b + 0.1, 0.15, hl - 0.2, b - 0.1, 0.35, dark("#1a1a1a"))


def lev2():
    """Lev2 'Cyclops': symmetric maglev with one big round headlamp (the cyclops eye) in each
    rounded nose, aluminium with a company-colour band."""
    hl, b = 3.85, B
    alu = mat(ALU, 0.45, 0.3)
    prof = [(-hl + 0.4, 0.3), (hl - 0.4, 0.3)] + arc(hl - 0.9, 1.6, 0.9, -40, 50, 6) + \
           [(hl - 0.8, 3.1), (-hl + 0.8, 3.1)] + arc(-hl + 0.9, 1.6, 0.9, 130, 220, 6)
    side_prism(prof, b, alu)
    arched_roof(-hl + 0.8, hl - 0.8, b, 3.1, 3.4, mat(ALU_D, 0.5, 0.3), over=0.0)
    cc_band(-hl + 0.3, hl - 0.3, 1.1, 1.7)
    for f in (1, -1):
        windscreen(f, hl - 0.3, 2.45, hl - 0.75, 3.0, b - 0.3, gap=0.05)
        lamp(f, hl - 0.03, 0, 1.75, r=0.24)
        star(f * (hl - 0.03), 0, 1.25, 0.15, mat("#b81c14", 0.5), face=f)
    for s in (1, -1):
        for x in (-1.5, -0.5, 0.5, 1.5):
            pane(x - 0.3, x + 0.3, 2.2, 2.85, s, b, frame=0.03)
        sbox(-hl + 0.4, hl - 0.4, s, b - 0.05, b, 0.3, 0.5, dark("#1a1a1a"))
    pantograph(0, 3.38, up=0.6, w=0.5)          # current collector arm


def lev3():
    """Lev3 'Pegasus': a wedge-nosed maglev with a long sloping screen."""
    hl, b = 3.85, B
    cc = m_cc()
    front = [(hl - 0.2, 0.3), (hl, 0.7), (hl - 0.5, 1.6), (hl - 1.6, 2.7), (hl - 2.2, 3.15)]
    pts = [(-hl, 0.3)] + front + [(-hl, 3.15)]
    side_prism(pts, b, mat(ALU, 0.45, 0.3))
    arched_roof(-hl, hl - 2.2, b, 3.15, 3.45, mat(ALU_D, 0.5, 0.3), over=0.0)
    fbox(-1, hl, hl + 0.12, -0.6, 0.6, 0.5, 3.0, dark("#1a1a1a"))
    windscreen(1, hl - 1.0, 2.15, hl - 2.1, 3.08, b - 0.35, gap=0.04)
    for s in (1, -1):                                  # company colour wedge along the side
        sbox(-hl, hl - 0.6, s, b, b + 0.012, 0.86, 1.64, dark("#141414"))
        sbox(-hl, hl - 0.62, s, b, b + 0.022, 0.9, 1.6, cc)
    passenger_windows(-hl + 0.3, hl - 2.5, 4, 2.2, 2.85)
    star(hl - 0.3, 0, 1.0, 0.17, mat("#b81c14", 0.5), face=1)
    for y in (-(b - 0.4), b - 0.4):
        lamp(1, hl - 0.25, y, 0.85, r=0.08)
    for s in (1, -1):
        sbox(-hl, hl - 0.3, s, b - 0.05, b, 0.3, 0.5, dark("#1a1a1a"))


def lev4():
    """Lev4 'Chimaera': needle-nosed maglev head car with a bubble cockpit (a Tu-144 on rails)."""
    hl, b = 3.85, B
    cc = m_cc()
    body = mat(ALU, 0.45, 0.3)
    front = [(hl - 0.2, 0.4), (hl, 0.8), (hl - 0.6, 1.5), (hl - 1.8, 2.3), (hl - 2.6, 2.95)]
    pts = [(-hl, 0.3)] + [(hl - 0.3, 0.3)] + front + [(-hl, 2.95)]
    side_prism(pts, b, body)
    arched_roof(-hl, hl - 2.6, b, 2.95, 3.3, mat(ALU_D, 0.5, 0.3), over=0.0)
    fbox(-1, hl, hl + 0.12, -0.6, 0.6, 0.5, 2.8, dark("#1a1a1a"))
    kit.ball(hl - 2.2, 0, 2.75, 0.75, m_glass(), sx=1.3, sy=0.8, sz=0.55)       # bubble cockpit
    cc_band(-hl, hl - 0.9, 1.05, 1.45)
    passenger_windows(-hl + 0.3, hl - 3.0, 4, 2.0, 2.65)
    star(hl - 0.3, 0, 0.75, 0.13, mat("#b81c14", 0.5), face=1)
    lamp(1, hl - 0.1, 0, 0.9, r=0.1)
    for s in (1, -1):
        sbox(-hl, hl - 0.3, s, b - 0.05, b, 0.3, 0.5, dark("#1a1a1a"))
        sbox(-hl + 0.3, hl - 3.2, s, b, b + 0.02, 2.75, 2.85, dark("#1a1a1a"))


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
