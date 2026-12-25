"""يشغّل كل شيء ويكتب reports/results.json. التشغيل: python -m src.train"""
import json
import os
import pickle
import sys
import time
from datetime import datetime

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.linear_model import LinearRegression

from . import climate, compare, features, food, lab, models, prices, reality, traps, wheat
from . import progress as cmd
from . import config as c
from .validate import month_folds, scores

BAND = (0.10, 0.90)         # مدى التنبؤ 80%


# ------------------------------------------------------------------ الأسعار
def out_of_fold(pipe, T, h, tick=lambda: None):
    """توقعات لكل سطر من نموذج لم يرَ إلا ماضيه."""
    p = np.full(len(T), np.nan)
    for tr, te in month_folds(T.month, h):
        tick()
        p[te] = clone(pipe).fit(T.iloc[tr], T.y.iloc[tr]).predict(T.iloc[te])
    return p


def bands(T, oof):
    """مدى الخطأ لكل سلعة، من أخطاء التحقق الزمني."""
    r = (T.y - oof).dropna()
    return r.groupby(T.commodity).quantile(list(BAND)).unstack()


def explain(pipe, row, base):
    """إسهام كل عامل في التوقع مقارنةً بالسطر المتوسط. المجموع مع المتوسط = التوقع تمامًا."""
    prep, est = pipe[0], pipe[-1]
    names = prep.get_feature_names_out()
    parts = pd.Series((prep.transform(row)[0] - base) * est.coef_, index=names)
    out = {}
    for label, cols in features.GROUPS.items():
        out[label] = sum(v for n, v in parts.items() if n in cols or n.split("_")[0] in cols)
    return out


