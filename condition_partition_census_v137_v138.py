#!/usr/bin/env python3
"""v137–138: narrow corpus-wide sibling-condition partition census.

A pair is admitted only inside a verified physical parent and one explicit
alphabetic category. Numerical thresholds use a nonnegative dense scalar
abstraction with integral boundaries. No legal or factual satisfiability
claim; no new fixed cues or automatic applicability.
"""
from __future__ import annotations
import argparse,itertools,json,re,unittest
from collections import Counter,defaultdict
from pathlib import Path
from reference_spans import ROOT,PIN,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id
from root_replay_v109_v110 import read,parent_inventory
from actor_duty_versioned_v117_v118 import at,whole
from nested_actor_tiers_v113_v114 import iter_anchors
from notice_annotated_sanctions_v121_v122 import value,W

ROMAN=re.compile(r"^\((?P<label>i|ii)\) ")
CAT=re.compile(r"^\((?P<label>[a-z])\) .+? ?—$")
ALPHA=re.compile(r"^\([a-z]\) ")
CHILD=re.compile(r"^\([A-Z]\) ")
MENTAL_CUE=re.compile(r"^\((?:i|ii)\) where the act is done (?:with|without) (?:the )?intent\b")
MENTAL=re.compile(r"^\((?P<label>i|ii)\) (?P<condition>where the act is done (?P<ip>with|without) (?P<article>the )?intent to (?P<intent>.+?) (?P<op>and|or) (?P<kp>with|without) knowledge that (?P<knowledge>.+?))(?P<end>—$|, (?:be punished|be liable|to a fine)\b)")
QUANTITY=r"(?:volume|amount|number|value|weight|area|duration|length)"
THRESHOLD_CUE=re.compile(r"^\((?:i|ii)\) where the "+QUANTITY+r" is ")
UNITS=r"(?:cubic metres|square metres|cubic centimetres|square kilometres|kilometres|kilograms|centimetres|millimetres|hectares|ringgit|metres|litres|tonnes|months|weeks|years|hours|days|units|persons|grams)"
REL=r"(?:not less than|not more than|not exceeding|less than|more than|at least|at most|equal to)"
THRESHOLD=re.compile(r"^\((?P<label>i|ii)\) (?P<condition>where the (?P<quantity>"+QUANTITY+r") is (?:(?P<rel>"+REL+r") )?(?P<amount>(?:[1-9][0-9,]*|"+W+r")) (?P<unit>"+UNITS+r")(?: (?P<suffix>or more|or less))?)(?P<end>—$|, )")
OPS={"less than":"lt","not less than":"ge","at least":"ge","more than":"gt","not more than":"le",
     "not exceeding":"le","at most":"le","equal to":"eq","or more":"ge","or less":"le"}
AMEND="acts/2022/a1667-national-forestry-amendment/s-009.md"

def finish(r):
    r["id"]=exact_id(r);return r
def mental_parse(ls,i):
    m=MENTAL.match(ls[i])
    if not m:return None
    if m["ip"]!=m["kp"]:return None
    if any(x in m[k] for k in ("intent","knowledge") for x in ("with knowledge that","without knowledge that","—")):return None
    return {"family":"mental","label":m["label"],"condition_anchor":at(ls,i,0,m.span("condition")),
            "intent_operand_anchor":at(ls,i,0,m.span("intent")),"knowledge_operand_anchor":at(ls,i,0,m.span("knowledge")),
            "operator_anchor":at(ls,i,0,m.span("op")),"intent_polarity_anchor":at(ls,i,0,m.span("ip")),
            "knowledge_polarity_anchor":at(ls,i,0,m.span("kp")),"operator":m["op"],
            "polarity":"positive" if m["ip"]=="with" else "negative","article":m["article"] or ""}
def threshold_parse(ls,i):
    m=THRESHOLD.match(ls[i])
    if not m:return None
    if bool(m["rel"])==bool(m["suffix"]):return None
    n=value(m["amount"])
    if n is None or n<=0:return None
    return {"family":"threshold","label":m["label"],"condition_anchor":at(ls,i,0,m.span("condition")),
       "quantity_anchor":at(ls,i,0,m.span("quantity")),"amount_anchor":at(ls,i,0,m.span("amount")),
       "unit_anchor":at(ls,i,0,m.span("unit")),"comparison_anchor":at(ls,i,0,m.span("rel" if m["rel"] else "suffix")),
       "quantity":m["quantity"],"unit":m["unit"],"threshold":n,"comparison":OPS[m["rel"] or m["suffix"]]}
