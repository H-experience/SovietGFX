"""Monorail and maglev infrastructure: guideways, junctions, level crossings, and the station, depot,
bridge and tunnel sprites of these two rail types (OpenTTD's base sprites 1087-1250, 1382-1405,
2373-2388, 2405-2420, 2581-2592, 4324-4403; ids and layout: qa/MONO_IDS.md, jobs: jobs_mono.py).

Late-Soviet futurism to go with the ER200 / rail_future.py stock:

  monorail  a pre-stressed concrete beam (ALWEG style) on short piers every 8 m, over a bed of grey
            crushed stone; rubber-tyre wear lanes on the beam top, steel power rails on its flanks
  maglev    a wide concrete T guideway (Transrapid style) with dark steel stator packs under its
            wings, on a continuous web and a concrete strip footing with expansion joints

The vehicles (rail_future.py) are built with their rail head at z = 0 and line up with the plain
track's rail heads (infra_rail.py: BH + 0.28 above the ground); their skirts start 0.18 m above that.
The guideway tops lie higher (TOP), inside the skirts: the trains straddle the beam, which shows only
ahead of and behind them, and their alignment on screen stays the plain track's.

Track pieces run between tile-edge midpoints as in infra_rail.py and are draped over the slope.
Junctions: OpenTTD draws a junction ground (beds of all the pieces that may lie there) and then one
overlay per piece in the order X, Y, Upper, Lower, Left, Right. An overlay drawn later must not paint
its beam's flank over the top of a beam drawn earlier: the overlays are composed by mono_post.py from
two layers per piece, "T" (the beam top) and "S" (everything else, with the top as a holdout).
"""
import importlib
import math
import random
import bpy
import kit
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

# Per rail type, as a Soviet ministry would have built it (qa/MONO_DESIGN.md): massive precast concrete,
# no ballast or bed, the guideway on piers over the plain ground, so the beam alone shows where track is.
GEO = {
    # monorail: a deep, narrow precast straddle beam (ALWEG-like) on short Y piers
    "mono": dict(top=2.1, hw=0.62, bottom=0.85, side="#a29e94", top_c="#a6a298", wear="#66645e",
                 pier="#96928a"),
    # maglev (after the TP-05 / Yerevan guideway): a wide flat deck on a box girder and T piers, dark steel
    # levitation rails under the deck wings, the linear motor's reaction rail along the middle of the top
    "maglev": dict(top=1.75, hw=1.2, deck=0.3, box_hw=0.66, box_lo=0.9, side="#aaa69c", top_c="#aca89e",
                   wear="#44464a", pier="#9a968c"),
}
PIER_PITCH = 8.0          # piers at 4 m and 12 m along straight pieces (every tile), mid-way on diagonals
TILE_BOX = (0.0, 0.0, TILE, TILE)


