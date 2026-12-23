#!/usr/bin/env python3
"""Replay the named antecedent and three repeated reference roles in Act 28."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

PDF = "365e1539914ea558ecb129f4aa590e08588fed7ac519f5e68da92fd2d75b2105"
PIN = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
RESEARCH = "bf10017a6b98b84c2708bbd3215545d15e75d59b"
SOURCE = "acts/1971/28-kootu-funds-prohibition/s-009.md"
BODY = "a9b8fbdd172d9d55f7cd024a7aeedf7c34a1824baecc49f7507e08afa83ad346"
BLOB = "efdbf45b72587fd72c7c67a7c5482abcd1b3c80d"
SPANS = "1af83981c5168687cb9db14dc2d37109cdc800cdc7e783adc51f7ae5bea435fd"
CONTEXT = "ae22b9c89ff9023ed9d16cb5566738b1e5641ea39083cb27c60954a13c4d6a6a"
NAMED_SPAN = [171, 174]
FROZEN_TOKENS = (
    ("5d29bdf4b058f3485a3aec446613c53301891defcdf56147cbd0f84c7ed8d17d", 393, 396),
    ("363e70a61aae3d8ffcfd6eee3e3f4c0e44e6b6d6dbd5c54575443745fff1adc8", 574, 577),
    ("4254cacd8e4159432ffc476fd8d5852fe0b255414359f98f88f88de824e0af05", 643, 646),
)


def need(ok, why):
    if not ok:
        raise ValueError(why)


def pinned(path, digest, role):
    need(path.is_file(), f"{role}: regular file required")
    data = path.read_bytes()
    need(hashlib.sha256(data).hexdigest() == digest, f"{role}: SHA-256 mismatch")
    return data


def anchor(lines, pattern):
    hits = [i for i, line in enumerate(lines) if re.search(pattern, line)]
    need(len(hits) == 1, f"missing or ambiguous printed anchor: {pattern}")
    return hits[0]


def printed_branch(pdf):
    need(len(pdf) == 486527 and pdf.startswith(b"%PDF-"), "unexpected PDF identity or size")
    text = subprocess.run(
        ["pdftotext", "-layout", "-enc", "UTF-8", "-", "-"],
        input=pdf, capture_output=True, check=True, timeout=30,
    ).stdout.decode("utf-8")
    pages = text.split("\f")
    need(len(pages) == 19 and pages[-1] == "", "unexpected page count")
    cover = " ".join(pages[0].casefold().split())
    need("act 28 kootu funds (prohibition) act 1971 as at 1 june 2014" in cover
         and "the commissioner of law revision, malaysia" in cover, "reprint identity")
    p13, p14 = (
        [line.strip() for line in page.splitlines() if line.strip()]
        for page in pages[12:14]
    )
    header13 = anchor(p13, r"^Kootu Funds \(Prohibition\)\s+13$")
    heading = anchor(p13, r"^Winding up on application by Minister$")
    root = anchor(p13, r"^9\.\s*\(1\)\s+If such company")
    a = anchor(p13[root + 1:], r"^\(a\)\s+may cause") + root + 1
    b = anchor(p13[root + 1:], r"^\(b\)\s+shall present") + root + 1
    i = anchor(p13[root + 1:], r"^\(i\)\s+for the winding up") + root + 1
    ii = anchor(p13[root + 1:], r"^\(ii\)\s+in the case of a foreign company") + root + 1
    need(header13 < heading < root < a < b < i < ii
         and heading + 1 == root and b + 1 == i and i + 1 == ii,
         "wrong s9 opening or nested branch")
    need(p13[-1] == "concerned,", "wrong page-13 continuation end")
    header14 = anchor(p14, r"^14\s+Laws of Malaysia\s+Act 28$")
    next_subsection = anchor(p14, r"^\(2\)\s+For the purpose of any proceedings")
    need(header14 == 0 and next_subsection > header14 + 1
         and p14[header14 + 1].startswith("under section 205 of the Companies Act 1965,"),
         "wrong page-14 continuation or subsection boundary")
    need(not any("section 205" in line for line in p13[ii:]),
         "unexpected section 205 before physical wrap")
    return " ".join(" ".join(p13[ii:] + p14[header14 + 1:next_subsection]).split())


def corpus_branch(corpus):
    need(hashlib.sha1(f"blob {len(corpus)}\0".encode() + corpus).hexdigest() == BLOB,
         "corpus s9 blob mismatch")
    lines = corpus.decode("utf-8").splitlines()
    need(lines[2].startswith("9. (1) If such company")
         and lines[4].startswith("(a) may cause")
         and lines[6].startswith("(b) shall present")
         and lines[8].startswith("(i) for the winding up")
         and lines[10].startswith("(ii) in the case of a foreign company")
         and lines[12].startswith("(2) For the purpose of any proceedings"),
         "corpus parent or adjacent branch missing")
    return lines[10]


def role_spans(branch):
    all_tokens = [[m.start(), m.end()] for m in re.finditer(r"\b205\b", branch)]
    named = [list(m.span(1)) for m in re.finditer(
        r"\bsection (205) of the Companies Act 1965\b", branch)]
    repeated = [list(m.span(1)) for m in re.finditer(
        r"\bsaid section (205)\b", branch)]
    expected = [[i, j] for _, i, j in FROZEN_TOKENS]
    need(named == [NAMED_SPAN] and repeated == expected
         and all_tokens == [NAMED_SPAN] + expected,
         "named control or repeated 205 role roster differs")


def frozen_records(spans, context, raw):
    for sidecar, version in ((spans, "v0.29"), (context, "v0.30")):
        need(sidecar["version"] == version and sidecar["corpus_revision"] == PIN
             and sidecar["research_revision"] == RESEARCH, "frozen reports differ in identity")
    need(context["span_report_sha256"] == SPANS, "frozen span/context linkage mismatch")
    rows = [row for row in spans["occurrences"] if row["source"] == SOURCE]
    old = [row for row in context["results"] if row["source"] == SOURCE]
    by_id = {row["occurrence_id"]: row for row in old}
    expected = {oid for oid, _, _ in FROZEN_TOKENS}
    need(len(rows) == len(old) == len(by_id) == 3
         and {row["occurrence_id"] for row in rows} == set(by_id) == expected,
         "expected exactly three frozen occurrence IDs; named control is not a candidate")
    output = []
    for r, (oid, i, j) in zip(sorted(rows, key=lambda x: x["token_span_codepoints"]), FROZEN_TOKENS):
        seen = by_id[oid]
        offsets = [i, j]
        need(r["occurrence_id"] == oid
             and r["source_blob"] == seen["source_blob"] == BLOB
             and r["source_sha256"] == BODY
             and r["target"] == seen["target"] == "205"
             and r["line"] == seen["line"] == 11
             and r["token_span_codepoints"] == r["token_span_utf8_bytes"]
                 == seen["token_span_codepoints"] == offsets
             and r["reference_span_codepoints"] == [i - 8, j]
             and r["kind"] == seen["kind"] == "missing_from_snapshot"
             and r["scope"] == "unqualified"
             and seen["queue"] == "deferred"
             and seen["automatic"] == {
                 "status": "deferred", "reason": "principal_chapter_unconfirmed"
             }
             and seen["legal_status"] == "independent_review_pending"
             and seen["ir_eligible"] is False and r["ir_eligible"] is False,
             "unexpected frozen occurrence, span or historical review state")
        need(raw[i:j] == raw.encode()[i:j].decode() == "205"
             and raw[i - 13:j] == "said section 205", "frozen literal or prefix mismatch")
        output.append({"occurrence_id": oid, "literal": "205",
                       "span_codepoints": offsets, "span_utf8_bytes": offsets,
                       "physical_page": 14,
                       "printed_reference_role": "repeated_said_section_designator"})
    return output


def replay(pdf, corpus, spans, context):
    printed = printed_branch(pdf)
    raw = corpus_branch(corpus)
    need(printed == raw, "whole printed branch differs from pinned corpus after layout normalization")
    role_spans(printed)
    return {
        "scope": "Dated printed reference roles only; no target presence, legal effect or review disposition",
        "source_pdf_sha256": PDF, "source_edition": "2014-06-01",
        "source_physical_pages": [13, 14], "source_provision": "9(1)(b)(ii)",
        "corpus_revision": PIN, "corpus_path": SOURCE, "corpus_blob": BLOB,
        "corpus_line": 11, "research_revision": RESEARCH,
        "named_control": {"literal": "205", "span_codepoints": NAMED_SPAN,
                          "physical_page": 14, "printed_title": "Companies Act 1965",
                          "in_frozen_occurrence_inventory": False},
        "frozen_occurrences_checked": 3,
        "tokens": frozen_records(spans, context, raw),
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--agc-pdf", type=Path, required=True)
    p.add_argument("--corpus-s9", type=Path, required=True)
    p.add_argument("--spans", type=Path, required=True)
    p.add_argument("--context", type=Path, required=True)
    args = p.parse_args()
    try:
        evidence = replay(
            pinned(args.agc_pdf, PDF, "AGC Act 28 reprint"),
            pinned(args.corpus_s9, BODY, "corpus English s9"),
            json.loads(pinned(args.spans, SPANS, "frozen spans")),
            json.loads(pinned(args.context, CONTEXT, "frozen context")),
        )
    except (ValueError, OSError, subprocess.SubprocessError, KeyError, TypeError) as exc:
        print(f"Act 28 reference role replay refused: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
