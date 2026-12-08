"""
Q-CHAT-10 Screening API + واجهة الأهالي

نقاط الـ API (كلها تحت /api/v1):
  GET  /health                 حالة الخادم والمودل
  GET  /questions?lang=ar|en   الأسئلة والخيارات
  GET  /model-info             معلومات المودل ومقاييسه والأهمية العامة للميزات (SHAP)
  POST /predict                توقع + شرح XAI لطفل واحد
  POST /predict/batch          معالجة مجموعة سجلات (JSON أو ملف CSV)
  POST /explain/ai             شرح بلغة طبيعية مولَّد بالذكاء الاصطناعي (اختياري، يحتاج ANTHROPIC_API_KEY)

التشغيل المحلي:
  pip install -r requirements.txt
  python app.py                      ثم افتح http://127.0.0.1:8000
الإنتاج:
  gunicorn -w 2 -b 0.0.0.0:8000 app:app
"""
import io
import json
import os
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import requests
from flask import Flask, jsonify, request, send_from_directory

from questions import ITEM_IDS, QUESTIONS, public_questions, score_item
from report import build_report
from xai import ModelExplainer

ROOT = Path(__file__).parent


def find_file(name, folder):
    """يبحث عن الملف داخل المجلد، أو في جذر المشروع إذا رُفعت الملفات بدون مجلدات."""
    for p in (ROOT / folder / name, ROOT / name):
        if p.exists():
            return p
    raise FileNotFoundError(f"{name} not found in {folder}/ or project root")


MODEL_PATH = Path(os.getenv("MODEL_PATH") or find_file("model.joblib", "model"))
META = json.loads(find_file("meta.json", "model").read_text(encoding="utf-8"))
FEATURES = META["features"]
MODEL = joblib.load(MODEL_PATH)
EXPLAINER = ModelExplainer(MODEL, FEATURES, np.load(find_file("background.npy", "model")))

ALLOWED_ORIGINS = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "*").split(",") if o.strip()]
ANTHROPIC_KEY = os.getenv("ANTHROPIC_API_KEY", "")
ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5-5")
MAX_BATCH = int(os.getenv("MAX_BATCH", "5000"))

app = Flask(__name__, static_folder=None)
app.json.ensure_ascii = False
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024


class BadInput(ValueError):
    pass


@app.errorhandler(BadInput)
def _bad(e):
    return jsonify(error=str(e)), 400


@app.after_request
def _cors(resp):
    origin = request.headers.get("Origin")
    if "*" in ALLOWED_ORIGINS:
        resp.headers["Access-Control-Allow-Origin"] = "*"
    elif origin in ALLOWED_ORIGINS:
        resp.headers["Access-Control-Allow-Origin"] = origin
        resp.headers["Vary"] = "Origin"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
    resp.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return resp


# ---------- تحويل المدخلات ----------
def _lang(value):
    return "en" if str(value or "").lower().startswith("en") else "ar"


def parse_record(data, lang="ar"):
    """
    يقبل أحد شكلين:
      answers: {"A1": 0..4, ...}  فهرس الخيار كما يختاره ولي الأمر (A=0 ... E=4)
      items:   {"A1": 0|1, ...}   الأسئلة مصححة مسبقًا (مثل ملف البيانات)
    مع family_history (true/false أو yes/no).
    الفئة العمرية (age_group) مطلوبة في /predict: 12-18 أو 19-24 أو 25-30 أو 31-36.
    """
    msg = {
        "ar": ("يرجى الإجابة على جميع الأسئلة. الناقصة: ", "قيمة غير صالحة للسؤال ", "يرجى تحديد وجود تاريخ عائلي للتوحد."),
        "en": ("Please answer all questions. Missing: ", "Invalid value for question ", "Please specify family history of autism."),
    }[lang]
    answers = data.get("answers")
    items = data.get("items")
    src = answers if answers is not None else items
    if not isinstance(src, dict):
        raise BadInput(msg[0] + ", ".join(ITEM_IDS))
    # الورقة توصي بعدم إعطاء نتيجة لاستبيان ناقص
    missing = [q for q in ITEM_IDS if q not in src or src[q] in (None, "")]
    if missing:
        raise BadInput(msg[0] + ", ".join(missing))

    parsed_answers, parsed_items = None, {}
    try:
        if answers is not None:
            parsed_answers = {q: int(src[q]) for q in ITEM_IDS}
            parsed_items = {q: score_item(q, v) for q, v in parsed_answers.items()}
        else:
            for q in ITEM_IDS:
                v = int(src[q])
                if v not in (0, 1):
                    raise ValueError(q)
                parsed_items[q] = v
    except (TypeError, ValueError) as e:
        raise BadInput(msg[1] + str(e.args[0] if e.args else ""))

    fam = data.get("family_history")
    if isinstance(fam, str):
        fam = {"yes": True, "no": False, "true": True, "false": False, "1": True, "0": False}.get(fam.strip().lower())
    if fam not in (True, False, 0, 1):
        raise BadInput(msg[2])

    age = data.get("age_months")
    try:
        age = int(age) if age not in (None, "") else None
    except (TypeError, ValueError):
        age = None
    return parsed_answers, parsed_items, bool(fam), age


