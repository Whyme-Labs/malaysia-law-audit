#!/usr/bin/env python3
"""Replay four frozen Act 274 tokens through two separate chapter aliases."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

PDF = "770f3d09d07a5da00f3b454af82ce798d318eabc57bef6c6430446f2f6d9a994"
CORPUS = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
RESEARCH = "bf10017a6b98b84c2708bbd3215545d15e75d59b"
ROOT = "acts/1982/274-finance-no-2"
SPANS = "1af83981c5168687cb9db14dc2d37109cdc800cdc7e783adc51f7ae5bea435fd"
CONTEXT = "ae22b9c89ff9023ed9d16cb5566738b1e5641ea39083cb27c60954a13c4d6a6a"
PINS = {
    2: ("1092ec64e7db16158943274aed1860bce958b2523a83dd8195c1660f047a9b61",
        "9bcd7861cabc4e57f511431c77984162cf91edb8"),
    27: ("f7cee10ee7f1183c94889ee81c2b7ac4f2c60c772075ff5d90de1fb4d3f9ce60",
         "2b93b2a762a646b0c9cb7d5e2e7936e0b0562380"),
    30: ("e8d56bf8558c5849392ffe544c521f67c73afac225c0865c3c9eabdb7cec9183",
         "65a935a79fc58f27b6fd7674dbf8c20e9c2fb24c"),
    34: ("ba23f095ec8d68e2fdcc1af3569b45a46c6e3f4bde803f9a74ce80b0119f3938",
         "a04a0bea078aa670bd75eb48f91a99652f237e66"),
    35: ("9bff7b64db27f986ffded5543e03076759e1b94b90424342101d4c8d2d122ee5",
         "35f7557add4eb64a373be6d3cdf573424fb4f463"),
}
# Chapter, ordinance, opening page, declaration section/page, schedule section/page,
# next chapter/page, and (frozen corpus line, reference page, literal) for its two tokens.
CASES = (
    ("V", "Sabah", 21, 27, 21, 30, 22, "VI", 28, ((61, 24, "5A"), (85, 24, "20A"))),
    ("VI", "Sarawak", 28, 34, 29, 35, 29, "VII", 36, ((59, 31, "3A"), (83, 32, "20A"))),
)


def need(good, reason):
    if not good:
        raise ValueError(reason)


def pinned(path, digest, label, blob=None):
    need(path.is_file(), f"{label}: regular file required")
    data = path.read_bytes()
    need(hashlib.sha256(data).hexdigest() == digest, f"{label}: SHA-256 mismatch")
    if blob:
        need(hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() == blob,
             f"{label}: Git blob mismatch")
    return data


def pages_of(pdf):
    result = {}
    for n in (1, 7, 21, 22, 24, 28, 29, 31, 32, 36):
        data = subprocess.run(
            ["pdftotext", "-layout", "-f", str(n), "-l", str(n), "-", "-"],
            input=pdf, capture_output=True, check=True, timeout=15,
        ).stdout.decode()
        leaves = data.split("\f")
        need(len(leaves) == 2 and not leaves[-1].strip(), "physical page boundary missing")
        result[n] = [l for l in leaves[0].splitlines() if l.strip()]
    return result


def normalize(lines):
    return " ".join(" ".join(lines).split())


def anchor(lines, pattern):
    indices = [i for i, line in enumerate(lines) if re.search(pattern, line.strip())]
    need(len(indices) == 1, f"missing or ambiguous print anchor: {pattern}")
    return indices[0]


def cross_chapter_global(pages, corpus):
    p = pages[7]
    heading = anchor(p, r"^Amendment of Acts and Ordinances$")
    intro = anchor(p, r"^2\. The Income Tax Act 1967,")
    note = anchor(p, r"^\*NOTE—")
    need(heading < intro < note, "s2 physical anchors out of order")
    s2 = normalize(p[intro:note])
    need(s2 == normalize([corpus[2][2]])
         and re.search(r"Stamp Ordinance \(Sabah\), the Stamp Ordinance \(Sarawak\) and "
                       r"the Sales Tax Act 1972.*Chapters II, III, IV, V, VI and VII respectively\.$", s2),
         "s2 ordered source mapping mismatch")


def chapter_context(pages, corpus, profile):
    chapter, area, op, dec, dp, schedule, sp, following, fp, tokens = profile
    seq = (op, dp, sp, *(page for _, page, _ in tokens), fp)
    need(seq == tuple(sorted(seq)) and seq[-2] < fp, "selected print pages cross chapter boundary")
    start = anchor(pages[op], rf"^CHAPTER {chapter}$")
    heading = anchor(pages[op], rf"^AMENDMENTS TO THE STAMP ORDINANCE \({area.upper()}\)$")
    anchor(pages[fp], rf"^CHAPTER {following}$")
    need(start < heading, "ordered chapter heading not found")
    p = pages[dp]
    dec_line = anchor(p, rf"^{dec}\. The Stamp Ordinance \({area}\),")
    need(dp != op or heading < dec_line, "alias declaration precedes governing chapter")
    end = next((i for i in range(dec_line, len(p)) if p[i].strip().endswith(":")), None)
    need(end is not None, "alias declaration end missing")
    declaration = normalize(p[dec_line:end + 1])
    need(declaration == normalize([corpus[dec][2]]) and "“the Ordinance”" in declaration,
         "chapter-local ordinance designation differs from corpus")
    b = pages[sp]
    h = anchor(b, r"^Amendment of First Schedule$")
    n = anchor(b, rf"^{schedule}\.\s+The First Schedule to the Ordinance is amended—$")
    need(h < n and normalize([b[n]]) == normalize([corpus[schedule][2]])
         and (sp != dp or end < h), "bounded First Schedule root mismatch")
    return [
        {"printed_chapter": chapter, "printed_ordinance_title": f"Stamp Ordinance ({area})",
         "chapter_open_physical_page": op, "chapter_local_declaration_section": dec,
         "chapter_local_declaration_physical_page": dp, "amending_section": schedule,
         "amending_section_root_physical_page": sp},
        tokens,
    ]


def selected_marker(page, raw, token):
    if token != "20A":
        item = anchor(page, r"^new sub sub-item 27\(a\)\(ii\):$")
        match = anchor(page, rf"^“\(ii\) Being instruments under section {token}—$")
        need(match == item + 1 and raw.startswith(page[match].strip()), "quoted item 27 reference mismatch")
        return "quoted_item_27"
    witness = anchor(page, r"^section 20A:?\s{2,}section$")
    start = anchor(page, r"^“\(a\) In the case specified in\s{2,}See that$")
    intro = anchor(page, r"^of the property of greater value\.” in item 43 the following:$")
    ending = anchor(page, r"^\(b\) In any other case\s*:")
    need(intro + 1 == start and start + 1 == witness and witness + 1 == ending
         and normalize(page[start:witness + 1]) == normalize([raw]), "quoted item 43 reference mismatch")
    return "quoted_item_43"


def frozen_rows(spans, context):
    for data, version in ((spans, "v0.29"), (context, "v0.30")):
        need(
            data["version"] == version and data["corpus_revision"] == CORPUS
            and data["research_revision"] == RESEARCH,
            "frozen report revision mismatch",
        )
    need(context["span_report_sha256"] == SPANS, "frozen context-to-spans linkage mismatch")
    report = [r for r in context["results"] if r["source"].startswith(ROOT + "/")
              and r["kind"] == "missing_from_snapshot" and r["queue"] == "deferred"]
    by_id = {r["occurrence_id"]: r for r in report}
    selected = [r for r in spans["occurrences"] if r["occurrence_id"] in by_id]
    need(len(report) == len(by_id) == len(selected) == 15
         and len({r["occurrence_id"] for r in selected}) == 15, "Act 274 frozen queue size mismatch")
    return selected, by_id


def replay(pages, corpus, spans, context):
    p1 = pages[1]
    need(anchor(p1, r"^Act 274$") < anchor(p1, r"^FINANCE \(NO\. 2\) ACT 1982$")
         < anchor(p1, r"^Incorporating all amendments up to 1 January 2006$"),
         "cover identity or edition mismatch")
    cross_chapter_global(pages, corpus)
    frozen, by_id = frozen_rows(spans, context)
    records = []
    for case in CASES:
        meta, tokens = chapter_context(pages, corpus, case)
        n = meta["amending_section"]
        seen = []
        path = f"{ROOT}/s-{n:03d}.md"
        for line, phys, token in tokens:
            raw = corpus[n][line - 1]
            item = selected_marker(pages[phys], raw, token)
            matches = [r for r in frozen if r["source"] == path and r["line"] == line and r["target"] == token]
            need(len(matches) == 1, "frozen selected source identity ambiguous")
            r = matches[0]
            old = by_id[r["occurrence_id"]]
            lo, hi = r["token_span_codepoints"]
            b_lo, b_hi = r["token_span_utf8_bytes"]
            need(r["source_blob"] == old["source_blob"] == PINS[n][1]
                 and r["source_sha256"] == PINS[n][0] and old["target"] == token and old["source"] == path
                 and old["line"] == line and old["token_span_codepoints"] == [lo, hi]
                 and r["kind"] == "missing_from_snapshot"
                 and old["automatic"] == {"status": "deferred", "reason": "principal_chapter_unconfirmed"}
                 and not old["ir_eligible"] and not r["ir_eligible"],
                 "frozen token clone or provenance mismatch")
            need(raw[lo:hi].upper() == raw.encode()[b_lo:b_hi].decode().upper() == token,
                 "frozen token span mismatch")
            seen.append({"occurrence_id": r["occurrence_id"], "literal": token, "corpus_line": line,
                         "quoted_schedule_item": item, "physical_page": phys, "span_codepoints": [lo, hi],
                         "span_utf8_bytes": [b_lo, b_hi]})
        records.append({**meta, "corpus_path": path, "corpus_blob": PINS[n][1], "tokens": seen})
    need(len({t["occurrence_id"] for r in records for t in r["tokens"]}) == 4,
         "selected four source IDs must remain distinct")
    return {
        "scope": "Printed chapter and alias identity only; no target verification, disposition, or legal effect",
        "source_pdf_sha256": PDF, "corpus_revision": CORPUS, "research_revision": RESEARCH,
        "s2_ordered_mapping_physical_page": 7, "act274_historical_deferred_queue_size": 15,
        "frozen_occurrences_checked": 4, "chapters": records,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agc-pdf", type=Path, required=True)
    parser.add_argument("--corpus-slices", type=Path, required=True)
    parser.add_argument("--spans", type=Path, required=True)
    parser.add_argument("--context", type=Path, required=True)
    args = parser.parse_args()
    try:
        pdf = pinned(args.agc_pdf, PDF, "AGC PDF")
        corpus = {
            n: pinned(args.corpus_slices / f"s-{n:03d}.md", digest, f"corpus s{n}", blob)
            .decode("utf-8-sig").splitlines()
            for n, (digest, blob) in PINS.items()
        }
        receipt = replay(pages_of(pdf), corpus,
                         json.loads(pinned(args.spans, SPANS, "frozen spans")),
                         json.loads(pinned(args.context, CONTEXT, "frozen context")))
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        print(f"Act 274 chapter replay refused: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(receipt, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
