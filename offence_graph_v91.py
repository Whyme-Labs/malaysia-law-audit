#!/usr/bin/env python3
"""v91: typed consolidated source-observation graph, with finite Lean inventory.

A graph edge is an observed extracted reference, not legal applicability.
Pair screening compares literal numerical/tier observations, not legal elements.
"""
from __future__ import annotations
import argparse,itertools,json,re,unittest
from collections import Counter,defaultdict
from pathlib import Path
from reference_spans import ROOT,PIN,git,require,sha256,canonical
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id
from gap_penalty_replay_v84_v85 import restored,fine_value
from sanction_bounds_v89_v90 import restore_join
from tiered_sanctions_v87_v88 import OK_TARGET

CHOICES={"fine_only":"fineOnly","prison_only":"custodyOnly","fine_or_prison_or_both":"alternativeOrBoth",
         "prison_or_fine_or_both":"alternativeOrBoth","fine_and_prison":"combined","prison_and_fine":"combined"}
CONDITIONS={"single_stated_tier":"single","baseline_before_repeat":"baseline","second_or_subsequent":"repeat"}
EDU="acts/1996/550-education/s-132.md"

def tier(fine,custody,form,condition="single_stated_tier",low=None):
    require(form in CHOICES and condition in CONDITIONS,"unsupported literal sanction type")
    require(all(n is None or type(n) is int and n>0 for n in (low,fine,custody)),"invalid amount")
    require(fine is not None or custody is not None,"empty sanction")
    require(low is None or fine is not None and low<=fine,"unordered fine interval")
    require((fine is not None)==(form!="prison_only"),"fine/form mismatch")
    require((custody is not None)==(form!="fine_only"),"custody/form mismatch")
    return {"condition":condition,"literal_form":form,"choice":CHOICES[form],
            "fine_lower_ringgit":low,"fine_upper_ringgit":fine,"custody_max_months":custody}

def simple_tier(d):
    fine=d["fine_max_ringgit"];term=d["imprisonment_max_months"]
    return tier(fine,term,"fine_or_prison_or_both" if term is not None else "fine_only")

def targets(path,addresses,observations):
    require(len(addresses)==len(observations)>0,"target observation conservation")
    out=[]
    for t,o in zip(addresses,observations):
        require(o["status"] in OK_TARGET,"unobserved target in bound row")
        require(o["path"].rsplit("/",1)[0]==path.rsplit("/",1)[0],"cross-instrument binding")
        require(set(t)=={"section","subsection"} and isinstance(t["section"],str),"invalid address")
        out.append({"path":o["path"],"section":t["section"],"subsection":t["subsection"],"evidence":o})
    require(len({address_key(t) for t in out})==len(out),"duplicate target edge")
    return out

def address_key(t):
    return (t["path"],t["section"],t["subsection"] or "")

def actor_from_clause(ls,parts):
    s=restore_join(ls,parts)
    h=re.match(r"^(Any person|A person|Every person)\s+who\b",s,re.I)
    require(h is not None,"direct actor prefix drift")
    return h[1].lower()

