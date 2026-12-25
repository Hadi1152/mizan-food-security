"""رسوم متحركة مكتوبة يدويًا بـ SVG، بلا مكتبات ولا إنترنت. كل الأرقام تصل جاهزة من الصفحة."""
from pathlib import Path

import streamlit as st

ASSETS = Path(__file__).parent / "assets"


def _show(kind, name, data):
    text = lambda f: (ASSETS / f).read_text(encoding="utf-8")
    component = st.components.v2.component(f"mizan_{kind}", html='<div class="box"></div>', css=text("kpis.css" if kind == "kpis" else "charts.css"), js=text(f"{kind}.js"))
    component(data=data, key=name)


def lines(name, x, series, ticks, unit, view=None, height=380, digits=1, log=False, zero=False, ends=True, shades=(), keys=(), label=""):
    """رسم خطي يتحرك عند الظهور وعند تغيير الخيارات.

    x: اسم كل خطوة زمنية. series: قواميس فيها id وname وcolor وy (قائمة بطول x، وNone حيث لا توجد قيمة)،
    ويمكن أن تضيف dash أو dots أو points أو lo وhi،
    أو known: المواضع التي يظهر رقمها عند المرور (الباقي وصل بين نقطتين وليس قيمة محسوبة). ticks: أزواج (الموضع، النص). view: أول موضع وآخره.
    """
    _show("lines", name, {"x": list(x), "series": series, "ticks": [list(t) for t in ticks], "unit": unit, "view": list(view or (0, len(x) - 1)),
                          "height": height, "digits": digits, "log": log, "zero": zero, "floor": 0, "ends": ends,
                          "shades": [list(s) for s in shades], "keys": [list(k) for k in keys], "label": label})


def factors(name, rows, points):
    """ارتباط العوامل، ومعه مواسم العامل المختار.

    rows: قواميس فيها id وname وcolor وaxis وdigits وr وlow وhigh وn. points: موسم في كل سطر، فيه year وy وin (داخل الفترة) وقيمة كل عامل.
    """
    _show("factors", name, {"rows": rows, "points": points})


def kpis(name, cards):
    """بطاقات أرقام يعدّ رقمها حتى قيمته. استعمل card لبناء كل بطاقة."""
    _show("kpis", name, {"cards": cards})


def card(cls, title, value, note, d=0, suffix="", signed=False, spark=None, cap="", at=None, zero=False, small=False):
    """value رقم يُعدّ، أو نص يظهر كما هو. spark: تاريخ القيمة، وcap: ماذا يمثل الخط، وat: موضع النقطة عليه."""
    text = value if isinstance(value, str) else None
    return {"cls": cls, "title": title, "value": None if text is not None else float(value), "text": text, "note": note, "d": d, "suffix": suffix, "signed": signed,
            "spark": None if spark is None else [None if v is None else float(v) for v in spark], "cap": cap, "at": at, "zero": zero, "small": small}
