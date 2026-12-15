"""Regression tests from the issue #6 word-list review.

Every sentence here is correct Arabic that an earlier version flagged.
"""

import unittest

from taiseer_arabic import check_spelling, dialect_profile
from taiseer_arabic.saudi import (
    EGYPTIAN_MARKERS, LEVANTINE_MARKERS, SAUDI_MARKERS, SHARED_MARKERS, _fold,
)
from taiseer_arabic.spelling import HAMZA

CORRECT_SENTENCES = [
    # ك / ب / ل read as a prefix
    "كانت الشركة ناجحة",
    "كانا صديقين",
    "بانت الحقيقة",
    "لانت قلوبهم",
    "لامس الطفل الماء",
    "صرح جيروم باول اليوم",
    "الأمر باين",
    "بلغه الخبر",
    # bare ه-final words meaning "his / its"
    "تقدم في سنه",
    "خدمه بإخلاص طوال عمره",
    "سلك طريقه إلى العمل",
    "لا أفهم منطقه",
    "بلغ مجموعه مئة",
    "وصل إلى جامعه",
    "اداره بحكمة",
    # valid final ya
    "السطح المستوي",
    "سطح مستوي",
]

MSA_NOT_DIALECT = [
    "منذ ذلك الحين",
    "بين الحين والآخر",
    "هذه الكمية تكفي",
    "لا تكفي الميزانية",
    "أوى إلى فراشه",
    "آوي إلى ركن شديد",
    "أبشر بالخير",
    "سجل في منصة أبشر",
    "حياك الله",
    "بدى واضحا",
]


class FalseAlarmTests(unittest.TestCase):
    def test_correct_sentences_not_flagged(self):
        for s in CORRECT_SENTENCES:
            with self.subTest(s=s):
                self.assertEqual(check_spelling(s), [])

    def test_msa_not_read_as_dialect(self):
        for s in MSA_NOT_DIALECT:
            with self.subTest(s=s):
                self.assertEqual(dialect_profile(s).leaning, "no_dialect_markers")


class MappingTests(unittest.TestCase):
    def test_imam_and_aan(self):
        self.assertIn("إمام", HAMZA["امام"])
        self.assertIn("آن", HAMZA["ان"])

    def test_still_catches_real_slips(self):
        codes = {i.code for i in check_spelling("وصلت الرساله الى الشركه فى الموعد")}
        self.assertEqual(codes, {"spelling_hamza", "spelling_ta_marbuta", "spelling_alef_maqsura"})


class DialectTests(unittest.TestCase):
    def test_no_double_count(self):
        self.assertEqual(sum(dialect_profile("ابغى قهوة").saudi.values()), 1)

    def test_folded_keys_unique_within_and_across_lists(self):
        seen = {}
        for name, table in [("saudi", SAUDI_MARKERS), ("egyptian", EGYPTIAN_MARKERS),
                            ("levantine", LEVANTINE_MARKERS), ("shared", SHARED_MARKERS)]:
            for key in table:
                folded = _fold(key)
                self.assertNotIn(folded, seen, f"{key} ({name}) collides with {seen.get(folded)}")
                seen[folded] = f"{key} ({name})"

    def test_shared_words_not_scored(self):
        p = dialect_profile("وين رايح؟ ليش؟ يعطيك العافية")
        self.assertEqual(p.verdict, "colloquial")
        self.assertEqual(set(p.shared), {"وين", "ليش", "يعطيك العافيه"})

    def test_hijazi_not_called_egyptian(self):
        p = dialect_profile("ايش كده؟ فيه ناس كتير")
        self.assertFalse(p.has_drift)
        self.assertEqual(p.verdict, "colloquial")

    def test_new_markers(self):
        self.assertEqual(dialect_profile("دحين مدري وش السالفة").leaning, "saudi")
        self.assertEqual(set(dialect_profile("النهارده مفيش وقت").egyptian), {"النهارده", "مفيش"})
        # مشان is also a family name, so only هيك counts here.
        self.assertEqual(set(dialect_profile("هيك أحسن مشان الولاد").levantine), {"هيك"})


if __name__ == "__main__":
    unittest.main()