def normalize(src,p,r88,r90,old83,old85):
    path=p["path"];ls,blob,digest=src.get(path)
    require(blob==p["blob"]==r88["source_blob"]==r90["source_blob"],"source pin drift")
    require(r88["prior_v86_id"]==r90["prior_v86_id"]==p["id"] and r90["prior_v88_id"]==r88["id"],"cue lineage")
    require(all(x["id"]==exact_id(x) for x in (p,r88,r90)),"cue ID drift")
    restored(ls,p["cue_anchor"]);restored(ls,p["target_anchor"])
    row={"cue_id":p["id"],"source_path":path,"source_blob":blob,"source_sha256":digest,
         "source_section":p["source_section"],"source_cue_anchor":p["cue_anchor"],
         "prior_v88_id":r88["id"],"prior_v90_id":r90["id"],
         "legal_effect":"unresolved","confirmed_legal_defect":False,"legal_replay_eligible":False,
         "daily":None}
    if r88["disposition"]=="prior_bound_preserved":
        require(r90["disposition"]=="prior_bound_preserved","prior bound changed")
        if p["disposition"]=="prior_accepted_preserved":
            a=old83[p["prior_v83"]["id"]];o=old85[a["id"]]
            require(a["id"]==exact_id(a) and o["id"]==exact_id(o),"legacy IDs")
            require(a["path"]==o["source_path"]==path and a["blob"]==o["source_blob"]==blob,"legacy source binding")
            require(fine_value(restored(ls,a["fine_anchor"]))==a["fine_max_ringgit"],"legacy amount replay")
            restored(ls,a["conduct_anchor"])
            row.update(release="v0.83",source_record_id=a["id"],parent=str(a["source_parent"]),
                       printed_label=a["printed_label"],
                       trigger={"kind":"conduct_fingerprint","sha256":a["conduct_review_normalized_sha256"]},
                       targets=targets(path,[a["target"]],[o["target_observation"]]),tiers=[simple_tier(a)])
        else:
            d=p["direct_observation"]
            require(fine_value(restore_join(ls,d["fine_parts"]))==d["fine_max_ringgit"],"v86 fine replay")
            row.update(release="v0.86",source_record_id=p["id"],parent=d["source_parent"],printed_label=None,
                       trigger={"kind":"literal_actor_verb","actor":actor_from_clause(ls,d["source_clause_parts"]),"verb":d["verb"]},
                       targets=targets(path,[d["target"]],[p["target_observation"]]),tiers=[simple_tier(d)])
    elif r88["disposition"]=="recovered_closed_clause":
        require(r90["disposition"]=="prior_bound_preserved","v88 bound changed")
        d=r88["observation"]
        row.update(release="v0.88",source_record_id=r88["id"],parent=d["source_parent"],printed_label=None,
                   trigger={"kind":"literal_actor_verb","actor":actor_from_clause(ls,d["clause_parts"]),"verb":d["verb"]},
                   targets=targets(path,[t["target"] for t in d["targets"]],r88["target_observations"]),
                   tiers=[tier(t["fine_max_ringgit"],t["imprisonment_max_months"],t["literal_form"],t["tier"]) for t in d["tiers"]])
    elif r90["disposition"]=="recovered_closed_clause":
        d=r90["observation"];b=d["base_sanction"];daily=d["continuing_sanction"]
        require(restore_join(ls,d["actor_parts"]).lower()==d["actor_literal"],"v90 actor replay")
        upper=b["amount_parts"].get("upper") or b["amount_parts"].get("cap")
        require(fine_value(restore_join(ls,upper))==b["fine_upper_ringgit"],"v90 fine replay")
        if b["fine_lower_ringgit"] is not None:
            require(fine_value(restore_join(ls,b["amount_parts"]["lower"]))==b["fine_lower_ringgit"],"v90 lower replay")
        row.update(release="v0.90",source_record_id=r90["id"],parent=d["source_parent"],printed_label=None,
                   trigger={"kind":"literal_actor_verb","actor":d["actor_literal"],"verb":d["verb"]},
                   targets=targets(path,[t["target"] for t in d["targets"]],r90["target_observations"]),
                   tiers=[tier(b["fine_upper_ringgit"],b["imprisonment_max_months"],b["literal_form"],low=b["fine_lower_ringgit"])])
        if daily:
            require(fine_value(restore_join(ls,daily["amount_parts"]))==daily["maximum_ringgit_per_stated_unit"],"daily amount replay")
            row["daily"]={k:daily[k] for k in ("maximum_ringgit_per_stated_unit","unit_literal","part_of_day_explicit","after_conviction_explicit","temporal_start_status")}
    else:return None
    row["target_connective"]="single" if len(row["targets"])==1 else "or"
    require(len(row["tiers"]) in (1,2),"tier count")
    require([t["condition"] for t in row["tiers"]]==(["single_stated_tier"] if len(row["tiers"])==1 else ["baseline_before_repeat","second_or_subsequent"]),"tier ordering")
    require(row["daily"] is None or len(row["tiers"])==1,"ambiguous daily/repeat scope")
    row["id"]=exact_id(row)
    return row

def numerical_signature(r):
    # Deliberately exclude connector ordering and actor text. Those are
    # separately recorded; this screen is a numerical observation comparison.
    tiers=tuple((t["fine_lower_ringgit"],t["fine_upper_ringgit"],t["custody_max_months"]) for t in r["tiers"])
    d=r["daily"]
    daily=None if d is None else (d["maximum_ringgit_per_stated_unit"],d["part_of_day_explicit"],d["after_conviction_explicit"])
    return tiers,daily

def graph(rows):
    index=defaultdict(list)
    for r in rows:
        for t in r["targets"]:index[address_key(t)].append(r)
    unique_pairs={}
    for key,group in sorted(index.items()):
        for a,b in itertools.combinations(group,2):
            if a["cue_id"]==b["cue_id"]:raise ValueError("self-edge")
            if numerical_signature(a)==numerical_signature(b):continue
            a,b=sorted((a,b),key=lambda x:x["cue_id"])
            pairkey=(a["cue_id"],b["cue_id"])
            if pairkey not in unique_pairs:
                ats={address_key(t) for t in a["targets"]};bts={address_key(t) for t in b["targets"]}
                p={"cue_ids":list(pairkey),"record_ids":[a["id"],b["id"]],"source_paths":[a["source_path"],b["source_path"]],
                   "source_parents":[a["parent"],b["parent"]],
                   "target_set_relation":"identical" if ats==bts else "partial_shared_address",
                   "shared_addresses":[{"path":k[0],"section":k[1],"subsection":k[2] or None} for k in sorted(ats&bts)],
                   "trigger_evidence_relation":"same_recorded_actor_verb_or_conduct_fingerprint" if a["trigger"]==b["trigger"] else "different_or_incomparable_recorded_trigger",
                   "numerical_signatures":[numerical_signature(a),numerical_signature(b)],
                   "disposition":"same_reference_different_literal_sanctions_review_only",
                   "legal_effect":"unresolved","confirmed_legal_defect":False,"legal_replay_eligible":False}
                p["id"]=exact_id(p);unique_pairs[pairkey]=p
    pairs=list(unique_pairs.values())
    return {"clauses":len(rows),"target_edges":sum(len(r["targets"]) for r in rows),
            "distinct_target_addresses":len(index),"different_numerical_signature_pairs":len(pairs),
            "target_set_relations":dict(Counter(r["target_set_relation"] for r in pairs))},pairs

