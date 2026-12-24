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
TALL_MODELS = {"bld", "town", "monuments", "climate_town", "climate_south"}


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

house((1440, 1441, 1442), "khrushchyovka")
add(1443, "empty")                                    # the old office's lift: nothing to show now
# the mix (OpenTTD's house table can't change): the frequent 1963/1973 slots get the 9-storey panel block
# and a brick Khrushchyovka with a Gastronom, so towns read as five- and nine-storey towns, not as towers
house((1531, 1533, 1535), "panel9")                  # tall office block 1963, variant A
house((1541, 1543, 1545), "brick_khrushchyovka")     # shops and offices 1973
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

# village grounds: our own yards instead of OpenGFX's footprint shadows (models/town.py ground())
def ground(sid, style, foot):
    add(sid, "town", args=dict(kind="ground", style=style, foot=foot), alpha=200)


IZBA_FOOT = (4.0, 4.0, 11.5, 12.0)
for sid in (1487, 1489, 1491, 1493, 1495):
    ground(sid, "yard", IZBA_FOOT)
for sids, foot in (((1501, 1503, 1505), (5.0, 2.0, 12.0, 14.0)),        # long house
                   ((1507, 1509, 1511), (3.5, 3.0, 12.5, 13.0)),        # two-storey izba
                   ((1513, 1515, 1517), (4.0, 3.0, 11.0, 14.0)),        # izba with veranda
                   ((1570, 1572, 1574), (4.0, 4.0, 12.0, 12.5))):       # red-brick house
    ground(sids[0], "dirt", foot)
    ground(sids[1], "dirt", foot)
    ground(sids[2], "yard", foot)
ground(1497, "dirt", (3.0, 3.0, 13.0, 13.0))                            # Stalin-era house
ground(1498, "dirt", (3.0, 3.0, 13.0, 13.0))
ground(1499, "garden", (3.0, 3.0, 13.0, 13.0))

# monuments and parks
house((1454,), "honour_board", model="monuments")
house((1455,), "fountain", model="monuments")
house((1456,), "emblem_stele", model="monuments")
house((1457,), "war_memorial", model="monuments")
add(2632, "monuments", args=dict(kind="company_statue"), cc=True)

import jobs_town
jobs_town.add_town(lambda ids, kind, flags="", **kw: house(ids, kind, flags, model="town", **kw), add)

import jobs_vehicles
jobs_vehicles.add_vehicles(add)

# the rest of the game, one module per area (each worked on in its own branch)
import jobs_terrain, jobs_infra, jobs_industry, jobs_rail, jobs_water, jobs_extra, jobs_climates, jobs_trams, jobs_mono, jobs_small
for _m in (jobs_terrain, jobs_infra, jobs_industry, jobs_rail, jobs_water, jobs_extra, jobs_climates, jobs_trams, jobs_mono, jobs_small):
    _m.add_jobs(add)
