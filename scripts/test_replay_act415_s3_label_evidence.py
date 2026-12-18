"""Offline controls; no statute bytes or external process needed."""
import unittest

import replay_act415_s3_label_evidence as replay


LAYOUT = """Control and    3. (1) The Department scope.
                  (2) Another paragraph.
                  (3) Any officer who contravenes subsection (2) shall
               continuation.
                  (4) The provisions of subsections (2) and (3) remain here.
Safeguards      4. (1) Out of scope.
                  (2) Also out of scope.
"""


class TestAct415Layout(unittest.TestCase):
    def test_inline_references_and_following_section_do_not_count_as_labels(self):
        self.assertEqual(replay.verify_layout(LAYOUT), [1, 2, 3, 4])

    def test_duplicate_looking_continuation_rejected(self):
        bad = LAYOUT.replace("subsection (2) shall", "subsection\n               (2) shall")
        with self.assertRaisesRegex(ValueError, "physical label sequence mismatch"):
            replay.verify_layout(bad)

    def test_altered_inline_reference_rejected_even_when_labels_match(self):
        with self.assertRaisesRegex(ValueError, "internal reference mismatch"):
            replay.verify_layout(LAYOUT.replace("subsection (2) shall", "subsection (1) shall"))

    def test_unpinned_pdf_rejected_before_extraction(self):
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            replay.verify(b"%PDF- synthetic unpinned input")


if __name__ == "__main__":
    unittest.main()
