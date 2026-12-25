"""Prefab housing of the temperate city (1.5): pale concrete, flat felt roofs, one dull accent colour per type.

Corner houses, L plan: both street fronts stand on the tile's edge and run its full length, the yard is the open corner at the back.
  panel     1440-1442, 4569 with snow   five storeys of large panels, turquoise balconies
  low       1430-1432                   four storeys of sand-coloured panels, stair windows, ochre balconies (stands in small towns too)
  shopblock 1541, 1543, 1545            off-white, ribbon windows (horizontal stripes) over a glazed row of shops, blue signs
Free-standing, with a strip of yard:
  loggia9   1458-1460                   nine storeys, corner plan, sand walls with off-white loggia columns (vertical stripes), rust
  slab5     1521, 1523                  a narrow five-storey slab along the street, grid of dark joints, blank end wall, faded blue balconies
  shopslab  1525, 1527, 1529            a slab of blue-grey tiles the other way round, behind a flat-roofed Gastronom

Two of a corner house may stand side by side, so those have nothing special at the borders (no pillar, no end wall) and window bays
that run on over the border. The yard's ground can never be seen: every wall in front of it is taller. No trees in it: only their
crowns showed, and at 1x they looked like bushes growing on the roof.
"""
import random

import bpy
import kit
from kit import box, mat, windows, text, rod
from models import bld, roofs, site
from models.bld import FH, PLINTH, CONCRETE, GLASS, GLASS2, glz

T, WING, BAYS = 16.0, 8.0, 6
# Where the +Y front starts, metres from the border: at the tile's right corner OpenTTD redraws one pixel less than the tile is wide, and the
# full wall left a strip of the old picture standing there when a house was finished. Beside a neighbour no gap shows: its +X wall stands behind.
EX = 0.4
BAY = T / BAYS                                    # three bays per wing end, so building sites have the same windows
IN = T - WING                                     # the yard is IN x IN metres
SLAB, WHITE, IRON = "#b4b0a6", "#dcd6c6", "#3c3c3a"
FACES = "xy"


def _on(face, wall, a0, a1, z0, z1, d0, d1, m):
    """bld._on, kept clear of the +Y front's start."""
    if face == "y":
        a0 = max(a0, EX + max(d1, 0.0) + 0.05)
        if a0 > a1 - 0.02:
            return
    bld._on(face, wall, a0, a1, z0, z1, d0, d1, m)


def bay(i):
    return (i + 0.5) * BAY


def body(z0, z1, m):
    box(EX, IN, z0, T, T, z1, m)
    box(IN, 0.0, z0, T, IN, z1, m)


def strip(z0, z1, out, m):
    """A band along both fronts, border to border; what stands out far starts a little later, inside the area the game redraws."""
    box(T, max(0.0, out - 0.25), z0, T + out, T + out, z1, m)
    box(EX + out + 0.05, T, z0, T, T + out, z1, m)


# ---------------------------------------------------------------- roofs

# felt roofs of the corner houses besides bld.ROOF_PAL; "calm" for the house that repeats most: hardly any difference between the strips
ROOFS = dict(grey=("#6b6b69", "#5e5e5c", "#757573"), calm=("#696762", "#64625d", "#6e6c67"))


def felt_roof(top, wall, roof="aluminium", seed=61):
    """Flat roof: felt laid in strips across each wing, a low edge with a metal drip, vents over the kitchens, the way out, aerials.
    The calm one has fewer things on it, all of concrete."""
    calm = roof == "calm"
    strip(top - 0.05, top + 0.30, 0.14, mat(SLAB, tex="panel"))
    body(top, top + 0.16, mat(SLAB, tex="panel"))
    cap = mat(bld.CAP, rough=0.6, metal=0.3, tex="metal")
    strip(top + 0.30, top + 0.36, 0.17, cap)
    field, dark, light = (mat(c, rough=0.95, tex="roof") for c in ROOFS.get(roof) or bld.ROOF_PAL[roof])
    rnd = random.Random(seed)
    z = top + 0.16
    q = T - 0.2
    box(EX, IN, z, q, q, z + 0.12, field)
    box(IN, 0.0, z, q, IN, z + 0.12, field)
    z += 0.12
    for wing in FACES:                                                   # the joints of the strips, across the wing, and mended places
        for i in range(1, 11):
            u = i * T / 11 + rnd.uniform(-0.1, 0.1)
            if u > IN + 0.3 and wing == "y":
                continue
            m = dark if i % 3 else light
            w = 0.09 if i % 4 else 1.0
            (box(IN + 0.1, u, z, q - 0.1, u + w, z + 0.012 + 0.002 * i, m) if wing == "x" else
             box(u, IN + 0.1, z, u + w, q - 0.1, z + 0.013 + 0.002 * i, m))
    strip2 = mat(SLAB, tex="panel")
    box(q, 0.0, z - 0.12, T + 0.02, T + 0.02, z + 0.1, strip2)          # the low edge along both streets
    box(EX, q, z - 0.12, q, T + 0.02, z + 0.1, strip2)
    vents = ((2.6, 10.6), (6.6, 13.6), (13.4, 6.4), (10.6, 2.4), (13.2, 13.6))
    for x, y in vents[::2] if calm else vents:
        roofs.vent_stack(x, y, z, h=0.75 + rnd.random() * 0.35, brick=not calm)
    roofs.roof_hatch(10.6, 10.8, z)
    for x, y in ((4.6, 12.0), (12.0, 4.4)):
        roofs.drain(x, y, z + 0.03)
    roofs.tv_mast(9.0, 13.6, z, h=2.6, along="x", seed=seed)
    if not calm:
        roofs.tv_mast(13.8, 9.4, z, h=2.2, along="y", seed=seed + 1)


