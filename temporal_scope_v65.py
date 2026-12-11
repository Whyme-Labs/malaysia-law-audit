#!/usr/bin/env python3
"""Bounded extension of v64 finite-period discovery. No operative-status inference."""
from __future__ import annotations
import argparse
import json
import re
import unittest
from collections import Counter
from datetime import date
from pathlib import Path
from reference_spans import ROOT,PIN,canonical,git,require,sha256
from reference_context_v30 import Sources
from dvns_audit_v47 import span
from aviation_continuity_v62 import meta,instrument_key
from finite_exemption_v64 import parse_date,parse_period,scan_corpus

D=r"\d{1,2}\s+[A-Za-z]+\s+\d{4}"
S=r"(?P<start>"+D+r")"
E=r"(?P<end>"+D+r")"
SUBJECT=r"(?:This Order|These Regulations|These Rules|This Notification)"
ADDRESS=r"(?:subsubparagraph|subparagraph|paragraph|subregulation|regulation|subrule|rule)\s+\d+(?:\([A-Za-z0-9]+\))*"
CONT=r"\s+and shall continue to be in operation(?: for the period)? until\s+"
FORMS=[
 ("effect_period",r"(?:has|have|shall have) effect for the period from\s+"+S+r"\s+to\s+"+E),
 ("deemed_period",r"(?:is|are) deemed to have come into operation for the period from\s+"+S+r"(?:\s+to\s+|"+CONT+")"+E),
 ("deemed_commencement",r"(?:is|are) deemed to have come into operation (?:from|on)\s+"+S+CONT+E),
 ("express_commencement",r"(?:comes|come) into operation (?:from|on)\s+"+S+CONT+E),
]
PATTERNS=[]
for kind,body in FORMS:
    PATTERNS.append((kind,"whole",re.compile(r"\(2\)\s+"+SUBJECT+r"\s+"+body+r"\.",re.I)))
    PATTERNS.append((kind,"except",re.compile(r"\(2\)\s+Except for (?P<address>"+ADDRESS+r"),\s+"+SUBJECT+r"\s+"+body+r"\.",re.I)))
    PATTERNS.append((kind,"named",re.compile(r"\(3\)\s+(?P<address>"+ADDRESS+r")\s+"+body+r"\.",re.I)))
    PATTERNS.append((kind,"whole",re.compile(r"1\.\s+"+SUBJECT+r"\s+may be cited as (?:the )?(?:[^.!?;]|No\.){1,400}?\s+and\s+"+body+r"\.",re.I)))
ANCHOR=re.compile(r"^(?:\(2\)|\(3\)|1\.\s+"+SUBJECT+r"\s+may be cited as\b)",re.I)
BOUNDARY=re.compile(r"^(?:#|\(?\d+\)[.)]?\s|\d+\.\s|[a-z]\))",re.I)
CUE=re.compile(r"^\(2\).*?\b(?:period from|period until)\b",re.I)
HEADER=re.compile(r"^# (?:Paragraph|Regulation|Rule|Order) 1\.\s+Citation and commencement",re.I)
PATH=re.compile(r"/(?:para|reg|rule|order)-0*1\.md$")
EVIDENCE=ROOT/"formal/temporal-scope-evidence-v65.json"

def normalize_address(a):
    return " ".join(a.lower().split()) if a else None

def grammar(text):
    hits=[]
    for kind,scope,rx in PATTERNS:
        h=rx.fullmatch(text)
        if h:
            a,b=parse_date(h["start"]),parse_date(h["end"])
            require(a<=b,"reversed interval")
            hits.append((kind,scope,normalize_address(h.groupdict().get("address")),a,b,h.span("start"),h.span("end")))
    require(len(hits)<=1,"ambiguous grammar")
    return hits[0] if hits else None

