import plotly.graph_objects as go
import streamlit as st

from app import ui
from app.ui import n
from src import config as c

R = ui.results()
T, S = R["traps"], st.session_state
f2 = lambda v: n(ui.signed(v, 2))
pct = lambda v, d=0: n(f"{v * 100:.{d}f}%")
dot = lambda color: f'<circle cx="15" cy="6" r="5.5" fill="{color}"/>'

C, I, M, X, K, Y, Z = (T[k] for k in ("circular", "inflation", "currency", "random", "leakage", "small", "sources"))
st.html("""<div class="band hot"><p class="t" role="heading" aria-level="1">فحص المصداقية: سبعة أفخاخ</p>
<p>في كل فخ منها يمكن أن يظهر رقم ممتاز بلا قيمة. فحصنا كل واحد بالكود، وهذه النتائج كما خرجت.</p></div>""")


def trap(k, name, idea, status, mid=False):
    st.html(f'<div class="trap"><span class="k">{k}</span><div><h3>{name}</h3><p>{idea}</p><span class="done{" mid" if mid else ""}">{status}</span></div></div>')


def pair(bad, ok):
    st.html("".join(['<div class="pair">', *(f'<div class="{k}"><b>{t}</b><span class="v n">{v}</span><small>{s}</small></div>' for k, (t, v, s) in (("bad", bad), ("ok", ok))), "</div>"]))


# ---------------------------------------------------------------- 1
with st.container(border=True, key="card_t1"):
    trap(1, "الاستدلال الدائري", "يقدّر البنك الدولي الأسعار الناقصة بتعلم الآلة، ويدخل سعر الصرف في حسابه. فلو تنبأنا بهذه الأسعار من سعر الصرف، فقد نعيد اكتشاف معادلة البنك.",
         "النتيجة: لم يظهر الأثر الذي توقعناه، ومع ذلك لا نستعمل الأسعار المقدَّرة", mid=True)
    a, b = st.columns([1.15, 1])
    with a:
        rows = []
        for h, r in C["horizons"].items():
            o, e = r["observed"], r["estimated"]
            rows.append(["شهر واحد" if h == "1" else "ثلاثة أشهر", f2(o["r2"]), f2(e["r2"])])
        ui.table(["التغيّر خلال", "R² على المرصود", "R² على المقدَّر"], rows)
        ui.read("نموذج واحد في الحالتين: تغيّر السعر من تغيّر سعر الصرف في الفترة نفسها. التدريب حتى نهاية 2024، والاختبار على 2025: "
                f"{n(format(C['horizons']['1']['observed']['n'], ','))} حالة مرصودة و{n(format(C['horizons']['1']['estimated']['n'], ','))} حالة مقدَّرة في فحص الشهر الواحد.")
    with b:
        share = C["estimated_share"]
        st.html(f"""<div class="pair"><div class="bad"><b>أسعار مقدَّرة</b><span class="v n">{share * 100:.0f}%</span><small>من {n(f"{C['cells']:,}")} خانة للسلع الخمس</small></div>
<div class="ok"><b>أسعار مرصودة</b><span class="v n">{(1 - share) * 100:.0f}%</span><small>جُمعت من الأسواق مباشرة</small></div></div>""")
        one = C["horizons"]["1"]
        ui.read("توقعنا أن يكون R² أعلى على الأسعار المقدَّرة، فوجدنا العكس." if one["observed"]["r2"] > one["estimated"]["r2"] else "كان R² أعلى على الأسعار المقدَّرة، وهذا هو أثر الفخ.")
        ui.read("هذا لا يثبت أنها آمنة، لأن البنك يستعمل أيضًا أسعار الأسواق والسلع الأخرى. لذلك تعتمد كل نماذج «ميزان» على الأسعار المرصودة من WFP وحدها.")

# ---------------------------------------------------------------- 2
with st.container(border=True, key="card_t2"):
    trap(2, "التضخم يصنع R² خادعًا", "عندما ترتفع الأسعار كلها سنوات طويلة، يبدو أي نموذج دقيقًا، لأن سعر الشهر القادم قريب دائمًا من سعر هذا الشهر.",
         "تجنبناه: نتنبأ بتغيّر السعر، ونقارن دائمًا بالتوقع الساذج")
    a, b = st.columns([1, 1.15])
    with a:
        pair(("R² على السعر الخام", f"{I['level']['model']:.3f}", "يبدو نموذجًا ممتازًا"), ("R² على التغيّر", ui.signed(I["change"]["model"], 2), "النموذج نفسه، والحقيقة"))
    with b:
        ui.table(["التوقع لشهر واحد", "R² السعر الخام", "R² التغيّر"],
                 [[f"نموذج {I['model']}", n(f"{I['level']['model']:.3f}"), f2(I["change"]["model"])],
                  ["التوقع الساذج (لا تغيّر)", n(f"{I['level']['naive']:.3f}"), f2(I["change"]["naive"])]], ["me", "base"])
    ui.read(f"من يقول «السعر لن يتغيّر» يحصل على R² = {n(format(I['level']['naive'], '.3f'))} دون أي تعلم، وهو أعلى من نموذجنا. ودرجة المهارة {f2(I['skill'])}، أي أن النموذج أسوأ من الساذج. "
            f"وحتى الزمن وحده يفسّر {pct(I['time_only_r2'])} من لوغاريتم سعر الطحين، لأنه ارتفع من {n(format(I['flour_first'], '.2f'))} إلى {n(format(I['flour_last'], '.0f'))} ليرة جديدة بين {ui.month_name(I['first_month'])} و{ui.month_name(I['last_month'])}.")

