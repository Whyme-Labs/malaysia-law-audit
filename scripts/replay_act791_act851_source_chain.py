"""Bind the dated Act 791 pre-deletion reprint, Act 851, and frozen corpus roles."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

from replay_act851_customs_source import replay as replay_act851

ACT791_SHA = "99828b5df581a25d20f7c3ada1c78a19bffd03beec77f7049face645c6072da2"
ACT791_SIZE = 631534
REV = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
PINS = {
    "acts/2017/791-tourism-tax/s-003.md": "7b9dead2684d86f296bc138648fc7667be435e2a",
    "acts/2017/791-tourism-tax/s-066.md": "6cb83447a2cae54b374e2f73c0e9dbf306ef4ed6",
    "acts/2023/851-finance-no-2/s-097.md": "a8a951be7812f4c9478a87102abdd6c2c9dfa3c4",
    "acts/2023/851-finance-no-2/s-108.md": "75b09e62c46c26b0d5a4d54451f3746a67609abf",
}
SOURCE, TARGET, DATE, DELETE = PINS


def need(ok, label):
    if not ok:
        raise ValueError(label)


def flat(text):
    return " ".join(text.split())


def match(text, pattern, label):
    found = list(re.finditer(pattern, text, re.MULTILINE))
    need(len(found) == 1, label)
    return found[0]


def file_bytes(path):
    need(path.is_file(), f"expected a regular file: {path}")
    return path.read_bytes()


def pinned_corpus(root):
    output = {}
    for path, expected in PINS.items():
        raw = file_bytes(root / path)
        blob = b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw
        need(hashlib.sha1(blob).hexdigest() == expected, f"trusted corpus role mismatch: {path}")
        output[path] = raw.decode("utf-8")
    return output


def clause2(text, label):
    start = match(text, r"^[ \t]*\(2\)[ \t]+Subject to the general direction", f"{label}: s3(2) start")
    end = match(text, r"^[ \t]*\(3\)[ \t]+It shall be the duty", f"{label}: s3(3) boundary")
    need(start.start() < end.start(), f"{label}: s3(2) boundary order")
    return flat(text[start.start():end.start()])


def check_pre_deletion_pages(pages, frozen_s3):
    need(len(pages) == 66, "AGC pre-deletion Act 791 physical page count mismatch")
    cover, p11, p60 = (pages[n - 1] for n in (1, 11, 60))
    need("Act 791 TOURISM TAX ACT 2017 As at 1 January 2023" in flat(cover) and
         "this text is NOT AN AUTHENTIC TEXT" in flat(cover), "AGC pre-deletion Act 791 cover mismatch")

    root = match(p11, r"^[ \t]*3\.[ \t]+\(1\)[ \t]+The Director General shall", "p11 section 3 opening")
    need(root.start() < match(p11, r"^[ \t]*\(2\)[ \t]+Subject to the general direction",
                              "p11 subsection (2) marker").start(), "p11 section 3 boundary order")
    text = clause2(p11, "p11")
    need(text.endswith("other than those conferred in sections 21 and 66.") and
         text == clause2(frozen_s3, "post-deletion corpus"),
         "p11 full s3(2) or identity of the printed reference differs")

    heading66 = match(p60, r"^[ \t]*Forms to be used[ \t]*$", "p60 section 66 heading")
    open66 = match(p60, r"^[ \t]*66\.[ \t]+\(1\)[ \t]+Where any form has been prescribed",
                   "p60 actual section 66(1) body")
    sub2 = match(p60, r"^[ \t]*\(2\)[ \t]+The Director General may,", "p60 section 66(2) body")
    sub3 = match(p60, r"^[ \t]*\(3\)[ \t]+\(Deleted by Act A1673\)\.[ \t]*$",
                 "p60 separate section 66(3) printed A1673 mark")
    heading67 = match(p60, r"^[ \t]*Disputes and appeal[ \t]*$", "p60 following section heading")
    open67 = match(p60, r"^[ \t]*67\.[ \t]+Where any person disputes", "p60 following section 67")
    need(heading66.start() < open66.start() < sub2.start() < sub3.start() < heading67.start() < open67.start(),
         "p60 section 66 body and next-section boundary order mismatch")
    need("authority of the Director General." in flat(p60[open66.start():sub2.start()]) and
         flat(p60[sub2.start():sub3.start()]).endswith("submitted through electronic service."),
         "p60 expected separate section 66(1) and (2) clause endpoints")


def replay(before, amendment, corpus):
    raw = file_bytes(before)
    need(len(raw) == ACT791_SIZE and raw.startswith(b"%PDF-") and
         hashlib.sha256(raw).hexdigest() == ACT791_SHA, "AGC pre-deletion Act 791 PDF byte pin mismatch")
    frozen = pinned_corpus(corpus)
    result = subprocess.run(["pdftotext", "-enc", "UTF-8", "-layout", "-", "-"],
                            input=raw, capture_output=True, check=True, timeout=30)
    check_pre_deletion_pages(result.stdout.decode("utf-8").removesuffix("\f").split("\f"), frozen[SOURCE])

    printed = replay_act851(amendment)
    need(flat(frozen[TARGET].split("\n\n", 1)[1]) == "66. (Deleted by Act 851).",
         "post-deletion corpus target marker differs")
    date = printed["s97_2_printed_date"]
    deletion = printed["printed_deletion_command"]
    first, last = date["range_inclusive"]
    numbers = ", ".join(str(i) for i in range(first, last)) + f" and {last}"
    need(f"(2) Sections {numbers} come into operation on 1 January 2024." in flat(frozen[DATE]) and
         flat(frozen[DELETE].split("\n\n", 1)[1]) ==
         f"{deletion['amending_section']}. The principal Act is amended by deleting section {deletion['principal_section']}.",
         "frozen Act 851 corpus date/deletion messages do not match the checked printed roles")
    return {
        "register_reference": "inactive-11",
        "pre_deletion_act_791": {
            "source_role": "AGC updated English text as at 2023-01-01, not an authentic text",
            "sha256": ACT791_SHA, "physical_pages": 66, "section_3_2_page": 11,
            "section_66_body_page": 60,
            "note": "Subsections 66(1) and (2) have text; only 66(3) has a printed A1673 deletion mark",
        },
        "amending_act_851": {
            "source_role": printed["source_role"], "sha256": printed["pdf_sha256"],
            "s97_2_printed_date": date, "printed_deletion_command": deletion,
        },
        "frozen_corpus": {
            "reference_revision": REV, "checked_blobs": PINS,
            "section_3_2_text_matches_pre_deletion_reprint": "after layout whitespace normalization",
            "section_66_role": "post-deletion corpus marker only, not an exact post-deletion official PDF",
        },
        "scope": "Standalone source provenance only; no batch replay, legal interpretation, or classification",
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--agc-pre-deletion", required=True, type=Path)
    p.add_argument("--customs-amendment", required=True, type=Path)
    p.add_argument("--corpus", required=True, type=Path)
    args = p.parse_args()
    try:
        result = replay(args.agc_pre_deletion, args.customs_amendment, args.corpus)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        p.exit(2, f"BLOCKED: {exc}\n")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
