#!/usr/bin/env python3
"""Replay Act 860 Second Schedule row 20 or the full frozen Act 860 cluster."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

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



# Calibrated column separators and complete printed item ranges in this exact
# PDF. The odd/even pages have different horizontal offsets.
SCHEDULE_PAGES = (
    (34, 97, 235, 5, 20),
    (35, 126, 264, 21, 36),
)
SECTION_LIST = re.compile(
    r"\bsections?\s+(\d+[a-z]?(?:(?:,\s*(?:and\s+)?|\s+and\s+)\d+[a-z]?)*)\b",
    re.IGNORECASE,
)
ACT_NUMBER = re.compile(r"\[Act\s+(\d+)\]")
ITEM = re.compile(r"^(\d+)\.\s")


def coordinate(word, key):
    return float(word.attrib[key])


def join_words(words):
    """Join true glyph fragments, not whitespace-separated table entries."""
    pieces = []
    previous = None
    for word in sorted(words, key=lambda w: coordinate(w, "xMin")):
        x = coordinate(word, "xMin")
        if previous is not None and x - previous > 0.6:
            pieces.append(" ")
        pieces.append(word.text)
        previous = coordinate(word, "xMax")
    return "".join(pieces)


def page_items(page_xml, physical, left, right, first, last):
    lines = page_xml.findall(".//{*}line")
    headers = [
        coordinate(line, "yMin") for line in lines
        if join_words(line.findall("{*}word")) == "No."
    ]
    require(len(headers) == 1, f"page {physical}: table start is ambiguous")
    header = [[], [], []]
    row_starts = []
    cells = []
    for line in lines:
        y = coordinate(line, "yMin")
        if y < headers[0] - 0.5:
            continue
        line_columns = [[], [], []]
        for word in line.findall("{*}word"):
            x = coordinate(word, "xMin")
            end = coordinate(word, "xMax")
            require(x < end and not any(x < boundary < end for boundary in (left, right)),
                    f"page {physical}: word crosses column boundary")
            col = 0 if end <= left else 1 if end <= right else 2
            line_columns[col].append(word)
        for col, words in enumerate(line_columns):
            if not words:
                continue
            text = join_words(words)
            if abs(y - headers[0]) <= 0.5:
                header[col].append(text)
            elif col == 0:
                require(re.fullmatch(r"\d+\.", text), f"page {physical}: row number expected")
                row_starts.append((y, int(text[:-1])))
            else:
                cells.append((y, col, text))
    require(header == [["No."], ["Written Laws"], ["Description"]],
            f"page {physical}: headings not in expected columns")
    row_starts.sort()
    require([n for _, n in row_starts] == list(range(first, last + 1)),
            f"page {physical}: complete printed item sequence required")
    require(len({y for y, _ in row_starts}) == len(row_starts),
            f"page {physical}: duplicate item baseline")

    out = {}
    for i, (begin, item) in enumerate(row_starts):
        end = row_starts[i + 1][0] if i + 1 < len(row_starts) else float("inf")
        columns = []
        for col in (1, 2):
            part = [(y, text) for y, c, text in cells if c == col and begin - 0.5 <= y < end - 0.5]
            require(part and len({y for y, _ in part}) == len(part),
                    f"page {physical}, item {item}: missing or ambiguous cell lines")
            columns.append([text for _, text in sorted(part)])
        title, desc = (" ".join(cell) for cell in columns)
        acts = ACT_NUMBER.findall(title)
        require(len(acts) == 1 and not ACT_NUMBER.search(desc),
                f"page {physical}, item {item}: ambiguous printed Act identity")
        year = re.search(r"\b(\d{4})\s+\[Act\s+\d+\]", title)
        section_ids = [
            number.upper() for group in SECTION_LIST.findall(desc)
            for number in re.findall(r"\d+[a-z]?", group, re.IGNORECASE)
        ]
        out[item] = {
            "physical_page": physical,
            "named_act": int(acts[0]),
            "written_law_line_count": len(columns[0]),
            "description_line_count": len(columns[1]),
            "description_section_ids": section_ids,
            "title_year": year[1] if year else None,
        }
    return out


def extract_schedule(pdf):
    p33, _, _ = get_pages(pdf)
    opener = [line.strip() for line in p33.splitlines()]
    required = ("Second Schedule", "[Section 2]", "RELEVANT WRITTEN LAWS")
    require(all(opener.count(s) == 1 for s in required)
            and [opener.index(s) for s in required] == sorted(opener.index(s) for s in required),
            "p33: schedule opener anchors missing")
    xml = subprocess.run(
        ["pdftotext", "-bbox-layout", "-f", "34", "-l", "35", "-", "-"],
        input=pdf, capture_output=True, check=True, timeout=15,
    ).stdout
    try:
        pages = ET.fromstring(xml).findall(".//{*}page")
    except ET.ParseError as exc:
        raise ValueError("invalid Poppler geometry output") from exc
    require(len(pages) == len(SCHEDULE_PAGES), "two geometry pages required")
    out = {}
    for page, spec in zip(pages, SCHEDULE_PAGES):
        out.update(page_items(page, *spec))
    return out


def corpus_schedule(body):
    require(hashlib.sha1(f"blob {len(body)}\0".encode() + body).hexdigest() == BLOB,
            "corpus Git blob mismatch")
    lines = body.decode("utf-8-sig").splitlines()
    begin = [i for i, l in enumerate(lines) if l.strip() == "Second Schedule"]
    require(len(begin) == 1, "corpus Second Schedule not unique")
    require([l.strip() for l in lines[begin[0] + 1:begin[0] + 7:2]] ==
            ["", "", ""], "corpus schedule opener delimiters mismatch")
    require([l.strip() for l in lines[begin[0] + 2:begin[0] + 7:2]] ==
            ["[Section 2]", "RELEVANT WRITTEN LAWS", "No. Written Laws Description"],
            "corpus schedule opener markers mismatch")
    starts = [(i, int(match[1])) for i in range(begin[0] + 7, len(lines))
              if (match := ITEM.match(lines[i]))]
    require([number for _, number in starts] == list(range(1, 37)),
            "corpus schedule does not have the full printed item sequence")
    row_for_line = {}
    acts = {}
    for i, (start, number) in enumerate(starts):
        end = starts[i + 1][0] if i + 1 < len(starts) else len(lines)
        names = ACT_NUMBER.findall(" ".join(lines[start:end]))
        require(len(names) == 1, f"corpus schedule item {number}: Act identity ambiguous")
        acts[number] = int(names[0])
        row_for_line.update((index + 1, (number, index == start)) for index in range(start, end))
    return lines, row_for_line, acts


def cluster_tokens(spans, context):
    for data, version in ((spans, "v0.29"), (context, "v0.30")):
        require(data["version"] == version and data["corpus_revision"] == CORPUS
                and data["research_revision"] == RESEARCH, "frozen report identity mismatch")
    require(context["span_report_sha256"] == SPANS_SHA, "context-to-spans link mismatch")
    rows = [r for r in spans["occurrences"] if r["source"] == SOURCE]
    vals = [r for r in context["results"] if r["source"] == SOURCE]
    ids = [r["occurrence_id"] for r in rows]
    by_id = {r["occurrence_id"]: r for r in vals}
    require(len(ids) == len(set(ids)) == len(vals) == len(by_id) == 43
            and set(ids) == set(by_id), "Act 860 cluster must conserve 43 unique frozen IDs")
    return sorted(rows, key=lambda r: (r["line"], r["token_span_codepoints"])), by_id


def role_for(token, printed):
    count = printed["description_section_ids"].count(token)
    in_title = token == printed["title_year"]
    require(count + int(in_title) == 1, "printed section / title-year role is not unique")
    return "written_law_title_year" if in_title else "description_section_designator"


def layout_for(printed):
    left = printed["written_law_line_count"] > 1
    right = printed["description_line_count"] > 1
    return {
        (False, False): "neither_cell_wraps",
        (True, False): "written_law_cell_wraps",
        (False, True): "description_cell_wraps",
        (True, True): "both_cells_wrap",
    }[left, right]


def replay_cluster(pdf, body, spans, context):
    printed = extract_schedule(pdf)
    lines, layout, acts = corpus_schedule(body)
    require(all(acts[n] == row["named_act"] for n, row in printed.items()),
            "PDF and corpus item-level Act identities differ")
    rows, by_id = cluster_tokens(spans, context)
    entries = {}
    role_totals = Counter()
    layout_totals = Counter()
    frozen_token_keys = set()
    for r in rows:
        seen = by_id[r["occurrence_id"]]
        line, token = r["line"], r["target"]
        require(r["source_blob"] == seen["source_blob"] == BLOB
                and r["source_sha256"] == BODY_SHA and r["baseline_report_blob"] == BASELINE_BLOB
                and r["kind"] == seen["kind"] == "missing_from_snapshot"
                and seen["line"] == line and seen["target"] == token
                and seen["token_span_codepoints"] == r["token_span_codepoints"]
                and seen["automatic"] == {"status": "deferred", "reason": "principal_chapter_unconfirmed"}
                and not r["ir_eligible"] and not seen["ir_eligible"], "frozen row provenance mismatch")
        require(line in layout, "frozen line is not in the corpus schedule")
        item, first_line = layout[line]
        require(item in printed, "frozen line belongs to a row outside the two selected pages")
        raw = lines[line - 1]
        start, end = r["token_span_codepoints"]
        byte_start, byte_end = r["token_span_utf8_bytes"]
        require(raw[start:end].upper() == raw.encode()[byte_start:byte_end].decode().upper()
                == token, "pinned token span does not match corpus")
        token_key = (item, token)
        require(token_key not in frozen_token_keys, "same token requires further item-specific proof")
        frozen_token_keys.add(token_key)
        role = role_for(token, printed[item])
        pattern = layout_for(printed[item])
        role_totals[role] += 1
        layout_totals[pattern] += 1
        entry = entries.setdefault(item, {
            "schedule_item": item, "named_act": printed[item]["named_act"],
            "physical_page": printed[item]["physical_page"],
            "printed_layout": pattern, "tokens": [],
        })
        entry["tokens"].append({
            "occurrence_id": r["occurrence_id"], "token": token, "corpus_line": line,
            "corpus_row_position": "first_line" if first_line else "continuation",
            "span_codepoints": [start, end], "span_utf8_bytes": [byte_start, byte_end],
            "printed_column_role": role,
        })
    require(len(entries) == 14 and dict(role_totals) == {
        "description_section_designator": 42, "written_law_title_year": 1,
    }, "cluster layout/role totals changed")
    return {
        "scope": "Source-layout evidence only; no target verification, disposition, or legal effect",
        "source_pdf_sha256": PDF_SHA, "corpus_revision": CORPUS, "corpus_blob": BLOB,
        "corpus_path": SOURCE, "research_revision": RESEARCH,
        "frozen_occurrences_checked": len(rows), "printed_item_count": len(entries),
        "physical_pages": {"schedule_opener": 33, "item_pages": [34, 35]},
        "printed_column_totals": dict(role_totals),
        "printed_layout_occurrence_totals": dict(layout_totals),
        "items": list(entries.values()),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agc-pdf", type=Path, required=True)
    parser.add_argument("--corpus-s25", type=Path, required=True)
    parser.add_argument("--spans", type=Path, required=True)
    parser.add_argument("--context", type=Path, required=True)
    parser.add_argument("--all-frozen-occurrences", action="store_true",
                        help="account for the 43 frozen Act 860 occurrences across 14 items")
    args = parser.parse_args()
    try:
        check = replay_cluster if args.all_frozen_occurrences else replay
        evidence = check(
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
