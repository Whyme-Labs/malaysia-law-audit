#!/usr/bin/env python3
"""v64: literal finite exemption periods and metadata reconciliation.

A date interval is a statement about the text, not operative legal coverage.
No missing day, retrospectivity or later decision is itself a legal defect.
"""
from __future__ import annotations
import argparse
import json
import re
import unittest
from collections import Counter,defaultdict
from datetime import date,timedelta
from pathlib import Path
from reference_spans import ROOT,PIN,canonical,git,require,sha256
from reference_context_v30 import Sources
from dvns_audit_v47 import span,MONTHS
from aviation_continuity_v62 import instrument_key,meta,PARENT,DAY
from aviation_schedule_closure_v63 import verify as verify63,MANIFEST as MANIFEST63

MANIFEST=ROOT/"formal/finite-exemption-evidence-v64.json"
DATE=r"(?P<{}>\d{{1,2}}\s+[A-Za-z]+\s+\d{{4}})"
PERIODS=[
    ("has_effect",re.compile(r"^\(2\)\s+This Order has effect for the period from "+DATE.format("start")+r"\s+to\s+"+DATE.format("end")+r"\.\s*$",re.I)),
    ("deemed_period",re.compile(r"^\(2\)\s+This Order is deemed to have come into operation for the period from "+DATE.format("start")+r"\s+(?:to|and shall continue to be in operation for the period until)\s+"+DATE.format("end")+r"\.\s*$",re.I)),
]
def parse_date(text):
    d,m,y=text.split()
    require(m.casefold() in MONTHS,"unknown month")
    return date(int(y),MONTHS[m.casefold()],int(d))

def parse_period(line):
    for kind,rx in PERIODS:
        h=rx.fullmatch(line.strip())
        if h:
            a,b=parse_date(h["start"]),parse_date(h["end"])
            require(a<=b,"reversed finite interval")
            return a,b,kind
    return None

def temporal_state(day,a,b):
    require(a<=b,"reversed interval")
    return "before_stated_start" if day<a else "after_stated_end" if day>b else "within_stated_period"

def compare_periods(a,b,c,d):
    """Closed date intervals; gap/overlap only between the two supplied periods."""
    require(a<=b and c<=d and a<=c,"invalid interval ordering")
    gap=max(0,(c-b).days-1)
    overlap=max(0,(min(b,d)-c).days+1)
    return gap,overlap

def pin(sources,p,blob):
    g=sources.get(p)
    require(g is not None and g[1]==blob,"source pin drift "+p)
    return g

def check_order(sources,o,parents,asof):
    folder=o["folder"];path=folder+"/para-001.md";readme=folder+"/README.md"
    ls,blob,digest=pin(sources,path,o["clause_blob"])
    mdls,_,_=pin(sources,readme,o["readme_blob"])
    require(instrument_key(mdls[0])==o["key"],"instrument identity drift")
    require(any(PARENT.search(l) for l in mdls[:8]),"parent metadata drift")
    require(folder in parents and parents[folder]["instrument_key"]==o["key"],"v62 parent binding drift")
    md=meta(mdls,True)
    require(md["date"]==o["publication"] and md["commencement_metadata"]==[o["metadata_start"]],"metadata drift")
    require(ls[0]=="# Paragraph 1. Citation and commencement","clause heading")
    hits=[]
    for i,l in enumerate(ls,1):
        found=parse_period(l)
        if found is not None:hits.append((i,l,found))
    require(len(hits)==1,"finite interval multiplicity "+path)
    line,l,(a,b,kind)=hits[0]
    require(a.isoformat()==o["start"] and b.isoformat()==o["end"],"period pin drift")
    published=date.fromisoformat(md["date"]);metadata_start=date.fromisoformat(md["commencement_metadata"][0])
    require(o["source"]["verification"]=="both_language_page_images_reviewed" and
        o["source"]["identity_checked_from_page"] is True and o["source"]["english_pdf_page"]==4 and
        o["source"]["malay_pdf_page"]==2,"manual verification scope")
    h=next(rx.fullmatch(l.strip()) for _,rx in PERIODS if rx.fullmatch(l.strip()))
    offset=len(l)-len(l.lstrip())
    row={"instrument_key":o["key"],"family":o["family"],"source_path":path,"source_blob":blob,"source_sha256":digest,
        "line":line,"start_span":span(l,offset+h.start("start"),offset+h.end("start")),
        "end_span":span(l,offset+h.start("end"),offset+h.end("end")),
        "clause_kind":kind,"stated_start":a.isoformat(),"stated_end":b.isoformat(),
        "publication_metadata":published.isoformat(),"metadata_start":metadata_start.isoformat(),
        "metadata_start_difference_days":(metadata_start-a).days,
        "publication_minus_stated_start_days":(published-a).days,
        "inclusive_stated_days":(b-a).days+1,
        "start_before_publication":a<published,
        "state_at_repeal":temporal_state(DAY,a,b),"state_at_query":temporal_state(asof,a,b),
        "source_verification":o["source"],"operative_status":"not_inferred","legal_effect":"unresolved","legal_replay_eligible":False}
    row["id"]=sha256(canonical(row))
    return row

