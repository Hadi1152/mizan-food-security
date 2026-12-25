import plotly.graph_objects as go
import streamlit as st

from app import ui
from app.ui import n
from src import config as c

R = ui.results()
L, W = R["lab"], R["wheat"]
S = st.session_state
NAMES = {"rain": "مطر الموسم كله", "rain_autumn": "مطر الخريف", "rain_spring": "مطر الربيع", "temp": "متوسط الحرارة",
         "spring_max": "أقصى حرارة في الربيع", "prev": "إنتاجية السنة السابقة", "year": "السنة", "intercept": "الحد الثابت"}
VIOLET = "#6D4FC4"
line = lambda color, dash="": f'<path d="M0 6h30" stroke="{color}" stroke-width="2.5"{dash and " stroke-dasharray=" + chr(34) + "6 4" + chr(34)}/>'
dot = lambda color: f'<circle cx="15" cy="6" r="5.5" fill="{color}"/>'

st.html(f"""<div class="band lab"><p class="t" role="heading" aria-level="1">مختبر الانحدار</p>
<p>حرّك الإعدادات بنفسك، وشاهد كيف يتغيّر النموذج وخطؤه. البيانات هي {W['seasons']} موسمًا من القمح والمناخ.</p></div>
<div class="steps"><div><b>خطأ التدريب</b>خطأ النموذج على المواسم التي تعلّم منها. يقل كلما زاد التعقيد، وقد يخدعنا.</div>
<div><b>خطأ الاختبار</b>خطؤه على {W['tested']} موسمًا لم يرها، بنافذة متوسعة. هذا هو الرقم المهم.</div>
<div><b>MAE</b>متوسط الخطأ المطلق بالطن لكل هكتار. إذا كان {n('0.50')} فالتوقع يبتعد عن الواقع نصف طن في المتوسط.</div></div>""")


def two_lines(xs, train, test, now, mean, log=False):
    """خطأ التدريب والاختبار على محور واحد، مع علامة على الاختيار الحالي."""
    fig = go.Figure()
    fig.add_vline(x=now, line=dict(color="#AEBBAF", width=1.5))
    fig.add_hline(y=mean, line=dict(color=ui.MUTED, width=1.5, dash="dash"))
    for ys, color, name in ((train, ui.WHEAT, "التدريب"), (test, VIOLET, "الاختبار")):
        fig.add_scatter(x=xs, y=ys, mode="lines", line=dict(color=color, width=2.5),
                        hovertemplate=name + ": <b>%{y:.3f}</b><extra></extra>")
        i = xs.index(now)
        fig.add_scatter(x=[now], y=[ys[i]], mode="markers", marker=dict(size=12, color=color, line=dict(color="#fff", width=2)), hoverinfo="skip")
    fig.update_xaxes(gridcolor=ui.LINE, type="log" if log else "linear", dtick=1 if log else None)
    fig.update_yaxes(gridcolor=ui.LINE)
    return fig


ERRORS = [(line(VIOLET), "خطأ الاختبار"), (line(ui.WHEAT), "خطأ التدريب"), (line(ui.MUTED, "y"), "المتوسط التاريخي")]

