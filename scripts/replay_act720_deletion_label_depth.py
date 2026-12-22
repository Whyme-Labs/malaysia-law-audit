#!/usr/bin/env python3
"""Check three printed deletion-marker address depths in one Act 720 edition."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

PDF = "41722f3539486ac1b780f779a3353219ef721e402509d0c178c8a0675629a4c2"
CORPUS = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
PINS = {
    73: ("76d8df041d63d711804e95ee429f2a1af677ca7a2f95a1db8e73565502028dfb",
         "ebd706dd29ce13e441c7a54e0f60362903569f5e"),
    140: ("4d89e22982f69803d15b9c50650dfb203ebe56d6183e0e02df3716fe4091a759",
          "c9df21019a89ce21a22f66dd6fd8d1f65f3a55c4"),
    141: ("f8de17a0e7ee368ebf3518f0b8b30617dd967fd2739fb73a807d99baba49c651",
          "68123460d50cfe245b2293556b0d24e803b4bea6"),
    142: ("48f4d96bbb5ccacbd1ccb7e46dc88f73ef44568ff1ed66729937cfa192dbdf9d",
          "a6c10969b3a4307382ab20d9c8ded08dac86d4ee"),
}
ROOT = re.compile(r"(?P<label>\d+[A-Z]?)\.\s+(?P<body>.+)")
NUMBER = re.compile(r"\((?P<label>\d+[A-Z]?)\)\s+(?P<body>.+)")
LETTER = re.compile(r"\((?P<label>[a-z])\)\s+(?P<body>.+)")
DELETION = re.compile(r"\(Deleted by Act (?P<amendment>A\d+)\)[.;]")


def need(good, reason):
    if not good:
        raise ValueError(reason)


def read_pin(path, digest, role, blob=None):
    need(path.is_file(), f"{role}: regular file required")
    raw = path.read_bytes()
    need(hashlib.sha256(raw).hexdigest() == digest, f"{role}: SHA-256 mismatch")
    if blob:
        need(hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest() == blob,
             f"{role}: Git blob mismatch")
    return raw


def text_page(pdf, n):
    data = subprocess.run(
        ["pdftotext", "-layout", "-f", str(n), "-l", str(n), "-", "-"],
        input=pdf, capture_output=True, check=True, timeout=15,
    ).stdout.decode()
    leaves = data.split("\f")
    need(len(leaves) == 2 and not leaves[-1].strip(), f"physical page {n}: page boundary")
    return [line for line in leaves[0].splitlines() if line.strip()]


def locate(lines, pattern):
    positions = [i for i, line in enumerate(lines) if re.search(pattern, line.strip())]
    need(len(positions) == 1, f"missing or ambiguous source anchor: {pattern}")
    return positions[0]


def norm(lines):
    return " ".join(" ".join(lines).split())


def amending_label(body):
    rec = DELETION.fullmatch(body)
    return rec["amendment"] if rec else None


def typed_children(lines, section):
    """Record distinct numeric and alphabetic branches; reject mixed parent depth."""
    root = ROOT.fullmatch(lines[0].strip())
    need(root is not None and root["label"] == section, "selected section root mismatch")
    first = NUMBER.fullmatch(root["body"])
    need(first is not None, "numeric subsection at section opener required")
    out = [("subsection", (first["label"],), amending_label(first["body"]))]
    parent = first["label"]
    indent = {"subsection": set(), "paragraph": set()}
    for raw in lines[1:]:
        text = raw.strip()
        need(ROOT.fullmatch(text) is None, "separate section root inside bounded branch")
        n, l = NUMBER.fullmatch(text), LETTER.fullmatch(text)
        if n:
            indent["subsection"].add(len(raw) - len(raw.lstrip()))
            parent = n["label"]
            out.append(("subsection", (parent,), amending_label(n["body"])))
        elif l:
            indent["paragraph"].add(len(raw) - len(raw.lstrip()))
            out.append(("paragraph", (parent, l["label"]), amending_label(l["body"])))
    need(all(len(depth) == 1 for depth in indent.values())
         and next(iter(indent["paragraph"])) > next(iter(indent["subsection"])),
         "paragraph and subsection ink are not at distinct depths")
    need(len(out) == len({(kind, address) for kind, address, _ in out}),
         "duplicate printed typed address")
    return out


def split_selected(p91, p92, p151, p152):
    root = locate(p91, r"^73\. \(1\)")
    need(len(p91) - root == 2, "s73(1) did not end its first page with a two-line introduction")
    need(re.fullmatch(r"92\s+Laws of Malaysia\s+ACT 720", p92[0].strip()),
         "p92 continuation header mismatch")
    following = locate(p92, r"^Annual levy in respect of insurer members under business transfer$")
    following_root = locate(p92, r"^73A\. \(1\)")
    need(0 < following < following_root, "s73A boundary mismatch")
    block = p91[root:] + p92[1:following]
    prior = locate(p151, r"^139\. ")
    first = locate(p151, r"^140\. ")
    need(prior < first and len(p151) - first == 3, "section-stub block is not bounded")
    suffix = locate(p152, r"^142A\. \(1\)")
    need(suffix > 0 and p152[0].strip().startswith("152 "),
         "separate 142A root or following page boundary missing")
    roots = [ROOT.fullmatch(line.strip()) for line in p151[first:]]
    need(all(roots) and [m["label"] for m in roots] == ["140", "141", "142"]
         and all(amending_label(m["body"]) == "A1505" for m in roots), "section-stub sequence mismatch")
    return block, dict(zip([140, 141, 142], [m[0] for m in roots]))


def subsections(children, retain_deletion=True):
    return [address[0] for role, address, amending in children
            if role == "subsection" and (retain_deletion or not amending)]


def replay(pdf, folder):
    block, stubs = split_selected(*(text_page(pdf, p) for p in (91, 92, 151, 152)))
    printed = {73: norm(block), **stubs}
    for n, (digest, blob) in PINS.items():
        body = read_pin(folder / f"s-{n:03d}.md", digest, f"corpus s{n}", blob).decode("utf-8-sig")
        first, *lines = body.splitlines()
        need(first.startswith(f"# Section {n}. ") and norm(lines) == printed[n],
             f"complete printed text differs from corpus s{n}")
    children = typed_children(block, "73")
    expected = [
        ("subsection", ("1",), None),
        ("paragraph", ("1", "a"), None),
        ("paragraph", ("1", "b"), None),
        ("paragraph", ("1", "c"), "A1647"),
        ("paragraph", ("1", "d"), "A1647"),
        ("paragraph", ("1", "e"), "A1647"),
        ("paragraph", ("1", "f"), None),
        ("subsection", ("2",), "A1647"),
        ("subsection", ("3",), None),
    ]
    need(children == expected, "address nesting, order or deletion labels differ")
    return {
        "scope": "Physical address and literal deletion-marker provenance only",
        "source_pdf_sha256": PDF, "corpus_revision": CORPUS,
        "corpus_blobs": {str(n): blob for n, (_, blob) in PINS.items()},
        "s73_physical_pages": [91, 92],
        "s73_deletion_markers": [
            {"address_depth": role, "address_path": ["73", *address], "printed_amendment": a}
            for role, address, a in children if a
        ],
        "s73_numbered_labels_including_deletions": subsections(children),
        "s73_hypothetical_labels_if_deletion_lines_are_discarded": subsections(children, False),
        "whole_section_stubs": [
            {"address_depth": "section", "address_path": [str(n)], "physical_page": 151,
             "printed_amendment": "A1505"} for n in stubs
        ],
        "whole_section_stub_boundaries": {"predecessor": "139", "successor": "142A", "successor_page": 152},
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pidm-pdf", type=Path, required=True)
    p.add_argument("--corpus-slices", type=Path, required=True)
    args = p.parse_args()
    try:
        receipt = replay(read_pin(args.pidm_pdf, PDF, "PIDM-hosted PDF"), args.corpus_slices)
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        print(f"Act 720 label-depth replay refused: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(receipt, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
