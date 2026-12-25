import plotly.graph_objects as go
import streamlit as st

from app import charts, ui
from app.ui import n
from src import config as c

R = ui.results()
W, P, C, S = R["wheat"], R["prices"], R["compare"], st.session_state
D = C["wheat"]
f2, f3 = (lambda v: n(ui.signed(v, 2))), (lambda v: n(f"{v:.3f}"))
CEILING = "Gradient Boosting (سقف مقارنة)"
line = lambda color, dash="": f'<path d="M0 6h30" stroke="{color}" stroke-width="2.5"{dash and " stroke-dasharray=" + chr(34) + "6 4" + chr(34)}/>'
dot = lambda color: f'<circle cx="15" cy="6" r="5.5" fill="{color}"/>'

LOG = "نقاط (فرق اللوغاريتم × 100، وهو قريب من النسبة المئوية)"
TASKS = {"yield": ("إنتاجية القمح", W["models"], W["chosen"]["yield"], 2, "طن لكل هكتار", 1),
         "production": ("إنتاج القمح", W["models_production"], W["chosen"]["production"], 2, "مليون طن", 1),
         "1": ("السعر بعد شهر", P["models"]["1"] | {CEILING: C["prices"]["1"]["ceiling"]}, P["chosen"]["1"], 3, LOG, 100),
         "3": ("السعر بعد 3 أشهر", P["models"]["3"] | {CEILING: C["prices"]["3"]["ceiling"]}, P["chosen"]["3"], 3, LOG, 100)}

st.html("""<div class="band lab"><p class="t" role="heading" aria-level="1">مقارنة النماذج</p>
<p>كل نموذج بجانب خطوط الأساس البسيطة، على بيانات لم يرها. ثم نسأل: أين ينجح؟ وأين يفشل؟ وهل تعلّم شيئًا حقيقيًا؟</p></div>""")
cards = []
for name, table, chosen, bases, *_rest in TASKS.values():       # نقارن بأقوى خط أساس، لا بأسهلها
    rival = min(list(table)[:bases], key=lambda k: table[k]["mae"])
    v = 1 - table[chosen]["mae"] / table[rival]["mae"]
    cards.append(charts.card("green" if v > 0 else "up", name, v * 100, f"{chosen} {'أفضل' if v > 0 else 'أسوأ'} من أقوى خط أساس: {rival}", suffix="%", signed=True))
charts.kpis("compare_kpis", cards)