def replay(sources,m,d62,d63):
    require(m["version"]=="v0.64" and m["corpus_revision"]==PIN,"manifest pin")
    require(m["transition"]==DAY.isoformat() and m["query_date"]=="2026-12-11","review date")
    require(d62["version"]=="v0.62" and d63["version"]=="v0.63" and d62["corpus_revision"]==d63["corpus_revision"]==PIN,"baseline pin")
    _,ids,prior=verify63(sources,json.loads(MANIFEST63.read_bytes()),d62)
    require(ids==d63["preserved_v62_ids"] and prior==d63["preserved_v50_ids"],"baseline identity drift")
    parents={p["folder"]:p for p in d62["parent_771_inventory"]}
    require(len(parents)==13,"v62 parent inventory drift")
    orders=m["orders"]
    require(len(orders)==len({o["key"] for o in orders})==6,"order inventory")
    require({o["folder"] for o in orders}=={p["folder"] for p in parents.values() if "individual-exemption" in p["folder"]},"exemption inventory coverage")
    asof=date.fromisoformat(m["query_date"])
    rows=[check_order(sources,o,parents,asof) for o in orders]
    require(len({r["id"] for r in rows})==6,"order witness collision")
    bykey={r["instrument_key"]:r for r in rows}
    mismatches={r["instrument_key"]:r["metadata_start_difference_days"] for r in rows if r["metadata_start_difference_days"]}
    require(mismatches=={"A:302/2020":311,"A:5/2024":255},"metadata mismatch controls")
    require(all(r["start_before_publication"] for r in rows),"retrospective date control")
    pairs=[]
    for p in m["renewal_pairs"]:
        x,y=bykey[p["earlier"]],bykey[p["later"]]
        require(x["family"]==y["family"]==p["family"],"cross-family linkage")
        a,b,c,d=map(date.fromisoformat,(x["stated_start"],x["stated_end"],y["stated_start"],y["stated_end"]))
        gap,overlap=compare_periods(a,b,c,d)
        require(gap==p["expected_uncovered_calendar_days"] and overlap==0,"gap arithmetic drift")
        rec={"family":p["family"],"earlier":x["id"],"later":y["id"],
            "uncovered_calendar_days_between_stated_periods":gap,"overlap_calendar_days":overlap,
            "calendar_gap_start":(b+timedelta(days=1)).isoformat(),"calendar_gap_end":(c-timedelta(days=1)).isoformat(),
            "legal_gap_established":False,"legal_replay_eligible":False}
        rec["id"]=sha256(canonical(rec));pairs.append(rec)
    require(len(pairs)==3 and len({p["family"] for p in pairs})==3,"renewal family inventory")
    link=m["source_link_discrepancy"]
    require(link["label_key"]=="A:182/2023" and link["actual_pdf_key"]=="A:181/2023" and
        link["actual_pdf_url"]==bykey["A:181/2023"]["source_verification"]["url"] and
        link["correct_pdf_url"]==bykey["A:182/2023"]["source_verification"]["url"] and
        link["classification"]=="publication_link_metadata_not_legislative_defect","publication link identity")
    later=m["later_decision"]
    require(later["family"]=="sq-lh" and later["register_status"]=="Exemption granted" and later["new_period"] is None and
        later["new_gazette_verified"] is False,"unverified subsequent term")
    require(date.fromisoformat(later["timeline_application_made"])<DAY<date.fromisoformat(later["final_decision"])<
        date.fromisoformat(later["forwarded_for_publication"]),"subsequent decision chronology")
    counts={"verified_bilingual_orders":6,"metadata_discrepancies":len(mismatches),"stated_starts_before_publication":6,
        "paired_families":3,"calendar_gaps_between_recorded_periods":sum(p["uncovered_calendar_days_between_stated_periods"]>0 for p in pairs),
        "state_at_transition":dict(Counter(r["state_at_repeal"] for r in rows)),
        "state_at_query":dict(Counter(r["state_at_query"] for r in rows)),
        "source_link_discrepancies":1,"subsequent_decisions_without_verified_period":1,
        "preserved_v62_ids":len(ids),"preserved_v50_ids":len(prior),"confirmed_legal_defects":0,"legal_replay_eligible":0}
    return counts,rows,pairs,ids,prior

