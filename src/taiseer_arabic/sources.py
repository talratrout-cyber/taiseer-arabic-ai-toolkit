"""Source-verification framework for claims in AI output.

The framework is offline: you supply each claim, the sources cited for it and
the source text you have. Each source is judged on its own first:

- it has an http(s) URL,
- its tier (how much weight it can carry) meets the claim's ``min_tier``,
- it is not dated in the future and, if ``max_age_days`` is set, is recent.

Only sources that pass all three ("eligible sources") can supply evidence:

- every number in the claim (with its % sign) must appear in one eligible
  source's text;
- a quote must appear in one eligible source's text, word for word
  (``quote_match="exact"``) or ignoring diacritics (``"loose"``).

Statuses:

- ``supported``: the numbers and/or quote were found in an eligible source.
- ``needs_review``: eligible source text exists, but the claim has nothing a
  string check can confirm (no number, no quote). A person must read it.
- ``insufficient_evidence``: no eligible source with text was supplied.
- ``weak``: sources were cited, but none is eligible (tier, date or URL).
- ``unsupported``: no source, or a number or quote is missing from the
  eligible sources' text.

It never decides whether a claim is true. String matching cannot see
negation or context, so a person reviews every result that matters.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation
from enum import IntEnum
from urllib.parse import urlparse

from .validation import normalize, to_western_digits

STATUSES = ("supported", "needs_review", "insufficient_evidence", "weak", "unsupported")


class SourceTier(IntEnum):
    """Higher is stronger."""

    UNKNOWN = 0
    SECONDARY = 1      # news outlets, blogs, encyclopedias, social media
    INSTITUTIONAL = 2  # universities and organisations you list explicitly
    PRIMARY = 3        # government, regulators, official statistics, the law itself


# Domains treated as primary for Saudi topics. Every *.gov.sa host is
# primary; the named hosts are listed for documentation. Extend per project.
PRIMARY_DOMAINS = {
    "gov.sa",          # all Saudi government sites
    "stats.gov.sa",    # General Authority for Statistics
    "spa.gov.sa",      # Saudi Press Agency
    "sama.gov.sa",     # Saudi Central Bank
    "boe.gov.sa",      # Bureau of Experts (laws and regulations)
    "uqn.gov.sa",      # Umm Al-Qura official gazette
}
# Organisations you trust as institutional sources. Empty by default:
# anyone can register a .org or .com domain.
INSTITUTIONAL_DOMAINS: set[str] = set()
SECONDARY_HINTS = {"wikipedia.org", "medium.com", "blogspot.com", "x.com", "twitter.com"}


def _matches(host: str, domains: set[str]) -> bool:
    return any(host == d or host.endswith("." + d) for d in domains)


def tier_for_url(url: str) -> SourceTier:
    """Automatic tier. Unknown domains are UNKNOWN, never assumed reliable."""
    host = (urlparse(url).hostname or "").lower()
    if not host:
        return SourceTier.UNKNOWN
    if _matches(host, PRIMARY_DOMAINS) or host.endswith(".gov"):
        return SourceTier.PRIMARY
    if _matches(host, INSTITUTIONAL_DOMAINS) or host.endswith(".edu") or host.endswith(".edu.sa"):
        return SourceTier.INSTITUTIONAL
    if _matches(host, SECONDARY_HINTS):
        return SourceTier.SECONDARY
    return SourceTier.UNKNOWN


@dataclass
class Source:
    url: str
    title: str = ""
    published: date | None = None
    text: str | None = None          # the relevant source text, if you have it
    tier: SourceTier | None = None   # override the automatic tier

    def effective_tier(self) -> SourceTier:
        return self.tier if self.tier is not None else tier_for_url(self.url)


@dataclass
class Claim:
    id: str
    text: str
    sources: list[Source] = field(default_factory=list)
    quote: str | None = None          # exact words the claim attributes to a source
    min_tier: SourceTier = SourceTier.INSTITUTIONAL
    max_age_days: int | None = None   # e.g. 365 for statistics
    quote_match: str = "exact"        # "exact" or "loose" (ignores diacritics)


@dataclass
class ClaimResult:
    claim_id: str
    status: str
    findings: list[str]
    best_tier: str
    evidence_source: int | None = None  # index of the source that supplied evidence


@dataclass
class VerificationReport:
    results: list[ClaimResult]

    @property
    def summary(self) -> dict[str, int]:
        out = dict.fromkeys(STATUSES, 0)
        for r in self.results:
            out[r.status] += 1
        return out

    def as_dict(self) -> dict:
        return {"summary": self.summary, "results": [r.__dict__ for r in self.results]}


# A number: digits with optional valid thousands groups and decimals, and an
# optional percent sign. "4,500.00" == "4500"; "١,٢" is 1.2, not 12.
_NUMBER = re.compile(r"(\d{1,3}(?:[,٬]\d{3})+|\d+)(?:[.٫,](\d+))?\s?([%٪])?")


def _numbers(text: str) -> set[tuple[Decimal, bool]]:
    out = set()
    for whole, frac, pct in _NUMBER.findall(to_western_digits(text)):
        try:
            value = Decimal(whole.replace(",", "").replace("٬", "") + ("." + frac if frac else ""))
        except InvalidOperation:
            continue
        out.add((value.normalize(), bool(pct)))
    return out


def _show(n: tuple[Decimal, bool]) -> str:
    value, pct = n
    s = format(value, "f")
    return s + ("%" if pct else "")


def _quote_form(text: str, loose: bool) -> str:
    t = unicodedata.normalize("NFC", normalize(text, strip_tatweel=True, strip_diacritics=loose))
    return re.sub(r"\s+", " ", t).strip()


def _quote_found(quote: str, source_text: str, loose: bool) -> bool:
    q, s = _quote_form(quote, loose), _quote_form(source_text, loose)
    if not q:
        return False
    return re.search(rf"(?<![\w]){re.escape(q)}(?![\w])", s) is not None


def _eligible(s: Source, claim: Claim, today: date) -> list[str]:
    """Reasons a source cannot supply evidence (empty list = eligible)."""
    reasons = []
    if urlparse(s.url).scheme not in ("http", "https"):
        reasons.append("no usable URL")
    if s.effective_tier() < claim.min_tier:
        reasons.append(f"tier {s.effective_tier().name} is below {claim.min_tier.name}")
    if s.published and s.published > today:
        reasons.append("publication date is in the future")
    elif claim.max_age_days is not None:
        if not s.published:
            reasons.append("no publication date, so freshness cannot be checked")
        elif (today - s.published).days > claim.max_age_days:
            reasons.append(f"older than {claim.max_age_days} days")
    return reasons


def verify_claim(claim: Claim, today: date | None = None) -> ClaimResult:
    today = today or date.today()
    if claim.quote_match not in ("exact", "loose"):
        raise ValueError("quote_match must be 'exact' or 'loose'")
    if not claim.sources:
        return ClaimResult(claim.id, "unsupported", ["No source cited."], SourceTier.UNKNOWN.name)

    best = max(s.effective_tier() for s in claim.sources)
    findings: list[str] = []
    eligible: list[int] = []
    for i, s in enumerate(claim.sources):
        reasons = _eligible(s, claim, today)
        if reasons:
            findings.append(f"Source {i + 1} not used: " + "; ".join(reasons) + ".")
        else:
            eligible.append(i)

    if not eligible:
        return ClaimResult(claim.id, "weak", findings or ["No eligible source."], best.name)

    with_text = [i for i in eligible if claim.sources[i].text]
    if not with_text:
        findings.append("No text supplied for the eligible sources; nothing could be checked.")
        return ClaimResult(claim.id, "insufficient_evidence", findings, best.name)

    loose = claim.quote_match == "loose"
    needed = _numbers(claim.text)
    checked = False
    evidence: int | None = None

    if needed:
        checked = True
        holder = next((i for i in with_text if needed <= _numbers(claim.sources[i].text)), None)
        if holder is None:
            found = set().union(*(_numbers(claim.sources[i].text) for i in with_text))
            missing = sorted(_show(n) for n in needed - found) or sorted(_show(n) for n in needed)
            findings.append("Numbers not all found in one eligible source: " + ", ".join(missing) + ".")
            return ClaimResult(claim.id, "unsupported", findings, best.name)
        evidence = holder
        findings.append(f"Numbers found in source {holder + 1}.")

    if claim.quote:
        checked = True
        holder = next((i for i in with_text if _quote_found(claim.quote, claim.sources[i].text, loose)), None)
        if holder is None:
            findings.append(f"Quote not found ({claim.quote_match} match) in any eligible source.")
            return ClaimResult(claim.id, "unsupported", findings, best.name)
        evidence = holder if evidence is None else evidence
        findings.append(f"Quote found in source {holder + 1} ({claim.quote_match} match).")

    if not checked:
        findings.append("The claim has no number or quote to check; a person must read the source.")
        return ClaimResult(claim.id, "needs_review", findings, best.name)
    return ClaimResult(claim.id, "supported", findings, best.name, evidence)


def verify_claims(claims: list[Claim], today: date | None = None) -> VerificationReport:
    return VerificationReport([verify_claim(c, today) for c in claims])


def claims_from_json(data: list[dict]) -> list[Claim]:
    """Build claims from plain JSON (see examples/claims.json)."""
    claims = []
    for item in data:
        sources = []
        for s in item.get("sources", []):
            pub = date.fromisoformat(s["published"]) if s.get("published") else None
            tier = SourceTier[s["tier"].upper()] if s.get("tier") else None
            sources.append(Source(s["url"], s.get("title", ""), pub, s.get("text"), tier))
        claims.append(Claim(
            id=str(item["id"]),
            text=item["text"],
            sources=sources,
            quote=item.get("quote"),
            min_tier=SourceTier[item.get("min_tier", "INSTITUTIONAL").upper()],
            max_age_days=item.get("max_age_days"),
            quote_match=item.get("quote_match", "exact"),
        ))
    return claims
