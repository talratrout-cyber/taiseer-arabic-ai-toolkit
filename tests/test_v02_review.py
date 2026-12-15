"""Regression tests for every problem found in the v0.2 review.

Each test reproduces a case the external reviewers (ChatGPT/Codex, Gemini)
or the advisory council found, and checks the fixed behaviour.
"""

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import date
from decimal import Decimal
from pathlib import Path

from taiseer_arabic import (
    Claim, Source, SourceTier, check_spelling, dialect_profile, format_sar,
    normalize, normalize_saudi_mobile, validate_text, verify_claims,
)
from taiseer_arabic.cli import main


def codes(text, **kw):
    return {i.code for i in validate_text(text, **kw).issues}


class ProtectedSpanTests(unittest.TestCase):
    def test_links_emails_and_brand_names(self):
        for text in [
            "تم إطلاق Microsoft Teams Premium و Copilot Studio في المنصة",
            "للتواصل: support@example.com",
            "راجع الرابط https://example.com/طلب?x=1,2 للتفاصيل",
        ]:
            with self.subTest(text=text):
                report = validate_text(text)
                self.assertTrue(report.ok, report.as_dict())
                self.assertNotIn("latin_punctuation", codes(text))

    def test_list_labels_are_not_brackets(self):
        text = "أ) التسجيل في المنصة\nب) رفع المستندات\n١) المراجعة"
        self.assertNotIn("unbalanced_brackets", codes(text))
        self.assertIn("unbalanced_brackets", codes("يتم التسجيل (في المنصة"))

    def test_ellipsis_not_space_before_punctuation(self):
        self.assertNotIn("space_before_punctuation", codes("وانتظرنا ..."))
        self.assertIn("space_before_punctuation", codes("وانتظرنا ."))


class UnicodeTests(unittest.TestCase):
    def test_bom_is_not_an_error(self):
        report = validate_text("﻿السلام عليكم")
        self.assertTrue(report.ok)
        self.assertNotIn("presentation_forms", codes("﻿السلام عليكم"))
        self.assertEqual(normalize("﻿السلام"), "السلام")

    def test_bom_inside_text_is_zero_width(self):
        self.assertIn("zero_width", codes("السلام﻿عليكم"))

    def test_normalize_keeps_other_notation(self):
        # Only presentation forms are converted; م² and ½ stay as they are.
        self.assertEqual(normalize("المساحة ٥ م² و½ ﻻ"), "المساحة ٥ م² و½ لا")

    def test_hijri_suffix_is_not_tatweel(self):
        for text in ["صدر القرار في ١٤٤٧/٠٥/٠١هـ", "عام 1447 هـ", "1447هـ"]:
            with self.subTest(text=text):
                self.assertNotIn("tatweel", codes(text))
                self.assertIn("هـ", normalize(text))
        self.assertIn("tatweel", codes("جمــيل"))
        self.assertEqual(normalize("جمــيل في 1447هـ"), "جميل في 1447هـ")

    def test_no_letters(self):
        self.assertIn("no_arabic", codes("ـــ"))


class RepeatedWordTests(unittest.TestCase):
    def test_emphasis_is_not_flagged(self):
        for text in ["لا لا، ما يحتاج", "نعم نعم", "شكرًا شكرًا", "مَن مِن الطلاب حضر؟"]:
            with self.subTest(text=text):
                self.assertNotIn("repeated_word", codes(text))

    def test_accidental_repeat(self):
        self.assertIn("repeated_word", codes("ذهبت إلى إلى المكتب"))
        self.assertNotIn("repeated_word", codes("ذهبت إلى\nإلى المكتب"))


class SpellingReviewTests(unittest.TestCase):
    def test_correct_words_not_flagged(self):
        for text in [
            "وَالَى بين الاجتماعين",
            "وَانْهَ عن المنكر",
            "اُدْنِي منّي",
            "أخِّري الموعد قليلًا",
        ]:
            with self.subTest(text=text):
                self.assertEqual(check_spelling(text), [])

    def test_definite_forms_still_flagged(self):
        issues = check_spelling("الحد الادني والمرة الاخري")
        self.assertEqual(issues[0].examples, ["الادني → الأدنى", "الاخري → الأخرى"])


