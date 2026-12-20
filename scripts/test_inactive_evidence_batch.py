"""Test coverage accounting using the actual frozen register and fake verifier outputs."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import inactive_evidence as audit


class BatchEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.revision, cls.cases, cls.routes = audit.load_registry()

    def manifest(self, entries, *, require_all=False):
        data = json.dumps({"corpus_revision": self.revision, "replays": entries})
        return self.read(data, require_all=require_all)

    def read(self, data, *, require_all=False):
        with patch.object(Path, "read_bytes", return_value=data.encode()):
            return audit.read_batch_manifest(Path("/inputs/manifest.json"), self.revision, self.routes,
                                             require_all=require_all)

    def entry(self, case):
        return {"case": case, "inputs": {r: f"payload/{r}" for r in self.routes[case][2]}}

    def verifier_output(self, route):
        ids, _, roles = route
        result = {"bucket": self.cases[ids[0]]["bucket"],
                  "legal_status": "independent_review_pending", "ir_eligible": False}
        if "corpus" in roles:
            result["corpus_revision"] = self.revision
        if len(ids) == 1:
            result["review_id"] = ids[0]
        else:
            result["references"] = {i: {} for i in ids}
        return result

    def test_aliases_are_one_route_and_paths_are_manifest_relative(self):
        runs = self.manifest([self.entry("inactive-18")])
        self.assertEqual(list(runs), ["inactive-13"])
        self.assertEqual(runs["inactive-13"][0], "inactive-18")
        self.assertIn("reprint=/inputs/payload/reprint", runs["inactive-13"][2])
        with self.assertRaisesRegex(ValueError, "duplicate batch route"):
            self.manifest([self.entry("inactive-18"), self.entry("inactive-13")])
        with self.assertRaisesRegex(ValueError, "duplicate batch route"):
            self.manifest([self.entry("inactive-05"), self.entry("inactive-06")])

    def test_unavailable_case_and_invalid_roles_are_refused_in_preflight(self):
        with self.assertRaisesRegex(ValueError, "no runnable"):
            self.manifest([{"case": "inactive-11", "inputs": {}}])
        bad = self.entry("inactive-13")
        bad["inputs"].pop("reprint")
        with self.assertRaisesRegex(ValueError, "exactly corpus, reprint"):
            self.manifest([bad])

    def test_both_manifest_and_receipts_reject_duplicate_keys(self):
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            self.read('{"corpus_revision":"x","corpus_revision":"y","replays":[]}')
        wins = self.manifest([self.entry("inactive-10")])
        route = self.routes["inactive-10"]
        receipt = json.dumps(self.verifier_output(route)).removesuffix("}") + ', "review_id":"inactive-10"}'
        with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 0, receipt, "")):
            result, failed = audit.run_batch(wins, self.cases, self.routes, self.revision)
        self.assertTrue(failed)
        self.assertEqual(result["case_counts"]["failed"], 1)
        self.assertIn("duplicate JSON key", result["batch_runs"][0]["error"])

    def test_empty_manifest_is_refused_by_batch_and_path_check(self):
        with tempfile.TemporaryDirectory() as root:
            manifest = Path(root) / "manifest.json"
            manifest.write_text(json.dumps({"corpus_revision": self.revision, "replays": []}),
                                encoding="utf-8")
            for flags in ([], ["--check-input-paths"], ["--require-all-runnable"]):
                with self.subTest(flags=flags):
                    result = subprocess.run(
                        [sys.executable, str(Path(audit.__file__).resolve()), "--batch-manifest",
                         str(manifest), *flags],
                        capture_output=True, text=True, encoding="utf-8", check=False,
                    )
                    self.assertEqual(result.returncode, 2)
                    self.assertEqual(result.stdout, "")
                    self.assertIn("batch manifest must select at least one replay", result.stderr)

    def test_optional_completeness_rejects_omissions_before_pass(self):
        with self.assertRaisesRegex(ValueError, "missing runnable batch route"):
            self.manifest([self.entry("inactive-18")], require_all=True)
        canonical = list(dict.fromkeys(route[0][0] for route in self.routes.values()))
        runs = self.manifest([self.entry(i) for i in canonical], require_all=True)
        self.assertEqual(len(canonical), 12)
        self.assertEqual(set(runs), set(canonical))

    def test_full_coverage_maps_twelve_routes_to_eighteen_unique_cases(self):
        canonical = list(dict.fromkeys(route[0][0] for route in self.routes.values()))
        runs = self.manifest([self.entry(i) for i in canonical], require_all=True)
        receipts = [subprocess.CompletedProcess([], 0, json.dumps(self.verifier_output(self.routes[i])), "")
                    for i in canonical]
        with patch.object(subprocess, "run", side_effect=receipts) as child:
            result, failed = audit.run_batch(runs, self.cases, self.routes, self.revision)
        self.assertFalse(failed)
        self.assertEqual(child.call_count, 12)
        self.assertEqual(result["case_counts"], {"verified_this_run": 18, "failed": 0,
                                                "not_run": 0, "replay_unavailable": 1})
        self.assertEqual(len(result["cases"]), 19)
        self.assertEqual(set(result["verified_source_case_ids"]), set(self.routes))
        rows = {r["review_id"]: r for r in result["cases"]}
        self.assertFalse(rows["inactive-04"]["corpus_pins_checked_this_run"])
        self.assertTrue(rows["inactive-18"]["corpus_pins_checked_this_run"])
        self.assertFalse(rows["inactive-11"]["replayed_this_run"])

    def test_path_check_reports_every_gap_without_starting_any_verifier(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            (root / "wrong.pdf").mkdir()
            (root / "corpus-file").write_text("not a directory")
            (root / "ok-corpus").mkdir()
            (root / "not-a-pdf").write_text("this is an unchecked regular file")
            manifest = root / "manifest.json"
            manifest.write_text(json.dumps({"corpus_revision": self.revision, "replays": [
                {"case": "inactive-06", "inputs": {"corpus": "./corpus-file", "reprint": "./wrong.pdf",
                                                  "amendment": "./missing.pdf"}},
                {"case": "inactive-07", "inputs": {"corpus": "./ok-corpus", "reprint": "./not-a-pdf"}},
            ]}))
            runs = audit.read_batch_manifest(manifest, self.revision, self.routes, require_all=False)
            with patch.object(subprocess, "run") as child:
                result, failed = audit.check_batch_input_paths(runs, self.revision)
            child.assert_not_called()
            self.assertTrue(failed)
            self.assertEqual(result["verified_source_case_ids"], [])
            self.assertEqual(result["mode"], "path_metadata_only")
            route, present = result["routes"]
            self.assertEqual(route["route_id"], "inactive-05")
            self.assertEqual(route["covers"], ("inactive-05", "inactive-06"))
            self.assertEqual(route["path_status"], "input_path_gaps")
            self.assertEqual([(g["role"], g["issue"]) for g in route["input_path_gaps"]],
                             [("corpus", "wrong_path_kind"), ("reprint", "wrong_path_kind"),
                              ("amendment", "missing_path")])
            self.assertEqual(present["path_status"], "paths_present")
            self.assertEqual(present["input_path_gaps"], [])
            with patch.object(subprocess, "run") as child:
                result, failed = audit.check_batch_input_paths(
                    {"inactive-07": runs["inactive-07"]}, self.revision)
            child.assert_not_called()
            self.assertFalse(failed)
            self.assertEqual(result["verified_source_case_ids"], [])

    def test_malformed_and_incomplete_child_outputs_do_not_cover_any_rows(self):
        runs = self.manifest([self.entry(i) for i in ("inactive-13", "inactive-05", "inactive-10")])
        omitted = self.verifier_output(self.routes["inactive-05"])
        omitted["references"].pop("inactive-06")
        final = self.verifier_output(self.routes["inactive-10"])
        results = [subprocess.CompletedProcess([], 0, "not JSON", ""),
                   subprocess.CompletedProcess([], 0, json.dumps(omitted), ""),
                   subprocess.CompletedProcess([], 0, json.dumps(final), "")]
        with patch.object(subprocess, "run", side_effect=results) as child:
            result, failed = audit.run_batch(runs, self.cases, self.routes, self.revision)
        self.assertTrue(failed)
        self.assertEqual(child.call_count, 3)
        self.assertEqual(result["case_counts"], {"verified_this_run": 1, "failed": 8,
                                                "not_run": 9, "replay_unavailable": 1})
        self.assertEqual(result["verified_source_case_ids"], ["inactive-10"])
        self.assertEqual(len([r for r in result["batch_runs"] if "source_replay_metadata" in r]), 1)


if __name__ == "__main__":
    unittest.main()
