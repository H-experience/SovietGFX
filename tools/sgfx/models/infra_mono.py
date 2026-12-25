"""Monorail and maglev infrastructure: guideways, junctions, level crossings, and the station, depot,
bridge and tunnel sprites of these two rail types (OpenTTD's base sprites 1087-1250, 1382-1405,
2373-2388, 2405-2420, 2581-2592, 4324-4403; ids and layout: docs/design/MONO_IDS.md, jobs: jobs_mono.py).

Late-Soviet futurism to go with the ER200 / rail_future.py stock:

  monorail  a narrow precast concrete straddle beam (ALWEG style) on Y piers every 8 m, haunched (thin at
            the joints), over the plain ground; wear lanes on top, steel power rails on its flanks
  maglev    a wide flat concrete deck on a haunched box girder and T piers, the linear motor's dark
            reaction rail along the middle of the top

The vehicles (rail_future.py) are built with their rail head at z = 0 and line up with the plain
track's rail heads (infra_rail.py: BH + 0.28 above the ground); their skirts start 0.18 m above that.
The guideway tops lie higher (TOP), inside the skirts: the trains straddle the beam, which shows only
ahead of and behind them, and their alignment on screen stays the plain track's.

Track pieces run between tile-edge midpoints as in infra_rail.py and are draped over the slope.
Junctions: OpenTTD draws a junction ground (here the plain ground, nothing of any piece) and then one
overlay per piece in the order X, Y, Upper, Lower, Left, Right. An overlay drawn later must not paint
its beam's flank over the top of a beam drawn earlier: the overlays are composed by mono_post.py from
three layers per piece, "T" (the beam top), "S" (the body, with the top as a holdout) and "D" (shadow).
"""
import importlib
import math
import random
import bpy
import kit
from models import site
from kit import mat, box, cyl
from models.infra import TILE, LEVEL, gmat, drape, new_objs, poly
from models import infra_rail as R
from models.infra_shade import shade

TRACKS = R.TRACKS
# our own kinds (models.infra.KINDS is shared: infra_rail and infra_station register "track" and "station")
KINDS = {}


def kind(f):
    KINDS[f.__name__] = f
    return f

PIECES = R.PIECES

# Per rail type, as a Soviet ministry would have built it (docs/design/MONO_DESIGN.md): massive precast concrete,
# no ballast or bed, the guideway on piers over the plain ground, so the beam alone shows where track is.
GEO = {
    # monorail: a deep, narrow precast straddle beam (ALWEG-like) on short Y piers
    "mono": dict(top=2.1, hw=0.62, bottom=0.85, thin=0.3, side="#a29e94", top_c="#a6a298", wear="#66645e",
                 pier="#96928a", edge="#55534e", edge_w=0.12),
    # maglev (after the TP-05 / Yerevan guideway): a wide flat deck on a box girder and T piers, dark steel
    # levitation rails under the deck wings, the linear motor's reaction rail along the middle of the top
    "maglev": dict(top=1.75, hw=1.2, deck=0.3, box_hw=0.66, box_lo=0.9, side="#aaa69c", top_c="#aca89e",
                   wear="#44464a", pier="#9a968c", edge="#55534e", edge_w=0.12),
}
PIER_PITCH = 8.0          # piers at 4 m and 12 m along straight pieces (every tile), mid-way on diagonals
# The beam stands above the ground, so on screen its last bit at the two edges that face the viewer lies over this tile's
# ground, but belongs to the neighbour in front. The game draws a tile on a foundation after its flat neighbours: its
# ground then covered that bit and left a gap in the beam. So track up or down a slope (the usual one on
# a foundation) goes on PAST beyond those two edges
# (PAST_BOX); the sprite's outline (infra_post.finish) cuts off what lies outside the tile. Not flat track and the
# junction overlays: where the next piece turns off, their longer ends stuck out beside it as spikes.
PAST = 3.5
TILE_BOX = (0.0, 0.0, TILE, TILE)
PAST_BOX = (0.0, 0.0, TILE + PAST, TILE + PAST)


TOP_PARTS = {"C": ("gtop",), "G": ("gtop_wear", "gtop_rail"), "E": ("gtop_edge", "gtop_line", "gtop_joint")}


def _layer(objs, what, layer):
    """Layer renders for the junction overlays (what: body, top or shadow): S the body with the top
    held out, T the top only, D the shadow on the ground with the piece itself held out."""
    hold = {"S": ("top",), "T": (), "D": ("body", "top")}.get(layer, ())
    show = {"S": ("body", "top"), "T": ("top",), "D": ("body", "top", "shadow")}.get(layer)
    if layer in TOP_PARTS:       # one part of the top: its concrete, its running lanes, or its outline and joints
        for o in objs:
            if o.name.split(".")[0] not in TOP_PARTS[layer]:
                o.hide_render = True         # not only from the camera: the lines lie so close that they would shade the concrete
        return
    for o in objs:
        if what in hold:
            o.is_holdout = True
        elif show is not None and what not in show:
            o.visible_camera = False


SUN = (0.8, 0.28)          # ground offset of a shadow per metre of height (render.py's sun (1, .35, 1.25))


def hull(pts):
    pts = sorted(set(pts))
    if len(pts) < 3:
        return pts
    cross = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], p) <= 0:
            hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]


