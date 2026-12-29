"""v0.3: words v0.2 missed, and the correct sentences the new rules must not flag."""

import unittest

from taiseer_arabic import dialect_profile, validate_text


def codes(text, **kw):
    return {i.code for i in validate_text(text, **kw).issues}


def examples(text, code, target="formal"):
    return [e for i in validate_text(text, target=target).issues if i.code == code for e in i.examples]


class DriftTests(unittest.TestCase):
    def test_new_drift_words(self):
        for text, origin, word in [
            ("وين الملف بتاعك؟", "egyptian", "بتاعك"),
            ("الشركة بتاعتنا جديدة", "egyptian", "بتاعتنا"),
            ("الطلب هيوصل اليوم", "egyptian", "هيوصل"),
            ("السعر هيكون أقل", "egyptian", "هيكون"),
            ("إذا بدك نساعدك كلمنا", "levantine", "بدك"),
            ("بدك تعرف السعر؟", "levantine", "بدك"),
            ("شو بدكم؟", "levantine", "بدكم"),
            ("لو بدك نرسله", "levantine", "بدك"),
            ("كم حبة بدك؟", "levantine", "بدك"),
        ]:
            with self.subTest(text=text):
                self.assertIn(word, dialect_profile(text).drift[origin])
                self.assertIn("dialect_drift", codes(text, target="saudi"))
                self.assertIn("colloquial_in_formal", codes(text, target="formal"))

    def test_correct_msa_is_not_drift(self):
        for text in [
            "قامت القوات بدك المواقع",
            "أمر القائد بدك تحصينات العدو",
            "أمر القائد بدك الحصون",
            "نما عقلًا وبدنا",
            "هيكل الشركة الجديد",
            "صدر القرار عام 1447هـ ويكون نافذًا",
        ]:
            with self.subTest(text=text):
                self.assertEqual(dialect_profile(text).verdict, "no_dialect_markers")


class ColloquialInFormalTests(unittest.TestCase):
    def test_flagged_in_formal_accepted_in_saudi(self):
        for text, word in [
            ("نرسل لكم الملف الحين", "الحين"),
            ("الحين نبدأ التسجيل", "الحين"),
            ("نرسل الملف بكرة الصبح", "بكرة"),
            ("موعدنا بكرة", "بكرة"),
            ("نرد عليكم اليوم أو بكرة", "بكرة"),
            ("طيب، نبدأ العمل", "طيب"),
            ("وصل الطلب. طيب، ما الخطوة التالية؟", "طيب"),
            ("ليش كذا", "كذا"),
            ("ترى لازم نسلم التقرير", "ترى"),
            ("فين التقرير", "فين"),
            ("الطلب مش جاهز", "مش"),
        ]:
            with self.subTest(text=text):
                self.assertIn(word, examples(text, "colloquial_in_formal"))
                self.assertNotIn("dialect_drift", codes(text, target="saudi"))

    def test_correct_formal_sentences(self):
        for text in [
            "منذ ذلك الحين تطورت الخدمة.",
            "تصدر التقارير بين الحين والآخر.",
            "وبين الحين والحين تعقد اللجنة اجتماعًا.",
            "كان المشروع في ذلك الحين قيد الدراسة.",
            "إلى أن يأتي الحين المناسب.",
            "يهتم النادي بكرة القدم.",
            "نلتقي بكرة القدم كل عام.",
            "زاد الاهتمام بكرة المغرب.",
            "سبحوه بكرة وأصيلًا.",
            "استبدلت بكرة الخيط.",
            "هذا عمل طيب، ونشكركم عليه.",
            "طيب الله أوقاتكم.",
            "بلغ العدد كذا وكذا.",
            "وكذا الحال في بقية المناطق.",
            "ترى الوزارة أن المشروع مهم.",
            "ترى اللجنة ما يلي.",
            "صدرت رواية هاكلبيري فين بالعربية.",
            "وأيد المجلس القرار.",
            "وايد المجلس القرار.",
            "أبشر منصة حكومية.",
            "حضر زين الاجتماع.",
            "لم يحن الحين بعد.",
            "لو بدنا أقوى لصبر.",
            "ارتدى زي كذا وكذا.",
            "ومن الحين إلى الحين نراجع الخطة.",
            "جاؤوا على بكرة أبيهم.",
        ]:
            with self.subTest(text=text):
                self.assertNotIn("colloquial_in_formal", codes(text, target="formal"))
                self.assertEqual(dialect_profile(text).verdict, "no_dialect_markers")

    def test_quotes_are_ignored(self):
        self.assertNotIn("colloquial_in_formal", codes("قال: «طيب، إذا بدك نرسله الحين».", target="formal"))


class FormalSpellingTests(unittest.TestCase):
    def test_new_wasl_nouns(self):
        for wrong, right in [
            ("الإستراحة", "الاستراحة"), ("إستشارة", "استشارة"), ("والإقتصادية", "والاقتصادية"),
            ("للإشتراك", "للاشتراك"), ("إنتخابات", "انتخابات"), ("بإحترام", "باحترام"),
        ]:
            with self.subTest(wrong=wrong):
                self.assertEqual(examples(f"نص {wrong} هنا", "hamzat_wasl"), [f"{wrong} → {right}"])

    def test_measure_four_nouns_are_correct(self):
        text = "إنتاج إنتان إنعام إكرام إرسال إشراف إنجاز إلزام إتمام إحضار إعلام إسهام إشراك إلحاق إلصاق إقناع"
        self.assertNotIn("hamzat_wasl", codes(text, target="formal"))

    def test_tanween_on_hamza(self):
        for text, hit in [
            ("يبدأ العمل ابتداءا من الأحد", "ابتداءا → ابتداءً"),
            ("إبتداءا من الأحد", "إبتداءا → ابتداءً"),
            ("الساعة الثامنة مساءا.", "مساءا → مساءً"),
            ("سواءا حضر أم غاب", "سواءا → سواءً"),
        ]:
            with self.subTest(text=text):
                self.assertIn(hit, examples(text, "formal_phrase"))
        for text in ["ابتداءً من الأحد", "مساءً", "سواء حضر أم غاب", "لقاءا الفريقين", "بناءا المدرسة"]:
            with self.subTest(text=text):
                self.assertNotIn("formal_phrase", codes(text, target="formal"))

    def test_monday(self):
        for text in ["يوم الاثنين", "يومي الاثنين والأربعاء"]:
            issue = next(i for i in validate_text(text, target="formal").issues if i.code == "day_name")
            self.assertEqual(issue.severity, "info")
        for text in ["يوم الإثنين", "حضر الاثنين معًا", "الموظفين الاثنين"]:
            with self.subTest(text=text):
                self.assertNotIn("day_name", codes(text, target="formal"))


if __name__ == "__main__":
    unittest.main()
