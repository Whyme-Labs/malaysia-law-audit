#!/usr/bin/env python3
"""v147–148: physical subsection marker census.

A repeated physical marker may be a wrapped reference, a published label
difference, or an unresolved layout. The census preserves raw spans and
prior reviewed evidence. It does not assign new parent labels or alter law.
"""
from __future__ import annotations
import argparse,json,re,unittest
from collections import Counter,defaultdict
from pathlib import Path
from reference_spans import ROOT,PIN,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id
from root_replay_v109_v110 import read
from actor_duty_versioned_v117_v118 import at,whole

ROOT_PREFIX=re.compile(r"^(?P<section>[1-9]\d*[A-Z]*)\.[ \t]+")
MARKER=re.compile(r"\((?P<label>[1-9]\d*[A-Z]*)\)(?P<separator>[ \t]*)(?P<body>\S.*)")
# Narrow lexical continuation hypothesis, not proof of a recovered scope.
WRAP_END=re.compile(r"\bsubsections?(?:[ \t]+(?:\([1-9]\d*[A-Z]*\)(?:[, \t]+|\s+(?:and|or)\s+))*(?:\([1-9]\d*[A-Z]*\)(?:,|\s+(?:and|or))))?$",re.I)
NEW_WRAPS={
 "acts/1965/415-statistics/s-003.md":("bec4cb2d9b1e547382c7fe97a461099c803a7f5e",11,"3"),
 "acts/1976/171-local-government/s-034.md":("a1225df9872be4628ae70948d2c91ea8e9643c52",25,"7"),
 "acts/2007/671-capital-markets-and-services/s-298.md":("4695bcef5fdd1aa3c5b584343ce32b6dfaf717d5",21,"3"),
 "acts/2013/758-financial-services/s-134.md":("f5775d0957e399e4eab95409434bf3ccbbcc50a6",25,"6"),
}
NOSPACE="acts/2005/641-chemical-weapons-convention/s-035.md"
S388="acts/2016/777-companies/s-388.md"
def finish(r):r["id"]=exact_id(r);return r
def preceding(ls,i):
    return next((j for j in range(i-1,-1,-1) if ls[j].strip()),None)
def wrap_tail(t):
    # End must name a subsection or end in a referenced label plus a list
    # connector; this is only a local lexical indication.
    return bool(re.search(r"\bsubsections?$",t,re.I) or re.search(r"\([1-9]\d*[A-Z]*\)(?:,| (?:or|and))$",t))
def scan(ls,section,root_index):
    require(0<=root_index<len(ls),"root index")
    root=ROOT_PREFIX.match(ls[root_index])
    if not root or root["section"]!=section:return None
    markers=[]
    for i in range(root_index,len(ls)):
        off=root.end() if i==root_index else 0
        m=MARKER.fullmatch(ls[i],off)
        if m:
            markers.append({"label":m["label"],"label_anchor":at(ls,i,0,m.span("label")),
              "marker_anchor":at(ls,i,0,(m.start(),m.end("label")+1)),
              "physical_line":i+1,"at_root":i==root_index,
              "separator":m["separator"],"source_line_anchor":whole(ls,i)})
    if not markers:return {"markers":[],"duplicates":[],"flags":[],"raw_numbered_shape":"no_numeric_subsection_marker"}
    seen=defaultdict(list);dups=[]
    for m in markers:
        lab=m["label"];i=m["physical_line"]-1
        if lab in seen:
            j=preceding(ls,i);candidate=j is not None and j>=root_index and wrap_tail(ls[j])
            dups.append({"label":lab,"duplicate_marker_anchor":m["marker_anchor"],
                "earlier_label_anchors":[x["label_anchor"] for x in seen[lab]],
                "preceding_line_anchor":whole(ls,j) if j is not None else None,
                "lexical_continuation_candidate":candidate,"automatic_parent_repair":False})
        seen[lab].append(m)
    flags=[]
    if dups:flags.append("repeated_physical_label")
    if not markers[0]["at_root"]:flags.append("numeric_markers_after_unnumbered_root")
    elif markers[0]["label"]!="1":flags.append("initial_label_not_plain_one")
    if any(not m["separator"] for m in markers):flags.append("missing_separator_after_label")
    labels=[m["label"] for m in markers]
    # Report a sequence observation only for entirely plain-numbered shapes.
    # Suffixes, repealed/deleted markers and embedded text require review.
    if all(x.isdecimal() for x in labels):
        unique=list(dict.fromkeys(labels))
        if [int(x) for x in unique]!=list(range(1,len(unique)+1)):flags.append("nonconsecutive_distinct_plain_labels")
        shape="plain_numeric"
    else:shape="contains_suffix_labels"
    return {"markers":markers,"duplicates":dups,"flags":flags,"raw_numbered_shape":shape}

