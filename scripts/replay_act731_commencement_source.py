#!/usr/bin/env python3
"""Replay the printed Act 731 date and two selected corpus witnesses."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

CORPUS_REV = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
PINS = {
    "agc": "c74520b2971a1ff19d88eda8c260dce32c766fa848d77e8f01faa9d33188943f",
    "bnm": "a302838fcf5b15b29267d100517a07e6e02e804c34c40d25627b4e73429926d0",
    "readme": "956ca6b230b0d228b2242f378cfa62bbc5df43169f526d04b32212896656aafb",
    "section": "7c11108e87aea25db3aaf412d2048639e4276c4a4f4586b0f5d1d7e3ae5912a5",
}
CLAUSE = "(2) This Act comes into operation on a date to be appointed by the Minister by notification in the Gazette."
READ_ME = 'In force: 2015-10-01 (the day the reprint states its text is "As at").'


def pinned(path, role):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != PINS[role]:
        raise ValueError(f"{role}: SHA-256 mismatch")
    return data


def page(data, number):
    n = str(number)
    return subprocess.run(
        ["pdftotext", "-enc", "UTF-8", "-layout", "-f", n, "-l", n, "-", "-"],
        input=data, capture_output=True, check=True, timeout=30,
    ).stdout.decode("utf-8")


def unique(marker, text, label):
    if text.count(marker) != 1:
        raise ValueError(f"missing or ambiguous witness: {label}")


def normalized(text):
    return " ".join(text.split())


def replay(args):
    files = {role: pinned(getattr(args, role), role) for role in PINS}
    unique("Act 731 MONEY SERVICES BUSINESS ACT 2011 As at 1 October 2015",
           normalized(page(files["agc"], 1)), "AGC dated cover")
    agc_opening = normalized(page(files["agc"], 9))
    unique("[1 December 2011, P.U. (B) 590/2011] ENACTED by the Parliament",
           agc_opening, "AGC bracketed date")
    unique("1. (1) This Act may be cited as the Money Services Business Act 2011. "
           + CLAUSE + " (3) This Act shall not apply", agc_opening, "AGC section 1(2)")
    bnm_cover = normalized(page(files["bnm"], 1))
    unique("Act 731 Money Services Business Act 2011 Date of Royal Assent",
           bnm_cover, "BNM identity")
    unique("[1 December 2011.] PU(B) 590/2011. ARRANGEMENT OF SECTIONS",
           bnm_cover, "BNM bracketed date")
    unique(READ_ME, files["readme"].decode("utf-8").splitlines(), "corpus README label")
    unique(CLAUSE, files["section"].decode("utf-8").splitlines(), "corpus section 1(2)")
    return {
        "agc_physical_pages": [1, 9],
        "bnm_physical_pages": [1],
        "sha256": PINS,
        "corpus_revision_for_selected_files": CORPUS_REV,
        "scope": "Publication wording and two corpus files only; no original Gazette notice or determination of legal effect.",
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for role in PINS:
        p.add_argument("--" + role, type=Path, required=True)
    try:
        result = replay(p.parse_args())
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        p.exit(2, f"BLOCKED: {exc}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
