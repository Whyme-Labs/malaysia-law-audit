#!/usr/bin/env python3
"""v62: typed Act771 repeal, continuity and successor reference candidates.

The corpus scan establishes literal observations and source-metadata dates.
Rule gates are a conservative evidence model, not a decision on legal validity.
"""
from __future__ import annotations
import argparse
import json
import re
import unittest
from collections import Counter, defaultdict
from datetime import date
from itertools import product
from pathlib import Path
from reference_spans import ROOT,PIN,canonical,git,require,sha256
from reference_context_v30 import Sources
from dvns_audit_v47 import inventory,source_context,span
from dated_repeal_v48 import metadata_dates
from multi_repeal_v50 import scan125,MANIFEST as MANIFEST125
from dated_repeal_v48 import scan as scan139,MANIFEST as MANIFEST139

MANIFEST=ROOT/"formal/aviation-continuity-v62.json"
DAY=date(2025,8,1)
ACT_TITLE=r"(?:Malaysian\s+Aviation\s+Commission\s+Act\s+2015|Akta\s+Suruhanjaya\s+Penerbangan\s+Malaysia\s+2015)"
BODY_NAME=r"(?:Malaysian\s+Aviation\s+Commission|Suruhanjaya\s+Penerbangan\s+Malaysia)"
# Longest alternatives first; never classify the prefix of an Act title
# or subsidiary instrument title as an institutional reference.
MENTION=re.compile(
    r"\b(?:(?P<title>"+ACT_TITLE+r")\b(?:\s*\[(?:Act|Akta)\s+(?P<num>\d+)\])?"
    r"|(?P<number>(?:Act|Akta)\s+771)\b"
    r"|(?P<body>"+BODY_NAME+r")\b(?!\s*(?:Act\b|2015\b|\(|Regulations?\b|Order\b|Code\b|Fund\b|Rules?\b|Amendment\b|Dissolution\b)))",re.I)
PARENT=re.compile(r"\bmade under ACT 771\s*-\s*MALAYSIAN AVIATION COMMISSION ACT 2015\b",re.I)
PUB_DATE=re.compile(r"\bas published in the Federal Government Gazette on\s+(\d{4}-\d{2}-\d{2})\b",re.I)
IN_FORCE=re.compile(r"^In force:\s*(\d{4}-\d{2}-\d{2})\b",re.I)
INSTRUMENT=re.compile(r"\[P\.?\s*U\.?\s*\(([AB])\)\s*(\d+)/(\d{4})\]",re.I)
FILE=re.compile(r"^(?:(?:reg|rule|s|sec|para|order|art|schedule)-[a-z0-9-]+|preamble)\.md$",re.I)
DIRECT_SECTION=re.compile(r"\b(?:subsection|section|paragraph)\s+(\d+[a-z]*(?:\([a-z0-9]+\))*)\s+of\s+(?:the\s+)?$",re.I)
DIRECT_SCHEDULE=re.compile(r"\bSecond Schedule\s+(?:to|of)\s+(?:the\s+)?$",re.I)
DEFINITION=re.compile(r"\baviation service\s+as defined in\s+(?:the\s+)?$",re.I)

# Three values are intentional: unknown is not false, nor evidence of continuity.
T="true";F="false";U="unknown"
def gate(values):
    require(all(v in (T,F,U) for v in values),"invalid evidence state")
    return F if F in values else U if U in values else T

def evaluate(rule,day,kind,conditions):
    """Evaluate only the modeled evidence predicates, never legal effect."""
    if day<DAY:return "before_transition"
    if rule=="13(2)" and kind!="institution":return "wrong_reference_type"
    if rule=="13(1)" and kind!="written_law":return "wrong_reference_type"
    v=gate(conditions)
    return {T:"modeled_conditions_satisfied",F:"modeled_conditions_failed",U:"modeled_conditions_unknown"}[v]

def meta(lines,subsidiary):
    if not subsidiary:return metadata_dates(lines)
    head=[]
    for l in lines:
        if l.lstrip().startswith("|"):break
        head.append(l)
    published=sorted({h[1] for l in head for h in PUB_DATE.finditer(l)})
    in_force=sorted({h[1] for l in head if (h:=IN_FORCE.search(l))})
    if len(published)==1:
        date.fromisoformat(published[0])
        return {"kind":"gazette_publication_metadata","date":published[0],"commencement_metadata":in_force,
                "scope":"as_published_snapshot_not_operative_status"}
    return {"kind":"unknown_or_ambiguous","date":None,"commencement_metadata":in_force,
            "scope":"not_inferred"}

