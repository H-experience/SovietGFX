#!/usr/bin/env python3
"""climate_paths.py MODEL|ID ... - the generated files (png, z1/z2/z4, meta) of those jobs that exist,
one per line: for `git add $(climate_paths.py climate_town)`."""
import sgfx_env; sgfx_env.help(__doc__)
import glob, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import jobs
want = set(sys.argv[1:])
for j in jobs.JOBS:
    if str(j["id"]) in want or j["model"] in want:
        sid = j["id"]
        for p in ["png/%d.png" % sid, "meta/%d.json" % sid] + ["z%d/%d%s.png" % (z, sid, m) for z in (1, 2, 4) for m in ("", "_m")]:
            if os.path.exists(os.path.join(ROOT, "sprites/soviet", p)):
                print("sprites/soviet/" + p)
