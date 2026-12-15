# Changelog

All notable changes are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- MSA spelling checks (`check_spelling`, also run by `validate_text`): missing hamza, final ه for ة, and final ى / ي confusion, from curated word lists. Findings are severity "info". Turn off with `spelling=False` or `--no-spelling`. (#1)

## [0.1.0] - 2026-12-16

### Added
- Arabic text validation and `normalize()`.
- Source-verification framework with source tiers.
- Saudi localization helpers and heuristic dialect profiler.
- Saudi evaluation rubric, starter prompts and localization checklist.
- `taiseer-arabic` command line tool.
