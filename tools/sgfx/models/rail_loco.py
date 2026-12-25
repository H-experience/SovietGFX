"""Soviet locomotives and multiple-unit cars (built by rail.build for kinds not in rail.WAGONS).

Same conventions as rail.py: 8 m long, front towards +X, rail head at z = 0. Models used by
4-view sprite sets (m62, tep60, vl10) are symmetric end to end; the others have a front.
Main paint is company colour (magenta); stripes in cream or yellow sit on dark lines so the
company colour never blends into lavender.

steam:   er (0-10-0 freight), su (2-6-2 passenger), p36 (4-8-4 streamlined express)
diesel:  m62, tep60, te10 (one 2TE10L section), d1 (DMU head car), dr1 (DR1A head car)
electric: vl10, er2 (EMU head car), er200 (high-speed EMU head car)
"""
import math
import kit
from kit import box, mat
from models import vparts
from models.vparts import RUBBER, LAMP, TAIL, acyl, arc, m_cc, m_glass, pane, prism, sbox
from models import rail
from models.rail import HL, B, ZF, dark, bogie, coupler, wheelset, roof_profile, arched_roof, star, star_side

CREAM = "#e0d4a0"
YELLOW = "#e0b830"
REDB = "#8c1c16"        # buffer beams, steam wheels
BLACK = "#1c1c1c"


def face4(p, m, name="quad"):
    return kit.mesh(p, [(0, 1, 2, 3)], m, name)


def fbox(f, xa, xb, y0, y1, z0, z1, m):
    """box between x = f*xa and x = f*xb (f = +1 front, -1 rear)."""
    a, b2 = f * xa, f * xb
    return box(min(a, b2), y0, z0, max(a, b2), y1, z1, m)


def lamp(f, x, y, z, r=0.12, col=LAMP, emit=2.0):
    """Round lamp on an end face looking towards f*X, with a dark rim."""
    acyl("x", (y, z), min(f * x, f * (x + 0.06)), max(f * x, f * (x + 0.06)), r * 1.3, dark("#101010"), n=10)
    acyl("x", (y, z), min(f * (x + 0.04), f * (x + 0.09)), max(f * (x + 0.04), f * (x + 0.09)), r,
         mat(col, 0.2, emit=emit, tex="flat"), n=10)


def stripe(x0, x1, z0, z1, col=CREAM, y=B, line=True):
    """A light band along both sides between z0 and z1, on dark lines."""
    for s in (1, -1):
        if line:
            sbox(x0, x1, s, y, y + 0.012, z0 - 0.04, z1 + 0.04, dark("#141414"))
        sbox(x0, x1, s, y, y + 0.022, z0, z1, mat(col, 0.6))


def windscreen(f, xa, za, xb, zb, hw, gap=0.1, frame=True):
    """Two cab windows on a sloped end face from (xa, za) (bottom) to (xb, zb) (top), facing f*X."""
    o = 0.015
    rub = dark("#0c0c0c")
    if frame:
        face4([(f * (xa + o), -hw - 0.06, za - 0.05), (f * (xa + o), hw + 0.06, za - 0.05),
               (f * (xb + o), hw + 0.06, zb + 0.05), (f * (xb + o), -hw - 0.06, zb + 0.05)][::f], rub)
    for y0, y1 in ((-hw, -gap / 2), (gap / 2, hw)):
        face4([(f * (xa + 2 * o), y0, za), (f * (xa + 2 * o), y1, za), (f * (xb + 2 * o), y1, zb),
               (f * (xb + 2 * o), y0, zb)][::f], m_glass())


def side_prism(pts, b, m, name="body"):
    return prism("y", pts, -b, b, m, name)


def pantograph(x, z, up=1.15, w=0.75):
    """Diamond pantograph on two insulators: lower and upper frames as thin rods, a pan bar on top."""
    ins = mat("#c8c4b4", 0.4, tex="flat")
    met = mat("#3a3a38", 0.5, 0.5, tex="flat")
    for xx in (x - 0.55, x + 0.55):
        for y in (-0.45, 0.45):
            acyl("z", (xx, y), z, z + 0.18, 0.06, ins, n=6)
    box(x - 0.6, -0.5, z + 0.18, x + 0.6, 0.5, z + 0.24, met)
    t = 0.03
    top = z + 0.24 + up
    for y in (-0.38, 0.38):
        kit.rod(x - 0.5, y, z + 0.24, x + 0.05, y, top, t, met)
        kit.rod(x + 0.5, y, z + 0.24, x - 0.05, y, top, t, met)
    box(x - 0.07, -w, top, x + 0.07, w, top + 0.05, mat("#5a5a56", 0.4, 0.6, tex="flat"))
    for y in (-w, w):
        box(x - 0.07, y - 0.02, top - 0.1, x + 0.07, y + 0.02, top, met)


def roof_box(x0, x1, y0, y1, z0, z1, col="#5a5c5a"):
    box(x0, y0, z0, x1, y1, z1, mat(col, 0.7))


def louvres_side(x0, x1, z0, z1, n, b=B):
    m = dark("#1c1c1a")
    for s in (1, -1):
        for i in range(n):
            xa = x0 + (x1 - x0) * i / n + 0.06
            xb = x0 + (x1 - x0) * (i + 1) / n - 0.06
            sbox(xa, xb, s, b, b + 0.02, z0, z1, m)
            for k in range(3):
                zz = z0 + (z1 - z0) * (k + 0.5) / 3
                sbox(xa, xb, s, b + 0.02, b + 0.035, zz - 0.02, zz + 0.02, mat("#5a5a56", 0.5, tex="flat"))


def bogie3(x, r=0.42, b=1.1, pitch=0.95):
    """Three-axle (Co) bogie: welded box frame out at the axle boxes, leaf-spring hangers,
    brake cylinders, sand boxes at the ends."""
    m = mat(rail.BOGIE, 0.7)
    hi_m = mat("#5a5a54", 0.6)
    for k in (-1, 0, 1):
        wheelset(x + k * pitch, r)
    for s in (1, -1):
        lo, hi = (b - 0.12, b) if s > 0 else (-b, -b + 0.12)
        pts = [(x - pitch - 0.5, r + 0.02), (x + pitch + 0.5, r + 0.02), (x + pitch + 0.45, r + 0.4),
               (x - pitch - 0.45, r + 0.4)]
        prism("y", pts, lo, hi, m, "sideframe")
        sbox(x - pitch - 0.45, x + pitch + 0.45, s, b, b + 0.02, r + 0.33, r + 0.4, hi_m)          # top flange
        for k in (-1, 0, 1):
            xa = x + k * pitch
            sbox(xa - 0.17, xa + 0.17, s, b, b + 0.08, r - 0.16, r + 0.18, hi_m)                  # axle box
            sbox(xa - 0.11, xa + 0.11, s, b + 0.08, b + 0.1, r - 0.1, r + 0.1, mat("#6a6a64", 0.5, 0.3))
        for k in (-0.5, 0.5):
            xs = x + k * pitch
            acyl("z", (xs, s * (b + 0.03)), r + 0.05, r + 0.33, 0.07, mat("#7a7a72", 0.5, 0.4), n=6)   # spring
            acyl("y", (xs, r - 0.05), min(s * b, s * (b + 0.12)), max(s * b, s * (b + 0.12)), 0.1, dark("#1e1e1c"), n=8)
        for f in (1, -1):                                                                         # sand box
            xe = x + f * (pitch + 0.42)
            sbox(xe - 0.12, xe + 0.12, s, b - 0.05, b + 0.05, r + 0.05, r + 0.42, hi_m)
        for k in (-1, 0, 1):
            acyl("z", (x + k * pitch, s * (b - 0.02)), r + 0.38, r + 0.62, 0.08, mat("#4a4a46", 0.5, 0.4), n=6)


