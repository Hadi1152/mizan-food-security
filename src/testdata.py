"""اختبار النماذج على ملف جديد. لا يتدرب أي نموذج هنا: نقرأ الملف وننظفه ونتوقع ونقارن.

يقبل نوعين، ويتعرف عليهما من أسماء الأعمدة:
- الأسعار بصيغة WFP: date وadmin1 وmarket وcommodity وprice (والباقي اختياري).
- مواسم القمح: season والأمطار والحرارة، مع yield إن كانت معروفة.

إنشاء ملفي المثال: python -m src.testdata
"""
import io
import pickle

import numpy as np
import pandas as pd

from . import climate, features, models, prices, reality, wheat
from . import config as c
from .validate import scores

OK = "صالح"
NAIVE, MEAN = "التوقع الساذج (لا تغيّر)", "المتوسط التاريخي للتغيّر"
PRICE_NEED = ["date", "admin1", "commodity", "price"]
PRICE_SAMPLE, WHEAT_SAMPLE = c.SAMPLES / "prices_2025_2026.csv", c.SAMPLES / "wheat_2011_2025.csv"


class BadFile(ValueError):
    """خطأ في الملف نعرض نصه للمستخدم كما هو."""


def read_csv(raw):
    for encoding in ("utf-8-sig", "cp1256"):        # Excel العربي قد يحفظ بترميز cp1256
        try:
            text = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise BadFile("تعذّرت قراءة نص الملف. احفظه من Excel بصيغة CSV UTF-8 ثم أعد رفعه.")
    if not text.strip():
        raise BadFile("الملف فارغ.")
    first = text.lstrip().splitlines()[0]
    try:
        d = pd.read_csv(io.StringIO(text), sep=max(",;\t", key=first.count), low_memory=False)
    except (pd.errors.ParserError, pd.errors.EmptyDataError) as e:
        raise BadFile("تعذّرت قراءة الملف كجدول CSV. تأكد أن الأعمدة مفصولة بفواصل.") from e
    d.columns = [str(x).strip().lower() for x in d.columns]
    if d.columns.duplicated().any():
        raise BadFile("في الملف عمودان بالاسم نفسه: " + "، ".join(d.columns[d.columns.duplicated()].unique()))
    # بعض ملفات HDX فيها سطر وسوم (#date) تحت العناوين
    if len(d) and str(d.iloc[0, 0]).startswith("#"):
        d = d.iloc[1:].reset_index(drop=True)
    if d.empty:
        raise BadFile("الملف فيه أسماء أعمدة فقط، ولا يحتوي على أي سطر.")
    return d


def kind(d):
    if "commodity" in d or "price" in d:
        return "prices"
    if "season" in d or "rain" in d or "rain_autumn" in d:
        return "wheat"
    raise BadFile("لم أتعرف على نوع الملف. ملف الأسعار يحتاج الأعمدة date وadmin1 وcommodity وprice، "
                  "وملف القمح يحتاج season وrain_autumn وrain_winter وrain_spring وtemp وspring_max.")


def number(s):
    return pd.to_numeric(s.astype(str).str.replace(",", "", regex=False).str.strip(), errors="coerce")


# ------------------------------------------------------------------ الأسعار
def names(table):
    """يقبل الاسم الإنكليزي أو العربي أو المختصر، بأي حالة أحرف."""
    return {str(x).strip().lower(): key for key, options in table.items() for x in (key, *options)}


GOVS = names({k: v for k, v in c.GOVERNORATES.items()})
GOODS = names({k: (v["wfp"], v["ar"]) for k, v in c.COMMODITIES.items()} | {"fuel": (c.FUEL,)})


def history():
    return prices.unify_currency(prices.load())