# ---------------------------------------------------------------- 3
with st.container(border=True, key="card_t3"):
    trap(3, "حذف الصفرين من العملة", "منذ 1 كانون الثاني 2026 تساوي كل 100 ليرة قديمة ليرة جديدة واحدة. لو اختلطت العملتان لظهر انهيار وهمي في الأسعار.",
         "تجنبناه: السلسلة كلها بالليرة الجديدة، والكود يفحص القفزة في كل تشغيل")
    a, b = st.columns([1.15, 1])
    with a:
        names = {"fuel": "المازوت"} | {k: ui.commodity_ar(k) for k in c.COMMODITIES}
        ui.table(["السلعة", "كانون الثاني 2026 ÷ كانون الأول 2025"], [[names[k], n(f"{v:.3f}")] for k, v in M["jump"].items()])
    with b:
        pair(("لو اختلطت العملتان", "0.010", "نسبة متوقعة عند حذف الصفرين"), ("أبعد نسبة وجدناها", f"{max(M['jump'].values(), key=lambda v: abs(v - 1)):.3f}", "قريبة من 1، فلا توجد قفزة"))
        ui.read(f"ملف WFP موحّد أصلًا بالليرة الجديدة. لكن ملف البنك الدولي بالليرة القديمة: أسعاره {n(format(M['ratio'], '.0f'))} ضعف أسعار WFP في وسيط {M['months']} شهرًا مشتركًا. لو دمجنا الملفين دون توحيد لوقعنا في الفخ.")

# ---------------------------------------------------------------- 4
with st.container(border=True, key="card_t4"):
    trap(4, "التقسيم العشوائي", "الشهور المتجاورة متشابهة، والأسواق المتجاورة متشابهة. إذا قسمنا البيانات عشوائيًا رأى النموذج جيران كل سطر يُختبر عليه، وكأنه رأى الجواب.",
         "تجنبناه: كل اختباراتنا زمنية. هذا هو المكان الوحيد الذي نستعمل فيه تقسيمًا عشوائيًا، لنبيّن خطأه")
    a, b = st.columns([1.15, 1])
    with a:
        ui.legend([(dot(ui.UP), "تقسيم عشوائي (خاطئ)"), (dot(ui.GREEN), "تقسيم زمني (صحيح)")])
        labels, fig = [], go.Figure()
        fig.add_vline(x=0, line=dict(color="#94A399", width=1.5))
        for h, name in (("3", "Ridge"), ("1", "Ridge"), ("3", "Gradient Boosting"), ("1", "Gradient Boosting")):
            y, v = len(labels), X[h][name]
            labels.append(f"{name}، {'شهر واحد' if h == '1' else 'ثلاثة أشهر'}")
            fig.add_scatter(x=[v["time"]["skill"], v["random"]["skill"]], y=[y, y], mode="lines", line=dict(color="#C9D3C8", width=4), hoverinfo="skip")
            for kind, color in (("random", ui.UP), ("time", ui.GREEN)):
                q = v[kind]["skill"]
                fig.add_scatter(x=[q], y=[y], mode="markers+text", marker=dict(size=14, color=color, line=dict(color="#fff", width=2)), text=[f"{q:+.2f}"], textposition="bottom center",
                                textfont=dict(family=ui.MONO, size=13, color=ui.INK), hovertemplate=f"<b>{q:+.3f}</b><extra></extra>")
        fig.update_xaxes(range=[-.5, .62], gridcolor=ui.LINE, dtick=.25)
        ui.row_names(fig, labels)
        ui.plot(fig, "split_chart", 340, left=16)
    with b:
        g = X["1"]["Gradient Boosting"]
        pair(("مهارة مع تقسيم عشوائي", ui.signed(g["random"]["skill"], 2), "تبدو أفضل من الساذج"), ("مهارة مع تقسيم زمني", ui.signed(g["time"]["skill"], 2), "أسوأ من الساذج"))
        ui.read(f"النموذج نفسه (Gradient Boosting) على {n(format(X['1']['n'], ','))} سطرًا هي نفسها في الحالتين. تغيّرت طريقة التقسيم فقط، فانقلبت النتيجة. ودرجة المهارة فوق الصفر تعني أن النموذج أفضل من توقع «لا تغيّر».")
        ui.read("جزء من الفرق سببه أن التقسيم الزمني يتدرب على بيانات أقل في النوافذ الأولى، لكن هذا هو الوضع الحقيقي لمن يتنبأ بالمستقبل.")

