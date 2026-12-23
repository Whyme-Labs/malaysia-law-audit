#!/usr/bin/env python3
"""Replay the defined enactment alias and mixed reference list in Act 303."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

PDF = "76a4ed3ce9049e35c38a5eed5d586d8a980534054210356a374406e5d7d3d33c"
PIN = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
RESEARCH = "bf10017a6b98b84c2708bbd3215545d15e75d59b"
FOLDER = "acts/1984/303-islamic-family-law-federal-territory"
SOURCE = FOLDER + "/s-135.md"
BODY = "2d8e871cd9197e06d36bac40b2a54e791747bcf2ebede2e6833f641b9ba2ba26"
BLOB = "b1d1e385f9655d261eccc694045f5d0ce9992406"
DEF_BODY = "565cd4557075b2f9f1fd5c93ebd931218926158c66af307eece9be5f6026cdff"
DEF_BLOB = "3ba47df795fa81919ddac86226a67020bbdba6f5"
SPANS = "1af83981c5168687cb9db14dc2d37109cdc800cdc7e783adc51f7ae5bea435fd"
CONTEXT = "ae22b9c89ff9023ed9d16cb5566738b1e5641ea39083cb27c60954a13c4d6a6a"
FROZEN = (
    ("3b542787c9c09401c59e86fb34fa810ad26e69714516456495297c29e5954eef", "155", 29, 32),
    ("f5762bbc6a97fc41dfddf8d50e66653fff2700a497f39361c426619d2f4ec853", "156", 34, 37),
    ("eccd7e51450c970df6e7335cc3b73b0abce114b718fc5e0ebcb12625bd613a3d", "158", 39, 42),
    ("99c008f94991a62f55fd1135c0719627363836a66e0cc37ae9cd58273f75ede9", "159", 44, 47),
    ("4b3747d162ba7416ec55c7dc64fbd3f48b9bb7c206802e5f9553b3f384ec5d1c", "160", 49, 52),
)
HEADING = "Cessation of application of Selangor Enactment 3 of 1952"
NAME = "Administration Enactment"
ENACTMENT = "En. Selangor 3 of 1952"


def need(ok, why):
    if not ok:
        raise ValueError(why)


def pinned(path, digest, role):
    need(path.is_file(), f"{role}: regular file required")
    data = path.read_bytes()
    need(hashlib.sha256(data).hexdigest() == digest, f"{role}: SHA-256 mismatch")
    return data


def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def anchor(lines, pattern):
    hits = [i for i, line in enumerate(lines) if re.search(pattern, line)]
    need(len(hits) == 1, f"missing or ambiguous printed anchor: {pattern}")
    return hits[0]


def printed_roles(pdf):
    need(len(pdf) == 871791 and pdf.startswith(b"%PDF-"), "unexpected PDF identity or size")
    text = subprocess.run(
        ["pdftotext", "-layout", "-enc", "UTF-8", "-", "-"],
        input=pdf, capture_output=True, check=True, timeout=30,
    ).stdout.decode("utf-8")
    pages = text.split("\f")
    need(len(pages) == 90 and not pages[-1].strip(), "unexpected physical page count")
    cover = " ".join(pages[0].split()).casefold()
    need("online version of updated text of reprint" in cover
         and "act 303 islamic family law (federal territories) act 1984 as at 1 january 2014" in cover,
         "unexpected cover edition identity")
    p12, p83 = (
        [line.strip() for line in page.splitlines() if line.strip()]
        for page in (pages[11], pages[82])
    )
    header = anchor(p12, r"^12\s+Laws of Malaysia\s+ACT 303$")
    heading = anchor(p12, r"^Interpretation$")
    root = anchor(p12, r"^2\.\s*\(1\)\s+In this Act,")
    other = anchor(p12, r'^“Administration Act” means')
    start = anchor(p12, r'^“Administration Enactment” means')
    a = anchor(p12, r"^\(a\) in relation to the Federal Territory of Kuala Lumpur")
    b = anchor(p12, r"^\(b\) in relation to the Federal Territory of Labuan")
    end = anchor(p12, r'^“anak dara” means')
    note = anchor(p12, r"^NOTE—In relation to the Federal Territory of Putrajaya,")
    need(header < heading < root < other < start < a < b < end < note
         and p12[other + 1].endswith("[Act 505];")
         and p12[start + 1] == "*" and p12[start + 2].endswith("[En. Selangor 3 of 1952]—")
         and p12[note - 1] == "*", "incorrect definition or note boundaries")
    need(p12[start:end].count("*") == 1, "ambiguous definition marker")
    definition = " ".join(line for line in p12[start:end] if line != "*")
    note12 = " ".join(p12[note:])
    need("P.U. (A) 247/2002" in note12, "missing separate definition note locator")
    header = anchor(p83, r"^Islamic Family Law \(Federal Territories\)\s+83$")
    heading = anchor(p83, "^" + re.escape(HEADING) + "$")
    start = anchor(p83, r"^135\. Parts")
    rule = anchor(p83, r"^_+$")
    note = anchor(p83, r"^NOTE–This provision also applies to the Federal Territory of Labuan")
    need(header == 0 and heading == 1 and start == 2 and start < rule < note
         and p83[rule - 1].endswith(".*")
         and p83[rule + 1] == "*" and note == rule + 2,
         "incorrect s135 body, marker or separate note boundary")
    body = " ".join(p83[start:rule]).removesuffix("*")
    need("section 8 of Act A828" in " ".join(p83[note:]),
         "missing separate s135 note locator")
    return definition, body


def corpus_roles(s2, s135):
    need(blob(s2) == DEF_BLOB and blob(s135) == BLOB,
         "unexpected corpus provision blob identity")
    d = s2.decode("utf-8").splitlines()
    s = s135.decode("utf-8").splitlines()
    need(d[2].startswith("2. (1) In this Act,")
         and d[4].startswith('“Administration Act” means')
         and d[6].startswith('*“Administration Enactment” means')
         and d[8].startswith("(a) in relation to the Federal Territory of Kuala Lumpur")
         and d[10].startswith("(b) in relation to the Federal Territory of Labuan")
         and d[12].startswith('“anak dara” means')
         and s[0] == "# Section 135. " + HEADING
         and s[2].startswith("135. Parts") and not s[2].endswith("*")
         and s[4] == "__________________________________",
         "corpus source heading or marker boundaries drifted")
    need(not any("NOTE" in l for l in d) and not any("NOTE" in l for l in s),
         "unexpected corpus note content")
    return " ".join((d[6][1:], d[8], d[10])), s[2]


def typed_roster(body):
    pattern = (r"^135\. Parts (VI), (VII), sections (\d+), (\d+), (\d+), "
               r"(\d+), (\d+), and paragraph (\d+\([a-z]\)) of the "
               + re.escape(NAME) + r"\b")
    selected = re.match(pattern, body)
    need(selected is not None, "expected mixed Part/section/paragraph list and trailing defined alias")
    expected = ["VI", "VII"] + [target for _, target, _, _ in FROZEN] + ["178(n)"]
    need(list(selected.groups()) == expected, "mixed designator order mismatch")
    kinds = ["part", "part"] + ["section"] * 5 + ["paragraph"]
    return [{"kind": kind, "designator": token,
             "span_codepoints": list(selected.span(i)),
             "in_frozen_occurrence_inventory": kind == "section"}
            for i, (kind, token) in enumerate(zip(kinds, expected), 1)]


def frozen_records(spans, context, body):
    for sidecar, version in ((spans, "v0.29"), (context, "v0.30")):
        need(sidecar["version"] == version and sidecar["corpus_revision"] == PIN
             and sidecar["research_revision"] == RESEARCH, "frozen reports differ in identity")
    need(context["span_report_sha256"] == SPANS, "frozen span/context linkage mismatch")
    rows = [r for r in spans["occurrences"] if r["source"] == SOURCE]
    old = [r for r in context["results"] if r["source"] == SOURCE]
    by_id = {r["occurrence_id"]: r for r in old}
    need(len(rows) == len(old) == len(by_id) == 5
         and {row["occurrence_id"] for row in rows} == set(by_id) == {x[0] for x in FROZEN},
         "expected exactly five frozen section roles")
    output = []
    for r, (oid, token, i, j) in zip(sorted(rows, key=lambda x: x["token_span_codepoints"]), FROZEN):
        seen = by_id[oid]
        offsets = [i, j]
        need(r["occurrence_id"] == oid and r["source_blob"] == seen["source_blob"] == BLOB
             and r["source_sha256"] == BODY and r["target"] == seen["target"] == token
             and r["line"] == seen["line"] == 3
             and r["token_span_codepoints"] == r["token_span_utf8_bytes"]
                 == seen["token_span_codepoints"] == offsets
             and r["reference_span_codepoints"] == [20, 52]
             and r["kind"] == seen["kind"] == "missing_from_snapshot" and r["scope"] == "unqualified"
             and seen["queue"] == "deferred"
             and seen["automatic"] == {
                 "status": "deferred", "reason": "principal_chapter_unconfirmed"
             }
             and seen["legal_status"] == "independent_review_pending"
             and seen["ir_eligible"] is False and r["ir_eligible"] is False,
             "unexpected frozen occurrence, span or hold state")
        need(body[i:j] == body.encode()[i:j].decode() == token, "frozen literal mismatch")
        output.append({"occurrence_id": oid, "literal": token,
                       "span_codepoints": offsets, "span_utf8_bytes": offsets,
                       "printed_reference_role": "section_designator_in_defined_enactment_list"})
    return output


def replay(pdf, s2, s135, spans, context):
    pdef, pbody = printed_roles(pdf)
    cdef, cbody = corpus_roles(s2, s135)
    need(pdef == cdef and pbody == cbody, "printed body differs after explicit marker and layout separation")
    need(NAME in pdef and ENACTMENT in pdef, "defined alias identity not present")
    roster = typed_roster(pbody)
    need([item["span_codepoints"] for item in roster if item["in_frozen_occurrence_inventory"]]
         == [[i, j] for _, _, i, j in FROZEN], "typed frozen-slot positions differ")
    return {
        "scope": "Dated printed and corpus body roles only; no target presence, territorial applicability, legal effect or disposition",
        "source_pdf_sha256": PDF, "source_edition": "2014-01-01",
        "corpus_revision": PIN, "research_revision": RESEARCH,
        "definition": {"source_page": 12, "provision": "2(1)", "corpus_path": FOLDER + "/s-002.md",
                       "corpus_blob": DEF_BLOB, "corpus_lines": [7, 9, 11],
                       "defined_alias": NAME, "printed_enactment_identifier": ENACTMENT,
                       "separate_definition_branches": ["(a)", "(b)"],
                       "printed_note_present": True, "corpus_note_body_present": False},
        "list": {"source_page": 83, "provision": "135", "corpus_path": SOURCE,
                 "corpus_blob": BLOB, "corpus_line": 3,
                 "printed_alias": NAME, "heading_enactment_identifier": "Selangor Enactment 3 of 1952",
                 "printed_note_present": True, "corpus_note_body_present": False},
        "body_comparison": "exact after layout whitespace and explicit footnote-marker separation; notes not equated",
        "typed_reference_roster": roster, "frozen_occurrences_checked": 5,
        "tokens": frozen_records(spans, context, cbody),
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("agc-pdf", "corpus-s2", "corpus-s135", "spans", "context"):
        p.add_argument("--" + name, required=True, type=Path)
    a = p.parse_args()
    try:
        result = replay(
            pinned(a.agc_pdf, PDF, "AGC Act 303"),
            pinned(a.corpus_s2, DEF_BODY, "corpus s2"),
            pinned(a.corpus_s135, BODY, "corpus s135"),
            json.loads(pinned(a.spans, SPANS, "frozen spans")),
            json.loads(pinned(a.context, CONTEXT, "frozen context")),
        )
    except (ValueError, OSError, subprocess.SubprocessError, KeyError, TypeError) as exc:
        print(f"Act 303 reference role replay refused: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
