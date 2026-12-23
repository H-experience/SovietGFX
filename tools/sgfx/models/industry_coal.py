"""Coal mine (shakhta) and iron ore mine. Kinds register into models.industry.KINDS."""
import math
from kit import box, cyl, cone, gable, mat, text, rod, limb, ball
from models.industry import (kind, gkind, beam, pipe, lattice, wheel, ribbon_windows, windows_on, gate, flat_roof,
                             panel_wall, stack, slogan, fence, _speckle, _rand, TILE,
                             CONC, CONC_D, RAW, SILICATE, BRICK, RUST, RUST_D, STEEL, STEEL_D, ROOF, SHIFER, COAL,
                             RED, WHITE, DIRT)
from models.monuments import star

GALLERY_X = 12.0          # where the coal gallery crosses from the headframe tile into the plant tile


def gallery(y0, z0, y1, z1, x=GALLERY_X, w=2.2, h=2.2, wall=SHIFER):
    """An enclosed inclined conveyor gallery along +Y, corrugated sheet walls, a strip of windows."""
    beam((x, y0, z0), (x, y1, z1), w, h, mat(wall, tex="roof"))
    beam((x, y0, z0 + h), (x, y1, z1 + h), w + 0.3, 0.15, mat(ROOF, tex="roof"))
    beam((x, y0, z0 - 0.25), (x, y1, z1 - 0.25), w + 0.1, 0.25, mat(RUST_D, rough=0.7, tex="metal"))
    # small windows along the +X side
    n = max(1, int(abs(y1 - y0) / 1.6))
    for i in range(n):
        t = (i + 0.5) / n
        y, z = y0 + (y1 - y0) * t, z0 + (z1 - z0) * t
        box(x + w / 2, y - 0.3, z + 1.1, x + w / 2 + 0.05, y + 0.3, z + 1.6, mat("#3c4050", tex="flat"))


def trestle(x, y, z, w=2.0, m=None):
    m = m or mat(RUST_D, rough=0.7, metal=0.3, tex="metal")
    lattice(x - w / 2, y - 0.5, x + w / 2, y + 0.5, 0, z, m, t=0.1, step=2.2, faces="XY")


# ---------------------------------------------------------------- coal mine

@kind
def coal_headframe(frame=0, ore=False):
    """Shaft head: brick shaft building, steel headframe with two sheave wheels and back-leg struts,
    the coal gallery leaving towards +Y. frame 0..2 turns the wheels (animation)."""
    wall = BRICK if not ore else "#9c5c44"
    # shaft building (x 7.5..16, y 0.5..9)
    x0, y0, x1, y1 = 8.0, 0.5, 15.6, 8.8
    box(x0, y0, 0, x1, y1, 0.6, mat(CONC_D, tex="panel"))
    box(x0, y0, 0.6, x1, y1, 7.5, mat(wall, tex="brick"))
    box(x0 - 0.2, y0 - 0.2, 7.5, x1 + 0.2, y1 + 0.2, 7.9, mat(CONC, tex="panel"))
    box(x0, y0, 7.9, x1, y1, 8.0, mat(ROOF, tex="roof"))
    ribbon_windows("x", x0, y0, x1, y1, 4.6, 2.0, u0=1.4, u1=5.0)
    ribbon_windows("y", x0, y0, x1, y1, 4.6, 2.0, u0=9.0, u1=14.8)
    gate("x", x1, y1, 7.0, 0.6, 2.6, 3.2)
    windows_on("y", x0, y0, x1, y1, 1.6, 1, 3, w=0.9, h=1.4, pitch=2.2, u0=8.8, u1=14.8)
    # the headframe: four-post tower over the shaft, braced
    st = mat(RUST if ore else "#5c5248", rough=0.6, metal=0.4, tex="metal")
    tx0, ty0, tx1, ty1 = 9.4, 2.4, 12.2, 6.8
    top = 19.0
    lattice(tx0, ty0, tx1, ty1, 8.0, top, st, t=0.16, step=2.75, faces="xyXY")
    box(tx0 - 0.3, ty0 - 0.3, top, tx1 + 0.3, ty1 + 0.3, top + 0.4, st)        # sheave platform
    # back legs: two struts from the platform down to the ground at +X
    for y in (ty0 + 0.2, ty1 - 0.2):
        limb((tx1, y, top), (15.3, y, 0.6), 0.28, 0.28, st, n=6, smooth=False)
        for k in range(1, 4):
            t = k / 4
            p = (tx1 + (15.3 - tx1) * t, y, top + (0.6 - top) * t)
            rod(p[0], ty0 + 0.2, p[2], p[0], ty1 - 0.2, p[2], 0.07, st)
    # handrail on the platform
    for y in (ty0 - 0.3, ty1 + 0.3):
        box(tx0 - 0.3, y - 0.03, top + 1.0, tx1 + 0.3, y + 0.03, top + 1.06, mat(STEEL_D, tex="flat"))
    # two sheave wheels side by side, in planes y = const; they turn in opposite directions
    wm = mat("#3c3a38", rough=0.5, metal=0.6, tex="metal")
    a = frame * math.radians(20)
    for k, y in enumerate((ty0 + 1.0, ty1 - 1.0)):
        wheel((tx0 + (tx1 - tx0) / 2, y, top + 2.0), 1.9, wm, plane="y", angle=a if k == 0 else -a, spokes=6, t=0.14)
    # winding ropes going down to the +X (to the winding house beyond the tile)
    for y in (ty0 + 1.0, ty1 - 1.0):
        rod(tx0 + (tx1 - tx0) / 2 + 1.9, y, top + 2.0, 16.0, y, 7.0, 0.03, mat("#202020", tex="flat"))
    # red star on the platform front
    star(tx1 + 0.35, (ty0 + ty1) / 2, top - 1.0, 0.9, mat(RED, tex="flat"), face="x")
    # gallery to the plant on the next tile (+Y)
    gy, gz = y1, 6.0
    gallery(gy - 0.5, gz, TILE + 0.3, 9.0)
    trestle(GALLERY_X, 13.0, gz + (9.0 - gz) * (13.0 - gy) / (TILE - gy))


