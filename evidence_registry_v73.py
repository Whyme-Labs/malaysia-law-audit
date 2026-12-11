#!/usr/bin/env python3
"""v73: bounded registry of temporal and bilingual observations, v64–v72.

An observation can have multiple evidence links. It never becomes a legal
defect by counting links, by date arithmetic, or by a source review flag.
"""
from __future__ import annotations
import argparse
import json
import unittest
from collections import Counter
from datetime import date
from pathlib import Path
from reference_spans import ROOT,PIN,canonical,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id

VERSIONS=("v0.64","v0.65","v0.67","v0.69","v0.71","v0.72")
FELDA="A:79/2023"
EXPORT="A:491/2012"

def observation_link(release,row):
    require(row["id"]==exact_id(row),"source observation ID drift "+release)
    return {"release":release,"id":row["id"]}

def register(kind,instrument,path,blob,metadata_blob,links,level,source_evidence,details):
    require(bool(links) and len({(x["release"],x["id"]) for x in links})==len(links),"duplicate evidence link")
    row={"kind":kind,"instrument":instrument,"source_path":path,"source_blob":blob,
         "metadata_blob":metadata_blob,"links":links,"evidence_level":level,
         "source_evidence":source_evidence,"details":details,"legal_effect":"unresolved",
         "confirmed_legal_defect":False,"legal_replay_eligible":False}
    # Stable case ID separate from evidence-record ID. A scope group is not
    # deduplicated with a numeric date error on the same source path.
    row["case_id"]=sha256(canonical([kind,instrument,path]))
    row["id"]=exact_id(row)
    return row

def verify_pin(sources,row):
    _,blob,_=sources.get(row["source_path"])
    require(blob==row["source_blob"],"registry source pin drift")
    if row["metadata_blob"]:
        path=row["source_path"].rsplit("/",1)[0]+"/README.md"
        _,blob,_=sources.get(path)
        require(blob==row["metadata_blob"],"registry metadata pin drift")

def date_delta(a,b,n):
    require((date.fromisoformat(b)-date.fromisoformat(a)).days==n,"calendar delta drift")
    return {"stated_date":a,"metadata_date":b,"metadata_minus_stated_days":n}

