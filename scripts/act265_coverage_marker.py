#!/usr/bin/env python3
"""Emit an Act 265 locator-only sidecar without changing structural coverage."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import Mock

CORPUS_REVISION = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
INSTRUMENT = "acts/1955/265-employment"
SCANNER_BASELINE = Path("results/2026-12-09-e2e0370cae38-v06-v07/structural/instruments") / (INSTRUMENT + ".json")
REVIEWED_SPANS = (
    ("page-059.md", (31, 35), "86007dd0e875ef8ade812a65fa9839c3cced14b6f34467ffc382b301cbd65528"),
    ("page-060.md", (1, 7), "49ada0fd5b7c9b3f4e710a28ad1c5be38bae6ce9bea1b8830cea160b521e668b"),
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def git(corpus, *args):
    return subprocess.check_output(("git", "-C", str(corpus), *args), text=True).strip()


def check_span(name, lines, digest, raw):
    require(hashlib.sha256(raw).hexdigest() == digest, f"reviewed source hash mismatch: {name}")
    require(1 <= lines[0] <= lines[1] <= len(raw.splitlines()), f"invalid reviewed line range: {name}")
    return {"path": f"{INSTRUMENT}/{name}", "inclusive_lines": list(lines), "file_sha256": digest}


def marker(baseline, revision, read_bytes):
    require(revision == CORPUS_REVISION, "unexpected corpus revision")
    expected = {"instrument": INSTRUMENT, "snapshot_date": "2023-01-01",
                "coverage": "page_only_unparsed", "page_files": 100,
                "provision_files": 0, "decode_failures": [], "references": {},
                "candidates": [], "deferred_context": []}
    require(baseline == expected, "unexpected structural baseline; do not reuse this marker")
    spans = [check_span(name, lines, digest, read_bytes(f"{INSTRUMENT}/{name}"))
             for name, lines, digest in REVIEWED_SPANS]
    return {
        "schema": "act265_provenance_coverage_v1",
        "corpus_revision": revision,
        "instrument": INSTRUMENT,
        "structural_scan": {"coverage": baseline["coverage"],
                            "page_files": baseline["page_files"],
                            "provision_files": baseline["provision_files"]},
        "reviewed_locator_bindings": [{
            "provision": "60E(1)(a)-(c)",
            "status": "source_locator_provenance_only",
            "review_evidence": "docs/act265-source-binding.md",
            "corpus_spans": spans,
        }],
        "remainder": "no_section_level_coverage_claim",
        "legal_applicability_checked": False,
    }


class Tests(unittest.TestCase):
    def test_wrong_revision_rejected_before_read(self):
        read = Mock()
        with self.assertRaisesRegex(ValueError, "unexpected corpus revision"):
            marker({}, "other", read)
        read.assert_not_called()

    def test_baseline_drift_rejected_before_read(self):
        read = Mock()
        with self.assertRaisesRegex(ValueError, "unexpected structural baseline"):
            marker({"coverage": "provision_files"}, CORPUS_REVISION, read)
        read.assert_not_called()

    def test_changed_bytes_or_wrong_page_rejected(self):
        n, l, d = REVIEWED_SPANS[0]
        with self.assertRaisesRegex(ValueError, "source hash mismatch"):
            check_span(n, l, d, b"a different page")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus", nargs="?", type=Path)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        unittest.main(argv=[__file__])
        return
    if args.corpus is None:
        parser.error("supply a clean corpus checkout")
    try:
        revision = git(args.corpus, "rev-parse", "HEAD")
        require(not git(args.corpus, "status", "--porcelain"), "corpus checkout must be clean")
        source = Path(__file__).resolve().parents[1] / SCANNER_BASELINE
        output = marker(json.loads(source.read_bytes()), revision, lambda path: (args.corpus / path).read_bytes())
    except (OSError, ValueError, subprocess.CalledProcessError) as e:
        parser.exit(2, f"BLOCKED: {e}\n")
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