def clean_prices(raw, past):
    """يعيد (الجدول النظيف، حالة كل سطر في الملف، ملاحظات)."""
    missing = [x for x in PRICE_NEED if x not in raw]
    if missing:
        raise BadFile("ملف الأسعار ينقصه: " + "، ".join(missing))
    d = pd.DataFrame({"month": pd.to_datetime(raw.date, errors="coerce", format="mixed").dt.to_period("M"),
                      "gov": raw.admin1.astype(str).str.strip().str.lower().map(GOVS),
                      "commodity": raw.commodity.astype(str).str.strip().str.lower().map(GOODS), "price": number(raw.price)})
    d["usdprice"] = number(raw.usdprice) if "usdprice" in raw else np.nan
    notes = []
    if "market_id" in raw:
        d["market_id"] = number(raw.market_id)
    elif "market" in raw:
        ids = pd.read_csv(c.WFP_FILE, usecols=["market", "market_id"]).drop_duplicates("market")
        known = dict(zip(ids.market.str.lower(), ids.market_id))
        d["market_id"] = raw.market.astype(str).str.strip().str.lower().map(known)
        new = d.market_id.isna()
        d.loc[new, "market_id"] = -1.0 - pd.factorize(raw.market[new].astype(str).str.lower())[0]
    else:
        d["market_id"] = -1.0 - d.gov.map({k: i for i, k in enumerate(c.GOVERNORATES)})
        notes.append("الملف بلا عمود market، فاعتبرنا كل محافظة سوقًا واحدة. التغيّرات السابقة تُحسب من الملف وحده.")
    status = pd.Series(OK, index=raw.index)
    retail = raw.pricetype.astype(str).str.lower().eq("retail") if "pricetype" in raw else pd.Series(True, index=raw.index)
    key = ["month", "gov", "market_id", "commodity"]
    for bad, text in ((d.duplicated(key), "مكرر"), (~retail, "سعر جملة، لا نستعمله"), (d.commodity.isna(), "سلعة خارج النموذج"),
                      (d.gov.isna(), "محافظة غير معروفة"), (d.market_id.isna(), "رقم السوق مفقود"),
                      (~(d.price > 0), "السعر مفقود أو غير صالح"), (d.month.isna(), "التاريخ غير مفهوم")):
        status[bad.to_numpy()] = text
    # المكرر يُحسب بين الأسطر الصالحة وحدها
    good = d[status.isin([OK, "مكرر"])]
    again = good.duplicated(key)
    status[good.index] = np.where(again, "مكرر", OK)
    d = d[status == OK].copy()
    if d.empty:
        raise BadFile("لا يوجد في الملف أي سطر صالح. تأكد من أسماء المحافظات والسلع، وأن السعر رقم أكبر من الصفر.")
    ratio = currency_ratio(d, past)
    if ratio and 30 < ratio < 300:
        d["price"] /= 100
        notes.append(f"أسعار الملف أكبر من أسعارنا بنحو {ratio:.0f} مرة، فهي بالليرة القديمة. قسمناها على 100 لتصبح بالليرة الجديدة.")
    return d, status, notes


def currency_ratio(d, past):
    """نسبة أسعار الملف إلى أسعارنا: في الأشهر نفسها إن وُجدت، وإلا فمن أقرب شهر سابق."""
    a = d.groupby(["commodity", "gov", "month"]).price.median()
    b = past.groupby(["commodity", "gov", "month"]).price.median()
    both = pd.concat([a, b], axis=1, join="inner")
    if len(both):
        return float((both.iloc[:, 0] / both.iloc[:, 1]).median())
    first = d.month.min()
    before = past[past.month <= first]
    if before.empty:
        return None
    a, b = d[d.month == first], before[before.month == before.month.max()]
    return float((a.groupby("commodity").price.median() / b.groupby("commodity").price.median()).median())


def flag_outliers(d):
    """سعر يبعد عن وسيط السلعة في شهرها أكثر من خمسة أضعاف. ننبّه إليه ولا نحذفه."""
    r = d.price / d.groupby(["commodity", "month"]).price.transform("median")
    return d.index[(r > 5) | (r < .2)]