# ---------------------------------------------------------------- الجدول الكامل
with st.container(border=True, key="card_table"):
    st.segmented_control("ماذا نتوقع؟", list(TASKS), format_func=lambda k: TASKS[k][0], key="task", required=True)
    name, table, chosen, bases, unit, scale = TASKS[S.task]
    count = next(iter(table.values()))["n"]
    ui.title(f"{name}: كل النماذج", f"MAE بوحدة {unit}، على {count} حالة اختبار. الأقل أفضل.")
    a, b = st.columns([1, 1.15])
    order = sorted(table, key=lambda k: -table[k]["mae"])
    baseline = list(table)[:bases]
    with a:
        ui.legend([(dot(ui.GREEN), "النموذج المختار"), (dot(ui.MUTED), "خط أساس"), (dot("#B7A4E8"), "نموذج آخر")])
        fig = go.Figure()
        for i, k in enumerate(order):
            color = ui.GREEN if k == chosen else ui.MUTED if k in baseline else "#B7A4E8"
            v = table[k]["mae"] * scale
            fig.add_scatter(x=[0, v], y=[i, i], mode="lines", line=dict(color="#E3E8E0", width=3), hoverinfo="skip")
            fig.add_scatter(x=[v], y=[i], mode="markers", marker=dict(size=14, color=color, line=dict(color="#fff", width=2)), hovertemplate=f"<b>{v:.3f}</b><extra></extra>")
        fig.update_xaxes(gridcolor=ui.LINE, range=[0, table[order[0]]["mae"] * scale * 1.1])
        ui.row_names(fig, order)
        ui.plot(fig, "mae_chart", 60 + 48 * len(order), left=16)
    with b:
        rows = [[k + (" (المختار)" if k == chosen else ""), n(f"{v['mae'] * scale:.{3 if scale == 1 else 2}f}"), n(f"{v['rmse'] * scale:.{3 if scale == 1 else 2}f}"), f2(v["r2"]), f2(v["skill"])] for k, v in table.items()]
        ui.table(["النموذج", "MAE", "RMSE", "R²", "المهارة"], rows, ["me" if k == chosen else "base" if k in baseline else "" for k in table])
        best = order[-1]
        text = "النموذج المختار هو أقلها خطأً في الاختبار." if best == chosen else f"أقل خطأ في الاختبار كان لـ <b>{best}</b>، وليس للنموذج المختار."
        if S.task in ("1", "3"):
            text += f" اخترنا {chosen} بالتحقق الزمني داخل بيانات التدريب، قبل رؤية الاختبار. وحتى Gradient Boosting، وهو أقوى وأعقد، لم يتغلب على توقع «لا تغيّر». فتبدو المشكلة في صعوبة السؤال، لا في بساطة الانحدار."
        else:
            if S.task == "production":
                text += " فتوقع «إنتاج هذه السنة مثل السنة السابقة» أدق، لأن الإنتاج يتغير مع المساحة التي لا يعرفها النموذج." if best == "السنة السابقة" else ""
            text += f" <b>تنبيه:</b> اخترنا {chosen} لأنه الأقل خطأً بين {len(table) - bases} نماذج على هذه المواسم نفسها، فرقمه متفائل قليلًا. الاختبار النظيف فعلًا هو موسما 2025 و2026 في «اختبار الواقع»."
        ui.read(text)

