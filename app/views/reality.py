import plotly.graph_objects as go
import streamlit as st

from app import ui
from app.ui import n
from src import config as c

W = ui.results()["wheat"]
Q, K = W["reality"], W["chosen"]
MEAN, PREV = "المتوسط التاريخي", "السنة السابقة"
RAIN = {int(k): v for k, v in W["rain"].items()}
train_rain = [v for y, v in RAIN.items() if y <= c.WHEAT_LAST_TRAIN]

st.html(f"""<div class="band mix"><p class="t" role="heading" aria-level="1">اختبار الواقع: هل كان بالإمكان توقع 2025 و2026؟</p>
<p>هبط محصول القمح في 2025 إلى نحو مليون طن، ثم تعافى في 2026. لم يرَ النموذج أيًّا من الموسمين.</p></div>
<div class="steps"><div><b>التدريب حتى {c.WHEAT_LAST_TRAIN}</b>تدرّب النموذج على {W['seasons']} موسمًا، واخترنا كل إعداداته منها وحدها.</div>
<div><b>التثبيت</b>حفظنا النموذج في ملف، ثم أدخلنا مناخ موسمي 2025 و2026 دون أي تعديل عليه.</div>
<div><b>المقارنة</b>بعد صدور التوقع فقط فتح البرنامج ملف الأرقام المعلنة وقارن.</div></div>""")


def rows(season):
    """الصفوف المعروضة: (الاسم، القيمة، الأدنى، الأعلى، اللون)."""
    q = Q[season]
    a = q["announced"]
    area, direct, base = q["yield_area"][K["yield"]], q["production"][K["production"]], q["yield_area"][MEAN]
    prev = q["production"][PREV]
    return [("المعلن", (a["low"] + a["high"]) / 2, a["low"], a["high"], ui.WHEAT),
            ("النموذج: الإنتاجية × المساحة", area["value"], area["low"], area["high"], ui.GREEN),
            ("النموذج: الإنتاج مباشرة", direct["value"], direct["low"], direct["high"], ui.GREEN),
            ("المتوسط التاريخي × المساحة", base["value"], None, None, ui.MUTED),
            ("إنتاج السنة السابقة", prev["value"], None, None, ui.MUTED)]


def span(lo, hi):
    return n(f"{lo:.2f} – {hi:.2f}")


def figure(season, top):
    data = rows(season)[::-1]
    a = Q[season]["announced"]
    fig = go.Figure()
    fig.add_vrect(x0=a["low"], x1=a["high"], fillcolor=ui.WHEAT, opacity=.2, line_width=0, layer="below")
    for i, (name, v, lo, hi, color) in enumerate(data):
        if name == "المعلن":
            fig.add_scatter(x=[lo, hi], y=[i, i], mode="lines+markers", line=dict(color=color, width=9), marker=dict(size=9, color=color),
                            hovertemplate=f"<b>{lo:.2f} – {hi:.2f}</b> مليون طن<extra></extra>")
            continue
        if lo is not None:
            fig.add_scatter(x=[lo, hi], y=[i, i], mode="lines", line=dict(color=color, width=4), opacity=.35, hoverinfo="skip")
        fig.add_scatter(x=[v], y=[i], mode="markers+text", marker=dict(size=14, color=color, line=dict(color="#fff", width=2)),
                        text=[f"{v:.2f}"], textposition="bottom center", textfont=dict(family=ui.MONO, size=14, color=ui.INK), cliponaxis=False,
                        hovertemplate=f"<b>{v:.2f}</b> مليون طن" + (f"<br>المدى {lo:.2f} – {hi:.2f}" if lo is not None else "") + "<extra></extra>")
    fig.update_xaxes(range=[0, top], gridcolor=ui.LINE, dtick=1)
    ui.row_names(fig, [d[0] for d in data])
    return fig


ui.legend([(f'<path d="M4 6h22" stroke="{ui.WHEAT}" stroke-width="8" stroke-linecap="round"/>', "الإنتاج المعلن، من أدنى مصدر إلى أعلاه"),
           (f'<circle cx="15" cy="6" r="5.5" fill="{ui.GREEN}"/>', "توقع النموذج"), ('<path d="M0 6h30" stroke="#A9CFB5" stroke-width="4"/>', "مدى التنبؤ 80%"),
           (f'<circle cx="15" cy="6" r="5.5" fill="{ui.MUTED}"/>', "توقع بسيط للمقارنة")])