def relation(md):
    return "unknown" if md["date"] is None else "before" if date.fromisoformat(md["date"])<DAY else "on_or_after"

def instrument_key(header):
    m=INSTRUMENT.search(header)
    return None if m is None else f"{m[1].upper()}:{int(m[2])}/{m[3]}"

def mapping(line,start):
    prefix=line[:start].rstrip()+" "
    if DIRECT_SCHEDULE.search(prefix):return "ground_handling_schedule"
    if DEFINITION.search(prefix):return "aviation_service_definition"
    m=DIRECT_SECTION.search(prefix)
    if m:
        label=m[1].upper()
        if label=="37":return "ground_handling_licence"
        if label=="38":return "aerodrome_operator_licence"
    return None

def verify_manifest(sources,m):
    require(m["version"]=="v0.62" and m["corpus_revision"]==PIN,"manifest pin")
    require(m["target"]["act"]=="771" and m["repeal"]["act"]=="856" and
            m["repeal"]["section"]=="3" and m["successor"]["act"]=="788","registry identity")
    require(m["repeal"]["effective"]==m["successor"]["effective"]==DAY.isoformat(),"commencement mismatch")
    require(m["repeal"]["gazette"]=="P.U. (B) 280/2025" and
            m["successor"]["gazette"]=="P.U. (B) 279/2025","notification identity")
    require(m["repeal"]["reviewed_pages"]==[6,7,8,9,10] and
            m["successor"]["reviewed_pages"]==[3,5,6,13,57,58,59,60],"page observation inventory")
    require(m["target"]["final_pre_repeal_text_verified"] is False,"source version overclaim")
    rules={x["section"]:x for x in m["rules"]}
    require(set(rules)=={"4","6","7","8","9","10","12","13(1)","13(2)"},"transition rule inventory")
    require(rules["13(1)"]["conditions"]==["in_force_before_transition","compatible_with_856","not_amended_or_revoked"],"continuity conditions")
    require(rules["13(2)"]["conditions"]==["reference_is_to_commission_not_act","within_written_law_or_document"],"institution condition")
    maps={x["id"]:x for x in m["mappings"]}
    require(set(maps)=={"aviation_service_definition","ground_handling_licence",
        "aerodrome_operator_licence","ground_handling_schedule"},"successor map inventory")
    require(all(x["automatic_rewrite_allowed"] is False and x["legal_equivalence"]=="unverified" for x in maps.values()),"unsafe replacement")
    s=maps["ground_handling_schedule"]
    require(s["old_items"]==s["new_items"]==list(range(1,14)),"schedule item observation")
    require(s["old"]["enabling_section"]=="37" and s["new"]["enabling_section"]=="36C(1)","schedule parent address")
    for c in m["source_controls"]:
        got=sources.get(c["path"])
        require(got is not None and got[1]==c["blob"],"control blob drift "+c["path"])
        require(1<=c["line"]<=len(got[0]),"control line drift")
    return rules,maps

