"""Checks for formal Saudi MSA: letters, e-mails and official text.

Only rules that hold in every organisation are here. Greetings, honorific
ranks and closings differ between templates, so they are not required.

1. Unfilled template placeholders ({{name}}, [اكتب الموضوع هنا], ____).
2. Colloquial words outside quotes (Saudi, shared or other dialects).
3. Hamzat al-wasl written as hamzat al-qat' on common verbal nouns
   (إستلام → استلام, الإلتزام → الالتزام) and a few fixed formal phrases
   (بناءا على → بناءً على, إنشاء الله → إن شاء الله, مساءا → مساءً), and the
   day name الإثنين as a suggestion.
4. Dates: impossible Gregorian dates, Hijri month/day out of range, and a
   year marked with the wrong era (1447م, 2026هـ).

Every rule is a closed list or a strict pattern, with negative tests in
tests/test_formal.py.
"""

from __future__ import annotations

import re
from datetime import date

from .text import ARABIC_WORD, DIACRITICS, TATWEEL, prose
from .validation import Issue, _examples, to_western_digits

# --- 1. Placeholders ---------------------------------------------------------

_AR = "ء-ي"
# A keyword counts only as a whole word: «[الوضع الحالي]» and «[باسم محمد]»
# contain ضع and اسم inside other words and are not placeholders.
_KEY = (
    f"(?:(?<![{_AR}])(?:اكتب|أدخل|ادخل|ضع|اسم|الاسم|التاريخ|الرقم)(?![{_AR}])"
    r"|\b(?:name|date|insert|TBD)\b)"
)
PLACEHOLDER = re.compile(
    r"\{\{[^{}\n]{0,40}\}\}"
    + r"|\[[^\]\n]{0,40}" + _KEY + r"[^\]\n]{0,40}\]"
    + r"|<[^<>\n]{0,40}" + _KEY + r"[^<>\n]{0,40}>"
    + r"|_{4,}"
    + r"|\bX{3,}\b|\bTBD\b",
    re.IGNORECASE,
)

# --- 3. Hamzat al-wasl on verbal nouns ---------------------------------------

# Verbal nouns of measures VII, VIII and X start with hamzat al-wasl; written
# with إ they are always wrong. Each entry: wrong stem -> correct stem.
# Measure IV nouns (إنشاء، إعداد، إصدار، إطلاع) take hamzat al-qat' and are
# NOT listed.
WASL_STEMS = {
    "إستلام": "استلام",
    "إستفسار": "استفسار",
    "إستخدام": "استخدام",
    "إستمرار": "استمرار",
    "إستثمار": "استثمار",
    "إستقبال": "استقبال",
    "إستعداد": "استعداد",
    "إستكمال": "استكمال",
    "إتخاذ": "اتخاذ",
    "إلتزام": "التزام",
    "إجتماع": "اجتماع",
    "إنتهاء": "انتهاء",
    "إعتماد": "اعتماد",
    "إختيار": "اختيار",
    "إقتراح": "اقتراح",
    "إنتقال": "انتقال",
    "إنطلاق": "انطلاق",
    "إرتفاع": "ارتفاع",
    "إنخفاض": "انخفاض",
    "إمتحان": "امتحان",
    "إحتياج": "احتياج",
    "إحتياجات": "احتياجات",
    "إجتماعات": "اجتماعات",
    "إختبار": "اختبار",
    "إتفاقية": "اتفاقية",
    "إتفاق": "اتفاق",
    "إتصال": "اتصال",
    "إستراحة": "استراحة",
    "إستشارة": "استشارة",
    "إستشاري": "استشاري",
    "إستضافة": "استضافة",
    "إستجابة": "استجابة",
    "إستقالة": "استقالة",
    "إستفادة": "استفادة",
    "إستناد": "استناد",
    "إستبيان": "استبيان",
    "إستحقاق": "استحقاق",
    "إستئناف": "استئناف",
    "إستعراض": "استعراض",
    "إستقلال": "استقلال",
    "إجتماعي": "اجتماعي",
    "إجتماعية": "اجتماعية",
    "إجتهاد": "اجتهاد",
    "إقتصاد": "اقتصاد",
    "إقتصادي": "اقتصادي",
    "إقتصادية": "اقتصادية",
    "إقتباس": "اقتباس",
    "إحترام": "احترام",
    "إحتفال": "احتفال",
    "إحتواء": "احتواء",
    "إفتتاح": "افتتاح",
    "إفتراض": "افتراض",
    "إتصالات": "اتصالات",
    "إمتثال": "امتثال",
    "إمتياز": "امتياز",
    "إعتذار": "اعتذار",
    "إعتبار": "اعتبار",
    "إعتراض": "اعتراض",
    "إعتراف": "اعتراف",
    "إرتباط": "ارتباط",
    "إرتقاء": "ارتقاء",
    "إشتراك": "اشتراك",
    "إشتراط": "اشتراط",
    "إختصار": "اختصار",
    "إختصاص": "اختصاص",
    "إبتكار": "ابتكار",
    "إبتداء": "ابتداء",
    "إلتحاق": "التحاق",
    "إلتماس": "التماس",
    "إنتظار": "انتظار",
    "إنتخاب": "انتخاب",
    "إنتخابات": "انتخابات",
    "إنتشار": "انتشار",
    "إنتماء": "انتماء",
    "إنعقاد": "انعقاد",
    "إنضمام": "انضمام",
    "إنضباط": "انضباط",
    "إنطباع": "انطباع",
}
# Not listed: إطلاع (measure IV of أطلع, "informing", is correct) and the
# loanword استراتيجية/إستراتيجية, whose spelling is disputed.
# Attached letters allowed in front of a stem. "لل" covers ل + ال (للإستفسار).
WASL_PREFIXES = ("", "و", "ف", "ب", "ل", "ك", "ال", "وال", "فال", "بال", "كال", "لل", "ولل", "فلل", "وب", "ول", "فب", "فل")

