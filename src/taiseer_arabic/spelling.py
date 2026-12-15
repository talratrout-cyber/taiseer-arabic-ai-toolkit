"""Common Arabic spelling slips (MSA).

Precision first: every rule is a curated word list, not a pattern guess.
A word is listed only if its misspelled form has no common correct meaning of
its own. Examples of words left out on purpose:

- "علي" (the name Ali) is not flagged as a misspelling of "على".
- "لدي", "مبني", "معني" are valid with a final ya (لديّ، مبنيّ، معنيّ).
- "الي" is common informal spelling of "اللي" ("which") in Gulf writing.
- Words genuinely ending in ه (الله، الوجه، التوجيه، المياه) are never flagged,
  because the ta marbuta check only uses listed words, and only their ال forms.
- "مستوي" is a valid adjective ("flat": السطح المستوي).
- "ادني" (اُدْنِي "come near", fem.) and "اخري" (أخِّري "postpone", fem.) are
  valid imperatives; only their definite forms are listed.
- "والى" and "وانه" can be the verbs والى and وانهَ, so they are never flagged.

Lists reviewed for issue #6.

The checks report; they never change the text. Hamza is often dropped in
informal writing, so all findings are severity "info" by default.
"""

from __future__ import annotations

import re

from .text import ARABIC_WORD, DIACRITICS, TATWEEL, is_vowelled
from .validation import Issue

# Missing hamza on alef. Value: the correct form(s).
HAMZA = {
    "الى": "إلى",
    "اذا": "إذا",
    "اذ": "إذ",
    "ان": "أن / إن / آن",
    "انه": "أنه / إنه",
    "انها": "أنها / إنها",
    "او": "أو",
    "اي": "أي",
    "اما": "أما / إما",
    "ايضا": "أيضًا",
    "اكثر": "أكثر",
    "اقل": "أقل",
    "امام": "أمام / إمام",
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

# Final ha written instead of ta marbuta. Definite (ال) forms only: without
# ال, a final ه is usually a valid "his/its" word (سنه "his age", طريقه
# "his way", خدمه "he served him", منطقه "his logic").
TA_MARBUTA = {
    "الشركه": "الشركة",
    "المدينه": "المدينة",
    "الحكومه": "الحكومة",
    "المملكه": "المملكة",
    "السعوديه": "السعودية",
    "العربيه": "العربية",
    "الخدمه": "الخدمة",
    "المجموعه": "المجموعة",
    "الجامعه": "الجامعة",
    "السنه": "السنة",
    "الساعه": "الساعة",
    "الرساله": "الرسالة",
    "الطريقه": "الطريقة",
    "العمليه": "العملية",
    "المنطقه": "المنطقة",
    "اللغه": "اللغة",
    "الوزاره": "الوزارة",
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
    "الاخري": "الأخرى",
    "الأخري": "الأخرى",
    "مستشفي": "مستشفى",
    "المستشفي": "المستشفى",
    "الادني": "الأدنى",
    "الأدني": "الأدنى",
}

RULES = [
    ("spelling_hamza", "Missing hamza", HAMZA),
    ("spelling_ta_marbuta", "Final ه where ة is expected", TA_MARBUTA),
    ("spelling_alef_maqsura", "Final ى / ي confusion", ALEF_MAQSURA),
]

# Attached prefixes tried before lookup. Only و and ف: ب, ل and ك are too
# often the first letter of a word (كانت, بانت, لامس, باول, بلغه). Only
# applied when the remaining word has 3+ letters, so "واو" (the letter waw)
# is never read as و + او.
PREFIXES = ("و", "ف")

WORD = ARABIC_WORD


def _clean(word: str) -> str:
    return DIACRITICS.sub("", word.replace(TATWEEL, ""))


# Words that look like a listed slip but are also correct Arabic.
NEVER_FLAG = {
    "والى",  # والى: verb "he allied with / made successive"
    "وانه",  # وانهَ: imperative "and forbid" (وانهَ عن المنكر)
}


def _lookup(word: str, table: dict[str, str]) -> tuple[str, str] | None:
    if word in NEVER_FLAG:
        return None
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
    # Vowelled words are skipped: the vowels show the intended form.
    words = [_clean(m.group()) for m in WORD.finditer(text) if not is_vowelled(m.group())]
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