def _layer(objs, what, layer):
    """Layer renders for the junction overlays (what: body, top or shadow): S the body with the top
    held out, T the top only, D the shadow on the ground with the piece itself held out."""
    hold = {"S": ("top",), "T": (), "D": ("body", "top")}.get(layer, ())
    show = {"S": ("body", "top"), "T": ("top",), "D": ("body", "top", "shadow")}.get(layer)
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
    the offsets h0 and h1 across, cut to `clip` (the tile: piece ends exactly on the tile edges, cut
    along them, so a joint lines up with any neighbouring piece and an end without one shows)."""

    def __init__(self, a, b, clip=TILE_BOX):
        self.a, self.b, self.clip = a, b, clip
        ux, uy = b[0] - a[0], b[1] - a[1]
        self.L = math.hypot(ux, uy)
        self.u = (ux / self.L, uy / self.L)
        self.n = (-self.u[1], self.u[0])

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


def guideway(a, b, rt, z=0.0, layer="all", piers=(), k=0, clip=TILE_BOX, joints=True, shadow=True):
    """One straight run of guideway from a to b, cut to `clip` (None: exactly a..b). piers: distances
    along a..b. k: index of the piece in a multi-piece sprite (keeps coplanar faces apart).
    Returns (body objects, top objects)."""
    g = GEO[rt]
    run = Run(a, b, clip)
    zk = z + 0.003 * k
    gt, hw = g["top"], g["hw"]
    before = set(bpy.data.objects)
    mside = mat(g["side"], tex="panel")
    mj = mat("#6a6760", tex="flat")
    if rt == "mono":
        z0 = g["bottom"]
        prism(run.band(-hw, hw), zk + z0, zk + gt, mside, "beam")
        # formwork panel joints down the flanks every 4 m, a weathered drip band along the bottom
        for t in range(-4, int(run.L) + 8, 4):
            for s in (-1, 1):
                prism(run.band(s * hw - 0.012, s * hw + 0.012, t - 0.04, t + 0.04), zk + z0 + 0.03, zk + gt - 0.05, mj, "fjoint")
        for s in (-1, 1):
            prism(run.band(s * (hw + 0.006) - 0.006, s * (hw + 0.006) + 0.006), zk + z0, zk + z0 + 0.1,
                  mat("#7c786e", tex="panel"), "drip")
            # steel power / guide rail on the flank under the running surface
            prism(run.band(s * (hw + 0.04) - 0.03, s * (hw + 0.04) + 0.03), zk + gt - 0.2, zk + gt - 0.11,
                  mat("#3a3c3c", rough=0.5, metal=0.5, tex="metal"), "prail")
    else:
        wz = gt - g["deck"]
        prism(run.band(-hw, hw), zk + wz, zk + gt, mside, "deck")
        # dark steel levitation rails under the deck wings, then the box girder down to the piers
        for s in (-1, 1):
            prism(run.band(s * (hw - 0.02) - 0.16 * s, s * (hw - 0.02)), zk + wz - 0.1, zk + wz,
                  mat("#2c2e30", rough=0.45, metal=0.6, tex="metal"), "levrail")
        prism(run.band(-g["box_hw"], g["box_hw"]), zk + g["box_lo"], zk + wz, mat("#9a968c", tex="panel"), "box")
        for t in range(-4, int(run.L) + 8, 4):
            for s in (-1, 1):
                prism(run.band(s * hw - 0.012, s * hw + 0.012, t - 0.04, t + 0.04), zk + wz + 0.02, zk + gt - 0.02, mj, "fjoint")
    # weathering: dark rain streaks down the visible flanks under every panel joint
    zlo = g["bottom"] if rt == "mono" else g["box_lo"]
    wlo, whi = (hw, zk + gt - 0.1) if rt == "mono" else (g["box_hw"], zk + gt - g["deck"])
    for t in range(-4, int(run.L) + 8, 4):
        for s in (-1, 1):
            prism(run.band(s * wlo - 0.008, s * wlo + 0.008, t + 0.05, t + 0.5), zk + zlo, whi - 0.15,
                  mat("#77736a", tex="panel"), "streak")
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
            flat(run.band(s * (hw - 0.16), s * (hw - 0.08)), zt, gmat("#c8c6bc", "flat"), "gtop_line")
    if joints:
        # expansion joints across the top where the beams meet at the tile edges (and half way)
        for t in ([0.0, run.L / 2, run.L] if abs(run.L - TILE) < 0.01 else [0.0, run.L]):
            flat(run.band(-hw, hw, t - 0.06, t + 0.06), zt + 0.001, gmat("#55534e", "flat"), "gtop_joint")
    top = new_objs(b2, baked=False)
    # the beam's shadow on the ground (no shadow catcher in the renders): the footprint of the beam
    # moved away from the sun, from its underside to its top; cut to the tile as the beam
    b3 = set(bpy.data.objects)
    if shadow:
        zl, zh = zlo, gt
        foot = []
        for h in (zl, zh):
            for q in Run(a, b, None).band(-hw, hw, -0.0 if clip else 0.0, Run(a, b, None).L):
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
            layer = parts if parts in ("S", "T", "D") else "all"
            guideway(a, b, rt, 0.0, layer=layer, piers=default_piers(L), k=i)
    drape(new_objs(before), slope)


@kind
def crossing(rt="mono", axis="x", closed=False, town=False, seed=0, cover=None):
    """Level crossing (rail axis x; y is mirrored): the Y road, the guideway ramping down at both road
    edges into a flush steel plate across the carriageway (the vehicles' skirts clear it), barriers."""
    from models.infra import road, A, B
    before = set(bpy.data.objects)
    road(bits=5, slope=0, town=town, seed=seed + 40)
    if cover:
        from models.climate_infra import road_cover
        road_cover(cover, 5, seed + 40, town)
    g = GEO[rt]
    yc = 8.0
    x0, x1 = A - 0.35, B + 0.35          # the plate over the road
    # the guideway up to the ramps on both sides (bed and piers as the plain piece)
    for (a, b) in (((0.0, yc), (x0 - 1.6, yc)), ((x1 + 1.6, yc), (16.0, yc))):
        guideway(a, b, rt, 0.0, piers=(), clip=None, joints=False)
    # ramps: the beam's top slopes down to the road surface over 1.6 m
    mside = mat(g["side"], tex="panel")
    gt, hw = g["top"], g["hw"]
    for (xa, xb) in ((x0 - 1.6, x0), (x1 + 1.6, x1)):
        verts = [(xa, yc - hw, 0.0), (xa, yc + hw, 0.0), (xa, yc + hw, gt), (xa, yc - hw, gt),
                 (xb, yc - hw, 0.0), (xb, yc + hw, 0.0), (xb, yc + hw, 0.06), (xb, yc - hw, 0.06)]
        faces = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (3, 2, 6, 7), (0, 3, 7, 4)]
        o = kit.mesh(verts, faces, mside, "ramp")
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(o.data)
        bm.free()
        shade([o], side_x=0.62, side_y=0.74)
    # flush steel plate with hazard-striped edges across the carriageway
    mp = gmat("#4c4e50", "asphalt")
    poly([(x0, yc - hw - 0.2), (x1, yc - hw - 0.2), (x1, yc + hw + 0.2), (x0, yc + hw + 0.2)], 0.035, mp, "plate")
    for s in (-1, 1):
        n = int((x1 - x0) / 0.6)
        for i in range(n):
            col = "#c8a020" if i % 2 == 0 else "#202020"
            ya, yb = (yc + s * (hw + 0.2), yc + s * (hw + 0.45))
            poly([(x0 + i * 0.6, min(ya, yb)), (x0 + (i + 1) * 0.6, min(ya, yb)), (x0 + (i + 1) * 0.6, max(ya, yb)),
                  (x0 + i * 0.6, max(ya, yb))], 0.036, gmat(col, "flat"), "hazard")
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
    return guideway(a, b, rt, z, piers=ps, clip=None, joints=False)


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


