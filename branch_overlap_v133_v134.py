#!/usr/bin/env python3
"""v133–134: hierarchical sanction observations and literal condition overlap.

The Boolean abstraction is deliberately narrow: two printed, paired mental
state predicates are treated as independent Boolean variables. A satisfying
assignment is an abstract counterexample to disjointness, not a finding about
facts, legal interpretation, prosecution, priority, or actual applicability.
"""
from __future__ import annotations
import argparse,itertools,json,re,unittest
from collections import Counter
from pathlib import Path
from reference_spans import ROOT,PIN,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id
from root_replay_v109_v110 import read
from nested_actor_tiers_v113_v114 import iter_anchors
from actor_duty_versioned_v117_v118 import at,whole,pinned,block,targets
from notice_annotated_sanctions_v121_v122 import W,value

P="acts/2010/708-strategic-trade/"
PDF="https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/1841129_BI/Act%20708%20-FINAL%2013122023%20as%20at%204%20July%2023%20(13122023)%20online.pdf"
F={
 ("9",9):("bf0df43f8c03cc7db0168a30612ae93429a1e863","4",["1"],"mental", [15,16]),
 ("9",27):("bf0df43f8c03cc7db0168a30612ae93429a1e863","5",["2"],"mental", [16,17,18]),
 ("9",45):("bf0df43f8c03cc7db0168a30612ae93429a1e863","6",["3"],"mental", [18,19]),
 ("10",5):("ec69af798c52d0e01782bfdb7081763c72b5dd3b","2",["1"],"outcome", [20]),
 ("11",11):("beb1d7aef4319c0c91d6152f941cf64e0e6d8a6c","2",["1"],"category_outcome",[21,22]),
 ("12",9):("839787ab95b030a4b50c02ed83bc702ed5f6e0ce","4",["1"],"mental",[23,24]),
 ("18",5):("e8dd03a315e306500d79539728adde966d1bc986","2",["1"],"simple",[]),
 ("24",19):("01a1bc3f7ae5d6b582db79ab407c83d791353671","4",["1","2","3"],"simple",[]),
 ("46",5):("c3f4f4deee085180a6f190ee23b72a04c54efd8f","2",["1"],"simple",[]),
 ("51",7):("71b1a943b1ae0b72c93f0e922991168716c2f115","3",["2"],"simple",[]),
}
LABEL=r"\([1-9]\d*\)"
HEAD=re.compile(r"(?P<actor>A person) who contravenes subsection (?P<targets>"+LABEL+r"(?:, "+LABEL+r")*(?: or "+LABEL+r")?) commits an offence and shall, on conviction(?P<tail>.*)")
CUST=r"imprisonment for a term not exceeding (?P<custody>"+W+r") (?P<unit>years?)"
FINE=r"a fine not exceeding (?P<fine>"+W+r") ringgit"
CORP=r"(?P<corp>, and in the case of a body corporate, be punished with a fine not exceeding (?P<corp_upper>"+W+r") ringgit)"
PRISON_FIRST=re.compile(r"be punished with "+CUST+r" or with "+FINE+r" or with both(?:"+CORP+r")?")
FINE_FIRST=re.compile(r"be punished with "+FINE+r" or with "+CUST+r" or with both(?:"+CORP+r")?")
DEATH=re.compile(r"be punished with (?P<death>death) or imprisonment for a term of not less than (?P<custody_lower>"+W+r") years but not exceeding (?P<custody>"+W+r") (?P<unit>years), and (?P<corp>in the case of a body corporate, be punished with a minimum fine of (?P<corp_lower>"+W+r") ringgit)")
# (general fine max, custody min, custody max, corporate floor, corporate cap, death alternative)
DEATH_SIG=(None,360,480,30000000,None,True)
UPPER_SIG=(10000000,None,120,None,20000000,False)
LOWER_SIG=(5000000,None,60,None,10000000,False)
SIMPLE_SIG={"18":(3000000,None,36,None,5000000,False),"24":(1000000,None,24,None,2000000,False),
 "46":(5000000,None,60,None,None,False),"51":(1000000,None,24,None,None,False)}