def fragments(lines,i):
    """Return bounded joined text and a map back to original half-open offsets.
    Never cross another labelled provision, heading or a completed sentence.
    """
    chunks=[]
    for j in range(i,min(i+7,len(lines))):
        raw=lines[j]; t=raw.strip()
        if not t:continue
        if j!=i and BOUNDARY.match(t):break
        if chunks and chunks[-1][2].endswith("."):break
        a=len(raw)-len(raw.lstrip())
        chunks.append((j,a,t))
        if len(chunks)>4:break
        pos=0; parts=[]
        for k,offset,value in chunks:
            parts.append((k,offset,pos,pos+len(value)))
            pos+=len(value)+1
        yield " ".join(c[2] for c in chunks),parts

def source_parts(lines,parts,a,b):
    out=[]
    for line,off,lo,hi in parts:
        x=max(a,lo);y=min(b,hi)
        if x<y:
            out.append({"line":line+1,"span":span(lines[line],off+x-lo,off+y-lo)})
    require(bool(out),"empty source span")
    return out

def recover(lines,i):
    if not ANCHOR.match(lines[i].strip()):return None
    for t,parts in fragments(lines,i):
        try:g=grammar(t)
        except ValueError:return None
        if g is not None:
            kind,scope,address,a,b,sa,sb=g
            return {"clause_kind":kind,"scope":scope,"scope_address":address,
                "stated_start":a.isoformat(),"stated_end":b.isoformat(),
                "source_parts":source_parts(lines,parts,0,len(t)),
                "start_parts":source_parts(lines,parts,*sa),"end_parts":source_parts(lines,parts,*sb)}
    return None

def legacy_reason(line):
    try:found=parse_period(line)
    except ValueError:return "legacy_parse_error"
    return "legacy_unsupported_cue" if found is None and CUE.search(line) else None

def paired(rows):
    """Require an exact, unique complementary address; otherwise defer both."""
    scoped=[r for r in rows if r["scope"]!="whole"]
    if not scoped:return rows,[]
    exc=[r for r in scoped if r["scope"]=="except"]
    named=[r for r in scoped if r["scope"]=="named"]
    # This grammar models one exception and one named provision only.
    if len(rows)==2 and len(exc)==len(named)==1 and exc[0]["scope_address"]==named[0]["scope_address"]:
        return rows,[]
    return [r for r in rows if r["scope"]=="whole"],scoped

def source_row(sources,path,blob,digest,raw,prior,md,key,quality):
    starts=md["commencement_metadata"];start=starts[0] if len(starts)==1 else None
    a=date.fromisoformat(raw["stated_start"]);b=date.fromisoformat(raw["stated_end"])
    if raw["scope"]!="whole":comparison="withheld_scoped_period";delta=None
    elif start is None:comparison="metadata_unknown";delta=None
    else:
        comparison=("effect_start_comparison_only" if raw["clause_kind"]=="effect_period"
                    else "explicit_commencement_comparison")
        delta=(date.fromisoformat(start)-a).days
    row={"source_path":path,"source_blob":blob,"source_sha256":digest,
         "instrument_key":key,"origin":"recovered_v64_deferred" if prior else "additional_grammar",
         "deferred_id":prior,"metadata_start":start,"publication_metadata":md["date"],
         "metadata_comparison":comparison,"metadata_difference_days":delta,
         "inclusive_stated_days":(b-a).days+1,"source_verification":quality,
         "operative_status":"not_inferred","legal_effect":"unresolved","legal_replay_eligible":False,**raw}
    row["id"]=sha256(canonical(row));return row