def build(sources,docs):
    a,b,c,d,e,f=docs
    rows=[]
    # Earlier finite-period evidence. Preserve the distinction between
    # explicitly deemed commencement and a stated effect period.
    verified=[r for r in a["verified_order_observations"] if r["metadata_start_difference_days"]!=0]
    require(len(verified)==2,"v64 discrepancy denominator")
    manifest={x["key"]:x for x in a["evidence"]["orders"]}
    for r in verified:
        key=r["instrument_key"];m=manifest[key]
        require(r["source_verification"]["verification"]=="both_language_page_images_reviewed","v64 evidence drift")
        details=date_delta(r["stated_start"],r["metadata_start"],r["metadata_start_difference_days"])
        details.update(clause_kind=r["clause_kind"],stated_end=r["stated_end"])
        rows.append(register("finite_period_start_metadata_discrepancy",key,r["source_path"],r["source_blob"],
            m["readme_blob"],[observation_link("v0.64",r)],"bilingual_gazette_page_images",
            [r["source_verification"]],details))
    v65={r["id"]:r for r in b["periods"]}
    controls={x["instrument_key"]:x for x in b["evidence"]["controls"]}
    require(len(c["commencement_review_overlay"])==4,"v67 discrepancy denominator")
    for r in c["commencement_review_overlay"]:
        key=r["instrument_key"];prior=v65[r["prior_period_id"]]
        require(prior["source_path"]==r["source_path"] and prior["source_blob"]==r["source_blob"],"v65-v67 binding")
        refs=[];level="pinned_extraction_only"
        if r["source_verification"]=="bilingual_gazette_images_reviewed":
            level="bilingual_gazette_page_images"
            if r.get("source_url"):
                refs=[{"url":r["source_url"],"pages":r["source_pages"]}]
            else:
                control=controls[key]
                require(control["verification"]=="bilingual_gazette_images_reviewed","control evidence drift")
                refs=[{"url":control["source_url"],"pages":control["source_pages"]}]
        details=date_delta(r["stated_start"],r["metadata_start"],r["metadata_delta_days"])
        details.update(clause_kind=prior["clause_kind"],stated_end=r["stated_end"])
        rows.append(register("commencement_metadata_discrepancy",key,r["source_path"],r["source_blob"],r["metadata_blob"],
            [observation_link("v0.65",prior),observation_link("v0.67",r)],level,refs,details))
    v69={r["id"]:r for r in d["rows"]}
    require(len(v69)==6244,"v69 row inventory")
    reviewed={r["kind"]:r for r in e["source_review"]}
    require(set(reviewed)=={"commencement_metadata_discrepancy","bilingual_label_sequence_candidate","bilingual_trade_direction_discrepancy"},"v71 review inventory")
    rationale={r["instrument"]:r for r in e["rationale_review"]}
    require(set(rationale)=={EXPORT,FELDA},"v69 rationale inventory")
    for key,r in rationale.items():
        prior=v69[r["prior_id"]]
        require(prior["source_path"]==r["path"] and prior["source_blob"]==r["source_blob"] and prior["metadata_blob"]==r["metadata_blob"],"rationale pin binding")
        details=date_delta(r["date"],r["metadata_date"],r["diagnostics"]["date_delta_days"])
        details["default_rationale"]=r["diagnostics"]["default_rationale"]
        links=[observation_link("v0.69",prior)]
        refs=[];level="pinned_extraction_only";kind="default_rationale_only_discrepancy"
        if key==EXPORT:
            rev=reviewed["commencement_metadata_discrepancy"]
            require(rev["prior_id"]==prior["id"],"Customs review binding")
            require(rev["page_image_review"]["verification"]=="bilingual_gazette_images_reviewed_on_government_mirror","Customs image review missing")
            refs=[rev["primary_source"],rev["page_image_review"],rev["secondary_source"]]
            level="bilingual_gazette_page_images"
            links.append(observation_link("v0.71",rev));kind="commencement_metadata_discrepancy"
        else:
            require(details["metadata_minus_stated_days"]==0,"rationale-only case drift")
            details["publication_catalogue_corroboration_only"]="Parliament ST 160/2023; publication 2023-03-30, no independent commencement text"
        rows.append(register(kind,key,r["path"],r["source_blob"],r["metadata_blob"],links,level,refs,details))
    for kind in ("bilingual_label_sequence_candidate","bilingual_trade_direction_discrepancy"):
        r=reviewed[kind]
        require(r["page_image_review"]["verification"]=="bilingual_gazette_images_reviewed_on_government_mirror","missing bilingual image review")
        details=({"english_labels":[x["label"] for x in r["english_extracted_labels"]],
                  "malay_labels":r["malay_hosted_indexed_labels"]} if kind=="bilingual_label_sequence_candidate" else
                 {"english_direction":r["normalized_english_direction"],"malay_direction":r["normalized_malay_direction"]})
        rows.append(register(kind,EXPORT,r["source_path"],r["source_blob"],None,[observation_link("v0.71",r)],
            "bilingual_gazette_page_images",[r["page_image_review"]],details))
    for r in f["partitions"]:
        prior=v69[r["prior_id"]]
        require(prior["source_path"]==r["source_path"] and prior["source_blob"]==r["source_blob"],"scope source binding")
        level="bilingual_gazette_page_images" if r["source_verification"]=="bilingual_gazette_images_reviewed" else "pinned_extraction_only"
        details={"complement_date":r["clauses"][0]["start"],"metadata_date":r["metadata_start"],
                 "complement_date_matches_metadata":r["complement_date_matches_metadata"],
                 "metadata_comparison":r["metadata_comparison"],
                 "scope_partition":[{k:x[k] for k in ("scope","address_kind","addresses","temporal_kind","start","end")} for x in r["clauses"]]}
        rows.append(register("scope_information_omitted_by_scalar_metadata",r["instrument_key"],r["source_path"],
            r["source_blob"],r["metadata_blob"],[observation_link("v0.69",prior),observation_link("v0.72",r)],
            level,[r["source_review"]] if r["source_review"] else [],details))
    require(len(rows)==len({r["id"] for r in rows})==len({r["case_id"] for r in rows}),"duplicate registry case")
    for r in rows:verify_pin(sources,r)
    counts={"cases":len(rows),"kind_counts":dict(Counter(r["kind"] for r in rows)),
            "evidence_level_counts":dict(Counter(r["evidence_level"] for r in rows)),
            "source_reviewed_date_discrepancies":sum(r["evidence_level"]=="bilingual_gazette_page_images" and
                r["details"].get("metadata_minus_stated_days") not in (None,0) for r in rows),
            "source_reviewed_bilingual_text_discrepancies":sum(r["kind"].startswith("bilingual_") for r in rows),
            "scope_information_cases":sum(r["kind"]=="scope_information_omitted_by_scalar_metadata" for r in rows),
            "confirmed_legal_defects":0,"legal_replay_eligible":0}
    require(counts["source_reviewed_date_discrepancies"]==6,"source-reviewed date count")
    require(counts["source_reviewed_bilingual_text_discrepancies"]==2,"bilingual count")
    return counts,rows