def finish(r):r["id"]=exact_id(r);return r
def sig(t):
    g=t["general_wording"];c=t["corporate_wording"] or {}
    return (g["fine_upper_ringgit"],g["custody_lower_months"],g["custody_upper_months"],c.get("fine_lower_ringgit"),c.get("fine_upper_ringgit"),g["death_alternative"])
def sanction(ls,i,off,t):
    for rx,form in ((DEATH,"death_or_custody"),(PRISON_FIRST,"custody_or_fine_or_both"),(FINE_FIRST,"fine_or_custody_or_both")):
        m=rx.fullmatch(t)
        if m is None:continue
        g=m.groupdict();v={k:value(g[k]) if g.get(k) else None for k in ("fine","custody","custody_lower","corp_lower","corp_upper")}
        if any(g.get(k) and v[k] is None for k in v):return None
        if v["custody"] is None or (g["unit"]=="year")!=(v["custody"]==1):return None
        if v["custody_lower"] is not None and v["custody_lower"]>v["custody"]:return None
        def anchor(k):return at(ls,i,off,m.span(k)) if g.get(k) else None
        general={"actor":"printed_general_penalty_wording","fine_upper_ringgit":v["fine"],"custody_lower_months":12*v["custody_lower"] if v["custody_lower"] else None,
                 "custody_upper_months":12*v["custody"],"death_alternative":bool(g.get("death")),"connective":form,
                 "fine_anchor":anchor("fine"),"custody_anchor":anchor("custody"),"custody_lower_anchor":anchor("custody_lower"),
                 "custody_unit_anchor":anchor("unit"),"death_alternative_anchor":anchor("death")}
        corp=None
        if g.get("corp"):
            corp={"actor":"body_corporate","fine_lower_ringgit":v["corp_lower"],"fine_upper_ringgit":v["corp_upper"],
                  "actor_and_penalty_anchor":anchor("corp"),"floor_anchor":anchor("corp_lower"),"cap_anchor":anchor("corp_upper"),
                  "custody_not_stated_in_this_branch":True}
        return {"general_wording":general,"corporate_wording":corp,"source_anchor":at(ls,i,off,m.span()),"actor_eligibility":"unresolved"}
    return None
def condition(ls,i,text):
    require(ls[i]==text,"condition node")
    return whole(ls,i)
def leaf(ls,i,prefix,end,path,ancestors,expected):
    line=ls[i];require(line.startswith(prefix) and line.endswith(end),"leaf boundary "+"/".join(path))
    off=len(prefix);stop=len(line)-len(end)
    require(stop>off,"empty sanction")
    b=sanction(ls,i,off,line[off:stop]);require(b is not None and sig(b)==expected,"leaf amount "+"/".join(path))
    b.update(path=path,ancestor_condition_anchors=ancestors,
             leaf_prefix_anchor=at(ls,i,0,(0,off)) if off else None,
             terminal_connector=end,terminal_connector_anchor=at(ls,i,0,(stop,len(line))))
    return b
def mental_prefix(item,qual,negative):
    intent="without the intent" if negative else "with the intent"
    knowledge="without knowledge" if negative else "with knowledge"
    return "where the act is done "+intent+" to unlawfully export, tranship or bring in transit such "+item+qual+" or "+knowledge+" that the export, transhipment or bringing in transit of such "+item+qual+" is unlawful"
def truth_table():
    return [{"intent":i,"knowledge":k,"positive":i or k,"negative":not i or not k,
             "overlap":(i or k) and (not i or not k)} for i,k in itertools.product((False,True),repeat=2)]
