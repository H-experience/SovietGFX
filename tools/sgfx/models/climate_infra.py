"""Climate copies of the temperate infrastructure ground sprites: roads, rail track, level crossings
and tunnel portals (models infra, infra_rail, infra_tunnel), for the sub-arctic and sub-tropical
climate grfs and for the snow sprites of the base grf.

The temperate model is built unchanged, with its grass materials (weeds at the road edge and
beside the ballast, the earth over tunnel portals) swapped for the climate's ground, and then a
cover is laid over it:

  tundra  sub-arctic below the snow line: brown sedge instead of green weeds, nothing else
  snow    above the snow line (base sprites 1037.., 1351.., 1378.., 2397.., 2421..): ploughed snow
          banks along the roads, compacted grey snow on the asphalt with dark wheel ruts, snow in
          the ballast up to the sleeper tops, white earth over the tunnel portals
  steppe  sub-tropical grass: straw-coloured weeds
  desert  sub-tropical desert: sand shoulders, sand blown over the asphalt edges and into the
          ballast

infra_post.py lays the climate ground sprite under the render (the job's ground=), as for the
temperate sprites. Jobs: climate_jobs_infra.py; build: tools/sgfx/climate_infra_build.sh.
"""
import importlib
import math
import random
import bpy
import kit
from models import infra as I

GRASS_MAP = {
    "tundra": {"#5c6c3c": "#6a6446", "#5c6a3a": "#5e5a3e", "#4c6430": "#5b5f40", "#3c5428": "#4a4632"},
    "snow": {"#5c6c3c": "#d6dadc", "#5c6a3a": "#d0d4d8", "#4c6430": "#d2d5d6", "#3c5428": "#a4a6a0"},
    "steppe": {"#5c6c3c": "#7f7a50", "#5c6a3a": "#8a8058", "#4c6430": "#6a6743", "#3c5428": "#505638"},
    "desert": {"#5c6c3c": "#8a8058", "#5c6a3a": "#9a8e60", "#4c6430": "#a28e6a", "#3c5428": "#5a5638"},
}

# packed snow light enough that snow towns do not get the darkest roads on screen (review L5)
SNOW, SNOW_PACKED, SNOW_DIRTY, RUT = "#d2d5d6", "#c2c1bc", "#a39f97", "#8a867e"
SAND, SAND_DARK = "#a8946e", "#94805c"


def _patch(cover):
    """Swap the grass colours of every gmat() the infra models make (they import it by name)."""
    orig = I.gmat
    cmap = GRASS_MAP[cover]

    def g(color, tex="asphalt"):
        if tex == "grass":
            color = cmap.get(color.lower(), color)
        return orig(color, tex)
    mods = [importlib.import_module("models." + n) for n in ("infra", "infra_rail", "infra_tunnel")]
    saved = [(m, m.gmat) for m in mods]
    for m in mods:
        m.gmat = g
    return lambda: [setattr(m, "gmat", f) for m, f in saved]


# ---------------------------------------------------------------- roads

RUTS = (4.5, 6.5, 9.5, 11.5)       # wheel paths across the road (A = 3.2 .. B = 12.8)


def rut_paths(bits):
    if I.is_curve(bits):
        cx, cy = I.CURVES[bits]
        a0, a1 = I.corner_angles(cx, cy)
        return [I.arc(cx, cy, r, a0, a1) for r in RUTS]
    out = []
    n = len(I.arms(bits))
    for bit in I.arms(bits):
        # through roads: the ruts run on; junctions: they stop at the crossing box (trodden flat);
        # dead ends: a little way into the turning space
        end_lo, end_hi = (I.B, I.A) if n == 2 else ((I.A, I.B) if n > 2 else (I.B - 1.0, I.A + 1.0))
        for r in RUTS:
            if bit == I.NE:
                out.append([(-0.5, r), (end_lo, r)])
            elif bit == I.SW:
                out.append([(end_hi, r), (I.TILE + 0.5, r)])
            elif bit == I.NW:
                out.append([(r, -0.5), (r, end_lo)])
            else:
                out.append([(r, end_hi), (r, I.TILE + 0.5)])
    return out


def band(pts, w, z, m, name="band"):
    """A flat band of width w along a polyline (one polygon), at height z."""
    left, right = [], []
    for i, (x, y) in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        d = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / d * w / 2, dx / d * w / 2
        left.append((x + nx, y + ny))
        right.append((x - nx, y - ny))
    return I.poly(left + right[::-1], z, m, name)


