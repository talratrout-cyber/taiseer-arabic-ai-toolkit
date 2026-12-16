# Taiseer Arabic AI Toolkit

Open, offline checks for Arabic AI output written for Saudi readers.

The toolkit supports exactly two kinds of Arabic:

| Target | What it is for | What the checks do |
|--------|----------------|--------------------|
| `saudi` | Everyday Saudi Arabic: social posts, customer chat, informal messages (white Saudi, Najdi, Hijazi) | Accepts Saudi words, reports Egyptian or Levantine words as drift, leaves MSA spelling alone |
| `formal` | Formal Saudi MSA: official letters, e-mails, announcements, government-style writing | Reports any colloquial word, unfilled template placeholders, common hamza and spelling slips, impossible dates and a Hijri mark on a Gregorian year |

Other dialects are never a target. Their words are only reported, so that
Saudi output that drifts into them can be fixed.

- **No dependencies.** Pure Python 3.10+ standard library. Runs offline.
- **Precision first.** A rule ships only if it stays silent on a list of
  correct sentences in the tests. Words that are also correct MSA, names or
  classical forms are left out on purpose.
- **Reports, never rewrites silently.** Every check explains what it found;
  `normalize()` is a separate, explicit step.
- **Built for review.** The tools support a human reviewer; they do not replace one.

> Status: **0.2.** APIs may change before 1.0. See the [roadmap](ROADMAP.md) and [changelog](CHANGELOG.md).

## Install

```bash
pip install git+https://github.com/talratrout-cyber/taiseer-arabic-ai-toolkit.git
```

Or from a clone: `pip install -e .`

## Quick start

### Command line

```bash
taiseer-arabic validate post.txt --target saudi
taiseer-arabic validate letter.txt --target formal --digits western
taiseer-arabic dialect answer.txt
taiseer-arabic verify examples/claims.json
```

Each command prints a JSON report. Exit codes: `0` passed, `1` the checks
found problems (`validate`: an error-level issue; `verify`: an unsupported or
weak claim, or anything short of supported with `--strict`), `2` the input
could not be read (the reason is printed as JSON on stderr). Files may be
UTF-8 with or without a byte-order mark.

### Python

```python
from taiseer_arabic import validate_text, dialect_profile, normalize

# Everyday Saudi: Saudi words are fine, Egyptian words are drift.
report = validate_text("وش رأيك؟ عايز أعرف دلوقتي", target="saudi")
[(i.code, i.examples) for i in report.issues]
# [('dialect_drift', ['دلوقتي', 'عايز'])]

# Formal Saudi MSA: colloquial words, placeholders, hamzat al-wasl, dates.
report = validate_text("تم إستلام طلبكم [اكتب الرقم هنا] بتاريخ 1447/13/01هـ", target="formal")
[i.code for i in report.issues]
# ['placeholder', 'hamzat_wasl', 'invalid_date']

dialect_profile("قال العميل: «شو بدك؟» ونرد عليه").verdict
# 'no_dialect_markers'  (quoted speech is ignored)

normalize("ﻣﺮﺣﺒﺎ")   # 'مرحبا'  (PDF presentation forms fixed)
```

### Optional formal-writing pattern counts

```bash
taiseer-arabic translationese letter.txt
```

Or call `count_translationese_patterns(text)` from Python. The report gives
counts (including zero) for two exact surface patterns:

| Key | What is counted |
|-----|-----------------|
| `yatimm_verbal_noun` | `يتم` followed by one of `إرسال`, `استلام` or `إرفاق`. This short starter list does not try to detect every verbal noun. |
| `in_addition_to_that` | The connector `بالإضافة إلى ذلك`, counted once per occurrence. |

Word boundaries are required: for example, `يتم إرسالها` is not matched.
Matches can contain diacritics, tatweel or horizontal spacing but do not
cross line breaks. The counter ignores links, emails, inline code and quoted
speech. It does not affect `validate` or change the input. The CLI exits
successfully even when it finds matches.