def mental_pair(ls,pos_line,neg_line,item,qual,scope,positive_terminal):
    p=mental_prefix(item,qual,False);n=mental_prefix(item,qual,True)
    require(ls[pos_line].startswith("(i) "+p+positive_terminal) and ls[neg_line].startswith("(ii) "+n+", "),"paired literal conditions")
    # The positive and negative operands must be byte-identical after removing
    # their polarity words. This is not a claim about factual independence.
    normalized=n.replace("without the intent","with the intent",1).replace("or without knowledge","or with knowledge",1)
    require(normalized==p,"paired operands")
    tab=truth_table()
    require(sum(x["overlap"] for x in tab)==2 and all(x["overlap"]==(x["intent"]!=x["knowledge"]) for x in tab),"finite witness")
    return finish({"scope":scope,"positive_condition_anchor":at(ls,pos_line,4,(0,len(p))),
      "negative_condition_anchor":at(ls,neg_line,5,(0,len(n))),
      "positive_formula":"I OR K","negative_formula":"NOT I OR NOT K",
      "abstraction":"same_printed_operands_independent_boolean_variables_only",
      "truth_table":tab,"overlap_witness_count":2,"disjoint_under_abstraction":False,
      "actual_factual_satisfiability":"unresolved","legal_precedence":"unresolved","confirmed_legal_defect":False,"legal_replay_eligible":False})
def mental_tree(ls,extra,sec,parent):
    require(len(extra)==8,"mental tree layout")
    a,ip,A,B,ii,b,jp,ji=extra
    if sec=="9" and parent=="4":
        item="strategic items";qual=" without a permit";catA="strategic items which are";catB="strategic items other than"
    elif sec=="9" and parent in {"5","6"}:
        item="items";qual=" without a special permit" if parent=="5" else "";catA="strategic items or unlisted items which are";catB="strategic items and unlisted items other than"
    else:
        require(sec=="12" and parent=="4","mental fixture")
        item="unlisted items";qual=" without a permit";catA="unlisted items which are";catB="unlisted items other than"
    aa=condition(ls,a,"(a) in relation to "+catA+" arms or related material—")
    bb=condition(ls,b,"(b) in relation to "+catB+" arms or related material"+(" —" if sec=="9" and parent=="5" else "—"))
    pos=mental_prefix(item,qual,False);neg=mental_prefix(item,qual,True)
    pp=condition(ls,ip,"(i) "+pos+"—")
    tiers=[
      leaf(ls,A,"(A) where death is the result of the act, ","; or",["a","i","A"],[aa,pp],DEATH_SIG),
      leaf(ls,B,"(B) in any other case, ","; or",["a","i","B"],[aa,pp],UPPER_SIG),
      leaf(ls,ii,"(ii) "+neg+", ","; and",["a","ii"],[aa],LOWER_SIG),
      leaf(ls,jp,"(i) "+pos+", ","; or",["b","i"],[bb],UPPER_SIG),
      leaf(ls,ji,"(ii) "+neg+", ",".",["b","ii"],[bb],LOWER_SIG)]
    pairs=[mental_pair(ls,ip,ii,item,qual,["a"],"—"),mental_pair(ls,jp,ji,item,qual,["b"],", ")]
    return tiers,pairs
