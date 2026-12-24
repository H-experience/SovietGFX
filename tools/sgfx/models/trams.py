"""Soviet tram track and overhead wire (extra grf, extra-tram-tracks.pnml = OpenTTD's TRAMWAY set).

Two tracks per tile, one in each lane of our road (models/infra.py: asphalt between A and B,
lanes centred 2.4 m either side of the middle). Each track lies in a band of cast concrete
slabs (the classic Soviet RSU panel track) with grooved rails; the bands run out exactly at the
tile edge midpoints, so they join the neighbours.

kinds:
  overlay  rails + slab bands only (drawn over a road: SPR_TRAMWAY_OVERLAY)
  ground   open track on brown ballast with the road's outline (tram-only tile: SPR_TRAMWAY_TRAM,
           drawn over any climate's ground, a town road with pavements, or a bridge deck)
  wires    catenary: part="front" holds the contact wires, span wires and the poles on the
           viewer's side; part="back" the poles behind (OpenTTD cuts it into W / N / E thirds).
           Origin: the tile's north corner at the tile's base height (also on bridges: deck top).
"""
import math
import random
import bpy
import kit
from kit import mat, box, cyl, limb, ball
from models.infra import (TILE, LEVEL, gmat, drape, new_objs, height, poly, strip, road_shapes, wear, inside,
                          arc, corner_angles, CURVES, A, B, NE, SE, SW, NW, ASPHALT_OLD, ASPHALT)

KINDS = {}


def kind(f):
    KINDS[f.__name__] = f
    return f


MID = TILE / 2
LANE = 2.4             # track centre from the road's middle
GAUGE = 1.55           # rail centre to rail centre
BAND = GAUGE + 1.25    # width of the slab band
SLAB = 2.0             # slab length along the track
# slabs and rail tops toned down to sit with the dark rail track (review L9: white rails on light concrete)
SLAB_COL = ("#8e8c84", "#88867e", "#92908a", "#827f78")
RAIL_TOP = "#a8a8a2"
GROOVE = "#24221f"

CW = 5.0               # contact wire height above the rail (m)
SPAN = 6.1             # span wire at the pole
POLE_H = 7.0
POLE = "#55605a"       # painted steel pole, grey-green

ARM = {NE: ((1.0, 0.0), (0.0, MID)), SW: ((-1.0, 0.0), (TILE, MID)),      # direction into the tile, edge midpoint
       NW: ((0.0, 1.0), (MID, 0.0)), SE: ((0.0, -1.0), (MID, TILE))}
OPP = {NE: SW, SW: NE, NW: SE, SE: NW}


# ---------------------------------------------------------------- track centre lines

def _line(p0, p1, step=0.5):
    L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    n = max(1, int(math.ceil(L / step)))
    return [(p0[0] + (p1[0] - p0[0]) * i / n, p0[1] + (p1[1] - p0[1]) * i / n) for i in range(n + 1)]


def _extend(path, e=0.8):
    """Run a path on straight past both ends (the tile outline cuts it)."""
    (x0, y0), (x1, y1) = path[0], path[1]
    d = math.hypot(x1 - x0, y1 - y0) or 1
    a = (x0 - (x1 - x0) / d * e, y0 - (y1 - y0) / d * e)
    (x2, y2), (x3, y3) = path[-2], path[-1]
    d = math.hypot(x3 - x2, y3 - y2) or 1
    b = (x3 + (x3 - x2) / d * e, y3 + (y3 - y2) / d * e)
    return [a] + path + [b]


def paths(bits, ext=0.8):
    """Track centre lines (polylines) for road bits: straights between opposite arms, curves
    between neighbouring arms (radius 8 -+ LANE round the corner between them), a turning loop
    for a lone arm."""
    out = []
    have = [b for b in (NE, SE, SW, NW) if bits & b]
    if len(have) == 1:
        a = have[0]
        (dx, dy), (ex, ey) = ARM[a]
        nx, ny = -dy, dx
        cx, cy = MID, MID
        for s in (-1, 1):
            p0 = (ex + nx * s * LANE, ey + ny * s * LANE)
            p1 = (cx + nx * s * LANE, cy + ny * s * LANE)
            out.append(_extend(_line(p0, p1), ext)[:-1])
        # loop beyond the centre: half circle from one lane to the other, bulging away from the arm
        pts = []
        for i in range(25):
            t = math.pi * i / 24
            pts.append((cx + LANE * (-math.cos(t) * nx + math.sin(t) * dx), cy + LANE * (-math.cos(t) * ny + math.sin(t) * dy)))
        out.append(pts)
        return out
    for i, a in enumerate(have):
        for b in have[i + 1:]:
            if OPP[a] == b:
                (dx, dy), (ex, ey) = ARM[a]
                (_, _), (fx, fy) = ARM[b]
                nx, ny = -dy, dx
                for s in (-1, 1):
                    out.append(_extend(_line((ex + nx * s * LANE, ey + ny * s * LANE),
                                             (fx + nx * s * LANE, fy + ny * s * LANE)), ext))
            else:
                cx, cy = CURVES[a | b]
                a0, a1 = corner_angles(cx, cy)
                # crossroads: only the tight turns (all eight would be a tangle)
                for r in ((MID - LANE,) if len(have) == 4 else (MID - LANE, MID + LANE)):
                    out.append(_extend(arc(cx, cy, r, a0, a1, n=max(8, int(r * 2))), ext))
    return out


