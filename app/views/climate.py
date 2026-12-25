import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from app import charts, ui
from app.ui import n
from src import config as c

W = ui.results()["wheat"]
S = st.session_state
HIST = {int(k): v for k, v in W["history"].items()}
YO, M, CORR = W["year_only"], W["models"], W["correlation"]
PERIODS = {"كل المواسم": (1982, 2024), "1982–2010": (1982, 2010), "2011–2024": (2011, 2024)}
FEATURES = {"rain": "مطر الموسم كله", "rain_autumn": "مطر الخريف", "rain_winter": "مطر الشتاء", "rain_spring": "مطر الربيع",
            "temp": "متوسط الحرارة", "spring_max": "أقصى حرارة في الربيع", "prev": "إنتاجية السنة السابقة", "year": "السنة"}

st.html('<div class="band rain"><p class="t" role="heading" aria-level="1">القمح والمناخ</p><p>كيف تغيّرت إنتاجية القمح في سورية خلال 64 سنة؟ وكم يفسّر المطر من هذا التغيّر؟</p></div>')

best, worst = max(HIST, key=lambda y: HIST[y]["yield"]), min(HIST, key=lambda y: HIST[y]["yield"])
r = CORR["كل المواسم"]["rain"]
ci = n(f"{ui.signed(r['low'], 2)} – {ui.signed(r['high'], 2)}")
line, rains = [v["yield"] for v in HIST.values()], [W["rain"][str(y)] for y in range(1982, 2025)]
charts.kpis("climate_kpis", [
    charts.card("green", "سنوات القمح", len(HIST), f"من {min(HIST)} إلى {max(HIST)}، دون سنة ناقصة", spark=[v["production"] for v in HIST.values()], cap="الإنتاج في هذه السنوات"),
    charts.card("wheat", "أعلى إنتاجية", HIST[best]["yield"], f"طن لكل هكتار، سنة {best}", d=2, spark=line, at=list(HIST).index(best), cap=f"موقع {best} بين السنوات"),
    charts.card("up", "أدنى إنتاجية", HIST[worst]["yield"], f"طن لكل هكتار، سنة {worst}", d=2, spark=line, at=list(HIST).index(worst), cap=f"موقع {worst} بين السنوات"),
    charts.card("rain", "ارتباط المطر بالإنتاجية", r["r"], f"على {r['n']} موسمًا، المدى {ci}", d=2, signed=True, spark=rains, cap="مطر المواسم 1982–2024")])

# ---------------------------------------------------------------- 64 سنة
MEASURES = {"الإنتاجية": ("yield", "طن لكل هكتار"), "الإنتاج": ("production", "مليون طن"), "المساحة المحصودة": ("area", "مليون هكتار")}
with st.container(border=True, key="card_history"):
    a, b = st.columns([1.5, 1], vertical_alignment="bottom")
    with b:
        st.segmented_control("المقياس", list(MEASURES), key="measure", required=True)
    col, unit = MEASURES[S.measure]
    with a:
        ui.title(f"{S.measure} في {len(HIST)} سنة", f"{unit}، بيانات FAOSTAT.")
    years = list(HIST)
    drawn = [{"id": "real", "name": "القيمة المرصودة", "color": ui.WHEAT, "points": True, "fill": True, "y": [HIST[y][col] for y in years]}]
    if col == "yield":
        trend = [YO["intercept"] + YO["slope"] * y for y in years]
        drawn += [{"id": "fit", "name": "خط السنة وحدها (تدريب)", "color": ui.GREEN, "y": [v if y <= 2010 else None for y, v in zip(years, trend)]},
                  {"id": "next", "name": "توقعه بعد 2010", "color": ui.GREEN, "dash": "7 6", "known": [i for i, y in enumerate(years) if y > 2010], "y": [v if y >= 2010 else None for y, v in zip(years, trend)]}]
    charts.lines("history_chart", years, drawn, [(i, str(y)) for i, y in enumerate(years) if y % 10 == 0], unit, digits=2, height=370, zero=True,
                 shades=[(years.index(2011) - .5, len(years) - .5, "#EAF2EC")], keys=[('<rect width="22" height="12" rx="3" fill="#DDEBE0"/>', "فترة الاختبار 2011–2024")],
                 label=f"{S.measure} في {len(HIST)} سنة")
    if col == "yield":
        ui.read(f"""<b>نموذج يبدو ناجحًا ثم يفشل.</b> رسمنا خطًا مستقيمًا من السنة وحدها، وتدرّب على 1961–2010 فبلغ R² فيها {n(f"{YO['r2_train']:.3f}")}.
لكن على السنوات التي لم يرها صار R² {n(ui.signed(YO['r2_test'], 2))} وبلغ خطؤه {n(f"{YO['mae_test']:.2f}")} طن لكل هكتار، أي ضعف خطأ من يتوقع المتوسط التاريخي دائمًا ({n(f"{YO['mae_mean']:.2f}")}).
السبب أن الخط افترض أن الزيادة القديمة ستستمر، والواقع لم يستمر عليها.""")
    elif col == "production":
        ui.read("<b>الإنتاج = الإنتاجية × المساحة المحصودة.</b> لذلك قد ينخفض الإنتاج لأن الهكتار أعطى أقل، أو لأن المساحة صغرت، أو للسببين معًا.")
    else:
        ui.read("<b>المساحة المحصودة</b> تتغير من سنة إلى أخرى، ولا يتنبأ بها نموذجنا. لهذا نجعل الإنتاجية هدفًا أساسيًا، ونضع المساحة قيمةً يحددها المستخدم في الحاسبة.")