def clause(ls,inv,sec,n,q,f):
    blob,parent,labels,kind,pages=f
    i,off,par,extra=block(ls,inv,n);t=ls[i][off:]
    h=HEAD.fullmatch(t);require(h is not None and read(ls,par)==parent,"source trigger")
    refs=targets(ls,i,off,t,h.span("targets"),inv,sec,"direct_contravention")
    require([x["subsection"] for x in refs]==labels and sum(x["target_anchor"]==q["target_anchor"] for x in refs)==1 and q["target"]=={"section":sec,"subsection":labels[0]},"frozen cue")
    pairs=[]
    if kind=="mental":
        require(h["tail"]=="—","mental header");tiers,pairs=mental_tree(ls,extra,sec,parent)
    elif kind=="outcome":
        require(h["tail"]==" —" and len(extra)==2,"outcome layout")
        a,b=extra;tiers=[leaf(ls,a,"(a) where death is the result of the act, ","; or",["a"],[],DEATH_SIG),
                         leaf(ls,b,"(b) in any other case, ",".",["b"],[],UPPER_SIG)]
    elif kind=="category_outcome":
        require(h["tail"]=="—" and len(extra)==4,"category layout")
        a,p,q1,b=extra
        aa=condition(ls,a,"(a) in relation to strategic items which are arms or related material—")
        tiers=[leaf(ls,p,"(i) where death is the result of the act, ","; or",["a","i"],[aa],DEATH_SIG),
               leaf(ls,q1,"(ii) in any other case, ",", or",["a","ii"],[aa],UPPER_SIG),
               leaf(ls,b,"(b) in relation to strategic items other than arms or related material, ",".",["b"],[],LOWER_SIG)]
    else:
        require(not extra and h["tail"].startswith(", ") and h["tail"].endswith("."),"simple closed clause")
        tail=h["tail"][2:-1];z=off+h.start("tail")+2
        b=sanction(ls,i,z,tail);require(b is not None and sig(b)==SIMPLE_SIG[sec],"simple fixture")
        b.update(path=[],ancestor_condition_anchors=[],leaf_prefix_anchor=None,terminal_connector=".",terminal_connector_anchor=at(ls,i,0,(len(ls[i])-1,len(ls[i]))));tiers=[b]
    return {"source_parent_anchor":par,"actor_anchor":at(ls,i,off,h.span("actor")),
        "target_list_anchor":at(ls,i,off,h.span("targets")),"references":refs,
        "source_clause_parts":[whole(ls,j) for j in [i]+extra],"leaf_tiers":tiers,"overlap_pairs":pairs,
        "source_edition":{"url":PDF,"as_at":"2023-07-04","not_authentic_until_formal_reprint":True,
          "printed_pages":pages,"page_images_checked":kind=="mental"},
        "operative_version_status":"unresolved","legal_effect":"unresolved","automatic_penalty_assignment":False,"confirmed_legal_defect":False}
