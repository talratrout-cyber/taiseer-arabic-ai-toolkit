# Taiseer Arabic AI Toolkit

Open tools for checking Arabic AI output before it reaches people: text
validation, source verification, and Saudi Arabic localization and evaluation.

- **No dependencies.** Pure Python 3.10+ standard library. Runs offline.
- **Reports, never rewrites silently.** Every check explains what it found;
  `normalize()` is a separate, explicit step.
- **Built for review.** The tools support a human reviewer; they do not replace one.

> Status: **0.1 — early.** APIs may change before 1.0. See the [roadmap](ROADMAP.md).

## What's inside

| Module | What it does |
|--------|--------------|
| `taiseer_arabic.validation` | Arabic text checks: share of Arabic script, PDF presentation forms, hidden direction characters, Persian look-alike letters and digits, mixed digit styles, Latin punctuation after Arabic words, repeated words, unbalanced brackets. Plus `normalize()` and digit converters. |
| `taiseer_arabic.spelling` | Common MSA spelling slips from curated word lists: missing hamza (الى → إلى), final ه for ة (الشركه → الشركة), and ى / ي confusion (فى → في). Ambiguous words such as علي and لدي are never flagged. |
| `taiseer_arabic.sources` | A source-verification framework: claims, sources and source tiers (primary / institutional / secondary). Flags claims with no source, weak or stale sources, numbers missing from the source text, and quotes that don't appear verbatim. |
| `taiseer_arabic.saudi` | Saudi localization helpers (mobile numbers to `+966`, SAR formatting) and a heuristic dialect profiler that flags Egyptian or Levantine drift in "Saudi" output. |
| [`resources/saudi-eval/`](resources/saudi-eval/) | An evaluation rubric and starter prompt set for Saudi Arabic output. |
| [`resources/saudi-localization.md`](resources/saudi-localization.md) | A localization checklist for Saudi audiences. |

## Install

```bash
git clone https://github.com/talratrout-cyber/taiseer-arabic-ai-toolkit.git
cd taiseer-arabic-ai-toolkit
pip install -e .
```

## Quick start

### Command line

```bash
taiseer-arabic validate examples/sample.txt --digits western
taiseer-arabic verify examples/claims.json
taiseer-arabic dialect answer.txt
```

Each command prints a JSON report. `validate` exits with code 1 when it finds
errors and `verify` when any claim is unsupported, so both can gate a CI
pipeline.

### Python

```python
from taiseer_arabic import validate_text, normalize, dialect_profile, normalize_saudi_mobile

report = validate_text("هل تحتاج مساعدة?", digits="western")
for issue in report.issues:
    print(issue.code, issue.message)
# latin_punctuation  Latin , ; ? used after Arabic words; use ، ؛ ؟

normalize("ﻣﺮﺣﺒﺎ")                      # 'مرحبا'  (PDF presentation forms fixed)
normalize_saudi_mobile("055 123 4567")   # '+966551234567'
dialect_profile("أنا عايز أعرف دلوقتي").leaning   # 'egyptian'
```

### Verifying sources

```python
from datetime import date
from taiseer_arabic import Claim, Source, SourceTier, verify_claims

claim = Claim(
    id="beneficiaries",
    text="بلغ عدد المستفيدين 4500 مستفيد.",
    sources=[Source("https://example.org/report", published=date(2026, 6, 1),
                    text="بلغ عدد المستفيدين 4200 مستفيد.")],
    min_tier=SourceTier.INSTITUTIONAL,
)
print(verify_claims([claim]).as_dict())
# status 'unsupported': "Numbers not found in any source text: 4500"
```

Source tiers: `PRIMARY` (government, regulators, official statistics, the
official gazette), `INSTITUTIONAL` (organisations' own sites, universities),
`SECONDARY` (news, blogs, encyclopedias), `UNKNOWN`. Saudi primary domains
(`gov.sa`, `stats.gov.sa`, `spa.gov.sa`, `sama.gov.sa`, `boe.gov.sa`, `uqn.gov.sa`)
are built in; add your own to `PRIMARY_DOMAINS`.

## Limits

- The dialect profiler counts a short list of well-known marker words. It
  flags drift; it is not a dialect classifier. Words that are also MSA or
  have another common meaning are left out on purpose, and words used across
  several dialects (وين، ليش، كده) are reported as `shared` but not scored
  (see comments in `saudi.py`).
- Source verification works on the text you supply. It does not fetch pages
  and cannot tell whether a claim is true, only whether the cited sources back it.
- Spelling checks use curated word lists, so they catch common slips, not
  every misspelling. Findings are "info" because hamza is often dropped in
  informal writing; turn them off with `--no-spelling`.

## Contributing

Contributions are welcome, especially marker words with sources, evaluation
prompts, and localization rules for other Arabic-speaking markets. Read
[CONTRIBUTING.md](CONTRIBUTING.md) first.

## License

[MIT](LICENSE)