class DialectReviewTests(unittest.TestCase):
    def test_drift_is_never_hidden(self):
        p = dialect_profile("وش رأيك؟ وش نسوي دحين؟ عايز أعرف دلوقتي")
        self.assertEqual(p.verdict, "non_saudi_drift")
        self.assertEqual(set(p.egyptian), {"عايز", "دلوقتي"})
        self.assertEqual(set(p.saudi), {"وش", "دحين"})

    def test_quotes_are_ignored(self):
        p = dialect_profile("قال العميل: «شو بدك هلق؟» وسنرد عليه.")
        self.assertEqual(p.verdict, "no_dialect_markers")
        self.assertEqual(p.quoted_ignored, 1)
        self.assertTrue(dialect_profile("قال: «شو بدك هلق؟»", include_quotes=True).has_drift)

    def test_msa_words_are_not_dialect(self):
        for text in [
            "أبغي الوصول إلى حل",
            "تُكفى مؤونة السفر",
            "أُوِيَ إلى مكان آمن",
            "وقّع مشان الشمري الخطاب",
            "منذ ذلك الحين",
        ]:
            with self.subTest(text=text):
                self.assertEqual(dialect_profile(text).verdict, "no_dialect_markers")

    def test_prefixed_markers(self):
        self.assertEqual(set(dialect_profile("وابغى أعرف فدحين").saudi), {"ابغى", "دحين"})
        self.assertEqual(set(dialect_profile("وعايز أعرف").egyptian), {"عايز"})


class TargetTests(unittest.TestCase):
    def test_saudi_target_reports_drift_only(self):
        report = validate_text("وش رأيك؟ عايز أعرف دلوقتي", target="saudi")
        drift = [i for i in report.issues if i.code == "dialect_drift"]
        self.assertEqual(len(drift), 1)
        self.assertEqual(drift[0].examples, ["دلوقتي", "عايز"])

    def test_saudi_target_accepts_everyday_saudi(self):
        for text in [
            "وش رأيك نروح بكرة؟ ابغى أعرف اذا فيه وقت.",
            "هلا والله، ايش الأخبار؟ وين صرت؟",
            "مدري والله، يمديك تمر علي دحين؟",
            "كتب العميل: «عايز أعرف السعر» وبنرد عليه.",
        ]:
            with self.subTest(text=text):
                self.assertEqual(codes(text, target="saudi"), set())

    def test_saudi_target_skips_msa_spelling(self):
        self.assertNotIn("spelling_hamza", codes("اذا تبي نروح الى البحر", target="saudi"))
        self.assertIn("spelling_hamza", codes("اذا تبي نروح الى البحر", target="saudi", spelling=True))

    def test_unknown_target(self):
        with self.assertRaises(ValueError):
            validate_text("نص", target="egyptian")