def frame_skirt(hl, z0, z1, col=None, b=B):
    """Main frame side beams with fuel tank between the bogies."""
    m = col or dark("#222220")
    box(-hl, -b + 0.04, z0, hl, b - 0.04, z1, m)


def fuel_tank(x0, x1, z0, z1, b=B - 0.15):
    from models.trucks import ecyl_x
    ecyl_x(0, (z0 + z1) / 2, x0, x1, b, (z1 - z0) / 2, dark("#262624"), n=12)


def headstock(f, hl, z, col=REDB, b=B):
    """End beam (often red) with the coupler and hoses."""
    fbox(f, hl - 0.05, hl + 0.08, -b + 0.05, b - 0.05, z - 0.25, z + 0.18, mat(col, 0.6))
    fbox(f, hl + 0.08, hl + 0.26, -0.14, 0.14, z - 0.15, z + 0.08, dark("#1c1c1c"))
    for y in (-0.5, 0.5):
        fbox(f, hl + 0.06, hl + 0.14, y - 0.04, y + 0.04, z - 0.45, z - 0.1, dark("#101010"))


# ================================================================ diesel and electric locomotives

def box_loco_body(hl, b, z0, zw, ze, zc, nose=0.4, ends=(1, -1), roofcol=None):
    """Body with sloping cab ends: side profile from z0 up to the window sill zw, the windscreen
    leaning back by nose to the eaves ze, arched roof to the crown zc. ends: which ends have a cab."""
    cc = m_cc()
    fr = hl if 1 in ends else hl
    pts = [(-hl, z0), (hl, z0), (hl, zw)]
    pts += [(hl - nose, ze)] if 1 in ends else [(hl, ze)]
    pts += [(-hl + nose, ze)] if -1 in ends else [(-hl, ze)]
    pts += [(-hl, zw)]
    side_prism(pts, b, cc)
    x0 = -hl + (nose if -1 in ends else 0.0)
    x1 = hl - (nose if 1 in ends else 0.0)
    arched_roof(x0, x1, b, ze, zc, roofcol or mat("#5e605c", 0.7, tex="metal"), over=0.02)
    # roof ends where a cab slopes: a flat lid over the cab
    return x0, x1


def cab_end(f, hl, b, zw, ze, nose, hw=None, stripe_col=YELLOW, star_on=True, lamps="soviet"):
    """Windscreen, lamps, number plate, nose stripe and star on the cab end facing f*X."""
    hw = hw or b - 0.25
    windscreen(f, hl - 0.03, zw + 0.1, hl - nose + 0.06, ze - 0.12, hw)
    # stripe across the nose below the windows, continuing along the sides
    fbox(f, hl, hl + 0.015, -b, b, zw - 0.45, zw - 0.32, dark("#141414"))
    fbox(f, hl + 0.015, hl + 0.03, -b, b, zw - 0.42, zw - 0.35, mat(stripe_col, 0.6))
    if star_on:
        star(f * (hl + 0.02), 0, zw - 0.75, 0.2, mat("#b81c14", 0.5), face=f)
    # buffer-height lamps (two white) and the headlight above the windscreen
    for y in (-(b - 0.3), b - 0.3):
        lamp(f, hl, y, zw - 0.75, r=0.1)
        lamp(f, hl, y * 0.75, zw - 1.0, r=0.06, col=TAIL, emit=0.8)
    lamp(f, hl - nose - 0.02, 0, ze + 0.05, r=0.13)
    # handrails up the end
    for y in (-0.75, 0.75):
        fbox(f, hl + 0.02, hl + 0.06, y - 0.02, y + 0.02, ZF, zw - 0.5, dark("#8a8a84"))


def cab_sides(xc0, xc1, zw, ze, b=B):
    """Cab side window and door between xc0 and xc1 (|x| range near one end)."""
    for s in (1, -1):
        pane(min(xc0, xc1) + 0.1, max(xc0, xc1) - 0.1, zw + 0.1, ze - 0.15, s, b, frame=0.04)


# ---------------------------------------------------------------- liveries that read at 1x
# A pixel at 1x is 0.35 m: a band thinner than 0.45 m, or a stripe that only shows at 4x, does not tell two engines apart.
# Each engine has its own mix of (roof colour, light band: where and how wide, front, roof outline); see the table in
# docs/guide/design.md before you change one. Company colour keeps the largest painted area.
C_CREAM, C_WHITE, C_YELLOW, C_GREY = "#dccb9c", "#cdcec8", "#dca01c", "#a8acaa"
R_ALU, R_DARK, R_OXIDE, R_GREY = "#b0b4b2", "#383a3c", "#7a3a2a", "#686a66"


def paint(col, rough=0.55):
    """Livery paint in exactly this colour: kit.mat() would pull it towards grey (kit.grade), and yellow would come out as tan."""
    r, g, b = kit.hexrgb(col)
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    return mat(tuple(round(lum + (c - lum) / kit.FLAT_SATURATION, 4) for c in (r, g, b)), rough, tex="flat")


def belt(x0, x1, z0, z1, col, y=B, line=True):
    """A broad painted zone along both sides, on dark lines (else the company colour blends into lavender)."""
    for s in (1, -1):
        if line:
            sbox(x0, x1, s, y, y + 0.01, z0 - 0.035, z1 + 0.035, dark("#141414"))
        sbox(x0, x1, s, y, y + 0.018, z0, z1, paint(col))


def on_face(f, p, q, t0, t1, w, m, off=0.02, y0=None):
    """A band across an end face that runs from p to q (side profile points (x, z), as seen at the +X end; f = -1: the rear end):
    from t0 to t1 of the way up, |y| <= w, or from y0 to w."""
    dx, dz = q[0] - p[0], q[1] - p[1]
    n = math.hypot(dx, dz)
    nx, nz = (dz / n, -dx / n) if dz > 0 else (-dz / n, dx / n)
    at = lambda t: (f * (p[0] + dx * t + nx * off), p[1] + dz * t + nz * off)
    (xa, za), (xb, zb) = at(t0), at(t1)
    lo = -w if y0 is None else y0
    return face4([(xa, lo, za), (xa, w, za), (xb, w, zb), (xb, lo, zb)][::f], m)


