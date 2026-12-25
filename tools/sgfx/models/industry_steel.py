"""Steel mill (integrated metallurgical kombinat), redone as one works.

OpenTTD builds the steel mill from two units (table/build_industry.h):
- the blast furnace unit, 2 x 1 along x (gfx 56 at x = 0, gfx 57 at x = 1), placed three or four times
  side by side along y: here one blast furnace with its cast house, furnace tower, skip incline and
  dust catcher on the first tile, its three Cowper stoves, the stove chimney and the turbo-blower house
  on the second, joined by the hot-blast main. Placed in a row, the units read as a blast-furnace line;
- the steel shop, 2 x 2 (gfx 52-55): the oxygen-converter shop over (0, 0)-(0, 1) with its gas cleaning
  stack, the rolling mill over (1, 0), the slab and coil yard on (1, 1) (ground sprite only).
A hot-metal track runs along y through every furnace tile and the converter shop (local x = TRK_X),
so the torpedo cars' line joins from unit to unit and into the converter shop.
Everything stays inside its tiles; multi-tile parts are cut at the tile edges by build(part=...).
"""
import math
from kit import box, cyl, cone, gable, mat, rod, limb, ball, mesh, glow
from models.industry import (kind, gkind, beam, lattice, ribbon_windows, windows_on, gate, flat_roof, stack,
                             sign, _speckle, _rand, TILE, CONC, CONC_D, BRICK, RUST, RUST_D, STEEL, STEEL_D,
                             SHIFER, RED, WHITE, CC)
from models.industry_heavy import SOOT
from models import industry_detail as D

TRK_X = 13.3                   # hot-metal track along y (rail centre), in every furnace and shop-column-0 tile
GAUGE = 1.524
SHELL = "#86644f"              # furnace shell: sooty, rusty steel plates
STOVE = "#a29c90"


def m_shell():
    return mat(SHELL, rough=0.6, metal=0.45, tex="metal")


def m_rust():
    return mat(RUST, rough=0.65, metal=0.35, tex="metal")


def m_frame():
    return mat("#5e564e", rough=0.6, metal=0.4, tex="metal")


def track_y(x, z=0.002, y0=-1.0, y1=TILE + 1.0, sleepers=True):
    """A standard broad-gauge track along y at rail centre x (ground level)."""
    a, b = x - GAUGE / 2, x + GAUGE / 2
    if sleepers:
        box(a - 0.9, y0, z, b + 0.9, y1, z + 0.03, mat("#6c665c", tex="roof"))           # ballast bed
        n = int((y1 - y0) / 0.8)
        for k in range(n):
            yy = y0 + k * 0.8 + 0.2
            box(a - 0.6, yy, z + 0.03, b + 0.6, yy + 0.26, z + 0.12, mat("#4c3c2c", tex="wood"))
    for xx in (a, b):
        box(xx - 0.05, y0, z + 0.12, xx + 0.05, y1, z + 0.26, mat("#8c8c88", metal=0.7, tex="flat"))


def torpedo(x, y, n_len=7.0):
    """Torpedo (mixer) ladle car on the track along y: a long refractory-lined vessel on two bogies."""
    dk = mat("#2c2a28", rough=0.7, metal=0.4)
    for by in (y - n_len / 2 + 0.9, y + n_len / 2 - 0.9):
        box(x - 1.0, by - 0.9, 0.26, x + 1.0, by + 0.9, 0.95, dk)
        for s in (-1, 1):
            limb((x + s * 0.62, by - 0.5, 0.5), (x + s * 0.62, by - 0.5, 0.5001), 0.42, 0.42, dk, n=10)
    box(x - 1.15, y - n_len / 2 + 0.2, 0.95, x + 1.15, y + n_len / 2 - 0.2, 1.25, dk)
    vm = mat("#4c3e36", rough=0.55, metal=0.5, tex="metal")
    limb((x, y - n_len / 2 + 1.0, 2.2), (x, y + n_len / 2 - 1.0, 2.2), 1.25, 1.25, vm, n=16)
    limb((x, y - n_len / 2 + 1.0, 2.2), (x, y - n_len / 2 + 0.1, 2.2), 1.25, 0.6, vm, n=16)
    limb((x, y + n_len / 2 - 1.0, 2.2), (x, y + n_len / 2 - 0.1, 2.2), 1.25, 0.6, vm, n=16)
    for yy in (y - 1.6, y + 1.6):
        limb((x, yy, 2.2), (x, yy + 0.18, 2.2), 1.32, 1.32, mat("#3a302a", metal=0.5), n=16)
    box(x - 0.55, y - 0.6, 3.35, x + 0.55, y + 0.6, 3.5, mat("#ff7428", emit=3.0, tex="flat"))   # hot mouth
    box(x - 0.7, y - 0.75, 3.2, x + 0.7, y + 0.75, 3.36, mat("#2a2420", metal=0.4))


# ---------------------------------------------------------------- halls (owner, 1.2: no one-coloured blocks)

CLAD = ("#837f76", "#7a766d", "#8c877c", "#746e65", "#807668")       # weathered grey profiled sheet
CLAD_LOW = ("#75665a", "#6c5c50", "#7c6c5e", "#70584a")               # lower courses: rust and ore dust
CLAD_PALE = ("#b3aa96", "#a9a18f", "#bbb3a0", "#a39b8a", "#b0a48c")   # converter tower: faded cream-grey sheet
CLAD_OXIDE = ("#8e5c48", "#855542", "#97654f", "#7c5444", "#8a6450")  # charging bay: old oxide-red primer
CLAD_ODD = ("#84503e", "#5e6c74", "#9a958a")                          # single replaced sheets
ROOFS = ("#6a6862", "#78756d", "#5e5d58", "#827e74", "#74675a")
BRICKS = "#8a5442"


def railing_box(x0, y0, x1, y1, z, sides="XY"):
    """Yellow handrails round a platform (only the visible sides by default)."""
    if "X" in sides:
        D.railing((x1, y0), (x1, y1), z)
    if "Y" in sides:
        D.railing((x0, y1), (x1, y1), z)


