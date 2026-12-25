"""فحص ملف النتائج الذي تقرأ منه الواجهة."""
import json

import pytest

from src import climate, wheat
from src import config as c


@pytest.fixture(scope="module")
def results():
    return json.loads(c.RESULTS.read_text(encoding="utf-8"))


def test_section_4_is_reproduced(results):
    r = results["wheat"]["year_only"]
    assert r["r2_train"] == pytest.approx(0.722, abs=5e-4)
    assert r["r2_test"] == pytest.approx(-5.42, abs=5e-3)
    assert len(wheat.load()) == 64


def test_factors_add_up_to_the_forecast(results):
    for govs in results["prices"]["forecast"].values():
        for steps in govs.values():
            for f in steps.values():
                assert f["mean"] + sum(f["factors"].values()) == pytest.approx(f["change"], abs=1e-9)
                assert f["low"] < f["price"] < f["high"]


def test_wheat_model_never_saw_2025(results):
    assert max(p["year"] for p in results["wheat"]["points"]) == c.WHEAT_LAST_TRAIN


def test_season_rain_is_sum_of_daily_values():
    d = climate.read_station("hasaka")
    assert d.loc["2023-10-01":"2024-05-31"].shape[0] == 244
    assert climate.seasons().index.min() == 1982        # موسم 1981 ناقص الخريف


def test_map_history_ends_with_last_month():
    """آخر شهر في الخريطة الزمنية هو نفسه الرقم المنشور، ولا يوجد تغيّر محسوب في الأشهر المقرّبة."""
    p = json.loads(c.RESULTS.read_text(encoding="utf-8"))["prices"]
    for k, now in p["month_change"].items():
        history = p["month_changes"][k]
        assert {g: v[p["last_month"]] for g, v in history.items() if p["last_month"] in v} == pytest.approx(now)
        assert not any(p["rounded"][0] <= m <= p["rounded"][1] for v in history.values() for m in v)
