"""extra jobs (see jobs.py for add()): sprites of the EXTRA grf (sprites/extra/*.pnml).

A job with extra=("extra-signals.pnml", n) replaces the n-th real sprite (0-based, file order, recolour
sprites not counted) of sprites/extra/<file>; extra=[(file, n), (file, m), ...] puts the same sprite in
several places. Its numeric id (91000+; 90000-90999 belong to the water area) only names the files.
scripts/nmlc_override.py puts it into sgfxe_extra.grf. tools/sgfx/extra_sprites.py FILE lists the numbering.
Ids: 91000-91035 catenary, 91100-91243 colour-light signals (+ block offset), 91300-91507 semaphores for
right-hand traffic, 91600-91807 left-hand (+ block offset).
"""

ER, SIG = "extra-erails.pnml", "extra-signals.pnml"

# ---- catenary (elrail_data.h): wire sprites in WireSpriteOffset order, then the pylons
# track centre lines in tile units, the sprite origin (x, y) of their SortableSpriteStruct
X = ((0.0, 8.0), (16.0, 8.0), (0.0, 7.0))          # a, b, origin
Y = ((8.0, 0.0), (8.0, 16.0), (7.0, 0.0))
EW = ((0.0, 8.0), (8.0, 0.0), (7.0, 0.0))           # upper track; the lower one is the same sprite
NS = ((8.0, 0.0), (16.0, 8.0), (8.0, 0.0))          # left track
# slope: (height at a, height at b, origin z) in z units
FLAT, UP, DOWN = (0, 0, 10), (0, 8, 19), (8, 0, 17)
# mast at a / at b
BOTH, AT_A, AT_B = (True, True), (True, False), (False, True)
WIRES = [  # WSO_*
    (X, FLAT, BOTH), (Y, FLAT, BOTH), (EW, FLAT, BOTH), (NS, FLAT, BOTH),          # *_SHORT
    (X, DOWN, BOTH), (Y, UP, BOTH), (X, UP, BOTH), (Y, DOWN, BOTH),
    (X, FLAT, AT_B), (Y, FLAT, AT_B), (EW, FLAT, AT_A), (NS, FLAT, AT_B),          # X_SW, Y_SE, EW_E, NS_S
    (X, DOWN, AT_B), (Y, UP, AT_B), (X, UP, AT_B), (Y, DOWN, AT_B),
    (X, FLAT, AT_A), (Y, FLAT, AT_A), (EW, FLAT, AT_B), (NS, FLAT, AT_A),          # X_NE, Y_NW, EW_W, NS_N
    (X, DOWN, AT_A), (Y, UP, AT_A), (X, UP, AT_A), (Y, DOWN, AT_A),
]
# entrances (tunnel portals, depot doors): half a wire from the outer edge to the middle
ENTRANCES = [((16.0, 8.0), (8.0, 8.0), (0.0, 7.0)),   # SW
             ((8.0, 0.0), (8.0, 8.0), (7.0, 0.0)),    # NW
             ((0.0, 8.0), (8.0, 8.0), (0.0, 7.0)),    # NE
             ((8.0, 16.0), (8.0, 8.0), (7.0, 0.0))]   # SE
# pylons Y_NE, Y_SW, X_NW, X_SE, EW_N, EW_S, NS_W, NS_E: arm from the mast foot to the wire
PYLONS = [(4, 0), (-4, 0), (0, 4), (0, -4), (2, 2), (-2, -2), (-2, 2), (2, -2)]

# ---- signals: the 240-sprite PRESIGNAL_SEMAPHORE_AND_PBS block (rail_cmd.cpp DrawSingleSignal):
# offset = type * 16 - 16 + variant * 64 + image * 2 + green + (64 if type >= path); images in
# SignalOffsets order. extra-signals.pnml: sprites 0-47 = offsets 0-47, 48-239 = offsets 48-239
# (British, left-hand), 240-431 = offsets 48-239 again (German block, used with right-hand traffic).
FACES = ("SW", "NE", "NW", "SE", "E", "W", "S", "N")   # lamps face the train they protect (Y slots: see jobs_infra.py)
TYPES = ("block", "entry", "exit", "combo", "path", "path1")


