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
from decimal import Decimal, InvalidOperation, localcontext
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


def _host(url: str) -> str | None:
    """The host of an http(s) URL, or None if the URL is not usable."""
    try:
        parts = urlparse(url)
        host = parts.hostname
    except ValueError:  # e.g. "https://[" (bad IPv6 literal)
        return None
    if parts.scheme.lower() not in ("http", "https") or not host:
        return None
    return host.lower()


def tier_for_url(url: str) -> SourceTier:
    """Automatic tier. Unknown domains are UNKNOWN, never assumed reliable."""
    host = _host(url) or ""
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


# A number: an optional minus sign (not a hyphen after a digit or letter, so
# 2020-2025 is two positive years), digits with optional thousands groups,
# optional decimals and an optional percent sign. "4,500.00" == "4500";
# "١,٢" is 1.2, not 12; "-5%" is not "5%".
_NUMBER = re.compile(r"(?:(?<![\w\-−])([-−]))?(?<!\d)(\d{1,3}(?:[,٬]\d{3})+|\d+)(?:[.٫,](\d+))?\s?([%٪])?")


def _numbers(text: str) -> set[tuple[Decimal, bool]]:
    out = set()
    for sign, whole, frac, pct in _NUMBER.findall(to_western_digits(text)):
        digits = whole.replace(",", "").replace("٬", "") + ("." + frac if frac else "")
        try:
            value = Decimal(("-" if sign else "") + digits)
        except InvalidOperation:
            continue
        with localcontext() as ctx:
            ctx.prec = len(digits) + 2  # exact: never round significant digits
            value = value.normalize()
        out.add((value, bool(pct)))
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
    # \w does not include Arabic vowel marks or tatweel, so list them too:
    # a quote may not start or end inside a word such as «المُعتمد».
    edge = r"\w\u0640\u064B-\u0652\u0670"
    return re.search(rf"(?<![{edge}]){re.escape(q)}(?![{edge}])", s) is not None


def _eligible(s: Source, claim: Claim, today: date) -> list[str]:
    """Reasons a source cannot supply evidence (empty list = eligible)."""
    reasons = []
    if _host(s.url) is None:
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

    with_text = [i for i in eligible if (claim.sources[i].text or "").strip()]
    if not with_text:
        findings.append("No text supplied for the eligible sources; nothing could be checked.")
        return ClaimResult(claim.id, "insufficient_evidence", findings, best.name)

    loose = claim.quote_match == "loose"
    needed = _numbers(claim.text)
    if not needed and not claim.quote:
        findings.append("The claim has no number or quote to check; a person must read the source.")
        return ClaimResult(claim.id, "needs_review", findings, best.name)

    def has_numbers(i: int) -> bool:
        return needed <= _numbers(claim.sources[i].text)

    def has_quote(i: int) -> bool:
        return not claim.quote or _quote_found(claim.quote, claim.sources[i].text, loose)

    # All the evidence must be in one source.
    holder = next((i for i in with_text if has_numbers(i) and has_quote(i)), None)
    if holder is not None:
        if needed:
            findings.append(f"Numbers found in source {holder + 1}.")
        if claim.quote:
            findings.append(f"Quote found in source {holder + 1} ({claim.quote_match} match).")
        return ClaimResult(claim.id, "supported", findings, best.name, holder)

    number_holders = [i for i in with_text if has_numbers(i)] if needed else with_text
    quote_holders = [i for i in with_text if has_quote(i)]
    if needed and not number_holders:
        found = set().union(*(_numbers(claim.sources[i].text) for i in with_text))
        missing = sorted(_show(n) for n in needed - found) or sorted(_show(n) for n in needed)
        findings.append("Numbers not all found in one eligible source: " + ", ".join(missing) + ".")
    if claim.quote and not quote_holders:
        findings.append(f"Quote not found ({claim.quote_match} match) in any eligible source.")
    if (not needed or number_holders) and (not claim.quote or quote_holders):
        findings.append("The numbers and the quote were found in different sources; no single source supports the claim.")
    return ClaimResult(claim.id, "unsupported", findings, best.name)


def verify_claims(claims: list[Claim], today: date | None = None) -> VerificationReport:
    return VerificationReport([verify_claim(c, today) for c in claims])


def _str(value, where: str, *, optional: bool = False) -> str | None:
    if value is None and optional:
        return None
    if not isinstance(value, str):
        raise ValueError(f"{where} must be a string")
    return value


def _tier(value, where: str) -> SourceTier:
    if not isinstance(value, str) or value.upper() not in SourceTier.__members__:
        raise ValueError(f"{where} must be one of {', '.join(m.lower() for m in SourceTier.__members__)}")
    return SourceTier[value.upper()]


def claims_from_json(data) -> list[Claim]:
    """Build claims from plain JSON (see examples/claims.json).

    Raises ``ValueError`` with a readable message when the data does not have
    the expected shape.
    """
    if not isinstance(data, list):
        raise ValueError("the top level must be a list of claims")
    claims = []
    for n, item in enumerate(data, start=1):
        where = f"claim {n}"
        if not isinstance(item, dict):
            raise ValueError(f"{where} must be an object")
        for key in ("id", "text"):
            if key not in item:
                raise ValueError(f"{where} has no '{key}'")
        raw_sources = item.get("sources", [])
        if not isinstance(raw_sources, list):
            raise ValueError(f"{where}: 'sources' must be a list")
        sources = []
        for k, s in enumerate(raw_sources, start=1):
            sw = f"{where}, source {k}"
            if not isinstance(s, dict) or "url" not in s:
                raise ValueError(f"{sw} must be an object with a 'url'")
            pub = s.get("published")
            if pub is not None:
                try:
                    pub = date.fromisoformat(_str(pub, f"{sw} 'published'"))
                except ValueError:
                    raise ValueError(f"{sw}: 'published' must be a date like 2026-06-01") from None
            tier = _tier(s["tier"], f"{sw} 'tier'") if s.get("tier") is not None else None
            sources.append(Source(
                _str(s["url"], f"{sw} 'url'"),
                _str(s.get("title", ""), f"{sw} 'title'", optional=True) or "",
                pub,
                _str(s.get("text"), f"{sw} 'text'", optional=True),
                tier,
            ))
        max_age = item.get("max_age_days")
        if max_age is not None and (isinstance(max_age, bool) or not isinstance(max_age, int) or max_age < 0):
            raise ValueError(f"{where}: 'max_age_days' must be a whole number of days")
        quote_match = item.get("quote_match", "exact")
        if quote_match not in ("exact", "loose"):
            raise ValueError(f"{where}: 'quote_match' must be 'exact' or 'loose'")
        claims.append(Claim(
            id=str(item["id"]),
            text=_str(item["text"], f"{where} 'text'"),
            sources=sources,
            quote=_str(item.get("quote"), f"{where} 'quote'", optional=True),
            min_tier=_tier(item.get("min_tier", "INSTITUTIONAL"), f"{where} 'min_tier'"),
            max_age_days=max_age,
            quote_match=quote_match,
        ))
    return claims
