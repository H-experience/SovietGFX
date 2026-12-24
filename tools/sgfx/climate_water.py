#!/usr/bin/env python3
"""climate_water.py [shore|extra|river|canal|river_snowhalf|canal_desert|...] - water edges of the sub-arctic and sub-tropical climates.

water_gen.py paints the temperate shores, river banks and canal dikes with steppe grass on the land
side. The climate grfs and the extra grf's climate branches would show OpenGFX's (bright green in
the tropics); this paints the same sprites with each climate's ground (climate_terrain.py):

* base shores 4062..4069 (SPR_ORIGINALSHORE, in both climate grfs): ARCTIC / TROPIC + id, tundra /
  steppe land, written like every other sprite (sprites/soviet/png|z*|meta), listed by climate_pnml.py
* extra grf (sprites/soviet/water/climate_water_extra.pnml, included after water_extra.pnml by
  sgfxe_extra.pnml):
  - the 10 extra coast sprites (COAST_TILES_BASEGFX) for the sub-arctic and sub-tropical climates
  - river banks: sub-arctic tundra and the four snow densities (by height over the snow line, as
    OpenGFX switches them), sub-tropical steppe
  - canal dikes: tundra / snow, steppe / desert (by the tile's terrain type)
  - the rocks on snowy (sub-arctic) and desert (sub-tropical) ground: granite, sandstone
  - the sea rocks (granite, climate-neutral): the temperate sprites for every climate

    .venv/bin/python tools/sgfx/climate_water.py            (all; then it runs climate_pnml.py)
"""
import json, os, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import terrain_gen as TG
import climate_terrain as CT                 # registers the climate materials in TG.MATERIALS
import water_gen as W
from terrain_gen import col
from climate_pnml import ARCTIC, TROPIC

SETS = os.path.join(W.WDIR, "climate_sets.json")
PNML = os.path.join(W.WDIR, "climate_water_extra.pnml")

# land material, sand tint, mud, reeds per variant
VARIANTS = {
    "tundra": dict(land="a_grass", sand=(0.98, 0.98, 0.98), mud="#2f2c27", reeds=None),
    "snowquarter": dict(land="snow0", sand=(0.98, 0.98, 1.0), mud="#4a4a48", reeds="winter"),
    "snowhalf": dict(land="snow1", sand=(1.0, 1.0, 1.02), mud="#6c7078", reeds="winter"),
    "snowthree": dict(land="snow2", sand=(1.0, 1.0, 1.02), mud="#7a8086", reeds="winter"),
    "snow": dict(land="snow3", sand=(1.0, 1.0, 1.02), mud="#8a9098", reeds="winter"),
    "steppe": dict(land="t_grass", sand=(1.16, 1.02, 0.80), mud="#3c3326", reeds=None),
    "desert": dict(land="desert3", sand=(1.18, 1.03, 0.80), mud="#4a3e2c", reeds="dry"),
}
RIVER_LANDS = ("tundra", "snowquarter", "snowhalf", "snowthree", "snow", "steppe")
REEDS = {None: ("#3b3f2a", "#596042", "#8f8459"), "winter": ("#4a4236", "#7a6e52", "#a49878"),
         "dry": ("#5a5236", "#887c56", "#aa9c72")}
GLOBALS = ("MUD", "REED_BASE", "REED_MID", "REED_TIP")


def use(variant):
    """Point water_gen's cached land / sand / globals at a climate variant."""
    v = VARIANTS[variant]
    W._lit.clear()
    W.LAND = v["land"]
    a, h = TG.material(v["land"])
    W._lit["grass"] = a * TG.micro_light(h, TG.AMB.get(v["land"], TG.AMBIENT))[..., None]
    sa, sh = W.sand()
    W._lit["sand"] = sa * np.array(v["sand"]) * TG.micro_light(sh, 0.45)[..., None]
    if v["land"].startswith("snow"):
        # the sand under snow, too: the beach is white down to a grey, icy waterline
        W._lit["sand"] = W._lit["sand"] * 0.35 + W._lit["grass"] * 0.65
    W.MUD = col(v["mud"])
    W.REED_BASE, W.REED_MID, W.REED_TIP = (col(c) for c in REEDS[v["reeds"]])


def shores_base(clim, off, variant):
    use(variant)
    for sid, k in W.BASE_SHORE.items():
        W.write_base(off + sid, k)


def coast(prefix, variant):
    use(variant)
    return [W.write_named("%s_shore%d" % (prefix, k), W.make_shore(k)) for k in W.EXTRA_SHORE]


def edges(prefix, variant, style):
    use(variant)
    out = []
    for k in (W.EDGE_SLOPES if style == "river" else [0]):
        for piece in range(12):
            out.append(W.write_named("%s_%s_%d_%d" % (prefix, style, k, piece), W.paint_edge(style, k, piece)))
        print(prefix, style, "slope", k, flush=True)
    return out


