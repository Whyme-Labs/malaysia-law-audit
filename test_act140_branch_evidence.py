"""Focused, synthetic controls for Act 140 source and page attribution."""
import unittest

from scripts.replay_act140_branch_evidence import check_page68, check_pages


class Act140BranchEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.page = (
            "81. An auditor under section 49 or to produce any book of account to any member "
            "of the Commission or other person specially authorized by the Minister. "
            "The clause records a fine not exceeding one unit.\n"
            "Penalties on evading rates\n"
            "82. A separate fine not exceeding *two units.\n"
            "List of all goods\n"
            "83. A subsequent provision.\n"
            "*NOTE—Previously ten units; see [Act A855]."
        )
        self.pages = {1: "Act 140 Penang Port Commission Act 1955 Up to 1 January 2006",
                      38: "49. (Deleted by Act A855).", 68: self.page,
                      88: "Act 140 Penang Port Commission Act 1967\n49 Act A855 30-09-1993\n"}

    def test_cover_body_and_adjacent_note(self):
        check_pages(self.pages)

    def test_catalogue_label_cannot_override_wrong_cover(self):
        self.pages[1] = self.pages[1].replace("Act 140", "Act 138")
        with self.assertRaisesRegex(ValueError, "wrong Act number"):
            check_pages(self.pages)

    def test_auditor_reference_alone_is_insufficient(self):
        p = self.page.replace("or to produce any book of account", "and other documents")
        with self.assertRaisesRegex(ValueError, "separate book-production"):
            check_page68(p)

    def test_a855_asterisk_moved_to_s81(self):
        p = self.page.replace("exceeding *two", "exceeding two").replace("exceeding one", "exceeding *one")
        with self.assertRaisesRegex(ValueError, "not anchored to the s82"):
            check_page68(p)

    def test_a855_table_date_must_belong_to_s49(self):
        self.pages[88] = self.pages[88].replace("49 Act A855", "48 Act A855")
        with self.assertRaisesRegex(ValueError, "s49 deletion marker or reprint table"):
            check_pages(self.pages)
