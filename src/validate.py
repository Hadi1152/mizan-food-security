"""المقاييس والتقسيم الزمني."""
import numpy as np
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error


def scores(y, p, p_naive):
    """درجة المهارة = 1 − MAE(النموذج) / MAE(الساذج). أقل من الصفر: النموذج بلا فائدة."""
    mae = mean_absolute_error(y, p)
    return {"mae": mae, "rmse": root_mean_squared_error(y, p), "r2": r2_score(y, p),
            "skill": 1 - mae / mean_absolute_error(y, p_naive), "n": int(len(y))}


def month_folds(months, h, k=5):
    """نوافذ زمنية على الأشهر: كل نافذة تتدرب على الماضي وتُختبر على ما بعده.
    الفجوة h تمنع أن يقع هدفٌ من التدريب داخل فترة الاختبار."""
    u = np.array(sorted(months.unique()))
    size = len(u) // (k + 1)
    for i in range(1, k + 1):
        start = u[i * size]
        test = u[i * size:(i + 1) * size] if i < k else u[i * size:]
        yield np.flatnonzero(months + h < start), np.flatnonzero(months.isin(test))