def category_boundary(line):
    # (i) is both an alphabetic and a Roman label. Only the exact
    # supported Roman-condition cue disambiguates it here; other (i)
    # lines remain conservative boundaries.
    return ALPHA.match(line) is not None and not (MENTAL_CUE.match(line) or THRESHOLD_CUE.match(line))
def scope_of(ls,i,inv):
    if inv is None:return None
    before=[(k,a) for k,a in inv.items() if a["line"]<=i+1]
    if not before:return None
    p,pa=max(before,key=lambda x:x[1]["line"])
    stop=min([a["line"]-1 for a in inv.values() if a["line"]>i+1]+[len(ls)])
    # Search within this subsection only, nearest alphabetic marker wins.
    aa=[j for j in range(pa["line"],i) if category_boundary(ls[j])]
    if not aa:return None
    j=aa[-1];m=CAT.fullmatch(ls[j])
    if m is None:return None
    end=min([k for k in range(j+1,stop) if category_boundary(ls[k])]+[stop])
    # Require closed literal sibling grammar, not a category inferred from indentation.
    return {"parent":p,"parent_anchor":pa,"category":m["label"],"category_anchor":whole(ls,j),
            "category_line_index":j,"end_index":end}
def adjacency(ls,i,j,scope):
    k=scope["category_line_index"];end=scope["end_index"]
    if not k<i<j<end:return False
    if any(ls[n].strip() for n in range(k+1,i)):return False
    # Only uppercase labelled children may intervene. Unsupported continuations
    # are retained as lexical candidates instead of paired automatically.
    between=[n for n in range(i+1,j) if ls[n].strip()]
    if any(CHILD.match(ls[n]) is None for n in between):return False
    if len({ls[n][1] for n in between})!=len(between):return False
    if any(ls[n].strip() for n in range(j+1,end)):return False
    return True
def op(a,b,k):
    return (a or b) if k=="or" else (a and b)
def mental_table(pos,neg):
    return [{"intent":i,"knowledge":k,"first":op(i,k,pos),"second":op(not i,not k,neg)}
      for i,k in itertools.product((False,True),repeat=2)]
def threshold_truth(x,t,k):
    t=2*t
    return {"lt":x<t,"le":x<=t,"gt":x>t,"ge":x>=t,"eq":x==t}[k]
def threshold_table(a,b):
    # Twice the scalar coordinate, using half-unit witnesses. For positive
    # integral cutoffs the sample intersects every nonnegative cell induced by
    # the two cutoffs, including equality points and the final unbounded cell.
    ts=[a["threshold"],b["threshold"]]
    samples=sorted({0,2*max(ts)+2,*[2*t+d for t in ts for d in (-1,0,1) if 2*t+d>=0]})
    return [{"coordinate_times_two":x,"first":threshold_truth(x,a["threshold"],a["comparison"]),
        "second":threshold_truth(x,b["threshold"],b["comparison"])} for x in samples]
def outcome(tab):
    overlap=[i for i,x in enumerate(tab) if x["first"] and x["second"]]
    gaps=[i for i,x in enumerate(tab) if not x["first"] and not x["second"]]
    result="overlap_and_gap" if overlap and gaps else "overlap" if overlap else "gap" if gaps else "partition"
    return {"classification":result,"overlap_sample_indices":overlap,"gap_sample_indices":gaps}
def pair_model(ls,a,b):
    if a["family"]!=b["family"] or a["label"]!="i" or b["label"]!="ii":return None
    if a["family"]=="mental":
        if a["polarity"]!="positive" or b["polarity"]!="negative" or a["article"]!=b["article"]:return None
        if any(read(ls,a[k])!=read(ls,b[k]) for k in ("intent_operand_anchor","knowledge_operand_anchor")):return None
        tab=mental_table(a["operator"],b["operator"]);model="two_independent_boolean_variables"
    else:
        if a["quantity"]!=b["quantity"] or a["unit"]!=b["unit"]:return None
        tab=threshold_table(a,b);model="nonnegative_dense_scalar_integral_thresholds_half_unit_samples"
    return {"model":model,"samples":tab,**outcome(tab),"actual_factual_satisfiability":"unresolved",
            "legal_precedence":"unresolved","confirmed_legal_defect":False,"legal_replay_eligible":False}
def old_pairs(v):
    pairs={}
    for r in v["observations"]:
        for x in r["observation"]["overlap_pairs"]:
            require(x["id"]==exact_id(x),"v134 pair ID")
            key=(r["source_path"],x["positive_condition_anchor"]["line"],x["negative_condition_anchor"]["line"])
            require(key not in pairs,"v134 pair uniqueness")
            pairs[key]=(r,x)
    require(len(pairs)==8,"v134 pair inventory")
    return pairs