def clip_poly(pts, box):
    """Sutherland-Hodgman: the polygon cut to the box (x0, y0, x1, y1)."""
    x0, y0, x1, y1 = box
    for inside, cut in ((lambda p: p[0] >= x0, lambda p, q: (x0, p[1] + (q[1] - p[1]) * (x0 - p[0]) / (q[0] - p[0]))),
                        (lambda p: p[0] <= x1, lambda p, q: (x1, p[1] + (q[1] - p[1]) * (x1 - p[0]) / (q[0] - p[0]))),
                        (lambda p: p[1] >= y0, lambda p, q: (p[0] + (q[0] - p[0]) * (y0 - p[1]) / (q[1] - p[1]), y0)),
                        (lambda p: p[1] <= y1, lambda p, q: (p[0] + (q[0] - p[0]) * (y1 - p[1]) / (q[1] - p[1]), y1))):
        out = []
        for i, p in enumerate(pts):
            q = pts[(i + 1) % len(pts)]
            if inside(p):
                out.append(p)
                if not inside(q):
                    out.append(cut(p, q))
            elif inside(q):
                out.append(cut(p, q))
        pts = out
        if not pts:
            return []
    return pts


class Run:
    """A straight run of guideway from a to b: band(h0, h1) gives the plan polygon of a strip between
    the offsets h0 and h1 across, cut to `clip` (TILE_BOX: cut along the tile's
    edges, so a joint lines up with any neighbouring piece; a little longer at the two edges in front)."""

    def __init__(self, a, b, clip=TILE_BOX):
        self.a, self.b, self.clip = a, b, clip
        ux, uy = b[0] - a[0], b[1] - a[1]
        self.L = math.hypot(ux, uy)
        self.u = (ux / self.L, uy / self.L)
        self.n = (-self.u[1], self.u[0])
        self.vertical = abs(self.u[0] - self.u[1]) < 1e-6      # along the view: left and right pieces

    def at(self, t, s=0.0):
        return (self.a[0] + self.u[0] * t + self.n[0] * s, self.a[1] + self.u[1] * t + self.n[1] * s)

    def band(self, h0, h1, t0=None, t1=None):
        e = 4.0 if self.clip else 0.0
        t0 = -e if t0 is None else t0
        t1 = self.L + e if t1 is None else t1
        pts = [self.at(t0, h0), self.at(t1, h0), self.at(t1, h1), self.at(t0, h1)]
        return clip_poly(pts, self.clip) if self.clip and t0 < 0 or self.clip and t1 > self.L else pts


def prism(pts, z0, z1, m, name="prism", top=False):
    """A vertical prism over a plan polygon from z0 to z1 (sides and bottom; the top only if asked)."""
    n = len(pts)
    if n < 3:
        return None
    verts = [(x, y, z0) for x, y in pts] + [(x, y, z1) for x, y in pts]
    faces = [tuple(range(n - 1, -1, -1))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    if top:
        faces.append(tuple(range(n, 2 * n)))
    o = kit.mesh(verts, faces, m, name)
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(o.data)
    bm.free()
    return o


# The beams are haunched: deep over the piers, only a thin slab at the tile edges and in the middle of a
# straight tile, the places where pieces of one tile meet or cross. There a later overlay's flank would
# lie on the top of an earlier beam and has to be cut out (mono_post.py); on a thin slab that cut is a
# hair line, so nothing needs to be put back into the shared junction grounds (no phantom bits).
HAUNCH = {"straight": (1.0, 2.5), "diagonal": (1.7, 3.9)}      # (thin up to, full depth from) this far from a joint


def haunch(t, L, phase=0.0):
    """0 (thin slab) .. 1 (full depth) at t along a run. Diagonals (L != TILE, not on a bridge) have
    their joints at both ends, everything else every 8 m of the tile. Past the tile's edge it stays thin."""
    if (t < 0 or t > L) and phase == 0:
        return 0.0
    if abs(L - TILE / math.sqrt(2)) < 0.01:
        d, (a, b) = min(t, L - t), HAUNCH["diagonal"]
    else:
        m = (t + phase) % PIER_PITCH
        d, (a, b) = min(m, PIER_PITCH - m), HAUNCH["straight"]
    return min(1.0, max(0.0, (d - a) / (b - a)))


def haunch_breaks(L, phase=0.0):
    """The distances along a run where the underside changes slope (with the ends, run past them)."""
    out = {-4.0, 0.0, L, L + 4.0}
    if abs(L - TILE / math.sqrt(2)) < 0.01:
        a, b = HAUNCH["diagonal"]
        out |= {a, b, L - b, L - a}
    else:
        a, b = HAUNCH["straight"]
        k = math.floor((-4.0 + phase) / PIER_PITCH)
        while k * PIER_PITCH - phase < L + 4.0 + b:
            j = k * PIER_PITCH - phase
            out |= {t for t in (j - b, j - a, j + a, j + b) if -4.0 < t < L + 4.0}
            k += 1
    return sorted(out)


def haunch_spans(L, phase=0.0):
    """[(t0, t1)] of the deep parts of a run (half way up the haunches)."""
    if abs(L - TILE / math.sqrt(2)) < 0.01:
        m = sum(HAUNCH["diagonal"]) / 2
        return [(m, L - m)]
    m = sum(HAUNCH["straight"]) / 2
    out = []
    j = math.floor(phase / PIER_PITCH) * PIER_PITCH - phase
    while j < L:
        t0, t1 = max(0.0, j + m), min(L, j + PIER_PITCH - m)
        if t1 - t0 > 0.2:
            out.append((t0, t1))
        j += PIER_PITCH
    return out


def girder(run, h0, h1, zlow, z1, m, name, phase=0.0, closed=True):
    """A strip of the beam between the offsets h0 and h1 with the haunched underside zlow(k) (k from
    haunch()), up to z1, as one prism per straight bit of the underside."""
    br = haunch_breaks(run.L, phase)
    if not run.clip:
        br = sorted({min(run.L, max(0.0, t)) for t in br})
    for t0, t1 in zip(br, br[1:]):
        pts = [run.at(t0, h0), run.at(t1, h0), run.at(t1, h1), run.at(t0, h1)]
        if run.clip:
            pts = clip_poly(pts, run.clip)
        o = prism(pts, 0.0, z1, m, name)
        if o is None:
            continue
        for v in o.data.vertices:
            if v.co.z < z1 - 1e-6:
                t = (v.co.x - run.a[0]) * run.u[0] + (v.co.y - run.a[1]) * run.u[1]
                v.co.z = zlow(haunch(min(t1 - 1e-4, max(t0 + 1e-4, t)), run.L, phase))
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(o.data)
        bm.free()


def flat(pts, z, m, name):
    if len(pts) >= 3:
        return poly(pts, z, m, name)


def _pier(run, t, rt, z, zb):
    """A pier at distance t along the run, from the ground (z) up to the beam's underside (zb)."""
    g = GEO[rt]
    mp = mat(g["pier"], tex="panel")
    # footing pad, flush with the ground
    prism(run.band(-0.8, 0.8, t - 0.75, t + 0.75), z - 0.05, z + 0.05, gmat("#8c8880", "concrete"), "footing")
    if rt == "mono":
        # Y pier: a column that splays out under the beam (a trapezoid across the run)
        c0, c1 = run.at(t - 0.22), run.at(t + 0.22)
        n = run.n
        lo, hi = 0.24, 0.5
        zm = z + 0.3
        pts_lo = [(c0[0] - n[0] * lo, c0[1] - n[1] * lo), (c1[0] - n[0] * lo, c1[1] - n[1] * lo),
                  (c1[0] + n[0] * lo, c1[1] + n[1] * lo), (c0[0] + n[0] * lo, c0[1] + n[1] * lo)]
        pts_hi = [(c0[0] - n[0] * hi, c0[1] - n[1] * hi), (c1[0] - n[0] * hi, c1[1] - n[1] * hi),
                  (c1[0] + n[0] * hi, c1[1] + n[1] * hi), (c0[0] + n[0] * hi, c0[1] + n[1] * hi)]
        prism(pts_lo, z, zm, mp, "pier")
        verts = [(x, y, zm) for x, y in pts_lo] + [(x, y, zb) for x, y in pts_hi]
        faces = [(3, 2, 1, 0), (4, 5, 6, 7)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)]
        o = kit.mesh(verts, faces, mp, "pier_y")
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(o.data)
        bm.free()
    else:
        # T pier: a column and a cap beam across under the box girder
        prism(run.band(-0.3, 0.3, t - 0.3, t + 0.3), z, zb - 0.12, mp, "pier")
        prism(run.band(-0.85, 0.85, t - 0.32, t + 0.32), zb - 0.12, zb, mp, "pcap")


