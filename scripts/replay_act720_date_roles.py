#!/usr/bin/env python3
"""Replay the distinct Act 720 date roles from exact, local inputs."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

PDF = "41722f3539486ac1b780f779a3353219ef721e402509d0c178c8a0675629a4c2"
PIN = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
README = ("abd4663e37fe62308171b0f5ded351958bf5def1a591e90956ac5c9c938c6b6e",
          "d063e7c558e8469390821de49549badd30ef074f")
SECTION1 = ("c1b0bf1f289854372ae26fb08623cbe2e370b08a10ada68c64d1cda5d99f9445",
            "7103a313e4559dd4616909564e8714f72d6b827d")
SECTIONS = [12, 13, 14, 15, 16, 17, 22, 23, 24, 25, 26, 27]


def need(good, message):
    if not good:
        raise ValueError(message)


def pinned(path, sha256, role, blob=None):
    need(path.is_file(), f"{role}: regular file required")
    value = path.read_bytes()
    need(hashlib.sha256(value).hexdigest() == sha256, f"{role}: SHA-256 mismatch")
    if blob:
        actual = hashlib.sha1(f"blob {len(value)}\0".encode() + value).hexdigest()
        need(actual == blob, f"{role}: Git blob mismatch")
    return value


def lines_at(pdf, n):
    text = subprocess.run(
        ["pdftotext", "-layout", "-f", str(n), "-l", str(n), "-", "-"],
        input=pdf, capture_output=True, check=True, timeout=15,
    ).stdout.decode("utf-8")
    parts = text.split("\f")
    need(len(parts) == 2 and not parts[-1].strip(), f"physical page {n}: boundary not found")
    return [line.strip() for line in parts[0].splitlines() if line.strip()]


def anchor(lines, pattern):
    hits = [i for i, line in enumerate(lines) if re.search(pattern, line)]
    need(len(hits) == 1, f"source anchor missing or ambiguous: {pattern}")
    return hits[0]


def printed_roles(cover, note, section1):
    need(anchor(cover, r"^Act 720$") < anchor(cover, r"^As at 21 July 2023$")
         < anchor(cover, r"NOT AN AUTHENTIC TEXT\.$"), "cover dates and roles out of order")
    assent = anchor(note, r"^Date of Royal Assent.*24 January 2011$")
    publication = anchor(note, r"^Gazette.*27 January 2011$")
    amendment = anchor(note, r"^Latest amendment made$")
    boundary = anchor(note, r"^PREVIOUS REPRINTS$")
    need(note[0] == "2" and assent < publication < amendment < boundary,
         "front matter roles out of order")
    block = " ".join(note[amendment:boundary])
    block = " ".join(re.sub(r"[.…]+", " ", block).split())
    m = re.fullmatch(
        r"Latest amendment made by Act A1647 which came into operation on "
        r"22 February 2022; except sections (\d+(?:, \d+)* and \d+), 21 July 2023", block,
    )
    need(m is not None, "split A1647 dates, exception scope, or boundaries missing")
    listed = [int(n) for n in re.findall(r"\d+", m[1])]
    need(listed == SECTIONS, "numbered A1647 exception list mismatch")
    heading = anchor(section1, r"^Short title and commencement$")
    next_heading = anchor(section1, r"^Interpretation$")
    next_root = anchor(section1, r"^2\. \(1\)")
    need(heading + 1 < next_heading < next_root, "s1 print boundaries out of order")
    source = " ".join(" ".join(section1[heading + 1:next_heading]).split())
    need(re.fullmatch(
        r"1\. \(1\) This Act may be cited as the Malaysia Deposit Insurance Corporation Act 2011\. "
        r"\(2\) This Act comes into operation on 31 December 2010\.", source,
    ), "full s1 text or body date does not match")
    return source, listed


def corpus_roles(readme, section1, printed):
    metadata = readme.decode("utf-8-sig").splitlines()
    intro = anchor(metadata, r"^Malaysia Deposit Insurance Corporation Act 2011.*as at 2023-07-21,")
    claim = anchor(metadata, r"^In force: 2022-02-22 \(the day the latest amendment.*Act A1647,")
    need(metadata[0] == "# Malaysia Deposit Insurance Corporation Act 2011 [Act 720]"
         and intro < claim, "frozen Act 720 README date roles mismatch")
    body = section1.decode("utf-8-sig").splitlines()
    need(body[0] == "# Section 1. Short title and commencement"
         and " ".join(" ".join(body[1:]).split()) == printed, "corpus s1 differs from printed s1")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pidm-pdf", type=Path, required=True)
    p.add_argument("--corpus-readme", type=Path, required=True)
    p.add_argument("--corpus-s1", type=Path, required=True)
    args = p.parse_args()
    try:
        pdf = pinned(args.pidm_pdf, PDF, "PIDM-hosted PDF")
        readme = pinned(args.corpus_readme, README[0], "corpus README", README[1])
        body = pinned(args.corpus_s1, SECTION1[0], "corpus s1", SECTION1[1])
        printed, listed = printed_roles(*(lines_at(pdf, page) for page in (1, 2, 18)))
        corpus_roles(readme, body, printed)
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        print(f"Act 720 date replay refused: {exc}", file=sys.stderr)
        return 2
    print(json.dumps({
        "scope": "Printed and frozen metadata roles only; no legal effect or current status",
        "source_pdf_sha256": PDF,
        "source_role": "PIDM-hosted AGC updated text; cover states it is not authentic",
        "corpus_revision": PIN,
        "corpus_blobs": {"readme": README[1], "s1": SECTION1[1]},
        "corpus_readme_labels": {"as_at": "2023-07-21", "in_force_field": "2022-02-22",
                                  "in_force_rationale": "latest included amendment A1647"},
        "printed_cover_as_at": {"physical_page": 1, "date": "2023-07-21"},
        "printed_front_matter": {
            "physical_page": 2, "royal_assent": "2011-01-24", "gazette_publication": "2011-01-27",
            "amendment_note": {
                "amendment": "A1647", "date": "2022-02-22",
                "exception_date": "2023-07-21", "listed_exception_sections": listed,
            },
        },
        "printed_s1_2_body_date": {"physical_page": 18, "date": "2010-12-31",
                                    "matches_frozen_corpus_selected_section": True},
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
