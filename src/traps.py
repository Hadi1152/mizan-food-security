"""الأفخاخ السبعة: كل دالة تفحص فخًا واحدًا وتعيد أرقامه كما هي."""
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import r2_score
from sklearn.model_selection import KFold

from . import config as c
from . import features, models, prices, worldbank
from . import progress as cmd
from .validate import month_folds, scores


def circular(wb):
    """1) نموذج واحد (تغيّر السعر من تغيّر الصرف في الشهر نفسه) على المرصود ثم على المقدَّر."""
    split = pd.Period(c.PRICE_TEST_START)
    out = {"cells": len(wb), "estimated_share": float(wb.observed.isna().mean()), "horizons": {}}
    for h in c.HORIZONS:
        m = worldbank.changes(wb, h)
        res = {}
        for name, mask, y in (("observed", m.measured, "observed"), ("estimated", m.guessed, "estimate")):
            q = m[mask & m[y].notna() & m.fx.notna()]
            tr, te = q[q.month < split], q[q.month >= split]
            model = LinearRegression().fit(tr[["fx"]], tr[y])
            p = model.predict(te[["fx"]])
            res[name] = scores(te[y], p, np.zeros(len(te))) | {
                "slope": float(model.coef_[0]),
                "by_commodity": {k: float(r2_score(te[y][te.commodity == k], p[te.commodity == k]))
                                 for k in c.COMMODITIES}}
        out["horizons"][h] = res
    return out


def inflation(d, X, chosen, alpha):
    """2) R² على السعر الخام مقابل R² على التغيّر، للنموذج نفسه وللتوقع الساذج."""
    h, split = 1, pd.Period(c.PRICE_TEST_START)
    T = features.add_target(X, d, h)
    level = np.log(prices.governorate_prices(d))
    T["now"] = level.reindex(pd.MultiIndex.from_frame(T[["commodity", "gov", "month"]])).to_numpy()
    tr, te = T[T.month + h < split], T[T.month >= split]
    est = clone(next(e for e in models.price_candidates()[chosen] if getattr(e, "alpha", None) == alpha))
    p = models.price_pipeline(est).fit(tr, tr.y).predict(te)
    actual, naive = np.exp(te.now + te.y), np.exp(te.now)
    # الزمن وحده يكفي ليبدو النموذج ممتازًا
    flour = d[d.commodity == "flour"].groupby("month").price.median()
    t = np.arange(len(flour))[:, None]
    return {"model": chosen, "n": len(te),
            "level": {"model": float(r2_score(actual, np.exp(te.now + p))), "naive": float(r2_score(actual, naive))},
            "change": {"model": float(r2_score(te.y, p)), "naive": float(r2_score(te.y, np.zeros(len(te))))},
            "skill": scores(te.y, p, np.zeros(len(te)))["skill"],
            "time_only_r2": float(LinearRegression().fit(t, np.log(flour)).score(t, np.log(flour))),
            "flour_first": float(flour.iloc[0]), "flour_last": float(flour.iloc[-1]),
            "first_month": str(flour.index[0]), "last_month": str(flour.index[-1])}


def currency(d, wb, jump):
    """3) هل توجد قفزة عند حذف الصفرين؟ وهل المصدران بالعملة نفسها؟"""
    a = d.groupby(["commodity", "month"]).price.median()
    b = wb.groupby(["commodity", "month"])["observed"].median()
    r = (b / a).dropna()
    r = r[[not prices.is_rounded(m) for m in r.index.get_level_values("month")]]
    return {"jump": jump, "ratio": float(r.median()), "months": int(r.index.get_level_values("month").nunique()),
            "wb_last": str(wb.month.max()), "wfp_last": str(d.month.max())}


def random_split(d, X):
    """4) النموذج نفسه والسطور المختبَرة نفسها: مرة بتقسيم عشوائي، ومرة بتقسيم زمني."""
    out = {}
    for h in c.HORIZONS:
        T = features.add_target(X, d, h).sort_values("month", kind="stable").reset_index(drop=True)
        folds = {"time": list(month_folds(T.month, h)),
                 "random": list(KFold(5, shuffle=True, random_state=c.SEED).split(T))}
        seen = np.concatenate([te for _, te in folds["time"]])
        out[h] = {"n": len(seen)}
        for name, est in (("Ridge", Ridge(alpha=100)), ("Gradient Boosting", HistGradientBoostingRegressor(random_state=c.SEED))):
            out[h][name] = {}
            for kind, split in folds.items():
                p = np.full(len(T), np.nan)
                for tr, te in split:
                    p[te] = models.price_pipeline(clone(est)).fit(T.iloc[tr], T.y.iloc[tr]).predict(T.iloc[te])
                out[h][name][kind] = scores(T.y[seen], p[seen], np.zeros(len(seen)))
    return out


