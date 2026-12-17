#!/usr/bin/env python3
"""v68: bounded whole-instrument date census; v69: default-rationale diagnostics.

Only source-snapshot observations, not operative legal dates. A comparison
requires an exact citation/commencement heading, a single unqualified dated
clause, and a single unqualified metadata assertion. Preserve all other cue
blocks and all previous finite/scoped period observations separately.
"""
from __future__ import annotations
import argparse
import json
import re
import unittest
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

from reference_context_v30 import Sources
from reference_spans import ROOT, PIN, canonical, git, require, sha256
from dvns_audit_v47 import span
from finite_exemption_v64 import parse_date
from temporal_scope_v65 import PATH, source_parts
from aviation_continuity_v62 import instrument_key

HEADING = re.compile(r"^# (?:Paragraph|Regulation|Rule|Order) 1\.\s+(?:Citation|Short title) and commencement\s*$", re.I)
BOUND = re.compile(r"^(?:#|\d+\.\s+|\(\d+\)\s+|\([a-z]+\)\s+|[a-z]\)\s+)", re.I)
CUE = re.compile(r"\b(?:com(?:e|es|ing)\s+into\s+(?:operation|force|effect)|commenc(?:e|es|ement)|(?:has|have|had)\s+effect|(?:effective|in force)\s+(?:on|from)|deemed\s+to\s+have|different\s+dates?)\b", re.I)
SUBJECT = r"(?:This (?:Order|Notification|Proclamation|Direction|Rule|Regulation|Instrument|By-law)|These (?:Rules|Regulations|By-laws|Orders|Directions))"
PRED = r"(?P<verb>(?:is|are|shall be)\s+deemed\s+to\s+have\s+come\s+into\s+(?:operation|force)|(?:shall\s+come|comes|come)\s+into\s+(?:operation|force))"
DATE = r"(?P<date>\d{1,2}\s+[A-Za-z]+\s+\d{4})"
LABEL = r"(?:1\.\s*(?:\([12]\)\s*)?|\(2\)\s+)"
DIRECT = re.compile(LABEL+SUBJECT+r"\s+"+PRED+r"\s+(?:on|from)\s+"+DATE+r"\.", re.I)
COMBINED = re.compile(LABEL+SUBJECT+r"\s+may be cited as\s+(?:[^.!?;\u201c\u201d\"]|No\.){1,400}?\s+and\s+"+PRED+r"\s+(?:on|from)\s+"+DATE+r"\.", re.I)
PURE_TITLE = re.compile(LABEL+SUBJECT+r"\s+may be cited as\s+(?:[^.!?;]|No\.){1,400}?\.", re.I)
ISO = r"\d{4}-\d{2}-\d{2}"
PUB = re.compile(r"\bas published in the Federal Government Gazette on\s+("+ISO+r")\b", re.I)
MD_DEFAULT = re.compile(r"^In force:\s*("+ISO+r")\s+\(the day after its publication in the Gazette; it names no other day \(Interpretation Acts 1948 and 1967 \[Act 388\], s\. 19\(1\)\)\)\.\s*$", re.I)
MD_NAMED = re.compile(r"^In force:\s*("+ISO+r")\s+\(the day the instrument itself names for its coming into operation\)\.\s*$", re.I)
MD_OTHER = re.compile(r"^In force:", re.I)
MD_BARE = re.compile(r"^In force:\s*("+ISO+r")\.?\s*$", re.I)

def digest(row):
    return sha256(canonical(row))

def blocks(lines):
    """Group source lines without crossing numbered provisions or headings.

    Blank lines do not destroy the original line numbers. A heading marks
    a new block, never joins to a commencement clause. Full block matching
    means a following unnumbered proviso cannot be silently discarded.
    """
    out = []
    group = []
    def flush():
        if not group:
            return
        parts, chunks, pos = [], [], 0
        for i, l in group:
            t = l.strip()
            offset = len(l)-len(l.lstrip())
            parts.append((i, offset, pos, pos+len(t)))
            chunks.append(t)
            pos += len(t)+1
        out.append((" ".join(chunks), parts))
        group.clear()
    for i, l in enumerate(lines[1:], 1):
        t = l.strip()
        if not t:
            continue
        if BOUND.match(t):
            flush()
        group.append((i,l))
    flush()
    return out

