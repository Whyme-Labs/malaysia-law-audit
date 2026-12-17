#!/usr/bin/env python3
"""v129–130: preserve typed financial-offence trigger alternatives and pair parity.

Literal textual observations only. Delegated powers are not inferred duties;
corresponding clauses in different instruments are not legally interchangeable.
"""
from __future__ import annotations
import argparse,json,re,unittest
from collections import Counter
from pathlib import Path
from reference_spans import ROOT,PIN,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id
from root_replay_v109_v110 import read
from nested_actor_tiers_v113_v114 import iter_anchors
from actor_duty_versioned_v117_v118 import at,whole,pinned,block
from notice_annotated_sanctions_v121_v122 import value,W

P={"758":"acts/2013/758-financial-services/","759":"acts/2013/759-islamic-financial-services/"}
# act, section, source line, blob, parent, frozen target, grammar, custody months, fine ceiling
F0=[
("758","19",31,"4583b11ccc8c2fd20fb2525723b28c5483fc1c37","8","1","condition",120,50000000),
("758","23",33,"de68e65a462574e17bda2faff30287617c1f5529","4","1","obligation",60,10000000),
("758","94",45,"997993103ef877e059e8bb1d78ba6fc6d92bc3d9","9","4","order",96,25000000),
("758","147",17,"9e7e48b3b75d308737e141283d4965d376bbb2b2","3","1","refusal",96,25000000),
("758","195",11,"2990da56d59f5a5e3b575dc59b994d2de1dd1884","3","1","paragraph",60,10000000),
("758","214",37,"ccc564cabfe642bb832e51cbab939370a28fdbdb","9","2","schedule_exception",120,50000000),
("758","228",41,"e26de6470dae111b461d0a6ff371f84fefe68d3d","8","1","false_information",96,25000000),
("759","16",7,"456626857b8ee7066f0f9e8328e130f6c8ca16aa","3","1","takaful",96,25000000),
("759","17",33,"49c38f364c4d82a6220ac046aef718b4b8172213","8","1","condition",120,50000000),
("759","20",27,"29b9a37e6a86078c3203162ff531759126b79d39","4","1","obligation",60,10000000),
("759","106",47,"8703c046c7c46ce46ce955e03041ce8aaf5e062d","9","4","order",96,25000000),
("759","146",23,"ca35b23afc25593c8f1fe5ad338b87aeae12e538","7","4","disclosure_conditions",60,10000000),
("759","159",17,"2150af3668f18f852f9dc28fa2e3cdb369e2bc85","3","1","refusal",96,25000000),
("759","207",13,"ede36644e5eccc2d89a60d54af5c59547dc05e4b","3","1","paragraph",60,10000000),
("759","225",37,"6924d83fdbb46434a65a46383049392401598e78","9","2","schedule_exception",120,50000000),
("759","239",41,"3969d95c8b1690baafde3b1877052465aa89d905","8","1","false_information",96,25000000)]
F={(a,s,n):(b,p,t,g,c,f) for a,s,n,b,p,t,g,c,f in F0}
# Exact vocabulary accepted per closed grammar. Named reference spans preserve
# both actual syntax and literal role. No general wildcard in the trigger.
G={
"condition":("Any person who ",[
 ("direct","contravenes subsection (1) or (2)",("1","2")),
 ("condition_under","fails to comply with any condition imposed under subsection (4) or (5)",("4","5"))]),
"obligation":("Any person who ",[
 ("direct","contravenes subsection (1)",("1",)),
 ("obligation_under","fails to discharge its obligations under subsection (2)",("2",))]),
"order":("A person who ",[
 ("order_under","fails to comply with an order issued under subsection (2)",("2",)),
 ("direct","contravenes subsection (4)",("4",))]),
"refusal":("Any person who ",[
 ("direct","contravenes subsection (1)",("1",)),
 ("refusal_of_bank_possession_under","refuses to allow the Bank to take possession of the documents, titles, securities, cash, apparatus, equipment or machinery under subsection (2)",("2",))]),
"paragraph":("Any person who ",[
 ("direct","contravenes subsection (1)",("1",)),
 ("direct_paragraph","paragraph (2)(a)",("2",))]),
"schedule_exception":("Except for paragraph 7 in Schedule 14, any person who ",[
 ("direct","contravenes subsection (2)",("2",)),
 ("approval_requirements_under","fails to comply with any requirement, restriction or condition imposed under a written approval granted under subsection (2)",("2",)),
 ("direction_under","any direction issued under subsection (6)",("6",))]),
"false_information":("Any person who ",[
 ("direct","contravenes subsection (1) or (2)",("1","2")),
 ("false_or_misleading_material_information","furnishes to an investigating officer any information or statement that is false or misleading in any material particular",())]),
"takaful":("Any licensed takaful operator who ",[
 ("direct","contravenes subsection (1)",("1",))]),
"disclosure_conditions":("Any person who ",[
 ("conditions_under","fails to comply with conditions imposed by the Bank pursuant to subsection (2) or (3)",("2","3")),
 ("direct","contravenes subsection (4) or (6)",("4","6"))])
}
END=re.compile(r"(?P<comma>,?) commits an offence(?P<this_act> under this Act)? and shall, on conviction, be liable to (?P<sanction>imprisonment for a term not exceeding (?P<custody>"+W+r") (?P<unit>years?) or to a fine not exceeding (?P<fine>"+W+r") ringgit(?P<choice> or to both))\.")
def finish(r):
    r["id"]=exact_id(r);return r
