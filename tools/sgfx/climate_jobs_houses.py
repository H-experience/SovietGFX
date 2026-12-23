"""climate jobs: sub-arctic and sub-tropical town houses (imported by jobs_climates.py).

Models: models/climate_town.py (north), models/climate_south.py (south). House table, sprite ids and
bounding boxes: OpenTTD 16 src/table/town_land.h (houses 0x05, 0x25-0x26, 0x2C-0x5A). Every sub-arctic
house exists twice: below the snow line and above it (snow=True: snow on roofs, a snowy yard).
"""


def add_jobs(add):
    def one(sid, kind, stage=3, model="climate_town", **kw):
        add(sid, model, args=dict(kind=kind, stage=stage, **kw))

    def stages(ids, kind, **kw):
        for st, sid in zip((1, 2, 3), ids):
            one(sid, kind, st, **kw)

    def ground(sid, **kw):
        add(sid, "climate_town", args=dict(kind="north_ground", **kw), alpha=200)

    def paved(sid):     # paved forecourt: the plain concrete ground, exactly as 1420 (no aliased joints)
        add(sid, "terrain_ground", args=dict(mat="concrete", slope=0), alpha=128)

    # ---- sub-arctic ---------------------------------------------------------------------------
    F = (3.5, 2.5, 12.0, 13.5)
    # house 0x25/0x26 (houses before 1960): wooden two-storey houses, no construction stages
    for (g, b, gs, bs, v, seed) in ((1566, 1567, 4570, 4571, "log", 1), (1568, 1569, 4572, 4573, "plank", 2)):
        ground(g, style="yard", foot=F, wood=True, fence=True, pipes=False, seed=seed)
        ground(gs, snow=True, style="yard", foot=F, wood=True, fence=True, pipes=False, seed=seed)
        one(b, "wooden_barrack", v=v)
        one(bs, "wooden_barrack", v=v, snow=True)
    # 0x2C/0x2D flats: 5-storey panel block on piles; 0x2E/0x2F: brick house for two families
    ground(4418, style="yard", foot=(2.5, 1.5, 13.5, 14.5), seed=3)
    ground(4419, snow=True, style="yard", foot=(2.5, 1.5, 13.5, 14.5), seed=3)
    stages((4420, 4421, 4422), "north_flats")
    one(4423, "north_flats", snow=True)
    stages((4424, 4425, 4426), "brick_duplex")
    one(4427, "brick_duplex", snow=True)
    # 0x30/0x31 houses until 1963: Finnish prefab house
    ground(4428, style="yard", foot=(4.0, 4.0, 11.5, 14.0), fence=True, pipes=False, seed=4)
    ground(4429, snow=True, style="yard", foot=(4.0, 4.0, 11.5, 14.0), fence=True, pipes=False, seed=4)
    stages((4430, 4431, 4432), "finnish_house")
    one(4433, "finnish_house", snow=True)
    # 0x32/0x33 tall office 1966 (0x32 also sub-tropical): office block behind fins
    paved(4434)
    stages((4435, 4436, 4437), "admin9")
    one(4574, "admin9", snow=True)
    # 0x34/0x35 tall office 1970: 9-storey striped point block on piles
    ground(4438, style="yard", foot=(3.0, 3.0, 13.0, 13.0), seed=6)
    stages((4439, 4440, 4441), "polar_tower")
    one(4575, "polar_tower", snow=True)
    # 0x36/0x37 tall office 1974 (0x36 also sub-tropical): 12-storey residential tower on a shop podium (no hotel sign)
    ground(4442, style="yard", foot=(1.5, 1.5, 14.0, 14.5), pipes=False, seed=7)
    stages((4443, 4444, 4445), "hotel_tower")
    one(4576, "hotel_tower", snow=True)
    # 0x38/0x39 houses: log izba (v0/1) and plastered barrack (v2/3)
    ground(4446, style="yard", foot=(4.5, 4.0, 11.5, 12.0), fence=True, wood=True, pipes=False, seed=8)
    ground(4447, snow=True, style="yard", foot=(4.5, 4.0, 11.5, 12.0), fence=True, wood=True, pipes=False, seed=8)
    stages((4448, 4449, 4450), "izba_north", v="log")
    one(4451, "izba_north", v="log", snow=True)
    ground(4452, style="yard", foot=(3.5, 3.0, 12.0, 13.0), wood=True, seed=9)
    ground(4453, snow=True, style="yard", foot=(3.5, 3.0, 12.0, 13.0), wood=True, seed=9)
    stages((4454, 4455, 4456), "izba_north", v="barak")
    one(4457, "izba_north", v="barak", snow=True)
    # 0x3A/0x3B shops and offices: Univermag; 4459 = stage 0 site, 4460 = stages 1-2
    paved(4458)
    ground(4459, style="site", foot=(2.0, 2.0, 13.5, 14.0), pipes=False, seed=10)
    one(4460, "trading_house", 2)
    one(4461, "trading_house")
    one(4578, "trading_house", snow=True)
    # 0x3C/0x3D church slot: Palace of Culture
    paved(4462)
    ground(4463, style="site", foot=(2.0, 1.5, 12.0, 14.5), pipes=False, seed=11)
    one(4464, "dk", 2)
    one(4465, "dk")
    one(4579, "dk", snow=True)
    # 0x3E/0x3F houses: slag-block two-storey house
    ground(4466, style="yard", foot=(3.0, 2.0, 12.5, 14.0), seed=12)
    ground(4580, snow=True, style="yard", foot=(3.0, 2.0, 12.5, 14.0), seed=12)
    stages((4467, 4468, 4469), "shlak_house")
    one(4581, "shlak_house", snow=True)
    # 0x40/0x41 shops and offices before 1960: Stalinist block (one sprite for every stage)
    def grounded(sid, inner, snow=False, **kw):     # finished on bare land 3924: bring a paved plot
        add(sid, "climate_town", args=dict(kind="grounded", inner=inner, snow=snow, **kw), alpha=200)

    grounded(4470, "stalin_north")
    grounded(4582, "stalin_north", snow=True)
    # 0x42-0x45 hotel 1972, 1 x 2 tiles: 4471/4472 = stage 0 sites, 4473/4474 = stages 1-2
    for part, g, s, b, bs in (((0, 0), 4471, 4473, 4475, 4583), ((0, 1), 4472, 4474, 4476, 4584)):
        ground(g, style="site", pipes=False, seed=13 + part[1])
        one(s, "hotel_north", 2, part=part)
        grounded(b, "hotel_north", part=part, stage=3)
        grounded(bs, "hotel_north", part=part, stage=3, snow=True)
    # 0x46/0x47 shops and offices 1963 (0x46 also sub-tropical): Dom Byta; ground = 1420 concrete
    stages((4477, 4478, 4479), "modern_store")
    one(4577, "modern_store", snow=True)
    # 0x48/0x49 tall office 1978: 4480 + 4481 = stage 0 (site, piles), 4483 ground, 4482 = stages 1-2
    ground(4480, style="site", pipes=False, seed=15)
    one(4481, "north_pit", 0, seed=1)
    ground(4483, style="yard", foot=(3.5, 3.0, 13.0, 12.5), seed=16)
    one(4482, "color_tower", 2)
    one(4484, "color_tower")
    one(4585, "color_tower", snow=True)
    # 0x4A-0x4D tall office 1967, 2 x 1 tiles: the long slab; 4487/4488 = stage 0, 4489/4490 = stages 1-2
    for part, g, p0, s, b, bs in (((0, 0), 4485, 4487, 4489, 4491, 4586), ((1, 0), 4486, 4488, 4490, 4492, 4587)):
        ground(g, style="yard", seed=17 + part[0])
        one(p0, "north_pit", 0, seed=part[0])
        one(s, "long_slab", 2, part=part)
        one(b, "long_slab", part=part)
        one(bs, "long_slab", part=part, snow=True)
    # 0x05 large office 1975 above the snow line: master's Khrushchyovka (1440-1442) with snow
    one(4569, "khrushchyovka", snow=True)

    # ---- sub-tropical -------------------------------------------------------------------------
    # The sprites carry their own plot (alpha=200). Stages: site (stage 0 in the house table), shell
    # (stages 1-2), finished. 0x32, 0x36 and 0x46 are shared with the sub-arctic (above).
    def south(ids, kind, **kw):
        for st, sid in zip((1, 2, 3) if len(ids) == 3 else (3,), ids):
            add(sid, "climate_south", args=dict(kind=kind, stage=st, **kw), alpha=200)

    south((4588, 4589, 4590), "mahalla_house")      # 0x4E houses: courtyard house of the old town
    south((4591, 4592, 4593), "south_villa")        # 0x4F houses: two storeys with a gallery
    south((4594, 4595, 4596), "south_cottage")      # 0x50 houses: cottage with a veranda
    for v, sid in enumerate((4597, 4598, 4599, 4600)):  # 0x51 houses: one sprite per colour variant
        south((sid,), "kishlak", v=v)
    south((4601, 4602, 4603), "tashkent9")          # 0x52 flats: 9 storeys with ganch screens
    south((4604,), "south_hall")                    # 0x53 church slot: mausoleum (museum)
    south((4605, 4606, 4607), "south_house2")       # 0x54 houses: 1950s brick house with arcades
    south((4608, 4609, 4610), "ganch5")             # 0x55 flats 1973
    south((4611, 4612, 4613), "brise4")             # 0x56 flats 1962
    south((4614, 4616, 4618), "hotel_uzb", part=(0, 0))   # 0x57/0x58 tall office 1984, 2 x 1 tiles
    south((4615, 4617, 4619), "hotel_uzb", part=(1, 0))
    south((4620, 4621, 4622), "flats4")             # 0x59 flats
    south((4623, 4624, 4625), "ministry_uzb")       # 0x5A tall office 1993

    # The tropic grf brings back OpenGFX's statue and fountain (base 1454/1455, tropic grf 310/311):
    # give it master's monuments again (models/monuments.py, as in jobs.py).
    from climate_pnml import TROPIC
    add(TROPIC + 1454, "monuments", args=dict(kind="honour_board", stage=3), test=True)
    add(TROPIC + 1455, "monuments", args=dict(kind="fountain", stage=3), test=True)

    # Grounds of two temperate houses that the sub-tropics (0x1E) and the sub-arctic (0x24) build too
    # and that were still OpenGFX's plain concrete: the plain concrete ground, as 1420.
    for sid in (1540, 1542, 1544, 1562, 1564):
        paved(sid)
