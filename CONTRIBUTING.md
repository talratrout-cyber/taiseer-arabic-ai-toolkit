# Contributing

Thank you for helping. Contributions in Arabic or English are both welcome.
المساهمات مرحّب بها بالعربية أو الإنجليزية.

## Ways to help

- **Report a problem**: open an issue with the text that was checked, what the
  tool said, and what you expected. Remove personal data first.
- **Report a false alarm**: a correct sentence that a rule flags is the most
  useful report. Add it to the correct-sentence lists in `tests/` with the fix.
- **Add language knowledge**: Saudi marker words, formal writing rules,
  spelling rules. The toolkit covers two kinds of Arabic only: everyday Saudi
  Arabic and formal Saudi MSA. Every addition needs a short note on where it
  is used and, where possible, a source (a dictionary, a style guide, a
  published corpus, or a native speaker's review noted in the pull request).
- **Add evaluation prompts**: add lines to `resources/saudi-eval/prompts.jsonl`
  with a unique `id`, a `task`, a `target` (`saudi` or `formal`) and the
  `prompt`. Add a `reference` answer when one is objective.
- **Write code**: fixes and features from the [roadmap](ROADMAP.md).

## Rules for language data

1. **Prefer precision over coverage.** Leave out words with common other
   meanings (for example "مره" is both "very" and "once"). A missed marker is
   cheaper than a false alarm. Every new rule needs correct sentences in the
   tests that it must not flag.
2. **No stereotypes.** Describe how people write, not what they are like.
3. **No copyrighted text.** Write your own examples; don't paste articles,
   books or lyrics.
4. **No personal data** in examples, tests or issues.

## Development setup

```bash
git clone https://github.com/talratrout-cyber/taiseer-arabic-ai-toolkit.git
cd taiseer-arabic-ai-toolkit
python -m venv .venv
. .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e .
python -m unittest discover -s tests -v
```

The library has no runtime dependencies. Please keep it that way; open an
issue first if you think a dependency is worth it.

## Pull requests

1. Fork, then create a branch: `git checkout -b fix/latin-question-mark`.
2. Add or update tests in `tests/` for every behaviour change.
3. Run the tests; they must pass.
4. Keep pull requests small and focused. Describe what changed and why.
5. Update `CHANGELOG.md` under "Unreleased".

Commit messages: a short imperative summary line ("Add hamza check"), then a
blank line and details if needed.

## Code style

- Python 3.10+, type hints on public functions, docstrings on public modules
  and functions.
- Checks return issues; they never change the input text.
- Keep every check deterministic and offline.

## Code of conduct

By taking part you agree to follow the [Code of Conduct](CODE_OF_CONDUCT.md).
