"""تنظيف أسعار WFP وتجميعها شهريًا لكل محافظة وسلعة، بالليرة الجديدة."""
import numpy as np
import pandas as pd

from . import config as c

ADMIN = {wfp: key for key, (wfp, _) in c.GOVERNORATES.items()}
NAMES = {v["wfp"]: k for k, v in c.COMMODITIES.items()} | {c.FUEL: "fuel"}


def load():
    """سطر لكل سوق وسلعة وشهر. يستبعد الشهر الأخير إذا لم تكتمل أسواقه."""
    d = pd.read_csv(c.WFP_FILE, low_memory=False)
    d = d[(d.pricetype == "Retail") & d.commodity.isin(NAMES)].copy()
    d["commodity"] = d.commodity.map(NAMES)
    d["gov"] = d.admin1.map(ADMIN)
    d["month"] = pd.PeriodIndex(d.date, freq="M")
    d["price"] = d.price.astype(float)
    d["usdprice"] = d.usdprice.astype(float)
    n = d[d.commodity != "fuel"].groupby("month").market_id.nunique()
    last = max(m for m in n.index if n[m] >= 0.5 * n.tail(12).max())
    return d.loc[d.month <= last, ["month", "gov", "market_id", "commodity", "price", "usdprice", "priceflag"]]


def currency_jump(d):
    """نسبة وسيط الأسعار بين كانون الأول 2025 وكانون الثاني 2026 لكل سلعة.
    لو كانت السلسلة بعملتين لظهرت نسبة قريبة من 0.01 بعد حذف الصفرين."""
    p = d.pivot_table(index="month", columns="commodity", values="price", aggfunc="median")
    return (p.loc["2026-01"] / p.loc["2025-12"]).round(3).to_dict()


def unify_currency(d):
    """توحيد العملة على الليرة الجديدة. المصدر الحالي موحّد أصلًا، فالدالة تتحقق
    ولا تقسم على 100 إلا إذا وجدت القفزة فعلًا (مثل نسخة قديمة من الملف)."""
    if np.median(list(currency_jump(d).values())) < 0.05:
        d = d.copy()
        d.loc[d.month < pd.Period("2026-01"), "price"] /= 100
    return d


def is_rounded(month):
    return pd.Period(c.ROUNDED[0]) <= month <= pd.Period(c.ROUNDED[1])


def governorate_prices(d):
    """وسيط أسعار أسواق المحافظة: هو السعر المعروض في الواجهة."""
    return d.groupby(["commodity", "gov", "month"]).price.median()


def changes(d, lag):
    """تغيّر لوغاريتم السعر بين الشهر t-lag والشهر t: وسيط الأسواق المرصودة في الشهرين معًا،
    حتى لا يظهر تغيّر سببه دخول سوق أو خروجها."""
    a = d.loc[~d.month.map(is_rounded), ["commodity", "gov", "market_id", "month", "price"]]
    b = a.assign(month=a.month + lag)
    m = a.merge(b, on=["commodity", "gov", "market_id", "month"], suffixes=("", "_old"))
    m["change"] = np.log(m.price / m.price_old)
    return m.groupby(["commodity", "gov", "month"]).change.median()


def exchange_rate(d):
    """سعر الصرف الذي استخدمه WFP نفسه للتحويل إلى الدولار: السعر ÷ السعر بالدولار."""
    x = d[(d.price > 1) & (d.usdprice > 0)]
    return (x.price / x.usdprice).groupby(x.month).median()