@kind
def coal_plant(ore=False):
    """Coal preparation plant (obogatitelnaya fabrika): tall stepped hall, the gallery from the shaft
    comes in from -Y high up; a loading bunker over a road on the +X side."""
    wall = SILICATE
    x0, y0, x1, y1 = 1.5, 2.5, 15.5, 10.8
    # main tall block at the back (where the gallery arrives), lower annex in front
    panel_wall(10.0, y0, x1, y1, 0, 15.0, wall=CONC, ph=1.2, pw=5.0)
    box(x0, y0, 0, 10.0, y1, 9.5, mat(wall, tex="brick"))
    flat_roof(x0, y0, 10.0, y1, 9.5)
    flat_roof(10.0, y0, x1, y1, 15.0)
    ribbon_windows("y", x0, y0, x1, y1, 5.5, 2.6, u0=2.2, u1=9.4)
    ribbon_windows("y", x0, y0, x1, y1, 1.6, 2.0, u0=2.2, u1=9.4)
    ribbon_windows("y", x0, y0, x1, y1, 10.5, 2.6, u0=10.6, u1=15.0)
    ribbon_windows("y", x0, y0, x1, y1, 4.0, 3.5, u0=10.6, u1=15.0)
    ribbon_windows("x", x0, y0, x1, y1, 10.5, 2.6, u0=3.2, u1=10.2)
    ribbon_windows("x", x0, y0, x1, y1, 4.0, 3.5, u0=3.2, u1=10.2)
    # dust and soot streaks on the tall block
    for u in (11.5, 13.6):
        box(u - 0.4, y1, 6.0, u + 0.4, y1 + 0.04, 15.0, mat("#4c4a46", tex="flat"))
    # the gallery arriving from the headframe tile
    from models.industry_coal import gallery as g
    g(-0.3, 9.0, y0 + 0.1, 9.4)
    # roof kit: vents, a small penthouse, a slogan board on the low roof
    box(11.0, 4.0, 15.0, 13.5, 7.0, 17.0, mat(SHIFER, tex="roof"))
    for (vx, vy) in ((3.0, 4.0), (6.0, 8.0)):
        cyl(vx, vy, 9.5, 11.0, 0.45, mat(STEEL, metal=0.4))
    slogan("СЛАВА ШАХТЁРАМ!", "y", 0, y1, 2.2, 9.4, 8.0, h=1.2)
    # loading bunker on stilts at the +Y end over the loading road
    bm = mat(RUST_D, rough=0.7, metal=0.3, tex="metal")
    for (px, py) in ((4.0, 12.0), (8.0, 12.0), (4.0, 15.2), (8.0, 15.2)):
        box(px - 0.2, py - 0.2, 0, px + 0.2, py + 0.2, 5.0, mat(CONC_D, tex="panel"))
    box(3.6, 11.6, 5.0, 8.4, 15.6, 7.6, mat("#5c5a54", tex="metal"))
    # hopper funnel
    for (px, py) in ((5.0, 13.6), (7.2, 13.6)):
        cone(px, py, 4.0, 5.0, 0.8, bm, n=8)
    beam((6.0, y1, 8.0), (6.0, 11.7, 7.6), 1.6, 1.4, mat(SHIFER, tex="roof"))