# ---------------------------------------------------------------- المطر والإنتاجية
NAMES = {"all": "متوسط المناطق الخمس"} | {k: ui.gov_ar(k) for k in c.STATIONS}
with st.container(border=True, key="card_rain"):
    a, b = st.columns([2.2, 1], vertical_alignment="bottom")
    b.selectbox("المنطقة", list(NAMES), format_func=NAMES.get, key="station")
    rain = {int(k): v for k, v in (W["rain"] if S.station == "all" else W["station_rain"][S.station]).items()}
    with a:
        ui.title(f"المطر والإنتاجية موسمًا بموسم: {NAMES[S.station]}", "الموسم من تشرين الأول إلى أيار، ويُسمّى بسنة حصاده. الإنتاجية رقم واحد لسورية كلها.")
    train = [v for y, v in rain.items() if y <= c.WHEAT_LAST_TRAIN]
    mean = sum(train) / len(train)
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=.09, row_heights=[.55, .45])
    fig.add_bar(x=list(rain), y=list(rain.values()), marker=dict(color=["#0B5E8E" if y > c.WHEAT_LAST_TRAIN else ui.RAIN for y in rain], cornerradius=4), width=.7,
                hovertemplate="<b>%{y:.0f}</b> مم<br>موسم %{x}<extra></extra>", row=1, col=1)
    fig.add_hline(y=mean, line=dict(color=ui.MUTED, width=1.5, dash="dash"), row=1, col=1)
    ys = [y for y in rain if y in HIST]
    fig.add_scatter(x=ys, y=[HIST[y]["yield"] for y in ys], mode="lines+markers", line=dict(color=ui.WHEAT, width=2.5), marker=dict(size=6),
                    hovertemplate="<b>%{y:.2f}</b> طن لكل هكتار<br>موسم %{x}<extra></extra>", row=2, col=1)
    fig.update_xaxes(showgrid=False, dtick=10, tickangle=0)
    fig.update_yaxes(gridcolor=ui.LINE, rangemode="tozero")
    ui.legend([(f'<rect width="22" height="12" rx="3" fill="{ui.RAIN}"/>', "مطر الموسم (مم)"), ('<rect width="22" height="12" rx="3" fill="#0B5E8E"/>', "موسما 2025 و2026 (لم يرهما النموذج)"),
               (f'<path d="M0 6h30" stroke="{ui.MUTED}" stroke-width="2" stroke-dasharray="6 4"/>', f"متوسط المطر {mean:.0f} مم"), (f'<path d="M0 6h30" stroke="{ui.WHEAT}" stroke-width="2.5"/>', "إنتاجية القمح (طن لكل هكتار)")])
    ui.plot(fig, "season_chart", 430)
    dry, wet = min(train), max(train)
    ydry, ywet = [next(y for y, v in rain.items() if v == x) for x in (dry, wet)]
    ui.read(f"""<b>ماذا نرى؟</b> أجفّ موسم في التدريب هو {ydry} بمطر {n(f"{dry:.0f}")} مم، وكانت إنتاجيته {n(f"{HIST[ydry]['yield']:.2f}")}. وأغزرها مطرًا {ywet} بمقدار {n(f"{wet:.0f}")} مم، وإنتاجيته {n(f"{HIST[ywet]['yield']:.2f}")} فقط، وهي أقل من أعلى إنتاجية ({n(f"{HIST[best]['yield']:.2f}")}).
فالجفاف الشديد يرافقه محصول ضعيف، لكن المطر الغزير لا يرافقه دائمًا محصول قياسي.""" if S.station == "all" else
            f"أجفّ موسم في {NAMES[S.station]} ضمن سنوات التدريب هو {ydry} بمطر {n(f'{dry:.0f}')} مم، وأغزرها {ywet} بمطر {n(f'{wet:.0f}')} مم. لا تتوفر لدينا إنتاجية القمح لكل محافظة، فالخط الأصفر هو رقم سورية كلها.")

