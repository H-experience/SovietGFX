"""monorail and maglev jobs (see jobs.py for add()): track, junctions, crossings, depots, stations,
tunnels, bridges and the sloped reservation pieces of the two rail types (model infra_mono, ids:
docs/design/MONO_IDS.md). Build: tools/sgfx/mono_build.sh [ID ...].

OpenTTD's base sprites of the two rail types follow the railway's: monorail = rail id + 82, maglev
= rail id + 164 for track, depots and stations (railtypes.h GetRailtypeSpriteOffset). Their climate
copies (ARCTIC / TROPIC + id, snow + 26, desert TROPIC + id + 26) follow climate_jobs_infra.py; only
the ids the climate grfs replace (climate_pnml.grf_index) get one.
"""
from climate_pnml import ARCTIC, TROPIC, ARCTIC_IDX, TROPIC_IDX, grf_index

GRASS, SNOW = 3981, 4550
RT_OFF = {"mono": 82, "maglev": 164}

# junction grounds: the pieces whose beds may lie there (rail_cmd.cpp GetJunctionGroundSpriteOffset)
JGROUNDS = (("y", "lower", "left"), ("y", "upper", "right"), ("x", "lower", "right"), ("x", "upper", "left"),
            ("x", "y", "upper", "lower", "left", "right"))
FLAT = [("y",), ("x",), ("upper",), ("lower",), ("right",), ("left",), ("x", "y")]
SLOPED = [(8, "lower"), (4, "left"), (1, "right"), (2, "upper"), (14, "right"), (7, "lower"), (11, "left"),
          (13, "upper"), (12, "x"), (6, "y"), (3, "x"), (9, "y")]
OVERLAYS = ("x", "y", "upper", "lower", "right", "left")

# rail bridge sprite -> (monorail, maglev) sprite (sprites.h SPR_BT*_RAIL / _MONO / _MGLV)
BRIDGES = {}
for rail, mono, mglv, n in ((2499, 4324, 4364, 2),        # steel arch (SGA) X, Y
                            (2493, 4344, 4384, 2),        # concrete (= suspension tile F) X, Y
                            (2553, 4362, 4402, 2),        # girder X, Y
                            (2545, 4360, 4400, 2),        # wooden Y, X
                            (2507, 4346, 4386, 6),        # cantilever X beg/mid/end, Y end/mid/beg
                            (2569, 2581, 2587, 6),        # tubular X beg/mid/end, Y beg/mid/end
                            (2437, 4326, 4366, 8),        # bridge heads
                            (2537, 4352, 4392, 8)):       # wooden bridge heads
    for i in range(n):
        BRIDGES[rail + i] = (mono + i, mglv + i)
# suspension tiles A-E: rail Y A/B/D/C, X A/B/D/C (2469-2476), Y E, X E (2485, 2486)
for i, rail in enumerate(list(range(2469, 2477)) + [2485, 2486]):
    BRIDGES[rail] = (4334 + i, 4374 + i)


def rail_jobs():
    import jobs_infra
    out = {}
    jobs_infra.add_jobs(lambda sid, model, test=False, **kw: out.__setitem__(sid, dict(model=model, **kw)))
    return out


def in_climate(table, sid):
    return grf_index(table, sid) is not None


