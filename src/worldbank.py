"""أسعار البنك الدولي (Real Time Food Prices): المرصود منفصل عن المقدَّر. بالليرة القديمة."""
import numpy as np
import pandas as pd

from . import config as c

COLUMNS = {"wheat_flour": "flour", "bread": "bread", "rice": "rice", "sugar": "sugar", "oil": "oil"}


def load():
    """سطر لكل سوق وسلعة وشهر. observed فارغ إذا لم يُرصد السعر، وestimate موجود دائمًا."""
    d = pd.read_csv(c.WB_FILE)
    d = d[d.adm1_name != "Market Average"]          # متوسط وطني يضعه المصدر مع الأسواق، وليس سوقًا
    d["month"] = pd.PeriodIndex(d.DATES, freq="M")
    parts = [d[["geo_id", "month"]].assign(adm=d.adm1_name, commodity=k, observed=d[col], estimate=d["c_" + col],
                                           fx=d.c_exchange_rate_unofficial) for col, k in COLUMNS.items()]
    return pd.concat(parts, ignore_index=True)


def exchange_rate(d):
    """وسيط سعر الصرف غير الرسمي بين الأسواق لكل شهر."""
    return d.groupby("month").fx.median()


def changes(d, h):
    """تغيّر لوغاريتم السعر خلال h شهر في السوق نفسه: مرصودًا ومقدَّرًا، مع تغيّر الصرف في الفترة نفسها."""
    old = d.assign(month=d.month + h)
    m = d.merge(old, on=["geo_id", "commodity", "month"], suffixes=("", "_old"))
    out = m[["geo_id", "commodity", "month"]].copy()
    with np.errstate(all="ignore"):
        out["observed"] = np.log(m.observed / m.observed_old)
        out["estimate"] = np.log(m.estimate / m.estimate_old).replace([np.inf, -np.inf], np.nan)
    out["measured"] = m.observed.notna() & m.observed_old.notna()
    out["guessed"] = m.observed.isna() & m.observed_old.isna()
    fx = np.log(exchange_rate(d))
    out["fx"] = out.month.map(fx - fx.shift(h)).astype(float)
    return out