def cladding(x0, y0, x1, y1, z0, z1, seed, course=3.2, sheet=2.1, pal_top=CLAD, low=0.28):
    """Profiled steel sheeting on the two visible faces: courses of single sheets that weathered
    differently, dirtier towards the ground, girt lines between the courses."""
    rnd = _rand(seed)
    n = max(1, int((z1 - z0) / course + 0.5))
    hz = (z1 - z0) / n
    seam = mat("#4c4842", tex="flat")
    box(x0, y0, z0, x1 - 0.02, y1 - 0.02, z1, mat(CLAD[0], rough=0.85, tex="metal"))
    for face, (a, b) in (("x", (y0, y1)), ("y", (x0, x1))):
        m = max(1, int((b - a) / sheet + 0.5))
        w = (b - a) / m
        for i in range(n):
            pal = CLAD_LOW if i < n * low else pal_top
            for k in range(m):
                c = CLAD_ODD[int(rnd() * 3)] if rnd() < 0.05 else pal[int(rnd() * len(pal))]
                sm = mat(c, rough=0.85, tex="metal")
                u, za = a + k * w, z0 + i * hz
                if face == "x":
                    box(x1 - 0.02, u, za, x1 + 0.03, u + w, za + hz, sm)
                    for r in (0.33, 0.67):                                            # the profile's ribs
                        box(x1 + 0.03, u + w * r - 0.05, za, x1 + 0.08, u + w * r + 0.05, za + hz, sm)
                else:
                    box(u, y1 - 0.02, za, u + w, y1 + 0.03, za + hz, sm)
                    for r in (0.33, 0.67):
                        box(u + w * r - 0.05, y1 + 0.03, za, u + w * r + 0.05, y1 + 0.08, za + hz, sm)
        for i in range(1, n):
            za = z0 + i * hz
            if face == "x":
                box(x1 + 0.03, a, za - 0.05, x1 + 0.1, b, za + 0.05, seam)
            else:
                box(a, y1 + 0.03, za - 0.05, b, y1 + 0.1, za + 0.05, seam)


def frame_columns(x0, y0, x1, y1, z0, z1, pitch=4.2, m=None, d=0.35):
    """The hall's steel columns (or brick pilasters) standing proud of the visible walls."""
    m = m or mat("#565049", rough=0.6, metal=0.4, tex="metal")
    for face, (a, b) in (("x", (y0, y1)), ("y", (x0, x1))):
        n = max(1, int((b - a) / pitch + 0.5))
        for i in range(n + 1):
            u = min(max(a + (b - a) * i / n, a + 0.25), b - 0.25)
            if face == "x":
                box(x1, u - 0.25, z0, x1 + d, u + 0.25, z1, m)
            else:
                box(u - 0.25, y1, z0, u + 0.25, y1 + d, z1, m)


def rust_streaks(face, x1, y1, a, b, z, seed, n=6, length=2.4):
    """Rust and soot running down the wall below a glazing band."""
    rnd = _rand(seed)
    for i in range(n):
        u = a + (b - a) * (i + 0.2 + 0.6 * rnd()) / n
        h = length * (0.4 + 0.6 * rnd())
        w = 0.12 + 0.16 * rnd()
        c = mat(("#6a4636", "#5c4c40", "#4e463e")[int(rnd() * 3)], tex="flat")
        if face == "x":
            box(x1 + 0.08, u, z - h, x1 + 0.095, u + w, z, c)
        else:
            box(u, y1 + 0.08, z - h, u + w, y1 + 0.095, z, c)


def sheet_roof(x0, y0, x1, y1, z, seed, strip=2.2, edge="#7c776c"):
    """A flat hall roof of felt and sheet strips of different age, with seams, soot, an eaves gutter and
    a handrail along the visible edges."""
    rnd = _rand(seed)
    along_y = (y1 - y0) >= (x1 - x0)
    a, b = (y0, y1) if along_y else (x0, x1)
    box(x0, y0, z, x1, y1, z + 0.2, mat(ROOFS[0], tex="roof"))
    n = max(1, int((b - a) / strip + 0.5))
    w = (b - a) / n
    mid = ((x0 + x1) if along_y else (y0 + y1)) / 2
    for k in range(n):
        for (c0, c1) in (((x0, mid), (mid, x1)) if along_y else ((y0, mid), (mid, y1))):
            rm = mat(ROOFS[int(rnd() * len(ROOFS))], tex="roof")
            if along_y:
                box(c0, a + k * w, z + 0.2, c1, a + (k + 1) * w - 0.08, z + 0.26, rm)
            else:
                box(a + k * w, c0, z + 0.2, a + (k + 1) * w - 0.08, c1, z + 0.26, rm)
    em = mat(edge, rough=0.6, metal=0.3, tex="metal")
    box(x1 - 0.05, y0, z - 0.25, x1 + 0.3, y1 + 0.3, z + 0.4, em)
    box(x0, y1 - 0.05, z - 0.25, x1 + 0.3, y1 + 0.3, z + 0.4, em)
    railing_box(x0 + 0.2, y0 + 0.2, x1 - 0.1, y1 - 0.1, z + 0.4)


