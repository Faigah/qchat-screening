"""
تدريب مودل الفحص المبكر (Q-CHAT-10) وحفظه للواجهة.

يتبع منهجية الورقة:
- حذف السجلات المكررة (506 -> 481)
- 11 ميزة: الأسئلة A1..A10 + وجود تاريخ عائلي للتوحد
- استبعاد المنطقة والعمر والجنس ومن يعبّئ الاستبيان
- انحدار لوجستي متوازن الأوزان مع توحيد القيم (StandardScaler)

التشغيل:  python train_model.py
"""
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.metrics import f1_score, recall_score, accuracy_score, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).parent
DATA = ROOT / "data" / "saudi_qchat10.csv"
OUT = ROOT / "model"

ITEMS = [f"A{i}" for i in range(1, 11)]
FEATURES = ITEMS + ["family_history"]


def load_data():
    df = pd.read_csv(DATA)
    df = df.drop_duplicates().reset_index(drop=True)
    df["family_history"] = (df["Family member with ASD history"].str.strip().str.lower() == "yes").astype(int)
    # تحقق من قاعدة التصنيف: Class = 1 عندما المجموع > 3
    assert (df[ITEMS].sum(axis=1) == df["Screening Score"]).all()
    assert ((df["Screening Score"] > 3).astype(int) == df["Class"]).all()
    return df


def build_model():
    return Pipeline([
        ("scaler", StandardScaler()),
        ("lr", LogisticRegression(C=1.0, class_weight="balanced", max_iter=2000)),
    ])


def main():
    df = load_data()
    X, y = df[FEATURES].values, df["Class"].values
    print(f"records after de-duplication: {len(df)}  (positive: {y.sum()})")

    # تقييم سريع خارج الطيّات
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    proba = cross_val_predict(build_model(), X, y, cv=cv, method="predict_proba")[:, 1]
    pred = (proba >= 0.5).astype(int)
    metrics = {
        "n_records": int(len(df)),
        "f1": round(f1_score(y, pred), 4),
        "sensitivity": round(recall_score(y, pred), 4),
        "specificity": round(recall_score(y, pred, pos_label=0), 4),
        "accuracy": round(accuracy_score(y, pred), 4),
        "auc": round(roc_auc_score(y, proba), 4),
        "needs_review_share": round(float(((proba >= 0.25) & (proba <= 0.75)).mean()), 4),
    }
    print("5-fold out-of-fold:", metrics)

    model = build_model().fit(X, y)
    OUT.mkdir(exist_ok=True)
    joblib.dump(model, OUT / "model.joblib")
    # خلفية مرجعية لشرح SHAP (بيانات التدريب بعد حذف التكرارات)
    np.save(OUT / "background.npy", X.astype(np.float32))

    lr = model.named_steps["lr"]
    meta = {
        "features": FEATURES,
        "odds_ratios_per_sd": dict(zip(FEATURES, np.round(np.exp(lr.coef_[0]), 3).tolist())),
        "cv_metrics": metrics,
        "review_band": [0.25, 0.75],
    }
    (OUT / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print("saved model/model.joblib and model/meta.json")


if __name__ == "__main__":
    main()
