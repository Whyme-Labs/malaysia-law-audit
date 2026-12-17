#!/usr/bin/env python3
"""v0.66 residual effect periods; v0.67 source-qualified commencement overlay.

No operative status, inclusive legal endpoint or statutory defect is inferred.
The same-year abbreviated date is a conditional reading, not an explicit date.
"""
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
from finite_exemption_v64 import parse_date
from temporal_scope_v65 import legacy_reason,HEADER,PATH

FULL=r"\d{1,2}\s+[A-Za-z]+\s+\d{4}"
SHORT=r"\d{1,2}\s+[A-Za-z]+"
PREFIX=r"\(2\)\s+This Order\s+(?P<verb>has|have|is deemed to have)\s+effect for the period from\s+"
EXPLICIT=re.compile(PREFIX+r"(?P<start>"+FULL+r")\s+(?P<separator>until)\s+(?P<end>"+FULL+r")\.",re.I)
SHARED=re.compile(PREFIX+r"(?P<start>"+SHORT+r")\s+(?P<separator>to|until)\s+(?P<end>"+FULL+r")\.",re.I)
CONTROLS={
"A:174/2011":("250311fd712ba9d5faf4235aa4553e235e64519d","2011-05-27","2011-06-02","conditional_shared_year"),
"A:96/2017":("9c4550fee01e32cecfac286355a3ed0335a5e6b0","2017-04-01","2017-12-31","effect"),
"A:155/2017":("0bcea080093a2ce6abcf1fb7297e08adb0b21653","2017-04-14","2020-04-13","deemed_effect"),
"A:365/2019":("ce69a0f4ed51c0727f1bfa92622a8cdf73437d75","2020-01-01","2020-12-31","effect"),
"A:498/2021":("d2ac773b908caecc1305a0f7d0964d7e90ae210d","2022-01-01","2022-03-31","effect_agreement_anomaly"),
"A:225/2023":("68943e3e374ccb2bbaff2a1750e447b7c98d4430","2023-07-27","2028-07-26","effect"),
"A:353/2025":("1acea4465e0e0db27267f959278edeaf63fc5138","2024-09-01","2034-12-31","effect"),
"A:354/2025":("ab40324c39f4b3191a543063fdfd3b4b4d66b6d1","2024-09-01","2034-12-31","effect"),
"A:13/2026":("78aa278312d3daa8449ebf1662ede432e49be73c","2026-01-15","2026-12-31","effect"),
"A:271/2026":("face7a71c4eaa1e9e3f5e3409fc67228ba132375","2025-01-01","2034-12-31","effect"),
"A:272/2026":("d75c34307bf8ab3c0ff0ea0acde9455056a1eadf","2025-01-01","2034-12-31","effect"),
"A:273/2026":("4b4bc8a4d8867170a3d0a0a72122135b571fd8bd","2025-01-01","2034-12-31","effect"),
"A:274/2026":("c11e2f48fac5d1ab35becc33ed4a82160989e0c1","2025-01-01","2034-12-31","effect"),
}
EVIDENCE={
"A:277/2020":{
 "source_blob":"d5b82c82c8b08eda3b557981c341591809202e3c",
 "metadata_blob":"a8be8c19ada1168880e56308fa3b2ff027ce0307",
 "start":"2020-01-01","end":"2021-12-31","publication":"2020-09-24","metadata":"2020-09-25","delta":268,
 "url":"https://lom.agc.gov.my/ilims/upload/portal/akta/outputp/pua_20200924_PUA277.pdf",
 "pages":[1,2,3]},
"A:121/2026":{
 "source_blob":"fa9470042e605f5c10200fc0d4deb26c7ab2ffd8",
 "metadata_blob":"1b5207a31e02271a55d48fcde2fa074934256ce1",
 "start":"2026-01-01","end":"2026-12-31","publication":"2026-03-09","metadata":"2026-03-10","delta":68,
 "url":"https://lom.agc.gov.my/ilims/upload/portal/akta/outputp/3405308/PUA%20121_2026.pdf",
 "pages":[1,2,3]}
}

