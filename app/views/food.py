import plotly.graph_objects as go
import streamlit as st

from app import charts, ui
from app.ui import n
from src import config as c

R = ui.results()
P, F = R["prices"], R["food"]
S = st.session_state
last = P["last_month"]
COLORS = [ui.GREEN, ui.RAIN, "#C2570C", "#8B5CF6"]
SPANS = {"السنة الأخيرة": 12, "3 سنوات": 36, "منذ 2011": None}

st.html('<div class="band green"><p class="t" role="heading" aria-level="1">أسعار الغذاء</p><p>أسعار خمس سلع أساسية في 14 محافظة منذ 2011، كلها بعملة واحدة.</p></div>')

a, b = st.columns([1, 2])
a.selectbox("السلعة", list(c.COMMODITIES), format_func=ui.commodity_ar, key="commodity")
govs = b.multiselect("المحافظات (حتى أربع)", list(c.GOVERNORATES), default=["damascus", "aleppo", "hasaka"], format_func=ui.gov_ar,
                     max_selections=4, key="food_govs", placeholder="اختر محافظة")
k = S.commodity
unit = c.COMMODITIES[k]["unit_ar"]
series, est, fx, nat = P["series"][k], F["estimates"][k], F["fx"], F["national"][k]

ago, year = nat.get(ui.shift(last, -1)), nat.get(ui.shift(last, -12))
now_all = {g: v[last] for g, v in series.items() if last in v}
hi, lo = max(now_all, key=now_all.get), min(now_all, key=now_all.get)
change = lambda old: ui.signed((nat[last] / old - 1) * 100) + "%" if old else "لم يُحسب"
back = ui.months(ui.shift(last, -23), last)
charts.kpis("food_kpis", [
    charts.card("green", "السعر الوسيط في سورية", nat[last], f"ليرة جديدة لكل {unit}، {ui.month_name(last)}", d=1, spark=[nat.get(m) for m in back], cap="السعر في آخر سنتين"),
    charts.card("up", "التغيّر خلال سنة", (nat[last] / year - 1) * 100 if year else "لم يُحسب", f"وخلال شهر {n(change(ago))}", d=1, suffix="%", signed=True, zero=True,
                spark=[(nat[m] / nat[ui.shift(m, -12)] - 1) * 100 if m in nat and ui.shift(m, -12) in nat else None for m in back], cap="التغيّر السنوي في آخر سنتين"),
    charts.card("wheat", "أغلى محافظة", ui.gov_ar(hi), f'{n(f"{now_all[hi]:.1f}")} ليرة جديدة', spark=[series[hi].get(m) for m in back], cap="سعرها في آخر سنتين"),
    charts.card("rain", "أرخص محافظة", ui.gov_ar(lo), f'{n(f"{now_all[lo]:.1f}")} ليرة جديدة', spark=[series[lo].get(m) for m in back], cap="سعرها في آخر سنتين")])

with st.container(border=True, key="card_food"):
    a, b, d = st.columns([1.2, 1.2, 1.1], vertical_alignment="bottom")
    a.segmented_control("الفترة", list(SPANS), key="food_span", required=True)
    b.segmented_control("القياس", ["بالليرة الجديدة", "بالدولار"], key="food_unit", required=True)
    guess = d.toggle("أظهر تقديرات البنك الدولي", key="food_guess")
    usd = S.food_unit == "بالدولار"
    ui.title(f"سعر {ui.commodity_ar(k)}، {'دولار' if usd else 'ليرة جديدة'} لكل {unit}",
             "" if SPANS[S.food_span] else "المقياس لوغاريتمي: المسافات المتساوية تعني نسب تغيّر متساوية.")
    log = SPANS[S.food_span] is None
    months = ui.months("2011-01", last)

    def value(table, m):
        v = table.get(m)
        return v / fx[m] if usd and v is not None and m in fx else None if usd else v

    if not govs:
        st.info("اختر محافظة واحدة على الأقل لرسم أسعارها.")
    else:
        drawn, keys, shades = [], [], []
        for g, color in zip(govs, COLORS):
            drawn.append({"id": g, "name": ui.gov_ar(g), "color": color, "y": [value(series[g], m) for m in months]})
            if guess:
                drawn.append({"id": g + "_guess", "of": g, "name": ui.gov_ar(g), "tip": ui.gov_ar(g) + " (تقدير)", "color": color, "dots": True, "end": False,
                              "y": [value(est[g], m) for m in months]})
        if guess:
            keys.append((f'<circle cx="13" cy="6" r="4" fill="none" stroke="{ui.MUTED}" stroke-width="1.8"/>', "سعر مقدَّر وليس مرصودًا"))
        if log:
            shades = [(months.index(P["rounded"][0]) - .5, months.index(P["rounded"][1]) + .5, "#FBF3DD")]
            keys.append(('<rect width="22" height="12" rx="3" fill="#F6E6B8"/>', "أشهر قرّب المصدر أسعارها"))
        start = 0 if log else len(months) - 1 - SPANS[S.food_span]
        charts.lines("food_chart", [ui.month_name(m) for m in months], drawn, ui.month_ticks(months, start), f"{'دولار' if usd else 'ليرة جديدة'} لكل {unit}",
                     view=(start, len(months) - 1), height=390, digits=2 if usd else 1, log=log, shades=shades, keys=keys, label=f"خطوط سعر {ui.commodity_ar(k)} في المحافظات المختارة")
        st.html('<p class="sub sm">مرّر المؤشر لقراءة كل شهر. اسحب على الرسم لتكبير فترة، وانقر اسم محافظة لإخفائها، واضغط «شغّل الزمن» لترى السعر يتحرك.</p>')
        if usd:
            ui.read("<b>انتبه:</b> سعر الصرف المعتمد لا يتغيّر تدريجيًا، بل يُعدَّل أحيانًا دفعة واحدة. لذلك بعض القفزات والهبوطات الحادة بالدولار سببها تعديل سعر الصرف، لا السوق.")
            ui.read("حوّلنا السعر بسعر الصرف الذي اعتمده WFP في كل شهر. إذا ارتفع السعر بالليرة وبقي ثابتًا بالدولار، فمعظم الارتفاع يرافق تراجع قيمة الليرة، ولا يعني أن السلعة نفسها صارت أغلى.")
        else:
            ui.read("الخط يتوقف حيث لا يوجد سعر مرصود. لا نصل بين النقاط المتباعدة، حتى لا نوهم بوجود بيانات.")