@kind
def coal_abk(ore=False):
    """Main ventilation fan station (gfx 3; OpenTTD places two or three per mine, and real mines do run
    a working and a standby fan): a low brick fan house, the big steel fan drift from the shaft, the
    diffuser stack angled up and away, the reversing doors, a transformer in its fence. Nothing on it
    is unique, so the pair reads as plant, not as two identical offices."""
    x0, y0, x1, y1 = 5.0, 4.6, 12.6, 9.6
    bm = mat("#b44c2c", tex="brick")          # saturated so the brick stays red in 8bpp
    box(x0, y0, 0, x1, y1, 0.5, mat(CONC_D, tex="panel"))
    box(x0, y0, 0.5, x1, y1, 5.2, bm)
    gable(x0 - 0.2, y0 - 0.2, x1 + 0.2, y1 + 0.2, 5.2, 1.4, mat(SHIFER, tex="roof"), along="x", over=0.1)
    windows_on("x", x0, y0, x1, y1, 1.6, 1, 3.0, w=1.2, h=1.8, pitch=2.2)
    windows_on("y", x0, y0, x1, y1, 1.6, 1, 3.0, w=1.2, h=1.8, pitch=2.4, u0=x0 + 0.6, u1=x1 - 2.4)
    box(x1 - 2.0, y1, 0.5, x1 - 0.8, y1 + 0.06, 2.8, mat("#5c3c20"))
    # the fan drift: a square steel duct from the shaft side (-X) into the fan casing
    sm = mat("#6c7078", rough=0.6, metal=0.4, tex="metal")
    box(3.6, 10.0, 0, 9.0, 12.6, 2.6, sm)
    for xx in (4.4, 6.2, 8.0):
        box(xx, 9.95, 0, xx + 0.18, 12.65, 2.7, mat(STEEL_D, metal=0.4))
    cyl(10.2, 11.3, 0, 3.6, 1.7, sm, n=18)                         # fan casing
    cyl(10.2, 11.3, 3.6, 3.8, 1.8, mat(STEEL_D, metal=0.4), n=18)
    # the diffuser (evase): a widening stack leaning out to +X
    limb((10.6, 11.3, 3.6), (12.4, 11.3, 8.2), 1.3, 1.9, mat("#9a5228", rough=0.7, metal=0.3, tex="metal"), n=16, smooth=False)
    # transformer on its plinth with a mesh fence
    box(5.4, 1.4, 0, 7.6, 3.4, 0.4, mat(CONC, tex="panel"))
    box(5.8, 1.8, 0.4, 7.2, 3.0, 2.0, mat("#5c6c58", metal=0.3, tex="metal"))
    for k in range(3):
        cyl(6.0 + k * 0.5, 2.4, 2.0, 2.8, 0.1, mat("#c8c0a8"), n=6)


def heap(x, y, r, h, m, seed=0, n=18, sx=1.0, sy=1.0):
    """A rough conical pile (coal, ore, spoil)."""
    rnd = _rand(seed + 5)
    verts = [(x, y, h)]
    rings = 4
    for i in range(1, rings + 1):
        rr = r * i / rings
        zz = h * (1 - (i / rings) ** 1.4)
        for j in range(n):
            a = 2 * math.pi * j / n
            jit = 1.0 + (rnd() - 0.5) * 0.25
            verts.append((x + rr * jit * sx * math.cos(a), y + rr * jit * sy * math.sin(a), max(0.0, zz * (0.85 + rnd() * 0.3)) if i < rings else 0.0))
    faces = [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)]
    for i in range(rings - 1):
        for j in range(n):
            a, b = 1 + i * n + j, 1 + i * n + (j + 1) % n
            faces.append((a, a + n, b + n, b))
    from kit import mesh
    ob = mesh(verts, faces, m, "heap")
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def _tones(c, k=(0.8, 1.0, 1.16)):
    r, g, b = (int(c[i:i + 2], 16) for i in (1, 3, 5))
    return ["#%02x%02x%02x" % tuple(min(255, int(v * f)) for v in (r, g, b)) for f in k]


