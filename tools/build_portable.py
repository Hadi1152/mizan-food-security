"""يجمع نسخة محمولة لنظام Windows: المشروع مع Python والمكتبات نفسها، دون تثبيت ودون إنترنت.

    python -m tools.build_portable [مجلد الإخراج]

يعمل من أي نظام. المكتبات من requirements-lock.txt، وPython من الحزمة الرسمية على nuget.org.
"""
import re
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PYTHON = "3.12.10"
NUGET = f"https://api.nuget.org/v3-flatcontainer/python/{PYTHON}/python.{PYTHON}.nupkg"
PROJECT = (".streamlit", "app", "data", "models", "reports", "src", "tests", "README.md", "requirements.txt", "requirements-lock.txt",
           "team.json")
SKIP = {"__pycache__", ".pytest_cache", ".env", "secrets.toml", "training_history.json"}
# ملفات لا يحتاجها التشغيل: اختبارات المكتبات، وملفات المطوّرين، وإضافات Jupyter
LIBRARY_SKIP = re.compile(r"(^|/)(tests?|\.agents)/|^pyarrow/(include|src)/|\.(lib|pdb|pyx|pxd|pxi|h|hpp|js\.map)$|^[^/]+\.data/(data|headers|scripts)/")
PYTHON_SKIP = re.compile(r"^(include|libs)/|^Lib/(test|idlelib|ensurepip|turtledemo|lib2to3)/")


def fetch(cache):
    """ينزّل Python والمكتبات مرة واحدة، ثم يستعمل المحفوظ."""
    cache.mkdir(parents=True, exist_ok=True)
    package = cache / f"python-{PYTHON}.nupkg"
    if not package.exists():
        urllib.request.urlretrieve(NUGET, package)
    wheels = cache / "wheels"
    subprocess.run([sys.executable, "-m", "pip", "download", "-q", "--no-deps", "-r", str(ROOT / "requirements-lock.txt"), "-d", str(wheels),
                    "--platform", "win_amd64", "--python-version", "3.12", "--implementation", "cp", "--only-binary=:all:"], check=True)
    return package, sorted(wheels.glob("*.whl"))


def files(package, wheels):
    """كل ملف في النسخة: (مساره، محتواه)."""
    with zipfile.ZipFile(package) as z:
        for name in z.namelist():
            inner = name.removeprefix("tools/")
            if name.startswith("tools/") and not name.endswith("/") and not PYTHON_SKIP.search(inner):
                yield f"python/{inner}", z.read(name)
    for wheel in wheels:
        with zipfile.ZipFile(wheel) as z:
            for name in z.namelist():
                if not name.endswith("/") and not LIBRARY_SKIP.search(name):
                    yield "python/Lib/site-packages/" + re.sub(r"^[^/]+\.data/(purelib|platlib)/", "", name), z.read(name)
    for item in PROJECT:
        path = ROOT / item
        if not path.exists():       # team.json اختياري
            continue
        for f in sorted(path.rglob("*")) if path.is_dir() else [path]:
            if f.is_file() and not SKIP & set(f.relative_to(ROOT).parts):
                yield f.relative_to(ROOT).as_posix(), f.read_bytes()
    for f in sorted((ROOT / "tools" / "portable").iterdir()):       # ملفات التشغيل بنهايات أسطر Windows
        yield f.name, f.read_text(encoding="utf-8").replace("\n", "\r\n").encode("utf-8-sig" if f.suffix == ".txt" else "ascii")


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    package, wheels = fetch(out / "cache")
    target = out / "mizan-windows.zip"
    seen = set()
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for name, content in files(package, wheels):
            if name.lower() in seen:
                continue
            seen.add(name.lower())
            z.writestr(f"mizan/{name}", content)
    print(f"{target}: {len(seen)} files, {target.stat().st_size / 1e6:.0f} MB, longest path {max(map(len, seen))}")
    return target


if __name__ == "__main__":
    build(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parent / "mizan-portable")