# ---------------------------------------------------------------- 5 و6
with st.container(border=True, key="card_t5"):
    trap(5, "ميزات تحتوي الجواب", "الإنتاجية = الإنتاج ÷ المساحة. إذا أعطينا النموذج الإنتاج والمساحة فهو يقسم رقمين ولا يتعلم شيئًا. وهذا يسمى data leakage.",
         "تجنبناه: حُذفت هذه الميزات من كل النماذج")
    k, q = K["wheat_coef"], K["price_coef"]
    ui.table(["ماذا نتوقع؟", "من ماذا؟", "R² الاختبار"],
             [["إنتاجية القمح", "الإنتاج والمساحة", n(f"{K['wheat_r2']:.3f}")],
              ["السعر بالليرة", "السعر بالدولار وسعر الصرف في الشهر نفسه", n(f"{K['price_r2']:.3f}")]])
    st.code(f"log(yield) = {k[0]:.2f} * log(production) - {abs(k[1]):.2f} * log(area)\nlog(price) = {q[0]:.2f} * log(usd) + {q[1]:.2f} * log(fx)", language=None)
    ui.read("هاتان هما المعادلتان اللتان وجدهما النموذج. المعاملات تساوي 1 و−1، أي أن النموذج أعاد كتابة القسمة والضرب. وR² = 1 في بيانات حقيقية علامة خطر، وليس سببًا للفرح.")

with st.container(border=True, key="card_t6"):
    y, z = Y["years"], Y["copied"]
    trap(6, f"{y['n']} سنة فقط", "هل يرافق المحصولَ الضعيف ارتفاعٌ أكبر في سعر الطحين؟ رقم الإنتاج واحد للبلد كله كل سنة، وتكراره على عشرات الأسواق لا يصنع معلومات جديدة.",
         "تحليل استكشافي فقط: لا نستطيع إثبات علاقة ولا نفيها", mid=True)
    a, b = st.columns([1.15, 1])
    with a:
        ui.legend([(dot(ui.WHEAT), "سنة واحدة، بين النصف الثاني منها والنصف الثاني من السنة السابقة")])
        fig = go.Figure()
        fig.add_hline(y=0, line=dict(color="#94A399", width=1.5))
        p = Y["points"]
        # إذا وُجدت نقطة قريبة فوق هذه النقطة نكتب السنة تحتها، حتى لا تتداخل الأرقام
        crowded = lambda v: any(abs(u["production"] - v["production"]) < .25 and 0 < u["change"] - v["change"] < .12 for u in p)
        fig.add_scatter(x=[v["production"] for v in p], y=[v["change"] * 100 for v in p], mode="markers+text", text=[str(v["year"]) for v in p], textposition=["bottom center" if crowded(v) else "top center" for v in p],
                        textfont=dict(family=ui.MONO, size=12, color=ui.MUTED), marker=dict(size=12, color=ui.WHEAT, line=dict(color="#fff", width=2)), customdata=[v["markets"] for v in p],
                        hovertemplate="<b>%{y:+.0f}%</b> ، إنتاج %{x:.2f} مليون طن<br>%{customdata} سوقًا<extra></extra>")
        fig.update_xaxes(gridcolor=ui.LINE, title=dict(text="إنتاج القمح (مليون طن)", font=dict(size=13)), range=[1, 3.5])
        fig.update_yaxes(gridcolor=ui.LINE, ticksuffix="%", range=[-55, 55])
        ui.plot(fig, "years_chart", 350, left=56, bottom=54)
        ui.read("المحور العمودي: تغيّر سعر الطحين بعد طرح تغيّر سعر الصرف.")
    with b:
        span = lambda r: f"من {ui.signed(r['low'], 2)} إلى {ui.signed(r['high'], 2)}"
        pair((f"الخطأ الشائع: {z['n']} سطرًا", ui.signed(z["r"], 2), f"المدى 95% {n(ui.signed(z['low'], 2) + ' – ' + ui.signed(z['high'], 2))}"),
             (f"الصحيح: {y['n']} سنة", ui.signed(y["r"], 2), f"المدى 95% {n(ui.signed(y['low'], 2) + ' – ' + ui.signed(y['high'], 2))}"))
        fake = z["low"] > 0 or z["high"] < 0
        ui.read("الرقم الكبير هو معامل الارتباط r. " + ("عند تكرار رقم السنة على الأسواق صار المدى ضيقًا ولا يضم الصفر، فيبدو أننا «أثبتنا» علاقة. " if fake else "عند تكرار رقم السنة على الأسواق صار المدى أضيق بكثير مما يجب. ")
                + "أما الحساب الصحيح فمداه واسع ويضم الصفر، أي أننا لا نعرف.")
        ui.read("استعملنا هنا الأسعار المرصودة فقط من ملف البنك الدولي، لأنها غير مقرّبة في 2016–2020. وكان في الخطة 14 سنة، لكن الأسعار المرصودة لا تكفي قبل 2013.")

