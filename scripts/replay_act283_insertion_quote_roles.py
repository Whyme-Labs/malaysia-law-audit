#!/usr/bin/env python3
"""Replay dated Act 283 s31 outer insertion and inner quoted-reference roles."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

PDF = "efe4c44be1cd7f974ea6f9b5d5d9b880cc8bda5ce06cf5cbd6e625fffa1b5b70"
PIN = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
RESEARCH = "bf10017a6b98b84c2708bbd3215545d15e75d59b"
SOURCE = "acts/1983/283-drug-dependants-treatment-and-rehabilitation/s-031.md"
BODY = "98d740c80bb9e90e1010f1c4b323adf2e141086a7574ed3bed1d558a9b5f3d5c"
BLOB = "080a77f23bbcffc1c9680fdc88e706ac61fa85ea"
SPANS = "1af83981c5168687cb9db14dc2d37109cdc800cdc7e783adc51f7ae5bea435fd"
CONTEXT = "ae22b9c89ff9023ed9d16cb5566738b1e5641ea39083cb27c60954a13c4d6a6a"
FROZEN = (
    ("ae344fa17981aa94b92db183b95859e9cdc67bf8874a77b9bc345a451cf0676a", "38", 3, 83, 85, 75, 85),
    ("238fe388d7c240f2aa3613a3282f066c76d1e402b9b13feabbc82013485c3fda", "38A", 3, 99, 102, 90, 110),
    ("3f8c93e3aa4a3736d3805992227a83210e98474bf86d583b645d6c0aefddad23", "38B", 3, 107, 110, 90, 110),
    ("04d18b9b60c177fbe2dec113e3824dca3dc11546874ac3c971246397945ddc48", "6B", 7, 156, 158, 148, 165),
    ("d3382233206adbe368d199b4f391a33e7f3810a668ad45deefdaaec0fd448c86", "39B", 7, 162, 165, 148, 165),
    ("821f834077476f110cf9a34a652d57c14b7f220690711a5a7aa2dd7f9b9ea324", "39A", 7, 300, 303, 292, 303),
)
ROLES = ("outer_insertion_predecessor", "outer_inserted_label", "outer_inserted_label",
         "inner_38A_reference", "inner_38A_reference", "inner_38A_reference")


def need(ok, why):
    if not ok:
        raise ValueError(why)


def pinned(path, digest):
    need(path.is_file(), f"{path.name}: regular file required")
    data = path.read_bytes()
    need(hashlib.sha256(data).hexdigest() == digest, f"{path.name}: SHA-256 mismatch")
    return data


def normalize(lines):
    return " ".join(" ".join(lines).split())


def anchor(lines, pattern):
    hits = [i for i, line in enumerate(lines) if re.search(pattern, line)]
    need(len(hits) == 1, f"missing or ambiguous printed anchor: {pattern}")
    return hits[0]


def printed(pdf):
    need(len(pdf) == 294658 and pdf.startswith(b"%PDF-"), "wrong PDF size or identity")
    data = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", "-", "-"],
                          input=pdf, capture_output=True, check=True, timeout=30).stdout.decode("utf-8")
    pages = data.split("\f")
    need(len(pages) == 25 and not pages[-1].strip(), "wrong physical page count")
    cover = normalize(pages[0].splitlines())
    need("ONLINE VERSION OF UPDATED TEXT OF REPRINT" in cover
         and "Act 283 DRUG DEPENDANTS (TREATMENT AND REHABILITATION) ACT 1983 As at 1 September 2012" in cover,
         "wrong cover identity")
    p, q, r, following = [[x.strip() for x in pages[i].splitlines() if x.strip()]
                           for i in (19, 20, 21, 22)]
    need(re.fullmatch(r"20\s+Laws of Malaysia\s+ACT 283", p[0])
         and re.fullmatch(r"Drug Dependants \(Treatments and Rehabilitation\)\s+21", q[0])
         and re.fullmatch(r"22\s+Laws of Malaysia\s+ACT 283", r[0]),
         "wrong physical-page headers")
    h = anchor(p, r"^Amendment of Dangerous Drugs Act 1952$")
    a = anchor(p, r"^31\. ")
    b = anchor(p, r"^―Powers of Court")
    c = anchor(p, r"^38A\. \(1\)")
    d = anchor(q, r"^\(a\)\s")
    e = anchor(q, r"^\(b\)\s")
    f = anchor(q, r"^Provided that")
    g = anchor(q, r"^\(2\) Where")
    j = anchor(q, r"^Powers of Court")
    k = anchor(q, r"^38B\. \(1\)")
    m = anchor(q, r"^\(2\) A person")
    need(h+1 == a < b < c and d == 1 < e < f < g < j < k < m,
         "wrong insertion or inner paragraph boundaries")
    need(p[-1] == "conviction—" and q[-1].endswith("shall be")
         and r[1].startswith("deemed to have been") and r[-1].endswith("supervision.‖."),
         "wrong cross-page continuation or quote end")
    need(following[0] == "23" and "LIST OF AMENDMENTS" in following
         and "Act 283" in following, "wrong following-page boundary")
    blocks = [p[a:b], p[b:c], p[c:], q[d:e], q[e:f], q[f:g], q[g:j], q[j:k],
              q[k:m], q[m:]+r[1:]]
    result = [normalize(block) for block in blocks]
    need(sum(x.count("―") for x in result) == 1 and sum(x.count("‖") for x in result) == 1,
         "unexpected quoted-body delimiters")
    return result


def corpus(raw):
    need(hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest() == BLOB, "wrong corpus blob")
    lines = raw.decode("utf-8").splitlines()
    need(len(lines) == 21 and lines[0] == "# Section 31. Amendment of Dangerous Drugs Act 1952"
         and all(not lines[i] for i in range(1, 20, 2))
         and lines[20].endswith("‖. 23"), "wrong corpus layout or page numeral")
    logical = lines[2::2]
    logical[-1] = logical[-1].removesuffix(" 23")
    return logical


def roster(blocks):
    outer = re.search(r"inserting immediately after section (38) new sections (38A) and (38B) as follows:$", blocks[0])
    inner = re.search(r"under section (6B) or (39B).*?under section (39A),", blocks[2])
    need(outer and inner and blocks[1].startswith("―Powers of Court")
         and blocks[2].startswith("38A. (1)") and blocks[8].startswith("38B. (1)")
         and blocks[-1].endswith("‖."), "wrong outer or inner positional roster")
    need(blocks[7].endswith("section 15") and "under section 15," in blocks[8]
         and blocks[6].count("paragraph 6(1)") == 2
         and blocks[-1].count("paragraph 6(1)(b)") == 1, "missing neighbouring noncandidate controls")
    found = [(3, t, list(outer.span(i))) for i,t in enumerate(outer.groups(),1)]
    found += [(7, t, list(inner.span(i))) for i,t in enumerate(inner.groups(),1)]
    need(found == [(l,t,[a,b]) for _,t,l,a,b,_,_ in FROZEN], "roster differs from frozen positional slots")


def records(spans, context, blocks):
    for report, version in ((spans, "v0.29"),(context, "v0.30")):
        need(report["version"] == version and report["corpus_revision"] == PIN
             and report["research_revision"] == RESEARCH, "wrong frozen report identity")
    need(context["span_report_sha256"] == SPANS, "wrong report linkage")
    rows = [r for r in spans["occurrences"] if r["source"] == SOURCE]
    prior = [r for r in context["results"] if r["source"] == SOURCE]
    lookup = {r["occurrence_id"]:r for r in prior}
    need(len(rows) == len(prior) == len(lookup) == 6
         and {r["occurrence_id"] for r in rows} == set(lookup) == {x[0] for x in FROZEN},
         "wrong candidate membership")
    out = []
    for row, item, role in zip(sorted(rows,key=lambda r:(r["line"],r["token_span_codepoints"])),FROZEN,ROLES):
        oid, token, line, a,b,c,d = item
        old = lookup[oid]
        need(row["occurrence_id"] == oid and row["source_sha256"] == BODY
             and row["source_blob"] == old["source_blob"] == BLOB
             and row["target"] == old["target"] == token and row["line"] == old["line"] == line
             and row["token_span_codepoints"] == row["token_span_utf8_bytes"] == old["token_span_codepoints"] == [a,b]
             and row["reference_span_codepoints"] == [c,d]
             and row["kind"] == old["kind"] == "missing_from_snapshot" and row["scope"] == "unqualified"
             and old["queue"] == "deferred" and old["legal_status"] == "independent_review_pending"
             and old["automatic"] == {"status":"deferred", "reason":"arrangement_or_source_heading_unconfirmed"}
             and row["ir_eligible"] is old["ir_eligible"] is False, "wrong frozen row or hold")
        body = blocks[(line-3)//2]
        need(body[a:b] == body.encode()[a:b].decode() == token, "wrong literal offset")
        out.append({"occurrence_id":oid,"literal":token,"line":line,
                    "token_span_codepoints":[a,b],"token_span_utf8_bytes":[a,b],
                    "quote_depth":0 if line == 3 else 1,"printed_role":role})
    return out


def replay(pdf, raw, spans, context):
    p, c = printed(pdf), corpus(raw)
    need(p == c, "complete s31 body differs after explicit layout separation")
    roster(p)
    return {"scope":"Dated printed role evidence only; no target presence, legal effect, disposition or IR claim",
            "source_pdf_sha256":PDF,"source_edition":"2012-09-01","physical_pages":[20,21,22],
            "corpus_revision":PIN,"research_revision":RESEARCH,"corpus_path":SOURCE,
            "source_blob":BLOB,"compared_logical_blocks":len(c),
            "comparison":"Complete s31 body; whitespace normalized in PDF only; separately removed terminal corpus page numeral 23",
            "separate_controls":["38A and 38B body headings","section 15 heading and 38B(1) reference",
                                 "three paragraph 6(1) references","following printed list of amendments"],
            "frozen_occurrences_checked":6,"tokens":records(spans,context,c)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("agc-pdf","corpus-s31","spans","context"):
        parser.add_argument("--"+name, required=True, type=Path)
    a = parser.parse_args()
    try:
        result = replay(pinned(a.agc_pdf,PDF), pinned(a.corpus_s31,BODY),
                        json.loads(pinned(a.spans,SPANS)),json.loads(pinned(a.context,CONTEXT)))
    except (ValueError,OSError,KeyError,TypeError,IndexError,subprocess.SubprocessError) as exc:
        print(f"Act 283 printed role replay refused: {exc}",file=sys.stderr)
        return 2
    print(json.dumps(result,indent=2,sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
