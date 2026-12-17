"""Synthetic tests for selected historical scope boundaries, not citizenship law."""
import unittest

from scripts.verify_art17_retained_references import check_locator


class Art17LocatorTests(unittest.TestCase):
    def test_two_temporal_boundaries_are_distinct(self):
        check_locator("inactive-16", [
            "# Synthetic article", "28. (1) For the purposes of the foregoing provisions of this Chapter",
            "(a) A person before Merdeka Day shall be treated in this example, "
            "if he was not born within the Federation, as registered under Article 17.",
        ])
        check_locator("inactive-17", [
            *[""] * 7, "(4) A person born before Malaysia Day and not born in the territories "
            "specified: Article 25 shall apply to him as if registered under Article 16A or 17.",
        ])

    def test_any_article17_reference_is_not_enough(self):
        with self.assertRaisesRegex(ValueError, "scope boundary"):
            check_locator("inactive-17", [*[""] * 7, "(4) A person may register under Article 17."])

    def test_chapter_wide_preconditions_cannot_be_dropped(self):
        with self.assertRaisesRegex(ValueError, "scope boundary"):
            check_locator("inactive-16", [
                "# Synthetic article", "28. (1) For any purpose",
                "(a) A person before Merdeka Day shall be treated in this example, "
                "if he was not born within the Federation, as registered under Article 17.",
            ])

    def test_distinct_article25_clauses_are_not_interchangeable(self):
        with self.assertRaisesRegex(ValueError, "wrong clause locator"):
            check_locator("inactive-14", [
                *[""] * 5, "(2) A citizen by registration under Article 16A or 17.",
            ])

    def test_particular_office_is_not_any_appointment(self):
        with self.assertRaisesRegex(ValueError, "scope boundary"):
            check_locator("inactive-18", [
                *[""] * 10, "(7) A citizen by naturalization or by registration under Article 17 "
                "shall not be appointed to an unspecified office.",
            ])
