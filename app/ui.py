"""الألوان والمكونات المشتركة بين الصفحات. كل الأرقام تُقرأ من reports/results.json."""
import base64
import json
import re

import numpy as np
import pandas  # noqa: F401  يفحصها Plotly في كل رسم، فيجب أن يكتمل تحميلها قبله
import streamlit as st
from plotly.subplots import make_subplots

from src import config as c

INK, MUTED, LINE = "#1B2A22", "#5B6B62", "#E3E8E0"
GREEN, WHEAT, RAIN, UP = "#15803D", "#E0A100", "#0284C7", "#DC2626"
PLOT_FONT = dict(family="Plex, Dubai, Tahoma, sans-serif", size=14, color=INK)
MONO = "Mono, Consolas, monospace"
MONTHS = ["كانون الثاني", "شباط", "آذار", "نيسان", "أيار", "حزيران", "تموز", "آب", "أيلول",
          "تشرين الأول", "تشرين الثاني", "كانون الأول"]
DISCLAIMER = "توقع إحصائي لأغراض تعليمية، وليس نصيحة للشراء أو التخزين."

LOGO = """<svg viewBox="0 0 40 40" aria-hidden="true"><rect width="40" height="40" rx="9" fill="#15803D"/>
<path d="M20 34V13M9 15h22" stroke="#fff" stroke-width="2.4" stroke-linecap="round"/>
<path d="M4.5 24a5 5 0 0 0 9 0zM26.5 24a5 5 0 0 0 9 0z" fill="#F4C430"/>
<path d="M9 15l-4 9M9 15l4 9M31 15l-4 9M31 15l4 9" stroke="#fff" stroke-width="1.4"/>
<path d="M20 4c3 3 3 6 0 9c-3-3-3-6 0-9z" fill="#F4C430"/></svg>"""


def svg(markup, cls="", alt=""):
    """يحذف Streamlit وسوم SVG من HTML، لذلك نعرض الرسم صورةً مضمّنة داخل الصفحة."""
    markup = re.sub(r"^<svg", '<svg xmlns="http://www.w3.org/2000/svg"', markup.strip())
    data = base64.b64encode(markup.encode("utf-8")).decode()
    return f'<img class="{cls}" alt="{alt}" src="data:image/svg+xml;base64,{data}">'