def front_belt(f, x, z0, z1, col, w=B, line=True):
    """The belt carried round a vertical front at |x|."""
    if line:
        fbox(f, x, x + 0.012, -w, w, z0 - 0.035, z1 + 0.035, dark("#141414"))
    fbox(f, x + 0.012, x + 0.024, -w, w, z0, z1, paint(col))


def chevron(f, x, zo, zi, h, col, w=B):
    """A V over the front at |x|: a band h high that runs from height zo at the corners to zi in the middle."""
    for o, hh, c in ((0.012, h + 0.07, dark("#141414")), (0.024, h, paint(col))):
        for s in (1, -1):
            xx = f * (x + o)
            p = [(xx, s * w, zo - hh / 2), (xx, 0, zi - hh / 2), (xx, 0, zi + hh / 2), (xx, s * w, zo + hh / 2)]
            face4(p if s * f < 0 else p[::-1], c)


def fan(x, z, r=0.5, y=0.0):
    """A radiator fan in the roof: rim, dark well, blades, hub."""
    acyl("z", (x, y), z - 0.05, z + 0.07, r, paint("#8a8c88"), n=16)
    acyl("z", (x, y), z + 0.06, z + 0.075, r * 0.86, dark("#161616"), n=16)
    for i in range(3):
        a = math.pi * i / 3 + 0.3
        kit.rod(x - r * 0.8 * math.cos(a), y - r * 0.8 * math.sin(a), z + 0.09, x + r * 0.8 * math.cos(a), y + r * 0.8 * math.sin(a), z + 0.09,
                0.035, dark("#55585a"))
    acyl("z", (x, y), z + 0.07, z + 0.11, r * 0.2, paint("#8a8c88"), n=8)


def stack(x, z, h=0.25, l=0.2, w=0.3):
    """Exhaust: a flat box with a sooty mouth."""
    box(x - l, -w, z - 0.05, x + l, w, z + h, dark("#2a2a2a"))
    box(x - l + 0.05, -w + 0.05, z + h - 0.01, x + l - 0.05, w - 0.05, z + h + 0.005, dark("#080808"))


def ends(f, hl, z, y, red=True, lamp_r=0.1, col=REDB):
    """What every front has at the foot: buffer beam with coupler, two lamps, two tail lamps."""
    headstock(f, hl, z, col=col)
    for s in (1, -1):
        lamp(f, hl, s * (B - 0.3), y, r=lamp_r)
        if red:
            lamp(f, hl, s * (B - 0.62), y, r=0.06, col=TAIL, emit=0.8)


def cab_door(f, hl, x, z0, ze, b=B):
    for s in (1, -1):
        vparts.outline(f * (hl - x) - 0.28, f * (hl - x) + 0.28, z0 + 0.1, ze, s, b + 0.02)


def cab_window(f, hl, x, zw, ze, b=B, w=0.32):
    for s in (1, -1):
        pane(f * (hl - x) - w, f * (hl - x) + w, zw, ze, s, b + 0.02, frame=0.04)


# ---------------------------------------------------------------- diesels

def m62():
    """M62 'Gagarin' (1965): a plain square box with two flat cabs. Company colour with one broad yellow belt that makes a V on the
    fronts, a black roof with two big fans either side of the exhaust. Symmetric (4-view)."""
    hl, b = 3.85, B
    z0, zw, ze, zc = ZF, 2.55, 3.35, 3.65
    frame_skirt(hl, z0 - 0.3, z0)
    box_loco_body(hl, b, z0, zw, ze, zc, nose=0.2, roofcol=mat(R_DARK, 0.7, tex="metal"))
    belt(-hl, hl, 1.72, 2.2, C_YELLOW)
    for f in (1, -1):
        windscreen(f, hl - 0.03, zw + 0.06, hl - 0.16, ze - 0.12, b - 0.16)
        chevron(f, hl, 1.96, 1.62, 0.46, C_YELLOW)
        star(f * (hl + 0.03), 0, 2.2, 0.17, mat("#b81c14", 0.5), face=f)
        lamp(f, hl - 0.2, 0, ze + 0.06, r=0.14)
        ends(f, hl, ZF - 0.15, 1.42)
        cab_window(f, hl, 0.48, zw + 0.08, ze - 0.14)
        cab_door(f, hl, 1.2, z0, ze - 0.1)
    louvres_side(-1.6, 1.6, 2.6, 3.1, 3)
    for x in (-1.35, 1.35):
        fan(x, zc, 0.62)
    stack(0, zc, 0.25, 0.3, 0.45)
    fuel_tank(-1.2, 1.2, 0.55, 1.0)
    bogie3(2.4)
    bogie3(-2.4)


def tep60():
    """TEP60 (1960), the first Soviet express diesel: both noses rounded, two-tone: roof and lower body in company colour, the
    upper body cream with portholes, the cream runs round the nose as a moustache. Symmetric (4-view)."""
    hl, b = 3.85, B
    z0, zw, ze, zc = ZF, 2.5, 3.3, 3.62
    frame_skirt(hl, z0 - 0.35, z0)
    prof = [(-hl + 0.12, z0), (hl - 0.12, z0), (hl, 1.45), (hl, 2.1), (hl - 0.1, 2.4), (hl - 0.28, 2.62), (hl - 0.72, ze)]
    side_prism(prof + [(-x, z) for x, z in prof[:1:-1]] + [(-hl, 1.45)], b, m_cc())
    arched_roof(-hl + 0.7, hl - 0.7, b, ze, zc, m_cc(), over=0.0)
    belt(-hl + 0.75, hl - 0.75, 2.12, 3.18, C_CREAM)
    for f in (1, -1):
        for s in (1, -1):                              # the cream sweeps down to the nose
            prism("y", [(f * (hl - 0.76), 2.12), (f * (hl - 0.02), 1.72), (f * (hl - 0.02), 2.06), (f * (hl - 0.42), 2.6), (f * (hl - 0.76), 3.12)],
                  *vparts.yspan(s, b, b + 0.018), paint(C_CREAM), "sweep")
        on_face(f, (hl, 1.45), (hl, 2.1), 0.42, 0.94, b, paint(C_CREAM))
        windscreen(f, hl - 0.3, 2.64, hl - 0.68, ze - 0.08, b - 0.22)
        lamp(f, hl + 0.01, 0, 1.9, r=0.17)
        star(f * (hl + 0.02), 0, 1.5, 0.16, mat("#b81c14", 0.5), face=f)
        ends(f, hl - 0.05, ZF - 0.2, 1.5, col="#2a2a28")
        cab_door(f, hl, 1.35, z0, ze - 0.2)
        cab_window(f, hl, 0.92, 2.62, ze - 0.16, w=0.2)
    for s in (1, -1):
        for x in (-1.8, -0.9, 0.0, 0.9, 1.8):
            acyl("y", (x, 2.72), s * (b + 0.03) - 0.015, s * (b + 0.03) + 0.015, 0.27, dark("#8a8a80"), n=14)
            acyl("y", (x, 2.72), s * (b + 0.045) - 0.015, s * (b + 0.045) + 0.015, 0.22, m_glass(), n=14)
    louvres_side(-2.0, 2.0, 1.45, 1.85, 6)
    roof_box(-1.5, 1.5, -0.5, 0.5, zc - 0.05, zc + 0.12, R_GREY)
    for x in (-0.9, 0.0, 0.9):
        box(x - 0.35, -0.4, zc + 0.1, x + 0.35, 0.4, zc + 0.125, dark("#161616"))
    fuel_tank(-1.1, 1.1, 0.5, 0.92)
    bogie3(2.35)
    bogie3(-2.35)


