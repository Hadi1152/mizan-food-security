"""الانحدار الخطي من الصفر بمكتبة NumPy وحدها: المعادلة الطبيعية وGradient Descent."""
import numpy as np


def add_ones(X):
    """عمود من الآحاد للحد الثابت (intercept)."""
    return np.column_stack([np.ones(len(X)), X])


def normal_equation(X, y):
    """حل مباشر للمعادلة (XᵀX) w = Xᵀy. نستخدم solve بدل حساب المعكوس لأنه أدق."""
    A = add_ones(X)
    return np.linalg.solve(A.T @ A, A.T @ y)


def gradient_descent(X, y, rate, steps):
    """يبدأ من أصفار، ويتحرك في كل خطوة عكس اتجاه ميل الخطأ.
    يعيد المعاملات وقيمة MSE قبل كل خطوة وبعد الأخيرة. يتوقف إذا تباعد الخطأ."""
    A = add_ones(X)
    w = np.zeros(A.shape[1])
    loss = []
    for _ in range(steps + 1):
        e = A @ w - y
        loss.append(float(np.mean(e**2)))
        if loss[-1] > 1e6 or len(loss) > steps:
            break
        w = w - rate * 2 / len(y) * A.T @ e
    return w, loss


def rate_limit(X):
    """أكبر سرعة تعلم لا يتباعد عندها الخطأ: مقلوب أكبر قيمة ذاتية للمصفوفة AᵀA/n."""
    A = add_ones(X)
    return float(1 / np.linalg.eigvalsh(A.T @ A / len(A)).max())


def ridge(X, y, alpha):
    """المعادلة الطبيعية مع عقوبة L2. لا نعاقب الحد الثابت."""
    A = add_ones(X)
    P = alpha * np.eye(A.shape[1])
    P[0, 0] = 0
    return np.linalg.solve(A.T @ A + P, A.T @ y)
