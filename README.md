# Q-CHAT-10 Screening — API + Explainable AI

واجهة للأهالي (عربي / English) مربوطة بـ API يشغّل المودل المدرب، ويشرح كل قرار بقيم SHAP.

```
الأهالي (المتصفح)  ──►  web/index.html  ──►  REST API (Flask)  ──►  model.joblib
                                                   │
                                                   ├─ xai.py     قيم SHAP لكل إجابة
                                                   ├─ report.py  تقرير مفهوم للأهالي باللغتين
                                                   └─ (اختياري) شرح بلغة طبيعية عبر Claude API
```

## التشغيل المحلي

```bash
pip install -r requirements.txt
python app.py            # افتح http://127.0.0.1:8000
python tests/test_api.py # الاختبارات
```

> `scikit-learn` مثبّت على نفس الإصدار الذي حُفظ به المودل. إذا أعدت التدريب بإصدار آخر حدّث `requirements.txt`.

## نقاط الـ API

| الطريقة | المسار | الوظيفة |
|---|---|---|
| GET | `/api/v1/health` | حالة الخادم والمودل |
| GET | `/api/v1/questions?lang=ar\|en` | الأسئلة والخيارات |
| GET | `/api/v1/model-info?lang=` | نوع المودل، مقاييسه، الأهمية العامة للميزات (متوسط \|SHAP\|) |
| POST | `/api/v1/predict` | توقع + شرح XAI لطفل واحد |
| POST | `/api/v1/predict/batch` | معالجة مجموعة سجلات: JSON أو ملف CSV بنفس صيغة ملف البيانات |
| POST | `/api/v1/explain/ai` | شرح بلغة طبيعية (يعمل فقط إذا ضُبط `ANTHROPIC_API_KEY`) |

### مثال: طفل واحد

```bash
curl -X POST http://127.0.0.1:8000/api/v1/predict -H "Content-Type: application/json" -d '{
  "lang": "ar",
  "answers": {"A1":2,"A2":1,"A3":3,"A4":0,"A5":1,"A6":0,"A7":2,"A8":1,"A9":0,"A10":4},
  "family_history": true,
  "age_months": 22
}'
```

- `answers`: رقم الخيار الذي اختاره ولي الأمر، من 0 (A) إلى 4 (E). التصحيح يتم في الخادم.
- أو `items`: قيم 0/1 مصححة مسبقًا (مثل أعمدة ملف البيانات).

الرد يحتوي: `level` (low / review / high)، و`score`، و`probability`، و`reasons`، و`contributions` (كل إجابة مع قيمة SHAP واتجاهها)، و`next_steps`، و`xai`:

```json
"xai": {
  "method": "linear_shap",
  "base_value": 5.6339,
  "output_value": -2.0521,
  "probability": 0.1138,
  "shap_values": {"A1": 1.148, "A2": -1.804, "...": 0},
  "additivity_error": 0.0
}
```
حيث `base_value + مجموع shap_values = output_value` (بوحدة log-odds).

### مثال: معالجة ملف كامل

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/predict/batch?lang=en" -F "file=@data/saudi_qchat10.csv"
```

## الشرح (XAI)

- **الانحدار اللوجستي (المودل الحالي):** Linear SHAP دقيق، بنفس نتيجة `shap.LinearExplainer`.
- **أي مودل آخر** (Random Forest، XGBoost، Stacking): ضع ملفه مكان `model/model.joblib` وسيُستخدم تلقائيًا حساب Shapley الدقيق لكل التوافيق (2^11) مقابل عينة خلفية من بيانات التدريب. يجب أن يدعم `predict_proba` ويستقبل الميزات بترتيب `model/meta.json`.
- **مستوى النتيجة:** منخفض (< 0.25)، يحتاج مراجعة (0.25–0.75، أو درجة 3–4، أو اختلاف المودل عن قاعدة المقياس)، مرتفع (> 0.75).
- الاستبيان الناقص يُرفض ولا يُعطى نتيجة منخفضة.

## الشرح بالذكاء الاصطناعي (اختياري)

اضبط `ANTHROPIC_API_KEY` فيظهر للأهالي زر "اشرح لي النتيجة بالذكاء الاصطناعي". الشرح مبني فقط على مخرجات المودل وقيم SHAP، ويُعاد حسابها في الخادم، ولا يتضمن تشخيصًا. يمكن تغيير الموديل عبر `ANTHROPIC_MODEL`.

## النشر (رابط للأهالي)

**Render (مجاني):**
1. ارفع المجلد إلى مستودع GitHub.
2. في render.com اختر **New → Blueprint** واختر المستودع؛ سيقرأ `render.yaml` تلقائيًا.
3. بعد النشر تحصل على رابط مثل `https://qchat-screening.onrender.com`، وهو الرابط الذي ترسله للأهالي.

يعمل أيضًا على أي خدمة تدعم Docker (Hugging Face Spaces، Railway، Fly.io).

**إذا كانت الواجهة على استضافة منفصلة** (مثل GitHub Pages): ضع رابط الـ API في `web/index.html`:
```html
<meta name="qchat-api" content="https://qchat-screening.onrender.com">
```
واضبط `ALLOWED_ORIGINS` على رابط الواجهة.

## متغيرات البيئة

| المتغير | الافتراضي | الوصف |
|---|---|---|
| `PORT` | 8000 | منفذ الخادم |
| `MODEL_PATH` | model/model.joblib | مسار المودل |
| `ALLOWED_ORIGINS` | * | النطاقات المسموح لها باستدعاء الـ API |
| `ANTHROPIC_API_KEY` | — | تفعيل الشرح بالذكاء الاصطناعي |
| `ANTHROPIC_MODEL` | claude-sonnet-5-5 | الموديل المستخدم للشرح |
| `MAX_BATCH` | 5000 | أقصى عدد سجلات في المعالجة الجماعية |

## الخصوصية

الـ API لا يحفظ أي إجابات. إذا أضفت حفظًا للبيانات لاحقًا، فأضف صفحة موافقة واضحة، لأنها بيانات صحية عن أطفال.

## الملفات

`app.py` الـ API · `xai.py` شرح SHAP · `report.py` نص التقرير · `questions.py` الأسئلة والتصحيح · `train_model.py` التدريب · `web/index.html` واجهة الأهالي · `demo/standalone.html` نسخة تعمل بدون خادم · `tests/` الاختبارات

> أداة فحص مبدئي وليست تشخيصًا طبيًا.
