"""Synthetic controls for the physical-label matcher."""
import unittest

from replay_act611_s35_labels import section_labels


def text(opener):
    return (
        f"35. ({opener}) If a person takes a child into his care, custody or control—\n"
        "  (2) On receiving any notification under subsection (1), the\n"
        "Protector shall make such inquiry.\n"
        "  (3) If, after the inquiry referred to in subsection (2), the Protector\n"
    )


class SectionLabelTests(unittest.TestCase):
    def test_readings_preserve_the_later_three(self):
        self.assertEqual(section_labels(text("3"), "3"), ["3", "2", "3"])
        self.assertEqual(section_labels(text("1"), "1"), ["1", "2", "3"])

    def test_wrong_edition_label_refused(self):
        for observed, expected in (("1", "3"), ("3", "1")):
            with self.subTest(observed=observed):
                with self.assertRaisesRegex(ValueError, "unexpected section 35 opener"):
                    section_labels(text(observed), expected)

    def test_missing_duplicate_and_reordered_witnesses_refused(self):
        lines = text("3").splitlines(keepends=True)
        for candidate, message in (
            ("".join(lines[:-1]), "later subsection"),
            (text("3") + lines[-1], "later subsection"),
            (lines[0] + lines[-1] + "".join(lines[1:-1]), "out of order"),
        ):
            with self.subTest(message=message):
                with self.assertRaisesRegex(ValueError, message):
                    section_labels(candidate, "3")


if __name__ == "__main__":
    unittest.main()