def monitor(x0, y0, x1, y1, z, h=2.4, seed=1):
    """The roof's aeration lantern along its longer side: glass between steel ribs, opened flaps, a ribbed
    sheet roof with a soot-black slot where the fumes leave."""
    rnd = _rand(seed)
    along_y = (y1 - y0) >= (x1 - x0)
    g, op = mat("#4e5864", rough=0.12, metal=0.35, tex="flat"), mat("#22211f", tex="flat")
    fr, rf = mat("#6a665e", rough=0.6, metal=0.4, tex="metal"), mat("#77736a", rough=0.7, tex="metal")
    box(x0, y0, z, x1, y1, z + 0.5, mat("#6c675e", tex="panel"))
    box(x0 + 0.05, y0 + 0.05, z + 0.5, x1 - 0.05, y1 - 0.05, z + h, op)
    a, b = (y0, y1) if along_y else (x0, x1)
    n = max(2, int((b - a) / 1.5 + 0.5))
    w = (b - a) / n
    for k in range(n):
        u = a + k * w
        opened = rnd() < 0.3
        if along_y:
            if not opened:
                box(x1 - 0.05, u, z + 0.6, x1, u + w, z + h - 0.1, g)
            box(x1 - 0.05, u - 0.09, z + 0.5, x1 + 0.12, u + 0.09, z + h, fr)
        else:
            if not opened:
                box(u, y1 - 0.05, z + 0.6, u + w, y1, z + h - 0.1, g)
            box(u - 0.09, y1 - 0.05, z + 0.5, u + 0.09, y1 + 0.12, z + h, fr)
    if along_y:
        box(x0, y1 - 0.05, z + 0.5, x1, y1, z + h, rf)
        D.louvre("y", y1, x0 + 0.5, x1 - 0.5, z + 0.8, z + h - 0.4, pitch=0.3)
    else:
        box(x1 - 0.05, y0, z + 0.5, x1, y1, z + h, rf)
        D.louvre("x", x1, y0 + 0.5, y1 - 0.5, z + 0.8, z + h - 0.4, pitch=0.3)
    # split ridge: two roof leaves with the dark fume slot between them, ribs across
    if along_y:
        xm = (x0 + x1) / 2
        box(x0 - 0.35, y0 - 0.2, z + h, xm - 0.3, y1 + 0.2, z + h + 0.22, rf); box(xm + 0.3, y0 - 0.2, z + h, x1 + 0.35, y1 + 0.2, z + h + 0.22, rf)
        for k in range(n + 1):
            box(x0 - 0.35, a + k * w - 0.08, z + h + 0.22, x1 + 0.35, a + k * w + 0.08, z + h + 0.36, fr)
    else:
        ym = (y0 + y1) / 2
        box(x0 - 0.2, y0 - 0.35, z + h, x1 + 0.2, ym - 0.3, z + h + 0.22, rf); box(x0 - 0.2, ym + 0.3, z + h, x1 + 0.2, y1 + 0.35, z + h + 0.22, rf)
        for k in range(n + 1):
            box(a + k * w - 0.08, y0 - 0.35, z + h + 0.22, a + k * w + 0.08, y1 + 0.35, z + h + 0.36, fr)


def clad_hall(x0, y0, x1, y1, h, seed, glass, plinth=2.6, streaks=True, pal=CLAD, low=0.28):
    """A steel-shop hall: brick plinth, sheeting, steel columns, glazing bands (z, height) in tiers."""
    box(x0, y0, 0, x1, y1, plinth, mat("#7c4c3c", tex="brick"))
    box(x0, y0, plinth, x1 + 0.12, y1 + 0.12, plinth + 0.2, mat("#8a867c", tex="panel"))
    cladding(x0, y0, x1, y1, plinth + 0.2, h, seed, pal_top=pal, low=low)
    for i, (z, gh) in enumerate(glass):
        ribbon_windows("x", x0, y0, x1 + 0.08, y1, z, gh, u0=y0 + 0.9, u1=y1 - 0.9)
        ribbon_windows("y", x0, y0, x1, y1 + 0.08, z, gh, u0=x0 + 0.9, u1=x1 - 0.9)
        if streaks:
            rust_streaks("x", x1, y1, y0 + 1, y1 - 1, z, seed + i, n=int((y1 - y0) / 2.4))
            rust_streaks("y", x1, y1, x0 + 1, x1 - 1, z, seed + i + 9, n=max(2, int((x1 - x0) / 2.4)))
    frame_columns(x0, y0, x1, y1, plinth, h - 0.2)


def ring_platform(x, y, z, r, w=0.9, n=16, m=None):
    """A round service platform with a handrail (stoves, chimneys, scrubbers)."""
    cyl(x, y, z - 0.15, z, r + w, m or mat("#5c5850", rough=0.6, metal=0.4, tex="metal"), n=n)
    rm = D.m_rail()
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        p0 = (x + (r + w) * math.cos(a0), y + (r + w) * math.sin(a0))
        p1 = (x + (r + w) * math.cos(a1), y + (r + w) * math.sin(a1))
        rod(p0[0], p0[1], z + 1.05, p1[0], p1[1], z + 1.05, 0.05, rm)
        rod(p0[0], p0[1], z, p0[0], p0[1], z + 1.05, 0.04, rm)


def works_stack(x, y, h, r0, r1, z0=0.0, m=None, bands=True):
    """A chimney with lining bands, two service platforms and a ladder on the visible side."""
    stack(x, y, h, r0, r1, z0=z0, m=m, bands=bands)
    dk = mat("#6a645a", rough=0.7, metal=0.3, tex="metal")
    for k in range(1, 9):
        f = k / 10.0
        r = r0 + (r1 - r0) * f
        cyl(x, y, z0 + h * f, z0 + h * f + 0.22, r + 0.07, dk, n=16)
    for f in (0.52, 0.8):
        ring_platform(x, y, z0 + h * f, r0 + (r1 - r0) * f, w=0.7, n=12)
    limb((x + r0 * 0.72 + 0.15, y + r0 * 0.72 + 0.15, z0 + 1), (x + r1 * 0.72 + 0.15, y + r1 * 0.72 + 0.15, z0 + h - 1), 0.14, 0.14, D.m_dark(), n=5, smooth=False)


# ---------------------------------------------------------------- blast furnace unit (2 x 1)

