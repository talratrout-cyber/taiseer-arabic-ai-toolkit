import unittest

from taiseer_arabic import check_spelling, validate_text
from taiseer_arabic.spelling import ALEF_MAQSURA, HAMZA, TA_MARBUTA


def by_code(text):
    return {i.code: i for i in check_spelling(text)}


class HamzaTests(unittest.TestCase):
    def test_flags_missing_hamza(self):
        issue = by_code("ذهبت الى السوق اذا سمحت")["spelling_hamza"]
        self.assertEqual(issue.count, 2)
        self.assertIn("الى → إلى", issue.examples)
        self.assertIn("اذا → إذا", issue.examples)

    def test_correct_hamza_not_flagged(self):
        self.assertEqual(check_spelling("ذهبت إلى السوق إذا سمحت، أو غدًا"), [])

    def test_prefix(self):
        issue = by_code("وبأقل جهد، وباكثر من طريقة")["spelling_hamza"]
        self.assertIn("وباكثر → وبأكثر", issue.examples)
        self.assertEqual(issue.count, 1)  # "وبأقل" is already correct

    def test_short_word_not_stripped_from_longer_word(self):
        # "واو" is the letter waw, not و + "او"
        self.assertEqual(check_spelling("حرف الواو وحرف واو"), [])


class TaMarbutaTests(unittest.TestCase):
    def test_flags(self):
        issue = by_code("تعمل الشركه في المملكه العربيه السعوديه")["spelling_ta_marbuta"]
        self.assertEqual(issue.count, 4)
        self.assertIn("الشركه → الشركة", issue.examples)

    def test_lil_prefix(self):
        issue = by_code("قدمنا طلبًا للحكومه")["spelling_ta_marbuta"]
        self.assertIn("للحكومه → للحكومة", issue.examples)

    def test_words_that_really_end_in_ha_are_not_flagged(self):
        self.assertEqual(check_spelling("الله والوجه والتوجيه والمياه والانتباه والفقه"), [])


class AlefMaqsuraTests(unittest.TestCase):
    def test_flags_both_directions(self):
        issue = by_code("هذا فى المستشفي حتي الصباح")["spelling_alef_maqsura"]
        self.assertEqual(issue.count, 3)
        self.assertIn("فى → في", issue.examples)
        self.assertIn("حتي → حتى", issue.examples)

    def test_ambiguous_words_not_flagged(self):
        # علي (a name), لدي، مبني، معني are valid with final ya
        self.assertEqual(check_spelling("قال علي إن لدي مبنى مبني والأمر معني به"), [])


class IntegrationTests(unittest.TestCase):
    def test_validate_includes_spelling_as_info(self):
        r = validate_text("تعمل الشركه في المدينه")
        codes = {i.code for i in r.issues}
        self.assertIn("spelling_ta_marbuta", codes)
        self.assertTrue(r.ok)  # info only, never an error

    def test_validate_can_skip_spelling(self):
        r = validate_text("تعمل الشركه في المدينه", spelling=False)
        self.assertEqual(r.issues, [])

    def test_diacritics_and_tatweel_ignored(self):
        self.assertIn("spelling_hamza", by_code("ذهبـــتُ الـى البيت"))

    def test_tables_have_no_self_mappings(self):
        for table in (HAMZA, TA_MARBUTA, ALEF_MAQSURA):
            for wrong, right in table.items():
                self.assertNotIn(wrong, [r.strip() for r in right.split("/")], wrong)


if __name__ == "__main__":
    unittest.main()