# ---------------------------------------------------------------- α
A = L["alpha"]
al = lambda v: f"{v:,.0f}" if v >= 100 else f"{v:.3g}"
with st.container(border=True, key="card_alpha"):
    ui.title("1. قوة العقوبة α: كيف تتقلص المعاملات؟", "العقوبة ثمن يدفعه النموذج على كل معامل كبير. كلما زادت α صغرت المعاملات.")
    a, b = st.columns([1, 1.6], vertical_alignment="bottom")
    a.segmented_control("النموذج", list(A["paths"]), key="lab_model", required=True)
    path = A["paths"][S.lab_model]
    with b:
        i = st.select_slider("قوة العقوبة α", range(len(path)), value=15, key=f"alpha_{S.lab_model}",
                             format_func=lambda k: al(path[k]['alpha']))
    now = path[i]
    kept = sum(abs(v) > 1e-9 for v in now["coef"])
    a, b = st.columns(2)
    with a:
        ui.title("المعاملات", "بعد توحيد مقياس الميزات، تدريب حتى 2024")
        order = list(range(len(A["features"])))[::-1]
        fig = go.Figure()
        fig.add_vline(x=0, line=dict(color="#94A399", width=1.5))
        for row, k in enumerate(order):
            v = now["coef"][k]
            off = abs(v) < 1e-9
            fig.add_scatter(x=[0, v], y=[row, row], mode="lines", line=dict(color=ui.GREEN if v > 0 else ui.UP, width=9), hoverinfo="skip")
            fig.add_scatter(x=[v], y=[row], mode="markers", marker=dict(size=12, color="#fff" if off else ui.GREEN if v > 0 else ui.UP,
                            line=dict(color="#94A399" if off else "#fff", width=2)), hovertemplate=f"<b>{v:+.3f}</b><extra></extra>")
        top = max(abs(v) for v in path[0]["coef"]) * 1.15
        fig.update_xaxes(range=[-top, top], gridcolor=ui.LINE)
        ui.row_names(fig, [NAMES[A["features"][k]] + ("  (حُذفت)" if abs(now["coef"][k]) < 1e-9 else "") for k in order])
        ui.plot(fig, "coef_chart", 400, left=16)
    with b:
        ui.title("الخطأ عند كل قيمة α", "MAE بالطن لكل هكتار، والأقل أفضل")
        ui.legend(ERRORS)
        ui.plot(two_lines([p["alpha"] for p in path], [p["train"] for p in path], [p["test"] for p in path], now["alpha"], A["mean"], log=True),
                "alpha_chart", 366)
    low = min(path, key=lambda p: p["test"])
    text = f"عند α = {n(al(now['alpha']))} بقيت <b>{kept}</b> من {len(now['coef'])} ميزات، وخطأ الاختبار {n(format(now['test'], '.3f'))} مقابل {n(format(now['train'], '.3f'))} في التدريب. "
    if kept == 0:
        text += "حُذفت كل الميزات، فصار النموذج يتوقع المتوسط دائمًا. "
    elif now["test"] > A["mean"]:
        text += "وهو أسوأ من توقع المتوسط التاريخي، أي أن النموذج يحفظ ضجيج التدريب. "
    text += f"أقل خطأ اختبار في هذا الرسم {n(format(low['test'], '.3f'))} عند α = {n(al(low['alpha']))}، لكننا عرفناه بعد رؤية الاختبار، فلا نعدّه نتيجة. في صفحة «القمح والمناخ» يختار النموذج α من الماضي وحده، وخطؤه {n(format(W['models'][S.lab_model]['mae'], '.3f'))}."
    ui.read(text)

# ---------------------------------------------------------------- كثير الحدود
P = L["poly"]
err = lambda v: f"{v:.3f}" if v < 100 else f"{v:.0f}"
D = {int(k): v for k, v in P["degrees"].items()}
with st.container(border=True, key="card_poly"):
    ui.title("2. درجة كثير الحدود: متى يصير المنحنى أذكى من اللازم؟", "الإنتاجية من مطر الموسم وحده. الدرجة 1 خط مستقيم، وكل درجة تضيف انحناءً.")
    st.slider("درجة كثير الحدود", 1, max(D), key="degree")
    g = D[S.degree]
    a, b = st.columns(2)
    with a:
        ui.legend([(dot(ui.WHEAT), "موسم من التدريب"), (line(VIOLET), f"منحنى الدرجة {S.degree}")])
        fig = go.Figure()
        fig.add_scatter(x=[p["rain"] for p in W["points"]], y=[p["yield"] for p in W["points"]], mode="markers", text=[p["year"] for p in W["points"]],
                        marker=dict(size=9, color=ui.WHEAT, line=dict(color="#fff", width=1.5)), hovertemplate="<b>%{y:.2f}</b> طن لكل هكتار<br>%{x:.0f} مم، %{text}<extra></extra>")
        fig.add_scatter(x=P["grid"], y=g["curve"], mode="lines", line=dict(color=VIOLET, width=3), hoverinfo="skip")
        fig.update_xaxes(gridcolor=ui.LINE, ticksuffix=" mm")
        fig.update_yaxes(gridcolor=ui.LINE, range=[0, 3.4])
        ui.plot(fig, "poly_chart", 350)
    with b:
        rows = [[f"{d}", n(f"{v['train']:.3f}"), n(f"{v['r2']:.2f}"), n(err(v['test']))] for d, v in D.items()]
        ui.table(["الدرجة", "خطأ التدريب", "R² التدريب", "خطأ الاختبار"], rows, ["me" if d == S.degree else "" for d in D])
    ui.read(f"في الدرجة {S.degree} يفسّر النموذج {n(format(g['r2'] * 100, '.0f') + '%')} من تباين التدريب، وخطأ الاختبار {n(err(g['test']))}. "
            f"كل زيادة في الدرجة ترفع R² على التدريب، لكن خطأ الاختبار يرتفع من {n(err(D[1]['test']))} في الدرجة 1 إلى {n(err(D[max(D)]['test']))} في الدرجة {max(D)}. "
            "هذا هو <b>overfitting</b>: يحفظ المنحنى نقاط التدريب، ثم يعطي أرقامًا مستحيلة خارجها.")

