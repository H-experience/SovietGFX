"""Soviet lorries for every temperate cargo, built from shared cabs, chassis and bodies.

build(kind, load=False, ...) with kind one of the keys of KINDS. A lorry is
cab + chassis + body (+ load): the cab functions return a Cab (where the body may start,
the axle positions, wheel radius), the body functions fill the frame behind it.

Cabs:   gaz51 (1946, bonnet, separate wings), zil130 (1964, wide grille, panoramic screen),
        gaz53 (1965, smaller zil-like), zil131 (6x6, square wings), kamaz (1976 cab-over,
        flat face, roof lamps), maz (MAZ-500/5335 cab-over, vertical grille), raf (RAF-2203 van).
Bodies: tipper, dropside (+ grain boards), boxvan, armour box, tank, livestock slats,
        log bunks, steel flatbed, tarpaulin.
"""
import math
import kit
from kit import box, mat
from models.vparts import (WHITE, RUBBER, CHASSIS, LAMP, AMBER, STEEL, acyl, arc, arch, axle, grille_x,
                           handle, headlamp, loft, m_cc, m_chrome, m_glass, mirror, outline, pane, plate,
                           prism, rect_lamp, sbox, tail_lamps, wheel)


class Cab:
    def __init__(self, **kw):
        self.__dict__.update(kw)


def face4(p, m, name="quad"):
    return kit.mesh(p, [(0, 1, 2, 3)], m, name)


def black():
    return mat("#101010", 0.8, tex="flat")


# ---------------------------------------------------------------- cab shells

def cab_shell(xfc, xbc, b, z0, zw, zt, zr, slope=0.15, rf=0.2, rr=0.1, door=None, wrap=False,
              rear_win=True, vent=True, roof=None, body=None):
    """The cab box from x=xbc (back) to xfc (front), floor z0, window sill zw, window top zt,
    roof zr. slope: how far the windscreen top leans back. door: (x0, x1) of the door.
    wrap: panoramic corner glass (ZIL-130)."""
    cc = body or m_cc()
    rm = roof or cc
    loft([(z0, xfc, xbc, b, rf, rr),
          (zw, xfc, xbc, b, rf, rr),
          (zt, xfc - slope, xbc, b - 0.03, rf, rr),
          (zr - 0.07, xfc - slope - 0.05, xbc + 0.03, b - 0.07, rf, rr),
          (zr, xfc - slope - 0.22, xbc + 0.15, b - 0.22, max(0.05, rf * 0.8), rr)],
         [cc, cc, cc, rm, rm], n=3)
    # windscreen: two panes in a rubber surround, on the sloping front
    yw = b - rf - (0.02 if wrap else 0.08)
    rub = mat("#0c0c0c", 0.6, tex="flat")
    za, zb = zw + 0.06, zt - 0.06
    xa, xb = xfc - slope * (za - zw) / (zt - zw), xfc - slope * (zb - zw) / (zt - zw)
    face4([(xa + 0.012, -yw, za - 0.03), (xa + 0.012, yw, za - 0.03), (xb + 0.012, yw, zb + 0.03),
           (xb + 0.012, -yw, zb + 0.03)], rub)
    for y0, y1 in ((-yw + 0.03, -0.04), (0.04, yw - 0.03)):
        face4([(xa + 0.022, y0, za), (xa + 0.022, y1, za), (xb + 0.022, y1, zb), (xb + 0.022, y0, zb)], m_glass())
    # wipers resting on the sill
    for y in (-yw * 0.5, yw * 0.45):
        box(xa - 0.02, y - 0.3, za - 0.02, xa + 0.04, y + 0.3, za + 0.02, mat("#080808", tex="flat"))
    d0, d1 = door or (xbc + 0.2, xfc - 0.25)
    for s in (1, -1):
        y = b - 0.005
        if wrap:      # corner glass round to the door pillar
            pane(xfc - rf - 0.05, xfc - 0.02, za, zb, s, y - 0.05)
        pane(d0 + 0.1, d1 - 0.08, za, zb, s, y, vent=False)
        if vent:      # the swivelling quarter light at the front of the door window
            sbox(d1 - 0.36, d1 - 0.31, s, y + 0.02, y + 0.04, za, zb, mat("#080808", tex="flat"))
        outline(d0, d1, z0 + 0.05, zt + 0.02, s, y, t=0.03)
        handle(d0 + 0.2, s, y + 0.005, zw - 0.12)
        sbox(d0 + 0.05, d1 - 0.05, s, b - 0.25, b + 0.02, z0 - 0.25, z0 - 0.17, mat("#1c1c1c", tex="flat"))  # step
    if rear_win:
        box(xbc - 0.015, -0.45, za + 0.08, xbc + 0.01, 0.45, zb - 0.05, m_glass())


# ---------------------------------------------------------------- bonneted cabs

def front_wings_integrated(xf, xc, b, fa, r, z0, zt, cc, square=False):
    """ZIL/GAZ-53 style: the whole width of the front end is one pressing with the wheel
    arches cut out of its sides (square cut for the ZIL-131)."""
    R = r + 0.12
    pts = [(xc, z0), (xc, zt), (xf - 0.12, zt), (xf, zt - 0.12), (xf, z0)]
    if square:
        cut = [(fa + R, z0), (fa + R, r + 0.65), (fa - R, r + 0.65), (fa - R, z0)]
    else:
        cut = [(fa + R, z0)] + arc(fa, r, R, 0, 180, 10)[1:-1] + [(fa - R, z0)]
    outline_pts = [(xc, z0), (fa - R, z0)] + list(reversed(cut))[1:-1] + [(fa + R, z0), (xf, z0), (xf, zt - 0.12),
                                                                         (xf - 0.12, zt), (xc, zt)]
    for s in (1, -1):
        lo, hi = (0.55, b) if s > 0 else (-b, -0.55)
        prism("y", outline_pts, lo, hi, cc, "wing")
    box(xc, -0.56, z0, xf - 0.05, 0.56, zt, mat("#202020", tex="flat"))        # engine bay between the wings


