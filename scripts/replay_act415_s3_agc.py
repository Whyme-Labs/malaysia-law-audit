#!/usr/bin/env python3
"""Bind Act 415 section 3 to the distinct AGC 2006 reprint and frozen corpus."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

PDF_SHA = "4004b67642e2c56be1785d2f81b602ec679b5dff3c644928b8f0107795a03a40"
CORPUS_BLOB = "bec4cb2d9b1e547382c7fe97a461099c803a7f5e"
CORPUS_REV = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"


def need(ok, message):
    if not ok:
        raise ValueError(message)


def bytes_from(path):
    need(path.is_file(), f"expected a regular file: {path}")
    return path.read_bytes()


def unique(text, pattern, label):
    matches = list(re.finditer(pattern, text, re.MULTILINE))
    need(len(matches) == 1, f"{label}: expected one anchor")
    return matches[0]


def verify_layout(text, label):
    anchors = list(re.finditer(r"^[ \t]*\(([0-9]+)\)[ \t]+", text, re.MULTILINE))
    need([a.group(1) for a in anchors] == ["2", "3", "4", "3"],
         f"{label}: expected physical starts (2), (3), (4), and wrapped reference (3)")
    _, open3, open4, wrap3 = anchors
    before = text[open4.end():wrap3.start()].rstrip()
    need(before and before.splitlines()[-1].rstrip().endswith("of the provisions of subsections (2) and")
         and text[wrap3.end():].startswith("before the said officer"),
         f"{label}: second (3) must continue the list within subsection (4)")
    s3 = " ".join(text[open3.start():open4.start()].split())
    need(s3.startswith("(3) Any officer who contravenes subsection (2) shall on conviction ")
         and s3.endswith("or to both."), f"{label}: opening (3) or inline (2) mismatch")


def replay(pdf, corpus):
    raw = bytes_from(pdf)
    need(len(raw) == 303713 and raw.startswith(b"%PDF-") and
         hashlib.sha256(raw).hexdigest() == PDF_SHA, "AGC Act 415 2006 PDF identity mismatch")
    frozen = bytes_from(corpus)
    blob = b"blob " + str(len(frozen)).encode("ascii") + b"\0" + frozen
    need(hashlib.sha1(blob).hexdigest() == CORPUS_BLOB, "frozen Act 415 section 3 blob mismatch")
    completed = subprocess.run(
        ["pdftotext", "-layout", "-enc", "UTF-8", "-", "-"],
        input=raw, capture_output=True, check=True, timeout=30)
    pages = completed.stdout.decode("utf-8").removesuffix("\f").split("\f")
    need(len(pages) == 10 and "Act 415 STATISTICS ACT 1965" in " ".join(pages[0].split())
         and "Incorporating all amendments up to 1 January 2006" in " ".join(pages[0].split()),
         "AGC Act 415 2006 cover or page count mismatch")
    p6 = pages[5]
    start = unique(p6, r"^[ \t]*3\.[ \t]+\(1\)[ \t]+", "PDF page 6 section 3 opening")
    end = unique(p6, r"^[ \t]*Safeguards as to the use and communication of information[ \t]*$",
                 "PDF page 6 section 4 heading")
    next_sec = unique(p6, r"^[ \t]*4\.[ \t]+\(1\)[ \t]+", "PDF page 6 section 4 opening")
    need(start.start() < end.start() < next_sec.start(), "unexpected PDF section boundary order")
    selected = p6[start.start():end.start()]
    text = frozen.decode("utf-8")
    corpus_opening = unique(text, r"^[ \t]*3\.[ \t]+\(1\)[ \t]+", "corpus section 3 opening")
    corpus_section = text[corpus_opening.start():]
    verify_layout(selected, "AGC PDF p6")
    verify_layout(corpus_section, "pinned corpus")
    need(" ".join(selected.split()) == " ".join(corpus_section.split()),
         "whole section 3 wording mismatch")
    return {"agc_pdf_sha256": PDF_SHA, "corpus_reference_revision": CORPUS_REV,
            "section_3_corpus_blob": CORPUS_BLOB, "physical_pdf_page": 6,
            "opening_subsections": [1, 2, 3, 4],
            "wrapped_reference": {"within_subsection": 4, "refers_to_subsection": 3},
            "comparison": "whole section after layout whitespace normalization",
            "scope": "Dated AGC text only; no DOSM binary equivalence or legal-effect finding"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agc", type=Path, required=True)
    parser.add_argument("--s3", type=Path, required=True)
    args = parser.parse_args()
    try:
        receipt = replay(args.agc, args.s3)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(2, f"BLOCKED: {exc}\n")
    print(json.dumps(receipt, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
