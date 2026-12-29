import json
import unittest
from datetime import date
from pathlib import Path

from taiseer_arabic import (
    Claim, Source, SourceTier, dialect_profile, format_sar, is_saudi_mobile,
    normalize, normalize_saudi_mobile, validate_text, verify_claims,
)
from taiseer_arabic.cli import main
from taiseer_arabic.sources import claims_from_json, tier_for_url

ROOT = Path(__file__).resolve().parents[1]


def codes(report):
    return {i.code for i in report.issues}


class ValidationTests(unittest.TestCase):
    def test_clean_text_passes(self):
        r = validate_text("مرحباً بكم، كيف يمكننا مساعدتك؟")
        self.assertTrue(r.ok)
        self.assertEqual(r.issues, [])

    def test_empty(self):
        self.assertIn("empty", codes(validate_text("  ")))

    def test_low_arabic_ratio(self):
        self.assertIn("no_arabic", codes(validate_text("This is English text only")))
        self.assertIn("low_arabic_ratio", codes(validate_text("This is mostly English text with one word عربي")))

    def test_presentation_forms_and_normalize(self):
        pdf_text = "ﻣﺮﺣﺒﺎ"  # مرحبا in presentation forms
        self.assertIn("presentation_forms", codes(validate_text(pdf_text)))
        self.assertEqual(normalize(pdf_text), "مرحبا")

    def test_lookalike_letters(self):
        text = "کتاب عربی"  # Persian keheh and yeh
        self.assertIn("lookalike_letter", codes(validate_text(text)))
        self.assertEqual(normalize(text), "كتاب عربي")

    def test_digits(self):
        self.assertIn("mixed_digits", codes(validate_text("الساعة 9 حتى ١٠ مساءً")))
        self.assertIn("digit_style", codes(validate_text("الساعة ١٠ مساءً", digits="western")))
        self.assertIn("persian_digits", codes(validate_text("الرقم ۴۵ هنا")))

    def test_latin_punctuation(self):
        self.assertIn("latin_punctuation", codes(validate_text("هل تحتاج مساعدة?")))

    def test_hidden_characters(self):
        r = validate_text("مرحبا‏ بكم​")
        self.assertIn("bidi_controls", codes(r))
        self.assertIn("zero_width", codes(r))
        self.assertEqual(normalize("مرحبا‏ بكم​"), "مرحبا بكم")

    def test_repeated_word_and_brackets(self):
        r = validate_text("ذهبت إلى إلى السوق (اليوم")
        self.assertIn("repeated_word", codes(r))
        self.assertIn("unbalanced_brackets", codes(r))

    def test_tatweel(self):
        self.assertIn("tatweel", codes(validate_text("مـــرحبا")))
        self.assertEqual(normalize("مـــرحبا"), "مرحبا")


