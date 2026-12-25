"""infra jobs (see jobs.py for add()): temperate roads, rail track, stations, bridges.

Ground-type jobs carry ground=GID (grass sprite composited under them by infra_post.py) or
mask=GID (cut to that sprite's outline). Build: tools/sgfx/infra_build.sh [IDS|model names].
"""

# the 19 road sprites of a set: index -> (road bits NW=1 SW=2 SE=4 NE=8, slope)
ROAD_SPRITES = [(5, 0), (10, 0), (15, 0), (13, 0), (11, 0), (7, 0), (14, 0), (3, 0), (9, 0), (12, 0), (6, 0),
                (10, 12), (5, 6), (10, 3), (5, 9), (8, 0), (4, 0), (2, 0), (1, 0)]

GRASS = 3981            # flat grass; + slope number for the sloped ones


def add_jobs(add):
    # roads: 1313-1331 town (pavements), 1332-1350 country (grass verges)
    for i, (bits, slope) in enumerate(ROAD_SPRITES):
        add(1313 + i, "infra", args=dict(kind="road", bits=bits, slope=slope, town=True, seed=i), mask=GRASS + slope)
        add(1332 + i, "infra", args=dict(kind="road", bits=bits, slope=slope, town=False, seed=i), ground=GRASS + slope)
    add(1406, "infra", args=dict(kind="street_light", side="right"))
    add(1407, "infra", args=dict(kind="street_light", side="left"))

    # rail track (temperate): overlays 1005-1010, track + ground 1011-1036
    for sid, t in zip(range(1005, 1011), ("x", "y", "upper", "lower", "right", "left")):
        add(sid, "infra_rail", args=dict(kind="track", tracks=(t,), parts="overlay", seed=sid), mask=GRASS)
    flat = [("y",), ("x",), ("upper",), ("lower",), ("right",), ("left",), ("x", "y")]
    for i, ts in enumerate(flat):
        add(1011 + i, "infra_rail", args=dict(kind="track", tracks=ts, seed=i), ground=GRASS)
    # junction grounds: ballast where tracks may run (none ending at NE, SW, NW, SE; all) and the switch
    # timbers at the tile edges; infra_post.py adds what it cut out of the overlays (models/infra_rail.py)
    for i, ts in enumerate((("y", "lower", "left"), ("y", "upper", "right"), ("x", "lower", "right"),
                            ("x", "upper", "left"), ("x", "y", "upper", "lower", "left", "right"))):
        add(1018 + i, "infra_rail", args=dict(kind="track", tracks=ts, parts="ground", seed=i), ground=GRASS)
    sloped = [(8, "lower"), (4, "left"), (1, "right"), (2, "upper"), (14, "right"), (7, "lower"), (11, "left"),
              (13, "upper"), (12, "x"), (6, "y"), (3, "x"), (9, "y")]
    for i, (slope, t) in enumerate(sloped):
        add(1023 + i, "infra_rail", args=dict(kind="track", tracks=(t,), slope=slope, seed=i), ground=GRASS + slope)
    add(1035, "infra_rail", args=dict(kind="track", tracks=("upper", "lower")), ground=GRASS)
    add(1036, "infra_rail", args=dict(kind="track", tracks=("left", "right")), ground=GRASS)

    # level crossings: 1370 + rail axis (x, y), +2 barred; country 1370-1373, town 1374-1377
    for k, town in ((0, False), (4, True)):
        for j, (axis, closed) in enumerate((("x", False), ("y", False), ("x", True), ("y", True))):
            add(1370 + k + j, "infra_rail", args=dict(kind="crossing", axis=axis, closed=closed, town=town, seed=j),
                keep_above=True, **({"mask": GRASS} if town else {"ground": GRASS}))

    # depots: rail 1063-1068, road 1408-1413 (+ yard 2634); parts and origins as in track_land.h / road_land.h
    for sid, d, part, o in ((1063, "SE", "back", (2, 2)), (1064, "SE", "front", (13, 2)), (1065, "SW", "back", (2, 2)),
                            (1066, "SW", "front", (2, 13)), (1067, "NE", None, (2, 13)), (1068, "NW", None, (13, 2))):
        add(sid, "infra_bld", args=dict(kind="depot", d=d, part=part, origin=o, rail=True), cc=True)
    for sid, d, part, o in ((1408, "SE", "back", (0, 0)), (1409, "SE", "front", (15, 0)), (1410, "SW", "back", (0, 0)),
                            (1411, "SW", "front", (0, 15)), (1412, "NE", None, (0, 15)), (1413, "NW", None, (15, 0))):
        add(sid, "infra_bld", args=dict(kind="depot", d=d, part=part, origin=o, rail=False), cc=True)
    # 2634 (depot yard) is the airport concrete: drawn by jobs_industry

    # bay road stops 2692-2723: ground and the three parts per direction (origins from station_land.h)
    ORG = {True: {"a": {"NE": (2, 0), "SE": (0, 3), "SW": (3, 15), "NW": (15, 2)},
                  "b": {"NE": (13, 0), "SE": (0, 0), "SW": (0, 0), "NW": (0, 13)},
                  "c": {"NE": (0, 13), "SE": (13, 3), "SW": (3, 0), "NW": (0, 0)}},
           False: {"a": {"NE": (0, 15), "SE": (15, 3), "SW": (3, 0), "NW": (0, 0)},
                   "b": {"NE": (13, 0), "SE": (0, 0), "SW": (0, 0), "NW": (0, 13)},
                   "c": {"NE": (2, 0), "SE": (0, 3), "SW": (3, 15), "NW": (15, 2)}}}
    for base, bus in ((2692, True), (2708, False)):
        for i, d in enumerate(("NE", "SE", "SW", "NW")):
            add(base + i, "infra_bld", args=dict(kind="road_stop", d=d, bus=bus, part="ground"), mask=GRASS, cc=True)
            for k, part in enumerate("abc"):
                add(base + 4 + 4 * k + i, "infra_bld", args=dict(kind="road_stop", d=d, bus=bus, part=part,
                                                               origin=ORG[bus][part][d], seed=i), cc=True)

    # railway boundary fences 1301-1308 (origins as in rail_cmd.cpp _fence_offsets)
    FENCES = ((1301, dict(axis="x"), (0, 1)), (1302, dict(axis="y"), (1, 0)),
              (1303, dict(diag="vert"), (8, 8)), (1304, dict(diag="horz"), (8, 8)),
              (1305, dict(axis="x", rise=1), (0, 1)), (1306, dict(axis="y", rise=1), (1, 0)),
              (1307, dict(axis="x", rise=-1), (0, 1)), (1308, dict(axis="y", rise=-1), (1, 0)))
    for sid, kw, o in FENCES:
        add(sid, "infra_rail", args=dict(kind="fence", **kw))

    # rail station 1069-1086 (station_land.h layouts 0-7)
    ST = ((1069, "y", "plat_front", (11, 0, 0)), (1070, "x", "plat_rear", (0, 0, 0)), (1071, "y", "plat_rear", (0, 0, 0)),
          (1072, "x", "plat_front", (0, 11, 0)), (1073, "x", "building", (0, 0, 0)), (1074, "y", "building", (0, 0, 0)),
          (1075, "y", "pillars_front", (11, 0, 0)), (1076, "x", "pillars_rear", (0, 0, 0)),
          (1077, "y", "pillars_rear", (0, 0, 0)), (1078, "x", "pillars_front", (0, 11, 0)),
          (1079, "x", "roof_a", (0, 0, 16)), (1080, "y", "roof_a", (0, 0, 16)), (1081, "x", "roof_b", (0, 0, 16)),
          (1082, "y", "roof_b", (0, 0, 16)), (1083, "x", "glass_a", (0, 0, 16)), (1084, "y", "glass_a", (0, 0, 16)),
          (1085, "x", "glass_b", (0, 0, 16)), (1086, "y", "glass_b", (0, 0, 16)))
    # the roof glass is a child sprite (TILE_SEQ_CHILD): OpenTTD draws it relative to the roof sprite's
    # top-left corner, so the roof keeps one exact rectangle (unify, NOCROP) and the glass is placed against it
    for sid, axis, part, o in ST:
        kw = {}
        if part.startswith("roof"):
            kw = dict(unify=True, flags="NOCROP", cc_clean=True)
        elif part.startswith("glass"):
            kw = dict(child_of=sid - 4)
        elif part == "building":
            kw = dict(cc_clean=True)
        add(sid, "infra_station", args=dict(kind="station", axis=axis, part=part, origin=o, seed=sid), cc=True, **kw)

    # light signals 1275-1290: (facing, red/green) in SignalOffsets order
    # SignalOffsets order. The two Y slots are named after the far end (SIGNAL_TO_SOUTHEAST is the signal
    # for trains heading SE, drawn on signal bit 3 = Y_SE), so their lamps face NW, and the other way round:
    # checked against OpenGFX in game (tools/sgfx/signal_ingame.sh)
    for i, face in enumerate(("SW", "NE", "NW", "SE", "E", "W", "S", "N")):
        for g in (0, 1):
            add(1275 + 2 * i + g, "infra_rail", args=dict(kind="signal", face=face, green=bool(g)))

    # tunnel portals: rail 2365-2372, road 2389-2396; per direction (NE, SE, SW, NW) ground + roof
    for base, road in ((2365, False), (2389, True)):
        for i, (d, slope) in enumerate((("NE", 12), ("SE", 6), ("SW", 3), ("NW", 9))):
            add(base + 2 * i, "infra_tunnel", args=dict(kind="tunnel", d=d, road=road, part="ground"),
                ground=GRASS + slope, keep_above=True)
            add(base + 2 * i + 1, "infra_tunnel", args=dict(kind="tunnel", d=d, road=road, part="roof"))

    # bridge heads shared by most bridges: rail 2437-2444, road 2445-2452
    HEADS = (("x", True, True), ("x", False, True), ("y", True, True), ("y", False, True),
             ("x", True, False), ("x", False, False), ("y", True, False), ("y", False, False))
    for base, road in ((2437, False), (2445, True)):
        for i, (axis, south, sloped) in enumerate(HEADS):
            add(base + i, "infra_bridge", args=dict(kind="bridge_head", axis=axis, south=south, sloped=sloped, road=road))
    # middle pieces: concrete 2493-2498, steel arch 2499-2504, steel truss 2553-2558, piers 2505-2506
    for base, style in ((2493, "concrete"), (2499, "arch"), (2553, "girder")):
        for i, (axis, road) in enumerate((("x", False), ("y", False), ("x", True), ("y", True))):
            add(base + i, "infra_bridge", args=dict(kind="bridge_mid", axis=axis, road=road, style=style, part="rear"))
        add(base + 4, "infra_bridge", args=dict(kind="bridge_mid", axis="x", style=style, part="front"))
        add(base + 5, "infra_bridge", args=dict(kind="bridge_mid", axis="y", style=style, part="front"))
    add(2505, "infra_bridge", args=dict(kind="bridge_mid", axis="x", part="pillar"))
    add(2506, "infra_bridge", args=dict(kind="bridge_mid", axis="y", part="pillar"))

    # road works: excavations 1414 (X) / 1415 (Y), bulldozer 1416-1419 (NE, SE, SW, NW)
    add(1414, "infra_bld", args=dict(kind="excavation", axis="x"))
    add(1415, "infra_bld", args=dict(kind="excavation", axis="y"))
    for sid, d in zip(range(1416, 1420), (1, 3, 5, 7)):
        add(sid, "infra_bld", args=dict(kind="bulldozer"), dir=d, scale=1.0)

    # wooden bridge (early years): heads rail 2537-2544 / road 2529-2536, middles 2545-2552
    WH = {"y_n_s": 2541, "x_n_s": 2542, "y_s_s": 2543, "x_s_s": 2544,
          "y_n_f": 2537, "x_n_f": 2538, "x_s_f": 2539, "y_s_f": 2540}
    for key, sid in WH.items():
        axis, end, kind_ = key.split("_")
        for road, off in ((False, 0), (True, -8)):
            add(sid + off, "infra_bridge", args=dict(kind="bridge_head", axis=axis, south=end == "s", sloped=kind_ == "s",
                                                     road=road, wood=True))
    for sid, axis, road in ((2545, "y", False), (2546, "x", False), (2547, "y", True), (2548, "x", True)):
        add(sid, "infra_bridge", args=dict(kind="bridge_mid", axis=axis, road=road, style="wood", part="rear"))
    add(2549, "infra_bridge", args=dict(kind="bridge_mid", axis="y", style="wood", part="front"))
    add(2550, "infra_bridge", args=dict(kind="bridge_mid", axis="x", style="wood", part="front"))
    add(2551, "infra_bridge", args=dict(kind="bridge_mid", axis="y", style="wood", part="pillar"))
    add(2552, "infra_bridge", args=dict(kind="bridge_mid", axis="x", style="wood", part="pillar"))

    # suspension bridge tiles A (north), B (south), C/D (inner north/south), E (middle odd); F = concrete deck
    SUS = {"A": (2473, 2469, 2461, 2453, 2463, 2455, 2481, 2477), "B": (2474, 2470, 2462, 2454, 2464, 2456, 2482, 2478),
           "C": (2476, 2472, 2466, 2458, 2468, 2460, 2484, 2480), "D": (2475, 2471, 2465, 2457, 2467, 2459, 2483, 2479),
           "E": (2486, 2485, 2488, 2487, 2490, 2489, 2492, 2491)}
    for tile, ids in SUS.items():
        rx, ry, ox, oy, fx, fy, px, py = ids
        for sid, axis, road in ((rx, "x", False), (ry, "y", False), (ox, "x", True), (oy, "y", True)):
            add(sid, "infra_bridge", args=dict(kind="bridge_mid", axis=axis, road=road, style="suspension", part="rear", tile=tile), paint=True)
        add(fx, "infra_bridge", args=dict(kind="bridge_mid", axis="x", style="suspension", part="front", tile=tile), paint=True)
        add(fy, "infra_bridge", args=dict(kind="bridge_mid", axis="y", style="suspension", part="front", tile=tile), paint=True)
        add(px, "infra_bridge", args=dict(kind="bridge_mid", axis="x", part="pillar", tile=tile))
        add(py, "infra_bridge", args=dict(kind="bridge_mid", axis="y", part="pillar", tile=tile))

    # cantilever (steel truss, deepest over the piers) and tubular steel bridges: per piece
    # (rail X, rail Y, road X, road Y, front X, front Y, pillar X, pillar Y); 0 = no sprite
    for style, pieces in (("cantilever", {"north": (2509, 2510, 2515, 2516, 2521, 2522, 0, 0),
                                          "south": (2507, 2512, 2513, 2518, 2519, 2524, 2525, 2528),
                                          "middle": (2508, 2511, 2514, 2517, 2520, 2523, 2526, 2527)}),
                          ("tubular", {"north": (2571, 2572, 2577, 2578, 2561, 2562, 0, 0),
                                       "south": (2569, 2574, 2575, 2580, 2559, 2564, 2565, 2568),
                                       "middle": (2570, 2573, 2576, 2579, 2560, 2563, 2566, 2567)})):
        for piece, ids in pieces.items():
            rx, ry, ox, oy, fx, fy, px, py = ids
            for sid, axis, road in ((rx, "x", False), (ry, "y", False), (ox, "x", True), (oy, "y", True)):
                add(sid, "infra_bridge", args=dict(kind="bridge_mid", axis=axis, road=road, style=style, part="rear", piece=piece), paint=True)
            add(fx, "infra_bridge", args=dict(kind="bridge_mid", axis="x", style=style, part="front", piece=piece), paint=True)
            add(fy, "infra_bridge", args=dict(kind="bridge_mid", axis="y", style=style, part="front", piece=piece), paint=True)
            if px:
                add(px, "infra_bridge", args=dict(kind="bridge_mid", axis="x", part="pillar", piece="joint"))
                add(py, "infra_bridge", args=dict(kind="bridge_mid", axis="y", part="pillar", piece="joint"))
