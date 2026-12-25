"""شاشة التدريب: الألوان والخطوط وتصنيف الأسطر مأخوذة من «غرفة التدريب» في مشروع Android Guard."""
import html
import re

TOKEN = re.compile(r"(\[\d+/\d+\])|([A-Za-z_][A-Za-z0-9_]*=)|((?<![A-Za-z_\d])[+-]?\d[\d,]*(?:\.\d+)?(?:e[+-]?\d+)?(?:%|s\b)?)|(±|→|✓|★|·|!)")
GLYPH = {"✓": "g-ok", "→": "g-run", "★": "g-star", "!": "g-warn"}
STEP = re.compile(r"\s*\[(\d+)/(\d+)\]")
ACTIVITY = re.compile(r"^\s*~\s*(.+?)\s*\|\s*(.*)$")
START = re.compile(r"^\s*→\s*(.+?):\s*(.*)$")

STEPS = ["الأسعار", "القمح والواقع", "مختبر الانحدار", "الأفخاخ السبعة", "تشخيص النماذج", "حفظ النتائج"]
STEP_TEXT = {
    1: "نوحّد العملة ونحسب تغيّرات الأسعار، ثم نختار قوة العقوبة بخمس نوافذ زمنية من الماضي وحده.",
    2: "نتدرب حتى سنة معينة ونتوقع السنة التي بعدها، ثم نثبّت النموذج ونقارنه بحصاد 2025 و2026.",
    3: "نجرّب قيمًا كثيرة لقوة العقوبة ودرجة المنحنى، ونبني الانحدار من الصفر.",
    4: "نفحص سبعة أخطاء شائعة قد تجعل النموذج يبدو أفضل مما هو.",
    5: "نسأل: أين ينجح النموذج؟ وهل تعلّم علاقة حقيقية أم صدفة؟",
    6: "نجهّز أرقام الصفحات، ثم نكتب ملف النتائج دفعة واحدة.",
}
NAME_TEXT = {
    "Multiple Linear": "انحدار خطي بكل الميزات دون عقوبة. نضعه للمقارنة، لأنه يتأثر بالميزات المترابطة.",
    "Simple Linear": "خط مستقيم واحد من المطر إلى الإنتاجية.",
    "Polynomial": "منحنى بدل الخط المستقيم. كلما زادت الدرجة زاد خطر حفظ البيانات.",
    "Ridge": "انحدار يعاقب المعاملات الكبيرة فيصغّرها كلها. نجرّب عدة قيم لقوة العقوبة alpha.",
    "Lasso": "انحدار قد يجعل بعض المعاملات صفرًا، فيحذف الميزات الأقل فائدة.",
    "ElasticNet": "يجمع عقوبتي Ridge وLasso معًا.",
    "Ridge path": "نغيّر قوة عقوبة Ridge ونراقب المعاملات والخطأ على مواسم لم يرها النموذج.",
    "Lasso path": "نغيّر قوة عقوبة Lasso ونراقب متى تصبح المعاملات صفرًا.",
    "ElasticNet path": "نغيّر قوة عقوبة ElasticNet ونراقب المعاملات والخطأ.",
    "Gradient Descent": "نصل إلى المعاملات بخطوات صغيرة عكس اتجاه ميل الخطأ، ونقارنها بـ scikit-learn.",
    "Logistic Regression": "نتوقع احتمال قفزة في السعر بدل السعر نفسه.",
    "Shuffle test": "نخلط الهدف عشوائيًا ونعيد التدريب. إذا انهارت المهارة فالنموذج الأصلي تعلّم علاقة حقيقية.",
    "Gradient Boosting": "نموذج أقوى وأعقد، نستعمله سقفًا للمقارنة فقط.",
    "World Bank estimates": "أسعار قدّرها البنك الدولي بتعلم الآلة. نعزلها عن الأسعار المرصودة.",
    "Random split": "نقسم البيانات عشوائيًا عن قصد مرة واحدة، لنبيّن كم يخدعنا هذا التقسيم.",
}


