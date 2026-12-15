"""Common Arabic spelling slips (MSA).

Precision first: every rule is a curated word list, not a pattern guess.
A word is listed only if its misspelled form has no common correct meaning of
its own. Examples of words left out on purpose:

- "علي" (the name Ali) is not flagged as a misspelling of "على".
- "لدي", "مبني", "معني" are valid with a final ya (لديّ، مبنيّ، معنيّ).
- "الي" is common informal spelling of "اللي" ("which") in Gulf writing.
- Words genuinely ending in ه (الله، الوجه، التوجيه، المياه) are never flagged,
  because the ta marbuta check only uses listed words.

The checks report; they never change the text. Hamza is often dropped in
informal writing, so all findings are severity "info" by default.
"""

from __future__ import annotations

import re

from .validation import DIACRITICS, TATWEEL, Issue

# Missing hamza on alef. Value: the correct form(s).
HAMZA = {
    "الى": "إلى",
    "اذا": "إذا",
    "اذ": "إذ",
    "ان": "أن / إن",
    "انه": "أنه / إنه",
    "انها": "أنها / إنها",
    "او": "أو",
    "اي": "أي",
    "اما": "أما / إما",
    "ايضا": "أيضًا",
    "اكثر": "أكثر",
    "اقل": "أقل",
    "امام": "أمام",
    "اول": "أول",
    "اخرى": "أخرى",
    "انا": "أنا",
    "انت": "أنت",
    "انتم": "أنتم",
    "اين": "أين",
    "اصبح": "أصبح",
    "اكد": "أكد",
    "اعلن": "أعلن",
    "اسبوع": "أسبوع",
    "الاسبوع": "الأسبوع",
    "اسئلة": "أسئلة",
    "الاسئلة": "الأسئلة",
    "امس": "أمس",
    "الان": "الآن",
}

# Final ha written instead of ta marbuta.
TA_MARBUTA = {
    "شركه": "شركة",
    "الشركه": "الشركة",
    "مدينه": "مدينة",
    "المدينه": "المدينة",
    "حكومه": "حكومة",
    "الحكومه": "الحكومة",
    "المملكه": "المملكة",
    "السعوديه": "السعودية",
    "العربيه": "العربية",
    "خدمه": "خدمة",
    "الخدمه": "الخدمة",
    "مجموعه": "مجموعة",
    "المجموعه": "المجموعة",
    "جامعه": "جامعة",
    "الجامعه": "الجامعة",
    "سنه": "سنة",
    "السنه": "السنة",
    "ساعه": "ساعة",
    "الساعه": "الساعة",
    "رساله": "رسالة",
    "الرساله": "الرسالة",
    "طريقه": "طريقة",
    "الطريقه": "الطريقة",
    "عمليه": "عملية",
    "العمليه": "العملية",
    "منطقه": "منطقة",
    "المنطقه": "المنطقة",
    "لغه": "لغة",
    "اللغه": "اللغة",
    "وزاره": "وزارة",
    "الوزاره": "الوزارة",
    "اداره": "إدارة",
    "الاداره": "الإدارة",
}

# Final alef maqsura / ya confusion.
ALEF_MAQSURA = {
    # ى written for ي
    "فى": "في",
    "الذى": "الذي",
    "التى": "التي",
    "هى": "هي",
    "أى": "أي",
    "لكى": "لكي",
    # ي written for ى
    "حتي": "حتى",
    "متي": "متى",
    "اخري": "أخرى",
    "الاخري": "الأخرى",
    "الأخري": "الأخرى",
    "مستشفي": "مستشفى",
    "المستشفي": "المستشفى",
    "مستوي": "مستوى",
    "المستوي": "المستوى",
    "ادني": "أدنى",
    "الادني": "الأدنى",
    "الأدني": "الأدنى",
}

RULES = [
    ("spelling_hamza", "Missing hamza", HAMZA),
    ("spelling_ta_marbuta", "Final ه where ة is expected", TA_MARBUTA),
    ("spelling_alef_maqsura", "Final ى / ي confusion", ALEF_MAQSURA),
]

# Attached prefixes tried before lookup (longest first). Only applied when
# the remaining word has 3+ letters, so short words like "او" are never
# stripped out of other words ("واو" is the letter waw).
PREFIXES = ("وب", "ول", "فب", "فل", "و", "ف", "ب", "ل", "ك")

WORD = re.compile(r"[ء-يـً-ْٰ]+")


def _clean(word: str) -> str:
    return DIACRITICS.sub("", word.replace(TATWEEL, ""))


def _lookup(word: str, table: dict[str, str]) -> tuple[str, str] | None:
    if word in table:
        return word, table[word]
    # "لل" = ل + ال with the alef dropped: للحكومه -> الحكومه
    if word.startswith("لل") and "ال" + word[2:] in table:
        fixes = table["ال" + word[2:]].split("/")
        return word, " / ".join("لل" + f.strip()[2:] for f in fixes)
    for p in PREFIXES:
        if word.startswith(p) and len(word) - len(p) >= 3:
            base = word[len(p):]
            if base in table:
                fix = " / ".join(p + f.strip() for f in table[base].split("/"))
                return word, fix
    return None


def check_spelling(text: str, *, severity: str = "info", limit: int = 5) -> list[Issue]:
    """Return one Issue per rule that fires, with "wrong → right" examples."""
    words = [_clean(m.group()) for m in WORD.finditer(text)]
    issues = []
    for code, label, table in RULES:
        hits: dict[str, str] = {}
        count = 0
        for w in words:
            found = _lookup(w, table)
            if found:
                count += 1
                hits.setdefault(found[0], found[1])
        if count:
            examples = [f"{w} → {fix}" for w, fix in list(hits.items())[:limit]]
            issues.append(Issue(code, f"{label}.", severity, count, examples))
    return issues
