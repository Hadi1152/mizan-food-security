from html import escape

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app import charts, ui
from app.ui import n
from src import config as c
from src import testdata as t

R = ui.results()
S = st.session_state
COLORS = {"flour": ui.GREEN, "bread": ui.WHEAT, "rice": ui.RAIN, "sugar": "#C2570C", "oil": "#8B5CF6"}
SAMPLES = {"prices": ("أسعار 2025 و2026", t.PRICE_SAMPLE), "wheat": ("مواسم القمح 2011–2025", t.WHEAT_SAMPLE)}

st.html("""<div class="band green"><p class="t" role="heading" aria-level="1">اختبار بياناتك</p>
<p>ارفع ملف CSV لم يره النموذج، وشاهد عيناته كاملةً، ثم توقع النموذج لكل حالة وخطأه فيها. النماذج لا تتعلم من ملفك، ولا يُحفظ الملف.</p></div>""")


@st.cache_resource(show_spinner=False)
def history(mtime):
    return t.history()


@st.cache_data(show_spinner=False, max_entries=4)
def analyse(raw, version):
    """version يتغيّر بعد إعادة التدريب، فلا نعرض نتيجة نموذج قديم."""
    d = t.read_csv(raw)
    kind = t.kind(d)
    if kind == "wheat":
        good, status, notes, r = t.predict_wheat(d)
        return {"kind": kind, "raw": d, "good": good, "status": status, "notes": notes, "runs": {0: r}}
    good, status, notes = t.clean_prices(d, history(c.WFP_FILE.stat().st_mtime))
    return {"kind": kind, "raw": d, "good": good, "status": status, "notes": notes, "odd": t.flag_outliers(good), "runs": t.predict_prices(good, history(c.WFP_FILE.stat().st_mtime))}


def keep_upload():
    if S.upload is not None:
        S.test_file = (S.upload.name, S.upload.getvalue())


def lines(*names):
    return "<br>".join(n(x) for x in names)


def use_sample(kind):
    S.test_file = (SAMPLES[kind][1].name, SAMPLES[kind][1].read_bytes())


a, b = st.columns([1, 1.25])
with a.container(border=True, key="card_drop", height="stretch"):
    ui.title("1. اختر الملف")
    st.file_uploader("ملف CSV", type=["csv"], key="upload", on_change=keep_upload, label_visibility="collapsed")
    st.html('<p class="sub sm">أو جرّب ملفًا جاهزًا لم تره النماذج:</p>')
    for kind, (name, path) in SAMPLES.items():
        x, y = st.columns([1.6, 1])
        x.button(name, key=f"use_{kind}", icon=":material/science:", width="stretch", on_click=use_sample, args=(kind,))
        y.download_button("تحميل", path.read_bytes(), file_name=path.name, mime="text/csv", key=f"get_{kind}", icon=":material/download:", width="stretch")
with b.container(border=True, key="card_format", height="stretch"):
    ui.title("صيغة الملف", "يتعرف البرنامج على نوع الملف من أسماء أعمدته")
    ui.table(["النوع", "الأعمدة المطلوبة", "أعمدة اختيارية"], [
        ["أسعار الغذاء", lines("date, admin1", "commodity, price"), lines("market, usdprice", "pricetype")],
        ["مواسم القمح", lines("season, temp", "spring_max", "rain_autumn", "rain_winter", "rain_spring"), lines("prev_yield", "yield")]])
    ui.read("ملف WFP من موقع HDX يعمل كما هو. تُقبل أسماء المحافظات والسلع بالعربية أو الإنكليزية. وإذا كان ملف القمح بلا yield، نعرض التوقع فقط دون قياس الخطأ.")

if "test_file" not in S:
    st.html("""<div class="steps"><div><b>عيناتك كاملة</b>كل سطر في الملف مع حالته: صالح، أو مكرر، أو ناقص، والسبب.</div>
<div><b>تحليل مباشر</b>جودة البيانات، ثم خطأ كل نموذج مقابل التوقع الساذج.</div><div><b>كل حالة وحدها</b>المتوقع والحقيقي والخطأ في كل محافظة وسلعة وشهر، مع ملف للتحميل.</div></div>""")
    ui.warning()
    st.stop()