def _blob(cx, cy, r, rnd, n=9, sx=1.0, sy=1.0):
    return [(cx + sx * r * math.cos(2 * math.pi * k / n) * rnd.uniform(0.6, 1.25),
             cy + sy * r * math.sin(2 * math.pi * k / n) * rnd.uniform(0.6, 1.25)) for k in range(n)]


def _edge_points(bits, rnd, n, a=I.A, b=I.B):
    """n random points on the road's edges (away from the tile edges) with their inward normal."""
    lines = I.kerb_lines(bits, a, b)
    out = []
    for _ in range(n * 4):
        if len(out) >= n:
            break
        line = rnd.choice(lines)
        k = rnd.randrange(len(line) - 1)
        (x0, y0), (x1, y1) = line[k], line[k + 1]
        t = rnd.random()
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        if not (1.2 < x < 14.8 and 1.2 < y < 14.8):
            continue
        # inward: towards the road surface
        L = math.hypot(x1 - x0, y1 - y0) or 1.0
        nx, ny = -(y1 - y0) / L, (x1 - x0) / L
        if not I.inside(x + nx * 0.6, y + ny * 0.6, bits):
            nx, ny = -nx, -ny
        out.append((x, y, nx, ny))
    return out


def road_cover(cover, bits, seed, town=False):
    rnd = random.Random(seed * 17 + bits)
    z = 0.01
    if cover == "snow":
        # the gravel shoulder under snow (below the asphalt layer), ploughed banks beyond it
        for s in I.road_shapes(bits, I.A - 1.2, I.B + 1.2):
            I.poly(s, z - 0.003, I.gmat(SNOW, "concrete"), "snow_shoulder")
        m_bank = I.gmat(SNOW, "concrete")
        for k, line in enumerate(I.kerb_lines(bits, I.A - 0.9, I.B + 0.9)):
            # (banks meeting at a corner must not share their top plane: coplanar faces shade black)
            I.strip(line, 1.1, -0.05 - 0.003 * k, 0.22 + 0.013 * k, m_bank, "bank")
        # compacted snow on the asphalt, dark wheel ruts
        for s in I.road_shapes(bits, I.A + 0.15, I.B - 0.15):
            I.poly(s, z + 0.012, I.gmat(SNOW_PACKED, "concrete"), "packed")
        # (flat bands: thin strips' side faces shade black in Cycles)
        m_rut = I.gmat(RUT, "asphalt")
        for k, p in enumerate(rut_paths(bits)):
            band(p, 0.45, z + 0.0135 + 0.0002 * k, m_rut, "rut")
        # grimy snow at the road edges (sand and soot from the gritting lorries)
        m_dirt = I.gmat(SNOW_DIRTY, "concrete")
        for k, line in enumerate(I.kerb_lines(bits, I.A - 0.1, I.B + 0.1)):
            band(line, 0.7, z + 0.0125 + 0.0001 * k, m_dirt, "slush")
    elif cover == "desert":
        for s in I.road_shapes(bits, I.A - 1.2, I.B + 1.2):
            I.poly(s, z - 0.003, I.gmat(SAND, "gravel"), "sand_shoulder")
        # sand tongues blown over the asphalt edge
        ms = [I.gmat(SAND, "concrete"), I.gmat(SAND_DARK, "concrete")]
        for k, (x, y, nx, ny) in enumerate(_edge_points(bits, rnd, 7)):
            r = rnd.uniform(0.6, 1.4)
            cx, cy = x + nx * r * 0.3, y + ny * r * 0.3
            pts = _blob(cx, cy, r, rnd, sx=1.0, sy=1.0)
            pts = [(min(15.6, max(0.4, px)), min(15.6, max(0.4, py))) for px, py in pts]
            I.poly(pts, z + 0.012 + k * 0.0006, rnd.choice(ms), "drift")
    elif cover in ("tundra", "steppe"):
        pass


# ---------------------------------------------------------------- track