def _tunnel_cutting(rt, cover):
    from models import infra_tunnel as TN
    orig = TN.cutting

    def cutting(F, road):
        if road:
            return orig(F, road)
        before = set(bpy.data.objects)
        F.box(-1.0, 1.6, -0.02, TN.PORTAL_U + 2.0, 14.4, 0.0, gmat("#5a544a", "gravel"))
        _frame_guideway(rt, F, 0.0, TN.PORTAL_U + 2.0)
        mw = mat("#a09c92", tex="panel")
        for v0, v1 in ((0.9, 1.6), (14.4, 15.1)):
            TN.prism(F, [(1.0, v0, -0.1, TN.terrain(1.0) + 0.3), (TN.PORTAL_U, v0, -0.1, TN.terrain(TN.PORTAL_U) + 1.2),
                         (TN.PORTAL_U, v1, -0.1, TN.terrain(TN.PORTAL_U) + 1.2), (1.0, v1, -0.1, TN.terrain(1.0) + 0.3)],
                     mw, "wing")
        return new_objs(before)
    return TN, orig, cutting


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
            TN, orig, new = _tunnel_cutting(rt, cover)
            TN.cutting = new
            patches.append((TN, "cutting", orig))
        elif model == "infra_bld":
            from models import infra_bld as BL
            orig, new = _recoloured(BL)
            BL.mat = new
            patches.append((BL, "mat", orig))
        mod = importlib.import_module("models." + model)
        before = set(bpy.data.objects)
        mod.build(**args)
        if model == "infra_tunnel" and cover:
            from models.climate_infra import tunnel_cover
            tunnel_cover(cover, args.get("d", "NE"), False, args.get("part", "ground"))
    finally:
        for m_, name, f in patches:
            setattr(m_, name, f)
        if restore:
            restore()