def casting_floor():
    """The tapping side of the cast house (+X), raised over the hot-metal track as in a real works: the tap hole jet in the
    dark doorway, the runner along the edge, iron flowing to the ladle on the left and slag to the pot on the right."""
    z, sand = 2.3, mat("#5a5048", tex="panel")
    box(11.2, 3.2, 0, 12.7, 12.0, z, mat("#6e675d", tex="panel"))
    box(11.2, 3.2, z, 12.7, 12.0, z + 0.06, sand)
    box(11.2, 5.4, z, 11.27, 9.8, 5.9, mat("#17110e", tex="flat"))                        # the doorway
    box(11.2, 5.2, 5.9, 11.4, 10.0, 6.2, mat("#4a443c", metal=0.4, tex="metal"))

    def hot(ob, bright, **k):
        return glow(ob, "fire", bright, **k)
    iron, slag, deep = mat("#ffb040", emit=1.6, tex="flat"), mat("#ff8428", emit=1.3, tex="flat"), mat("#a03c14", emit=0.7, tex="flat")
    hot(box(11.27, 6.2, z + 0.06, 11.29, 9.0, z + 1.3, deep), 0.5, axis=(0, 0.3, 1), wave=3.0, noise=0.2)   # glow on its floor and walls
    hot(limb((11.3, 7.6, z + 1.7), (11.75, 7.6, z + 0.2), 0.3, 0.42, iron, n=8), 1.6, axis=(0, 0, -1), wave=2.6)
    for y0, y1, m, b, s in ((4.3, 7.6, iron, 1.35, -1), (7.6, 10.9, slag, 1.0, 1)):         # the light runs away from the tap hole
        hot(box(11.7, y0, z + 0.06, 12.35, y1, z + 0.16, m), b, axis=(0, s, 0), wave=4.4, noise=0.1)
        for x in (11.58, 12.35):
            box(x, y0, z, x + 0.12, y1, z + 0.28, sand)
    for y, m, b, r, s in ((4.6, iron, 1.4, 1.12, -1), (10.6, slag, 0.95, 1.0, 1)):
        hot(limb((12.3, y, z + 0.1), (TRK_X - 0.35, y, 1.75), 0.2, 0.16, m, n=6), b, axis=(0.6, 0, -1), wave=2.6)     # spout
        dk = mat("#332c28", rough=0.7, metal=0.4, tex="metal")
        box(TRK_X - 1.0, y - 1.5, 0.3, TRK_X + 1.0, y + 1.5, 0.75, dk)                    # the ladle car
        for by in (y - 1.0, y + 1.0):
            box(TRK_X - 0.85, by - 0.4, 0.05, TRK_X + 0.85, by + 0.4, 0.45, mat("#22201e", tex="flat"))
        cyl(TRK_X, y, 0.75, 1.9, r * 0.8, mat("#54443a", rough=0.6, metal=0.4, tex="metal"), n=18, r1=r + 0.12)
        cyl(TRK_X, y, 1.88, 1.96, r + 0.16, dk, n=18)
        hot(cyl(TRK_X, y, 1.96, 1.99, r - 0.08, m, n=18), b - 0.1, axis=(0.5, s, 0), wave=5.0, noise=0.3, grain=0.9)