def bonnet_cab(style, xf):
    """Bonneted lorries. Returns the Cab; xf is the front of the bumper."""
    if style == "gaz51":
        b, r, fa = 1.1, 0.45, xf - 0.95
        L = dict(xc=xf - 1.45, z0=0.85, zw=1.7, zt=2.28, zr=2.48, cabl=1.45)
    elif style == "gaz53":
        b, r, fa = 1.15, 0.47, xf - 0.9
        L = dict(xc=xf - 1.6, z0=0.85, zw=1.72, zt=2.38, zr=2.6, cabl=1.5)
    else:               # zil130, zil131
        b, r, fa = 1.2, 0.5, xf - 0.92
        if style == "zil131":
            r = 0.56
        L = dict(xc=xf - 1.75, z0=0.88, zw=1.75, zt=2.5, zr=2.75, cabl=1.6)
    cc = m_cc()
    xc, z0 = L["xc"], L["z0"]
    xb = xc - L["cabl"]
    if style == "gaz51":
        # narrow rounded bonnet with a tall grille, separate flowing wings
        loft([(0.8, xf - 0.12, xc, 0.5, 0.22, 0.05), (1.45, xf - 0.12, xc, 0.52, 0.25, 0.05),
              (1.62, xf - 0.25, xc, 0.4, 0.3, 0.05)], [cc, cc, cc], n=4)
        grille_x(xf - 0.12, -0.36, 0.36, 0.82, 1.45, 8, vertical=True, m_bar=mat("#3a3a38", 0.5, tex="flat"),
                 m_frame=m_chrome())
        R = r + 0.13
        for s in (1, -1):
            outer = [(xc - 0.05, 0.72), (xc - 0.05, 1.0)] + arc(fa, r + 0.1, R + 0.12, 160, 25, 8) + \
                    [(xf - 0.1, 0.98), (xf - 0.06, 0.72)]
            inner = [(fa + R, 0.72)] + arc(fa, r + 0.1, R, 10, 170, 8)[1:-1] + [(fa - R, 0.72)]
            lo, hi = (0.5, b) if s > 0 else (-b, -0.5)
            prism("y", outer + inner, lo, hi, cc, "wing")
            headlamp(xf - 0.38, s * 0.72, 1.22, r=0.13)
            acyl("x", (s * 0.72, 1.22), xf - 0.62, xf - 0.36, 0.14, cc, n=10, r1=0.15)   # lamp pod
            rect_lamp(xf - 0.25, s * 0.78, 0.98, 0.05, 0.04, AMBER, 1.0)
            # running board from the wing to the back of the cab
            sbox(xb + 0.05, xc + 0.02, s, b - 0.32, b, 0.7, 0.78, mat("#1a1a1a", 0.8))
        box(xf - 0.12, -1.0, 0.58, xf + 0.02, 1.0, 0.74, mat("#1c1c1c", 0.5))         # bumper
        plate(xf + 0.02, 0.66)
    else:
        sq = style == "zil131"
        zt_w = 1.3 if style != "gaz53" else 1.26
        front_wings_integrated(xf - 0.08, xc, b, fa, r, 0.78, zt_w, cc, square=sq)
        loft([(zt_w - 0.02, xf - 0.1, xc, b - 0.25, 0.3, 0.05), (zt_w + 0.2, xf - 0.18, xc, b - 0.35, 0.35, 0.05),
              (zt_w + 0.3, xf - 0.35, xc, b - 0.55, 0.35, 0.05)], [cc, cc, cc], n=3)
        # the grille "smile": a light panel with horizontal bars, round lamps at its ends
        gx = xf - 0.07
        if style == "gaz53":
            grille_x(gx, -0.55, 0.55, 0.88, 1.2, 4, m_frame=mat("#0e0e0e", tex="flat"),
                     m_bar=mat("#b8b8b0", 0.4, tex="flat"))
            for s in (1, -1):
                box(gx, s * 0.62 - 0.22, 0.86, gx + 0.03, s * 0.62 + 0.22, 1.22, mat("#141414", tex="flat"))
                headlamp(gx + 0.02, s * 0.85, 1.05, r=0.13)
        else:
            box(gx, -b + 0.1, 0.84, gx + 0.03, b - 0.1, 1.24, mat("#0e0e0e", tex="flat"))
            box(gx + 0.01, -b + 0.15, 0.89, gx + 0.04, b - 0.15, 1.19, mat("#d4d4cc", 0.4, tex="flat"))
            grille_x(gx + 0.035, -0.6, 0.6, 0.92, 1.16, 4, m_bar=mat("#d4d4cc", 0.4, tex="flat"))
            for s in (1, -1):
                headlamp(gx + 0.03, s * (b - 0.3), 1.05, r=0.14)
                rect_lamp(xf - 0.12, s * (b - 0.12), 1.12, 0.06, 0.05, AMBER, 1.0)
        box(xf - 0.1, -b - 0.02, 0.56, xf + 0.06, b + 0.02, 0.76, mat("#1e1e1e", 0.5))   # bumper
        for s in (1, -1):
            box(xf + 0.04, s * 0.45 - 0.05, 0.6, xf + 0.14, s * 0.45 + 0.05, 0.72, mat("#a01818", 0.6))  # tow hooks
        plate(xf + 0.06, 0.66)
    cab_shell(xc, xb, b - 0.02, z0, L["zw"], L["zt"], L["zr"], slope=0.2 if style != "gaz51" else 0.12,
              rf=0.32 if style in ("zil130", "zil131") else 0.2, door=(xb + 0.15, xc - 0.12),
              wrap=style in ("zil130", "zil131"))
    for s in (1, -1):
        mirror(xc - 0.1, s, b - 0.05, L["zw"] + 0.25, arm=0.3, h=0.3)
    return Cab(xb=xb, fa=fa, r=r, b=b, front=xf)