ROCK_KINDS = {
    # first seed, light and dark stone, moss / lichen
    "arctic": (3520, "#83817d", "#595856", ("#646a48", "#a3a37e")),
    "tropic": (4520, "#bca680", "#5e4c36", ("#8c7a56",)),
}


def land_rocks(d, kind="arctic"):
    """Rock overlay for rocky ground under snow or in the desert (SPR_OVERLAY_ROCKS_BASE + 19 * d, d = snow
    density 0..4): the angular boulders and scree of the rocky tiles (terrain_gen.granite), another scatter
    on every slope sprite, with snow lying on their flatter tops, more of it the deeper the snow around them.
    Tropic: bare sandstone, one set for every density (d = 0)."""
    seed, light, dark, moss = ROCK_KINDS[kind]
    out = []
    for k in range(19):
        rng = np.random.default_rng(seed + k)
        few = kind == "arctic"                                    # the sand needs more blocks to stand out
        st = TG._scatter_stones(rng, *((2 + k % 2, 6, 30) if few else (4 + k % 2, 11, 50)))
        zero = np.zeros((TG.N, TG.N))
        a, h = TG.granite(np.zeros((TG.N, TG.N, 3)), zero, st, rng, light, dark, moss, 0.8, seed=seed)
        lit_ = a * TG.micro_light(h, 0.3)[..., None]
        if d:
            dx = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * TG.T / TG.N)
            dy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * TG.T / TG.N)
            up = 1.0 / np.sqrt(1.0 + dx * dx + dy * dy)          # normal's z: 1 on the flat tops
            nz = TG.noise(281, 6.0, 16.0)
            t = 0.99 - 0.11 * d
            cover = TG.sstep(t - 0.06, t + 0.06, up + 0.05 * nz) * (h > 0.03)
            if d < 3:                                            # thin snow: a dusting in patches, the stone shows
                cover = cover * (0.28 if d == 1 else 0.6) * TG.sstep(-0.5, 0.4, nz)
            # paint_rocks shades the slope without the snow's cap (terrain_gen.LIT_CAP): take it back here
            c = np.full(1, TG.T / 2)
            over = float(TG.slope_light(k, c, c, cap=TG.LIT_CAP["snow3"])[0] / TG.slope_light(k, c, c)[0])
            snow = col("#d8dcdf") * TG.micro_light(h, 0.6)[..., None] * min(1.0, over)
            lit_ = lit_ + (snow - lit_) * cover[..., None]
        W._lit["boulders"] = (lit_, h)
        out.append(W.write_named("%srocks%d_%d" % ("land" if kind == "arctic" else "desert", d, k), W.paint_rocks(k)))
    W._lit.pop("boulders", None)
    return out


def spriteset(L, name, sprites):
    L.append('spriteset(%s, "") {' % name)
    W._entries(L, sprites)
    L.append("}")
    W._alts(L, name, sprites)


