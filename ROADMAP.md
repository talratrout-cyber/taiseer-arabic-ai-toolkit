# Roadmap

Dates are targets, not promises. Suggestions are welcome as issues.

## 0.1 — Foundations (done)

- [x] Arabic text validation (script share, presentation forms, hidden
      characters, look-alike letters, digits, punctuation, repeated words)
- [x] `normalize()` and digit converters
- [x] Source-verification framework with source tiers, freshness, number and
      quote checks
- [x] Saudi helpers: mobile numbers, SAR formatting
- [x] Heuristic dialect profiler (Saudi / Egyptian / Levantine markers)
- [x] Saudi evaluation rubric and starter prompts
- [x] CLI, tests, CI

## 0.2 — Better checks (Q1 2027)

- [x] Common spelling checks: hamza on alef, ta marbuta vs ha, alef maqsura vs ya (#1)
- [ ] Translationese detector (literal English patterns in Arabic)
- [ ] Mixed-direction checks for Arabic text containing Latin terms, numbers and URLs
- [ ] Hijri (Umm al-Qura) ↔ Gregorian date helpers, based on a documented table
- [ ] Larger, reviewed Saudi prompt set (target: 100 prompts across 5 task types)

## 0.3 — Evaluation workflow (Q2 2027)

- [ ] `taiseer-arabic eval` command: run a prompt set, apply automatic checks,
      export a reviewer CSV
- [ ] Inter-reviewer agreement report for rubric scores
- [ ] Regional notes for Najdi, Hijazi, Southern and Eastern speech, written
      with native reviewers

## 0.4 — Sources at scale (Q3 2027)

- [ ] Optional fetcher (off by default) that saves source text for later checks
- [ ] Claim extraction helper: split AI output into checkable claims
- [ ] Reports in Arabic and English (Markdown and HTML)

## 1.0 — Stable (late 2027)

- [ ] Stable public API and semantic versioning
- [ ] Published to PyPI
- [ ] Documentation site with Arabic and English guides
- [ ] Localization packs for other Gulf markets

## Not planned

- Bundling large language or speech models. The toolkit stays small and offline.
- Automatic "truth" scoring. Verification shows support; people decide.