def linked_controls(src,d):
    reviewed={};clean={}
    for r in d["v144"]["physical_scope_records"]:
        require(r["id"]==exact_id(r),"v144 scope ID")
        if not r["continuations"]:continue
        p=r["source_path"];ls,b,h=src.get(p)
        require(b==r["source_blob"] and h==r["source_sha256"],"v144 scope pin")
        reviewed[p]=r
        for w in r["continuations"]:
            for k in ("preceding_anchor","continuation_anchor","continuation_label_anchor","existing_parent_label_anchor"):read(ls,w[k])
            require(read(ls,w["continuation_label_anchor"])==read(ls,w["existing_parent_label_anchor"])==w["label"],"v144 label")
        clean[p]=[w["continuation_anchor"]["line"] for w in r["continuations"]]
    require(len(reviewed)==5 and sum(map(len,clean.values()))==6,"reviewed wrap controls")
    ed={r["source_path"]:r for r in d["v146"]["edition_label_differences"]}
    require(len(ed)==3,"edition controls")
    for r in ed.values():require(r["id"]==exact_id(r),"edition ID")
    s=next(r for r in d["v120"]["continuing_only_occurrences"] if r["source_path"]==S388)
    require(s["id"]==exact_id(s) and s["observation"]["disposition"]=="daily_rate_observed_scope_unresolved","v120 scope control")
    return reviewed,clean,ed,s