# ---------------------------------------------------------------- balconies, doors, shops

STYLES = ("panel", "white", "laundry", "brown", "skis", "rail", "boards")


def balcony(face, c, z, tones, style, seed, w=1.22):
    """One balcony, 2 w wide, in one of STYLES: open with the painted parapet, washing out, skis and a cupboard, iron bars, glazed by the
    owners in white or brown frames, boarded up. Unlike bld.lived_in_balcony it has a side towards the camera."""
    rnd = random.Random(seed)
    on = lambda a, b, z0, z1, d0, d1, m: _on(face, T, a, b, z0, z1, d0, d1, m)
    D = 1.0
    on(c - w, c + w, z - 0.12, z + 0.04, 0, D + 0.05, mat(CONCRETE, tex="panel"))
    paint = mat(tones[seed % len(tones)], tex="panel")
    if style == "rail":
        iron = mat(IRON, rough=0.6, metal=0.3, tex="flat")
        for i in range(9):
            u = c - w + 0.05 + i * (2 * w - 0.1) / 8
            on(u - 0.035, u + 0.035, z + 0.04, z + 0.98, D - 0.06, D, iron)
        for i in range(3):
            d = 0.1 + i * 0.3
            on(c + w - 0.1, c + w - 0.03, z + 0.04, z + 0.98, d, d + 0.06, iron)
        on(c - w, c + w, z + 0.98, z + 1.05, D - 0.08, D + 0.02, iron)
        on(c + w - 0.11, c + w - 0.02, z + 0.98, z + 1.05, 0, D - 0.08, iron)
    else:
        m = mat("#8a7a5c", tex="wood") if style == "boards" else paint
        on(c - w, c + w, z + 0.04, z + 1.0, D - 0.1, D, m)
        on(c + w - 0.1, c + w - 0.005, z + 0.04, z + 0.99, 0.0, D - 0.11, m)
    if style == "laundry":
        for k in range(3):
            u = c - 0.95 + k * 0.66
            on(u, u + 0.46, z + 1.25 + 0.1 * (k % 2), z + 1.95, D - 0.24, D - 0.19,
               mat(rnd.choice(("#d8d4cc", "#c8c4b8", "#7c8ca4", "#a86c5c")), tex="flat"))
        on(c - w, c + w, z + 1.94, z + 1.98, D - 0.25, D - 0.2, mat("#8c8c88", tex="flat"))
    elif style == "skis":
        on(c - w + 0.1, c - w + 0.75, z + 0.04, z + 1.75, 0.2, 0.7, mat("#7c5c40", tex="wood"))
        for k in range(2):
            on(c + 0.5 + k * 0.17, c + 0.6 + k * 0.17, z + 0.3, z + 2.05, D - 0.3, D - 0.25, mat("#b08850", tex="flat"))
    elif style in ("white", "brown", "boards"):
        fr = mat({"white": "#dedad0", "brown": "#6c4c34", "boards": "#8c8c84"}[style], tex="flat")
        on(c - w, c + w, z + 1.0, z + 2.28, D - 0.12, D - 0.06, glz(GLASS2))
        on(c + w - 0.12, c + w - 0.06, z + 1.0, z + 2.28, 0.0, D - 0.13, glz(GLASS2))
        for k in range(5):
            u = c - w + 0.04 + k * (2 * w - 0.08) / 4
            on(u - 0.04, u + 0.04, z + 1.0, z + 2.28, D - 0.055, D, fr)
        on(c + w - 0.055, c + w, z + 1.0, z + 2.28, 0.45, 0.53, fr)
        on(c - w, c + w, z + 1.0, z + 1.07, D - 0.05, D + 0.01, fr)
        on(c - w - 0.03, c + w + 0.03, z + 2.28, z + 2.42, 0, D + 0.06, fr)


def balconies(bays, floors, tones, salt=0, styles=STYLES, z0=PLINTH):
    """Stacks of balconies; no two neighbours, above or beside each other, are of the same style."""
    for face in FACES:
        for j, i in enumerate(bays):
            for f in floors:
                k = f * 3 + j * 2 + (face == "y") * 4 + salt
                balcony(face, bay(i), z0 + f * FH, tones, styles[k % len(styles)], seed=f * 7 + i * 5 + salt + (face == "x"))


