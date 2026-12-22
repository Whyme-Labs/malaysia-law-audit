"""Verify both original A1550 title clauses against the two exact corpus roles."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

from replay_act242_a1550_title_lineage import PINS, REV, check_corpus, need


PDF_SHA = "65ea60e33093ccd52d667cfb1d455660bf683ff80c857a51d756823b49391051"
PDF_SIZE = 329597


def flat(text):
    return " ".join(text.split())


def once(page, pattern, label):
    matches = list(re.finditer(pattern, page, re.MULTILINE))
    need(len(matches) == 1, label)
    return matches[0]


def check_pages(pages, clauses):
    need(len(pages) == 33 and
         "Act A1550 VALUERS, APPRAISERS AND ESTATE AGENTS (AMENDMENT) ACT 2017" in flat(pages[0]),
         "A1550 enacted PDF cover or physical page count mismatch")
    publication = flat(pages[1])
    once(publication, r"Date of Royal Assent [. …]+9 October 2017", "p2 Royal Assent locator mismatch")
    once(publication, r"Date of publication in the Gazette [. …]+17 October 2017",
         "p2 Gazette publication locator mismatch")
    p3, p4 = pages[2:4]
    once(flat(p3), r"\[\s*\] ENACTED by the Parliament of Malaysia as follows:",
         "p3 appointment date bracket mismatch")
    once(flat(p3), r"\(2\) This Act comes into operation on a date to be appointed by the Minister by notification in the Gazette\.",
         "p3 section 1(2) appointment wording mismatch")
    long_heading = once(p3, r"^[ \t]*Amendment of long title[ \t]*$", "p3 long-title heading mismatch")
    short_heading = once(p3, r"^[ \t]*Amendment of section 1[ \t]*$", "p3 short-title heading mismatch")
    long = once(p3, r"^[ \t]*2\.[ \t]+The Valuers,", "p3 section 2 opener mismatch")
    short = once(p3, r"^[ \t]*3\.[ \t]+Section 1", "p3 section 3 opener mismatch")
    after = once(p4, r"^[ \t]*Amendment of section 2[ \t]*$", "p4 following heading mismatch")
    following = once(p4, r"^[ \t]*4\.[ \t]+Section 2", "p4 section 4 opener mismatch")
    need(long_heading.start() < long.start() < short_heading.start() < short.start()
         and after.start() < following.start(), "enacted clause boundary order mismatch")
    source_clauses = (flat(p3[long.start():short_heading.start()]), flat(p3[short.start():]))
    for i, (source, corpus) in enumerate(zip(source_clauses, clauses), start=2):
        need(source == corpus, f"enacted A1550 s{i} complete wording differs from its corpus role")


def file_bytes(path):
    need(path.is_file(), f"expected regular file: {path}")
    return path.read_bytes()


def replay(pdf, corpus_paths):
    raw = file_bytes(pdf)
    need(len(raw) == PDF_SIZE and raw.startswith(b"%PDF-") and
         hashlib.sha256(raw).hexdigest() == PDF_SHA, "A1550 enacted PDF byte pin")
    clauses = []
    for i, path in enumerate(corpus_paths):
        data = file_bytes(path)
        check_corpus(data, i)
        clauses.append(flat("\n".join(line for line in data.decode("utf-8").splitlines()
                                      if not line.startswith("#"))))
    text = subprocess.run(["pdftotext", "-enc", "UTF-8", "-layout", "-", "-"],
                          input=raw, capture_output=True, check=True, timeout=30).stdout.decode("utf-8")
    check_pages(text.removesuffix("\f").split("\f"), clauses)
    return {
        "source_role": "AGC-hosted original English A1550 enactment",
        "enacted_pdf_sha256": PDF_SHA, "physical_pages": 33,
        "assent_and_gazette_publication": {"page": 2, "dates": ["2017-10-09", "2017-10-17"]},
        "appointment_clause": {"page": 3, "printed_date_bracket": "empty"},
        "title_clauses": [
            {"enacted_section": 2, "printed_target": "Act 242 long title", "physical_page": 3,
             "corpus_blob": PINS[0]},
            {"enacted_section": 3, "printed_target": "Act 242 section 1", "physical_page": 3,
             "corpus_blob": PINS[1]},
        ],
        "following_section_4_page": 4, "corpus_reference_revision": REV,
        "comparison": "complete clauses after layout whitespace normalization",
        "scope": "Enacted wording only; no standalone appointment notice, legal-effect or coverage change",
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--enacted", required=True, type=Path)
    p.add_argument("--a1550-s2", required=True, type=Path)
    p.add_argument("--a1550-s3", required=True, type=Path)
    args = p.parse_args()
    try:
        receipt = replay(args.enacted, (args.a1550_s2, args.a1550_s3))
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        p.exit(2, f"BLOCKED: {exc}\n")
    print(json.dumps(receipt, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