top = max(x for s in ("2025", "2026") for r in rows(s) for x in (r[1], r[3]) if x) * 1.06
HEAD = {"2025": "موسم الجفاف", "2026": "موسم التعافي"}
for column, season in zip(st.columns(2), ("2025", "2026")):
    a = Q[season]["announced"]
    m = Q[season]["yield_area"][K["yield"]]
    rank = sum(v < RAIN[int(season)] for v in train_rain)
    with column.container(border=True, key=f"card_{season}", height="stretch"):
        ui.title(f"موسم {season}: {HEAD[season]}", "الإنتاج بمليون طن")
        ui.plot(figure(season, top), f"reality_{season}", 420, left=16)
        value = n(f"{m['value']:.2f}")
        text = f"مطر الموسم في بيانات NASA {n(f'{RAIN[int(season)]:.0f}')} مم. "
        text += "وهو أعلى من كل مواسم التدريب. " if rank == len(train_rain) else f"وكان {rank} من {len(train_rain)} موسمًا في التدريب أجفّ منه. "
        if m["miss"] > 0:
            ratio = m["value"] / a["high"]
            text = f"<b>أخطأ النموذج.</b> توقع {value} مليون طن، والمعلن بين {span(a['low'], a['high'])}، أي أن التوقع نحو {n(f'{ratio:.1f}')} ضعف أعلى رقم معلن. " + text
        else:
            text = f"<b>وقع التوقع داخل المدى المعلن.</b> توقع النموذج {value} مليون طن، والمعلن بين {span(a['low'], a['high'])}. " + text
        d = Q[season]["production"][K["production"]]
        verdict = "أخطأت أيضًا" if d["miss"] > 0 else "وقعت داخل المدى المعلن"
        text += f"والطريقة الثانية (الإنتاج مباشرة) توقعت {ui.n(format(d['value'], '.2f'))} مليون طن، و{verdict}."
        ui.read(text)

m25, m26 = (Q[s]["yield_area"][K["yield"]] for s in ("2025", "2026"))
b25, b26 = (Q[s]["yield_area"][MEAN] for s in ("2025", "2026"))
d25, d26 = (Q[s]["production"][K["production"]] for s in ("2025", "2026"))
if m25["miss"] > 0 and m26["miss"] == 0 and b26["miss"] == 0:
    st.html(f"""<div class="verdict"><b>الجواب الصادق: لا، لم يكن هذا النموذج ليتوقع انهيار 2025.</b> توقع موسمًا عاديًا تقريبًا، والواقع كان نحو نصف توقعه.
أما توقعه في 2026 فاقترب من رقم FAO وبقي أقل من رقم الوزارة، ولا يُحسب له كثيرًا، لأن من يتوقع المتوسط التاريخي دائمًا كان سيصل إلى رقم مشابه: {n(f"{b26['value']:.2f}")} مقابل {n(f"{m26['value']:.2f}")} للنموذج.
ونقطتان لا تكفيان للحكم على أي نموذج، نجح أم فشل.</div>""")
else:
    st.html('<div class="verdict"><b>نقطتان لا تكفيان للحكم على أي نموذج،</b> نجح أم فشل. قارن توقع النموذج بالتوقعات البسيطة قبل أن تستنتج.</div>')

a, b = st.columns([1.15, 1])
with a.container(border=True, key="card_all", height="stretch"):
    way = st.segmented_control("طريقة حساب الإنتاج", ["yield_area", "production"], key="way", default="yield_area", required=True,
                               format_func={"yield_area": "الإنتاجية × المساحة المعلنة", "production": "الإنتاج مباشرة"}.get)
    ui.title("توقعات كل النماذج", "بمليون طن. اللون الأخضر للنموذج الذي اخترناه قبل المقارنة.")
    chosen = K["yield" if way == "yield_area" else "production"]
    html = "<tr><th>النموذج</th><th>توقع 2025</th><th>توقع 2026</th></tr>"
    lab = {s: Q[s]["announced"] for s in ("2025", "2026")}
    html += f'<tr class="base"><td><b>المعلن</b></td><td>{span(lab["2025"]["low"], lab["2025"]["high"])}</td><td>{span(lab["2026"]["low"], lab["2026"]["high"])}</td></tr>'
    for name in Q["2025"][way]:
        values = [f"{Q[s][way][name]['value']:.2f}" for s in ("2025", "2026")]
        cells = "".join(f"<td>{n(v)}</td>" for v in values)
        html += f'<tr class="{"me" if name == chosen else ""}"><td>{name}{" (المختار)" if name == chosen else ""}</td>{cells}</tr>'
    st.html(f'<div class="tb"><table>{html}</table></div>')
    ui.read("لم يقترب أي نموذج من رقم 2025. وقد تجد في الجدول نموذجًا آخر أقرب في أحد الموسمين، لكن اختياره بعد رؤية النتيجة غش، لأن الاختيار يجب أن يسبق المقارنة.")
