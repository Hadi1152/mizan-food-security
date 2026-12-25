"""بيانات القمح السورية."""
import pandas as pd

from . import config as c


def load():
    d = pd.read_csv(c.WHEAT_FILE)
    d = d[(d.iso3 == "SYR") & (d.crop == "Wheat")].sort_values("year").set_index("year")
    return d[["yield_t_per_ha", "area_harvested_ha", "production_t"]]