name, raw = S.test_file
saved = list(c.MODELS.glob("*test*.pkl"))
if len(saved) < 3:
    st.info("نماذج هذه الصفحة غير محفوظة بعد. افتح «إعادة التدريب» وشغّل التدريب مرة واحدة (نحو دقيقة).")
    st.stop()
try:
    with st.spinner("نقرأ الملف ونحسب التوقعات…"):
        A = analyse(raw, max(p.stat().st_mtime for p in saved))
except t.BadFile as e:
    st.error(f"{name}: {e}", icon=":material/error:")
    st.stop()

wheat = A["kind"] == "wheat"
data, good, status = A["raw"], A["good"], A["status"]
valid = int((status == t.OK).sum())
if wheat:
    period = f"{good.season.min()} – {good.season.max()}"
    where = f"{len(good)} موسمًا"
else:
    period = f"{good.month.min()} – {good.month.max()}"
    where = f"{good.gov.nunique()} محافظة و{good[good.commodity != 'fuel'].commodity.nunique()} سلع"
share = 100 if valid == len(data) else min(99.9, valid / len(data) * 100)
main = A["runs"][max(A["runs"])]
fresh, seen = sum(int((~r["seen"] & ~np.isnan(r["y"])).sum()) for r in A["runs"].values()), sum(int(r["seen"].sum()) for r in A["runs"].values())
charts.kpis("test_kpis", [
    charts.card("rain", "أسطر الملف", len(data), f'{len(data.columns)} عمودًا في <span class="n" style="white-space:normal;overflow-wrap:anywhere">{escape(name)}</span>'),
    charts.card("green" if valid == len(data) else "wheat", "أسطر صالحة", share, f"{n(f'{valid:,}')} صالحًا، واستبعدنا {n(f'{len(data) - valid:,}')}", d=0 if share == 100 else 1, suffix="%"),
    charts.card("wheat", "الفترة", period, where, small=True),
    charts.card("green" if fresh else "up", "حالات اختبار جديدة", fresh,
                f"لم يرها النموذج. واستبعدنا {n(f'{seen:,}')} رآها في التدريب" if seen else "لم يرَ النموذج أي حالة منها في التدريب")])
for text in A["notes"]:
    st.info(text, icon=":material/info:")

# ---------------------------------------------------------------- العينات
with st.container(border=True, key="card_rows"):
    counts = status.value_counts()
    a, b = st.columns([1.4, 1], vertical_alignment="bottom")
    with b:
        options = ["كل الأسطر", *counts.index]
        pick = st.selectbox("اعرض", options, format_func=lambda k: f"{k} ({len(data) if k == options[0] else counts[k]:,})", key=f"rows_{name}_{len(data)}")
    with a:
        ui.title("2. عينات الملف كاملة", "مرّر داخل الجدول لترى كل الأسطر، وانقر اسم أي عمود لترتيبه، وابحث من الأيقونة أعلى الجدول.")
    shown = data.copy()
    shown.insert(0, "الحالة", status)
    shown.insert(0, "السطر", range(1, len(shown) + 1))
    if pick != options[0]:
        shown = shown[status == pick]
    st.dataframe(shown, hide_index=True, width="stretch", height=360)
    empty = int(data.isna().sum().sum())
    odd = f" وعدد الأسعار البعيدة عن وسيط سلعتها في الشهر نفسه (خمسة أضعاف أو أكثر): {n(len(A['odd']))}، أبقيناها ولم نحذفها." if not wheat and len(A["odd"]) else ""
    ui.read(f"<b>فحص الجودة:</b> الخلايا الفارغة {n(f'{empty:,}')}، والأسطر المكررة {n(int(status.isin(['مكرر', 'موسم مكرر']).sum()))}." + odd)

