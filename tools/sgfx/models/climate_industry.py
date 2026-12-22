"""Industries of the sub-arctic and sub-tropical climates (job model "climate_industry").

build(kind=..., stage=0..3, part=(px, py), dx=, dy=, **options): climate kinds (registered with
ckind in climate_industry_common) are clipped at the ground-sprite edges and snowed on;
master's temperate kinds (models.industry) work here unchanged.
"""
import models.industry                    # noqa: F401  (master's kinds)
import models.climate_industry_arctic     # noqa: F401
import models.climate_industry_shared     # noqa: F401
import models.climate_industry_tropic     # noqa: F401
from models.climate_industry_common import build   # noqa: F401