class FormalTests(unittest.TestCase):
    # Correct formal Saudi Arabic. Every formal rule must stay silent here.
    CORRECT = [
        "السلام عليكم ورحمة الله وبركاته، وبعد:",
        "نفيدكم بأنه تم استلام طلبكم رقم 2045 بتاريخ 1447/05/01هـ الموافق 2025/10/23م.",
        "نأمل الاطلاع على المرفق واتخاذ اللازم.",
        "يرجى الالتزام بالمواعيد المحددة، وللاستفسار يمكنكم التواصل عبر البريد info@example.com.",
        "وتقبلوا خالص التحية والتقدير.",
        "معالي الوزير المحترم",
        "بناءً على التوجيهات الصادرة، تقرر اعتماد الخطة.",
        "قال العميل في رسالته: «وش السالفة؟» ونود الرد عليه رسميًا.",
        "إن شاء الله يتم الانتهاء من المشروع قبل نهاية العام.",
        "تم إنشاء اللجنة وإعداد التقرير وإصدار القرار والإطلاع عليه.",
        "يعقد الاجتماع يوم الأحد 2026/12/20م الساعة 10:00 صباحًا.",
        "آخر موعد للتقديم 30/12/1447هـ.",
        "نشكر لكم تعاونكم، ونأمل استمرار التنسيق في الاستراتيجية الوطنية.",
        "نرفق لكم الاتفاقية بعد الاتفاق على بنودها، وللاتصال بنا يرجى استخدام الرقم الموحد.",
        "انظر المرجع [1] والملحق (ب).",
        "صدر في عام 1447هـ الموافق عام 2026م.",
        "إنشاء الله للكون دليل على عظمته.",
    ]

    def test_correct_formal_text_is_clean(self):
        for text in self.CORRECT:
            with self.subTest(text=text):
                self.assertEqual(codes(text, target="formal"), set())

    def test_placeholders(self):
        for text in [
            "عزيزنا {{recipient_name}}",
            "الموضوع: [اكتب الموضوع هنا]",
            "الاسم: ________",
            "التاريخ: TBD",
            "المرسل إليه: <اسم المستلم>",
        ]:
            with self.subTest(text=text):
                self.assertIn("placeholder", codes(text, target="formal"))

    def test_colloquial_in_formal(self):
        report = validate_text("نبغى نعرف وش صار في الطلب عشان نكمل", target="formal")
        issue = next(i for i in report.issues if i.code == "colloquial_in_formal")
        self.assertEqual(issue.examples, ["عشان", "وش"])

    def test_hamzat_wasl(self):
        report = validate_text("تم إستلام الطلب، ونرجو إتخاذ اللازم والإلتزام بالموعد وللإستفسار راسلونا.", target="formal")
        issue = next(i for i in report.issues if i.code == "hamzat_wasl")
        self.assertEqual(issue.examples, [
            "إستلام → استلام", "إتخاذ → اتخاذ", "والإلتزام → والالتزام", "وللإستفسار → وللاستفسار",
        ])

    def test_fixed_phrases(self):
        report = validate_text("بناءا على طلبكم، وانشاء الله نرد قريبًا.", target="formal")
        issue = next(i for i in report.issues if i.code == "formal_phrase")
        self.assertEqual(issue.examples, ["بناءا على → بناءً على", "انشاء الله → إن شاء الله"])

    def test_dates(self):
        for text in ["الموعد 2026/02/30م", "الموعد 1447/13/01هـ", "الموعد 1447/05/31هـ", "الموعد 31/04/2026"]:
            with self.subTest(text=text):
                self.assertIn("invalid_date", codes(text, target="formal"))
        for text in ["صدر عام 2026هـ", "الموعد 2026/05/01هـ"]:
            with self.subTest(text=text):
                self.assertIn("wrong_era", codes(text, target="formal"))
        self.assertIn("invalid_date", codes("الموعد 31/02/1899", target="formal"))

    def test_formal_checks_only_with_target(self):
        self.assertNotIn("placeholder", codes("عزيزنا {{name}}"))


