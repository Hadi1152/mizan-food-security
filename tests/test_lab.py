"""الانحدار من الصفر، وأرقام المختبر والأفخاخ."""
import json

import numpy as np
import pytest
from sklearn.linear_model import LinearRegression, Ridge

from src import config as c
from src import scratch, worldbank


@pytest.fixture(scope="module")
def results():
    return json.loads(c.RESULTS.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def sample():
    rng = np.random.default_rng(0)
    X = rng.normal(size=(60, 4))
    return X, X @ [1.0, -2.0, 0.5, 0.0] + 3 + rng.normal(size=60)


def test_scratch_matches_sklearn(sample):
    X, y = sample
    sk = LinearRegression().fit(X, y)
    expected = np.r_[sk.intercept_, sk.coef_]
    assert np.allclose(scratch.normal_equation(X, y), expected)
    w, loss = scratch.gradient_descent(X, y, 0.1, 3000)
    assert np.allclose(w, expected)
    assert loss[-1] < loss[0]
    r = Ridge(alpha=5).fit(X, y)
    assert np.allclose(scratch.ridge(X, y, 5), np.r_[r.intercept_, r.coef_])


def test_rate_limit_separates_convergence_from_divergence(sample):
    X, y = sample
    limit = scratch.rate_limit(X)
    assert len(scratch.gradient_descent(X, y, limit * 0.95, 2000)[1]) == 2001
    assert scratch.gradient_descent(X, y, limit * 1.2, 2000)[1][-1] > 1e6


def test_penalty_shrinks_coefficients(results):
    for name, path in results["lab"]["alpha"]["paths"].items():
        size = [sum(abs(v) for v in p["coef"]) for p in path]
        assert size[0] > size[-1], name
    last = results["lab"]["alpha"]["paths"]["Lasso"][-1]["coef"]
    assert all(abs(v) < 1e-9 for v in last)


def test_estimated_prices_stay_separate():
    d = worldbank.load()
    m = worldbank.changes(d, 1)
    assert not (m.measured & m.guessed).any()
    assert m.loc[m.guessed, "observed"].isna().all()


def test_traps_give_what_the_page_says(results):
    t = results["traps"]
    assert len(t) == 7
    assert t["leakage"]["wheat_r2"] == pytest.approx(1, abs=1e-6)
    assert t["currency"]["ratio"] == pytest.approx(100, abs=2)
    assert t["small"]["years"]["n"] == len(t["small"]["points"])
    g = t["random"]["1"]["Gradient Boosting"]
    assert g["random"]["skill"] > 0 > g["time"]["skill"]
