#!/usr/bin/env python3
"""Verify the dated Act 564 AGC reprint and two frozen corpus records."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

PDF_SHA = "f139a4c2abd3fa9ece609dd13ae7116c80cd9be8ba5410284733c1c1d2a25552"
CORPUS = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
ACT = "acts/1997/564-telemedicine"
PINS = {
    "README.md": "daa44bbc2a67f352dcae7b7b6c9dac6537b388a1",
    "s-001.md": "b20d409aa00e815c65d8a998dbb6b3eb3a28b1d5",
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def file_bytes(path):
    need(path.is_file(), f"expected a regular file: {path}")
    return path.read_bytes()


def flat(text):
    return " ".join(text.split())


def replay(pdf, corpus):
    raw = file_bytes(pdf)
    need(raw.startswith(b"%PDF-") and hashlib.sha256(raw).hexdigest() == PDF_SHA,
         "Act 564 AGC reprint: PDF identity mismatch")
    result = subprocess.run(
        ["pdftotext", "-enc", "UTF-8", "-layout", "-", "-"],
        input=raw, capture_output=True, check=True, timeout=30)
    pages = result.stdout.decode("utf-8").removesuffix("\f").split("\f")
    need(len(pages) == 11, "Act 564 reprint: expected 11 physical pages")
    p1, p2, p5 = (flat(pages[n - 1]) for n in (1, 2, 5))
    need("Act 564 TELEMEDICINE ACT 1997" in p1 and
         "Incorporating all amendments up to 1 January 2006" in p1,
         "p1: cover identity or reprint cutoff mismatch")
    need(re.search(r"Date of Royal Assent [.…\s]+18 June 1997", p2) and
         re.search(r"Date of publication in the Gazette [.…\s]+30 June 1997", p2),
         "p2: assent or publication date mismatch")
    body = re.search(
        r"Act 564 TELEMEDICINE ACT 1997 An Act .*?\[\s*\] BE IT ENACTED .*?"
        r"Short title and commencement (1\. \(1\) .*?) Interpretation 2\.",
        p5)
    need(body, "p5: empty commencement bracket or section 1 boundary missing")

    for filename, expected in PINS.items():
        data = file_bytes(corpus / ACT / filename)
        blob = b"blob " + str(len(data)).encode("ascii") + b"\0" + data
        need(hashlib.sha1(blob).hexdigest() == expected, f"corpus blob mismatch: {filename}")
        if filename == "README.md":
            meta = flat(data.decode("utf-8"))
            need("Belum Berkuat Kuasa" in meta and "In force: 2006-01-01" in meta and
                 "incorporates all amendments" in meta,
                 "corpus README date/status labels mismatch")
        else:
            _, sep, s1 = data.decode("utf-8").partition("\n\n")
            need(sep and flat(s1) == body.group(1), "whole section 1 wording mismatch")

    return {
        "source_role": "AGC-hosted 2006 reprint cited by the frozen corpus",
        "pdf_sha256": PDF_SHA, "physical_pages": len(pages),
        "amendments_cutoff": {"date": "2006-01-01", "page": 1},
        "royal_assent": {"date": "1997-06-18", "page": 2},
        "gazette_publication": {"date": "1997-06-30", "page": 2},
        "commencement_page": {"page": 5, "date_bracket_printed": "empty",
                              "section_1_matches_after_layout_whitespace_normalization": True},
        "corpus_metadata": {"title_marker": "Belum Berkuat Kuasa",
                            "in_force_label_date": "2006-01-01"},
        "corpus_reference_revision": CORPUS,
        "checked_corpus_blobs": {f"{ACT}/{filename}": sha for filename, sha in PINS.items()},
        "scope": "Dated page and blob provenance only; no appointment instrument or current-law finding",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path, required=True)
    parser.add_argument("--corpus", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = replay(args.pdf, args.corpus)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(2, f"BLOCKED: {exc}\n")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