# ---------------------------------------------------------------- الارتباط
with st.container(border=True, key="card_corr"):
    a, b = st.columns([1.5, 1], vertical_alignment="bottom")
    with b:
        st.segmented_control("الفترة", list(CORR), key="period", required=True, format_func=lambda p: "الكل" if p == "كل المواسم" else p)
    with a:
        ui.title("أي عامل مناخي أقرب إلى الإنتاجية؟", "انقر أي عامل لترى مواسمه نقطةً نقطة. الشريط العريض هو فترة الثقة 95% لمعامل الارتباط r.")
    data = CORR[S.period]
    order = sorted(data, key=lambda k: abs(data[k]["r"]))
    first, end = PERIODS[S.period]
    rows = [data[k] | {"id": k, "name": FEATURES[k], "color": ui.RAIN if k.startswith("rain") else "#C2570C", "digits": 0 if k.startswith("rain") else 1,
                       "axis": FEATURES[k] + (" (مم)" if k.startswith("rain") else " (درجة مئوية)")} for k in reversed(order)]
    points = [v | {"year": int(y), "y": HIST[int(y)]["yield"], "in": first <= int(y) <= end} for y, v in W["climate"].items() if int(y) in HIST]
    charts.factors("corr_chart", rows, points)
    clear = [FEATURES[k] for k in reversed(order) if data[k]["low"] > 0 or data[k]["high"] < 0]
    ui.read(f"""<b>كيف نقرأ الرسم؟</b> الدائرة إلى يمين الصفر تعني أن الزيادة ترافقها إنتاجية أعلى. وإذا قطع الشريط العريض الصفر، تصبح الدائرة مفرغة، ولا نستطيع أن نجزم بوجود ارتباط.
في هذه الفترة ({next(iter(data.values()))['n']} موسمًا) العوامل التي لا يقطع شريطها الصفر: <b>{'، '.join(clear) if clear else 'لا يوجد'}</b>. فحصنا ستة عوامل معًا، فقد يظهر أحدها بالصدفة. والارتباط لا يثبت السببية.""")

# ---------------------------------------------------------------- النماذج
a, b = st.columns(2)
chosen = W["chosen"]["yield"]
with a.container(border=True, key="card_models", height="stretch"):
    ui.title("مقارنة نماذج الإنتاجية", f"توقع {W['tested']} موسمًا بنافذة متوسعة. MAE بالطن لكل هكتار، والأقل أفضل.")
    html = "<tr><th>النموذج</th><th>MAE</th><th>R²</th><th>المهارة</th></tr>"
    for i, (name, v) in enumerate(M.items()):
        cls = "me" if name == chosen else "base" if i < 2 else ""
        cells = [f"{v['mae']:.3f}", ui.signed(v["r2"], 2), ui.signed(v["skill"], 2)]
        html += f'<tr class="{cls}"><td>{name}{" (المختار)" if name == chosen else ""}</td>' + "".join(f"<td>{n(x)}</td>" for x in cells) + "</tr>"
    st.html(f'<div class="tb"><table>{html}</table></div>')
    gain = n(f"{M[chosen]['skill'] * 100:.0f}%")
    ui.read(f"أفضل نموذج هو <b>{chosen}</b>، وتحسّنه على المتوسط التاريخي {gain} فقط. {'وقيمة R² سالبة لكل النماذج' if max(v['r2'] for v in M.values()) < 0 else 'وقيمة R² قريبة من الصفر'}، فالقدرة على التنبؤ ضعيفة.")