def wall_windows(floors, doors=None, **kw):
    """kit.windows on both fronts; doors = {face: bay}: no window there on the ground floor."""
    before = set(bpy.data.objects)
    windows(0, 0, T, T, PLINTH, floors, FH, glz(GLASS), h=1.45, sill=0.75, pitch=BAY - 0.01, **kw)
    for o in [o for o in bpy.data.objects if o not in before]:
        co = [v.co for v in o.data.vertices]
        x, y, z = (sum(c[k] for c in co) / len(co) for k in range(3))
        for face, i in (doors or {}).items():
            u, d = (y, x) if face == "x" else (x, y)
            if z < PLINTH + FH and d > T - 0.01 and abs(u - bay(i)) < BAY / 2:
                bpy.data.objects.remove(o, do_unlink=True)
                break


def entrance(face, c, canopy=None, z=0.15):
    """A street door: two leaves with small panes, a step, a slab canopy (or a little iron roof in the colour canopy) and its lamp."""
    wood = mat("#5c3c24", tex="wood")
    _on(face, T, c - 0.95, c + 0.95, 0.0, 0.16, 0, 0.75, mat(CONCRETE, tex="panel"))
    _on(face, T, c - 0.9, c + 0.9, z, 2.62, 0, 0.12, mat(WHITE, tex="plaster"))
    _on(face, T, c - 0.7, c + 0.7, z + 0.02, 2.45, 0.12, 0.2, wood)
    for d in (-0.36, 0.36):
        _on(face, T, c + d - 0.2, c + d + 0.2, 1.45, 2.2, 0.2, 0.22, glz(GLASS2))
    _on(face, T, c - 0.02, c + 0.02, z + 0.02, 2.45, 0.2, 0.23, mat("#3c2818", tex="flat"))
    _on(face, T, c - 1.15, c + 1.15, 2.78, 2.92, 0, 0.95, mat(canopy or CONCRETE, tex="metal" if canopy else "panel"))
    for d in (-1.05, 1.05):
        _on(face, T, c + d - 0.04, c + d + 0.04, 2.35, 2.78, 0, 0.6, mat(IRON, tex="flat"))


def shop_front(sign, goods):
    """The ground floor of the brick house: glazed bays between plastered piers, a door in the middle, a cornice; sign = (board colour, name)
    and goods (colours on the shelf behind the glass) per front."""
    pier, bar = mat("#a89e8a", tex="plaster"), mat("#c8c4b8", tex="flat")
    ink = mat("#ece4d0", tex="flat")
    for face in FACES:
        for i in range(BAYS + 1):
            c = i * BAY
            _on(face, T, max(c - 0.3, 0.0), min(c + 0.3, T), 0.5, 2.6, 0, 0.14, pier)
        for i in range(BAYS):
            c = bay(i)
            door = i == 2
            z0 = 0.2 if door else 0.75
            _on(face, T, c - 1.0, c + 1.0, z0, 2.5, 0, 0.08, glz(GLASS2))
            _on(face, T, c - 1.0, c + 1.0, 2.0, 2.06, 0.08, 0.12, bar)
            for u in ((-0.98, -0.04, 0.9) if not door else (-0.98, -0.5, -0.04, 0.42, 0.9)):
                _on(face, T, c + u, c + u + 0.08, z0, 2.5, 0.08, 0.13, bar)
            if door:
                _on(face, T, c - 1.1, c + 1.1, 0.0, 0.2, 0, 0.6, mat(CONCRETE, tex="panel"))
                _on(face, T, c - 0.42, c + 0.42, 0.22, 0.75, 0.08, 0.12, mat("#6c4c34", tex="wood"))
            else:
                rnd = random.Random(i * 5 + ord(face))
                u = c - 0.88
                while u < c + 0.8:                                       # what the shop shows: a row of things of one family of colours
                    w = rnd.uniform(0.16, 0.34)
                    if abs(u + w / 2 - c) > 0.12:
                        _on(face, T, u, min(u + w, c + 0.88), 0.78, 0.98 + rnd.uniform(0, 0.4), 0.08, 0.1, mat(rnd.choice(goods[face]), tex="flat"))
                    u += w + 0.05
        col, name = sign[face]
        L = 1.02 * len(name)
        _on(face, T, 8 - L / 2 - 0.6, 8 + L / 2 + 0.6, 2.68, 3.66, 0.05, 0.22, mat(col, tex="flat"))
        if face == "x":
            text(name, T + 0.22, 8 - L / 2, 2.84, 0.86, ink, face="x", width=L, depth=0.05)
        else:
            text(name, 8 + L / 2, T + 0.22, 2.84, 0.86, ink, face="y", width=L, depth=0.05)
    strip(3.74, 3.92, 0.42, mat(SLAB, tex="panel"))
    strip(3.92, 3.96, 0.44, mat(bld.CAP, rough=0.6, metal=0.3, tex="metal"))


# ---------------------------------------------------------------- the building sites (stages 1 and 2)

def shells(z0, floors, fh=FH, seed=3, **kw):
    """site.shell for both wings; the wing on +X stands in front of the other's end."""
    site.shell(EX, IN, IN, T, z0, floors, fh, seed=seed + 1, pitch=2.5, **kw)
    return site.shell(IN, 0.0, T, T, z0, floors, fh, seed=seed, pitch=2.5, **kw)