def train_prices():
    d = prices.unify_currency(prices.load())
    cmd.info(f"WFP prices: {len(d):,} rows, {d.market_id.nunique()} markets, {d.month.min()} to {d.month.max()}")
    cmd.info(f"Currency check: flour price 2026-01 / 2025-12 = {prices.currency_jump(d)['flour']:.2f}, one currency (new SYP)")
    cmd.warn(f"Rounded months {c.ROUNDED[0]} to {c.ROUNDED[1]} are excluded from training")
    X = features.build(d)
    last = d.month.max()
    split = pd.Period(c.PRICE_TEST_START)
    level = prices.governorate_prices(d[d.commodity != "fuel"])
    res = {"last_month": str(last), "test_start": str(split), "models": {}, "chosen": {}, "by_commodity": {},
           "coverage": {}, "currency_jump": prices.currency_jump(d), "rounded": c.ROUNDED,
           "markets_last": int(d[(d.month == last) & (d.commodity != "fuel")].market_id.nunique())}
    forecasts = {}
    for h in c.HORIZONS:
        T = features.add_target(X, d, h).sort_values("month", kind="stable").reset_index(drop=True)
        tr, te = T[T.month + h < split].reset_index(drop=True), T[T.month >= split]
        zero = np.zeros(len(te))
        table = {
            "التوقع الساذج (لا تغيّر)": scores(te.y, zero, zero),
            "المتوسط التاريخي للتغيّر": scores(te.y, np.full(len(te), tr.y.mean()), zero),
        }
        s = X.set_index(["commodity", "gov", "month"])[f"lag{h}"]       # تغيّر الفترة نفسها قبل سنة
        key = pd.MultiIndex.from_arrays([te.commodity, te.gov, te.month + h - 12])
        table["الفترة نفسها من السنة الماضية"] = scores(te.y, s.reindex(key).fillna(0).to_numpy(), zero)
        best, tested = None, {}
        cmd.info(f"{h}-month forecast: train {len(tr):,} rows before {split}, test {len(te):,} rows after it")
        for name, options in models.price_candidates().items():
            tried, fits = [], iter(range(1, 5 * len(options) + 1))
            cmd.run(name, f"{len(options)} settings x 5 time folds")
            for est in options:
                pipe = models.price_pipeline(est)
                oof = out_of_fold(pipe, tr, h, lambda: cmd.act(name, f"{h}-month forecast · alpha={getattr(est, 'alpha', 0)}",
                                                               next(fits), 5 * len(options)))
                tried.append((np.nanmean(np.abs(tr.y - oof)), pipe, oof))
            cv, pipe, oof = min(tried, key=lambda t: t[0])
            fitted = tested[name] = clone(pipe).fit(tr, tr.y)
            p = fitted.predict(te)
            table[name] = scores(te.y, p, zero) | {"cv_mae": cv, "alpha": getattr(pipe[-1], "alpha", None)}
            cmd.ok(name, f"CV_MAE={cv:.4f}  test_MAE={table[name]['mae']:.4f}  skill={table[name]['skill']:+.3f}")
            if best is None or cv < best[0]:
                best = (cv, name, pipe, oof, p)
        _, name, pipe, oof, p = best
        seen = ~np.isnan(oof)
        q = bands(tr, oof)
        # نماذج لم ترَ أي سعر منذ بداية الاختبار: تستعملها صفحة «اختبار بياناتك»
        with open(c.MODELS / f"price_test_h{h}.pkl", "wb") as fh:
            pickle.dump({"models": tested, "chosen": name, "mean": float(tr.y.mean()), "bands": q}, fh)
        lo, hi = p + te.commodity.map(q[BAND[0]]).to_numpy(), p + te.commodity.map(q[BAND[1]]).to_numpy()
        res["coverage"][h] = float(np.mean((te.y >= lo) & (te.y <= hi)))
        res["models"][h], res["chosen"][h] = table, name
        res["by_commodity"][h] = {k: scores(te.y[m], p[m], zero[m])
                                  for k in c.COMMODITIES for m in [(te.commodity == k).to_numpy()]}
        res.setdefault("cv_naive_mae", {})[h] = float(np.abs(tr.y[seen]).mean())
        cmd.info(f"Chosen by time CV: {name}, 80% interval covers {res['coverage'][h]:.0%} of the test")
        if table[name]["skill"] <= 0:
            cmd.warn(f"{name} does not beat the naive forecast at {h} month(s): skill={table[name]['skill']:+.3f}")

        # التوقع المعروض: النموذج المختار نفسه، يُعاد تدريبه على كل البيانات المتاحة
        final = clone(pipe).fit(T, T.y)
        q = bands(T, out_of_fold(pipe, T, h))
        with open(c.MODELS / f"price_h{h}.pkl", "wb") as fh:
            pickle.dump(final, fh)
        base = final[0].transform(T).mean(axis=0)
        mean = float(final.predict(T).mean())
        for k in c.COMMODITIES:
            for g in c.GOVERNORATES:
                rows = X[(X.commodity == k) & (X.gov == g) & (X.month == last)]
                if rows.empty:
                    continue
                y = float(final.predict(rows)[0])
                now = float(level[k, g, last])
                forecasts.setdefault(k, {}).setdefault(g, {})[h] = {
                    "change": y, "price": now * np.exp(y), "low": now * np.exp(y + q.loc[k, BAND[0]]),
                    "high": now * np.exp(y + q.loc[k, BAND[1]]), "mean": mean,
                    "factors": explain(final, rows, base)}
    month_change = X[X.month == last].set_index(["commodity", "gov"]).lag1
    res["series"] = {k: {g: {str(m): float(v) for m, v in level[k, g].items()} for g in c.GOVERNORATES}
                     for k in c.COMMODITIES}
    res["month_change"] = {k: {g: float(np.expm1(month_change[k, g])) for g in c.GOVERNORATES
                               if (k, g) in month_change.index and pd.notna(month_change[k, g])}
                           for k in c.COMMODITIES}
    known = X.dropna(subset=["lag1"])
    res["month_changes"] = {k: {g: {str(m): float(np.expm1(v)) for m, v in zip(q.month, q.lag1)} for g, q in known[known.commodity == k].groupby("gov")}
                            for k in c.COMMODITIES}         # للخريطة الزمنية
    res["basket_change"] = float(np.mean([v for a in res["month_change"].values() for v in a.values()]))
    res["forecast"] = forecasts
    return res


# ------------------------------------------------------------------ القمح
WEATHER = ["rain", "rain_autumn", "rain_winter", "rain_spring", "temp", "spring_max"]
PERIODS = {"كل المواسم": (1982, 2024), "1982–2010": (1982, 2010), "2011–2024": (2011, 2024)}


def correlation(x, y, rng):
    """معامل الارتباط مع فترة ثقة 95% بإعادة المعاينة (bootstrap)."""
    x, y = np.asarray(x), np.asarray(y)
    i = rng.integers(0, len(x), (5000, len(x)))
    a, b = x[i] - x[i].mean(1, keepdims=True), y[i] - y[i].mean(1, keepdims=True)
    r = (a * b).sum(1) / np.sqrt((a**2).sum(1) * (b**2).sum(1))
    lo, hi = np.nanquantile(r, [0.025, 0.975])
    return {"r": float(np.corrcoef(x, y)[0, 1]), "low": float(lo), "high": float(hi), "n": len(x)}


