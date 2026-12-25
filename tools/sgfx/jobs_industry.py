"""industry jobs (see jobs.py for add()). One add(sprite_id, "industry", args=dict(...)) per sprite.

Building sprites: kind + stage (0..3) + the bounding-box origin (dx, dy) of OpenTTD 16's
table/industry_land.h, so the sprite lines up with the game's own; part=(px, py) for structures
spread over several tiles. Ground sprites: alpha=200 (they cover the 64 x 31 diamond).
"""


CC_CLEAN = {2633, 2657, 2668} | set(range(2650, 2656)) | set(range(2659, 2663)) | set(range(94006, 94012)) | set(range(2611, 2632))      # airports, large HQs: stripes, cloths and letters without a purple rim


def add_jobs(add_job):
    def add(sid, *a, **kw):
        return add_job(sid, *a, **(dict(kw, cc_clean=True) if sid in CC_CLEAN and kw.get("cc") else kw))

    import os
    if os.environ.get("SGFX_INDPREVIEW"):     # machine previews for models/industry_vehicles.py (not in the set)
        for k, (w, h) in enumerate((("belaz", 0), ("ekg", 0), ("mtz", 0), ("niva", 0), ("picker", 0), ("trailer", 0),
                                    ("tdt", 0), ("lvov", 0), ("loader", 0), ("dozer", 0), ("crane", 0), ("lorry", 0),
                                    ("belaz", 90), ("ekg", 90))):
            add(99600 + k, "industry", test=True, args=dict(kind="veh_preview", which=w, heading=h))
    # industries have no owner (OpenTTD would paint a CC mask in their random colour): only the
    # company-owned kinds keep company colour, models/industry.py decc repaints the rest
    COMPANY = {"hq_ground", "hq_building", "apt_ground", "heliport", "terminal_a", "terminal_b", "terminal_c",
               "control_tower", "concourse", "hangar", "apt_fence", "airfield_building", "small_tower", "windsock",
               "dock_slope", "dock_flat", "ship_depot", "jetway"}

    def b(sid, kind, stage=3, dx=0, dy=0, cc=False, anim=False, **kw):
        o = dict(cc=True) if cc and kind in COMPANY else {}
        if anim:
            o["flags"] = "ANIM"
        add(sid, "industry", args=dict(kind=kind, stage=stage, dx=dx, dy=dy, **kw), **o)

    def g(sid, kind="ground", cc=False, **kw):
        add(sid, "industry", args=dict(kind=kind, **kw), alpha=200, **(dict(cc=True) if cc and kind in COMPANY else {}))

    # ---- coal mine (gfx 0-6)
    b(2011, "coal_headframe", 0, 7, 0)
    b(2012, "coal_headframe", 1, 7, 0)
    for sid, f in ((2013, 0), (2014, 1), (2015, 2)):
        b(sid, "coal_headframe", 3, 7, 0, frame=f)
    b(2016, "coal_plant", 0, 1, 2)
    b(2017, "coal_plant", 1, 1, 2)
    b(2018, "coal_plant", 3, 1, 2)
    b(2019, "coal_abk", 0, 4, 4)
    b(2020, "coal_abk", 1, 4, 4)
    b(2021, "coal_abk", 3, 4, 4)
    g(2022, style="concrete")
    g(2023, kind="coal_yard", v=0)
    g(2024, kind="coal_yard", v=1)
    g(2025, kind="coal_yard", v=2)

    # ---- power station (gfx 7-10)
    for sid, st in ((2045, 0), (2046, 1), (2047, 3)):
        b(sid, "cooling_tower", st, 1, 1)
    for sid, st in ((2048, 0), (2049, 1), (2050, 3)):
        b(sid, "main_building", st, 0, 2)
    for sid, st in ((2051, 0), (2052, 1), (2053, 3)):
        b(sid, "control_block", st, 1, 0)
    b(2054, "switchyard", 3, 1, 2)

    # ---- sawmill (gfx 11-15)
    for sid, st in ((2061, 0), (2062, 1), (2063, 3)):
        b(sid, "saw_shed", st, 1, 0)
    for sid, st in ((2064, 0), (2065, 1), (2066, 3)):
        b(sid, "drying_kilns", st, 0, 1)
    for sid, st in ((2067, 0), (2068, 1), (2069, 3)):
        b(sid, "sawmill_hall", st, 1, 1)
    b(2070, "log_yard", 3, 0, 0)
    b(2071, "plank_yard", 3, 0, 1)

    # ---- forest (gfx 16-17): trees growing in four stages, the felled cut, the forest floor
    for sid, age in ((2072, 0), (2073, 1), (2074, 2), (2075, 3)):
        b(sid, "forest_trees", 3, 0, 0, age=age)
    b(2076, "forest_felled", 3, 0, 0)

    # ---- oil refinery (gfx 18-23), industry colour on the tanks and pipes
    for sid, st in ((2078, 0), (2079, 1), (2080, 3)):
        b(sid, "ref_tank", st, 1, 1, cc=True)
    for sid, st in ((2081, 0), (2082, 1), (2083, 3)):
        b(sid, "ref_columns", st, 3, 3, cc=True)
    b(2084, "ref_flare", 0, 4, 4, cc=True)
    b(2085, "ref_flare", 1, 4, 4, cc=True)
    b(2086, "ref_flare", 3, 4, 4, cc=True)
    for sid, st in ((2087, 0), (2088, 1), (2089, 3)):
        b(sid, "ref_unit", st, 2, 0, cc=True)
    for sid, st in ((2090, 0), (2091, 1), (2092, 3)):
        b(sid, "ref_furnace", st, 0, 0, cc=True)
    for sid, st in ((2093, 0), (2094, 1), (2095, 3)):
        b(sid, "ref_office", st, 3, 1)

    # ---- oil rig (gfx 26-28 along y; 2099 stays empty)
    for py, ids in enumerate(((2103, 2100, 2096), (2104, 2101, 2097), (2105, 2102, 2098))):
        for sid, st in zip(ids, (0, 1, 3)):
            b(sid, "oil_rig", st, 0, 0, part=(0, py))

    # ---- temperate iron ore mine (gfx 100-115): a 4 x 4 open pit made only of ground sprites,
    # gfx 100 + 4 x + y, three sets: stage 0, stages 1-2, stage 3
    for base, st in ((2293, 0), (2309, 1), (2325, 3)):
        for x in range(4):
            for y in range(4):
                g(base + 4 * x + y, kind="iron_pit", stage=st, part=(x, y))

    # ---- sub-tropical copper ore mine (gfx 47-51; 48 is 47 animated): models/industry_copper.py
    b(2026, "copper_shaft", 0, 3, 2)
    b(2027, "copper_shaft", 1, 3, 2)
    for sid, f in ((2028, 0), (2029, 1), (2030, 2)):
        b(sid, "copper_shaft", 3, 3, 2, frame=f)
    for sid, st in ((2031, 0), (2032, 1), (2033, 3)):
        b(sid, "copper_crusher", st, 3, 2)
    for sid, st in ((2034, 0), (2035, 1), (2036, 3)):
        b(sid, "copper_main", st, 4, 4)
    for sid, st in ((2037, 0), (2038, 1), (2039, 3)):
        b(sid, "copper_yard", st, 2, 1)

    # ---- steel mill (models/industry_steel.py): steel shop 2 x 2 (gfx 52-55: converter shop, rolling
    # mill, slab yard), blast furnace unit 2 x 1 (gfx 56-57: furnace, stoves).
    # per gfx: stage-0 plate, stage 1-2 ground + building, stage 3 ground + building
    for part, s0, (g1, b1), (g3, b3), kind_, gv in (
            ((0, 0), 2140, (2129, 2130), (2118, 2119), "steel_works", "hall"),
            ((0, 1), 2141, (2131, 2132), (2120, 2121), "steel_works", "hall"),
            ((1, 0), 2142, (2133, 2134), (2122, 2123), "steel_works", "mill"),
            ((1, 1), 2143, (2135, None), (2124, None), "steel_works", "yard"),
            ((0, 0), 2144, (2136, 2137), (2125, 2126), "bf_unit", "bf"),
            ((1, 0), 2145, (2138, 2139), (2127, 2128), "bf_unit", "stoves")):
        b(s0, "foundation_plate", 3, 0, 0)
        g(g1, kind="steel_ground", v="site", seed=g1)
        g(g3, kind="steel_ground", v=gv, seed=g3)
        if b1:
            b(b1, kind_, 1, 0, 0, part=part, cc=True)
            b(b3, kind_, 3, 0, 0, part=part, cc=True)

    # ---- factory 2 x 2 (gfx 39-42): stage-0 plates, stage 1-2 shells (2160: crane over the yard pit)
    for part, s0, s1, g3, b3 in (((0, 0), 2153, 2157, 2146, 2150), ((0, 1), 2154, 2158, 2147, 2151),
                                 ((1, 0), 2155, 2159, 2148, 2152)):
        b(s0, "foundation_plate", 3, 0, 0)
        b(s1, "factory", 1, 0, 0, part=part, cc=True)
        g(g3, kind="factory_ground", v="hall", seed=g3)
        b(b3, "factory", 3, 0, 0, part=part, cc=True)
    b(2156, "foundation_plate", 3, 0, 0)
    b(2160, "site_crane", 3, 0, 0)
    g(2149, kind="factory_ground", v="yard", seed=7, cc=True)

    # ---- kolkhoz (gfx 33-38): office over two tiles, cowshed, machine yard, silage towers, grain dryer
    b(2108, "kolkhoz_office", 3, 0, 0, part=(0, 0), cc=True)
    b(2109, "kolkhoz_office", 3, 0, 0, part=(0, 1), cc=True)
    b(2111, "cow_shed", 3, 0, 0, cc=True)
    b(2113, "machine_yard", 3, 0, 0)
    b(2115, "silage_towers", 3, 0, 0)
    b(2117, "grain_dryer", 3, 0, 0)

    # ---- Gosbank (gfx 58-59, two tiles along x)
    b(2180, "gosbank", 3, 0, 0, part=(0, 0))
    b(2181, "gosbank", 3, 0, 0, part=(1, 0))
    g(2182, kind="paved")
    g(2183, kind="paved")

    # ---- oil wells (gfx 29-32): the pad and six pumpjack phases
    for k, sid in enumerate(range(2174, 2180)):
        b(sid, "pumpjack", 3, 0, 0, phase=k)

    # ---- effects (models/effects.py, painted cards): smoke, steam, sparks; offsets put them on our stacks
    def fx(sid, kind, frame, alpha=90):
        add(sid, "effects", args=dict(kind=kind, frame=frame), alpha=alpha)
    for k in range(8):
        fx(3701 + k, "chimney", k)              # power station plume (EV_CHIMNEY_SMOKE)
    for k in range(5):
        fx(2040 + k, "smoke", k)                # copper mine stack, crash smoke
        fx(3079 + k, "steam", k)                # steam engines
    for k in range(6):
        fx(3073 + k, "diesel", k)               # diesel engines
        fx(3084 + k, "espark", k, alpha=60)     # electric trains
        fx(2055 + k, "psspark", k, alpha=60)    # power station switchyard flashovers
    for k in range(4):
        fx(3737 + k, "breakdown", k)            # broken-down vehicles
    for k in range(16):
        fx(3709 + k, "boom_large", k)           # explosions: crashes, disasters
    for k in range(12):
        fx(3725 + k, "boom_small", k)

    # ---- objects: TV transmitter, lighthouse
    b(2601, "transmitter", 3, 7, 7)
    b(2602, "lighthouse", 3, 4, 4)

    # ---- company headquarters, five sizes over 2 x 2 tiles (N, E, W, S = parts (0,0), (0,1), (1,0), (1,1));
    # tiny and small are ground sprites only, the others have buildings on N, E and W
    N, E, W, S = (0, 0), (0, 1), (1, 0), (1, 1)
    for size, base in ((0, 2603), (1, 2607)):
        for k, part in enumerate((N, E, W, S)):
            g(base + k, kind="hq_ground", size=size, part=part, cc=True)
    for size, ids in ((2, (2611, 2612, 2613, 2614, 2615, 2616, 2617)), (3, (2618, 2619, 2620, 2621, 2622, 2623, 2624)),
                      (4, (2625, 2626, 2627, 2628, 2629, 2630, 2631))):
        for (gid, bid), part in zip(((ids[0], ids[1]), (ids[2], ids[3]), (ids[4], ids[5])), (N, E, W)):
            g(gid, kind="hq_ground", size=size, part=part, cc=True)
            b(bid, "hq_building", 3, 0, 0, part=part, size=size, cc=True)
        g(ids[6], kind="hq_ground", size=size, part=S, cc=True)

    # ---- airports: grounds (PAG slabs, taxiway edges, runway), buildings, radar, windsock, fences
    for sid, v in zip(range(2634, 2645), ("apron", "stand", "ns_west", "ew_south", "xing_south", "xing_west", "ns_ctr",
                                          "xing_east", "ns_east", "ew_north", "ew_ctr")):
        g(sid, kind="apt_ground", v=v, seed=sid)
    for sid in range(2645, 2649):
        g(sid, kind="apt_ground", v="runway", seed=sid)
    g(2649, kind="apt_ground", v="runway_end")
    b(2633, "heliport", 3, 0, 0, cc=True)
    b(2650, "terminal_a", 3, 2, 0, cc=True)
    b(2651, "control_tower", 3, 3, 3, cc=True)
    b(2652, "concourse", 3, 0, 1, cc=True)
    b(2653, "terminal_b", 3, 3, 3, cc=True)
    b(2654, "terminal_c", 3, 0, 3, cc=True)
    b(2655, "hangar", 3, 14, 0, cc=True, door="y")      # door on the SE face, as OpenGFX
    add(2656, "empty")
    b(2657, "hangar", 3, 14, 0, cc=True, small=True, door="y")
    add(2658, "empty")
    for k, (sid, dx, dy) in enumerate(((2659, 7, 11), (2660, 2, 7), (2661, 3, 2), (2662, 0, 8))):
        b(sid, "jetway", 3, dx, dy, cc=True, n=k + 1)
    b(2663, "apt_fence", 3, 0, 0, cc=True, along="y")
    b(2664, "apt_fence", 3, 0, 0, cc=True, along="x")
    g(2665, kind="airfield_building", v="a", cc=True)
    g(2666, kind="airfield_building", v="b", cc=True)
    g(2667, kind="airfield_building", v="c", cc=True)
    b(2668, "small_tower", 3, 0, 0, cc=True)
    for sid, v in zip(range(2669, 2673), ("field", "field_mark", "field", "field_mark")):
        g(sid, kind="apt_ground", v=v, seed=sid)
    g(2673, kind="apt_ground", v="strip_end")
    g(2674, kind="apt_ground", v="strip")
    g(2675, kind="apt_ground", v="strip_end")
    for k in range(4):
        b(2676 + k, "windsock", 3, 4, 11, cc=True, frame=k)
    for k in range(12):
        add(2680 + k, "industry", args=dict(kind="radar", stage=3, dx=7, dy=7, frame=k), **(dict(steady=2680) if k else {}))      # render all 12 together

    # ---- new airports (extra grf, extra-openttd-airport.pnml, OpenTTD's SPR_AIRPORTX_BASE + n): tarmac,
    # NS runway (four pieces, end), hangars facing S / W / N / E (+ the S / W rear-wall children, empty: our
    # hangar is one sprite), the helistation pad, half-grass overlays; and the helipad of the big airports
    # (SPR_AIRPORT_HELIPAD = OpenTTD gui sprite 86, a child at (10, 6) over the apron)
    AX = "extra-openttd-airport.pnml"

    def ax(sid, n, kind, ground=False, **kw):
        if ground:
            add(sid, "industry", args=dict(kind=kind, **kw), alpha=200, extra=(AX, n))
        else:
            add(sid, "industry", args=dict(kind=kind, stage=3, **kw), extra=(AX, n), cc=True)
    ax(94000, 0, "apt_ground", ground=True, v="apron", seed=94000)
    for k in range(4):
        ax(94001 + k, 1 + k, "apt_ground", ground=True, v="runway", axis="y", seed=94001 + k)
    ax(94005, 5, "apt_ground", ground=True, v="runway_end", axis="y")
    ax(94006, 6, "hangar", dx=14, dy=0, door="y")
    add(94007, "empty", extra=(AX, 7))
    ax(94008, 8, "hangar", dx=14, dy=0, door="x")
    add(94009, "empty", extra=(AX, 9))
    ax(94010, 10, "hangar", dx=14, dy=0, door="back_x")
    ax(94011, 11, "hangar", dx=14, dy=0, door="back_y")
    add(94012, "industry", args=dict(kind="helipad", stage=3, dx=0, dy=1, cx=8.0, cy=8.0, d=12.4, z=-0.82), extra=(AX, 12))
    # 94013/94014 are then replaced by grass_half.py: the landscape grass tile 3981 cut in half (no seam)
    add(94013, "industry", args=dict(kind="apt_ground", v="grass_right", seed=13), extra=(AX, 13))
    add(94014, "industry", args=dict(kind="apt_ground", v="grass_left", seed=14), extra=(AX, 14))
    add(94015, "industry", args=dict(kind="helipad", stage=3, dx=10, dy=6, cx=7.4, cy=8.6, d=13.0),
        extra=("extra-openttd-gui.pnml", 86))

    # ---- docks: shore part on the four slopes, pier part on water (portal crane)
    b(2727, "dock_slope", 3, 0, 4, cc=True, slope="ne")
    b(2728, "dock_slope", 3, 4, 0, cc=True, slope="se")
    b(2729, "dock_slope", 3, 0, 4, cc=True, slope="sw")
    b(2730, "dock_slope", 3, 4, 0, cc=True, slope="nw")
    b(2731, "dock_flat", 3, 0, 4, cc=True, axis="x")
    b(2732, "dock_flat", 3, 4, 0, cc=True, axis="y")

    # ---- ship depot, built over both tiles (dx, dy count from the north tile): axis x (north 4072, south 4074 rear + 4070 front), axis y (4073, 4075 + 4071)
    b(4072, "ship_depot", 3, 0, 15, cc=True, axis="x", piece="north")
    b(4074, "ship_depot", 3, 16, 0, cc=True, axis="x", piece="back")
    b(4070, "ship_depot", 3, 16, 15, cc=True, axis="x", piece="front")
    b(4073, "ship_depot", 3, 15, 0, cc=True, axis="y", piece="north")
    b(4075, "ship_depot", 3, 0, 16, cc=True, axis="y", piece="back")
    b(4071, "ship_depot", 3, 15, 16, cc=True, axis="y", piece="front")