def run(src,d):
    roots=d["v93"]["file_root_inventory"];v=d["v144"];ident=d["v146"]
    require(len(roots)==len({r["source_path"] for r in roots})==31457,"root inventory")
    require(v["counts"]["total_bound_cues"]==773 and v["counts"]["remaining_lexical_only_cues"]==339,"v144 baseline")
    base=v["cue_overlay"];links=ident["cue_identity_links"];by={r["prior_v86_id"]:r for r in base};ib={r["prior_v86_id"]:r for r in links}
    cues=d["v86"]["cue_ledger"];qby={r["id"]:r for r in cues}
    require(len(by)==len(ib)==len(qby)==len(base)==len(links)==1283 and set(by)==set(ib)==set(qby),"cue conservation")
    for k,r in by.items():
        q=ib[k];require(r["id"]==exact_id(r) and q["id"]==exact_id(q) and q["prior_v144_overlay_id"]==r["id"] and not q["legal_replay_eligible"],"identity lineage")
    gate=ident["source_identity_quarantine"];require(gate["id"]==exact_id(gate) and len(gate["affected_principal_root_ids"])==154 and len(gate["affected_cue_ids"])==5,"namespace guard")
    qroots=set(gate["affected_principal_root_ids"]);qc=set(gate["affected_cue_ids"])
    require({k for k,x in ib.items() if x["source_identity_quarantine_id"]==gate["id"]}==qc,"quarantine cue linkage")
    qfiles=defaultdict(list)
    for q in cues:qfiles[q["path"]].append(q["id"])
    reviewed,clean,ed,s388=linked_controls(src,d)
    rows=[];root_states=Counter();shapes=Counter();flag_counts=Counter();flag_cues=Counter();known=0;new=0
    for r in sorted(roots,key=lambda x:x["source_path"]):
        p=r["source_path"];ls,b,h=src.get(p)
        require(b==r["source_blob"] and h==r["source_sha256"],"root pin "+p)
        state=r["root_state"];root_states[state]+=1
        if state!="single_verified_root":
            shapes["deferred_root_not_scanned_for_parent_labels"]+=1
            src.cache.pop(p,None);continue
        a=scan(ls,r["file_section"],r["initial_root_line"]-1)
        if a is None:
            shapes["unparsed_root_prefix"]+=1
            src.cache.pop(p,None);continue
        shapes[a["raw_numbered_shape"]]+=1
        if not a["flags"]:
            src.cache.pop(p,None);continue
        require(r["id"]==exact_id(r),"candidate root identity")
        # All physical evidence is retained, even when prior reviewed wraps
        # exist. Prior validated scopes are linked, not reinterpreted.
        wrap_lines=set(clean.get(p,[]))
        observed_lines={x["duplicate_marker_anchor"]["line"] for x in a["duplicates"]}
        require(wrap_lines<=observed_lines,"prior continuation visible")
        if wrap_lines:
            require(all(x["lexical_continuation_candidate"] for x in a["duplicates"] if x["duplicate_marker_anchor"]["line"] in wrap_lines),"prior wrap lexical check")
            known+=len(wrap_lines)
        extra=None
        if p in NEW_WRAPS:
            want,line,label=NEW_WRAPS[p]
            ds=[x for x in a["duplicates"] if x["duplicate_marker_anchor"]["line"]==line]
            require(b==want and len(ds)==1 and ds[0]["label"]==label and ds[0]["lexical_continuation_candidate"],"reviewed new lexical control "+p)
            extra={"line":line,"label":label,"classification":"source_reviewed_wrap_candidate_not_recovered_parent"}
            new+=1
        if p==NOSPACE:
            mm=[m for m in a["markers"] if m["physical_line"]==19]
            require(b=="5bebfc303389fed4d12851fed2b56d957cdaec81" and len(mm)==1 and mm[0]["label"]=="3" and mm[0]["separator"]=="","no-space control")
        if p==S388:
            require(b==s388["source_blob"] and 21 in observed_lines and any(x["duplicate_marker_anchor"]["line"]==21 and x["lexical_continuation_candidate"] for x in a["duplicates"]),"v120 duplicate control")
        if p in ed:
            e=ed[p];require(e["source_blob"]==b,"edition pin")
            expect="numeric_markers_after_unnumbered_root" if e["physical_label_problem"]=="missing_initial_label" else "repeated_physical_label"
            require(expect in a["flags"],"edition label control")
        row=finish({"source_path":p,"source_blob":b,"source_sha256":h,"prior_v93_root_id":r["id"],
           "section":r["file_section"],"root_anchor":whole(ls,r["initial_root_line"]-1),**a,
           "associated_frozen_cue_ids":qfiles[p],
           "prior_v144_scope_id":reviewed[p]["id"] if p in reviewed else None,
           "prior_reviewed_continuation_lines":sorted(wrap_lines),
           "prior_v146_edition_review_id":ed[p]["id"] if p in ed else None,
           "prior_v120_scope_observation_id":s388["id"] if p==S388 else None,
           "new_source_reviewed_control":extra,
           "source_identity_quarantine_id":gate["id"] if r["id"] in qroots else None,
           "automatic_parent_repair":False,"legal_replay_eligible":False,"confirmed_statutory_defect":False})
        for m in row["markers"]:
            require(read(ls,m["label_anchor"])==m["label"],"marker span")
            read(ls,m["marker_anchor"]);read(ls,m["source_line_anchor"])
        for x in row["duplicates"]:
            read(ls,x["duplicate_marker_anchor"])
            for aa in x["earlier_label_anchors"]:read(ls,aa)
            if x["preceding_line_anchor"]:read(ls,x["preceding_line_anchor"])
        rows.append(row)
        for flag in a["flags"]:flag_counts[flag]+=1;flag_cues[flag]+=len(qfiles[p])
        src.cache.pop(p,None)
    require(root_states=={"single_verified_root":31217,"additional_root_markers":163,"initial_root_unconfirmed":77},"root state baseline")
    require(sum(shapes.values())==31457 and len(rows)==len({r["source_path"] for r in rows}),"shape partition")
    rowby={r["source_path"]:r for r in rows}
    require(known==6 and new==4 and set(reviewed)<=set(rowby) and set(ed)<=set(rowby) and NOSPACE in rowby and S388 in rowby,"acceptance controls")
    evidence=[]
    for k,r in by.items():
        q=qby[k];i=ib[k];row=rowby.get(q["path"])
        evidence.append(finish({"prior_v144_overlay_id":r["id"],"prior_v146_identity_link_id":i["id"],"prior_v86_id":k,
             "physical_label_census_id":row["id"] if row else None,
             "source_identity_quarantine_id":i["source_identity_quarantine_id"],
             "raw_disposition_preserved":r["disposition"],"legal_replay_eligible":False}))
    require(len(evidence)==1283 and sum(x["source_identity_quarantine_id"] is not None for x in evidence)==5,"cue links")
    affected={q for r in rows for q in r["associated_frozen_cue_ids"]}
    require(len(affected)==sum(x["physical_label_census_id"] is not None for x in evidence),"affected cues")
    c={"principal_files_screened":31457,"root_state_counts":dict(root_states),"physical_shape_counts":dict(shapes),
       "files_with_label_shape_candidates":len(rows),"associated_frozen_cues":len(affected),
       "files_by_flag_nonexclusive":dict(flag_counts),"cues_by_flag_nonexclusive":dict(flag_cues),
       "duplicate_physical_occurrences":sum(len(r["duplicates"]) for r in rows),
       "lexical_continuation_candidate_occurrences":sum(x["lexical_continuation_candidate"] for r in rows for x in r["duplicates"]),
       "prior_reviewed_wraps_replayed":known,"new_source_reviewed_wrap_candidates":new,
       "prior_edition_label_differences_replayed":len(ed),"prior_v120_scope_control_replayed":1,
       "raw_bound_cues_preserved":773,"raw_unbound_cues_preserved":510,"raw_lexical_only_cues_preserved":339,
       "identity_quarantined_cues_preserved":5,"identity_quarantined_root_records_preserved":154,
       "automatic_parent_repairs":0,"confirmed_statutory_defects":0,"legal_replay_eligible":0}
    return c,rows,evidence

