"""Arabic content validation.

Every check is deterministic and runs offline. Checks report issues; they do
not silently rewrite text. Use :func:`normalize` when you want a cleaned copy.

Two targets are supported, matching the two kinds of Arabic this toolkit is
for:

- ``target="saudi"``: everyday Saudi Arabic. Saudi words are accepted;
  words from other dialects are reported as drift; MSA spelling suggestions
  are off.
- ``target="formal"``: formal Saudi MSA (letters, e-mails, official text).
  Any colloquial word outside quotes is reported; spelling and formal
  writing checks are on.

Without a target, the technical checks and the MSA spelling suggestions run,
as in earlier versions.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

from .text import (
    ARABIC_LETTERS, ARABIC_WORD, DIACRITICS, HIJRI_SUFFIX, LATIN_WORD, TATWEEL,
    blank, prose, strip_bom,
)

TARGETS = (None, "saudi", "formal")
DIGIT_STYLES = ("any", "western", "arabic-indic")

ARABIC_INDIC_DIGITS = re.compile("[٠-٩]")
EXTENDED_INDIC_DIGITS = re.compile("[۰-۹]")  # Persian/Urdu forms
WESTERN_DIGITS = re.compile(r"[0-9]")
# Presentation forms usually mean text was copied out of a PDF with shaping
# baked in. Such text breaks search, sorting and text-to-speech. The range
# stops at U+FEFC: U+FEFF is the byte-order mark, not a letter form.
PRESENTATION_FORMS = re.compile("[ﭐ-﷿ﹰ-ﻼ]")
# Directional and invisible control characters.
BIDI_CONTROLS = re.compile("[‎‏‪-‮⁦-⁩]")
ZERO_WIDTH = re.compile("[​‌‍⁠﻿]")
# Persian/Urdu letter forms that look like Arabic ones but are different code points.
LOOKALIKES = {
    "ی": "ي",  # Farsi yeh -> Arabic yeh
    "ک": "ك",  # keheh -> kaf
    "ہ": "ه",  # heh goal -> heh
}
# A list label at the start of a line: «أ)», «1)», «١)». Not an open bracket.
LIST_LABEL = re.compile("(?m)^[^\\S\\n]*(?:[0-9٠-٩]{1,3}|[ء-ي])\\)")
# Repeated words worth a warning: function words doubled by accident.
# Emphatic repetition (لا لا، نعم نعم، شكرًا شكرًا) is normal Arabic and is not flagged.
ACCIDENTAL_REPEATS = (
    "إلى", "الى", "على", "في", "عن", "التي", "الذي", "مع", "هذا", "هذه",
    "ذلك", "تلك", "قد",
)
# Left out: من (مَن مِن الطلاب حضر؟) and ما, which can repeat correctly.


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
    target: str | None = None

    @property
    def ok(self) -> bool:
        return not any(i.severity == "error" for i in self.issues)

    def as_dict(self) -> dict:
        return {
            "ok": self.ok,
            "target": self.target,
            "arabic_ratio": round(self.arabic_ratio, 3),
            "issues": [i.__dict__ for i in self.issues],
        }


def _examples(pattern: re.Pattern, text: str, width: int = 12, limit: int = 3) -> list[str]:
    out = []
    for m in pattern.finditer(text):
        start, end = max(0, m.start() - width), min(len(text), m.end() + width)
        out.append(text[start:end].replace("\n", " ").strip())
        if len(out) >= limit:
            break
    return out


def arabic_ratio(text: str) -> float:
    """Share of words that are Arabic, among Arabic and Latin words.

    Links, e-mail addresses and inline code are ignored, so a URL or an
    address does not make an Arabic letter look foreign. Brand names in Latin
    letters count as Latin words. Returns 0.0 when there are no words.
    """
    p = prose(strip_bom(text))
    arabic = len(ARABIC_WORD.findall(p))
    latin = len(LATIN_WORD.findall(p))
    total = arabic + latin
    return arabic / total if total else 0.0


def _decorative_tatweel(text: str) -> int:
    return text.count(TATWEEL) - len(HIJRI_SUFFIX.findall(text))


def validate_text(
    text: str,
    *,
    target: str | None = None,
    expect_arabic: bool = True,
    digits: str = "any",
    allow_diacritics: bool = True,
    spelling: bool | None = None,
) -> ValidationReport:
    """Run all checks on ``text`` and return a report.

    ``target`` is ``None``, ``"saudi"`` or ``"formal"`` (see the module
    docstring). ``digits`` sets the house style: ``western`` (0-9),
    ``arabic-indic`` (٠-٩, which the King Salman Academy guide recommends for
    official letters) or ``any``, which only flags documents that mix both. ``spelling`` turns the
    MSA spelling suggestions on or off; by default they run for ``None`` and
    ``"formal"`` and not for ``"saudi"``.
    """
    if target not in TARGETS:
        raise ValueError(f"target must be one of {TARGETS}, got {target!r}")
    if digits not in DIGIT_STYLES:
        raise ValueError(f"digits must be one of {DIGIT_STYLES}, got {digits!r}")
    if spelling is None:
        spelling = target != "saudi"

    issues: list[Issue] = []
    body = strip_bom(text)
    ratio = arabic_ratio(body)
    plain = prose(body)  # links, e-mails and code blanked out

    if not body.strip():
        issues.append(Issue("empty", "Text is empty.", "error"))
        return ValidationReport(issues, ratio, target)

    if expect_arabic:
        if not ARABIC_LETTERS.search(plain):
            issues.append(Issue("no_arabic", "No Arabic text found; expected Arabic content.", "error"))
        elif ratio < 0.3:
            issues.append(Issue(
                "low_arabic_ratio",
                f"Only {ratio:.0%} of words are Arabic; expected Arabic content.",
                "warning",
            ))

    n = len(PRESENTATION_FORMS.findall(body))
    if n:
        issues.append(Issue(
            "presentation_forms",
            "Arabic presentation forms found (often text copied from a PDF). "
            "Run normalize() to convert them to standard letters.",
            "error", n, _examples(PRESENTATION_FORMS, body),
        ))

    n = len(BIDI_CONTROLS.findall(body))
    if n:
        issues.append(Issue(
            "bidi_controls",
            "Invisible direction-control characters found; they can reorder "
            "text unexpectedly or hide content.",
            "warning", n,
        ))

    n = len(ZERO_WIDTH.findall(body))
    if n:
        issues.append(Issue("zero_width", "Zero-width or invisible format characters found.", "warning", n))

    for bad, good in LOOKALIKES.items():
        c = plain.count(bad)
        if c:
            issues.append(Issue(
                "lookalike_letter",
                f"U+{ord(bad):04X} looks like Arabic U+{ord(good):04X} but is a "
                "different character; search and matching will fail.",
                "error", c,
            ))

    c = _decorative_tatweel(body)
    if c > 0:
        issues.append(Issue(
            "tatweel",
            "Tatweel (kashida) found in body text; remove it. The Hijri suffix هـ is not counted.",
            "info", c,
        ))

    if not allow_diacritics:
        c = len(DIACRITICS.findall(body))
        if c:
            issues.append(Issue("diacritics", "Diacritics found.", "info", c))

    w = len(WESTERN_DIGITS.findall(plain))
    a = len(ARABIC_INDIC_DIGITS.findall(plain))
    e = len(EXTENDED_INDIC_DIGITS.findall(plain))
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
        # Latin punctuation directly after an Arabic word (links and e-mails excluded).
        latin_punct = re.compile("[ء-ي][ ]?[,;?]")
        c = len(latin_punct.findall(plain))
        if c:
            issues.append(Issue(
                "latin_punctuation",
                "Latin , ; ? used after Arabic words; use ، ؛ ؟",
                "warning", c, _examples(latin_punct, plain),
            ))

    space_before = re.compile("[ء-ي] +(?:[،؛؟!:]|\\.(?!\\.))")
    c = len(space_before.findall(plain))
    if c:
        issues.append(Issue(
            "space_before_punctuation", "Space before punctuation.", "info", c,
            _examples(space_before, plain),
        ))

    c = len(re.findall(r"(?<=\S)[^\S\n]{2,}(?=\S)", plain))
    if c:
        issues.append(Issue("double_space", "Repeated spaces between words.", "info", c))

    brackets = blank(plain, LIST_LABEL)
    for o, cl in {"(": ")", "[": "]", "«": "»", "{": "}"}.items():
        if brackets.count(o) != brackets.count(cl):
            issues.append(Issue("unbalanced_brackets", f"Unbalanced {o}{cl}.", "warning"))

    words = "|".join(map(re.escape, ACCIDENTAL_REPEATS))
    rep = re.compile(f"(?<![ء-ي])({words})[^\\S\\n]+\\1(?![ء-ي])")
    c = len(rep.findall(plain))
    if c:
        issues.append(Issue("repeated_word", "Word repeated by accident.", "warning", c, _examples(rep, plain)))

    if spelling and expect_arabic:
        from .spelling import check_spelling  # local import: spelling imports this module

        issues.extend(check_spelling(plain))

    if target == "saudi":
        from .saudi import drift_issues

        issues.extend(drift_issues(body))
    elif target == "formal":
        from .formal import check_formal

        issues.extend(check_formal(body))

    return ValidationReport(issues, ratio, target)


def _keep_hijri(text: str, transform) -> str:
    """Apply ``transform`` to the text but keep every Hijri suffix هـ intact."""
    parts, last = [], 0
    for m in HIJRI_SUFFIX.finditer(text):
        parts.append(transform(text[last:m.start()]))
        parts.append(m.group())
        last = m.end()
    parts.append(transform(text[last:]))
    return "".join(parts)


def normalize(text: str, *, strip_diacritics: bool = False, strip_tatweel: bool = True) -> str:
    """Return a cleaned copy of ``text``.

    Converts Arabic presentation forms to standard letters (only those
    characters, so م² and other notation are untouched), replaces lookalike
    Persian letters and digits, removes a leading byte-order mark, bidi
    controls and zero-width characters, and optionally strips tatweel and
    diacritics. The Hijri suffix هـ is kept. Spelling (hamza, ta marbuta,
    alef maqsura) is never changed: it is meaningful.
    """
    out = PRESENTATION_FORMS.sub(lambda m: unicodedata.normalize("NFKC", m.group()), strip_bom(text))
    for bad, good in LOOKALIKES.items():
        out = out.replace(bad, good)
    out = out.translate({0x06F0 + i: 0x0660 + i for i in range(10)})
    out = BIDI_CONTROLS.sub("", out)
    out = ZERO_WIDTH.sub("", out)
    if strip_tatweel:
        out = _keep_hijri(out, lambda s: s.replace(TATWEEL, ""))
    if strip_diacritics:
        out = DIACRITICS.sub("", out)
    return out


def to_western_digits(text: str) -> str:
    return text.translate({0x0660 + i: 0x30 + i for i in range(10)} | {0x06F0 + i: 0x30 + i for i in range(10)})


def to_arabic_indic_digits(text: str) -> str:
    return text.translate({0x30 + i: 0x0660 + i for i in range(10)} | {0x06F0 + i: 0x0660 + i for i in range(10)})
