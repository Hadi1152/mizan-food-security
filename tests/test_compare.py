"""فحص أرقام صفحتي «مقارنة النماذج» و«أسعار الغذاء»."""
import json

import numpy as np
import pandas as pd
import pytest

from src import compare, worldbank
from src import config as c

R = json.loads(c.RESULTS.read_text(encoding="utf-8"))
W, D, F = R["wheat"], R["compare"]["wheat"], R["food"]


def test_shuffle_model_is_the_published_ridge():
    """الحساب السريع المستعمل في خلط الهدف يجب أن يعطي MAE المنشور نفسه."""
    assert D["shuffle"]["mae"] == pytest.approx(W["models"]["Ridge"]["mae"], rel=1e-6)
    assert sum(D["shuffle"]["hist"]) == D["shuffle"]["n"]


def test_residuals_match_published_error():
    e = [abs(v["actual"] - v["predicted"]) for v in D["residuals"]]
    assert np.mean(e) == pytest.approx(W["models"][W["chosen"]["yield"]]["mae"])
    assert sum(p["n"] for p in D["periods"].values()) == len(e) == W["tested"]


def test_vif_is_one_for_unrelated_features():
    x = pd.DataFrame([[1, 1], [1, -1], [-1, 1], [-1, -1]] * 5, columns=["a", "b"], dtype=float)
    assert list(compare.vif(x).values()) == pytest.approx([1, 1])


def test_estimates_never_replace_observed_prices():
    for k, govs in F["estimates"].items():
        for g, months in govs.items():
            seen = {m for m, v in R["prices"]["series"][k][g].items() if v is not None}
            assert not seen & set(months), (k, g)


def test_market_average_is_not_a_market():
    assert "Market Average" not in set(worldbank.load().adm)