@kind
def bf_unit():
    """Blast furnace (tile 0, x 0..16) and its stoves (tile 1, x 16..32). Built with part=(0|1, 0)."""
    sh, rm, fr = m_shell(), m_rust(), m_frame()
    fx, fy = 6.0, 7.6
    # ---- cast house: low corrugated hall round the furnace base, open to the track at +X
    clad_hall(1.0, 1.4, 11.2, 14.6, 8.0, 31, ((4.4, 2.2),), pal=CLAD_OXIDE, low=0.0)
    sheet_roof(1.0, 1.4, 11.2, 14.6, 8.0, 32)
    for (vx, vy) in ((9.8, 3.0), (9.8, 13.2)):
        D.mushroom_vent(vx, vy, 8.3, r=0.6)
    # tapping floor canopy over the track, on steel columns; the runners' glow under it
    box(11.2, 3.0, 6.6, 15.4, 12.2, 6.9, mat(SOOT, tex="roof"))
    for yy in (3.3, 7.6, 11.9):
        box(15.0, yy - 0.15, 0, 15.3, yy + 0.15, 6.6, fr)
    casting_floor()
    # ---- the furnace: bosh, shaft and throat, a rusty shell with cooling-plate rings
    cyl(fx, fy, 8.0, 13.0, 4.0, sh, n=24, r1=4.3)
    cyl(fx, fy, 13.0, 29.0, 4.3, sh, n=24, r1=3.2)
    cyl(fx, fy, 29.0, 31.5, 3.2, rm, n=24, r1=2.4)
    for z in (10.0, 14.0, 18.0, 22.0, 26.0):
        r = 4.3 - (z - 13.0) / 16.0 * 1.1 if z > 13 else 4.0 + (z - 8.0) / 5.0 * 0.3
        cyl(fx, fy, z, z + 0.3, r + 0.08, mat("#3c3430", metal=0.5), n=24)
    # tuyere stocks: the bustle main ring and the blowpipes down to the hearth
    for k in range(16):
        a0, a1 = 2 * math.pi * k / 16, 2 * math.pi * (k + 1) / 16
        limb((fx + 5.0 * math.cos(a0), fy + 5.0 * math.sin(a0), 13.5),
             (fx + 5.0 * math.cos(a1), fy + 5.0 * math.sin(a1), 13.5), 0.5, 0.5, rm, n=8, smooth=False)
    for k in range(10):
        a = 2 * math.pi * (k + 0.5) / 10
        limb((fx + 5.0 * math.cos(a), fy + 5.0 * math.sin(a), 13.3), (fx + 4.1 * math.cos(a), fy + 4.1 * math.sin(a), 10.0),
             0.14, 0.14, rm, n=5, smooth=False)
    # furnace tower: the square steel frame round the shaft carrying the top, with platforms
    t0 = 4.9
    lattice(fx - t0, fy - t0, fx + t0, fy + t0, 8.3, 36.0, fr, t=0.16, step=3.6, faces="XY")
    for z in (17.0, 25.0, 31.5):
        box(fx - t0, fy - t0, z - 0.2, fx + t0, fy + t0, z, mat("#57534c", rough=0.6, metal=0.4, tex="metal"))
        for (a0, b0, a1, b1) in ((fx + t0 - 0.05, fy - t0, fx + t0, fy + t0), (fx - t0, fy + t0 - 0.05, fx + t0, fy + t0)):
            box(a0, b0, z + 1.0, a1, b1, z + 1.08, mat("#c8a030", tex="flat"))       # yellow handrails
    for z in (29.2, 30.4):
        cyl(fx, fy, z, z + 0.25, 3.25 - (z - 29.0) * 0.32 + 0.1, mat("#4a403a", metal=0.5), n=24)
    # cooling-water risers down the shaft, a ladder run and the plates' welded seams
    for k in range(12):
        a = 2 * math.pi * (k + 0.5) / 12
        limb((fx + 4.45 * math.cos(a), fy + 4.45 * math.sin(a), 13.6), (fx + 3.3 * math.cos(a), fy + 3.3 * math.sin(a), 28.8),
             0.09, 0.09, mat("#8c8274" if k % 3 else "#5c7480", metal=0.4, tex="flat"), n=5, smooth=False)
    # top: throat, gas seal and the round receiving hopper under a small charging house
    cyl(fx, fy, 31.5, 34.0, 1.7, rm, n=16)
    for z in (32.2, 33.2):
        cyl(fx, fy, z, z + 0.2, 1.85, mat("#4a403a", metal=0.5), n=16)
    cyl(fx, fy, 34.0, 36.4, 1.2, mat("#7c7468", rough=0.6, metal=0.4, tex="metal"), n=16, r1=2.3)       # hopper
    cyl(fx, fy, 36.4, 36.8, 2.4, mat("#4c4640", metal=0.5), n=16)
    # charging deck on the tower with handrails, hoist house on its back half, sheaves of the skip ropes
    deck = mat("#625d54", rough=0.6, metal=0.4, tex="metal")
    for (a0, b0, a1, b1) in ((fx - t0, fy - t0, fx + t0, fy - 2.4), (fx - t0, fy + 2.4, fx + t0, fy + t0),
                             (fx - t0, fy - 2.4, fx - 2.4, fy + 2.4), (fx + 2.4, fy - 2.4, fx + t0, fy + 2.4)):
        box(a0, b0, 35.8, a1, b1, 36.0, deck)
    railing_box(fx - t0, fy - t0, fx + t0, fy + t0, 36.0)
    hx0, hy0, hx1, hy1 = fx - 4.6, fy - 4.6, fx - 1.0, fy - 1.9
    box(hx0, hy0, 36.0, hx1, hy1, 39.2, mat("#8a8478", rough=0.8, tex="metal"))
    D.louvre("x", hx1, hy0 + 0.5, hy1 - 0.4, 37.4, 38.7, pitch=0.3)
    ribbon_windows("y", hx0, hy0, hx1, hy1, 37.2, 1.3, u0=hx0 + 0.4, u1=hx1 - 0.4, pitch=1.0)
    gable(hx0, hy0, hx1, hy1, 39.2, 0.7, mat("#7c4a3a", tex="metal"), along="x", over=0.2)
    for yy in (fy - 1.1, fy + 0.3):
        limb((fx - 2.2, yy, 38.0), (fx - 2.2, yy + 0.25, 38.0), 0.85, 0.85, mat("#8c7c40", metal=0.4, tex="metal"), n=16)
        limb((fx - 2.2, yy - 0.02, 38.0), (fx - 2.2, yy + 0.28, 38.0), 0.3, 0.3, D.m_dark(), n=10)
    # four gas uptakes with flanges, joining above the hopper
    for a in (0.785, 2.356, 3.927, 5.498):
        px, py = fx + 2.6 * math.cos(a), fy + 2.6 * math.sin(a)
        D.round_duct((px, py, 30.0), (fx + 1.2 * math.cos(a), fy + 1.2 * math.sin(a), 40.0), 0.5, rm, rib=1.7, n=10)
    cyl(fx, fy, 39.5, 41.0, 1.4, rm, n=12)
    ring_platform(fx, fy, 41.1, 0.8, w=1.2, n=12)
    for (bx, by) in ((fx + 0.8, fy - 0.6), (fx - 0.6, fy + 0.8)):
        cyl(bx, by, 41.0, 43.6, 0.3, rm, n=8)
        cyl(bx, by, 43.6, 43.8, 0.62, mat("#8c8478", metal=0.4, tex="metal"), n=10)
        cone(bx, by, 43.8, 44.4, 0.5, mat("#a08c40", metal=0.3, tex="metal"), n=10)
    # maintenance jib crane on the tower's front corner
    ym = mat("#d8a020", rough=0.6, tex="metal")
    box(fx + 4.3, fy - 3.4, 36.0, fx + 4.7, fy - 3.0, 41.4, ym)
    beam((fx + 4.5, fy - 4.6, 41.0), (fx + 4.5, fy + 3.6, 41.0), 0.35, 0.5, ym)
    rod(fx + 4.5, fy - 3.2, 43.0, fx + 4.5, fy + 3.2, 41.4, 0.08, ym)
    box(fx + 4.35, fy - 3.35, 41.4, fx + 4.65, fy - 3.05, 43.0, ym)
    rod(fx + 4.5, fy + 2.8, 41.0, fx + 4.5, fy + 2.8, 38.2, 0.05, D.m_dark())
    box(fx + 4.3, fy + 2.6, 37.7, fx + 4.7, fy + 3.0, 38.3, D.m_dark())
    # downcomer to the dust catcher at the +Y side
    dx_, dy_ = 2.6, 12.6
    D.round_duct((fx - 0.4, fy + 0.6, 40.5), (dx_, dy_, 22.5), 0.75, rm, rib=2.4, n=12)
    cyl(dx_, dy_, 8.3, 20.0, 1.9, mat("#6c5c50", rough=0.6, metal=0.4, tex="metal"), n=18)
    cone(dx_, dy_, 20.0, 22.8, 1.9, mat("#6c5c50", rough=0.6, metal=0.4, tex="metal"), n=18)
    for z in (10.5, 13.5, 16.5, 19.6):
        cyl(dx_, dy_, z, z + 0.2, 1.98, mat("#4a403a", metal=0.5), n=18)
    ring_platform(dx_, dy_, 20.0, 1.0, w=1.3, n=12)
    limb((dx_, dy_, 12.0), (dx_ - 2.3, dy_, 12.0), 0.6, 0.6, rm, n=10)                 # clean gas main to the back
    # skip incline: a lattice girder from the stockhouse bunkers at the back (-X) up to the top
    p0, p1 = (fx - 1.6, fy - 0.4, 37.0), (0.2, fy - 0.4, 9.0)
    beam((p0[0], p0[1] - 0.9, p0[2]), (p1[0], p1[1] - 0.9, p1[2]), 0.25, 0.9, fr)
    beam((p0[0], p0[1] + 0.9, p0[2]), (p1[0], p1[1] + 0.9, p1[2]), 0.25, 0.9, fr)
    for k in range(7):
        t = (k + 0.5) / 7
        p = (p0[0] + (p1[0] - p0[0]) * t, p0[1], p0[2] + (p1[2] - p0[2]) * t)
        rod(p[0], p[1] - 0.9, p[2] + 0.9, p[0], p[1] + 0.9, p[2] + 0.9, 0.08, fr)
    box(fx - 2.5, fy - 1.0, 33.0, fx - 1.6, fy + 0.2, 34.4, mat("#8c7c40", metal=0.4))     # the skip car near the top
    # ---- hot-blast main: from the bustle ring across to the stoves on the next tile
    hb = mat("#8c8478", rough=0.6, metal=0.3, tex="metal")                               # insulated, light
    limb((fx + 4.8, fy, 13.5), (18.6, fy, 13.5), 0.85, 0.85, hb, n=14)
    for xx in (12.5, 15.2):
        box(xx - 0.2, fy - 0.2, 6.9 if xx < 15 else 0.0, xx + 0.2, fy + 0.2, 12.7, fr)
    # ---- tile (1, 0): three Cowper stoves in a row along y
    sx = 21.2
    sm = mat(STOVE, rough=0.6, metal=0.4, tex="metal")
    limb((18.6, 2.6, 13.5), (18.6, 13.4, 13.5), 0.85, 0.85, hb, n=14)                   # stove manifold
    for yy in (2.4, 13.6):
        ball(18.6, yy, 13.5, 0.86, hb, n=12)
    for sy in (3.4, 8.0, 12.6):
        cyl(sx, sy, 0, 24.0, 2.05, sm, n=22)
        ball(sx, sy, 24.0, 2.05, sm, sz=0.75, n=20)
        cyl(sx, sy, 22.6, 23.2, 2.09, mat("#8a4c3a", tex="metal"), n=22)
        for z in (5.0, 10.0, 15.0, 20.0):
            cyl(sx, sy, z, z + 0.15, 2.1, mat("#4a4440", metal=0.5, tex="flat"), n=22)
        limb((sx - 2.0, sy, 13.5), (18.6, sy, 13.5), 0.55, 0.55, hb, n=10)              # hot-blast valve branch
        for a in (0.1, 0.6, 1.1, 1.6):                                                    # plate seams
            limb((sx + 2.07 * math.cos(a), sy + 2.07 * math.sin(a), 0.5), (sx + 2.07 * math.cos(a), sy + 2.07 * math.sin(a), 22.4),
                 0.05, 0.05, mat("#5c564e", tex="flat"), n=4, smooth=False)
        ring_platform(sx, sy, 24.1, 2.05, w=0.35, n=16)
        cyl(sx, sy, 26.0, 27.2, 0.35, rm, n=8)                                           # dome vent
        limb((sx + 1.9, sy, 2.2), (25.0, sy, 2.2), 0.55, 0.55, rm, n=10)                  # chimney valve to the flue
        limb((sx + 1.6, sy, 5.5), (24.4, sy, 5.5), 0.4, 0.4, sm, n=8)                     # burner / gas inlet
    # service platforms round the stoves at the hot-blast valves
    box(sx - 2.6, 1.0, 12.0, sx + 2.6, 15.0, 12.15, mat("#3c3a38", metal=0.5, tex="metal"))
    box(sx + 2.55, 1.0, 13.1, sx + 2.6, 15.0, 13.16, mat("#c8a030", tex="flat"))
    for yy in (1.2, 5.7, 10.3, 14.8):
        box(sx + 2.4, yy - 0.12, 0, sx + 2.6, yy + 0.12, 12.0, fr)
    # bridge between the stove domes, ladder tower at the front stove
    box(sx + 1.2, 3.4, 25.2, sx + 2.0, 12.6, 25.35, mat("#5c5850", rough=0.6, metal=0.4, tex="metal"))
    D.railing((sx + 2.0, 3.4), (sx + 2.0, 12.6), 25.35)
    lattice(sx + 1.6, 14.7, sx + 2.9, 15.6, 12.2, 25.4, fr, t=0.09, step=2.2, faces="XY")
    # flue duct along y to the stove chimney
    box(24.6, 1.0, 0, 26.0, 14.0, 3.2, mat(BRICK, tex="brick"))
    works_stack(28.4, 3.2, 44.0, 1.55, 1.05, z0=0.0, m=mat("#8c8478", tex="panel"))
    box(26.0, 2.4, 0, 28.0, 4.0, 2.6, mat(BRICK, tex="brick"))
    # turbo-blower house: brick, tall windows, gable roof, the cold-blast pipe into the stoves
    bx0, by0, bx1, by1 = 26.6, 6.6, 31.4, 15.2
    box(bx0, by0, 0, bx1, by1, 7.0, mat("#8c5444", tex="brick"))
    gable(bx0, by0, bx1, by1, 7.0, 1.6, mat(SHIFER, tex="roof"), along="y", over=0.25)
    windows_on("x", bx0, by0, bx1, by1, 1.6, 1, 0, w=1.2, h=4.2, pitch=2.1, frame="#5c5c58")
    windows_on("y", bx0, by0, bx1, by1, 1.6, 1, 0, w=1.2, h=4.2, pitch=2.1, frame="#5c5c58")
    limb((bx0, 9.0, 5.0), (sx + 2.0, 9.0, 5.0), 0.5, 0.5, sm, n=10)
    # gravel and a dump of skulls by the blower house
    from models.industry_coal import stockpile
    stockpile(30.0, 3.0, 1.4, 0.8, "#3c3634", seed=7)


