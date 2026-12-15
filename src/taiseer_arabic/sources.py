"""Source-verification framework for claims in AI output.

The framework is offline: you supply each claim, the sources cited for it and,
where you have it, the source text. It then checks:

1. Every claim cites at least one source.
2. Each source has a usable URL and a tier (how much weight it can carry).
3. Sources are recent enough for the claim (``max_age_days``).
4. Numbers in the claim appear in at least one source's text.
5. A quoted passage appears verbatim in the source text.

It does not decide whether a claim is true. It tells a human reviewer which
claims are supported, which are weak, and why.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from enum import IntEnum
from urllib.parse import urlparse

from .validation import normalize, to_western_digits


class SourceTier(IntEnum):
    """Higher is stronger."""

    UNKNOWN = 0
    SECONDARY = 1    # news outlets, blogs, encyclopedias
    INSTITUTIONAL = 2  # companies' own sites, universities, NGOs
    PRIMARY = 3      # government, regulators, official statistics, the law itself


# Domains treated as primary for Saudi topics. Extend per project.
PRIMARY_DOMAINS = {
    "gov.sa",          # all Saudi government sites
    "stats.gov.sa",    # GASTAT (official statistics)
    "spa.gov.sa",      # Saudi Press Agency
    "sama.gov.sa",     # Saudi Central Bank
    "vision2030.gov.sa",
    "boe.gov.sa",      # Bureau of Experts (laws and regulations)
    "uqn.gov.sa",      # Umm Al-Qura official gazette
}
SECONDARY_HINTS = {"wikipedia.org", "medium.com", "blogspot.com", "x.com", "twitter.com"}


def tier_for_url(url: str) -> SourceTier:
    host = (urlparse(url).hostname or "").lower()
    if not host:
        return SourceTier.UNKNOWN
    if any(host == d or host.endswith("." + d) for d in PRIMARY_DOMAINS) or host.endswith(".gov"):
        return SourceTier.PRIMARY
    if any(host == d or host.endswith("." + d) for d in SECONDARY_HINTS):
        return SourceTier.SECONDARY
    if host.endswith(".edu") or host.endswith(".edu.sa") or host.endswith(".org"):
        return SourceTier.INSTITUTIONAL
    return SourceTier.SECONDARY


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


@dataclass
class ClaimResult:
    claim_id: str
    status: str                       # "supported" | "weak" | "unsupported"
    findings: list[str]
    best_tier: str


@dataclass
class VerificationReport:
    results: list[ClaimResult]

    @property
    def summary(self) -> dict[str, int]:
        out = {"supported": 0, "weak": 0, "unsupported": 0}
        for r in self.results:
            out[r.status] += 1
        return out

    def as_dict(self) -> dict:
        return {"summary": self.summary, "results": [r.__dict__ for r in self.results]}


_NUMBER = re.compile(r"\d+(?:[.,٫]\d+)*")


def _numbers(text: str) -> set[str]:
    text = to_western_digits(text).replace("٬", ",")
    return {n.replace(",", "").replace("٫", ".") for n in _NUMBER.findall(text)}


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", normalize(text, strip_diacritics=True)).strip()


def verify_claim(claim: Claim, today: date | None = None) -> ClaimResult:
    today = today or date.today()
    findings: list[str] = []
    weak = False

    if not claim.sources:
        return ClaimResult(claim.id, "unsupported", ["No source cited."], SourceTier.UNKNOWN.name)

    best = max(s.effective_tier() for s in claim.sources)
    for s in claim.sources:
        if not urlparse(s.url).scheme.startswith("http"):
            findings.append(f"Source has no usable URL: {s.url!r}")
            weak = True
    if best < claim.min_tier:
        findings.append(f"Strongest source is {best.name}; this claim needs {claim.min_tier.name} or better.")
        weak = True

    if claim.max_age_days is not None:
        dated = [s for s in claim.sources if s.published]
        if not dated:
            findings.append("No source has a publication date; freshness cannot be checked.")
            weak = True
        elif min((today - s.published).days for s in dated) > claim.max_age_days:
            findings.append(f"Newest source is older than {claim.max_age_days} days.")
            weak = True

    texts = [s.text for s in claim.sources if s.text]
    claim_numbers = _numbers(claim.text)
    if claim_numbers:
        if not texts:
            findings.append("Claim has numbers but no source text was supplied to check them.")
            weak = True
        else:
            found = set().union(*(_numbers(t) for t in texts))
            missing = sorted(claim_numbers - found)
            if missing:
                findings.append(f"Numbers not found in any source text: {', '.join(missing)}")
                return ClaimResult(claim.id, "unsupported", findings, best.name)

    if claim.quote:
        if not texts:
            findings.append("Claim has a quote but no source text was supplied.")
            weak = True
        elif not any(_clean(claim.quote) in _clean(t) for t in texts):
            findings.append("Quote does not appear verbatim in any source text.")
            return ClaimResult(claim.id, "unsupported", findings, best.name)

    status = "weak" if weak else "supported"
    if not findings:
        findings.append("All checks passed.")
    return ClaimResult(claim.id, status, findings, best.name)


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
        ))
    return claims