a, b = st.columns([1, 1.1])
with a.container(border=True, key="card_rank", height="stretch"):
    ui.title(f"ترتيب المحافظات في {ui.month_name(last)}", f"سعر {ui.commodity_ar(k)} بالليرة الجديدة لكل {unit}")
    order = sorted(now_all, key=now_all.get)
    fig = go.Figure()
    fig.add_bar(y=[ui.gov_ar(g) for g in order], x=[now_all[g] for g in order], orientation="h", width=.62,
                marker=dict(color=[ui.GREEN if g in govs else "#B9D8C3" for g in order], cornerradius=4), text=[f"{now_all[g]:.1f}" for g in order], textposition="outside",
                textfont=dict(family=ui.MONO, size=13, color=ui.INK), cliponaxis=False, customdata=[F["markets"][k][g] for g in order],
                hovertemplate="<b>%{x:.1f}</b> %{y}<br>عدد الأسواق: %{customdata}<extra></extra>")
    fig.update_xaxes(visible=False, range=[0, max(now_all.values()) * 1.16])
    fig.update_yaxes(showgrid=False)
    ui.plot(fig, "rank_chart", 470, left=92, bottom=8)
    missing = [ui.gov_ar(g) for g in c.GOVERNORATES if g not in now_all]
    if missing:
        ui.read("لا يوجد سعر مرصود في هذا الشهر في: " + "، ".join(missing) + ".")
with b.container(border=True, key="card_five", height="stretch"):
    ui.title("كم مرة تضاعف سعر كل سلعة؟", f"السعر الوسيط في سورية، من {ui.month_name(ui.shift(last, -60))} إلى {ui.month_name(last)}")
    rows, old = [], ui.shift(last, -60)
    for i in c.COMMODITIES:
        q = F["national"][i]
        times = q[last] / q[old]
        dollar = times / (fx[last] / fx[old])
        rows.append([ui.commodity_ar(i), n(f"{q[old]:.1f}"), n(f"{q[last]:.1f}"), n(f"×{times:.1f}"), n(f"×{dollar:.1f}")])
    ui.table(["السلعة", "قبل 5 سنوات", "الآن", "بالليرة", "بالدولار"], rows, ["me" if i == k else "" for i in c.COMMODITIES])
    ui.read(f"في الفترة نفسها ارتفع سعر صرف الدولار الذي اعتمده WFP {n(f'×{fx[last] / fx[old]:.1f}')}. قارن العمودين الأخيرين: إذا كان «بالليرة» أكبر بكثير من «بالدولار»، فمعظم الارتفاع رافقه تراجع قيمة العملة.")
    ui.read("الرقم ×1.0 بالدولار يعني أن السعر لم يتغيّر، والأقل من 1 يعني أنه صار أرخص بالدولار.")

with st.expander("شرح أوسع: كيف حسبنا هذه الأسعار؟"):
    st.markdown(f"""
- **السعر الوسيط:** نرتب أسعار أسواق المحافظة ونأخذ الأوسط. هو أفضل من المتوسط هنا، لأن سوقًا واحدة بسعر شاذ لا تغيّره.
- **العملة:** كل الأسعار بالليرة الجديدة (كل 100 ليرة قديمة تساوي ليرة جديدة واحدة منذ كانون الثاني 2026).
- **المرصود والمقدَّر:** الخطوط أسعار جُمعت من الأسواق (WFP). والدوائر المفرغة تقديرات حسبها البنك الدولي بتعلم الآلة للأشهر الناقصة. لا نستعملها في أي نموذج.
- **الخبز المدعوم:** سعره يُحدَّد بقرار، لذلك يظهر على شكل درجات: ثبات طويل ثم قفزة.
- **الأشهر المظللة:** من {ui.month_name(P['rounded'][0])} إلى {ui.month_name(P['rounded'][1])} قرّب المصدر الأسعار إلى ليرة جديدة كاملة، فالتغيّرات الصغيرة فيها غير موثوقة.
- **الدولار:** استعملنا سعر الصرف الموجود ضمنًا في ملف WFP، وقد يختلف عن سعر السوق.
- **التغطية ليست متساوية:** عدد الأسواق المرصودة يختلف بين المحافظات والأشهر. ضع المؤشر على أي عمود في الترتيب لترى عددها.
- **آخر شهر:** نستعمل {ui.month_name(last)}، لأن الشهر الذي بعده فيه أسواق قليلة جدًا.
""")
st.html(f'<p class="foot">المصدر: برنامج الأغذية العالمي (WFP) عبر HDX، تاريخ التنزيل {n(R["downloaded"])}. التقديرات: World Bank Real Time Prices.</p>')
