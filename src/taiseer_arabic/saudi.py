"""Saudi Arabic localization helpers and dialect checks.

The toolkit supports two kinds of Arabic: everyday Saudi Arabic and formal
Saudi MSA. Other dialects are never a supported style; their words are
reported only as drift.

The dialect profiler is a heuristic: it counts well-known marker words. It
reports evidence, it is not a dialect classifier. Marker lists are short and
conservative on purpose; every entry was reviewed for false alarms against
correct MSA (issue #6 and the v0.2 review). Text inside quotes is ignored,
because quoted speech belongs to the person quoted.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal, localcontext

from .text import ARABIC_WORD, MASK, QUOTED, is_vowelled, prose
from .validation import Issue, normalize, to_western_digits

# --- Phone numbers -----------------------------------------------------------

_MOBILE = re.compile(r"(?:\+966|00966|966|0)?5[0-9]{8}")


def normalize_saudi_mobile(number: str) -> str | None:
    """Return a Saudi mobile number in E.164 form (+9665XXXXXXXX), or None.

    Checks the structure only (country code, leading 5, nine digits); it does
    not check that the number is in service. Arabic-Indic digits are accepted.
    """
    digits = re.sub(r"[\s\-()]", "", to_western_digits(number))
    if not _MOBILE.fullmatch(digits):
        return None
    return "+966" + digits[-9:]


def is_saudi_mobile(number: str) -> bool:
    return normalize_saudi_mobile(number) is not None


# --- Currency ----------------------------------------------------------------

SAR_STYLES = ("ريال", "ر.س", "ريال سعودي", "SAR")


def format_sar(
    amount: float | int | Decimal | str,
    *,
    arabic: bool = True,
    decimals: int = 2,
    arabic_digits: bool = False,
    style: str | None = None,
) -> str:
    """Format an amount in Saudi riyals, rounding half up.

    ``format_sar(1250.5)`` -> ``"1,250.50 ريال"``;
    ``format_sar(1250.5, style="ر.س")`` -> ``"1,250.50 ر.س"``;
    ``format_sar(1250.5, arabic=False)`` -> ``"SAR 1,250.50"``.
    Pass a ``Decimal`` or a string for exact money values. This is a unit
    label for invoices and tables; it does not build an Arabic number phrase.
    """
    if not isinstance(decimals, int) or not 0 <= decimals <= 6:
        raise ValueError("decimals must be an integer from 0 to 6")
    value = Decimal(str(amount)) if not isinstance(amount, Decimal) else amount
    if not value.is_finite() or (isinstance(amount, float) and not math.isfinite(amount)):
        raise ValueError("amount must be a finite number")
    style = style or ("ريال" if arabic else "SAR")
    if style not in SAR_STYLES:
        raise ValueError(f"style must be one of {SAR_STYLES}")
    quant = Decimal(1).scaleb(-decimals)
    with localcontext() as ctx:
        ctx.prec = max(28, value.adjusted() + decimals + 2)  # room for any amount
        num = f"{value.quantize(quant, rounding=ROUND_HALF_UP):,.{decimals}f}"
    if style != "SAR" and arabic_digits:
        num = num.translate({ord(","): "٬", ord("."): "٫"} | {0x30 + i: 0x0660 + i for i in range(10)})
    return f"SAR {num}" if style == "SAR" else f"{num} {style}"


# --- Dialect markers ---------------------------------------------------------

# Everyday Saudi markers (Najdi, Hijazi and widely used white Saudi). Each is
# common in Saudi speech and rare in MSA writing. Left out on purpose, because
# they are also correct MSA or have another common meaning:
#   الحين (منذ ذلك الحين)، أبشر (MSA; also a government platform)، حياك (حياك الله)
#   أبغي (MSA verb)، تكفى (passive تُكفى)، ابي (my father)، مره (once)، زين (a name)
#   كذا (كذا وكذا)، ترى، طيب، بكرة، الصبح، ما فيه
# Some of these are matched by position instead: see SHARED_CONTEXT.
SAUDI_MARKERS = {
    "وش": "ماذا (Najdi)",
    "ابغى": "أريد",
    "هالحين": "الآن",
    "للحين": "حتى الآن",
    "دحين": "الآن (Hijazi)",
    "ماعليه": "لا بأس",
    "مدري": "لا أدري",
    "يمديك": "هل تستطيع",
    "وشلون": "كيف (Najdi)",
    "منهو": "من هو (Najdi)",
    "لاهنت": "شكرًا لك",
    "السموحه": "عذرًا",
    "هادا": "هذا (Hijazi)",
}

# Words that are not Saudi. In Saudi or formal text they are drift.
# Left out: ايه (also Gulf "yes"), مش, فين and كده (also Hijazi), اوي (MSA أُوي),
# مشان (also a family name), هلأ (folds to هلا, a Gulf greeting), هون (MSA هَوْن).
FOREIGN_MARKERS = {
    "egyptian": {
        "ازاي": "كيف",
        "ازيك": "كيف حالك",
        "عايز": "أريد",
        "عايزه": "أريد (مؤنث)",
        "عاوز": "أريد",
        "دلوقتي": "الآن",
        "النهارده": "اليوم",
        "امبارح": "أمس",
        "مفيش": "لا يوجد",
        "مافيش": "لا يوجد",
        "بتاع": "الخاص بـ",
        "بتاعي": "الخاص بي",
        "بتاعك": "الخاص بك",
        "بتاعه": "الخاص به",
        "بتاعها": "الخاص بها",
        "بتاعنا": "الخاص بنا",
        "بتاعهم": "الخاص بهم",
        "بتاعت": "الخاصة بـ",
        "بتاعتي": "الخاصة بي",
        "بتاعتك": "الخاصة بك",
        "بتاعتنا": "الخاصة بنا",
        # Future هـ on verbs with no MSA reading. هيجي is left out (MSA هيّجي).
        "هيكون": "سيكون",
        "هتكون": "ستكون",
        "هيوصل": "سيصل",
        "هتوصل": "ستصل",
        "هيعمل": "سيعمل",
        "هنعمل": "سنعمل",
        "هتلاقي": "ستجد",
    },
    "levantine": {
        "شو": "ماذا",
        "هلق": "الآن",
        "بدي": "أريد",
        "منيح": "جيد",
        "هيك": "هكذا",
        "منشان": "من أجل",
        "هيدا": "هذا",
    },
}

# Kept for backward compatibility with v0.1 code.
EGYPTIAN_MARKERS = FOREIGN_MARKERS["egyptian"]
LEVANTINE_MARKERS = FOREIGN_MARKERS["levantine"]

# Colloquial words used in Saudi speech and in other dialects. They are fine
# in everyday Saudi text, say nothing about which dialect it is, and are out
# of place in formal writing.
SHARED_MARKERS = {
    "وين": "Saudi, Gulf, Levantine, Iraqi",
    "ليش": "Saudi, Gulf, Levantine, Iraqi",
    "ايش": "Hijazi, Levantine, Iraqi, Yemeni",
    "يعطيك العافيه": "Saudi, Gulf, Levantine",
    "كده": "Hijazi, Egyptian",
    "كتير": "Hijazi, Levantine, Egyptian",
    "عشان": "Saudi, Gulf, Egyptian",
    "علشان": "Hijazi, Egyptian",
    "برضو": "Hijazi, Egyptian",
    "لسه": "Hijazi, Egyptian",
    "مش": "Hijazi, Egyptian, Levantine",
}

# Words that are colloquial only in some positions, and correct MSA in others
# (بدك المواقع "by demolishing", منذ ذلك الحين, بكرة القدم, وكذا, ترى الوزارة أن).
# Each pattern matches the colloquial position only and names the word in the
# group "w". Text is folded for hamza, but ة and ه stay apart here: بكره
# ("with dislike") is not بكرة. Still left out, because no short pattern is
# safe: وايد (also وأيد), أوي (أُوي), رح (imperative), زين (a name), أبشر.
_B, _E = "(?<![ء-ي])", "(?![ء-ي])"
_BADD = "(?P<w>بد(?:ك|كم|نا|هم|ها))"
FOREIGN_CONTEXT = {
    "levantine": [
        rf"{_B}(?:شو|ايش|وش|اذا|وين|كم|ليش|انت)\s+{_BADD}{_E}",
        rf"{_B}{_BADD}\s+(?:تروح|تجي|تعرف|تسوي|تشوف|تاخذ|تاكل|تشرب|تعمل|نروح|نعرف|نشوف|نعمل|شي){_E}",
        rf"{_B}{_BADD}\s*؟",
        rf"{_B}لو\s+(?P<w>بدك|بدكم){_E}",  # not لو بدنا ("if a body ...")
    ],
}
SHARED_CONTEXT = [
    # Not after ذلك, بين, في ... and not before والآخر, والحين or a definite adjective.
    rf"{_B}(?P<w>الحين){_E}(?!\s+(?:و?ال|و[اآ]خر))",
    rf"{_B}(?P<w>بكرة)\s+(?:الصبح|الظهر|العصر|الساعة){_E}",
    rf"{_B}(?:موعدنا|نلتقي|اليوم\s+او)\s+(?P<w>بكرة){_E}(?!\s+ال)",
    r"(?:^|[.!؟\n])[^\S\n]*(?P<w>طيب)\s*[،,]",
    rf"{_B}(?:زي|عشان|علشان|ليش|ليه)\s+(?P<w>كذا){_E}(?!\s+وكذا)",
    rf"{_B}(?P<w>ترى)\s+(?:لازم|مو|مب|الحين){_E}",
    rf"(?<!هاكلبيري )(?<!هكلبيري ){_B}[وف]?(?P<w>فين){_E}",
]
_BEFORE_HIN = re.compile(
    rf"{_B}(?:[وفبل]|كذ)?(?:ذلك|هذا|ذاك|بين|في|من|الى|حتى|منذ|بعد|قبل|نفس|[اآ]ن|حان|كل|طوال|هو|كان|ياتي|يحين|يحن)\s+$"
)


def _fold_hamza(text: str) -> str:
    """Remove diacritics and hamza on alef (أ إ); keep everything else."""
    return re.sub("[أإ]", "ا", normalize(text, strip_diacritics=True))


def _fold(text: str) -> str:
    """Spelling-insensitive form for marker matching.

    Removes diacritics and hamza on alef (أ إ), and treats ة as ه. It keeps
    ى/ي and آ apart: folding them turned MSA words into markers
    (تكفي, أوى, بدى, آوي).
    """
    return _fold_hamza(text).replace("ة", "ه")


def _count(folded: str, markers: dict[str, str]) -> dict[str, int]:
    hits = {}
    for m in markers:
        # Optional و/ف prefix (وابغى، فدحين) on markers of 3+ letters; two-letter
        # markers take none (فشو is the MSA noun "spread"). No other letter may touch.
        key = _fold(m)
        prefix = "[وف]?" if len(key.replace(" ", "")) >= 3 else ""
        pattern = f"(?<![ء-ي]){prefix}{re.escape(key)}(?![ء-ي])"
        n = len(re.findall(pattern, folded))
        if n:
            hits[m] = n
    return hits


def _count_context(text: str, patterns: list[str]) -> dict[str, int]:
    """Count words that are colloquial only in the positions ``patterns`` give."""
    found: dict[int, str] = {}  # by position, so two patterns never count one word twice
    for pattern in patterns:
        for m in re.finditer(pattern, text):
            word, start = m.group("w"), m.start("w")
            if word == "الحين" and _BEFORE_HIN.search(text[max(0, start - 20):start]):
                continue
            found[start] = word
    hits: dict[str, int] = {}
    for word in found.values():
        hits[word] = hits.get(word, 0) + 1
    return hits


@dataclass
class DialectProfile:
    """Marker evidence for one text. Quoted speech is not counted."""

    saudi: dict[str, int]
    drift: dict[str, dict[str, int]]
    shared: dict[str, int]
    quoted_ignored: int = 0
    egyptian: dict[str, int] = field(init=False)
    levantine: dict[str, int] = field(init=False)

    def __post_init__(self):
        self.egyptian = self.drift.get("egyptian", {})
        self.levantine = self.drift.get("levantine", {})

    @property
    def has_drift(self) -> bool:
        return any(self.drift.values())

    @property
    def verdict(self) -> str:
        """One of: ``non_saudi_drift``, ``saudi``, ``colloquial``, ``no_dialect_markers``.

        Drift wins over Saudi evidence: Saudi words never hide foreign ones.
        ``colloquial`` means only words shared by several dialects were found.
        """
        if self.has_drift:
            return "non_saudi_drift"
        if self.saudi:
            return "saudi"
        if self.shared:
            return "colloquial"
        return "no_dialect_markers"

    leaning = verdict  # v0.1 name

    def as_dict(self) -> dict:
        return {
            "verdict": self.verdict,
            "saudi_markers": self.saudi,
            "drift_markers": {k: v for k, v in self.drift.items() if v},
            "shared_markers": self.shared,
            "quoted_spans_ignored": self.quoted_ignored,
        }


def dialect_profile(text: str, *, include_quotes: bool = False) -> DialectProfile:
    """Count Saudi, foreign and shared dialect markers in ``text``.

    Quoted speech («...», “...”, "...") and links are ignored unless
    ``include_quotes`` is true.
    """
    quoted = 0 if include_quotes else len(QUOTED.findall(text))
    plain = prose(text, drop_quotes=not include_quotes)
    # Vowelled words are classical or MSA forms (أَبْغَى، كَدِّهِ), not dialect.
    plain = ARABIC_WORD.sub(lambda m: MASK * len(m.group()) if is_vowelled(m.group()) else m.group(), plain)
    folded, half = _fold(plain), _fold_hamza(plain)
    return DialectProfile(
        saudi=_count(folded, SAUDI_MARKERS),
        drift={
            k: _count(folded, v) | _count_context(half, FOREIGN_CONTEXT.get(k, []))
            for k, v in FOREIGN_MARKERS.items()
        },
        shared=_count(folded, SHARED_MARKERS) | _count_context(half, SHARED_CONTEXT),
        quoted_ignored=quoted,
    )


def drift_issues(text: str) -> list[Issue]:
    """Issues for ``target="saudi"``: non-Saudi dialect words outside quotes."""
    p = dialect_profile(text)
    issues = []
    for origin, hits in p.drift.items():
        if hits:
            words = ", ".join(sorted(hits))
            issues.append(Issue(
                "dialect_drift",
                f"Non-Saudi ({origin}) words in Saudi text: {words}.",
                "warning", sum(hits.values()), sorted(hits),
            ))
    return issues


def colloquial_issues(text: str) -> list[Issue]:
    """Issues for ``target="formal"``: any colloquial word outside quotes."""
    p = dialect_profile(text)
    words = dict(p.saudi)
    words.update(p.shared)
    for hits in p.drift.values():
        words.update(hits)
    if not words:
        return []
    return [Issue(
        "colloquial_in_formal",
        "Colloquial words in formal text (outside quotes): " + ", ".join(sorted(words)) + ".",
        "warning", sum(words.values()), sorted(words),
    )]
