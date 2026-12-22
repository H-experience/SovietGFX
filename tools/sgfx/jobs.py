"""Every sprite we replace: base sprite id -> model, arguments, view.

Buildings: one job per sprite. Vehicles: 8 jobs, one per direction (dir 0..7 = N..NW).
Sprite ids and house layouts: sprites/base/base-1440-houses.pnml and OpenTTD's table/town_land.h.
"""
JOBS = []


def add(sid, model, test=False, **kw):
    JOBS.append(dict(id=sid, model=model, test=test, **kw))


def house(ids, kind, flags="", model="bld", **kw):
    """ids: building sprites for construction stages 1, 2, 3 (or one id: finished only)."""
    for stage, sid in zip((1, 2, 3) if len(ids) == 3 else (3,), ids):
        add(sid, model, args=dict(kind=kind, stage=stage, **kw), flags=flags)


add(99001, "test", test=True)

house((1440, 1441, 1442), "khrushchyovka")
add(1443, "empty")                                    # the old office's lift: nothing to show now
house((1531, 1533, 1535), "panel12")
house((1541, 1543, 1545), "panel9")
house((1547, 1549, 1551), "tile_tower")
house((1470, 1471, 1472), "modern_office")
house((1434, 1435, 1436), "stalin_spire")      # the church slot: once per town
house((1500,), "stalin_house")
house((1553,), "palace", flags="ANIM")
for sid, v in zip((1488, 1490, 1492, 1494, 1496), "abcde"):
    house((sid,), "izba", v=v, porch=v in "ace", fence=v in "abd")
house((1502, 1504, 1506), "village", k="long")
house((1508, 1510, 1512), "village", k="twostorey")
house((1514, 1516, 1518), "village", k="veranda")
house((1571, 1573, 1575), "village", k="redbrick")

# monuments and parks
house((1454,), "lenin_statue", model="monuments")
house((1455,), "fountain", model="monuments")
house((1456,), "park_bust", model="monuments")
house((1457,), "war_memorial", model="monuments")
add(2632, "monuments", args=dict(kind="company_statue"), cc=True)

import jobs_town
jobs_town.add_town(lambda ids, kind, flags="", **kw: house(ids, kind, flags, model="town", **kw), add)

import jobs_vehicles
jobs_vehicles.add_vehicles(add)
