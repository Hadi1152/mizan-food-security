"""نماذج الانحدار. كل خطوة تتعلم من البيانات موجودة داخل Pipeline."""
import warnings

from sklearn.compose import ColumnTransformer
from sklearn.exceptions import ConvergenceWarning
from sklearn.impute import SimpleImputer
from sklearn.linear_model import ElasticNet, Lasso, LinearRegression, Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, PolynomialFeatures, StandardScaler

from . import features as f

warnings.filterwarnings("ignore", category=ConvergenceWarning)

ALPHAS_RIDGE = [1, 10, 100, 1000, 10000]
ALPHAS_L1 = [0.0003, 0.001, 0.003, 0.01, 0.03]


def price_candidates():
    """اسم النموذج ← قائمة الإعدادات المرشحة له."""
    lasso = dict(max_iter=20000)
    return {
        "Multiple Linear": [LinearRegression()],
        "Ridge": [Ridge(alpha=a) for a in ALPHAS_RIDGE],
        "Lasso": [Lasso(alpha=a, **lasso) for a in ALPHAS_L1],
        "ElasticNet": [ElasticNet(alpha=a, l1_ratio=0.5, **lasso) for a in ALPHAS_L1],
    }


def price_pipeline(estimator):
    numeric = make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True), StandardScaler())
    prep = ColumnTransformer([
        ("num", numeric, f.NUMERIC),
        ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), f.CATEGORICAL),
    ], verbose_feature_names_out=False)
    return make_pipeline(prep, estimator)


WHEAT_FEATURES = ["rain", "rain_autumn", "rain_spring", "temp", "spring_max", "prev", "year"]


def wheat_candidates():
    """اسم النموذج ← (الميزات، الإعدادات المرشحة). مطر الشتاء محذوف لأنه المجموع ناقص الباقي."""
    s = StandardScaler
    alphas = [0.3, 1, 3, 10, 30, 100]
    l1 = [0.01, 0.03, 0.1, 0.2, 0.3]
    return {
        "Simple Linear": (["rain"], [make_pipeline(s(), LinearRegression())]),
        "Polynomial": (["rain"], [make_pipeline(s(), PolynomialFeatures(2, include_bias=False), LinearRegression())]),
        "Multiple Linear": (WHEAT_FEATURES, [make_pipeline(s(), LinearRegression())]),
        "Ridge": (WHEAT_FEATURES, [make_pipeline(s(), Ridge(alpha=a)) for a in alphas]),
        "Lasso": (WHEAT_FEATURES, [make_pipeline(s(), Lasso(alpha=a, max_iter=20000)) for a in l1]),
        "ElasticNet": (WHEAT_FEATURES, [make_pipeline(s(), ElasticNet(alpha=a, max_iter=20000)) for a in l1]),
    }
