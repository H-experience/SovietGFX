"""Ground tiles are not modelled in Blender: tools/sgfx/terrain_gen.py paints them (periodic
textures on OpenTTD's exact slope geometry). Rendering such a job in Blender gives nothing."""


def build(**kw):
    print("terrain_ground: painted by tools/sgfx/terrain_gen.py, not by render.py")
