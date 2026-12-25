from html import escape

import streamlit as st

from app import art, charts, syria_map, ui
from app.ui import n
from src import config as c

R = ui.results()
P, W = R["prices"], R["wheat"]
S = st.session_state

season = str(W["last_season"])
rain = W["rain"][season]
line = W["line"]
yld = line["intercept"] + line["slope"] * rain
ratio = yld * W["area_last_mha"] / W["need_mt"] * 100
ratio_lo, ratio_hi = [(yld + line[k]) * W["area_last_mha"] / W["need_mt"] * 100 for k in ("low", "high")]
last = P["last_month"]
yield_range = n(f"{yld + line['low']:.1f} – {yld + line['high']:.1f}")
ratio_range = n(f"{ratio_lo:.0f}% – {ratio_hi:.0f}%")
rain_max = n(f"{W['rain_max']:.0f}")

people = " &nbsp;·&nbsp; ".join(f"{role}: <b>{escape(name)}</b>" for role, name in c.TEAM.items() if name)
st.html(f"""<div class="hero">{ui.svg(art.field())}<div><p class="t" role="heading" aria-level="1">كم سينتج حقل القمح، وكم سيبلغ سعر الغذاء؟</p>
<p>تتنبأ منظومة ميزان بأسعار المواد الغذائية في الأسواق السورية، وتقدّر إنتاجية القمح من الأمطار، ثم تجمع النتيجتين في لوحة واحدة.</p>{f'<p class="by">{people}</p>' if people else ""}</div></div>""")
basket = P.get("month_changes")         # لا توجد في نتائج تدريب أقدم من هذه الصفحة
back = ui.months(ui.shift(last, -23), last)
if basket:
    basket = [[v[m] for g in basket.values() for v in g.values() if m in v] for m in back]
    basket = [sum(v) / len(v) * 100 if v else None for v in basket]
past = {int(y): v for y, v in W["history"].items() if int(y) >= max(map(int, W["history"])) - 19}
years = f"{min(past)}–{max(past)}"
rains = {int(y): v for y, v in W["rain"].items()}
with st.container(key="kpis_over"):
    charts.kpis("home_kpis", [
        charts.card("up", "تغيّر أسعار السلع الخمس", P["basket_change"] * 100, f"المتوسط خلال شهر {ui.month_name(last)}", d=1, suffix="%", signed=True,
                    spark=basket, cap="التغيّر الشهري في آخر سنتين", zero=True),
        charts.card("rain", f"مطر موسم {season}", rain, "مم، من تشرين الأول إلى أيار", spark=list(rains.values())[-20:], cap=f"مطر المواسم {list(rains)[-20:][0]}–{season}"),
        charts.card("wheat", "إنتاجية القمح المتوقعة", yld, f"طن لكل هكتار، المدى {yield_range}", d=2, spark=[v["yield"] for v in past.values()], cap=f"المرصود {years}"),
        charts.card("green", "الاكتفاء المتوقع من القمح", ratio, f"من الحاجة السنوية، المدى {ratio_range}", suffix="%",
                    spark=[v["production"] / W["need_mt"] * 100 for v in past.values()], cap=f"المرصود {years}")])
if rain > W["rain_max"]:
    st.html(f'<p class="sub sm">مطر موسم {season} أعلى من كل المواسم التي تدرّب عليها النموذج (أعلاها {rain_max} مم)، فتقدير القمح هنا أقل موثوقية من المعتاد.</p>')