def visor(z, u0=1.6, u1=T - 0.4):
    """The plank visor over the pavement that catches falling bricks. The house fills its tile, so nothing of the site may stand in front of it:
    no poles, which would hang in the air where the ground falls away."""
    plank, iron = [mat(c, tex="wood") for c in ("#8c6c44", "#967650", "#806040")], mat(IRON, tex="flat")
    for face in FACES:
        n = 10
        for i in range(n):
            a, b = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n
            _on(face, T, a + 0.02, b - 0.02, z + 0.02 * (i % 3), z + 0.08 + 0.02 * (i % 3), 0.02, 1.15, plank[(i * 5 + (face == "x")) % 3])
            if i % 2 == 0:
                p = (lambda d, zz: (T + d, a + 0.1, zz)) if face == "x" else (lambda d, zz: (a + 0.1, T + d, zz))
                rod(*p(0.02, z - 0.9), *p(1.05, z), 0.05, iron)
        _on(face, T, u0, u1, z + 0.06, z + 0.34, 1.1, 1.16, plank[1])


def board(c=12.8, z=0.15):
    """The board with the site's particulars, on the +X front."""
    _on("x", T, c - 0.95, c + 0.95, z, z + 1.35, 0.04, 0.1, mat("#c8c4b4", tex="flat"))
    _on("x", T, c - 0.95, c + 0.95, z + 1.0, z + 1.35, 0.1, 0.12, mat("#a03c30", tex="flat"))
    for k in range(3):
        _on("x", T, c - 0.8, c + 0.5 - 0.2 * (k % 2), z + 0.14 + k * 0.27, z + 0.23 + k * 0.27, 0.1, 0.115, mat("#5c5c58", tex="flat"))


def the_site(stage, floors, wall, tex, seed, ground=None):
    """Stage 1: the first storeys; stage 2: full height, the top storeys open. ground: the shop floor's height (cast concrete, wide openings)."""
    low = 2 if floors < 5 else 3
    n = floors if stage == 2 else low
    z = PLINTH
    body(0, PLINTH, mat(site.RAW1, tex="panel"))
    if ground:
        z = shells(PLINTH, 1, ground - PLINTH, seed=seed, wall=site.RAW1, tex="panel", win_w=1.9, win_h=2.0, sill=0.1, n_open=0)
        n -= 1
    top = shells(z, n, seed=seed + 2, wall=wall, tex=tex, win_w=1.4, win_h=1.45, sill=0.75, n_open=1 if n < 4 or tex != "panel" else 2)
    if stage == 2:
        visor(PLINTH + FH + 0.25)
    board()
    bld.crane(3.4, 3.4, top + 5.5, jib=8.5, back=3.0, jib_dir="y" if seed % 2 else "x")


# ---------------------------------------------------------------- the corner houses

def panel(stage=3):
    wall, floors = "#d4d2c8", 5
    if stage < 3:
        return the_site(stage, floors, wall, "panel", 5)
    top = PLINTH + floors * FH
    body(0, PLINTH - 0.01, mat("#6c6c6a"))
    body(PLINTH, top, mat(wall, tex="panel"))
    doors = dict(x=1, y=4)
    wall_windows(floors, doors, w=1.4)
    j, accent = mat("#a4a49c"), mat("#7cacac", tex="panel")
    for f in range(1, floors):
        strip(PLINTH + f * FH - 0.07, PLINTH + f * FH + 0.07, 0.04, j)
    mid = (2, 3)
    for face in FACES:
        for i in range(BAYS + 1):
            c = min(max(i * BAY, 0.07 if face == "x" else EX + 0.16), T - 0.07)
            _on(face, T, c - 0.07, c + 0.07, PLINTH, top - 0.06, 0, 0.045, j)
        for i in set(range(BAYS)) - set(mid):
            for f in range(1, floors):
                _on(face, T, bay(i) - 1.2, bay(i) + 1.2, PLINTH + f * FH + 0.1, PLINTH + f * FH + 0.66, 0, 0.05, accent)
        entrance(face, bay(doors[face]))
    balconies(mid, range(1, floors), ("#4c949c", "#4c949c", "#5a9ca2", "#468890"))
    felt_roof(top, wall)


def dark_glass():
    """Window glass without the lit rooms and the blue reflections: on the commonest house the eye would find the same bright window in every copy."""
    m = glz(GLASS).copy()
    ramp = next(n for n in m.node_tree.nodes if n.type == "VALTORGB").color_ramp
    for e, pos in zip(list(ramp.elements), (0.0, 0.5, 0.985, 0.992, 0.998)):
        e.position = pos
    kit._tex_of[m.name] = "glass"
    return m


def pane(face, wall, c, w, z, h, d=0.14, bars=1, on=_on, frame=kit.MULLION, glass=None):
    """One window: its own pane of glass (so every one reflects a little differently), a frame and bars upright bars."""
    on(face, wall, c - w / 2, c + w / 2, z, z + h, 0, d, glass or glz(GLASS))
    m, t = mat(frame, tex="flat"), 0.07
    for k in range(bars + 2):
        u = c - w / 2 + (w - t) * k / (bars + 1)
        on(face, wall, u, u + t, z, z + h, d, d + 0.03, m)
    for zz in (z, z + h - t):
        on(face, wall, c - w / 2, c + w / 2, zz, zz + t, d, d + 0.03, m)