def id_for(row):
    return sha256(canonical(row))

def validate_id(row,excluded=()):
    require(row["id"]==id_for({k:v for k,v in row.items() if k!="id" and k not in excluded}),"observation ID drift")

def parse_effect(line):
    # Narrowly restrict to the residual whole-order clause. No cross-line or scoped guesses.
    offset=len(line)-len(line.lstrip());t=line.strip()
    m=EXPLICIT.fullmatch(t)
    conditional=False
    if not m:
        m=SHARED.fullmatch(t)
        conditional=True
    if not m:return None
    try:
        b=parse_date(m["end"])
        a=parse_date(m["start"]+(" "+str(b.year) if conditional else ""))
    except ValueError:return None
    if a>b:return None  # never infer a previous year
    verb=" ".join(m["verb"].lower().split())
    kind=("conditional_shared_year" if conditional else
          {"has":"effect","have":"effect_agreement_anomaly","is deemed to have":"deemed_effect"}[verb])
    return {"kind":kind,"scope":"whole_order_effect_only","start":a.isoformat(),"end":b.isoformat(),
            "start_year_basis":"conditional_same_as_end_year" if conditional else "explicit",
            "disposition":"conditional_reading_unresolved" if conditional else "explicit_textual_period",
            "verb_span":span(line,offset+m.start("verb"),offset+m.end("verb")),
            "start_span":span(line,offset+m.start("start"),offset+m.end("start")),
            "end_span":span(line,offset+m.start("end"),offset+m.end("end")),
            "calendar_days_if_both_endpoints_included":(b-a).days+1,
            "commencement_comparison":"withheld_effect_not_commencement",
            "source_verification":"pinned_extraction_only",
            "legal_effect":"unresolved","legal_replay_eligible":False}

def get_meta(sources,path):
    p=path.rsplit("/",1)[0]+"/README.md"
    item=sources.get(p)
    require(item is not None,"missing README "+p)
    lines,blob,digest=item
    return lines,blob,digest,meta(lines,True),instrument_key(lines[0])

def check_source(sources,row):
    lines,blob,digest=sources.get(row["source_path"])
    require(blob==row["source_blob"] and digest==row["source_sha256"],"pinned source drift")
    return lines

def reconcile(sources,prior):
    periods=prior["periods"];ledger=prior["deferred_ledger"]
    require(len(periods)==len({r["id"] for r in periods})==275,"v65 periods")
    require(len(ledger)==len({r["id"] for r in ledger})==116,"v65 cues")
    require(len(prior["preserved_v64_period_ids"])==len(set(prior["preserved_v64_period_ids"]))==234,"v64 period IDs")
    by_id={r["id"]:r for r in periods}
    for r in periods:
        validate_id(r)
    for cue in ledger:
        validate_id(cue,("recovered_id","disposition"))
        lines=check_source(sources,cue);n=cue["line"]
        require(0<n<=len(lines),"invalid line")
        raw=lines[n-1]
        require(cue["span"]==span(raw,0,len(raw)) and legacy_reason(raw)==cue["legacy_reason"],"cue replay drift")
        if cue["disposition"]=="recovered":
            r=by_id.get(cue["recovered_id"])
            require(r is not None and r["deferred_id"]==cue["id"],"recovery link drift")
        else:
            require(cue["disposition"]=="deferred" and cue["recovered_id"] is None,"unknown disposition")
    recovered=[r for r in ledger if r["disposition"]=="recovered"]
    remaining=[r for r in ledger if r["disposition"]=="deferred"]
    require(len(recovered)==103 and len(remaining)==13,"v65 denominator drift")
    rows=[];seen=set()
    for cue in remaining:
        path=cue["source_path"];lines=check_source(sources,cue)
        require(PATH.search(path) and HEADER.match(lines[0]),"unexpected source context")
        _,mdblob,_,md,key=get_meta(sources,path)
        require(key in CONTROLS and key not in seen,"unexpected residual instrument")
        seen.add(key)
        parsed=parse_effect(lines[cue["line"]-1])
        require(parsed is not None,"residual grammar failure "+path)
        require((cue["source_blob"],parsed["start"],parsed["end"],parsed["kind"])==CONTROLS[key],"residual control drift "+key)
        row={"prior_cue_id":cue["id"],"source_path":path,"source_blob":cue["source_blob"],
             "source_sha256":cue["source_sha256"],"line":cue["line"],"clause_span":cue["span"],
             "instrument_key":key,"metadata_blob":mdblob,"metadata_start_observations":md["commencement_metadata"],
             **parsed}
        row["id"]=id_for(row);rows.append(row)
    require(seen==set(CONTROLS),"missing controls")
    require(len({r["id"] for r in rows})==13,"new IDs not unique")
    require(not (set(by_id)&{r["id"] for r in rows}),"ID collision")
    require(Counter(r["disposition"] for r in rows)=={"explicit_textual_period":12,"conditional_reading_unresolved":1},"disposition counts")
    return rows

