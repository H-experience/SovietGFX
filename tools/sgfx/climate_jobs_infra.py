"""climate jobs: roads, rail track, level crossings and tunnel portals (imported by jobs_climates.py).

Every temperate infra job (jobs_infra.py) whose sprite a climate grf replaces gets a climate copy
(model "climate_infra": the same model and arguments, the climate's grass colours and a cover):

  sub-arctic grf  ARCTIC + id   on the arctic grass ("tundra"), ground ARCTIC + 3981 + slope
  sub-tropic grf  TROPIC + id   on the tropical grass ("steppe"), ground TROPIC + 3981 + slope

and the snow / desert sprites (id + offset: rail +26, road +19, crossing +8, tunnel +32):

  base grf        id            on snow (only drawn in the sub-arctic), ground 4550 + slope
  sub-tropic grf  TROPIC + id   on desert, ground TROPIC + 4550 + slope

Build: tools/sgfx/climate_infra_build.sh ID|MODEL ... (render, ground, palettize, climate pnml).
"""
from climate_pnml import ARCTIC, TROPIC

GRASS, SNOW = 3981, 4550

# base id ranges and the offset of their snow / desert copies
SETS = ((range(1011, 1037), 26),        # rail track and junction grounds (1037-1062 on snow)
        (range(1332, 1351), 19),        # country roads (1351-1369 on snow)
        (range(1370, 1374), 8),         # country level crossings (1378-1381 on snow)
        (range(1374, 1378), None),      # town level crossings (no snow copy)
        (range(2365, 2373), 32),        # rail tunnel portals (2397-2404)
        (range(2389, 2397), 32))        # road tunnel portals (2421-2428)


def base_jobs():
    import jobs_infra
    out = {}
    jobs_infra.add_jobs(lambda sid, model, test=False, **kw: out.__setitem__(sid, dict(model=model, **kw)))
    return out


def _copy(add, sid, job, cover, ground_base, test):
    kw = {k: v for k, v in job.items() if k not in ("model", "args", "ground", "mask")}
    for key in ("ground", "mask"):
        if key in job:
            kw[key] = ground_base + (job[key] - GRASS)
    add(sid, "climate_infra", test=test, args=dict(model=job["model"], cover=cover, **job["args"]), **kw)


def add_jobs(add):
    base = base_jobs()
    for ids, off in SETS:
        for b in ids:
            job = base[b]
            _copy(add, ARCTIC + b, job, "tundra", ARCTIC + GRASS, True)
            _copy(add, TROPIC + b, job, "steppe", TROPIC + GRASS, True)
            if off is not None:
                _copy(add, b + off, job, "snow", SNOW, False)
                _copy(add, TROPIC + b + off, job, "desert", TROPIC + SNOW, True)