with st.container(border=True, key="map_card"):
    a, b = st.columns([3, 1], vertical_alignment="bottom")
    with a:
        ui.title("أسعار الغذاء على الخريطة، شهرًا بعد شهر",
                 "اضغط «شغّل الزمن» أو حرّك الشهر، ثم اضغط على محافظة لاختيارها.")
    b.selectbox("السلعة", list(c.COMMODITIES), format_func=ui.commodity_ar, key="commodity")

    def pick(g):
        if g:
            S.gov = g

    change = P["month_change"][S.commodity]
    syria_map.draw(P["series"][S.commodity], P.get("month_changes", {}).get(S.commodity), change, last, P["rounded"],
                   f"ليرة جديدة لكل {c.COMMODITIES[S.commodity]['unit_ar']}", S.gov, pick)
    a, b = st.columns([3, 1], vertical_alignment="center")
    price = P["series"][S.commodity][S.gov].get(last)
    if price is None:
        text = "لا توجد أسعار مرصودة في هذا الشهر."
    else:
        text = f"{n(f'{price:.1f}')} ليرة جديدة لكل {c.COMMODITIES[S.commodity]['unit_ar']}"
        if S.gov in change:
            text += f"، بتغيّر {n(ui.signed(change[S.gov] * 100) + '%')} خلال شهر"
        text += "."
    a.html(f"<b>{ui.gov_ar(S.gov)}، {ui.commodity_ar(S.commodity)}، {ui.month_name(last)}:</b> {text}")
    if b.button("عرض التنبؤ لهذه المحافظة", type="primary", width="stretch"):
        st.switch_page("views/forecast.py")

ARROW = '<svg viewBox="0 0 28 14"><path d="M26 7H3M9 1L3 7l6 6" fill="none" stroke="#5B6B62" stroke-width="2" stroke-linecap="round"/></svg>'
A, MID = ui.svg(ARROW), ui.svg(ARROW, "mid")
ui.title("مسار المنظومة")
st.html(f"""<div class="lanes"><div class="r"><b>أمطار وحرارة</b><span>NASA POWER، منذ 1981</span></div>{A}
<div class="w"><b>نموذج القمح</b><span>Regression على {W['seasons']} موسمًا</span></div>{A}
<div class="w"><b>الإنتاجية المتوقعة</b><span>طن لكل هكتار، مع مدى متوقع</span></div>{MID}
<div class="end"><b>لوحة الأمن الغذائي</b><span>الإنتاج والسوق معًا</span></div>
<div class="p"><b>أسعار الأسواق</b><span>WFP، من 2011 إلى 2026</span></div>{A}
<div class="p"><b>نموذج الأسعار</b><span>Regression على تغيّر لوغاريتم السعر</span></div>{A}
<div class="p"><b>السعر المتوقع</b><span>بعد شهر وبعد ثلاثة أشهر</span></div>{A}</div>""")

with st.expander("شرح مبسّط: كيف تُقرأ هذه الصفحة؟"):
    st.markdown(f"""
- **لون الخريطة** في «التغيّر خلال شهر»: الأحمر ارتفاع، والأخضر انخفاض، والرمادي شبه ثابت. وفي «السعر»: اللون الأغمق سعر أعلى ضمن الفترة المختارة. والمحافظة البيضاء لا سعر مرصودًا لها في ذلك الشهر.
- **الخط الصغير في البطاقات** يبيّن القيم السابقة، والنقطة في آخره هي أحدث قيمة مرصودة. في بطاقتي القمح يمثل الخط ما حُصد فعلًا، أما الرقم الكبير فهو توقع.
- **تغيّر المحافظة** هو الوسيط (median) لتغيّر الأسواق التي رُصدت في الشهرين معًا، حتى لا يظهر تغيّر سببه دخول سوق جديدة أو خروج سوق.
- **الليرة الجديدة:** منذ بداية 2026 تساوي كل 100 ليرة قديمة ليرة جديدة واحدة. السلسلة كلها هنا بالليرة الجديدة. فحصنا ملف المصدر فوجدناه موحّدًا من قبل، ولا يوجد فيه قفز عند بداية 2026.
- **الاكتفاء من القمح** = الإنتاجية المتوقعة × المساحة المزروعة ({W['area_last_mha']:.2f} مليون هكتار، وهي مساحة {W['area_year']}) ÷ الحاجة السنوية (نحو {W['need_mt']:.0f} ملايين طن).
- **آخر شهر مكتمل** في الأسعار هو {ui.month_name(last)}، وفيه {P['markets_last']} سوقًا. الشهر الذي بعده لم تصل منه إلا بيانات أسواق قليلة، فلم نستخدمه.
""")
st.html(f'<p class="foot">المصادر: الأسعار من برنامج الأغذية العالمي (WFP) عبر HDX، والمناخ من NASA POWER، والقمح من FAOSTAT. تاريخ التنزيل {n(R["downloaded"])}. حدود الخريطة من Natural Earth، مبسّطة لأغراض العرض فقط.</p>')