def census(src,roots,v134):
    old=old_pairs(v134);linked=set();candidates=[];pairs=[]
    for r in sorted(roots,key=lambda x:x["source_path"]):
        p=r["source_path"];ls,b,h=src.get(p)
        require(b==r["source_blob"] and h==r["source_sha256"],"source pin "+p)
        found=[(i,"mental" if MENTAL_CUE.match(l) else "threshold") for i,l in enumerate(ls) if MENTAL_CUE.match(l) or THRESHOLD_CUE.match(l)]
        if not found:
            src.cache.pop(p,None);continue
        require(r["id"]==exact_id(r),"candidate root")
        inv=parent_inventory(ls,r["file_section"]) if r["root_state"]=="single_verified_root" else None
        groups=defaultdict(list);local=[]
        for i,family in found:
            a=(mental_parse if family=="mental" else threshold_parse)(ls,i)
            s=scope_of(ls,i,inv)
            c={"source_path":p,"source_blob":b,"source_sha256":h,"prior_v93_root_id":r["id"],
               "source_line_anchor":whole(ls,i),"family":family,"parsed":a,"scope":s,
               "disposition":"lexical_unparsed" if a is None else "scope_unresolved" if s is None else "sibling_unpaired",
               "paired_observation_id":None,"legal_replay_eligible":False}
            local.append(c)
            if a and s:groups[(family,s["parent"],s["category_line_index"])].append((i,c))
        for _,group in sorted(groups.items()):
            if len(group)!=2:continue
            (i,a),(j,b1)=group;s=a["scope"]
            if not adjacency(ls,i,j,s):continue
            m=pair_model(ls,a["parsed"],b1["parsed"])
            if m is None:
                a["disposition"]=b1["disposition"]="sibling_operands_or_units_unmatched";continue
            key=(p,i+1,j+1);prior=old.get(key)
            if prior:
                obs,x=prior
                require(a["parsed"]["condition_anchor"]==x["positive_condition_anchor"] and b1["parsed"]["condition_anchor"]==x["negative_condition_anchor"],"v134 anchor replay")
                require(m["classification"]=="overlap" and len(m["overlap_sample_indices"])==x["overlap_witness_count"]==2,"v134 result replay")
                linked.add(key)
            q=finish({"source_path":p,"source_blob":b,"source_sha256":h,"prior_v93_root_id":r["id"],
                "parent_anchor":s["parent_anchor"],"category_anchor":s["category_anchor"],
                "first":a["parsed"],"second":b1["parsed"],"assessment":m,
                "prior_v134_observation_id":prior[0]["id"] if prior else None,"prior_v134_pair_id":prior[1]["id"] if prior else None,
                "legal_replay_eligible":False})
            for x in iter_anchors(q):read(ls,x)
            pairs.append(q)
            for c in (a,b1):
                c["disposition"]="paired_literal_model";c["paired_observation_id"]=q["id"]
        for c in local:
            for a in iter_anchors(c):read(ls,a)
            candidates.append(finish(c))
        src.cache.pop(p,None)
    require(linked==set(old),"all eight prior overlap pairs independently located")
    require(len(candidates)==len({r["id"] for r in candidates}),"candidate identity")
    require(len(pairs)==len({r["id"] for r in pairs}),"pair identity")
    require(sum(r["disposition"]=="paired_literal_model" for r in candidates)==2*len(pairs),"candidate pair conservation")
    return candidates,pairs
def amendment_control(src,v124):
    # Separate enacted amendment payload, outside principal-file denominator.
    prior=next(r for r in v124["forestry_versions"] if r["principal_section"]=="15")
    require(prior["id"]==exact_id(prior) and prior["source_path"]==AMEND,"prior amendment")
    ls,b,h=src.get(AMEND)
    require(b==prior["source_blob"]=="35f04047b57e595bc5a8ee0ffccbc5a13cc37941" and h==prior["source_sha256"],"amendment pin")
    p=prior["enacted_payloads"][0];a=p["tiers"][0]["condition_anchor"];c=p["tiers"][1]["condition_anchor"]
    i=a["line"]-1;j=c["line"]-1
    require(j>i and ls[i-2]=="(a) in relation to a major forest produce—" and ls[p["quote_anchor"]["line"]-1].startswith("“(2)"),"amendment category")
    require(all(not x.strip() for x in ls[i+1:j]),"amendment sibling boundary")
    first=threshold_parse(ls,i);second=threshold_parse(ls,j)
    require(first is not None and second is not None and first["quantity"]==second["quantity"]=="volume" and first["unit"]==second["unit"]=="cubic metres","volume conditions")
    require((first["threshold"],first["comparison"],second["threshold"],second["comparison"])==(5,"lt",5,"ge"),"volume cutoff")
    m=pair_model(ls,first,second);require(m is not None and m["classification"]=="partition","volume partition")
    return finish({"source_path":AMEND,"source_blob":b,"source_sha256":h,"prior_v124_id":prior["id"],
       "namespace":"enacted_amendment_payload_not_principal_census","quote_anchor":p["quote_anchor"],
       "category_anchor":whole(ls,i-2),"first":first,"second":second,"assessment":m,
       "scope_current_applicability":"unresolved","legal_replay_eligible":False})
