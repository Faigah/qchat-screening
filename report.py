"""
تحويل التوقع وقيم SHAP إلى تقرير مفهوم للأهالي باللغتين.

منطق المستوى (من نتائج الورقة):
- منخفض: احتمال < 0.25
- يحتاج مراجعة: 0.25–0.75، أو الدرجة 3–4 (حيث تتركز الأخطاء)، أو اختلاف المودل عن قاعدة المقياس
- مرتفع: احتمال > 0.75
"""
from questions import FAMILY_LABEL, QUESTIONS

CUTOFF = 3
REVIEW_BAND = (0.25, 0.75)

TXT = {
    "ar": {
        "level": {"low": "منخفض", "review": "يحتاج مراجعة", "high": "مرتفع"},
        "headline": {"low": "مؤشرات منخفضة", "review": "نتيجة حدّية تحتاج مراجعة", "high": "توجد مؤشرات تستدعي التقييم"},
        "summary": {
            "low": "إجاباتك لا تُظهر مؤشرات واضحة لسمات طيف التوحد في هذا الفحص. استمر في متابعة نمو طفلك وراجع الطبيب إذا لاحظت أي قلق.",
            "review": "النتيجة قريبة من الحد الفاصل، ولا يمكن الحكم عليها بثقة من الاستبيان وحده. نوصي بعرض الطفل على طبيب أطفال أو مختص نمو.",
            "high": "إجاباتك تُظهر عدة مؤشرات مرتبطة بسمات طيف التوحد. هذا ليس تشخيصًا، لكن نوصي بحجز تقييم لدى طبيب أطفال أو مختص نمو في أقرب وقت.",
        },
        "r_score": lambda s, pos: f"حصل طفلك على {s} من 10. يُعد الفحص إيجابيًا عندما تزيد الدرجة عن 3، " + ("ودرجة طفلك فوق هذا الحد." if pos else "ودرجة طفلك ضمن هذا الحد."),
        "r_up": lambda l: f"حسب تحليل المودل، أكثر الإجابات التي رفعت النتيجة كانت في: {l}.",
        "r_down": lambda l: f"وأكثر الإجابات التي خفّضتها كانت في: {l}.",
        "r_near": "الدرجة قريبة من الحد الفاصل (3 أو 4 نقاط)، وهي المنطقة التي تقل فيها دقة الفحص؛ تغيير إجابة واحدة قد يغيّر النتيجة، لذا يُنصح بمراجعة مختص.",
        "r_fam": "ذكرت وجود تاريخ عائلي للتوحد. أثره في المودل صغير مقارنة بإجابات الأسئلة، لكنه سبب إضافي لمتابعة نمو الطفل بانتظام.",
        "r_mis": "توقع المودل يختلف عن قاعدة المقياس في هذه الحالة، لذا عوملت النتيجة كحالة تحتاج مراجعة.",
        "age_w": "هذا الاستبيان مصمم للأطفال من 12 إلى 36 شهرًا، لذا قد لا تكون النتيجة دقيقة لعمر طفلك.",
        "sep": "، ",
        "steps": {
            "low": ["تابع مراحل النمو في زيارات التطعيم الدورية.", "أعد الاستبيان بعد 3 إلى 6 أشهر إن كان الطفل دون 3 سنوات.", "استشر الطبيب إذا لاحظت تراجعًا في الكلام أو التفاعل."],
            "review": ["اعرض النتيجة على طبيب الأطفال في أقرب زيارة.", "راقب الجوانب التي رفعت النتيجة لمدة أسبوعين ودوّن ملاحظاتك.", "أعد الاستبيان بعد شهر للمقارنة."],
            "high": ["احجز موعدًا مع طبيب أطفال أو مختص نمو وخذ معك هذه النتيجة.", "التدخل المبكر يحسّن النتائج كثيرًا، فلا تؤجل التقييم.", "دوّن أمثلة من سلوك طفلك اليومي في الجوانب المذكورة لتعرضها على المختص."],
        },
        "disclaimer": "هذه أداة فحص مبدئي وليست تشخيصًا طبيًا. التشخيص يتم فقط عبر مختص مؤهل.",
    },
    "en": {
        "level": {"low": "Low", "review": "Needs review", "high": "High"},
        "headline": {"low": "Low indicators", "review": "Borderline result — needs review", "high": "Indicators that warrant an assessment"},
        "summary": {
            "low": "Your answers do not show clear signs of autistic traits on this screen. Keep following your child's development and see a doctor if anything worries you.",
            "review": "The result is close to the cut-off and can't be judged confidently from the questionnaire alone. We recommend showing your child to a paediatrician or developmental specialist.",
            "high": "Your answers show several signs associated with autistic traits. This is not a diagnosis, but we recommend booking an assessment with a paediatrician or developmental specialist soon.",
        },
        "r_score": lambda s, pos: f"Your child scored {s} out of 10. The screen is positive when the score is above 3, " + ("and your child's score is above it." if pos else "and your child's score is within it."),
        "r_up": lambda l: f"According to the model's analysis, the answers that raised the result most were in: {l}.",
        "r_down": lambda l: f"The answers that lowered it most were in: {l}.",
        "r_near": "The score is next to the cut-off (3 or 4 points), where screening is least accurate; changing a single answer could change the result, so a specialist review is advised.",
        "r_fam": "You reported a family history of autism. Its effect in the model is small compared with the questionnaire answers, but it is an extra reason to monitor development regularly.",
        "r_mis": "The model's prediction differs from the questionnaire rule in this case, so the result is treated as needing review.",
        "age_w": "This questionnaire is designed for children aged 12 to 36 months, so the result may be less accurate for your child's age.",
        "sep": ", ",
        "steps": {
            "low": ["Keep tracking milestones at routine check-ups.", "Repeat the questionnaire in 3–6 months if your child is under 3.", "See a doctor if you notice a loss of speech or social engagement."],
            "review": ["Show this result to your paediatrician at the next visit.", "Watch the areas that raised the result for two weeks and write down what you see.", "Repeat the questionnaire in one month to compare."],
            "high": ["Book an appointment with a paediatrician or developmental specialist and take this result with you.", "Early intervention makes a big difference, so don't delay the assessment.", "Note examples of your child's everyday behaviour in the areas listed to share with the specialist."],
        },
        "disclaimer": "This is a screening tool, not a medical diagnosis. Only a qualified professional can diagnose autism.",
    },
}