def cabover_cab(style, xf):
    """KamAZ-5320/5511 and MAZ-500/5335 forward-control cabs."""
    cc = m_cc()
    if style == "kamaz":
        b, r, fa = 1.25, 0.53, xf - 1.2
        xc, xb, z0, zw, zt, zr = xf - 0.05, xf - 2.1, 1.05, 2.05, 2.85, 3.18
        cab_shell(xc, xb, b, z0, zw, zt, zr, slope=0.1, rf=0.14, rr=0.08, door=(xb + 0.55, xc - 0.2))
        # front panel: black grille band with horizontal slats, steps, bumper with lamps
        box(xc - 0.01, -0.95, 1.35, xc + 0.02, 0.95, 1.85, mat("#111111", tex="flat"))
        for i in range(4):
            z = 1.42 + i * 0.12
            box(xc + 0.02, -0.9, z, xc + 0.04, 0.9, z + 0.04, mat("#585858", 0.5, tex="flat"))
        box(xc - 0.05, -b, 0.62, xc + 0.12, b, 1.05, mat("#3c3c3c", 0.5))               # steel bumper
        for s in (1, -1):
            headlamp(xc + 0.11, s * (b - 0.38), 0.86, r=0.12)
            rect_lamp(xc + 0.12, s * (b - 0.12), 0.86, 0.07, 0.07, AMBER, 1.0)
            rect_lamp(xc + 0.12, s * 0.5, 0.74, 0.06, 0.05, LAMP, 1.0)
            # black front wing over the steered wheel, under the cab
            sbox(fa - r - 0.15, fa + r + 0.15, s, b - 0.4, b - 0.02, 0.98, 1.06, black())
            sbox(xb + 0.15, xb + 0.55, s, b - 0.3, b + 0.02, 0.72, 0.8, mat("#1c1c1c", tex="flat"))   # rear step
            mirror(xc - 0.15, s, b - 0.05, zt - 0.05, arm=0.42, h=0.45, w=0.22)
        plate(xc + 0.12, 0.74)
        # three amber roof lamps and a sun visor
        for y in (-0.25, 0, 0.25):
            box(xc - 0.32, y - 0.07, zr - 0.02, xc - 0.2, y + 0.07, zr + 0.08, mat(AMBER, 0.3, emit=0.8, tex="flat"))
        box(xc - 0.25, -b + 0.15, zt + 0.0, xc + 0.08, b - 0.15, zt + 0.05, mat("#1a1a1a", tex="flat"))
        # air intake behind the cab (right) and exhaust (left)
        acyl("z", (xb - 0.2, -b + 0.35), 1.2, 3.25, 0.14, mat("#2a2a2a", 0.6))
        box(xb - 0.38, -b + 0.18, 3.05, xb - 0.02, -b + 0.52, 3.35, mat("#2a2a2a", 0.6))
        acyl("z", (xb - 0.2, b - 0.3), 1.2, 2.6, 0.07, mat("#3a3a38", 0.5, 0.5))
        sbox(xb - 0.3, xb - 0.1, 1, b - 0.45, b - 0.12, 0.75, 1.25, mat("#4a4a46", 0.5, 0.4))
    else:   # maz: rounder, lower roof, tall vertical grille between the lamps
        b, r, fa = 1.25, 0.55, xf - 1.1
        xc, xb, z0, zw, zt, zr = xf - 0.05, xf - 1.95, 1.0, 1.98, 2.72, 3.0
        cab_shell(xc, xb, b, z0, zw, zt, zr, slope=0.06, rf=0.32, rr=0.1, door=(xb + 0.45, xc - 0.35))
        grille_x(xc - 0.01, -0.42, 0.42, 1.15, 1.92, 9, vertical=True, m_frame=m_chrome(),
                 m_bar=mat("#b4b4ac", 0.4, tex="flat"))
        for s in (1, -1):
            headlamp(xc - 0.02, s * 0.75, 1.42, r=0.14)
            rect_lamp(xc - 0.02, s * 0.75, 1.72, 0.08, 0.05, AMBER, 1.0)
            sbox(fa - r - 0.15, fa + r + 0.15, s, b - 0.4, b - 0.02, 0.98, 1.06, black())
            mirror(xc - 0.25, s, b - 0.05, zt - 0.05, arm=0.42, h=0.45, w=0.22)
            sbox(xb + 0.45, xb + 0.95, s, b - 0.3, b + 0.02, 0.65, 0.72, mat("#1c1c1c", tex="flat"))
        box(xc - 0.08, -b + 0.05, 0.62, xc + 0.1, b - 0.05, 0.98, mat("#262626", 0.5))
        for s in (1, -1):
            rect_lamp(xc + 0.1, s * (b - 0.3), 0.8, 0.1, 0.06, LAMP, 1.0)
        plate(xc + 0.1, 0.8)
        acyl("z", (xb - 0.15, b - 0.3), 1.0, 3.0, 0.08, mat("#3a3a38", 0.5, 0.5))      # exhaust stack
        box(xb - 0.35, -b + 0.2, 0.65, xb - 0.05, -b + 0.6, 1.0, mat("#4a4a46", 0.5, 0.4))  # fuel tank
    return Cab(xb=xb, fa=fa, r=r, b=b, front=xf)


def raf_van(xf=2.45, armoured=True):
    """RAF-2203 'Latvija' minibus as a cash van: one box, sloping nose, blanked rear windows."""
    b, r = 0.98, 0.4
    xr = xf - 4.9
    cc, dark = m_cc(), mat(RUBBER, 0.7, tex="flat")
    loft([(0.38, xf - 0.05, xr + 0.05, b - 0.03, 0.3, 0.2),
          (1.15, xf, xr, b, 0.35, 0.2),
          (1.25, xf - 0.15, xr, b, 0.35, 0.2),
          (1.3, xf - 0.25, xr, b, 0.35, 0.2),
          (2.05, xf - 0.85, xr, b - 0.03, 0.35, 0.2),
          (2.3, xf - 1.0, xr + 0.05, b - 0.1, 0.35, 0.2),
          (2.42, xf - 1.2, xr + 0.2, b - 0.3, 0.3, 0.2)], [cc, cc, cc, cc, cc, cc, cc], n=4)
    fa, ra = xf - 0.95, xr + 1.15
    # windscreen on the slope, cab side windows, small barred windows behind
    za, zb = 1.35, 1.98
    xa, xb2 = xf - 0.27, xf - 0.82
    face4([(xa + 0.02, -b + 0.3, za), (xa + 0.02, b - 0.3, za), (xb2 + 0.02, b - 0.3, zb), (xb2 + 0.02, -b + 0.3, zb)],
          m_glass())
    for s in (1, -1):
        pane(xf - 1.6, xf - 0.85, 1.35, 1.98, s, b, vent=False)
        outline(xf - 1.65, xf - 0.55, 0.45, 2.02, s, b - 0.005)
        for x0 in (-1.2, 0.0) if armoured else (-1.2, -0.3, 0.6):
            pane(x0, x0 + 0.45, 1.55, 1.95, s, b, vent=False)
            if armoured:
                for i in range(3):
                    x = x0 + 0.1 + i * 0.13
                    sbox(x - 0.02, x + 0.02, s, b + 0.02, b + 0.04, 1.55, 1.95, mat("#7a7a74", 0.4, 0.5, tex="flat"))
        arch(fa, r, s, b - 0.01); arch(ra, r, s, b - 0.01)
        sbox(-2.2, xf - 1.7, s, b, b + 0.02, 1.15, 1.22, mat(WHITE, 0.5) if not armoured else dark)
        mirror(xf - 0.75, s, b - 0.05, 1.7, arm=0.2, h=0.2, w=0.14)
    axle(fa, b + 0.02, r=r, w=0.24); axle(ra, b + 0.02, r=r, w=0.24)
    # nose: lamps in a black band, bumper
    box(xf - 0.02, -b + 0.15, 0.75, xf + 0.02, b - 0.15, 1.05, mat("#141414", tex="flat"))
    for s in (1, -1):
        headlamp(xf + 0.01, s * (b - 0.3), 0.9, r=0.11)
        rect_lamp(xf + 0.01, s * (b - 0.12), 0.9, 0.05, 0.06, AMBER, 1.0)
    box(xf - 0.08, -b, 0.4, xf + 0.1, b, 0.56, mat("#262626", 0.5))
    plate(xf + 0.1, 0.48)
    # rear: double door, lamps
    box(xr - 0.02, -0.03, 0.5, xr + 0.01, 0.03, 2.1, dark)
    tail_lamps(xr + 0.02, b, 0.85, hw=0.06, hh=0.08, inset=0.12)
    box(xr - 0.1, -b, 0.38, xr + 0.08, b, 0.52, mat("#262626", 0.5))
    if armoured:
        box(-0.5, -0.3, 2.42, 0.1, 0.3, 2.55, mat("#4a4a46", 0.6))           # roof vent / aerial base
        acyl("z", (xr + 0.5, 0.4), 2.38, 3.1, 0.015, mat("#101010", tex="flat"), n=5)


# ---------------------------------------------------------------- chassis