def tokens(text):
    parts, last = [], 0
    for m in TOKEN.finditer(text):
        tag, key, num, glyph = m.groups()
        cls = "t-tag" if tag else "t-key" if key else "t-num" if num else f"t-glyph {GLYPH.get(glyph, '')}"
        parts += [html.escape(text[last:m.start()]), f'<span class="{cls}">{html.escape(m[0])}</span>']
        last = m.end()
    return "".join([*parts, html.escape(text[last:])])


def classify(lines):
    """[(المصدر، النص)] ← [(النوع، النص)]. الأسطر الحيّة (~) لا تظهر هنا."""
    out, row = [], 0
    for source, text in lines:
        if source == "out" and ACTIVITY.match(text):
            continue
        t = text.lstrip()
        if source == "err":
            error = re.match(r"(Traceback \(most recent call last\)|[A-Za-z_.]*(Error|Exception)\b)", text)
            kind = "error" if error else "warn"
        elif STEP.match(t):
            kind, row = "step", 0
        elif re.fullmatch(r"═{8,}", t):
            kind, row = "rule", 0
        elif t.startswith("────"):
            kind, row = "section", 1
        elif not t:
            kind, row = "blank", 0
        elif row:
            row += 1
            kind = "thead" if row == 2 else "trow best" if row == 3 else "trow"
        else:
            kind = {"★": "star", "✓": "ok", "→": "run", "!": "warn", "·": "info"}.get(t[0], "title" if t.startswith("MIZAN") else "plain")
        out.append((kind, text))
    return out


def current_step(lines):
    found = [int(m[1]) for _, t in lines if (m := STEP.match(t))]
    return found[-1] if found else 0


def activity(lines):
    """آخر سطر حيّ، أو اسم النموذج من آخر سطر بداية. يعيد (الاسم، التفصيل)."""
    for source, text in reversed(lines):
        m = source == "out" and (ACTIVITY.match(text) or START.match(text))
        if source == "out":
            return (m[1], m[2]) if m else ("working", "")
    return "starting", ""


def activity_html(lines):
    name, detail = activity(lines)
    fit = re.search(r"fit (\d+)/(\d+)", detail)
    bar = f'<div class="act-bar"><span style="width:{int(fit[1]) / int(fit[2]) * 100:.1f}%"></span></div>' if fit else ""
    text = NAME_TEXT.get(name) or STEP_TEXT.get(current_step(lines), "يبدأ Python ويحمّل المكتبات.")
    return (f'<div class="act"><div class="act-line"><span class="act-spin"></span><span class="act-name">{html.escape(name)}</span>'
            f'<span class="act-detail">{tokens(detail)}</span></div>{bar}<div class="act-ar" dir="rtl">{text}</div></div>')


def render(lines, state, command, exit_line="", new_from=None, prompt="mizan>"):
    """HTML الشاشة. الأسطر الجديدة ابتداءً من new_from تظهر بالتتابع كأنها تُكتب."""
    shown = classify(lines)
    first = len(shown) if new_from is None else len(classify(lines[:new_from]))
    rows = [f'<div class="tl k-prompt"><span class="t-prompt">{html.escape(prompt)}</span> <span class="t-cmd">{command}</span></div>']
    for i, (kind, text) in enumerate(shown):
        cls = " ".join(f"k-{k}" for k in kind.split())
        body = html.escape(text) if kind in ("rule", "error", "blank") else tokens(text)
        new = f' new" style="animation-delay:{min(i - first, 30) * .045:.3f}s' if i >= first else ""
        rows.append(f'<div class="tl {cls}{new}">{body or "&nbsp;"}</div>')
    if state == "running":
        rows.append(activity_html(lines))
    else:
        rows.append(f'<div class="tl k-exit {"ok" if state in ("done", "idle") else "bad"}">{html.escape(exit_line)}</div>')
        rows.append(f'<div class="tl k-prompt"><span class="t-prompt">{html.escape(prompt)}</span> <span class="cursor"></span></div>')
    badge = {"running": "RUNNING", "done": "DONE", "failed": "FAILED", "cancelled": "STOPPED"}.get(state, "LAST RUN")
    return (f'<div class="term state-{state}" dir="ltr"><div class="term-bar"><span class="dots"><i></i><i></i><i></i></span>'
            f'<span class="ttl2">Mizan · training console</span><span class="badge">{badge}</span></div>'
            f'<div class="term-body"><div>{"".join(rows)}</div></div></div>')