# ---------------------------------------------------------------- steel shop (2 x 2)

@kind
def steel_works():
    """Oxygen-converter shop over (0, 0)-(0, 1), rolling mill over (1, 0), the slab yard on (1, 1) is a
    ground sprite. Built with part=(px, py)."""
    rm, fr = m_rust(), m_frame()
    # converter shop: the tall converter bay, sheeted in weathered grey, glazed in three tiers
    clad_hall(1.0, 1.0, 10.8, 31.0, 27.0, 41, ((18.8, 1.8), (23.0, 2.4)), pal=CLAD_PALE)
    sheet_roof(1.0, 1.0, 10.8, 31.0, 27.0, 42, edge="#8c4c3c")
    # charging bay in front of it, lower: brick to the crane rail, sheeting and glass above
    clad_hall(10.8, 1.0, 15.2, 31.0, 17.0, 43, ((11.8, 2.6),), plinth=6.4, pal=CLAD_OXIDE, low=0.0)
    sheet_roof(10.8, 1.0, 15.2, 31.0, 17.0, 44)
    # a converter being blown and one being tapped: fire behind a few panes of the glazing
    for x, ys, za, zb in ((10.95, (10.95, 12.55), 18.95, 20.45), (15.35, (23.75, 25.35), 11.95, 14.25)):
        for k, y in enumerate(ys):
            glow(box(x + 0.1, y - 0.62, za, x + 0.13, y + 0.62, zb, m_frame()), "fire", (0.95, 0.8)[k], only=True,
                 axis=(0, 0.2, 1), wave=7.0, noise=0.1, grain=2.0)
    gate("y", 15.2, 31.35, TRK_X, 0, 3.4, 5.6)                                         # hot-metal track in
    gate("x", 15.55, 31.0, 24.0, 0, 4.0, 6.0)
    sign("КОНВЕРТЕРНЫЙ ЦЕХ", "x", 11.2, 31.0, 17.6, 29.8, 20.95, h=1.75)
    sign("НЕ СТОЙ ПОД ГРУЗОМ!", "x", 15.6, 31.0, 18.6, 29.4, 8.6, h=1.3, bg="#c8a030", fg="#1c1c1c")
    # charging bay roof: extract fans, the slab-crane machine room, a cable tray
    for yy in (4.0, 9.0, 19.0, 24.0):
        D.mushroom_vent(13.0, yy, 17.25, r=0.65)
    D.vent_unit(11.8, 13.0, 14.4, 16.2, 17.25, h=1.7)
    # converter bay roof: aeration monitor at the back, in front of it the gas cleaning plant
    monitor(1.8, 2.0, 5.4, 19.6, 27.25, h=2.6, seed=45)
    duct = mat("#8a6a58", rough=0.6, metal=0.35, tex="metal")
    for yy in (4.6, 10.6, 16.6):                                                       # one hood per converter
        box(6.7, yy - 1.1, 27.25, 8.9, yy + 1.1, 28.5, mat("#6e675d", rough=0.7, tex="metal"))
        D.round_duct((7.8, yy, 28.5), (7.8, yy, 31.6), 0.75, duct, rib=1.2, n=12)
        ball(7.8, yy, 31.7, 0.85, duct, n=12)
    D.round_duct((7.8, 4.6, 31.7), (7.8, 22.6, 31.7), 0.85, duct, rib=2.0, n=14)
    for yy in (7.6, 13.6, 19.6):
        lattice(7.2, yy - 0.5, 8.4, yy + 0.5, 27.25, 30.8, fr, t=0.09, step=1.8, faces="XY")
    # wet scrubber with platforms, its pump house and the pipe to the stack
    scr = mat("#8f897d", rough=0.6, metal=0.35, tex="metal")
    cyl(7.6, 24.6, 27.25, 35.6, 1.9, scr, n=20)
    cone(7.6, 24.6, 35.6, 37.3, 1.9, scr, n=20)
    for z in (28.8, 30.6, 34.2):
        cyl(7.6, 24.6, z, z + 0.2, 1.98, mat("#5a544c", metal=0.4), n=20)
    ring_platform(7.6, 24.6, 32.6, 1.9, w=0.8)
    D.round_duct((7.6, 24.6, 37.0), (3.6, 28.0, 34.6), 0.6, duct, rib=1.4, n=10)
    box(2.0, 21.4, 27.25, 5.2, 25.4, 30.2, mat("#a39c8c", tex="plaster"))
    box(1.8, 21.2, 30.2, 5.4, 25.6, 30.45, mat("#5c5a55", tex="roof"))
    D.louvre("x", 5.2, 22.0, 23.4, 28.4, 29.6, pitch=0.3)
    D.door("y", 25.4, 3.6, z=27.25, canopy=False)
    D.vent_unit(7.0, 27.6, 9.8, 30.2, 27.25, h=1.4)
    works_stack(3.6, 28.6, 52.0, 1.6, 1.1, z0=0.0, m=mat("#8c8478", tex="panel"))
    # outside stair and ladders up the +Y gable, a pipe riser beside them
    D.cat_ladder("y", 9.6, 31.4, 3.0, 27.0)
    for u in (2.6, 3.3):
        limb((u, 31.45, 0.0), (u, 31.45, 26.4), 0.22, 0.22, mat("#5c7480", metal=0.4, tex="metal"), n=8)
    # oxygen and steam pipes on gantries along the +X wall of the charging bay
    for z, c in ((6.0, "#5c7c9c"), (6.6, "#5c7c9c"), (7.3, "#98938a")):
        limb((16.0, 1.0, z), (16.0, 31.0, z), 0.22, 0.22, mat(c, metal=0.4), n=8)
    for yy in (4.0, 12.0, 20.0, 28.0):
        box(15.7, yy - 0.1, 0, 15.9, yy + 0.1, 7.6, fr)
        box(15.5, yy - 0.1, 6.9, 16.3, yy + 0.1, 7.05, fr)
    # rolling mill on (1, 0): an older brick hall along x, tall windows between pilasters
    bx = mat(BRICKS, tex="brick")
    box(15.2, 2.0, 0, 30.6, 10.6, 13.0, bx)
    frame_columns(15.6, 2.0, 30.6, 10.6, 0, 12.4, pitch=3.0, m=mat("#96604c", tex="brick"), d=0.4)
    for (za, zb) in ((12.4, 13.0), (8.6, 8.85)):                                       # cornices
        box(15.2, 2.0, za, 31.1, 11.1, zb, mat("#a49c8c", tex="panel"))
    for face, a0, a1, n in (("x", 2.0, 10.6, 3), ("y", 15.6, 30.6, 5)):
        for k in range(n):
            c = a0 + (a1 - a0) * (k + 0.5) / n
            for (z, wh) in ((9.4, 2.4), (4.2, 3.6)):
                if face == "x" and z < 5 and k == 1:
                    continue                                                           # the gate is here
                ribbon_windows(face, 15.2, 2.0, 30.6, 10.6, z, wh, u0=c - 0.95, u1=c + 0.95, pitch=0.8)
    sheet_roof(15.2, 2.0, 30.9, 10.9, 13.0, 47)
    monitor(16.4, 4.4, 25.0, 8.2, 13.25, h=2.2, seed=48)
    for xx in (27.0, 29.2):
        D.mushroom_vent(xx, 8.8, 13.25, r=0.6)
    box(15.2, 11.0, 0, 31.0, 14.6, 7.0, mat(SILICATE_D, tex="brick"))
    flat_roof(15.2, 11.0, 31.0, 14.6, 7.0)
    ribbon_windows("y", 15.2, 11.0, 31.0, 14.6, 3.2, 2.4)
    ribbon_windows("x", 15.2, 11.0, 31.0, 14.6, 3.2, 2.4)
    gate("x", 31.0, 10.6, 6.3, 0, 3.0, 5.0)
    works_stack(27.4, 4.0, 18.0, 1.1, 0.85, z0=13.0, bands=False, m=mat("#7c4c3c", tex="brick"))   # reheating furnace
    D.vent_unit(17.0, 11.8, 19.6, 13.8, 7.12, h=1.1)
    D.vent_unit(22.0, 11.8, 24.6, 13.8, 7.12, h=1.1)
    limb((25.4, 12.8, 7.6), (30.6, 12.8, 7.6), 0.3, 0.3, mat("#5c7c9c", metal=0.4), n=8)
    # roll-down gate from the mill to the slab yard (the yard track starts there)
    gate("y", 31.0, 14.6, 20.0, 0, 3.0, 4.0)


