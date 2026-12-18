#!/usr/bin/env python3
"""Replay the six frozen Article 17 references against the 2020 English reprint."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

from verify_art17_retained_references import REV, ROWS, check_locator, need, norm, verify

REPRINT_SHA256 = "b5b3af38c6fef1a5b7a95ed0232588baece9b26beaf810643411f63be949bd9d"
# Physical PDF positions in the pinned edition, not printed folios.
PDF_LOCATORS = {
    "inactive-13": (48, r"25\.\s*\(1\)", r"\*"),
    "inactive-14": (50, r"\(1a\)", r"\(2\)"),
    "inactive-15": (50, r"\(2\)", r"\*"),
    "inactive-16": (54, r"\(a\)", r"\(b\)"),
    "inactive-17": (58, r"\(4\)", r"\(5\)"),
    "inactive-18": (82, r"\(7\)", r"\(8\)"),
}


def check_pdf(data):
    need(data.startswith(b"%PDF-") and hashlib.sha256(data).hexdigest() == REPRINT_SHA256,
         "2020 English reprint: PDF signature or SHA-256 mismatch")


def read_pages(data):
    raw = subprocess.run(["pdftotext", "-enc", "UTF-8", "-layout", "-", "-"], input=data,
                         capture_output=True, check=True).stdout
    pages = raw.decode("utf-8").removesuffix("\f").split("\f")
    need(len(pages) == 450, "unexpected 2020 English reprint page count")
    return {n: pages[n - 1] for n in {1, 40, 41, *(p for p, _, _ in PDF_LOCATORS.values())}}


def clause_text(text, start, stop, label):
    # Bound to one clause; never borrow a later clause's reference or a footnote.
    matches = re.findall(rf"^[ \t]*({start}(?:[ \t]|\n).*?)(?=^[ \t]*{stop}|\Z)",
                         text, re.IGNORECASE | re.MULTILINE | re.DOTALL)
    need(len(matches) == 1, f"{label}: missing or ambiguous PDF clause start")
    return " ".join(matches[0].replace("*", "").split())


def check_pages(pages):
    cover = norm(pages[1])
    need("federal constitution" in cover and "as at 15 october 2020" in cover,
         "unexpected reprint edition")
    need(re.search(r"^[ \t]*17\.\s*\(repealed\)\.", pages[40], re.I | re.M),
         "Article 17 repeal marker missing")
    notes = re.search(r"^[ \t]*art\. 17[ \t]*$(.*?)(?=^[ \t]*art\. 18[ \t]*$)",
                      pages[41], re.I | re.M | re.S)
    need(notes, "Article 17 editorial note missing")
    point3 = re.split(r"^[ \t]*3\.[ \t]+", notes[1], maxsplit=1, flags=re.M)
    need(len(point3) == 2, "retention note paragraph missing")
    retention = norm(point3[1])
    need("art. 25(1), (1a), (2), 28(1)(a), 28a(4), 43(7)" in retention
         and "reference to article 17 is retained" in retention,
         "retention note does not identify all six clauses")
    for page, article in ((50, "25"), (58, "28a"), (82, "43")):
        need(norm(pages[page]).startswith(f"[article {article}]"),
             f"PDF page {page}: Article {article} header missing")
    for case_id, (page, start, stop) in PDF_LOCATORS.items():
        _, line, name, _ = ROWS[case_id]
        text = pages[page]
        locator_lines = [""] * line
        if case_id == "inactive-16":
            # The paragraph must belong to Art 28(1), not an earlier '(a)' on
            # the same page. Keep its chapter-scope parent with the paragraph.
            parts = re.split(r"(?=^[ \t]*28\.\s*\(1\))", text, maxsplit=1, flags=re.M)
            need(len(parts) == 2, f"{name}: Article 28(1) parent missing")
            text = parts[1]
            locator_lines[1] = clause_text(text, r"28\.\s*\(1\)", r"\(a\)", name)
        locator_lines[line - 1] = clause_text(text, start, stop, name)
        check_locator(case_id, locator_lines)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--corpus", type=Path, required=True)
    p.add_argument("--reprint", type=Path, required=True)
    args = p.parse_args()
    try:
        verify(args.corpus)
        data = args.reprint.read_bytes()
        check_pdf(data)
        check_pages(read_pages(data))
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        p.exit(2, f"BLOCKED: {exc}\n")
    print(json.dumps({
        "corpus_revision": REV,
        "references": {case_id: {"clause": ROWS[case_id][2], "pdf_page": page}
                       for case_id, (page, _, _) in PDF_LOCATORS.items()},
        "reprint": {"as_at": "2020-10-15", "sha256": REPRINT_SHA256, "repeal_page": 40,
                    "editorial_note_page": 41, "source_pdf_bytes_verified": True},
        "bucket": "context_review", "legal_status": "independent_review_pending", "ir_eligible": False,
        "not_checked": ["2025 reprint bytes", "Eighth Schedule provisions", "legal effect"],
        "scope": "Dated textual evidence; does not decide citizenship status or revive a repealed route",
    }, indent=2))


if __name__ == "__main__":
    main()
