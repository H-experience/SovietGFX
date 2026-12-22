"""Real trees inside building models: place(x, y, species, h=...) plants the same tree the landscape uses
(models/terrain_trees.py for temperate species, models/climate_trees.py for the others), so trees in parks,
yards and around industries match the forests next to them. Use this instead of ball-and-stick trees."""
import bpy
from mathutils import Matrix
from models import terrain_trees, climate_trees


def place(x, y, species="birch", h=None, stage=3, seed=1, snow=False):
    """A tree standing at (x, y); h scales it to that height in metres (None: the species' own size)."""
    before = set(bpy.data.objects)
    if species in terrain_trees.SIZE:
        terrain_trees.build(species=species, stage=stage, seed=seed)
    else:
        climate_trees.build(species=species, stage=stage, seed=seed, snow=snow)
    new = [o for o in bpy.data.objects if o not in before]
    s = 1.0
    if h:
        top = max((o.matrix_world @ __import__("mathutils").Vector(c)).z for o in new for c in o.bound_box)
        s = h / top if top > 0 else 1.0
    m = Matrix.Translation((x, y, 0.0)) @ Matrix.Scale(s, 4)
    for o in new:
        o.matrix_world = m @ o.matrix_world
    return new
