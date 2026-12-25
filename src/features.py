"""جدول نموذج الأسعار. كل ميزة في سطر الشهر t محسوبة من الشهر t وما قبله فقط."""
import numpy as np
import pandas as pd

from . import config as c
from . import prices

NUMERIC = ["lag1", "lag3", "lag12", "country1", "country3", "fx1", "fx3", "fuel1", "fuel3", "sin", "cos"]
CATEGORICAL = ["gov", "commodity"]
GROUPS = {          # تجميع الميزات في عوامل مفهومة لبطاقة التفسير
    "تغيّر أسعار السلعة في الأشهر السابقة": ["lag1", "lag3", "lag12", "country1", "country3"],
    "تغيّر سعر الصرف السابق": ["fx1", "fx3"],
    "تغيّر سعر الوقود السابق": ["fuel1", "fuel3"],
    "الشهر من السنة": ["sin", "cos"],
    "المحافظة": ["gov"],
    "السلعة": ["commodity"],
}


def build(d):
    """d: ناتج prices.load. لا يُضاف الهدف هنا، حتى تبقى الميزات منفصلة عن المستقبل."""
    ch = {k: prices.changes(d, k) for k in (1, 3, 12)}
    idx = prices.governorate_prices(d[d.commodity != "fuel"]).index
    X = pd.DataFrame(index=idx)
    for k in (1, 3, 12):
        X[f"lag{k}"] = ch[k]
    X = X.reset_index()
    fx = np.log(prices.exchange_rate(d))
    fx = fx.reindex(pd.period_range(fx.index.min(), fx.index.max(), freq="M"))
    for k in (1, 3):
        nat = ch[k].groupby(["commodity", "month"]).median()
        X[f"country{k}"] = nat.reindex(pd.MultiIndex.from_frame(X[["commodity", "month"]])).to_numpy()
        X[f"fx{k}"] = X.month.map(fx - fx.shift(k)).astype(float)
        fuel = ch[k].loc["fuel"]
        X[f"fuel{k}"] = fuel.reindex(pd.MultiIndex.from_frame(X[["gov", "month"]])).to_numpy()
    X["sin"] = np.sin(2 * np.pi * X.month.dt.month / 12)
    X["cos"] = np.cos(2 * np.pi * X.month.dt.month / 12)
    return X


def add_target(X, d, h):
    """الهدف: تغيّر لوغاريتم السعر من الشهر t إلى الشهر t+h."""
    y = prices.changes(d, h).rename("y").reset_index()
    y["month"] = y.month - h
    return X.merge(y, on=["commodity", "gov", "month"], how="inner")