class SourceReviewTests(unittest.TestCase):
    EDU = "https://ksu.edu.sa/report"

    def test_url_without_text_is_not_supported(self):
        res = verify_claims([Claim("c", "تم اعتماد القرار", [Source(self.EDU)])]).results[0]
        self.assertEqual(res.status, "insufficient_evidence")

    def test_claim_without_number_or_quote_needs_review(self):
        res = verify_claims([Claim("c", "تم اعتماد القرار", [Source(self.EDU, text="تم اعتماد القرار")])]).results[0]
        self.assertEqual(res.status, "needs_review")

    def test_unknown_domains_are_not_institutional(self):
        res = verify_claims([Claim("c", "بلغ العدد 50", [Source("https://example.org", text="بلغ العدد 50")])]).results[0]
        self.assertEqual(res.status, "weak")

    def test_number_formats(self):
        def status(claim, source):
            return verify_claims([Claim("c", claim, [Source(self.EDU, text=source)])]).results[0].status
        self.assertEqual(status("بلغ العدد 4500", "بلغ العدد 4,500.00"), "supported")
        self.assertEqual(status("بلغ العدد ٤٬٥٠٠", "بلغ العدد 4500"), "supported")
        self.assertEqual(status("بلغت النسبة ٥٪", "بلغ السعر ٥ ريالات"), "unsupported")
        self.assertEqual(status("بلغ ١,٢ مليون", "بلغ 12 مليون"), "unsupported")

    def test_evidence_must_come_from_one_source(self):
        claim = Claim("c", "نما القطاع 12% في 2025", [
            Source(self.EDU, text="نما القطاع 12%"),
            Source("https://stats.gov.sa/x", text="في عام 2025"),
        ])
        self.assertEqual(verify_claims([claim]).results[0].status, "unsupported")

    def test_ineligible_source_cannot_supply_evidence(self):
        claim = Claim("c", "بلغ العدد 50", [
            Source("https://en.wikipedia.org/wiki/X", text="بلغ العدد 50"),
            Source(self.EDU, text="نص آخر"),
        ])
        self.assertEqual(verify_claims([claim]).results[0].status, "unsupported")

    def test_future_publication_date(self):
        claim = Claim("c", "بلغ العدد 50", [Source(self.EDU, published=date(2030, 1, 1), text="بلغ العدد 50")])
        self.assertEqual(verify_claims([claim], today=date(2026, 12, 16)).results[0].status, "weak")

    def test_loose_quote(self):
        src = Source("https://spa.gov.sa/x", text="نعمل على تطوير الخدمات")
        exact = Claim("q", "تصريح", [src], quote="نَعمل على تطوير الخدمات")
        loose = Claim("q", "تصريح", [src], quote="نَعمل على تطوير الخدمات", quote_match="loose")
        self.assertEqual([r.status for r in verify_claims([exact, loose]).results], ["unsupported", "supported"])


class SaudiHelperTests(unittest.TestCase):
    def test_full_width_digits_rejected(self):
        self.assertIsNone(normalize_saudi_mobile("０５５１２３４５６７"))
        self.assertIsNone(normalize_saudi_mobile("05512345678"))

    def test_format_sar(self):
        self.assertEqual(format_sar("2.675"), "2.68 ريال")
        self.assertEqual(format_sar(Decimal("1250.5"), style="ر.س"), "1,250.50 ر.س")
        self.assertEqual(format_sar(1250, decimals=0), "1,250 ريال")
        for bad in (float("inf"), float("nan")):
            with self.assertRaises(ValueError):
                format_sar(bad)
        with self.assertRaises(ValueError):
            format_sar(10, style="SR")


