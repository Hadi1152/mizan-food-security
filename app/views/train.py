import json

import streamlit as st

from app import console, ui
from app.trainer import COMMAND, Trainer
from app.ui import n
from src import config as c


@st.cache_resource
def trainer():
    """نسخة واحدة لكل البرنامج: يستمر التدريب لو انتقلت إلى صفحة أخرى أو فتحت نافذة ثانية."""
    return Trainer()


def clock(seconds):
    s = max(0, round(seconds))
    return f"{s // 60}m {s % 60:02d}s" if s >= 60 else f"{s}s"


def headline(r):
    """أهم الأرقام المنشورة، لنتأكد أن التدريب يعطي النتيجة نفسها."""
    p, w = r["prices"], r["wheat"]
    out = {f"MAE لنموذج {w['chosen']['yield']} (إنتاجية القمح)": f"{w['models'][w['chosen']['yield']]['mae']:.4f}"}
    for h, name in (("1", "شهر"), ("3", "3 أشهر")):
        out[f"مهارة {p['chosen'][h]} (السعر بعد {name})"] = ui.signed(p["models"][h][p["chosen"][h]]["skill"], 4)
    for s in ("2025", "2026"):
        out[f"توقع إنتاج {s} (مليون طن)"] = f"{w['reality'][s]['yield_area'][w['chosen']['yield']]['value']:.4f}"
    out["AUC للإنذار"] = f"{r['lab']['warning']['auc']:.4f}"
    return out


R, S, job = ui.results(), st.session_state, trainer()
T, now = R["training"], job.snapshot()
running = now["state"] == "running"

st.html(console.CSS)
st.html("""<div class="band green room"><p class="t" role="heading" aria-level="1">غرفة التدريب</p>
<p>شاهد كل النماذج تتدرب أمامك، سطرًا سطرًا، على جهازك ودون إنترنت.</p></div>""")

with st.container(border=True, key="card_run"):
    a, b, d = st.columns([2.6, 1.1, .6], vertical_alignment="center")
    with a:
        ui.title("إعادة تدريب كل النماذج", f"كل سطر في الشاشة مخرج حقيقي من الأمر {n(COMMAND)}، يصل لحظة طباعته.")
    if b.button("إعادة تدريب النماذج", icon=":material/play_arrow:", type="primary", width="stretch", key="go", disabled=running):
        job.start(R, T["seconds"])
        S.seen = 0
        st.rerun()
    if d.button("إيقاف", icon=":material/stop:", width="stretch", key="halt", disabled=not running):
        job.stop()
        st.rerun()


@st.fragment(run_every=.5 if running else None)
def live():
    s = job.snapshot()
    state, lines = s["state"], s["lines"]
    if state == "running":
        S.watching = s["run_id"]
    elif S.get("watching"):             # انتهى الآن: نعيد رسم الصفحة كلها بالنتائج الجديدة
        S.watching = None
        st.rerun()
    step, total = console.current_step(lines), len(console.STEPS)
    if state == "running":
        left = s["estimate"] - s["elapsed"]
        rest = f"متبقٍ تقريبًا <b>{clock(left)}</b>" if left > 0 else "على وشك الانتهاء"
        note = "" if s["measured"] else " (تقدير أولي، ويصبح أدق بعد أول تدريب على جهازك)"
        st.html(f'<div class="clock"><span class="live"></span><span>مضى <b>{clock(s["elapsed"])}</b></span><span>{rest}{note}</span></div>')
        st.progress(min(.97, max((step - 1) / total, s["elapsed"] / s["estimate"])))
    elif state == "done":
        st.success(f"اكتمل التدريب في {clock(s['elapsed'])}. النتائج الجديدة ظاهرة الآن في كل الصفحات.", icon=":material/task_alt:")
    elif state == "failed":
        st.error("توقف التدريب بسبب خطأ. النتائج السابقة لم تتغيّر، والأسطر الحمراء تبيّن السبب.", icon=":material/error:")
    elif state == "cancelled":
        st.warning("أوقفت التدريب قبل أن يكتمل. النتائج السابقة لم تتغيّر.", icon=":material/stop_circle:")
    else:
        st.html(f'<div class="clock"><span>آخر تدريب محفوظ: {n(T["finished"].replace("T", " "))}، واستغرق <b>{clock(T["seconds"])}</b></span></div>')
    st.html(console.pills(step, state))
    if state == "idle":                 # لم نشغّل شيئًا بعد: نعرض سجل آخر تدريب
        lines = [("out", t) for t in T["log"]]
    end = {"idle": f"Process finished with exit code 0 · {clock(T['seconds'])}", "cancelled": f"^C  stopped by user after {clock(s['elapsed'])}"}
    seen = min(S.get("seen", len(lines)), len(lines))
    st.html(console.render(lines, state, COMMAND, end.get(state, f"Process finished with exit code {s['code']} · {clock(s['elapsed'])}"),
                           seen if state == "running" else None))
    S.seen = len(lines)