def chassis(c, xr, axles, zt=None, mudflaps=True, tank_side=1):
    """Frame rails from the rear end xr to the front, rear axles at x in axles (dual tyres),
    mud flaps, rear lamps on a bar, fuel tank on one side."""
    zt = zt or (c.r * 2 + 0.05)
    ch = mat(CHASSIS, 0.7)
    for s in (1, -1):
        sbox(xr, c.front - 0.25, s, 0.38, 0.52, zt - 0.28, zt, ch)
    axle(c.fa, c.b, r=c.r, w=0.32)
    for x in axles:
        axle(x, c.b, r=c.r, w=0.3, dual=True)
        box(x - 0.08, -c.b + 0.3, c.r - 0.08, x + 0.08, c.b - 0.3, c.r + 0.08, ch)
    if mudflaps:
        xm = min(axles) - c.r - 0.18
        for s in (1, -1):
            sbox(xm - 0.03, xm + 0.03, s, c.b - 0.4, c.b - 0.02, 0.18, zt + 0.05, mat("#0c0c0c", 0.9, tex="flat"))
    # rear bar with lamps and plate
    box(xr - 0.08, -c.b + 0.05, zt - 0.38, xr + 0.05, c.b - 0.05, zt - 0.22, mat("#1a1a1a", 0.6))
    tail_lamps(xr - 0.08, c.b, zt - 0.3, hw=0.1, hh=0.06, inset=0.25, amber=False)
    plate(xr - 0.08, zt - 0.3, hw=0.2, hh=0.06, face=-1)
    # fuel tank behind the cab
    xt = c.xb - 0.15
    acyl("x", (tank_side * (c.b - 0.3), zt - 0.4), xt - 0.75, xt, 0.2, mat("#3c3c3a", 0.5, 0.3), n=10)
    return zt


# ---------------------------------------------------------------- bodies

def wood_m(col="#7a5a3a"):
    return mat(col, 0.85, tex="wood")


def planks(x0, x1, s, y, z0, z1, n, m, line=None):
    """A wooden board wall on side s: solid boards plus dark seams between them."""
    sbox(x0, x1, s, y - 0.08, y, z0, z1, m)
    line = line or mat("#3a2a1a", tex="flat")
    for i in range(1, n):
        z = z0 + (z1 - z0) * i / n
        sbox(x0, x1, s, y, y + 0.01, z - 0.015, z + 0.015, line)


def bed(x0, x1, b, z0, m=None, t=0.14):
    """Load floor with its cross members."""
    box(x0, -b, z0, x1, b, z0 + t, m or mat("#5a4a38", 0.85, tex="wood"))
    for x in [x0 + 0.15 + i * (x1 - x0 - 0.3) / 4 for i in range(5)]:
        box(x - 0.06, -b + 0.05, z0 - 0.15, x + 0.06, b - 0.05, z0, mat(CHASSIS, 0.7))


def heap(x0, x1, b, z0, top, m, lumps=(), peaks=1):
    """A heap of loose cargo filling a body to z0 and piling up to top."""
    h = top - z0
    loft([(z0 - 0.1, x1, x0, b, 0.05, 0.05),
          (z0 + 0.02, x1, x0, b, 0.05, 0.05),
          (z0 + h * 0.55, x1 - (x1 - x0) * 0.1, x0 + (x1 - x0) * 0.08, b * 0.72, 0.3, 0.3),
          (top, x1 - (x1 - x0) * 0.3, x0 + (x1 - x0) * 0.28, b * 0.3, 0.2, 0.2)], [m] * 4, n=3)
    for (fx, fy, r, dz) in lumps:
        cx, cy = x0 + (x1 - x0) * fx, b * fy
        kit.cone(cx, cy, z0 + h * 0.2, z0 + h * (0.75 + dz), r, m, n=5)


def tipper(x0, x1, b, z0, h=0.9, load=None, col=None, ribs=4, canopy=True):
    """Steel dump body: floor, walls with outside ribs and a top rail, taller front wall with
    a guard over the cab, tailgate hinged at the top."""
    steel = col or mat(STEEL, 0.7, tex="metal")
    rib = mat("#5c5c56", 0.7) if col is None else mat(RUBBER, 0.6, tex="flat")
    floor = mat("#3c3c38", 0.8)
    z1 = z0 + h
    box(x0, -b - 0.05, z0 - 0.22, x1, b + 0.05, z0, mat(CHASSIS, 0.7))        # sub-frame
    box(x0, -b, z0, x1, b, z0 + 0.12, floor)
    for s in (1, -1):
        sbox(x0, x1, s, b - 0.1, b, z0, z1, steel)
        sbox(x0, x1, s, b - 0.12, b + 0.06, z1 - 0.07, z1 + 0.02, rib)               # top rail
        for i in range(ribs):
            xx = x0 + 0.35 + i * (x1 - x0 - 0.7) / max(1, ribs - 1)
            sbox(xx - 0.05, xx + 0.05, s, b, b + 0.06, z0, z1 - 0.05, rib)
        sbox(x0 + 0.15, x0 + 0.3, s, b, b + 0.08, z1 - 0.2, z1 - 0.05, mat("#2a2a28", tex="flat"))   # hinge
    box(x0, -b, z0, x0 + 0.1, b, z1, steel)                                          # tailgate
    box(x0 - 0.06, -b, z0 + 0.25, x0, b, z0 + 0.33, rib)
    box(x0 - 0.06, -b, z0 + 0.6, x0, b, z0 + 0.68, rib)
    box(x1 - 0.1, -b, z0, x1, b, z1 + 0.25, steel)                                   # front wall, taller
    if canopy:
        box(x1 - 0.1, -b + 0.15, z1 + 0.2, x1 + 0.5, b - 0.15, z1 + 0.3, mat("#4a4a46", 0.7))   # cab guard
    # the ram under the front of the body
    acyl("z", (x1 - 0.5, 0), z0 - 0.9, z0 - 0.1, 0.11, mat("#5a5a56", 0.4, 0.5), n=8)
    if load:
        load_heap(load, x0 + 0.1, x1 - 0.1, b - 0.1, z1, z1 + 0.85)


LOADS = {"coal": ("#0c0c0c", 0.35), "ore": ("#6a3a26", 0.8), "grain": ("#c8a048", 0.9),
         "gravel": ("#8a8478", 0.9), "copper": ("#4e5a48", 0.8)}


# vehicles (veh.py, rail.py) set this: loose loads get a crust of separate lumps instead of a smooth
# heap. Off by default so other areas that borrow load_heap (industry tiles) keep their look.
CHUNKY = [False]
LUMP_COLS = {"coal": (("#141414", 0.25), ("#262628", 0.3), ("#0a0a0a", 0.4), ("#3a3a3e", 0.2)),
             "ore": (("#6a3a26", 0.8), ("#8a4e30", 0.75), ("#4a2a1a", 0.85), ("#9a6040", 0.7), ("#3e3430", 0.8)),
             "gravel": (("#8a8478", 0.9), ("#a09a8c", 0.9), ("#6e6a60", 0.9)),
             "copper": (("#4e5a48", 0.8), ("#6a7a5a", 0.75), ("#3a3a34", 0.85), ("#5e8068", 0.7), ("#6a5240", 0.8))}


def _rng(seed):
    st = [seed * 2654435761 % 4294967296 or 1]

    def r():
        st[0] = (st[0] * 1103515245 + 12345) % 2147483648
        return st[0] / 2147483648.0
    return r