def scan_corpus(sources,controls):
    """Conservative discovery on subsidiary citation/commencement files only.

    Match the exact order clauses above; all other text/layouts out of scope.
    A result is not externally authenticated until its pages are reviewed.
    """
    observations=[];screened=0;unsupported_cues=0
    for path in sorted(sources.blobs):
        if not path.startswith("subsidiary/") or not re.search(r"/(?:para|reg|rule|order)-0*1\.md$",path):continue
        ls,blob,digest=sources.get(path)
        screened+=1
        if not ls or not re.match(r"^# (?:Paragraph|Regulation|Rule|Order) 1\.\s+Citation and commencement",ls[0],re.I):continue
        for i,l in enumerate(ls,1):
            try:found=parse_period(l)
            except ValueError:
                unsupported_cues+=1;continue
            if found is None:
                if re.search(r"^\(2\).*?\b(?:period from|period until)\b",l,re.I):unsupported_cues+=1
                continue
            a,b,kind=found
            folder=path.rsplit("/",1)[0];readme=sources.get(folder+"/README.md")
            md=meta(readme[0],True) if readme else {"date":None,"commencement_metadata":[]}
            starts=md["commencement_metadata"];start=starts[0] if len(starts)==1 else None
            diff=(date.fromisoformat(start)-a).days if start else None
            row={"source_path":path,"source_blob":blob,"source_sha256":digest,"line":i,
                "span":span(l,0,len(l)),"clause_kind":kind,"stated_start":a.isoformat(),"stated_end":b.isoformat(),
                "metadata_start":start,"metadata_difference_days":diff,"publication_metadata":md["date"],
                "external_evidence":"v64_bilingual_pages_reviewed" if path in controls else "pinned_extraction_only",
                "operative_status":"not_inferred","legal_replay_eligible":False}
            row["id"]=sha256(canonical(row));observations.append(row)
    require(len({r["id"] for r in observations})==len(observations),"discovery duplicate")
    require(controls<={r["source_path"] for r in observations},"known period recovery")
    return {"candidate_commencement_files_screened":screened,"literal_finite_order_periods":len(observations),
        "unhandled_period_cues":unsupported_cues,
        "metadata_discrepancy_candidates":sum(r["metadata_difference_days"] not in (None,0) for r in observations),
        "unknown_metadata_start":sum(r["metadata_start"] is None for r in observations),
        "unreviewed_external_periods":sum(r["external_evidence"]=="pinned_extraction_only" for r in observations)},observations

