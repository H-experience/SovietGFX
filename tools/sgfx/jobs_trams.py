"""trams jobs: tram tracks, sloped track pieces, locks, aqueducts (see jobs.py for add()).

Extra-grf sprites (scripts/nmlc_override.py): extra=(file, n) = n-th real sprite of sprites/extra/<file>;
the ids 93000-93999 only name the files. Build: tools/sgfx/render.sh ID|MODEL.

extra-tram-tracks.pnml (= OpenTTD's TRAMWAY set, sprite n = SPR_TRAMWAY_BASE + n):
  93000-93018  rails over a road (SPR_TRAMWAY_OVERLAY + road sprite offset)
  93020-93038  tram-only track (SPR_TRAMWAY_TRAM + offset; the straight / sloped ones also on bridges)
  93040-93050  catenary front (wires, near poles) per road-bit layout, 93060-93070 back poles
  93080-93087  catenary on slopes (back 68-71, front 72-75), 93090-93093 tunnel mouths (80-83)
  93100-93111  catenary on bridges (back 95, 96, 99-102; front 97, 98, 103-106)
  93120-93127  tram depots (113-118 without track, 49-54 with track): our road depot; 93126, 93127 its floor with rails
"""

T = "extra-tram-tracks.pnml"
GRASS = 3981
# road sprite offset -> (road bits NW=1 SW=2 SE=4 NE=8, slope), as models/infra.ROAD_SPRITES
ROAD_SPRITES = [(5, 0), (10, 0), (15, 0), (13, 0), (11, 0), (7, 0), (14, 0), (3, 0), (9, 0), (12, 0), (6, 0),
                (10, 12), (5, 6), (10, 3), (5, 9), (8, 0), (4, 0), (2, 0), (1, 0)]
# bridge deck pieces (tunnelbridge_cmd.cpp DrawBridgeRoadBits offset 0..5) -> road sprite offset
BRIDGE_TRACK = {0: 0, 1: 1, 2: 11, 3: 12, 4: 13, 5: 14}
# catenary layouts (road_land.h _road_frontwire_sprites_1 / _road_backpole_sprites_1)
WIRES = [(5, 56, 84), (10, 57, 85), (15, 58, 86), (13, 59, 87), (11, 60, 88), (14, 61, 89), (7, 62, 90),
         (3, 64, 91), (9, 65, 92), (12, 66, 93), (6, 67, 94)]
SLOPED_WIRES = [(10, 12), (5, 6), (10, 3), (5, 9)]          # _road_sloped_sprites index -> (bits, slope)
# bridge catenary offset -> (bits, slope, back sprite, front sprite)
BRIDGE_WIRES = [(5, 0, 95, 97), (10, 0, 96, 98), (10, 12, 99, 103), (5, 6, 102, 106), (10, 3, 100, 104), (5, 9, 101, 105)]