def low(stage=3):
    wall, floors = "#d8bd86", 4
    if stage < 3:
        return the_site(stage, floors, wall, "panel", 11)
    top = PLINTH + floors * FH
    body(0, PLINTH - 0.01, mat("#6c6862"))
    body(PLINTH, top, mat(wall, tex="panel"))
    j, light = mat("#a59672"), mat("#dcc89c", tex="panel")
    g = dark_glass()
    doors = dict(x=2, y=3)
    for f in range(1, floors):
        strip(PLINTH + f * FH - 0.06, PLINTH + f * FH + 0.06, 0.04, j)
    for face in FACES:
        for i in range(BAYS + 1):
            c = min(max(i * BAY, 0.07 if face == "x" else EX + 0.16), T - 0.07)
            _on(face, T, c - 0.06, c + 0.06, PLINTH, top - 0.06, 0, 0.045, j)
        for i in range(BAYS):
            if i == doors[face]:                                         # the stairs: a light strip, landing windows between the storeys
                _on(face, T, bay(i) - 0.95, bay(i) + 0.95, 3.2, top - 0.1, 0, 0.09, light)
                for f in range(floors - 1):
                    pane(face, T, bay(i), 1.2, PLINTH + f * FH + 2.45, 1.0, d=0.16, glass=g)
                continue
            for f in range(floors):
                pane(face, T, bay(i), 1.75 if i % 2 else 1.3, PLINTH + f * FH + 0.8, 1.4, bars=2 if i % 2 else 1, glass=g)
        entrance(face, bay(doors[face]))
    balconies((1, 4), range(1, floors), ("#b4925a", "#ae8c54", "#b89660"), salt=1, styles=("panel", "skis", "rail", "panel", "laundry"))
    felt_roof(top, wall, roof="calm", seed=67)


def shopblock(stage=3):
    wall, floors = "#d6d3c8", 5
    shop = 3.98
    if stage < 3:
        return the_site(stage, floors, wall, "panel", 8, ground=shop)
    top = shop + (floors - 1) * FH
    body(0, 0.5, mat("#5c5c58"))
    body(0.5, shop, mat("#7c7c78", tex="panel"))
    body(shop, top, mat(wall, tex="panel"))
    infill, j = mat("#7f8a92", tex="panel"), mat("#a8a69c")
    n = 8                                                                # ribbon: window, narrow painted panel, window ...
    for f in range(floors - 1):
        z = shop + f * FH
        strip(z + 0.78, z + 2.22, 0.05, infill)
        if f:
            strip(z - 0.05, z + 0.05, 0.035, j)
        for face in FACES:
            for i in range(n):
                pane(face, T, (i + 0.5) * T / n, 1.55, z + 0.8, 1.4, d=0.12, bars=1 + i % 2)
    shop_front(dict(x=("#3f5c7c", "КНИГИ"), y=("#3f5c7c", "АПТЕКА")),
               dict(x=("#8c4438", "#3c5478", "#b89c5c", "#4c6448", "#c8c0ac"), y=("#d4d0c4", "#c4ccc8", "#7ca494", "#d8d4c8", "#a4b4b4")))
    felt_roof(top, wall, roof="grey", seed=71)


# ---------------------------------------------------------------- the free-standing houses

put = bld._on


def loggias(face, wall, c, w, z0, floors, front, frame, seed, depth=0.95):
    """A column of loggias in front of the wall: two side walls and the slabs in the light colour frame, parapets in the colours of front;
    some are glazed by their owners, the open ones show a door and a window in their shade."""
    fm, slab = mat(frame, tex="panel"), mat("#c2bfb4", tex="panel")
    top = z0 + floors * FH
    for u in (c - w / 2 - 0.16, c + w / 2):
        put(face, wall, u, u + 0.16, z0 - 0.3, top + 0.12, 0, depth + 0.06, fm)
    rnd = random.Random(seed)
    for f in range(floors):
        z = z0 + f * FH
        put(face, wall, c - w / 2, c + w / 2, z - 0.16, z + 0.02, 0, depth, slab)
        put(face, wall, c - w / 2, c + w / 2, z + 0.02, z + 1.02, depth - 0.1, depth - 0.01, mat(front[(f + seed) % len(front)], tex="panel"))
        k = rnd.random()
        if k < 0.45:                                                     # glazed in
            fr = mat("#d8d4c8" if k < 0.3 else "#6c5440", tex="flat")
            put(face, wall, c - w / 2, c + w / 2, z + 1.02, z + FH - 0.17, depth - 0.12, depth - 0.07, glz(GLASS2))
            for i in range(4):
                u = c - w / 2 + (w - 0.07) * i / 3
                put(face, wall, u, u + 0.07, z + 1.02, z + FH - 0.17, depth - 0.069, depth - 0.02, fr)
            put(face, wall, c - w / 2, c + w / 2, z + 1.9, z + 1.96, depth - 0.069, depth - 0.03, fr)
        else:
            put(face, wall, c - w / 2, c + w / 2, z + 0.02, z + FH - 0.17, 0, 0.03, mat("#7e7a70", tex="panel"))
            pane(face, wall, c - w * 0.18, w * 0.5, z + 0.8, 1.4, d=0.08, on=put)
            pane(face, wall, c + w * 0.27, w * 0.26, z + 0.1, 2.1, d=0.08, bars=0, on=put)
            if k > 0.75:                                                 # washing
                for i in range(3):
                    u = c - w * 0.4 + i * w * 0.27
                    put(face, wall, u, u + w * 0.2, z + 1.35, z + 1.95, depth - 0.3, depth - 0.26,
                        mat(rnd.choice(("#d0ccc0", "#8c98a4", "#b0a48c")), tex="flat"))
    put(face, wall, c - w / 2, c + w / 2, top - 0.16, top + 0.1, 0, depth + 0.02, slab)


