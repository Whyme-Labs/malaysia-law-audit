"""Replay the Act 851 tourism-tax source coordinates in the Customs English PDF."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

SHA = "46521e728fd9b8ef3954cb5a04815939f749d9494ed5e5c60409a0131640b414"
SIZE = 905417


def need(ok, message):
    if not ok:
        raise ValueError(message)


def unique(text, pattern, label):
    matches = list(re.finditer(pattern, text, re.MULTILINE))
    need(len(matches) == 1, label)
    return matches[0]


def flat(text):
    return " ".join(text.split())


def check_pages(pages):
    need(len(pages) == 209, "Act 851 physical page count mismatch")
    p1, p2, p199, p202 = [pages[i - 1] for i in (1, 2, 199, 202)]
    need("Act 851 FINANCE (NO. 2) ACT 2023" in flat(p1), "p1 printed Act 851 cover mismatch")
    publication = flat(p2)
    unique(publication, r"Date of Royal Assent [.… ]+27 December 2023", "p2 assent locator mismatch")
    unique(publication, r"Date of publication in the [.… ]+29 December 2023 Gazette",
           "p2 Gazette publication locator mismatch")

    chapter = unique(p199, r"^[ \t]*Chapter XII[ \t]*$", "p199 Chapter XII opening mismatch")
    heading = unique(p199, r"^[ \t]*AMENDMENTS TO THE TOURISM TAX ACT 2017[ \t]*$",
                     "p199 Tourism Tax Act heading mismatch")
    start = unique(p199, r"^[ \t]*97\.[ \t]+\(1\)", "p199 section 97 opening mismatch")
    split = unique(p199, r"^[ \t]*\(2\)[ \t]+Sections", "p199 section 97(2) opening mismatch")
    end = unique(p199, r"^[ \t]*Amendment of section 8[ \t]*$", "p199 section 98 heading mismatch")
    principal = unique(p199, r"^[ \t]*98\.[ \t]+The Tourism Tax Act 2017,", "p199 principal opening mismatch")
    need(chapter.start() < heading.start() < start.start() < split.start() < end.start() < principal.start(),
         "p199 Chapter XII printed anchors out of order")
    need(flat(p199[split.start():end.start()]) ==
         "(2) Sections 99, 100, 101, 102, 103, 104, 105, 106, 107, 108 and 109 come into operation on 1 January 2024.",
         "p199 printed s97(2) full list/date mismatch")
    unique(flat(p199[principal.start():]), r"the “principal Act” in this Chapter, is amended in section 8",
           "p199 principal Act designation mismatch")

    label = unique(p202, r"^[ \t]*Deletion of section 66[ \t]*$", "p202 deletion heading mismatch")
    deletion = unique(p202, r"^[ \t]*108\.[ \t]+The principal Act is amended by deleting section 66\.[ \t]*$",
                      "p202 complete section 108 deletion wording mismatch")
    successor = unique(p202, r"^[ \t]*109\.[ \t]+Section 70", "p202 section 109 opening mismatch")
    after = unique(p202, r"^[ \t]*Chapter XIII[ \t]*$", "p202 next chapter boundary mismatch")
    need(label.start() < deletion.start() < successor.start() < after.start(),
         "p202 section 108 printed boundaries out of order")


def replay(path):
    need(path.is_file(), "expected a regular Customs Act 851 PDF")
    raw = path.read_bytes()
    need(len(raw) == SIZE and raw.startswith(b"%PDF-") and
         hashlib.sha256(raw).hexdigest() == SHA, "Customs Act 851 English PDF byte pin mismatch")
    result = subprocess.run(["pdftotext", "-enc", "UTF-8", "-layout", "-", "-"],
                            input=raw, capture_output=True, check=True, timeout=30)
    check_pages(result.stdout.decode("utf-8").removesuffix("\f").split("\f"))
    return {
        "source_role": "Royal Malaysian Customs MyTTx-linked English Act 851 publication",
        "pdf_sha256": SHA, "physical_pages": 209,
        "publisher_dates": {"physical_page": 2, "assent": "2023-12-27", "gazette_publication": "2023-12-29"},
        "printed_chapter_principal": {"physical_page": 199, "chapter": "XII", "act": "Tourism Tax Act 2017"},
        "s97_2_printed_date": {"physical_page": 199, "range_inclusive": [99, 109], "date": "2024-01-01"},
        "printed_deletion_command": {"physical_page": 202, "amending_section": 108, "principal_section": 66},
        "related_register_case": "inactive-11",
        "scope": "Dated Act 851 wording only; no exact pre-deletion Act 791 bytes, batch replay or legal conclusion",
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--customs-pdf", required=True, type=Path)
    args = p.parse_args()
    try:
        result = replay(args.customs_pdf)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        p.exit(2, f"BLOCKED: {exc}\n")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