def run(src,d):
    v=d["v136"];base=v["cue_overlay"];roots=d["v93"]["file_root_inventory"]
    require(len(roots)==len({r["source_path"] for r in roots})==31457,"principal inventory")
    require(v["counts"]["total_bound_cues_preserved"]==752 and v["counts"]["remaining_lexical_only_cues_preserved"]==373,"binding baseline")
    require(len(base)==len({r["prior_v86_id"] for r in base})==1283 and all(r["id"]==exact_id(r) and not r["legal_replay_eligible"] for r in base),"cue identity")
    require([r["prior_v134_overlay_id"] for r in base]==[r["id"] for r in d["v134"]["cue_overlay"]],"v136 lineage")
    candidates,pairs=census(src,roots,d["v134"]);ctrl=amendment_control(src,d["v124"])
    c=Counter(x["disposition"] for x in candidates);p=Counter(r["assessment"]["classification"] for r in pairs)
    require(sum(c.values())==len(candidates) and sum(p.values())==len(pairs),"disposition partition")
    counts={"principal_files_screened":31457,"physical_line_candidates":len(candidates),"candidate_dispositions":dict(c),
       "paired_condition_models":len(pairs),"pair_classifications":dict(p),"mental_pairs":sum(r["first"]["family"]=="mental" for r in pairs),
       "threshold_pairs":sum(r["first"]["family"]=="threshold" for r in pairs),"v134_pairs_replayed":sum(r["prior_v134_pair_id"] is not None for r in pairs),
       "additional_literal_pairs":sum(r["prior_v134_pair_id"] is None for r in pairs),
       "separate_amendment_partition_controls":1,"original_cues_preserved":1283,"total_bound_cues_preserved":752,
       "remaining_unbound_cues_preserved":531,"remaining_lexical_only_cues_preserved":373,
       "automatic_legal_determinations":0,"confirmed_legal_defects":0,"legal_replay_eligible":0}
    return counts,candidates,pairs,ctrl,[r["id"] for r in base]
def lean(c,pairs,ctrl):
    out=["set_option maxRecDepth 4096","namespace ConditionPartitionV137V138",
      "inductive Join where | disj | conj deriving DecidableEq",
      "def evalJoin (j : Join) (a b : Bool) : Bool := match j with | Join.disj => a || b | Join.conj => a && b",
      "def overlap (p n : Join) (i k : Bool) : Bool := evalJoin p i k && evalJoin n (!i) (!k)",
      "def gap (p n : Join) (i k : Bool) : Bool := !(evalJoin p i k || evalJoin n (!i) (!k))",
      "theorem or_or_overlap (i k : Bool) : overlap Join.disj Join.disj i k = (i != k) := by cases i <;> cases k <;> decide",
      "theorem and_and_gap (i k : Bool) : gap Join.conj Join.conj i k = (i != k) := by cases i <;> cases k <;> decide",
      "theorem or_and_disjoint (i k : Bool) : overlap Join.disj Join.conj i k = false := by cases i <;> cases k <;> decide",
      "theorem or_and_complete (i k : Bool) : gap Join.disj Join.conj i k = false := by cases i <;> cases k <;> decide",
      "theorem and_or_disjoint (i k : Bool) : overlap Join.conj Join.disj i k = false := by cases i <;> cases k <;> decide",
      "theorem and_or_complete (i k : Bool) : gap Join.conj Join.disj i k = false := by cases i <;> cases k <;> decide",
      "inductive Region where | below | equal | above deriving DecidableEq",
      "def less (r : Region) : Bool := r == Region.below",
      "def ge (r : Region) : Bool := r != Region.below",
      "theorem equal_cutoff_partition (r : Region) : ((less r || ge r) = true) ∧ ((less r && ge r) = false) := by cases r <;> decide",
      "def mayPromote (_ : Bool) : Bool := false",
      "theorem abstract_witness_no_legal_promotion (b : Bool) : mayPromote b = false := rfl",
      "theorem fixed_cues : (752 : Nat) + 531 = 1283 := by decide",
      f"theorem paired_lines : ({c['paired_condition_models']} : Nat) * 2 = {c['candidate_dispositions'].get('paired_literal_model',0)} := by decide",
      f"theorem prior_pairs : ({c['v134_pairs_replayed']} : Nat) = 8 := by decide",
      f"theorem census_partition : ({sum(c['candidate_dispositions'].values())} : Nat) = {c['physical_line_candidates']} := by decide",
      "end ConditionPartitionV137V138",""]
    return "\n".join(out)