with b.container(border=True, key="card_coef", height="stretch"):
    ui.title("ماذا فعل Ridge وLasso بالمعاملات؟", "معاملات النماذج المدرّبة حتى 2024، بعد توحيد مقياس الميزات.")
    names = list(W["coefficients"])
    html = "<tr><th>الميزة</th>" + "".join(f"<th>{'خطي' if x == 'Multiple Linear' else x}</th>" for x in names) + "</tr>"
    for f in W["coefficients"][names[0]]:
        cells = [W["coefficients"][x][f] for x in names]
        html += f"<tr><td>{FEATURES[f]}</td>" + "".join('<td><span class="off">حُذفت</span></td>' if abs(v) < 1e-9 else f"<td>{n(ui.signed(v, 3))}</td>" for v in cells) + "</tr>"
    st.html(f'<div class="tb"><table>{html}</table></div>')
    kept = [FEATURES[f] for f, v in W["coefficients"]["Lasso"].items() if abs(v) > 1e-9]
    ui.read(f"<b>Ridge</b> صغّر المعاملات كلها ولم يحذف شيئًا. و<b>Lasso</b> أبقى {len(kept)} من {len(W['coefficients']['Lasso'])} ميزات: {' و'.join(kept)}.")

with st.expander("شرح أوسع: المصطلحات وطريقة العمل", expanded=False):
    st.markdown(f"""
- **الإنتاجية والإنتاج:** الإنتاجية هي ما يعطيه الهكتار الواحد (طن لكل هكتار)، والإنتاج هو المجموع (مليون طن).
- **معامل الارتباط r:** رقم بين −1 و+1. القريب من الصفر يعني علاقة خطية ضعيفة. قيمة {r['r']:.2f} تعني أن المطر وحده يفسّر نحو {r['r'] ** 2 * 100:.0f}% من تباين الإنتاجية (مربع r).
- **فترة الثقة:** أعدنا سحب المواسم عشوائيًا 5000 مرة، وحسبنا r في كل مرة. المدى يضم 95% من النتائج. وكلما قلّت المواسم اتسع المدى، ولذلك المدى في 2011–2024 واسع (14 موسمًا فقط).
- **لماذا نحتاج إلى Ridge وLasso؟** لدينا {W['seasons']} موسمًا وسبع ميزات مترابطة (مطر الخريف جزء من مطر الموسم مثلًا). الانحدار العادي يوزّع المعاملات بينها توزيعًا غير مستقر، فيخطئ أكثر على السنوات الجديدة: خطؤه {M['Multiple Linear']['mae']:.3f} مقابل {M['Ridge']['mae']:.3f} لنموذج Ridge.
- **توحيد المقياس:** المطر بمئات المليمترات والحرارة بعشرات الدرجات، فنحوّل كل ميزة إلى متوسط صفر وانحراف واحد، لتصبح المعاملات قابلة للمقارنة. نتعلم المتوسط والانحراف من بيانات التدريب وحدها.
- **النافذة المتوسعة:** نتدرب على المواسم حتى سنة معينة، ونتوقع السنة التي بعدها، ثم نضيفها إلى التدريب ونكرر. هكذا لا يرى النموذج المستقبل أبدًا.
- **لماذا لم ندخل المساحة والإنتاج ميزتين؟** لأن الإنتاجية = الإنتاج ÷ المساحة. لو أدخلناهما لحصلنا على R² = 1، وهذا تسرّب وليس تعلمًا.
- **حدود البيانات:** أمطار NASA تقدير من نموذج جوي في خمس نقاط، وليست قياس محطات أرضية. ولا يرى النموذج الريّ والأسمدة والوقود وظروف سنوات الحرب.
""")
st.html('<p class="foot">المصادر: القمح من FAOSTAT عبر نسخة datasets/crop-yields، والمناخ من NASA POWER (MERRA-2) في الحسكة وحلب والرقة ودير الزور وحماة.</p>')
ui.warning()