# ------------------------------------------------------------------ stations (station_land.h parts)
#
# The parts and their boxes are the rail station's (models/infra_station.py: platforms, pillars,
# roofs with their glass as child sprites, the building), in brutalist dress: high platforms at the
# vehicles' floor, massive concrete columns with flared capitals, a flat coffered concrete canopy with
# a glazed lantern, and a concrete hall with vertical fins, a mosaic panel and red rooftop letters.

PLAT = 1.6
NAME = {"mono": "МОНОРЕЛЬС", "maglev": "МАГНИТОПЛАН"}
MOSAIC = {"mono": ("#c89a3c", "#b0402c", "#e0d6b8", "#6c7c8c"), "maglev": ("#3c6ca0", "#e0d6b8", "#b0402c", "#7c9cb4")}


def _sign(F, axis, u0, u1, w, z, txt, m_board, m_txt, h=0.7):
    """A name board standing at w (across), from u0 to u1, its face towards +w (the viewer's side)."""
    F.box(u0, w - 0.06, z, u1, w + 0.06, z + h, m_board)
    if axis == "x":
        kit.text(txt, u1 - 0.12, w + 0.07, z + 0.16, h * 0.55, m_txt, face="y", depth=0.03, width=u1 - u0 - 0.24)
    else:
        kit.text(txt, w + 0.07, u0 + 0.12, z + 0.16, h * 0.55, m_txt, face="x", depth=0.03, width=u1 - u0 - 0.24)


def _platform(F, axis, side, rnd, IS, rt, furniture=True, stairs=False):
    """The rail platform, then the Soviet metro dress: a yellow tactile strip along the edge, formwork
    joints down the platform face, a concrete-framed name board, and (stairs) a stair well down to the
    underpass with railings and an exit sign."""
    IS.platform(F, side, rnd, furniture=furniture and not stairs)
    w0, w1 = IS.REAR if side == "rear" else IS.FRONT
    edge = w1 if side == "rear" else w0
    s = 1 if side == "rear" else -1
    z = PLAT
    F.box(0, min(edge - s * 0.95, edge - s * 0.6), z, TILE, max(edge - s * 0.95, edge - s * 0.6), z + 0.012,
          gmat("#d8b030", "flat"))
    for k in range(0, 9):                                                 # joints on the platform face
        F.box(k * 2.0 - 0.03, edge - 0.02, 0.1, k * 2.0 + 0.03, edge + 0.02, z - 0.18, mat("#6c6a64", tex="flat"))
    mid = (w0 + w1) / 2
    board, white = mat("#1c3c6c", tex="flat"), mat("#f0eee6", tex="flat")
    frame = mat("#9c988e", tex="panel")
    if stairs:
        # the stair well: an opening in the slab with steps going down, railings on three sides
        u0, u1, ww0, ww1 = 8.2, 13.6, mid - 1.0, mid + 1.0
        F.box(u0, ww0, z - 0.02, u1, ww1, z + 0.004, mat("#2a2a28", tex="flat"))
        for i in range(6):
            F.box(u0 + 0.6 + i * 0.75, ww0 + 0.08, z - 0.15 - i * 0.18, u0 + 1.35 + i * 0.75, ww1 - 0.08, z - 0.0 - i * 0.18,
                  mat("#8c887e", tex="panel"))
        F.box(u0 - 0.15, ww0 - 0.15, z, u0, ww1 + 0.15, z + 0.35, frame)   # low parapet at the top end
        rail = mat("#3a3c3c", rough=0.5, metal=0.5, tex="metal")
        for ww in (ww0 - 0.08, ww1 + 0.08):
            F.box(u0, ww - 0.03, z + 0.95, u1, ww + 0.03, z + 1.02, rail)
            for u in (u0 + 0.05, (u0 + u1) / 2, u1 - 0.05):
                F.box(u - 0.03, ww - 0.03, z, u + 0.03, ww + 0.03, z + 1.0, rail)
        # exit sign over the well
        for u in (u0 + 0.3, u1 - 0.3):
            F.box(u - 0.05, ww1 + 0.1, z, u + 0.05, ww1 + 0.2, z + 2.6, rail)
        _sign(F, axis, u0 + 0.3, u1 - 0.3, ww1 + 0.15, z + 2.0, "ВЫХОД В ГОРОД", board, white, h=0.55)
        # a bench and lamp on the free end
        cyl(*F.pt(3.0, mid), z, z + 4.2, 0.12, mat("#7c7c78", tex="panel"), n=6)
        F.box(2.6, mid - 0.4, z + 4.0, 3.4, mid + 0.4, z + 4.2, mat("#7c7c78", tex="panel"))
        F.box(2.7, mid - 0.3, z + 3.92, 3.3, mid + 0.3, z + 4.0, mat("#f0d088", emit=1.2, tex="flat"))
        mb = mat("#6c4c30", tex="wood")
        F.box(4.6, mid - 0.25, z + 0.42, 6.6, mid + 0.25, z + 0.5, mb)
        for a in (4.8, 6.3):
            F.box(a, mid - 0.25, z, a + 0.12, mid + 0.25, z + 0.42, mat("#5c5c58", tex="metal"))
    elif furniture:
        # the station name board in a concrete frame on two legs
        u0, u1 = (0.8, 5.0) if rnd.random() < 0.5 else (11.0, 15.2)
        for u in (u0 + 0.2, u1 - 0.2):
            F.box(u - 0.1, mid - 0.1, z, u + 0.1, mid + 0.1, z + 2.0, frame)
        F.box(u0 - 0.08, mid - 0.1, z + 1.3, u1 + 0.08, mid + 0.1, z + 2.1, frame)
        _sign(F, axis, u0 + 0.05, u1 - 0.05, mid + 0.04, z + 1.36, "СТАНЦИЯ", board, white, h=0.66)