def porch(face, wall, c, z0=PLINTH):
    """A house door in a free-standing block: steps, a dark double door, a concrete canopy on a side wall, a lamp."""
    put(face, wall, c - 1.2, c + 1.2, 0.0, 0.3, 0, 1.3, mat("#8c8a84", tex="panel"))
    put(face, wall, c - 0.8, c + 0.8, 0.3, 2.6, 0, 0.1, mat("#4c3c30", tex="wood"))
    put(face, wall, c - 0.55, c + 0.55, 1.4, 2.4, 0.1, 0.13, glz(GLASS2))
    put(face, wall, c - 0.03, c + 0.03, 0.3, 2.6, 0.13, 0.15, mat("#2c241c", tex="flat"))
    put(face, wall, c - 1.35, c + 1.35, 2.8, 3.0, 0, 1.45, mat("#c2bfb4", tex="panel"))
    put(face, wall, c + 1.17, c + 1.33, 0.0, 2.8, 0, 1.3, mat("#b0aea4", tex="panel"))


def joints(x0, y0, x1, y1, z0, floors, nx, ny, color, t=0.06):
    """The dark joints between the panels: ny bays on the +X front, nx on the +Y front."""
    j = mat(color)
    top = z0 + floors * FH
    for f in range(1, floors):
        z = z0 + f * FH
        put("x", x1, y0, y1 + 0.03, z - t, z + t, 0, 0.03, j)
        put("y", y1, x0, x1, z - t, z + t, 0, 0.03, j)
    for face, wall, a, b, n in (("x", x1, y0, y1, ny), ("y", y1, x0, x1, nx)):
        for i in range(n + 1):
            u = min(max(a + (b - a) * i / n, a + t), b - t)
            put(face, wall, u - t, u + t, z0, top, 0, 0.036, j)


def roof_kit(x0, y0, x1, y1, z, seed, n=4, hatch=None, masts=1):
    """What stands on a flat roof: vents in a loose row, the way out, drains, aerials."""
    rnd = random.Random(seed)
    along_x = x1 - x0 > y1 - y0
    for i in range(n):
        u = (i + 0.5) / n + rnd.uniform(-0.05, 0.05)
        v = 0.3 if i % 2 else 0.72
        x, y = (x0 + (x1 - x0) * u, y0 + (y1 - y0) * v) if along_x else (x0 + (x1 - x0) * v, y0 + (y1 - y0) * u)
        roofs.vent_stack(x, y, z, h=0.7 + rnd.random() * 0.4, brick=False)
    if hatch:
        roofs.roof_hatch(*hatch, z)
    for i in range(masts):
        roofs.tv_mast(x0 + (x1 - x0) * (0.35 + 0.4 * i), y0 + (y1 - y0) * (0.55 - 0.3 * i), z, h=2.6 - 0.3 * i, along="xy"[i % 2], seed=seed + i)


def slab_site(stage, x0, y0, x1, y1, floors, wall, seed, ground=None, crane_at=(1.2, 1.2), face="x"):
    """Building site of a free-standing panel house."""
    n = floors if stage == 2 else 2
    box(x0, y0, 0, x1, y1, PLINTH, mat(site.RAW1, tex="panel"))
    z = PLINTH
    if ground:
        z = site.shell(x0, y0, x1, y1, z, 1, ground - z, wall=site.RAW1, tex="panel", win_w=1.9, win_h=2.0, sill=0.1, n_open=0, pitch=2.6, seed=seed)
        n = max(1, n - 1)
    top = site.shell(x0, y0, x1, y1, z, n, FH, wall=wall, tex="panel", win_w=1.4, pitch=2.5, seed=seed + 1)
    site.yard(x0, y0, x1, y1, tex="panel", seed=seed)
    bld.crane(*crane_at, top + 5, jib=8 if face == "x" else 7.5, back=2.4)


