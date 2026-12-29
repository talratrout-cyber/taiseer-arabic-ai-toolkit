# Changelog

All notable changes are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.3.0] - 2026-12-29

Closes gaps in the word lists. The new rules were run over about 340,000 words
of formal text from the King Salman, Damascus and Sharjah academies to look for
false alarms.

### Added
- Drift: the بتاع family (بتاعك، بتاعتنا ...), future هـ on seven verb forms (هيوصل، هيكون ...), and بدك / بدكم / بدنا / بدهم / بدها in Levantine positions only («بدك المواقع», "by demolishing", is correct MSA).
- Formal: فين and مش; and الحين، بكرة، طيب، كذا، ترى only where they are colloquial. «منذ ذلك الحين»، «بكرة القدم»، «وكذا»، «ترى الوزارة أن» are not reported.
- Formal: more verbal nouns written with إ (الإستراحة → الاستراحة, إقتصادي → اقتصادي, إنتخابات → انتخابات ...).
- Formal: tanween after a final hamza (ابتداءا → ابتداءً, مساءا, سواءا, استثناءا). Forms that can be duals (لقاءا الفريقين) are left out.
- Formal: `day_name` (info) suggests الإثنين for the day, as the King Salman and Damascus academy guides do.

### Changed
- `dialect_profile()` may now return `colloquial` or `non_saudi_drift` for text that had no markers in 0.2.
- The digits note no longer says 0-9 is common in government writing. The King Salman academy guide recommends ٠-٩ for official letters. Default behaviour is unchanged (`digits="any"`).

### Left out on purpose
- وايد (also وأيد without its hamza), أوي (MSA أُوي), رح (an imperative), زين (a name) and أبشر (MSA and a platform name).

## [0.2.0] - 2026-12-16

The toolkit now supports exactly two kinds of Arabic: everyday Saudi Arabic
and formal Saudi MSA. Other dialects are reported only as drift.

### Added
- MSA spelling checks (`check_spelling`, also run by `validate_text`): missing hamza, final ه for ة, and final ى / ي confusion, from curated word lists. Findings are severity "info". Turn off with `spelling=False` or `--no-spelling`. (#1)
- `validate_text(target="saudi" | "formal")` and `taiseer-arabic validate --target`.
- `target="saudi"`: reports Egyptian and Levantine words as `dialect_drift`; MSA spelling suggestions are off by default.
- `target="formal"` (new `formal` module, `check_formal`): unfilled placeholders, colloquial words outside quotes, hamzat al-wasl written as إ on verbal nouns, fixed-phrase misspellings, impossible dates and years with the wrong era marker.
- Source statuses `needs_review` and `insufficient_evidence`; `quote_match="loose"`; `verify --strict`.
- `format_sar(style=...)` with `ر.س`, `ريال سعودي` and `SAR`; `Decimal` amounts with half-up rounding.
- CLI `--version`, `dialect --include-quotes`, structured input errors on stderr with exit code 2.
- 10 evaluation prompts (formal letters, e-mails, announcements); every prompt now has a `target`.
- Regression tests for every reviewer finding, and correct-sentence lists every rule must leave alone.

### Changed
- Word lists reviewed (#6). Fixed false alarms on correct Arabic: prefix stripping now uses only و and ف (كانت، بانت، لامس، بلغه were misread); ta marbuta check uses only definite ال forms (سنه، طريقه، خدمه mean "his ..."); removed مستوي. Fixes now suggest أمام / إمام and أن / إن / آن.
- Dialect profiler: ى/ي and آ are no longer folded (تكفي، أوى، بدى، آوي were read as dialect); removed الحين، أبشر، حياك (also MSA); fixed the ابغى/ابغي double count; added Hijazi, Egyptian and Levantine markers; words used across dialects (وين، ليش، ايش، كده، كتير، يعطيك العافية) moved to a new unscored `shared` list.
- **Breaking:** `dialect_profile()` reports evidence: `verdict` is `saudi`, `non_saudi_drift`, `colloquial` or `no_dialect_markers` (`leaning` is kept as an alias). Drift always wins over Saudi words. Quoted speech is ignored unless `include_quotes=True`. `as_dict()` has new keys.
- **Breaking:** source verification judges each source on its own and needs the evidence in one eligible source; a URL without text is `insufficient_evidence`, not `supported`. Unknown domains (any `.org` or `.com`) are `UNKNOWN`, not `INSTITUTIONAL`; add trusted ones to `INSTITUTIONAL_DOMAINS`. Numbers keep their % sign and decimals (`٥٪` ≠ `٥`, `١,٢` ≠ `12`).
- `low_arabic_ratio` counts words, ignores links, e-mails and code, and is a warning below 30% Arabic words; text with no Arabic letters is `no_arabic` (error).
- `repeated_word` only reports function words doubled by accident (إلى إلى), not emphasis (لا لا، شكرًا شكرًا).
- Version is set in one place (`taiseer_arabic.__version__`).
- CI runs on Linux and Windows, Python 3.10–3.13, against the built wheel, and checks CLI exit codes.

### Fixed
- A leading byte-order mark was reported as a presentation-form error; files are now read as UTF-8 with or without one.
- `normalize()` changed other notation (م² → م2); it now converts only presentation-form characters.
- The Hijri suffix هـ was reported as tatweel and stripped by `normalize()`.
- URLs, e-mail addresses and English product names made Arabic text fail the Arabic-share check and triggered Latin-punctuation warnings.
- List labels such as «أ)» were reported as unbalanced brackets; "..." after a space was reported as space before punctuation.
- Spelling no longer flags correct words: والى، وانه (verbs), ادني، اخري (imperatives).
- Dialect: removed ابغي، تكفى، اوي، مشان، هلأ from scoring (also MSA or a name); و/ف-prefixed markers (وابغى، فدحين) are now found.
- Saudi mobile numbers with full-width digits were accepted.
- Second review fixes: placeholder keywords must be whole words («[الوضع الحالي]»); a year marked م is never questioned (1453م); «من إنشاء الله» and «إنشاء الله لـ» are correct; vowelled words (انْهَ، كَدِّهِ، أَبْغَى) skip spelling and dialect checks; two-letter markers take no prefix (فشو); links stop before closing brackets and match in any case; «» quotes may span lines; Persian letters inside links are ignored.
- Second review fixes, sources: numbers and the quote must be in the same source; minus signs are kept (-5% ≠ 5%); very long numbers compare exactly; quotes cannot start inside a vowelled word; invalid URLs are "no usable URL" instead of crashing; blank source text is `insufficient_evidence`; malformed claims JSON exits 2 with `invalid_claims`; `format_sar` handles very large amounts.

## [0.1.0] - 2026-12-16

### Added
- Arabic text validation and `normalize()`.
- Source-verification framework with source tiers.
- Saudi localization helpers and heuristic dialect profiler.
- Saudi evaluation rubric, starter prompts and localization checklist.
- `taiseer-arabic` command line tool.