with b.container(border=True, key="card_sources", height="stretch"):
    ui.title("الأرقام المعلنة ومصادرها", "المصادر تختلف، لذلك نعرض المدى.")
    html = "<tr><th>الموسم</th><th>الرقم</th><th>المصدر</th></tr>"
    link = lambda d: f'<a href="{d["url"]}">{d["source"]}</a>'
    for s in ("2025", "2026"):
        q = lab[s]
        f = q["fao"]
        ministry, area = f"{q['ministry']['value']:.2f}", f"{q['area']['value']:.2f}"
        fao = f"{f['low']:.1f} – {f['high']:.1f}" if f["low"] != f["high"] else f"{f['low']:.1f}"
        html += f'<tr><td>إنتاج {s}</td><td>{n(fao)} مليون طن</td><td>{link(f)}</td></tr>'
        html += f'<tr><td>إنتاج {s}</td><td>{n(ministry)} مليون طن</td><td>{link(q["ministry"])}</td></tr>'
        html += f'<tr><td>مساحة {s}</td><td>{n(area)} مليون هكتار</td><td>{link(q["area"])}</td></tr>'
    st.html(f'<div class="tb"><table>{html}</table></div>')
    gap = lab["2026"]["high"] / lab["2026"]["low"] - 1
    ui.read(f"في 2026 رقم الوزارة أعلى من رقم FAO بنحو {n(f'{gap * 100:.0f}%')}. لا نستطيع أن نحسم أيهما أدق، فاعتبرنا المدى بينهما هو «المعلن».")

with st.expander("شرح أوسع: لماذا أخطأ النموذج في 2025؟ وما معنى التثبيت؟"):
    r25 = RAIN[2025]
    share = sum(v < r25 for v in train_rain)
    st.markdown(f"""
- **ما رآه النموذج في 2025:** مطر {r25:.0f} مم. هذا أقل من المتوسط، لكنه ليس من أدنى القيم: {share} مواسم في التدريب كانت أجفّ. فبيانات المطر التي عندنا لا تظهر كارثة، والنموذج لا يعرف غيرها.
- **ما لا يراه:** توقيت المطر داخل الشهر، ومخزون مياه الريّ، وكلفة الوقود والأسمدة، وظروف الزراعة. قد يكون بعضها وراء الفرق، لكن بياناتنا لا تثبت ذلك.
- **سبب آخر:** النموذج المختار ({K['yield']}) عوقبت معاملاته بقوة، لأن البيانات قليلة، فتوقعاته تبقى قريبة من المتوسط ولا تتوقع القيم المتطرفة.
- **طريقتان لحساب الإنتاج:** الأولى تتوقع الإنتاجية ثم تضربها في المساحة المعلنة ({lab['2025']['area']['value']:.2f} و{lab['2026']['area']['value']:.2f} مليون هكتار). والثانية تتوقع الإنتاج مباشرة دون معرفة المساحة، فتوقعت {d25['value']:.2f} ثم {d26['value']:.2f} مليون طن.
- **ضعف الطريقة الثانية:** في اختبار المواسم السابقة كان خطؤها (MAE = {W['models_production'][K['production']]['mae']:.2f} مليون طن) أكبر من خطأ من يكرر إنتاج السنة السابقة ({W['models_production'][PREV]['mae']:.2f}).
- **تنبيه في المساحة:** بيانات التدريب فيها المساحة **المحصودة**، والأرقام المعلنة للموسمين هي المساحة **المزروعة**، وهي أكبر عادةً في سنوات الجفاف. فالطريقة الأولى قد تبالغ قليلًا.
- **السنة السابقة في توقع 2026:** استخدمنا رقم الوزارة لموسم 2025، لأنه كان معروفًا قبل حصاد 2026، فليس معلومة من المستقبل.
- **معنى التثبيت:** لو عدّلنا النموذج بعد رؤية نتيجة 2025 لصار الاختبار بلا قيمة. لذلك يحفظ الكود النموذج أولًا في `models/`، ثم يفتح ملف الأرقام المعلنة. راجع الملف `src/reality.py`.
""")
st.html(f'<p class="foot">تاريخ الاطلاع على الأرقام المعلنة {n(Q["accessed"])}. بعض أرقام الوزارة منقولة عن مواقع إخبارية ذكرت الوزارة مصدرًا لها.</p>')
ui.warning()