def add_jobs(add):
    base = rail_jobs()

    def track_set(rt, first, cover, ground, test, sid_of):
        """The 26 track sprites from `first` (flat pieces, junction grounds, slopes, the two pairs)."""
        for i, ts in enumerate(FLAT):
            add(sid_of(first + i), "infra_mono", test=test, args=dict(kind="track", rt=rt, tracks=ts, seed=i, cover=cover),
                ground=ground, keep_above=True)
        for i, ts in enumerate(JGROUNDS):
            add(sid_of(first + 7 + i), "infra_mono", test=test,
                args=dict(kind="track", rt=rt, tracks=ts, parts="ground", seed=i, cover=cover), ground=ground, keep_above=True)
        for i, (slope, t) in enumerate(SLOPED):
            add(sid_of(first + 12 + i), "infra_mono", test=test,
                args=dict(kind="track", rt=rt, tracks=(t,), slope=slope, seed=i, cover=cover), ground=ground + slope, keep_above=True)
        add(sid_of(first + 24), "infra_mono", test=test,
            args=dict(kind="track", rt=rt, tracks=("upper", "lower"), cover=cover), ground=ground, keep_above=True)
        add(sid_of(first + 25), "infra_mono", test=test,
            args=dict(kind="track", rt=rt, tracks=("left", "right"), cover=cover), ground=ground, keep_above=True)

    for rt, off in RT_OFF.items():
        ov, tr, snow = 1005 + off, 1011 + off, 1037 + off
        # junction overlays (composed by mono_post.py from the S / T layers); the climate grfs carry copies
        for k, t in enumerate(OVERLAYS):
            for pre, tbl in ((0, None), (ARCTIC, ARCTIC_IDX), (TROPIC, TROPIC_IDX)):
                if tbl is not None and not in_climate(tbl, ov + k):
                    continue
                add(pre + ov + k, "infra_mono", test=pre > 0,
                    args=dict(kind="track", rt=rt, tracks=(t,), parts="overlay", seed=ov + k,
                              **({"dark": True} if pre == ARCTIC and rt == "mono" else {})), mask=GRASS, keep_above=True)
        # track: temperate grass, snow (base grf, the arctic above the snow line), arctic tundra,
        # tropical steppe and desert
        track_set(rt, tr, None, GRASS, False, lambda s: s)
        track_set(rt, tr, "snow", SNOW, False, lambda s: s + 26)
        if in_climate(ARCTIC_IDX, tr):
            track_set(rt, tr, "tundra", ARCTIC + GRASS, True, lambda s: ARCTIC + s)
        if in_climate(TROPIC_IDX, tr):
            track_set(rt, tr, "steppe", TROPIC + GRASS, True, lambda s: TROPIC + s)
        if in_climate(TROPIC_IDX, snow):
            track_set(rt, tr, "desert", TROPIC + SNOW, True, lambda s: TROPIC + s + 26)

        # depots and stations: the rail ones' layout (track_land.h, station_land.h) and parts
        for rid in range(1063, 1087):
            j = base[rid]
            kw = {k: v for k, v in j.items() if k not in ("model", "args")}
            if "child_of" in kw:
                kw["child_of"] = kw["child_of"] + off
            if j["model"] == "depots":
                add(rid + off, "depots", args=dict(j["args"], kind=rt), **kw)
            elif j["model"] == "infra_station":
                add(rid + off, "infra_mono", args=dict(j["args"], kind="station", rt=rt), **kw)
            else:
                add(rid + off, "infra_mono", args=dict(kind="wrap", rt=rt, model=j["model"], args=j["args"]), **kw)

    # level crossings: rail axis x, y, x barred, y barred; country / town / snow per rail type
    for rt, first in (("mono", 1382), ("maglev", 1394)):
        for k, (town, cover, ground) in enumerate(((False, None, GRASS), (True, None, None), (False, "snow", SNOW))):
            for j, (axis, closed) in enumerate((("x", False), ("y", False), ("x", True), ("y", True))):
                sid = first + 4 * k + j
                args = dict(kind="crossing", rt=rt, axis=axis, closed=closed, town=town, seed=j)
                gm = {"ground": ground} if ground else {"mask": GRASS}
                add(sid, "infra_mono", args=dict(args, cover=cover), keep_above=True, **gm)
                variants = []
                if cover is None:
                    variants = [(ARCTIC, ARCTIC_IDX, "tundra", ARCTIC + GRASS), (TROPIC, TROPIC_IDX, "steppe", TROPIC + GRASS)]
                elif cover == "snow":
                    variants = [(TROPIC, TROPIC_IDX, "desert", TROPIC + SNOW)]
                for pre, tbl, cv, gr in variants:
                    if in_climate(tbl, sid):
                        gm2 = {"ground": gr} if ground else {"mask": gr}
                        add(pre + sid, "infra_mono", test=True, args=dict(args, cover=cv), keep_above=True, **gm2)

    # tunnel portals: rail 2365-2372 -> monorail 2373, maglev 2381; snow + 32; climate copies
    for rt, first in (("mono", 2373), ("maglev", 2381)):
        for i in range(8):
            j = base[2365 + i]
            sid = first + i
            kw = {k: v for k, v in j.items() if k not in ("model", "args", "ground")}
            g = j.get("ground")
            for s, pre, tbl, cover, gbase in ((sid, 0, None, None, GRASS), (sid + 32, 0, None, "snow", SNOW),
                                              (sid, ARCTIC, ARCTIC_IDX, "tundra", ARCTIC + GRASS),
                                              (sid, TROPIC, TROPIC_IDX, "steppe", TROPIC + GRASS),
                                              (sid + 32, TROPIC, TROPIC_IDX, "desert", TROPIC + SNOW)):
                if tbl is not None and not in_climate(tbl, s):
                    continue
                kk = dict(kw)
                if g is not None:
                    kk["ground"] = gbase + (g - GRASS)
                add(pre + s, "infra_mono", test=pre > 0,
                    args=dict(kind="wrap", rt=rt, model="infra_tunnel", args=j["args"], cover=cover), **kk)

    # bridges: the rail bridge's sprite with the guideway on its deck
    for rail, (mono, mglv) in BRIDGES.items():
        j = base[rail]
        kw = {k: v for k, v in j.items() if k not in ("model", "args")}
        for rt, sid in (("mono", mono), ("maglev", mglv)):
            add(sid, "infra_mono", args=dict(kind="wrap", rt=rt, model="infra_bridge", args=j["args"]), **kw)

    # sloped path-reservation pieces (extra-sloped-tracks.pnml 4-7 monorail, 8-11 maglev): 95000-95007
    for r, rt in enumerate(("mono", "maglev")):
        for k, (t, slope) in enumerate((("x", 12), ("y", 6), ("x", 3), ("y", 9))):
            add(95000 + 4 * r + k, "infra_mono", args=dict(kind="track", rt=rt, tracks=(t,), slope=slope, parts="beam", seed=k),
                mask=GRASS + slope, keep_above=True, extra=("extra-sloped-tracks.pnml", 4 + 4 * r + k))
