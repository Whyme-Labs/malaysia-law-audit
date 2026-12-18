import unittest

from replay_act671_transition_evidence import check_notice, check_principal


class Act671TransitionEvidenceTest(unittest.TestCase):
    def setUp(self):
        self.updated = {
            1: "Act 671 as at 5 February 2024, not an authentic text",
            136: "68. (Deleted by Act A1406).",
            547: "384. (1) A licence held immediately before the effective date may be deemed to hold.",
            550: ("(6) By notice in writing to a person with licences referred to in subsection (1):\n"
                  "(a) notwithstanding section 68, date of expiry of the licence "
                  "that he is deemed to hold by virtue of subsection (1).\n(b) Other."),
        }
        self.notice = {
            1: ("P.U.(B) 518/2011. APPOINTMENT OF DATE OF COMING INTO OPERATION. Act A1406. "
                "Minister appoints 3 October 2011 for all the provisions of the Act except paragraph 25(a)."),
        }

    def test_deleted_section_and_transitional_reference_both_required(self):
        self.assertIn("date of expiry", check_principal(self.updated, "updated"))
        with self.assertRaisesRegex(ValueError, "principal s68 deletion marker missing"):
            check_principal({**self.updated, 136: "68. Savings for futures contracts"}, "updated")

    def test_expiry_clause_is_not_a_general_licence_grant(self):
        for value in ("grant of a licence", "renewal term"):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "scoped expiry"):
                check_principal({**self.updated, 550: self.updated[550].replace("date of expiry", value)},
                                "updated")
        bad = self.updated[550].replace("By notice in writing", "Unconditionally")
        with self.assertRaisesRegex(ValueError, "existing-holder condition"):
            check_principal({**self.updated, 550: bad}, "updated")

    def test_exact_exception_stays_with_dated_notice(self):
        check_notice(self.notice)
        for value in ("with no exceptions", "except paragraph 25(b)"):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "date or express exception"):
                check_notice({1: self.notice[1].replace("except paragraph 25(a)", value)})


if __name__ == "__main__":
    unittest.main()