# ---------------------------------------------------------------- رسم البيانات والتوقع
if wheat:
    years = good.season.tolist()
    get = lambda q: [None if pd.isna(v) else float(v) for v in good[q]]
    with st.container(border=True, key="card_story"):
        ui.title("3. التوقع مقابل الحقيقة موسمًا بموسم", f"نموذج {main['chosen']} تدرّب واختير على المواسم قبل {c.WHEAT_TEST_START} فقط")
        if len(years) > 1:
            charts.lines("test_story", years, [{"id": "real", "name": "المرصود في الملف", "color": ui.WHEAT, "points": True, "y": get("yield")},
                                               {"id": "guess", "name": "المتوقع ومداه 80%", "tip": "المتوقع", "color": ui.GREEN, "dash": "7 6", "points": True, "y": get("predicted"), "lo": get("low"), "hi": get("high")}],
                         [(i, str(y)) for i, y in enumerate(years)], "طن لكل هكتار", digits=2, height=350, zero=True, label="الإنتاجية المرصودة والمتوقعة")
        else:
            ui.read(f"المتوقع لموسم {years[0]}: {n(f'{good.predicted.iloc[0]:.2f}')} طن لكل هكتار، ومداه {n(f'{good.low.iloc[0]:.2f} – {good.high.iloc[0]:.2f}')}.")
else:
    with st.container(border=True, key="card_story"):
        months = ui.months(str(good.month.min()), str(good.month.max()))
        mid = good[good.commodity != "fuel"].groupby(["commodity", "month"]).price.median()
        ui.title("3. ماذا يحكي الملف؟ السعر الوسيط لكل سلعة", "ليرة جديدة، والمقياس لوغاريتمي لأن أسعار السلع متباعدة")
        drawn = [{"id": k, "name": ui.commodity_ar(k), "color": COLORS[k], "points": len(months) < 30, "y": [None if pd.isna(v) else float(v) for v in mid[k].reindex(pd.PeriodIndex(months, freq="M"))]}
                 for k in c.COMMODITIES if k in mid.index.levels[0] and k in mid.index.get_level_values(0)]
        if len(months) > 1:
            charts.lines("test_story", [ui.month_name(m) for m in months], drawn, ui.month_ticks(months), "ليرة جديدة لكل وحدة", log=True, height=330, label="السعر الوسيط لكل سلعة في الملف")
        else:
            ui.read("في الملف شهر واحد، فلا يوجد خط زمني نرسمه.")