def predict_prices(d, past):
    """حالة لكل سلعة ومحافظة وشهر هدف موجود في الملف. الأشهر السابقة لبداية الملف تأتي من بياناتنا للميزات فقط."""
    key = ["month", "gov", "market_id", "commodity"]
    old = past.merge(d[key], on=key, how="left", indicator=True)
    full = pd.concat([old[old._merge == "left_only"].drop(columns="_merge"), d], ignore_index=True)
    X = features.build(full)
    level = prices.governorate_prices(full)
    inside = pd.MultiIndex.from_frame(d[["commodity", "gov", "month"]].drop_duplicates())
    span = (d.month.max() - d.month.min()).n
    split, out = pd.Period(c.PRICE_TEST_START), {}
    for h in c.HORIZONS:
        T = features.add_target(X, full, h)
        at = lambda k: pd.MultiIndex.from_arrays([T.commodity, T.gov, T.month + k])
        keep = at(h).isin(inside)
        if span >= h:                       # الملف طويل بما يكفي: نبدأ من أشهره وحدها
            keep &= at(0).isin(inside)
        T = T[keep].sort_values(["month", "commodity", "gov"], kind="stable").reset_index(drop=True)
        if T.empty:
            continue
        with open(c.MODELS / f"price_test_h{h}.pkl", "rb") as fh:
            m = pickle.load(fh)
        p = {NAIVE: np.zeros(len(T)), MEAN: np.full(len(T), m["mean"])} | {k: v.predict(T) for k, v in m["models"].items()}
        best = p[m["chosen"]]
        now = level.reindex(at(0)).to_numpy()
        lo, hi = (best + T.commodity.map(m["bands"][q]).to_numpy() for q in m["bands"].columns)
        out[h] = {"chosen": m["chosen"], "y": T.y.to_numpy(), "pred": p, "seen": (T.month + h < split).to_numpy(), "cases": pd.DataFrame({
            "month": T.month.astype(str), "target": (T.month + h).astype(str), "gov": T.gov, "commodity": T.commodity, "now": now,
            "later": level.reindex(at(h)).to_numpy(), "guess": now * np.exp(best), "low": now * np.exp(lo), "high": now * np.exp(hi),
            "actual": np.expm1(T.y.to_numpy()) * 100, "predicted": np.expm1(best) * 100, "inside": (T.y >= lo) & (T.y <= hi)})}
    if not out:
        raise BadFile("لا نستطيع اختبار التوقع على هذا الملف: لم أجد سوقًا لها سعر في شهر من الملف وسعر آخر قبله بشهر أو بثلاثة أشهر.")
    return out


# ------------------------------------------------------------------ القمح
WEATHER = ["rain_autumn", "rain_winter", "rain_spring", "temp", "spring_max"]
LIMITS = {"rain": (0, 3000), "rain_autumn": (0, 1500), "rain_winter": (0, 1500), "rain_spring": (0, 1500), "temp": (-10, 40),
          "spring_max": (0, 60), "prev": (0, 15), "yield": (0, 15)}


