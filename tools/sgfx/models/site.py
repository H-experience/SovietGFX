"""Building sites: the construction stages (1, 2) of the town houses.

shell()     the house going up: closed storeys of facade panels (or brickwork) with real window openings, many of
            them already glazed, then one or two open storeys: hung panels next to bare cross walls or columns, floor
            slabs, props, no roof. It keeps inside the finished house's outline and height.
scaffold()  tube scaffolding with plank decks on one side of the house.
yard()      the site round it: a fence with a gate, a rack of wall panels, stacked floor slabs, bricks, sand.

Used by bld.slab_block(), town.block() / town.raw_top() and the custom stages of the climate houses. The fixed
random seeds make every render of a sprite the same. Faces of different boxes are never coplanar (they would
render black, see docs/guide/alignment.md).
"""
import math
import random
import bpy
from kit import box, cone, mat, rod
import kit

RAW1, RAW2, RAW3 = "#a8a498", "#9c988c", "#b2aea2"      # bare precast concrete, three castings
JOINT, INSIDE = "#4a4844", "#35332f"
SLAB = "#b8b4a8"
BRICK = "#9c6450"
FRAME = "#d8d4c8"
STEELC, PLANK = "#7c7c74", "#8c6c44"


def _shade(c, k):
    r, g, b = (int(c[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(v * k))) for v in (r, g, b))


