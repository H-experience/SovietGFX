#!/usr/bin/env python3
"""climveh_shift.py [--write]: roadshift.py for the sub-arctic / sub-tropical lorries
(climate_jobs_vehicles.ROAD): per sprite the world shift (x, y) in metres that puts our sprite where
OpenGFX draws its vehicle (same horizontal centre, same bottom edge). --write adds it to
climveh_shift.json (climate_jobs_vehicles reads it); then re-render and run again: every
direction should end within 0.5 px."""
import sgfx_env; sgfx_env.help(__doc__)
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sheet, vehsheet, climate_jobs_vehicles as C

base = vehsheet.templated(sheet.sprites())
old = json.load(open(C.SHIFT_FILE)) if os.path.exists(C.SHIFT_FILE) else {}
out, worst = dict(old), []
for first, *_ in C.ROAD:
    for d in range(8):
        sid = first + d
        mf = os.path.join(sheet.ROOT, "sprites/soviet/meta/%d.json" % sid)
        if sid not in base or not os.path.exists(mf):
            continue
        _, _, _, w, h, xo, yo = base[sid]
        m = json.load(open(mf))
        m = m.get("body", m["base"])          # without the contact shadow
        sx = (xo + w / 2) - (m[2] + m[0] / 2)
        sy = (yo + h) - (m[3] + m[1])
        wx, wy = (sy - sx / 2) / 2, (sy + sx / 2) / 2
        ox, oy = old.get(str(sid), (0.0, 0.0))
        out[str(sid)] = (round(ox + wx, 2), round(oy + wy, 2))
        worst.append((abs(sx) + abs(sy), sid, sx, sy))
worst.sort(reverse=True)
print("largest pixel differences (sum, id, dx, dy):", [(round(a, 1), b, c, d) for a, b, c, d in worst[:12]])
print("over 0.5 px:", sum(1 for a, _, c, d in worst if abs(c) > 0.5 or abs(d) > 0.5), "of", len(worst))
if "--write" in sys.argv:
    json.dump(out, open(C.SHIFT_FILE, "w"), indent=0, sort_keys=True)
    print("wrote", C.SHIFT_FILE, len(out), "sprites")