def offset(path, d):
    out = []
    for i, (x, y) in enumerate(path):
        a = path[max(0, i - 1)]
        b = path[min(len(path) - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1.0
        out.append((x - dy / L * d, y + dx / L * d))
    return out


def _length(path):
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(path, path[1:]))


def _at(path, s):
    for a, b in zip(path, path[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if s <= L or b is path[-1]:
            t = s / L if L else 0
            return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), ((b[0] - a[0]) / (L or 1), (b[1] - a[1]) / (L or 1))
        s -= L
    return path[-1], (1, 0)


# ---------------------------------------------------------------- track

def track_band(path, z, rnd, k):
    """One track: slab band (slabs of slightly different tone, dark joints), grooved rails."""
    mats = [gmat(c, "concrete") for c in SLAB_COL]
    L = _length(path)
    # slabs: cut the band into pieces of SLAB along the path, phase fixed to the tile edge
    n = max(1, int(round(L / SLAB)))
    step = L / n
    for i in range(n):
        s0, s1 = i * step, (i + 1) * step
        seg = [_at(path, s0 + (s1 - s0) * j / 4)[0] for j in range(5)]
        strip(seg, BAND, z - 0.004, z, mats[rnd.randrange(len(mats))], "slab")
        p, (ux, uy) = _at(path, s1)
        if i < n - 1:
            strip([(p[0] + uy * BAND / 2, p[1] - ux * BAND / 2), (p[0] - uy * BAND / 2, p[1] + ux * BAND / 2)],
                  0.07, z, z + 0.002, gmat("#55534e", "flat"), "joint")
    # oil stain down the middle
    strip(path, 0.7, z, z + 0.0015, gmat("#6a6862", "concrete"), "stain")
    mr, mg = gmat(RAIL_TOP, "flat"), gmat(GROOVE, "flat")
    for s in (-1, 1):
        r = offset(path, s * GAUGE / 2)
        strip(r, 0.18, z, z + 0.012, mr, "rail")
        strip(offset(path, s * (GAUGE / 2 - 0.15)), 0.12, z, z + 0.008, mg, "groove")
        # rust and dirt along the outer side of the rail
        strip(offset(path, s * (GAUGE / 2 + 0.14)), 0.1, z, z + 0.004, gmat("#6a5a4c", "concrete"), "rust")


def _ztrack(i):
    return 0.03 + i * 0.0035


@kind
def overlay(bits=5, slope=0, seed=0):
    before = set(bpy.data.objects)
    rnd = random.Random(seed * 17 + bits)
    for i, p in enumerate(paths(bits)):
        track_band(p, _ztrack(i), rnd, i)
    drape(new_objs(before), slope)


# a tram line of its own (обособленное полотно): open track on brown slag ballast. No grass in it: the same
# sprites lie on grass, snow, desert, town pavement and bridge decks.
BED, BED_EDGE = "#6e5026", "#523e24"
SLEEPER_COL = ("#9a9282", "#928a7a", "#a29a8a")          # old concrete, light against the bed: the ladder shows at 1x
SLEEPER_L, SLEEPER_W, SLEEPER_P = 2.75, 0.46, 1.34       # length, width, spacing


def open_track(ps, straight, rnd, z):
    """Sleepers of the tracks `straight` (indices into ps), then all rails above every sleeper."""
    mats = [gmat(c, "concrete") for c in SLEEPER_COL]
    for i in straight:
        path = ps[i]
        L = _length(path)
        n = max(1, int(round(L / SLEEPER_P)))
        for k in range(n):
            (x, y), (ux, uy) = _at(path, (k + 0.5) * L / n)
            h = SLEEPER_L / 2
            strip([(x + uy * h, y - ux * h), (x - uy * h, y + ux * h)], SLEEPER_W, z, z + 0.02 + 0.0011 * i,
                  mats[rnd.randrange(3)], "sleeper")
    mr, mg = gmat("#aeaea8", "flat"), gmat("#3c2e22", "flat")
    for i, path in enumerate(ps):
        for s in (-1, 1):
            strip(offset(path, s * GAUGE / 2), 0.36, z, z + 0.034 + i * 0.0009, mg, "railfoot")
            strip(offset(path, s * GAUGE / 2), 0.2, z, z + 0.052 + i * 0.0009, mr, "rail")


@kind
def ground(bits=5, slope=0, seed=0):
    """Tram-only tile: brown ballast in the road's outline, both tracks on sleepers. (It was asphalt with the
    slab bands of overlay(): at 1x that looked like a road with trams.)"""
    before = set(bpy.data.objects)
    rnd = random.Random(seed * 29 + bits * 3 + slope)
    z = 0.01
    for s in road_shapes(bits):
        poly(s, z, gmat(BED_EDGE, "gravel"), "bed_edge")
    for s in road_shapes(bits, A + 0.5, B - 0.5):
        poly(s, z + 0.002, gmat(BED, "gravel"), "bed")
    ps = paths(bits)
    n = bits.bit_count()
    # junctions: sleepers only under the straight tracks (the first two per through direction), or they tangle
    through = [i for i, p in enumerate(ps) if abs(p[0][0] - p[-1][0]) < 0.01 or abs(p[0][1] - p[-1][1]) < 0.01]
    if n <= 2:
        through = range(len(ps))
    elif n == 4:                                       # crossroads: one direction runs through
        through = through[:2]
    open_track(ps, through, rnd, z + 0.004)
    drape(new_objs(before), slope)


# ---------------------------------------------------------------- catenary

# poles: mid-edge (beside a straight road) and corner positions
P_NW, P_SE, P_NE, P_SW = (MID, 0.8), (MID, TILE - 0.8), (0.8, MID), (TILE - 0.8, MID)
C_N, C_W, C_E, C_S = (0.8, 0.8), (TILE - 0.8, 0.8), (0.8, TILE - 0.8), (TILE - 0.8, TILE - 0.8)
FRONT_POLES = (P_SE, P_SW, C_S)


def layout(bits):
    """(poles, spans) for road bits; spans are pole pairs."""
    if bits.bit_count() == 1:
        bits = NE | SW if bits & (NE | SW) else NW | SE
    if bits == NE | SW:
        return [P_NW, P_SE], [(P_NW, P_SE)]
    if bits == NW | SE:
        return [P_NE, P_SW], [(P_NE, P_SW)]
    if bits in CURVES:
        inner = {NW | SW: C_W, NW | NE: C_N, SE | NE: C_E, SW | SE: C_S}[bits]
        outer = {C_W: C_E, C_N: C_S, C_E: C_W, C_S: C_N}[inner]
        return [inner, outer], [(inner, outer)]
    return [C_N, C_W, C_E, C_S], [(C_N, C_S), (C_W, C_E)]


def _wire_mats():
    return (mat("#4a4440", rough=0.45, metal=0.5, tex="flat"),      # contact wire
            mat("#6e6a64", rough=0.5, metal=0.3, tex="flat"))       # span wire, hangers


def pole(x, y, z, top=POLE_H, lamp=False, toward=(1, 0)):
    """Stepped tubular steel pole on a concrete foot, ball finial; lamp: a street light on a
    bracket reaching over the road."""
    mp = mat(POLE, rough=0.55, metal=0.4, tex="metal")
    cyl(x, y, z - 0.3, z + 0.35, 0.3, mat("#8c8a82", tex="panel"), n=10)
    cyl(x, y, z + 0.35, z + 3.0, 0.2, mp, n=10)
    cyl(x, y, z + 3.0, z + 3.15, 0.2, mp, n=10, r1=0.15)
    cyl(x, y, z + 3.15, z + top, 0.15, mp, n=10, r1=0.12)
    ball(x, y, z + top + 0.12, 0.17, mp, n=10)
    # span wire clamp ring
    cyl(x, y, z + SPAN - 0.1, z + SPAN + 0.1, 0.19, mat("#3a3836", tex="flat"), n=10)
    if lamp:
        tx, ty = toward
        L = math.hypot(tx, ty) or 1
        tx, ty = tx / L, ty / L
        h = z + top - 0.6
        limb((x, y, h), (x + tx * 1.6, y + ty * 1.6, h + 0.35), 0.06, 0.05, mp, n=6)
        hx, hy, hz = x + tx * 1.7, y + ty * 1.7, h + 0.3
        box(hx - 0.35, hy - 0.35, hz - 0.22, hx + 0.35, hy + 0.35, hz + 0.05, mp)
        box(hx - 0.28, hy - 0.28, hz - 0.3, hx + 0.28, hy + 0.28, hz - 0.22, mat("#e8c878", emit=1.5, tex="flat"))


def _seg_x(p, q, a, b):
    """Intersection point of segments pq and ab in plan (or None) and its parameter on ab."""
    r = (q[0] - p[0], q[1] - p[1])
    s = (b[0] - a[0], b[1] - a[1])
    den = r[0] * s[1] - r[1] * s[0]
    if abs(den) < 1e-9:
        return None
    t = ((a[0] - p[0]) * s[1] - (a[1] - p[1]) * s[0]) / den
    u = ((a[0] - p[0]) * r[1] - (a[1] - p[1]) * r[0]) / den
    if 0 <= t <= 1 and 0 <= u <= 1:
        return (p[0] + r[0] * t, p[1] + r[1] * t), u
    return None


def catenary(bits, slope=0, part="front", deck=False, lamps=True, hz=None):
    """Wires and poles. hz(x, y): ground height (default: the slope's surface). deck: bridge -
    poles stand on the parapets (no foot, a base plate), no lamps."""
    if hz is None:
        hz = lambda x, y: height(x, y, slope)
    cm, sm = _wire_mats()
    poles, spans = layout(bits)
    if part == "back":
        for p in poles:
            if p not in FRONT_POLES:
                pole(p[0], p[1], hz(*p), lamp=lamps and not deck, toward=(MID - p[0], MID - p[1]))
        return
    for p in poles:
        if p in FRONT_POLES:
            pole(p[0], p[1], hz(*p), lamp=lamps and not deck, toward=(MID - p[0], MID - p[1]))
    # span wires: sagging, from clamp to clamp
    span_pts = []
    for a, b in spans:
        za, zb = hz(*a) + SPAN, hz(*b) + SPAN
        pts = []
        for i in range(13):
            t = i / 12
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            z = za + (zb - za) * t - 0.45 * (1 - (2 * t - 1) ** 2)
            pts.append((x, y, z))
        for p0, p1 in zip(pts, pts[1:]):
            limb(p0, p1, 0.05, 0.05, sm, n=5)
        span_pts.append(pts)
        # insulators near both poles
        for p0, p1 in ((pts[0], pts[1]), (pts[-1], pts[-2])):
            q = tuple(p0[k] + (p1[k] - p0[k]) * 0.5 for k in range(3))
            limb(p0, q, 0.08, 0.08, mat("#6a4a36", rough=0.35, tex="flat"), n=6)
    # contact wires over the track centre lines, with hangers where they pass under a span
    for path in paths(bits, ext=0.15):
        pts = [(x, y, hz(x, y) + CW) for x, y in path]
        for p0, p1 in zip(pts, pts[1:]):
            limb(p0, p1, 0.065, 0.065, cm, n=5)
        for sp in span_pts:
            for s0, s1 in zip(sp, sp[1:]):
                for p0, p1 in zip(path, path[1:]):
                    hit = _seg_x(p0, p1, s0[:2], s1[:2])
                    if hit:
                        (x, y), u = hit
                        zs = s0[2] + (s1[2] - s0[2]) * u
                        zc = hz(x, y) + CW
                        limb((x, y, zc), (x, y, zs), 0.03, 0.03, sm, n=4)
                        # short cross bar holding the wire
                        box(x - 0.12, y - 0.12, zc, x + 0.12, y + 0.12, zc + 0.12, sm)


@kind
def wires(bits=5, slope=0, part="front", deck=False):
    catenary(bits, slope, part, deck=deck)


@kind
def tunnel_wires(d="NE"):
    """Wires at a tunnel mouth: from the open tile edge to the portal, ending at a bracket."""
    cm, sm = _wire_mats()
    # direction into the tunnel (towards the hill): the open edge is opposite
    into = {"NE": (-1, 0), "SE": (0, 1), "SW": (1, 0), "NW": (0, -1)}[d]
    start = {"NE": (TILE + 0.2, MID), "SE": (MID, -0.2), "SW": (-0.2, MID), "NW": (MID, TILE + 0.2)}[d]
    end_t = 6.5
    nx, ny = -into[1], into[0]
    for s in (-1, 1):
        a = (start[0] + nx * s * LANE, start[1] + ny * s * LANE)
        b = (a[0] + into[0] * end_t, a[1] + into[1] * end_t)
        limb((a[0], a[1], CW), (b[0], b[1], CW), 0.05, 0.05, cm, n=5)
        ins = mat("#6a4a36", rough=0.35, tex="flat")
        c = (a[0] + into[0] * (end_t - 0.9), a[1] + into[1] * (end_t - 0.9))
        limb((c[0], c[1], CW), (b[0], b[1], CW), 0.08, 0.08, ins, n=6)
    # cross beam at the end, anchored in the portal
    e = (start[0] + into[0] * end_t, start[1] + into[1] * end_t)
    mp = mat(POLE, rough=0.55, metal=0.4, tex="metal")
    limb((e[0] - nx * 3.6, e[1] - ny * 3.6, CW + 0.3), (e[0] + nx * 3.6, e[1] + ny * 3.6, CW + 0.3), 0.08, 0.08, mp, n=6)


def build(kind, **kw):
    KINDS[kind](**kw)