def grammar_text(kind):
    prefix,arms=G[kind]
    return prefix+" or ".join(t for _,t,_ in arms)
def parse(ls,i,off,t,kind,inv,section):
    prefix,arms=G[kind];head=grammar_text(kind)
    if not t.startswith(head):return None
    m=END.fullmatch(t, len(head))
    if not m:return None
    if bool(m["comma"])!=(kind in {"refusal","false_information"}) or bool(m["this_act"])!=(kind=="schedule_exception"):return None
    years=value(m["custody"]);fine=value(m["fine"])
    if years is None or fine is None or (m["unit"]=="year")!=(years==1):return None
    pos=len(prefix);out=[];joins=[]
    for k,(role,raw,labels) in enumerate(arms):
        require(t[pos:pos+len(raw)]==raw,"predicate source")
        rr=[]
        found=list(re.finditer(r"\(([1-9]\d*[A-Z]*)\)",raw))
        if [a[1] for a in found]!=list(labels):return None
        for a in found:
            label=a[1]
            if label not in inv:return None
            x={"section":section,"subsection":label,"reference_kind":role,
               "target_anchor":at(ls,i,off,(pos+a.start(),pos+a.end())),
               "observed_label_anchor":inv[label]}
            if role=="direct_paragraph":
                # Require the referenced printed paragraph under the actual parent.
                _,_,_,extra=block(ls,inv,inv[label]["line"])
                pp=[j for j in extra if ls[j].startswith("(a) ")]
                if len(pp)!=1:return None
                start=pos+a.end()
                if t[start:start+3]!="(a)":return None
                x.update(paragraph="a",paragraph_reference_anchor=at(ls,i,off,(start,start+3)),
                         paragraph_label_anchor=at(ls,pp[0],0,(1,2)),paragraph_text_anchor=whole(ls,pp[0]))
            rr.append(x)
        out.append({"role":role,"predicate_anchor":at(ls,i,off,(pos,pos+len(raw))),"references":rr,
                    "delegated_duty_instantiation":"unresolved" if role not in {"direct","direct_paragraph","false_or_misleading_material_information"} else None})
        pos+=len(raw)
        if k+1<len(arms):
            require(t[pos:pos+4]==" or ","OR boundary");joins.append(at(ls,i,off,(pos,pos+4)));pos+=4
    require(pos==len(head),"grammar closure")
    exception=None
    if kind=="schedule_exception":
        a="Except for paragraph 7 in Schedule 14"
        exception={"schedule":"14","paragraph":"7","anchor":at(ls,i,off,(0,len(a))),
                   "scope":"printed_exception_unresolved_application"}
    astart=prefix.lower().index("any person") if kind=="schedule_exception" else 0
    actor=prefix[astart:-5]
    return {"actor_anchor":at(ls,i,off,(astart,astart+len(actor))),"trigger_anchor":at(ls,i,off,(0,len(head))),
            "predicate_alternatives":out,"alternative_connector_anchors":joins,
            "exception":exception,"declaration_anchor":at(ls,i,off,(m.start(),m.start("sanction"))),
            "sanction":{"fine_upper_ringgit":fine,"custody_upper_months":12*years,"connective":"custody_or_fine_or_both",
            "fine_anchor":at(ls,i,off,m.span("fine")),"custody_anchor":at(ls,i,off,m.span("custody")),
            "custody_unit_anchor":at(ls,i,off,m.span("unit")),"choice_anchor":at(ls,i,off,m.span("choice")),
            "source_anchor":at(ls,i,off,m.span("sanction"))}}