def parse_block(t, parts):
    # Bound actual number of physical lines and joined codepoints.
    if len(parts)>4 or len(t)>1000 or parts[-1][0]-parts[0][0]>6:
        return None
    matches = [h for rx in (DIRECT, COMBINED) if (h:=rx.fullmatch(t))]
    if len(matches)!=1:
        return None
    h = matches[0]
    # Disallow a temporal verb or scope marker hidden inside the title.
    if len(list(CUE.finditer(t)))!=1:
        # Deemed clauses contain both a deemed cue and a come-into-operation cue.
        hits=list(CUE.finditer(t))
        if not all(h.start("verb")<=q.start()<h.end("verb") for q in hits):
            return None
    try:
        d=parse_date(h["date"])
    except (ValueError, OverflowError):
        return None
    return {"date":d.isoformat(),
            "predicate":"deemed_commencement" if "deemed" in h["verb"].lower() else "explicit_commencement",
            "date_offsets":h.span("date"),"verb_offsets":h.span("verb")}

def classify(lines):
    # Retain every cue block including those outside our heading boundary.
    b=blocks(lines)
    observations=[]
    for t,parts in b:
        hits=list(CUE.finditer(t))
        if not hits:
            continue
        p=parse_block(t,parts)
        # A title only mentioning commencement is still inventoried. It is
        # not accepted as a dated clause or treated as a competing provision.
        title_only=(PURE_TITLE.fullmatch(t) is not None and p is None and
                    all(re.fullmatch(r"coming\s+into\s+(?:operation|force|effect)|commencement",h[0],re.I) for h in hits))
        observations.append({
            "source_parts":source_parts(lines,parts,0,len(t)),
            "cue_parts":[source_parts(lines,parts,h.start(),h.end()) for h in hits],
            "classification":"title_only" if title_only else ("dated" if p else "unsupported"),
            "candidate":None if p is None else {
                "date":p["date"],"predicate":p["predicate"],
                "date_parts":source_parts(lines,parts,*p["date_offsets"]),
                "verb_parts":source_parts(lines,parts,*p["verb_offsets"]),
            }})
    active=[r for r in observations if r["classification"]!="title_only"]
    if not lines or not HEADING.fullmatch(lines[0].strip()):
        return "outside_exact_heading", observations, None
    if not active:
        return "no_active_temporal_cue", observations, None
    if len(active)==1 and active[0]["classification"]=="dated":
        return "single_explicit_date", observations, active[0]["candidate"]
    return "unsupported_or_multiple_temporal_clauses", observations, None

def metadata(lines):
    """A strict, unscoped assertion; never strip an exception or second date."""
    header=[]
    for i,l in enumerate(lines,1):
        if l.lstrip().startswith("|"):
            break
        header.append((i,l))
    publications=[(i,h[1]) for i,l in header for h in PUB.finditer(l)]
    assertions=[(i,l) for i,l in header if MD_OTHER.match(l.strip())]
    result={"publication":None,"start":None,"kind":"missing_or_ambiguous",
            "publication_line":None,"assertion_line":None,"assertion_span":None,
            "default_publication_delta_days":None}
    if len(publications)==1:
        i,s=publications[0]
        try:
            result["publication"]=date.fromisoformat(s).isoformat()
            result["publication_line"]=i
        except ValueError:
            pass
    if len(assertions)!=1:
        return result
    i,l=assertions[0];t=l.strip()
    result.update(assertion_line=i, assertion_span=span(l,len(l)-len(l.lstrip()),len(l.rstrip())))
    for kind,rx in (("default_no_named_day",MD_DEFAULT),("instrument_named_day",MD_NAMED),("bare_unqualified_date",MD_BARE)):
        h=rx.fullmatch(t)
        if h:
            try:
                d=date.fromisoformat(h[1])
            except ValueError:
                result["kind"]="invalid_date"
                return result
            result.update(start=d.isoformat(),kind=kind)
            if kind=="default_no_named_day" and result["publication"]:
                result["default_publication_delta_days"]=(d-date.fromisoformat(result["publication"])).days
            return result
    result["kind"]="unsupported_or_scoped_assertion"
    return result

def comparison(candidate, md):
    """Textual metadata diagnostic; source authenticity and law remain open."""
    out={"date_comparison":"withheld","date_delta_days":None,
         "default_rationale":"not_applicable","default_arithmetic":"not_applicable"}
    if md["kind"]=="default_no_named_day":
        out["default_arithmetic"]=("unavailable" if md["default_publication_delta_days"] is None else
            "consistent" if md["default_publication_delta_days"]==1 else "inconsistent")
    if candidate is None or md["start"] is None:
        return out
    delta=(date.fromisoformat(md["start"])-date.fromisoformat(candidate["date"])).days
    out.update(date_comparison="match" if delta==0 else "mismatch",date_delta_days=delta)
    if md["kind"]=="default_no_named_day":
        out["default_rationale"]="contradicted_by_explicit_date"
    return out

