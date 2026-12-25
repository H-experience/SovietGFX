"""climate jobs: terrain (imported by jobs_climates.py).

Ground (model "climate_ground") is painted by tools/sgfx/climate_terrain.py, not rendered:
    .venv/bin/python tools/sgfx/climate_terrain.py [ID|MATERIAL ...]
Trees (models climate_trees*) are rendered with tools/sgfx/render.sh, then
    .venv/bin/python tools/sgfx/terrain_gen.py --remap ID ...
"""
from climate_pnml import ARCTIC, TROPIC


def ground_set(add, first, mat, test, count=19):
    for k in range(count):
        add(first + k, "climate_ground", test=test, args=dict(mat=mat, slope=k), alpha=128)


def climate_ground(add, off, p):
    """The ground a climate grf replaces: 3943..4041 (grass growth, grass, rough, rocks), and the second set of rocky land,
    4042..4060, which it doesn't: climate_pnml.py puts that into the extra grf."""
    ground_set(add, off + 3943, p + "bare1", True)
    ground_set(add, off + 3962, p + "bare2", True)
    ground_set(add, off + 3981, p + "grass", True)
    ground_set(add, off + 4000, p + "rough0", True)
    for i in range(4):
        add(off + 4019 + i, "climate_ground", test=True, args=dict(mat=p + "rough%d" % (i + 1), slope=0), alpha=128)
    ground_set(add, off + 4023, p + "rocks", True)
    ground_set(add, off + 4042, p + "rocksb", True)


def add_jobs(add):
    climate_ground(add, ARCTIC, "a_")
    climate_ground(add, TROPIC, "t_")
    for d in range(4):
        # 4493..4568: snow 1/4 .. 4/4 in the base grf (sub-arctic); the tropic grf's desert
        ground_set(add, 4493 + 19 * d, "snow%d" % d, False)
        ground_set(add, TROPIC + 4493 + 19 * d, "desert%d" % d, True)

    # the only field fence of these two climates (terrain_fences.py). It is not in the climate grfs: climate_pnml.BY_ACTION_A
    for off, kind in ((ARCTIC, "wire_north"), (TROPIC, "wire_south")):
        for piece in range(6):
            add(off + 4102 + piece, "terrain_fences", test=True, args=dict(kind=kind, piece=piece, seed=3))

    # trees (tree_land.h): sub-arctic types use sets 1709..1758, on snow (density >= 2) the
    # snowy sets 56 sprites further on; sub-tropical rainforest / cactus / normal types use 1821..1946.
    for n, (species, seed) in enumerate(ARCTIC_TREES):
        for stage in range(7):
            args = dict(species=species, stage=stage, seed=seed, wood=True)
            if n in ARCTIC_AUTUMN:                  # a golden larch: some autumn colour in the taiga
                args["autumn"] = True
            add(1709 + 7 * n + stage, "climate_trees", args=args)
            add(1765 + 7 * n + stage, "climate_trees", args=dict(species=species, stage=stage, seed=seed, snow=True, wood=True))
    for n, (species, seed) in enumerate(TROPIC_TREES):
        for stage in range(7):
            add(1821 + 7 * n + stage, "climate_trees", args=dict(species=species, stage=stage, seed=seed, wood=True))
    # town roadside trees (one sprite each, the grown tree): a narrow young spruce with a pale bloom, no snow
    # in the north (the one sprite stands in every street, snowy or not), a poplar in the south
    add(ARCTIC + 4626, "climate_trees", test=True, args=dict(species="sib_spruce", stage=3, seed=71, snow=True, street=True))
    add(TROPIC + 4626, "climate_trees", test=True, args=dict(species="poplar_pyr", stage=3, seed=2, street=True))


ARCTIC_TREES = (("sib_spruce", 1), ("birch", 2), ("larch", 3), ("sib_spruce", 4), ("larch", 5),
                ("sib_pine", 6), ("sib_spruce", 7), ("birch", 49))
ARCTIC_AUTUMN = (4,)        # set 4 (the second larch) is golden in summer
# 1821.. 18 sets: 1821 1828 (normal), 1835 1842 1849 1856 (rainforest; 1835 also normal), 1863 1870
# (both), 1877 (rainforest), 1884 1891 (normal), 1898 (rainforest), 1905 (normal), 1912 1919 (cactus:
# desert), 1926 (rainforest), 1933 1940 (both)
TROPIC_TREES = (("pistachio", 1), ("juniper", 2), ("mulberry", 3), ("chinar", 4), ("oleaster", 5),
                ("tamarisk", 6), ("apricot", 7), ("poplar_pyr", 8), ("walnut", 9), ("poplar_pyr", 10),
                ("karagach", 11), ("poplar_pyr", 12), ("tamarisk", 13), ("saxaul", 14), ("camelthorn", 15),
                ("turanga", 16), ("willow", 17), ("karagach", 18))
