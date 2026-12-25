"""المسارات والثوابت المشتركة بين كل ملفات المشروع."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
MODELS = ROOT / "models"
RESULTS = ROOT / "reports" / "results.json"
SOURCES = RAW / "sources.json"          # تاريخ تنزيل كل ملف
SAMPLES = ROOT / "data" / "samples"       # ملفا المثال لصفحة «اختبار بياناتك»
SEED = 42

# الأسماء التي تظهر في أعلى الصفحة الرئيسية وفي صفحة «عن المشروع»: {"الدور": "الاسم"}.
# الملف اختياري، ولا يُرفع إلى GitHub. إذا لم يوجد لا يظهر أي اسم.
TEAM_FILE = ROOT / "team.json"
TEAM = json.loads(TEAM_FILE.read_text(encoding="utf-8-sig")) if TEAM_FILE.exists() else {}

# ---------------------------------------------------------------- الأسعار
WFP_FILE = RAW / "wfp_food_prices_syr.csv.gz"   # مضغوط لتصغير الحجم، وpandas يقرؤه مباشرة
WB_FILE = RAW / "wb_food_prices_syr.csv.gz"     # أسعار البنك الدولي: المرصود والمقدَّر، بالليرة القديمة
COMMODITIES = {
    "flour": {"wfp": "Wheat flour", "unit": "KG", "ar": "طحين القمح", "unit_ar": "كغ"},
    "bread": {"wfp": "Bread (bakery)", "unit": "1.1 KG", "ar": "الخبز المدعوم", "unit_ar": "ربطة (1.1 كغ)"},
    "rice": {"wfp": "Rice", "unit": "KG", "ar": "الأرز", "unit_ar": "كغ"},
    "sugar": {"wfp": "Sugar", "unit": "KG", "ar": "السكر", "unit_ar": "كغ"},
    "oil": {"wfp": "Oil", "unit": "L", "ar": "الزيت", "unit_ar": "لتر"},
}
FUEL = "Fuel (diesel)"
GOVERNORATES = {
    "damascus": ("Damascus", "دمشق"),
    "aleppo": ("Aleppo", "حلب"),
    "rif": ("Rural Damascus", "ريف دمشق"),
    "homs": ("Homs", "حمص"),
    "hama": ("Hama", "حماة"),
    "latakia": ("Lattakia", "اللاذقية"),
    "tartus": ("Tartous", "طرطوس"),
    "idlib": ("Idleb", "إدلب"),
    "hasaka": ("Al-Hasakeh", "الحسكة"),
    "deir": ("Deir-ez-Zor", "دير الزور"),
    "raqqa": ("Ar-Raqqa", "الرقة"),
    "daraa": ("Dar'a", "درعا"),
    "suwayda": ("As-Sweida", "السويداء"),
    "quneitra": ("Quneitra", "القنيطرة"),
}
# في هذه الأشهر قرّب المصدر كل الأسعار إلى ليرة جديدة كاملة (2 ثم 3 بدل 2.35 مثلًا)،
# فصار تغيّر الشهر الواحد قفزة مصطنعة. لا نحسب منها أي تغيّر.
ROUNDED = ("2016-07", "2020-04")
PRICE_TEST_START = "2025-01"            # التدريب على ما قبله، والاختبار عليه وعلى ما بعده
HORIZONS = (1, 3)

# ---------------------------------------------------------------- القمح والمناخ
WHEAT_FILE = RAW / "crop_yields_countries.csv"
STATIONS = {                            # نقاط في مناطق زراعة القمح الرئيسية (خط العرض، خط الطول)
    "hasaka": (36.50, 40.75),
    "aleppo": (36.20, 37.16),
    "raqqa": (35.95, 39.01),
    "deir": (35.33, 40.14),
    "hama": (35.13, 36.75),
}
CLIMATE_START, CLIMATE_END = "19810101", "20260531"
WHEAT_LAST_TRAIN = 2024                 # لا يرى النموذج أي موسم بعده
WHEAT_MIN_TRAIN = 20                    # أقل عدد مواسم قبل أول توقع في النافذة المتوسعة
WHEAT_TEST_START = 2011                 # أول موسم اختبار في صفحة «اختبار بياناتك»
WHEAT_NEED_MT = 4.0                     # الحاجة السنوية التقريبية، بملايين الأطنان

URLS = {
    "wfp": "https://data.humdata.org/dataset/aa40b3a8-2bc4-4826-9d82-82189bc5f392/resource/"
           "0819dc1a-4e91-44ac-956b-f93af8fd3fe5/download/wfp_food_prices_syr.csv",
    "wb_food": "https://data.humdata.org/dataset/cdbab3d0-c155-4420-a154-8b116f5fd6ad/resource/"
               "cc43c698-e7c6-42f6-b337-c79f35932f9e/download/real-time-food-prices-for-syrian-arab-republic.csv",
    "wb_fx": "https://data.humdata.org/dataset/cdbab3d0-c155-4420-a154-8b116f5fd6ad/resource/"
             "4fa1a398-17f6-41f4-be05-40505c8691e0/download/real-time-currency-prices-for-syrian-arab-republic.csv",
    "wheat": "https://raw.githubusercontent.com/datasets/crop-yields/main/data/countries.csv",
    "power": "https://power.larc.nasa.gov/api/temporal/daily/point",
}