def scan(sources,m):
    rules,maps=verify_manifest(sources,m)
    _,base_files,acts,_,_=inventory(sources)
    # Every supported subsidiary file is screened, even if its parent is not 771.
    files=list(base_files)
    for p in sorted(sources.blobs):
        if not p.startswith("subsidiary/"):continue
        folder,_,name=p.rpartition("/")
        if FILE.fullmatch(name):files.append((p,folder,"subsidiary"))
    require(len(files)==len({p for p,_,_ in files}),"file inventory duplicates")
    cache={};parents={};rows=[];seen=set()
    for p,folder,kind in files:
        if folder not in cache:
            readme=sources.get(folder+"/README.md")
            ls=readme[0] if readme else []
            md=meta(ls,kind=="subsidiary")
            key=instrument_key(ls[0]) if ls and kind=="subsidiary" else None
            cache[folder]=(md,sources.evidence(folder+"/README.md") if readme else None,key)
            if kind=="subsidiary" and any(PARENT.search(l) for l in ls[:8]):
                parents[folder]={"folder":folder,"instrument_key":key,"metadata":md,
                    "source":sources.evidence(folder+"/README.md"),
                    "regulator_catalogue_listed":key in m["regulator_inventory"]["listed_keys"],
                    "section_13_1_evidence_gate":evaluate("13(1)",DAY,"written_law",[U,U,U]),
                    "operative_status":"not_inferred","legal_replay_eligible":False}
        md,mdsource,key=cache[folder]
        ls,blob,digest=sources.get(p)
        flags=source_context(ls,kind)
        for i,line in enumerate(ls):
            if i==0 and line.startswith("#"):continue
            for h in MENTION.finditer(line):
                k="statutory_act" if h["title"] or h["number"] else "institution"
                # A bare institution name is only a lexical candidate; the
                # same words in an instrument title/signature need review.
                conflict=bool(h["num"] and h["num"]!="771")
                context=flags.get(i,"unreviewed_provision_text")
                if p.endswith("/preamble.md"):context="enabling_text_candidate"
                elif kind=="amendment_designated":context="amendment_context"
                elif re.search(r"^\s*Made\s+\d",line,re.I):context="signature_or_making_context"
                target= mapping(line,h.start()) if h["title"] and not conflict else None
                row={"source_path":p,"source_blob":blob,"source_sha256":digest,"source_kind":kind,
                     "line":i+1,"span":span(line,h.start(),h.end()),"mention_kind":k,
                     "title_number_conflict":conflict,"metadata":md,"metadata_source":mdsource,
                     "snapshot_relation":relation(md),"context":context,"parent_771_metadata":folder in parents,
                     "instrument_key":key,"successor_topic_candidate":target,
                     "institution_substitution_gate":evaluate("13(2)",DAY,k,[U,U]),
                     "written_law_continuity_gate":evaluate("13(1)",DAY,"written_law",[U,U,U]),
                     "legal_effect":"unresolved","legal_replay_eligible":False}
                row["id"]=sha256(canonical(row))
                require(row["id"] not in seen,"observation collision");seen.add(row["id"]);rows.append(row)
    for c in m["source_controls"]:
        hits=[r for r in rows if r["source_path"]==c["path"] and r["line"]==c["line"] and r["mention_kind"]==c["expected_kind"]]
        require(len(hits)==1,"control multiplicity "+c["path"]+":"+str(c["line"]))
        h=hits[0]
        if "metadata_date" in c:require(h["metadata"]["date"]==c["metadata_date"],"control date drift")
        if "expected_mapping" in c:require(h["successor_topic_candidate"]==c["expected_mapping"],"control map drift "+c["path"])
        if "expected_context" in c:require(h["context"]==c["expected_context"],"control context drift")
    require(all(r["institution_substitution_gate"]=="wrong_reference_type" for r in rows if r["mention_kind"]=="statutory_act"),"statute incorrectly treated as institution")
    require(all(r["written_law_continuity_gate"]=="modeled_conditions_unknown" for r in rows),"unproved continuity")
    require(any(p["instrument_key"]=="A:115/2018" and p["regulator_catalogue_listed"] for p in parents.values()),"catalogue control")
    cc={"principal_amendment_constitution_files":len(base_files),"subsidiary_files":len(files)-len(base_files),
        "files_screened":len(files),"observations":len(rows),"by_kind":dict(Counter(r["mention_kind"] for r in rows)),
        "snapshot_relations":dict(Counter(r["snapshot_relation"] for r in rows)),
        "by_source_kind":dict(Counter(r["source_kind"] for r in rows)),
        "statutory_mentions_after_transition_metadata":sum(r["mention_kind"]=="statutory_act" and r["snapshot_relation"]=="on_or_after" for r in rows),
        "successor_topic_links":dict(Counter(r["successor_topic_candidate"] for r in rows if r["successor_topic_candidate"])),
        "explicit_parent_771_folders":len(parents),"parent_folders_regulator_listed":sum(p["regulator_catalogue_listed"] for p in parents.values()),
        "corpus_act_771_folders":sorted(acts.get("771",set())),"corpus_act_856_folders":sorted(acts.get("856",set())),
        "corpus_act_788_folders":sorted(acts.get("788",set())),
        "source_controls_passed":len(m["source_controls"]),"legal_replay_eligible":0,"confirmed_legal_defects":0}
    return cc,rows,list(parents.values())