def heap_z(x, y, x0, x1, b, z1, top):
    """Height of load_heap's smooth heap at (x, y) (the loft in heap(), approximately)."""
    xc, hx = (x0 + x1) / 2, (x1 - x0) / 2
    d = max(abs(x - xc) / hx * 0.8, abs(y) / b)
    if d >= 1.0:
        return z1
    return z1 + (top - z1) * min(1.0, (1.0 - d) / 0.7) ** 0.8


def scatter_lumps(kind, x0, x1, b, z1, top, n=None, seed=1, size=(0.15, 0.3)):
    """Faceted lumps (jittered octahedra, flat shaded) scattered over the heap surface, a few
    colours per cargo, merged into one mesh per colour."""
    rnd = _rng(seed)
    cols = LUMP_COLS.get(kind)
    if not cols:
        return
    area = (x1 - x0) * 2 * b
    n = n or int(area * 7)
    groups = [([], []) for _ in cols]
    for i in range(n):
        x = x0 + 0.1 + (x1 - x0 - 0.2) * rnd()
        y = (b - 0.08) * (2 * rnd() - 1)
        r = size[0] + (size[1] - size[0]) * rnd() ** 2
        z = heap_z(x, y, x0, x1, b, z1, top) - r * 0.35
        vs, fs = groups[int(rnd() * len(cols)) % len(cols)]
        k = len(vs)
        a = rnd() * 6.283
        ca, sa = math.cos(a), math.sin(a)
        for (px, py, pz) in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            j = 0.65 + 0.6 * rnd()
            qx, qy = px * ca - py * sa, px * sa + py * ca
            vs.append((x + qx * r * j, y + qy * r * j, z + pz * r * j * 0.75))
        for f in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)):
            fs.append(tuple(k + v for v in f))
    for (col, rough), (vs, fs) in zip(cols, groups):
        if vs:
            ob = kit.mesh(vs, fs, mat(col, rough), "lumps")
            for p in ob.data.polygons:
                p.use_smooth = False


def load_heap(kind, x0, x1, b, z1, top):
    col, rough = LOADS[kind]
    m = mat(col, rough)
    if CHUNKY[0] and kind in LUMP_COLS:
        heap(x0, x1, b, z1, top - 0.08, m, ())
        scatter_lumps(kind, x0, x1, b, z1, top - 0.08, seed=int((x1 - x0) * 100 + b * 10))
        return
    lumps = () if kind == "grain" else ((0.25, 0.3, 0.33, 0), (0.6, -0.35, 0.3, 0.05), (0.4, -0.4, 0.26, 0),
                                         (0.75, 0.4, 0.24, 0), (0.15, -0.2, 0.22, -0.1))
    heap(x0, x1, b, z1, top, m, lumps)
    if kind == "ore":       # a few lighter, rustier lumps on top
        for (fx, fy) in ((0.3, 0.1), (0.55, 0.2), (0.45, -0.15)):
            kit.cone(x0 + (x1 - x0) * fx, b * fy, top - 0.35, top - 0.05, 0.18, mat("#8a4a2a", 0.8), n=5)


def dropside(x0, x1, b, z0, h=0.55, ext=0.0, load=None, wood="#7a5a3a", front_h=None):
    """Flat bed with hinged wooden sides (bortovoy). ext: extra grain boards on top."""
    wm = wood_m(wood)
    metal = mat("#2c2c2a", 0.6, tex="flat")
    bed(x0, x1, b, z0)
    z1 = z0 + h
    for s in (1, -1):
        planks(x0, x1, s, b, z0, z1, 3, wm)
        for xx in [x0 + 0.05 + i * (x1 - x0 - 0.1) / 3 for i in range(4)]:        # stakes and hinges
            sbox(xx - 0.04, xx + 0.04, s, b, b + 0.04, z0 - 0.05, z1, metal)
        sbox(x0, x1, s, b, b + 0.03, z1 - 0.04, z1, metal)
    box(x0 - 0.08, -b, z0, x0, b, z1, wm)                                           # tailgate
    box(x0 - 0.1, -b, z1 - 0.04, x0 - 0.08, b, z1, metal)
    box(x1, -b, z0, x1 + 0.08, b, z0 + (front_h or h + 0.25), wm)                  # headboard
    top = z1
    if ext:
        em = wood_m("#9a7a52")
        for s in (1, -1):
            planks(x0, x1, s, b, z1, z1 + ext, 2, em)
            for xx in [x0 + 0.05 + i * (x1 - x0 - 0.1) / 4 for i in range(5)]:
                sbox(xx - 0.035, xx + 0.035, s, b, b + 0.04, z1 - 0.1, z1 + ext, metal)
        box(x0 - 0.08, -b, z1, x0, b, z1 + ext, em)
        box(x1, -b, z1, x1 + 0.08, b, z1 + ext, em)
        top = z1 + ext
    if load:
        load_heap(load, x0 + 0.05, x1 - 0.05, b - 0.08, top - 0.1, top + 0.45)
    return top


def boxvan(x0, x1, b, z0, h=1.75, col=None, stripe=None, ribs=True, roof_col=None, logo=None, hatch=False):
    """Closed box body: rounded-ish top edge, ribs, rear double doors with locking bars."""
    m = col or m_cc()
    z1 = z0 + h
    bed(x0, x1, b, z0, mat("#2a2a28", 0.8), t=0.12)
    loft([(z0 + 0.1, x1, x0, b, 0.05, 0.05), (z1 - 0.06, x1, x0, b, 0.05, 0.05),
          (z1, x1 - 0.04, x0 + 0.04, b - 0.04, 0.05, 0.05)], [m, roof_col or m, roof_col or m], n=1)
    dark = mat("#161616", tex="flat")
    if stripe:
        sm = mat(stripe, 0.5)
        for s in (1, -1):
            sbox(x0 + 0.05, x1 - 0.05, s, b, b + 0.02, z0 + 0.7, z0 + 0.74, dark)
            sbox(x0 + 0.05, x1 - 0.05, s, b, b + 0.025, z0 + 0.74, z0 + 0.98, sm)
            sbox(x0 + 0.05, x1 - 0.05, s, b, b + 0.02, z0 + 0.98, z0 + 1.02, dark)
        box(x0 - 0.025, -b + 0.05, z0 + 0.74, x0, b - 0.05, z0 + 0.98, sm)
    if ribs:
        rm = mat(RUBBER, 0.6, tex="flat") if col is None else mat("#8a8c88", 0.5, 0.3, tex="flat")
        n = max(2, int((x1 - x0) / 0.9))
        for s in (1, -1):
            for i in range(n + 1):
                xx = x0 + 0.04 + i * (x1 - x0 - 0.08) / n
                if stripe:
                    sbox(xx - 0.03, xx + 0.03, s, b, b + 0.04, z0 + 0.1, z0 + 0.7, rm)
                    sbox(xx - 0.03, xx + 0.03, s, b, b + 0.04, z0 + 1.02, z1 - 0.02, rm)
                else:
                    sbox(xx - 0.03, xx + 0.03, s, b, b + 0.04, z0 + 0.1, z1 - 0.02, rm)
            sbox(x0, x1, s, b, b + 0.04, z0 + 0.06, z0 + 0.14, rm)
    # rear doors
    box(x0 - 0.02, -0.02, z0 + 0.15, x0 + 0.01, 0.02, z1 - 0.08, dark)
    for y in (-b + 0.35, -0.3, 0.3, b - 0.35):
        box(x0 - 0.05, y - 0.025, z0 + 0.2, x0, y + 0.025, z1 - 0.12, mat("#9a9a94", 0.4, 0.5, tex="flat"))
    for s in (1, -1):
        box(x0 - 0.04, s * (b - 0.08) - 0.06, z1 - 0.12, x0, s * (b - 0.08) + 0.06, z1 - 0.04,
            mat(AMBER, 0.3, emit=0.6, tex="flat"))
    if logo == "mail":       # an envelope on each side
        for s in (1, -1):
            xc = (x0 + x1) / 2
            zc = z0 + h * 0.62 if not stripe else z0 + 1.35
            sbox(xc - 0.32, xc + 0.32, s, b, b + 0.03, zc - 0.2, zc + 0.2, mat("#f0ece0", 0.6, tex="flat"))
            sbox(xc - 0.28, xc + 0.28, s, b + 0.03, b + 0.04, zc - 0.16, zc + 0.16, mat("#f0ece0", 0.6, tex="flat"))
            for k in (1, -1):        # the flap: two diagonal strokes made of small steps
                for i in range(6):
                    xx = xc + k * (0.28 - i * 0.047)
                    zz = zc + 0.16 - i * 0.03
                    sbox(xx - 0.025, xx + 0.025, s, b + 0.04, b + 0.05, zz - 0.02, zz + 0.02, mat("#203060", tex="flat"))
    if hatch:
        box(x1 - 1.0, -0.35, z1, x1 - 0.4, 0.35, z1 + 0.08, mat("#5a5a56", 0.6))
    return z1