BRAND = f"""<div class="brand">{svg(LOGO)}<div><b>ميزان</b><span>الأمن الغذائي في سورية</span></div></div>"""
CSS = """<style>
/* الاتجاه من اليمين إلى اليسار */
.stApp{direction:rtl}
.stApp [data-testid="stSidebar"]{border-left:1px solid #DCE5D8;border-right:0}
.stPlotlyChart,[data-testid="stSlider"] [data-baseweb="slider"]{direction:ltr}
[data-baseweb="popover"] ul{direction:rtl;text-align:right}
.stApp h1,.stApp h2,.stApp h3{letter-spacing:0}
[data-testid="stMainBlockContainer"]{max-width:1400px;padding:0 clamp(16px,3vw,40px) 48px}
[data-testid="stHeader"]{background:transparent}
[data-testid="stSidebar"]{background:linear-gradient(#fff,#EEF7EE)}
.n{font-family:Mono,Consolas,monospace;direction:ltr;unicode-bidi:isolate;display:inline-block;white-space:nowrap}
.sub{color:#5B6B62}.sm{font-size:14px}
p.sub,p.sm{margin:0}
/* الشريط الجانبي */
[data-testid="stSidebar"][data-collapsed="true"],[data-testid="stSidebar"][aria-expanded="false"]{visibility:hidden}
.brand{display:flex;gap:10px;align-items:center;margin:-18px 0 4px}.brand img{width:40px;flex:none}
.brand b{display:block;font-size:25px;line-height:1.2}.brand span{font-size:13px;color:#5B6B62}
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]{height:42px;min-height:42px;margin:0;box-sizing:border-box;padding:8px 14px;border-radius:10px}
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] p{font-size:16px;font-weight:500}
.st-key-nav_on [data-testid="stPageLink-NavLink"]{background:#15803D!important}
[data-testid="stSidebar"] .st-key-nav_on [data-testid="stPageLink-NavLink"] p{color:#fff;font-weight:600}
/* Streamlit يحجز لكل رابط 40 بكسلًا فقط، والزر أطول منها. نترك الارتفاع لحجم الزر كي لا تتلاصق الأقسام */
[data-testid="stSidebar"] [data-testid="stVerticalBlock"]{gap:6px}
[data-testid="stSidebar"] [class*="st-key-nav_"],[data-testid="stSidebar"] [class*="st-key-nav_"] [data-testid="stElementContainer"],[data-testid="stSidebar"] [data-testid="stPageLink"]{height:42px!important;min-height:42px;flex:none}
[data-testid="stSidebar"] [data-testid="stPageLink"]>div{margin:0;padding:0;height:42px}
.navhead{margin:8px 0 0;padding:0 14px 5px;font-size:14px;font-weight:500;color:#5B6B62;line-height:1.5}
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]{gap:11px}
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] [data-testid="stIconMaterial"]{font-size:21px;color:#15803D;transition:transform .2s ease}
[data-testid="stSidebar"] .st-key-nav_on [data-testid="stPageLink-NavLink"] [data-testid="stIconMaterial"]{color:#fff}
.later{border-top:1px solid #DCE5D8;padding:14px 12px 0;font-size:14px;color:#5B6B62}.later b{color:#1B2A22}
.later ul{list-style:none;padding:0;margin:4px 0 0}.later li{padding:3px 0;margin:0}
/* رؤوس الصفحات */
.hero,.band{margin-inline:calc(-1*clamp(16px,3vw,40px));position:relative;overflow:hidden}
.hero{height:460px;background:#CFEAF8}.hero>img{position:absolute;inset:0;width:100%;height:100%;max-width:none;object-fit:cover;object-position:50% 100%}
.hero div,.band{padding:44px clamp(16px,3vw,40px) 0}
.hero div{position:relative}
.hero .t,.band .t{font-size:clamp(29px,3.6vw,42px);line-height:1.3;font-weight:700;margin:0;max-width:16em;text-wrap:balance}
.hero p,.band p{font-size:17px;line-height:1.7;margin:10px 0 0;max-width:44em;text-wrap:balance}
.hero p.by{display:inline-block;margin-top:14px;padding:5px 14px;border-radius:999px;background:rgba(255,255,255,.78);font-size:15px}
/* Streamlit يضبط محاذاة العناصر إلى اليسار، فنعيدها إلى بداية السطر العربي (اليمين) */
.stApp [data-testid="stElementContainer"],.stApp [data-testid="stMarkdownContainer"]{text-align:start}
.stApp [data-testid="stMarkdownContainer"] ul,.stApp [data-testid="stMarkdownContainer"] ol{text-align:start}
[data-testid="stMarkdownContainer"] ul{list-style:none;padding:0;margin:0 0 .6em}
[data-testid="stMarkdownContainer"] li{position:relative;margin:0;padding:.3em 1.5em .3em .5em;line-height:1.85;border-radius:8px}
[data-testid="stMarkdownContainer"] li::before{content:"";position:absolute;right:.35em;top:1.05em;width:7px;height:7px;border-radius:50%;background:#15803D}
.band{padding-bottom:26px;border-bottom:1px solid #DCE5D8}
.band.green{background:linear-gradient(90deg,#CDEBD5,#EAF6EC)}.band.lab{background:linear-gradient(90deg,#D9D3F5,#F3F1FC)}.band.hot{background:linear-gradient(90deg,#FFD2B0,#FFF3E8)}.band.rain{background:linear-gradient(90deg,#B9E1F7,#EAF6FD)}.band.mix{background:linear-gradient(90deg,#FFE39A,#F3F7E4 45%,#CBE8F8)}.band.wheat{background:linear-gradient(90deg,#FFE9A8,#FFF7DD)}
/* المؤشرات */
.kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px;position:relative}
.st-key-kpis_over{margin-top:-80px;position:relative;z-index:1}
.kpis>div{border-radius:12px;padding:16px 18px;border:1px solid;background:#fff}
.kpis .up{background:#FFF0EE;border-color:#F6C6C0}.kpis .rain{background:#E6F4FC;border-color:#B5DDF3}
.kpis .wheat{background:#FFF5D3;border-color:#EED486}.kpis .green{background:#E6F5EA;border-color:#B4DDC0}
.kpis b{font-weight:600;font-size:15px;display:block}.kpis .v{font-size:32px;font-weight:700;line-height:1.4}
.kpis small{display:block;font-size:14px;color:#46564D;line-height:1.6}
/* البطاقات */
.st-key-map_card,.st-key-chart_card,.st-key-why_card,.st-key-vs_card,.st-key-ctl_card,.st-key-curve_card,.st-key-res_card,[class*="st-key-card_"],[data-testid="stExpander"] details{background:#fff}
[data-testid="stButtonGroup"] button{border:1px solid #CBD6C8!important;border-radius:8px!important;margin:0 0 0 6px!important;min-height:40px}
[data-testid="stButtonGroup"] button[aria-checked="true"]{background:#15803D!important;border-color:#15803D!important}
[data-testid="stButtonGroup"] button[aria-checked="true"] *{color:#fff!important}
[data-testid="stExpander"] summary p{font-size:16px;font-weight:600}
.stApp a{color:#15803D}
.ttl{font-size:21px;font-weight:700;line-height:1.5;margin:0}
.res .v{font-size:50px;font-weight:700;line-height:1.25}
.res dl{margin:14px 0 0}.res dl div{display:flex;justify-content:space-between;gap:10px;border-top:1px solid #E3E8E0;padding:9px 0;font-size:15px}
.res dt{font-weight:400}.res dd{margin:0}
.res img{width:13px;display:inline-block;margin-left:7px}
.fac{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr) 4.4em;gap:4px 12px;align-items:center;font-size:15px;padding:7px 0}
.fac .t{direction:ltr;position:relative;height:16px}.fac .t::before{content:"";position:absolute;left:50%;top:-8px;bottom:-8px;width:1px;background:#AEBBAF}
.fac i{position:absolute;top:0;height:16px}.fac .n{text-align:left;font-size:14px}
.fac.sum{border-top:1px solid #E3E8E0;padding-top:12px;font-weight:600}
.tb{overflow-x:auto}.tb table{width:100%;border-collapse:collapse;font-size:15px}
.tb th,.tb td{text-align:right;padding:9px 6px;border:0;border-bottom:1px solid #E3E8E0;background:none}.tb th{font-weight:600;color:#1B2A22}
.tb tr.me td{background:#E6F5EA;font-weight:600}.tb tr.base td{background:#F3F5F0}
.legend{display:flex;flex-wrap:wrap;gap:4px 18px;font-size:14px;color:#5B6B62}.legend span{display:flex;gap:7px;align-items:center}
.legend img{width:30px;height:12px}
.verdict{border-radius:12px;padding:14px 18px;font-size:16px;line-height:1.75;background:#FFF0EE;border:1px solid #F6C6C0}
.verdict.good{background:#E6F5EA;border-color:#B4DDC0}
.warn{border:1px solid #E9B9B9;background:#fff;border-radius:10px;padding:12px 16px;font-weight:500}
.read{font-size:15.5px;line-height:1.85;margin:0;color:#33433A}.read b{color:#1B2A22}
[data-testid="stSliderTickBar"]{direction:ltr}
code,.katex{direction:ltr;unicode-bidi:isolate}pre{direction:ltr;text-align:left!important}
.steps{margin-top:18px;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}.steps>div{background:#fff;border:1px solid #DCE5D8;border-radius:12px;padding:15px 18px;font-size:15px;line-height:1.75}
.trap{display:flex;gap:14px;align-items:flex-start}.trap .k{flex:none;width:42px;height:42px;border-radius:12px;background:#B4490B;color:#fff;font:700 21px/42px Mono,Consolas,monospace;text-align:center}
.trap h3{font-size:21px;line-height:1.5;margin:0;padding:0;font-weight:700}.trap p{margin:2px 0 0;font-size:15.5px;line-height:1.8;color:#46564D}
.done{display:inline-block;border-radius:8px;padding:4px 12px;font-size:14.5px;font-weight:500;background:#E6F5EA;color:#14532D;margin-top:8px}.done.mid{background:#FFF5D3;color:#6B4A00}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:12px}.pair>div{border-radius:12px;padding:14px 16px;border:1px solid}.pair .bad{background:#FFF0EE;border-color:#F6C6C0}.pair .ok{background:#E6F5EA;border-color:#B4DDC0}
.pair b{display:block;font-size:15px;font-weight:600}.pair .v{display:block;text-align:right;font-size:32px;font-weight:700;line-height:1.35}.pair small{font-size:14px;color:#46564D;line-height:1.6;display:block}
.cards{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}.cards>div{border:1px solid #DCE5D8;border-radius:12px;padding:14px 18px;font-size:15px;line-height:1.8;background:#FBFCF9}
.cards b{display:block;font-size:17px}.cards a{overflow-wrap:anywhere}@media(max-width:900px){.cards{grid-template-columns:minmax(0,1fr)}}
[data-baseweb="tag"]{gap:6px}
[data-testid="stCheckbox"] label>div:first-of-type{direction:ltr}
.steps b{display:block;font-size:17px}
.tb .off{color:#5B6B62;background:#F1F4EE;border-radius:6px;padding:1px 8px;font-size:14px}
[data-testid="stButtonGroup"] [role="radiogroup"],[data-testid="stButtonGroup"]>div{flex-wrap:wrap!important;-webkit-mask-image:none!important;mask-image:none!important}
@media(max-width:900px){.tb td,.tb th{padding-inline:4px!important;font-size:14px}.tb .n{font-size:13.5px}.tb .off{font-size:12.5px;padding:1px 5px}}
@media(max-width:900px){.steps{grid-template-columns:minmax(0,1fr)}}
.foot{border-top:1px solid #E3E8E0;padding-top:12px;font-size:14px;color:#5B6B62;line-height:1.8}
.lanes{display:grid;grid-template-columns:minmax(0,1fr) 28px minmax(0,1fr) 28px minmax(0,1fr) 28px minmax(0,1.05fr);gap:12px 6px;align-items:center}
.lanes>div{border-radius:10px;padding:13px 15px;border:1px solid;height:100%}
.lanes b{display:block;font-size:16px}.lanes div span{font-size:14px;color:#46564D;line-height:1.6;display:block}
.lanes .r{background:#E6F4FC;border-color:#B5DDF3}.lanes .w{background:#FFF5D3;border-color:#EED486}
.lanes .p{background:#FFF0EE;border-color:#F6C6C0}.lanes .g{background:#E6F5EA;border-color:#B4DDC0}
.lanes .end{grid-column:7;grid-row:1/3;background:#15803D;border-color:#15803D;color:#fff;display:flex;flex-direction:column;justify-content:center}
.lanes .end span{color:#fff}.lanes img{height:14px;width:28px}
.ear{background:#FFF8E1;border:1px solid #F0E0A8;border-radius:12px;padding:18px;text-align:center}
.ear img{height:330px;max-width:100%;display:block;margin:0 auto}.ear .v{font-size:48px;font-weight:700;line-height:1.2}
/* صندوق رفع الملف بالعربية */
[data-testid="stFileUploaderDropzone"]{background:#F4FAF5;border:2px dashed #8CC7A0;border-radius:12px;padding:20px;gap:12px;transition:background-color .2s ease,border-color .2s ease}
[data-testid="stFileUploaderDropzone"]:hover{background:#E6F5EA;border-color:#15803D}
[data-testid="stFileUploaderDropzone"] button p{font-size:0}[data-testid="stFileUploaderDropzone"] button p::after{content:"اختر ملف CSV";font-size:16px}
[data-testid="stFileUploaderDropzoneInstructions"] span{font-size:0}[data-testid="stFileUploaderDropzoneInstructions"] span::after{content:"أو اسحبه إلى هنا، حتى 200 ميغابايت";font-size:14px}
/* حركة رسوم Plotly: الأعمدة تنمو من الصفر، والخطوط تُرسم من اليسار، والنقاط تظهر بعدها */
.js-plotly-plot .bars .point path{transform-box:fill-box;animation:grow-y .75s cubic-bezier(.2,.8,.2,1) both;transition:filter .15s ease,opacity .15s ease}
.js-plotly-plot .bars .point path{transform-origin:50% 100%}
[class*="st-key-rank_"] .bars .point path,[class*="st-key-flat_"] .bars .point path{animation-name:grow-x;transform-origin:0 50%}
.js-plotly-plot .scatterlayer .js-line,.js-plotly-plot .scatterlayer .fills{animation:wipe 1.1s ease-out backwards}
.js-plotly-plot .scatterlayer .points path{animation:fade .5s ease-out .35s both;transition:stroke-width .15s ease,filter .15s ease}
.js-plotly-plot .bartext{animation:fade .4s ease-out .5s both}
.js-plotly-plot .bars .point path:hover{filter:brightness(.88) saturate(1.3)}.js-plotly-plot .scatterlayer .points path:hover{filter:brightness(.85);stroke-width:5px!important}
@keyframes grow-y{from{scale:1 0}}@keyframes grow-x{from{scale:0 1}}@keyframes fade{from{opacity:0}}@keyframes wipe{from{clip-path:inset(-10px 100% -10px -10px)}to{clip-path:inset(-10px)}}
/* التفاعل عند مرور المؤشر: ارتفاع خفيف وظل بلون البطاقة. لا يعمل على شاشات اللمس */
.kpis>div,.pair>div,.steps>div,.cards>div,.lanes>div,.ear,.verdict,.warn,.stage,.done,[class*="st-key-card_"],[class*="_card"],[data-testid="stExpander"] details,[data-testid="stAlertContainer"],
.stApp button,.stApp a,.tb td,.legend span,.fac,.res dl div,.hero>img,.ear img,.trap .k,.brand img,.kpis .v,[data-testid="stMarkdownContainer"] li,[data-baseweb="select"]>div,[data-baseweb="input"]{transition:transform .2s ease,box-shadow .2s ease,border-color .2s ease,background-color .2s ease,color .2s ease}
.kpis>div,.pair>div,.steps>div,.cards>div{--glow:21,128,61;position:relative;overflow:hidden}
.kpis .up,.pair .bad{--glow:220,38,38}.kpis .rain,.lanes .r{--glow:2,132,199}.kpis .wheat,.lanes .w,.ear{--glow:202,138,4}.lanes .p{--glow:220,38,38}
.kpis>div::after,.pair>div::after,.steps>div::after,.cards>div::after{content:"";position:absolute;inset:0 0 auto 0;height:4px;background:rgb(var(--glow));transform:scaleX(0);transform-origin:right;transition:transform .3s ease}
@media(hover:hover){
.kpis>div:hover,.pair>div:hover,.steps>div:hover,.cards>div:hover,.lanes>div:hover,.ear:hover,.stage:hover{transform:translateY(-4px);border-color:rgb(var(--glow,21,128,61));box-shadow:0 14px 28px -14px rgba(var(--glow,21,128,61),.6)}
.kpis>div:hover::after,.pair>div:hover::after,.steps>div:hover::after,.cards>div:hover::after{transform:scaleX(1)}
.kpis>div:hover .v,.pair>div:hover .v{color:rgb(var(--glow));filter:brightness(.8)}
[class*="st-key-card_"]:hover,[class*="_card"]:hover,[data-testid="stExpander"] details:hover{border-color:#8CC7A0!important;box-shadow:0 16px 34px -22px rgba(21,128,61,.6)}
.verdict:hover,.warn:hover,[data-testid="stAlertContainer"]:hover{transform:translateY(-2px);box-shadow:0 10px 22px -14px rgba(27,42,34,.5)}
.tb tr:hover td{background:#EAF6EC}.tb tr.me:hover td{background:#CFEBD7}.tb tr.base:hover td{background:#E4EADF}
.fac:not(.sum):hover,.res dl div:hover,[data-testid="stMarkdownContainer"] li:hover{background:#F0F8F1}
.legend span:hover{color:#1B2A22;transform:translateY(-1px)}
.done:hover{transform:translateX(-3px)}
[data-testid="stSidebar"] [class*="st-key-nav_"]:not(.st-key-nav_on) a:hover{background:#DDF0E2!important;transform:translateX(-4px)}
[data-testid="stSidebar"] [class*="st-key-nav_"]:not(.st-key-nav_on) a:hover p{color:#14532D}
.st-key-nav_on a:hover{box-shadow:0 8px 18px -10px rgba(21,128,61,.9)}
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover [data-testid="stIconMaterial"]{transform:scale(1.15)}
.brand:hover img{transform:rotate(-8deg) scale(1.08)}
.hero:hover>img{transform:scale(1.025)}.hero>img{transform-origin:50% 100%}.ear:hover img{transform:rotate(2deg) scale(1.02)}
[data-testid="stButtonGroup"] button:hover:not([aria-checked="true"]){border-color:#15803D!important;background:#E6F5EA!important;transform:translateY(-1px)}
.stApp [data-testid="stBaseButton-primary"]:hover:enabled{transform:translateY(-2px);box-shadow:0 12px 22px -10px rgba(21,128,61,.8)}
.stApp [data-testid="stBaseButton-secondary"]:hover:enabled{border-color:#15803D;color:#14532D;background:#E6F5EA;transform:translateY(-2px)}
[data-baseweb="select"]>div:hover,[data-baseweb="input"]:hover{border-color:#15803D!important;box-shadow:0 0 0 3px rgba(21,128,61,.12)}
[data-testid="stSlider"] [role="slider"]{transition:box-shadow .2s ease}[data-testid="stSlider"] [role="slider"]:hover{box-shadow:0 0 0 8px rgba(21,128,61,.18)}
[data-testid="stExpander"] summary:hover p{color:#15803D}
}
@media(prefers-reduced-motion:reduce){.stApp *,.stApp *::after{transition:none!important;animation:none!important}.stApp :hover{transform:none!important}}
@media(max-width:900px){
.kpis{grid-template-columns:repeat(2,minmax(0,1fr))}.kpis .v{font-size:26px}
.lanes{display:flex;flex-direction:column;align-items:stretch}.lanes>div{height:auto}.lanes img{align-self:center;transform:rotate(-90deg);margin:6px 0}
.lanes .mid{display:none}.lanes .end{order:1}
}
</style>"""