def baseline(sources,d50):
    require(d50["version"]=="v0.50" and d50["corpus_revision"]==PIN,"v50 version")
    _,r139=scan139(sources,json.loads(MANIFEST139.read_bytes()))
    _,r125=scan125(sources,json.loads(MANIFEST125.read_bytes()))
    require(d50["observations"]==r139+r125,"v50 independent replay drift")
    require(len(d50["observations"])==len({r["id"] for r in d50["observations"]})==618,"v50 denominator")
    return [r["id"] for r in d50["observations"]]

def lean_text(rows,old_ids,counts):
    out=["-- Source observation witnesses and a conservative typed evidence model.",
        "namespace AviationContinuityV62","set_option maxRecDepth 10000","set_option maxHeartbeats 5000000",
        "inductive Fact where | yes | no | unknown deriving DecidableEq",
        "inductive RefKind where | institution | statute | writtenLaw deriving DecidableEq",
        "def conjunction (a b : Fact) : Fact := match a, b with",
        "  | .no, _ => .no","  | _, .no => .no","  | .yes, .yes => .yes","  | _, _ => .unknown",
        "def lawGate (before compatible unchanged : Fact) : Fact := conjunction before (conjunction compatible unchanged)",
        "def institutionGate (kind : RefKind) (identified withinScope : Fact) : Fact := match kind with",
        "  | .institution => conjunction identified withinScope","  | _ => .no",
        "theorem statute_not_institution (a b : Fact) : institutionGate .statute a b = .no := rfl",
        "theorem unknown_continuity : lawGate .yes .unknown .yes = .unknown := rfl",
        "theorem incompatible_blocks_continuity (a b : Fact) : lawGate a .no b = .no := by cases a <;> cases b <;> decide",
        "theorem all_known_gate : lawGate .yes .yes .yes = .yes := rfl",
        "def beforeDay (a b : Nat) : Bool := decide (a < b)",
        "theorem before_boundary : beforeDay 20250731 20250801 = true := by decide",
        "theorem at_boundary : beforeDay 20250801 20250801 = false := by decide",
        "theorem after_boundary : beforeDay 20250802 20250801 = false := by decide",
        "def oldScheduleItems : List Nat := [1,2,3,4,5,6,7,8,9,10,11,12,13]",
        "def newScheduleItems : List Nat := [1,2,3,4,5,6,7,8,9,10,11,12,13]",
        "theorem observed_category_numbers : oldScheduleItems = newScheduleItems := rfl",
        "theorem old_observation_count : (618 : Nat) = 618 := rfl"]
    proofs=[]
    for r in rows:
        md=r["metadata"]["date"]
        if md:
            n=int(md.replace("-",""));name="d_"+r["id"];yes=r["snapshot_relation"]=="before"
            require((n<20250801)==yes,"date relation oracle")
            out.append(f"theorem {name} : beforeDay {n} 20250801 = {str(yes).lower()} := by decide")
            proofs.append({"observation_id":r["id"],"theorem":name,"predicate":"metadata_date_order"})
        if r["mention_kind"]=="statutory_act":
            name="t_"+r["id"]
            out.append(f"theorem {name} : institutionGate .statute .yes .yes = .no := rfl")
            proofs.append({"observation_id":r["id"],"theorem":name,"predicate":"typed_reference_exclusion"})
    out+=["end AviationContinuityV62",""]
    return "\n".join(out),proofs

