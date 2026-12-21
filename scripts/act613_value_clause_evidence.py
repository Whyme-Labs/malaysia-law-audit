"""Replay selected printed clauses in the pinned BNM Act 613 edition."""

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

PDF = "71592c46120cc401dbc283c14b7be3c843f503380046e86cc2ed0d334f30ecda"
REV = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
FIXTURES = (
    ("4a", "610ae04271a5dc01489a5a1569c4883da1856ec4", 5, 21, "2", r"^[ \t]*\(3\)[ \t]+"),
    ("28g", "4888a36ac49e9b07d7778bef3473ccf1a6c28779", 5, 52, "2", r"^[ \t]*Questioning and search powers"),
    ("s51", "f002f6da4eb94a08514e40a221c0c17b30ba1f14", 33, 82, "5", r"^[ \t]*\(6\)[ \t]+"),
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verify_page(page, corpus, marker, stop):
    matches = list(re.finditer(r"(?ms)^[ \t]*(\(" + marker + r"\)[ \t]+.*?)(?=" + stop + r")", page))
    require(len(matches) == 1 and " ".join(matches[0][1].split()) == corpus,
            "printed clause differs or physical boundary is ambiguous")


def verify(pdf, files):
    require(len(pdf) == 1555177 and pdf.startswith(b"%PDF-")
            and hashlib.sha256(pdf).hexdigest() == PDF, "BNM PDF byte pin")
    t = subprocess.run(
        ["pdftotext", "-layout", "-enc", "UTF-8", "-", "-"],
        input=pdf, capture_output=True, check=True, timeout=30,
    ).stdout.decode("utf-8").removesuffix("\f").split("\f")
    require(len(t) == 184 and "As at 1 March 2026" in t[0], "edition label or page count")
    require(re.search(r"(?m)^[ \t]*4A\.[ \t]*\(1\)", t[20]) and
            re.search(r"(?m)^[ \t]*28G\.[ \t]*\(1\)", t[50]) and
            re.search(r"(?m)^[ \t]*28H\.[ \t]*\(1\)", t[51]) and
            re.search(r"(?m)^[ \t]*51\.[ \t]*\(1\)", t[79]) and
            re.search(r"(?m)^[ \t]*\(4\)[ \t]+Subsection \(3\)", t[81]),
            "printed neighboring boundaries")
    require(len(files) == len(FIXTURES), "wrong corpus role count")
    for raw, (role, pin, line, page, marker, stop) in zip(files, FIXTURES):
        require(hashlib.sha1(("blob %d\0" % len(raw)).encode("ascii") + raw).hexdigest() == pin,
                role + " corpus blob pin")
        verify_page(t[page - 1], raw.decode("utf-8").splitlines()[line - 1], marker, stop)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for role in ("pdf", "4a", "28g", "s51"):
        p.add_argument("--" + role, required=True, type=Path)
    a = vars(p.parse_args())
    try:
        verify(a["pdf"].read_bytes(), [a[x[0]].read_bytes() for x in FIXTURES])
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        p.exit(2, f"BLOCKED: {exc}\n")
    print(json.dumps({
        "pdf_sha256": PDF,
        "physical_pages": [1, 21, 51, 52, 80, 82],
        "corpus_revision_for_pins": REV,
        "corpus_blobs": {x[0]: x[1] for x in FIXTURES},
        "scope": "Dated printed clauses and selected corpus bytes only; no formula interpretation, calculation or legal effect.",
    }))


if __name__ == "__main__":
    main()
