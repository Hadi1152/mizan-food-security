"""أرقام صفحة «مقارنة النماذج»: خطوط الأساس، والبواقي، وVIF، واختبار خلط الهدف، والأداء بالتفصيل."""
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import TimeSeriesSplit

from . import config as c
from . import features, models, reality
from . import progress as cmd
from .validate import scores

SHUFFLES = 1000
PRICE_SHUFFLES = 20
RIDGE_ALPHAS = [p[-1].alpha for p in models.wheat_candidates()["Ridge"][1]]


def autocorrelation(e):
    """ارتباط كل خطأ بالخطأ الذي قبله. القريب من الصفر يعني أن الأخطاء لا تتبع نمطًا زمنيًا."""
    e = np.asarray(e, float)
    return float(np.corrcoef(e[:-1], e[1:])[0, 1])


def vif(X):
    """VIF لكل ميزة: كم تتكرر معلوماتها في بقية الميزات؟ 1 يعني لا تكرار، وفوق 5 ترابط قوي."""
    out = {}
    for k in X:
        r2 = LinearRegression().fit(X.drop(columns=k), X[k]).score(X.drop(columns=k), X[k])
        out[k] = float(1 / (1 - r2))
    return out


# ------------------------------------------------------------------ القمح
def ridge_weights(past, now, alpha):
    """توقع Ridge تركيبة خطية من أهداف الماضي: التوقع = W @ y. فنحسب W مرة، ثم نجرب آلاف الأهداف المخلوطة."""
    m, s = past.mean(0), past.std(0)
    s[s == 0] = 1
    Z, z = (past - m) / s, (now - m) / s
    return z @ np.linalg.solve(Z.T @ Z + alpha * np.eye(Z.shape[1]), Z.T) + 1 / len(past)


def ridge_walk(X, Y):
    """النافذة المتوسعة نفسها لنموذج Ridge، مع اختيار α من الماضي، لأعمدة كثيرة من الأهداف معًا.
    يعيد متوسط الخطأ المطلق للنموذج وللمتوسط التاريخي لكل عمود."""
    err, base = [], []
    for t in range(c.WHEAT_MIN_TRAIN, len(X)):
        cmd.act("Shuffle test", f"{Y.shape[1] - 1} shuffled targets", t - c.WHEAT_MIN_TRAIN + 1, len(X) - c.WHEAT_MIN_TRAIN)
        inner = np.zeros((len(RIDGE_ALPHAS), Y.shape[1]))
        for a, b in TimeSeriesSplit(4).split(X[:t]):
            for i, alpha in enumerate(RIDGE_ALPHAS):
                inner[i] += np.abs(Y[b] - ridge_weights(X[a], X[b], alpha) @ Y[a]).mean(0)
        best = inner.argmin(0)
        p = np.stack([ridge_weights(X[:t], X[[t]], alpha) @ Y[:t] for alpha in RIDGE_ALPHAS])[:, 0]
        err.append(np.abs(Y[t] - p[best, np.arange(Y.shape[1])]))
        base.append(np.abs(Y[t] - Y[:t].mean(0)))
    return np.mean(err, 0), np.mean(base, 0)


def shuffle_wheat(J):
    """نخلط الإنتاجية بين المواسم 1000 مرة. إن كان النموذج يتعلم شيئًا حقيقيًا انهارت مهارته."""
    X, y = J[models.WHEAT_FEATURES].to_numpy(float), J.y.to_numpy()
    rng = np.random.default_rng(c.SEED)
    Y = np.column_stack([y, *(rng.permutation(y) for _ in range(SHUFFLES))])
    err, base = ridge_walk(X, Y)
    skill = 1 - err / base
    fake = skill[1:]
    hist, edges = np.histogram(fake, bins=30)
    return {"model": "Ridge", "mae": float(err[0]), "skill": float(skill[0]), "shuffled_mean": float(fake.mean()),
            "shuffled_95": float(np.quantile(fake, .95)), "p": float((1 + (fake >= skill[0]).sum()) / (1 + SHUFFLES)),
            "n": SHUFFLES, "hist": [int(v) for v in hist], "edges": [float(v) for v in edges]}