def write_pnml(sets):
    L = ["// Generated by tools/sgfx/climate_water.py: SovietGFX water edges of the sub-arctic and sub-tropical",
         "// climates in the extra grf. Included after water_extra.pnml (whose temperate sets and switches it uses).", ""]
    for clim, prefix in (("CLIMATE_ARCTIC", "a"), ("CLIMATE_TROPICAL", "t")):
        key = prefix + "_shore"
        if key in sets:
            L.append("if (climate == %s) {" % clim)
            L.append('replacenew sov_coast_%s(COAST_TILES_BASEGFX, "%spng/%s.png") {' % (prefix, W.REL, sets[key][0][0]))
            W._entries(L, sets[key])
            L.append("}")
            W._alts(L, "sov_coast_" + prefix, sets[key])
            L.append("}")
            L.append("")
    if "landrocks" in sets:
        L.append("if (climate == CLIMATE_ARCTIC) {")
        L.append('replacenew sov_land_rocks(OVERLAY_ROCKS, "%spng/%s.png") {' % (W.REL, sets["landrocks"][0][0]))
        W._entries(L, sets["landrocks"], flags="NOCROP")
        L.append("}")
        W._alts(L, "sov_land_rocks", sets["landrocks"])
        L.append("}")
        L.append("")
    if "desertrocks" in sets:                    # the desert draws the overlay of its sand density (1..4)
        dr = [tuple(e) for e in sets["desertrocks"]] * 5
        L.append("if (climate == CLIMATE_TROPICAL) {")
        L.append('replacenew sov_desert_rocks(OVERLAY_ROCKS, "%spng/%s.png") {' % (W.REL, dr[0][0]))
        W._entries(L, dr, flags="NOCROP")
        L.append("}")
        W._alts(L, "sov_desert_rocks", dr)
        L.append("}")
        L.append("")
    rocks = json.load(open(W.SETS)).get("rocks") if os.path.exists(W.SETS) else None
    if rocks:
        L.append("if (climate == CLIMATE_ARCTIC || climate == CLIMATE_TROPICAL) {")
        L.append('replacenew sov_sea_rocks_c(OVERLAY_ROCKS, "%spng/%s.png", 95) {' % (W.REL, rocks[0][0]))
        W._entries(L, rocks)
        L.append("}")
        W._alts(L, "sov_sea_rocks_c", rocks)
        L.append("}")
        L.append("")
    rv = [v for v in RIVER_LANDS if "river_" + v in sets]
    if len(rv) == len(RIVER_LANDS):
        for v in rv:
            spriteset(L, "sov_riverbank_" + v, sets["river_" + v])
        # as OpenGFX: by tile height against the snow line, the same four densities as the ground beside them
        L.append("switch(FEAT_CANALS, SELF, sov_riverbank_arctic, [")
        L.append("\t\tSTORE_TEMP((tile_height > (snowline_height - 2)), 0),")
        L.append("\t\tSTORE_TEMP(LOAD_TEMP(0) + (tile_height > (snowline_height - 1)), 0),")
        L.append("\t\tSTORE_TEMP(LOAD_TEMP(0) + (tile_height > (snowline_height    )), 0),")
        L.append("\t\tSTORE_TEMP(LOAD_TEMP(0) + (tile_height > (snowline_height + 1)), 0),")
        L.append("\t\tLOAD_TEMP(0)] ) {")
        L.append("\t0: sov_riverbank_tundra;")
        L.append("\t1: sov_riverbank_snowquarter;")
        L.append("\t2: sov_riverbank_snowhalf;")
        L.append("\t3: sov_riverbank_snowthree;")
        L.append("\tsov_riverbank_snow;")
        L.append("}")
        L.append("switch(FEAT_CANALS, SELF, sov_riverbank_climate_c, climate) {")
        L.append("\tCLIMATE_ARCTIC: sov_riverbank_arctic;")
        L.append("\tCLIMATE_TROPICAL: sov_riverbank_steppe;")
        L.append("\tsov_riverbank_climate;")
        L.append("}")
        L.append("item(FEAT_CANALS, riverbanks) { graphics { default: sov_riverbank_climate_c; } }")
        L.append("")
    cv = [v for v in ("tundra", "snow", "steppe", "desert") if "canal_" + v in sets]
    if len(cv) == 4:
        for v in cv:
            spriteset(L, "sov_canal_sides_" + v, sets["canal_" + v])
        L.append("switch(FEAT_CANALS, SELF, sov_canal_sides_arctic, terrain_type) {")
        L.append("\tTILETYPE_SNOW: sov_canal_sides_snow;")
        L.append("\tsov_canal_sides_tundra;")
        L.append("}")
        L.append("switch(FEAT_CANALS, SELF, sov_canal_sides_tropic, terrain_type) {")
        L.append("\tTILETYPE_DESERT: sov_canal_sides_desert;")
        L.append("\tsov_canal_sides_steppe;")
        L.append("}")
        L.append("switch(FEAT_CANALS, SELF, sov_canal_sides_climate_c, climate) {")
        L.append("\tCLIMATE_ARCTIC: sov_canal_sides_arctic;")
        L.append("\tCLIMATE_TROPICAL: sov_canal_sides_tropic;")
        L.append("\tsov_canal_sides_climate;")
        L.append("}")
        L.append("item(FEAT_CANALS, dikes) { graphics { default: sov_canal_sides_climate_c; } }")
        L.append("")
    open(PNML, "w").write("\n".join(L) + "\n")


def main():
    want = set(sys.argv[1:])
    do = lambda k: not want or k in want
    sets = json.load(open(SETS)) if os.path.exists(SETS) else {}
    if do("shore"):
        shores_base("arctic", ARCTIC, "tundra")
        shores_base("tropic", TROPIC, "steppe")
    if do("extra") or do("coast"):
        sets["a_shore"] = coast("a", "tundra")
        sets["t_shore"] = coast("t", "steppe")
    for style, vs in (("river", RIVER_LANDS), ("canal", ("tundra", "snow", "steppe", "desert"))):
        for v in vs:
            if do(style) or do("%s_%s" % (style, v)):
                sets["%s_%s" % (style, v)] = edges(v, v, style)
    if do("landrocks"):
        sets["landrocks"] = [e for d in range(5) for e in land_rocks(d)]
    if do("desertrocks"):
        sets["desertrocks"] = land_rocks(0, "tropic")
    json.dump(sets, open(SETS, "w"))
    write_pnml(sets)
    subprocess.run([os.path.join(ROOT, ".venv", "bin", "python"), os.path.join(HERE, "climate_pnml.py")], check=True)


if __name__ == "__main__":
    main()
