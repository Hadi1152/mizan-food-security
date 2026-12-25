"""تشغيل كل صفحة والتأكد من خلوها من الأخطاء."""
import pytest
from streamlit.testing.v1 import AppTest

from src import config as c


@pytest.mark.parametrize("page", [None, "views/forecast.py", "views/scenario.py", "views/climate.py", "views/reality.py", "views/lab.py", "views/traps.py",
                                  "views/food.py", "views/compare.py", "views/test.py", "views/train.py", "views/about.py"])
def test_page_runs(page):
    at = AppTest.from_file(str(c.ROOT / "app" / "main.py"), default_timeout=60).run()
    if page:
        at.switch_page(page).run()
    assert not at.exception


def test_every_commodity_and_governorate():
    at = AppTest.from_file(str(c.ROOT / "app" / "main.py"), default_timeout=60).run()
    at.switch_page("views/forecast.py").run()
    for k in c.COMMODITIES:
        at.selectbox(key="commodity").set_value(k).run()
        assert not at.exception, k
    for g in c.GOVERNORATES:
        at.selectbox(key="gov").set_value(g).run()
        assert not at.exception, g


def test_calculator_extremes():
    at = AppTest.from_file(str(c.ROOT / "app" / "main.py"), default_timeout=60).run()
    at.switch_page("views/scenario.py").run()
    for rain in (100, 550):
        at.slider(key="rain").set_value(rain).run()
        assert not at.exception


def test_climate_and_reality_choices():
    at = AppTest.from_file(str(c.ROOT / "app" / "main.py"), default_timeout=60).run()
    at.switch_page("views/climate.py").run()
    for k in ("all", *c.STATIONS):
        at.selectbox(key="station").set_value(k).run()
        assert not at.exception, k
    for key, values in {"measure": ["الإنتاج", "المساحة المحصودة"], "period": ["1982–2010", "2011–2024"]}.items():
        for v in values:
            at.segmented_control(key=key).set_value(v).run()
            assert not at.exception, v
    at.switch_page("views/reality.py").run()
    at.segmented_control(key="way").set_value("production").run()
    assert not at.exception


def test_lab_choices():
    at = AppTest.from_file(str(c.ROOT / "app" / "main.py"), default_timeout=60).run()
    at.switch_page("views/lab.py").run()
    for name in ("Ridge", "Lasso", "ElasticNet"):
        at.segmented_control(key="lab_model").set_value(name).run()
        for i in (0, 30):
            at.select_slider(key=f"alpha_{name}").set_value(i).run()
            assert not at.exception, (name, i)
    at.slider(key="degree").set_value(8).run()
    for r in (0.001, 0.5):
        at.select_slider(key="rate").set_value(r).run()
        assert not at.exception, r
    for t in (0.18, 0.22):
        at.select_slider(key="cut").set_value(t).run()
        assert not at.exception, t


def test_food_choices():
    at = AppTest.from_file(str(c.ROOT / "app" / "main.py"), default_timeout=60).run()
    at.switch_page("views/food.py").run()
    at.toggle(key="food_guess").set_value(True).run()
    at.segmented_control(key="food_span").set_value("منذ 2011").run()
    for k in c.COMMODITIES:
        at.selectbox(key="commodity").set_value(k).run()
        assert not at.exception, k
    at.segmented_control(key="food_unit").set_value("بالدولار").run()
    assert not at.exception
    at.multiselect(key="food_govs").set_value([]).run()
    assert not at.exception


def test_compare_and_glossary_choices():
    at = AppTest.from_file(str(c.ROOT / "app" / "main.py"), default_timeout=60).run()
    at.switch_page("views/compare.py").run()
    for task in ("production", "1", "3"):
        at.segmented_control(key="task").set_value(task).run()
        assert not at.exception, task
    for part in ("السلعة", "الفترة"):
        at.segmented_control(key="part").set_value(part).run()
        assert not at.exception, part
    at.switch_page("views/about.py").run()
    at.text_input(key="word").set_value("كلمة غير موجودة").run()
    assert not at.exception


def test_training_console_kinds_and_live_line():
    from app import console
    lines = [("out", t) for t in ("[1/6] Clean", "  → Ridge: 5 settings", "  ~ Ridge | fit 3/25 · alpha=10", "", "──── RESULTS ────",
                                  "  model  MAE", "  Naive  0.05", "  Ridge  0.06")] + [("err", "ValueError: x")]
    assert [k for k, _ in console.classify(lines)] == ["step", "run", "blank", "section", "thead", "trow best", "trow", "error"]
    assert console.activity(lines[:3]) == ("Ridge", "fit 3/25 · alpha=10")
    assert console.current_step(lines) == 1
    page = console.render(lines[:3], "running", "python", new_from=1)
    assert "12.0%" in page and "RUNNING" in page and console.NAME_TEXT["Ridge"] in page
    assert "&lt;script&gt;" in console.render([("out", "<script>")], "done", "python", "exit")


def test_trainer_streams_lines_and_stops(monkeypatch, tmp_path):
    import subprocess
    import sys
    import time

    from app import trainer
    real = subprocess.Popen
    code = "import time;print('[1/6] a', flush=True);time.sleep(30)"
    monkeypatch.setattr(trainer, "HISTORY", tmp_path / "h.json")
    monkeypatch.setattr(trainer.subprocess, "Popen", lambda args, **k: real([sys.executable, "-c", code], **k))
    t = trainer.Trainer()
    assert t.start({}) and not t.start({})          # تدريب واحد فقط في الوقت نفسه
    end = time.time() + 15
    while not t.snapshot()["lines"] and time.time() < end:
        time.sleep(.05)
    assert t.snapshot()["lines"] == [("out", "[1/6] a")]
    t.stop()
    while t.running and time.time() < end:
        time.sleep(.05)
    assert t.snapshot()["state"] == "cancelled" and not (tmp_path / "h.json").exists()


@pytest.mark.parametrize("kind", ["prices", "wheat"])
def test_uploaded_file_page(kind):
    at = AppTest.from_file(str(c.ROOT / "app" / "main.py"), default_timeout=60).run()
    at.switch_page("views/test.py").run()
    at.button(key=f"use_{kind}").click().run()
    assert not at.exception
    assert len(at.dataframe) == 2
    if kind == "prices":
        at.segmented_control(key="test_h").set_value(1).run()
        for v in ("المحافظة", "الشهر"):
            at.segmented_control(key="test_part").set_value(v).run()
            assert not at.exception, v


def test_bad_file_shows_a_message():
    at = AppTest.from_file(str(c.ROOT / "app" / "main.py"), default_timeout=60).run()
    at.session_state["test_file"] = ("x.csv", b"a,b\n1,2\n")
    at.switch_page("views/test.py").run()
    assert not at.exception and "لم أتعرف" in at.error[0].value
