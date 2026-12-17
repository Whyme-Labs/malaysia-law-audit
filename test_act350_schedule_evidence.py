"""Focused layout controls for the Act 350 case; synthetic text, no source PDFs."""
import unittest

from scripts.replay_act350_schedule_evidence import check_pages, omitted_second_schedule_marker


class ScheduleMarkerTests(unittest.TestCase):
    def setUp(self):
        self.marker = ["Second Schedule", "", "[Section 17]", "", "(Omitted)", "", "Third Schedule"]
        self.pages = {
            1: "ACT 350 As at 1 October 2019",
            15: "(3) The regulations contained in the Third Schedule continue.\n"
                "17. (Omitted).\nSaving\n18. A distinct saving clause.\n*NOTE Example",
            16: "\n".join(self.marker + ["Children and Young Persons (Employment) Regulations 1966"]),
        }

    def test_known_boundary_and_separate_body(self):
        self.assertTrue(omitted_second_schedule_marker(self.marker, 2))
        check_pages(self.pages)

    def test_bracketed_marker_is_not_enough(self):
        self.assertFalse(omitted_second_schedule_marker(
            ["Second Schedule", "", "[Section 17]", "", "A substantive paragraph.",
             "(Omitted)", "Third Schedule"], 2))

    def test_marker_belongs_to_exact_line(self):
        self.assertFalse(omitted_second_schedule_marker(self.marker, 3))

    def test_same_count_marker_in_wrong_schedule(self):
        modified = ["First Schedule", *self.marker[1:]]
        self.assertFalse(omitted_second_schedule_marker(modified, 2))

    def test_duplicate_markers_are_ambiguous(self):
        self.assertFalse(omitted_second_schedule_marker(self.marker + ["[Section 17]"], 2))

    def test_body_reference_is_not_an_attachment_label(self):
        self.pages[15] = self.pages[15].replace("A distinct saving clause.", "See section 17.")
        with self.assertRaisesRegex(ValueError, "s18 body"):
            check_pages(self.pages)

    def test_real_schedule_reference_is_required_as_comparator(self):
        self.pages[15] = self.pages[15].replace("contained in the Third Schedule", "elsewhere")
        with self.assertRaisesRegex(ValueError, "Third Schedule comparator"):
            check_pages(self.pages)