def run(src,d):
    v=d["v132"];base=v["cue_overlay"];v112=d["v112"]
    require(v["counts"]["total_bound_cues"]==746 and v["counts"]["remaining_lexical_only_cues"]==383,"v132 baseline")
    cues={q["id"]:q for q in d["v86"]["cue_ledger"]};roots={r["source_path"]:r for r in d["v93"]["file_root_inventory"]}
    by={r["prior_v86_id"]:r for r in base}
    require(len(cues)==len(base)==len(by)==1283 and set(cues)==set(by),"fixed denominator")
    require(all(r["id"]==exact_id(r) and not r["legal_replay_eligible"] for r in base),"predecessor IDs")
    seen=set();out=[]
    for r in v112["residual_reviews"]:
        p=r["source_path"]
        if not p.startswith(P) or by[r["prior_v86_id"]]["disposition"]!="deferred_lexical_profile":continue
        q=cues[r["prior_v86_id"]];sec=q["source_section"];n=q["cue_anchor"]["line"];key=(sec,n)
        require(key in F and key not in seen and r["id"]==exact_id(r) and q["id"]==exact_id(q),"fixture lineage")
        f=F[key];ls,b,h,inv=pinned(src,p,roots)
        require(b==f[0]==q["blob"]==r["source_blob"] and q["path"]==p,"pinned source")
        read(ls,q["cue_anchor"]);read(ls,q["target_anchor"])
        profile=r["profile"];require(sha256("\n".join(ls[j-1] for j in profile["context_lines"]).encode())==profile["context_sha256"],"profile replay")
        o=clause(ls,inv,sec,n,q,f)
        for a in iter_anchors(o):read(ls,a)
        out.append(finish({"prior_v86_id":q["id"],"prior_v112_review_id":r["id"],"prior_v132_overlay_id":by[q["id"]]["id"],
            "instrument":"708","section":sec,"penalty_subsection":f[1],"source_path":p,"source_blob":b,"source_sha256":h,
            "disposition":"hierarchical_overlap_review" if o["overlap_pairs"] else "hierarchical_explicit",
            "observation":o,"legal_replay_eligible":False}));seen.add(key)
    require(seen==set(F),"ten fixtures")
    c=Counter(r["disposition"] for r in out)
    require(c=={"hierarchical_explicit":6,"hierarchical_overlap_review":4},"dispositions")
    tiers=[b for r in out for b in r["observation"]["leaf_tiers"]];pairs=[p for r in out for p in r["observation"]["overlap_pairs"]]
    require(len(tiers)==29 and len(pairs)==8 and sum(b["corporate_wording"] is not None for b in tiers)==27 and sum(b["general_wording"]["death_alternative"] for b in tiers)==6,"branch counts")
    require(len(pairs)==len({(r["id"],p["id"]) for r in out for p in r["observation"]["overlap_pairs"]}),"pair lineage")
    chosen={r["prior_v86_id"]:r for r in out};overlay=[]
    for r in base:
        x=chosen.get(r["prior_v86_id"])
        overlay.append(finish({"prior_v132_overlay_id":r["id"],"prior_v86_id":r["prior_v86_id"],
            "disposition":x["disposition"] if x else r["disposition"],"observation_id":x["id"] if x else r["observation_id"],
            "commencement_gate_id":r["commencement_gate_id"],"version_evidence_id":r["version_evidence_id"],"legal_replay_eligible":False}))
    require(len(overlay)==len({x["prior_v86_id"] for x in overlay})==1283 and sum(x["commencement_gate_id"] is not None for x in overlay)==22 and sum(x["version_evidence_id"] is not None for x in overlay)==30,"fixed inventory")
    counts={"original_cues_preserved":1283,"reviewed_cues":10,"new_dispositions":dict(c),"new_bound_cues":6,
            "total_bound_cues":752,"remaining_unbound_cues":531,"remaining_lexical_only_cues":373,
            "sanction_leaves":29,"corporate_wording_leaves":27,"death_alternative_leaves":6,
            "literal_overlap_pairs":8,"abstract_overlap_witnesses":sum(p["overlap_witness_count"] for p in pairs),
            "clauses_held_for_overlap_review":4,"automatic_penalty_assignments":0,"confirmed_legal_defects":0,"legal_replay_eligible":0}
    return counts,out,overlay
def lean(rows):
    out=["set_option maxRecDepth 4096","namespace BranchOverlapV133V134",
      "def positive (i k : Bool) : Bool := i || k",
      "def negative (i k : Bool) : Bool := !i || !k",
      "def overlap (i k : Bool) : Bool := positive i k && negative i k",
      "theorem overlap_exactly_mixed (i k : Bool) : overlap i k = (i != k) := by cases i <;> cases k <;> decide",
      "theorem overlap_left : overlap true false = true := by decide",
      "theorem overlap_right : overlap false true = true := by decide",
      "theorem covers_all (i k : Bool) : (positive i k || negative i k) = true := by cases i <;> cases k <;> decide",
      "def cases4 : List (Bool × Bool) := [(false,false),(false,true),(true,false),(true,true)]",
      "theorem witnesses : (cases4.filter (fun x => overlap x.1 x.2)).length = 2 := by decide",
      "inductive State where | explicit | overlapReview deriving DecidableEq",
      "def mayBind (s : State) : Bool := s == State.explicit",
      "theorem no_overlap_promotion : mayBind State.overlapReview = false := by decide",
      "structure Bounds where","  lo : Option Nat","  hi : Option Nat",
      "def valid (b : Bounds) : Bool := (match b.lo with | none => true | some n => decide (0 < n)) && (match b.hi with | none => true | some n => decide (0 < n)) && (match b.lo, b.hi with | some l, some h => decide (l ≤ h) | _, _ => true)",
      "theorem inventory : (752 : Nat) + 531 = 1283 := by decide"]
    def opt(n):return "none" if n is None else f"(some {n})"
    vals=[];n=0
    for r in rows:
        for b in r["observation"]["leaf_tiers"]:
            g=b["general_wording"];c=b["corporate_wording"]
            vals.extend([f"Bounds.mk none {opt(g['fine_upper_ringgit'])}",f"Bounds.mk {opt(g['custody_lower_months'])} {opt(g['custody_upper_months'])}"])
            if c:vals.append(f"Bounds.mk {opt(c['fine_lower_ringgit'])} {opt(c['fine_upper_ringgit'])}")
            n+=1
    out+=["def bounds : List Bounds := ["+", ".join(vals)+"]","theorem all_bounds_valid : bounds.all valid = true := by decide",
          "theorem eighty_five_intervals : bounds.length = 85 := by decide",
          "theorem floor_is_not_cap : (Bounds.mk (some 30000000) none).hi = none := rfl",
          "end BranchOverlapV133V134",""]
    return "\n".join(out)
