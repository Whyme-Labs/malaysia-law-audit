import unittest

from replay_constitution163_reference_evidence import check_amendment, check_reprint


class Article163EvidenceTest(unittest.TestCase):
    def test_reprint_requires_all_three_distinct_locators(self):
        pages = {
            1: "As at 15 October 2020",
            310: "162. (1) Subject to this Article and\nArticle 163*, the existing laws",
            312: "163. (Repealed).",
            314: "repealed Art. 163 in Art. 162(1), hence reference to Article 163 is retained",
        }
        check_reprint(pages)
        for n in (310, 312, 314):
            with self.subTest(page=n), self.assertRaises(ValueError):
                check_reprint({**pages, n: ""})

    def test_amendment_checks_each_schedule_row_separately(self):
        pages = {
            1: "No. 25 of 1963\nConstitution (Amendment) Act, 1963\nRemaining provisions—29th August, 1963",
            3: "8. The provisions of the Constitution appear in the Schedule to this Act and are hereby repealed.",
            4: ("Article 162 Clause (4), but without prejudice to the operation of any order made under the Clause.\n"
                "Articles 163, 164 The whole of these Articles.\nand 165\n"
                "Article 166 The whole Article, except Clauses (3) and (8)."),
        }
        check_amendment(pages)
        for wrong in (
            pages[4].replace("Clause (4)", "Clause (1)"),
            pages[4].replace("The whole of these Articles.", ""),
            pages[4].replace("and 165", "and 165 without prejudice"),
        ):
            with self.subTest(row=wrong), self.assertRaises(ValueError):
                check_amendment({**pages, 4: wrong})


if __name__ == "__main__":
    unittest.main()