# ---------------------------------------------------------------- النتيجة
with st.container(border=True, key="card_score"):
    a, b = st.columns([1.4, 1], vertical_alignment="bottom")
    h = 0
    with b:
        if not wheat:
            hs = list(A["runs"])
            if S.get("test_h") not in hs:
                S.test_h = hs[-1]
            h = st.segmented_control("مدة التنبؤ", hs, format_func={1: "شهر واحد", 3: "ثلاثة أشهر"}.get, key="test_h", required=True)
    r = A["runs"][h]
    known = ~np.isnan(r["y"])
    new = ~r["seen"]
    table = t.table(r, new)
    chosen, scale, unit = r["chosen"], (1 if wheat else 100), ("طن لكل هكتار" if wheat else "لوغاريتم التغيّر × 100")
    base = next(iter(r["pred"]))
    with a:
        ui.title("4. هل نجح النموذج على ملفك؟", f"الخطأ بوحدة {unit}، على الحالات التي لم يرها النموذج. الأقل أفضل.")
    if not table:
        why = "الملف لا يحتوي على القيم الحقيقية (yield)، فنعرض التوقع فقط." if wheat and not known.any() else "كل حالات الملف أو معظمها رآها النموذج في التدريب، ونحتاج إلى حالتين جديدتين على الأقل." if (known & r["seen"]).any() else "نحتاج إلى حالتين جديدتين على الأقل لقياس الخطأ."
        ui.read("<b>لا نستطيع قياس الأداء.</b> " + why)
    else:
        v, rival = table[chosen], min(list(table)[:2], key=lambda k: table[k]["mae"])
        gain = 1 - v["mae"] / table[rival]["mae"]
        f = lambda x: n(f"{x * scale:.{3 if wheat else 2}f}")
        verdict = (f"<b>نعم: {chosen} أدق من أقوى خط أساس على هذا الملف</b> بنسبة {n(f'{gain * 100:.0f}%')}." if gain > 0 else f"<b>لا: {rival} أدق من {chosen} على هذا الملف.</b>")
        small = " عدد الحالات قليل، فالنتيجة قد تتغيّر كثيرًا مع ملف آخر." if v["n"] < 30 else ""
        st.html(f'<div class="verdict {"good" if gain > 0 else ""}">{verdict} متوسط خطأ النموذج {f(v["mae"])}، وخطأ {rival} {f(table[rival]["mae"])}، على {n(v["n"])} حالة.{small}</div>')
        a, b = st.columns([1.35, 1])
        with a:
            reference = {} if wheat else R["prices"]["models"][str(h)]
            head = ["النموذج", "MAE", "RMSE", "R²", "المهارة"] + ([] if wheat else ["MAE في اختبارنا"])
            rows = [[k + (" (المختار)" if k == chosen else ""), f(x["mae"]), f(x["rmse"]), n(ui.signed(x["r2"], 2)), n(ui.signed(x["skill"], 2))] +
                    ([] if wheat else [f(reference[k]["mae"]) if k in reference else "لم يُحسب بعد"]) for k, x in table.items()]
            ui.table(head, rows, ["me" if k == chosen else "base" if i < 2 else "" for i, k in enumerate(table)])
            ui.read(f"<b>المهارة</b> تقارن خطأ النموذج بخطأ «{base}»: فوق الصفر أفضل منه، وتحت الصفر أسوأ." + ("" if wheat else " العمود الأخير هو خطأ النموذج نفسه في اختبارنا الأصلي، لتعرف هل ملفك أسهل أم أصعب."))
            if wheat and r["year_push"] is not None:
                push = r["year_push"]
                ui.read(f"<b>لماذا هذا الفرق؟</b> كانت الإنتاجية ترتفع عبر السنوات قبل {c.WHEAT_TEST_START}، فتعلّم النموذج أن السنوات الأحدث أفضل. ميزة «السنة» وحدها غيّرت توقع هذه المواسم بمقدار {n(ui.signed(push, 2))} طن لكل هكتار في المتوسط، لكن الارتفاع لم يستمر في الواقع."
                        if push > 0 and good.season.min() >= c.WHEAT_TEST_START and np.nanmean(good["yield"]) < np.nanmean(good.predicted) else f"غيّرت ميزة «السنة» وحدها التوقع بمقدار {n(ui.signed(push, 2))} طن لكل هكتار في المتوسط.")
        ok = known & new
        cases = good if wheat else r["cases"]
        actual, guess = (good["yield"].to_numpy(), good.predicted.to_numpy()) if wheat else (cases.actual.to_numpy(), cases.predicted.to_numpy())
        with b:
            ui.title("المتوقع مقابل الحقيقي", "كل نقطة حالة واحدة. على الخط: توقع مطابق تمامًا")
            lo, hi = float(min(actual[ok].min(), guess[ok].min())), float(max(actual[ok].max(), guess[ok].max()))
            if not wheat:               # بعض القفزات كبيرة جدًا، فنقرّب الرسم إلى 98% من الحالات
                lo, hi = (float(q) for q in np.quantile(np.r_[actual[ok], guess[ok]], [.01, .99]))
            pad = (hi - lo or 1) * .08
            fig = go.Figure()
            fig.add_scatter(x=[lo - pad, hi + pad], y=[lo - pad, hi + pad], mode="lines", line=dict(color=ui.MUTED, width=1.6, dash="dash"), hoverinfo="skip")
            text = [f"موسم {y}" for y in good.season[ok]] if wheat else [f"{ui.commodity_ar(q.commodity)}، {ui.gov_ar(q.gov)}<br>{ui.month_name(q.target)}" for q in cases[ok].itertuples()]
            fig.add_scatter(x=actual[ok], y=guess[ok], mode="markers", customdata=text, marker=dict(size=10 if wheat else 7, color=ui.GREEN, opacity=.75 if wheat else .4, line=dict(color="#fff", width=1)),
                            hovertemplate="%{customdata}<br>الحقيقي: <b>%{x:.2f}</b><br>المتوقع: <b>%{y:.2f}</b><extra></extra>" if wheat else "%{customdata}<br>الحقيقي: <b>%{x:+.1f}%</b><br>المتوقع: <b>%{y:+.1f}%</b><extra></extra>")
            fig.update_xaxes(range=[lo - pad, hi + pad], gridcolor=ui.LINE, title=dict(text="الحقيقي" + ("" if wheat else " (%)"), font=dict(size=13)))
            fig.update_yaxes(range=[lo - pad, hi + pad], gridcolor=ui.LINE, title=dict(text="المتوقع" + ("" if wheat else " (%)"), font=dict(size=13)))
            ui.plot(fig, "test_scatter", 330, left=62, bottom=50)
            outside = 0 if wheat else int(((actual[ok] < lo - pad) | (actual[ok] > hi + pad) | (guess[ok] < lo - pad) | (guess[ok] > hi + pad)).sum())
            if outside:
                ui.read(f"خارج حدود الرسم {n(outside)} حالة بقفزات أكبر، وهي داخلة في حساب الخطأ وظاهرة في الجدول.")