SILICATE_D = "#b0a898"


@gkind
def steel_ground(v="bf", seed=1):
    """Steel works grounds, worn concrete: bf (furnace tile: hot-metal track, slag spills), stoves,
    hall (converter shop column, track), mill, yard (slab and coil yard), site (construction)."""
    from models.industry import ground
    if v == "site":
        ground(style="dirt", seed=seed)
        return
    ground(style="concrete", seed=seed)
    z = 0.003
    # soot and rust round the works
    _speckle(0.5, 0.5, 15.5, 15.5, 7, ("#5c5650", "#6c5444", "#4c4844"), seed + 11, z=z, s=(0.8, 2.4))
    if v in ("bf", "hall"):
        track_y(TRK_X, z=z + 0.001)
    if v == "bf":
        _speckle(11.5, 1.0, 15.5, 15.0, 6, ("#3c3430", "#2c2826"), seed + 5, z=z + 0.002, s=(0.6, 1.4))
    if v == "yard":
        yard(seed)


def yard(seed):
    """The slab and coil yard: a track along y from the rolling mill's gate, stacks of slabs,
    bundles of billets, steel coils on saddles, a magnet-crane path painted on the concrete."""
    z = 0.006
    track_y(4.0, z=z)
    rnd = _rand(seed)
    sl = [mat(c, rough=0.55, metal=0.5, tex="metal") for c in ("#5c5450", "#6c5a4c", "#4c4644", "#74604c")]
    # slab stacks: ragged piles of thick plates, each a little offset
    for (x, y) in ((7.0, 1.5), (7.0, 5.0), (10.8, 1.5), (10.8, 5.0)):
        n = 4 + int(rnd() * 3)
        for k in range(n):
            ox, oy = (rnd() - 0.5) * 0.3, (rnd() - 0.5) * 0.3
            box(x + ox, y + oy, k * 0.32, x + 2.9 + ox, y + 2.9 + oy, k * 0.32 + 0.3, sl[int(rnd() * 4)])
            box(x + 0.2, y + 0.2, k * 0.32 + 0.3, x + 0.5, y + 2.7, k * 0.32 + 0.32, mat("#5c4c3c", tex="wood"))
    # billet bundles on timber, along y
    for (x, y) in ((7.0, 9.0), (9.2, 9.0)):
        box(x - 0.1, y, 0, x + 2.0, y + 0.3, 0.2, mat("#5c4c3c", tex="wood"))
        box(x - 0.1, y + 4.8, 0, x + 2.0, y + 5.1, 0.2, mat("#5c4c3c", tex="wood"))
        for i in range(4):
            for j in range(3):
                box(x + i * 0.5, y - 0.2, 0.2 + j * 0.45, x + i * 0.5 + 0.42, y + 5.3, 0.2 + j * 0.45 + 0.42, sl[(i + j) % 4])
    # steel coils on saddles, two rows
    cm = mat("#6c6a66", rough=0.4, metal=0.7, tex="metal")
    for k in range(4):
        cx = 12.2 + (k % 2) * 2.2
        cy = 9.6 + (k // 2) * 2.6
        limb((cx - 0.8, cy, 0.95), (cx + 0.8, cy, 0.95), 0.9, 0.9, cm, n=18)
        limb((cx - 0.81, cy, 0.95), (cx + 0.81, cy, 0.95), 0.35, 0.35, mat("#1c1c1c", tex="flat"), n=10)
        box(cx - 0.7, cy - 0.7, 0, cx + 0.7, cy + 0.7, 0.18, mat("#5c4c3c", tex="wood"))
    # yellow walkway lines and a rail-mounted ingot bogie by the gate
    for xx in (6.2, 15.4):
        box(xx, 0.0, z, xx + 0.15, 16.0, z + 0.002, mat("#c8a050", tex="flat"))
    box(3.0, 1.0, 0.26, 5.0, 4.4, 0.8, mat(STEEL_D, metal=0.4))
    for k in range(2):
        ingot = box(3.3, 1.4 + k * 1.6, 0.8, 4.7, 2.6 + k * 1.6, 1.9, mat(("#6a2c18", "#d8541c")[k], emit=(0.4, 0.8)[k], tex="flat"))
        if k:                                             # the last one is still red-hot
            glow(ingot, "fire", 0.85, axis=(1, 1, 1), wave=14.0)
