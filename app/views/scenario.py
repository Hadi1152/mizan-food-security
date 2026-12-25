import plotly.graph_objects as go
import streamlit as st

from app import art, charts, ui
from app.ui import n

W = ui.results()["wheat"]
S = st.session_state
L = W["line"]
season = str(W["last_season"])
rain_of = lambda y: int(round(W["rain"][str(y)]))
PRESETS = {"جاف": int(round(W["rain_quantiles"]["dry"])), "متوسط": int(round(W["rain_quantiles"]["mid"])),
           "ماطر": int(round(W["rain_quantiles"]["wet"])), "موسم 2025": rain_of(2025), f"موسم {season}": rain_of(season)}
LO, HI = 100, max(550, rain_of(season))

for k, v in {"rain": PRESETS["متوسط"], "area": round(W["area_last_mha"], 2), "need": W["need_mt"]}.items():
    S[k] = S.get(k, v)

st.html('<div class="band wheat"><p class="t" role="heading" aria-level="1">حاسبة السيناريوهات</p><p>غيّر كمية المطر لترى الإنتاجية، ثم الإنتاج، ثم نسبة الاكتفاء من القمح.</p></div>')


def use_preset():
    if S.preset:
        S.rain = PRESETS[S.preset]


S["preset"] = next((k for k, v in PRESETS.items() if v == S.rain), None)
a, b = st.columns([1.5, 1])
with a.container(border=True, key="ctl_card", height="stretch"):
    st.segmented_control("سيناريو جاهز لمطر الموسم", list(PRESETS), key="preset", on_change=use_preset)
    st.slider("مطر الموسم (مم)", LO, HI, key="rain")
    st.slider("المساحة المزروعة (مليون هكتار)", 0.8, 2.0, step=0.01, key="area")
    st.slider("الحاجة السنوية (مليون طن)", 3.0, 5.0, step=0.1, format="%.1f", key="need")
    st.html(f'<p class="sub sm">القيمة الأولى للمساحة هي مساحة {W["area_year"]} من FAOSTAT. والحاجة السنوية تقارب {n("4")} ملايين طن (<a href="http://www.china.org.cn/world/Off_the_Wire/2025-08/27/content_118045931.shtml">المصدر</a>). الجاف والماطر: أقل {n("10%")} وأعلى {n("10%")} من مواسم التدريب.</p>')

y = L["intercept"] + L["slope"] * S.rain
ylo, yhi = y + L["low"], y + L["high"]
prod, plo, phi = (v * S.area for v in (y, ylo, yhi))
ratio, rlo, rhi = (v / S.need * 100 for v in (prod, plo, phi))
gap = S.need - prod
with b:
    ear = ui.svg(art.gauge(ratio), alt=f"سنبلة ممتلئة بنسبة {ratio:.0f}%")
    word, gap_text = ("العجز" if gap > 0 else "الفائض"), n(f"{abs(gap):.2f}")
    st.html(f'<div class="ear"><p class="ttl">نسبة الاكتفاء من القمح</p>{ear}<div class="v n">{ratio:.0f}%</div><div>{word} المتوقع {gap_text} مليون طن</div></div>')

span = lambda lo, hi, d=2, u="": n(f"{lo:.{d}f}{u} – {hi:.{d}f}{u}")
charts.kpis("scenario_kpis", [
    charts.card("rain", "مطر الموسم", S.rain, "مم"),
    charts.card("wheat", "الإنتاجية المتوقعة", y, f"طن لكل هكتار، المدى {span(ylo, yhi)}", d=2),
    charts.card("wheat", "الإنتاج المتوقع", prod, f"مليون طن، المدى {span(plo, phi)}", d=2),
    charts.card("green", "نسبة الاكتفاء", ratio, f"المدى {span(rlo, rhi, 0, '%')}", suffix="%")])

if not W["rain_min"] <= S.rain <= W["rain_max"]:
    lo_text, hi_text = n(f"{W['rain_min']:.0f}"), n(f"{W['rain_max']:.0f}")
    st.html(f'<div class="verdict"><b>هذه الكمية خارج خبرة النموذج.</b> تدرّب النموذج على مواسم مطرها بين {lo_text} و{hi_text} مم فقط، فلا تعتمد على التقدير هنا.</div>')

xs = [W["rain_min"], W["rain_max"]]
at = lambda x, k=None: L["intercept"] + L["slope"] * x + (L[k] if k else 0)
fig = go.Figure()
fig.add_scatter(x=xs + xs[::-1], y=[at(x, "high") for x in xs] + [at(x, "low") for x in xs[::-1]], fill="toself",
                fillcolor="rgba(224,161,0,.2)", line=dict(width=0), mode="lines", hoverinfo="skip")
