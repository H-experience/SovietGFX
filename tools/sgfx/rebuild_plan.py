#!/usr/bin/env python3
"""rebuild_plan.py STEP [--only AREA ...] [--ids ID ...] - print the sprite ids rebuild_all.sh needs for one step.

Every job is made one way (see docs/guide/build.md):
  mono       model infra_mono: mono_build.sh (render, composite, junction overlays from layers)
  painted    model terrain_ground / water_painted / climate_ground / extra_found: 2D generators, no Blender
  composite  jobs with a "ground" or "mask" key: Blender render, then infra_post.py lays the ground under it
  blender    everything else: Blender render, then palettize.py
and some get a post step:
  remap      trees and fences (terrain_gen.py --remap): 8bpp colours without the teal ramp
  remap8     climate houses (climate_remap8.py): stronger 8bpp colours
  water      jobs with a "water" key (aqueducts): trams_water.py gives them animated water
  (lots.py)  jobs with a "lot" key (lots_spec.py): the landscape's ground goes under the render; palettize.py calls it
  defringe   vehicles (DEFRINGE models): veh_defringe.py takes the lavender fringe off company colour
  icons      sprites that toolbar icons, cursors and build menus are made from (icons.py)
STEP is one of: painted-terrain painted-water painted-climate painted-found composite mono blender remap remap8 water
defringe icons all areas. ID may be a sprite id, a range A-B or a model name. An unknown id or area is an error.
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jobs

AREAS = {
    "town": {"bld", "cityblock", "town", "lots", "monuments", "empty"},
    "vehicles": {"veh", "rail", "ships", "planes", "climate_vehicles", "disaster"},
    "terrain": {"terrain_ground", "terrain_trees", "terrain_fences"},
    "water": {"water_painted"},
    "infra": {"infra", "infra_rail", "infra_bld", "depots", "infra_station", "infra_tunnel", "infra_bridge",
              "infra_mono", "extra_waypoint", "extra_rail", "extra_road", "extra_found", "trams", "trams_locks", "trams_aqueduct"},
    "industry": {"industry", "effects"},
    "climates": {"climate_ground", "climate_infra", "climate_trees", "climate_industry", "climate_town",
                 "climate_south"},
}
# vehicle models whose company colour gets veh_defringe.py (the climate vehicles of models/climate_vehicles.py
# use base ids inside the same 2733-3904 range; effects are left alone)
DEFRINGE = {"veh", "rail", "ships", "planes", "climate_vehicles"}
PAINTED = {"terrain_ground": "painted-terrain", "water_painted": "painted-water",
           "climate_ground": "painted-climate", "extra_found": "painted-found"}


def area_of(model):
    return next((a for a, ms in AREAS.items() if model in ms), "other")


def main():
    args = sys.argv[1:]
    step, only, ids, cur = args[0], set(), set(), None
    for a in args[1:]:
        if a in ("--only", "--ids"):
            cur = a
        elif cur == "--only":
            only.add(a)
        elif cur == "--ids":
            ids.add(a)
    if step == "areas":
        print(" ".join(sorted(AREAS)))
        return
    models = {j["model"] for j in jobs.JOBS}
    every = {str(j["id"]) for j in jobs.JOBS}
    if only - set(AREAS):
        sys.exit("unknown area %s; there are: %s" % (" ".join(only - set(AREAS)), " ".join(sorted(AREAS))))
    want = set()
    for a in ids:
        m = re.fullmatch(r"(\d+)-(\d+)", a)
        hit = ({i for i in every if int(m[1]) <= int(i) <= int(m[2])} if m else {a} & every
               or {str(j["id"]) for j in jobs.JOBS if j["model"] == a})
        if not hit:
            sys.exit("no job for %s (ids are in docs/guide/sprite-map.md, models in tools/sgfx/models)" % a)
        want |= hit
    ids = want
    if ids:                                   # another climate's copy of a lot comes from its source's render
        import lots_spec
        ids |= {str(l.src) for i, l in lots_spec.LOTS.items() if str(i) in ids and l.src}
    out = []
    for j in jobs.JOBS:
        m = j["model"]
        if m == "test" or "lot_copy" in j or (only and area_of(m) not in only) or (ids and str(j["id"]) not in ids):
            continue
        if step.startswith("painted-"):
            ok = PAINTED.get(m) == step
        elif step == "all":
            ok = True
        elif step == "mono":
            ok = m == "infra_mono"
        elif step == "icons":
            ok = area_of(m) in ("infra", "industry") or m == "climate_infra"
        elif step == "composite":
            ok = m not in PAINTED and m != "infra_mono" and ("ground" in j or "mask" in j)
        elif step == "blender":
            ok = m not in PAINTED and m != "infra_mono" and "ground" not in j and "mask" not in j
        elif step == "remap":
            ok = m in ("terrain_trees", "terrain_fences", "climate_trees") or j["id"] == 4626
        elif step == "remap8":
            ok = m in ("climate_town", "climate_south") and "lot" not in j
        elif step == "water":
            ok = "water" in j
        elif step == "defringe":
            ok = m in DEFRINGE
        else:
            sys.exit("unknown step " + step)
        if ok:
            # river and canal edges and extra shores are made in one go, by the name of their set (water_gen.py)
            out.append(j["args"]["kind"] if step == "painted-water" and j["id"] >= 90000 else str(j["id"]))
    print(" ".join(dict.fromkeys(out)))


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