def add_jobs(add):
    for o, (bits, slope) in enumerate(ROAD_SPRITES):
        add(93000 + o, "trams", args=dict(kind="overlay", bits=bits, slope=slope, seed=o), extra=(T, 4 + o),
            mask=GRASS + slope)
        where = [(T, 27 + o)] + [(T, 107 + k) for k, off in BRIDGE_TRACK.items() if off == o]
        add(93020 + o, "trams", args=dict(kind="ground", bits=bits, slope=slope, seed=o), extra=where,
            mask=GRASS + slope)
    for i, (bits, front, back) in enumerate(WIRES):
        add(93040 + i, "trams", args=dict(kind="wires", bits=bits, part="front"), extra=(T, front), alpha=40)
        add(93060 + i, "trams", args=dict(kind="wires", bits=bits, part="back"), extra=(T, back), alpha=40)
    for k, (bits, slope) in enumerate(SLOPED_WIRES):
        add(93080 + k, "trams", args=dict(kind="wires", bits=bits, slope=slope, part="back"), extra=(T, 68 + k), alpha=40)
        add(93084 + k, "trams", args=dict(kind="wires", bits=bits, slope=slope, part="front"), extra=(T, 72 + k), alpha=40)
    for k, d in enumerate(("NE", "SE", "SW", "NW")):
        add(93090 + k, "trams", args=dict(kind="tunnel_wires", d=d), extra=(T, 80 + k), alpha=40)
    for k, (bits, slope, back, front) in enumerate(BRIDGE_WIRES):
        add(93100 + k, "trams", args=dict(kind="wires", bits=bits, slope=slope, part="back", deck=True),
            extra=(T, back), alpha=40)
        add(93106 + k, "trams", args=dict(kind="wires", bits=bits, slope=slope, part="front", deck=True),
            extra=(T, front), alpha=40)
    # depots: road depot parts 1408-1413 relocated (road_cmd.cpp): SE back, SE front, SW back, SW front, NE, NW
    for i, (d, part, o) in enumerate((("SE", "back", (0, 0)), ("SE", "front", (15, 0)), ("SW", "back", (0, 0)),
                                      ("SW", "front", (0, 15)), ("NE", None, (0, 15)), ("NW", None, (15, 0)))):
        tracked = part == "back"                             # the floor with tram rails in it is a sprite of its own
        add(93120 + i, "depots", args=dict(kind="road", d=d, part=part, origin=o), cc=True,
            extra=[(T, 113 + i)] if tracked else [(T, 113 + i), (T, 49 + i)])
        if tracked:
            add(93126 + i // 2, "depots", args=dict(kind="road", d=d, part=part, origin=o, tram=True), cc=True, extra=(T, 49 + i))

    # sloped track pieces (extra-sloped-tracks.pnml, SPR_TRACKS_FOR_SLOPES_RAIL_BASE): rails only, drawn in the
    # crash palette as path reservations on slopes 12, 6, 3, 9 (rail_cmd.cpp _track_sloped_sprites)
    for k, (t, slope) in enumerate((("x", 12), ("y", 6), ("x", 3), ("y", 9))):
        add(93200 + k, "infra_rail", args=dict(kind="track", tracks=(t,), slope=slope, parts="rails", seed=k),
            mask=GRASS + slope, extra=("extra-sloped-tracks.pnml", k))

    # locks (extra-plus-locks.pnml normal set, and the same in extra-canals.pnml 4-27): 93300-93323
    # n = group * 4 + k: groups middle rear/front, lower rear/front, upper rear/front; k = SE, NE, SW, NW
    for g, (part, side) in enumerate((("middle", "rear"), ("middle", "front"), ("lower", "rear"),
                                       ("lower", "front"), ("upper", "rear"), ("upper", "front"))):
        for k, d in enumerate(("SE", "NE", "SW", "NW")):
            n = g * 4 + k
            add(93300 + n, "trams_locks", args=dict(kind="lock", d=d, part=part, side=side, seed=k),
                extra=[("extra-plus-locks.pnml", n), ("extra-canals.pnml", 4 + n)])

    # aqueducts (extra-aqueduct.pnml): ramps SW, SE, NE, NW, middle X, Y (water: tools/sgfx/trams_water.py),
    # pillars X, Y = our concrete bridge's
    for k, (axis, south) in enumerate((("x", False), ("y", False), ("x", True), ("y", True))):
        add(93400 + k, "trams_aqueduct", args=dict(kind="aqueduct_head", axis=axis, south=south), flags="ANIM",
            extra=("extra-aqueduct.pnml", k), water=True)
    for k, axis in enumerate("xy"):
        add(93404 + k, "trams_aqueduct", args=dict(kind="aqueduct_mid", axis=axis), flags="ANIM",
            extra=("extra-aqueduct.pnml", 4 + k), water=True)
        add(93406 + k, "infra_bridge", args=dict(kind="bridge_mid", axis=axis, part="pillar"),
            extra=("extra-aqueduct.pnml", 6 + k))