class CliReviewTests(unittest.TestCase):
    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_bom_file(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "bom.txt"
            f.write_bytes("﻿السلام عليكم".encode("utf-8"))
            code, out, _ = self.run_cli("validate", str(f))
            self.assertEqual(code, 0)
            self.assertTrue(json.loads(out)["ok"])

    def test_missing_file(self):
        code, _, err = self.run_cli("validate", "no-such-file.txt")
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(err)["error"], "file_not_found")

    def test_not_utf8(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "cp1256.txt"
            f.write_bytes("السلام".encode("cp1256"))
            code, _, err = self.run_cli("validate", str(f))
            self.assertEqual((code, json.loads(err)["error"]), (2, "not_utf8"))

    def test_invalid_json(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "c.json"
            f.write_text("[{", encoding="utf-8")
            code, _, err = self.run_cli("verify", str(f))
            self.assertEqual((code, json.loads(err)["error"]), (2, "invalid_json"))
            f.write_text('[{"text": "x"}]', encoding="utf-8")
            code, _, err = self.run_cli("verify", str(f))
            self.assertEqual((code, json.loads(err)["error"]), (2, "invalid_claims"))

    def test_target_option(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "t.txt"
            f.write_text("الموضوع: [اكتب الموضوع هنا]", encoding="utf-8")
            code, out, _ = self.run_cli("validate", str(f), "--target", "formal")
            self.assertEqual(code, 1)
            self.assertEqual(json.loads(out)["target"], "formal")


class CodexSecondReviewTests(unittest.TestCase):
    """Defects found by the second ChatGPT/Codex review of v0.2."""

    def test_correct_formal_text(self):
        for text in [
            "راجع [الوضع الحالي].",
            "راجع [باسم محمد].",
            "بلغ طول الطريق 1447 م.",
            "سقطت القسطنطينية سنة 1453م.",
            "هذا من إنشاء الله تعالى.",
            "نال ثمرة كَدِّهِ.",
            "هذا أَبْغَى القوم.",
            "انظر (https://example.org).",
            "راجعت https://example.org/\u06a9",
            "صدر القرار في 1453/05/31.",
        ]:
            with self.subTest(text=text):
                self.assertEqual(codes(text, target="formal"), set())

    def test_vowelled_imperatives_not_corrected(self):
        for text in ["انْهَ عن المنكر.", "فَانْهَ عن المنكر."]:
            with self.subTest(text=text):
                self.assertEqual(check_spelling(text), [])
        self.assertTrue(check_spelling("انه عن المنكر"))  # unvowelled stays a likely slip

    def test_saudi_target_edge_cases(self):
        for text in [
            "تسبب فشو المرض في إغلاق المدارس.",
            "راجع HTTPS://example.org/شو",
            "قال: «مرحبًا\nشو بدك؟»",
        ]:
            with self.subTest(text=text):
                self.assertEqual(codes(text, target="saudi"), set())

    def test_hijri_suffix_needs_word_end(self):
        self.assertEqual(normalize("في 2026 هـناك تغيير"), "في 2026 هناك تغيير")

    def test_one_source_must_hold_all_evidence(self):
        u = "https://stats.gov.sa"
        claim = Claim("x", "5", [Source(u, text="5"), Source(u, text="نعم")], quote="نعم")
        res = verify_claims([claim]).results[0]
        self.assertEqual((res.status, res.evidence_source), ("unsupported", None))
        both = Claim("x", "5", [Source(u, text="5"), Source(u, text="5 نعم")], quote="نعم")
        self.assertEqual(verify_claims([both]).results[0].evidence_source, 1)

    def test_numbers(self):
        u = "https://stats.gov.sa"
        def status(claim, source):
            return verify_claims([Claim("x", claim, [Source(u, text=source)])]).results[0].status
        self.assertEqual(status("-5%", "5%"), "unsupported")
        self.assertEqual(status("انخفض −5%", "انخفض -5%"), "supported")
        self.assertEqual(status("12345678901234567890123456789", "12345678901234567890123456788"), "unsupported")
        self.assertEqual(status("بين 2020-2025", "من 2020 إلى 2025"), "supported")
        self.assertEqual(status("في 2024 و2025", "عام 2024 وعام 2025"), "supported")

    def test_quote_cannot_start_inside_a_word(self):
        u = "https://stats.gov.sa"
        res = verify_claims([Claim("x", "قول", [Source(u, text="المُعتمد")], quote="عتمد")]).results[0]
        self.assertEqual(res.status, "unsupported")

    def test_bad_urls(self):
        for url, tier in [("https://[", None), ("https://", SourceTier.PRIMARY)]:
            with self.subTest(url=url):
                res = verify_claims([Claim("x", "5", [Source(url, text="5", tier=tier)])]).results[0]
                self.assertEqual(res.status, "weak")

    def test_blank_source_text(self):
        res = verify_claims([Claim("x", "قول", [Source("https://stats.gov.sa", text="   ")])]).results[0]
        self.assertEqual(res.status, "insufficient_evidence")

    def test_large_amount(self):
        self.assertEqual(format_sar(10**26), "100,000,000,000,000,000,000,000,000.00 ريال")

    def test_cli_rejects_malformed_claims(self):
        for data in ['{}', '[{"id":"x","text":"5","quote_match":"bad"}]',
                     '[{"id":"x","text":null,"sources":[{"url":"https://stats.gov.sa","text":"5"}]}]',
                     '[{"id":"x","text":"5","min_tier":"TOP"}]',
                     '[{"id":"x","text":"5","sources":[{"url":"https://a.gov.sa","published":"yesterday"}]}]']:
            with self.subTest(data=data), tempfile.TemporaryDirectory() as d:
                f = Path(d) / "c.json"
                f.write_text(data, encoding="utf-8")
                out, err = io.StringIO(), io.StringIO()
                with redirect_stdout(out), redirect_stderr(err):
                    code = main(["verify", str(f), "--strict"])
                self.assertEqual((code, json.loads(err.getvalue())["error"]), (2, "invalid_claims"))


if __name__ == "__main__":
    unittest.main()
