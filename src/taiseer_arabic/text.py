"""Shared text primitives: character classes, protected spans, quotes.

Every module uses these, so "an Arabic word", "a URL" or "quoted speech"
means the same thing everywhere.
"""

from __future__ import annotations

import re

# Arabic base letters (no tatweel, no diacritics), including ٱ and extended letters.
ARABIC_LETTER = "ء-غف-يٱ-ۓۺ-ۼ"
ARABIC_LETTERS = re.compile(f"[{ARABIC_LETTER}]")
DIACRITICS = re.compile("[ً-ْٰ]")
TATWEEL = "ـ"

# A word: Arabic letters with optional tatweel and diacritics inside it.
ARABIC_WORD = re.compile(f"[{ARABIC_LETTER}][{ARABIC_LETTER}ـً-ْٰ]*")
# A word made only of Latin letters (brand names, product names, English terms).
LATIN_WORD = re.compile(r"[A-Za-z][A-Za-z'’\-]*")

# Spans that are not prose: links, e-mail addresses, inline code.
# A link stops before closing brackets, quotes and trailing punctuation, so
# "(https://example.org)." keeps its ")" and "." outside the link.
_URL_BODY = r"[^\s()<>«»\"\[\]]*[^\s()<>«»\"\[\].,;:!?،؛؟']"
PROTECTED = re.compile(
    r"https?://" + _URL_BODY
    + r"|www\." + _URL_BODY
    + r"|[\w.+\-]+@[\w\-]+(?:\.[\w\-]+)+"
    + r"|`[^`\n]*`",
    re.IGNORECASE,
)

# Quoted speech: «...», “...”, "...". Dialect inside quotes belongs to the
# person quoted, not to the writer.
# «» and “” quotes may span lines; straight quotes stay on one line.
QUOTED = re.compile(r"«[^«»]{0,2000}»|“[^“”]{0,2000}”|\"[^\"\n]*\"")

# The Hijri era suffix "هـ" after a year or date (١٤٤٧هـ, 1447 هـ, ١٤٤٧/٠٥/٠١هـ).
# Its tatweel is standard notation, not decorative elongation.
HIJRI_SUFFIX = re.compile("(?<=[0-9٠-٩])\\s?هـ(?![ء-ي])")


# Mask character for removed spans: a private-use code point that is not a
# letter, digit, space or punctuation, so no check can match it.
MASK = "\uE000"


# Short vowels, shadda and sukun (not tanween). A word written with them shows
# the form the writer chose (اُدْنِي، انْهَ، كَدِّهِ), so word-list checks leave it alone.
VOWELLED = re.compile("[\u064E-\u0652]")


def is_vowelled(word: str) -> bool:
    return VOWELLED.search(word) is not None


def blank(text: str, pattern: re.Pattern) -> str:
    """Replace every match of ``pattern`` with mask characters, keeping offsets."""
    return pattern.sub(lambda m: MASK * len(m.group()), text)


def prose(text: str, *, drop_quotes: bool = False) -> str:
    """The text with protected spans (and optionally quotes) blanked out."""
    out = blank(text, PROTECTED)
    if drop_quotes:
        out = blank(out, QUOTED)
    return out


def strip_bom(text: str) -> str:
    """Remove a single leading byte-order mark (common in Windows files)."""
    return text[1:] if text.startswith("﻿") else text