def guideway(a, b, rt, z=0.0, layer="all", piers=(), k=0, clip=TILE_BOX, joints=True, shadow=True,
             phase=0.0):
    """One straight run of guideway from a to b, cut to `clip` (None: exactly a..b). piers: distances
    along a..b. phase: where along the tile a lies (haunches). k: index of the piece in a multi-piece sprite (keeps coplanar faces apart).
    Returns (body objects, top objects)."""
    g = GEO[rt]
    run = Run(a, b, clip)
    zk = z + 0.003 * k
    gt, hw = g["top"], g["hw"]
    before = set(bpy.data.objects)
    mside = mat(g["side"], tex="panel")
    mj = mat("#6a6760", tex="flat")
    zlo = g["bottom"] if rt == "mono" else g["box_lo"]
    if rt == "mono":
        thin = zk + gt - g["thin"]
        low = lambda h: thin + (zk + zlo - thin) * h
        girder(run, -hw, hw, low, zk + gt, mside, "beam", phase)
        for s in (-1, 1):
            w = s * (hw + 0.006)
            # a weathered drip band along the haunched bottom edge
            girder(run, w - 0.006, w + 0.006, low, zk + gt - g["thin"] * 0.5, mat("#8a867c", tex="panel"), "drip", phase)
            # steel power / guide rail on the flank under the running surface
            w = s * (hw + 0.04)
            prism(run.band(w - 0.03, w + 0.03), zk + gt - 0.2, zk + gt - 0.09,
                  mat("#3a3c3c", rough=0.5, metal=0.5, tex="metal"), "prail")
        wlo, whi = hw + 0.012, zk + gt - 0.2
    else:
        wz = gt - g["deck"]
        prism(run.band(-hw, hw), zk + wz, zk + gt, mside, "deck")
        # dark steel levitation rails under the deck wings, then the box girder down to the piers
        for s in (-1, 1):
            prism(run.band(s * (hw - 0.02) - 0.16 * s, s * (hw - 0.02)), zk + wz - 0.1, zk + wz,
                  mat("#2c2e30", rough=0.45, metal=0.6, tex="metal"), "levrail")
        low = lambda h: zk + wz - 0.01 + (g["box_lo"] - wz + 0.01) * h
        girder(run, -g["box_hw"], g["box_hw"], low, zk + wz, mat("#9a968c", tex="panel"), "box", phase)
        wlo, whi = g["box_hw"], zk + gt - g["deck"]
    # weathering: formwork joints and dark rain streaks down the deep parts of the flanks
    for t in range(int(run.L) + 1):
        if haunch(t, run.L, phase) < 0.999 or haunch(t + 0.5, run.L, phase) < 0.999 or (t + int(phase)) % 2:
            continue
        for s in (-1, 1):
            prism(run.band(s * wlo - 0.008, s * wlo + 0.008, t + 0.05, t + 0.45), zk + zlo, whi - 0.1,
                  mat("#77736a", tex="panel"), "streak")
            prism(run.band(s * wlo - 0.012, s * wlo + 0.012, t - 0.04, t + 0.04), zk + zlo + 0.03, whi, mj, "fjoint")
    zb = zk + zlo
    for t in piers:
        if 0.6 < t < run.L - 0.6:
            _pier(run, t, rt, z, zb)
    body = new_objs(before, baked=False)
    shade(body, side_x=0.5, side_y=0.64)
    b2 = set(bpy.data.objects)
    flat(run.band(-hw, hw), zk + gt, gmat(g["top_c"], "concrete"), "gtop")
    zt = zk + gt + 0.003
    if rt == "mono":
        for s in (-1, 1):     # rubber-tyre wear lanes
            flat(run.band(s * 0.16, s * 0.34), zt, gmat(g["wear"], "concrete"), "gtop_wear")
    else:                     # the linear motor's reaction rail, white edge lines
        flat(run.band(-0.2, 0.2), zt, gmat(g["wear"], "flat"), "gtop_rail")
        for s in (-1, 1):
            flat(run.band(s * (hw - 0.32), s * (hw - 0.22)), zt, gmat("#c8c6bc", "flat"), "gtop_line")
    for s in (-1, 1):         # dark steel edge angles: the outline of the beam on snow and pale sand
        e = s * (hw - g["edge_w"] / 2)
        flat(run.band(e - g["edge_w"] / 2, e + g["edge_w"] / 2), zt + 0.0005, gmat(g["edge"], "flat"), "gtop_edge")
    if joints:
        # expansion joints across the top where the beams meet at the tile edges (and half way)
        for t in ([0.0, run.L / 2, run.L] if abs(run.L - TILE) < 0.01 else [0.0, run.L]):
            flat(run.band(-hw, hw, t - 0.06, t + 0.06), zt + 0.001, gmat("#55534e", "flat"), "gtop_joint")
    top = new_objs(b2, baked=False)
    # the beam's shadow on the ground (no shadow catcher in the renders): the footprint of the beam
    # moved away from the sun, from its underside to its top; cut to the tile as the beam
    b3 = set(bpy.data.objects)
    # (none for the pieces that run up the screen: their shadow falls beside the beam, across the tile's
    # other pieces, so the junction overlays could only draw it in chopped blocks)
    if shadow and not run.vertical:
        full = Run(a, b, None)
        # one pool of shadow under every haunch: none at the joints, where it would lie under the other
        # pieces of a junction and come out in scraps
        for t0, t1 in haunch_spans(run.L, phase):
            foot = []
            for h in (zlo, gt):
                for q in full.band(-hw, hw, t0, t1):
                    foot.append((q[0] - SUN[0] * h, q[1] - SUN[1] * h))
            sh = hull(foot)
            if clip:
                sh = clip_poly(sh, clip)
            flat(sh, z + 0.012, gmat("#33352e", "flat"), "shadow")
    shad = new_objs(b3, baked=False)
    _layer(body, "body", layer)
    _layer(top, "top", layer)
    _layer(shad, "shadow", layer)
    return body, top


