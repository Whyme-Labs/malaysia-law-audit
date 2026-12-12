#!/usr/bin/env python3
"""v119–120: independent v118 replay and physical-line continuing-only census.

A continuing rate is an explicit observation, not proof that a base
punishment is absent in the applicable law. Never assign a fallback.
"""
from __future__ import annotations
import argparse,json,re,unittest
from collections import Counter,defaultdict
from pathlib import Path
from reference_spans import ROOT,PIN,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id
from direct_offence_coverage_v86 import make_anchor
from root_replay_v109_v110 import read,parent_inventory
from nested_actor_tiers_v113_v114 import iter_anchors
from actor_duty_versioned_v117_v118 import SSM,CO,CAP,block

CONTROLS={
 "379":(13,"affd42e6a06d2a74938fd64ca4b8cb03e83fcf9e",500,[408],0),
 "388":(25,"c986be09d73a1a73a5a4cca6ac96166a2bad9669",500,[413],0),
 "390":(27,"d02c446fe8ce6698560d13113c4e5fd05882914f",500,[415],0),
 "391":(23,"e376efac204b4cec1fe6ff096da14756023565b7",500,[417],0),
 "412":(5,"90551c827daec9f5d949a30d15acdb0df84dc8ef",1000,[436],0),
 "415":(23,"bca6ce213c34cbddb724a23741f5632233853f70",500,[440],1),
 "418":(13,"3835b41816e21f50ea570347f030254bfe1b64e3",500,[446],0),
 "419":(29,"d3a2953484edf2bcce6c10df24fc80babbc24e8f",500,[447],0),
 "421":(25,"ab4b25fd9cb74446734eb8a305888c14e79d2c53",500,[449],1),
 "425":(31,"8241f489e527fc66ef559b0c0c63b35ed2897000",500,[453],1),
 "427":(23,"9eb795e76baf0c09c6610e2a7ea744b148d50a74",1000,[455],0),
 "428":(17,"ec46b553e4ce925d93117f257e6f15f150e07e88",1000,[455,456],0)}