def clause(ls,inv,act,section,n,q,fixture):
    blob,parent,target,kind,months,cap=fixture
    i,off,par,extra=block(ls,inv,n)
    require(read(ls,par)==parent,"parent label")
    t=ls[i][off:];headings=[]
    if (act,section)==("758","19"):
        require([ls[j] for j in extra]==["Division 5","Revocation, deregistration, surrender or cessation of business or operations"],"trailing headings")
        headings=[whole(ls,j) for j in extra]
    elif (act,section)==("759","17"):
        require(t.endswith(" Division 4") and [ls[j] for j in extra]==["Revocation, surrender or cessation of business or operations"],"inline heading")
        headings=[at(ls,i,off,(len(t)-len("Division 4"),len(t))),whole(ls,extra[0])]
        t=t[:-len(" Division 4")]
    else:require(not extra,"closed parent block")
    o=parse(ls,i,off,t,kind,inv,section)
    require(o is not None,"typed trigger grammar "+act+"/"+section)
    refs=[r for a in o["predicate_alternatives"] for r in a["references"]]
    require(sum(r["target_anchor"]==q["target_anchor"] and r["subsection"]==target for r in refs)==1 and q["target"]=={"section":section,"subsection":target},"frozen target")
    b=o["sanction"];require((b["custody_upper_months"],b["fine_upper_ringgit"])==(months,cap),"independent numeric fixture")
    adjacent=None
    if kind=="schedule_exception":
        require("10" in inv,"adjacent offence")
        j,x,p,more=block(ls,inv,inv["10"]["line"])
        line=ls[j][x:]
        require(not more and "paragraph 7 of Schedule 14" in line and "Customs Act 1967 [Act 235]" in line and line.endswith("liable to the penalty provided in that Act."),"adjacent customs clause")
        adjacent={"parent_anchor":p,"source_anchor":whole(ls,j),"separate_instrument":"235","automatic_cross_act_assignment":False}
    o.update(source_parent_anchor=par,source_clause_anchor=at(ls,i,off,(0,len(t))),
             excluded_heading_anchors=headings,adjacent_customs_clause=adjacent,
             legal_effect="unresolved",automatic_penalty_assignment=False,confirmed_legal_defect=False)
    return o
def pair_signature(r):
    o=r["observation"];s=o["sanction"]
    return ([ (a["role"],[(x["subsection"],x.get("paragraph")) for x in a["references"]]) for a in o["predicate_alternatives"]],
            s["fine_upper_ringgit"],s["custody_upper_months"],s["connective"],o["exception"] is not None)