def armour_box(x0, x1, b, z0, h=1.55):
    """Cash-in-transit body: armoured box with chamfered top, tiny barred windows, firing port."""
    cc = m_cc()
    z1 = z0 + h
    bed(x0, x1, b, z0, mat("#2a2a28", 0.8), t=0.12)
    loft([(z0 + 0.1, x1, x0, b, 0.12, 0.12), (z1 - 0.25, x1, x0, b, 0.12, 0.12),
          (z1, x1 - 0.15, x0 + 0.15, b - 0.25, 0.12, 0.12)], [cc, cc, cc], n=2)
    for s in (1, -1):
        for xc in (x0 + 0.7, x1 - 0.6):
            pane(xc - 0.2, xc + 0.2, z1 - 0.65, z1 - 0.35, s, b, vent=False)
            for i in range(3):
                x = xc - 0.12 + i * 0.12
                sbox(x - 0.02, x + 0.02, s, b + 0.02, b + 0.04, z1 - 0.65, z1 - 0.35, mat("#8a8a84", 0.4, 0.5, tex="flat"))
        acyl("y", (x0 + 1.3, z0 + 0.75), s * b, s * (b + 0.04), 0.07, mat("#0c0c0c", tex="flat"), n=8)
        # rivet lines along the plates
        for z in (z0 + 0.3, z1 - 0.3):
            sbox(x0 + 0.1, x1 - 0.1, s, b, b + 0.015, z - 0.015, z + 0.015, mat(RUBBER, tex="flat"))
    box(x0 - 0.03, -b + 0.25, z0 + 0.2, x0, b - 0.25, z1 - 0.2, mat("#141414", tex="flat"))
    box(x0 - 0.035, -b + 0.3, z0 + 0.25, x0 - 0.03, b - 0.3, z1 - 0.25, cc)
    box(x0 - 0.06, 0.35, z0 + 0.7, x0 - 0.03, 0.55, z0 + 0.8, m_chrome())
    box(x1 - 1.1, -0.3, z1, x1 - 0.6, 0.3, z1 + 0.1, mat("#4a4a46", 0.6))
    return z1


def ecyl_x(cy, cz, x0, x1, ry, rz, m, n=16):
    v = []
    for x in (x0, x1):
        for i in range(n):
            t = 2 * math.pi * (i + 0.5) / n
            v.append((x, cy + ry * math.cos(t), cz + rz * math.sin(t)))
    f = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    f += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return kit.mesh(v, f, m, "tank")


def tank(x0, x1, b, z0, rz=0.62, col=None):
    """Elliptical fuel tank on cradles: hoops, a walkway with filler domes, hose tubes along the
    side, valve box and ladder at the rear."""
    cc = col or m_cc()
    ry = b - 0.05
    cz = z0 + rz + 0.08
    ecyl_x(0, cz, x0 + 0.08, x1 - 0.08, ry, rz, cc)
    dark = mat("#262626", 0.6)
    for x in (x0, x1 - 0.08):           # dished ends
        ecyl_x(0, cz, x, x + 0.08, ry - 0.06, rz - 0.06, cc)
    for x in [x0 + 0.1 + i * (x1 - x0 - 0.2) / 3 for i in range(4)]:
        ecyl_x(0, cz, x - 0.03, x + 0.03, ry + 0.02, rz + 0.02, dark)
        box(x - 0.08, -b + 0.15, z0 - 0.15, x + 0.08, b - 0.15, cz - rz * 0.6, mat(CHASSIS, 0.7))     # cradle
    box(x0 + 0.3, -0.3, cz + rz - 0.05, x1 - 0.3, 0.3, cz + rz + 0.03, mat("#3a3a38", 0.6))         # walkway
    for x in ((x0 + x1) / 2 - 0.8, (x0 + x1) / 2 + 0.8):
        acyl("z", (x, 0), cz + rz - 0.05, cz + rz + 0.16, 0.22, mat("#6a6a64", 0.5, 0.4), n=10)
    for s in (1, -1):
        acyl("x", (s * (b - 0.05), z0 - 0.02), x0 + 0.2, x1 - 0.3, 0.08, mat("#3a3a38", 0.6), n=8)      # hose tube
        sbox(x0 + 0.3, x1 - 0.3, s, 0.32, 0.35, cz + rz + 0.18, cz + rz + 0.22, mat("#9a9a94", 0.4, 0.5, tex="flat"))
    box(x0 - 0.25, -0.5, z0 - 0.35, x0, 0.5, z0 + 0.1, mat("#3c3c3a", 0.6))                       # valve box
    for z in [z0 + 0.15 + i * 0.22 for i in range(5)]:                                            # ladder
        box(x0 - 0.06, -0.2, z, x0, 0.2, z + 0.03, mat("#9a9a94", 0.4, 0.5, tex="flat"))
    box(x0 - 0.06, -0.22, z0 + 0.1, x0, -0.18, cz + rz, mat("#9a9a94", 0.4, 0.5, tex="flat"))
    box(x0 - 0.06, 0.18, z0 + 0.1, x0, 0.22, cz + rz, mat("#9a9a94", 0.4, 0.5, tex="flat"))
    # a red danger band round the middle
    xm = (x0 + x1) / 2
    ecyl_x(0, cz, xm - 0.12, xm + 0.12, ry + 0.01, rz + 0.01, mat("#b01c18", 0.6))
    box(x0 + 0.08, -b, z0 - 0.15, x1 - 0.08, b, z0, mat(CHASSIS, 0.7))