class Tests(unittest.TestCase):
    def test_mental_joins(self):
        for p,n,k in (("or","or","overlap"),("and","and","gap"),("or","and","partition"),("and","or","partition")):
            self.assertEqual(outcome(mental_table(p,n))["classification"],k)
    def test_thresholds(self):
        a={"threshold":5,"comparison":"lt"};b={"threshold":5,"comparison":"ge"}
        self.assertEqual(outcome(threshold_table(a,b))["classification"],"partition")
        b["comparison"]="gt";self.assertEqual(outcome(threshold_table(a,b))["classification"],"gap")
        b["comparison"]="ge";a["comparison"]="le";self.assertEqual(outcome(threshold_table(a,b))["classification"],"overlap")
        a["comparison"]="lt";b["threshold"]=7;self.assertEqual(outcome(threshold_table(a,b))["classification"],"gap")
    def test_exact_operands(self):
        ls=["(i) where the act is done with the intent to test the item or with knowledge that the act is unlawful—",
            "(ii) where the act is done without the intent to test the item or without knowledge that the act is unlawful, be punished"]
        a=mental_parse(ls,0);b=mental_parse(ls,1)
        self.assertEqual(pair_model(ls,a,b)["classification"],"overlap")
        ls[1]=ls[1].replace("test the item","test another item");b=mental_parse(ls,1)
        self.assertIsNone(pair_model(ls,a,b))
    def test_units(self):
        ls=["(i) where the volume is less than five cubic metres, be liable",
            "(ii) where the volume is five cubic centimetres or more, be liable"]
        a=threshold_parse(ls,0);b=threshold_parse(ls,1);self.assertIsNone(pair_model(ls,a,b))
    def test_roman_i_not_category(self):
        ls=["1. (1) Example.","(a) Category—",
            "(i) where the act is done with the intent to test the item or with knowledge that the act is unlawful—",
            "(A) Nested",
            "(ii) where the act is done without the intent to test the item or without knowledge that the act is unlawful, be punished",
            "(b) Other—"]
        inv={"1":at(ls,0,0,(4,5))}
        a=scope_of(ls,2,inv);b=scope_of(ls,4,inv)
        self.assertEqual(a,b);self.assertEqual(a["category"],"a")
        self.assertTrue(adjacency(ls,2,4,a))
        self.assertTrue(category_boundary("(i) ordinary alphabetic branch—"))
    def test_scope_boundary(self):
        ls=["1. (1) Example.","(a) Category—","(i) Example","(A) Nested","(ii) Example","(b) Other—"]
        self.assertTrue(adjacency(ls,2,4,{"category_line_index":1,"end_index":5}))
        self.assertFalse(adjacency(ls,2,4,{"category_line_index":1,"end_index":4}))
        ls[3]="unlabelled continuation";self.assertFalse(adjacency(ls,2,4,{"category_line_index":1,"end_index":5}))
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    names=("v93","v124","v134","v136")
    for k in names+("output","lean"):p.add_argument("--"+k,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.output,a.lean,*[getattr(a,k) for k in names])),"inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw={k:getattr(a,k).read_bytes() for k in names};d={k:json.loads(v) for k,v in raw.items()}
    for k,v in d.items():require(v["version"]=="v0."+k[1:] and v["corpus_revision"]==PIN and v["research_revision"]==rev,"revision "+k)
    for k in ("v93","v134"):require(d["v136"]["input_hashes"][k]==sha256(raw[k]),"v136 chain")
    c,cs,ps,ctrl,ov=run(src,d);proof=lean(c,ps,ctrl)
    report={"version":"v0.138","research_revision":rev,"corpus_revision":PIN,"input_hashes":{k:sha256(v) for k,v in raw.items()},
        "counts":c,"physical_line_candidates":cs,"literal_pairs":ps,"separate_amendment_control":ctrl,
        "preserved_v136_overlay_ids":ov,"lean_sha256":sha256(proof.encode()),
        "limits":"Bounded exact physical sibling grammar and abstract truth/threshold models; not a comprehensive legal contradiction audit, no factual satisfiability or legal interpretation."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(proof)
    print(json.dumps({"counts":c,"report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
