"""تشغيل التدريب في الخلفية، بأسلوب مشروع Android Guard نفسه:
عملية مستقلة تُقرأ مخرجاتها سطرًا بسطر، وتدريب واحد في كل وقت، ويستمر ولو انتقلت إلى صفحة أخرى."""
import json
import os
import subprocess
import sys
import threading
import time

from src import config as c

HISTORY = c.ROOT / "reports" / "training_history.json"
COMMAND = "python -u -m src.train"
MAX_LINES, MAX_LENGTH = 3000, 300


def history():
    try:
        return json.loads(HISTORY.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


class Trainer:
    """حالة التدريب. نسخة واحدة لكل البرنامج (عبر st.cache_resource)."""

    def __init__(self):
        self.lock = threading.Lock()
        self.process = None
        self.run_id, self.running, self.cancelled = 0, False, False
        self.started = self.seconds = self.code = self.before = None
        self.lines = []             # (المصدر، النص)
        self.estimate, self.measured = 60, False

    def start(self, before, first_estimate=60):
        with self.lock:
            if self.running:
                return False
            self.run_id += 1
            self.running, self.cancelled = True, False
            self.seconds = self.code = None
            self.lines, self.before, self.started = [], before, time.time()
            past = history()[-5:]
            self.estimate = sum(past) / len(past) if past else first_estimate
            self.measured = bool(past)
        env = os.environ | {"PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8", "PYTHONUNBUFFERED": "1"}
        try:
            self.process = subprocess.Popen(
                [sys.executable, "-u", "-m", "src.train"], cwd=c.ROOT, env=env, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", bufsize=1,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))        # بلا نافذة سوداء على Windows
        except OSError as e:
            self.lines.append(("err", f"OSError: {e}"))
            self._finish(-1)
            return True
        readers = [threading.Thread(target=self._read, args=(p, k), daemon=True)
                   for p, k in ((self.process.stdout, "out"), (self.process.stderr, "err"))]
        for r in readers:
            r.start()
        threading.Thread(target=self._wait, args=(self.process, readers), daemon=True).start()
        return True

    def stop(self):
        """إيقاف آمن: ملف النتائج لا يُستبدل إلا في آخر سطر من التدريب."""
        if self.running and self.process:
            self.cancelled = True
            self.process.terminate()

    def _read(self, pipe, kind):
        for raw in iter(pipe.readline, ""):
            text = raw.rstrip("\r\n")[:MAX_LENGTH]
            if kind == "err" and not text.strip():
                continue
            with self.lock:
                self.lines.append((kind, text))
                del self.lines[:-MAX_LINES]
        pipe.close()

    def _wait(self, process, readers):
        code = process.wait()
        for r in readers:
            r.join(timeout=5)
        self._finish(code)

    def _finish(self, code):
        seconds = time.time() - self.started
        if code == 0 and not self.cancelled:
            try:
                HISTORY.write_text(json.dumps([*history(), round(seconds, 1)][-20:]), encoding="utf-8")
            except OSError:
                pass
        with self.lock:
            self.code, self.seconds, self.process, self.running = code, seconds, None, False

    def snapshot(self):
        with self.lock:
            state = ("running" if self.running else "idle" if not self.run_id else "cancelled" if self.cancelled
                     else "done" if self.code == 0 else "failed")
            return {"run_id": self.run_id, "state": state, "lines": list(self.lines), "code": self.code,
                    "elapsed": time.time() - self.started if self.running else self.seconds or 0,
                    "estimate": self.estimate, "measured": self.measured}