def default_piers(L):
    if abs(L - TILE) < 0.01:
        return [4.0, 12.0]
    return [L / 2]


@kind
def track(rt="mono", tracks=("x",), slope=0, parts="all", seed=0, cover=None):
    """parts: all     the guideway (plain pieces, two-piece sprites, slopes)
              ground  junction ground: nothing of its own (the plain ground; mono_post.py adds the
                      cut-out bits of the overlays)
              S / T   junction overlay layers (mono_layers.py): body with the top held out / the top only
              overlay the overlay as one render (to look at; the sprite comes from mono_post.py)
              beam    the same as all (sloped path-reservation pieces)"""
    before = set(bpy.data.objects)
    if parts != "ground":
        for i, t in enumerate(tracks):
            a, b = TRACKS[t]
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            layer = parts if parts in ("S", "T", "D", "C", "G", "E") else "all"
            straight = slope and parts == "all" and set(tracks) <= {"x", "y"}
            guideway(a, b, rt, 0.0, layer=layer, piers=default_piers(L), k=i, clip=PAST_BOX if straight else TILE_BOX)
    drape(new_objs(before), slope, level_out=True)


CROSS_WIDE = {"mono": 0.5, "maglev": 0.2}    # the slab across the road is this much wider on both sides
CROSS_TOP = "#bcb8ac"                        # and paler than the beam, to stand out from the asphalt