def train_wheat():
    w = wheat.load()
    w["production_mt"] = w.production_t / 1e6
    y = "yield_t_per_ha"
    # إعادة إنتاج القسم 4: السنة وحدها
    a, b = w[w.index <= 2010], w[w.index > 2010]
    m = LinearRegression().fit(a.index.to_numpy()[:, None], a[y])
    yr = {"r2_train": m.score(a.index.to_numpy()[:, None], a[y]), "r2_test": m.score(b.index.to_numpy()[:, None], b[y]),
          "slope": float(m.coef_[0]), "intercept": float(m.intercept_),
          "mae_test": float(np.abs(b[y] - m.predict(b.index.to_numpy()[:, None])).mean()),
          "mae_mean": float(np.abs(b[y] - a[y].mean()).mean())}

    s = climate.seasons()
    cmd.info(f"FAO wheat: {len(w)} years, NASA climate: {len(s)} seasons, last training season {c.WHEAT_LAST_TRAIN}")
    frozen, tables, errors, J = {}, {}, {}, {}
    for target in reality.TARGETS:
        J[target] = reality.table_for(s, w, target)
        cmd.run(f"Wheat {target}", f"expanding window, {len(J[target]) - c.WHEAT_MIN_TRAIN} unseen seasons x 6 models")
        tables[target], errors[target] = reality.walk_forward(J[target], f"Wheat {target}")
        frozen[target] = reality.freeze(J[target], errors[target], tables[target], c.MODELS / f"wheat_{target}.pkl")
        k = frozen[target]["chosen"]
        cmd.ok(k, f"wheat {target}  MAE={tables[target][k]['mae']:.3f}  skill={tables[target][k]['skill']:+.3f}")
    table = tables["yield"]
    J = J["yield"]
    # نموذج ثانٍ لصفحة «اختبار بياناتك»: اختيار وتدريب على ما قبل 2011 فقط، فتبقى المواسم التالية اختبارًا نظيفًا
    old = J.loc[:c.WHEAT_TEST_START - 1]
    past, err = reality.walk_forward(old, "Test-page wheat")
    k = reality.freeze(old, err, past, c.MODELS / "wheat_test_yield.pkl")["chosen"]
    cmd.ok("Test-page models", f"wheat trained to {c.WHEAT_TEST_START - 1} ({k}), prices trained before {c.PRICE_TEST_START}")

    # نموذج الحاسبة: خط واحد من المطر إلى الإنتاجية، تدريب حتى 2024 فقط
    line = LinearRegression().fit(J[["rain"]].to_numpy(), J.y)
    slope, icpt = float(line.coef_[0]), float(line.intercept_)
    lo, hi = frozen["yield"]["bands"]["Simple Linear"]
    cmd.info(f"Rain line: yield = {icpt:.3f} + {slope:.5f} x rain_mm")
    real = reality.compare(frozen, s, w)                # آخر خطوة: لا يعود شيء منها إلى التدريب
    for season in ("2025", "2026"):
        q, a = real[season]["yield_area"][frozen["yield"]["chosen"]]["value"], real[season]["announced"]
        (cmd.ok if a["low"] <= q <= a["high"] else lambda n, t: cmd.warn(f"{n}: {t}"))(
            f"Reality {season}", f"forecast={q:.2f} Mt  announced={a['low']:.2f} to {a['high']:.2f} Mt")
    rng = np.random.default_rng(c.SEED)
    coefs = {k: dict(zip(cols, map(float, pipe[-1].coef_))) for k, (cols, pipe) in frozen["yield"]["models"].items()
             if len(cols) > 1}
    last = int(s.index.max())
    return {
        "year_only": yr, "models": table, "models_production": tables["production"], "seasons": len(J),
        "tested": len(J) - c.WHEAT_MIN_TRAIN, "coefficients": coefs,
        "chosen": {t: f["chosen"] for t, f in frozen.items()},
        "history": {int(i): {"yield": float(r[y]), "production": float(r.production_mt),
                             "area": float(r.area_harvested_ha / 1e6)} for i, r in w.iterrows()},
        "climate": {int(i): {k: float(r[k]) for k in WEATHER} for i, r in s.iterrows()},
        "station_rain": {k: {int(i): float(v) for i, v in climate.station_season(k).rain.items()} for k in c.STATIONS},
        "correlation": {p: {k: correlation(J.loc[f:t, k], J.loc[f:t, "y"], rng) for k in WEATHER}
                        for p, (f, t) in PERIODS.items()},
        "line": {"slope": slope, "intercept": icpt, "low": float(lo), "high": float(hi),
                 "r2_train": line.score(J[["rain"]].to_numpy(), J.y)},
        "points": [{"year": int(i), "rain": float(r.rain), "yield": float(r.y)} for i, r in J.iterrows()],
        "rain": {int(i): float(v) for i, v in s.rain.items()},
        "rain_quantiles": {k: float(J.rain.quantile(v)) for k, v in [("dry", .1), ("mid", .5), ("wet", .9)]},
        "rain_min": float(J.rain.min()), "rain_max": float(J.rain.max()), "last_season": last,
        "area_last_mha": float(w.area_harvested_ha.iloc[-1] / 1e6), "area_year": int(w.index[-1]),
        "area_min_mha": float(w.area_harvested_ha.min() / 1e6), "area_max_mha": float(w.area_harvested_ha.max() / 1e6),
        "need_mt": c.WHEAT_NEED_MT,
        "reality": real,
    }


