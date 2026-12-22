"""climates jobs: sub-arctic and sub-tropical houses, industries and terrain (see jobs.py for add()).

Sprites that the climate grfs replace (sgfxc_arctic / sgfxh_tropical) get job ids
climate_pnml.ARCTIC / TROPIC + base id and test=True (see tools/sgfx/climate_pnml.py).
Render + palettize + pnml: tools/sgfx/climate_render.sh ID|MODEL ...
"""
import climate_jobs_houses, climate_jobs_industry, climate_jobs_terrain


def add_jobs(add):
    for m in (climate_jobs_houses, climate_jobs_industry, climate_jobs_terrain):
        m.add_jobs(add)