def pills(step, state):
    out = []
    for i, name in enumerate(STEPS, 1):
        done = state in ("done", "idle") or i < step
        cls = "done" if done else "active" if i == step and state == "running" else ""
        out.append(f'<div class="stage {cls}"><b>{"✓" if done else i}</b><span>{name}</span></div>')
    return f'<div class="stages">{"".join(out)}</div>'


CSS = """<style>
.term{--bg:#0B1220;--bar:#121B2D;--border:#1F2B40;--fg:#CBD5E1;--bright:#F8FAFC;--dim:#8494AB;--key:#94A3B8;--accent:#34D399;--num:#E2E8F0;
--ok:#4ADE80;--run:#7DD3FC;--warn:#FBBF24;--err:#F87171;--star:#6EE7B7;--best:rgba(52,211,153,.12);
border-radius:14px;border:1px solid var(--border);background:var(--bg);overflow:hidden;box-shadow:0 18px 40px -18px rgba(0,0,0,.55);text-align:left}
.term-bar{display:flex;align-items:center;gap:12px;padding:10px 14px;background:var(--bar);border-bottom:1px solid var(--border);font:12px 'JetBrains Mono',Consolas,monospace;color:var(--dim)}
.term .dots{display:inline-flex;gap:7px}.term .dots i{width:11px;height:11px;border-radius:50%;background:#FF5F57}.term .dots i:nth-child(2){background:#FEBC2E}.term .dots i:nth-child(3){background:#28C840}
.term .ttl2{flex:1}.term .badge{padding:2px 9px;border-radius:999px;border:1px solid var(--border);font-size:11px;font-weight:700;letter-spacing:.08em}
.state-running .badge{color:var(--accent);border-color:var(--accent)}.state-done .badge{color:var(--ok);border-color:var(--ok)}
.state-failed .badge,.state-cancelled .badge{color:var(--err);border-color:var(--err)}
.term-body{height:clamp(300px,calc(100vh - 580px),620px);overflow:auto;display:flex;flex-direction:column-reverse;padding:14px 18px 18px;font:13px/1.7 'JetBrains Mono',Consolas,monospace;color:var(--fg);scrollbar-color:var(--border) transparent}
.term .tl{white-space:pre-wrap;overflow-wrap:anywhere;min-height:1.7em}
.term .tl.new{animation:tl-drop .25s ease-out both,tl-type .45s steps(28,end) both}
@keyframes tl-drop{from{opacity:0;transform:translateY(-6px)}to{opacity:1;transform:none}}
@keyframes tl-type{from{clip-path:inset(0 100% 0 0)}to{clip-path:inset(0 0 0 0)}}
.t-prompt{color:var(--accent)}.t-cmd{color:var(--bright);font-weight:600}
.k-rule{color:var(--accent);opacity:.55;white-space:pre!important;overflow:hidden}.k-title,.k-title .t-num{color:var(--accent);font-weight:700;letter-spacing:.04em}.k-plain{color:var(--dim)}
.term .t-key{color:var(--key)}.term .t-num{color:var(--num)}.term .t-tag{font-weight:700}.term .t-glyph{color:var(--dim)}
.term .g-ok{color:var(--ok);font-weight:700}.term .g-run{color:var(--run)}.term .g-star{color:var(--star)}.term .g-warn{color:var(--warn);font-weight:700}
.k-step{margin-top:10px;color:var(--bright);font-weight:700}.term .k-step .t-tag{color:var(--bg);background:var(--accent);border-radius:4px;padding:0 5px}
.k-run,.term .k-run .t-num{color:var(--run)}.k-warn,.term .k-warn .t-num,.term .k-warn .t-key{color:var(--warn)}.k-error{color:var(--err)}
.k-star,.term .k-star .t-num{color:var(--star);font-weight:700}
.k-section,.term .k-section .t-num{color:var(--accent);font-weight:700;white-space:pre!important}.k-section{margin-top:12px;overflow:hidden}
.k-thead,.k-trow{white-space:pre!important;overflow-wrap:normal!important}.k-thead{color:var(--dim)}
.k-best{background:var(--best);color:var(--bright);font-weight:700;border-radius:4px}
.k-exit{margin-top:12px;font-weight:600}.k-exit.ok,.term .k-exit.ok .t-num{color:var(--ok)}.k-exit.bad{color:var(--err)}
.term .cursor{display:inline-block;width:.6em;height:1.15em;vertical-align:-.2em;background:var(--accent);animation:blink .85s step-end infinite}@keyframes blink{50%{opacity:0}}
.term .act{margin-top:10px;padding:10px 12px;border-radius:8px;border:1px dashed #2F4A5C;background:rgba(52,211,153,.06)}
.act-line{display:flex;flex-wrap:wrap;align-items:baseline;gap:2px 10px}.act-name{color:var(--bright);font-weight:700}
.act-spin{color:var(--accent);font-weight:700;width:1ch}.act-spin::before{content:'⠋';animation:braille .8s steps(1) infinite}
@keyframes braille{0%{content:'⠋'}10%{content:'⠙'}20%{content:'⠹'}30%{content:'⠸'}40%{content:'⠼'}50%{content:'⠴'}60%{content:'⠦'}70%{content:'⠧'}80%{content:'⠇'}90%{content:'⠏'}}
.act-bar{height:3px;margin:8px 0 2px;border-radius:999px;background:var(--border);overflow:hidden}.act-bar span{display:block;height:100%;background:var(--accent)}
.act-ar{margin-top:6px;font:14px/1.8 'Readex Pro','Segoe UI',sans-serif;color:#A9B7C9;text-align:right}
.stages{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:8px}
.stage{display:flex;flex-direction:column;align-items:center;gap:6px;padding:11px 6px;border-radius:10px;border:1px solid #D3DDD0;background:#fff;font:14px/1.5 'Readex Pro',sans-serif;text-align:center;color:#5B6B62}
.stage b{display:grid;place-items:center;width:28px;height:28px;border-radius:50%;border:1px solid #AEBBAF;font:700 13px 'JetBrains Mono',monospace}
.stage.done{color:#1B2A22}.stage.done b{color:#15803D;border-color:#15803D}
.stage.active{color:#14532D;border-color:#15803D;background:#E6F5EA;font-weight:600}.stage.active b{background:#15803D;border-color:#15803D;color:#fff;animation:ping 1.4s ease-out infinite}
@keyframes ping{0%{box-shadow:0 0 0 0 rgba(21,128,61,.6)}100%{box-shadow:0 0 0 9px transparent}}
.clock{display:flex;flex-wrap:wrap;gap:4px 10px;align-items:center;font:15.5px/1.8 'Readex Pro',sans-serif;color:#33433A}.clock b{font-family:'JetBrains Mono',monospace;direction:ltr;unicode-bidi:isolate}
.clock .live{width:9px;height:9px;border-radius:50%;background:#15803D;animation:pulse 1.2s ease-in-out infinite}@keyframes pulse{50%{opacity:.35;transform:scale(.7)}}
.st-key-card_run .ttl,.room .t{font-family:'Alexandria','Readex Pro',sans-serif!important}.st-key-card_run .sub,.st-key-card_run button p,.room p:not(.t){font-family:'Readex Pro',sans-serif!important}
@media(max-width:900px){.stages{grid-template-columns:repeat(3,minmax(0,1fr))}.term-body{padding:12px;font-size:12px}}
@media(prefers-reduced-motion:reduce){.term .tl.new,.stage.active b,.clock .live,.term .cursor{animation:none}}
</style>"""