CUE=re.compile(r"\b(?P<decl>commits? an offence|shall be guilty of an offence|is guilty of an offence)(?P<join>,? and,? )(?P<condition>in the case of (?:a )?continuing offence)\b",re.I)
RATE=re.compile(r", to a further fine (?P<kind>not exceeding|of) (?P<amount>[a-z0-9 ,\-]+?) ringgit (?P<unit>for each day|for every day) (?:during which )?the offence continues after conviction\.",re.I)
LOCAL=re.compile(r"(?P<actor>A judicial manager|Any person|Every receiver or receiver and manager|The receiver or receiver and manager|The company, the judicial manager and every officer) who(?P<guard>, without reasonable excuse,)? contravenes? (?P<target>subsections? \([1-9]\d*[A-Za-z]*\)(?: (?:or|and) \([1-9]\d*[A-Za-z]*\))?|this section|any obligation imposed by this section) ")
SMALL=dict(zip("one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(),range(1,20)))
TENS=dict(zip("twenty thirty forty fifty sixty seventy eighty ninety".split(),range(20,100,10)))
def numeric(s):
    # Independent recursive place-value grammar, not a call to the discovery parser.
    if re.fullmatch(r"[1-9]\d*|[1-9]\d{0,2}(?:,\d{3})+",s):return int(s.replace(",",""))
    w=s.lower().replace("-"," ").split()
    def small(a):
        if len(a)==1:return SMALL.get(a[0],TENS.get(a[0]))
        if len(a)==2 and a[0] in TENS and SMALL.get(a[1],0) in range(1,10):return TENS[a[0]]+SMALL[a[1]]
        if len(a)>=2 and a[1]=="hundred" and SMALL.get(a[0],0) in range(1,10):
            if len(a)==2:return SMALL[a[0]]*100
            z=a[2:];z=z[1:] if z[:1]==["and"] else z
            k=small(z) if z and "hundred" not in z else None
            return SMALL[a[0]]*100+k if k is not None and k<100 else None
        return None
    total=0
    for name,m in (("million",1000000),("thousand",1000)):
        if name not in w:continue
        if w.count(name)!=1:return None
        j=w.index(name);n=small(w[:j])
        if n is None:return None
        total+=n*m;w=w[j+1:]
        if w[:1]==["and"]:w=w[1:]
    if w:
        n=small(w)
        if n is None:return None
        total+=n
    return total if total>0 else None
def finish(r):
    r["id"]=exact_id(r);return r
def at(ls,i,a,b):return make_anchor(ls,i,a,b)
def source(src,r):
    ls,b,h=src.get(r["source_path"])
    require(b==r["source_blob"] and ("source_sha256" not in r or h==r["source_sha256"]),"source pin")
    return ls
def replay(src,d):
    v=d["v118"];p=d["v116"];old={r["prior_v86_id"]:r for r in p["cue_overlay"]};obs={r["id"]:r for r in v["observations"]}
    require(len(old)==len(v["cue_overlay"])==len({r["prior_v86_id"] for r in v["cue_overlay"]})==1283,"overlay count")
    require({r["prior_v86_id"] for r in v["cue_overlay"]}==set(old),"overlay identity")
    seen=set()
    for r in v["cue_overlay"]:
        require(r["id"]==exact_id(r) and r["prior_v116_overlay_id"]==old[r["prior_v86_id"]]["id"] and not r["legal_replay_eligible"],"overlay replay")
        if r["observation_id"]:
            q=obs[r["observation_id"]];require(q["prior_v86_id"]==r["prior_v86_id"] and q["disposition"]==r["disposition"],"observation join")
            require(q["id"] not in seen,"observation duplicated");seen.add(q["id"])
        else:require(r["disposition"]==old[r["prior_v86_id"]]["disposition"],"unmodified disposition")
    require(seen==set(obs) and len(obs)==27,"observations conserved")
    stats=Counter()
    for r in obs.values():
        require(r["id"]==exact_id(r) and r["prior_v116_overlay_id"]==old[r["prior_v86_id"]]["id"],"observation identity")
        ls=source(src,r);o=r["observation"]
        for a in iter_anchors(o):read(ls,a);stats["anchors_replayed"]+=1
        require(o["legal_effect"]=="unresolved" and not o["automatic_penalty_assignment"],"nonpromotion")
        for a in o["references"]:
            require(read(ls,a["target_anchor"]).upper()=="("+a["subsection"].upper()+")" and read(ls,a["observed_label_anchor"]).upper()==a["subsection"].upper(),"reference replay")
            stats["target_edges_replayed"]+=1
        for b in o["branches"]:
            if b["fine_upper_ringgit"] is None:
                require(b["base_anchor"] is None and b["base_status"]=="not_stated_in_clause" and r["disposition"]=="actor_duty_partial","partial base")
            else:
                require(numeric(read(ls,b["fine_anchor"]))==b["fine_upper_ringgit"]>0,"fine replay")
            if b["custody_upper_months"] is not None:
                n=numeric(read(ls,b["custody_anchor"]));u=read(ls,b["custody_unit_anchor"])
                require(n is not None and u in {"month","months","year","years"} and n*(12 if u.startswith("year") else 1)==b["custody_upper_months"],"custody replay")
            if (rate:=b["daily"]):
                require(numeric(read(ls,rate["amount_anchor"]))==rate["amount_ringgit"]>0 and read(ls,rate["unit_anchor"])=="for each day","daily replay")
                t=read(ls,rate["source_anchor"])
                require(("not exceeding" in t)==(rate["amount_kind"]=="ceiling") and t.endswith("after conviction"),"daily scope")
                stats["daily_branches_replayed"]+=1
            stats["tiers_replayed"]+=1
        if r["section"]=="264" and r["instrument"]=="777":
            require(read(ls,o["pairing_anchor"])=="respectively" and [x["target_index"] for x in o["actor_target_pairs"]]==[0,1] and [x["subsection"] for x in o["references"]]==["1","4"],"respectively pairing")
            require([read(ls,x["actor_part"]) for x in o["actor_target_pairs"]]==["Any person who is","any firm which is appointed as an auditor"],"actor source")
            stats["respectively_pairs_replayed"]+=2
        stats["observations_replayed"]+=1
    require(stats["tiers_replayed"]==29 and stats["observations_replayed"]==27 and stats["respectively_pairs_replayed"]==2,"replay totals")
    # The two newer publication observations remain anchored to their
    # distinct historical records, not a synthetic amendment operation.
    hist={r["id"]:r for r in p["historical_wording_review"]}
    for r in v["versioned_wording_evidence"]:
        require(r["id"]==exact_id(r) and r["prior_v116_id"] in hist,"version lineage")
        oldr=hist[r["prior_v116_id"]];ls=source(src,oldr)
        require(read(ls,oldr["phrase_anchor"])=="commits of an offence" and r["section"]==oldr["section"] and r["pinned_version_unchanged"],"version pin")
        require(r["new_publication"]["extra_of_present"]==(r["section"]=="256Q") and r["formal_correction_authority"]=="unresolved","version distinction")
        stats["version_records_replayed"]+=1
    require(stats["version_records_replayed"]==2,"version count")
    m=v["mixed_address_evidence"];require(m["id"]==exact_id(m) and m["derived_applicant_obligation"]=="unresolved","mixed evidence")
    prior=next(r for r in p["observations"] if r["id"]==m["prior_v116_id"]);ls=source(src,prior)
    require(len(m["resolved_addresses"])==2,"mixed count")
    for r in m["resolved_addresses"]:
        t,b,_=src.get(r["target_path"]);require(b==r["target_blob"],"mixed target blob")
        require(read(t,r["target_label_anchor"])==r["typed_address"][-1] and read(ls,r["reference_anchor"]) in {"214(3)","214A(4)(b)"},"typed label")
        for a in r["target_text_parts"]:read(t,a)
        stats["mixed_addresses_replayed"]+=1
    return dict(stats)
def observe_line(ls,i,m,root,inv):
    line=ls[i];tail=RATE.fullmatch(line,m.end())
    o={"declaration_anchor":at(ls,i,*m.span("decl")),"join_anchor":at(ls,i,*m.span("join")),
       "continuing_condition_anchor":at(ls,i,*m.span("condition")),"cue_anchor":at(ls,i,*m.span()),
       "disposition":"immediate_continuing_wording_review","base_penalty_in_clause":"not_established",
       "base_penalty_in_applicable_law":"unknown","automatic_fallback_assignment":False,"legal_replay_eligible":False}
    if not tail:return o
    n=numeric(tail["amount"])
    if n is None or n<=0:return o
    o.update(disposition="daily_rate_observed_scope_unresolved",daily_rate_ringgit=n,
             rate_kind="ceiling" if tail["kind"].lower()=="not exceeding" else "fixed",
             daily_rate_anchor=at(ls,i,*tail.span()),amount_anchor=at(ls,i,*tail.span("amount")),
             unit_anchor=at(ls,i,*tail.span("unit")),after_conviction_explicit=True)
    if root["root_state"]!="single_verified_root" or inv is None:return o
    parents=[(k,a) for k,a in inv.items() if a["line"]==i+1]
    if len(parents)!=1:return o
    j,off,par,extra=block(ls,inv,i+1)
    if j!=i or extra or off>=m.start():return o
    prefix=LOCAL.fullmatch(line,off,m.start())
    if not prefix:return o
    target=prefix["target"];members=[]
    if target.startswith(("subsection ","subsections ")):
        for x in re.finditer(r"\(([1-9]\d*[A-Za-z]*)\)",target):
            k=x[1].upper()
            if k not in inv:return o
            members.append({"subsection":k,"target_anchor":at(ls,i,prefix.start("target")+x.start(),prefix.start("target")+x.end()),"label_anchor":inv[k]})
        if len(members)!=len({x["subsection"] for x in members}):return o
        kind="local_subsection_references"
        o["local_target_connector"]="and" if " and " in target else "or" if " or " in target else None
    elif target=="this section":kind="whole_section_reference"
    else:kind="any_obligation_under_whole_section"
    o.update(disposition="closed_scoped_daily_only_clause",base_penalty_in_clause="not_stated_in_closed_clause",
             parent_anchor=par,actor_anchor=at(ls,i,*prefix.span("actor")),trigger_target_anchor=at(ls,i,*prefix.span("target")),
             reasonable_excuse_anchor=at(ls,i,*prefix.span("guard")) if prefix["guard"] else None,
             target_kind=kind,local_targets=members,source_clause_anchor=at(ls,i,0,len(line)))
    return o
def census(src,d):
    roots=d["v93"]["file_root_inventory"];require(len(roots)==len({r["source_path"] for r in roots})==31457,"principal denominator")
    orig=defaultdict(list)
    for q in d["v86"]["cue_ledger"]:orig[(q["path"],q["cue_anchor"]["line"])].append(q)
    partial={(r["source_path"],r["observation"]["source_parent_anchor"]["line"]):r for r in d["v118"]["observations"] if r["disposition"]=="actor_duty_partial"}
    require(len(partial)==3,"v118 partial identities")
    cat=defaultdict(list)
    for r in d["v104"]["general_penalty_catalogue"]:
        require(r["id"]==exact_id(r),"catalogue identity")
        cat[r["instrument_folder"]].append(r["id"])
    general=d["v118"]["general_penalty_dependency"]
    require(general["id"]==exact_id(general) and not general["automatic_assignment"],"general penalty identity")
    rows=[];controls=set();linked=set()
    for root in sorted(roots,key=lambda r:r["source_path"]):
        p=root["source_path"];ls,b,h=src.get(p)
        require(b==root["source_blob"] and h==root["source_sha256"],"pinned inventory")
        for i,line in enumerate(ls):
            for m in CUE.finditer(line):
                inv=parent_inventory(ls,root["file_section"]) if root["root_state"]=="single_verified_root" else None
                o=observe_line(ls,i,m,root,inv);key=(p,i+1)
                q=orig.get(key,[])
                row={"source_path":p,"source_blob":b,"source_sha256":h,"root_id":root["id"],"section":root["file_section"],
                     "same_line_fixed_cue_ids":[r["id"] for r in q],"prior_partial_id":None,
                     "general_penalty_candidate_ids":sorted(cat.get(p.rsplit("/",1)[0],[])),
                     "observation":o,"legal_effect":"unresolved","legal_replay_eligible":False}
                if key in partial:
                    r=partial[key];require(r["source_blob"]==b and o["disposition"]=="closed_scoped_daily_only_clause" and o["daily_rate_ringgit"]==r["observation"]["branches"][0]["daily"]["amount_ringgit"],"prior partial replay")
                    row["prior_partial_id"]=r["id"];linked.add(r["id"])
                sec=root["file_section"];c=CONTROLS.get(sec) if p.startswith(CO) else None
                if c and i+1==c[0]:
                    require(sec not in controls and b==c[1] and o["disposition"]==("daily_rate_observed_scope_unresolved" if sec=="388" else "closed_scoped_daily_only_clause") and o["daily_rate_ringgit"]==c[2] and o["rate_kind"]=="ceiling" and len(q)==c[4],"image control "+sec)
                    controls.add(sec);row.update(page_image_evidence={"url":SSM,"edition":"2025-01-31 updated text","printed_pages":c[3],"printed_subsection":"5" if sec=="388" else read(ls,o["parent_anchor"]),"scope_note":"physical continuation repeats (2); do not override strict parent inventory" if sec=="388" else None},
                                                   v118_general_penalty_dependency_id=general["id"],fallback_status="unresolved_when_daily_rate_express")
                for a in iter_anchors(o):read(ls,a)
                rows.append(finish(row))
        src.cache.pop(p,None)
    require(controls==set(CONTROLS) and linked=={r["id"] for r in partial.values()},"image and lineage coverage")
    require(len(rows)==len({r["id"] for r in rows}),"occurrence IDs")
    c=Counter(r["observation"]["disposition"] for r in rows)
    require(sum(c.values())==len(rows),"occurrence conservation")
    return rows,dict(c)
def lean_text(rows):
    # Unknown is distinct from verified absence. An observed daily rate does
    # not settle the general-penalty condition. No operative-law inference.
    out=["namespace ContinuingOnlyV119V120",
         "inductive BaseEvidence where | present | verifiedAbsent | unknown deriving DecidableEq",
         "inductive DailyEvidence where | observed | unresolved deriving DecidableEq",
         "inductive Disposition where | lexical | rateUnscoped | closedDaily deriving DecidableEq",
         "def mayApplyFallback (b : BaseEvidence) (explicitDaily : DailyEvidence) (guardProven : Bool) : Bool := (b == BaseEvidence.verifiedAbsent) && (explicitDaily == DailyEvidence.unresolved) && guardProven",
         "theorem unknown_with_daily (g : Bool) : mayApplyFallback BaseEvidence.unknown DailyEvidence.observed g = false := by cases g <;> decide",
         "theorem daily_does_not_authorize (b : BaseEvidence) (g : Bool) : mayApplyFallback b DailyEvidence.observed g = false := by cases b <;> cases g <;> decide",
         "theorem no_guard_no_assignment (b : BaseEvidence) (d : DailyEvidence) : mayApplyFallback b d false = false := by cases b <;> cases d <;> decide",
         "theorem fixed_inventory : (682 : Nat) + 601 = 1283 := by decide",
         "def legalReplayEligible (_ : Disposition) : Bool := false",
         "theorem no_promotion (d : Disposition) : legalReplayEligible d = false := rfl"]
    controls=[r for r in rows if "page_image_evidence" in r];require(len(controls)==12,"control count")
    nums=[r["observation"]["daily_rate_ringgit"] for r in controls];require(Counter(nums)=={500:9,1000:3},"rate controls")
    out+=["def imageVerifiedRates : List Nat := ["+", ".join(map(str,nums))+"]",
          "theorem twelve_controls : imageVerifiedRates.length = 12 := by decide",
          "theorem nine_500 : (imageVerifiedRates.filter (fun n => n == 500)).length = 9 := by decide",
          "theorem three_1000 : (imageVerifiedRates.filter (fun n => n == 1000)).length = 3 := by decide",
          "end ContinuingOnlyV119V120",""]
    return "\n".join(out)
class Tests(unittest.TestCase):
    def test_amount(self):
        for a,n in (("two hundred and fifty thousand",250000),("five hundred",500),("one million",1000000),("twelve",12),("1,000",1000)):
            self.assertEqual(numeric(a),n)
        self.assertIsNone(numeric("two hundred hundred"));self.assertIsNone(numeric("one thousand nonsense"))
    def test_immediate(self):
        a="Any person who contravenes this section commits an offence and, in the case of a continuing offence, to a further fine not exceeding five hundred ringgit for each day during which the offence continues after conviction."
        m=CUE.search(a);self.assertIsNotNone(m);self.assertIsNotNone(RATE.fullmatch(a,m.end()))
        b=a.replace("offence and, in","offence, and in");n=CUE.search(b);self.assertIsNotNone(n);self.assertIsNotNone(RATE.fullmatch(b,n.end()))
        self.assertIsNone(CUE.search(a.replace("and, in the case","and shall be liable to a fine of one hundred ringgit and, in the case")))
        self.assertIsNone(RATE.fullmatch(a.replace("after conviction","before conviction"),m.end()))
    def test_guard(self):
        self.assertIsNone(LOCAL.fullmatch("Any person who is not licensed contravenes this section "))
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path);names=("v86","v93","v104","v116","v118")
    for k in names+("output","lean"):p.add_argument("--"+k,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.output,a.lean,*[getattr(a,k) for k in names])),"inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw={k:getattr(a,k).read_bytes() for k in names};d={k:json.loads(v) for k,v in raw.items()}
    for k,v in d.items():require(v["version"]=="v0."+k[1:] and v["corpus_revision"]==PIN and v["research_revision"]==rev,"input revision "+k)
    for k in ("v86","v93","v116"):require(d["v118"]["input_hashes"][k]==sha256(raw[k]),"v118 hash chain")
    require(d["v118"]["counts"]["total_bound_cues"]==682 and d["v118"]["counts"]["remaining_unbound_cues"]==601,"v118 fixed baseline")
    stats=replay(src,d);rows,dispositions=census(src,d);lean=lean_text(rows)
    counts={**stats,"principal_files_screened":31457,"physical_line_occurrences":len(rows),"occurrence_dispositions":dispositions,
            "image_verified_controls":12,"fixed_cue_linked_controls":3,"outside_fixed_cue_controls":9,
            "original_cues_preserved":1283,"total_bound_cues_preserved":682,"remaining_unbound_cues_preserved":601,
            "new_bound_cues":0,"automatic_fallback_assignments":0,"confirmed_legal_defects":0,"legal_replay_eligible":0}
    report={"version":"v0.120","research_revision":rev,"corpus_revision":PIN,"input_hashes":{k:sha256(v) for k,v in raw.items()},
            "counts":counts,"continuing_only_occurrences":rows,"lean_sha256":sha256(lean.encode()),
            "limits":"Bounded exact English immediate-continuing physical-line grammar, not exhaustive of legal penalty gaps. No legal effect or automatic general penalty selection."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(lean)
    print(json.dumps({"counts":counts,"report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