def lean_text(counts):
    parts=list(counts["kind_counts"].values());levels=list(counts["evidence_level_counts"].values())
    total=counts["cases"]
    eq=lambda vals:f"({vals[0]} : Nat)"+"".join(" + "+str(n) for n in vals[1:])+f" = {total}"
    return "\n".join(["namespace EvidenceRegistryV73",
        "inductive ReviewLevel where | pinned | bilingualImages deriving DecidableEq",
        "def legalReplayAllowed (_ : ReviewLevel) : Bool := false",
        "theorem pinned_excluded : legalReplayAllowed .pinned = false := by rfl",
        "theorem images_not_legal_proof : legalReplayAllowed .bilingualImages = false := by rfl",
        "theorem kind_conservation : "+eq(parts)+" := by decide",
        "theorem evidence_conservation : "+eq(levels)+" := by decide",
        "end EvidenceRegistryV73",""])

class Tests(unittest.TestCase):
    def test_case_identity(self):
        link=[{"release":"v0.69","id":"x"}]
        a=register("date","A:1/2024","a","b",None,link,"pinned_extraction_only",[],{"date":1})
        b=register("date","A:1/2024","a","b",None,link,"bilingual_gazette_page_images",[],{"date":1})
        c=register("scope","A:1/2024","a","b",None,link,"pinned_extraction_only",[],{})
        self.assertEqual(a["case_id"],b["case_id"])
        self.assertNotEqual(a["id"],b["id"])
        self.assertNotEqual(a["case_id"],c["case_id"])
        self.assertFalse(b["legal_replay_eligible"])
        with self.assertRaises(ValueError):register("date","A:1/2024","a","b",None,link+link,"pinned_extraction_only",[],{})
    def test_delta(self):
        self.assertEqual(date_delta("2013-03-01","2013-01-01",-59)["metadata_minus_stated_days"],-59)
        with self.assertRaises(ValueError):date_delta("2013-03-01","2013-01-01",59)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus",nargs="?",type=Path)
    for v in (64,65,67,69,71,72):p.add_argument("--v"+str(v),type=Path)
    p.add_argument("--output",type=Path);p.add_argument("--lean",type=Path);p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    inputs=[a.v64,a.v65,a.v67,a.v69,a.v71,a.v72]
    require(all((a.corpus,*inputs,a.output,a.lean)),"missing inputs")
    sources=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw=[x.read_bytes() for x in inputs];docs=[json.loads(x) for x in raw];h=[sha256(x) for x in raw]
    for d,v in zip(docs,VERSIONS):
        require(d["version"]==v and d["corpus_revision"]==PIN and d["research_revision"]==rev,"revision drift "+v)
    require(docs[1]["input_hashes"]["v64"]==h[0] and docs[2]["v65_sha256"]==h[1] and
        docs[3]["prior_sha256"]=={"v64":h[0],"v65":h[1],"v67":h[2]} and
        docs[4]["prior_sha256"]==h[3] and docs[5]["v69_sha256"]==h[3],"report input hash chain")
    counts,rows=build(sources,docs);lean=lean_text(counts)
    report={"version":"v0.73","corpus_revision":PIN,"research_revision":rev,
        "input_hashes":dict(zip(VERSIONS,h)),"counts":counts,"cases":rows,"lean_sha256":sha256(lean.encode()),
        "scope":"Only temporal/Customs bilingual findings selected from v64–v72, not a national legal defect census."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=sources.root and sources.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,indent=2,ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(lean)
    print(json.dumps({"counts":counts,"cases":[{"instrument":r["instrument"],"kind":r["kind"],"level":r["evidence_level"],"case_id":r["case_id"]} for r in rows],
        "report_sha256":sha256(out[0].read_bytes())},indent=2))

if __name__=="__main__":
    main()
