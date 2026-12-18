"""Offline checks on synthetic text, without the downloaded PDF."""
import unittest

from replay_act641_s35_label_evidence import check_layout, check_pdf


LAYOUT = """ Chemical Weapons Convention    27
35. (1)\u2002First clause.
  (2)\u2002Second clause.
  (3)\u2002Third clause.
  (4)\u2002One sentence names subsection (1), (2) or (3)
next line.
36. (1)\u2002Outside section 35.
  (2)\u2002Also outside.
"""


class TestAct641LabelEvidence(unittest.TestCase):
    def test_en_space_and_inline_references(self):
        self.assertEqual(check_layout(LAYOUT), [1, 2, 3, 4])

    def test_joined_marker(self):
        with self.assertRaisesRegex(ValueError, "separator"):
            check_layout(LAYOUT.replace("(4)\u2002One", "(4)One"))

    def test_ascii_space_not_same_observation(self):
        with self.assertRaisesRegex(ValueError, "separator"):
            check_layout(LAYOUT.replace("(4)\u2002One", "(4) One"))

    def test_wrong_reference_with_same_labels(self):
        with self.assertRaisesRegex(ValueError, "reference list"):
            check_layout(LAYOUT.replace("(2) or (3)", "(3) or (3)"))

    def test_unpinned_pdf_fails_before_extraction(self):
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            check_pdf(b"%PDF- unpinned bytes")


if __name__ == "__main__":
    unittest.main()