if table and not wheat:
    err = np.abs(r["y"] - r["pred"][chosen])
    zero = np.abs(r["y"])
    with st.container(border=True, key="card_where_test"):
        a, b = st.columns([1.5, 1], vertical_alignment="bottom")
        with b:
            part = st.segmented_control("قسّم الخطأ بحسب", ["السلعة", "المحافظة", "الشهر"], key="test_part", required=True, default="السلعة")
        with a:
            ui.title("أين أصاب النموذج وأين أخطأ؟", f"متوسط خطأ {chosen} مقابل خطأ التوقع الساذج في كل مجموعة ({unit})")
        col, label = {"السلعة": ("commodity", ui.commodity_ar), "المحافظة": ("gov", ui.gov_ar), "الشهر": ("target", lambda m: m)}[part]
        g = pd.DataFrame({"k": cases[col], "النموذج": err * 100, "الساذج": zero * 100})[new].groupby("k").mean()
        g = g if part == "الشهر" else g.sort_values("النموذج", ascending=False)
        ui.legend([(f'<rect width="22" height="12" rx="3" fill="{ui.GREEN}"/>', f"خطأ {chosen}"), ('<rect width="22" height="12" rx="3" fill="#C3CCC4"/>', "خطأ التوقع الساذج")])
        fig = go.Figure()
        for k, color in (("النموذج", ui.GREEN), ("الساذج", "#C3CCC4")):
            fig.add_bar(x=[label(i) for i in g.index], y=g[k], marker=dict(color=color, cornerradius=4), hovertemplate=f"{k}: <b>%{{y:.2f}}</b><br>%{{x}}<extra></extra>")
        fig.update_layout(barmode="group", bargap=.3, bargroupgap=.08)
        fig.update_xaxes(showgrid=False, type="category", tickangle=None if len(g) < 8 else -45, tickfont=dict(family=ui.PLOT_FONT['family']))
        fig.update_yaxes(gridcolor=ui.LINE)
        ui.plot(fig, f"test_part_{col}", 320, bottom=60 if len(g) < 8 else 74)
        wins = [label(i) for i in g.index if g.loc[i, "النموذج"] < g.loc[i, "الساذج"]]
        ui.read(f"تفوّق النموذج على التوقع الساذج في {n(f'{len(wins)}/{len(g)}')} من المجموعات" + (f": {'، '.join(wins)}." if wins and len(wins) < 9 else "."))

