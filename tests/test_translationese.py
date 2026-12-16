"""Tests for the optional formal style counts, using invented examples."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest

from taiseer_arabic import count_translationese_patterns


class TranslationeseTests(unittest.TestCase):
    def test_counts_matches_and_repetition(self) -> None:
        text = (
            "يتم إرسال الملف. يتم استلامه غدًا. يتم استلام الملف. يتم إرفاق الملحق. "
            "بالإضافة إلى ذلك، نراجع الجدول. بالإضافة إلى ذلك، نحفظ نسخة."
        )
        self.assertEqual(
            count_translationese_patterns(text),
            {"yatimm_verbal_noun": 3, "in_addition_to_that": 2},
        )

    def test_diacritics_and_horizontal_spacing(self) -> None:
        text = "يَتِـمُّ\tإِرْسَالُ الملف. بِالإِضَافَةِ\u00a0إِلَى\u202fذَلِكَ"
        self.assertEqual(
            count_translationese_patterns(text),
            {"yatimm_verbal_noun": 1, "in_addition_to_that": 1},
        )

    def test_near_matches_and_regular_arabic_do_not_count(self) -> None:
        cases = [
            "",
            "يرسل الفريق الملف، ونحفظ نسخة إضافية.",
            "يتم العمل غدًا. يتم الإرسال غدًا. يتم إرسالها اليوم.",
            "ويتم إرسال الملف. يتم\nإرسال الملف.",
            "يتم، إرسال الملف. بالإضافة إلى ذلكم.",
            "تم إرسال الملف أمس، بالإضافة إلى ملحق.",
        ]
        for text in cases:
            with self.subTest(text=text):
                self.assertEqual(
                    count_translationese_patterns(text),
                    {"yatimm_verbal_noun": 0, "in_addition_to_that": 0},
                )

    def test_quotes_and_inline_code_are_ignored(self) -> None:
        self.assertEqual(
            count_translationese_patterns(
                "كتب: «يتم إرسال الملف»، وكتب `بالإضافة إلى ذلك`، "
                "ثم أضاف: “يتم إرفاق الملحق”. يتم استلام الرد."
            ),
            {"yatimm_verbal_noun": 1, "in_addition_to_that": 0},
        )

    def test_cli_prints_counts_from_stdin_and_succeeds_on_matches(self) -> None:
        result = subprocess.run(
            [sys.executable, "-m", "taiseer_arabic.cli", "translationese", "-"],
            input="يتم إرسال الملف".encode("utf-8"),
            capture_output=True,
            check=True,
            timeout=10,
        )
        self.assertEqual(result.stderr, b"")
        self.assertEqual(
            json.loads(result.stdout),
            {"yatimm_verbal_noun": 1, "in_addition_to_that": 0},
        )


if __name__ == "__main__":
    unittest.main()