def build(src,v83,v85,v86,v88,v90):
    legacy={r["id"]:r for r in v83["penalty_occurrences"]}
    replay={r["prior_occurrence_id"]:r for r in v85["independent_penalty_replay"]}
    require(len(legacy)==len(replay)==3 and set(legacy)==set(replay),"legacy inventory")
    p86={r["id"]:r for r in v86["cue_ledger"]};p88={r["prior_v86_id"]:r for r in v88["cue_overlay"]};p90={r["prior_v86_id"]:r for r in v90["cue_overlay"]}
    require(len(p86)==len(p88)==len(p90)==1283 and set(p86)==set(p88)==set(p90),"cue graph denominator")
    rows=[]
    for k in sorted(p86):
        p,a,b=p86[k],p88[k],p90[k]
        if b["disposition"] not in ("prior_bound_preserved","recovered_closed_clause"):continue
        r=normalize(src,p,a,b,legacy,replay)
        require(r is not None,"missing canonical bound observation")
        rows.append(r);src.cache.pop(p["path"],None)
    require(len(rows)==v90["counts"]["total_bound_cues"]==len({r["cue_id"] for r in rows})==len({r["id"] for r in rows}),"bound graph conservation")
    baseline=[r for r in rows if r["release"]!="v0.90"]
    bc,bp=graph(baseline)
    require((bc["clauses"],bc["target_edges"],bc["distinct_target_addresses"],bc["different_numerical_signature_pairs"])==(370,420,419,1),"independent v88 graph control")
    require(bp[0]["source_paths"]==[EDU,EDU] and bp[0]["target_set_relation"]=="identical","Education graph control")
    counts,pairs=graph(rows)
    counts.update(v88_independent_control=bc,release_counts=dict(Counter(r["release"] for r in rows)),
                  sanction_tiers=sum(len(r["tiers"]) for r in rows),daily_rate_clauses=sum(r["daily"] is not None for r in rows),
                  unbound_cues=1283-len(rows),confirmed_legal_defects=0,legal_replay_eligible=0)
    return counts,rows,pairs

