#!/usr/bin/env python3
"""Replay the explicitly excepted number list in Act 638 s6(a)."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

PDF = "cdf5707318cb5aec8833ad0168b10c2cbaa02c013ac1c1a5b181e33a798f7d34"
PIN = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
RESEARCH = "bf10017a6b98b84c2708bbd3215545d15e75d59b"
SOURCE = "acts/2004/638-national-anti-drugs-agency/s-006.md"
BODY = "ee9c79e1f95851b623a0f6c15a2b47216f0386e71e68d555a5c8986315bf685d"
BLOB = "cf4df82cb0beee51eac0d479a677088dce46b2f6"
SPANS = "1af83981c5168687cb9db14dc2d37109cdc800cdc7e783adc51f7ae5bea435fd"
CONTEXT = "ae22b9c89ff9023ed9d16cb5566738b1e5641ea39083cb27c60954a13c4d6a6a"
TITLES = {"ms": "Akta Dadah Berbahaya 1952", "en": "Dangerous Drugs Act 1952"}
GRAMMAR = {
    "ms": (
        "peruntukan", "kecuali", "seksyen", "perenggan", "subseksyen", "dan",
        "seksyen", "seksyen",
    ),
    "en": (
        "the provisions of the", "except for", "sections", "paragraph", "subsection", "and",
        "section", "sections",
    ),
}
TARGET_SHAPE = [
    ("section", "4"), ("section", "5"), ("section", "7"), ("paragraph", "9(1)(a)"),
    ("section", "11"), ("subsection", "12(1)"), ("section", "16"), ("section", "17"),
]


def need(good, why):
    if not good:
        raise ValueError(why)


def pinned(path, digest, role):
    need(path.is_file(), f"{role}: regular file required")
    data = path.read_bytes()
    need(hashlib.sha256(data).hexdigest() == digest, f"{role}: SHA-256 mismatch")
    return data


def anchor(lines, pattern):
    hits = [i for i, line in enumerate(lines) if re.search(pattern, line.strip())]
    need(len(hits) == 1, f"missing or ambiguous source anchor: {pattern}")
    return hits[0]


def print_page(pdf):
    t = subprocess.run(
        ["pdftotext", "-layout", "-f", "8", "-l", "8", "-", "-"],
        input=pdf, capture_output=True, check=True, timeout=15,
    ).stdout.decode()
    pages = t.split("\f")
    need(len(pages) == 2 and not pages[-1].strip(), "p8 physical boundary missing")
    return [l.strip() for l in pages[0].splitlines() if l.strip()]


def selected_print(lines):
    header = anchor(lines, r"^8\s+Undang-Undang Malaysia\s+AKTA 638$")
    part = anchor(lines, r"^BAHAGIAN III$")
    heading = anchor(lines, r"^Fungsi Agensi$")
    root = anchor(lines, r"^6\. Fungsi Agensi ialah—$")
    a = anchor(lines[root + 1:], r"^\(a\)") + root + 1
    b = anchor(lines[root + 1:], r"^\(b\)") + root + 1
    c = anchor(lines[root + 1:], r"^\(c\)") + root + 1
    need(header < part < heading < root and a == root + 1 and a < b < c,
         "wrong printed parent or adjacent branch sequence")
    need(lines[b - 2].endswith("seksyen 16 dan") and lines[b - 1] == "17;"
         and "Pemulihan) 1983;" in lines[c - 1], "exception tail or adjacent branch boundary missing")
    return " ".join(lines[a:b])


def typed_exclusions(text, language):
    lead, except_word, section_list, paragraph, sub, conjunction, s11, tail = GRAMMAR[language]
    title = TITLES[language]
    pattern = (
        rf"^\(a\) .+ {lead} {re.escape(title)} {except_word} "
        rf"{section_list} (\d+), (\d+), (\d+), "
        rf"{paragraph} (\d+\(\d+\)\([a-z]\)), "
        rf"{s11} (\d+)\s*, {sub} (\d+\s*\(\d+\)) "
        rf"{conjunction} {tail} (\d+) {conjunction} (\d+);$"
    )
    match = re.fullmatch(pattern, " ".join(text.split()))
    need(match is not None, "explicit leading Act and bounded exception-list grammar required")
    roles = ("section", "section", "section", "paragraph", "section", "subsection", "section", "section")
    data = [(role, value.replace(" ", "")) for role, value in zip(roles, match.groups())]
    need(data == TARGET_SHAPE, "typed numbered exclusion list differs")
    return data


def frozen_records(spans, context, raw):
    for sidecar, version in ((spans, "v0.29"), (context, "v0.30")):
        need(sidecar["version"] == version and sidecar["corpus_revision"] == PIN
             and sidecar["research_revision"] == RESEARCH, "frozen reports differ in identity")
    need(context["span_report_sha256"] == SPANS, "frozen span/context linkage mismatch")
    rows = [r for r in spans["occurrences"] if r["source"] == SOURCE]
    old = [r for r in context["results"] if r["source"] == SOURCE]
    by_id = {r["occurrence_id"]: r for r in old}
    need(len(rows) == len(old) == len(by_id) == 2
         and {r["occurrence_id"] for r in rows} == set(by_id), "must conserve both frozen IDs")
    out = []
    for r in sorted(rows, key=lambda r: r["token_span_codepoints"]):
        seen = by_id[r["occurrence_id"]]
        token = r["target"]
        i, j = r["token_span_codepoints"]
        x, y = r["token_span_utf8_bytes"]
        need(r["source_blob"] == seen["source_blob"] == BLOB and r["source_sha256"] == BODY
             and seen["target"] == token and seen["line"] == r["line"] == 5
             and seen["token_span_codepoints"] == [i, j]
             and seen["kind"] == r["kind"] == "missing_from_snapshot"
             and seen["queue"] == "deferred" and seen["automatic"] == {
                 "status": "deferred", "reason": "principal_chapter_unconfirmed"}
             and not seen["ir_eligible"] and not r["ir_eligible"], "frozen input role or pin mismatch")
        need(raw[i:j] == raw.encode()[x:y].decode() == token, "frozen literal span mismatch")
        out.append({"occurrence_id": r["occurrence_id"], "literal": token,
                    "span_codepoints": [i, j], "span_utf8_bytes": [x, y],
                    "printed_reference_role": "explicitly_excepted_section_designator"})
    need([r["literal"] for r in out] == ["16", "17"], "both frozen tail designators required")
    return out


def replay(pdf, corpus, spans, context):
    need(hashlib.sha1(f"blob {len(corpus)}\0".encode() + corpus).hexdigest() == BLOB,
         "corpus s6 blob mismatch")
    lines = corpus.decode("utf-8-sig").splitlines()
    need(lines[2] == "6. The functions of the Agency shall be—"
         and lines[6].startswith("(b) ") and lines[8].startswith("(c) "),
         "English corpus root or adjacent branches missing")
    raw = lines[4]
    ms = typed_exclusions(selected_print(print_page(pdf)), "ms")
    en = typed_exclusions(raw, "en")
    need(ms == en, "Malay/English typed exclusion shapes differ")
    return {
        "scope": "Source text role and typed number comparison only; no target verification or legal effect",
        "source_pdf_sha256": PDF, "source_physical_page": 8, "source_language": "ms",
        "corpus_revision": PIN, "corpus_path": SOURCE, "corpus_blob": BLOB,
        "corpus_language": "en", "corpus_line": 5, "research_revision": RESEARCH,
        "printed_leading_titles": TITLES, "frozen_occurrences_checked": 2,
        "typed_numbered_exclusions": [{"kind": role, "designator": label} for role, label in ms],
        "tokens": frozen_records(spans, context, raw),
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--moha-pdf", type=Path, required=True)
    p.add_argument("--corpus-s6", type=Path, required=True)
    p.add_argument("--spans", type=Path, required=True)
    p.add_argument("--context", type=Path, required=True)
    args = p.parse_args()
    try:
        evidence = replay(
            pinned(args.moha_pdf, PDF, "MOHA-hosted Malay PDF"),
            pinned(args.corpus_s6, BODY, "corpus English s6"),
            json.loads(pinned(args.spans, SPANS, "frozen spans")),
            json.loads(pinned(args.context, CONTEXT, "frozen context")),
        )
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        print(f"Act 638 exception replay refused: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