live()

if now["state"] == "done" and job.before:
    before, after = headline(job.before), headline(R)
    same = json.dumps({k: v for k, v in job.before.items() if k != "training"}) == json.dumps({k: v for k, v in R.items() if k != "training"})
    with st.container(border=True, key="card_same"):
        ui.title("هل تغيّرت النتائج بعد إعادة التدريب؟")
        ui.table(["الرقم", "قبل", "بعد"], [[k, n(v), n(after.get(k, "لم يُحسب بعد"))] for k, v in before.items()])
        if same:
            st.html('<div class="verdict good"><b>النتائج مطابقة تمامًا.</b> البيانات والكود لم يتغيّرا، والعشوائية مثبّتة برقم واحد (seed)، فأي شخص يعيد التدريب بالنسخ نفسها يحصل على الأرقام نفسها.</div>')
        elif before == after:
            st.html('<div class="verdict good"><b>الأرقام المهمة لم تتغيّر.</b> توجد فروق صغيرة في أرقام أخرى، وسببها عادةً اختلاف نسخ المكتبات أو نوع المعالج.</div>')
        else:
            st.html('<div class="verdict"><b>تغيّرت بعض الأرقام.</b> يحدث هذا إذا تغيّرت البيانات أو الكود أو نسخة scikit-learn. راجع الجدول قبل أن تستعمل الأرقام الجديدة في العرض.</div>')

with st.expander("شرح أوسع: كيف نقرأ شاشة التدريب؟"):
    stages = "\n".join(f"- **{i}. {name}:** {console.STEP_TEXT[i]}" for i, name in enumerate(console.STEPS, 1))
    st.markdown(f"""
**المراحل الست**

{stages}

**رموز الشاشة**

- **→** بدأ تدريب نموذج، و**✓** انتهى ومعه نتيجته، و**!** تنبيه يجب الانتباه إليه، و**★** الخلاصة.
- **السطر المتحرك في الأسفل:** النموذج الذي يعمل الآن، ورقم التجربة، وشرحها بالعربية.
- **MAE** متوسط الخطأ، و**skill** المهارة مقارنةً بتوقع بسيط. السالبة تعني أن النموذج أسوأ منه.

**أسئلة شائعة**

- **هل يحتاج إلى إنترنت؟** لا. يقرأ الملفات المحفوظة في `data/raw`، وتاريخ تنزيلها {R['downloaded']}.
- **هل يتوقف إذا انتقلت إلى صفحة أخرى؟** لا، يستمر في الخلفية. ارجع إلى هذه الصفحة لتتابعه.
- **هل يمكن أن تضيع النتائج؟** لا. لا يُستبدل ملف النتائج إلا بعد انتهاء كل المراحل، حتى لو ضغطت «إيقاف».
- **ما معنى seed؟** رقم يبدأ منه توليد الأعداد العشوائية. تثبيته ({c.SEED}) يجعل النتيجة قابلة للتكرار.
""")
