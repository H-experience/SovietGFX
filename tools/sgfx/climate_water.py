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


def land_rocks(d, kind="arctic"):
    """Rock overlay for rocky ground under snow or in the desert (SPR_OVERLAY_ROCKS_BASE + 19 * d, d = snow
    density 0..4), another scatter on every slope sprite.
    Arctic: the boulders of the rocky tundra (climate_terrain.boulder_layer), more snow on them the deeper it lies around.
    Tropic: outcrops of sandstone (climate_terrain.sandstone_layer), one set for every density (d = 0): the game
    draws only the first, on every rocky desert tile."""
    if kind == "arctic":
        return [W.write_named("landrocks%d_%d" % (d, k), arctic_rocks(k, (0, 0.25, 0.5, 0.75, 0.95)[d])) for k in range(19)]
    return [W.write_named("desertrocks%d_%d" % (d, k), desert_rocks(k)) for k in range(19)]


def _overlay(k, stone, under):
    """stone (linear colour, coverage) over under, a list of (colour, strength per texel) laid on the ground, later ones on top."""
    m, xo, yo = TG.mask1x(k)
    h1, w1 = m.shape
    c, cov = stone
    jj, ii = np.mgrid[0:h1 * TG.SS, 0:w1 * TG.SS].astype(float)
    x, y = TG.screen_to_world(k, (ii + 0.5) / TG.SS + xo - 1.0, (jj + 0.5) / TG.SS + yo)
    rgb, al = np.zeros(c.shape), np.zeros(cov.shape)               # premultiplied
    for colour, t in under + [(c, None)]:
        t = cov if t is None else TG.sample(t, x, y)
        rgb = rgb * (1 - t)[..., None] + (colour if colour.ndim == 3 else np.broadcast_to(colour, c.shape)) * t[..., None]
        al = al * (1 - t) + t
    zero = np.zeros(cov.shape, bool)
    return (TG.lin2srgb(rgb / np.maximum(al, 1e-6)[..., None]), zero, np.zeros(cov.shape),
            al * np.kron(m, np.ones((TG.SS, TG.SS))), xo, yo)


def arctic_rocks(k, amount):
    """The boulders and their contact shade (half transparent) as an overlay for write_named."""
    m, xo, yo = TG.mask1x(k)
    return _overlay(k, CT.boulder_layer(k, m.shape[1], m.shape[0], xo, yo, amount),
                    [(col("#2c323a"), 0.75 * CT.contact_shade(CT.boulders(k)))])


def desert_rocks(k):
    """The sandstone outcrops, an apron of blown sand round them and their soft shadow."""
    m, xo, yo = TG.mask1x(k)
    return _overlay(k, CT.sandstone_layer(k, m.shape[1], m.shape[0], xo, yo, "desert"),
                    [(col("#c0af8a"), 0.55 * CT.sand_skirt(k, "desert")),
                     (col("#5d4a33"), 0.45 * CT.contact_shade(CT.outcrops(k, "desert")))])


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
    import sgfx_env
    sgfx_env.known(want, ("shore", "extra", "coast", "river", "canal", "landrocks", "desertrocks"),
                   ("river_" + v for v in RIVER_LANDS), ("canal_" + v for v in ("tundra", "snow", "steppe", "desert")))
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
    subprocess.run([sys.executable, os.path.join(HERE, "climate_pnml.py")], check=True)


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
