"""Taiseer Arabic AI Toolkit.

Dependency-free, offline checks for Arabic AI output written for Saudi
readers. Two kinds of Arabic are supported: everyday Saudi Arabic and formal
Saudi MSA. Other dialects are reported as drift, never as a target.

- ``validation``: text checks (hidden characters, PDF presentation forms,
  digits, punctuation) with ``target="saudi"`` or ``target="formal"``.
- ``spelling``: common MSA spelling slips (hamza, ta marbuta, alef maqsura).
- ``formal``: formal writing checks (placeholders, colloquial words,
  hamzat al-wasl, Hijri and Gregorian dates).
- ``saudi``: dialect evidence, phone numbers and riyal formatting.
- ``translationese``: optional formal-writing pattern counts, not verdicts.
- ``sources``: source verification for claims in AI output.
"""

__version__ = "0.2.0"

from .validation import Issue, ValidationReport, validate_text, normalize
from .spelling import check_spelling
from .formal import check_formal
from .translationese import count_translationese_patterns
from .sources import Claim, Source, SourceTier, VerificationReport, verify_claims
from .saudi import (
    DialectProfile,
    dialect_profile,
    format_sar,
    is_saudi_mobile,
    normalize_saudi_mobile,
)

__all__ = [
    "Issue",
    "ValidationReport",
    "validate_text",
    "normalize",
    "check_spelling",
    "check_formal",
    "count_translationese_patterns",
    "Claim",
    "Source",
    "SourceTier",
    "VerificationReport",
    "verify_claims",
    "DialectProfile",
    "dialect_profile",
    "format_sar",
    "is_saudi_mobile",
    "normalize_saudi_mobile",
]
