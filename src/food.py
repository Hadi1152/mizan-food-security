"""أرقام صفحتي «أسعار الغذاء» و«عن المشروع»: الأسعار بالدولار، والتغطية، والتقديرات، وبطاقة كل مصدر."""
import numpy as np
import pandas as pd

from . import climate, prices, wheat, worldbank
from . import config as c
from . import progress as cmd


def estimates(level):
    """تقديرات البنك الدولي للأشهر التي لا يوجد فيها سعر مرصود، محوّلة إلى الليرة الجديدة."""
    wb = worldbank.load()
    wb["gov"] = wb.adm.map(prices.ADMIN)
    e = wb[wb.gov.notna()].groupby(["commodity", "gov", "month"]).estimate.median() / 100
    e = e[~e.index.isin(level.index)]
    return {k: {g: {str(m): round(float(v), 3) for m, v in e[k, g].items()} if (k, g) in e.index.droplevel(2) else {}
                for g in c.GOVERNORATES} for k in c.COMMODITIES}


def run(d):
    q = d[d.commodity != "fuel"]
    level = prices.governorate_prices(q)
    fx = prices.exchange_rate(d)
    last = d.month.max()
    markets = q[q.month == last].groupby(["commodity", "gov"]).market_id.nunique()
    national = q.groupby(["commodity", "month"]).price.median()
    cmd.act("Food prices", "medians, exchange rates and coverage")
    cmd.info(f"Food prices: {len(q):,} rows, {q.market_id.nunique()} markets, last full month {last}")
    return {"fx": {str(m): float(v) for m, v in fx.items()},
            "national": {k: {str(m): float(v) for m, v in national[k].items()} for k in c.COMMODITIES},
            "markets": {k: {g: int(markets.get((k, g), 0)) for g in c.GOVERNORATES} for k in c.COMMODITIES},
            "estimates": estimates(level)}


def sources(d):
    """عدد السجلات والفترة لكل مصدر، من الملفات نفسها."""
    w, s, wb = wheat.load(), climate.read_station("hasaka"), worldbank.load()
    return {
        "wfp": {"rows": len(d), "markets": int(d.market_id.nunique()), "first": str(d.month.min()), "last": str(d.month.max())},
        "worldbank": {"rows": len(wb), "markets": int(wb.geo_id.nunique()), "first": str(wb.month.min()), "last": str(wb.month.max())},
        "wheat": {"rows": len(w), "first": str(w.index.min()), "last": str(w.index.max())},
        "power": {"rows": len(s) * len(c.STATIONS), "points": len(c.STATIONS),
                  "first": str(s.index.min().to_period("M")), "last": str(s.index.max().to_period("M"))},
    }
