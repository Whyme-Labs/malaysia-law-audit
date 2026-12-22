#!/usr/bin/env python3
"""Replay the separate actor and branch anchors in the dated Act 731 reprint."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

PDF_SHA = "c74520b2971a1ff19d88eda8c260dce32c766fa848d77e8f01faa9d33188943f"
REV = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
CASES = (
    (47, 13, 48, 50, "A licensee", 7, "b7bb6b140faf87d57a3921ef684fff88bef552e9"),
    (73, 14, 71, 75, "Any person", 9, "2e0d39cfd535a94259cf0d9207ea732ea626b93a"),
)


def need(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    need(path.is_file(), f"expected a regular file: {path}")
    return path.read_bytes()


def flat(text):
    return " ".join(text.split())


def find_once(pattern, text, label):
    matches = list(re.finditer(pattern, text, re.MULTILINE))
    need(len(matches) == 1, label)
    return matches[0]


def pdf_pages(path):
    raw = read(path)
    need(len(raw) == 878923 and raw.startswith(b"%PDF-") and
         hashlib.sha256(raw).hexdigest() == PDF_SHA, "Act 731 AGC PDF byte pin")
    poppler = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", "-", "-"],
                             input=raw, capture_output=True, check=True, timeout=30)
    pages = poppler.stdout.decode("utf-8").removesuffix("\f").split("\f")
    need(len(pages) == 97 and
         "Act 731 MONEY SERVICES BUSINESS ACT 2011 As at 1 October 2015" in flat(pages[0]),
         "Act 731 cover or page count mismatch")
    return pages


def verify(pages, path, case):
    section, sub, head, target, actor, condition, pin = case
    label = f"s{section}({sub})"
    raw = read(path)
    blob = b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw
    need(hashlib.sha1(blob).hexdigest() == pin, f"s{section}: corpus role pin mismatch")
    corpus = raw.decode("utf-8")
    root = rf"^[ \t]*{section}\.[ \t]+\(1\)[ \t]+"
    next_root = rf"^[ \t]*{section + 1}\.[ \t]+"
    psection = "\n".join(pages[head - 1:target])
    po = find_once(root, psection, f"s{section}: missing or duplicate physical opening")
    close = find_once(next_root, psection, f"s{section}: missing or duplicate next section")
    pp = pages[target - 1]
    following = find_once(next_root, pp, f"{label}: next section falls outside target page")
    need(po.start() < close.start(), f"s{section}: physical opening order mismatch")
    cs = find_once(root, corpus, f"s{section}: corpus opening mismatch")
    pstart = find_once(rf"^[ \t]*\({sub}\)[ \t]+{re.escape(actor)} who—",
                       pp, f"{label}: physical actor heading mismatch")
    cstart = find_once(rf"^[ \t]*\({sub}\)[ \t]+{re.escape(actor)} who—",
                       corpus, f"{label}: corpus actor heading mismatch")
    if section == 47:
        pstop = find_once(r"^[ \t]*\(14\)[ \t]+A money services business agent",
                          pp, f"{label}: following subsection boundary mismatch").start()
        cstop = find_once(r"^[ \t]*\(14\)[ \t]+A money services business agent",
                          corpus, f"{label}: following corpus boundary mismatch").start()
    else:
        pstop = find_once(r"^[ \t]*Power of the Bank to issue guidelines, etc\.[ \t]*$",
                          pp, f"{label}: following section heading mismatch").start()
        cstop = len(corpus)
    need(pstart.start() < pstop < following.start() and cs.start() < cstart.start() < cstop,
         f"{label}: actor and closing anchor order mismatch")
    start_on_physical_scope = sum(len(p) + 1 for p in pages[head - 1:target - 1]) + pstart.start()
    need(po.start() < start_on_physical_scope < close.start(),
         f"{label}: physical branch is outside its section")
    ptext = pp[pstart.start():pstop]
    ctext = corpus[cstart.start():cstop]
    need(flat(ptext) == flat(ctext), f"{label}: whole subsection wording differs")
    need(re.findall(r"^[ \t]*\(([a-z])\)[ \t]+", ptext, re.MULTILINE) == ["a", "b"],
         f"{label}: expected exactly two printed branch starts")
    pb = find_once(r"^[ \t]*\(b\)[ \t]+", ptext, f"{label}: second branch mismatch")
    branch_a, branch_b = flat(ptext[:pb.start()]), flat(ptext[pb.start():])
    need(f"subsection ({condition})" in branch_a and "on conviction" not in branch_a and
         branch_b.startswith("(b) contravenes subsection (10)") and "on conviction" in branch_b,
         f"{label}: adjacent branch roles mismatch")
    return {
        "actor_heading": actor, "subsection": label, "section_opens_on_pdf_page": head,
        "subsection_and_next_section_on_pdf_page": target,
        "branch_a_printed_reference": f"subsection ({condition})",
        "branch_b_printed_reference": "subsection (10)",
        "conviction_wording_printed_in": "b", "corpus_blob": pin,
        "comparison": "whole subsection after layout whitespace normalization",
    }, branch_b


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--agc", type=Path, required=True)
    p.add_argument("--s47", type=Path, required=True)
    p.add_argument("--s73", type=Path, required=True)
    args = p.parse_args()
    try:
        pages = pdf_pages(args.agc)
        checked = [verify(pages, path, case) for path, case in zip((args.s47, args.s73), CASES)]
        need(checked[0][1] == checked[1][1], "repeated branch (b) text does not match")
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        p.exit(2, f"BLOCKED: {exc}\n")
    print(json.dumps({
        "agc_pdf_sha256": PDF_SHA, "corpus_reference_revision": REV,
        "branches": [record for record, _ in checked],
        "branch_b_wording_matches_across_sections": True,
        "scope": "Printed wording and source coordinates only; no legal-effect or coverage determination",
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