fig.add_scatter(x=[LO, HI], y=[at(LO), at(HI)], mode="lines", line=dict(color=ui.WHEAT, width=2, dash="dot"), hoverinfo="skip")
fig.add_scatter(x=xs, y=[at(x) for x in xs], mode="lines", line=dict(color=ui.WHEAT, width=3), hoverinfo="skip")
fig.add_scatter(x=[p["rain"] for p in W["points"]], y=[p["yield"] for p in W["points"]], mode="markers",
                marker=dict(size=9, color=ui.GREEN, line=dict(color="#fff", width=1.5)), customdata=[p["year"] for p in W["points"]],
                hovertemplate="<b>%{y:.2f}</b> طن لكل هكتار<br>%{x:.0f} مم<br>موسم %{customdata}<extra></extra>")
fig.add_scatter(x=[S.rain], y=[y], mode="markers", marker=dict(size=17, color=ui.RAIN, line=dict(color="#fff", width=2.5)),
                hovertemplate="<b>%{y:.2f}</b> طن لكل هكتار<br>%{x:.0f} مم<extra>اختيارك</extra>")
fig.update_layout(height=360, margin=dict(l=46, r=16, t=10, b=48), showlegend=False, font=ui.PLOT_FONT, paper_bgcolor="#fff", plot_bgcolor="#fff",
                  hoverlabel=dict(bgcolor="#fff", bordercolor=ui.LINE, font=dict(color=ui.INK, size=14)))
tick = dict(family=ui.MONO, color=ui.MUTED, size=13)
fig.update_xaxes(title=dict(text="مطر الموسم (مم)", font=dict(size=14)), showgrid=False, fixedrange=True, tickfont=tick)
fig.update_yaxes(gridcolor=ui.LINE, rangemode="tozero", zeroline=False, fixedrange=True, tickfont=tick)
icon = lambda body: ui.svg(f'<svg viewBox="0 0 30 12">{body}</svg>')
dot = lambda col, r: icon(f'<circle cx="15" cy="6" r="{r}" fill="{col}"/>')
rule, band = icon(f'<path d="M0 6h30" stroke="{ui.WHEAT}" stroke-width="3"/>'), icon('<rect width="22" height="12" rx="3" fill="#F9ECCC"/>')
with st.container(border=True, key="curve_card"):
    ui.title("هل تفسّر الأمطار إنتاجية القمح؟", f"كل نقطة خضراء موسم حقيقي بين 1982 و2024، والمحور العمودي طن لكل هكتار.")
    st.html(f'<div class="legend"><span>{dot(ui.GREEN, 5)}موسم مرصود</span><span>{rule}خط الانحدار</span><span>{band}مدى التنبؤ 80%</span><span>{dot(ui.RAIN, 6)}اختيارك الحالي</span></div>')
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False}, key="rain_chart")

M = W["models"]
line, base = M["Simple Linear"], M["المتوسط التاريخي"]
r2_text, line_mae, base_mae = n(f"{L['r2_train']:.2f}"), n(f"{line['mae']:.3f}"), n(f"{base['mae']:.3f}")
st.html(f'<div class="verdict"><b>المطر وحده يفسّر القليل.</b> على بيانات التدريب قيمة R² للخط هي {r2_text} فقط. وعند توقع {W["tested"]} موسمًا لم يرها، بلغ خطؤه {line_mae} طن لكل هكتار، مقابل {base_mae} لمن يتوقع المتوسط التاريخي دائمًا. لذلك المدى واسع، والرقم الوحيد لا يكفي.</div>')
with st.expander("شرح مبسّط: كيف تعمل الحاسبة؟"):
    best = min((k for k in M if k not in ("المتوسط التاريخي", "السنة السابقة")), key=lambda k: M[k]["mae"])
    st.markdown(f"""
- **المعادلة:** الإنتاجية = {L['intercept']:.2f} + {L['slope']:.5f} × المطر. أي أن كل 100 مم إضافية ترتبط بزيادة قدرها {L['slope'] * 100:.2f} طن لكل هكتار في المتوسط. هذا ارتباط، ولا يثبت السببية.
- **الإنتاج** = الإنتاجية × المساحة. **نسبة الاكتفاء** = الإنتاج ÷ الحاجة السنوية.
- **لماذا خط مستقيم؟** هذا **Simple Linear Regression**: خط واحد يمكن قراءته وشرحه. جرّبنا أيضًا نماذج بميزات أكثر (أمطار الخريف والربيع، والحرارة، وإنتاجية السنة السابقة)، وأقلها خطأً كان **{best}** بمقدار MAE = {M[best]['mae']:.2f}. التحسّن على المتوسط التاريخي {M[best]['skill'] * 100:.0f}% فقط، على {W['tested']} موسمًا، فلا نعدّه مؤكدًا.
- **كيف اختبرناه؟** بنافذة زمنية متوسعة: نتدرب حتى سنة معينة، ثم نتوقع السنة التي بعدها، ونكرر ذلك.
- **ما الذي لا يراه النموذج؟** الريّ، والأسمدة، والوقود، وظروف سنوات الحرب. وأمطار NASA متوسط خمس نقاط، وهي تقدير من نموذج جوي وليست قياس محطة أرضية.
- **عدد المواسم {W['seasons']}** وليس 44، لأن بيانات المطر تبدأ في كانون الثاني 1981، وموسم 1981 يحتاج إلى أمطار خريف 1980.
""")
ui.warning()