DEFAULTS = {"food_span": "3 سنوات", "food_unit": "بالليرة الجديدة", "task": "yield", "part": "المحافظة", "lab_model": "Lasso", "degree": 1, "rate": 0.1, "split_model": "Gradient Boosting", "measure": "الإنتاجية", "station": "all", "period": "كل المواسم", "commodity": "flour", "gov": "aleppo", "horizon": 3, "span": "آخر سنتين"}


@st.cache_resource(show_spinner=False)
def warm_up():
    """يحمّل Plotly أجزاءه عند أول رسم، وقد يتعطل إن فُتحت نافذتان معًا. فنحمّلها مرة واحدة هنا قبل أي صفحة."""
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True)
    for add in (fig.add_scatter, fig.add_bar):
        add(x=[1, 2], y=np.array([1., 2.]), marker=dict(color=INK, line=dict(width=1)), hovertemplate="%{y}", row=1, col=1)
    fig.add_hline(y=1, line=dict(color=INK))
    fig.add_vrect(x0=1, x1=2, fillcolor=INK, opacity=.1)
    fig.add_annotation(x=1, y=1, text="", font=dict(size=14))
    fig.update_layout(font=PLOT_FONT, hoverlabel=dict(font=dict(size=14)), margin=dict(l=1))
    fig.update_xaxes(tickfont=dict(size=13))
    fig.update_yaxes(tickfont=dict(size=13))
    fig.to_json()


