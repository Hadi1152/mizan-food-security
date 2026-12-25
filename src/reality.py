"""اختبار الواقع: نموذج قمح مثبّت على بيانات حتى 2024، ثم توقع 2025 و2026 ومقارنته بالأرقام المعلنة.

لمنع أي تسرّب ينقسم العمل إلى مرحلتين:
1. freeze: اختيار النموذج وإعداداته وتدريبه وحفظه، ولا تقرأ هذه الدالة ملف الأرقام المعلنة.
2. compare: تفتح الأرقام المعلنة وتقارن.
"""
import json
import pickle

import numpy as np
from sklearn.base import clone
from sklearn.model_selection import TimeSeriesSplit

from . import config as c
from . import models
from . import progress as cmd
from .validate import scores

BAND = (0.10, 0.90)
MEAN, PREV = "المتوسط التاريخي", "السنة السابقة"
TARGETS = {"yield": "yield_t_per_ha", "production": "production_mt"}


def best_wheat(options, X, y):
    """اختيار قوة التنظيم من الماضي وحده."""
    if len(options) == 1:
        return clone(options[0]).fit(X, y)
    cv = TimeSeriesSplit(4)
    err = [np.mean([np.abs(y.iloc[b] - clone(o).fit(X.iloc[a], y.iloc[a]).predict(X.iloc[b])).mean()
                    for a, b in cv.split(X)]) for o in options]
    return clone(options[int(np.argmin(err))]).fit(X, y)


def table_for(seasons, w, target):
    """جدول المواسم لهدف معيّن. prev هي قيمة الهدف في السنة السابقة."""
    y = w[TARGETS[target]]
    s = seasons.copy()
    s["prev"] = y.shift(1).reindex(s.index)
    s["year"] = s.index
    return s.join(y.rename("y"), how="inner").loc[:c.WHEAT_LAST_TRAIN].dropna()


def walk_forward(J, label="Wheat"):
    """نافذة متوسعة: تدرّب حتى السنة t-1 وتنبأ بالسنة t. يعيد الجدول وأخطاء كل نموذج."""
    years = J.index[c.WHEAT_MIN_TRAIN:]
    actual = J.loc[years, "y"].to_numpy()
    cand = models.wheat_candidates()
    pred = {k: [] for k in (MEAN, PREV, *cand)}
    for t in years:
        past, now = J.loc[: t - 1], J.loc[[t]]
        pred[MEAN].append(past.y.mean())
        pred[PREV].append(now.prev.iloc[0])
        for k, (name, (cols, options)) in enumerate(cand.items(), 1):
            cmd.act(name, f"{label} · season {t}", years.get_loc(t) * len(cand) + k, len(years) * len(cand))
            pred[name].append(best_wheat(options, past[cols], past.y).predict(now[cols])[0])
    pred = {k: np.array(v) for k, v in pred.items()}
    return {k: scores(actual, v, pred[MEAN]) for k, v in pred.items()}, {k: actual - v for k, v in pred.items()}


def freeze(J, errors, table, path):
    """يثبّت كل النماذج على بيانات حتى 2024، ويختار أقلها خطأً في النافذة المتوسعة."""
    assert J.index.max() <= c.WHEAT_LAST_TRAIN
    cand = models.wheat_candidates()
    fitted = {k: (cols, best_wheat(options, J[cols], J.y)) for k, (cols, options) in cand.items()}
    frozen = {"models": fitted, "chosen": min(cand, key=lambda k: table[k]["mae"]), "mean": float(J.y.mean()),
              "bands": {k: [float(q) for q in np.quantile(e, BAND)] for k, e in errors.items()},
              "last_train": int(J.index.max())}
    path.write_bytes(pickle.dumps(frozen))
    return frozen


def predict(frozen, row, prev):
    """توقعات كل النماذج لموسم واحد، مع مدى 80%."""
    row = row.assign(prev=prev, year=row.index)
    out = {MEAN: frozen["mean"], PREV: prev}
    out |= {k: float(m.predict(row[cols])[0]) for k, (cols, m) in frozen["models"].items()}
    return {k: {"value": v, "low": max(0.0, v + frozen["bands"][k][0]), "high": v + frozen["bands"][k][1]}
            for k, v in out.items()}


def compare(frozen, seasons, w):
    """يفتح الأرقام المعلنة بعد التثبيت. إنتاج 2025 المعلن يدخل في توقع 2026 فقط، لأنه كان معروفًا قبله."""
    told = json.loads((c.RAW / "announced_harvest.json").read_text(encoding="utf-8"))
    prev = {"yield": float(w.yield_t_per_ha.iloc[-1]), "production": float(w.production_mt.iloc[-1])}
    out = {}
    for season in ("2025", "2026"):
        t = told[season]
        low = min(t["fao"]["low"], t["ministry"]["value"])
        high = max(t["fao"]["high"], t["ministry"]["value"])
        area = t["area"]["value"]
        row = seasons.loc[[int(season)]]
        direct = predict(frozen["production"], row, prev["production"])
        yields = predict(frozen["yield"], row, prev["yield"])
        by_area = {k: {q: v * area for q, v in p.items()} for k, p in yields.items()}
        for p in (*direct.values(), *by_area.values()):
            p["miss"] = max(low - p["value"], p["value"] - high, 0.0)       # البعد عن أقرب رقم معلن
            p["overlap"] = bool(p["low"] <= high and p["high"] >= low)
        out[season] = {"announced": {"low": low, "high": high, **t}, "production": direct, "yield_area": by_area}
        prev = {"yield": t["ministry"]["value"] / area, "production": t["ministry"]["value"]}
    out["accessed"] = told["accessed"]
    return out