def _columns(F, axis, side, rnd, IS, rt):
    """Pillars tile: the platform with massive columns with flared capitals carrying a downstand
    beam along the platform (the canopy above rests on it), a clock and lamps hung from it."""
    _platform(F, axis, side, rnd, IS, rt, stairs=(side == "rear"))
    w = 0.75 if side == "rear" else 15.25
    mc = mat("#a8a49a", tex="panel")
    md = mat("#8c887e", tex="panel")
    zt = IS.ROOF_Z
    for u in (4.0, 12.0):
        F.box(u - 0.4, w - 0.4, PLAT, u + 0.4, w + 0.4, zt - 0.9, mc)
        for k in (-1, 1):                                             # formwork grooves up the shaft
            F.box(u + k * 0.4 - 0.02, w - 0.42, PLAT + 0.5, u + k * 0.4 + 0.02, w + 0.42, zt - 1.0, md)
        F.box(u - 0.6, w - 0.55, zt - 0.9, u + 0.6, w + 0.55, zt - 0.55, mc)
        F.box(u - 0.8, w - 0.62, zt - 0.55, u + 0.8, w + 0.62, zt - 0.3, mc)
        F.box(u - 0.5, w - 0.5, PLAT, u + 0.5, w + 0.5, PLAT + 0.4, md)
        F.box(u - 0.42, w - 0.42, PLAT + 1.6, u + 0.42, w + 0.42, PLAT + 1.9, md)   # rust-dark band at hand height
    # the downstand beam along the platform on the capitals
    F.box(0.0, w - 0.55, zt - 0.3, TILE, w + 0.55, zt, mc)
    F.box(0.0, w + 0.55, zt - 0.3, TILE, w + 0.57, zt, md)
    # a clock hanging from the beam, lamps under it
    cx = 8.0
    F.box(cx - 0.04, w - 0.04, zt - 1.2, cx + 0.04, w + 0.04, zt - 0.3, md)
    F.box(cx - 0.45, w + 0.4, zt - 1.75, cx + 0.45, w + 0.5, zt - 1.05, mat("#f0ece0", tex="flat"))
    F.box(cx - 0.5, w + 0.38, zt - 1.8, cx + 0.5, w + 0.42, zt - 1.0, mat("#2c2c2c", tex="flat"))
    for u in (2.0, 14.0):
        F.box(u - 0.35, w + 0.1, zt - 0.5, u + 0.35, w + 0.9, zt - 0.3, mat("#f0d088", emit=1.2, tex="flat"))