def lean_text(rows,pairs,discovery):
    # Gregorian date.toordinal values; subtraction in Nat is safe for these
    # direction-checked observations. Check membership, inclusive lengths,
    # exact metadata deltas and gap arithmetic against Python's calendar.
    out=["-- Finite calendar observations only; not a legal-effect adjudication.",
        "namespace FiniteExemptionsV64",
        "def within (d lo hi : Nat) : Bool := decide (lo ≤ d ∧ d ≤ hi)",
        "def uncovered (oldEnd newStart : Nat) : Nat := newStart - oldEnd - 1",
        "theorem boundaries (lo hi : Nat) (h : lo ≤ hi) : within lo lo hi = true := by simp [within, h]",
        "theorem equal_or_adjacent_no_gap (e : Nat) : uncovered e (e + 1) = 0 := by simp [uncovered]"]
    proof=[];byid={r["id"]:r for r in rows}
    def ordinal(x):return date.fromisoformat(x).toordinal()
    for r in rows:
        a,b,md,pub=map(ordinal,(r["stated_start"],r["stated_end"],r["metadata_start"],r["publication_metadata"]))
        key=r["id"];n="p_"+key
        out.append(f"theorem {n} : ({b} : Nat) - {a} + 1 = {r['inclusive_stated_days']} := by decide")
        proof.append({"id":key,"theorem":n,"predicate":"inclusive_day_count"})
        n="m_"+key
        require(md>=a,"negative metadata delta in verified case")
        out.append(f"theorem {n} : ({md} : Nat) - {a} = {r['metadata_start_difference_days']} := by decide")
        proof.append({"id":key,"theorem":n,"predicate":"metadata_delta"})
        for prefix,day,state in [("r_",DAY.toordinal(),r["state_at_repeal"]),("q_",date(2026,12,11).toordinal(),r["state_at_query"])]:
            name=prefix+key;expected=state=="within_stated_period"
            out.append(f"theorem {name} : within {day} {a} {b} = {str(expected).lower()} := by decide")
            proof.append({"id":key,"theorem":name,"predicate":"stated_interval_membership"})
    for p in pairs:
        a,b=ordinal(byid[p["earlier"]]["stated_end"]),ordinal(byid[p["later"]]["stated_start"])
        n="g_"+p["id"]
        out.append(f"theorem {n} : uncovered {a} {b} = {p['uncovered_calendar_days_between_stated_periods']} := by decide")
        proof.append({"id":p["id"],"theorem":n,"predicate":"uncovered_calendar_days"})
    for r in discovery:
        if r["metadata_start"] is None:continue
        a,md=ordinal(r["stated_start"]),ordinal(r["metadata_start"])
        n="c_"+r["id"]
        out.append(f"theorem {n} : (({md} : Int) - {a}) = ({r['metadata_difference_days']} : Int) := by decide")
        proof.append({"id":r["id"],"theorem":n,"predicate":"literal_metadata_delta"})
    out+=["end FiniteExemptionsV64",""]
    return "\n".join(out),proof