def te10():
    """One section of a 2TE10L (1961): the cab stands behind a short blunt nose, the roof is light grey with a black radiator
    chamber at the rear. Company colour, a yellow belt right under the roof and a yellow nose. Rear end flat with a gangway; the
    rear head of the pair is the same section turned round (OpenTTD multihead)."""
    hl, b = 3.85, B
    z0, zw, ze, zc = ZF, 2.55, 3.35, 3.65
    frame_skirt(hl, z0 - 0.3, z0)
    prof = [(-hl, z0), (hl, z0), (hl, 2.0), (hl - 0.12, 2.18), (hl - 0.62, 2.36), (hl - 0.7, zw), (hl - 0.95, ze), (-hl, ze)]
    side_prism(prof, b, m_cc())
    arched_roof(-1.3, hl - 0.95, b, ze, zc - 0.05, mat(R_ALU, 0.6, tex="metal"), over=0.02)
    # radiator chamber: straight black shutters up to a flat roof with one very large fan
    box(-hl - 0.015, -b - 0.01, 2.3, -1.3, b + 0.01, zc - 0.06, dark("#26282a"))
    for s in (1, -1):
        for i in range(6):
            sbox(-hl + 0.1, -1.4, s, b + 0.01, b + 0.03, 2.42 + i * 0.19, 2.48 + i * 0.19, paint("#6a6c6a"))
    fan(-2.6, zc - 0.06, 0.95)
    belt(-1.3, hl - 0.95, 2.86, 3.3, C_YELLOW)
    windscreen(1, hl - 0.7, zw + 0.04, hl - 0.93, ze - 0.1, b - 0.18)
    lamp(1, hl - 0.95, 0, ze + 0.06, r=0.14)
    on_face(1, (hl - 0.12, 2.18), (hl - 0.62, 2.36), 0.0, 1.0, b, paint(C_YELLOW))         # the nose top and a deep bib below it
    front_belt(1, hl, 1.62, 1.98, C_YELLOW)
    star(hl + 0.03, 0, 1.8, 0.18, mat("#b81c14", 0.5), face=1)
    ends(1, hl, ZF - 0.15, 1.4)
    headstock(-1, hl, ZF - 0.15, col="#2a2a28")
    fbox(-1, hl, hl + 0.06, -0.4, 0.4, z0 + 0.05, ze - 0.2, dark("#1a1a1a"))      # gangway bellows
    cab_window(1, hl, 1.25, zw + 0.05, ze - 0.2)
    cab_door(1, hl, 1.95, z0, ze - 0.1)
    louvres_side(-0.9, 1.3, 1.55, 2.3, 3)
    stack(0.0, zc - 0.05, 0.28, 0.25, 0.4)
    fuel_tank(-1.3, 1.1, 0.55, 1.0)
    bogie3(2.4)
    bogie3(-2.4)


# ---------------------------------------------------------------- electric

def vl10():
    """VL10 (1961) DC freight electric as one 8 m unit: square cabs at both ends, and between them a low roof in red oxide full
    of resistors, busbars and white insulators under two diamond pantographs. Company colour with a yellow sill belt. Symmetric."""
    hl, b = 3.85, B
    z0, zw, ze, zc = ZF, 2.5, 3.3, 3.55
    ox = mat(R_OXIDE, 0.7, tex="flat")
    frame_skirt(hl, z0 - 0.28, z0)
    side_prism([(-hl, z0), (hl, z0), (hl, zw), (hl - 0.14, ze), (-hl + 0.14, ze), (-hl, zw)], b, m_cc())
    for f in (1, -1):
        xa, xb = sorted((f * (hl - 0.14), f * (hl - 1.15)))
        arched_roof(xa, xb, b, ze, zc, ox, over=0.02)              # cab roofs, with the lower machine roof between
        windscreen(f, hl - 0.02, zw + 0.06, hl - 0.12, ze - 0.1, b - 0.12, gap=0.2)
        front_belt(f, hl, 1.35, 1.85, C_YELLOW)
        star(f * (hl + 0.03), 0, 2.16, 0.19, mat("#b81c14", 0.5), face=f)
        lamp(f, hl - 0.14, 0, ze + 0.08, r=0.15)
        ends(f, hl + 0.02, ZF - 0.12, 1.6)
        cab_window(f, hl, 0.5, zw + 0.06, ze - 0.12)
        cab_door(f, hl, 1.2, z0, ze - 0.1)
        pantograph(f * 2.05, ze + 0.1, up=1.15 + zc - ze - 0.1)
    box(-2.7, -b + 0.1, ze, 2.7, b - 0.1, ze + 0.1, ox)
    belt(-hl, hl, 1.35, 1.85, C_YELLOW)
    for s in (1, -1):                                   # machine-room windows
        for x in (-1.5, 0.0, 1.5):
            pane(x - 0.32, x + 0.32, 2.55, 3.0, s, b, frame=0.04)
    for x in (-0.85, 0.0, 0.85):                          # starting resistors in ribbed cases
        box(x - 0.34, -0.85, ze + 0.1, x + 0.34, 0.85, zc + 0.2, paint("#4a4c4c"))
        for i in range(5):
            y = -0.7 + i * 0.35
            box(x - 0.36, y - 0.04, ze + 0.12, x + 0.36, y + 0.04, zc + 0.23, paint("#8a8c8a"))
    box(-2.3, -0.03, zc + 0.3, 2.3, 0.03, zc + 0.34, dark("#c08048"))
    for x in (-2.75, -1.35, 1.35, 2.75):
        for y in (-0.8, 0.8):
            acyl("z", (x, y), ze + 0.08, ze + 0.38, 0.08, paint("#e8e2cc"), n=8)
    box(-1.0, -1.0, 0.5, 1.0, 1.0, z0 - 0.28, dark("#1e1e1c"))          # transformer / battery boxes
    bogie(2.45, 2.0, 0.45)
    bogie(-2.45, 2.0, 0.45)


# ================================================================ multiple-unit head cars