@kind
def crossing(rt="mono", axis="x", closed=False, town=False, seed=0, cover=None):
    """Level crossing (rail axis x; y is mirrored): the Y road, the guideway going down to the road on
    both verges and across it as a flush concrete slab (the vehicles' skirts clear it), barriers."""
    from models.infra import road, A, B
    before = set(bpy.data.objects)
    road(bits=5, slope=0, town=town, seed=seed + 40)
    if cover:
        from models.climate_infra import road_cover
        road_cover(cover, 5, seed + 40, town)
    g = GEO[rt]
    yc = 8.0
    x0, x1 = A - 0.1, B + 0.1            # the slab over the road
    gt, hw = g["top"], g["hw"]
    # The slab stands a little over the road, with asphalt aprons up to it on both sides (as the railway's
    # crossing deck), and the ramps take the whole verge: flatter than 39 degrees, or the ramp on the
    # viewer's side turns its top away and the line looks cut there.
    zs = 0.42
    xr = 0.1                             # the ramps start here, at full height at the tile edge
    # the guideway goes down to the road over the whole verge and on across it as a flush concrete slab
    # of the same make: same top, wear lanes (or reaction rail) and dark edges, so one ribbon runs
    # through from tile edge to tile edge
    prof = [(-0.0, gt), (xr, gt), (x0, zs), (x1, zs), (16.0 - xr, gt), (16.0, gt)]
    mside = mat(g["side"], tex="panel")
    before_b = set(bpy.data.objects)
    for (xa, za), (xb, zb) in ((prof[0], prof[1]), (prof[1], prof[2]), (prof[3], prof[4]), (prof[4], prof[5])):
        o = prism([(xa, yc - hw), (xb, yc - hw), (xb, yc + hw), (xa, yc + hw)], 0.0, 1.0, mside, "ramp")
        for v in o.data.vertices:
            if v.co.z > 0.5:
                v.co.z = za if abs(v.co.x - xa) < 1e-4 else zb
        o.data.update()
    shade(new_objs(before_b, baked=False), side_x=0.5, side_y=0.64)

    def ribbon(y0, y1, dz, col, tex, name, wide=0.0):
        """A strip along the whole profile (a little wider on the road if asked)."""
        for i, ((xa, za), (xb, zb)) in enumerate(zip(prof, prof[1:])):
            w = wide if i == 2 else 0.0
            ya, yb = yc + y0 - w * (y0 < 0), yc + y1 + w * (y1 > 0)
            m = R.Mesh(gmat(CROSS_TOP if i == 2 and name == "gtop" else col, tex), name)
            m.quad((xa, ya, za + dz), (xb, ya, zb + dz), (xb, yb, zb + dz), (xa, yb, za + dz))
            m.done()

    w = hw + CROSS_WIDE[rt]
    ma = R.Mesh(gmat("#525250", "asphalt"), "apron")
    for s in (-1, 1):
        ya, yb = yc + s * w, yc + s * (w + 1.3)
        q = [(x0, ya, zs), (x1, ya, zs), (x1, yb, 0.07), (x0, yb, 0.07)]
        ma.quad(*(q if s > 0 else q[::-1]))
        for x in (x0, x1):
            ma.quad((x, ya, zs), (x, yb, 0.07), (x, yb, 0.0), (x, ya, 0.0))
    ma.done()
    ribbon(-hw, hw, 0.004, g["top_c"], "concrete", "gtop", wide=CROSS_WIDE[rt])
    if rt == "mono":
        for s in (-1, 1):
            ribbon(min(s * 0.16, s * 0.34), max(s * 0.16, s * 0.34), 0.008, g["wear"], "concrete", "lane")
    else:
        ribbon(-0.2, 0.2, 0.008, g["wear"], "flat", "lane")
    for s in (-1, 1):
        # steel edge angles; on the road they stand at the edge of the wider slab
        for i, ((xa, za), (xb, zb)) in enumerate(zip(prof, prof[1:])):
            e = hw + (CROSS_WIDE[rt] if i == 2 else 0.0)
            ya, yb = sorted((yc + s * e, yc + s * (e - g["edge_w"])))
            m = R.Mesh(gmat(g["edge"], "flat"), "edge")
            m.quad((xa, ya, za + 0.009), (xb, ya, zb + 0.009), (xb, yb, zb + 0.009), (xa, yb, za + 0.009))
            m.done()
    for i in range(1, 4):                # joints between the precast slabs
        x = x0 + (x1 - x0) * i / 4
        poly([(x - 0.05, yc - w), (x + 0.05, yc - w), (x + 0.05, yc + w), (x - 0.05, yc + w)], zs + 0.01,
             gmat("#55534e", "flat"), "sjoint")
    # barriers: as on the plain railway (infra_rail.py)
    for (py, face) in ((3.0, -1), (13.0, 1)):
        for (px, d) in ((A - 0.9, 1), (B + 0.9, -1)):
            R.crossing_post(px, py, face, closed)
            R.boom(px, py, d, 0, 8.0 - px if d > 0 else px - 8.0, closed, z=1.0)
    if axis == "y":
        R.swap_xy(new_objs(before))


# ------------------------------------------------------------------ the other models, with a guideway

def _frame_guideway(rt, F, t0, t1, z=0.0):
    """A guideway along a bridge / tunnel frame (t along, v = 8 the centre line) from t0 to t1, with piers
    at the plain track's places (t = 4, 12 in every tile)."""
    a, b = F.pt(t0, 8.0), F.pt(t1, 8.0)
    ps = []
    t = math.floor((t0 - 4.0) / PIER_PITCH) * PIER_PITCH + 4.0
    while t <= t1:
        if t >= t0:
            ps.append(t - t0)
        t += PIER_PITCH
    return guideway(a, b, rt, z, piers=ps, clip=None, joints=False, phase=t0)


