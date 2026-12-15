"""Taiseer Arabic AI Toolkit.

Reusable, dependency-free tools for checking Arabic AI output:

- ``validation``: Arabic text quality checks (script, digits, punctuation,
  hidden characters, PDF presentation forms, mixed scripts).
- ``sources``: a source-verification framework for claims made in AI output.
- ``saudi``: Saudi Arabic localization helpers (phone numbers, currency,
  number formatting) and a heuristic dialect profiler for evaluation.
"""

from .validation import Issue, ValidationReport, validate_text, normalize
from .spelling import check_spelling
from .sources import Claim, Source, SourceTier, VerificationReport, verify_claims
from .saudi import (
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
    "Claim",
    "Source",
    "SourceTier",
    "VerificationReport",
    "verify_claims",
    "dialect_profile",
    "format_sar",
    "is_saudi_mobile",
    "normalize_saudi_mobile",
]

__version__ = "0.1.0"
