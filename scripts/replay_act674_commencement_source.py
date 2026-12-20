"""Replay Act 674's dated reprint and two pinned source records."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

PDF_SHA = "eb3b4d856838ee85ac39352e244a5710f44524eeee32e98f33843c6d15f4059c"
REV = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
README = "6ab9835e966a730f50715e687e75f36407d9c8ba"
SECTION = "3ad67f07f9afed9795a9c2123b95fd9e0efbc54e"
CLAUSE = "(2) This Act comes into operation on a date to be appointed by the Minister by notification in the Gazette and the Minister may appoint different dates for the coming into operation of different provisions of this Act."


def need(ok, message):
    if not ok:
        raise ValueError(message)


def page_text(raw):
    need(len(raw) == 389406 and raw.startswith(b"%PDF-") and
         hashlib.sha256(raw).hexdigest() == PDF_SHA, "Act 674 reprint byte pin")
    text = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", "-", "-"],
                          input=raw, capture_output=True, check=True).stdout.decode("utf-8")
    pages = text.removesuffix("\f").split("\f")
    need(len(pages) == 71, "Act 674 reprint page count")
    return pages


def verify_pdf(pages):
    cover, body = (" ".join(pages[i].split()) for i in (0, 8))
    need("Act 674 PATHOLOGY LABORATORY ACT 2007 As at 1 November 2017" in cover, "dated cover")
    need("for matters connected therewith. [ ] ENACTED by the Parliament" in body, "blank date brackets")
    need("Part I PRELIMINARY Short title and commencement 1. (1) This Act may be cited as the "
         "Pathology Laboratory Act 2007. " + CLAUSE + " Interpretation 2." in body, "section 1(2)")
    note = re.findall(r"(?m)^[ \t]*\*NOTE—This Act is not yet in force\.[ \t]*$", pages[8])
    need(len(note) == 1 and body.endswith("*NOTE—This Act is not yet in force."),
         "separate page-bottom edition note")


def corpus_text(raw, expected):
    prefix = f"blob {len(raw)}\0".encode("ascii")
    need(hashlib.sha1(prefix + raw).hexdigest() == expected, "corpus blob pin")
    return raw.decode("utf-8")


def verify_corpus(readme, section):
    note = corpus_text(readme, README).splitlines()
    body = corpus_text(section, SECTION).splitlines()
    need(len(note) > 4 and note[4] == 'In force: 2017-11-01 (the day the reprint states its text is "As at").',
         "README claim line")
    need(body.count(CLAUSE) == 1, "corpus section 1(2) clause")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("reprint", "readme", "section"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    try:
        verify_pdf(page_text(args.reprint.read_bytes()))
        verify_corpus(args.readme.read_bytes(), args.section.read_bytes())
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(2, f"BLOCKED: {exc}\n")
    print(json.dumps({"pdf_sha256": PDF_SHA, "physical_pages": [1, 9],
                      "corpus_revision_for_pins": REV, "selected_corpus_blobs": [README, SECTION],
                      "scope": "Dated publication and corpus metadata only; no commencement notice, full corpus revision or operative status verified."}, indent=2))


if __name__ == "__main__":
    main()
