#!/usr/bin/env python3
"""reground.py ID|A-B|MATERIAL ... [--dry-run] - repaint a ground and everything that holds a copy of it.

The one command after changing a ground in terrain_gen.py or climate_terrain.py. Takes sprite ids (their whole material is
repainted) or materials: grass, bare0-2, concrete, a_grass, t_grass, snow0-3, desert0-3 ... An unknown name lists them all. In this order:
  1. the ground tiles, with those made from the same grass (rough land, rocks)
  2. shores, river banks and canal dikes of that landscape (water_gen.py, climate_water.py)
  3. roads, track, crossings and monorail lying on it, and all tunnel portals of that landscape with their hoods (Blender)
  4. airport half-grass, house plots, yards and lawns, icons, sprite lists
  5. stale_ground.py against HEAD: nothing may still show the old ground
--dry-run only prints the plan. Then build and look at the seams in the game (yard.sh, saveshot.sh).
"""
import sgfx_env; sgfx_env.help(__doc__)
import os, re, subprocess, sys
import jobs

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
KIN = ("rough0", "rough1", "rough2", "rough3", "rough4", "rocks", "rocksb")     # painted from the same grass


def landscape(mat):
    """The sprites' landscape: temperate, arctic, snow, tropic or desert."""
    return ("snow" if mat.startswith("snow") else "desert" if mat.startswith("desert") else
            "arctic" if mat.startswith("a_") else "tropic" if mat.startswith("t_") else "temperate")


def plan(names):
    grounds = {j["id"]: j for j in jobs.JOBS if j["model"] in ("terrain_ground", "climate_ground")}
    mat = {i: j["args"]["mat"] for i, j in grounds.items()}
    mats = set()
    for a in names:
        m = re.fullmatch(r"(\d+)(?:-(\d+))?", a)
        hit = {mat[i] for i in mat if int(m[1]) <= i <= int(m[2] or m[1])} if m else {a} & set(mat.values())
        if not hit:
            sys.exit("no ground %s; there are: %s" % (a, " ".join(sorted(set(mat.values())))))
        mats |= hit
    for g in ("", "a_", "t_"):
        if g + "grass" in mats:
            mats |= {g + k for k in KIN} & set(mat.values())
    lands = {landscape(m) for m in mats if not m.startswith("field")}
    ids = {i for i in mat if mat[i] in mats}
    portal = lambda j: "infra_tunnel" in (j["model"], j.get("args", {}).get("model"))
    on = set()
    for j in jobs.JOBS:
        g = j.get("ground")
        if g is None:
            continue
        if portal(j):                                   # the hillside shows several ground tiles; the hood is the next id
            if landscape(mat[g]) in lands:
                on |= {j["id"], j["id"] + 1}
        elif g in ids:
            on.add(j["id"])
    return sorted(mats), lands, ids, sorted(on), grounds


def main():
    names = [a for a in sys.argv[1:] if a != "--dry-run"]
    if not names:
        sys.exit(__doc__)
    mats, lands, ids, on, grounds = plan(names)
    py, t = [sys.executable, "-W", "ignore"], "tools/sgfx/"
    base = [m for m in mats if any(j["model"] == "terrain_ground" and j["args"]["mat"] == m for j in grounds.values())]
    clim = [m for m in mats if m not in base]
    steps = []
    if base: steps.append(("ground tiles", py + [t + "terrain_gen.py"] + base))
    if clim: steps.append(("climate ground tiles", py + [t + "climate_terrain.py"] + clim))
    if "temperate" in lands and set(base) & {"grass"}: steps.append(("shores and banks", py + [t + "water_gen.py"]))
    if lands - {"temperate"}: steps.append(("shores and banks of the climates", py + [t + "climate_water.py"]))
    if on: steps.append(("%d pieces on it" % len(on), [t + "render.sh"] + [str(i) for i in on]))
    steps += [("airport grass", py + [t + "grass_half.py"]), ("plots, yards and lawns", py + [t + "lots.py"]),
              ("icons", py + [t + "icons.py"]), ("sprite list", py + [t + "palettize.py", "--pnml"]),
              ("climate sprite lists", py + [t + "climate_pnml.py"]), ("nothing stale?", py + [t + "stale_ground.py", "HEAD"])]
    print("materials: %s\nground tiles: %d, pieces lying on them: %d (Blender, about 5 s each)" % (" ".join(mats), len(ids), len(on)))
    for name, cmd in steps:
        c = " ".join(c for c in cmd if c not in ("-W", "ignore")).replace(sys.executable, "python3")
        print("== %s: %s" % (name, c if len(c) < 160 else c[:150] + " ..."), flush=True)
        if "--dry-run" not in sys.argv and subprocess.run(cmd, cwd=ROOT).returncode:
            sys.exit("FAILED: " + name)
    print("plan only, nothing changed" if "--dry-run" in sys.argv else "DONE. Build, then look at the seams in the game.")


if __name__ == "__main__":
    main()
