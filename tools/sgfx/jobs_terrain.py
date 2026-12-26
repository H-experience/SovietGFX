"""terrain jobs (see jobs.py for add()). Temperate ground, nature and farm fields.

Ground tiles (model "terrain_ground") are painted by tools/sgfx/terrain_gen.py, not rendered:
    .venv/bin/python tools/sgfx/terrain_gen.py [ID|MATERIAL ...]
A ground set is 19 sprites: slopes 0..14 and the steep N, S, W, E slopes (terrain_gen.SLOPES).
"""


def ground_set(add, first, mat, count=19):
    for k in range(count):
        add(first + k, "terrain_ground", args=dict(mat=mat, slope=k), alpha=128)


def add_jobs(add):
    ground_set(add, 3924, "bare0")          # SPR_FLAT_BARE_LAND: cleared land, building sites
    ground_set(add, 3943, "bare1")          # 1/3 grown over
    ground_set(add, 3962, "bare2")          # 2/3 grown over
    ground_set(add, 3981, "grass")          # SPR_FLAT_GRASS_TILE
    ground_set(add, 4000, "rough0")         # rough land (slopes + first flat variant)
    for i in range(4):                      # SPR_FLAT_ROUGH_LAND_1..4: flat variants
        add(4019 + i, "terrain_ground", args=dict(mat="rough%d" % (i + 1), slope=0), alpha=128)
    ground_set(add, 4023, "rocks")          # SPR_FLAT_ROCKY_LAND_1
    ground_set(add, 4042, "rocksb")         # SPR_FLAT_ROCKY_LAND_2: every other rocky tile (sprites/extra/extra-rocks.pnml)
    add(1420, "terrain_ground", args=dict(mat="concrete", slope=0), alpha=128)   # SPR_CONCRETE_GROUND
    # field boundaries: 6 kinds x 6 pieces (SW / SE edge, level or sloped; models/terrain_fences.py)
    for t, kind in enumerate(("hedge", "hedge_gate", "wire", "dryhedge", "lilac", "wall")):
        for piece in range(6):
            add(4090 + 6 * t + piece, "terrain_fences", args=dict(kind=kind, piece=piece, seed=t + 1))
    for k in range(9):                      # farmland: ploughed .. ripe .. stubble with ricks
        # painted like the climate ground (climate_terrain.py: pattern dither keeps the browns brown at
        # 8bpp; terrain_gen.dither8 turned the flat ploughed field grey and the sloped tiles brown)
        for s in range(19):
            add(4126 + 19 * k + s, "climate_ground", args=dict(mat="field%d" % k, slope=s), alpha=128)

    # temperate trees: tree_land.h draws temperate tree types 0..11 from all 19 sets 1576..1702
    # (7 sprites each: growing 0..2, grown 3, thinning 4, dying 5, dead 6). A Russian forest:
    # mostly birch, spruce, pine and aspen, some oak, poplar and lime, and two sets already in autumn
    # colours (a maple and an aspen: ~10 % of the forest); seeds make each set different.
    for n, (species, autumn) in enumerate(TREES):
        first = 1576 + 7 * n
        for stage in range(7):
            args = dict(species=species, stage=stage, seed=SEEDS.get(n, 11 + n), wood=True)
            if autumn:
                args["autumn"] = True
            add(first + stage, "terrain_trees", args=args)
    # the trees along town roads (road_land.h roadside trees, sprite 0x1212): a pruned avenue lime
    add(4626, "terrain_trees", args=dict(species="lime", stage=3, seed=25, street=True))


SEEDS = {7: 44, 11: 43, 12: 47, 14: 46, 18: 47}        # sets whose first seed grew a shape that the eye finds again and again
TREES = (("birch", 0), ("spruce", 0), ("pine", 0), ("spruce", 0), ("oak", 0), ("spruce", 0), ("birch", 0),
         ("aspen", 0), ("pine", 0), ("poplar", 0), ("lime", 0), ("maple", 1), ("birch", 0), ("pine", 0),
         ("aspen", 1), ("birch", 0), ("spruce", 0), ("oak", 0), ("aspen", 0))