# ---------------------------------------------------------------- أين ينجح
with st.container(border=True, key="card_where"):
    if S.task in ("yield", "production"):
        a, b = st.columns([1.3, 1])
        old, new = D["periods"]["قبل 2011"], D["periods"]["منذ 2011"]
        with a:
            ui.title("أين ينجح نموذج الإنتاجية وأين يفشل؟", f"المرصود وتوقع {W['chosen']['yield']} لكل موسم لم يره")
            ui.legend([(line(ui.WHEAT), "المرصود"), (line(ui.GREEN, "y"), "المتوقع")])
            q = D["residuals"]
            fig = go.Figure()
            for v in q:
                fig.add_scatter(x=[v["year"]] * 2, y=[v["actual"], v["predicted"]], mode="lines", line=dict(color="#D5DDD2", width=5), hoverinfo="skip")
            for key, color, dash, word in (("actual", ui.WHEAT, "solid", "المرصود"), ("predicted", ui.GREEN, "dash", "المتوقع")):
                fig.add_scatter(x=[v["year"] for v in q], y=[v[key] for v in q], mode="lines+markers", line=dict(color=color, width=2.5, dash=dash), marker=dict(size=8),
                                hovertemplate=f"{word}: <b>%{{y:.2f}}</b><br>%{{x}}<extra></extra>")
            fig.update_xaxes(showgrid=False, dtick=5)
            fig.update_yaxes(gridcolor=ui.LINE, rangemode="tozero")
            ui.plot(fig, "where_chart", 340)
        with b:
            st.html(f"""<div class="pair"><div class="ok"><b>قبل 2011</b><span class="v n">{ui.signed(old['skill'], 2)}</span><small>مهارة على {old['n']} مواسم</small></div>
<div class="bad"><b>منذ 2011</b><span class="v n">{ui.signed(new['skill'], 2)}</span><small>مهارة على {new['n']} موسمًا</small></div></div>""")
            ui.read(f"<b>التحسّن كله جاء من المواسم القديمة.</b> منذ 2011 صار النموذج أسوأ من المتوسط التاريخي: خطؤه {f3(new['mae'])} مقابل {f3(old['mae'])} قبلها.")
            ui.read(f"متوسط الخطأ (المرصود ناقص المتوقع) {f2(D['bias'])} طن لكل هكتار، أي أن النموذج يبالغ في التوقع غالبًا. والارتباط الذاتي للأخطاء {f2(D['autocorrelation'])}، فخطأ السنة لا يدلنا كثيرًا على خطأ السنة التي بعدها.")
    else:
        q, name3 = C["prices"][S.task], {"1": "شهر", "3": "3 أشهر"}[S.task]
        a, b = st.columns([1.1, 1])
        with a:
            st.segmented_control("قسّم الأداء بحسب", ["المحافظة", "السلعة", "الفترة"], key="part", required=True)
            ui.title("أين ينجح نموذج الأسعار وأين يفشل؟", "درجة المهارة: يمين الصفر أفضل من توقع «لا تغيّر»، ويساره أسوأ")
            half = lambda k: f"النصف {'الأول' if k[-1] == '1' else 'الثاني'} من {k[:4]}"
            parts = {"المحافظة": {ui.gov_ar(k): v for k, v in q["by_gov"].items()}, "السلعة": {ui.commodity_ar(k): v for k, v in P["by_commodity"][S.task].items()},
                     "الفترة": {half(k): v for k, v in q["by_half"].items()}}[S.part]
            order = sorted(parts, key=lambda k: parts[k]["skill"]) if S.part != "الفترة" else list(parts)[::-1]
            fig = go.Figure()
            fig.add_vline(x=0, line=dict(color="#94A399", width=1.5))
            for i, k in enumerate(order):
                v = parts[k]["skill"]
                color = ui.GREEN if v > 0 else ui.UP
                fig.add_scatter(x=[0, v], y=[i, i], mode="lines", line=dict(color=color, width=4), opacity=.35, hoverinfo="skip")
                fig.add_scatter(x=[v], y=[i], mode="markers+text", marker=dict(size=12, color=color, line=dict(color="#fff", width=2)), text=[f"{v:+.2f}"], textposition="middle left" if v < 0 else "middle right",
                                textfont=dict(family=ui.MONO, size=13, color=ui.INK), cliponaxis=False, hovertemplate=f"<b>{v:+.3f}</b><br>{parts[k]['n']} حالة<extra></extra>")
            edge = max(.3, max(abs(v["skill"]) for v in parts.values())) * 1.35
            fig.update_xaxes(range=[-edge, edge], gridcolor=ui.LINE)
            ui.row_names(fig, order)
            ui.plot(fig, f"part_chart_{S.part}", 70 + 42 * len(order), left=16)
        with b:
            ui.title("متوسط خطأ كل شهر", "المرصود ناقص المتوقع. تحت الصفر: توقع النموذج ارتفاعًا أكبر مما حدث")
            mb = q["month_bias"]
            fig = go.Figure()
            fig.add_bar(x=[m + "-15" for m in mb], y=[v * 100 for v in mb.values()], marker=dict(color=[ui.GREEN if v > 0 else ui.UP for v in mb.values()], cornerradius=3),
                        customdata=[ui.month_name(m) for m in mb], hovertemplate="<b>%{y:+.1f}</b><br>%{customdata}<extra></extra>")
            fig.add_hline(y=0, line=dict(color="#94A399", width=1.5))
            ticks = [m for m in mb if m[5:] in ("01", "07")]
            fig.update_xaxes(showgrid=False, tickvals=[m + "-15" for m in ticks], ticktext=ticks, tickangle=0)
            fig.update_yaxes(gridcolor=ui.LINE)
            ui.plot(fig, "bias_chart", 300)
            ui.read(f"في المتوسط يبالغ النموذج بمقدار {n(format(abs(q['bias']) * 100, '.1f'))} نقطة، والأرجح لأنه تعلّم من سنوات تضخم أعلى. والارتباط الذاتي لخطأ الأشهر {f2(q['autocorrelation'])}" + ("، أي أن الأخطاء تأتي متتابعة في الاتجاه نفسه." if q["autocorrelation"] > .3 else "، وهو ضعيف."))
            good = [half(k) for k, v in q["by_half"].items() if v["skill"] > 0]
            ui.read(f"الفترة الوحيدة التي تغلّب فيها على الساذج: {'، '.join(good)}. فترة واحدة لا تكفي لنقول إنه تحسّن." if good else "لم يتغلب النموذج على التوقع الساذج في أي نصف سنة.")

