#!/usr/bin/env python3
"""Distinguish the two identical Act 613 clause bodies by dated printed role."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

PDF = "71592c46120cc401dbc283c14b7be3c843f503380046e86cc2ed0d334f30ecda"
PIN = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
FOLDER = "acts/2001/613-anti-money-laundering-anti-terrorism-financing-anti-restrict"
ROLES = {
    "66G": ("VIA", 106, 108, "s-066-g.md", "e34667b4b5a95a3afee440fba3571a0d83060713",
            "420cf92299a0aaa687e8688b622eba76b0dec00057382badd17f3685cf28beb2", 31),
    "66J": ("VIB", 110, 111, "s-066-j.md", "25c8cbda8b7b3d029bce3bc85d0ae6c361afc6be",
            "91b939992e3ab986f1be86b937c1229792449aad2806a69995868e6f80b99f05", 29),
}
SHARED = "c0faa9d5612ebdf8b949ae7df34b09d6420ed1d53d53201992d8c4630da6c0c8"


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def pinned(path, expected, role):
    need(path.is_file(), f"{role}: regular file required")
    raw = path.read_bytes()
    need(digest(raw) == expected, f"{role}: SHA-256 mismatch")
    return raw


def anchor(lines, pattern):
    hits = [i for i, l in enumerate(lines) if re.search(pattern, l)]
    need(len(hits) == 1, f"missing or ambiguous printed anchor: {pattern}")
    return hits[0]


def norm(lines):
    return " ".join(" ".join(lines).split())


def page_body(pages, n):
    lines = [l.strip() for l in pages[n-1].splitlines() if l.strip()]
    if n % 2 == 0:
        need(re.fullmatch(rf"{n}\s+Laws of Malaysia\s+ACT 613", lines[0]), "incorrect even running header")
        return lines[1:]
    need(re.fullmatch(rf"Anti-Money Laundering, Anti-Terrorism\s+{n}", lines[0])
         and lines[1:3] == ["Financing, Anti-Restricted Activity Financing",
                            "and Proceeds of Unlawful Activities"], "incorrect odd running header")
    return lines[3:]


def printed_roles(pdf):
    need(len(pdf) == 1555177 and pdf.startswith(b"%PDF-"), "wrong PDF size or identity")
    raw = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", "-", "-"],
                         input=pdf, capture_output=True, check=True, timeout=45).stdout.decode("utf-8")
    pages = raw.split("\f")
    need(len(pages) == 185 and not pages[-1].strip(), "wrong physical page count")
    cover = norm(pages[0].splitlines())
    need("ONLINE VERSION OF UPDATED TEXT OF REPRINT Act 613" in cover
         and "As at 1 March 2026" in cover and "NOT AN AUTHENTIC TEXT." in cover,
         "wrong edition or printed limitation")
    arrangement = pages[6].splitlines()
    output = {}
    for section, (part, first, last, _, _, _, _) in ROLES.items():
        heading = f"Examination of compliance with Part {part}"
        need(sum(bool(re.fullmatch(rf"\s*{section}\.\s+{heading}\s*", line))
                 for line in arrangement) == 1, "wrong separate arrangement heading")
        body_first = page_body(pages, first)
        h = anchor(body_first, "^"+heading+"$")
        s = anchor(body_first, rf"^{section}\. \(1\)")
        need(h+1 == s, "wrong section or heading adjacency")
        initial = body_first[s:]
        if section == "66G":
            note = anchor(initial, r"^\*NOTE—")
            need(note == 1 and initial[-1].startswith("**NOTE—"),
                 "incorrect preceding-section note boundary")
            initial = initial[:note]
        continuation = []
        for n in range(first+1,last+1):
            continuation.extend((n, l) for l in page_body(pages,n))
        lines = [(first,l) for l in initial]+continuation
        texts = [l for _,l in lines]
        boundary = anchor(texts, "^PART VIB$" if section == "66G" else "^PART VII$")
        need(lines[boundary][0] == last, "wrong following Part boundary page")
        texts = texts[:boundary]
        lines = lines[:boundary]
        need(not any(re.match(r"^\d+[A-Z]?\. ", l) for l in texts[1:]),
             "intervening section opening")
        labels = [(i,re.match(r"^\(([2-6])\)",l).group(1))
                  for i,l in enumerate(texts) if re.match(r"^\(([2-6])\)",l)]
        need([label for _,label in labels] == list("23456"), "wrong subsection sequence")
        fourth,fifth,sixth = [i for i,label in labels if label in "456"]
        need(lines[fifth][0] == lines[sixth][0] == last, "wrong selected physical page")
        if section == "66G":
            need(lines[fourth][0] == 107 and lines[fourth+1][0] == 107
                 and lines[fourth+3][0] == 108, "wrong subsection (4) crossing")
        else:
            need(lines[fourth][0] == 111, "wrong subsection (4) page")
        a = fourth+1
        b = anchor(texts[fourth:fifth],r"^\(b\) appear")+fourth
        need(texts[a].startswith("(a) give") and a < b < fifth < sixth,
             "wrong neighbouring branches")
        blocks = [norm(texts[fourth:a]),norm(texts[a:b]),norm(texts[b:fifth]),
                  norm(texts[fifth:sixth]),norm(texts[sixth:])]
        output[section] = blocks
    return output


def corpus_roles(raw, section):
    part, _, _, _, blob, sha, selected = ROLES[section]
    need(digest(raw) == sha and hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest() == blob,
         f"{section}: wrong corpus identity")
    lines = raw.decode("utf-8").splitlines()
    need(lines[0] == f"# Section {section}. Examination of compliance with Part {part}"
         and lines[2].startswith(f"{section}. (1)") and len(lines) == selected+2,
         "wrong corpus heading or terminal boundary")
    blocks = lines[selected-7:selected+2:2]
    need([b.split(" ",1)[0] for b in blocks] == ["(4)","(a)","(b)","(5)","(6)"],
         "wrong corpus adjacent markers")
    return blocks


def replay(pdf, by_role):
    need(set(by_role) == set(ROLES), "wrong source role set")
    printed = printed_roles(pdf)
    rows = []
    for section,(part,first,last,filename,blob,_,selected) in ROLES.items():
        blocks = corpus_roles(by_role[section],section)
        need(printed[section] == blocks, f"{section}: selected or neighbouring body differs")
        need(digest(blocks[3].encode()) == SHARED, "wrong shared clause identity")
        rows.append({"section":section,"part_heading":part,"arrangement_page":7,
                     "section_opening_physical_page":first,"selected_physical_page":last,
                     "selected_subsection":5,"corpus_path":FOLDER+"/"+filename,
                     "corpus_blob":blob,"corpus_line":selected,
                     "selected_clause_sha256":SHARED,"selected_clause_codepoints":len(blocks[3]),
                     "adjacent_complete_blocks":["(4)","(4)(a)","(4)(b)","(6)"],
                     "following_part":"VIB" if section == "66G" else "VII"})
    need(printed["66G"] == printed["66J"], "expected identical selected and neighbouring text")
    return {"scope":"Dated section-role provenance only; no sanction calculation, legal effect or classification",
            "source_pdf_sha256":PDF,"source_edition":"2026-03-01",
            "printed_edition_limitation":"not an authentic text",
            "corpus_revision":PIN,"shared_clause_body":True,
            "distinct_section_roles":rows,"comparison":"Whitespace-only PDF normalization of complete (4)-(6) blocks"}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("pdf","s66g","s66j"):
        p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    try:
        result=replay(pinned(a.pdf,PDF,"BNM source"),
                      {"66G":pinned(a.s66g,ROLES["66G"][5],"66G"),
                       "66J":pinned(a.s66j,ROLES["66J"][5],"66J")})
    except (ValueError,OSError,KeyError,IndexError,TypeError,subprocess.SubprocessError) as exc:
        print(f"Act 613 duplicated-clause role replay refused: {exc}",file=sys.stderr)
        return 2
    print(json.dumps(result,indent=2,sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