COW = (("#6a4026", "#f0ece4"), ("#1a1a1a", "#f0ece4"), ("#7a4a2a", "#7a4a2a"), ("#e8e4dc", "#5a3a22"))


def cow(x, y, z, k, face=1):
    """A blocky cow standing along X (only its back and head show above the slats)."""
    body, patch = (mat(c, 0.9) for c in COW[k % len(COW)])
    box(x - 0.6, y - 0.22, z + 0.35, x + 0.45, y + 0.22, z + 0.95, body)
    box(x - 0.2, y - 0.23, z + 0.6, x + 0.15, y + 0.23, z + 0.92, patch)
    hx = x + 0.45 if face > 0 else x - 0.6
    box(hx - 0.05 if face > 0 else hx - 0.3, y - 0.12, z + 0.7, hx + 0.3 if face > 0 else hx + 0.05, y + 0.12, z + 1.05, body)
    for yy in (y - 0.14, y + 0.14):
        box(hx + (0.05 if face > 0 else -0.1) - 0.02, yy - 0.03, z + 1.03, hx + (0.07 if face > 0 else -0.08), yy + 0.03, z + 1.1,
            mat("#d8d0c0", tex="flat"))


def livestock(x0, x1, b, z0, h=1.45, col=None, roof=True):
    """Slatted cattle body: frame posts, horizontal slats with gaps, cattle inside, a canvas
    roof over the front half."""
    wm = wood_m(col or "#8a6a44")
    frame = m_cc()
    bed(x0, x1, b, z0, mat("#4a3a2a", 0.85, tex="wood"))
    z1 = z0 + h
    box(x0 + 0.1, -b + 0.1, z0 + 0.13, x1 - 0.1, b - 0.1, z0 + 0.16, mat("#6a5a3a", 0.9))    # straw
    n = max(3, int((x1 - x0) / 0.8))
    for s in (1, -1):
        for i in range(n + 1):
            xx = x0 + 0.05 + i * (x1 - x0 - 0.1) / n
            sbox(xx - 0.05, xx + 0.05, s, b - 0.08, b + 0.03, z0, z1, frame)
        for j in range(5):
            zz = z0 + 0.15 + j * (h - 0.2) / 4.5
            sbox(x0, x1, s, b - 0.06, b, zz, zz + 0.13, wm)
        sbox(x0, x1, s, b - 0.08, b + 0.03, z1 - 0.06, z1, frame)
    for x in (x0, x1 - 0.08):
        box(x, -b, z0, x + 0.08, b, z1, frame)
        for j in range(5):
            zz = z0 + 0.15 + j * (h - 0.2) / 4.5
            box(x - 0.01, -b, zz, x + 0.09, b, zz + 0.13, wm)
    k = 0
    xs = x0 + 0.8
    while xs < x1 - 0.6:
        for yy in (-b * 0.45, b * 0.45):
            cow(xs, yy, z0, k, 1 if k % 3 else -1)
            k += 1
        xs += 1.25
    for i in range(n + 1):                  # roof hoops
        xx = x0 + 0.05 + i * (x1 - x0 - 0.1) / n
        box(xx - 0.04, -b, z1, xx + 0.04, b, z1 + 0.05, frame)


def logs(x0, x1, b, z0, loaded=True, bunks=3, overhang=0.9):
    """Timber body: cross bunks with stakes; logs along the length, ends showing at the back."""
    metal = mat("#3a3a38", 0.6)
    box(x0, -0.55, z0 - 0.05, x1, 0.55, z0 + 0.05, mat(CHASSIS, 0.7))
    xs = [x0 + 0.3 + i * (x1 - x0 - 0.6) / (bunks - 1) for i in range(bunks)]
    for x in xs:
        box(x - 0.1, -b, z0, x + 0.1, b, z0 + 0.18, metal)
        for s in (1, -1):
            sbox(x - 0.06, x + 0.06, s, b - 0.12, b, z0, z0 + 1.35, metal)
    box(x1, -b + 0.05, z0, x1 + 0.12, b - 0.05, z0 + 1.6, mat("#2a2a28", 0.6))        # headboard
    for i in range(4):
        box(x1 + 0.12, -b + 0.1 + i * (2 * b - 0.2) / 3 - 0.03, z0 + 0.1, x1 + 0.15,
            -b + 0.1 + i * (2 * b - 0.2) / 3 + 0.03, z0 + 1.55, mat("#4a4a48", 0.6))
    if not loaded:
        return
    bark = ("#5a4030", "#6a4a32", "#4e3a2c", "#665040", "#73563a")
    endc = ("#c8a070", "#d4b080", "#bc9466")
    rows = [(5, 0.2), (4, 0.2), (4, 0.19), (3, 0.19)]
    z = z0 + 0.18
    k = 0
    for cnt, r in rows:
        width = cnt * 2 * r
        for j in range(cnt):
            y = -width / 2 + r + j * 2 * r
            xa = x0 - overhang * (0.6 + 0.4 * ((k * 37) % 7) / 6)
            xb = x1 - 0.1 - 0.25 * ((k * 13) % 3)
            acyl("x", (y, z + r), xa, xb, r * 0.97, mat(bark[k % len(bark)], 0.9), n=8)
            acyl("x", (y, z + r), xa - 0.02, xa, r * 0.85, mat(endc[k % len(endc)], 0.9, tex="flat"), n=8)
            k += 1
        z += 2 * r * 0.88
    for x in xs:            # chains over the load
        box(x - 0.02, -b + 0.05, z - 0.02, x + 0.02, b - 0.05, z + 0.03, mat("#1a1a1a", tex="flat"))


def steel_flat(x0, x1, b, z0, loaded=True, coils=1):
    """Low steel sides, headboard; load: banded I-beams and plate, plus coils at the front."""
    st = mat("#5a5e60", 0.6, 0.4)
    bed(x0, x1, b, z0, mat("#4a4a46", 0.8))
    for s in (1, -1):
        sbox(x0, x1, s, b - 0.06, b, z0, z0 + 0.35, st)
        for xx in [x0 + 0.05 + i * (x1 - x0 - 0.1) / 4 for i in range(5)]:
            sbox(xx - 0.04, xx + 0.04, s, b, b + 0.04, z0, z0 + 0.38, mat("#2a2a28", tex="flat"))
    box(x0 - 0.06, -b, z0, x0, b, z0 + 0.35, st)
    box(x1, -b, z0, x1 + 0.1, b, z0 + 1.2, st)                       # headboard
    for i in range(4):
        y = -b + 0.15 + i * (2 * b - 0.3) / 3
        box(x1 + 0.1, y - 0.04, z0 + 0.1, x1 + 0.13, y + 0.04, z0 + 1.15, mat("#2a2a28", tex="flat"))
    if not loaded:
        return
    beam = mat("#6e7276", 0.5, 0.6, tex="metal")
    rust = mat("#7a5a48", 0.7, 0.3, tex="metal")
    xe = x1 - (1.4 if coils else 0.2)
    z = z0 + 0.14
    for row in range(2):            # I-beams: flanges and web
        for j in range(4):
            y = -0.75 + j * 0.5
            box(x0 - 0.3, y - 0.2, z, xe, y + 0.2, z + 0.05, beam)
            box(x0 - 0.3, y - 0.035, z + 0.05, xe, y + 0.035, z + 0.3, beam)
            box(x0 - 0.3, y - 0.2, z + 0.3, xe, y + 0.2, z + 0.35, beam)
        z += 0.37
    for j in range(2):                                                # two bundles of bar on top
        y = -0.45 + j * 0.9
        for k in range(3):
            acyl("x", (y - 0.2 + k * 0.2, z + 0.1), x0 - 0.2, xe - 0.3, 0.09, rust if k == 1 else beam, n=8)
    for x in (x0 + 0.4, (x0 + xe) / 2, xe - 0.3):                     # straps
        box(x - 0.03, -1.0, z0 + 0.14, x + 0.03, 1.0, z + 0.21, mat("#1a1a1a", tex="flat"))
    for c in range(coils):
        cx = x1 - 0.7
        acyl("y", (cx, z0 + 0.14 + 0.62), -0.75, 0.75, 0.62, mat("#8a8e92", 0.35, 0.7, tex="metal"), n=16)
        acyl("y", (cx, z0 + 0.14 + 0.62), -0.76, 0.76, 0.25, mat("#2a2a2a", tex="flat"), n=12)
        box(cx - 0.6, -0.6, z0 + 0.14, cx + 0.6, 0.6, z0 + 0.25, mat("#5a4a38", tex="wood"))      # cradle


