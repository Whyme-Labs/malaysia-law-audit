import unittest

from replay_act593_statement_evidence import check_pages


class StatementEvidenceTest(unittest.TestCase):
    def setUp(self):
        self.older = {
            1: "Act 593; Commissioner of Law Revision, Malaysia; up to 1 January 2006",
            72: "115. (1) Any Magistrate may record",
            108: "256. (1) Separate provision",
            175: "420. Case recorded under section 115 or 256 is\ntendered.\n421. Another provision",
        }
        self.later = {
            1: "Act 593; Commissioner of Law Revision, Malaysia; as at 1 October 2018",
            81: "115. (Deleted by Act A1274).",
            129: "256. (1) Separate provision",
            216: ("420. Case recorded under *section 115 or 256 is\ntendered.\n"
                  "421. Another provision\n"
                  "*NOTE: Section 115 has been deleted. Act A1274. 7 September 2007; see section 16."),
        }

    def test_old_and_new_pages_keep_the_two_references(self):
        check_pages(self.older, "older-reprint")
        check_pages(self.later, "later-reprint")

    def test_pair_must_be_in_section_420_itself(self):
        text = self.later[216].replace("115 or 256", "115", 1).replace(
            "421. Another provision", "421. Recorded under section 115 or 256 is tendered."
        )
        with self.assertRaisesRegex(ValueError, "s420 source alternatives missing"):
            check_pages({**self.later, 216: text}, "later-reprint")

    def test_neighboring_alternative_and_footnote_do_not_substitute(self):
        with self.assertRaisesRegex(ValueError, "separate s256 body missing"):
            check_pages({**self.later, 129: "Contents entry: 256. (1)"}, "later-reprint")
        with self.assertRaisesRegex(ValueError, "editorial deletion note missing"):
            check_pages({**self.later, 216: self.later[216].replace("section 16.", "section 17.")},
                        "later-reprint")

    def test_later_marker_does_not_substitute_for_older_section(self):
        with self.assertRaisesRegex(ValueError, "older s115 recording provision missing"):
            check_pages({**self.older, 72: self.later[81]}, "older-reprint")


if __name__ == "__main__":
    unittest.main()