def _mix(a, b, t):
    pa, pb = ([int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in (a, b))
    return "#%02x%02x%02x" % tuple(int(x + (y - x) * t) for x, y in zip(pa, pb))


def _face(face, wall, u0, u1, z0, z1, d0, d1, m):
    """A box on the +X ("x", wall at x = wall, u along y) or +Y ("y") side, d outwards from the wall."""
    if u1 - u0 < 0.01 or z1 - z0 < 0.01:
        return
    if face == "x":
        box(wall + d0, u0, z0, wall + d1, u1, z1, m)
    else:
        box(u0, wall + d0, z0, u1, wall + d1, z1, m)


def _bays(a, b, pitch):
    n = max(1, int((b - a) / pitch))
    st = (b - a) / n
    return [(a + st * i, a + st * (i + 1)) for i in range(n)]


T = 0.3                       # facade thickness


def _panel(face, wall, u0, u1, z0, z1, m, win=None, gap=0.05, z_top=None):
    """One facade panel with its window opening. win = (w, h, sill) or None (blank)."""
    a, b, za, zb = u0 + gap, u1 - gap, z0 + gap, (z_top or z1) - gap
    if not win:
        _face(face, wall, a, b, za, zb, -T, 0, m)
        return
    w, h, sill = win
    c = (u0 + u1) / 2
    wa, wb, sa, sb = c - w / 2, c + w / 2, z0 + sill, z0 + sill + h
    _face(face, wall, a, b, za, min(sa, zb), -T, 0, m)
    if zb > sa:
        _face(face, wall, a, wa, sa, zb, -T, 0, m)
        _face(face, wall, wb, b, sa, zb, -T, 0, m)
    if zb > sb + 0.05:
        _face(face, wall, wa, wb, sb, zb, -T, 0, m)


def _window(face, wall, u0, u1, z0, win):
    """A window already set in the opening: glass, white frame."""
    from models.bld import glz, GLASS
    w, h, sill = win
    c = (u0 + u1) / 2
    a, b, za, zb = c - w / 2, c + w / 2, z0 + sill, z0 + sill + h
    _face(face, wall, a, b, za, zb, -0.2, -0.15, glz(GLASS))
    mf = mat(FRAME, tex="flat")
    t = 0.08
    for p, q in ((a, a + t), (b - t, b), (c - t / 2, c + t / 2)):
        _face(face, wall, p, q, za, zb, -0.15, -0.1, mf)
    for p, q in ((za, za + t), (zb - t, zb), (za + h * 0.66, za + h * 0.66 + t)):
        _face(face, wall, a, b, p, q, -0.15, -0.105, mf)


def shell(x0, y0, x1, y1, z0, floors, fh, wall="#a8a8a4", tex="panel", pitch=2.8, win_w=1.3, win_h=1.45, sill=0.8,
          seed=1, n_open=None, frame=False):
    """The unfinished house, floors storeys high in all (the open ones included), standing on z0. tex "panel":
    precast panels in the house's own colour; "brick" / "plaster": bare brickwork; "wood": a timber frame.
    frame=True: columns and slabs (offices) instead of cross walls in the open storeys. Returns the top."""
    rnd = random.Random(seed * 7919 + floors)
    brick = tex in ("brick", "plaster")
    if n_open is None:
        n_open = 1 if floors <= 4 else 2
    n_open = min(n_open, floors)
    closed = floors - n_open
    if tex == "wood":
        return _timber(x0, y0, x1, y1, z0, floors, fh, rnd)
    if brick:
        base = wall if tex == "brick" else BRICK
        tones = [mat(base, tex="brick")]
    else:
        base = _mix(wall, RAW1, 0.45)
        tones = [mat(_shade(base, k), tex="panel") for k in (1.0, 0.94, 1.05)]
    raws = [mat(c, tex="panel") for c in (RAW1, RAW2, RAW3)]
    ms = mat(SLAB, tex="panel")
    win = (win_w, min(win_h, fh - sill - 0.35), sill)
    gap = 0.0 if brick else 0.05
    faces = (("x", x1, y0, y1), ("y", y1, x0, x1))
    zc = z0 + closed * fh
    # closed storeys: a dark inside behind the facade
    if closed:
        box(x0, y0, z0, x1 - T - 0.01, y1 - T - 0.01, zc - 0.02, mat(INSIDE, tex="flat"))
        for fl in range(closed):
            z = z0 + fl * fh
            glazed = 0.9 if fl < closed * 0.6 else 0.35
            for face, w, a, b in faces:
                bays = _bays(a, b, pitch)
                for i, (u0, u1) in enumerate(bays):
                    # the +X panels run to the corner, the +Y ones end behind them (no shared faces)
                    ue = u1 if face == "x" or i < len(bays) - 1 else u1 - T
                    m = rnd.choice(tones)
                    if ue != u1:
                        _face(face, w, ue, ue + 0.0, z, z + fh, -T, 0, m)
                    _panel(face, w, u0, u1 if ue == u1 else ue, z, z + fh, m, _fit(win, u1 if ue == u1 else ue, u0), gap)
                    if rnd.random() < glazed:
                        _window(face, w, u0, ue, z, _fit(win, ue, u0))
                    if brick:                                             # concrete lintels
                        c = (u0 + ue) / 2
                        ww, wh, ws = _fit(win, ue, u0)
                        _face(face, w, c - ww / 2 - 0.2, c + ww / 2 + 0.2, z + ws + wh, z + ws + wh + 0.2, -0.1, 0.02, raws[2])
            if brick and fl:
                _face("x", x1, y0, y1 + 0.03, z - 0.1, z + 0.1, -0.05, 0.03, raws[0])
                _face("y", y1, x0, x1 - 0.06, z - 0.1, z + 0.1, -0.05, 0.03, raws[0])
    # open storeys
    for k in range(n_open):
        z = zc + k * fh
        last = k == n_open - 1
        # the floor: hollow-core slabs side by side; on the last floor the row is not finished yet
        far = y1 if k == 0 else y0 + (y1 - y0) * 0.72
        n = max(2, round((far - y0) / 1.5))
        for i in range(n):
            a, b = y0 + (far - y0) * i / n, y0 + (far - y0) * (i + 1) / n
            box(x0 + 0.02, a + 0.03, z - 0.02, x1 - 0.02 - 0.12 * (i % 2 == 1 and not brick), b - 0.03 * (b < y1 - 0.1) - 0.02, z + 0.2,
                mat((SLAB, _shade(SLAB, 0.94), _shade(SLAB, 1.04))[i % 3], tex="panel"))
        zf = z + 0.2
        ztop = z + fh - 0.02
        if frame:
            _columns(x0, y0, x1, far, zf, ztop, raws, last, rnd)
        elif brick:
            _brick_open(x0, y0, x1, far, zf, fh - 0.2, tones[0], raws, pitch, win, last, rnd)
        else:
            _panel_open(x0, y0, x1, far, zf, ztop, tones, raws, pitch, win, last, rnd)
        if last:
            # on the working floor: a stack of partitions or bricks, a mortar tub, rebar loops
            cx, cy = x0 + (x1 - x0) * 0.62, y0 + (far - y0) * 0.55
            if brick:
                box(cx - 0.6, cy - 0.5, zf, cx + 0.6, cy + 0.5, zf + 0.9, mat(_shade(base, 0.92), tex="brick"))
            else:
                for i in range(3):
                    box(cx - 0.9, cy - 0.5, zf + i * 0.26, cx + 0.9, cy + 0.5, zf + i * 0.26 + 0.16, ms)
            box(cx - 0.4, cy + 1.0, zf, cx + 0.4, cy + 1.7, zf + 0.45, mat("#6c5c3c", tex="metal"))
    return z0 + floors * fh


def _fit(win, u1, u0):
    w, h, s = win
    return (min(w, (u1 - u0) - 0.5), h, s)


def _panel_open(x0, y0, x1, y1, z, zt, tones, raws, pitch, win, last, rnd):
    """One storey of a panel house being assembled: cross walls every bay, a spine wall, the back facade, and the
    front panels hung only as far as the crew got; steel props hold the newest ones."""
    t = 0.18
    ys = [a for a, _ in _bays(y0, y1, pitch)][1:]
    xm = x0 + (x1 - x0) * 0.48
    box(x0 + 0.02, y0 + 0.02, z, x0 + 0.2, y1 - 0.02, zt - 0.03, raws[1])                      # back facades
    box(x0 + 0.21, y0 + 0.02, z, x1 - 0.32, y0 + 0.2, zt - 0.05, raws[2])
    keep = len(ys) if not last else max(1, int(len(ys) * 0.7))
    for i, y in enumerate(ys[:keep]):                                                         # cross walls
        m = raws[i % 3]
        box(x0 + 0.21, y - t / 2, z, xm - 0.6, y + t / 2, zt - 0.07, m)
        box(xm + 0.6, y - t / 2, z, x1 - 0.33, y + t / 2, zt - 0.09, m)
        box(xm - 0.6, y - t / 2, zt - 0.6, xm + 0.6, y + t / 2, zt - 0.11, m)                  # over the doorway
    box(xm - 0.09, y0 + 0.21, z, xm + 0.09, y0 + (y1 - y0) * (0.3 if last else 0.55), zt - 0.13, raws[0])     # spine wall
    # front panels
    part = 0.45 if last else 0.75
    bx = _bays(y0, y1, pitch)
    for i, (a, b) in enumerate(bx):
        if i < max(1, round(len(bx) * part)):
            _panel("x", x1, a, b, z - 0.15, zt, rnd.choice(tones), win)
            if last:                                                                          # a prop behind it
                c = (a + b) / 2
                rod(x1 - T, c - 0.9, zt - 0.4, x1 - 1.9, c - 0.9, z, 0.05, mat("#b88c30", tex="flat"))
    bx = _bays(x0, x1, pitch)
    for i, (a, b) in enumerate(bx):
        if i < round(len(bx) * (0.4 if last else 0.65)) and y1 > y0 + 6:
            _panel("y", y1, a, min(b, x1 - T), z - 0.15, zt, rnd.choice(tones), win)
    if last:                                                                                  # lifting loops
        for i in range(5):
            y = y0 + (y1 - y0) * (i + 0.5) / 5
            rod(x0 + 0.1, y, zt - 0.03, x0 + 0.1, y, zt + 0.35, 0.03, mat("#6c4434", tex="flat"))


def _columns(x0, y0, x1, y1, z, zt, raws, last, rnd):
    """One storey of a precast frame: columns on a grid with corbels, beams along x, a stair core, the first
    facade panels; on the last storey only columns, some with their rebar out."""
    nx, ny = max(2, round((x1 - x0) / 4.5)), max(2, round((y1 - y0) / 4.0))
    ry = mat("#6c4434", tex="flat")
    for i in range(nx + 1):
        for j in range(ny + 1):
            cx = x0 + 0.35 + (x1 - x0 - 0.7) * i / nx
            cy = y0 + 0.35 + (y1 - y0 - 0.7) * j / ny
            short = last and rnd.random() < 0.3
            h = zt - (1.2 if short else 0.0)
            box(cx - 0.22, cy - 0.22, z, cx + 0.22, cy + 0.22, h - 0.02, raws[(i + j) % 3])
            if last:
                for dx, dy in ((-0.12, -0.12), (0.12, 0.12), (-0.12, 0.12), (0.12, -0.12)):
                    rod(cx + dx, cy + dy, h - 0.02, cx + dx, cy + dy, h + 0.55, 0.025, ry)
    if not last:
        for j in range(ny + 1):
            cy = y0 + 0.35 + (y1 - y0 - 0.7) * j / ny
            box(x0 + 0.1, cy - 0.17, zt - 0.45, x1 - 0.1, cy + 0.17, zt - 0.03, raws[1])
    else:
        for j in range(ny):                                                                    # the first beams
            cy = y0 + 0.35 + (y1 - y0 - 0.7) * j / ny
            if j < ny * 0.5:
                box(x0 + 0.1, cy - 0.17, zt - 0.4, x1 - 0.1, cy + 0.17, zt - 0.03, raws[1])
    # stair and lift core
    cx, cy = x0 + (x1 - x0) * 0.36, y0 + (y1 - y0) * 0.4
    box(cx - 1.3, cy - 1.6, z, cx - 1.1, cy + 1.6, zt + 0.25, raws[2])
    box(cx - 1.09, cy - 1.6, z, cx + 1.3, cy - 1.42, zt + 0.23, raws[0])
    box(cx + 1.1, cy - 1.41, z, cx + 1.3, cy + 0.4, zt + 0.21, raws[2])
    # guard rail along the slab edge
    ml = mat("#b0603c", tex="flat")
    for f, w, a, b in (("x", x1, y0, y1), ("y", y1, x0, x1)):
        _face(f, w, a + 0.6, b - 0.6, z + 1.0, z + 1.06, -0.12, -0.06, ml)


def _brick_open(x0, y0, x1, y1, z, h, mb, raws, pitch, win, last, rnd):
    """One storey of brickwork: the bricklayers' courses step up along the walls, window openings are left open,
    inner walls follow."""
    t = 0.4
    lay = lambda i, n: h - 0.02 if not last else h * (0.95 - 0.6 * i / max(1, n - 1))           # high at the back
    box(x0 + 0.01, y0 + 0.01, z, x0 + 0.2, y1 - T - 0.01, z + lay(0, 2) - 0.02, mb)
    box(x0 + 0.21, y0 + 0.02, z, x1 - t - 0.01, y0 + t, z + lay(0, 2) - 0.04, mb)
    for face, w, a, b in (("x", x1, y0, y1), ("y", y1, x0, x1)):
        bays = _bays(a, b, pitch)
        for i, (u0, u1) in enumerate(bays):
            top = z + lay(i if face == "x" else i + 1, len(bays) + 1)
            ue = u1 if face == "x" or i < len(bays) - 1 else u1 - T - 0.02
            ww, wh, ws = _fit(win, ue, u0)
            c = (u0 + ue) / 2
            if top > z + ws + 0.1:
                _face(face, w, u0, ue, z - 0.18, z + ws, -T, 0, mb)
                _face(face, w, u0, c - ww / 2, z + ws, top, -T, 0, mb)
                _face(face, w, c + ww / 2, ue, z + ws, top - (0.3 if last else 0), -T, 0, mb)
                if top > z + ws + wh:
                    _face(face, w, c - ww / 2, c + ww / 2, z + ws + wh, top, -T, 0, mb)
            else:
                _face(face, w, u0, ue, z - 0.18, top, -T, 0, mb)
    xm = (x0 + x1) / 2
    box(xm - 0.15, y0 + t + 0.01, z, xm + 0.15, y0 + (y1 - y0) * 0.6, z + h * (0.6 if last else 0.98), mb)
    for k in (0.33, 0.62):
        y = y0 + (y1 - y0) * k
        box(x0 + t + 0.01, y - 0.13, z, xm - 0.16, y + 0.13, z + h * (0.75 - 0.4 * k if last else 0.96), mb)
        box(xm + 0.16, y - 0.13, z, x1 - 1.2, y + 0.13, z + h * (0.65 - 0.4 * k if last else 0.94), mb)


def _timber(x0, y0, x1, y1, z0, floors, fh, rnd):
    """A plank house: studs, plates and braces, boarded only near the ground."""
    m, m2 = mat("#b8a078", tex="wood"), mat("#a48c64", tex="wood")
    top = z0 + floors * fh
    box(x0 + 0.1, y0 + 0.1, z0, x1 - 0.1, y1 - 0.1, z0 + 0.15, mat("#9c8660", tex="wood"))
    for (a0, b0, a1, b1) in ((x0, y0, x0 + 0.16, y1), (x0 + 0.17, y0, x1, y0 + 0.16), (x1 - 0.16, y0 + 0.17, x1, y1),
                             (x0 + 0.17, y1 - 0.16, x1 - 0.17, y1)):
        box(a0, b0, z0, a1, b1, z0 + 0.9, m2)
        box(a0, b0, top - 0.2, a1, b1, top, m)
        lx, ly = a1 - a0, b1 - b0
        n = max(2, round(max(lx, ly) / 1.3))
        for i in range(n + 1):
            if lx > ly:
                x = a0 + (lx - 0.16) * i / n
                box(x, b0 + 0.01, z0 + 0.9, x + 0.16, b1 - 0.01, top - 0.2, m)
            else:
                y = b0 + (ly - 0.16) * i / n
                box(a0 + 0.01, y, z0 + 0.9, a1 - 0.01, y + 0.16, top - 0.2, m)
    rod(x1 - 0.05, y0 + 0.3, z0 + 0.9, x1 - 0.05, y0 + 2.6, top - 0.2, 0.07, m)
    rod(x0 + 0.3, y1 - 0.05, z0 + 0.9, x0 + 2.6, y1 - 0.05, top - 0.2, 0.07, m)
    return top


def scaffold(face, x0, y0, x1, y1, z0, z1, fh=2.8, u=(0.0, 1.0), seed=1):
    """Tube scaffolding on one side: two rows of poles, plank decks every storey, rails, braces, ladders, a strip of
    green netting. u: the part of the side it covers."""
    rnd = random.Random(seed)
    w = x1 if face == "x" else y1
    a, b = (y0, y1) if face == "x" else (x0, x1)
    a, b = a + (b - a) * u[0], a + (b - a) * u[1]
    mp, mw = mat(STEELC, metal=0.4, tex="flat"), mat(PLANK, tex="wood")
    n = max(2, round((b - a) / 2.2))
    for i in range(n + 1):
        c = a + 0.06 + (b - a - 0.12) * i / n
        for d in (0.2, 1.1):
            _face(face, w, c - 0.045, c + 0.045, z0 - LIFT[0], z1 + 0.9, d, d + 0.09, mp)
    z, k = z0 + 2.0, 0
    while z < z1 + 0.3:
        _face(face, w, a, b, z - 0.1, z, 0.16, 1.24, mw)
        _face(face, w, a, b, z + 0.5, z + 0.56, 1.2, 1.25, mp)
        _face(face, w, a, b, z + 0.95, z + 1.02, 1.2, 1.26, mp)
        i = (k * 2 + seed) % n                                      # ladder between two decks
        c = a + (b - a) * (i + 0.5) / n
        p = (lambda uu, zz: (w + 0.7, uu, zz)) if face == "x" else (lambda uu, zz: (uu, w + 0.7, zz))
        rod(*p(c - 0.5, z), *p(c + 0.5, min(z + fh, z1 + 0.9)), 0.05, mw)
        j = (k + seed) % n                                          # a cross brace on the outside
        c0, c1 = a + (b - a) * j / n, a + (b - a) * (j + 1) / n
        q = (lambda uu, zz: (w + 1.24, uu, zz)) if face == "x" else (lambda uu, zz: (uu, w + 1.24, zz))
        rod(*q(c0, z), *q(c1, min(z + fh, z1 + 0.9)), 0.04, mp)
        if rnd.random() < 0.45:
            c0 = a + (b - a) * rnd.randrange(n) / n
            _face(face, w, c0, min(b, c0 + (b - a) / n), z, min(z + fh - 0.2, z1 + 0.8), 1.27, 1.3, mat("#5c6c54", tex="flat"))
        z += fh
        k += 1


def _fence(area, gate, style, ms):
    """The site fence along the two visible tile edges (+X and +Y sides), a gate towards the +X street."""
    ax0, ay0, ax1, ay1 = area
    e = 0.45
    X, Y = ax1 - e, ay1 - e
    H = 1.9
    if style == "concrete":
        tones = [mat(c, tex="panel") for c in ("#a09c90", "#969286", "#a8a498")]
        L = 2.5
    else:
        tones = [mat(c, tex="wood") for c in ("#7c6c50", "#746448", "#84745a", "#6c7058")]
        L = 1.25
    mp = mat("#6c685e", tex="panel")

    def run(face, a, b):
        n = max(1, round((b - a) / L))
        for i in range(n):
            c0, c1 = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
            m = tones[(i * 5 + (face == "x") * 2) % len(tones)]
            w = X if face == "x" else Y
            h = H - (0.0 if style == "concrete" else 0.12 * ((i * 7) % 3))
            _face(face, w, c0 + 0.05, c1 - 0.05, 0.08, h, -0.06, 0.06, m)
            if style == "concrete":                                    # the relief of the PO-2 slabs
                for r in range(2):
                    _face(face, w, c0 + 0.25, c1 - 0.25, 0.35 + r * 0.75, 0.85 + r * 0.75, 0.06, 0.1, tones[0])
            _face(face, w, c0 - 0.07, c0 + 0.045, 0, H + 0.1, -0.09, 0.09, mp)
    g0, g1 = gate
    run("x", ay0 + 0.35, g0)
    run("x", g1, ay1 - e - 0.1)
    run("y", ax0 + 0.35, ax1 - e + 0.05)
    # the gate: one leaf shut, one swung in; the board with the site's particulars beside it
    mg = mat("#4c6478", tex="metal")
    mid = (g0 + g1) / 2
    _face("x", X, g0 + 0.08, mid - 0.05, 0.2, 1.8, -0.04, 0.04, mg)
    box(X - (g1 - mid), g1 - 0.12, 0.2, X - 0.12, g1 - 0.04, 1.8, mg)
    _face("x", X, g0 - 2.1, g0 - 0.4, 0.9, 2.3, 0.12, 0.17, mat("#c8c4b4", tex="flat"))
    _face("x", X, g0 - 2.1, g0 - 0.4, 1.95, 2.3, 0.17, 0.19, mat("#a03c30", tex="flat"))
    for k in range(3):
        _face("x", X, g0 - 1.95, g0 - 0.7 - 0.2 * (k % 2), 1.08 + k * 0.27, 1.17 + k * 0.27, 0.17, 0.185, mat("#5c5c58", tex="flat"))


def yard(x0, y0, x1, y1, tex="panel", seed=1, area=None, gate=None, busy_y=True):
    """The building site on the plot. (x0, y0, x1, y1): the house; area: the plot (default: the whole tiles the
    house stands on); busy_y: the +Y side is taken by the scaffolding. Objects are marked site_ground: they stay on
    the ground when a house is lifted on piles (climate_town.on_piles)."""
    before = set(bpy.data.objects)
    if area is None:
        area = (0.0, 0.0, 16.0 * math.ceil((x1 - 0.5) / 16.0), 16.0 * math.ceil((y1 - 0.5) / 16.0))
    ax0, ay0, ax1, ay1 = area
    ms = mat(SLAB, tex="panel")
    mw = mat("#6c5438", tex="wood")
    X = ax1 - 0.65                                   # inside of the fence
    gate = gate or (ay1 - 5.2, ay1 - 1.8)
    _fence(area, gate, "concrete" if tex == "panel" else "wood", ms)
    room = X - x1
    if room > 1.5:
        c = x1 + 0.35 + (room - 0.35) / 2
        a = max(ay0 + 0.8, y0 - 0.3)
        if tex == "panel":
            # facade panels standing in an A-frame rack
            wd = min(0.75, (room - 0.5) / 2)
            for i in range(4):
                xx = c - wd + i * (2 * wd - 0.14) / 3
                z = 2.5 - 0.12 * (i % 2)
                box(xx, a, 0.15, xx + 0.14, a + 3.0, z, mat((RAW1, RAW2, RAW3)[i % 3], tex="panel"))
                if i == 3:                           # the window hole of the front one
                    box(xx + 0.14, a + 0.9, 0.95, xx + 0.15, a + 2.1, 2.1, mat(INSIDE, tex="flat"))
            for yy in (a - 0.12, a + 3.02):
                box(c - wd - 0.1, yy, 0, c + wd + 0.1, yy + 0.1, 0.14, mw)
                rod(c - wd, yy + 0.05, 0.1, c, yy + 0.05, 2.7, 0.06, mat("#8c6430", tex="flat"))
                rod(c + wd, yy + 0.05, 0.1, c, yy + 0.05, 2.7, 0.06, mat("#8c6430", tex="flat"))
        else:
            for i in range(2):                       # bricks on pallets
                y = a + i * 1.7
                box(c - 0.6, y, 0, c + 0.6, y + 1.2, 0.14, mw)
                box(c - 0.55, y + 0.05, 0.14, c + 0.55, y + 1.15, 1.1 - 0.3 * i, mat(BRICK, tex="brick"))
        # floor slabs stacked on timber spacers
        b = a + 4.2
        if b + 2.6 < gate[0]:
            for i in range(5):
                box(c - 0.62, b + 0.03 * (i % 2), 0.12 + i * 0.3, c + 0.62, b + 2.6, 0.12 + i * 0.3 + 0.2, ms)
                for yy in (b + 0.4, b + 2.1):
                    box(c - 0.6, yy, i * 0.3 + 0.02, c + 0.6, yy + 0.12, 0.12 + i * 0.3 - 0.001, mw)
    if ay1 - 0.65 - y1 > 1.5 and not busy_y:
        cone((x0 + x1) / 2, (y1 + ay1 - 0.5) / 2, 0, 0.9, 0.95, mat("#b09c70", tex="roof"), n=14)
        box(x0 + 0.3, y1 + 0.5, 0, x0 + 2.6, y1 + 1.4, 0.5, mat(PLANK, tex="wood"))
    for o in bpy.data.objects:
        if o not in before and o.type == "MESH":
            o["site_ground"] = 1


LIFT = [0.0]            # how far climate_town.on_piles() will raise the house: scaffolds reach down by this much


def house(x0, y0, x1, y1, z0, floors, fh, wall, tex="panel", crane=None, scaf=True, base=RAW1, area=None, **kw):
    """Plinth, shell, scaffolding, yard and crane in one go, for houses with their own model code.
    crane = (x, y, height over the top, jib_dir, jib). Returns the top."""
    from models import bld
    seed = kw.pop("seed", int(x1 * 3 + y1 + floors))
    if z0 > 0:
        box(x0, y0, 0, x1, y1, z0, mat(base, tex="panel"))
    top = shell(x0, y0, x1, y1, z0, floors, fh, wall=wall, tex=tex, seed=seed, **kw)
    if scaf and floors > 1:
        scaffold("y", x0, y0, x1, y1, 0.0, min(top - fh, z0 + 5 * fh), fh=fh, u=(0.0, 1.0 if tex != "panel" else 0.65), seed=seed)
    yard(x0, y0, x1, y1, tex=tex, seed=seed, area=area)
    if crane:
        cx, cy, dz, d, jib = crane
        bld.crane(cx, cy, top + dz, jib_dir=d, jib=jib)
    return top


def apart(fn):
    """Decorator for a builder's build(): afterwards move faces that lie in one plane apart (industry.decoplanar),
    else they shade pure black where they overlap. tools/sgfx/black_scan.py finds the ones that are left."""
    import functools

    @functools.wraps(fn)
    def build(*a, **kw):
        from models import industry as I                     # late: industry imports town and bld
        before = set(bpy.data.objects)
        fn(*a, **kw)
        bpy.context.view_layer.update()
        objs = I._objs(before)
        I.bake(objs)
        I.decoplanar(objs)
    return build
