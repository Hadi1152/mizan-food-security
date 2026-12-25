"""أرقام صفحة «مختبر الانحدار»: مسارات α، ودرجات كثير الحدود، والانحدار من الصفر، والإنذار."""
import warnings

import numpy as np
import pandas as pd
from sklearn.linear_model import ElasticNet, Lasso, LinearRegression, LogisticRegression, Ridge
from sklearn.metrics import log_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures, StandardScaler

from . import config as c
from . import features, models, scratch
from . import progress as cmd
from .validate import month_folds

warnings.filterwarnings("ignore", message="'C' was deprecated")      # الاسم القديم يعمل في كل النسخ المدعومة

PATHS = {
    "Ridge": (lambda a: Ridge(alpha=a), np.logspace(-1, 4, 31)),
    "Lasso": (lambda a: Lasso(alpha=a, max_iter=50000), np.logspace(-3, 0, 31)),
    "ElasticNet": (lambda a: ElasticNet(alpha=a, max_iter=50000), np.logspace(-3, 0, 31)),
}
DEGREES = range(1, 9)
RATES = [0.001, 0.01, 0.1, 0.3, 0.5]
STEPS = 2000
CUTS = [0.18, 0.185, 0.19, 0.195, 0.20, 0.205, 0.21, 0.215, 0.22]     # حدود الاحتمال التي نطلق عندها الإنذار
WARN_H = 3


def walk_mae(make, X, y):
    """MAE بنافذة متوسعة: التدريب حتى السنة t-1، والتوقع للسنة t."""
    e = [abs(y.iloc[i] - make().fit(X.iloc[:i], y.iloc[:i]).predict(X.iloc[[i]])[0])
         for i in range(c.WHEAT_MIN_TRAIN, len(y))]
    return float(np.mean(e))


def fit_mae(m, X, y):
    return float(np.abs(y - m.fit(X, y).predict(X)).mean())


def alpha_paths(J):
    X, y, out = J[models.WHEAT_FEATURES], J.y, {}
    for name, (est, alphas) in PATHS.items():
        rows = []
        cmd.run(f"{name} path", f"{len(alphas)} alpha values, each on every unseen season")
        for i, a in enumerate(alphas, 1):
            cmd.act(f"{name} path", f"alpha={a:.4g}", i, len(alphas))
            make = lambda: make_pipeline(StandardScaler(), est(a))
            m = make()
            train = fit_mae(m, X, y)
            rows.append({"alpha": float(a), "coef": [float(v) for v in m[-1].coef_],
                         "train": train, "test": walk_mae(make, X, y)})
        out[name] = rows
        best = min(rows, key=lambda r: r["test"])
        cmd.ok(f"{name} path", f"lowest test_MAE={best['test']:.3f} at alpha={best['alpha']:.3g}")
    return {"features": models.WHEAT_FEATURES, "paths": out,
            "linear": walk_mae(lambda: make_pipeline(StandardScaler(), LinearRegression()), X, y),
            "mean": float(np.mean([abs(y.iloc[i] - y.iloc[:i].mean()) for i in range(c.WHEAT_MIN_TRAIN, len(y))]))}


def degrees(J):
    X, y = J[["rain"]], J.y
    grid = np.linspace(X.rain.min(), X.rain.max(), 60)
    out = {}
    for d in DEGREES:
        cmd.act("Polynomial", f"degree={d}", d, len(DEGREES))
        make = lambda: make_pipeline(StandardScaler(), PolynomialFeatures(d, include_bias=False), LinearRegression())
        m = make()
        train = fit_mae(m, X, y)
        out[d] = {"train": train, "r2": float(m.score(X, y)), "test": walk_mae(make, X, y),
                  "curve": [float(v) for v in m.predict(pd.DataFrame({"rain": grid}))]}
    return {"grid": [float(v) for v in grid], "degrees": out}