def build_report(items, family_history, explanation, lang="ar", answers=None, age_months=None):
    """
    items: dict A1..A10 -> 0/1 (بعد التصحيح)
    answers: dict A1..A10 -> فهرس الخيار 0..4 (اختياري، لعرض نص الإجابة)
    explanation: مخرجات ModelExplainer.explain
    """
    L = TXT[lang]
    score = sum(items[q["id"]] for q in QUESTIONS)
    prob = explanation["probability"]
    shap = explanation["shap_values"]

    level = "high" if prob > REVIEW_BAND[1] else "review" if prob >= REVIEW_BAND[0] else "low"
    near = score in (CUTOFF, CUTOFF + 1)
    if near and level == "low":
        level = "review"
    mismatch = (score > CUTOFF) != (prob >= 0.5)
    if mismatch:
        level = "review"

    rows = []
    for q in QUESTIONS:
        qid = q["id"]
        row = {
            "id": qid, "number": int(qid[1:]),
            "question": q["text"][lang], "domain": q["domain"][lang], "why": q["why"][lang],
            "point": items[qid], "shap": shap[qid],
            "direction": "up" if shap[qid] > 0 else "down",
        }
        if answers is not None:
            row["answer"] = q["options"][lang][answers[qid]]
        rows.append(row)
    rows.append({"id": "family_history", "domain": FAMILY_LABEL[lang], "point": int(family_history),
                 "shap": shap["family_history"], "direction": "up" if shap["family_history"] > 0 else "down"})

    up = sorted([r for r in rows[:10] if r["shap"] > 0], key=lambda r: -r["shap"])
    down = sorted([r for r in rows[:10] if r["shap"] < 0], key=lambda r: r["shap"])
    reasons = [L["r_score"](score, score > CUTOFF)]
    if up:
        reasons.append(L["r_up"](L["sep"].join(r["domain"] for r in up[:3])))
    if down and level != "high":
        reasons.append(L["r_down"](L["sep"].join(r["domain"] for r in down[:3])))
    if near:
        reasons.append(L["r_near"])
    if family_history:
        reasons.append(L["r_fam"])
    if mismatch:
        reasons.append(L["r_mis"])

    warnings = []
    if age_months is not None and not (12 <= age_months <= 36):
        warnings.append(L["age_w"])

    return {
        "lang": lang,
        "level": level,
        "level_label": L["level"][level],
        "headline": L["headline"][level],
        "summary": L["summary"][level],
        "score": score,
        "cutoff": CUTOFF,
        "probability": prob,
        "near_cutoff": near,
        "reasons": reasons,
        "contributions": sorted(rows, key=lambda r: -abs(r["shap"])),
        "next_steps": L["steps"][level],
        "warnings": warnings,
        "disclaimer": L["disclaimer"],
        "xai": explanation,
    }