def _canopy(F, tile, glass, IS, rt):
    """Flat concrete canopy over the whole tile: deep fascia beams on the column lines, cross ribs,
    a parapet, slab joints and drains on top, a glazed lantern over the track (glass part)."""
    E, Z = IS.EDGE, IS.ROOF_Z
    mc = mat("#aaa69c", tex="panel")
    md = mat("#8c887e", tex="panel")
    if glass:
        mg = mat("#6c7a88", rough=0.15, tex="glass")
        F.box(E, 6.2, Z + 1.05, TILE - E, 9.8, Z + 1.15, mg)
        for k in range(9):
            u = min(max(k * 2.0, E + 0.06), TILE - E - 0.06)
            F.box(u - 0.06, 6.2, Z + 1.15, u + 0.06, 9.8, Z + 1.25, mat("#3c3c3c", tex="flat"))
        return
    # the slab (open over the lantern), deep fascia beams along both edges, downstand ribs across
    F.box(E, E, Z + 0.75, TILE - E, 6.2, Z + 1.05, mc)
    F.box(E, 9.8, Z + 0.75, TILE - E, TILE - E, Z + 1.05, mc)
    for w0, w1 in ((E, 1.3), (14.7, TILE - E)):
        F.box(E, w0, Z, TILE - E, w1, Z + 1.3, mc)
        F.box(E, w0, Z + 1.3, TILE - E, w1, Z + 1.36, md)               # coping
    for k in range(1, 8):                                               # formwork lines on the fascias
        u = k * 2.0
        F.box(u - 0.025, TILE - E - 0.02, Z + 0.05, u + 0.025, TILE - E + 0.01, Z + 1.28, md)
        F.box(u - 0.025, E - 0.01, Z + 0.05, u + 0.025, E + 0.02, Z + 1.28, md)
    # lantern upstands and their copings
    for w0 in (6.0, 9.8):
        F.box(E, w0, Z + 0.75, TILE - E, w0 + 0.2, Z + 1.35, mc)
    ribs = (2.0, 6.0, 10.0, 14.0) if tile == "a" else (4.0, 8.0, 12.0)
    for u in ribs:
        F.box(u - 0.22, 1.3, Z + 0.2, u + 0.22, 14.7, Z + 0.75, mc)
        # the rib shows on top as a raised joint strip
        for w0, w1 in ((1.3, 6.0), (10.0, 14.7)):
            F.box(u - 0.1, w0, Z + 1.05, u + 0.1, w1, Z + 1.09, md)
    # roof drains (dark) and water streaks down the fascia under them
    for u in (3.0, 13.0):
        F.box(u - 0.15, TILE - E - 0.5, Z + 1.05, u + 0.15, TILE - E - 0.2, Z + 1.07, mat("#2c2c2a", tex="flat"))
        F.box(u - 0.12, TILE - E, Z + 0.1, u + 0.12, TILE - E + 0.02, Z + 1.3, mat("#7a766c", tex="panel"))
    # the company colour band along the fascia
    F.box(E, TILE - E - 0.06, Z + 0.95, TILE - E, TILE - E + 0.03, Z + 1.15, mat(CC, tex="flat"))
    F.box(E, E - 0.03, Z + 0.95, TILE - E, E + 0.06, Z + 1.15, mat(CC, tex="flat"))


