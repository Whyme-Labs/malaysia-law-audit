import unittest

from replay_art17_reprint_evidence import check_pages


class Article17ReprintTest(unittest.TestCase):
    def setUp(self):
        self.pages = {
            1: "Federal Constitution as at 15 October 2020",
            40: "17. (Repealed).",
            41: ("Art. 17\n3. Art. 25(1), (1a), (2), 28(1)(a), 28a(4), 43(7); "
                 "reference to Article 17 is retained.\nArt. 18"),
            48: "25. (1) A citizen by registration under Article 16a or 17*.\n*NOTE",
            50: ("[Article 25]\n(1a) A citizen by registration under Article 16a or 17*.\n"
                 "(2) A citizen by registration under Article 16a or 17*.\n*NOTE"),
            54: ("(a) A different article's paragraph.\n"
                 "28. (1) For the purposes of the foregoing provisions of this Chapter\n"
                 "(a) A person before Merdeka Day shall be treated, "
                 "if he was not born within the Federation, as registered under Article 17*.\n(b) Other."),
            58: ("[Article 28a]\n(4) A person born before Malaysia Day and not born in the territories: "
                 "Article 25 shall apply to him as if registered under Article 16A or 17*.\n(5) Other."),
            82: ("[Article 43]\n(7) A citizen by naturalization or by registration under Article 17* "
                 "shall not be appointed Prime Minister.\n(8) Other."),
        }

    def test_six_clause_bodies_and_repeal_pass(self):
        check_pages(self.pages)

    def test_each_same_page_article25_clause_must_have_own_reference(self):
        for clause in ("(1a)", "(2)"):
            bad = self.pages[50].replace(
                f"{clause} A citizen by registration under Article 16a or 17*.",
                f"{clause} A citizen by registration under Article 16a only.",
            )
            with self.subTest(clause=clause), self.assertRaisesRegex(ValueError, "scope boundary"):
                check_pages({**self.pages, 50: bad})

    def test_parent_and_editorial_retention_are_separate_requirements(self):
        with self.assertRaisesRegex(ValueError, "parent missing"):
            check_pages({**self.pages, 54: self.pages[54].replace("28. (1)", "29. (1)")})
        with self.assertRaisesRegex(ValueError, "header missing"):
            check_pages({**self.pages, 58: self.pages[58].replace("[Article 28a]", "[Article 28]")})
        with self.assertRaisesRegex(ValueError, "all six"):
            check_pages({**self.pages, 41: self.pages[41].replace(", 43(7)", "")})


if __name__ == "__main__":
    unittest.main()
