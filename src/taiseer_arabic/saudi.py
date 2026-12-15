"""Saudi Arabic localization and evaluation helpers.

The dialect profiler is a heuristic: it counts well-known marker words. Use it
to flag output that drifts into another dialect (for example Egyptian when the
brief asked for Saudi), not as a dialect classifier. Marker lists are
deliberately short and conservative; contributions with sources are welcome.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .validation import normalize, to_western_digits

# --- Phone numbers -----------------------------------------------------------

_MOBILE = re.compile(r"^(?:\+?966|00966|0)?5\d{8}$")


def normalize_saudi_mobile(number: str) -> str | None:
    """Return a Saudi mobile number in E.164 form (+9665XXXXXXXX), or None."""
    digits = re.sub(r"[\s\-()]", "", to_western_digits(number))
    if not _MOBILE.match(digits):
        return None
    return "+966" + digits[-9:]


def is_saudi_mobile(number: str) -> bool:
    return normalize_saudi_mobile(number) is not None


# --- Currency ----------------------------------------------------------------


def format_sar(amount: float, *, arabic: bool = True, decimals: int = 2, arabic_digits: bool = False) -> str:
    """Format an amount in Saudi riyals.

    ``format_sar(1250.5)`` -> ``"1,250.50 ريال"``; ``arabic=False`` -> ``"SAR 1,250.50"``.
    """
    num = f"{amount:,.{decimals}f}"
    if arabic and arabic_digits:
        num = num.translate({ord(","): "٬", ord("."): "٫"} | {0x30 + i: 0x0660 + i for i in range(10)})
    return f"{num} ريال" if arabic else f"SAR {num}"


# --- Dialect profiling -------------------------------------------------------

# Common Saudi (mainly Najdi/Hijazi everyday) markers. Each is widely used and
# rarely appears in MSA writing. Ambiguous words are left out on purpose:
# "ابي" (also "my father"), "مره" (also "once"), "زين" (also a name),
# "كذا" (also MSA "كذا وكذا").
SAUDI_MARKERS = {
    "وش": "ماذا",
    "ايش": "ماذا",
    "ابغى": "أريد",
    "ابغي": "أريد",
    "الحين": "الآن",
    "وين": "أين",
    "ليش": "لماذا",
    "تكفى": "أرجوك",
    "ابشر": "حاضر / أبشر",
    "يعطيك العافيه": "شكرًا على جهدك",
    "حياك": "أهلًا بك",
    "ماعليه": "لا بأس",
}

# Egyptian markers: their presence in "Saudi" output is a drift signal.
# Left out: "ايه" (also Gulf "yes"), "مش" (also used in Hijazi speech).
EGYPTIAN_MARKERS = {
    "ازاي": "كيف",
    "عايز": "أريد",
    "عاوز": "أريد",
    "دلوقتي": "الآن",
    "كده": "هكذا",
    "بتاع": "الخاص بـ",
    "اوي": "جدًا",
}

# Levantine markers.
LEVANTINE_MARKERS = {
    "شو": "ماذا",
    "هلق": "الآن",
    "كتير": "كثير",
    "بدي": "أريد",
    "منيح": "جيد",
}


def _fold(text: str) -> str:
    """Spelling-insensitive form for marker matching."""
    t = normalize(text, strip_diacritics=True)
    t = re.sub("[أإآ]", "ا", t)
    t = t.replace("ة", "ه").replace("ى", "ي")
    return t


def _count(text: str, markers: dict[str, str]) -> dict[str, int]:
    folded = _fold(text)
    hits = {}
    for m in markers:
        n = len(re.findall(rf"(?<![ء-ي]){re.escape(_fold(m))}(?![ء-ي])", folded))
        if n:
            hits[m] = n
    return hits


@dataclass
class DialectProfile:
    saudi: dict[str, int]
    egyptian: dict[str, int]
    levantine: dict[str, int]

    @property
    def leaning(self) -> str:
        scores = {
            "saudi": sum(self.saudi.values()),
            "egyptian": sum(self.egyptian.values()),
            "levantine": sum(self.levantine.values()),
        }
        top = max(scores, key=scores.get)
        if scores[top] == 0:
            return "msa_or_unknown"
        if list(scores.values()).count(scores[top]) > 1:
            return "mixed"
        return top

    def as_dict(self) -> dict:
        return {
            "leaning": self.leaning,
            "saudi_markers": self.saudi,
            "egyptian_markers": self.egyptian,
            "levantine_markers": self.levantine,
        }


def dialect_profile(text: str) -> DialectProfile:
    return DialectProfile(
        _count(text, SAUDI_MARKERS),
        _count(text, EGYPTIAN_MARKERS),
        _count(text, LEVANTINE_MARKERS),
    )