def _bridge_deck(rt):
    from models import infra_bridge as BR
    orig = BR.deck_surface

    def deck_surface(F, road, t0=-BR.OV, t1=TILE + BR.OV, sides=(True, True), wood=False, track_t0=None):
        if road:
            return orig(F, road, t0, t1, sides, wood, track_t0)
        tt = t0 if track_t0 is None else min(t0, track_t0)
        mc = mat(BR.WOOD, tex="wood") if wood else mat(BR.CONCRETE, tex="panel")
        F.box(t0, 0.9, -0.7, t1, 15.1, -0.02, mc)
        if wood:
            mp = mat("#7c6448", tex="wood")
            k = math.floor(t0 / 0.8)
            while k * 0.8 < t1:
                a = k * 0.8
                F.box(max(a, t0), 1.2, -0.02, min(a + 0.72, t1), 14.8, 0.04, mp)
                k += 1
        else:
            F.box(t0, 4.6, -0.02, t1, 11.4, 0.02, gmat("#8a8880", "concrete"))
            F.box(t0, 1.2, -0.02, t1, 4.6, 0.12, mat("#8e8c84", tex="panel"))      # service walkways
            F.box(t0, 11.4, -0.02, t1, 14.8, 0.12, mat("#8e8c84", tex="panel"))
        # the plain guideway leading on past the head's outer edge, then on the deck
        _frame_guideway(rt, F, tt, t1)
    return BR, orig, deck_surface


# the depot and station buildings of the new rail types: the rail ones in late-Soviet modernist dress
# (light ribbed aluminium panels instead of brick, a blue-grey roof)
RECOLOUR = {"#9c5a48": "#b2b4b0", "#6c6a64": "#5c5e60"}


def _recoloured(module):
    orig = module.mat

    def m(color, *a, **kw):
        if isinstance(color, str):
            color = RECOLOUR.get(color.lower(), color)
            if kw.get("tex") == "brick" or (len(a) >= 4 and a[3] == "brick"):
                kw["tex"] = "panel"
        return orig(color, *a, **kw)
    return orig, m


@kind
def wrap(rt="mono", model="infra_bridge", args=None, cover=None):
    """Another infra model's sprite with this rail type's guideway: bridges (infra_bridge: the deck
    carries the guideway), tunnels (infra_tunnel: the cutting), depots (infra_bld) and stations
    (infra_station)."""
    args = dict(args or {})
    restore = None
    if cover:
        from models.climate_infra import _patch
        restore = _patch(cover)
    patches = []
    try:
        if model == "infra_bridge":
            BR, orig, new = _bridge_deck(rt)
            BR.deck_surface = new
            patches.append((BR, "deck_surface", orig))
        elif model == "infra_tunnel":
            from models import infra_tunnel as TN
            patches += [(TN, "GUIDEWAY", None), (TN, "COVER", None)]
            TN.GUIDEWAY, TN.COVER = (lambda F, end: _frame_guideway(rt, F, 0.0, end)), cover
        elif model == "infra_bld":
            from models import infra_bld as BL
            orig, new = _recoloured(BL)
            BL.mat = new
            patches.append((BL, "mat", orig))
        mod = importlib.import_module("models." + model)
        before = set(bpy.data.objects)
        mod.build(**args)
    finally:
        for m_, name, f in patches:
            setattr(m_, name, f)
        if restore:
            restore()


# ------------------------------------------------------------------ stations (station_land.h parts)
#
# The parts, their boxes and the idea are the rail station's (models/infra_station.py: which part comes where, half a canopy per half
# island, an open track), in late-Soviet concrete: high platforms at the vehicles' floor, mushroom columns under a flat slab
# (monorail) or V columns under folded plates (maglev), a small concrete pavilion beside the stairs to the underpass.

PLAT = 1.6
MOSAIC = {"mono": ("#c89a3c", "#b0402c", "#e0d6b8", "#6c7c8c"), "maglev": ("#3c6ca0", "#e0d6b8", "#b0402c", "#7c9cb4")}
CC = "#ff00ff"
BLUE = "#3f78b4"                       # the maglev's glazed tiles
CONC, CONC_D, FELT = "#aeaaa0", "#8c887e", "#54575a"
SLAB_Z = 4.35                          # underside of both canopies: 2.75 m over the platform; higher ones hide the train


def _screen(F, edge, s, z):
    """Platform screen along the edge (s: +1 rear platform, -1 front): a concrete plinth, blue glazed
    panels between concrete posts, gaps for the doors."""
    w0, w1 = sorted((edge - s * 0.12, edge - s * 0.34))
    mc = mat("#b0aca2", tex="panel")
    mb = mat(BLUE, rough=0.3, tex="flat")
    for a, b in ((0.0, 3.2), (4.8, 11.2), (12.8, TILE)):
        F.box(a, w0, z, b, w1, z + 0.22, mc)
        F.box(a, w0 + 0.05, z + 0.22, b, w1 - 0.05, z + 0.86, mb)
        F.box(a, w0, z + 0.86, b, w1, z + 0.96, mc)
        k = a
        while k < b - 0.1:
            F.box(k, w0 - 0.01, z, k + 0.16, w1 + 0.01, z + 1.0, mc)
            k += 1.6
        F.box(b - 0.16, w0 - 0.01, z, b, w1 + 0.01, z + 1.0, mc)


def _platform(F, side, IS, rt, well=None):
    """The rail platform in metro dress: a tactile strip along the edge, formwork joints down the platform face; maglev: a
    screen along the edge."""
    S = IS.platform(F, side, well=well)
    W, z = IS.REAR[1], PLAT
    S.box(0, W - 0.98, z, TILE, W - 0.7, z + 0.012, gmat("#c8a63c" if rt == "mono" else "#d8d4c8", "flat"))
    if rt == "maglev":
        _screen(F, S.w(W), S.s, z)
    for k in range(9):
        S.box(max(k * 2.0 - 0.03, 0), W - 0.02, 0.1, min(k * 2.0 + 0.03, TILE), W + 0.02, z - 0.18, mat("#6c6a64", tex="flat"))
    return S