def stockpile(x, y, r, h, col, seed=0, sx=1.0, sy=1.0, top=0.25, n=40, rings=12, lumps=40, rough=0.85, metal=0.0):
    """A real bulk stockpile (coal, ore, spoil, slag): an angle-of-repose heap with a slumped, lobed
    outline, a flattened top (top = plateau fraction), faceted crumbly faces in three tones of col
    (finer and darker at the foot), scattered lumps on the slopes and a spill apron round the foot."""
    import bpy
    from kit import mesh
    rnd = _rand(seed * 31 + 7)
    tones = [mat(c, rough=rough, metal=metal, tex="roof") for c in _tones(col)]
    ph = [rnd() * 6.283 for _ in range(4)]

    def lobe(a):                                     # low-frequency outline wobble
        return 1.0 + 0.09 * math.sin(2 * a + ph[0]) + 0.06 * math.sin(3 * a + ph[1]) + 0.04 * math.sin(5 * a + ph[2])

    def prof(f):                                     # height at radius fraction f (0 = axis, 1 = foot)
        if f <= top:
            return h * (1.0 - 0.06 * f / max(top, 1e-3))
        t = (f - top) / (1 - top)
        return h * 0.94 * (1 - t) ** 1.12
    verts = []
    for i in range(rings + 1):
        f = i / rings
        for j in range(n):
            a = 2 * math.pi * (j + (0.5 if i % 2 else 0.0)) / n
            jr = 1.0 + (rnd() - 0.5) * 0.05 if 0 < i < rings else 1.0
            rr = r * f * jr * lobe(a)
            zz = prof(f) + (rnd() - 0.5) * 0.12 if i < rings else 0.0
            verts.append((x + rr * sx * math.cos(a), y + rr * sy * math.sin(a), max(0.0, zz)))
    faces, fmat = [], []
    for i in range(rings):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            c, d = a + n, b + n
            faces.append((a, c, d) if i % 2 == 0 else (a, c, b))
            faces.append((a, d, b) if i % 2 == 0 else (b, c, d))
            for _ in range(2):
                v = rnd()
                lo = i / rings
                fmat.append(0 if v < 0.15 + 0.4 * lo else (2 if v > 0.82 - 0.25 * (1 - lo) else 1))
    ob = mesh(verts, faces, tones[1], "stockpile")
    ob.data.materials.clear()
    for t in tones:
        ob.data.materials.append(t)
    for p_, k in zip(ob.data.polygons, fmat):
        p_.material_index = k
    # lumps tumbled down the slopes, more near the foot
    for k in range(lumps):
        a = rnd() * 2 * math.pi
        f = 0.35 + 0.6 * rnd() ** 0.7
        rr = r * f * lobe(a)
        lx, ly = x + rr * sx * math.cos(a), y + rr * sy * math.sin(a)
        lz = prof(f)
        s_ = 0.1 + rnd() ** 2 * 0.28
        ball(lx, ly, lz + s_ * 0.2, s_, tones[int(rnd() * 3)], sx=1.0 + rnd() * 0.6, sy=0.8 + rnd() * 0.5, sz=0.6, n=6)
    # spill apron: fines spread round the foot
    for k in range(28):
        a = 2 * math.pi * (k + rnd() * 0.7) / 28
        rr = r * (0.98 + rnd() * 0.14) * lobe(a)
        cx, cy = x + rr * sx * math.cos(a), y + rr * sy * math.sin(a)
        e = 0.15 + rnd() * 0.35
        ball(cx, cy, 0.0, e, tones[0], sx=1.0 + rnd(), sy=0.7 + rnd() * 0.6, sz=0.15, n=6)
    return ob


@gkind
def coal_yard(v=0, ore=False):
    """Coal (or ore) stockyard ground: blackened dirt, real stockpiles, a bulldozer, a lorry."""
    from models.industry import ground
    ground(style="ore" if ore else "coal", seed=11 + v)
    col = "#7c4434" if ore else "#202022"
    kw = dict(rough=0.8 if ore else 0.45, metal=0.0 if ore else 0.15)
    if v == 0:          # one long windrow along y, flat-topped from the stacker
        stockpile(8.0, 8.0, 6.8, 3.2, col, seed=1, sx=0.7, sy=1.12, top=0.35, **kw)
    elif v == 1:        # two piles
        stockpile(5.0, 6.0, 4.4, 2.8, col, seed=2, **kw)
        stockpile(11.0, 11.0, 4.2, 2.5, col, seed=3, top=0.15, **kw)
        from models.industry_vehicles import put, lorry
        put(lorry, 13.4, 3.8, 0.0, 90.0, scale=0.9, cab="zil130", body="tipper", col="#3c5c7c",
            load="ore" if ore else "coal")
    else:               # a pile being dozed and the cleared floor with a T-130 dozer
        stockpile(5.5, 9.0, 4.8, 3.0, col, seed=4, sy=1.2, top=0.3, **kw)
        from models.industry_vehicles import put, dozer
        put(dozer, 12.0, 4.8, 0.0, 0.0)
        for k in range(3):                         # dozer blade scrapes on the floor
            box(9.0 + k * 0.4, 3.6, 0.0, 15.0, 3.7 + k * 0.05, 0.007, mat("#3c3834" if not ore else "#5c3428", tex="roof"))
    # flagpole with a red flag
    box(14.5, 3.0, 0, 14.6, 3.1, 8.0, mat(STEEL, metal=0.5))
    box(14.5, 3.1, 6.6, 14.56, 5.0, 7.9, mat(RED, tex="flat"))