def run(src,d):
    base=d["v128"]["cue_overlay"];v112=d["v112"]
    require(d["v128"]["counts"]["total_bound_cues"]==714 and d["v128"]["counts"]["remaining_lexical_only_cues"]==417,"v128 baseline")
    cues={q["id"]:q for q in d["v86"]["cue_ledger"]};roots={r["source_path"]:r for r in d["v93"]["file_root_inventory"]}
    by={r["prior_v86_id"]:r for r in base};require(len(cues)==len(base)==len(by)==1283 and set(cues)==set(by),"fixed inventory")
    require(all(r["id"]==exact_id(r) and not r["legal_replay_eligible"] for r in base),"overlay identities")
    out=[];seen=set()
    for r in v112["residual_reviews"]:
        p=r["source_path"];act=next((a for a,pre in P.items() if p.startswith(pre)),None)
        if not act or r["prior_deferred_reason"]!="unsupported_trigger_grammar" or by[r["prior_v86_id"]]["disposition"]!="deferred_lexical_profile":continue
        q=cues[r["prior_v86_id"]];sec=q["source_section"];n=q["cue_anchor"]["line"];key=(act,sec,n)
        require(key in F and key not in seen and q["id"]==exact_id(q) and r["id"]==exact_id(r),"fixture identity")
        f=F[key];ls,b,h,inv=pinned(src,p,roots)
        require(b==f[0]==q["blob"]==r["source_blob"] and q["path"]==p,"source pin")
        read(ls,q["cue_anchor"]);read(ls,q["target_anchor"])
        profile=r["profile"];require(sha256("\n".join(ls[j-1] for j in profile["context_lines"]).encode())==profile["context_sha256"],"profile replay")
        o=clause(ls,inv,act,sec,n,q,f)
        for a in iter_anchors(o):read(ls,a)
        out.append(finish({"prior_v86_id":q["id"],"prior_v112_review_id":r["id"],"prior_v128_overlay_id":by[q["id"]]["id"],
          "instrument":act,"section":sec,"source_path":p,"source_blob":b,"source_sha256":h,"grammar":f[3],
          "observation":o,"disposition":"financial_predicate_explicit","legal_replay_eligible":False}));seen.add(key)
    require(seen==set(F),"16 fixture coverage")
    index={(r["instrument"],r["grammar"]):r for r in out}
    pairs=[]
    for g in ("condition","obligation","order","refusal","paragraph","schedule_exception","false_information"):
        a=index["758",g];b=index["759",g]
        require(pair_signature(a)==pair_signature(b),"predicate/cap parity "+g)
        pairs.append(finish({"grammar":g,"act758_observation_id":a["id"],"act759_observation_id":b["id"],
              "typed_predicate_and_numeric_parity":True,"instrument_or_actor_equivalence_inferred":False,
              "current_applicability_equivalence_inferred":False}))
    chosen={r["prior_v86_id"]:r for r in out};overlay=[]
    for r in base:
        x=chosen.get(r["prior_v86_id"])
        overlay.append(finish({"prior_v128_overlay_id":r["id"],"prior_v86_id":r["prior_v86_id"],
            "disposition":x["disposition"] if x else r["disposition"],"observation_id":x["id"] if x else r["observation_id"],
            "commencement_gate_id":r["commencement_gate_id"],"legal_replay_eligible":False}))
    require(len(overlay)==len({r["prior_v86_id"] for r in overlay})==1283 and sum(r["commencement_gate_id"] is not None for r in overlay)==22,"inventory and guards")
    refs=[ref for r in out for arm in r["observation"]["predicate_alternatives"] for ref in arm["references"]]
    counts={"original_cues_preserved":1283,"reviewed_cues":16,"new_bound_cues":16,"total_bound_cues":730,
            "remaining_unbound_cues":553,"remaining_lexical_only_cues":401,
            "predicate_alternatives":sum(len(r["observation"]["predicate_alternatives"]) for r in out),
            "typed_reference_occurrences":len(refs),"paragraph_targets":sum("paragraph" in ref for ref in refs),
            "corresponding_clause_pairs":len(pairs),"unpaired_cases":2,
            "schedule_exceptions":sum(r["observation"]["exception"] is not None for r in out),
            "separate_customs_clauses":sum(r["observation"]["adjacent_customs_clause"] is not None for r in out),
            "act674_commencement_guards_preserved":22,"automatic_penalty_assignments":0,"confirmed_legal_defects":0,"legal_replay_eligible":0}
    return counts,out,pairs,overlay