def _hall(F, axis, rt, rnd, IS):
    """Brutalist station hall on the rear platform, its glazed front towards the track."""
    IS.platform(F, "rear", rnd, furniture=False)
    z0 = PLAT
    u0, u1, w0, w1 = 0.6, 15.4, 0.0, 3.8
    H = 3.6
    mc = mat("#a8a49a", tex="panel")
    md = mat("#8c887e", tex="panel")
    glass = mat("#3c4450", rough=0.1, tex="glass")
    F.box(u0, w0, z0, u1, w1 - 0.5, z0 + H - 0.9, mc)                   # the hall (under the roof slab)
    F.box(u0, w1 - 0.5, z0, u1, w1 - 0.4, z0 + H - 0.9, glass)          # glazed front
    for k in range(13):                                                   # vertical fins
        u = u0 + 0.2 + k * (u1 - u0 - 0.4) / 12
        F.box(u - 0.12, w1 - 0.5, z0, u + 0.12, w1 + 0.1, z0 + H - 0.9, mc)
    # mosaic panel on the front at one end (small coloured tiles)
    cols = MOSAIC[rt]
    for i in range(6):
        for j in range(5):
            c = cols[(i * 3 + j * 2 + (i * j) % 3) % len(cols)]
            F.box(u0 + 0.5 + i * 0.42, w1 + 0.1, z0 + 0.9 + j * 0.5, u0 + 0.9 + i * 0.42, w1 + 0.14, z0 + 1.38 + j * 0.5,
                  mat(c, tex="flat"))
    # cantilevered roof slab, deep fascia
    F.box(u0 - 0.2, w0, z0 + H - 0.9, u1 + 0.2, w1 + 1.4, z0 + H, mc)
    F.box(u0 - 0.2, w1 + 1.2, z0 + H - 1.2, u1 + 0.2, w1 + 1.4, z0 + H, md)
    # roof: slab joints, a parapet coping, vents
    for k in range(1, 8):
        F.box(u0 + k * 1.85 - 0.04, w0 + 0.1, z0 + H, u0 + k * 1.85 + 0.04, w1 + 1.3, z0 + H + 0.03, md)
    for (a0, a1, b0, b1) in ((u0 - 0.2, u1 + 0.2, w0, w0 + 0.2), (u0 - 0.2, u0, w0, w1 + 1.4), (u1, u1 + 0.2, w0, w1 + 1.4)):
        F.box(a0, b0, z0 + H, a1, b1, z0 + H + 0.25, mc)
    for u in (3.0, 12.5):
        F.box(u - 0.4, w0 + 0.6, z0 + H, u + 0.4, w0 + 1.4, z0 + H + 0.6, mat("#8a8a86", tex="metal"))
    # red rooftop letters on a steel frame
    red = mat("#c42818", emit=0.3, tex="flat")
    zl = z0 + H + 0.2
    F.box(u0 + 1.0, w1 - 0.6, z0 + H, u1 - 1.0, w1 - 0.5, zl + 0.05, mat("#3a3c3c", tex="metal"))
    if axis == "x":
        kit.text(NAME[rt], u1 - 1.0, w1 - 0.5, zl, 0.7, red, face="y", depth=0.12, width=u1 - u0 - 2.0)
    else:
        kit.text(NAME[rt], w1 - 0.5, u0 + 1.0, zl, 0.7, red, face="x", depth=0.12, width=u1 - u0 - 2.0)
    # entrance canopy over the doors in the middle
    F.box(6.8, w1 + 0.1, z0, 9.2, w1 + 0.14, z0 + 2.4, mat("#2a2c2e", tex="flat"))


CC = "#ff00ff"


@kind
def station(rt="mono", axis="x", part="plat_rear", origin=(0, 0, 0), seed=0):
    """parts as in infra_station.station: plat_rear, plat_front, building, pillars_rear, pillars_front,
    roof_a, roof_b, glass_a, glass_b."""
    from models import infra_station as IS
    from models.town import _shift
    before = set(bpy.data.objects)
    saved = IS.PLAT_H
    IS.PLAT_H = PLAT
    try:
        F = IS.SFrame(axis)
        rnd = random.Random(seed)
        if part == "plat_rear":
            _platform(F, axis, "rear", rnd, IS, rt)
        elif part == "plat_front":
            _platform(F, axis, "front", rnd, IS, rt)
        elif part == "building":
            _hall(F, axis, rt, rnd, IS)
        elif part in ("pillars_rear", "pillars_front"):
            _columns(F, axis, part.split("_")[1], rnd, IS, rt)
        elif part in ("roof_a", "roof_b"):
            _canopy(F, part[-1], False, IS, rt)
        else:
            _canopy(F, part[-1], True, IS, rt)
    finally:
        IS.PLAT_H = saved
    objs = new_objs(before)
    _shift(objs, -origin[0], -origin[1])
    dz = origin[2] * LEVEL / 8.0
    if dz:
        for o in objs:
            for v in o.data.vertices:
                v.co.z -= dz
            o.data.update()


def build(kind, **kw):
    KINDS[kind](**kw)