def track_cover(cover, tracks, parts, seed):
    from models import infra_rail as R
    rnd = random.Random(seed * 29 + len(tracks))
    if cover == "snow":
        m = I.gmat(SNOW, "concrete")
        made = []
        before = set(bpy.data.objects)
        if R.hull_fill(tracks, parts):
            R.junction_fill(tracks, m)
        for i, t in enumerate(tracks):
            R.ballast(R.TRACKS[t], 0.012 + i * 0.004, m)
        # snow up to just above the ballast top: the sleepers show a few centimetres; the junction
        # fill must not lie in the temperate fill's plane (coplanar faces render black in Cycles)
        for o in I.new_objs(before):
            if o.name.startswith("fill"):
                for v in o.data.vertices:
                    v.co.z += 0.03
        if parts not in ("ballast", "ground"):
            md = I.gmat(SNOW_DIRTY, "concrete")
            for i, t in enumerate(tracks):
                a, b, ux, uy, L = R.ext(R.TRACKS[t])
                nx, ny = -uy, ux
                zz = R.BH + 0.012 + i * 0.004 + 0.002   # (0.004: the next piece's snow plane, black)
                q = R.Mesh(md, "soot")
                # (narrow: between the rails only, so at 1x the dark rails still read against white snow)
                q.quad((a[0] - nx * 0.45, a[1] - ny * 0.45, zz), (b[0] - nx * 0.45, b[1] - ny * 0.45, zz),
                       (b[0] + nx * 0.45, b[1] + ny * 0.45, zz), (a[0] + nx * 0.45, a[1] + ny * 0.45, zz))
                q.done()
    elif cover == "desert":
        m = I.gmat(SAND, "concrete")
        for i, t in enumerate(tracks):
            # sand banked against the ballast shoulders
            R.ballast(R.TRACKS[t], -0.2 + i * 0.004, m)
        ms = [I.gmat(SAND, "concrete"), I.gmat(SAND_DARK, "concrete")]
        for k in range(3 if parts not in ("ballast", "ground") else 5):
            t = rnd.choice(tracks)
            a, b, ux, uy, L = R.ext(R.TRACKS[t], 0.0)
            s = rnd.uniform(1.0, L - 1.0)
            off = rnd.uniform(-1.6, 1.6)
            cx, cy = a[0] + ux * s - uy * off, a[1] + uy * s + ux * off
            if not (1.0 < cx < 15.0 and 1.0 < cy < 15.0):
                continue
            I.poly(_blob(cx, cy, rnd.uniform(0.5, 1.1), rnd), R.BH + 0.005 + k * 0.0006, rnd.choice(ms), "drift")


# ---------------------------------------------------------------- tunnels

def tunnel_cover(cover, d, road, part):
    if cover != "snow" or part != "ground":
        return
    # snow on the cutting floor beside the road / ballast (the retaining walls stay bare)
    from models.infra_tunnel import TFrame, PORTAL_U
    F = TFrame(d)
    m = I.gmat(SNOW, "concrete")
    if road:
        F.box(-1.0, 1.6, -0.03, PORTAL_U - 0.2, I.A, 0.004, m)
        F.box(-1.0, I.B, -0.03, PORTAL_U - 0.2, 14.4, 0.004, m)
    else:
        F.box(-1.0, 1.6, -0.02, PORTAL_U - 0.2, 5.4, 0.02, m)
        F.box(-1.0, 10.6, -0.02, PORTAL_U - 0.2, 14.4, 0.02, m)


def build(model, cover, **kw):
    restore = _patch(cover)
    try:
        mod = importlib.import_module("models." + model)
        mod.build(**kw)
        kind = kw.get("kind")
        before = set(bpy.data.objects)
        if model == "infra" and kind == "road":
            road_cover(cover, kw.get("bits", 5), kw.get("seed", 0), kw.get("town", False))
            I.drape(I.new_objs(before), kw.get("slope", 0))
        elif model == "infra_rail" and kind == "track":
            track_cover(cover, kw.get("tracks", ("x",)), kw.get("parts", "all"), kw.get("seed", 0))
            I.drape(I.new_objs(before), kw.get("slope", 0))
        elif model == "infra_rail" and kind == "crossing":
            road_cover(cover, 5, kw.get("seed", 0) + 40, kw.get("town", False))
            if kw.get("axis", "x") == "y":
                from models.infra_rail import swap_xy
                swap_xy(I.new_objs(before))
        elif model == "infra_tunnel":
            tunnel_cover(cover, kw.get("d", "NE"), kw.get("road", False), kw.get("part", "ground"))
    finally:
        restore()