def scan(sources,baseline,evidence):
    prior=baseline["corpus_discovery"]
    controls={r["source_path"] for r in baseline["verified_order_observations"]}
    oldcounts,old=scan_corpus(sources,controls)
    require(old==prior and oldcounts==baseline["counts"]["discovery"],"v64 replay drift")
    require(len(old)==234 and oldcounts["unhandled_period_cues"]==116,"baseline denominators")
    known={(r["source_path"],r["line"]) for r in old}
    manifest={x["path"]:x for x in evidence["controls"]}
    require(len(manifest)==len(evidence["controls"]),"duplicate controls")
    rows=[];ledger=[];other_unresolved=[];scope_groups=[];seen_paths=set()
    for path in sorted(sources.blobs):
        if not path.startswith("subsidiary/") or not PATH.search(path):continue
        lines,blob,digest=sources.get(path)
        if not lines or not HEADER.match(lines[0]):continue
        local=[];cues={}
        for i,l in enumerate(lines):
            why=legacy_reason(l)
            if why:
                cue={"source_path":path,"source_blob":blob,"source_sha256":digest,"line":i+1,
                    "span":span(l,0,len(l)),"legacy_reason":why}
                cue["id"]=sha256(canonical(cue));cues[i+1]=cue
            if (path,i+1) in known:continue
            got=recover(lines,i)
            if got:local.append(got)
        accepted,rejected=paired(local)
        if rejected:
            for rr in rejected:
                other_unresolved.append({"source_path":path,"source_blob":blob,
                    "line":rr["source_parts"][0]["line"],"reason":"unpaired_or_ambiguous_scope"})
        if not cues and not accepted:continue
        mdpath=path.rsplit("/",1)[0]+"/README.md";readme=sources.get(mdpath)
        md=meta(readme[0],True) if readme else {"date":None,"commencement_metadata":[]}
        key=instrument_key(readme[0][0]) if readme and readme[0] else None
        control=manifest.get(path)
        quality="pinned_extraction_only"
        if control:
            require(blob==control["blob"] and readme is not None and readme[1]==control["metadata_blob"],"control blob drift")
            require(key==control["instrument_key"],"control key drift")
            quality=control["verification"]
            seen_paths.add(path)
        localrows=[]
        for rr in accepted:
            n=rr["source_parts"][0]["line"]
            p=cues.get(n)
            row=source_row(sources,path,blob,digest,rr,p["id"] if p else None,md,key,quality)
            localrows.append(row);rows.append(row)
        resolved={r["deferred_id"]:r["id"] for r in localrows if r["deferred_id"]}
        for cue in cues.values():
            cue["recovered_id"]=resolved.get(cue["id"])
            cue["disposition"]="recovered" if cue["recovered_id"] else "deferred"
            ledger.append(cue)
        if len(localrows)==2 and {r["scope"] for r in localrows}=={"except","named"}:
            x,y=sorted(localrows,key=lambda r:r["scope"])
            scope_groups.append({"source_path":path,"scope_address":x["scope_address"],
                "except_id":x["id"],"named_id":y["id"],"metadata_comparison":"withheld_scoped_period",
                "legal_replay_eligible":False})
        if control:
            require(len(localrows)==len(control["periods"]),"control period count")
            actual=sorted([r["scope"],r["stated_start"],r["stated_end"],r["metadata_difference_days"]] for r in localrows)
            require(actual==sorted(control["periods"]),"control period/delta drift "+path)
    require(seen_paths==set(manifest),"control coverage")
    require(len(ledger)==len({c["id"] for c in ledger})==116,"deferred conservation")
    require(len(rows)==len({r["id"] for r in rows}),"row uniqueness")
    require(not ({r["id"] for r in rows}&{r["id"] for r in old}),"old/new identity collision")
    recovered=sum(c["disposition"]=="recovered" for c in ledger)
    require(recovered==sum(r["origin"]=="recovered_v64_deferred" for r in rows),"recovery conservation")
    counts={"screened_v64_files":oldcounts["candidate_commencement_files_screened"],"preserved_v64_periods":234,
        "legacy_deferred":116,"legacy_recovered":recovered,"legacy_still_deferred":116-recovered,
        "additional_grammar_periods":sum(r["origin"]=="additional_grammar" for r in rows),
        "new_periods":len(rows),"whole_periods":sum(r["scope"]=="whole" for r in rows),
        "scoped_periods":sum(r["scope"]!="whole" for r in rows),"scoped_pairs":len(scope_groups),
        "unpaired_scope_rows":len(other_unresolved),
        "explicit_commencement_metadata_candidates":sum(r["metadata_comparison"]=="explicit_commencement_comparison" and r["metadata_difference_days"] not in (0,None) for r in rows),
        "effect_start_metadata_candidates":sum(r["metadata_comparison"]=="effect_start_comparison_only" and r["metadata_difference_days"] not in (0,None) for r in rows),
        "new_bilingual_gazette_verified_metadata_discrepancies":sum(r["source_verification"]=="bilingual_gazette_images_reviewed" and r["metadata_comparison"]=="explicit_commencement_comparison" and r["metadata_difference_days"] not in (0,None) for r in rows),
        "confirmed_legal_defects":0,"legal_replay_eligible":0}
    return counts,rows,ledger,scope_groups,other_unresolved

