from html import escape

import streamlit as st

from app import ui
from app.ui import n
from src import config as c

R = ui.results()
Q = R["sources"]
W = R["wheat"]

st.html(f"""<div class="band green"><p class="t" role="heading" aria-level="1">عن المشروع</p>
<p>ميزان مشروع جامعي في تعلم الآلة، محوره الانحدار (Regression). يتنبأ بأسعار الغذاء في سورية ويقدّر إنتاجية القمح.</p></div>
<div class="steps"><div><b>السؤال الأول: السوق</b>كم سيبلغ سعر السلعة بعد شهر أو ثلاثة أشهر؟</div>
<div><b>السؤال الثاني: الإنتاج</b>كم سينتج الهكتار من القمح هذا الموسم؟</div>
<div><b>لمن؟</b>الأسر، والمنظمات الإغاثية، والمزارعون، والباحثون، لأغراض تعليمية.</div></div>""")

if any(c.TEAM.values()):
    with st.container(border=True, key="card_team"):
        ui.title("فريق المشروع")
        st.html('<div class="cards">' + "".join(f"<div><b>{escape(name)}</b>{role}</div>" for role, name in c.TEAM.items() if name) + "</div>")

with st.container(border=True, key="card_find"):
    ui.title("ماذا وجدنا؟")
    m, p, z = W["models"][W["chosen"]["yield"]], R["prices"], R["compare"]["wheat"]
    r25 = W["reality"]["2025"]["yield_area"][W["chosen"]["yield"]]["value"]
    a25 = W["reality"]["2025"]["announced"]
    r26, a26 = W["reality"]["2026"]["yield_area"][W["chosen"]["yield"]]["value"], W["reality"]["2026"]["announced"]
    st.markdown(f"""
- **القمح:** أفضل نموذج ({W['chosen']['yield']}) أدق من المتوسط التاريخي بنسبة {m['skill'] * 100:.0f}% على {W['tested']} موسمًا. لكن التحسّن جاء من المواسم القديمة، ومنذ 2011 صار أسوأ من المتوسط.
- **الأسعار:** لم يتغلب أي نموذج على التوقع الساذج «السعر لن يتغيّر»، لا بعد شهر ولا بعد ثلاثة أشهر.
- **اختبار الواقع:** توقع النموذج {r25:.2f} مليون طن لموسم 2025، والمعلن بين {a25['low']:.2f} و{a25['high']:.2f}، فلم يتوقع الانهيار. وفي 2026 توقع {r26:.2f} والمعلن بين {a26['low']:.2f} و{a26['high']:.2f}، لكن المتوسط التاريخي أعطى نتيجة مشابهة.
- **الدرس الأهم:** نموذج يبدو جيدًا (R² = {W['year_only']['r2_train']:.3f}) قد يفشل تمامًا على سنوات لم يرها (R² = {ui.signed(W['year_only']['r2_test'], 2)}). طريقة الاختبار أهم من تعقيد النموذج.
""")

with st.container(border=True, key="card_src"):
    ui.title("مصادر البيانات", f"كل الملفات محفوظة في المشروع. تاريخ التنزيل {n(R['downloaded'])}")
    span = lambda q: f"{q['first']} – {q['last']}"
    link = lambda url, name: f'<a href="{url}">{name}</a>'
    st.html(f"""<div class="cards">
<div><b>أسعار الغذاء المرصودة</b>{link('https://data.humdata.org/dataset/wfp-food-prices-for-syrian-arab-republic', 'برنامج الأغذية العالمي (WFP) عبر HDX')}<br>{n(f"{Q['wfp']['rows']:,}")} سعر للسلع الخمس والمازوت من {Q['wfp']['markets']} سوقًا<br>الفترة {n(span(Q['wfp']))}<br>الرخصة: CC BY-IGO</div>
<div><b>أسعار الغذاء المقدَّرة</b>{link('https://data.humdata.org/dataset/syrian-arab-republic-real-time-prices', 'World Bank Real Time Prices عبر HDX')}<br>{Q['worldbank']['markets']} سوقًا، للمقارنة وفحص المصداقية فقط<br>الفترة {n(span(Q['worldbank']))}<br>الرخصة: CC BY</div>
<div><b>القمح</b>{link('https://www.fao.org/faostat/en/#data/QCL', 'منظمة FAO، قاعدة FAOSTAT')} عبر {link('https://github.com/datasets/crop-yields', 'datasets/crop-yields')}<br>{Q['wheat']['rows']} سنة من الإنتاج والمساحة والإنتاجية<br>الفترة {n(span(Q['wheat']))}<br>الرخصة: CC BY 4.0</div>
<div><b>المناخ</b>{link('https://power.larc.nasa.gov/', 'NASA POWER')}، مشروع في مركز NASA Langley<br>{n(f"{Q['power']['rows']:,}")} قراءة يومية في {Q['power']['points']} نقاط<br>الفترة {n(span(Q['power']))}<br>بيانات مفتوحة، ويُطلب ذكر المصدر</div></div>""")
    a = W["reality"]
    one = lambda s, k: link(a[s]["announced"][k]["url"], a[s]["announced"][k]["source"])
    ui.read(f"<b>الأرقام المعلنة للحصاد:</b> موسم 2025 من {one('2025', 'fao')} و{one('2025', 'ministry')}، وموسم 2026 من {one('2026', 'fao')} و{one('2026', 'ministry')}.")
    ui.read(f"<b>الخريطة والخطوط:</b> حدود المحافظات من {link('https://www.naturalearthdata.com/', 'Natural Earth')}، مبسّطة لأغراض العرض فقط ولا تعبّر عن موقف من أي حدود. والخطوط IBM Plex Sans Arabic وReadex Pro وAlexandria وJetBrains Mono برخصة مفتوحة.")