# ---------------------------------------------------------------- كل حالة
with st.container(border=True, key="card_cases"):
    ui.title("5. توقع كل حالة", "الأكبر خطأً أولًا. «داخل المدى» تعني أن الحقيقة وقعت ضمن مدى التنبؤ 80%.")
    yes = lambda q: ["—" if k else "نعم" if v else "لا" for v, k in zip(q, ~known)]
    if wheat:
        full = pd.DataFrame({"الموسم": good.season, "المتوقع": good.predicted.round(3), "الحقيقي": good["yield"].round(3), "الخطأ": (good["yield"] - good.predicted).round(3), "أدنى المدى": good.low.round(3),
                             "أعلى المدى": good.high.round(3), "داخل المدى": yes(good.inside), "رآه في التدريب": np.where(r["seen"], "نعم", "لا")})
    else:
        q = r["cases"]
        full = pd.DataFrame({"السلعة": q.commodity.map(ui.commodity_ar), "المحافظة": q.gov.map(ui.gov_ar), "من شهر": q.month, "إلى شهر": q.target, "السعر الحالي": q.now.round(2), "السعر المتوقع": q.guess.round(2),
                             "السعر الحقيقي": q.later.round(2), "التغيّر المتوقع %": q.predicted.round(1), "التغيّر الحقيقي %": q.actual.round(1), "الخطأ": (q.actual - q.predicted).round(1), "داخل المدى": yes(q.inside),
                             "رآه في التدريب": np.where(r["seen"], "نعم", "لا")})
    full = full.sort_values("الخطأ", key=lambda s: s.abs(), ascending=False, na_position="last")
    st.dataframe(full, hide_index=True, width="stretch", height=380)
    a, b = st.columns([1, 2.4], vertical_alignment="center")
    a.download_button("تحميل كل التوقعات (CSV)", full.to_csv(index=False).encode("utf-8-sig"), file_name="mizan-test-predictions.csv", mime="text/csv", icon=":material/download:", width="stretch")
    if (known & new).any():
        hit = float(np.mean((good if wheat else r["cases"]).inside.to_numpy()[known & new]))
        with b:
            ui.read(f"وقعت الحقيقة داخل مدى 80% في {n(f'{hit * 100:.0f}%')} من الحالات الجديدة. الأقرب إلى 80% هو الأفضل: الأقل يعني أن النموذج واثق أكثر مما يجب.")

with st.expander("شرح أوسع: كيف نختبر بعدل؟"):
    st.markdown(f"""
- **النموذج لا يتعلم من ملفك:** نستعمل نماذج حُفظت مسبقًا. نماذج الأسعار هنا تدربت على ما قبل {ui.month_name(c.PRICE_TEST_START)} فقط، ونماذج القمح على ما قبل {c.WHEAT_TEST_START} فقط.
- **لماذا نستبعد ما رآه النموذج؟** لو اختبرناه على بيانات تدرّب عليها لظهر أقوى من حقيقته، مثل طالب يُمتحن بأسئلة حلّها من قبل. تبقى هذه الحالات في الجدول بعلامة «رآه في التدريب»، ولا تدخل في المقاييس.
- **ما الحالة الواحدة؟** في الأسعار: سلعة ومحافظة وشهر، نتوقع تغيّر سعرها بعد شهر أو ثلاثة. وفي القمح: موسم واحد.
- **من أين نأخذ الأشهر السابقة؟** يحتاج النموذج إلى تغيّر السعر في السنة السابقة. فإذا بدأ ملفك في منتصف الطريق، نأخذ الأشهر التي قبله من بياناتنا، ونستعملها ميزاتٍ فقط.
- **ملف الأسعار الجاهز** هو فترة الاختبار نفسها التي قسنا عليها في صفحة «مقارنة النماذج»، لذلك يتطابق العمودان. هذا يثبت أن الصفحة تحسب بالطريقة نفسها.
- **ملف القمح الجاهز** يختلف عن صفحة المقارنة: هناك نعيد التدريب كل سنة بنافذة متوسعة، وهنا نموذج واحد توقف تدريبه عند {c.WHEAT_TEST_START - 1}. وموسم 2025 فيه بلا إنتاجية، لأنها غير موجودة في بيانات FAOSTAT لدينا.
- **القيم الشاذة:** ننبّه إليها ولا نحذفها، لأن حذفها يجعل النتيجة أجمل من الحقيقة.
""")
ui.warning()
