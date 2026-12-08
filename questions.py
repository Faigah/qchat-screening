"""
أسئلة Q-CHAT-10 باللغتين، وقواعد التصحيح.

التصحيح (حسب وصف البيانات):
- الأسئلة 1-9: نقطة إذا كانت الإجابة C أو D أو E (الفهرس 2، 3، 4)
- السؤال 10:  نقطة إذا كانت الإجابة A أو B أو C (الفهرس 0، 1، 2)
- المجموع > 3  => مؤشرات تستدعي التقييم

النص العربي من الترجمة المعتمدة المنشورة لدى Autism Research Centre, University of Cambridge
(ترجمة: د. مهند ناظم صبري، واستشارية طب الأطفال د. سمر دقاق بدوي - عيادة التوحد، مستشفى المسرة).
https://docs.autismresearchcentre.com/tests/QCHAT-10_Arabic.pdf
"""

FREQ = {
    "ar": ["مرات عديدة في اليوم", "بضع مرات في اليوم", "بضع مرات في الأسبوع", "أقل من مرة في الأسبوع", "أبدًا"],
    "en": ["Many times a day", "A few times a day", "A few times a week", "Less than once a week", "Never"],
}
ALWAYS = {
    "ar": ["دائمًا", "عادةً", "أحيانًا", "نادرًا", "أبدًا"],
    "en": ["Always", "Usually", "Sometimes", "Rarely", "Never"],
}