FIXED_PHRASES = {
    "بناءا على": "بناءً على",
    "بناءاً على": "بناءً على",
    "إنشاء الله": "إن شاء الله",
    "انشاء الله": "إن شاء الله",
    "لاكن": "لكن",
    "هاذا": "هذا",
    "هاذه": "هذه",
    "ذالك": "ذلك",
    # Tanween al-fath sits on a final hamza after alef: no second alef.
    "ابتداءا": "ابتداءً",
    "إبتداءا": "ابتداءً",
    "مساءا": "مساءً",
    "سواءا": "سواءً",
    "استثناءا": "استثناءً",
}
# Not listed: بناءا, لقاءا, جزاءا, قضاءا and عطاءا can be duals (لقاءا الفريقين).

# «إنشاءُ اللهِ للكون» (God's creation of ...) is correct MSA; that reading is
# followed by لـ, the typo for «إن شاء الله» is not.
PHRASE_EXCEPT_BEFORE = {
    "إنشاء الله": r"(?!\s+ل)",
    "انشاء الله": r"(?!\s+ل)",
    # The dual in construct: «مساءا الخميس والجمعة».
    "مساءا": r"(?!\s+ال)",
    "استثناءا": r"(?!\s+ال)",
}
# The same reading follows a preposition: «من إنشاء الله تعالى».
_AFTER_PREP = r"(?<!من )(?<!في )(?<!على )(?<!عن )(?<!إلى )"
PHRASE_EXCEPT_AFTER = {"إنشاء الله": _AFTER_PREP, "انشاء الله": _AFTER_PREP}

# The day name is a proper noun and takes hamzat al-qat' (الإثنين) in the King
# Salman Academy and Damascus Academy spelling guides; the number اثنان does
# not. Other style guides write الاثنين, so this is a suggestion ("info").
MONDAY = re.compile(r"(?<![ء-ي])[وفبل]?(?:يوم|يومي|مساء|صباح)\s+الاثنين(?![ء-ي])")

# --- 4. Dates ----------------------------------------------------------------

_D = "[0-9٠-٩]"
DATE = re.compile(
    rf"(?<![0-9٠-٩/])({_D}{{1,4}})/({_D}{{1,2}})/({_D}{{1,4}})(?![0-9٠-٩/])"
    r"\s?(هـ|ه(?![ء-ي])|م(?![ء-ي]))?"
)
YEAR_ERA = re.compile(rf"(?<![0-9٠-٩/])({_D}{{4}})\s?(هـ|م)(?![ء-ي])")


def _clean(word: str) -> str:
    return DIACRITICS.sub("", word.replace(TATWEEL, ""))