def from_scratch(J):
    """الميزات موحّدة المقياس. المقارنة على المعاملات نفسها."""
    Z = StandardScaler().fit_transform(J[models.WHEAT_FEATURES])
    y = J.y.to_numpy()
    sk = LinearRegression().fit(Z, y)
    reference = np.r_[sk.intercept_, sk.coef_]
    normal = scratch.normal_equation(Z, y)
    shown = sorted({0, *np.unique(np.logspace(0, np.log10(STEPS), 60).astype(int))})
    runs = {}
    for r in RATES:
        cmd.act("Gradient Descent", f"learning_rate={r} · {STEPS} steps")
        w, loss = scratch.gradient_descent(Z, y, r, STEPS)
        ok = len(loss) == STEPS + 1
        runs[str(r)] = {"loss": {int(i): loss[i] for i in shown if i < len(loss)}, "converged": ok,
                        "steps": len(loss) - 1, "gap": float(np.abs(w - reference).max()) if ok else None,
                        "coef": [float(v) for v in w] if ok else None}
    sk_ridge = Ridge(alpha=10).fit(Z, y)
    return {"features": ["intercept", *models.WHEAT_FEATURES], "sklearn": [float(v) for v in reference],
            "normal": [float(v) for v in normal], "normal_gap": float(np.abs(normal - reference).max()),
            "ridge_gap": float(np.abs(scratch.ridge(Z, y, 10)[1:] - sk_ridge.coef_).max()),
            "best_loss": float(np.mean((sk.predict(Z) - y) ** 2)), "limit": scratch.rate_limit(Z),
            "steps": STEPS, "runs": runs}


def warning_model(X, d):
    """Logistic Regression: هل سيتجاوز ارتفاع السعر خلال 3 أشهر حدًا معينًا؟ الحد من التدريب وحده."""
    split = pd.Period(c.PRICE_TEST_START)
    T = features.add_target(X, d, WARN_H).sort_values("month", kind="stable").reset_index(drop=True)
    tr, te = T[T.month + WARN_H < split].reset_index(drop=True), T[T.month >= split]
    limit = float(tr.y.quantile(0.80))
    a, b = (tr.y > limit).astype(int), (te.y > limit).astype(int)
    tried = {}
    for C in (0.0001, 0.001, 0.01, 0.1, 1.0):
        cmd.act("Logistic Regression", f"C={C} · 5 time folds")
        pipe = models.price_pipeline(LogisticRegression(C=C, max_iter=2000))
        loss = [log_loss(a.iloc[j], pipe.fit(tr.iloc[i], a.iloc[i]).predict_proba(tr.iloc[j])[:, 1], labels=[0, 1])
                for i, j in month_folds(tr.month, WARN_H)]
        tried[C] = float(np.mean(loss))
    C = min(tried, key=tried.get)
    p = models.price_pipeline(LogisticRegression(C=C, max_iter=2000)).fit(tr, a).predict_proba(te)[:, 1]
    cuts = {}
    for t in CUTS:
        hit = p >= t
        tp = int((hit & (b == 1)).sum())
        cuts[t] = {"tp": tp, "fp": int((hit & (b == 0)).sum()), "fn": int((~hit & (b == 1)).sum()),
                   "tn": int((~hit & (b == 0)).sum())}
    base = float(a.mean())
    return {"limit": float(np.expm1(limit)), "horizon": WARN_H, "C": C, "n": len(te), "rate_train": base, "p_min": float(p.min()), "p_max": float(p.max()),
            "rate_test": float(b.mean()), "auc": float(roc_auc_score(b, p)), "log_loss": float(log_loss(b, p)),
            "log_loss_base": float(log_loss(b, np.full(len(b), base))), "cuts": cuts}


def run(J, X, d):
    out = {"alpha": alpha_paths(J), "poly": degrees(J)}
    q = out["poly"]["degrees"]
    cmd.ok("Polynomial", f"degree 1 test_MAE={q[1]['test']:.3f}, degree {max(q)} test_MAE={q[max(q)]['test']:.3g}")
    out["scratch"] = from_scratch(J)
    cmd.ok("Regression from scratch", f"largest gap to scikit-learn = {out['scratch']['normal_gap']:.1e}")
    cmd.run("Logistic Regression", f"price jump alarm, {WARN_H} months ahead")
    out["warning"] = warning_model(X, d)
    auc = out["warning"]["auc"]
    cmd.ok("Logistic Regression", f"AUC={auc:.3f}")
    if auc < .55:
        cmd.warn("AUC near 0.5 means the alarm is no better than guessing")
    return out