def prior_index(v64,v65,v67):
    """Keep prior finite observations separate from new singleton claims."""
    index=defaultdict(list)
    old_ids=set()
    for family,rows in (
        ("v64_period",v64["corpus_discovery"]),
        ("v65_period",v65["periods"]),
        ("v67_residual",v67["residual_dispositions"]),
        ("v67_source_review",v67["commencement_review_overlay"]),
    ):
        for r in rows:
            require(r["id"] not in old_ids,"prior ID collision")
            old_ids.add(r["id"])
            index[r["source_path"]].append({"family":family,"id":r["id"]})
    require(len(v64["corpus_discovery"])==234,"v64 inventory drift")
    require(len(v65["periods"])==275,"v65 inventory drift")
    require(len(v67["residual_dispositions"])==13,"v67 residual drift")
    require(len(v67["commencement_review_overlay"])==4,"v67 review drift")
    # Withhold all previous scoped/rejected paths from new singleton comparison.
    # In v65, an unpaired scope row is not necessarily an accepted period.
    for r in v65["other_unresolved"]:
        index[r["source_path"]].append({"family":"v65_unpaired_scope","id":None})
    require(len(old_ids)==526,"prior ID denominator")
    return index,old_ids

def scan(sources,v64,v65,v67):
    links,prior_ids=prior_index(v64,v65,v67)
    paths=sorted(p for p in sources.blobs if p.startswith("subsidiary/") and PATH.search(p))
    require(len(paths)==6244,"v64 path census changed")
    require(set(links)<=set(paths),"previous source path outside census")
    rows=[]
    for path in paths:
        lines,blob,digest_bytes=sources.get(path)
        status,cues,candidate=classify(lines)
        mp=path.rsplit("/",1)[0]+"/README.md"
        item=sources.get(mp)
        md=metadata(item[0] if item else [])
        key=instrument_key(item[0][0]) if item and item[0] else None
        prior=links.get(path,[])
        if prior:
            status="prior_period_or_scope"
            candidate=None
        # Metadata arithmetic is a diagnostic on a README, not a new
        # commencement claim. Preserve it even if text is outside grammar.
        diagnostics=comparison(candidate,md)
        row={"source_path":path,"source_blob":blob,"source_sha256":digest_bytes,
             "metadata_path":mp,"metadata_blob":item[1] if item else None,
             "metadata_sha256":item[2] if item else None,"instrument_key":key,
             "status":status,"cue_blocks":cues,"candidate":candidate,"metadata":md,
             "diagnostics":diagnostics,"prior_links":prior,
             "source_verification":"pinned_extraction_only",
             "legal_effect":"unresolved","legal_replay_eligible":False}
        row["id"]=digest(row)
        rows.append(row)
    require(len(rows)==len({r["id"] for r in rows})==6244,"census conservation")
    require(not prior_ids.intersection(r["id"] for r in rows),"new/prior collision")
    linked={x["id"] for r in rows for x in r["prior_links"] if x["id"] is not None}
    require(linked==prior_ids,"prior ID conservation")
    return rows

def summarize(rows):
    statuses=Counter(r["status"] for r in rows)
    comparisons=Counter(r["diagnostics"]["date_comparison"] for r in rows)
    arithmetic=Counter(r["diagnostics"]["default_arithmetic"] for r in rows)
    rationale=sum(r["diagnostics"]["default_rationale"]=="contradicted_by_explicit_date" for r in rows)
    equal_rationale=sum(r["diagnostics"]["default_rationale"]=="contradicted_by_explicit_date"
                        and r["diagnostics"]["date_comparison"]=="match" for r in rows)
    return {"paths_screened":len(rows),"status_counts":dict(statuses),
            "cue_blocks_inventoried":sum(len(r["cue_blocks"]) for r in rows),
            "metadata_kind_counts":dict(Counter(r["metadata"]["kind"] for r in rows)),
            "date_comparisons":dict(comparisons),"default_arithmetic":dict(arithmetic),
            "default_rationale_contradictions":rationale,
            "rationale_contradictions_with_matching_dates":equal_rationale,
            "rationale_contradictions_with_mismatching_dates":rationale-equal_rationale,
            "prior_observation_ids_linked":len({x["id"] for r in rows for x in r["prior_links"] if x["id"] is not None}),
            "confirmed_legal_defects":0,"legal_replay_eligible":0}

