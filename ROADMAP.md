# Roadmap

Dates are targets, not promises. Suggestions are welcome as issues.

The toolkit covers two kinds of Arabic only: everyday Saudi Arabic and formal
Saudi MSA. Other dialects are reported as drift and will not become targets.

## 0.1: Foundations (done)

- [x] Arabic text validation, `normalize()` and digit converters
- [x] Source-verification framework with source tiers, freshness, number and quote checks
- [x] Saudi helpers: mobile numbers, SAR formatting
- [x] Dialect marker profiler
- [x] Saudi evaluation rubric and starter prompts
- [x] CLI, tests, CI

## 0.2: Two targets (done)

- [x] Common spelling checks: hamza on alef, ta marbuta vs ha, alef maqsura vs ya (#1)
- [x] Reviewed word lists with regression tests for false alarms (#6)
- [x] `target="saudi"` and `target="formal"`; foreign dialects reported as drift only
- [x] Formal writing checks: placeholders, colloquial words, hamzat al-wasl, fixed phrases
- [x] Hijri and Gregorian date checks (impossible dates, wrong era marker)
- [x] Links, e-mails and code ignored by text checks; quoted speech ignored by dialect checks
- [x] Honest source statuses: `needs_review` and `insufficient_evidence`; one source must hold the evidence
- [x] CI on Linux and Windows against the built wheel
- [x] 20 evaluation prompts across both targets

## 0.3: Closer word checks (done)

- [x] Colloquial words that are also MSA (بدك، الحين، بكرة، طيب، كذا، ترى) matched by position
- [x] More verbal nouns with hamzat al-wasl, and tanween on a final hamza
- [x] Digits guidance corrected from the King Salman academy guide

## 0.4: Evaluation workflow (Q2 2027)

- [ ] Findings with character offsets, so editors can highlight them
- [ ] Mixed-direction checks for Arabic text containing Latin terms and numbers (#3)
- [ ] Hijri (Umm al-Qura) ↔ Gregorian conversion from a documented table (#4)
- [ ] `taiseer-arabic eval` command: run a prompt set, apply automatic checks, export a reviewer CSV
- [ ] Larger reviewed prompt set: 50 per target (#5)
- [ ] Word lists reviewed by native Saudi editors, with the review recorded

## 0.5: Formal writing depth (Q3 2027)

- [ ] Translationese patterns in formal text (قم بـ، يتم + verbal noun, الخاص بك), reviewed for false alarms (#2)
- [ ] Optional honorific checks (معالي، سعادة، فضيلة) as info, not rules
- [ ] Reports in Arabic and English (Markdown and HTML)

## 1.0: Stable (late 2027)

- [ ] Stable public API and semantic versioning
- [ ] Published to PyPI
- [ ] Documentation in Arabic and English

## Not planned

- Support for other dialects or markets as targets.
- Bundling large language or speech models. The toolkit stays small and offline.
- Automatic "truth" scoring. Verification shows support; people decide.