# ---------------------------------------------------------------- خلط الهدف
Z = D["shuffle"]
with st.container(border=True, key="card_shuffle"):
    a, b = st.columns([1.2, 1])
    with a:
        ui.title("اختبار خلط الهدف: هل تعلّم النموذج شيئًا حقيقيًا؟", f"خلطنا إنتاجية المواسم عشوائيًا {Z['n']} مرة، وأعدنا التدريب والاختبار كل مرة")
        ui.legend([('<rect width="22" height="12" rx="3" fill="#C9BDEB"/>', "مهارة Ridge بعد الخلط"), (line(ui.GREEN), "مهارته على البيانات الحقيقية")])
        e = Z["edges"]
        fig = go.Figure()
        fig.add_bar(x=[(e[i] + e[i + 1]) / 2 for i in range(len(e) - 1)], y=Z["hist"], width=(e[1] - e[0]) * .9, marker=dict(color="#C9BDEB", cornerradius=3), hovertemplate="%{y} مرة عند <b>%{x:.2f}</b><extra></extra>")
        fig.add_vline(x=Z["skill"], line=dict(color=ui.GREEN, width=3))
        fig.update_xaxes(showgrid=False)
        fig.update_yaxes(gridcolor=ui.LINE)
        ui.plot(fig, "shuffle_chart", 300)
    with b:
        st.html(f"""<div class="pair"><div class="ok"><b>بيانات القمح الحقيقية</b><span class="v n">{ui.signed(Z['skill'], 2)}</span><small>مهارة Ridge</small></div>
<div class="bad"><b>بعد الخلط</b><span class="v n">{ui.signed(Z['shuffled_mean'], 2)}</span><small>متوسط {Z['n']} محاولة</small></div></div>""")
        ui.read(f"عند الخلط تنقطع العلاقة بين المناخ والمحصول، فانهارت المهارة كما يجب. ونحو {n(format(Z['p'] * 100, '.1f') + '%')} فقط من المحاولات العشوائية بلغت مهارة النموذج الحقيقي. "
                "فالنموذج تعلّم شيئًا على الأرجح، لكنه قليل، وجزء منه يأتي من إنتاجية السنة السابقة لا من المطر.")
        ui.read(f"<b>أما نموذج الأسعار فلم يجتز الاختبار:</b> مهارته بعد شهر {f2(P['models']['1'][P['chosen']['1']]['skill'])}، وبعد خلط هدفه {f2(C['prices']['1']['shuffled_skill'])}. لا فرق يُذكر، أي أنه لم يتعلم أكثر من متوسط التغيّر.")

a, b = st.columns(2)
with a.container(border=True, key="card_vif", height="stretch"):
    NAMES = {"rain": "مطر الموسم كله", "rain_autumn": "مطر الخريف", "rain_spring": "مطر الربيع", "temp": "متوسط الحرارة", "spring_max": "أقصى حرارة في الربيع", "prev": "إنتاجية السنة السابقة", "year": "السنة"}
    ui.title("VIF: هل تكرر الميزات بعضها؟", "1 يعني لا تكرار، وفوق 5 يعني ترابطًا قويًا")
    rows = sorted(D["vif"].items(), key=lambda t: -t[1])
    ui.table(["الميزة", "VIF"], [[NAMES[k], n(f"{v:.2f}")] for k, v in rows])
    ui.read(f"أعلى قيمة لـ{NAMES[rows[0][0]]}، لأن مطر الخريف والربيع جزء منه. لا ميزة تتجاوز 5، لكن {W['seasons']} موسمًا عدد قليل، فحتى هذا الترابط يضر النموذج الخطي العادي." if rows[0][1] < 5 else "توجد ميزة يتجاوز VIF فيها 5، ولهذا نحتاج إلى Ridge وLasso.")
