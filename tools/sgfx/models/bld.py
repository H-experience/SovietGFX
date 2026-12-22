"""Soviet town buildings. build(kind=..., stage=1|2|3, **options); stage 3 is finished.

Everything sits on a 16 x 16 m tile with (0, 0) at the north corner. Colours are picked
close to DOS palette entries so they survive the conversion to 8 bit.
"""
import kit
from kit import box, cyl, cone, gable, hip, mat, windows, bands, text, rod, ball

CONCRETE, RAW, HOLE = "#a8a8a8", "#949494", "#242424"
GLASS, GLASS2 = "#40405c", "#505074"
CRANE = "#fcd000"


def glz(c):
    """Window glass, or a dark hole while the building is going up."""
    return mat(c, tex="flat") if c == HOLE else mat(c, rough=0.1, tex="glass")


def crane(x, y, top, jib_dir="y", jib=9.0):
    m = mat(CRANE)
    box(x - 0.45, y - 0.45, 0, x + 0.45, y + 0.45, top, m)
    if jib_dir == "y":
        box(x - 0.35, y - 3.0, top, x + 0.35, y + jib, top + 0.8, m)
        box(x - 0.8, y - 3.0, top - 1.2, x + 0.8, y - 1.5, top, mat("#585858"))
    else:
        box(x - 3.0, y - 0.35, top, x + jib, y + 0.35, top + 0.8, m)
    box(x - 0.6, y - 0.6, top + 0.8, x + 0.6, y + 0.6, top + 2.2, m)