QUESTIONS = [
    {"id": "A1", "options": ALWAYS,
     "text": {"ar": "هل ينظر طفلك إليك عندما تنادي اسمه / اسمها؟", "en": "Does your child look at you when you call his/her name?"},
     "domain": {"ar": "الاستجابة للاسم", "en": "Response to name"},
     "why": {"ar": "الالتفات عند سماع الاسم من أوائل مهارات التواصل الاجتماعي.", "en": "Turning to their name is one of the earliest social-communication skills."}},
    {"id": "A2",
     "options": {"ar": ["سهل جدًا", "سهل", "صعب", "صعب جدًا", "مستحيل"],
                 "en": ["Very easy", "Quite easy", "Quite difficult", "Very difficult", "Impossible"]},
     "text": {"ar": "هل تجد أنه من السهل عليك أن تحصل على تواصل عيني مع طفلك؟", "en": "How easy is it for you to get eye contact with your child?"},
     "domain": {"ar": "التواصل البصري", "en": "Eye contact"},
     "why": {"ar": "التواصل بالعين أساس لتبادل الانتباه والمشاعر.", "en": "Eye contact is the basis for sharing attention and feelings."}},
    {"id": "A3", "options": FREQ,
     "text": {"ar": "هل يقوم طفلك بالتأشير عندما يريد شيئًا ما ولا يستطيع الوصول إليه (مثلًا يريد لعبة، حلوى لا يمكنه الوصول إليها فيقوم بالتأشير بإصبع السبابة)؟", "en": "Does your child point to indicate that s/he wants something? (e.g. a toy out of reach)"},
     "domain": {"ar": "الإشارة للطلب", "en": "Pointing to request"},
     "why": {"ar": "الإشارة للطلب تدل على استخدام الإيماءات للتواصل قبل الكلام.", "en": "Pointing to ask shows the child uses gestures to communicate before speech."}},
    {"id": "A4", "options": FREQ,
     "text": {"ar": "هل يقوم طفلك بالتأشير ليشارك الآخرين اهتمامه أو متعته (مثلًا: يقوم بالتأشير على منظر ممتع ومثير لاهتمامه)؟", "en": "Does your child point to share interest with you? (e.g. pointing at an interesting sight)"},
     "domain": {"ar": "الإشارة للمشاركة", "en": "Pointing to share"},
     "why": {"ar": "الإشارة لمشاركة الاهتمام من علامات الانتباه المشترك.", "en": "Pointing to share interest is a sign of joint attention."}},
    {"id": "A5", "options": FREQ,
     "text": {"ar": "هل يمكن لطفلك التظاهر باللعب (لعب تخيلي)، مثلًا يقوم بالاعتناء بالدمية - اللعبة العروس - أو يتكلم بلعبة على شكل تلفون؟", "en": "Does your child pretend? (e.g. care for dolls, talk on a toy phone)"},
     "domain": {"ar": "اللعب التخيلي", "en": "Pretend play"},
     "why": {"ar": "اللعب التخيلي يعكس نمو الخيال والفهم الاجتماعي.", "en": "Pretend play reflects growing imagination and social understanding."}},
    {"id": "A6", "options": FREQ,
     "text": {"ar": "هل طفلك يستطيع أن يتابع بنظره أينما تنظر؟", "en": "Does your child follow where you're looking?"},
     "domain": {"ar": "متابعة النظر", "en": "Following gaze"},
     "why": {"ar": "متابعة اتجاه نظر الآخرين من أهم مؤشرات الانتباه المشترك.", "en": "Following another person's gaze is a key marker of joint attention."}},
    {"id": "A7", "options": ALWAYS,
     "text": {"ar": "إذا كنت أنت أو أي شخص آخر في الأسرة منزعجًا أو مستاءً بشكل واضح، هل يبدي طفلك رغبته لمواساة المنزعج (بأن يقوم مثلًا بالمسح على شعره أو معانقته)؟",
              "en": "If you or someone else in the family is visibly upset, does your child show signs of wanting to comfort them? (e.g. stroking hair, hugging)"},
     "domain": {"ar": "التعاطف", "en": "Empathy"},
     "why": {"ar": "الاستجابة لمشاعر الآخرين تدل على الوعي العاطفي.", "en": "Responding to others' feelings shows emotional awareness."}},
    {"id": "A8",
     "options": {"ar": ["نموذجية جدًا", "نموذجية", "غير عادية بشكل طفيف (قليل)", "غير عادية جدًا", "لا يتكلم"],
                 "en": ["Very typical", "Quite typical", "Slightly unusual", "Very unusual", "My child doesn't speak"]},
     "text": {"ar": "هل تصف الكلمات الأولى لطفلك على النحو التالي:", "en": "Would you describe your child's first words as:"},
     "domain": {"ar": "الكلمات الأولى", "en": "First words"},
     "why": {"ar": "طريقة ظهور الكلام الأول من مؤشرات نمو اللغة.", "en": "How first words appear is an indicator of language development."}},
    {"id": "A9", "options": FREQ,
     "text": {"ar": "هل يستخدم طفلك الإيماءات البسيطة (مثل يلوّح وداعًا باي-باي)؟", "en": "Does your child use simple gestures? (e.g. wave goodbye)"},
     "domain": {"ar": "الإيماءات", "en": "Gestures"},
     "why": {"ar": "الإيماءات البسيطة وسيلة تواصل غير لفظية أساسية.", "en": "Simple gestures are a basic form of non-verbal communication."}},
    {"id": "A10", "options": FREQ,
     "text": {"ar": "هل يحدّق طفلك إلى اللاشيء وبدون هدف واضح؟", "en": "Does your child stare at nothing with no apparent purpose?"},
     "domain": {"ar": "التحديق في الفراغ", "en": "Staring at nothing"},
     "why": {"ar": "التحديق المتكرر بلا هدف قد يدل على انخفاض التفاعل مع المحيط.", "en": "Frequent purposeless staring may indicate reduced engagement with surroundings."}},
]

FAMILY_LABEL = {"ar": "التاريخ العائلي للتوحد", "en": "Family history of autism"}
ITEM_IDS = [q["id"] for q in QUESTIONS]


def score_item(qid: str, option_index: int) -> int:
    """option_index من 0 (A) إلى 4 (E). يعيد 1 إذا كانت الإجابة نقطة نحو الخطر."""
    if not 0 <= option_index <= 4:
        raise ValueError(qid)
    if qid == "A10":
        return int(option_index <= 2)
    return int(option_index >= 2)


def public_questions(lang: str):
    return [{"id": q["id"], "text": q["text"][lang], "options": q["options"][lang], "domain": q["domain"][lang]} for q in QUESTIONS]
