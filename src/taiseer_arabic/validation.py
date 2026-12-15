"""Arabic content validation.

Every check is deterministic and runs offline. Checks report issues; they do
not silently rewrite text. Use :func:`normalize` when you want a cleaned copy.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

# --- Character classes -------------------------------------------------------

ARABIC_LETTERS = re.compile(r"[ء-يٱ-ۓۺ-ۿ]")
LATIN_LETTERS = re.compile(r"[A-Za-z]")
DIACRITICS = re.compile(r"[ً-ْٰ]")
TATWEEL = "ـ"
ARABIC_INDIC_DIGITS = re.compile(r"[٠-٩]")
EXTENDED_INDIC_DIGITS = re.compile(r"[۰-۹]")  # Persian/Urdu forms
WESTERN_DIGITS = re.compile(r"[0-9]")
# Presentation forms usually mean text was copied out of a PDF with shaping
# baked in. Such text breaks search, sorting and text-to-speech.
PRESENTATION_FORMS = re.compile(r"[ﭐ-﷿ﹰ-﻿]")
# Directional and invisible control characters.
BIDI_CONTROLS = re.compile(r"[‎‏‪-‮⁦-⁩]")
ZERO_WIDTH = re.compile(r"[​‌‍⁠]")
# Persian/Urdu letter forms that look like Arabic ones but are different code points.
LOOKALIKES = {
    "ی": "ي",  # Farsi yeh -> Arabic yeh
    "ک": "ك",  # keheh -> kaf
    "ہ": "ه",  # heh goal -> heh
}

ARABIC_WORD = re.compile(r"[ء-يٱ-ۓ]+")


@dataclass
class Issue:
    code: str
    message: str
    severity: str = "warning"  # "error" | "warning" | "info"
    count: int = 1
    examples: list[str] = field(default_factory=list)


@dataclass
class ValidationReport:
    issues: list[Issue]
    arabic_ratio: float

    @property
    def ok(self) -> bool:
        return not any(i.severity == "error" for i in self.issues)

    def as_dict(self) -> dict:
        return {
            "ok": self.ok,
            "arabic_ratio": round(self.arabic_ratio, 3),
            "issues": [i.__dict__ for i in self.issues],
        }


def _examples(pattern: re.Pattern, text: str, width: int = 12, limit: int = 3) -> list[str]:
    out = []
    for m in pattern.finditer(text):
        start, end = max(0, m.start() - width), min(len(text), m.end() + width)
        out.append(text[start:end].replace("\n", " "))
        if len(out) >= limit:
            break
    return out


def arabic_ratio(text: str) -> float:
    """Share of letters in the text that are Arabic letters."""
    arabic = len(ARABIC_LETTERS.findall(text))
    latin = len(LATIN_LETTERS.findall(text))
    total = arabic + latin
    return arabic / total if total else 0.0


def validate_text(
    text: str,
    *,
    expect_arabic: bool = True,
    digits: str = "any",  # "any" | "western" | "arabic-indic"
    allow_diacritics: bool = True,
    spelling: bool = True,
) -> ValidationReport:
    """Run all checks on ``text`` and return a report.

    ``digits`` sets the house style: ``western`` (0-9, common in Saudi
    business and government writing) or ``arabic-indic`` (٠-٩). ``any`` only
    flags documents that mix both. ``spelling`` adds the curated MSA spelling
    checks from :mod:`taiseer_arabic.spelling` (severity "info").
    """
    issues: list[Issue] = []
    ratio = arabic_ratio(text)

    if not text.strip():
        issues.append(Issue("empty", "Text is empty.", "error"))
        return ValidationReport(issues, ratio)

    if expect_arabic and ratio < 0.5:
        issues.append(Issue(
            "low_arabic_ratio",
            f"Only {ratio:.0%} of letters are Arabic; expected Arabic content.",
            "error",
        ))

    n = len(PRESENTATION_FORMS.findall(text))
    if n:
        issues.append(Issue(
            "presentation_forms",
            "Arabic presentation forms found (often text copied from a PDF). "
            "Run normalize() to convert them to standard letters.",
            "error", n, _examples(PRESENTATION_FORMS, text),
        ))

    n = len(BIDI_CONTROLS.findall(text))
    if n:
        issues.append(Issue(
            "bidi_controls",
            "Invisible direction-control characters found; they can reorder "
            "text unexpectedly or hide content.",
            "warning", n,
        ))

    n = len(ZERO_WIDTH.findall(text))
    if n:
        issues.append(Issue("zero_width", "Zero-width characters found.", "warning", n))

    for bad, good in LOOKALIKES.items():
        c = text.count(bad)
        if c:
            issues.append(Issue(
                "lookalike_letter",
                f"U+{ord(bad):04X} looks like Arabic U+{ord(good):04X} but is a "
                "different character; search and matching will fail.",
                "error", c,
            ))

    c = text.count(TATWEEL)
    if c:
        issues.append(Issue(
            "tatweel", "Tatweel (kashida) found; remove it from body text.", "info", c,
        ))

    if not allow_diacritics:
        c = len(DIACRITICS.findall(text))
        if c:
            issues.append(Issue("diacritics", "Diacritics found.", "info", c))

    w = len(WESTERN_DIGITS.findall(text))
    a = len(ARABIC_INDIC_DIGITS.findall(text))
    e = len(EXTENDED_INDIC_DIGITS.findall(text))
    if e:
        issues.append(Issue(
            "persian_digits",
            "Persian/Urdu digits (۰-۹) found; use Arabic-Indic (٠-٩) or Western (0-9).",
            "error", e,
        ))
    if digits == "western" and a:
        issues.append(Issue("digit_style", "Arabic-Indic digits found; house style is Western.", "warning", a))
    elif digits == "arabic-indic" and w:
        issues.append(Issue("digit_style", "Western digits found; house style is Arabic-Indic.", "warning", w))
    elif digits == "any" and w and a:
        issues.append(Issue("mixed_digits", "Both Western and Arabic-Indic digits are used.", "warning", w + a))

    if expect_arabic:
        # Latin punctuation directly after an Arabic word.
        latin_punct = re.compile(r"[ء-ي][ ]?[,;?]")
        c = len(latin_punct.findall(text))
        if c:
            issues.append(Issue(
                "latin_punctuation",
                "Latin , ; ? used after Arabic words; use ، ؛ ؟",
                "warning", c, _examples(latin_punct, text),
            ))

    space_before = re.compile(r"[ء-ي] +[،؛؟!.:]")
    c = len(space_before.findall(text))
    if c:
        issues.append(Issue(
            "space_before_punctuation", "Space before punctuation.", "info", c,
            _examples(space_before, text),
        ))

    c = len(re.findall(r"[^\S\n]{2,}", text))
    if c:
        issues.append(Issue("double_space", "Repeated spaces.", "info", c))

    pairs = {"(": ")", "[": "]", "«": "»", "{": "}"}
    for o, cl in pairs.items():
        if text.count(o) != text.count(cl):
            issues.append(Issue(
                "unbalanced_brackets", f"Unbalanced {o}{cl}.", "warning",
            ))

    # Repeated word, e.g. "في في"
    rep = re.compile(r"\b([ء-ي]{2,})\s+\1\b")
    c = len(rep.findall(text))
    if c:
        issues.append(Issue("repeated_word", "Word repeated twice in a row.", "warning", c, _examples(rep, text)))

    if spelling and expect_arabic:
        from .spelling import check_spelling  # local import: spelling imports this module

        issues.extend(check_spelling(text))

    return ValidationReport(issues, ratio)


def normalize(text: str, *, strip_diacritics: bool = False, strip_tatweel: bool = True) -> str:
    """Return a cleaned copy of ``text``.

    Converts presentation forms to standard letters (NFKC), replaces lookalike
    Persian letters and digits, removes bidi controls and zero-width
    characters, and optionally strips tatweel and diacritics. It does not
    change spelling (hamza, ta marbuta, alef maqsura): those are meaningful.
    """
    out = unicodedata.normalize("NFKC", text) if PRESENTATION_FORMS.search(text) else text
    for bad, good in LOOKALIKES.items():
        out = out.replace(bad, good)
    out = out.translate({0x06F0 + i: 0x0660 + i for i in range(10)})
    out = BIDI_CONTROLS.sub("", out)
    out = ZERO_WIDTH.sub("", out)
    if strip_tatweel:
        out = out.replace(TATWEEL, "")
    if strip_diacritics:
        out = DIACRITICS.sub("", out)
    return out


def to_western_digits(text: str) -> str:
    return text.translate({0x0660 + i: 0x30 + i for i in range(10)} | {0x06F0 + i: 0x30 + i for i in range(10)})


def to_arabic_indic_digits(text: str) -> str:
    return text.translate({0x30 + i: 0x0660 + i for i in range(10)})