def predict_wheat(raw):
    """يعيد (جدول المواسم مع التوقع، حالة كل سطر، ملاحظات، حزمة النماذج)."""
    d = raw.rename(columns={"year": "season", "prev_yield": "prev", "yield_t_per_ha": "yield"})
    notes = []
    if "rain" not in d and {"rain_autumn", "rain_winter", "rain_spring"} <= set(d):
        d["rain"] = number(d.rain_autumn) + number(d.rain_winter) + number(d.rain_spring)
    need = ["season", *(x for x in models.WHEAT_FEATURES if x not in ("prev", "year"))]
    missing = [x for x in need if x not in d]
    if missing:
        raise BadFile("ملف القمح ينقصه: " + "، ".join(missing))
    for x in ("prev", "yield"):
        if x not in d:
            d[x] = np.nan
    d = d[[*need, "prev", "yield"]].apply(number)
    seasons = d.season.where(d.season % 1 == 0)
    told = wheat.load().yield_t_per_ha          # إنتاجية السنة السابقة كانت معروفة قبل الموسم
    gap = d.prev.isna()
    d.loc[gap, "prev"] = (seasons[gap] - 1).map(d.dropna(subset=["yield"]).drop_duplicates("season").set_index("season")["yield"]).fillna((seasons[gap] - 1).map(told))
    if gap.any():
        notes.append(f"أكملنا إنتاجية السنة السابقة في {int((gap & d.prev.notna()).sum())} من الأسطر، من الملف نفسه أو من سجل FAOSTAT.")
    status = pd.Series(OK, index=d.index)
    status[d.season.duplicated().to_numpy()] = "موسم مكرر"
    status[d.prev.isna().to_numpy()] = "إنتاجية السنة السابقة مفقودة"
    for x, (lo, hi) in ((k, v) for k, v in LIMITS.items() if k in d):
        status[((d[x] < lo) | (d[x] > hi)).to_numpy()] = f"قيمة غير منطقية في {x}"
    status[d[need].isna().any(axis=1).to_numpy()] = "قيمة مفقودة"
    status[seasons.isna().to_numpy()] = "الموسم غير مفهوم"
    d = d[status == OK].astype({"season": int}).sort_values("season")
    if d.empty:
        raise BadFile("لا يوجد في الملف أي موسم صالح. راجع الأسباب: " + "، ".join(status.value_counts().index))
    with open(c.MODELS / "wheat_test_yield.pkl", "rb") as fh:
        m = pickle.load(fh)
    X = d.assign(year=d.season)
    p = {reality.MEAN: np.full(len(X), m["mean"]), reality.PREV: X.prev.to_numpy()} | {k: pipe.predict(X[cols]) for k, (cols, pipe) in m["models"].items()}
    cols, pipe = m["models"][m["chosen"]]
    push = None                                 # كم أضافت ميزة السنة وحدها إلى التوقع، مقارنةً بمتوسط سنوات التدريب
    if "year" in cols and hasattr(pipe[-1], "coef_") and len(pipe) == 2:
        i, last = cols.index("year"), ~d["yield"].isna().to_numpy()
        if last.any():
            push = float((pipe[0].transform(X[cols])[:, i] * pipe[-1].coef_[i])[last].mean())
    lo, hi = m["bands"][m["chosen"]]
    d["predicted"] = p[m["chosen"]]
    d["low"], d["high"] = (d.predicted + lo).clip(lower=0), d.predicted + hi
    d["inside"] = (d["yield"] >= d.low) & (d["yield"] <= d.high)
    return d, status, notes, {"chosen": m["chosen"], "y": d["yield"].to_numpy(), "pred": p, "seen": (d.season < c.WHEAT_TEST_START).to_numpy(), "year_push": push}


# ------------------------------------------------------------------ التقييم
def table(r, keep):
    """مقاييس كل نموذج على الحالات المختارة. خط الأساس هو أول توقع. R² يحتاج حالتين على الأقل."""
    keep = keep & ~np.isnan(r["y"])
    if keep.sum() < 2:
        return {}
    y, base = r["y"][keep], next(iter(r["pred"].values()))[keep]
    return {k: scores(y, p[keep], base) for k, p in r["pred"].items()}


def make_samples():
    c.SAMPLES.mkdir(parents=True, exist_ok=True)
    raw = pd.read_csv(c.WFP_FILE, low_memory=False)
    months, last = raw.date.str[:7], str(prices.load().month.max())
    keep = (months >= c.PRICE_TEST_START) & (months <= last) & (raw.pricetype == "Retail") & raw.commodity.isin(prices.NAMES)
    raw[keep][["date", "admin1", "market", "market_id", "commodity", "unit", "pricetype", "price", "usdprice"]].to_csv(PRICE_SAMPLE, index=False, encoding="utf-8")
    s = climate.seasons().loc[c.WHEAT_TEST_START:2025, ["rain", *WEATHER]].round(2)
    y = wheat.load().yield_t_per_ha
    s["prev_yield"], s["yield"] = y.shift(1).reindex(s.index), y.reindex(s.index)
    s.loc[2025, "prev_yield"] = y.loc[2024]
    s.round(4).rename_axis("season").to_csv(WHEAT_SAMPLE, encoding="utf-8")


if __name__ == "__main__":
    make_samples()
