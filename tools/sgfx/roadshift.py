#!/usr/bin/env python3
"""roadshift.py [--write]: compare our road vehicle sprites (sprites/soviet/meta) with OpenGFX's and compute, per
sprite, the world shift (x, y) in metres that puts ours where OpenGFX draws its vehicle: same horizontal centre and
same bottom edge (where the wheels meet the road). Without it some vehicles drive in the wrong lane in some
directions. --write adds the result to tools/sgfx/veh_shift.json (jobs_vehicles.py reads it); then re-render."""
import sgfx_env; sgfx_env.help(__doc__)
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sheet, jobs_vehicles, vehsheet

FILE = os.path.join(HERE, "veh_shift.json")
base = vehsheet.templated(sheet.sprites())
old = json.load(open(FILE)) if os.path.exists(FILE) else {}
out, worst = {}, []
for first, _args, _scale in jobs_vehicles.VEHICLES:
    for d in range(8):
        sid = first + d
        if sid not in base:
            continue
        _, _, _, w, h, xo, yo = base[sid]
        m = json.load(open(os.path.join(sheet.ROOT, "sprites/soviet/meta/%d.json" % sid)))
        m = m.get("body", m["base"])          # without the contact shadow
        sx = (xo + w / 2) - (m[2] + m[0] / 2)        # px to move ours right
        sy = (yo + h) - (m[3] + m[1])                  # px to move ours down
        # one metre along +X moves a sprite 2 px left and 1 px down, along +Y 2 px right and 1 px down
        wx, wy = (sy - sx / 2) / 2, (sy + sx / 2) / 2
        ox, oy = old.get(str(sid), (0.0, 0.0))
        out[str(sid)] = (round(ox + wx, 2), round(oy + wy, 2))
        worst.append((abs(sx) + abs(sy), sid, sx, sy))
worst.sort(reverse=True)
print("largest pixel differences (sum, id, dx, dy):", [(round(a, 1), b, c, d) for a, b, c, d in worst[:12]])
if "--write" in sys.argv:
    json.dump(out, open(FILE, "w"), indent=0, sort_keys=True)
    print("wrote", FILE, len(out), "sprites")
