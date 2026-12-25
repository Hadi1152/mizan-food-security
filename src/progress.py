"""مخرجات التدريب بأسلوب الطرفية (CMD). كل سطر يبدأ برمز ثابت، فتلوّنه الواجهة حسب نوعه:
[i/n] مرحلة، و· معلومة، و→ بداية نموذج، و✓ نتيجة، و! تنبيه، و★ خلاصة، و~ سطر حيّ يتغيّر ولا يُحفظ في السجل."""
import time

ENGLISH = {"التوقع الساذج (لا تغيّر)": "Naive (no change)", "المتوسط التاريخي للتغيّر": "Mean change",
           "الفترة نفسها من السنة الماضية": "Same period last year", "المتوسط التاريخي": "Historical mean",
           "السنة السابقة": "Previous year"}
lines = []
_live, _last = False, 0.0


def start():
    """يبدأ سجلًا جديدًا. من دونه (في الاختبارات مثلًا) لا يُطبع أي سطر."""
    global _live
    lines.clear()
    _live = True


def say(text=""):
    if _live:
        lines.append(text)
        print(text, flush=True)


def step(i, n, title):
    say()
    say(f"[{i}/{n}] {title}")


def info(text):
    say(f"  · {text}")


def run(name, text):
    say(f"  → {name}: {text}")


def ok(name, text):
    say(f"  ✓ {name}: {text}")


def warn(text):
    say(f"  ! {text}")


def star(text):
    say(f"  ★ {text}")


def act(name, detail, i=0, n=0):
    """السطر الحيّ: ماذا يحدث الآن؟ لا نطبعه أكثر من سبع مرات في الثانية."""
    global _last
    if _live and time.time() - _last > .15:
        _last = time.time()
        print(f"  ~ {name} | {f'fit {i}/{n} · ' if n else ''}{detail}", flush=True)


def table(title, head, rows):
    """جدول نصي مرتب: العمود الأول أسماء، والباقي أرقام محاذاة إلى اليمين."""
    say()
    say(f"──── {title} " + "─" * max(4, 58 - len(title)))
    width = max(len(r[0]) for r in rows) + 2
    say("  " + head[0].ljust(width) + "".join(h.rjust(10) for h in head[1:]))
    for r in rows:
        say("  " + r[0].ljust(width) + "".join(v.rjust(10) for v in r[1:]))


def scores_table(title, table_, d=4):
    """نتائج نماذج مرتبة من الأقل خطأً، مع خطوط الأساس."""
    rows = [[ENGLISH.get(k, k), f"{v['mae']:.{d}f}", f"{v['rmse']:.{d}f}", f"{v['r2']:+.3f}", f"{v['skill']:+.3f}"]
            for k, v in sorted(table_.items(), key=lambda t: t[1]["mae"])]
    table(title, ["model", "MAE", "RMSE", "R2", "skill"], rows)
