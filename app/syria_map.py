"""خريطة المحافظات التفاعلية: مكوّن Streamlit بلا إنترنت ولا مكتبات خارجية."""
import json
from pathlib import Path

import streamlit as st

from app import ui
from src import config as c

ASSETS = Path(__file__).parent / "assets"
SHAPES = json.loads((ASSETS / "governorates.json").read_text(encoding="utf-8"))
# موضع الاسم على الخريطة، ثم نهاية خط الإشارة للمحافظات الصغيرة
LABELS = {"damascus": [-18, 352, 49, 383], "aleppo": [158, 118], "rif": [122, 374], "homs": [215, 300], "hama": [118, 214],
          "latakia": [-44, 172, 18, 176], "tartus": [-44, 240, 20, 242], "idlib": [82, 150], "hasaka": [428, 92],
          "deir": [375, 222], "raqqa": [268, 132], "daraa": [-10, 488, 32, 455], "suwayda": [100, 456],
          "quneitra": [-44, 420, 14, 422]}


def draw(prices, changes, now, last, rounded, unit, selected, on_pick):
    """prices وchanges: {المحافظة: {الشهر: القيمة}}. now: تغيّر آخر شهر. on_pick: دالة تُستدعى باسم المحافظة المختارة.

    الحركة عبر الزمن تتم داخل المتصفح، فلا تعيد تشغيل الصفحة عند كل شهر.
    """
    text = lambda f: (ASSETS / f).read_text(encoding="utf-8")
    component = st.components.v2.component("mizan_map", html='<div class="bar"></div><div class="wrap"></div><p class="note" role="status"></p>', css=text("map.css"), js=text("map.js"))
    changes = changes or {g: {last: v} for g, v in now.items()}      # نتائج تدريب قديمة: آخر شهر فقط
    months = ui.months(min(min(v) for v in prices.values()), last)
    cell = lambda table, m, scale: [None if m not in table.get(g, {}) else table[g][m] * scale for g in c.GOVERNORATES]
    data = {"govs": [{"id": g, "name": ar} for g, (_, ar) in c.GOVERNORATES.items()], "months": [ui.month_name(m) for m in months], "unit": unit,
            "price": [cell(prices, m, 1) for m in months], "change": [cell(changes, m, 100) for m in months],
            "rounded": [i for i, m in enumerate(months) if rounded[0] <= m <= rounded[1]], "shapes": SHAPES, "labels": LABELS, "selected": selected}

    def picked():
        on_pick(st.session_state["map"].picked)

    component(data=data, key="map", on_picked_change=picked)