def wheat(J, table, chosen):
    _, errors = reality.walk_forward(J, "Residuals")
    e = errors[chosen]
    years = J.index[c.WHEAT_MIN_TRAIN:]
    actual = J.loc[years, "y"].to_numpy()
    base = errors[reality.MEAN]
    parts = {}
    for name, m in (("قبل 2011", years < 2011), ("منذ 2011", years >= 2011)):
        parts[name] = scores(actual[m], (actual - e)[m], (actual - base)[m])
    return {"residuals": [{"year": int(t), "actual": float(a), "predicted": float(a - r)} for t, a, r in zip(years, actual, e)],
            "bias": float(e.mean()), "autocorrelation": autocorrelation(e), "periods": parts,
            "vif": vif(J[models.WHEAT_FEATURES]), "shuffle": shuffle_wheat(J)}


# ------------------------------------------------------------------ الأسعار
def price(d, X, prices):
    split = pd.Period(c.PRICE_TEST_START)
    out = {}
    for h in c.HORIZONS:
        T = features.add_target(X, d, h).sort_values("month", kind="stable").reset_index(drop=True)
        tr, te = T[T.month + h < split].reset_index(drop=True), T[T.month >= split].reset_index(drop=True)
        chosen = prices["chosen"][h]
        alpha = prices["models"][h][chosen]["alpha"]
        est = next(e for e in models.price_candidates()[chosen] if getattr(e, "alpha", None) == alpha)
        pipe = models.price_pipeline(est)
        p = clone(pipe).fit(tr, tr.y).predict(te)
        zero = np.zeros(len(te))
        cmd.act("Gradient Boosting", f"ceiling model, {h}-month forecast")
        top = models.price_pipeline(HistGradientBoostingRegressor(random_state=c.SEED)).fit(tr, tr.y).predict(te)
        rng = np.random.default_rng(c.SEED)
        fake = []
        for i in range(1, PRICE_SHUFFLES + 1):
            cmd.act("Shuffle test", f"price model, {h}-month forecast", i, PRICE_SHUFFLES)
            fake.append(scores(te.y, clone(pipe).fit(tr, rng.permutation(tr.y)).predict(te), zero)["skill"])
        e = (te.y - p).to_numpy()
        month = pd.Series(e).groupby(te.month).mean()
        show = np.sort(rng.choice(len(te), min(400, len(te)), replace=False))
        part = lambda keys: {str(k): scores(te.y[m], p[m], zero[m]) for k in sorted(keys.unique())
                             for m in [(keys == k).to_numpy()] if m.sum() >= 10}
        half = te.month.map(lambda m: f"{m.year}-{1 if m.month <= 6 else 2}")
        out[h] = {"ceiling": scores(te.y, top, zero), "by_gov": part(te.gov), "by_half": part(half),
                  "shuffled_skill": float(np.mean(fake)), "bias": float(e.mean()),
                  "month_bias": {str(k): float(v) for k, v in month.items()}, "autocorrelation": autocorrelation(month),
                  "scatter": [[round(float(p[i]), 4), round(float(te.y[i]), 4)] for i in show]}
    return out


def run(J, d, X, results):
    w = results["wheat"]
    cmd.run("Shuffle test", f"wheat target shuffled {SHUFFLES} times")
    out = {"wheat": wheat(J, w["models"], w["chosen"]["yield"])}
    s = out["wheat"]["shuffle"]
    cmd.ok("Shuffle test", f"real skill={s['skill']:+.3f}  shuffled skill={s['shuffled_mean']:+.3f}  p={s['p']:.3f}")
    v = out["wheat"]["vif"]
    cmd.ok("VIF", f"highest={max(v.values()):.2f} ({max(v, key=v.get)}), {'below' if max(v.values()) < 5 else 'above'} 5")
    out["prices"] = price(d, X, results["prices"])
    for h, q in out["prices"].items():
        cmd.ok("Gradient Boosting", f"{h}-month ceiling skill={q['ceiling']['skill']:+.3f}, shuffled price target skill={q['shuffled_skill']:+.3f}")
    return out
