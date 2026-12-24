#!/usr/bin/env python3
"""climate_ind_ids.py KIND|A-B ... - print the job ids of climate industry jobs with these kinds (or in id range A-B),
for tools/sgfx/climate_render.sh $(...)."""
import sgfx_env; sgfx_env.help(__doc__)
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jobs
out = []
for a in sys.argv[1:]:
    if "-" in a and a.replace("-", "").isdigit():
        lo, hi = map(int, a.split("-"))
        out += [j["id"] for j in jobs.JOBS if lo <= j["id"] <= hi and j["model"] == "climate_industry"]
    else:
        out += [j["id"] for j in jobs.JOBS if j["model"] == "climate_industry" and j.get("args", {}).get("kind") == a]
print(" ".join(str(i) for i in dict.fromkeys(out)))
