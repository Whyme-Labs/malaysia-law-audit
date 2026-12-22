#!/usr/bin/env python3
"""Check the two frozen start tokens in the printed Act 851 s3(11) ranges."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

PDF = "46521e728fd9b8ef3954cb5a04815939f749d9494ed5e5c60409a0131640b414"
CORPUS = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
RESEARCH = "bf10017a6b98b84c2708bbd3215545d15e75d59b"
SOURCE = "acts/2023/851-finance-no-2/s-003.md"
BLOB = "bd6ea4f56cf53fed45a69d9f347f13982ba50e11"
BODY = "ebe3db44b607a4c6b4ce10fd925d1b821a9297db9633de1df8db8eceefb5bb6a"
SPANS = "1af83981c5168687cb9db14dc2d37109cdc800cdc7e783adc51f7ae5bea435fd"
CONTEXT = "ae22b9c89ff9023ed9d16cb5566738b1e5641ea39083cb27c60954a13c4d6a6a"
BRANCHES = (("a", 27), ("b", 29))
ROOTS = {157: 37, 197: 131, 198: 132, 239: 164}


def need(order, message):
    if not order:
        raise ValueError(message)


def pinned(path, checksum, role):
    need(path.is_file(), f"{role}: regular file required")
    data = path.read_bytes()
    need(hashlib.sha256(data).hexdigest() == checksum, f"{role}: SHA-256 mismatch")
    return data


def leaf(pdf, number):
    text = subprocess.run(
        ["pdftotext", "-layout", "-f", str(number), "-l", str(number), "-", "-"],
        input=pdf, capture_output=True, check=True, timeout=15,
    ).stdout.decode()
    chunks = text.split("\f")
    need(len(chunks) == 2 and not chunks[-1].strip(), f"physical page {number}: boundary missing")
    return [line.strip() for line in chunks[0].splitlines() if line.strip()]


def locate(lines, pattern):
    matches = [i for i, line in enumerate(lines) if re.search(pattern, line)]
    need(len(matches) == 1, f"anchor missing or ambiguous: {pattern}")
    return matches[0]


def norm(text):
    return " ".join(text.split())


def split_ranges(p11):
    previous = locate(p11, r"^\(10\) Section 29\b")
    start = locate(p11, r"^\(11\) Section 30 in relation to—$")
    heading = locate(p11, r"^Amendment of section 2$")
    next_root = locate(p11, r"^4\. The Income Tax Act 1967\b")
    need(previous < start < heading < next_root, "s3(11) section anchors out of order")
    selection = p11[start + 1:heading]
    a = locate(selection, r"^\(a\)")
    b = locate(selection, r"^\(b\)")
    need(a == 0 and a < b, "s3(11) branches not in expected order")
    text = {"a": norm(" ".join(selection[a:b])), "b": norm(" ".join(selection[b:]))}
    return p11[start], text


def endpoints(text, label):
    match = re.match(rf"^\({label}\) sections (\d+) to (\d+) in new Part XI of the Income Tax Act 1967\b", text)
    need(match is not None, "not the literal range attached to the new Part XI title")
    endpoints = tuple(map(int, match.groups()))
    need(endpoints[0] < endpoints[1], "range not ordered")
    return endpoints


def insertion_context(pages):
    p37, p164 = pages[37], pages[164]
    command = locate(p37, r"^30\. The principal Act is amended by inserting after Part X the$")
    continuation = locate(p37, r"^following part:$")
    part = locate(p37, r"^“Part XI$")
    labels = {n: locate(pages[p], rf"^{n}\. ") for n, p in ROOTS.items()}
    marker = locate(p164, r"were a reference to “the tax payable”\.”\.$")
    end_heading = locate(p164, r"^Amendment of Schedule 1$")
    next_root = locate(p164, r"^31\. Schedule 1 to the principal Act")
    need(command + 1 == continuation < part < labels[157]
         and labels[239] < marker < end_heading < next_root,
         "printed insertion and neighboring Act 851 anchors out of order")


def join_frozen(spans, context):
    for version, data in (("v0.29", spans), ("v0.30", context)):
        need(data["version"] == version and data["corpus_revision"] == CORPUS
             and data["research_revision"] == RESEARCH, "frozen report identity mismatch")
    need(context["span_report_sha256"] == SPANS, "frozen span/context linkage mismatch")
    rows = [r for r in spans["occurrences"] if r["source"] == SOURCE]
    vals = [r for r in context["results"] if r["source"] == SOURCE]
    by_id = {r["occurrence_id"]: r for r in vals}
    need(len(rows) == len({r["occurrence_id"] for r in rows}) == len(vals) == len(by_id) == 2
         and {r["occurrence_id"] for r in rows} == set(by_id), "must conserve the two frozen IDs")
    return sorted(rows, key=lambda r: r["line"]), by_id


def replay(pdf, body, spans, context):
    need(hashlib.sha1(f"blob {len(body)}\0".encode() + body).hexdigest() == BLOB,
         "pinned corpus blob mismatch")
    intro, text = split_ranges(leaf(pdf, 11))
    lines = body.decode("utf-8-sig").splitlines()
    need(norm(lines[24]) == intro, "s3(11) corpus root mismatch")
    insertion_context({p: leaf(pdf, p) for p in sorted(set(ROOTS.values()))})
    rows, by_id = join_frozen(spans, context)
    selected = []
    for (branch, line), row in zip(BRANCHES, rows):
        raw = lines[line - 1]
        need(norm(raw) == text[branch], "complete printed branch differs from the corpus line")
        first, last = endpoints(text[branch], branch)
        need(first in ROOTS and last in ROOTS, "range endpoints not in the pinned insertion witness")
        seen = by_id[row["occurrence_id"]]
        token = str(first)
        lo, hi = row["token_span_codepoints"]
        b_lo, b_hi = row["token_span_utf8_bytes"]
        need(row["line"] == seen["line"] == line and row["target"] == seen["target"] == token
             and row["source_blob"] == seen["source_blob"] == BLOB and row["source_sha256"] == BODY
             and seen["token_span_codepoints"] == [lo, hi]
             and row["kind"] == seen["kind"] == "missing_from_snapshot"
             and seen["automatic"] == {"status": "deferred", "reason": "principal_chapter_unconfirmed"}
             and not row["ir_eligible"] and not seen["ir_eligible"], "frozen start-token provenance mismatch")
        need(raw[lo:hi] == raw.encode()[b_lo:b_hi].decode() == token, "frozen start-token span mismatch")
        selected.append({
            "branch": branch, "corpus_line": line, "frozen_occurrence_id": row["occurrence_id"],
            "frozen_start_token": token, "span_codepoints": [lo, hi], "span_utf8_bytes": [b_lo, b_hi],
            "printed_range_endpoints": [first, last],
            "printed_endpoint_root_pages_in_insertion": [ROOTS[first], ROOTS[last]],
        })
    need([r["printed_range_endpoints"] for r in selected] == [[157, 197], [198, 239]],
         "printed branch endpoints changed")
    return {
        "scope": "Source roles and literal endpoints only; no expansion, disposition, or legal effect",
        "source_pdf_sha256": PDF, "source_section": "3(11)", "source_physical_page": 11,
        "named_part": "Income Tax Act 1967, new Part XI",
        "amending_section": 30, "insertion_start_physical_page": 37,
        "next_amending_section": 31, "insertion_end_physical_page": 164,
        "corpus_revision": CORPUS, "corpus_path": SOURCE, "corpus_blob": BLOB,
        "research_revision": RESEARCH, "frozen_occurrences_checked": len(selected), "branches": selected,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--customs-pdf", type=Path, required=True)
    parser.add_argument("--corpus-s3", type=Path, required=True)
    parser.add_argument("--spans", type=Path, required=True)
    parser.add_argument("--context", type=Path, required=True)
    args = parser.parse_args()
    try:
        receipt = replay(
            pinned(args.customs_pdf, PDF, "Customs PDF"), pinned(args.corpus_s3, BODY, "corpus s3"),
            json.loads(pinned(args.spans, SPANS, "frozen spans")),
            json.loads(pinned(args.context, CONTEXT, "frozen context")),
        )
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        print(f"Act 851 range replay refused: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(receipt, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
