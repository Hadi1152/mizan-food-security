"""نقطة التشغيل: streamlit run app/main.py"""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import ui  # noqa: E402

st.set_page_config(page_title="ميزان | الأمن الغذائي في سورية", page_icon="🌾", layout="wide",
                   initial_sidebar_state="auto")
ui.setup()

GROUPS = {
    "البداية": {"home": ("الرئيسية", "home")},
    "البيانات والتنبؤ": {"food": ("أسعار الغذاء", "sell"), "forecast": ("التنبؤ بالأسعار", "trending_up"), "climate": ("القمح والمناخ", "grass"),
                         "scenario": ("حاسبة السيناريوهات", "calculate")},
    "اختبار النماذج": {"test": ("اختبار بياناتك", "upload_file"), "reality": ("اختبار الواقع", "visibility"), "compare": ("مقارنة النماذج", "bar_chart"),
                       "traps": ("فحص المصداقية", "verified_user")},
    "التعلّم والمشروع": {"lab": ("مختبر الانحدار", "science"), "train": ("إعادة التدريب", "model_training"), "about": ("عن المشروع", "info")},
}
pages = {k: st.Page(f"views/{k}.py", title=t, icon=f":material/{icon}:", url_path="" if k == "home" else k, default=k == "home")
         for group in GROUPS.values() for k, (t, icon) in group.items()}
page = st.navigation(list(pages.values()), position="hidden")

with st.sidebar:
    st.html(ui.BRAND)
    for group, names in GROUPS.items():
        st.html(f'<p class="navhead">{group}</p>')
        for name in names:
            current = pages[name].url_path == page.url_path
            with st.container(key="nav_on" if current else f"nav_{name}"):
                st.page_link(pages[name], width="stretch")

page.run()