def lean_text(rows,ledger,groups):
    out=["-- Textual calendar intervals and conservation only.","namespace TemporalScopeV65",
         "def delta (a b : Int) : Int := b - a"]
    proof=[]
    for r in rows:
        a,b=(date.fromisoformat(r[k]).toordinal() for k in ("stated_start","stated_end"))
        name="p_"+r["id"];out.append(f"theorem {name} : ({b} : Nat) - {a} + 1 = {r['inclusive_stated_days']} := by decide")
        proof.append({"id":r["id"],"theorem":name,"predicate":"inclusive_stated_days"})
        if r["metadata_difference_days"] is not None:
            m=date.fromisoformat(r["metadata_start"]).toordinal();name="m_"+r["id"]
            out.append(f"theorem {name} : delta {a} {m} = ({r['metadata_difference_days']} : Int) := by decide")
            proof.append({"id":r["id"],"theorem":name,"predicate":"metadata_start_delta"})
    n=sum(r["disposition"]=="recovered" for r in ledger)
    out.append(f"theorem deferred_conservation : ({n} : Nat) + {len(ledger)-n} = 116 := by decide")
    out.append(f"theorem period_conservation : (234 : Nat) + {len(rows)} = {234+len(rows)} := by decide")
    out+=["end TemporalScopeV65",""]
    return "\n".join(out),proof

