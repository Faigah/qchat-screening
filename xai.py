"""
طبقة الذكاء الاصطناعي القابل للتفسير (XAI) المربوطة بالمودل المدرب.

تحسب قيم SHAP (بوحدة log-odds) لكل ميزة، بحيث:
    base_value + sum(shap_values) = log-odds توقع المودل لهذا الطفل

- للانحدار اللوجستي (Pipeline: scaler + lr): Linear SHAP الدقيق، بنفس نتيجة shap.LinearExplainer.
- لأي مودل آخر فيه predict_proba (Random Forest، XGBoost، Stacking...):
  قيم Shapley دقيقة بحساب كل التوافيق (2^11 = 2048) مقابل عينة خلفية من بيانات التدريب.
  هذا مكافئ لـ shap.ExactExplainer مع interventional masking، ولا يحتاج تثبيت مكتبة shap.
"""
from itertools import combinations
from math import factorial

import numpy as np

EPS = 1e-6


def _logit(p):
    p = np.clip(p, EPS, 1 - EPS)
    return np.log(p / (1 - p))


def sigmoid(z):
    return 1.0 / (1.0 + np.exp(-z))


class ModelExplainer:
    def __init__(self, model, features, background, max_background=50, seed=0):
        self.model = model
        self.features = list(features)
        self.n = len(self.features)
        self.background_full = np.asarray(background, dtype=float)

        steps = getattr(model, "named_steps", {})
        self.linear = "lr" in steps and "scaler" in steps
        if self.linear:
            self.method = "linear_shap"
            scaler, lr = steps["scaler"], steps["lr"]
            self._w = lr.coef_[0] / scaler.scale_
            self._mu = scaler.mean_
            self._b = float(lr.intercept_[0])
            # القيمة الأساسية = log-odds عند متوسط بيانات الخلفية
            self._bg_mean = self.background_full.mean(axis=0)
            self.base_value = float(self._b + self._w @ (self._bg_mean - self._mu))
        else:
            self.method = "exact_shapley"
            rng = np.random.default_rng(seed)
            bg = self.background_full
            if len(bg) > max_background:
                bg = bg[rng.choice(len(bg), max_background, replace=False)]
            self.background = bg
            self.base_value = float(np.mean(self._f(bg)))
            self._prepare_masks()

        self.global_importance = self._global_importance()

    # ---------- الدوال الداخلية ----------
    def _f(self, X):
        """مخرجات المودل بوحدة log-odds"""
        return _logit(self.model.predict_proba(X)[:, 1])

    def _prepare_masks(self):
        n = self.n
        masks = np.array([[(m >> j) & 1 for j in range(n)] for m in range(2 ** n)], dtype=bool)
        self._masks = masks
        sizes = masks.sum(axis=1)
        self._weights = np.array([factorial(s) * factorial(n - s - 1) / factorial(n) if s < n else 0.0 for s in sizes])

    def _shap_exact(self, x):
        n, bg, masks = self.n, self.background, self._masks
        # لكل توفيقة: قيم الطفل للميزات داخل التوفيقة، وقيم الخلفية للبقية
        Xs = np.where(masks[:, None, :], x[None, None, :], bg[None, :, :]).reshape(-1, n)
        v = self._f(Xs).reshape(len(masks), len(bg)).mean(axis=1)
        idx = {tuple(m): i for i, m in enumerate(masks)}
        phi = np.zeros(n)
        for i, m in enumerate(masks):
            for j in np.where(~m)[0]:
                with_j = m.copy()
                with_j[j] = True
                phi[j] += self._weights[i] * (v[idx[tuple(with_j)]] - v[i])
        return phi

    def _global_importance(self):
        X = self.background_full
        if self.linear:
            phi = (X - self._bg_mean) * self._w
        else:
            sample = X[: min(len(X), 40)]
            phi = np.array([self._shap_exact(r) for r in sample])
        imp = np.abs(phi).mean(axis=0)
        return {f: round(float(v), 4) for f, v in zip(self.features, imp)}

    # ---------- الواجهة العامة ----------
    def explain(self, x):
        x = np.asarray(x, dtype=float).ravel()
        if self.linear:
            phi = self._w * (x - self._bg_mean)
            output = float(self._b + self._w @ (x - self._mu))
        else:
            phi = self._shap_exact(x)
            output = float(self._f(x[None, :])[0])
        prob = float(self.model.predict_proba(x[None, :])[0, 1])
        return {
            "method": self.method,
            "units": "log-odds",
            "base_value": round(self.base_value, 4),
            "base_probability": round(float(sigmoid(self.base_value)), 4),
            "output_value": round(output, 4),
            "probability": round(prob, 4),
            "shap_values": {f: round(float(v), 4) for f, v in zip(self.features, phi)},
            "additivity_error": round(float(self.base_value + phi.sum() - output), 6),
        }