def setup():
    warm_up()
    st.html(CSS)
    if not c.RESULTS.exists():
        st.error("لا توجد نتائج بعد. شغّل الأمر: python -m src.train")
        st.stop()
    for k, v in DEFAULTS.items():       # يحفظ اختيار المستخدم عند الانتقال بين الصفحات
        st.session_state[k] = st.session_state.get(k, v)


@st.cache_data
def _read(mtime):
    return json.loads(c.RESULTS.read_text(encoding="utf-8"))


def results():
    return _read(c.RESULTS.stat().st_mtime)


def n(text):
    """رقم معزول الاتجاه، حتى لا تنتقل الإشارة إلى الطرف الآخر داخل النص العربي."""
    return f'<span class="n">{text}</span>'


def signed(v, d=1):
    v = round(v, d) + 0.0
    return f"{'+' if v > 0 else '−' if v < 0 else ''}{abs(v):.{d}f}"


def month_name(m):
    """'2026-08' ← 'آب 2026'"""
    y, k = m.split("-")
    return f"{MONTHS[int(k) - 1]} {y}"


def shift(m, k):
    y, x = map(int, m.split("-"))
    i = y * 12 + x - 1 + k
    return f"{i // 12}-{i % 12 + 1:02d}"


def months(first, last):
    out = [first]
    while out[-1] < last:
        out.append(shift(out[-1], 1))
    return out


