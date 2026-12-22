"""More Soviet town buildings (the rest of the temperate houses). build(kind=..., stage=1|2|3, **options)."""
import kit
from kit import box, cyl, cone, gable, hip, mat, windows, bands

KINDS = {}


def build(kind, **kw):
    KINDS[kind](**kw)
