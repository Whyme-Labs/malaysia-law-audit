"""Test the actual CLI receipt boundary with synthetic temporary children."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from scripts import inactive_evidence as evidence


class CorpusReceiptTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for name in ("scripts/inactive_evidence.py", evidence.REG):
            dest = self.root / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(evidence.ROOT / name, dest)
        reg = json.loads((self.root / evidence.REG).read_text())
        self.revision = reg["corpus_revision"]
        self.cases = {row["review_id"]: row for row in reg["cases"]}
        self.routes = {}
        for ids, stem, roles in evidence.ROUTES:
            child = self.root / f"scripts/replay_{stem}_evidence.py"
            child.touch()
            for i in ids:
                self.routes[i] = (ids, child, roles)

    def replay(self, case_id, **override):
        ids, child, roles = self.routes[case_id]
        receipt = {key: self.cases[case_id][key] for key in ("bucket", "ir_eligible", "legal_status")}
        if len(ids) == 1:
            receipt["review_id"] = case_id
        else:
            receipt["references"] = {i: {} for i in ids}
        receipt.update(override)
        child.write_text(f"print({json.dumps(receipt)!r})\n", encoding="utf-8")
        args = [sys.executable, str(self.root / "scripts/inactive_evidence.py"),
                "--case", case_id, "--replay"]
        for role in roles:
            args.extend(("--input", f"{role}=fixture-not-read"))
        return subprocess.run(args, capture_output=True, text=True, cwd=self.root)

    def accepted(self, out):
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(out.stderr, "")
        return json.loads(out.stdout)

    def refused(self, out, reason):
        self.assertEqual(out.returncode, 2, out.stderr)
        self.assertEqual(out.stdout, "")
        self.assertIn(reason, out.stderr)

    def test_reject_omitted_revision_for_corpus_route(self):
        self.refused(self.replay("inactive-03"), "omitted its corpus revision")

    def test_paired_corpus_route_requires_exact_revision(self):
        good = self.accepted(self.replay("inactive-06", corpus_revision=self.revision))
        self.assertTrue(good["corpus_pins_checked_this_run"])
        self.assertEqual(good["verified_source_case_ids"], ["inactive-05", "inactive-06"])
        self.refused(self.replay("inactive-06", corpus_revision=None), "wrong corpus revision")

    def test_pdf_only_replay_has_no_corpus_claim(self):
        for i in ("inactive-04", "inactive-09"):
            with self.subTest(case=i):
                good = self.accepted(self.replay(i))
                self.assertFalse(good["corpus_pins_checked_this_run"])
                self.assertEqual(good["corpus_revision"], self.revision)
                self.assertNotIn("corpus_revision", good["source_replay_metadata"])
                self.refused(self.replay(i, corpus_revision=self.revision),
                             "PDF-only replay receipt cannot claim corpus verification")