class Tests(unittest.TestCase):
    def test_forms(self):
        self.assertEqual(parse_period("(2) This Order has effect for the period from 11 May 2017 to 10 May 2022."),(date(2017,5,11),date(2022,5,10),"has_effect"))
        self.assertEqual(parse_period("(2) This Order is deemed to have come into operation for the period from 9 December 2019 and shall continue to be in operation for the period until 8 December 2022."),(date(2019,12,9),date(2022,12,8),"deemed_period"))
        self.assertIsNone(parse_period("A licence may be renewed for the period from 1 May 2020 to 1 May 2021."))
        with self.assertRaises(ValueError):parse_period("(2) This Order has effect for the period from 31 April 2022 to 1 May 2022.")
    def test_calendar(self):
        a,b=date(2024,2,28),date(2024,3,1)
        self.assertEqual((b-a).days+1,3)
        self.assertEqual(compare_periods(a,b,date(2024,3,2),date(2024,3,3)),(0,0))
        self.assertEqual(compare_periods(a,b,date(2024,3,1),date(2024,3,3)),(0,1))
        self.assertEqual(compare_periods(a,b,date(2024,3,4),date(2024,3,5)),(2,0))
        self.assertEqual(temporal_state(a,a,b),"within_stated_period")
        self.assertEqual(temporal_state(b,a,b),"within_stated_period")
        self.assertEqual(temporal_state(b+timedelta(days=1),a,b),"after_stated_end")
    def test_partition_oracle(self):
        base=date(2024,2,20)
        # Enumerate interval pairs across the 2024 leap day; compare arithmetic
        # with independent explicit calendar sets.
        for x in range(12):
            for y in range(x,12):
                for u in range(x,12):
                    for v in range(u,12):
                        days=lambda lo,hi:{base+timedelta(days=k) for k in range(lo,hi+1)}
                        s,t=days(x,y),days(u,v)
                        gap=len({base+timedelta(days=k) for k in range(y+1,u)});overlap=len(s&t)
                        self.assertEqual(compare_periods(base+timedelta(days=x),base+timedelta(days=y),base+timedelta(days=u),base+timedelta(days=v)),(gap,overlap))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    p.add_argument("--aviation",type=Path);p.add_argument("--closure",type=Path);p.add_argument("--output",type=Path);p.add_argument("--lean",type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.aviation,a.closure,a.output,a.lean)),"missing inputs")
    sources=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw62=a.aviation.read_bytes();raw63=a.closure.read_bytes();mr=MANIFEST.read_bytes()
    d62=json.loads(raw62);d63=json.loads(raw63);m=json.loads(mr)
    require(d62["research_revision"]==d63["research_revision"]==rev and d63["input_hashes"]["v62"]==sha256(raw62),"input hash/revision drift")
    counts,rows,pairs,ids,prior=replay(sources,m,d62,d63)
    dc,discovery=scan_corpus(sources,{r["source_path"] for r in rows})
    lean,proof=lean_text(rows,pairs,discovery)
    report={"version":"v0.64","corpus_revision":PIN,"research_revision":rev,
        "input_hashes":{"v62":sha256(raw62),"v63":sha256(raw63),"manifest":sha256(mr)},
        "counts":{"verified":counts,"discovery":dc,"generated_witnesses":len(proof)},
        "verified_order_observations":rows,"paired_periods":pairs,"corpus_discovery":discovery,
        "preserved_v62_ids":ids,"preserved_v50_ids":prior,"preserved_v63_event":d63["event"]["id"],
        "evidence":m,"proof_index":proof,"lean_sha256":sha256(lean.encode())}
    paths=[a.output.resolve(),a.lean.resolve()]
    require(len(set(paths))==2 and all(not x.exists() and x!=sources.root and sources.root not in x.parents for x in paths),"unsafe output")
    with paths[0].open("x",encoding="utf-8") as f:json.dump(report,f,indent=2,ensure_ascii=False);f.write("\n")
    with paths[1].open("x",encoding="utf-8") as f:f.write(lean)
    print(json.dumps({"counts":report["counts"],"verified_metadata_deltas":{r["instrument_key"]:r["metadata_start_difference_days"] for r in rows},
        "calendar_gaps":{r["family"]:r["uncovered_calendar_days_between_stated_periods"] for r in pairs},
        "additional_metadata_candidates":[{"path":r["source_path"],"line":r["line"],"stated":r["stated_start"],"metadata":r["metadata_start"],"difference":r["metadata_difference_days"]} for r in discovery if r["metadata_difference_days"] not in (0,None) and r["external_evidence"]=="pinned_extraction_only"],
        "report_sha256":sha256(paths[0].read_bytes())},indent=2))
if __name__=="__main__":main()
