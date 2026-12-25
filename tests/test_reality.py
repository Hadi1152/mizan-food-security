"""النموذج المثبّت لا يرى شيئًا بعد 2024."""
import inspect
import json
import pickle

import pytest

from src import climate, reality, wheat
from src import config as c


@pytest.fixture(scope="module")
def data():
    w = wheat.load()
    w["production_mt"] = w.production_t / 1e6
    return climate.seasons(), w


@pytest.fixture(scope="module")
def results():
    return json.loads(c.RESULTS.read_text(encoding="utf-8"))


@pytest.mark.parametrize("target", reality.TARGETS)
def test_training_table_ends_in_2024(data, target):
    J = reality.table_for(*data, target)
    assert J.index.max() == c.WHEAT_LAST_TRAIN
    # السنة السابقة هي فعلًا قيمة السنة التي قبلها
    assert J.prev.loc[2024] == data[1][reality.TARGETS[target]].loc[2023]


@pytest.mark.parametrize("target", reality.TARGETS)
def test_model_ignores_new_seasons(data, target):
    """إفساد مناخ 2025 و2026 لا يغيّر جدول التدريب، والملف المحفوظ هو الذي أنتج النتائج."""
    s, w = data
    bad = s.copy()
    bad.loc[2025:] = 9999.0
    assert reality.table_for(bad, w, target).equals(reality.table_for(s, w, target))
    frozen = pickle.loads((c.MODELS / f"wheat_{target}.pkl").read_bytes())
    assert frozen["last_train"] == c.WHEAT_LAST_TRAIN


def test_freeze_never_reads_announced_figures():
    before = "".join(inspect.getsource(f) for f in (reality.table_for, reality.walk_forward, reality.freeze))
    assert "announced" not in before


def test_results_match_frozen_model(data, results):
    s, w = data
    frozen = pickle.loads((c.MODELS / "wheat_yield.pkl").read_bytes())
    p = reality.predict(frozen, s.loc[[2025]], float(w.yield_t_per_ha.iloc[-1]))
    r = results["wheat"]["reality"]["2025"]
    for name, v in r["yield_area"].items():
        assert v["value"] == pytest.approx(p[name]["value"] * r["announced"]["area"]["value"], rel=1e-6)


def test_every_announced_figure_has_a_source(results):
    for season in ("2025", "2026"):
        q = results["wheat"]["reality"][season]["announced"]
        assert all(q[k]["url"].startswith("https://") and q[k]["source"] for k in ("fao", "ministry", "area"))
        assert q["low"] <= q["high"]
