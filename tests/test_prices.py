"""الاختباران الإلزاميان: لا معلومة من المستقبل، ولا قفز مصطنع في العملة."""
import numpy as np
import pandas as pd
import pytest

from src import features, prices
from src.validate import month_folds


@pytest.fixture(scope="module")
def data():
    return prices.unify_currency(prices.load())


@pytest.mark.parametrize("cut", ["2014-06", "2023-10", "2025-12"])
def test_features_never_use_the_future(data, cut):
    """نحذف كل ما بعد الشهر t: يجب ألا تتغير ميزات الشهر t وما قبله إطلاقًا."""
    cut = pd.Period(cut)
    key = ["commodity", "gov", "month"]
    full = features.build(data).set_index(key)
    past = features.build(data[data.month <= cut]).set_index(key)
    full = full[full.index.get_level_values("month") <= cut]
    pd.testing.assert_frame_equal(full.sort_index(), past.sort_index())


def test_features_ignore_future_values(data):
    """نفسد أسعار المستقبل عمدًا: يجب ألا تتأثر ميزات الماضي."""
    cut = pd.Period("2025-03")
    broken = data.copy()
    broken.loc[broken.month > cut, "price"] *= 7
    a, b = features.build(data), features.build(broken)
    pd.testing.assert_frame_equal(a[a.month <= cut], b[b.month <= cut])


def test_target_is_the_real_future_change(data):
    T = features.add_target(features.build(data), data, 3)
    row = T[T.month == pd.Period("2025-01")].iloc[0]
    m = data[(data.commodity == row.commodity) & (data.gov == row.gov)].pivot(index="market_id", columns="month", values="price")
    assert row.y == pytest.approx(np.log(m[pd.Period("2025-04")] / m[pd.Period("2025-01")]).median())


def test_no_artificial_jump_in_2026(data):
    for name, ratio in prices.currency_jump(data).items():
        assert 0.7 < ratio < 1.4, name


def test_old_currency_file_is_converted(data):
    """لو كان الملف بالليرة القديمة قبل 2026 لوجب أن تصلحه الدالة."""
    old = data.copy()
    old.loc[old.month < pd.Period("2026-01"), "price"] *= 100
    fixed = prices.unify_currency(old)
    np.testing.assert_allclose(fixed.price, data.price)


def test_folds_keep_a_gap(data):
    T = features.add_target(features.build(data), data, 3).reset_index(drop=True)
    for tr, te in month_folds(T.month, 3):
        assert (T.month.iloc[tr] + 3).max() < T.month.iloc[te].min()