def wasl_issues(text: str) -> list[Issue]:
    hits: dict[str, str] = {}
    count = 0
    for m in ARABIC_WORD.finditer(text):
        w = _clean(m.group())
        for stem, fix in WASL_STEMS.items():
            if w.endswith(stem):
                prefix = w[: -len(stem)]
                if prefix in WASL_PREFIXES:
                    # "ال" + إستلام is written "الاستلام"; "لل" + إستفسار is "للاستفسار".
                    count += 1
                    hits.setdefault(w, prefix + fix)
                break
    if not count:
        return []
    examples = [f"{w} → {fix}" for w, fix in list(hits.items())[:5]]
    return [Issue(
        "hamzat_wasl",
        "Hamzat al-wasl written as hamzat al-qat' (إ) on a verbal noun.",
        "warning", count, examples,
    )]


def phrase_issues(text: str) -> list[Issue]:
    plain = DIACRITICS.sub("", text)
    hits = []
    count = 0
    for wrong, right in FIXED_PHRASES.items():
        # An attached و or ف is allowed in front (وانشاء الله).
        head = PHRASE_EXCEPT_AFTER.get(wrong, "")
        tail = PHRASE_EXCEPT_BEFORE.get(wrong, "")
        n = len(re.findall(f"{head}(?<![ء-ي])[وف]?{re.escape(wrong)}(?![ء-ي]){tail}", plain))
        if n:
            count += n
            hits.append(f"{wrong} → {right}")
    if not count:
        return []
    return [Issue("formal_phrase", "Common misspelling in formal writing.", "warning", count, hits[:5])]


def day_name_issues(text: str) -> list[Issue]:
    n = len(MONDAY.findall(DIACRITICS.sub("", text)))
    if not n:
        return []
    return [Issue(
        "day_name", "The day name takes a hamza in the Saudi and Damascus academy guides.",
        "info", n, ["الاثنين → الإثنين"],
    )]


def _int(s: str) -> int:
    return int(to_western_digits(s))


def date_issues(text: str) -> list[Issue]:
    issues: list[Issue] = []
    bad: list[str] = []
    wrong_dates: list[str] = []
    for m in DATE.finditer(text):
        a, b, c, era = m.group(1), m.group(2), m.group(3), m.group(4)
        if len(a) == 4:
            y, mo, d = _int(a), _int(b), _int(c)
        elif len(c) == 4:
            d, mo, y = _int(a), _int(b), _int(c)
        else:
            continue  # two-digit year or unclear order: not assessed
        is_hijri_mark = era in ("هـ", "ه")
        if is_hijri_mark and 1900 <= y <= 2100:
            # No Hijri year this large exists yet (1447 هـ is about 2026 م).
            wrong_dates.append(m.group().strip())
            continue
        hijri_ok = 1 <= mo <= 12 and 1 <= d <= 30
        try:
            date(y, mo, d)
            gregorian_ok = True
        except ValueError:
            gregorian_ok = False
        # Without a marker the calendar is unknown, so either may be meant.
        if is_hijri_mark:
            ok = hijri_ok
        elif era == "م":
            ok = gregorian_ok
        else:
            ok = hijri_ok or gregorian_ok
        if not ok:
            bad.append(m.group().strip())
    if bad:
        issues.append(Issue("invalid_date", "Date that cannot exist.", "error", len(bad), bad[:5]))

    wrong_era = list(wrong_dates)
    for m in YEAR_ERA.finditer(text):
        y, era = _int(m.group(1)), m.group(2)
        # Only a Hijri mark on a Gregorian-range year is certain to be wrong:
        # 1447م or 1453م can be a real Gregorian year (or 1447 metres).
        if era == "هـ" and 1900 <= y <= 2100:
            wrong_era.append(m.group())
    if wrong_era:
        issues.append(Issue(
            "wrong_era",
            "Gregorian-range year marked هـ: Hijri years are around 1447, Gregorian years take م.",
            "error", len(wrong_era), wrong_era[:5],
        ))
    return issues


def check_formal(text: str) -> list[Issue]:
    """All formal-writing checks. Links, e-mails and code are ignored."""
    from .saudi import colloquial_issues

    plain = prose(text)
    issues: list[Issue] = []
    n = len(PLACEHOLDER.findall(plain))
    if n:
        issues.append(Issue(
            "placeholder", "Unfilled template placeholder.", "error", n,
            _examples(PLACEHOLDER, plain, width=0),
        ))
    issues.extend(colloquial_issues(text))
    issues.extend(wasl_issues(plain))
    issues.extend(phrase_issues(plain))
    issues.extend(day_name_issues(plain))
    issues.extend(date_issues(plain))
    return issues