a, b = st.columns(2)
with a.container(border=True, key="card_limits", height="stretch"):
    ui.title("حدود المشروع")
    st.markdown(f"""
- **بيانات قليلة:** {W['seasons']} موسمًا فقط تجمع القمح والمناخ.
- **رقم قمح واحد للبلد كله:** لا نعرف إنتاجية كل محافظة.
- **أمطار من نموذج جوي:** بيانات NASA تقدير في {Q['power']['points']} نقاط، وليست محطات أرضية.
- **أشياء لا نراها:** الريّ والأسمدة والوقود والقرارات الحكومية وظروف الحرب.
- **أسعار مقرّبة:** أشهر 2016–2020 لا تصلح للتدريب.
- **الخبز المدعوم:** سعره يتغير بقرار، ولا يستطيع النموذج توقعه.
- **ارتباط لا سببية:** لا نقول إن عاملًا يسبب آخر.
""")
with b.container(border=True, key="card_rules", height="stretch"):
    ui.title("القواعد التي التزمنا بها")
    st.markdown("""
- كل رقم في الواجهة يأتي من ملف النتائج، ولا يُكتب يدويًا.
- النتائج الضعيفة تظهر كما هي، مع شرح السبب.
- كل خطوة تتعلم من البيانات تجري على بيانات التدريب وحدها.
- التقسيم زمني دائمًا، والعشوائي ظهر مرة واحدة لنبيّن خطأه.
- كل توقع معه مدى، وكل رقم معلن معه مصدره.
- المشروع علمي وإنساني، ولا يتبنى أي موقف سياسي.
""")

GLOSSARY = {
    "Regression (الانحدار)": "توقع رقم من أرقام أخرى، مثل توقع الإنتاجية من المطر.",
    "Feature (الميزة)": "معلومة يستعملها النموذج في التوقع، مثل مطر الخريف.",
    "Target (الهدف)": "الرقم الذي نريد توقعه.",
    "Coefficient (المعامل)": "كم يتغير التوقع عندما تزيد الميزة وحدة واحدة.",
    "Training / Test (التدريب والاختبار)": "نتعلم من الجزء الأول، ونقيس الخطأ على الجزء الثاني الذي لم يره النموذج.",
    "MAE": "متوسط حجم الخطأ، بوحدة الهدف نفسها.",
    "RMSE": "مثل MAE، لكنه يعاقب الأخطاء الكبيرة أكثر.",
    "R²": "نسبة التباين التي يفسرها النموذج. 1 كامل، و0 مثل المتوسط، والسالب أسوأ من المتوسط.",
    "Skill score (درجة المهارة)": "كم قلّ الخطأ مقارنة بتوقع بسيط. أقل من الصفر يعني أن النموذج بلا فائدة.",
    "Naive forecast (التوقع الساذج)": "سعر الغد يساوي سعر اليوم.",
    "Overfitting": "يحفظ النموذج بيانات التدريب بضجيجها، فيفشل على بيانات جديدة.",
    "Data leakage (تسرّب البيانات)": "دخول معلومة من المستقبل أو من الجواب نفسه إلى النموذج.",
    "Ridge": "انحدار يعاقب المعاملات الكبيرة، فيصغّرها كلها.",
    "Lasso": "انحدار قد يجعل بعض المعاملات صفرًا، فيحذف ميزات.",
    "ElasticNet": "يجمع عقوبتي Ridge وLasso.",
    "Alpha (α)": "قوة العقوبة. كلما زادت صغرت المعاملات.",
    "Logistic Regression": "يتوقع احتمال حدث (نعم أو لا) بدل رقم.",
    "Gradient Descent": "الوصول إلى أفضل معاملات بخطوات صغيرة عكس اتجاه ميل الخطأ.",
    "Expanding window (نافذة متوسعة)": "نتدرب على الماضي ونتوقع السنة التالية، ثم نضيفها ونكرر.",
    "VIF": "يقيس كم تتكرر معلومات ميزة في بقية الميزات.",
    "Bootstrap (إعادة المعاينة)": "نسحب من البيانات عشوائيًا مرات كثيرة، لنعرف مدى الشك في الرقم.",
    "Prediction interval (مدى التنبؤ)": "مجال نتوقع أن تقع فيه القيمة الحقيقية في 80% من الحالات.",
}
with st.container(border=True, key="card_words"):
    ui.title("قاموس المصطلحات", f"{len(GLOSSARY)} مصطلحًا بشرح قصير")
    word = st.text_input("ابحث عن مصطلح", key="word", placeholder="مثال: Ridge أو تسرّب").strip().lower()
    found = {k: v for k, v in GLOSSARY.items() if word in k.lower() or word in v.lower()}
    if found:
        st.html('<div class="cards">' + "".join(f"<div><b>{k}</b>{v}</div>" for k, v in found.items()) + "</div>")
    else:
        st.info("لا يوجد مصطلح بهذا الاسم. جرّب كلمة أقصر.")

st.html('<p class="foot">الأدوات: Python وStreamlit وscikit-learn وpandas وPlotly. طريقة التشغيل في الملف <code>README.md</code>.</p>')
ui.warning()