AGE_GROUPS = {"12-18": (12, 18), "19-24": (19, 24), "25-30": (25, 30), "31-36": (31, 36)}


def require_age_group(data, lang):
    """الفئة العمرية مطلوبة: age_group من AGE_GROUPS، أو age_months بين 12 و36."""
    group = str(data.get("age_group") or "").strip()
    if group not in AGE_GROUPS and data.get("age_months") not in (None, ""):
        try:
            m = int(data["age_months"])
            group = next((g for g, (lo, hi) in AGE_GROUPS.items() if lo <= m <= hi), "")
        except (TypeError, ValueError):
            group = ""
    if group not in AGE_GROUPS:
        raise BadInput(
            "يرجى إدخال عمر الطفل. الفحص مخصص للأطفال من سنة إلى 3 سنوات."
            if lang == "ar" else
            "Please enter the child's age. The screening is for children aged 1 to 3 years."
        )
    return group


def run(record, lang):
    answers, items, fam, age = parse_record(record, lang)
    x = np.array([items[f] if f != "family_history" else int(fam) for f in FEATURES], dtype=float)
    explanation = EXPLAINER.explain(x)
    return build_report(items, fam, explanation, lang, answers, age)


# ---------- نقاط الـ API ----------
@app.get("/api/v1/health")
def health():
    return jsonify(status="ok", model=MODEL_PATH.name, explainer=EXPLAINER.method, ai_explanations=bool(ANTHROPIC_KEY))


@app.get("/api/v1/questions")
def questions():
    lang = _lang(request.args.get("lang"))
    return jsonify(lang=lang, questions=public_questions(lang))


@app.get("/api/v1/model-info")
def model_info():
    lang = _lang(request.args.get("lang"))
    labels = {q["id"]: q["domain"][lang] for q in QUESTIONS}
    labels["family_history"] = "التاريخ العائلي" if lang == "ar" else "Family history"
    imp = sorted(EXPLAINER.global_importance.items(), key=lambda kv: -kv[1])
    return jsonify(
        model=type(MODEL).__name__ if not hasattr(MODEL, "named_steps") else " + ".join(type(s).__name__ for s in MODEL.named_steps.values()),
        features=FEATURES,
        explainer=EXPLAINER.method,
        base_value=EXPLAINER.base_value,
        global_importance=[{"feature": f, "label": labels[f], "mean_abs_shap": v} for f, v in imp],
        cv_metrics=META.get("cv_metrics"),
        review_band=META.get("review_band"),
        ai_explanations=bool(ANTHROPIC_KEY),
    )


@app.post("/api/v1/predict")
def predict():
    data = request.get_json(silent=True) or {}
    lang = _lang(data.get("lang"))
    group = require_age_group(data, lang)
    result = run(data, lang)
    result["age_group"] = group
    try:
        result["age_months"] = int(data["age_months"])
    except (KeyError, TypeError, ValueError):
        pass
    return jsonify(result)


