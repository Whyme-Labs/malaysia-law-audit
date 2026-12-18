"""Focused locator-boundary regressions; no public source copies needed."""
import unittest

from scripts.replay_act176_definition_evidence import check_definition, check_regulations


class DefinitionScopeTests(unittest.TestCase):
    def setUp(self):
        self.definition = ("“licensed premises” includes a place under sections 20, 24, 25 and 35 of this Act "
                           "and sections 65 and 65A of the Customs Act 1967;")
        self.regulations = {
            1: "31 December 2019       P.U. (A) 408",
            6: "[Act 176] Citation and commencement 1. Date: 1 January 2020. "
               "Amendment of regulation 2 2. In P.U. (A) 158/1977 (b) deleting “licensee” "
               "and “licensed premises”. Amendment of regulation 4",
            7: "Amendment of regulation 5 4. (3) For the purpose of this regulation, "
               "“licensed premises” means a place under section 20 or 25 of the Act. "
               "Substitution of Schedule One",
        }

    def test_exact_scopes(self):
        check_definition(self.definition)
        check_regulations(self.regulations)

    def test_same_number_in_other_instrument_is_not_the_same_citation(self):
        shifted = self.definition.replace("20, 24,", "20, 65,").replace("sections 65 and", "sections 24 and")
        self.assertEqual(len(shifted), len(self.definition))
        self.assertEqual(shifted.count("24"), self.definition.count("24"))
        with self.assertRaisesRegex(ValueError, "enactment scope moved"):
            check_definition(shifted)

    def test_local_definition_cannot_be_moved_outside_regulation5(self):
        self.regulations[7] = self.regulations[7].replace("this regulation", "the principal Act")
        with self.assertRaisesRegex(ValueError, "not limited to regulation 5"):
            check_regulations(self.regulations)

    def test_matching_date_does_not_turn_an_appointment_notice_into_this_regulation(self):
        self.regulations[1] = self.regulations[1].replace("P.U. (A) 408", "P.U. (B) 665")
        with self.assertRaisesRegex(ValueError, "wrong regulation Gazette"):
            check_regulations(self.regulations)