def evidence_overlay(sources,prior):
    candidates=[r for r in prior["periods"] if r["metadata_comparison"]=="explicit_commencement_comparison"
                and r["metadata_difference_days"] not in (0,None)]
    require(len(candidates)==4 and {r["instrument_key"] for r in candidates}==
            {"A:171/2013","A:277/2020","A:93/2024","A:121/2026"},"mismatch denominator drift")
    rows=[]
    for r in candidates:
        key=r["instrument_key"];path=r["source_path"]
        check_source(sources,r)
        lines,blob,digest,md,actual=get_meta(sources,path)
        require(actual==key and r["scope"]=="whole" and md["commencement_metadata"]==[r["metadata_start"]],"metadata replay drift")
        row={"prior_period_id":r["id"],"source_path":path,"source_blob":r["source_blob"],
             "metadata_blob":blob,"metadata_sha256":digest,"instrument_key":key,
             "stated_start":r["stated_start"],"stated_end":r["stated_end"],
             "metadata_start":r["metadata_start"],"publication_metadata":r["publication_metadata"],
             "metadata_delta_days":r["metadata_difference_days"],"prior_verification":r["source_verification"],
             "source_verification":r["source_verification"],"legal_effect":"unresolved",
             "legal_replay_eligible":False}
        if key in EVIDENCE:
            e=EVIDENCE[key]
            require((r["source_blob"],blob,r["stated_start"],r["stated_end"],r["metadata_start"],r["metadata_difference_days"])==
                    (e["source_blob"],e["metadata_blob"],e["start"],e["end"],e["metadata"],e["delta"]),"source review drift")
            require(r["publication_metadata"]==e["publication"],"publication drift")
            # Observe the metadata's stated rationale; don't infer a general legal rule.
            require(any("the day after its publication in the Gazette; it names no other day" in l for l in lines),"default rationale absent")
            pub=date.fromisoformat(e["publication"]);m=date.fromisoformat(e["metadata"]);a=date.fromisoformat(e["start"])
            require((m-pub).days==1 and (m-a).days==e["delta"],"calendar discrepancy drift")
            row.update(source_verification="bilingual_gazette_images_reviewed",review_date="2026-12-11",
                source_url=e["url"],source_pages=e["pages"],publication_to_metadata_days=1,
                explicit_start_to_publication_days=(pub-a).days,
                finding="corpus_default_rationale_contradicted_by_explicit_deemed_commencement",
                source_authentication="hosted_gazette_images_not_authenticated_printed_copy")
        elif key=="A:93/2024":
            require(r["source_verification"]=="bilingual_gazette_images_reviewed","v65 reviewed control drift")
            row["finding"]="preserve_previous_source_review"
        else:
            row["finding"]="independent_original_source_review_pending"
        row["id"]=id_for(row);rows.append(row)
    require(len({r["id"] for r in rows})==4,"overlay ID collision")
    return rows