with b.container(border=True, key="card_alarm", height="stretch"):
    Q = R["lab"]["warning"]
    q = Q["cuts"]["0.2"]
    precision, recall = q["tp"] / (q["tp"] + q["fp"]), q["tp"] / (q["tp"] + q["fn"])
    f1 = 2 * precision * recall / (precision + recall)
    ui.title("إنذار قفزات الأسعار", "Logistic Regression، عندما يبلغ الاحتمال 20%")
    ui.table(["المقياس", "القيمة", "معناه"], [["Precision", f3(precision), "نسبة الإنذارات الصحيحة"], ["Recall", f3(recall), "نسبة القفزات التي اكتشفناها"],
                                           ["F1", f3(f1), "يجمع المقياسين في رقم واحد"], ["AUC", f3(Q["auc"]), "0.5 تعني تخمينًا عشوائيًا"]])
    ui.read(f"اكتشف الإنذار {q['tp']} قفزة من {q['tp'] + q['fn']}، لكنه أطلق {n(q['fp'])} إنذارًا كاذبًا. لا يصلح للاستعمال، والتفصيل في «مختبر الانحدار».")

with st.expander("شرح أوسع: كيف نقرأ هذه الأرقام؟"):
    cov = P["coverage"]
    st.markdown(f"""
- **خط الأساس:** توقع بسيط لا يحتاج إلى تعلم، مثل المتوسط أو قيمة السنة السابقة. النموذج الذي لا يتغلب عليه لا فائدة منه، مهما بدا معقدًا.
- **MAE وRMSE:** كلاهما متوسط خطأ بوحدة الهدف. لكن RMSE يعاقب الأخطاء الكبيرة أكثر، فإذا زاد كثيرًا على MAE فهناك أخطاء كبيرة متفرقة.
- **R² السالبة:** تعني أن النموذج أسوأ من توقع متوسط فترة الاختبار نفسها، وهو رقم لا يعرفه أحد مسبقًا. لذلك قد تكون R² سالبة والمهارة موجبة.
- **درجة المهارة:** `1 − MAE(النموذج) ÷ MAE(خط الأساس)`. للقمح نقارن بالمتوسط التاريخي، وللأسعار بتوقع «لا تغيّر».
- **البواقي:** المرصود ناقص المتوقع. نريدها صغيرة ومتوزعة حول الصفر دون نمط. النمط يعني أن النموذج فاتته معلومة.
- **الارتباط الذاتي:** هل يشبه خطأ هذا الشهر خطأ الشهر الذي قبله؟ في توقع 3 أشهر تتداخل الفترات، فجزء من الارتباط متوقع.
- **مدى التنبؤ 80%:** وقع داخله {cov['1'] * 100:.0f}% من القيم الحقيقية بعد شهر، و{cov['3'] * 100:.0f}% بعد ثلاثة أشهر. فالمدى صادق رغم ضعف التوقع نفسه.
- **لماذا لا نغيّر نموذج الأسعار الآن؟** بعد رؤية نتائج الاختبار، أي اختيار جديد يعتمد عليها هو نوع من التسرّب. لذلك يبقى الاختيار كما كان.
""")
st.html('<p class="foot">القمح: نافذة متوسعة على مواسم 2002–2024. الأسعار: تدريب على ما قبل كانون الثاني 2025، واختبار على ما بعده. الكود في <code>src/compare.py</code>.</p>')
ui.warning()