def lean_text(rows,counts):
    out=["-- Finite arithmetic and classifier conservation. No claim of legal commencement.",
         "namespace CommencementCensusV68V69",
         "inductive Scope where | singleton | priorPeriod | unsupported | outsideHeading | noCue",
         "def canCompare : Scope → Bool",
         "  | .singleton => true",
         "  | _ => false",
         "theorem prior_excluded : canCompare .priorPeriod = false := by rfl",
         "theorem unsupported_excluded : canCompare .unsupported = false := by rfl",
         "theorem outside_heading_excluded : canCompare .outsideHeading = false := by rfl",
         "theorem no_cue_excluded : canCompare .noCue = false := by rfl"]
    def conservation(name, values, total):
        terms=list(values)
        out.append(f"theorem {name} : ({terms[0]} : Nat)"+''.join(f" + {v}" for v in terms[1:])+f" = {total} := by decide")
    conservation("status_conservation",counts["status_counts"].values(),len(rows))
    conservation("comparison_conservation",counts["date_comparisons"].values(),len(rows))
    conservation("metadata_conservation",counts["metadata_kind_counts"].values(),len(rows))
    conservation("rationale_conservation",[counts["rationale_contradictions_with_matching_dates"],
                    counts["rationale_contradictions_with_mismatching_dates"]],counts["default_rationale_contradictions"])
    proof=[]
    for r in rows:
        d=r["diagnostics"];m=r["metadata"]
        if d["date_comparison"]=="mismatch" or d["default_rationale"]=="contradicted_by_explicit_date":
            a=date.fromisoformat(r["candidate"]["date"]).toordinal()
            b=date.fromisoformat(m["start"]).toordinal()
            name="d_"+r["id"]
            out.append(f"theorem {name} : ({b} : Int) - {a} = ({d['date_delta_days']} : Int) := by decide")
            proof.append({"id":r["id"],"theorem":name,"predicate":"metadata_minus_textual_date"})
        if d["default_arithmetic"]=="inconsistent":
            a=date.fromisoformat(m["publication"]).toordinal()
            b=date.fromisoformat(m["start"]).toordinal()
            name="p_"+r["id"]
            out.append(f"theorem {name} : ({b} : Int) - {a} = ({m['default_publication_delta_days']} : Int) := by decide")
            proof.append({"id":r["id"],"theorem":name,"predicate":"metadata_minus_publication"})
    out+=["end CommencementCensusV68V69",""]
    return "\n".join(out),proof

