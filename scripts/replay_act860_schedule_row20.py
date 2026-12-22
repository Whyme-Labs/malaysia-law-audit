#!/usr/bin/env python3
"""Replay Act 860 Second Schedule row 20 and its six frozen lexical spans."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

PDF_SHA = "0fd4424224b4a8cbafb80faf3a4f8ef73989466d8a6d6aa92f4250de7d5fba49"
BLOB = "dac3f521912a52712a7965c2180f93c43b1b5594"
BODY_SHA = "2186713f1bbbe9d5912508ac82582b1859df5eb4f49780f81acedaaebec72e97"
SPANS_SHA = "1af83981c5168687cb9db14dc2d37109cdc800cdc7e783adc51f7ae5bea435fd"
CONTEXT_SHA = "ae22b9c89ff9023ed9d16cb5566738b1e5641ea39083cb27c60954a13c4d6a6a"
CORPUS = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
RESEARCH = "bf10017a6b98b84c2708bbd3215545d15e75d59b"
SOURCE = "acts/2024/860-malaysia-border-control-and-protection-agency/s-025.md"
BASELINE_BLOB = "ee30fc09ae449854de4f1d59189126e9b0a729c9"
LINE = 534
TOKENS = ("25A", "29", "45", "60", "61", "2010")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_pinned(path, expected, role):
    require(path.is_file(), f"{role}: regular file required")
    data = path.read_bytes()
    require(hashlib.sha256(data).hexdigest() == expected, f"{role}: SHA-256 mismatch")
    return data


def get_pages(pdf_bytes):
    out = subprocess.run(
        ["pdftotext", "-layout", "-f", "33", "-l", "35", "-", "-"],
        input=pdf_bytes, capture_output=True, check=True, timeout=15,
    ).stdout.decode("utf-8")
    pages = out.split("\f")
    require(len(pages) == 4 and not pages[-1].strip(), "expected three physical pages")
    return pages[:3]


def shape(p33, p34, p35):
    compact = lambda s: " ".join(s.split())
    markers = ["Second Schedule", "[Section 2]", "RELEVANT WRITTEN LAWS"]
    p33_lines = [line.strip() for line in p33.splitlines()]
    require(all(marker in p33_lines for marker in markers), "schedule opener not found")
    positions = [p33_lines.index(marker) for marker in markers]
    require(positions == sorted(positions) and len(set(positions)) == 3, "schedule scope mismatch")
    p34_lines, p35_lines = p34.splitlines(), p35.splitlines()
    headings = "No. Written Laws Description"
    require(any(compact(l) == headings for l in p34_lines), "row-page columns missing")
    starts = [i for i, line in enumerate(p34_lines) if re.match(r"\s*20\.\s", line)]
    next_starts = [i for i, line in enumerate(p35_lines) if re.match(r"\s*21\.\s", line)]
    next_headers = [i for i, line in enumerate(p35_lines) if compact(line) == headings]
    require(len(starts) == len(next_starts) == len(next_headers) == 1, "row/page boundary missing")
    require(next_headers[0] < next_starts[0], "next header must precede row 21")
    start = starts[0]
    row = [l for l in p34_lines[start:] if l.strip()]
    require(len(row) == 3, "row 20 must finish page 34 in three nonempty lines")
    col = row[0].find("Sections ")
    require(col > 0 and compact(row[0][:col]) == "20. Wildlife Conservation Act",
            "row 20 written-law column mismatch")
    # Poppler's fixed-layout text may nudge this continuation one space left.
    continuation = re.fullmatch(r"(\s+)(2010 \[Act 716\])(\s{2,})(.+)", row[1])
    require(continuation is not None and abs(continuation.start(4) - col) <= 1,
            "title-year and section continuation are not in separate columns")
    require(len(row[2]) - len(row[2].lstrip()) == col, "third line not in description column")
    description = compact(" ".join((row[0][col:], continuation[4], row[2])))
    prefix, suffix = "Sections ", " and paragraph 17(1)(c)"
    require(description.startswith(prefix) and description.endswith(suffix),
            "description boundaries mismatch")
    section_ids = re.split(r", |\s+and\s+", description[len(prefix):-len(suffix)])
    expected = "9 11 25a 29 45 60 61 62 65 68 69 70 71 83 86".split()
    require(section_ids == expected, "description section list mismatch")
    flatten = compact(" ".join((row[0][col:], continuation[2], continuation[4], row[2],
                                p35_lines[next_headers[0]])))
    return flatten, section_ids, continuation[2].split()[0]


def replay(pdf, body, spans, context):
    flat, printed, title_year = shape(*get_pages(pdf))
    raw_line = body.decode("utf-8-sig").splitlines()[LINE - 1]
    require(" ".join(raw_line.split()) == flat, "corpus line does not reproduce this row/header splice")
    require(hashlib.sha1(f"blob {len(body)}\0".encode() + body).hexdigest() == BLOB,
            "corpus Git blob mismatch")
    for sidecar, version in ((spans, "v0.29"), (context, "v0.30")):
        require(sidecar["version"] == version and sidecar["corpus_revision"] == CORPUS
                and sidecar["research_revision"] == RESEARCH, "frozen report identity mismatch")
    require(context["span_report_sha256"] == SPANS_SHA, "context-to-spans link mismatch")
    rows = [r for r in spans["occurrences"] if r["source"] == SOURCE and r["line"] == LINE]
    contexts = [r for r in context["results"] if r["source"] == SOURCE and r["line"] == LINE]
    require(tuple(r["target"] for r in rows) == TOKENS and len(contexts) == len(TOKENS),
            "frozen row token inventory mismatch")
    indexed = {r["occurrence_id"]: r for r in contexts}
    records = []
    for r in rows:
        seen = indexed[r["occurrence_id"]]
        start, end = r["token_span_codepoints"]
        byte_start, byte_end = r["token_span_utf8_bytes"]
        token = r["target"]
        require(r["source_blob"] == seen["source_blob"] == BLOB
                and r["source_sha256"] == BODY_SHA and r["baseline_report_blob"] == BASELINE_BLOB
                and r["kind"] == seen["kind"] == "missing_from_snapshot"
                and seen["target"] == token and seen["token_span_codepoints"] == [start, end]
                and seen["automatic"] == {"status": "deferred", "reason": "principal_chapter_unconfirmed"}
                and not r["ir_eligible"] and not seen["ir_eligible"], "frozen row provenance mismatch")
        require(raw_line[start:end].upper() == raw_line.encode()[byte_start:byte_end].decode().upper()
                == token, "pinned span does not match corpus")
        require((token.lower() in printed) != (token == title_year), "printed token role ambiguous")
        records.append({
            "occurrence_id": r["occurrence_id"], "token": token,
            "span_codepoints": [start, end], "span_utf8_bytes": [byte_start, byte_end],
            "printed_column_role": "written_law_title_year" if token == title_year else
                                   "description_section_designator",
        })
    return {
        "scope": "Source-layout evidence only; no target verification, disposition, or legal effect",
        "source_pdf_sha256": PDF_SHA, "corpus_revision": CORPUS,
        "corpus_path": SOURCE, "corpus_blob": BLOB, "corpus_line": LINE,
        "research_revision": RESEARCH, "schedule_item": 20, "named_act": 716,
        "physical_pages": {"schedule_opener": 33, "item": 34, "next_header": 35},
        "has_flattened_next_page_header": True, "tokens": records,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agc-pdf", type=Path, required=True)
    parser.add_argument("--corpus-s25", type=Path, required=True)
    parser.add_argument("--spans", type=Path, required=True)
    parser.add_argument("--context", type=Path, required=True)
    args = parser.parse_args()
    try:
        evidence = replay(
            read_pinned(args.agc_pdf, PDF_SHA, "official PDF"),
            read_pinned(args.corpus_s25, BODY_SHA, "corpus s25"),
            json.loads(read_pinned(args.spans, SPANS_SHA, "frozen spans")),
            json.loads(read_pinned(args.context, CONTEXT_SHA, "frozen context")),
        )
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        print(f"Act 860 replay refused: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
