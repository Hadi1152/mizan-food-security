import streamlit as st

from app import charts, ui
from app.ui import n
from src import config as c

P = ui.results()["prices"]
S = st.session_state
last = P["last_month"]

st.html('<div class="band green"><p class="t" role="heading" aria-level="1">التنبؤ بالأسعار</p><p>السعر المتوقع مع مداه، والعوامل المرتبطة به، ومقارنته بالتوقع الساذج.</p></div>')

a, b, d, e = st.columns([1.1, 1.1, 1.1, 1.5])
a.selectbox("السلعة", list(c.COMMODITIES), format_func=ui.commodity_ar, key="commodity")
b.selectbox("المحافظة", list(c.GOVERNORATES), format_func=ui.gov_ar, key="gov")
d.segmented_control("مدة التنبؤ", [1, 3], format_func={1: "شهر واحد", 3: "ثلاثة أشهر"}.get, key="horizon", required=True)
e.segmented_control("الفترة المعروضة", ["آخر سنتين", "منذ 2011"], key="span", required=True)

k, g, h = S.commodity, S.gov, S.horizon
H = str(h)
unit = c.COMMODITIES[k]["unit_ar"]
series = P["series"][k][g]
F = P["forecast"].get(k, {}).get(g)
if not F:
    st.info("لا توجد أسعار مرصودة لهذه السلعة في هذه المحافظة في آخر شهر، فلا يمكن حساب توقع.")
    st.stop()
f, now = F[H], series[last]
table, chosen = P["models"][H], P["chosen"][H]
naive, model = next(iter(table.values())), table[chosen]
word = {1: "شهر", 3: "ثلاثة أشهر"}[h]


full = S.span == "منذ 2011"
steps = [int(x) for x in F if int(x) <= h]
months = ui.months("2011-01", ui.shift(last, steps[-1]))
start = months.index(min(series) if full else ui.shift(last, -24))
at = months.index(last)
past = [series.get(m) for m in months]
ahead = {last: {"price": now, "low": now, "high": now}} | {ui.shift(last, s): F[str(s)] for s in steps}


def between(q):
    """قيمة التوقع عند كل شهر بعد آخر شهر. الأشهر بين توقعين تُوصل بخط مستقيم."""
    out = [None] * at
    known = sorted((months.index(m), v[q]) for m, v in ahead.items())
    for (i, u), (j, v) in zip(known, known[1:]):
        out += [u + (v - u) * t / (j - i) for t in range(j - i)]
    return out + [known[-1][1]]


drawn = [{"id": "real", "name": "السعر المرصود", "color": ui.GREEN, "y": past, "end": False},
         {"id": "next", "name": "التوقع ومداه 80%", "tip": "التوقع", "color": ui.UP, "dash": "7 6", "y": between("price"), "lo": between("low"), "hi": between("high"),
          "known": [months.index(m) for m in ahead if m != last]},
         {"id": "naive", "name": "التوقع الساذج", "color": ui.MUTED, "dash": "2 5", "y": [None] * at + [now] * (len(months) - at), "end": False}]
keys, shades = [], []
if full:
    shades = [(months.index(P["rounded"][0]) - .5, months.index(P["rounded"][1]) + .5, "#FBF3DD")]
    keys = [('<rect width="22" height="12" rx="3" fill="#F6E6B8"/>', "أشهر قرّب المصدر أسعارها، فلم يتدرب عليها النموذج")]

a, b = st.columns([1.9, 1])
with a.container(border=True, key="chart_card"):
    ui.title(f"سعر {ui.commodity_ar(k)} في {ui.gov_ar(g)}، ليرة جديدة لكل {unit}",
             "المقياس لوغاريتمي: المسافات المتساوية تعني نسب تغيّر متساوية." if S.span == "منذ 2011" else "")
    charts.lines("price_chart", [ui.month_name(m) for m in months], drawn, ui.month_ticks(months, start), f"ليرة جديدة لكل {unit}", view=(start, len(months) - 1),
                 height=370, log=full, shades=shades, keys=keys, label=f"سعر {ui.commodity_ar(k)} في {ui.gov_ar(g)} والتوقع")
pct = (f["price"] / now - 1) * 100
rise = pct >= 0
shape, tint = ("M6 1l5 9H1z", ui.UP) if rise else ("M6 11l5-9H1z", ui.GREEN)
triangle = ui.svg(f'<svg viewBox="0 0 12 12"><path d="{shape}" fill="{tint}"/></svg>')
pct_text, range_text, now_text = f"{abs(pct):.1f}%", f"{f['low']:.1f} – {f['high']:.1f}", f"{now:.1f}"
with b.container(border=True, key="res_card", height="stretch"):
    st.html(f"""<div class="res"><p class="ttl">السعر المتوقع بعد {word}</p><div class="v n">{f['price']:.1f}</div><p class="sub">ليرة جديدة لكل {unit}</p>
<p style="margin:10px 0 0;font-weight:600">{triangle}{'ارتفاع' if rise else 'انخفاض'} متوقع {n(pct_text)}</p>
<dl><div><dt>مدى التنبؤ 80%</dt><dd>{n(range_text)}</dd></div><div><dt>السعر الحالي (التوقع الساذج)</dt><dd>{n(now_text)}</dd></div>
<div><dt>آخر شهر في البيانات</dt><dd>{ui.month_name(last)}</dd></div><div><dt>شهر التوقع</dt><dd>{ui.month_name(ui.shift(last, h))}</dd></div></dl></div>""")