def _columns(F, side, IS, rt):
    """The platform under a canopy: mushroom or V columns, a bench and a bin, lamps under the slab."""
    S = _platform(F, side, IS, rt)
    mc, md, z, d = mat(CONC, tex="panel"), mat(CONC_D, tex="panel"), PLAT, IS.COL_W
    sq = lambda u, r, zz: [(u - r, d - r, zz), (u + r, d - r, zz), (u + r, d + r, zz), (u - r, d + r, zz)]
    for u in IS.COLS:
        if rt == "mono":
            S.box(u - 0.45, d - 0.45, z, u + 0.45, d + 0.45, z + 0.25, md)
            S.solid(sq(u, 0.34, z + 0.25), sq(u, 0.28, SLAB_Z - 1.1), mc, "shaft")
            S.solid(sq(u, 0.28, SLAB_Z - 1.1), sq(u, 1.3, SLAB_Z), mc, "capital")
        else:
            S.box(u - 0.6, d - 0.45, z, u + 0.6, d + 0.45, z + 0.3, md)
            S.box(u - 0.62, d - 0.47, z + 0.3, u + 0.62, d + 0.47, z + 0.5, mat(BLUE, tex="flat"))
            for k in (-1, 1):
                leg = lambda a, b, r, zz: [(u + k * a, d - r, zz), (u + k * b, d - r, zz), (u + k * b, d + r, zz), (u + k * a, d + r, zz)]
                S.solid(leg(0.03, 0.5, 0.3, z + 0.5), leg(1.7, 2.3, 0.38, SLAB_Z), mc, "vleg")
    for u in (0.6, 8.0):
        S.box(u - 0.5, d - 0.12, SLAB_Z - 0.14, u + 0.5, d + 0.12, SLAB_Z - 0.01, mat("#f0e6c8", emit=0.8, tex="flat"))
    if side == "rear":
        IS.bench(S, 7.2, 1.9)
        IS.litter_bin(S, 9.2, 1.9)
    else:
        IS.bench(S, 14.8, 2.0)


FOLDS = 4                  # folds per tile, so neighbouring roof tiles join in a valley


def _canopy(F, tile, glass, IS, rt):
    """Half an island's canopy. Monorail: a flat slab under grey roofing felt between light concrete edge beams. Maglev: folded plates across
    the platform with a sawtooth edge. Both with the company colour along the edge."""
    S = IS.Side(F, "rear" if tile == "a" else "front")
    Z, E = SLAB_Z, IS.EAVE if S.rear else 3.5      # the front one stands between the viewer and its train: shorter
    mc, md = mat(CONC, tex="panel"), mat(CONC_D, tex="panel")
    if glass:                          # the transparent child sprite must exist: a dot
        top = Z + (0.28 if rt == "mono" else 0.2)
        S.box(0, 0, top, 0.1, 0.1, top + 0.01, mat("#6c7a88", rough=0.15, tex="flat"))
        return
    if rt == "mono":
        S.box(0, 0, Z, TILE, E, Z + 0.24, mc)
        rnd = random.Random(3 if tile == "a" else 8)
        for k in range(8):             # felt in 2 m lengths, hardly different
            S.box(k * 2, 0.0, Z + 0.24, k * 2 + 2, E - 0.4, Z + 0.27, mat(rnd.choice((FELT, "#585b5d", "#515457")), tex="roof"))
        S.box(0, E - 0.4, Z, TILE, E, Z + 0.42, mc)                                  # edge beam
        for u in IS.COLS:              # the slab is stiffened over the columns
            S.box(u - 0.16, 0.0, Z + 0.2, u + 0.16, E - 0.4, Z + 0.36, mc)
        if S.rear:                     # the company colour only on the edge that faces the viewer
            S.box(0, E - 0.03, Z + 0.1, TILE, E + 0.03, Z + 0.34, mat(CC, tex="flat"))
        else:
            S.box(0, 0, Z + 0.04, TILE, 0.05, Z + 0.24, mat(CC, tex="flat"))
        return
    zv, zr, th, p = Z + 0.2, Z + 0.95, 0.18, TILE / FOLDS
    lit, dark = mat("#b2aea4", tex="panel"), mat("#7e7b74", tex="panel")
    for i in range(FOLDS):
        u0 = i * p
        um = u0 + p / 2
        for ua, za, ub, zb, m in ((u0, zv, um, zr, dark), (um, zr, u0 + p, zv, lit)):
            S.solid([(ua, 0, za - th), (ub, 0, zb - th), (ub, 0, zb), (ua, 0, za)], [(ua, E, za - th), (ub, E, zb - th), (ub, E, zb), (ua, E, za)], m, "fold")
        S.box(um - 0.07, 0, zr - 0.03, um + 0.07, E, zr + 0.04, md)                  # ridge joint
    for d0, d1 in ((0.05, 0.16), (E - 0.19, E - 0.03)):                                       # tie beam under the folds
        S.box(0, d0, Z, TILE, d1, Z + 0.2, mc)
        a, b = (0, 0.05) if d0 < 1 else (E - 0.03, E + 0.03)
        if S.rear == (d0 > 1):
            S.box(0, a, Z - 0.04, TILE, b, Z + 0.22, mat(CC, tex="flat"))