# ---------------------------------------------------------------- من الصفر
G = L["scratch"]
with st.container(border=True, key="card_scratch"):
    ui.title("3. الانحدار من الصفر بمكتبة NumPy", "طريقتان للوصول إلى المعاملات نفسها، ثم مقارنة مع scikit-learn.")
    a, b = st.columns(2)
    with a:
        st.markdown("**المعادلة الطبيعية:** حل مباشر في خطوة واحدة.")
        st.latex(r"w = (X^{T}X)^{-1}X^{T}y")
        st.code("A = np.column_stack([np.ones(len(X)), X])\nw = np.linalg.solve(A.T @ A, A.T @ y)", language="python")
    with b:
        st.markdown("**Gradient Descent:** خطوات صغيرة عكس اتجاه ميل الخطأ.")
        st.latex(r"w \leftarrow w - \eta\,\frac{2}{n}\,A^{T}(Aw - y)")
        st.code("for _ in range(steps):\n    w = w - rate * 2 / n * A.T @ (A @ w - y)", language="python")
    rates = [float(k) for k in G["runs"]]
    a, b = st.columns(2)
    with a:
        st.select_slider("سرعة التعلم η", rates, key="rate")
        run = G["runs"][str(S.rate)]
        ui.legend([(line(VIOLET), "MSE بعد كل خطوة"), (line(ui.MUTED, "y"), "أقل خطأ ممكن")])
        fig = go.Figure()
        fig.add_hline(y=G["best_loss"], line=dict(color=ui.MUTED, width=1.5, dash="dash"))
        steps = [int(k) for k in run["loss"]]
        fig.add_scatter(x=[k + 1 for k in steps], y=list(run["loss"].values()), customdata=steps, mode="lines+markers", line=dict(color=VIOLET, width=2.5), marker=dict(size=5),
                        hovertemplate="بعد %{customdata} خطوة: <b>%{y:.3g}</b><extra></extra>")
        fig.update_xaxes(type="log", gridcolor=ui.LINE, dtick=1)
        fig.update_yaxes(type="log", gridcolor=ui.LINE, dtick=1)
        ui.plot(fig, "loss_chart", 300, left=56)
        if run["converged"]:
            close = run["gap"] < 1e-3
            ui.read(f"بعد {G['steps']} خطوة أكبر فرق عن scikit-learn هو {n(format(run['gap'], '.1e'))}. " + ("وصلت الطريقة إلى الحل نفسه." if close else "السرعة بطيئة، فلم تصل بعد إلى الحل."))
        else:
            ui.read(f"<b>تباعد الخطأ</b> وتوقفنا بعد {run['steps']} خطوة. السبب أن السرعة أكبر من الحد {n(format(G['limit'], '.3f'))}، وهو حد نحسبه من بيانات التدريب نفسها.")
    with b:
        gd = run["coef"]
        rows = [[NAMES[f], n(ui.signed(G["sklearn"][k], 4)), n(ui.signed(G["normal"][k], 4)), n(ui.signed(gd[k], 4)) if gd else '<span class="off">تباعد</span>']
                for k, f in enumerate(G["features"])]
        ui.table(["المعامل", "scikit-learn", "المعادلة الطبيعية", "Gradient Descent"], rows)
        ui.read(f"أكبر فرق بين المعادلة الطبيعية وscikit-learn هو {n(format(G['normal_gap'], '.0e'))}، وهو خطأ تقريب الحاسوب لا غير. وكتبنا Ridge من الصفر أيضًا، والفرق فيه {n(format(G['ridge_gap'], '.0e'))}. الكود كامل في <code>src/scratch.py</code>.")

