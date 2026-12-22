"""water jobs: coasts, shores, canals, rivers, locks, sea and river edges (see jobs.py for add()).

Everything here is painted by tools/sgfx/water_gen.py (model "water_painted" builds nothing):
    .venv/bin/python tools/sgfx/water_gen.py [ID | shore | extra ...]
It writes the 8bpp sprite with animated water indices and 32bpp sprites with water masks itself;
do not run render.py or palettize.py on these ids. Sprites that live in the extra grf (the 10 extra
coast slopes, canal / river edges) have no base id: water_gen.py lists them in
sprites/soviet/water/water_extra.pnml, included at the end of sgfxe_extra.pnml.
"""

# SPR_ORIGINALSHORE 4062..4069: shore on slopes E, W, S, N, SE, NE, SW, NW (terrain_gen slope numbers)
SEA = 4061                  # SPR_FLAT_WATER_TILE: the sea (also under docks, buoys, rocks)
SHORE = {4062: 4, 4063: 1, 4064: 2, 4065: 8, 4066: 6, 4067: 12, 4068: 3, 4069: 9}


# Extra-grf sprites under the shared convention (job id >= 90000, extra=(pnml file, n-th real sprite)):
# our block is 90000-90999. (set, file, first id, first n, count); same picture may serve two slots.
EXTRA_IDS = [
    ("shore", "extra-shores.pnml", 90000, 0, 10),          # temperate COAST_TILES_BASEGFX
    ("river", "extra-plus-rivers.pnml", 90100, 80, 60),    # set_rivermouth_temperate (river at sea level)
    ("river", "extra-plus-rivers.pnml", 90200, 140, 60),   # set_riverbank_temperate
    ("canal", "extra-plus-canals.pnml", 90300, 0, 12),     # set_canal_sides_temperate (WF_DIKES)
    ("canal", "extra-canals.pnml", 90400, 52, 12),         # temperate dikes in replacenew(CANALS)
]


def extra_jobs():
    """[(id, set, index in set, (file, n))] for jobs_water.py."""
    out = []
    for st, f, first, n0, cnt in EXTRA_IDS:
        for i in range(cnt):
            out.append((first + i, st, i, (f, n0 + i)))
    return out


def add_jobs(add):
    add(SEA, "water_painted", args=dict(kind="sea"), flags="ANIM")
    for sid, k in SHORE.items():
        add(sid, "water_painted", args=dict(kind="shore", slope=k), flags="ANIM")
    # extra-grf sprites (shore slopes, river banks, canal dikes): ids 90000-90999, see EXTRA_IDS
    for sid, st, i, extra in extra_jobs():
        add(sid, "water_painted", args=dict(kind=st, index=i), flags="ANIM", extra=extra)
