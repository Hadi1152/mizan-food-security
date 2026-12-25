"""صفحة «اختبار بياناتك»: لا تدريب على الملف، ولا فقد لأي سطر، ونتيجة مطابقة لاختبارنا الأصلي."""
import json

import numpy as np
import pandas as pd
import pytest

from src import config as c
from src import testdata as t


@pytest.fixture(scope="module")
def past():
    return t.history()


@pytest.fixture(scope="module")
def sample():
    return t.read_csv(t.PRICE_SAMPLE.read_bytes())


def csv(d):
    return d.to_csv(index=False).encode("utf-8")


def test_price_sample_matches_original_test(past, sample):
    d, status, _ = t.clean_prices(sample, past)
    assert len(status) == len(sample) and (status == t.OK).all()
    told = json.loads(c.RESULTS.read_text(encoding="utf-8"))["prices"]["models"]
    for h, r in t.predict_prices(d, past).items():
        assert not r["seen"].any()
        got = t.table(r, ~r["seen"])
        for name, v in got.items():
            assert v["mae"] == pytest.approx(told[str(h)][name]["mae"]), (h, name)
            assert v["n"] == told[str(h)][name]["n"]


def test_every_bad_row_is_explained(past, sample):
    d = sample[sample.date.str[:7] <= "2025-06"].copy().astype(object)
    first = d.index[:6]
    d.loc[first[0], "price"] = "abc"
    d.loc[first[1], "price"] = -5
    d.loc[first[2], "admin1"] = "Paris"
    d.loc[first[3], "commodity"] = "Gold"
    d.loc[first[4], "date"] = "؟"
    d.loc[first[5], "pricetype"] = "Wholesale"
    d = pd.concat([d, d.tail(2)], ignore_index=True)
    good, status, _ = t.clean_prices(t.read_csv(csv(d)), past)
    assert status[:6].tolist() == ["السعر مفقود أو غير صالح"] * 2 + ["محافظة غير معروفة", "سلعة خارج النموذج", "التاريخ غير مفهوم", "سعر جملة، لا نستعمله"]
    assert (status == "مكرر").sum() == 2 and len(good) == (status == t.OK).sum()


def test_old_currency_and_arabic_names(past, sample):
    d = sample[sample.date.str[:7].between("2025-01", "2025-08")].copy()
    base = t.predict_prices(t.clean_prices(d, past)[0], past)[1]["pred"]["Ridge"]
    d["price"] *= 100
    d["usdprice"] = d.usdprice.astype(float)
    d["admin1"] = d.admin1.map({en: ar for en, ar in c.GOVERNORATES.values()})
    good, status, notes = t.clean_prices(t.read_csv(csv(d)), past)
    assert (status == t.OK).all() and "القديمة" in notes[0]
    assert np.allclose(good.price.median(), sample[sample.date.str[:7].between("2025-01", "2025-08")].price.median())
    assert len(t.predict_prices(good, past)[1]["pred"]["Ridge"]) == len(base)


def test_seen_rows_are_marked(past, sample):
    raw = pd.read_csv(c.WFP_FILE, low_memory=False)
    raw = raw[raw.date.str[:7].between("2024-06", "2025-06") & (raw.pricetype == "Retail")]
    r = t.predict_prices(t.clean_prices(t.read_csv(csv(raw)), past)[0], past)[1]
    target = r["cases"].target
    assert (r["seen"] == (target < c.PRICE_TEST_START)).all() and r["seen"].any() and (~r["seen"]).any()


def test_one_month_file_uses_our_history(past, sample):
    d = sample[sample.date.str[:7] == "2026-08"]
    r = t.predict_prices(t.clean_prices(d, past)[0], past)
    assert set(r) == {1, 3} and set(r[3]["cases"].target) == {"2026-08"}


def test_file_without_market(past, sample):
    d = sample.drop(columns=["market", "market_id", "usdprice", "pricetype"]).drop_duplicates(["date", "admin1", "commodity"])
    good, _, notes = t.clean_prices(t.read_csv(csv(d)), past)
    assert "market" in notes[0] and len(t.predict_prices(good, past)[1]["y"]) > 100


def test_wheat_file(past):
    raw = t.read_csv(t.WHEAT_SAMPLE.read_bytes())
    d, status, _, r = t.predict_wheat(raw)
    assert (status == t.OK).all() and not r["seen"].any() and np.isnan(r["y"][-1])
    assert t.table(r, ~r["seen"])[r["chosen"]]["n"] == 14
    # الأسطر الناقصة تُستبعد مع السبب، والسنة السابقة تُستكمل
    raw = raw.drop(columns="prev_yield")
    raw.loc[0, "temp"] = np.nan
    raw.loc[1, "rain_spring"] = -4
    d2, status, notes, _ = t.predict_wheat(raw)
    assert status[0] == "قيمة مفقودة" and "rain_spring" in status[1] and len(d2) == 13
    assert np.allclose(d2.predicted, d.predicted[2:], atol=1e-3) and notes
    # بلا yield: توقع فقط
    assert t.table(t.predict_wheat(raw.drop(columns="yield"))[3], np.ones(13, bool)) == {}


@pytest.mark.parametrize("raw", [b"", b"date,admin1\n", b"a;b\n1;2\n", b"date,price\n2025-01-15,4\n", b"season,temp\n2020,3\n", b"price,price\n1,2\n",
                                 "date,admin1,commodity,price\n2025-01-15,باريس,ذهب,3\n".encode()])
def test_broken_files_give_a_clear_message(raw, past):
    with pytest.raises(t.BadFile):
        d = t.read_csv(raw)
        t.clean_prices(d, past) if t.kind(d) == "prices" else t.predict_wheat(d)


def test_wheat_test_model_never_saw_the_test_years():
    import pickle
    m = pickle.loads((c.MODELS / "wheat_test_yield.pkl").read_bytes())
    assert m["last_train"] < c.WHEAT_TEST_START