# ---------------------------------------------------------------- الإنذار
Q = L["warning"]
with st.container(border=True, key="card_warning"):
    ui.title("4. Logistic Regression: هل يمكن أن ننذر بارتفاع كبير؟", "هذا النموذج يتوقع احتمال حدث (نعم أو لا) بدل رقم. والحدث هنا قفزة في سعر سلعة خلال 3 أشهر.")
    cuts = {float(k): v for k, v in Q["cuts"].items()}
    a, b = st.columns(2)
    with a:
        ui.read(f"عرّفنا القفزة من بيانات التدريب: ارتفاع يزيد على {n(format(Q['limit'] * 100, '.0f') + '%')} خلال {Q['horizon']} أشهر، وحدث ذلك في {n(format(Q['rate_train'] * 100, '.0f') + '%')} من حالات التدريب. "
                f"أما في الاختبار (منذ كانون الثاني 2025) فحدث في {n(format(Q['rate_test'] * 100, '.1f') + '%')} فقط من {Q['n']} حالة.")
        cut = st.select_slider("أطلق الإنذار إذا بلغ الاحتمال", list(cuts), value=0.20, key="cut", format_func=lambda v: f"{v * 100:.1f}%")
        q = cuts[cut]
        ui.table(["", "حدثت قفزة", "لم تحدث"], [["أطلقنا إنذارًا", n(q["tp"]), n(q["fp"])], ["لم نطلق", n(q["fn"]), n(q["tn"])]])
    with b:
        alarms = q["tp"] + q["fp"]
        right = f"{q['tp'] / alarms * 100:.1f}%" if alarms else "لا إنذارات"
        st.html(f"""<div class="pair"><div class="bad"><b>AUC</b><span class="v n">{Q['auc']:.2f}</span><small>{n('0.50')} تعني تخمينًا عشوائيًا، و{n('1.00')} تعني تمييزًا كاملًا</small></div>
<div class="bad"><b>دقة الإنذار</b><span class="v">{n(right) if alarms else right}</span><small>نسبة الإنذارات الصحيحة، واكتشف {q['tp']} من {q['tp'] + q['fn']} قفزة</small></div></div>""")
        ui.read(f"<b>النتيجة: الإنذار لا يصلح للاستعمال.</b> كل الاحتمالات التي أعطاها النموذج محصورة بين {n(format(Q['p_min'] * 100, '.1f') + '%')} و{n(format(Q['p_max'] * 100, '.1f') + '%')}، أي أنه يكرر نسبة التدريب تقريبًا ولا يميّز بين الحالات. جرّب تحريك الحد: خطوات قليلة تنقله من إنذار دائم إلى صمت تام.")

with st.expander("شرح أوسع: متى نستعمل كل خوارزمية؟"):
    M = W["models"]
    st.markdown(f"""
- **Simple Linear Regression:** ميزة واحدة وخط واحد. استعملناه لعلاقة المطر بالإنتاجية، لأنه أسهل نموذج يمكن شرحه. MAE = {M['Simple Linear']['mae']:.3f}.
- **Multiple Linear Regression:** كل الميزات معًا دون عقوبة. مع {W['seasons']} موسمًا فقط يحفظ الضجيج، فصار أسوأ النماذج: {M['Multiple Linear']['mae']:.3f}.
- **Polynomial Regression:** يسمح للخط بالانحناء، لنسأل: هل تقل فائدة المطر بعد حد معين؟ الدرجة 2 لم تحسّن التوقع: {M['Polynomial']['mae']:.3f}.
- **Ridge (L2):** يعاقب مجموع مربعات المعاملات، فيصغّرها كلها ولا يحذف شيئًا. يفيد عندما تترابط الميزات.
- **Lasso (L1):** يعاقب مجموع القيم المطلقة، فتصل بعض المعاملات إلى الصفر تمامًا. لذلك يختار الميزات بنفسه.
- **ElasticNet:** يجمع العقوبتين مناصفة، وهو النموذج الذي اختاره التحقق الزمني لتوقع الإنتاجية.
- **Logistic Regression:** اسمه انحدار، لكنه يصنّف: يحوّل المجموع الخطي إلى احتمال بين 0 و1 بدالة sigmoid.
- **لماذا نوحّد المقياس قبل العقوبة؟** لأن العقوبة تنظر إلى حجم المعامل. من دون توحيد تُعاقَب الميزة بسبب وحدة قياسها، لا بسبب قلة فائدتها.
- **ما سرعة التعلم؟** طول الخطوة في Gradient Descent. الصغيرة جدًا بطيئة، والكبيرة تقفز فوق الحل ثم تبتعد عنه.
- **تنبيه:** تحريك α أو الدرجة حتى يصغر خطأ الاختبار، ثم إعلان هذا الخطأ نتيجةً، هو نوع من الغش غير المقصود. لذلك نختار الإعدادات من الماضي وحده.
""")
st.html('<p class="foot">كل الأرقام محسوبة مسبقًا في <code>src/lab.py</code> ومحفوظة في <code>reports/results.json</code>. المنزلقات تختار بينها ولا تعيد التدريب.</p>')
ui.warning()
