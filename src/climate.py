"""تجميع المناخ بحسب الموسم الزراعي: من تشرين الأول إلى أيار، ويُسمّى الموسم بسنة حصاده."""
import pandas as pd

from . import config as c

SEASON = [10, 11, 12, 1, 2, 3, 4, 5]


def read_station(name):
    path = c.RAW / f"power_daily_{name}.csv"
    lines = path.read_text().splitlines()
    skip = next(i for i, l in enumerate(lines) if "END HEADER" in l) + 1
    d = pd.read_csv(path, skiprows=skip, na_values=[-999])
    d.index = pd.to_datetime(d.YEAR.astype(str) + d.DOY.astype(str).str.zfill(3), format="%Y%j")
    return d[["PRECTOTCORR", "T2M", "T2M_MAX"]]


def station_season(name):
    """ميزات كل موسم في نقطة واحدة. وحدة الهطول في المصدر مم/يوم، فمجموع الأيام يعطي مم."""
    d = read_station(name)
    d = d[d.index.month.isin(SEASON)].copy()
    d["season"] = d.index.year + (d.index.month >= 10)
    d["part"] = d.index.month.map({10: "autumn", 11: "autumn", 12: "winter", 1: "winter",
                                   2: "winter", 3: "spring", 4: "spring", 5: "spring"})
    g = d.groupby("season")
    f = d.pivot_table(index="season", columns="part", values="PRECTOTCORR", aggfunc="sum").add_prefix("rain_")
    f["rain"] = g.PRECTOTCORR.sum()
    f["temp"] = g.T2M.mean()
    f["spring_max"] = d[d.part == "spring"].groupby("season").T2M_MAX.max()
    return f[g.PRECTOTCORR.count() >= 242]      # الموسم الكامل 243 أو 244 يومًا


def seasons():
    """متوسط النقاط الخمس لكل موسم."""
    return pd.concat([station_season(n) for n in c.STATIONS]).groupby(level=0).mean()