def lean_text(rows,overlays):
    out=["-- Finite calendar and typed exclusion witnesses; no legal interpretation.",
         "namespace PeriodClosureV66V67",
         "inductive ClaimKind where | effect | deemedEffect | conditionalEffect | explicitCommencement",
         "def allowsCommencementComparison : ClaimKind → Bool",
         "  | .explicitCommencement => true",
         "  | _ => false",
         "theorem effect_excluded : allowsCommencementComparison .effect = false := by rfl",
         "theorem deemed_effect_excluded : allowsCommencementComparison .deemedEffect = false := by rfl",
         "theorem conditional_effect_excluded : allowsCommencementComparison .conditionalEffect = false := by rfl",
         "theorem residual_conservation : (12 : Nat) + 1 = 13 := by decide",
         "theorem cue_conservation : (103 : Nat) + 12 + 1 = 116 := by decide",
         "theorem explicit_period_inventory : (234 : Nat) + 275 + 12 = 521 := by decide",
         "theorem candidate_review_conservation : (1 : Nat) + 2 + 1 = 4 := by decide"]
    proof=[]
    for r in rows:
        a,b=(date.fromisoformat(r[k]).toordinal() for k in ("start","end"))
        name="p_"+r["id"];n=r["calendar_days_if_both_endpoints_included"]
        out.append(f"theorem {name} : ({b} : Nat) - {a} + 1 = {n} := by decide")
        proof.append({"id":r["id"],"theorem":name,"predicate":"conditional_calendar_arithmetic_only" if r["kind"]=="conditional_shared_year" else "calendar_arithmetic_only"})
    for r in overlays:
        a,m=(date.fromisoformat(r[k]).toordinal() for k in ("stated_start","metadata_start"))
        name="m_"+r["id"]
        out.append(f"theorem {name} : ({m} : Int) - {a} = ({r['metadata_delta_days']} : Int) := by decide")
        proof.append({"id":r["id"],"theorem":name,"predicate":"stated_metadata_date_difference"})
        if r.get("publication_to_metadata_days")==1:
            p=date.fromisoformat(r["publication_metadata"]).toordinal();name="d_"+r["id"]
            out.append(f"theorem {name} : ({m} : Int) - {p} = 1 := by decide")
            proof.append({"id":r["id"],"theorem":name,"predicate":"publication_plus_one_diagnostic"})
    out+=["end PeriodClosureV66V67",""]
    return "\n".join(out),proof