def tarp(x0, x1, b, z0, h=1.55, col="#6a6e52"):
    """Dropside body under a canvas tilt on hoops (the KamAZ look)."""
    dropside(x0, x1, b, z0, h=0.5, front_h=0.5)
    cv = mat(col, 0.95, tex="plaster")
    z1 = z0 + h
    loft([(z0 + 0.48, x1 + 0.05, x0 - 0.05, b + 0.03, 0.03, 0.03), (z1 - 0.12, x1 + 0.05, x0 - 0.05, b + 0.03, 0.03, 0.03),
          (z1, x1, x0, b - 0.12, 0.03, 0.03)], [cv, cv, cv], n=1)
    tie = mat("#3a3c30", tex="flat")
    for s in (1, -1):
        n = int((x1 - x0) / 0.6)
        for i in range(n + 1):           # tie-down loops along the lower edge
            xx = x0 + 0.1 + i * (x1 - x0 - 0.2) / n
            sbox(xx - 0.02, xx + 0.02, s, b + 0.03, b + 0.045, z0 + 0.4, z0 + 0.62, tie)
        for i in range(1, 4):            # hoops showing through the canvas
            xx = x0 + i * (x1 - x0) / 4
            sbox(xx - 0.04, xx + 0.04, s, b + 0.03, b + 0.04, z0 + 0.6, z1 - 0.12, mat("#5a5e44", 0.95))
    box(x0 - 0.07, -b + 0.1, z0 + 0.5, x0 - 0.05, b - 0.1, z1 - 0.15, mat("#5a5e44", 0.95))


# ---------------------------------------------------------------- lettering

def side_text(s_, xc, zc, b, size, m, width=None, depth=0.03):
    """The same lettering on both sides of a body centred on x = 0 (readable on both: the -Y copy is
    the +Y one turned round the Z axis)."""
    import bpy
    from mathutils import Matrix
    w = width or len(s_) * size * 0.62
    o1 = kit.text(s_, xc + w / 2, b, zc, size, m, face="y", depth=depth, width=w)
    o2 = kit.text(s_, -xc + w / 2, b, zc, size, m, face="y", depth=depth, width=w)
    o2.matrix_world = Matrix.Rotation(math.pi, 4, "Z") @ o2.matrix_world
    return o1, o2


# ---------------------------------------------------------------- the lorries

def _bonnet(style, body, load, L=None):
    """A bonneted lorry: style = cab, body = body kind."""
    if style == "gaz51":
        xf, xr, ra = 2.95, -2.95, [-1.35]
    elif style == "gaz53":
        xf, xr, ra = 3.2, -3.2, [-1.5]
    elif style == "zil131":
        xf, xr, ra = 3.5, -3.5, [-1.05, -2.45]
    else:
        xf, xr, ra = 3.75, -3.6, [-2.2]
    c = bonnet_cab(style, xf)
    zt = chassis(c, xr, ra, zt=c.r * 2 + 0.02)
    return c, xr, zt + 0.08


def _cabover(style, body, load):
    if style == "kamaz":
        xf, xr, ra = 3.7, -3.7, [-1.05, -2.4]
    else:
        xf, xr, ra = 3.55, -3.55, [-1.75]
    c = cabover_cab(style, xf)
    zt = chassis(c, xr, ra, zt=c.r * 2 + 0.12)
    return c, xr, zt + 0.08


def lorry(cab, body, load=False):
    if cab in ("kamaz", "maz"):
        c, xr, z0 = _cabover(cab, body, load)
    else:
        c, xr, z0 = _bonnet(cab, body, load)
    x0, x1, b = xr, c.xb - 0.12, c.b + 0.02
    big = cab in ("kamaz", "maz", "zil131")
    if body == "tipper":
        tipper(x0, x1, b, z0, h=0.9 if not big else 0.95, load=load or None,
               col=m_cc() if cab == "kamaz" else None, ribs=4 if (x1 - x0) > 3 else 3)
    elif body == "grain":
        dropside(x0, x1, b, z0, h=0.55, ext=0.45 if not big else 0.6, load="grain" if load else None)
    elif body == "dropside":
        dropside(x0, x1, b, z0, h=0.55)
    elif body == "box":
        boxvan(x0, x1, b, z0, h=1.75 if not big else 1.95, col=mat("#b4b6b0", 0.5, 0.3, tex="metal"))
    elif body == "mail":
        boxvan(x0, x1, b, z0, h=1.6 if not big else 1.9, stripe="#e8e4d8", ribs=True, logo="mail",
               roof_col=mat("#cfcfc8", 0.6))
    elif body == "armour":
        armour_box(x0, x1, b, z0, h=1.5)
    elif body == "tank":
        tank(x0, x1, b, z0, rz=0.62 if not big else 0.72)
    elif body == "livestock":
        livestock(x0, x1, b, z0, h=1.4 if not big else 1.6)
    elif body == "logs":
        logs(x0 + 0.5, x1, b, z0, loaded=bool(load), overhang=1.0)
    elif body == "steel":
        steel_flat(x0, x1, b, z0, loaded=bool(load), coils=1 if (x1 - x0) > 3.4 else 0)
    elif body == "tarp":
        tarp(x0, x1, b, z0, h=1.75 if not big else 2.0)
    else:
        raise ValueError(body)


def build(kind, load=False, cab=None, body=None):
    """kind: 'zil130' (the coal tipper) or 'lorry' with cab= and body=, or 'raf' (cash van)."""
    if kind == "zil130":
        lorry("zil130", "tipper", "coal" if load else False)
    elif kind == "raf":
        raf_van()
    elif kind == "lorry":
        lorry(cab, body, load)
    else:
        raise ValueError(kind)