mae_model, mae_naive = n(f"{model['mae'] * 100:.1f}"), n(f"{naive['mae'] * 100:.1f}")
skill, since = n(f"{model['skill'] * 100:.0f}%"), ui.month_name(P["test_start"])
if model["skill"] < 0:
    st.html(f'<div class="verdict"><b>انتبه: التوقع الساذج أدق من النموذج في هذا الاختبار.</b> أخطأ النموذج في المتوسط بمقدار {mae_model}، وأخطأ التوقع الساذج بمقدار {mae_naive} (تقريبًا بالنقاط المئوية)، على أسعار لم يرها النموذج منذ {since}. لذلك يبقى السعر الحالي أفضل تقدير بسيط، ونعرض توقع النموذج للدراسة.</div>')
else:
    st.html(f'<div class="verdict good"><b>النموذج أدق من التوقع الساذج</b> بنسبة {skill} على أسعار لم يرها منذ {since}.</div>')

a, b = st.columns(2)
with a.container(border=True, key="why_card", height="stretch"):
    ui.title("لماذا هذا التوقع؟", "ارتباط كل عامل بالتغيّر المتوقع، بنقاط لوغاريتمية × 100 (قريبة من النسبة المئوية). الارتباط لا يعني السببية.")
    rows = sorted(({"متوسط التغيّر في الماضي": f["mean"]} | f["factors"]).items(), key=lambda t: -abs(t[1]))
    top = max(abs(v) for _, v in rows)
    html = ""
    for name, v in rows:
        w = abs(v) / top * 48
        pos = f"left:50%;background:{ui.UP};border-radius:0 4px 4px 0" if v >= 0 else f"right:50%;background:{ui.GREEN};border-radius:4px 0 0 4px"
        html += f'<div class="fac"><span>{name}</span><span class="t"><i style="width:{w:.1f}%;{pos}"></i></span>{n(ui.signed(v * 100, 2))}</div>'
    st.html(html + f'<div class="fac sum"><span>المجموع</span><span></span>{n(ui.signed(f["change"] * 100, 2))}</div>')
with b.container(border=True, key="vs_card", height="stretch"):
    ui.title("مقارنة النماذج في الاختبار", f"تدريب على ما قبل {ui.month_name(P['test_start'])}، واختبار على {naive['n']} حالة بعده. الأقل في MAE هو الأفضل.")
    html = "<tr><th>النموذج</th><th>MAE × 100</th><th>R²</th><th>المهارة</th></tr>"
    for i, (name, r) in enumerate(table.items()):
        cls = "me" if name == chosen else "base" if i < 3 else ""
        label = name + (" (المختار)" if name == chosen else "")
        cells = [f"{r['mae'] * 100:.2f}", ui.signed(r["r2"], 2), ui.signed(r["skill"], 2)]
        html += f'<tr class="{cls}"><td>{label}</td>' + "".join(f"<td>{n(x)}</td>" for x in cells) + "</tr>"
    st.html(f'<div class="tb"><table>{html}</table></div>')

with st.expander("شرح مبسّط للمصطلحات والنتيجة"):
    cov = P["coverage"][H] * 100
    st.markdown(f"""
- **التوقع الساذج:** سعر المستقبل يساوي سعر اليوم. هو أبسط توقع ممكن، وأي نموذج لا يتغلب عليه لا فائدة عملية منه.
- **لماذا نتنبأ بتغيّر السعر وليس بالسعر؟** الأسعار ارتفعت سنوات طويلة، فأي نموذج يتنبأ بالسعر نفسه يحصل على R² مرتفع يخدعنا. التنبؤ بالتغيّر يكشف القدرة الحقيقية.
- **MAE:** متوسط حجم الخطأ. **R²:** نسبة التباين التي يفسّرها النموذج، وتصير سالبة عندما يكون النموذج أسوأ من توقع المتوسط.
- **درجة المهارة:** `1 − MAE(النموذج) ÷ MAE(الساذج)`. أقل من الصفر تعني أن النموذج أسوأ من التوقع الساذج.
- **Ridge وLasso:** انحدار خطي مع عقوبة على المعاملات الكبيرة. Ridge يصغّرها، وLasso قد يجعل بعضها صفرًا. اختيار قوة العقوبة تم بالتحقق الزمني داخل بيانات التدريب وحدها.
- **ماذا حدث هنا؟** اختار التحقق عقوبة قوية جدًا، فصار توقع النموذج قريبًا من متوسط التغيّر في الماضي. وسنوات التدريب فيها تضخم أعلى من فترة الاختبار، فتوقّع النموذج ارتفاعًا أكبر مما حدث.
- **مدى التنبؤ 80%:** في الاختبار وقعت {cov:.0f}% من القيم الحقيقية داخل المدى، وهي نسبة قريبة من المطلوب.
- **الخبز المدعوم** سعره إداري: يبقى ثابتًا شهورًا ثم يقفز بقرار، ولا يستطيع هذا النموذج توقع القرارات.
- **سعر الصرف** المستخدم هو السعر الذي اعتمده WFP للتحويل إلى الدولار، وليس سعر السوق الموازية.
""")
with st.expander("أرقام الرسم في جدول"):
    st.dataframe([{"الشهر": ui.month_name(ui.shift(last, int(s))), "السعر": round(F[s]["price"], 1), "المدى": f"{F[s]['low']:.1f} – {F[s]['high']:.1f}", "النوع": "توقع"}
                  for s in F if int(s) <= h][::-1] +
                 [{"الشهر": ui.month_name(m), "السعر": round(v, 2), "المدى": "", "النوع": "مرصود"} for m, v in sorted(series.items(), reverse=True)],
                 hide_index=True, width="stretch")
ui.warning()