# ---------------------------------------------------------------- 7
with st.container(border=True, key="card_t7"):
    trap(7, "المصادر تختلف", "في سنوات الحرب لا يوجد رقم واحد متفق عليه. اختيار الرقم الأقرب إلى توقعنا وإخفاء غيره تضليل.",
         "تجنبناه: نذكر المصدر بجانب كل رقم، ونعرض المدى")
    rows = []
    for s in ("2025", "2026"):
        q = R["wheat"]["reality"][s]["announced"]
        fao = f"{q['fao']['low']:.2f}" + (f" – {q['fao']['high']:.2f}" if q["fao"]["high"] != q["fao"]["low"] else "")
        ministry = f"{q['ministry']['value']:.2f}"
        rows.append([f"محصول {s}", f'<a href="{q["fao"]["url"]}">{n(fao)}</a>', f'<a href="{q["ministry"]["url"]}">{n(ministry)}</a>', pct(Z[s]["spread"])])
    ui.table(["الموسم", "FAO (مليون طن)", "وزارة الزراعة (مليون طن)", "الفرق بين أعلى رقم وأدناه"], rows)
    ui.read(f"في 2026 الفرق بين المصدرين {pct(Z['2026']['spread'])}. أي نموذج خطؤه أقل من ذلك لا نستطيع أن نحكم عليه بدقة، لأن «الحقيقة» نفسها غير مؤكدة.")

with st.expander("شرح أوسع: كيف أجرينا الفحوص؟"):
    fl = C["horizons"]["3"]
    st.markdown(f"""
- **الفخ 1:** ملف البنك الدولي فيه عمود للسعر المرصود وعمود للسعر المقدَّر. حسبنا التغيّر المرصود عندما رُصد السعر في الشهرين، والتغيّر المقدَّر عندما لم يُرصد في أي منهما. ونتيجة الخبز سالبة في الحالتين، وقد يكون السبب أن سعره مدعوم وتحدده القرارات. وللطحين خلال ثلاثة أشهر كان R² = {fl['observed']['by_commodity']['flour']:.2f} على المرصود و{fl['estimated']['by_commodity']['flour']:.2f} على المقدَّر.
- **الفخ 2:** حوّلنا التغيّر المتوقع إلى سعر، ثم حسبنا R² على السعر الخام لـ {I['n']:,} حالة منذ كانون الثاني 2025.
- **الفخ 3:** تبحث الدالة `currency_jump` عن نسبة قريبة من 0.01، وتقسم على 100 فقط إذا وجدتها. ويوجد اختبار آلي يصنع قفزة وهمية ويتأكد من إصلاحها.
- **الفخ 4:** التقسيم العشوائي 5 أجزاء، والزمني 5 نوافذ متوسعة. ونقيس الطريقتين على السطور نفسها حتى تكون المقارنة عادلة.
- **الفخ 5:** اختبرنا القمح على 2011–2024 والأسعار على {K['price_n']:,} سطرًا منذ 2025. عمود الدولار في ملف WFP محسوب أصلًا من سعر الصرف، فهو ليس معلومة مستقلة.
- **الفخ 6:** لكل سنة نقارن متوسط سعر الطحين بين تموز وكانون الأول بمتوسط الفترة نفسها من السنة السابقة في الأسواق نفسها، ثم نطرح تغيّر سعر الصرف. والمدى من إعادة المعاينة 4000 مرة.
- **الارتباط لا يثبت السببية:** حتى لو ظهرت علاقة واضحة، فقد يكون وراءها عامل ثالث، مثل الحرب أو الوقود أو الاستيراد.
""")
st.html(f'<p class="foot">المصادر: الأسعار المرصودة من WFP عبر HDX. الأسعار المقدَّرة من <a href="https://data.humdata.org/dataset/syrian-arab-republic-real-time-prices">World Bank Real Time Prices عبر HDX</a>، رخصة CC BY، حتى {ui.month_name(M["wb_last"])}. تاريخ التنزيل {n(R["downloaded"])}.</p>')
ui.warning()
