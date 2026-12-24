#!/usr/bin/env python3
"""climate_indsheet.py OUT.png [--climate arctic|tropic] [--z N] LAYOUT[:STAGE[:FRAME]] ... - indsheet.py, but in
the given climate our climate-grf sprites (ARCTIC / TROPIC + base id) stand in for the base sprites."""
import sgfx_env; sgfx_env.help(__doc__)
import json, os, sys
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import indsheet
from climate_pnml import ARCTIC, TROPIC, ARCTIC_IDX, TROPIC_IDX, grf_index

args = sys.argv[1:]
off, table = 0, None
if "--climate" in args:
    i = args.index("--climate")
    off, table = {"arctic": (ARCTIC, ARCTIC_IDX), "tropic": (TROPIC, TROPIC_IDX)}[args[i + 1]]
    del args[i:i + 2]
_orig = indsheet.sprite


def sprite(sid, z):
    if off and grf_index(table, sid) is not None:
        meta = os.path.join(indsheet.SOV, "meta", "%d.json" % (off + sid))
        if os.path.exists(meta):
            info = json.load(open(meta)).get("z%d" % z)
            if info:
                im = Image.open(os.path.join(indsheet.SOV, "z%d" % z, "%d.png" % (off + sid))).convert("RGBA")
                return (im, info[2], info[3])
    return _orig(sid, z)


indsheet.sprite = sprite
sys.argv = [sys.argv[0]] + args
indsheet.main()
