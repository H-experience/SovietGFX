"""Shore and water-edge sprites are not modelled in Blender: tools/sgfx/water_gen.py paints them
(terrain_gen's periodic textures on OpenTTD's slope geometry, animated water palette indices).
Rendering such a job in Blender gives nothing; never run render.py / palettize.py on these ids."""


def build(**kw):
    print("water_painted: painted by tools/sgfx/water_gen.py, not by render.py")
