#!/usr/bin/env python3
"""Replay the printed context of 15 frozen Act 720 screening tokens."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

PDF_SHA = "41722f3539486ac1b780f779a3353219ef721e402509d0c178c8a0675629a4c2"
CORPUS = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
RESEARCH = "bf10017a6b98b84c2708bbd3215545d15e75d59b"
ROOT = "acts/2011/720-malaysia-deposit-insurance-corporation"
SPANS_SHA = "1af83981c5168687cb9db14dc2d37109cdc800cdc7e783adc51f7ae5bea435fd"
CONTEXT_SHA = "ae22b9c89ff9023ed9d16cb5566738b1e5641ea39083cb27c60954a13c4d6a6a"
# Section, selected line, Git blob, SHA-256, and physical pages.
CASES = (
    (129, 3, "c9a616aed13a8c0f08def52ac803ff6c7a6ecfc6",
     "c33434cc9b9baf1bc9d87d7caf90d4b2440605f30f0a851fba2e0f6f35bb8315", (142,)),
    (137, 5, "b440984865fce4ec045662c6543ac5da213e4b2b",
     "94c684c2d7633ca087e971a966463bac115817804e3922764efd3cb684e6e139", (150, 151)),
    (144, 5, "538b241d523ff1ee2c2852d7995709bfc8786e55",
     "45df1563ed2ec453bebf6b40e0f04c6b182fec44d9a2502f62bc124dceb51d75", (155,)),
)
NAME = "Companies Act 2016"
PREFIX = r"\bsections (?P<list>\d+(?:, \d+)*(?: and \d+)?)"
TAILS = {
    129: r" and subsections 469\(1\) and \(2\) of the " + NAME + ",",
    137: r" and subsection 486\(2\) of the " + NAME + "; and$",
    144: r", subsections 454\(2\) and 454\(3\) and paragraphs \d+(?:, \d+)* and \d+"
         r" of the Tenth Schedule of the " + NAME + ";$",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pinned(path, digest, role):
    require(path.is_file(), f"{role}: regular file required")
    data = path.read_bytes()
    require(hashlib.sha256(data).hexdigest() == digest, f"{role}: SHA-256 mismatch")
    return data


def pages(pdf, first, last):
    output = subprocess.run(
        ["pdftotext", "-layout", "-f", str(first), "-l", str(last), "-", "-"],
        input=pdf, capture_output=True, check=True, timeout=15,
    ).stdout.decode("utf-8")
    leaves = output.split("\f")
    require(len(leaves) == last - first + 2 and not leaves[-1].strip(),
            "unexpected physical page boundaries")
    return {page: [l.strip() for l in leaf.splitlines() if l.strip()]
            for page, leaf in zip(range(first, last + 1), leaves)}


def norm(value):
    return " ".join(value.split())


def anchor(lines, pattern):
    hits = [i for i, line in enumerate(lines) if re.search(pattern, line)]
    require(len(hits) == 1, f"missing or ambiguous anchor: {pattern}")
    return hits[0]


def printed_clauses(leaves):
    p129, p137, p137b, p144 = (leaves[p] for p in (142, 150, 151, 155))
    s129 = anchor(p129, r"^129\.")
    end129 = anchor(p129, r"^Deemed creditor$")
    ns129 = anchor(p129, r"^130\.")
    require(s129 < end129 < ns129, "s129 root and following section order mismatch")
    root137 = anchor(p137, r"^137\.")
    require(len(p137) - root137 == 2, "s137 introduction not at the end of p150")
    end137 = anchor(p137b, r"^Liquidator’s reports and accounts$")
    ns137 = anchor(p137b, r"^138\.")
    a137 = anchor(p137b[:end137], r"^\(a\)")
    b137 = anchor(p137b[:end137], r"^\(b\)")
    require(a137 == 1 and re.fullmatch(r"Malaysia Deposit Insurance Corporation\s+151", p137b[0])
            and a137 < b137 < end137 < ns137,
            "s137 branch order does not follow the continuation header")
    root144 = anchor(p144, r"^144\. \(1\)")
    a144 = anchor(p144[root144:], r"^\(a\)") + root144
    b144 = anchor(p144[root144:], r"^\(b\) \(Deleted by Act A1505\);$") + root144
    c144 = anchor(p144[root144:], r"^\(c\) \(Deleted by Act A1505\)\.$") + root144
    require(root144 < a144 < b144 < c144 == len(p144) - 1,
            "s144(1)(a) surrounding paragraph anchors mismatch")
    return (
        {129: norm(" ".join(p129[s129:end129])),
         137: norm(" ".join(p137b[a137:b137])),
         144: norm(" ".join(p144[a144:b144]))},
        {137: norm(" ".join(p137[root137:])), 144: norm(" ".join(p144[root144:a144]))},
    )


def named_list(section, text):
    matches = list(re.finditer(PREFIX + TAILS[section], text))
    require(text.count(NAME) == len(matches) == 1, "trailing named-instrument anchor not unique")
    return re.findall(r"\d+", matches[0]["list"])


def frozen_inputs(spans, context):
    for data, version in ((spans, "v0.29"), (context, "v0.30")):
        require(data["version"] == version and data["corpus_revision"] == CORPUS
                and data["research_revision"] == RESEARCH, "frozen report identity mismatch")
    require(context["span_report_sha256"] == SPANS_SHA, "context-to-span report link mismatch")
    all_rows = [r for r in spans["occurrences"] if r["source"].startswith(ROOT + "/")]
    all_contexts = [r for r in context["results"] if r["source"].startswith(ROOT + "/")]
    ids = {r["occurrence_id"] for r in all_rows}
    by_id = {r["occurrence_id"]: r for r in all_contexts}
    require(len(all_rows) == len(ids) == len(all_contexts) == len(by_id) == 15
            and ids == set(by_id), "Act 720 cluster must conserve all 15 unique frozen IDs")
    return all_rows, by_id


def run(pdf, corpus_dir, spans, context):
    cover = " ".join(pages(pdf, 1, 1)[1])
    require(all(marker in cover for marker in ("Act 720", "As at 21 July 2023",
                                              "NOT AN AUTHENTIC TEXT")),
            "PIDM-hosted updated text cover mismatch")
    printed, intros = printed_clauses(pages(pdf, 142, 155))
    all_rows, by_id = frozen_inputs(spans, context)
    output = []
    for section, line, blob, digest, physical in CASES:
        filename = f"s-{section:03d}.md"
        source = f"{ROOT}/{filename}"
        data = pinned(corpus_dir / filename, digest, source)
        require(hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() == blob,
                f"s{section}: corpus Git blob identity mismatch")
        lines = data.decode("utf-8-sig").splitlines()
        raw = lines[line - 1]
        require(norm(raw) == printed[section], f"s{section}: full selected clause mismatch")
        if section in intros:
            require(norm(lines[2]) == intros[section], f"s{section}: root introduction mismatch")
        rows = sorted((r for r in all_rows if r["source"] == source),
                      key=lambda r: r["token_span_codepoints"])
        numbers = named_list(section, printed[section])
        require(numbers and len(set(numbers)) == len(numbers) and numbers == [r["target"] for r in rows],
                f"s{section}: printed grouped section IDs differ from frozen tokens")
        tokens = []
        for r in rows:
            seen = by_id[r["occurrence_id"]]
            start, end = r["token_span_codepoints"]
            bs, be = r["token_span_utf8_bytes"]
            token = r["target"]
            require(r["source"] == seen["source"] == source and r["line"] == seen["line"] == line
                    and r["source_blob"] == seen["source_blob"] == blob
                    and r["source_sha256"] == digest and seen["target"] == token
                    and seen["token_span_codepoints"] == [start, end]
                    and r["kind"] == seen["kind"] == "missing_from_snapshot"
                    and seen["automatic"] == {"status": "deferred", "reason": "principal_chapter_unconfirmed"}
                    and not r["ir_eligible"] and not seen["ir_eligible"],
                    f"s{section}: frozen token provenance mismatch")
            require(raw[start:end] == raw.encode()[bs:be].decode() == token,
                    f"s{section}: pinned token span mismatch")
            tokens.append({"occurrence_id": r["occurrence_id"], "section_designator": token,
                           "span_codepoints": [start, end], "span_utf8_bytes": [bs, be]})
        output.append({"source_section": section, "corpus_line": line, "corpus_blob": blob,
                       "corpus_path": source, "physical_pages": physical,
                       "printed_trailing_title": NAME, "tokens": tokens})
    require(sum(len(o["tokens"]) for o in output) == len(all_rows),
            "one or more frozen IDs were not accounted for")
    return {
        "scope": "Printed clause and trailing title provenance; no target check, disposition, or legal effect",
        "source_pdf_sha256": PDF_SHA, "source_role": "PIDM-hosted AGC updated text, 2023-07-21",
        "corpus_revision": CORPUS, "research_revision": RESEARCH,
        "frozen_occurrences_checked": len(all_rows), "sections": output,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pidm-pdf", type=Path, required=True)
    parser.add_argument("--corpus-slices", type=Path, required=True)
    parser.add_argument("--spans", type=Path, required=True)
    parser.add_argument("--context", type=Path, required=True)
    args = parser.parse_args()
    try:
        receipt = run(pinned(args.pidm_pdf, PDF_SHA, "PIDM PDF"), args.corpus_slices,
                      json.loads(pinned(args.spans, SPANS_SHA, "frozen spans")),
                      json.loads(pinned(args.context, CONTEXT_SHA, "frozen context")))
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        print(f"Act 720 replay refused: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(receipt, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