def mu_body(hl, b, z0, zt, zc, body, front_pts, roofcol="#6a6c68", roof_nose=0.0, roofm=None):
    """MU car body: side profile with the given front (list of (x, z) from the floor up to the
    eaves, x decreasing), a flat rear with gangway. roof_nose: the roof slopes down over that
    length to the windscreen top instead of ending in a vertical arch (streamlined fronts)."""
    pts = [(-hl, z0)] + [(p[0], p[1]) for p in front_pts] + [(-hl, zt)]
    side_prism(pts, b, body)
    x1 = front_pts[-1][0]
    rm = roofm or mat(roofcol, 0.8, tex="metal")
    arched_roof(-hl, x1 - roof_nose, b, zt, zc, rm, over=0.03)
    if roof_nose:
        prof = roof_profile(b + 0.03, zt, zc)
        n = len(prof)
        v = [(x1 - roof_nose, y, z) for y, z in prof] + [(x1, y, zt + (z - zt) * 0.08) for y, z in prof]
        f = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]
        f += [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
        kit.mesh(v, f, rm, "roofnose")
    fbox(-1, hl, hl + 0.14, -0.55, 0.55, z0 + 0.1, zt - 0.1, dark("#1a1a1a"))


def passenger_windows(x0, x1, n, z0, z1, b=B, doors=()):
    step = (x1 - x0) / n
    for s in (1, -1):
        for i in range(n):
            c = x0 + step * (i + 0.5)
            if any(d0 < c < d1 for d0, d1 in doors):
                continue
            pane(c - step * 0.38, c + step * 0.38, z0, z1, s, b, vent=True, frame=0.035)
        for d0, d1 in doors:
            vparts.outline(d0, d1, ZF + 0.05, z1 + 0.05, s, b)
            pane(d0 + 0.08, (d0 + d1) / 2 - 0.03, z0 + 0.05, z1 - 0.05, s, b + 0.005)
            pane((d0 + d1) / 2 + 0.03, d1 - 0.08, z0 + 0.05, z1 - 0.05, s, b + 0.005)


def d1():
    """D1 (Ganz, 1964) DMU head car: a rounded Hungarian front with a big two-piece screen, a bright aluminium roof with a row
    of ventilators, company colour with one cream belt below the windows that dips to a moustache on the nose."""
    hl, b = 3.85, B
    z0, zt, zc = ZF, 3.25, 3.66
    cc = m_cc()
    front = [(hl - 0.1, z0), (hl, 1.4), (hl, 2.0), (hl - 0.12, 2.35), (hl - 0.5, zt)]
    mu_body(hl, b, z0, zt, zc, cc, front, roofcol=R_ALU, roof_nose=0.35)
    box(-hl, -b + 0.05, z0 - 0.4, hl - 0.1, b - 0.05, z0, dark("#222220"))
    windscreen(1, hl - 0.13, 2.38, hl - 0.47, zt - 0.06, b - 0.14, gap=0.12)
    belt(-hl, hl - 0.02, 1.62, 2.1, C_CREAM)
    chevron(1, hl, 1.86, 1.56, 0.42, C_CREAM)
    lamp(1, hl - 0.45, 0, zt + 0.12, r=0.15)
    star(hl + 0.03, 0, 2.0, 0.16, mat("#b81c14", 0.5), face=1)
    ends(1, hl - 0.04, ZF - 0.15, 1.42, col="#2a2a28")
    coupler(hl)
    passenger_windows(-hl + 0.3, hl - 1.5, 5, 2.32, 3.02, doors=((hl - 1.45, hl - 0.85),))
    for s in (1, -1):
        pane(hl - 0.75, hl - 0.32, 2.36, 3.0, s, b, frame=0.035)
    for x in (-3.0, -1.9, -0.8, 0.3, 1.4):
        acyl("z", (x, 0), zc - 0.05, zc + 0.1, 0.2, paint("#55585a"), n=10)
    box(-1.6, -0.9, 0.5, 0.8, 0.9, z0 - 0.4, dark("#1c1c1a"))       # engine and gearbox under the floor
    bogie(2.6, 1.8, 0.42)
    bogie(-2.6, 1.8, 0.42)


def dr1():
    """DR1A (Riga, 1970s) DMU head car: white upper body and roof edge over company colour, a raked cab with a black mask round
    the screen, and the big black radiator box on the roof behind it."""
    hl, b = 3.85, B
    z0, zt, zc = ZF, 3.25, 3.66
    front = [(hl, z0), (hl, 1.6), (hl - 0.22, 2.1), (hl - 0.8, zt)]
    mu_body(hl, b, z0, zt, zc, m_cc(), front, roofcol=R_GREY)
    box(-hl, -b + 0.05, z0 - 0.4, hl - 0.1, b - 0.05, z0, dark("#222220"))
    belt(-hl, hl - 0.95, 2.22, 3.22, C_WHITE)
    for s in (1, -1):                                       # the white ends in a slant parallel to the front
        prism("y", [(hl - 0.98, 2.22), (hl - 0.52, 2.22), (hl - 0.92, 3.22), (hl - 0.98, 3.22)], *vparts.yspan(s, b, b + 0.018), paint(C_WHITE), "slant")
    on_face(1, front[2], front[3], 0.0, 1.0, b, dark("#101214"))        # black mask with the screen in it
    windscreen(1, hl - 0.3, 2.28, hl - 0.74, zt - 0.12, b - 0.2, gap=0.12, frame=False)
    on_face(1, front[1], front[2], 0.1, 0.95, b, paint(C_WHITE))
    lamp(1, hl - 0.76, 0, zt + 0.08, r=0.14)
    star(hl + 0.02, 0, 1.38, 0.17, mat("#b81c14", 0.5), face=1)
    ends(1, hl, ZF - 0.15, 1.36, col="#2a2a28")
    coupler(hl)
    passenger_windows(-hl + 0.3, hl - 1.7, 5, 2.35, 2.98, b=b + 0.018, doors=((hl - 1.65, hl - 1.05),))
    box(-3.5, -0.95, zc - 0.25, -1.2, 0.95, zc + 0.23, dark("#26282a"))          # radiator box
    for x in (-2.95, -1.75):
        acyl("z", (x, 0), zc + 0.2, zc + 0.26, 0.48, paint("#8a8c88"), n=14)
        acyl("z", (x, 0), zc + 0.26, zc + 0.29, 0.4, dark("#121212"), n=14)
    stack(0.4, zc, 0.12, 0.2, 0.3)
    box(-1.6, -0.9, 0.5, 0.8, 0.9, z0 - 0.4, dark("#1c1c1a"))
    bogie(2.6, 1.8, 0.42)
    bogie(-2.6, 1.8, 0.42)


def er2():
    """ER2 (Riga, 1962) suburban EMU head car, the elektrichka: a flat front whose lower half carries the bright yellow warning
    panel, ribbed lower sides, two double doors, black ventilator boxes along the roof and a pantograph over the rear."""
    hl, b = 3.85, B
    z0, zt, zc = ZF, 3.25, 3.66
    cc = m_cc()
    front = [(hl, z0), (hl, 2.3), (hl - 0.2, zt)]
    mu_body(hl, b, z0, zt, zc, cc, front, roofcol=R_GREY)
    box(-hl, -b + 0.05, z0 - 0.4, hl - 0.1, b - 0.05, z0, dark("#222220"))
    windscreen(1, hl - 0.02, 2.36, hl - 0.18, zt - 0.08, b - 0.14, gap=0.3)
    fbox(1, hl - 0.02, hl + 0.015, -0.12, 0.12, 2.3, zt, dark("#121212"))
    front_belt(1, hl, 1.34, 2.2, C_YELLOW)
    for k in (-1, 1):                                       # cream-edged V on the panel
        on_face(1, (hl + 0.02, 1.44), (hl + 0.02, 1.74), 0.0, 1.0, k * 0.2 + 0.18, paint(REDB), y0=k * 0.2 - 0.18)
    for s in (1, -1):                                       # the panel turns the corner up to the cab door
        sbox(hl - 0.62, hl, s, b, b + 0.018, 1.34, 2.2, paint(C_YELLOW))
        for i in range(4):                                  # pressed ribs along the lower side
            z = 1.36 + i * 0.2
            sbox(-hl, hl - 0.66, s, b, b + 0.035, z, z + 0.05, cc)
    belt(-hl, hl - 0.62, 2.0, 2.2, C_CREAM)
    lamp(1, hl - 0.2, 0, zt + 0.12, r=0.17)
    ends(1, hl + 0.02, ZF - 0.15, 1.6, col="#2a2a28")
    coupler(hl)
    passenger_windows(-hl + 0.2, hl - 1.3, 6, 2.36, 3.0, doors=((-0.4, 0.35), (hl - 1.25, hl - 0.65)))
    for s in (1, -1):
        for d0, d1_ in ((-0.4, 0.35), (hl - 1.25, hl - 0.65)):
            sbox(d0 + 0.02, d1_ - 0.02, s, b + 0.03, b + 0.04, 1.3, 2.3, paint("#3a3c3e"))
        pane(hl - 0.55, hl - 0.22, 2.36, 3.0, s, b, frame=0.035)
    pantograph(-2.4, zc - 0.05)
    for x in (-1.0, 0.0, 1.0, 2.0):
        for y in (-0.55, 0.55):
            box(x - 0.3, y - 0.2, zc - 0.25, x + 0.3, y + 0.2, zc + 0.08, dark("#303234"))
    box(-1.4, -0.9, 0.55, 1.0, 0.9, z0 - 0.4, dark("#1c1c1a"))
    bogie(2.6, 1.8, 0.42)
    bogie(-2.6, 1.8, 0.42)


def er200():
    """ER200 (1984) high-speed EMU head car: a long wedge nose, the roof in company colour, a black window ribbon from the screen
    to the rear, a white belt under it that covers the nose, company-colour skirts over the bogies."""
    hl, b = 3.85, B
    z0, zt, zc = ZF, 3.15, 3.5
    cc = m_cc()
    front = [(hl - 0.05, z0 - 0.25), (hl, 1.2), (hl - 0.18, 1.6), (hl - 0.95, 2.2), (hl - 1.9, zt)]
    mu_body(hl, b, z0 - 0.25, zt, zc, cc, front, roof_nose=0.5, roofm=cc)
    windscreen(1, hl - 1.05, 2.3, hl - 1.82, zt - 0.05, b - 0.12, gap=0.05)
    belt(-hl, hl - 1.0, 1.6, 2.2, C_WHITE)
    for s in (1, -1):
        prism("y", [(hl - 1.03, 1.6), (hl - 0.2, 1.6), (hl - 0.97, 2.18), (hl - 1.03, 2.2)], *vparts.yspan(s, b, b + 0.018), paint(C_WHITE), "nose")
        prism("y", [(-hl, 2.32), (hl - 1.12, 2.32), (hl - 1.8, 3.05), (-hl, 3.05)], *vparts.yspan(s, b, b + 0.018), dark("#121416"), "ribbon")
    on_face(1, front[2], front[3], 0.0, 1.0, b, paint(C_WHITE))
    on_face(1, front[1], front[2], 0.55, 1.0, b, dark("#141414"))
    passenger_windows(-hl + 0.3, hl - 2.4, 5, 2.4, 2.95, b=b + 0.018, doors=((hl - 2.35, hl - 1.85),))
    star(hl + 0.02, 0, 1.12, 0.14, paint("#d8d4c8"), face=1)
    for y in (-(b - 0.4), b - 0.4):
        fbox(1, hl - 0.1, hl + 0.01, y - 0.25, y + 0.25, 1.22, 1.42, dark("#101010"))
        lamp(1, hl - 0.03, y - 0.1, 1.32, r=0.09)
        lamp(1, hl - 0.03, y + 0.12, 1.32, r=0.06, col=TAIL, emit=0.8)
    fbox(1, hl - 0.05, hl + 0.15, -0.4, 0.4, 0.6, 0.95, dark("#2a2a28"))        # nose fairing coupler
    pantograph(-2.6, zc - 0.05)
    roof_box(-1.6, 0.6, -0.6, 0.6, zc - 0.05, zc + 0.1, "#6a6c68")
    bogie(2.5, 1.8, 0.42)
    bogie(-2.6, 1.8, 0.42)
    for s in (1, -1):                                  # skirts over the bogies
        for x in (2.5, -2.6):
            sbox(x - 1.4, x + 1.4, s, b - 0.06, b, 0.75, z0 - 0.25, cc)


# ================================================================ steam

def driver(x, r, col=REDB, spokes=12, counter=True):
    """Spoked driving wheel pair: red centre, dark tyre, hub and crank on the outside."""
    for s in (1, -1):
        y0 = s * 0.8
        acyl("y", (x, r), y0 - 0.09, y0 + 0.09, r, dark("#1e1e1e"), n=18)            # tyre
        yo = y0 + s * 0.09
        acyl("y", (x, r), min(yo, yo + s * 0.01), max(yo, yo + s * 0.01), r * 0.95, mat("#d8d4c8", 0.6, tex="flat"),
             n=18)                                                                       # white-lined tyre rim
        yo = yo + s * 0.01
        acyl("y", (x, r), min(yo, yo + s * 0.02), max(yo, yo + s * 0.02), r * 0.86, mat(col, 0.6), n=16)
        for i in range(spokes // 2):
            a = math.pi * i / (spokes // 2)
            kit.rod(x - r * 0.8 * math.cos(a), yo + s * 0.03, r - r * 0.8 * math.sin(a),
                    x + r * 0.8 * math.cos(a), yo + s * 0.03, r + r * 0.8 * math.sin(a), 0.025, dark("#2a1210"))
        acyl("y", (x, r), min(yo, yo + s * 0.07), max(yo, yo + s * 0.07), r * 0.22, mat(col, 0.5), n=10)
        if counter:
            prism("y", [(x + r * 0.75 * math.cos(math.radians(a)), r + r * 0.75 * math.sin(math.radians(a)))
                        for a in range(200, 341, 20)], min(yo, yo + s * 0.04), max(yo, yo + s * 0.04),
                  mat(col, 0.6), "counterweight")


def small_wheels(x, r, col=REDB):
    for s in (1, -1):
        acyl("y", (x, r), s * 0.8 - 0.08, s * 0.8 + 0.08, r, dark("#1e1e1e"), n=14)
        acyl("y", (x, r), s * 0.88 - 0.01, s * 0.88 + 0.02, r * 0.8, mat(col, 0.6), n=12)


def rods(xs, r, z):
    """Side rods coupling the drivers and the main rod to the cylinder."""
    m = mat("#9a9a94", 0.4, 0.6, tex="flat")
    for s in (1, -1):
        y = s * 1.0
        box(min(xs) - 0.05, min(y, y + s * 0.05), z - 0.05, max(xs) + 0.05, max(y, y + s * 0.05), z + 0.05, m)


def boiler(x0, x1, cz, r, m, bands=True):
    acyl("x", (0, cz), x0, x1, r, m, n=20)
    if bands:
        for i in range(1, 4):
            x = x0 + (x1 - x0) * i / 4
            acyl("x", (0, cz), x - 0.03, x + 0.03, r + 0.02, dark("#3a3a38"), n=20)


def underboiler(x0, x1, z, cz, r):
    """What fills the gap between the boiler and the running plate: the ash pan and frame plates with their ribs, and a feed
    pipe. Without them the shadow there was one pure black band along the whole engine."""
    for s in (1, -1):
        sbox(x0, x1, s, 0.1, r * 0.93, z - 0.02, cz - r * 0.45, mat("#5e5e5a", 0.7, tex="flat"))
        for k in range(int((x1 - x0) / 0.55)):
            x = x0 + 0.3 + k * 0.55
            sbox(x - 0.05, x + 0.05, s, r * 0.9, r * 0.97, z - 0.02, cz - r * 0.5, mat("#3a3a38", 0.7, tex="flat"))
        acyl("x", (s * (r + 0.02), z + 0.16), x0 + 0.1, x1 - 0.2, 0.055, mat("#8a6a4c", 0.5, 0.3, tex="flat"), n=6)


def smokebox(x0, x1, cz, r, star_on=True):
    blk = dark("#161616")
    acyl("x", (0, cz), x0, x1, r + 0.03, mat("#1a1a1a", 0.5), n=20)
    acyl("x", (0, cz), x1, x1 + 0.06, r * 0.82, mat("#222222", 0.4), n=20)       # door
    acyl("x", (0, cz), x1 + 0.06, x1 + 0.1, 0.1, mat("#6a6a64", 0.4, 0.5), n=8)     # door wheel
    if star_on:
        star(x1 + 0.08, 0, cz + 0.32, 0.18, mat("#b81c14", 0.5), face=1)
    lamp(1, x1 - 0.1, 0, cz + r + 0.12, r=0.14)                                    # headlamp on top


def chimney(x, z0, z1, r=0.2):
    acyl("z", (x, 0), z0, z1, r, mat("#1a1a1a", 0.6), n=12)
    acyl("z", (x, 0), z1 - 0.08, z1, r + 0.05, mat("#1a1a1a", 0.6), n=12)


def dome(x, z0, h, r):
    acyl("z", (x, 0), z0, z0 + h, r, mat("#1e1e1e", 0.5), n=12)
    kit.ball(x, 0, z0 + h, r, mat("#1e1e1e", 0.5), sz=0.5, n=12)


def cab_steam(x0, x1, b, z0, zr, cc, windows=True):
    """Steam cab: company-colour sides with a window, arched roof."""
    box(x0, -b, z0, x1, b, zr - 0.3, cc)
    arched_roof(x0 - 0.15, x1 + 0.15, b, zr - 0.3, zr, mat("#1e1e1e", 0.6), over=0.06)
    if windows:
        for s in (1, -1):
            pane(x0 + 0.25, x1 - 0.2, zr - 1.1, zr - 0.5, s, b, frame=0.04)
        box(x1, -b + 0.15, zr - 1.1, x1 + 0.02, -0.35, zr - 0.5, m_glass())      # front windows
        box(x1, 0.35, zr - 1.1, x1 + 0.02, b - 0.15, zr - 0.5, m_glass())


def tender(x0, x1, b, z0, zt, cc, bogies=True, coal=True, streamlined=False):
    """Tender: company-colour tank with coal on top, on two bogies (or 3 axles)."""
    box(x0, -b, z0, x1, b, zt, cc)
    box(x0 - 0.05, -b - 0.03, z0 - 0.08, x1 + 0.05, b + 0.03, z0 + 0.05, dark("#1a1a1a"))
    if coal and not streamlined:
        box(x0 + 0.1, -b + 0.08, zt, x1 - 0.1, b - 0.08, zt + 0.25, cc)
        from models import trucks
        trucks.load_heap("coal", x0 + 0.5, x1 - 0.1, b - 0.12, zt + 0.15, zt + 0.55)
    elif streamlined:
        arched_roof(x0, x1, b, zt, zt + 0.25, cc, over=0.0)
    for s in (1, -1):
        sbox(x0, x1, s, b, b + 0.012, zt - 0.32, zt - 0.2, dark("#141414")) if streamlined else None
    if bogies:
        bogie((x0 + x1) / 2 + 0.75, 1.0, 0.33, b=0.95)
        bogie((x0 + x1) / 2 - 0.75, 1.0, 0.33, b=0.95)
    box(x0 - 0.2, -0.14, 0.85, x0, 0.14, 1.05, dark("#202020"))                   # rear coupler
    box(x0 - 0.05, -b + 0.05, 0.75, x0, b - 0.05, 1.05, mat(REDB, 0.6))
    for y in (-(b - 0.3), b - 0.3):
        lamp(-1, -x0, y, zt - 0.4, r=0.09, col=TAIL, emit=0.8)


def footplate(x0, x1, z, b=B + 0.05, edge=None):
    box(x0, -b, z - 0.06, x1, b, z, dark("#1a1a1a"))
    for s in (1, -1):
        sbox(x0, x1, s, b - 0.01, b + 0.01, z - 0.1, z, edge or mat("#d8d4c8", 0.6, tex="flat"))


def cylinders(x, cz, r=0.32, b=1.05):
    for s in (1, -1):
        acyl("x", (s * b, cz), x - 0.45, x + 0.45, r, mat("#1e1e1e", 0.5), n=12)
        acyl("x", (s * b, cz), x + 0.45, x + 0.5, r * 0.9, mat("#5a5a56", 0.4, 0.5), n=12)


def er():
    """Er (0-10-0, 1931-57): the workhorse freight steam: five small drivers, black boiler, company
    colour cab and tender, red wheels; compressed with its tender into 8 m."""
    cc = m_cc()
    blk = mat(BLACK, 0.45)
    r = 0.43
    xs = [2.95, 2.06, 1.17, 0.28, -0.61]          # five drivers, not touching
    cz, br = 2.25, 0.72
    for x in xs:
        driver(x, r, spokes=10, counter=False)
    rods(xs, r, r * 0.8)
    cylinders(3.4, 0.9)
    box(-1.0, -0.65, 0.6, 3.7, 0.65, 1.45, dark("#1a1a1a"))                        # frames
    footplate(-0.6, 3.85, 1.45)
    boiler(-0.4, 3.1, cz, br, blk)
    underboiler(-0.35, 3.6, 1.45, cz, br)
    smokebox(3.1, 3.7, cz, br)
    chimney(3.35, cz + br - 0.1, cz + br + 0.65)
    dome(2.1, cz + br - 0.1, 0.3, 0.3)
    dome(1.2, cz + br - 0.1, 0.25, 0.26)
    for s in (1, -1):                                       # air pump and pipes on the side
        acyl("z", (2.6, s * 0.9), 1.5, 2.3, 0.14, mat("#2a2a2a", 0.5), n=8)
        acyl("x", (s * 0.75, cz - 0.2), 0.0, 3.0, 0.05, mat("#8a8a84", 0.4, 0.5, tex="flat"), n=6)
    headstock(1, 3.85, 1.15)
    cab_steam(-1.45, -0.35, B, 1.45, 3.7, cc)
    tender(-3.85, -1.6, B - 0.05, 1.3, 2.75, cc)
    for s in (1, -1):
        sbox(-1.45, -0.35, s, B, B + 0.02, 2.1, 2.22, mat(YELLOW, 0.6))
        sbox(-3.8, -1.65, s, B - 0.05, B - 0.03, 2.1, 2.22, mat(YELLOW, 0.6))


def su():
    """Su (2-6-2, 1925-51) passenger steam: three tall drivers, pony and trailing axles, company
    black boiler, company colour cab, tender and running-board band, white-rimmed running board."""
    cc = m_cc()
    r = 0.68
    xs = [2.15, 1.0, -0.15]
    cz, br = 2.5, 0.72
    small_wheels(3.3, 0.36)
    small_wheels(-1.1, 0.4)
    for x in xs:
        driver(x, r)
    rods(xs, r, r * 0.75)
    cylinders(3.25, 1.05)
    box(-1.4, -0.6, 0.7, 3.7, 0.6, 1.62, dark("#1a1a1a"))
    footplate(-1.4, 3.85, 1.62)
    boiler(-0.6, 3.0, cz, br, mat(BLACK, 0.45))      # black boiler: company colour on cab, tender, skirt band
    smokebox(3.0, 3.65, cz, br)
    underboiler(-0.55, 3.55, 1.62, cz, br)
    for s in (1, -1):
        sbox(-1.4, 3.6, s, B - 0.04, B + 0.01, 1.42, 1.6, cc)
    chimney(3.3, cz + br - 0.1, cz + br + 0.55)
    dome(1.9, cz + br - 0.1, 0.32, 0.3)
    dome(0.9, cz + br - 0.1, 0.28, 0.27)
    for s in (1, -1):
        acyl("z", (2.6, s * 0.92), 1.65, 2.45, 0.14, mat("#2a2a2a", 0.5), n=8)
    headstock(1, 3.85, 1.25)
    cab_steam(-1.7, -0.55, B, 1.62, 3.75, cc)
    tender(-3.85, -1.85, B - 0.05, 1.3, 2.85, cc)
    for s in (1, -1):
        sbox(-3.8, -1.9, s, B - 0.05, B - 0.03, 2.2, 2.3, mat(CREAM, 0.6))


def p36():
    """P36 (4-8-4, 1950): the last Soviet express steam: a long boiler under a smooth top casing,
    round smokebox with the star and the headlamp on top, a deep skirt along the running board
    with a cream band (the big drivers showing below it) in company colour, dark boiler, matching tender."""
    cc = m_cc()
    r = 0.62
    xs = [2.2, 1.25, 0.3, -0.65]
    cz, br = 2.5, 0.74
    small_wheels(3.5, 0.32)
    small_wheels(2.95, 0.32)
    small_wheels(-1.55, 0.36)
    for x in xs:
        driver(x, r, spokes=14)
    rods(xs, r, r * 0.75)
    cylinders(3.3, 0.95, r=0.3)
    box(-2.0, -0.6, 0.7, 3.7, 0.6, 1.75, dark("#1a1a1a"))
    casing = mat("#2a302c", 0.45)          # dark boiler and casing: company colour only on the skirt, cab, tender
    boiler(-1.0, 2.95, cz, br, casing, bands=False)
    smokebox(2.95, 3.55, cz, br)
    # smooth casing along the top: chimney, domes and sand box all under one cover
    box(-0.9, -0.34, cz + br - 0.2, 2.9, 0.34, cz + br + 0.05, casing)
    acyl("x", (0, cz + br + 0.02), -0.9, 2.9, 0.34, casing, n=14, name="casing")
    chimney(2.7, cz + br + 0.1, cz + br + 0.42, r=0.2)
    for x in (0.2, 1.3):                                            # hatches in the casing
        box(x - 0.2, -0.2, cz + br + 0.33, x + 0.2, 0.2, cz + br + 0.38, dark("#262626"))
    # running board with the deep skirt and the cream band; the drivers show below it
    footplate(-2.0, 3.85, 1.78, edge=dark("#141414"))
    for s in (1, -1):
        sbox(-2.0, 3.6, s, B - 0.06, B, 1.38, 1.78, cc)
        sbox(-2.0, 3.6, s, B, B + 0.012, 1.48, 1.66, dark("#141414"))
        sbox(-2.0, 3.6, s, B, B + 0.022, 1.52, 1.62, mat(CREAM, 0.6))
        for x in (-1.7, 2.2):                                       # steps
            sbox(x - 0.15, x + 0.15, s, B - 0.05, B + 0.03, 0.95, 1.0, dark("#2a2a28"))
        acyl("z", (2.55, s * 0.95), 1.8, 2.45, 0.15, mat("#2a2a2a", 0.5), n=8)    # air pumps
    headstock(1, 3.85, 1.15, col=REDB)
    for y in (-0.55, 0.55):
        lamp(1, 3.85, y, 1.55, r=0.09)
    cab_steam(-2.1, -1.0, B, 1.75, 3.8, cc)
    tender(-3.85, -2.25, B - 0.05, 1.3, 3.1, cc, streamlined=True)
    for s in (1, -1):
        sbox(-3.85, -2.25, s, B - 0.05, B - 0.03, 1.52, 1.62, mat(CREAM, 0.6))
        sbox(-2.1, -1.0, s, B, B + 0.022, 1.52, 1.62, mat(CREAM, 0.6))


LOCOS = {"er": er, "su": su, "p36": p36, "m62": m62, "tep60": tep60, "te10": te10, "vl10": vl10,
         "d1": d1, "dr1": dr1, "er2": er2, "er200": er200}


def build(kind, load=False, **kw):
    if kind in LOCOS:
        LOCOS[kind]()
    else:
        from models import rail_future
        rail_future.build(kind, load=load, **kw)