The [starter patterns in #2](https://github.com/talratrout-cyber/taiseer-arabic-ai-toolkit/issues/2)
are prompts for editorial review, not rules against these phrases.
Alhedayani's [study of `تمّ` with verbal nouns](https://drive.uqu.edu.sa/_/jll/files/32/12.pdf)
describes legitimate uses of the construction in Modern Standard Arabic.
A nonzero count is not a finding that the writer made a mistake or that the
text was translated.

### Verifying sources

```python
from datetime import date
from taiseer_arabic import Claim, Source, SourceTier, verify_claims

claim = Claim(
    id="beneficiaries",
    text="بلغ عدد المستفيدين 4500 مستفيد.",
    sources=[Source("https://www.stats.gov.sa/report", published=date(2026, 6, 1),
                    text="بلغ عدد المستفيدين 4,500 مستفيد.")],
    min_tier=SourceTier.PRIMARY,
)
verify_claims([claim]).results[0].status   # 'supported'
```

Each source is judged on its own (URL, tier, date), and evidence must come
from one eligible source. Statuses:

| Status | Meaning |
|--------|---------|
| `supported` | Every number (with its sign and % mark) and the quote were all found in one eligible source's text |
| `needs_review` | Eligible source text exists, but the claim has no number or quote to check; a person must read it |
| `insufficient_evidence` | Eligible sources were cited without their text, so nothing could be checked |
| `weak` | Sources were cited, but none meets the tier, date or URL requirements |
| `unsupported` | No source, or a number or quote is missing from the eligible sources |

Tiers: `PRIMARY` (every `*.gov.sa` and `*.gov` host, plus the listed Saudi
bodies), `INSTITUTIONAL` (`.edu`, `.edu.sa` and domains you add to
`INSTITUTIONAL_DOMAINS`), `SECONDARY` (encyclopedias, blogs, social media),
`UNKNOWN` (everything else; anyone can register a `.org` or `.com`). Override
a tier per source with `Source(..., tier=...)`.

## What's inside

| Module | What it does |
|--------|--------------|
| `taiseer_arabic.validation` | `validate_text()` with `target="saudi"` or `"formal"`: Arabic share of the words, PDF presentation forms, hidden direction and zero-width characters, Persian look-alike letters and digits, digit style, Latin punctuation after Arabic words, unbalanced brackets, accidental repeated words. Links, e-mail addresses and inline code are ignored. Plus `normalize()` and digit converters. |
| `taiseer_arabic.spelling` | Common MSA spelling slips from reviewed word lists: missing hamza (الى → إلى), final ه for ة (الشركه → الشركة), ى / ي confusion (فى → في). Words that are also correct (علي، لدي، والى، وانه، ادني) are never flagged. On by default except for `target="saudi"`. |
| `taiseer_arabic.formal` | Formal writing checks: unfilled placeholders, colloquial words outside quotes, hamzat al-wasl written as إ on verbal nouns (إستلام → استلام, الإلتزام → الالتزام), fixed phrases (بناءا على → بناءً على), impossible dates and Gregorian-range years marked هـ (2026هـ). A year marked م is not questioned: 1453م can be a real year. |
| `taiseer_arabic.saudi` | `dialect_profile()`: Saudi, non-Saudi and shared colloquial words, quotes ignored, drift never hidden by Saudi words. Mobile numbers to `+966`, riyal formatting with `Decimal` rounding. |
| `taiseer_arabic.sources` | Source verification for claims in AI output (see above). |
| [`resources/saudi-eval/`](resources/saudi-eval/) | An evaluation rubric and a prompt set for both targets. |
| [`resources/saudi-localization.md`](resources/saudi-localization.md) | A localization checklist for Saudi audiences. |

## Limits

- **Word lists, not a language model.** Dialect and spelling checks use short,
  reviewed lists, so they catch common cases, not every one. A clean report
  does not prove the Arabic is good; a native reviewer still reads it.
- **Vowelled words are left alone.** A word written with short vowels,
  shadda or sukun (انْهَ، كَدِّهِ، أَبْغَى) shows the form the writer chose, so
  spelling and dialect checks skip it.
- **Dialect evidence, not classification.** One or two marker words decide
  nothing about a whole text. Words that are also MSA or a common name
  (الحين، أبشر، تكفى، مشان، ترى، بكرة) are left out on purpose.
- **Formal checks are deliberately narrow.** Greetings, honorific titles and
  closings differ between organisations, so they are not required or checked.
- **Dates.** `d/m/yyyy` and `yyyy/m/d` are checked; Hijri day and month
  ranges are checked, but Hijri ↔ Gregorian conversion is not.
- **Sources.** Verification works on the text you supply. It does not fetch
  pages, and string matching cannot see negation or context: a quote found in
  «غير معتمد» still matches «معتمد». It never decides whether a claim is true.

## Contributing

Contributions are welcome, especially reviewed marker words, correct
sentences that a rule wrongly flags, and evaluation prompts. Read
[CONTRIBUTING.md](CONTRIBUTING.md) first.

## License

[MIT](LICENSE)