def _pavilion(F, axis, rt, IS):
    """Waiting pavilion in fair-faced concrete, a mosaic on its wall, beside the stairs to the underpass. As small and plain as the
    railway's: it stands on every platform that is built alone."""
    S = _platform(F, "rear", IS, rt, well=IS.WELL)
    z, u0, u1, d0, d1, H = PLAT, 1.0, 8.4, 0.45, 3.1, 2.75
    mc, md = mat(CONC, tex="panel"), mat(CONC_D, tex="panel")
    glass = mat("#465260", rough=0.1, tex="glass")
    S.box(u0, d0, z, u1, d1, z + H, mc)
    S.box(u0 - 0.05, d0 - 0.05, z, u1 + 0.05, d1 + 0.05, z + 0.3, md)
    k = u0 + 2.6                                                    # glazed front between fins, the door in it
    while k < u1 - 0.5:
        S.box(k + 0.09, d1, z + 0.3, k + 0.87, d1 + 0.03, z + H - 0.25, glass)
        k += 0.96
    for i in range(6):
        u = u0 + 2.55 + i * 0.96
        S.box(u - 0.08, d1, z + 0.3, u + 0.08, d1 + 0.2, z + H, mc)
    cols = MOSAIC[rt]                                               # mosaic: small tiles on the closed end of the front
    for i in range(7):
        for j in range(6):
            c = cols[(i * 3 + j * 2 + (i * j) % 3) % len(cols)]
            S.box(u0 + 0.22 + i * 0.29, d1, z + 0.55 + j * 0.3, u0 + 0.49 + i * 0.29, d1 + 0.04, z + 0.83 + j * 0.3, mat(c, tex="flat"))
    S.box(u1, 1.1, z + 0.7, u1 + 0.03, 2.4, z + H - 0.4, glass)     # end window
    a0, a1, b0, b1, zr = u0 - 0.45, u1 + 0.45, 0.0, d1 + 0.6, z + H
    if rt == "mono":
        S.box(a0, b0, zr, a1, b1, zr + 0.34, mc)
        S.box(a0 + 0.22, b0 + 0.22, zr + 0.34, a1 - 0.22, b1 - 0.22, zr + 0.35, mat(FELT, tex="roof"))
        S.box(a0, b1 - 0.02, zr + 0.24, a1, b1 + 0.03, zr + 0.34, md)
        for u in (2.4, 6.6):                                        # vents
            S.box(u - 0.28, 1.3, zr + 0.35, u + 0.28, 1.9, zr + 0.7, mat("#8a8a86", tex="metal"))
            S.box(u - 0.36, 1.22, zr + 0.7, u + 0.36, 1.98, zr + 0.77, mat("#6a6c6a", tex="metal"))
    else:
        n = 4
        p = (a1 - a0) / n
        S.box(a0, b0, zr, a1, b1, zr + 0.16, mc)
        S.box(a0, b1, zr - 0.02, a1, b1 + 0.03, zr + 0.18, mat(BLUE, tex="flat"))
        for i in range(n):
            ua, um, ub = a0 + i * p, a0 + (i + 0.5) * p, a0 + (i + 1) * p
            for q0, h0, q1, h1, m in ((ua, 0.16, um, 0.66, "#7e7b74"), (um, 0.66, ub, 0.16, "#b2aea4")):
                S.solid([(q0, b0, zr + 0.1), (q1, b0, zr + 0.1), (q1, b0, zr + h1), (q0, b0, zr + h0)],
                        [(q0, b1, zr + 0.1), (q1, b1, zr + 0.1), (q1, b1, zr + h1), (q0, b1, zr + h0)], mat(m, tex="panel"), "fold")
    IS.underpass(S, axis, IS.WELL, mc, md)


@kind
def station(rt="mono", axis="x", part="plat_rear", origin=(0, 0, 0), seed=0):
    """parts as in infra_station.station: plat_rear, plat_front, building, pillars_rear, pillars_front,
    roof_a, roof_b, glass_a, glass_b."""
    from models import infra_station as IS
    before = set(bpy.data.objects)
    saved = IS.PLAT_H
    IS.PLAT_H = PLAT
    try:
        F = IS.SFrame(axis)
        if part == "plat_rear":
            IS.lamp(_platform(F, "rear", IS, rt), 4.0)
        elif part == "plat_front":
            S = _platform(F, "front", IS, rt)
            IS.bench(S, 9.5, 1.5)
            IS.litter_bin(S, 11.4, 1.5)
        elif part == "building":
            _pavilion(F, axis, rt, IS)
        elif part in ("pillars_rear", "pillars_front"):
            _columns(F, part.split("_")[1], IS, rt)
        else:
            _canopy(F, part[-1], part.startswith("glass"), IS, rt)
    finally:
        IS.PLAT_H = saved
    IS.place(new_objs(before), origin)


# The monorail beam has the same light grey as snow in the 8bpp palette: darker, wider edge angles on snow
# and in the whole sub-arctic (its junction overlays are shared by tundra and snow tiles). The maglev's
# deck is wide and has white lines, it keeps one set of edges everywhere.
MONO_EDGE = {False: ("#55534e", 0.12), True: ("#2c2a28", 0.19)}


@site.apart
def build(kind, dark=False, **kw):
    GEO["mono"]["edge"], GEO["mono"]["edge_w"] = MONO_EDGE[bool(dark or kw.get("cover") in ("snow", "tundra"))]
    KINDS[kind](**kw)
