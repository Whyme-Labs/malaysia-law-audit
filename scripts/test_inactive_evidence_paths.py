#!/usr/bin/env python3
"""Offline CLI regression for inactive-evidence input types (no source downloads)."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import inactive_evidence


class InputPathTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.work = Path(directory.name)
        (self.work / "pdf-directory").mkdir()
        (self.work / "corpus-directory").mkdir()
        # The wrong bytes are intentional; passing metadata is not passing a pin.
        (self.work / "ordinary.pdf").write_bytes(b"%PDF-1.4\n")
        self.revision, _, _ = inactive_evidence.load_registry()

    def cli(self, *args):
        return subprocess.run(
            [sys.executable, str(inactive_evidence.ROOT / "scripts/inactive_evidence.py"), *args],
            cwd=self.work, capture_output=True, text=True, timeout=20)

    def manifest(self, *replays):
        (self.work / "manifest.json").write_text(json.dumps(
            {"corpus_revision": self.revision, "replays": replays}), encoding="utf-8")
        return "manifest.json"

    def act197(self, reprint):
        return ("--case", "inactive-04", "--replay",
                "--input", f"reprint={reprint}", "--input", "amendment=ordinary.pdf",
                "--input", "notice=ordinary.pdf")

    def test_document_directory_failure(self):
        result = self.cli(*self.act197("pdf-directory"))
        self.assertEqual((result.returncode, result.stdout), (2, ""))
        self.assertIn("reprint: wrong_path_kind; expected regular file", result.stderr)

    def test_missing_document_failure(self):
        result = self.cli(*self.act197("missing.pdf"))
        self.assertEqual((result.returncode, result.stdout), (2, ""))
        self.assertIn("reprint: missing_path; expected regular file", result.stderr)

    def test_corpus_regular_file_failure(self):
        result = self.cli("--case", "inactive-03", "--replay",
                          "--input", "corpus=ordinary.pdf", "--input", "reprint=ordinary.pdf")
        self.assertEqual((result.returncode, result.stdout), (2, ""))
        self.assertIn("corpus: wrong_path_kind; expected directory", result.stderr)

    def test_manifest_directory_failure(self):
        result = self.cli("--batch-manifest", "pdf-directory")
        self.assertEqual((result.returncode, result.stdout), (2, ""))
        self.assertIn("manifest: wrong_path_kind; expected regular file", result.stderr)

    def test_valid_kind_does_not_skip_pin(self):
        result = self.cli(*self.act197("ordinary.pdf"))
        self.assertEqual((result.returncode, result.stdout), (2, ""))
        self.assertIn("reprint: PDF SHA-256 mismatch", result.stderr)

    def test_later_batch_route_still_attempted(self):
        manifest = self.manifest(
            {"case": "inactive-03", "inputs": {"corpus": "ordinary.pdf", "reprint": "ordinary.pdf"}},
            {"case": "inactive-04", "inputs": {"reprint": "ordinary.pdf",
                                               "amendment": "ordinary.pdf", "notice": "ordinary.pdf"}},
        )
        result = self.cli("--batch-manifest", manifest)
        self.assertEqual(result.returncode, 1)
        report = json.loads(result.stdout)
        self.assertEqual(report["verified_source_case_ids"], [])
        self.assertEqual(report["case_counts"],
                         {"failed": 2, "verified_this_run": 0, "not_run": 16, "replay_unavailable": 1})
        self.assertIn("corpus: wrong_path_kind", report["batch_runs"][0]["error"])
        self.assertIn("reprint: PDF SHA-256 mismatch", report["batch_runs"][1]["error"])

    def test_path_metadata_is_not_verification(self):
        manifest = self.manifest(
            {"case": "inactive-03", "inputs": {"corpus": "corpus-directory",
                                               "reprint": "ordinary.pdf"}},
        )
        result = self.cli("--batch-manifest", manifest, "--check-input-paths")
        self.assertEqual(result.returncode, 0)
        report = json.loads(result.stdout)
        self.assertEqual(report["mode"], "path_metadata_only")
        self.assertEqual(report["routes"][0]["path_status"], "paths_present")
        self.assertEqual(report["verified_source_case_ids"], [])

    def test_inventory_still_lists_all_cases(self):
        result = self.cli()
        self.assertEqual(result.returncode, 0)
        self.assertEqual(len(json.loads(result.stdout)["cases"]), 19)


if __name__ == "__main__":
    unittest.main()