def lean(c):
    shape=list(c["physical_shape_counts"].values())
    return "\n".join(["namespace PhysicalLabelCensusV147V148",
      "inductive Evidence where | physicalCandidate | reviewedContinuation | publishedDifference deriving DecidableEq",
      "def automaticRepair (_ : Evidence) : Bool := false",
      "theorem no_auto_repair (e : Evidence) : automaticRepair e = false := rfl",
      "def mayUseAsNewParent (e : Evidence) (validatedParent : Bool) : Bool := (e != Evidence.reviewedContinuation) && validatedParent",
      "theorem continuation_not_parent (b : Bool) : mayUseAsNewParent Evidence.reviewedContinuation b = false := by rfl",
      "def shapeCounts : List Nat := ["+", ".join(map(str,shape))+"]",
      "theorem file_partition : shapeCounts.foldl Nat.add 0 = 31457 := by decide",
      "theorem root_partition : (31217 : Nat) + 163 + 77 = 31457 := by decide",
      "theorem raw_inventory : (773 : Nat) + 510 = 1283 := by decide",
      "theorem reviewed_controls : (6 : Nat) + 4 = 10 := by decide",
      "end PhysicalLabelCensusV147V148",""])
class Tests(unittest.TestCase):
    def test_wrap(self):
        ls=["# Section 3. Example","","3. (1) First.","","(2) Subject to subsection","","(1) the condition applies."]
        x=scan(ls,"3",2);self.assertEqual(x["flags"],["repeated_physical_label"])
        self.assertTrue(x["duplicates"][0]["lexical_continuation_candidate"])
        self.assertFalse(x["duplicates"][0]["automatic_parent_repair"])
    def test_duplicate_not_wrap(self):
        x=scan(["3. (1) First.","(2) Second.","(2) Different."],"3",0)
        self.assertEqual(len(x["duplicates"]),1);self.assertFalse(x["duplicates"][0]["lexical_continuation_candidate"])
    def test_no_space(self):
        ls=["3. (1) First.","(2)No space."]
        x=scan(ls,"3",0);self.assertEqual(x["flags"],["missing_separator_after_label"])
        self.assertEqual(read(ls,x["markers"][1]["label_anchor"]),"2")
    def test_initial_missing(self):
        self.assertIn("numeric_markers_after_unnumbered_root",scan(["3. First.","(2) Second."],"3",0)["flags"])
    def test_suffix_no_gap_inference(self):
        x=scan(["3. (1) First.","(1A) Inserted.","(3) Last."],"3",0)
        self.assertNotIn("nonconsecutive_distinct_plain_labels",x["flags"])
    def test_simple(self):
        self.assertEqual(scan(["3. Simple."],"3",0)["raw_numbered_shape"],"no_numeric_subsection_marker")
        self.assertIsNone(scan(["4. (1) Different."],"3",0))
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    names=("v86","v93","v120","v144","v146")
    for k in names+("output","lean"):p.add_argument("--"+k,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.output,a.lean,*[getattr(a,k) for k in names])),"inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw={k:getattr(a,k).read_bytes() for k in names};d={k:json.loads(v) for k,v in raw.items()}
    for k,v in d.items():require(v["version"]=="v0."+k[1:] and v["corpus_revision"]==PIN and v["research_revision"]==rev,"revision "+k)
    for k in ("v86","v93","v144"):require(d["v146"]["input_hashes"][k]==sha256(raw[k]),"v146 chain")
    c,rows,links=run(src,d);proof=lean(c)
    report={"version":"v0.148","research_revision":rev,"corpus_revision":PIN,
      "input_hashes":{k:sha256(v) for k,v in raw.items()},"counts":c,"physical_label_candidates":rows,
      "cue_label_links":links,"lean_sha256":sha256(proof.encode()),
      "limits":"Physical marker census with conservative lexical hypotheses; deferred root scopes not repaired. Counts overlap by flag. No statutory-defect, legal applicability, source mutation or new penalty binding."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(proof)
    print(json.dumps({"counts":c,"report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