class Tests(unittest.TestCase):
    def test_explicit(self):
        r=parse_effect("(2) This Order has effect for the period from 1 April 2017 until 31 December 2017.")
        self.assertEqual((r["kind"],r["start"],r["end"]),("effect","2017-04-01","2017-12-31"))
        self.assertEqual(r["commencement_comparison"],"withheld_effect_not_commencement")
        self.assertFalse(r["legal_replay_eligible"])
    def test_deemed_and_grammar(self):
        self.assertEqual(parse_effect("(2) This Order is deemed to have effect for the period from 14 April 2017 until 13 April 2020.")["kind"],"deemed_effect")
        self.assertEqual(parse_effect("(2) This Order have effect for the period from 1 January 2022 until 31 March 2022.")["kind"],"effect_agreement_anomaly")
    def test_short_year(self):
        r=parse_effect("(2) This Order has effect for the period from 27 May to 2 June 2011.")
        self.assertEqual((r["start"],r["end"],r["disposition"]),("2011-05-27","2011-06-02","conditional_reading_unresolved"))
        self.assertEqual(r["calendar_days_if_both_endpoints_included"],7)
        self.assertIsNone(parse_effect("(2) This Order has effect for the period from 27 December to 2 January 2011."))
    def test_negative(self):
        for s in [
          "(2) This Order has effect for the period from 31 April 2024 until 31 December 2024.",
          "(2) This Order has effect for the period from 1 January 2025 until 31 December 2024.",
          "(2) This Order has effect for the period from 1 January 2024 until 31 December 2024, unless revoked.",
          "(2) Except for paragraph 3, this Order has effect for the period from 1 January 2024 until 31 December 2024.",
          "(2) This Order comes into operation from 1 January 2024 until 31 December 2024.",
          "(3) This Order has effect for the period from 1 January 2024 until 31 December 2024.",
          "(2) This Order has effect for the period from 1 January 2024 to 31 December 2024."]:
            self.assertIsNone(parse_effect(s),s)
    def test_leap_and_id(self):
        r=parse_effect("(2) This Order has effect for the period from 28 February 2024 until 1 March 2024.")
        self.assertEqual(r["calendar_days_if_both_endpoints_included"],3)
        row={"a":1};row["id"]=id_for(row);validate_id(row)
        row["a"]=2
        with self.assertRaises(ValueError):validate_id(row)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus",nargs="?",type=Path);p.add_argument("--prior",type=Path)
    p.add_argument("--output",type=Path);p.add_argument("--lean",type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.prior,a.output,a.lean)),"missing inputs")
    sources=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw=a.prior.read_bytes();prior=json.loads(raw)
    require(prior["version"]=="v0.65" and prior["corpus_revision"]==PIN and prior["research_revision"]==rev,"baseline revision mismatch")
    rows=reconcile(sources,prior);overlays=evidence_overlay(sources,prior)
    lean,proof=lean_text(rows,overlays)
    counts={"v64_periods_preserved":234,"v65_periods_preserved":275,"v65_cues_preserved":116,
            "previously_recovered":103,"additional_explicit_periods":12,"conditional_readings":1,
            "explicit_period_inventory":521,"legacy_cues_with_explicit_recovery":115,
            "legacy_cues_still_semantically_unresolved":1,"v65_unpaired_scope_rows_untouched":len(prior["other_unresolved"]),
            "explicit_commencement_candidates_reviewed":len(overlays),"new_bilingual_image_reviews":2,
            "source_reviewed_commencement_candidates":sum(r["source_verification"]=="bilingual_gazette_images_reviewed" for r in overlays),
            "pending_original_source_review":1,"generated_observation_witnesses":len(proof),
            "confirmed_legal_defects":0,"legal_replay_eligible":0}
    report={"version":"v0.67","corpus_revision":PIN,"research_revision":rev,
            "v65_sha256":sha256(raw),"counts":counts,
            "preserved_v65_period_ids":[r["id"] for r in prior["periods"]],
            "preserved_v65_cue_ids":[r["id"] for r in prior["deferred_ledger"]],
            "preserved_v64_period_ids":prior["preserved_v64_period_ids"],
            "preserved_v64_verified_ids":prior["preserved_v64_verified_ids"],
            "preserved_v64_pair_ids":prior["preserved_v64_pair_ids"],
            "preserved_v62_ids":prior["preserved_v62_ids"],"preserved_v50_ids":prior["preserved_v50_ids"],
            "preserved_v63_event":prior["preserved_v63_event"],
            "preserved_v65_scope_pairs":prior["scoped_pairs"],
            "preserved_v65_other_unresolved":prior["other_unresolved"],
            "residual_dispositions":rows,"commencement_review_overlay":overlays,
            "proof_index":proof,"lean_sha256":sha256(lean.encode())}
    paths=[a.output.resolve(),a.lean.resolve()]
    require(len(set(paths))==2 and all(not x.exists() and x!=sources.root and sources.root not in x.parents for x in paths),"unsafe output")
    with paths[0].open("x",encoding="utf-8") as f:json.dump(report,f,indent=2,ensure_ascii=False);f.write("\n")
    with paths[1].open("x",encoding="utf-8") as f:f.write(lean)
    print(json.dumps({"counts":counts,"residuals":[{"instrument":r["instrument_key"],"kind":r["kind"],"start":r["start"],"end":r["end"],"disposition":r["disposition"]} for r in rows],
          "review_overlay":[{"instrument":r["instrument_key"],"delta":r["metadata_delta_days"],"finding":r["finding"]} for r in overlays],
          "report_sha256":sha256(paths[0].read_bytes())},indent=2))
if __name__=="__main__":main()