class SourceTests(unittest.TestCase):
    def test_tiers(self):
        self.assertEqual(tier_for_url("https://www.stats.gov.sa/en"), SourceTier.PRIMARY)
        self.assertEqual(tier_for_url("https://my.gov.sa/"), SourceTier.PRIMARY)
        self.assertEqual(tier_for_url("https://en.wikipedia.org/wiki/Riyadh"), SourceTier.SECONDARY)
        self.assertEqual(tier_for_url("https://ksu.edu.sa/"), SourceTier.INSTITUTIONAL)
        self.assertEqual(tier_for_url("https://example.org/"), SourceTier.UNKNOWN)
        self.assertEqual(tier_for_url("https://example.com/"), SourceTier.UNKNOWN)
        self.assertEqual(tier_for_url("not a url"), SourceTier.UNKNOWN)

    def test_unsourced_claim(self):
        r = verify_claims([Claim("c1", "نما القطاع 12%")])
        self.assertEqual(r.results[0].status, "unsupported")

    def test_number_mismatch(self):
        c = Claim("c2", "عدد المستفيدين 4500", [Source("https://ksu.edu.sa/r", text="عدد المستفيدين 4200")])
        res = verify_claims([c]).results[0]
        self.assertEqual(res.status, "unsupported")
        self.assertIn("4500", res.findings[0])

    def test_number_match_across_digit_styles(self):
        c = Claim("c3", "عدد المستفيدين 4,500", [Source("https://ksu.edu.sa/r", text="عدد المستفيدين ٤٥٠٠")])
        self.assertEqual(verify_claims([c]).results[0].status, "supported")

    def test_weak_tier_and_stale(self):
        c = Claim(
            "c4", "الخبر صحيح",
            [Source("https://en.wikipedia.org/wiki/X", published=date(2020, 1, 1))],
            min_tier=SourceTier.PRIMARY, max_age_days=365,
        )
        res = verify_claims([c], today=date(2026, 12, 16)).results[0]
        self.assertEqual(res.status, "weak")
        self.assertIn("below PRIMARY", res.findings[0])
        self.assertIn("older than 365 days", res.findings[0])

    def test_quote(self):
        src = Source("https://spa.gov.sa/x", text="قال المتحدث: نعمل على تطوير الخدمات.")
        ok = Claim("q1", "تصريح", [src], quote="نعمل على تطوير الخدمات")
        bad = Claim("q2", "تصريح", [src], quote="أنجزنا كل الخدمات")
        r = verify_claims([ok, bad])
        self.assertEqual([x.status for x in r.results], ["supported", "unsupported"])

    def test_example_file(self):
        data = json.loads((ROOT / "examples" / "claims.json").read_text(encoding="utf-8"))
        summary = verify_claims(claims_from_json(data)).summary
        self.assertEqual(summary, {"supported": 1, "needs_review": 0, "insufficient_evidence": 0, "weak": 0, "unsupported": 2})


class SaudiTests(unittest.TestCase):
    def test_mobile(self):
        for n in ["0551234567", "+966551234567", "00966551234567", "966 55 123 4567", "٠٥٥١٢٣٤٥٦٧"]:
            self.assertEqual(normalize_saudi_mobile(n), "+966551234567", n)
        for n in ["0451234567", "05512345", "+971551234567"]:
            self.assertFalse(is_saudi_mobile(n), n)

    def test_sar(self):
        self.assertEqual(format_sar(1250.5), "1,250.50 ريال")
        self.assertEqual(format_sar(1250.5, arabic=False), "SAR 1,250.50")
        self.assertEqual(format_sar(1250.5, arabic_digits=True), "١٬٢٥٠٫٥٠ ريال")

    def test_dialect(self):
        self.assertEqual(dialect_profile("وش رايك نروح الحين؟").verdict, "saudi")
        eg = dialect_profile("أنا عايز أعرف دلوقتي")
        self.assertEqual(eg.verdict, "non_saudi_drift")
        self.assertEqual(set(eg.egyptian), {"عايز", "دلوقتي"})
        lv = dialect_profile("شو بدك هلق؟")
        self.assertEqual(lv.verdict, "non_saudi_drift")
        self.assertEqual(set(lv.levantine), {"شو", "بدك", "هلق"})
        self.assertEqual(dialect_profile("نرجو منكم مراجعة الطلب.").verdict, "no_dialect_markers")

    def test_dialect_word_boundaries(self):
        # "وين" must not match inside another word, "ليش" not inside "ليشمل"
        p = dialect_profile("يشمل ذلك ليشمل الجميع")
        self.assertEqual((p.saudi, p.shared), ({}, {}))

    def test_prompts_file_is_valid(self):
        lines = (ROOT / "resources" / "saudi-eval" / "prompts.jsonl").read_text(encoding="utf-8").splitlines()
        prompts = [json.loads(l) for l in lines if l.strip()]
        ids = [p["id"] for p in prompts]
        self.assertEqual(len(ids), len(set(ids)))
        for p in prompts:
            self.assertIn(p["target"], ("saudi", "formal"), p["id"])
            self.assertTrue(p["prompt"].strip(), p["id"])


class CliTests(unittest.TestCase):
    def test_validate_exit_code(self):
        self.assertEqual(main(["validate", str(ROOT / "examples" / "sample.txt"), "--digits", "western"]), 0)

    def test_verify_exit_code(self):
        self.assertEqual(main(["verify", str(ROOT / "examples" / "claims.json")]), 1)


if __name__ == "__main__":
    unittest.main()