def month_ticks(names, start=0):
    """مواضع نصوص المحور: سنة عند كل كانون الثاني، أو شهر من كل ثلاثة إذا كانت الفترة قصيرة."""
    if len(names) - start > 26:
        return [(i, m[:4]) for i, m in enumerate(names) if m[5:] == "01"]
    return [(i, m) for i, m in enumerate(names) if m[5:] in ("01", "04", "07", "10")]


def commodity_ar(k):
    return c.COMMODITIES[k]["ar"]


def gov_ar(k):
    return c.GOVERNORATES[k][1]


def title(text, sub=""):
    st.html(f'<p class="ttl" role="heading" aria-level="2">{text}</p>' + (f'<p class="sub sm">{sub}</p>' if sub else ""))


def read(html):
    """فقرة تشرح ما يظهر في الرسم."""
    st.html(f'<p class="read">{html}</p>')


def key(body):
    """علامة صغيرة لمفتاح الرسم."""
    return svg(f'<svg viewBox="0 0 30 12">{body}</svg>')


def legend(items):
    st.html('<div class="legend">' + "".join(f"<span>{key(b)}{t}</span>" for b, t in items) + "</div>")


def plot(fig, name, height=340, left=46, right=16, bottom=34):
    """الشكل الموحّد لكل الرسوم."""
    tick = dict(family=MONO, color=MUTED, size=13)
    fig.update_layout(height=height, margin=dict(l=left, r=right, t=10, b=bottom), showlegend=False, font=PLOT_FONT,
                      paper_bgcolor="#fff", plot_bgcolor="#fff",
                      hoverlabel=dict(bgcolor="#fff", bordercolor=LINE, font=dict(color=INK, size=14)))
    fig.update_xaxes(fixedrange=True, tickfont=tick, zeroline=False)
    fig.update_yaxes(fixedrange=True, tickfont=tick, zeroline=False)
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False}, key=name)


def row_names(fig, names):
    """اسم كل صف فوق خطه عند اليمين، حتى يبقى عرض الرسم كاملًا على الهاتف."""
    for i, name in enumerate(names):
        fig.add_annotation(x=1, xref="paper", xanchor="right", y=i, yref="y", yanchor="bottom", yshift=9, text=f"\u202b{name}\u202c",
                           showarrow=False, font=dict(size=14, color=INK))
    fig.update_yaxes(showgrid=False, showticklabels=False, range=[-.55, len(names) - .3])


def table(head, rows, classes=None):
    """جدول بسيط. rows: قوائم نصوص HTML، وclasses: صنف كل سطر (me أو base أو فارغ)."""
    classes = classes or [""] * len(rows)
    body = "".join(f'<tr class="{k}">' + "".join(f"<td>{v}</td>" for v in r) + "</tr>" for r, k in zip(rows, classes))
    st.html('<div class="tb"><table><tr>' + "".join(f"<th>{h}</th>" for h in head) + f"</tr>{body}</table></div>")


def warning():
    st.html(f'<div class="warn">{DISCLAIMER}</div>')