def loggia9(stage=3):
    x0, y0, x1, y1, xi, yi, floors = 1.0, 1.0, 14.0, 14.0, 6.2, 6.2, 9
    wall, light = "#d2b480", "#dcd9ce"
    if stage < 3:
        n = floors if stage == 2 else 3
        box(x0, yi, 0, x1, y1, PLINTH, mat(site.RAW1, tex="panel"))
        box(xi, y0, 0, x1, yi, PLINTH, mat(site.RAW1, tex="panel"))
        site.shell(x0, yi, xi, y1, PLINTH, n, FH, wall=wall, tex="panel", win_w=1.4, pitch=2.5, seed=14)
        top = site.shell(xi, y0, x1, y1, PLINTH, n, FH, wall=wall, tex="panel", win_w=1.4, pitch=2.6, seed=13)
        site.yard(x0, y0, x1, y1, tex="panel", seed=13)
        bld.crane(3.4, 3.4, top + 5, jib=8, back=2.6)
        return
    top = PLINTH + floors * FH
    for a, b, c, d in ((x0, yi, x1, y1), (xi, y0, x1, yi)):
        box(a, b, 0, c, d, PLINTH - 0.01, mat("#66645e", tex="panel"))
        box(a, b, PLINTH, c, d, top, mat(wall, tex="panel"))
    joints(x0, y0, x1, y1, PLINTH, floors, 6, 6, "#92825e", t=0.05)
    B = (x1 - x0) / 6
    for face, w, a in (("x", x1, y0), ("y", y1, x0)):
        door = 3 if face == "x" else 2
        for i in range(6):
            c = a + (i + 0.5) * B
            if i in (1, 4):
                loggias(face, w, c, B - 0.1, PLINTH + FH, floors - 1, ("#94604a", "#8c5a46") if i == 1 else (light,), light, seed=i * 3 + (face == "y"))
                pane(face, w, c, 1.4, PLINTH + 0.8, 1.35, on=put)
                continue
            for f in range(floors):
                if i == door:
                    if f:
                        pane(face, w, c, 1.0, PLINTH + f * FH - 0.35, 1.0, on=put)
                else:
                    pane(face, w, c, 1.35, PLINTH + f * FH + 0.8, 1.4, on=put)
            if i == door:
                porch(face, w, c)
    # the roof: a parapet round the L, felt in strips, two lift houses
    par, cap = mat(light, tex="panel"), mat(bld.CAP, rough=0.6, metal=0.3, tex="metal")
    bld._roof[0] = "gravel"
    zt = bld.tar_roof(x0 + 0.3, yi + 0.3, x1 - 0.3, y1 - 0.3, top, seed=31)
    bld.tar_roof(xi + 0.3, y0 + 0.3, x1 - 0.3, yi + 0.3, top, seed=32)
    e = 0.3
    for a, b, c, d in ((x1 - e, y0, x1, y1), (x0, y1 - e, x1 - e, y1), (xi, y0, x1 - e, y0 + e), (xi, y0 + e, xi + e, yi + e),
                       (x0, yi, xi, yi + e), (x0, yi + e, x0 + e, y1 - e)):
        box(a, b, top, c, d, top + 0.7, par)
        box(a - 0.02, b - 0.02, top + 0.7, c + 0.02, d + 0.02, top + 0.77, cap)
    strip9 = mat(light, tex="panel")
    put("x", x1, y0, y1 + 0.1, top - 0.35, top + 0.5, 0, 0.1, strip9)
    put("y", y1, x0, x1, top - 0.35, top + 0.5, 0, 0.1, strip9)
    roofs.machine_room(8.6, 3.4, 11.8, 6.8, zt, 2.4, mat(wall, tex="panel"), seed=3)
    roofs.machine_room(3.2, 8.6, 6.4, 11.6, zt, 2.4, mat(wall, tex="panel"), seed=4)
    roof_kit(7.4, 8.2, 13.2, 13.2, zt, seed=8, n=4, masts=2)
    bld.yard(seed=12, trees=((15.2, 1.4, "lime", 9.0), (1.4, 15.2, "birch", 9.5)))


def slab5(stage=3):
    x0, y0, x1, y1, floors = SLAB5 + (5,)
    wall = "#bdbcb6"
    if stage < 3:
        return slab_site(stage, x0, y0, x1, y1, floors, wall, 21, crane_at=(1.4, 3.4))
    top = PLINTH + floors * FH
    box(x0, y0, 0, x1, y1, PLINTH - 0.01, mat("#62625e", tex="panel"))
    box(x0, y0, PLINTH, x1, y1, top, mat(wall, tex="panel"))
    joints(x0, y0, x1, y1, PLINTH, floors, 3, 6, "#7c7c76", t=0.07)
    B = (y1 - y0) / 6
    for i in range(6):
        c = y0 + (i + 0.5) * B
        for f in range(floors):
            z = PLINTH + f * FH
            if i in (1, 4):                                              # stairs: a dark strip of glass blocks over the door
                if f:
                    pane("x", x1, c, 1.1, z - 0.5, 1.9, bars=0, on=put)
            else:
                pane("x", x1, c, 1.5, z + 0.8, 1.4, on=put)
        if i in (1, 4):
            porch("x", x1, c)
    loggias("x", x1, y0 + 3 * B, 2 * B - 0.5, PLINTH + FH, floors - 1, ("#74869a", "#7e8fa0", "#6c7e92"), wall, seed=5, depth=0.9)
    w = (x1 - x0) / 3
    for f in range(floors):                                              # the end wall: blank panels, one row of small windows
        pane("y", y1, x0 + 1.5 * w, 1.0, PLINTH + f * FH + 0.8, 1.35, on=put)
    bld._roof[0] = "aluminium"
    zt = bld.flat_roof(x0, y0, x1, y1, top, m_wall=mat(wall, tex="panel"), h=0.55, seed=23)
    roof_kit(x0 + 0.8, y0 + 0.8, x1 - 0.8, y1 - 0.8, zt, seed=5, n=5, hatch=(8.0, 8.0), masts=2)
    bld.yard(seed=13, trees=((14.6, 7.6, "lime", 9.0), (1.2, 14.8, "poplar", 13.0), (14.9, 14.8, "birch", 9.0)),
             bushes=((14.0, 1.6, 0.7), (14.0, 13.0, 0.7)))