def leakage(w, d):
    """5) ميزات تحتوي الجواب: الإنتاجية من الإنتاج والمساحة، والسعر بالليرة من الدولار والصرف."""
    X, y = np.log(w[["production_t", "area_harvested_ha"]]), np.log(w.yield_t_per_ha)
    a, b = w.index <= 2010, w.index > 2010
    m = LinearRegression().fit(X[a], y[a])
    q = d[(d.price > 0) & (d.usdprice > 0) & (d.commodity != "fuel")]
    q = q.assign(fx=q.month.map(prices.exchange_rate(d))).dropna(subset="fx")
    P = np.log(q[["usdprice", "fx"]])
    k = q.month < pd.Period(c.PRICE_TEST_START)
    z = LinearRegression().fit(P[k], np.log(q.price[k]))
    return {"wheat_r2": float(m.score(X[b], y[b])), "wheat_coef": [float(v) for v in m.coef_],
            "price_r2": float(z.score(P[~k], np.log(q.price[~k]))), "price_coef": [float(v) for v in z.coef_],
            "price_n": int((~k).sum())}


def small_sample(w, wb, rng):
    """6) محصول السنة مقابل ارتفاع سعر الطحين بعد استبعاد أثر الصرف. رقم واحد لكل سنة، ثم الخطأ الشائع بتكراره."""
    q = wb[(wb.commodity == "flour") & wb.observed.gt(0) & wb.month.dt.month.ge(7)]
    q = q.assign(year=q.month.dt.year, log=np.log(q.observed))
    p = q.groupby(["geo_id", "year"]).log.mean().unstack()
    fx = np.log(worldbank.exchange_rate(wb))
    fx = fx[fx.index.month >= 7]
    fx = fx.groupby(fx.index.year).mean()
    rows = []
    for t in range(p.columns.min() + 1, c.WHEAT_LAST_TRAIN + 1):
        change = (p[t] - p[t - 1]).dropna() - (fx[t] - fx[t - 1])      # ارتفاع زائد على ارتفاع الدولار
        if len(change) >= 5:
            rows += [{"year": t, "production": float(w.production_mt[t]), "change": float(v)} for v in change]
    M = pd.DataFrame(rows)
    Y = M.groupby("year").agg(production=("production", "first"), change=("change", "median"), markets=("change", "size"))

    def boot(f):
        i = rng.integers(0, len(f), (4000, len(f)))
        x, y = f.production.to_numpy()[i], f.change.to_numpy()[i]
        x, y = x - x.mean(1, keepdims=True), y - y.mean(1, keepdims=True)
        with np.errstate(all="ignore"):
            r = (x * y).sum(1) / np.sqrt((x**2).sum(1) * (y**2).sum(1))
        lo, hi = np.nanquantile(r, [.025, .975])
        return {"r": float(np.corrcoef(f.production, f.change)[0, 1]), "low": float(lo), "high": float(hi), "n": len(f)}
    return {"years": boot(Y), "copied": boot(M),
            "points": [{"year": int(t), "production": float(r.production), "change": float(np.expm1(r.change)),
                        "markets": int(r.markets)} for t, r in Y.iterrows()]}


def disagreement(reality):
    """7) اختلاف المصادر المعلنة للموسم الواحد."""
    return {s: {"low": reality[s]["announced"]["low"], "high": reality[s]["announced"]["high"],
                "spread": reality[s]["announced"]["high"] / reality[s]["announced"]["low"] - 1} for s in ("2025", "2026")}


def run(w, d, X, out):
    p = out["prices"]
    chosen = p["chosen"][1]
    res = {}
    jobs = {
        "circular": ("World Bank estimates", lambda: circular(wb), lambda r: f"estimated share={r['estimated_share']:.0%}, kept out of training"),
        "inflation": ("Inflation and R2", lambda: inflation(d, X, chosen, p["models"][1][chosen]["alpha"]), lambda r: f"time alone explains flour level with R2={r['time_only_r2']:.3f}"),
        "currency": ("Currency change", lambda: currency(d, wb, p["currency_jump"]), lambda r: f"price ratio across 2026-01 is {min(r['jump'].values()):.2f} to {max(r['jump'].values()):.2f}, no factor of 100"),
        "random": ("Random split", lambda: random_split(d, X), lambda r: "Gradient Boosting skill={:+.3f} random, skill={:+.3f} by time".format(
            r[1]["Gradient Boosting"]["random"]["skill"], r[1]["Gradient Boosting"]["time"]["skill"])),
        "leakage": ("Data leakage", lambda: leakage(w, d), lambda r: f"answer hidden in the inputs gives R2={r['wheat_r2']:.3f}"),
        "small": ("Small sample", lambda: small_sample(w, wb, np.random.default_rng(c.SEED)), lambda r: f"only n={r['years']['n']} years, r={r['years']['r']:+.2f}"),
        "sources": ("Source disagreement", lambda: disagreement(out["wheat"]["reality"]), lambda r: f"2026 sources differ by {r['2026']['spread']:.0%}"),
    }
    cmd.act("World Bank estimates", "loading prices")
    wb = worldbank.load()
    for i, (key, (name, job, text)) in enumerate(jobs.items(), 1):
        cmd.act(name, f"trap {i} of {len(jobs)}")
        res[key] = job()
        cmd.ok(f"Trap {i}, {name}", text(res[key]))
    return res
