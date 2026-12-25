"""Every sprite we replace: base sprite id -> model, arguments, view.

Buildings: one job per sprite. Vehicles: 8 jobs, one per direction (dir 0..7 = N..NW).
Sprite ids and house layouts: sprites/base/base-1440-houses.pnml and OpenTTD's table/town_land.h.
"""
JOBS = []

# Render canvas at 1x (W, H); render.py puts the world origin on pixel edge (W/2, H/2) and palettize.py
# measures offsets from (W/2 - 1, H/2), whatever the size. Town buildings get a taller canvas so that
# towers and spires are never cut at the top; everything else (and every post-processing script that
# composites renders, e.g. infra_post.py) keeps the standard 160 x 320.
CANVAS = (160, 320)
TALL = (160, 480)
TALL_MODELS = {"bld", "lots", "town", "monuments", "climate_town", "climate_south"}


def canvas(job):
    """The 1x render canvas (W, H) of a job: its own canvas=, else TALL for town models, else CANVAS."""
    if job.get("canvas"):
        return tuple(job["canvas"])
    return TALL if job["model"] in TALL_MODELS else CANVAS


def add(sid, model, test=False, **kw):
    JOBS.append(dict(id=sid, model=model, test=test, **kw))


def house(ids, kind, flags="", model="bld", **kw):
    """ids: building sprites for construction stages 1, 2, 3 (or one id: finished only)."""
    for stage, sid in zip((1, 2, 3) if len(ids) == 3 else (3,), ids):
        add(sid, model, args=dict(kind=kind, stage=stage, **kw), flags=flags)


add(99001, "test", test=True)

for _st, _id in ((1, 1440), (2, 1441)):
    add(_id, "bld", args=dict(kind="khrushchyovka", stage=_st), flags="")
add(1442, "cityblock", args=dict(kind="turquoise"), flags="")
add(1443, "empty")                                    # the old office's lift: nothing to show now
# the mix (OpenTTD's house table can't change): the frequent 1963/1973 slots get the 9-storey panel block
# and a brick Khrushchyovka with a Gastronom, so towns read as five- and nine-storey towns, not as towers
house((1531, 1533, 1535), "panel9")                  # tall office block 1963, variant A
for _st, _id in ((1, 1541), (2, 1543)):                # shops and offices 1973
    add(_id, "bld", args=dict(kind="brick_khrushchyovka", stage=_st), flags="")
add(1545, "cityblock", args=dict(kind="brick"), flags="")
house((1547, 1549, 1551), "tile_tower")
house((1470, 1471, 1472), "modern_office")
house((1434, 1435, 1436), "house_of_soviets")  # the church slot: once per town, also in villages
house((1500,), "stalin_house")
house((1553,), "palace", flags="ANIM")
for sid, v in zip((1488, 1490, 1492, 1494, 1496), "abcde"):
    house((sid,), "izba", v=v, porch=v in "ace", fence=v in "abd", green=True)
house((1502, 1504, 1506), "village", k="long")
house((1508, 1510, 1512), "village", k="twostorey")
house((1514, 1516, 1518), "village", k="veranda")
house((1571, 1573, 1575), "village", k="redbrick")

# the grounds of houses (yards, gardens, building sites): lots_spec.py

# monuments and parks
house((1454,), "honour_board", model="monuments")
house((1455,), "fountain", model="monuments")
house((1456,), "emblem_stele", model="monuments")
house((1457,), "war_memorial", model="monuments")
add(2632, "monuments", args=dict(kind="company_statue"), cc=True, cc_clean=True)

import jobs_town
jobs_town.add_town(lambda ids, kind, flags="", **kw: house(ids, kind, flags, model="town", **kw), add)

import jobs_vehicles
jobs_vehicles.add_vehicles(add)

# the rest of the game, one module per area (each worked on in its own branch)
import jobs_terrain, jobs_infra, jobs_industry, jobs_rail, jobs_water, jobs_extra, jobs_climates, jobs_trams, jobs_mono, jobs_small
for _m in (jobs_terrain, jobs_infra, jobs_industry, jobs_rail, jobs_water, jobs_extra, jobs_climates, jobs_trams, jobs_mono, jobs_small):
    _m.add_jobs(add)

# plots that show the landscape's ground: marks the jobs above, adds the ground sprites and the climate copies
import lots_spec
lots_spec.apply(JOBS)