class Tests(unittest.TestCase):
    def test_truth(self):
        rows=truth_table();self.assertEqual(sum(x["overlap"] for x in rows),2)
        self.assertTrue(all(x["overlap"]==(x["intent"]!=x["knowledge"]) for x in rows))
    def test_floor_only(self):
        s="be punished with death or imprisonment for a term of not less than thirty years but not exceeding forty years, and in the case of a body corporate, be punished with a minimum fine of thirty million ringgit"
        self.assertEqual(sig(sanction([s],0,0,s)),DEATH_SIG)
        t=s.replace("thirty years","fifty years");self.assertIsNone(sanction([t],0,0,t))
    def test_operators(self):
        s="be punished with imprisonment for a term not exceeding ten years or with a fine not exceeding ten million ringgit or with both, and in the case of a body corporate, be punished with a fine not exceeding twenty million ringgit"
        self.assertEqual(sig(sanction([s],0,0,s)),UPPER_SIG)
        t=s.replace("or with both","and with both");self.assertIsNone(sanction([t],0,0,t))
    def test_pair_requires_exact_operands(self):
        p=mental_prefix("items","",False);n=mental_prefix("items","",True)
        ls=["(i) "+p+"—","(ii) "+n+", rest"]
        self.assertEqual(mental_pair(ls,0,1,"items","",["a"],"—")["overlap_witness_count"],2)
        ls[1]=ls[1].replace("or without knowledge","and without knowledge")
        with self.assertRaises(ValueError):mental_pair(ls,0,1,"items","",["a"],"—")
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    names=("v86","v93","v112","v132")
    for k in names+("output","lean"):p.add_argument("--"+k,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.output,a.lean,*[getattr(a,k) for k in names])),"inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw={k:getattr(a,k).read_bytes() for k in names};d={k:json.loads(v) for k,v in raw.items()}
    for k,v in d.items():require(v["version"]=="v0."+k[1:] and v["corpus_revision"]==PIN and v["research_revision"]==rev,"revision "+k)
    for k in names[:-1]:require(d["v132"]["input_hashes"][k]==sha256(raw[k]),"v132 chain")
    c,rows,overlay=run(src,d);proof=lean(rows)
    report={"version":"v0.134","research_revision":rev,"corpus_revision":PIN,"input_hashes":{k:sha256(v) for k,v in raw.items()},
      "counts":c,"observations":rows,"cue_overlay":overlay,"lean_sha256":sha256(proof.encode()),
      "limits":"Literal hierarchical evidence only. Abstract Boolean counterexamples assume independent predicates and are not proof of actual factual realizability, statutory defect, priority or operative law."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(proof)
    print(json.dumps({"counts":c,"report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