def slab_block(x0, y0, x1, y1, floors, fh, wall, joint, glass=GLASS, stage=3, balconies=(), balc="#8c4c40",
               plinth="#686868", roof="#585858", machine=True, pitch=3.0, vjoints=True, win_w=1.4, crane_at=None):
    """A prefabricated panel block (Khrushchyovka, 9- or 12-storey)."""
    built = floors if stage >= 2 else max(1, floors // 4)
    w = mat(wall, tex="panel") if stage == 3 else mat(RAW, tex="panel")
    box(x0, y0, 0, x1, y1, 0.9, mat(plinth))
    top = 0.9 + built * fh
    box(x0, y0, 0.9, x1, y1, top, w)
    windows(x0, y0, x1, y1, 0.9, built, fh, glz(glass if stage == 3 else HOLE), w=win_w, h=1.45, sill=0.75, pitch=pitch)
    if stage == 3:
        bands(x0, y0, x1, y1, 0.9, built, fh, mat(joint), t=0.18, out=0.04)
        if vjoints:
            for face in ("x", "y"):
                a, b = (y0, y1) if face == "x" else (x0, x1)
                n = max(1, int((b - a) / pitch))
                for i in range(1, n):
                    c = a + (b - a) * i / n
                    if face == "x":
                        box(x1, c - 0.08, 0.9, x1 + 0.04, c + 0.08, top, mat(joint))
                    else:
                        box(c - 0.08, y1, 0.9, c + 0.08, y1 + 0.04, top, mat(joint))
        for (face, c) in balconies:          # stacked loggias: (face, centre along that face)
            for fl in range(1, built):
                lived_in_balcony(face, c, 0.9 + fl * fh, x1 if face == "x" else y1, balc, seed=fl * 7 + int(c * 3))
        clutter(x0, y0, x1, y1, 0.9, built, fh, pitch)
        box(x0, y0, top, x1, y1, top + 0.5, mat(joint))                  # parapet
        box(x0 + 0.3, y0 + 0.3, top, x1 - 0.3, y1 - 0.3, top + 0.35, mat(roof, tex="roof"))
        if machine:
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2
            box(mx - 1.6, my - 2.0, top, mx + 1.6, my + 2.0, top + 2.4, mat(wall, tex="panel"))
            box(mx - 1.7, my - 2.1, top + 2.4, mx + 1.7, my + 2.1, top + 2.6, mat(joint))
        # entrance canopies on the +X side
        n = max(1, int((y1 - y0) / 7))
        for i in range(n):
            c = y0 + (y1 - y0) * (i + 0.5) / n
            box(x1, c - 1.0, 0.9, x1 + 0.05, c + 1.0, 3.0, mat("#5c3c20"))
            box(x1, c - 1.3, 3.0, x1 + 1.4, c + 1.3, 3.25, mat(CONCRETE))
    elif stage == 2:
        box(x0, y0, top, x1, y1, top + 0.3, mat(RAW))
    if stage < 3 and crane_at:
        crane(crane_at[0], crane_at[1], top + 5, jib=8)


def _rnd(seed, n):
    """A fixed pseudo-random choice 0..n-1, so every render of a sprite looks the same."""
    return (seed * 2654435761 >> 7) % n


def _on(face, wall, a0, a1, z0, z1, d0, d1, m):
    """A box on a visible wall: face "x" (wall at x = wall, a runs along y) or "y" (wall at y = wall)."""
    if face == "x":
        return box(wall + d0, a0, z0, wall + d1, a1, z1, m)
    return box(a0, wall + d0, z0, a1, wall + d1, z1, m)


def lived_in_balcony(face, c, z, wall, balc, seed):
    """One balcony of a panel block as people really left it: open with laundry, glazed in by the
    owners (white or brown frames), or boarded up; with a rust streak running down from the slab."""
    style = _rnd(seed, 5)
    _on(face, wall, c - 1.4, c + 1.4, z - 0.1, z + 0.05, 0, 1.1, mat(CONCRETE, tex="panel"))
    _on(face, wall, c - 0.15, c + 0.15, z - 1.6 - _rnd(seed + 1, 3) * 0.5, z - 0.1, 1.08, 1.12,
        mat("#6c4c34", tex="flat"))                                        # rust from the drain
    if style in (0, 1):                                                    # open: parapet panel
        _on(face, wall, c - 1.4, c + 1.4, z, z + 1.0, 1.0, 1.15, mat(balc, tex="panel"))
        if style == 0:                                                     # laundry on a line
            for k in range(3):
                u = c - 0.9 + k * 0.7
                cloth = ("#d8d4cc", "#7c8ca4", "#a85c4c")[_rnd(seed + k, 3)]
                _on(face, wall, u, u + 0.45, z + 1.3, z + 1.9, 0.8, 0.85, mat(cloth, tex="flat"))
    else:                                                                  # glazed in by the owners
        frame = mat(("#e0dcd4", "#6c4c34", "#8c8c88")[style - 2], tex="flat")
        _on(face, wall, c - 1.4, c + 1.4, z, z + 1.0, 1.0, 1.15,
            mat(balc, tex="panel") if style != 4 else mat("#7c7c70", tex="wood"))
        _on(face, wall, c - 1.4, c + 1.4, z + 1.0, z + 2.4, 1.0, 1.1, glz(GLASS2))
        for k in range(5):
            u = c - 1.4 + k * 0.7
            _on(face, wall, u - 0.04, u + 0.04, z + 1.0, z + 2.4, 1.1, 1.14, frame)
        _on(face, wall, c - 1.45, c + 1.45, z + 2.4, z + 2.55, 1.0, 1.2, frame)


def clutter(x0, y0, x1, y1, z0, floors, fh, pitch):
    """Satellite dishes and air conditioners hung under random windows."""
    for face, (a, b), wall in (("x", (y0, y1), x1), ("y", (x0, x1), y1)):
        n = max(1, int((b - a) / pitch))
        for fl in range(1, floors):
            for i in range(n):
                seed = fl * 31 + i * 17 + (5 if face == "x" else 0)
                c = a + (b - a) * (i + 0.5) / n
                z = z0 + fl * fh
                pick = _rnd(seed, 11)
                if pick == 0:                                              # dish
                    p = (wall + 0.35, c + 0.6, z + 0.3) if face == "x" else (c + 0.6, wall + 0.35, z + 0.3)
                    ball(*p, 0.32, mat("#c8c8c4", rough=0.5), sx=0.35 if face == "x" else 1,
                         sy=1 if face == "x" else 0.35, n=10)
                elif pick == 1:                                            # air conditioner
                    _on(face, wall, c - 0.4, c + 0.4, z + 0.05, z + 0.55, 0, 0.35, mat("#e4e4e0"))


def khrushchyovka(stage=3, wall="#a8a8a4", joint="#787878"):
    slab_block(3.0, 1.5, 12.5, 14.5, 5, 2.7, wall, joint, stage=stage, balconies=(("y", 6.0),), balc="#7c8898",
               machine=False, roof="#686868", crane_at=(1.5, 1.5))


def panel9(stage=3):
    slab_block(3.0, 1.0, 13.0, 15.0, 9, 2.7, "#b4b0a4", "#808078", stage=stage,
               balconies=(("y", 5.0), ("y", 11.0), ("x", 8.0)), balc="#8c6058", crane_at=(1.2, 1.2))
    if stage == 3:
        roof_slogan("СЛАВА ТРУДУ!", 12.0, 1.8, 14.2, 0.9 + 9 * 2.7 + 0.5)


def panel12(stage=3):
    slab_block(3.0, 3.0, 13.0, 13.0, 12, 2.65, "#bcbcb8", "#68788c", stage=stage,
               balconies=(("y", 5.5), ("y", 10.5), ("x", 8.0)), balc="#3c5888", crane_at=(1.2, 1.2))


def brick_tower(stage=3):
    """A 1960s-70s tower of yellow-brown brick with white loggias."""
    x0, y0, x1, y1, fh = 3.5, 3.5, 12.5, 12.5, 2.8
    floors = 11
    built = floors if stage >= 2 else 3
    box(x0, y0, 0, x1, y1, 1.0, mat("#686868"))
    top = 1.0 + built * fh
    box(x0, y0, 1.0, x1, y1, top, mat("#b8946c", tex="brick") if stage == 3 else mat(RAW, tex="panel"))
    windows(x0, y0, x1, y1, 1.0, built, fh, glz(GLASS if stage == 3 else HOLE), w=1.3, h=1.5, sill=0.8, pitch=2.9,
            frame=mat("#e8e0d0") if stage == 3 else None)
    if stage == 3:
        for fl in range(1, built):
            z = 1.0 + fl * fh
            for c in (5.5, 10.5):
                box(c - 1.3, y1, z - 0.1, c + 1.3, y1 + 1.0, z + 0.05, mat("#e8e0d0"))
                box(c - 1.3, y1 + 0.9, z, c + 1.3, y1 + 1.05, z + 0.95, mat("#e8e0d0"))
            box(x1, 7.0, z - 0.1, x1 + 1.0, 9.0, z + 0.05, mat("#e8e0d0"))
            box(x1 + 0.9, 7.0, z, x1 + 1.05, 9.0, z + 0.95, mat("#e8e0d0"))
        box(x0, y0, top, x1, y1, top + 0.6, mat("#e8e0d0"))
        box(x0 + 0.3, y0 + 0.3, top, x1 - 0.3, y1 - 0.3, top + 0.45, mat("#585858", tex="roof"))
        box(6.5, 6.5, top, 9.5, 9.5, top + 2.6, mat("#b8946c", tex="brick"))
        box(x1, 7.2, 1.0, x1 + 1.6, 8.8, 3.3, mat("#e8e0d0"))
    else:
        crane(1.2, 1.2, top + 5)


def stalin_spire(stage=3, ox=-1.0):
    """Stalinist high-rise: podium, stepped tower, spire with a ruby star. The town's landmark: it sits in
    the church slot, which OpenTTD builds once per town. ox shifts it along x to fit the house table."""
    cream, base, trim = "#dcc8a0", "#a08058", "#f4ecd8"
    X = lambda v: v + ox
    # podium, 4 floors
    pz = 13.0
    box(X(2.5), 1.0, 0, X(14.5), 15.0, 3.2, mat(base if stage == 3 else RAW))
    box(X(2.5), 1.0, 3.2, X(14.5), 15.0, pz, mat(cream, tex="plaster") if stage == 3 else mat(RAW, tex="panel"))
    windows(X(2.5), 1.0, X(14.5), 15.0, 3.2, 3, 3.2, glz(GLASS if stage == 3 else HOLE), w=1.1, h=1.9, sill=0.7, pitch=2.4,
            frame=mat(trim) if stage == 3 else None)
    if stage == 3:
        box(X(2.4), 0.9, pz, X(14.6), 15.1, pz + 0.7, mat(trim))
    if stage == 1:
        crane(X(1.8), 1.2, pz + 5, jib=7)
        return
    # tower body
    tz = pz + 18.0
    box(X(5.5), 4.0, pz, X(11.5), 12.0, tz, mat(cream, tex="plaster") if stage == 3 else mat(RAW, tex="panel"))
    windows(X(5.5), 4.0, X(11.5), 12.0, pz, 6, 3.0, glz(GLASS if stage == 3 else HOLE), w=1.0, h=1.7, sill=0.7, pitch=2.0)
    if stage == 2:
        crane(X(1.8), 1.2, tz + 4, jib=7)
        return
    for zz in (pz + 9.0, tz):
        box(X(5.4), 3.9, zz, X(11.6), 12.1, zz + 0.5, mat(trim))
    # corner pinnacles and the stepped top
    for (cx, cy) in ((X(5.9), 4.4), (X(11.1), 4.4), (X(5.9), 11.6), (X(11.1), 11.6)):
        box(cx - 0.56, cy - 0.56, tz, cx + 0.56, cy + 0.56, tz + 2.2, mat(trim))
        cone(cx, cy, tz + 2.2, tz + 3.6, 0.5, mat(trim), n=4)
    box(X(6.8), 5.3, tz, X(10.2), 10.7, tz + 4.5, mat(cream, tex="plaster"))
    windows(X(6.8), 5.3, X(10.2), 10.7, tz, 1, 4.5, glz(GLASS), w=0.8, h=2.5, sill=1.0, pitch=1.7)
    box(X(6.7), 5.2, tz + 4.5, X(10.3), 10.8, tz + 5.0, mat(trim))
    box(X(7.6), 7.1, tz + 5.0, X(9.4), 8.9, tz + 7.0, mat(cream))
    cone(X(8.5), 8.0, tz + 7.0, tz + 16.0, 0.9, mat("#d49c20", rough=0.35, metal=0.7, tex="metal"), n=8)
    from models.monuments import star
    star(X(8.5), 8.0, tz + 16.9, 1.0, mat("#d01818", rough=0.2, emit=0.4, tex="flat"), depth=0.35)   # ruby star


def stalin_house(stage=3):
    """Two-storey stucco house with pilasters and a hipped metal roof (1950s)."""
    x0, y0, x1, y1 = 3.0, 3.0, 13.0, 13.0
    box(x0, y0, 0, x1, y1, 0.8, mat("#7c6848"))
    box(x0, y0, 0.8, x1, y1, 7.2, mat("#d8b868", tex="plaster"))
    windows(x0, y0, x1, y1, 0.8, 2, 3.2, glz(GLASS), w=1.1, h=1.7, sill=0.8, pitch=2.5, frame=mat("#f4ecd8"))
    for c in (x0 + 0.2, x1 - 0.2):
        box(c - 0.25, y1, 0.8, c + 0.25, y1 + 0.15, 7.2, mat("#f4ecd8"))
    for c in (y0 + 0.2, y1 - 0.2):
        box(x1, c - 0.25, 0.8, x1 + 0.15, c + 0.25, 7.2, mat("#f4ecd8"))
    box(x0 - 0.2, y0 - 0.2, 7.2, x1 + 0.2, y1 + 0.2, 7.6, mat("#f4ecd8"))
    hip(x0, y0, x1, y1, 7.6, 3.2, mat("#687c4c", rough=0.6, tex="metal"), over=0.3)
    box(x1, 6.8, 0.8, x1 + 1.8, 9.2, 3.6, mat("#f4ecd8"))          # porch
    box(x1 + 0.1, 7.3, 0.8, x1 + 0.2, 8.7, 2.9, mat("#5c3c20"))


IZBA = {  # roof, trim, wall
    "a": ("#a04838", "#f4ecd8", "#74581c"),
    "b": ("#50683c", "#5890e8", "#684018"),
    "c": ("#747474", "#f4ecd8", "#7c542c"),
    "d": ("#3c5830", "#e8d8b0", "#603c08"),
    "e": ("#8c4c40", "#80c4fc", "#74581c"),
}


def izba(v="a", x0=4.0, y0=4.0, x1=11.5, y1=12.0, wall_h=3.4, porch=True, fence=True, stage=3):
    roof, trim, wall = IZBA[v]
    built = wall_h if stage >= 2 else 1.1
    box(x0, y0, 0, x1, y1, 0.5, mat("#686868"))
    box(x0, y0, 0.5, x1, y1, 0.5 + built, mat(wall, tex="wood"))
    for z in (1.2, 2.0, 2.8):                     # log courses
        if z < built:
            box(x1, y0, 0.5 + z, x1 + 0.06, y1, 0.5 + z + 0.12, mat("#4c2810"))
            box(x0, y1, 0.5 + z, x1, y1 + 0.06, 0.5 + z + 0.12, mat("#4c2810"))
    for cx, cy in ((x1, y1), (x1, y0), (x0, y1)):  # log ends at the corners
        box(cx - 0.3, cy - 0.3, 0.5, cx + 0.3, cy + 0.3, 0.5 + built, mat("#9c6010"))
    top = 0.5 + wall_h
    if stage >= 2:
        # three windows with carved frames on the street gable (+X), two on the long side
        for c in (y0 + 1.6, (y0 + y1) / 2, y1 - 1.6):
            box(x1, c - 0.75, 1.5, x1 + 0.12, c + 0.75, 3.3, mat(trim))
            box(x1, c - 0.5, 1.7, x1 + 0.2, c + 0.5, 3.0, glz(GLASS2 if stage == 3 else HOLE))
            box(x1, c - 0.9, 3.3, x1 + 0.18, c + 0.9, 3.6, mat(trim))
        for c in (x0 + 2.0, x1 - 2.0):
            box(c - 0.75, y1, 1.5, c + 0.75, y1 + 0.12, 3.3, mat(trim))
            box(c - 0.5, y1, 1.7, c + 0.5, y1 + 0.2, 3.0, glz(GLASS2 if stage == 3 else HOLE))
    if stage == 3:
        gable(x0, y0, x1, y1, top, 3.0, mat(roof, tex="roof"), along="x", over=0.5)
        # gable board and attic window
        box(x1 + 0.4, (y0 + y1) / 2 - 0.4, top + 0.6, x1 + 0.55, (y0 + y1) / 2 + 0.4, top + 1.6, mat(trim))
        box(x0 + 1.5, y0 + 1.5, top + 1.5, x0 + 2.2, y0 + 2.2, top + 4.0, mat("#a85c4c"))   # chimney
        if porch:
            box(x1 - 3.5, y1, 0.3, x1 - 1.0, y1 + 1.8, 0.6, mat("#7c542c"))
            box(x1 - 3.5, y1, 2.9, x1 - 1.0, y1 + 1.9, 3.1, mat(roof))
            for c in (x1 - 3.4, x1 - 1.1):
                box(c - 0.1, y1 + 1.6, 0.6, c + 0.1, y1 + 1.8, 2.9, mat("#7c542c"))
        if fence:
            for i in range(14):
                c = 0.6 + i * 1.1
                box(15.3, c, 0, 15.5, c + 0.6, 1.3, mat("#7c6848"))
            box(15.3, 0.5, 0.6, 15.45, 15.6, 0.75, mat("#68502c"))
    elif stage == 2:
        for i in range(6):                                  # bare rafters
            c = x0 + (x1 - x0) * i / 5
            gable(c - 0.12, y0, c + 0.12, y1, top, 3.0, mat("#b8a078"), along="x", over=0.3)


def village(k="long", stage=3):
    kind = k
    if kind == "long":            # long one-storey house of white silicate brick
        x0, y0, x1, y1 = 5.0, 2.0, 12.0, 14.0
        h = 3.4 if stage >= 2 else 1.0
        box(x0, y0, 0, x1, y1, 0.5, mat("#686868"))
        box(x0, y0, 0.5, x1, y1, 0.5 + h, mat("#d4d0c4", tex="brick") if stage == 3 else mat(RAW, tex="panel"))
        if stage >= 2:
            windows(x0, y0, x1, y1, 0.5, 1, 3.4, glz(GLASS if stage == 3 else HOLE), w=1.2, h=1.5, sill=0.9, pitch=3.0,
                    frame=mat("#5c9c34") if stage == 3 else None)
        if stage == 3:
            gable(x0, y0, x1, y1, 3.9, 2.4, mat("#848484", tex="roof"), along="y", over=0.5)
            box(x1, 7.0, 0.5, x1 + 1.5, 9.0, 3.0, mat("#d4d0c4"))
            box(x1, 6.8, 3.0, x1 + 1.7, 9.2, 3.2, mat("#848484"))
            box(7.0, 4.0, 4.5, 7.6, 4.6, 7.0, mat("#a85c4c"))
    elif kind == "twostorey":     # wooden two-storey house with a mezzanine
        izba("c", x0=3.5, y0=3.0, x1=12.5, y1=13.0, wall_h=3.4, fence=True, stage=stage, porch=False)
        if stage == 3:
            box(6.0, 6.0, 5.5, 10.5, 10.0, 8.2, mat("#7c542c"))
            box(10.5, 7.2, 6.3, 10.62, 8.8, 7.6, glz(GLASS2))
            box(10.5, 7.0, 6.1, 10.6, 9.0, 6.3, mat("#f4ecd8"))
            gable(6.0, 6.0, 10.5, 10.0, 8.2, 1.8, mat("#747474"), along="x", over=0.3)
    elif kind == "veranda":       # izba with a glazed green veranda
        izba("b", x0=4.0, y0=3.0, x1=11.0, y1=10.5, stage=stage, porch=False, fence=False)
        if stage == 3:
            box(4.5, 10.5, 0.4, 10.5, 14.0, 0.7, mat("#7c542c"))
            box(4.5, 10.5, 0.7, 10.5, 14.0, 1.4, mat("#5c9c34"))
            box(4.6, 10.6, 1.4, 10.4, 13.9, 3.0, mat("#80a8c8", rough=0.3))
            for c in (4.6, 6.6, 8.6, 10.4):
                box(c - 0.1, 13.8, 1.4, c + 0.1, 14.0, 3.0, mat("#5c9c34"))
            box(4.4, 10.4, 3.0, 10.6, 14.2, 3.3, mat("#50683c"))
    elif kind == "redbrick":      # village house of red brick with a rusty roof
        x0, y0, x1, y1 = 4.0, 4.0, 12.0, 12.5
        h = 3.6 if stage >= 2 else 1.0
        box(x0, y0, 0, x1, y1, 0.6, mat("#686868"))
        box(x0, y0, 0.6, x1, y1, 0.6 + h, mat("#a85c4c", tex="brick") if stage == 3 else mat(RAW, tex="panel"))
        if stage >= 2:
            windows(x0, y0, x1, y1, 0.6, 1, 3.6, glz(GLASS if stage == 3 else HOLE), w=1.1, h=1.6, sill=1.0, pitch=2.8,
                    frame=mat("#f4ecd8") if stage == 3 else None)
        if stage == 3:
            hip(x0, y0, x1, y1, 4.2, 2.6, mat("#8c4c40", tex="roof"), over=0.45)
            box(9.5, 6.0, 5.0, 10.1, 6.6, 7.4, mat("#a85c4c"))
            for i in range(12):
                c = 1.0 + i * 1.2
                box(15.3, c, 0, 15.5, c + 0.7, 1.2, mat("#5c9c34"))


def palace(stage=3):
    """Palace of culture: two storeys, portico of six columns, pediment, flag, and Lenin out front
    (the one place a town gets him: the statue slot is built too often)."""
    cream, trim = "#e0c898", "#f4ecd8"
    x0, y0, x1, y1 = 0.8, 2.0, 10.3, 14.0
    box(x0, y0, 0, x1 + 2.6, y1, 1.0, mat("#a8a8a8"))                     # stylobate
    for i in range(3):
        box(x1 + 0.6 + i * 0.6, y0 + 2.0, 0, x1 + 1.2 + i * 0.6, y1 - 2.0, 1.0 - i * 0.3, mat("#c8c8c8"))
    box(x0, y0, 1.0, x1, y1, 10.0, mat(cream, tex="plaster"))
    windows(x0, y0, x1, y1, 1.0, 2, 4.4, glz(GLASS), w=1.2, h=2.8, sill=0.6, pitch=2.4, frame=mat(trim))
    for i in range(6):                                                      # portico columns
        c = y0 + 2.5 + i * (y1 - y0 - 5.0) / 5
        cyl(x1 + 2.0, c, 1.0, 9.2, 0.42, mat(trim), n=10)
    box(x1, y0 + 1.8, 9.2, x1 + 2.6, y1 - 1.8, 10.0, mat(trim))
    gable(x1, y0 + 1.8, x1 + 2.6, y1 - 1.8, 10.0, 2.6, mat(trim), along="x", over=0.0)
    box(x0, y0, 10.0, x1, y1, 10.6, mat(trim))
    box(x0 + 0.3, y0 + 0.3, 10.6, x1 - 0.3, y1 - 0.3, 10.8, mat("#7c8c84"))
    box(4.0, 6.0, 10.8, 7.0, 10.0, 13.0, mat(cream, tex="plaster"))         # stage tower
    box(5.5, 8.0, 13.0, 5.65, 8.15, 17.0, mat("#d8d8d8"))                    # flag pole
    box(5.5, 8.15, 15.6, 5.6, 10.4, 17.0, mat("#c40000", tex="flat"))        # red flag
    from models.monuments import figure, bronze, GRANITE
    import math
    box(13.6, 7.0, 0, 15.6, 9.0, 0.3, mat("#8c8c88"))                      # Lenin on the square
    box(14.0, 7.4, 0.3, 15.2, 8.6, 2.6, mat(GRANITE, rough=0.35))
    figure(14.6, 8.0, 2.6, 3.4, bronze(), pose="lenin", facing=math.radians(20))


SLOGAN_RED = "#c81c1c"


def roof_slogan(words, x, y0, y1, z, h=2.6, face="x"):
    """Red letters on a steel lattice along a roof edge, the way Soviet towers carried slogans.
    face "x": along the +X edge at x, from y0 to y1."""
    steel = mat("#505050", rough=0.5, metal=0.6)
    for yy in [y0 + (y1 - y0) * i / 4 for i in range(5)]:
        rod(x - 0.3, yy, z, x - 0.3, yy, z + h + 0.5, 0.06, steel)
        rod(x - 0.3, yy, z, x - 1.3, yy, z + 0.01, 0.05, steel)
    for zz in (z + 0.4, z + h + 0.3):
        rod(x - 0.3, y0, zz, x - 0.3, y1, zz, 0.05, steel)
    text(words, x - 0.2, y0, z + 0.4, h * 1.25, mat(SLOGAN_RED, rough=0.4, tex="flat"), face=face,
         width=y1 - y0, depth=0.15)


def tile_tower(stage=3):
    """14-storey point tower of white glazed tiles with red loggia strips, a shop below and a slogan."""
    x0, y0, x1, y1, fh = 3.5, 3.5, 12.5, 12.5, 2.75
    floors = 14
    built = floors if stage >= 2 else 3
    shop_h = 4.0
    wall = mat("#d0d0cc", tex="panel") if stage == 3 else mat(RAW, tex="panel")
    box(x0, y0, 0, x1, y1, shop_h, mat("#585c60"))
    top = shop_h + built * fh
    box(x0, y0, shop_h, x1, y1, top, wall)
    windows(x0, y0, x1, y1, shop_h, built, fh, glz(GLASS if stage == 3 else HOLE), w=1.25, h=1.45, sill=0.8,
            pitch=2.25)
    if stage < 3:
        crane(1.2, 1.2, top + 5)
        return
    bands(x0, y0, x1, y1, shop_h, built, fh, mat("#c8c4bc"), t=0.15, out=0.03)
    for fl in range(1, built):                        # loggia stacks in the middle of both faces
        z = shop_h + fl * fh
        lived_in_balcony("x", 8.0, z, x1, "#a8402c", seed=fl * 5 + 1)
        lived_in_balcony("y", 8.0, z, y1, "#a8402c", seed=fl * 5 + 3)
    clutter(x0, y0, x1, y1, shop_h, built, fh, 2.25)
    # shop: big windows and a sign on both street faces
    for i in range(3):
        c = y0 + 1.5 + i * 3.0
        box(x1, c - 1.2, 0.5, x1 + 0.1, c + 1.2, 3.0, glz(GLASS2))
        c = x0 + 1.5 + i * 3.0
        box(c - 1.2, y1, 0.5, c + 1.2, y1 + 0.1, 3.0, glz(GLASS2))
    box(x1, y0, 3.1, x1 + 0.25, y1, 3.9, mat("#2c4c8c", tex="flat"))
    text("ХЛЕБ  МОЛОКО", x1 + 0.25, y0 + 0.6, 3.25, 0.65, mat("#f4ecd8", tex="flat"), face="x", width=7.8, depth=0.05)
    box(x0, y1, 3.1, x1, y1 + 0.25, 3.9, mat("#2c4c8c", tex="flat"))
    text("ОВОЩИ", x1 - 2.0, y1 + 0.25, 3.25, 0.65, mat("#f4ecd8", tex="flat"), face="y", width=5.0, depth=0.05)
    box(x0, y0, top, x1, y1, top + 0.5, mat("#c8c4bc"))
    box(x0 + 0.3, y0 + 0.3, top, x1 - 0.3, y1 - 0.3, top + 0.35, mat("#585858", tex="roof"))
    box(5.0, 5.0, top, 8.0, 8.5, top + 2.6, wall)                       # lift machine room
    ant = mat("#606060", metal=0.6)
    for (ax, ay) in ((6.0, 6.0), (7.2, 7.6)):                         # fishbone TV aerials
        rod(ax, ay, top + 2.6, ax, ay, top + 4.6, 0.04, ant)
        rod(ax, ay - 1.0, top + 4.6, ax, ay + 1.0, top + 4.6, 0.03, ant)
        for k in range(5):
            yy = ay - 0.9 + k * 0.45
            rod(ax - 0.35 + k * 0.04, yy, top + 4.6, ax + 0.35 - k * 0.04, yy, top + 4.6, 0.02, ant)
    roof_slogan("МИРУ - МИР!", x1 - 0.2, y0 + 0.4, y1 - 0.4, top + 0.5)


def modern_office(stage=3, ox=-2.0):
    """Late-Soviet administration tower (1977): concrete fins, ribbon glazing, a glass podium,
    the state emblem on the crown. ox: the house table puts this sprite 2 m along x."""
    X = lambda v: v + ox
    fin, glass = mat("#d0ccc4", tex="panel"), glz(GLASS if stage == 3 else HOLE)
    x0, y0, x1, y1 = X(5.0), 3.5, X(13.5), 12.5
    pod = 7.0
    box(X(2.5), 1.0, 0, X(14.5), 15.0, 0.6, mat("#8c8c88"))
    if stage == 3:
        box(X(3.0), 1.5, 0.6, X(14.0), 14.5, pod - 0.6, mat("#3c4c64", rough=0.15, tex="flat"))   # glass podium
        for i in range(8):
            c = 1.5 + i * 13.0 / 7
            box(X(14.0), c - 0.15, 0.6, X(14.2), c + 0.15, pod - 0.6, mat("#a0a0a0", metal=0.5))
        box(X(2.8), 1.3, pod - 0.6, X(14.3), 14.7, pod, fin)
    else:
        box(X(3.0), 1.5, 0.6, X(14.0), 14.5, pod, mat(RAW, tex="panel"))
    floors = 12
    fh = 3.2
    built = floors if stage >= 2 else 3
    top = pod + built * fh
    box(x0, y0, pod, x1, y1, top, glass if stage == 3 else mat(RAW, tex="panel"))
    for fl in range(built + 1):                                                 # ribbon spandrels
        z = pod + fl * fh
        box(x0 - 0.05, y0 - 0.05, z - 0.45, x1 + 0.1, y1 + 0.1, z + 0.45, fin)
    if stage < 3:
        crane(X(2.0), 1.2, top + 5)
        return
    for i in range(7):                                                          # vertical fins
        c = y0 + i * (y1 - y0) / 6
        box(x1, c - 0.18, pod, x1 + 0.7, c + 0.18, top + 3.0, fin)
        c2 = x0 + i * (x1 - x0) / 6
        box(c2 - 0.18, y1, pod, c2 + 0.18, y1 + 0.7, top + 3.0, fin)
    box(x0, y0, top, x1, y1, top + 3.0, fin)                                    # crown
    # name band on the crown instead of the state emblem (that belongs to one building in town)
    box(x1 + 0.7, y0 + 0.5, top + 0.9, x1 + 0.8, y1 - 0.5, top + 2.1, mat("#2c4c8c", tex="flat"))
    box(X(7.5), 6.0, top + 3.0, X(10.5), 10.0, top + 5.5, fin)                  # machine room
    rod(X(9.0), 8.0, top + 5.5, X(9.0), 8.0, top + 14.0, 0.08, mat("#c0c0c0", metal=0.7))   # mast
    rod(X(9.0), 8.0, top + 13.5, X(9.0), 9.8, top + 13.5, 0.03, mat("#c0c0c0"))
    box(X(9.0), 8.05, top + 11.8, X(9.05), 9.8, top + 13.4, mat("#c40000", tex="flat"))   # red flag


KINDS = dict(tile_tower=tile_tower, modern_office=modern_office, khrushchyovka=khrushchyovka, panel9=panel9, panel12=panel12, brick_tower=brick_tower,
             stalin_spire=stalin_spire, stalin_house=stalin_house, izba=izba, village=village, palace=palace)


def build(kind, **kw):
    KINDS[kind](**kw)
