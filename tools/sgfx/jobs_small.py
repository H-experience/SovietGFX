"""small-sprite jobs of release 1.2 (see jobs.py for add()): rail waypoint, snowy locks, disaster vehicles.
File-name ids 97000-97499 (extra grf, see jobs_extra.py for extra=). The toolbar icons, cursors, bridge list
pictures and airport previews are made from finished sprites by tools/sgfx/icons.py, not by Blender jobs.

  97000-97003  rail waypoint X rear / front, Y rear / front (SPR_WAYPOINT_X_1 .. Y_2)
  97010-97105  locks with snow 1/4, 2/4, 3/4, 4/4 (24 each, order as 93300-93323): sub-arctic tiles around and
               above the snow line. Walls only, no ground in them: re-run only when the lock model changes
  base 3905-3923  disaster vehicles (models/disaster.py)
"""
GUI = "extra-openttd-gui.pnml"


def add_jobs(add):
    for k, (axis, part) in enumerate((("x", "rear"), ("x", "front"), ("y", "rear"), ("y", "front"))):
        add(97000 + k, "extra_waypoint", args=dict(axis=axis, part=part), cc=True, extra=(GUI, 78 + k))
    # extra-plus-locks.pnml: five sets of 24 (no snow = 93300-93323, then snow 1/4 .. 4/4);
    # extra-canals.pnml 28-51 is the game's own fallback above the snow line = the 4/4 set
    n = 0
    for snow in (1, 2, 3, 4):
        for part, side in (("middle", "rear"), ("middle", "front"), ("lower", "rear"), ("lower", "front"),
                           ("upper", "rear"), ("upper", "front")):
            for k, d in enumerate(("SE", "NE", "SW", "NW")):
                where = [("extra-plus-locks.pnml", 24 + n)]
                if snow == 4:
                    where.append(("extra-canals.pnml", 28 + n - 72))
                add(97010 + n, "trams_locks", args=dict(kind="lock", d=d, part=part, side=side, seed=k, snow=snow), extra=where)
                n += 1

    # disaster vehicles: one flight direction each (disaster_vehicle.cpp), lift puts the sprite on OpenGFX's place
    D = dict(NE=1, SE=3, SW=5, NW=7)
    for sid, kind, d, k, lift, kw in (
            (3905, "airship", "SE", 1.0, (-1.0, 0, 2.4), {}), (3906, "airship_down", "SE", 1.0, (0, 0, 0), {}),
            (3907, "airship_wreck", "SE", 1.0, (0, 0, 0), {}),
            (3908, "saucer_small", "SE", 0.74, (0, 0, 0), dict(lit=True)), (3909, "saucer_small", "SE", 0.74, (0, 0, 0), dict(lit=False)),
            (3910, "sub_small", "NE", 1.0, (0, 0, 0), {}), (3911, "sub_small", "SE", 1.0, (0, 0, 0), {}),
            (3912, "sub_small", "SW", 1.0, (0, 0, 0), {}), (3913, "sub_small", "NW", 1.0, (0, 0, 0), {}),
            (3914, "sub_large", "NE", 1.1, (0, 0, 0), {}), (3915, "sub_large", "SE", 1.1, (0, 0, 0), {}),
            (3916, "sub_large", "SW", 1.1, (0, 0, 0), {}), (3917, "sub_large", "NW", 1.1, (0, 0, 0), {}),
            (3918, "fighter", "NE", 0.62, (0, 0, 0), dict(fire=False)), (3919, "fighter", "NE", 0.62, (0, 0, 0), dict(fire=True)),
            (3920, "saucer_large", "NW", 0.76, (0, 0, 0), {}), (3921, "interceptor", "SW", 0.6, (0, 0, 0), {}),
            (3922, "gunship", "SW", 0.68, (0, 0, 0), dict(fire=False)), (3923, "gunship", "SW", 0.68, (0, 0, 0), dict(fire=True))):
        add(sid, "disaster", args=dict(kind=kind, lift=lift, **kw), dir=D[d], scale=k)