def shopslab(stage=3):
    x0, y0, x1, y1, floors = SHOPSLAB + (4,)
    wall, shop, ys = "#b9c1c5", 3.9, y1 + 1.6
    if stage < 3:
        return slab_site(stage, x0, y0, x1, y1, floors + 1, wall, 25, ground=shop, crane_at=(3.0, 1.6), face="y")
    top = shop + floors * FH
    box(x0, y0, 0, x1, y1, shop, mat("#7c7e7e", tex="panel"))
    box(x0, y0, shop, x1, y1, top, mat(wall, tex="panel"))
    white = mat("#d8d8d2", tex="panel")
    B = (x1 - x0) / 6
    for i in range(6):
        c = x0 + (i + 0.5) * B
        for f in range(floors):
            pane("y", y1, c, 1.7 if i in (0, 2, 3, 5) else 1.2, shop + f * FH + 0.8, 1.4, bars=2 if i in (0, 2, 3, 5) else 1, on=put)
    for f in range(floors + 1):                                          # white floor bands
        z = min(shop + f * FH, top - 0.2)
        put("y", y1, x0, x1, z - 0.14, z + 0.14, 0, 0.05, white)
        put("x", x1, y0, y1 + 0.05, z - 0.14, z + 0.14, 0, 0.05, white)
    for i in (1, 4):
        loggias("y", y1, x0 + (i + 0.5) * B, B - 0.3, shop + FH, floors - 1, ("#b09462", "#a68a58"), "#d8d8d2", seed=i + 2, depth=0.85)
    D = (y1 - y0) / 3
    for i in range(3):
        for f in range(floors):
            pane("x", x1, y0 + (i + 0.5) * D, 1.3, shop + f * FH + 0.8, 1.4, on=put)
    # the Gastronom: a glazed hall in front of the ground floor
    box(x0, y1, 0, x1, ys, 0.35, mat("#6c6c68", tex="panel"))
    box(x0 + 0.05, y1, 0.35, x1 - 0.05, ys - 0.05, shop - 0.75, mat("#4c4e50", tex="flat"))
    n = 5
    for i in range(n):
        w = (x1 - x0) / n
        pane("y", ys - 0.05, x0 + (i + 0.5) * w, w - 0.12, 0.4, 2.5, d=0.05, bars=1, on=put)
    pane("x", x1 - 0.05, (y1 + ys) / 2 - 0.05, ys - y1 - 0.2, 0.4, 2.5, d=0.05, bars=1, on=put)
    for i in range(3):
        pane("x", x1, y0 + (i + 0.5) * D, D - 0.5, 0.6, 2.2, d=0.08, bars=2, on=put)
    box(x0, y1, shop - 0.75, x1 + 0.25, ys + 0.35, shop - 0.05, mat("#c8c8c2", tex="panel"))
    box(x0 + 0.2, y1, shop - 0.05, x1 + 0.05, ys + 0.15, shop + 0.02, mat("#4c4945", tex="roof"))
    put("y", ys + 0.35, x1 - 9.2, x1 - 0.8, shop - 0.12, shop + 0.92, -0.12, 0.0, mat("#8c7444", tex="flat"))
    text("ГАСТРОНОМ", x1 - 1.1, ys + 0.35, shop + 0.05, 0.78, mat("#ece4d0", tex="flat"), face="y", width=7.8, depth=0.05)
    bld._roof[0] = "gravel"
    zt = bld.flat_roof(x0, y0, x1, y1, top, m_wall=mat(wall, tex="panel"), h=0.55, seed=27)
    roof_kit(x0 + 0.8, y0 + 0.8, x1 - 0.8, y1 - 0.8, zt, seed=9, n=5, hatch=(8.0, 7.6), masts=1)
    bld.yard(seed=14, trees=((14.6, 1.6, "lime", 9.0),), bushes=((12.4, 1.8, 0.7),))


# the plots under them: lots_spec.py uses the same outlines
SLAB5, SHOPSLAB = (3.4, 1.0, 12.4, 15.0), (1.0, 3.6, 15.0, 12.4)

KINDS = dict(panel=panel, low=low, shopblock=shopblock, loggia9=loggia9, slab5=slab5, shopslab=shopslab)


@site.apart
def build(kind, stage=3, snow=False):
    from models import climate_town
    before = set(bpy.data.objects)
    KINDS[kind](stage=stage)
    if snow:
        bpy.context.view_layer.update()
        climate_town.snowfall([o for o in bpy.data.objects if o not in before and o.type == "MESH" and
                               abs(max(v.co.z for v in o.data.vertices) - PLINTH) > 0.05])      # not between plinth and wall