def lean_text(rows,counts):
    out=["-- Generated source-observation inventory, not operative law.",
         "namespace OffenceGraphV91",
         "set_option maxRecDepth 4000",
         "set_option maxHeartbeats 2000000",
         "inductive TierKind where | single | baseline | repeat deriving DecidableEq",
         "inductive Choice where | fineOnly | custodyOnly | alternativeOrBoth | combined deriving DecidableEq",
         "structure Address where", "  targetPath : String", "  sectionNumber : String", "  subsectionNumber : Option String", "  deriving DecidableEq",
         "structure Tier where", "  condition : TierKind", "  choice : Choice", "  fineLower : Option Nat", "  fineUpper : Option Nat", "  custodyMax : Option Nat",
         "structure DailyRate where", "  maximum : Nat", "  dayOrPart : Bool", "  afterConviction : Bool",
         "structure Clause where", "  cueId : String", "  targets : List Address", "  tiers : List Tier", "  daily : Option DailyRate",
         "def positiveOpt : Option Nat → Bool", "  | none => true", "  | some n => decide (0 < n)",
         "def orderedBounds (t : Tier) : Bool :=", "  match t.fineLower, t.fineUpper with",
         "  | none, _ => true", "  | some lo, some hi => decide (lo ≤ hi)", "  | some _, none => false",
         "def validTier (t : Tier) : Bool :=",
         "  positiveOpt t.fineLower && positiveOpt t.fineUpper && positiveOpt t.custodyMax && orderedBounds t && (t.fineUpper.isSome || t.custodyMax.isSome)",
         "def validClause (c : Clause) : Bool :=",
         "  !c.targets.isEmpty && !c.tiers.isEmpty && c.tiers.all validTier && (match c.daily with | none => true | some d => decide (0 < d.maximum))",
         "def edgeCount (cs : List Clause) : Nat := cs.foldl (fun n c => n + c.targets.length) 0"]
    def s(x):return json.dumps(x,ensure_ascii=False)
    def opt(n):return "none" if n is None else f"(some {n})"
    def opts(n):return "none" if n is None else "(some "+s(n)+")"
    def boolean(v):return "true" if v else "false"
    for i in range(0,len(rows),32):
        block=rows[i:i+32];name="chunk_"+str(i//32)
        out.append(f"def {name} : List Clause := [")
        for n,r in enumerate(block):
            addresses=", ".join("⟨"+s(t["path"])+", "+s(t["section"])+", "+opts(t["subsection"])+"⟩" for t in r["targets"])
            ts=", ".join("⟨."+CONDITIONS[t["condition"]]+", ."+t["choice"]+", "+opt(t["fine_lower_ringgit"])+", "+opt(t["fine_upper_ringgit"])+", "+opt(t["custody_max_months"])+"⟩" for t in r["tiers"])
            d=r["daily"]
            daily="none" if d is None else "(some ⟨"+str(d["maximum_ringgit_per_stated_unit"])+", "+boolean(d["part_of_day_explicit"])+", "+boolean(d["after_conviction_explicit"])+"⟩)"
            out.append("  ⟨"+s(r["cue_id"])+", ["+addresses+"], ["+ts+"], "+daily+"⟩"+("," if n+1<len(block) else ""))
        out.append("]")
        out.append(f"theorem {name}_well_formed : {name}.all validClause = true := by decide")
        out.append(f"theorem {name}_edges : edgeCount {name} = {sum(len(r['targets']) for r in block)} := by decide")
    out += [f"theorem cue_conservation : ({counts['clauses']} : Nat) + {counts['unbound_cues']} = 1283 := by decide",
            "end OffenceGraphV91",""]
    return "\n".join(out)

class Tests(unittest.TestCase):
    def test_tier(self):
        self.assertEqual(tier(100,12,"fine_or_prison_or_both",low=10)["choice"],"alternativeOrBoth")
        self.assertEqual(tier(100,12,"prison_or_fine_or_both")["choice"],"alternativeOrBoth")
        with self.assertRaises(ValueError):tier(100,None,"fine_only",low=101)
        with self.assertRaises(ValueError):tier(None,None,"prison_only")
    def test_graph(self):
        def row(i,path,addresses,fine):
            r={"cue_id":i,"id":i,"source_path":path+"/source","parent":"1","trigger":{"actor":"person"},
               "targets":[{"path":path+"/target"+a,"section":a,"subsection":"1"} for a in addresses],
               "tiers":[tier(fine,None,"fine_only")],"daily":None}
            return r
        rows=[row("a","act1",["1","2"],100),row("b","act1",["1"],200),row("c","act2",["1"],300)]
        c,p=graph(rows)
        self.assertEqual((c["clauses"],c["target_edges"],c["distinct_target_addresses"],len(p)),(3,4,3,1))
        self.assertEqual(p[0]["target_set_relation"],"partial_shared_address")
    def test_numeric_scope(self):
        r={"tiers":[tier(100,None,"fine_only")],"daily":None}
        q={**r,"daily":{"maximum_ringgit_per_stated_unit":100,"part_of_day_explicit":True,"after_conviction_explicit":True}}
        self.assertNotEqual(numerical_signature(r),numerical_signature(q))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    for n in ("v83","v85","v86","v88","v90","output","lean"):p.add_argument("--"+n,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.v83,a.v85,a.v86,a.v88,a.v90,a.output,a.lean)),"missing inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw={k:getattr(a,k).read_bytes() for k in ("v83","v85","v86","v88","v90")}
    docs={k:json.loads(v) for k,v in raw.items()}
    for k,d in docs.items():
        require(d["version"]=="v0."+k[1:] and d["corpus_revision"]==PIN and d["research_revision"]==rev,"baseline drift "+k)
    for consumer,producer in (("v85","v83"),("v86","v83"),("v86","v85"),("v88","v86"),("v90","v86"),("v90","v88")):
        require(docs[consumer]["input_hashes"][producer]==sha256(raw[producer]),"input hash chain "+consumer)
    counts,rows,pairs=build(src,*[docs[k] for k in ("v83","v85","v86","v88","v90")])
    lean=lean_text(rows,counts)
    report={"version":"v0.91","research_revision":rev,"corpus_revision":PIN,
            "input_hashes":{k:sha256(v) for k,v in raw.items()},"counts":counts,"clauses":rows,"review_pairs":pairs,
            "lean_sha256":sha256(lean.encode()),
            "limits":"Finite source observation graph only. Target identity and numerical similarity or difference do not imply identical legal elements, operative status, conflict, or actual sanctions."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(lean)
    print(json.dumps({"counts":counts,"pairs":pairs[:100],"report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