def lean(c,rows):
    lines=["namespace FinancialPredicateParityV129V130",
      "inductive RefKind where | direct | delegated | paragraph deriving DecidableEq",
      "inductive Inst where | conventional | islamic deriving DecidableEq",
      "structure Penalty where","  fineCap : Nat","  custodyCap : Nat",
      "def valid (p : Penalty) : Bool := decide (0 < p.fineCap) && decide (0 < p.custodyCap)",
      "def mayInstantiateDirectly (k : RefKind) : Bool := k == RefKind.direct",
      "theorem no_delegated_as_direct : mayInstantiateDirectly RefKind.delegated = false := by decide",
      "theorem no_paragraph_flattening : mayInstantiateDirectly RefKind.paragraph = false := by decide",
      "theorem distinct_instruments : Inst.conventional ≠ Inst.islamic := by decide",
      "def replayEligible (_ : Inst) : Bool := false",
      "theorem no_automatic_replay (i : Inst) : replayEligible i = false := rfl",
      "theorem inventory : (730 : Nat) + 553 = 1283 := by decide"]
    vals=["Penalty.mk "+str(r["observation"]["sanction"]["fine_upper_ringgit"])+" "+str(r["observation"]["sanction"]["custody_upper_months"]) for r in rows]
    lines+=["def penalties : List Penalty := ["+", ".join(vals)+"]",
            "theorem sixteen : penalties.length = 16 := by decide",
            "theorem valid_amounts : penalties.all valid = true := by decide",
            "end FinancialPredicateParityV129V130",""]
    return "\n".join(lines)
class Tests(unittest.TestCase):
    def test_positive(self):
        s=grammar_text("condition")+" commits an offence and shall, on conviction, be liable to imprisonment for a term not exceeding ten years or to a fine not exceeding fifty million ringgit or to both."
        a=whole([s],0);o=parse([s],0,0,s,"condition",{k:a for k in ("1","2","4","5")},"19")
        self.assertEqual(o["sanction"]["fine_upper_ringgit"],50000000)
        self.assertEqual([x["role"] for x in o["predicate_alternatives"]],["direct","condition_under"])
    def test_fail_closed(self):
        s=grammar_text("condition")+" commits an offence and shall, on conviction, be liable to imprisonment for a term not exceeding ten years or to a fine not exceeding fifty million ringgit or to both."
        for x in (s.replace(" or fails to comply"," and fails to comply"),s.replace("condition imposed under","condition imposed by"),s.replace("or to both","and to both"),s+" trailing"):
            self.assertIsNone(parse([x],0,0,x,"condition",{},"19"))
    def test_qualified_scope(self):
        s=grammar_text("schedule_exception")+" commits an offence under this Act and shall, on conviction, be liable to imprisonment for a term not exceeding ten years or to a fine not exceeding fifty million ringgit or to both."
        a=whole([s],0);o=parse([s],0,0,s,"schedule_exception",{k:a for k in ("2","6")},"214")
        self.assertEqual(o["exception"]["paragraph"],"7")
        self.assertEqual([r["role"] for r in o["predicate_alternatives"]],["direct","approval_requirements_under","direction_under"])
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    names=("v86","v93","v112","v128")
    for k in names+("output","lean"):p.add_argument("--"+k,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.output,a.lean,*[getattr(a,k) for k in names])),"inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD");raw={k:getattr(a,k).read_bytes() for k in names};d={k:json.loads(v) for k,v in raw.items()}
    for k,v in d.items():require(v["version"]=="v0."+k[1:] and v["corpus_revision"]==PIN and v["research_revision"]==rev,"revision "+k)
    for k in ("v86","v93","v112"):require(d["v128"]["input_hashes"][k]==sha256(raw[k]),"v128 hash chain")
    c,rows,pairs,overlay=run(src,d);proof=lean(c,rows)
    report={"version":"v0.130","research_revision":rev,"corpus_revision":PIN,"input_hashes":{k:sha256(v) for k,v in raw.items()},
            "counts":c,"observations":rows,"paired_observations":pairs,"cue_overlay":overlay,"lean_sha256":sha256(proof.encode()),
            "limits":"Exact pinned clause grammar, source reference labels and numeric bounds only. No current-version, delegated-duty, cross-act, penalty or legal-defect inference."}
    paths=[a.output.resolve(),a.lean.resolve()]
    require(len(set(paths))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in paths),"unsafe output")
    with paths[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with paths[1].open("x",encoding="utf-8") as f:f.write(proof)
    print(json.dumps({"counts":c,"report_sha256":sha256(paths[0].read_bytes())},indent=2))
if __name__=="__main__":main()