def slot(t, variant, image, green):
    return t * 16 - 16 + variant * 64 + image * 2 + green + (64 if t >= 4 else 0)


def add_jobs(add):
    for n, ((a, b, (ox, oy)), (ha, hb, oz), (ma, mb)) in enumerate(WIRES):
        add(91000 + n, "extra_rail", args=dict(kind="wire", a=a, b=b, ha=ha, hb=hb, origin=(ox, oy, oz),
                                               mast_a=ma, mast_b=mb), extra=(ER, n), alpha=40)
    for k, (a, b, (ox, oy)) in enumerate(ENTRANCES):
        add(91024 + k, "extra_rail", args=dict(kind="wire", a=a, b=b, ha=0, hb=0, origin=(ox, oy, 10),
                                               end_b=True), extra=(ER, 24 + k), alpha=40)
    for k, (dx, dy) in enumerate(PYLONS):
        add(91028 + k, "extra_rail", args=dict(kind="pylon", dx=dx, dy=dy), extra=(ER, 28 + k), alpha=60)

    for t in range(1, 6):
        for i, face in enumerate(FACES):
            for g in (0, 1):
                o = slot(t, 0, i, g)
                where = [(SIG, o)] if o < 48 else [(SIG, o), (SIG, o + 192)]
                add(91100 + o, "extra_rail", args=dict(kind="light", face=face, green=bool(g), sig=TYPES[t]),
                    extra=where, alpha=80)
    for t in range(0, 6):
        for i, face in enumerate(FACES):
            for g in (0, 1):
                o = slot(t, 1, i, g)
                add(91300 + o, "extra_rail", args=dict(kind="semaphore", face=face, green=bool(g), sig=TYPES[t], side=1),
                    extra=(SIG, o + 192), alpha=80)
                add(91600 + o, "extra_rail", args=dict(kind="semaphore", face=face, green=bool(g), sig=TYPES[t], side=-1),
                    extra=(SIG, o), alpha=80)

    # drive-through road stops (extra-road-stops.pnml: bus Y_W, Y_E, X_W, X_E, then lorry): 91900-91907
    for k, part in enumerate(("Y_W", "Y_E", "X_W", "X_E")):
        add(91900 + k, "extra_road", args=dict(kind="dt_stop", part=part, bus=True, seed=k), cc=True,
            extra=("extra-road-stops.pnml", k))
        add(91904 + k, "extra_road", args=dict(kind="dt_stop", part=part, bus=False, seed=k), cc=True,
            extra=("extra-road-stops.pnml", 4 + k))
    # one-way arrows (extra-oneway.pnml: arrow directions as in OpenGFX's sprites): 91910-91915
    for k, (axis, way) in enumerate((("x", 1), ("x", -1), ("x", 0), ("y", -1), ("y", 1), ("y", 0))):
        add(91910 + k, "extra_road", args=dict(kind="oneway", axis=axis, way=way), extra=("extra-oneway.pnml", k))

    # road waypoints (extra-road-waypoints.pnml, same part order as the stops): 91920-91923
    for k, part in enumerate(("Y_W", "Y_E", "X_W", "X_E")):
        add(91920 + k, "extra_road", args=dict(kind="waypoint", part=part), cc=True, extra=("extra-road-waypoints.pnml", k))

    # concrete foundations, made in 2D by tools/sgfx/extra_found.py (not render.py): base 990-1003 and the
    # temperate inclined / half-tile ones of extra-foundations.pnml (sprites 0-89) as 92000-92089
    for sid in range(990, 1004):
        add(sid, "extra_found", flags="NOCROP", rect=(64, 40, -31, -9))
    # NOCROP + OpenGFX's rect: the track/road on a foundation is the foundation's child sprite and is culled
    # with the foundation's rectangle; cropped, partial redraws dropped it (flickering junctions on slopes)
    # the buoy (SPR_IMG_BUOY, map and waterways toolbar), painted by extra_found.py too
    add(693, "extra_found", args=dict(kind="buoy"), flags="NOCROP", rect=(20, 20, 0, 0))
    for n in range(90):
        add(92000 + n, "extra_found", extra=("extra-foundations.pnml", n), flags="NOCROP", rect=(64, 40, -31, -9))
