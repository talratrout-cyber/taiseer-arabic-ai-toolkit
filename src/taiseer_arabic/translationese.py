"""Count selected surface patterns in formal Arabic for editorial review."""

from __future__ import annotations

import re
import unicodedata

from .text import DIACRITICS, TATWEEL, prose

_SPACE = r"[ \t\u00a0\u202f]+"

# An explicit list keeps this a phrase counter, not a guess at parts of speech.
_PATTERNS = {
    "yatimm_verbal_noun": re.compile(
        rf"(?<!\w)يتم{_SPACE}(?:إرسال|استلام|إرفاق)(?!\w)"
    ),
    "in_addition_to_that": re.compile(
        rf"(?<!\w)بالإضافة{_SPACE}إلى{_SPACE}ذلك(?!\w)"
    ),
}


def count_translationese_patterns(text: str) -> dict[str, int]:
    """Return occurrence counts, including zeros, for the documented patterns.

    Inline code, links, emails and quoted speech are ignored. A match is not
    a language error or evidence of translation; context is for the reviewer.
    """
    plain = unicodedata.normalize("NFC", prose(text, drop_quotes=True))
    plain = DIACRITICS.sub("", plain).replace(TATWEEL, "")
    return {
        name: sum(1 for _ in pattern.finditer(plain))
        for name, pattern in _PATTERNS.items()
    }