STAGES = ["Clean prices, train price models", "Wheat models, then the reality test", "Regression lab",
          "Seven credibility traps", "Diagnostics and target shuffling", "Food prices, sources, save results"]


def summary(out, seconds):
    """جداول النتائج في آخر الشاشة، والخلاصة كما هي ولو كانت ضعيفة."""
    P, W = out["prices"], out["wheat"]
    cmd.scores_table("RESULTS: wheat yield (t/ha), unseen seasons", W["models"], 3)
    for h in c.HORIZONS:
        cmd.scores_table(f"RESULTS: {h}-month price change, unseen months from {P['test_start']}", P["models"][h])
    cmd.say()
    k = W["chosen"]["yield"]
    cmd.star(f"Wheat: {k} beats the historical mean by {W['models'][k]['skill']:.1%}")
    old, new = out["compare"]["wheat"]["periods"].values()
    cmd.warn(f"But skill={old['skill']:+.2f} before 2011 and skill={new['skill']:+.2f} since 2011")
    if all(P["models"][h][P["chosen"][h]]["skill"] <= 0 for h in c.HORIZONS):
        cmd.warn("Prices: no model beats the naive forecast (tomorrow = today)")
    cmd.ok("Saved", f"reports/results.json and models/ in {seconds:.0f}s")


def main():
    t = time.time()
    np.random.seed(c.SEED)
    c.MODELS.mkdir(exist_ok=True)
    c.RESULTS.parent.mkdir(exist_ok=True)
    stage = lambda i: cmd.step(i, len(STAGES), STAGES[i - 1])
    out = {"downloaded": json.loads(c.SOURCES.read_text(encoding="utf-8"))["downloaded"]}
    cmd.start()
    cmd.say("═" * 62)
    cmd.say("MIZAN  Syria food security forecasting, regression training")
    cmd.say(f"data {out['downloaded']} · seed={c.SEED} · offline")
    cmd.say("═" * 62)
    stage(1)
    out["prices"] = train_prices()
    stage(2)
    out["wheat"] = train_wheat()
    w = wheat.load()
    w["production_mt"] = w.production_t / 1e6
    J = reality.table_for(climate.seasons(), w, "yield")
    d = prices.unify_currency(prices.load())
    X = features.build(d)
    stage(3)
    out["lab"] = lab.run(J, X, d)
    stage(4)
    out["traps"] = traps.run(w, d, X, out)
    stage(5)
    out["compare"] = compare.run(J, d, X, out)
    stage(6)
    out["food"], out["sources"] = food.run(d), food.sources(d)
    seconds = time.time() - t
    summary(out, seconds)
    out["training"] = {"finished": datetime.now().isoformat(timespec="minutes"), "seconds": round(seconds), "log": list(cmd.lines)}
    # نكتب ملفًا مؤقتًا ثم نبدّله، حتى لا تقرأ الواجهة ملفًا ناقصًا
    temp = c.RESULTS.with_suffix(".tmp")
    temp.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(temp, c.RESULTS)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")        # نوافذ Windows القديمة لا تطبع رموز الشاشة من دونه
    main()