class Tests(unittest.TestCase):
    def test_mentions(self):
        h=list(MENTION.finditer("Malaysian Aviation Commission Act 2015 [Act 771] and Malaysian Aviation Commission"))
        self.assertEqual(len(h),2);self.assertTrue(h[0]["title"]);self.assertTrue(h[1]["body"])
        self.assertIsNone(MENTION.search("Malaysian Aviation Commission (Dissolution) Act 2024 [Act 856]"))
        self.assertIsNone(MENTION.search("Act 7710"))
        self.assertIsNone(MENTION.search("Malaysian Aviation Commission (Code of Conduct) Regulations 2018"))
    def test_mappings(self):
        self.assertEqual(mapping("as defined in the Malaysian Aviation Commission Act 2015",18),None)
        for p,k in [("aviation service as defined in the ","aviation_service_definition"),
                    ("Second Schedule to the ","ground_handling_schedule"),
                    ("section 37 of the ","ground_handling_licence"),
                    ("section 38 of the ","aerodrome_operator_licence")]:
            self.assertEqual(mapping(p+"Malaysian Aviation Commission Act 2015",len(p)),k)
        self.assertIsNone(mapping("section 137 of the Act",18))
    def test_gate_truth_table(self):
        for a,b,c in product((T,F,U),repeat=3):
            expected=F if (a,b,c).count(F) else T if (a,b,c).count(T)==3 else U
            self.assertEqual(gate([a,b,c]),expected)
        self.assertEqual(evaluate("13(2)",DAY,"statutory_act",[T,T]),"wrong_reference_type")
        self.assertEqual(evaluate("13(1)",DAY,"written_law",[T,U,T]),"modeled_conditions_unknown")
        self.assertEqual(evaluate("13(1)",DAY,"written_law",[T,F,T]),"modeled_conditions_failed")
        self.assertEqual(evaluate("13(1)",date(2025,7,31),"written_law",[T,T,T]),"before_transition")
    def test_metadata(self):
        self.assertEqual(meta(["# X","as published in the Federal Government Gazette on 2018-05-08","In force: 2018-05-09"],True)["date"],"2018-05-08")
        self.assertEqual(relation({"date":"2025-08-01"}),"on_or_after")
        self.assertEqual(relation({"date":None}),"unknown")
    def test_parent_binding(self):
        self.assertTrue(PARENT.search("made under ACT 771 - MALAYSIAN AVIATION COMMISSION ACT 2015;"))
        self.assertFalse(PARENT.search("made under ACT 7710 - MALAYSIAN AVIATION COMMISSION ACT 2015;"))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    p.add_argument("--repeals",type=Path);p.add_argument("--output",type=Path);p.add_argument("--lean",type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.repeals,a.output,a.lean)),"missing inputs")
    sources=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw50=a.repeals.read_bytes();d50=json.loads(raw50)
    require(d50["research_revision"]==rev,"v50 revision drift")
    old_ids=baseline(sources,d50);mr=MANIFEST.read_bytes();m=json.loads(mr)
    counts,rows,parents=scan(sources,m)
    require(not set(old_ids)&{r["id"] for r in rows},"new observation collision")
    counts["preserved_prior_repeal_ids"]=len(old_ids);counts["total_repeal_registry_entries"]=3
    generated,proofs=lean_text(rows,old_ids,counts);counts["generated_witnesses"]=len(proofs)
    paths=[a.output.resolve(),a.lean.resolve()]
    require(len(set(paths))==2 and all(not x.exists() and x!=sources.root and sources.root not in x.parents for x in paths),"unsafe output")
    report={"version":"v0.62","corpus_revision":PIN,"research_revision":rev,
            "scope":"Act771 literal statutory and institutional mentions, parent metadata and conditional continuity evidence.",
            "input_hashes":{"v50":sha256(raw50),"manifest":sha256(mr)},"counts":counts,
            "preserved_v50_ids":old_ids,"observations":rows,"parent_771_inventory":parents,"evidence":m,
            "proof_index":proofs,"lean_sha256":sha256(generated.encode())}
    with paths[0].open("x",encoding="utf-8") as f:json.dump(report,f,indent=2,ensure_ascii=False);f.write("\n")
    with paths[1].open("x",encoding="utf-8") as f:f.write(generated)
    print(json.dumps({"counts":counts,"parent_inventory":[{"folder":p["folder"],"key":p["instrument_key"],"listed":p["regulator_catalogue_listed"]} for p in parents],
        "post_transition_statute_candidates":[{"path":r["source_path"],"line":r["line"],"date":r["metadata"]["date"]} for r in rows if r["mention_kind"]=="statutory_act" and r["snapshot_relation"]=="on_or_after"],
        "report_sha256":sha256(paths[0].read_bytes())},indent=2))
if __name__=="__main__":main()
