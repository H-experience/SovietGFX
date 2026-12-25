"""Town building jobs that are not in jobs.py: the rest of the temperate houses.

Import from jobs.py and call add_town(house, add). house(ids, kind, **kw) renders
models/town.py's build(kind, stage, **kw) once per construction stage. Ground sprites
(add(..., kind ground)) are palettized with alpha=200 so they cover OpenGFX's 64 x 31 diamond.
Sprite ids, offsets and bounding boxes: OpenTTD 16 src/table/town_land.h.
"""


def add_town(house, add):
    def ground(sid, **kw):
        if kw.get("style") == "paved":
            # paved lots are exactly the shared concrete ground 1420 (SPR_CONCRETE_GROUND): the old
            # slab plate with 6 cm joints aliased into a checker and its alpha=200 cut stair-stepped
            # against the road (owner bug fzdzpk/fhaxo8)
            add(sid, "terrain_ground", args=dict(mat="concrete", slope=0), alpha=128)
            return
        add(sid, "town", args=dict(kind="ground", **kw), alpha=200)

    def one(sid, kind, stage=3, **kw):
        add(sid, "town", args=dict(kind=kind, stage=stage, **kw))

    # flats 1935 (house 27): var 0 brick Stalinka, var 2 plaster Stalinka with a Gastronom
    F = (2.0, 2.0, 13.2, 13.2)
    one(1521, "stalinka", stage=2, v="brick")
    one(1523, "stalinka", v="brick")
    one(1525, "stalinka", stage=1, v="shop")
    one(1527, "stalinka", stage=2, v="shop")
    one(1529, "stalinka", v="shop")
    # town houses (house 6, var 0): two-storey house with a Produkty shop
    house((1444, 1445, 1446), "townhouse")
    # small block of flats 1968 (house 2, 12 x 12 box), also in small towns: low corner house of yellow plaster
    for stage, sid in enumerate((1430, 1431, 1432), 1):
        add(sid, "cityblock", args=dict(kind="plaster", stage=stage), flags="")

    # office block 1957 (house 1, box 14 x 16): polyclinic
    house((1426, 1427, 1428), "polyclinic")
    # tall office block 1963 (house 0, box 14 x 14): administration block, var 1 research institute
    house((1421, 1422, 1423), "ministry", v="admin")
    one(1425, "ministry", v="nii")
    # office block 1951 (house 13): Stalinist corner house with a spire
    house((1458, 1459, 1460), "stalin_corner")
    # shops and offices 1930-1960 (houses 14-16, offset boxes)
    house((1461, 1462, 1463), "constructivist", v="grey", dx=1, dy=3)
    house((1464, 1465, 1466), "merchant", dx=3, dy=1)
    house((1467, 1468, 1469), "stalin_arch", dx=2, dy=0)
    # shops and offices up to 1955 (house 29): finished only, the ground is the paved lot
    ground(1536, style="paved")
    one(1537, "gastronom_corner")
    one(1539, "constructivist", v="pink")
    # hotel 1959 (houses 7 + 8, 1 x 2 tiles)
    for part, ids in (((0, 0), (1448, 1449, 1450)), ((0, 1), (1451, 1452, 1453))):
        house(ids, "hotel", part=part)
    # warehouse 1983 (house 18) -> Dom Byta, office block 1985 (house 19) -> administration
    house((1473, 1474, 1475), "dom_byta", dx=1, dy=2)
    house((1476, 1477, 1478), "admin85", dx=1, dy=0)
    # offices 2000 (house 36): stage 1-2 sprite and finished sprite
    one(1563, "tower", stage=2)
    one(1565, "tower")
    # cinema (house 39)
    one(4405, "cinema")
    ground(4404, style="paved")

    # stadiums (houses 20-23 and 32-35, 2 x 2): ground = pitch and track, building = stands
    PARTS = ((0, 0), (0, 1), (1, 0), (1, 1))
    for v, grounds, stands in ((1, (1479, 1480, 1481, 1482), (1483, 1484, 1485, 1486)),
                               (2, (1554, 1555, 1556, 1557), (1558, 1559, 1560, 1561))):
        for part, g, s in zip(PARTS, grounds, stands):
            add(g, "town", args=dict(kind="stadium_ground", v=v, part=part), alpha=200)
            one(s, "stadium", v=v, part=part)
    # shopping mall 1983 (houses 40-43, 2 x 2) -> Univermag. 4407 (empty) stays.
    for part, g in zip(PARTS, (4406, 4408, 4409, 4410)):
        add(g, "town", args=dict(kind="mall_ground", stage=1, part=part), alpha=200)
    for part, g in zip(PARTS, (4411, 4413, 4415, 4417)):
        add(g, "town", args=dict(kind="mall_ground", stage=3, part=part), alpha=200)
    for part, b in zip(PARTS[:3], (4412, 4414, 4416)):
        one(b, "univermag", part=part)
