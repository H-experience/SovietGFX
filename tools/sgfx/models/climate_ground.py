"""Ground tiles are not modelled in Blender: tools/sgfx/climate_terrain.py paints them with terrain_gen.py (periodic
textures on OpenTTD's exact slope geometry). Rendering such a job in Blender gives nothing."""


def build(**kw):
    print("climate_ground: painted by tools/sgfx/climate_terrain.py, not by render.py")