@app.post("/api/v1/predict/batch")
def predict_batch():
    """
    JSON: {"records": [{"id": "...", "items" | "answers": {...}, "family_history": ...}, ...]}
    أو ملف CSV (حقل file) بأعمدة A1..A10 (0/1) و family_history أو "Family member with ASD history"، وعمود id اختياري.
    """
    lang = _lang(request.args.get("lang") or (request.get_json(silent=True) or {}).get("lang"))
    if "file" in request.files:
        df = pd.read_csv(io.BytesIO(request.files["file"].read()))
        df.columns = [c.strip() for c in df.columns]
        if "family_history" not in df.columns and "Family member with ASD history" in df.columns:
            df["family_history"] = df["Family member with ASD history"]
        records = [{"id": r.get("id", i + 1), "items": {q: r.get(q) for q in ITEM_IDS},
                    "family_history": r.get("family_history"), "age_months": r.get("Age", r.get("age_months"))}
                   for i, r in enumerate(df.to_dict("records"))]
    else:
        records = (request.get_json(silent=True) or {}).get("records") or []
    if not records:
        raise BadInput("No records" if lang == "en" else "لا توجد سجلات")
    if len(records) > MAX_BATCH:
        raise BadInput(f"Max {MAX_BATCH} records")

    results, counts = [], {"low": 0, "review": 0, "high": 0, "error": 0}
    for i, rec in enumerate(records):
        rid = rec.get("id", i + 1)
        try:
            rep = run(rec, lang)
        except BadInput as e:
            counts["error"] += 1
            results.append({"id": rid, "error": str(e)})
            continue
        counts[rep["level"]] += 1
        results.append({
            "id": rid, "score": rep["score"], "probability": rep["probability"], "level": rep["level"],
            "near_cutoff": rep["near_cutoff"],
            "top_factors": [{"feature": c["id"], "label": c["domain"], "shap": c["shap"]} for c in rep["contributions"][:3]],
            "shap_values": rep["xai"]["shap_values"],
        })
    return jsonify(n=len(records), summary=counts, results=results)


@app.post("/api/v1/explain/ai")
def explain_ai():
    """شرح بلغة طبيعية مبني فقط على مخرجات المودل وقيم SHAP (يُعاد الحساب على الخادم)."""
    data = request.get_json(silent=True) or {}
    lang = _lang(data.get("lang"))
    if not ANTHROPIC_KEY:
        return jsonify(error="AI explanations are not enabled on this server."), 503
    require_age_group(data, lang)
    rep = run(data, lang)
    facts = {
        "level": rep["level_label"], "score": rep["score"], "cutoff": rep["cutoff"],
        "near_cutoff": rep["near_cutoff"],
        "factors": [{"area": c["domain"], "answer": c.get("answer"), "effect": "raised" if c["shap"] > 0 else "lowered",
                     "strength": round(abs(c["shap"]), 2)} for c in rep["contributions"]],
    }
    language = "Arabic (simple Modern Standard Arabic)" if lang == "ar" else "English"
    prompt = (
        f"You are helping a parent understand the result of a Q-CHAT-10 autism screening questionnaire for their toddler. "
        f"Write in {language}, warm and plain, 120-180 words, no headings, no lists, no markdown. "
        f"Use ONLY the facts below, which come from a screening model and its SHAP explanation. "
        f"Explain what the result level means, which 2-3 areas most influenced it and why those behaviours matter, "
        f"and what sensible next step to take. Do not diagnose, do not give probabilities, do not invent facts, "
        f"and state that only a qualified professional can diagnose autism.\n\nFACTS:\n{json.dumps(facts, ensure_ascii=False)}"
    )
    try:
        r = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers={"x-api-key": ANTHROPIC_KEY, "anthropic-version": "2023-06-01", "content-type": "application/json"},
            json={"model": ANTHROPIC_MODEL, "max_tokens": 600, "messages": [{"role": "user", "content": prompt}]},
            timeout=40,
        )
        r.raise_for_status()
        text = "".join(b.get("text", "") for b in r.json().get("content", []) if b.get("type") == "text")
    except requests.RequestException:
        return jsonify(error="AI service unavailable"), 502
    return jsonify(lang=lang, explanation=text.strip(), model=ANTHROPIC_MODEL)


@app.route("/api/v1/<path:_>", methods=["OPTIONS"])
def _preflight(_):
    return "", 204


# ---------- الواجهة ----------
@app.get("/")
def index():
    page = find_file("index.html", "web")
    return send_from_directory(page.parent, page.name)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "8000")), debug=False)
