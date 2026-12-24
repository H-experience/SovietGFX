"""climate jobs: industry (imported by jobs_climates.py).

Sub-arctic and sub-tropical industries, model "climate_industry" (tools/sgfx/models/climate_industry*.py).
Building sprites: kind + stage; every sprite here has its bounding box at the tile's north corner
(dx = dy = 0 in table/industry_land.h). Ground sprites: alpha=200. Sprites that a climate grf
replaces get ARCTIC / TROPIC + base id and test=True (see climate_pnml.py).
"""
from climate_pnml import ARCTIC, TROPIC


def add_jobs(add):
    # industries have no owner: no company colour (models/industry.py decc repaints the magenta)
    def b(sid, kind, stage=3, cc=False, anim=False, **kw):
        o = {}
        if anim:
            o["flags"] = "ANIM"
        if sid >= ARCTIC:
            o["test"] = True
        add(sid, "climate_industry", args=dict(kind=kind, stage=stage, **kw), **o)

    def g(sid, kind, stage=3, cc=False, **kw):
        o = {}
        if sid >= ARCTIC:
            o["test"] = True
        add(sid, "climate_industry", args=dict(kind=kind, stage=stage, **kw), alpha=200, **o)

    # ---- sub-arctic gold mine, 4 x 4 (gfx 72-87, 88 = the animated shaft): tile (x, y) = gfx 72 + 4 x + y.
    # Column x = 0: mill, ore yard, garages, office on piles; the rest: pit, pond, dump, shaft.
    tiles = [(x, y) for x in range(4) for y in range(4)]
    for k, (x, y) in enumerate(tiles):                     # stage 0: 2215 .. 2230, all grounds
        g(2215 + k, "gold_pit" if x else "gold_site", 0, part=(x, y))
    b(2231, "gold_mill", 1)
    g(2232, "gold_yard", 1)
    b(2233, "gold_garage", 1)
    b(2234, "gold_abk", 2)
    for k, (x, y) in enumerate(tiles[4:]):                 # stages 1-2 of the field: 2235 .. 2246
        g(2235 + k, "gold_pit", 1, part=(x, y))
    b(2247, "gold_mill", 3)
    g(2248, "gold_yard", 3)
    b(2249, "gold_garage", 3)
    b(2250, "gold_abk", 3)
    for k, (x, y) in enumerate(tiles[4:]):                 # finished field: 2251 .. 2262
        g(2251 + k, "gold_pit", 3, part=(x, y))
    for f in range(3):
        b(2263 + f, "gold_headframe", 3, frame=f)

    # ---- sub-arctic pulp and paper mill, 4 x 3 (gfx 64-71); stage sprites per gfx from industry_land.h
    b(2200, "pm_woodroom", 0)
    b(2201, "pm_woodroom", 2)
    b(2202, "pm_woodroom", 3)
    b(2214, "pm_chips")
    b(2203, "pm_tanks", 0)
    b(2204, "pm_tanks", 1)
    b(2205, "pm_tanks", 3)
    b(2206, "pm_logs")
    b(2207, "pm_digester", 1)
    b(2208, "pm_digester", 3)
    b(2209, "pm_digester", 3, chimney=True)
    b(2210, "pm_hall", 1)
    b(2211, "pm_hall", 2)
    b(2212, "pm_hall", 3, end=True)
    b(2213, "pm_hall", 3)

    # ---- sub-arctic printing works, 2 x 2 (gfx 43 (0,0), 44 (0,1), 45 (1,0), 46 (1,1)), industry colour
    for k, part in enumerate(((0, 0), (0, 1), (1, 0), (1, 1))):
        b(2161 + k, "print_works", 0, cc=True, part=part)
        b(2165 + k, "print_works", 2, cc=True, part=part)
        b(2169 + k, "print_works", 3, cc=True, part=part)

    # ---- arctic grf: snowbound taiga (forest gfx 16-17)
    A = ARCTIC
    for k in range(4):
        b(A + 2072 + k, "arctic_forest", 3, age=k)
    b(A + 2076, "arctic_felled")
    g(A + 2077, "arctic_forest_floor")

    # ---- arctic grf: kolkhoz in winter (gfx 33-38), master's buildings under snow
    g(A + 2106, "arctic_farm_ground", v="office", seed=1)
    g(A + 2107, "arctic_farm_ground", v="office", seed=2)
    b(A + 2108, "arctic_farm", kind_="kolkhoz_office", part=(0, 0), cc=True)
    b(A + 2109, "arctic_farm", kind_="kolkhoz_office", part=(0, 1), cc=True)
    g(A + 2110, "arctic_farm_ground", v="cattle", seed=3)
    b(A + 2111, "arctic_farm", kind_="cow_shed", cc=True)
    for gid, bid, kk, sd in ((2112, 2113, "machine_yard", 4), (2114, 2115, "silage_towers", 5), (2116, 2117, "grain_dryer", 6)):
        g(A + gid, "arctic_farm_ground", v="yard", seed=sd)
        b(A + bid, "arctic_farm", kind_=kk)

    # ---- arctic grf: oil wells (gfx 29-32): the snowy pad and six pumpjack phases
    g(A + 2173, "arctic_well_pad")
    for k in range(6):
        b(A + 2174 + k, "arctic_pumpjack", phase=k)

    # ---- food processing plant (gfx 60-63; arctic and tropic share the base sprites), industry colour
    b(2188, "fp_hall", 0, cc=True)
    b(2189, "fp_hall", 2, cc=True)
    b(2190, "fp_hall", 3, cc=True)
    b(2191, "fp_boiler", 0, cc=True)
    b(2192, "fp_boiler", 2, cc=True)
    b(2193, "fp_boiler", 3, cc=True)
    b(2194, "fp_tanks", 0, cc=True)
    b(2195, "fp_tanks", 1, cc=True)
    b(2196, "fp_tanks", 3, cc=True)
    b(2197, "fp_yard", 0, cc=True)
    b(2198, "fp_yard", 1, cc=True)
    b(2199, "fp_yard", 3, cc=True)

    # ---- second bank (gfx 89-90; arctic and tropic): paved forecourt with a clock stele, the bank office
    g(2184, "bank2_ground", v=0)
    g(2185, "bank2_ground", v=1)
    b(2186, "bank2_square")
    b(2187, "bank2")

    # ---- sub-tropical diamond mine, 3 x 3 (gfx 91 + 3 x + y): buildings on (0, *) and (1, 0), (2, 0);
    # the kimberlite pit fills (1..2, 1..2)
    dtiles = [(x, y) for x in range(3) for y in range(3)]
    for k, part in enumerate(dtiles):
        g(2266 + k, "diamond_pit", 0, part=part)
    for sid, kk, st in ((2275, "dm_office", 1), (2276, "dm_plant", 2), (2277, "dm_crusher", 1), (2278, "dm_sorting", 1),
                        (2281, "dm_water", 1), (2284, "dm_office", 3), (2285, "dm_plant", 3), (2286, "dm_crusher", 3),
                        (2287, "dm_sorting", 3), (2290, "dm_water", 3)):
        b(sid, kk, st)
    for sid, part in ((2279, (1, 1)), (2280, (1, 2)), (2282, (2, 1)), (2283, (2, 2))):
        g(sid, "diamond_pit", 1, part=part)
    for sid, part in ((2288, (1, 1)), (2289, (1, 2)), (2291, (2, 1)), (2292, (2, 2))):
        g(sid, "diamond_pit", 3, part=part)

    # ---- water tower (gfx 120) and water supply 2 x 2 (gfx 118 pump houses, 119 reservoirs)
    for sid, st in ((2344, 0), (2345, 1), (2346, 3)):
        b(sid, "water_tower", st, cc=True)
    for sid, st in ((2347, 0), (2348, 1), (2349, 3)):
        b(sid, "ws_pump", st, cc=True)
    for sid, st in ((2350, 0), (2351, 1), (2352, 3)):
        b(sid, "ws_reservoir", st, cc=True)

    # ---- lumber mill 2 x 2 (gfx 125 (0,0), 126 (0,1), 127 (1,0), 128 (1,1))
    for k, part in enumerate(((0, 0), (0, 1), (1, 0), (1, 1))):
        b(2353 + k, "lumber_mill", 0, part=part)
        b(2357 + k, "lumber_mill", 2, part=part)
        b(2361 + k, "lumber_mill", 3, part=part)

    # ---- fruit and rubber plantations (gfx 116, 117): the irrigated ground, orchard, kok-saghyz rows
    g(2341, "plantation_ground")
    b(2342, "orchard")
    add(2343, "climate_trees", args=dict(species="kok_saghyz", stage=3, seed=9))      # leaf-card rows

    # ---- tropic grf: cotton kolkhoz (gfx 33-38)
    T = TROPIC
    g(T + 2106, "tropic_farm_ground", v="office", seed=1)
    g(T + 2107, "tropic_farm_ground", v="office", seed=2)
    b(T + 2108, "cotton_office", part=(0, 0), cc=True)
    b(T + 2109, "cotton_office", part=(0, 1), cc=True)
    g(T + 2110, "tropic_farm_ground", v="cattle", seed=3)
    b(T + 2111, "cotton_barn", cc=True)
    for gid, bid, kk, sd in ((2112, 2113, "cotton_machines", 4), (2114, 2115, "cotton_khirman", 5), (2116, 2117, "cotton_water", 6)):
        g(T + gid, "tropic_farm_ground", v="yard", seed=sd)
        b(T + bid, kk)

    # ---- tropic grf: oil wells (gfx 29-32)
    g(T + 2173, "tropic_well_pad")
    for k in range(6):
        b(T + 2174 + k, "tropic_pumpjack", phase=k)