class Tests(unittest.TestCase):
    def test_variants(self):
        self.assertEqual(grammar("(2) These Regulations shall have effect for the period from 15 February 2015 to 31 December 2015.")[0],"effect_period")
        self.assertEqual(grammar("(2) This Order is deemed to have come into operation from 1 January 2024 and shall continue to be in operation for the period until 31 December 2024.")[0],"deemed_commencement")
        self.assertEqual(grammar("(2) This Order comes into operation on 1 January 2025 and shall continue to be in operation for the period until 31 December 2025.")[0],"express_commencement")
        self.assertEqual(grammar("1. This order may be cited as the Customs (Values) (Palm Kernel) (No. 6) Order 2013 and is deemed to have come into operation for the period from 1 June 2013 to 30 June 2013.")[0],"deemed_period")
    def test_join_spans_and_bounds(self):
        lines=["(2) This Order shall have effect for the period from 16 November 2013 to","","15 November 2018."]
        r=recover(lines,0)
        self.assertEqual(r["stated_end"],"2018-11-15")
        self.assertEqual(r["end_parts"],[{"line":3,"span":span(lines[2],0,16)}])
        self.assertIsNone(recover([lines[0],"(3) 15 November 2018."],0))
        self.assertIsNone(recover(["(2) This Order is deemed to have come into operation from 1 January 2024.","and shall continue to be in operation for the period until 31 December 2024."],0))
    def test_scope(self):
        lines=["(2) Except for subsubparagraph 3(a), this Order has effect for the period from 27 June 2023 to 11 December 2025.",
               "(3) Subsubparagraph 3(a) is deemed to have come into operation on 1 June 2022 and shall continue to be in operation until 11 December 2025."]
        a,b=[recover(lines,i) for i in range(2)]
        self.assertEqual(paired([a,b]),([a,b],[]))
        self.assertEqual(paired([a]),([],[a]))
        wrong=dict(b,scope_address="subsubparagraph 3(b)")
        self.assertEqual(paired([a,wrong]),([],[a,wrong]))
    def test_negative(self):
        self.assertIsNone(recover(["(2) This Order applies to a person for the period from 1 January 2024 to 31 December 2024."],0))
        self.assertIsNone(recover(["(2) This Order has effect for the period from 31 April 2024 to 31 December 2024."],0))
        self.assertIsNone(recover(["(2) This Order has effect for the period from 1 January 2025 to 31 December 2024."],0))
        self.assertIsNone(recover(["(2) This Order has effect for the period from 1 January 2024 to 31 December 2024, unless revoked earlier."],0))
        self.assertEqual(legacy_reason("(2) This Order has effect for the period from 1 January 2024 to 31 December 2024."),None)
        self.assertEqual(legacy_reason("(2) These Regulations have effect for the period from 1 January 2024 to 31 December 2024."),"legacy_unsupported_cue")

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    p.add_argument("--baseline",type=Path);p.add_argument("--output",type=Path);p.add_argument("--lean",type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.baseline,a.output,a.lean)),"missing inputs")
    sources=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw=a.baseline.read_bytes();manifest=EVIDENCE.read_bytes();d=json.loads(raw);m=json.loads(manifest)
    require(d["version"]=="v0.64" and d["corpus_revision"]==PIN and d["research_revision"]==rev,"baseline revision")
    require(m["version"]=="v0.65" and m["corpus_revision"]==PIN,"manifest revision")
    counts,rows,ledger,groups,other=scan(sources,d,m)
    lean,proof=lean_text(rows,ledger,groups)
    counts["generated_witnesses"]=len(proof)
    report={"version":"v0.65","corpus_revision":PIN,"research_revision":rev,
        "input_hashes":{"v64":sha256(raw),"manifest":sha256(manifest)},"counts":counts,
        "preserved_v64_period_ids":[r["id"] for r in d["corpus_discovery"]],
        "preserved_v64_verified_ids":[r["id"] for r in d["verified_order_observations"]],
        "preserved_v64_pair_ids":[r["id"] for r in d["paired_periods"]],
        "preserved_v62_ids":d["preserved_v62_ids"],"preserved_v50_ids":d["preserved_v50_ids"],
        "preserved_v63_event":d["preserved_v63_event"],
        "periods":rows,"deferred_ledger":ledger,"scoped_pairs":groups,"other_unresolved":other,
        "evidence":m,"proof_index":proof,"lean_sha256":sha256(lean.encode())}
    paths=[a.output.resolve(),a.lean.resolve()]
    require(len(set(paths))==2 and all(not x.exists() and x!=sources.root and sources.root not in x.parents for x in paths),"unsafe output")
    with paths[0].open("x",encoding="utf-8") as f:json.dump(report,f,indent=2,ensure_ascii=False);f.write("\n")
    with paths[1].open("x",encoding="utf-8") as f:f.write(lean)
    print(json.dumps({"counts":counts,"metadata_candidates":[{"path":r["source_path"],"instrument":r["instrument_key"],
        "stated":r["stated_start"],"metadata":r["metadata_start"],"delta":r["metadata_difference_days"],
        "comparison":r["metadata_comparison"],"verification":r["source_verification"]}
        for r in rows if r["metadata_difference_days"] not in (0,None)],
        "remaining_deferred":[{"path":c["source_path"],"line":c["line"],"reason":c["legacy_reason"]} for c in ledger if c["disposition"]=="deferred"],
        "report_sha256":sha256(paths[0].read_bytes())},indent=2))
if __name__=="__main__":main()
