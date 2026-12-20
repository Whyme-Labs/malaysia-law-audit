#!/usr/bin/env python3
"""Replay three byte-pinned witnesses for the printed Act 611 section 35 labels."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

OLD_SHA = "65fbb4b54766123f3b56276cfdf9f4883e7d689fa6c6eb01040abd3d42638e1f"
NEW_SHA = "5c55f21a3cedd35cf6eb1e30d02042c0ea3a74e4fef23d7efe650506fc8b7099"
CORPUS_SHA = "d3b571ceeb90d10e25d554bc20668edee27604734a93fac622df4b479fe34d9e"
CORPUS_REVISION = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
CORPUS_PATH = "acts/1947/90-juvenile-courts/s-035.md"


def need(condition, message):
    if not condition:
        raise ValueError(message)


def pinned(path, expected, role):
    contents = path.read_bytes()
    need(hashlib.sha256(contents).hexdigest() == expected, f"{role} SHA-256 mismatch")
    return contents


def pdf_page(contents, page):
    # Feed the same already-verified bytes to Poppler, not the source path again.
    result = subprocess.run(
        ["pdftotext", "-layout", "-enc", "UTF-8", "-f", str(page), "-l", str(page), "-", "-"],
        input=contents, capture_output=True, check=True, timeout=30,
    )
    return result.stdout.decode("utf-8")


def unique_match(pattern, text, label):
    matches = list(re.finditer(pattern, text, re.MULTILINE))
    need(len(matches) == 1, f"missing or ambiguous {label}")
    return matches[0]


def section_labels(text, opener):
    first = unique_match(
        r"^[ \t]*35\.[ \t]+\(([13])\)[ \t]+If a person takes a child into his care, custody or control—",
        text, "section 35 opener",
    )
    need(first.group(1) == opener, "unexpected section 35 opener label")
    second = unique_match(
        r"^[ \t]*\(2\)[ \t]+On receiving any notification under subsection \(1\),\s+the\s+Protector",
        text, "subsection (2) reference",
    )
    third = unique_match(
        r"^[ \t]*\(3\)[ \t]+If, after the inquiry referred to in subsection \(2\),\s+the\s+Protector",
        text, "later subsection (3) reference",
    )
    need(first.start() < second.start() < third.start(), "section 35 witnesses out of order")
    return [first.group(1), "2", "3"]


def check_cover(text, edition):
    unique_match(r"^[ \t]*Act 611[ \t]*$", text, "Act 611 cover number")
    unique_match(r"^[ \t]*CHILD ACT 2001[ \t]*$", text, "Act 611 cover title")
    unique_match(re.escape(f"As at {edition}"), text, "edition date")


def replay(older, newer, corpus):
    old = pinned(older, OLD_SHA, "2018 reprint")
    new = pinned(newer, NEW_SHA, "2023 reprint")
    section = pinned(corpus, CORPUS_SHA, "corpus section")
    check_cover(pdf_page(old, 1), "1 February 2018")
    check_cover(pdf_page(new, 1), "1 July 2023")
    old_labels = section_labels(pdf_page(old, 59), "3")
    new_labels = section_labels(pdf_page(new, 56), "1")
    corpus_labels = section_labels(section.decode("utf-8"), "3")
    continuation = pdf_page(old, 60)
    b = unique_match(r"^[ \t]*\(b\)[ \t]+permit the taking of the child", continuation, "2018 continuation (b)")
    fourth = unique_match(r"^[ \t]*\(4\)[ \t]+If the taking of a child", continuation, "2018 subsection (4)")
    need(b.start() < fourth.start(), "2018 continuation is out of order")
    return {
        "scope": "Printed and corpus label evidence only; no legal effect or classification determined.",
        "older": {"edition": "2018-02-01", "physical_pages": [1, 59, 60],
                  "labels": old_labels, "sha256": OLD_SHA},
        "newer": {"edition": "2023-07-01", "physical_pages": [1, 56],
                  "labels": new_labels, "sha256": NEW_SHA},
        "corpus_section": {"revision_pin_for_this_blob": CORPUS_REVISION, "path": CORPUS_PATH,
                           "labels": corpus_labels, "sha256": CORPUS_SHA},
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--older", type=Path, required=True)
    p.add_argument("--newer", type=Path, required=True)
    p.add_argument("--corpus-section", type=Path, required=True)
    args = p.parse_args()
    try:
        report = replay(args.older, args.newer, args.corpus_section)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        p.exit(2, f"BLOCKED: {exc}\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