class Tests(unittest.TestCase):
    def fixture(self,*lines):
        return ["# Paragraph 1. Citation and commencement", "", *lines]
    def test_simple(self):
        status,cues,c=classify(self.fixture("1. (1) This Order may be cited as the Test Order 2026.",
             "(2) This Order comes into operation on 1 January 2026."))
        self.assertEqual(status,"single_explicit_date")
        self.assertEqual(c["date"],"2026-01-01")
    def test_split_and_deemed(self):
        status,cues,c=classify(self.fixture("(2) This Order is deemed to have come into operation",
              "on 29 February 2024."))
        self.assertEqual(status,"single_explicit_date")
        self.assertEqual(c["predicate"],"deemed_commencement")
        self.assertEqual(c["date"],"2024-02-29")
        self.assertEqual(c["date_parts"][0]["line"],4)
    def test_combined(self):
        status,_,c=classify(self.fixture("1. These Regulations may be cited as the Test (No. 2) Regulations 2020 and shall come into force on 1 May 2020."))
        self.assertEqual(status,"single_explicit_date")
        self.assertEqual(c["date"],"2020-05-01")
    def test_rejections(self):
        clauses=[
            "(2) This Order has effect for the period from 1 January 2024 until 31 December 2024.",
            "(2) This Order comes into operation on 1 January 2024, except paragraph 2.",
            "(2) Except for paragraph 2, this Order comes into operation on 1 January 2024.",
            "(2) This Order comes into operation on 31 April 2024.",
            "(2) This Order comes into operation on a date to be appointed.",
            "(2) This Order comes into operation on 1 January 2024 and shall continue to be in operation until 31 December 2024.",
        ]
        for clause in clauses:
            status,_,c=classify(self.fixture(clause))
            self.assertEqual(status,"unsupported_or_multiple_temporal_clauses",clause)
            self.assertIsNone(c)
        for clauses in [
            ("(2) This Order comes into operation on 1 January 2024.","Provided that paragraph 3 comes into operation later."),
            ("(2) This Order comes into operation on 1 January 2024.","(3) Paragraph 3 comes into operation on 2 January 2024."),
            ("(2) This Order comes into operation on 1 January 2024.","(3) This Order has effect from 2 January 2024."),
        ]:
            self.assertIsNone(classify(self.fixture(*clauses))[2])
        self.assertIsNone(classify(["# Paragraph 1. Interpretation","(2) This Order comes into operation on 1 January 2024."])[2])
    def test_title_only(self):
        status,cues,c=classify(self.fixture("1. This Notification may be cited as the Appointment of Date of Coming into Operation Notification 2024."))
        self.assertEqual(status,"no_active_temporal_cue")
        self.assertIsNone(c)
        self.assertEqual(cues[0]["classification"],"title_only")
        status,_,c=classify(self.fixture("1. This Order may be cited as the Test Order and comes into operation on 31 April 2024.", "(2) This Order comes into operation on 1 May 2024."))
        self.assertEqual(status,"unsupported_or_multiple_temporal_clauses")
        self.assertIsNone(c)
    def test_metadata(self):
        text="This instrument, as published in the Federal Government Gazette on 2020-01-01"
        default="In force: 2020-01-02 (the day after its publication in the Gazette; it names no other day (Interpretation Acts 1948 and 1967 [Act 388], s. 19(1)))."
        md=metadata([text,default])
        self.assertEqual(md["kind"],"default_no_named_day")
        self.assertEqual(md["default_publication_delta_days"],1)
        for d,comparison_result in [("2020-01-02","match"),("2020-01-01","mismatch")]:
            c=comparison({"date":d},md)
            self.assertEqual(c["date_comparison"],comparison_result)
            self.assertEqual(c["default_rationale"],"contradicted_by_explicit_date")
        self.assertEqual(comparison(None,md)["default_rationale"],"not_applicable")
        self.assertEqual(comparison(None,metadata([text,default.replace("2020-01-02","2020-01-03")]))["default_arithmetic"],"inconsistent")
        self.assertIsNone(metadata([text,"In force: 2020-01-02 (except paragraph 2)."])["start"])
        self.assertIsNone(metadata([text,default,default])["start"])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus",nargs="?",type=Path)
    p.add_argument("--v64",type=Path);p.add_argument("--v65",type=Path);p.add_argument("--v67",type=Path)
    p.add_argument("--output",type=Path);p.add_argument("--lean",type=Path);p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    if a.self_test:
        unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.v64,a.v65,a.v67,a.output,a.lean)),"missing inputs")
    sources=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw=[x.read_bytes() for x in (a.v64,a.v65,a.v67)]
    v64,v65,v67=[json.loads(x) for x in raw]
    for report,version in zip((v64,v65,v67),("v0.64","v0.65","v0.67")):
        require(report["version"]==version and report["corpus_revision"]==PIN and report["research_revision"]==rev,"prior revision mismatch "+version)
    rows=scan(sources,v64,v65,v67)
    counts=summarize(rows)
    lean,proof=lean_text(rows,counts)
    counts["generated_observation_witnesses"]=len(proof)
    report={"version":"v0.69","corpus_revision":PIN,"research_revision":rev,
            "prior_sha256":{v:sha256(r) for v,r in zip(("v64","v65","v67"),raw)},
            "counts":counts,"rows":rows,"proof_index":proof,"lean_sha256":sha256(lean.encode())}
    paths=[a.output.resolve(),a.lean.resolve()]
    require(len(set(paths))==2 and all(not x.exists() and x!=sources.root and sources.root not in x.parents for x in paths),"unsafe output")
    with paths[0].open("x",encoding="utf-8") as f:
        json.dump(report,f,indent=2,ensure_ascii=False);f.write("\n")
    with paths[1].open("x",encoding="utf-8") as f:f.write(lean)
    mismatch=[r for r in rows if r["diagnostics"]["date_comparison"]=="mismatch"]
    # Log bounded candidates without copying text. Full ledger is the artifact.
    print(json.dumps({"counts":counts,"date_mismatch_sample":[{"instrument":r["instrument_key"],"path":r["source_path"],
        "explicit_date":r["candidate"]["date"],"metadata_date":r["metadata"]["start"],
        "delta_days":r["diagnostics"]["date_delta_days"],"metadata_kind":r["metadata"]["kind"]}
        for r in mismatch[:100]],"report_sha256":sha256(paths[0].read_bytes())},indent=2))

if __name__=="__main__":
    main()
