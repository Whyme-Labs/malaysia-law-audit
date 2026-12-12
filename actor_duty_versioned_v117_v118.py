#!/usr/bin/env python3
"""v117–118: versioned wording evidence and scoped actor-duty sanctions.

The pinned extraction is immutable. Observations are not current-law findings
or assignments of a sentence. A partial daily rate is not a base penalty.
"""
from __future__ import annotations
import argparse,json,re,unittest
from collections import Counter
from pathlib import Path
from reference_spans import ROOT,PIN,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id
from direct_offence_coverage_v86 import make_anchor
from root_replay_v109_v110 import read,amount,parent_inventory
from nested_actor_tiers_v113_v114 import iter_anchors

CO="acts/2016/777-companies/"
CS="acts/1993/502-co-operative-societies/"
CAP="acts/2007/671-capital-markets-and-services/"
SSM="https://www.ssm.com.my/Pages/Legal_Framework/Document/Companies%20Act%202016_as%20at%2031%20January%202025.pdf"
SC="https://www.sc.com.my/api/documentms/download.ashx?id=ff8ed6d5-2071-4eda-a636-95a8efcabef9"
# expected (fine ceiling, custody ceiling months, daily rate, daily kind)
# A None fine ceiling in a partial clause is not zero or unlimited.
F={
 ("777","145",3):("civil",[]),
 ("777","178",17):("explicit",[(20000,None,1000,"ceiling")]),
 ("777","182",49):("explicit",[(20000,None,500,"ceiling")]),
 ("777","182",51):("explicit",[(10000,None,500,"ceiling")]),
 ("777","233",13):("explicit",[(250000,None,None,None)]),
 ("777","264",61):("explicit",[(100000,None,None,None)]),
 ("777","346",27):("explicit",[(10000,None,500,"fixed")]),
 ("777","369C",39):("explicit",[(5000,12,None,None)]),
 ("777","415",23):("partial",[(None,None,500,"ceiling")]),
 ("777","421",25):("partial",[(None,None,500,"ceiling")]),
 ("777","425",31):("partial",[(None,None,500,"ceiling")]),
 ("777","447",17):("explicit",[(10000,None,500,"ceiling")]),
 ("777","474",17):("explicit",[(10000,None,500,"ceiling")]),
 ("777","514",19):("explicit",[(10000,None,500,"ceiling")]),
 ("502","17A",9):("explicit",[(200000,None,100,"fixed"),(200000,6,100,"fixed")]),
 ("502","19",9):("explicit",[(500000,None,100,"fixed"),(500000,12,100,"fixed")]),
 ("502","44A",11):("explicit",[(500000,6,None,None)]),
 ("502","44B",9):("explicit",[(500000,6,None,None)]),
 ("502","44",5):("explicit",[(200000,None,None,None)]),
 ("502","45",9):("explicit",[(200000,None,None,None)]),
 ("502","52A",5):("explicit",[(500000,None,None,None)]),
 ("502","53",5):("explicit",[(200000,None,None,None),(200000,6,None,None)]),
 ("502","58",13):("explicit",[(200000,None,500,"ceiling")]),
 ("502","59",51):("explicit",[(200000,None,500,"fixed")]),
 ("502","69B",5):("explicit",[(1000000,12,100,"fixed")]),
 ("502","69C",11):("explicit",[(1000000,12,100,"fixed")]),
 ("502","85A",15):("explicit",[(200000,None,100,"fixed")]),
}
ACTORS=(
 "The successor","Any director of the borrowing corporation",
 "Any director of a borrowing corporation or a guarantor corporation",
 "The applicant","Any director of a company or trustee for a debenture holder",
 "A judicial manager","The liquidator or the person appointed as a liquidator by the creditors",
 "A petitioner","A liquidator","Any co-operative society or officer of the co-operative society",
 "Any member of the Board or chief executive officer of a co-operative society",
 "Any member of the Board of a co-operative society","Any co-operative society",
 "Any officer of the co-operative society",
 "Any co-operative society, officer of the co-operative society, a member of the co-operative society or any person",
)
LABEL=r"\([1-9]\d*[A-Z]*\)"
LIST=LABEL+r"(?:(?:,\s*"+LABEL+r")*(?:,?\s+or\s+"+LABEL+r"))?"
HEAD=re.compile(r"(?P<actor>"+ "|".join(re.escape(s) for s in sorted(ACTORS,key=len,reverse=True))+r") who(?P<guard>, without reasonable excuse,)? (?P<verb>contravenes|fails to comply with) subsection (?P<targets>"+LIST+r")")
REQUEST=re.compile(r"(?P<actor>Every officer) who (?P<request>refuses a request for inspection under subsection (?P<first>\(1\))) (?P<connector>or) contravenes subsection (?P<targets>\(2\))")
PAIR=re.compile(r"(?P<actor>Any person who is or any firm which is appointed as an auditor) contravenes subsection (?P<targets>\(1\) or \(4\)) (?P<pairing>respectively)")
DECL=re.compile(r",? commits an offence and shall, on conviction, be liable to ")
BRANCH_HEAD=re.compile(r",? commits an offence and shall, on conviction—")
BRANCH=re.compile(r"\((?P<label>[ab])\) (?P<actor>in the case of (?:a co-operative society|(?:an )?officer of (?:the|a) co-operative society)), (?P<intro>be liable to|to) (?P<sanction>.+)")
W=r"[a-z]+(?:[ -][a-z]+)*?"
BASE=re.compile(r"a fine not exceeding (?P<fine>"+W+r") ringgit(?: (?P<alternative>or (?:to )?imprisonment for a term not exceeding (?P<custody>"+W+r") (?P<unit>years?|months?) or to both))?")
DAILY=re.compile(r"(?P<intro>and,? in the case of (?:a )?continuing offence, to a further fine|and shall,? in addition,? be liable to a daily fine) (?P<rate>not exceeding |of )(?P<amount>"+W+r") ringgit (?P<unit>for each day) (?:during which )?the offence continues after conviction")
PARTIAL=re.compile(r" commits an offence (?P<daily>and,? in the case of (?:a )?continuing offence, to a further fine not exceeding five hundred ringgit for each day (?:during which )?the offence continues after conviction)\.")
def finish(r):
    r["id"]=exact_id(r);return r
def at(ls,i,off,span):
    return make_anchor(ls,i,off+span[0],off+span[1])
def whole(ls,i):
    return make_anchor(ls,i,0,len(ls[i]))
def sig(b):
    d=b["daily"];return (b["fine_upper_ringgit"],b["custody_upper_months"],d["amount_ringgit"] if d else None,d["amount_kind"] if d else None)
def daily(ls,i,off,t):
    m=DAILY.fullmatch(t)
    if not m:return None
    n=amount(m["amount"])
    if n is None or n<=0:return None
    return {"amount_kind":"ceiling" if m["rate"]=="not exceeding " else "fixed","amount_ringgit":n,
            "unit_literal":"for each day","after_conviction_explicit":True,
            "source_anchor":at(ls,i,off,m.span()),"amount_anchor":at(ls,i,off,m.span("amount")),
            "unit_anchor":at(ls,i,off,m.span("unit")),"intro_anchor":at(ls,i,off,m.span("intro"))}
def sanction(ls,i,off,t):
    m=BASE.match(t)
    if not m:return None
    n=amount(m["fine"]);cust=amount(m["custody"]) if m["custody"] else None
    if n is None or n<=0 or (m["custody"] and (cust is None or cust<=0)):return None
    tail=t[m.end():];d=None
    if tail:
        split=re.match(r",? ",tail)
        if not split:return None
        d=daily(ls,i,off+m.end()+split.end(),tail[split.end():])
        if d is None:return None
    return {"fine_upper_ringgit":n,"custody_upper_months":cust*(12 if m["unit"].startswith("year") else 1) if cust else None,
            "fine_anchor":at(ls,i,off,m.span("fine")),"custody_anchor":at(ls,i,off,m.span("custody")) if cust else None,
            "custody_unit_anchor":at(ls,i,off,m.span("unit")) if cust else None,
            "alternative_anchor":at(ls,i,off,m.span("alternative")) if cust else None,
            "base_anchor":at(ls,i,off,m.span()),"source_anchor":at(ls,i,off,(0,len(t))),"daily":d}
def pinned(src,path,roots):
    ls,b,h=src.get(path);r=roots[path]
    require(r["id"]==exact_id(r) and r["root_state"]=="single_verified_root" and b==r["source_blob"] and h==r["source_sha256"],"root/source pin "+path)
    inv=parent_inventory(ls,r["file_section"])
    require(inv is not None,"parent inventory "+path)
    return ls,b,h,inv
def block(ls,inv,n):
    here=[(k,a) for k,a in inv.items() if a["line"]==n]
    require(len(here)==1,"source parent")
    k,a=here[0];off=a["span"]["codepoints"][1]+2;i=n-1
    require(ls[i][off-2:off]==") ","parent boundary")
    stop=min([a["line"]-1 for a in inv.values() if a["line"]>n]+[len(ls)])
    return i,off,a,[j for j in range(i+1,stop) if ls[j].strip()]
def targets(ls,i,off,t,span,inv,section,kind):
    a,b=span;out=[]
    for m in re.finditer(LABEL,t[a:b]):
        name=m[0][1:-1];require(name in inv,"target label absent")
        out.append({"section":section,"subsection":name,"reference_kind":kind,
                    "target_anchor":at(ls,i,off,(a+m.start(),a+m.end())),"observed_label_anchor":inv[name]})
    require(out and len(out)==len({x["subsection"] for x in out}),"target list")
    return out
def parse_branches(ls,extra):
    if len(extra)!=2:return None
    out=[]
    for j,i in enumerate(extra):
        m=BRANCH.fullmatch(ls[i])
        if not m or m["label"]!="ab"[j]:return None
        if j==0 and m["actor"]!="in the case of a co-operative society":return None
        if j==1 and "officer of" not in m["actor"]:return None
        suffix="; or" if j==0 else "."
        if not m["sanction"].endswith(suffix):return None
        b=sanction(ls,i,m.start("sanction"),m["sanction"][:-len(suffix)])
        if b is None:return None
        b.update(actor_condition_anchor=at(ls,i,0,m.span("actor")),
                 intro_anchor=at(ls,i,0,m.span("intro")),terminal_connector=suffix)
        out.append(b)
    return out
def parse_clause(ls,inv,section,n,q,kind):
    i,off,par,extra=block(ls,inv,n);t=ls[i][off:];parts=[whole(ls,j) for j in [i]+extra]
    o={"source_parent_anchor":par,"source_clause_parts":parts,"branches":[],"references":[],
       "legal_effect":"unresolved","automatic_penalty_assignment":False,"confirmed_legal_defect":False}
    if kind=="civil":
        require(section=="145" and t.startswith("Where a person is a substantial shareholder") and "the Court may" in t and "make one or more of the following orders:" in t,"civil fixture")
        require(len(extra)>0 and read(ls,q["target_anchor"])=="137","court target")
        o.update(court_power_anchor=at(ls,i,off,(t.index("the Court may"),len(t))),target_reference_anchor=q["target_anchor"])
        return o
    m=HEAD.match(t);pair=None
    if m:
        refs=targets(ls,i,off,t,m.span("targets"),inv,section,"direct_contravention_or_noncompliance")
        if m["guard"]:o["reasonable_excuse_anchor"]=at(ls,i,off,m.span("guard"))
    elif (m:=REQUEST.match(t)):
        refs=targets(ls,i,off,t,m.span("first"),inv,section,"inspection_request_under")
        refs+=targets(ls,i,off,t,m.span("targets"),inv,section,"direct_contravention_or_noncompliance")
        o["request_predicate_anchor"]=at(ls,i,off,m.span("request"));o["predicate_connector_anchor"]=at(ls,i,off,m.span("connector"))
    elif (m:=PAIR.match(t)):
        refs=targets(ls,i,off,t,m.span("targets"),inv,section,"respectively_paired")
        a=m.start("actor");p=m["actor"].index(" or ")
        pair=[{"actor_part":at(ls,i,off,(a,a+p)),"target_index":0},
              {"actor_part":at(ls,i,off,(a+p+4,m.end("actor"))),"target_index":1}]
        o.update(pairing_anchor=at(ls,i,off,m.span("pairing")),actor_target_pairs=pair,
                 actor_pair_connector_anchor=at(ls,i,off,(a+p,a+p+4)),
                 pairing_scope="literal_ordered_respectively_not_cartesian")
    else:raise ValueError("unsupported fixture "+section)
    require(sum(x["target_anchor"]==q["target_anchor"] and x["subsection"]==q["target"]["subsection"] for x in refs)==1 and q["target"]["section"]==section,"frozen cue target")
    o.update(actor_anchor=at(ls,i,off,m.span("actor")),references=refs,
             trigger_anchor=at(ls,i,off,m.span()),source_connector_preserved=True)
    tail=t[m.end():];z=off+m.end()
    if kind=="partial":
        p=PARTIAL.fullmatch(tail)
        require(p is not None and not extra,"partial fine fixture")
        d=daily(ls,i,z+p.start("daily"),p["daily"])
        require(d is not None,"partial rate")
        o["branches"]=[{"fine_upper_ringgit":None,"custody_upper_months":None,"base_anchor":None,
                         "base_status":"not_stated_in_clause","daily":d}]
        o["general_penalty_status"]="candidate_dependency_only"
        o["page_image_evidence"]={"url":SSM,"edition":"2025-01-31 updated text","printed_page":{"415":440,"421":449,"425":453}[section]}
        return o
    if BRANCH_HEAD.fullmatch(tail):
        rows=parse_branches(ls,extra);require(rows is not None,"actor branches");o["branches"]=rows
    else:
        d=DECL.match(tail);require(d is not None and tail.endswith(".") and not extra,"closed declaration")
        b=sanction(ls,i,z+d.end(),tail[d.end():-1]);require(b is not None,"closed sanction")
        o["branches"]=[b]
    return o
def versioned(src,v):
    rows=[]
    for r in v["historical_wording_review"]:
        require(r["id"]==exact_id(r) and r["section"] in {"256P","256Q"},"historical record")
        ls,b,h=src.get(r["source_path"])
        require(b==r["source_blob"] and h==r["source_sha256"] and read(ls,r["phrase_anchor"])=="commits of an offence","historical wording replay")
        p=r["section"]=="256P"
        rows.append(finish({"prior_v116_id":r["id"],"source_path":r["source_path"],"source_blob":b,"section":r["section"],
          "new_publication":{"url":SC,"version":"incorporates P.U.(A)473/2025 effective 2026-01-01","printed_page":395 if p else 396,
                             "page_image_checked":True,"extra_of_present":not p},
          "pinned_version_unchanged":True,"formal_correction_authority":"unresolved",
          "classification":"publication_text_diverges" if p else "wording_persists_in_newer_publication",
          "legal_effect":"unresolved","confirmed_legal_defect":False,"legal_replay_eligible":False}))
    require({r["section"] for r in rows}=={"256P","256Q"},"wording identity")
    return rows
def mixed(src,v,roots):
    row=next(r for r in v["observations"] if r["disposition"]=="cross")
    require(row["id"]==exact_id(row) and row["section"]=="214A","mixed predecessor")
    ls,b,_,inv=pinned(src,CAP+"s-214-a.md",roots);ls2,b2,_,inv2=pinned(src,CAP+"s-214.md",roots)
    require(b=="261b807bbe779b2be7cb447bb880063aee0634d8" and b2=="834b0dfb6bcb24e5d7ea22e5b78a658d970cfd93","mixed pins")
    refs=row["observation"]["mixed_address_review"]
    require([read(ls,r["anchor"]) for r in refs]==["214(3)","214A(4)(b)"],"mixed literals")
    i,off,pa,extra=block(ls2,inv2,inv2["3"]["line"])
    require(ls2[i][off:].startswith("No person can effect, carry out or implement"),"prohibition")
    j,off2,pb,extra2=block(ls,inv,inv["4"]["line"])
    hits=[k for k in extra2 if ls[k].startswith("(b) the Commission may direct an applicant")]
    require(len(hits)==1,"power paragraph");k=hits[0]
    return finish({"prior_v116_id":row["id"],"prior_v86_id":row["prior_v86_id"],
      "resolved_addresses":[{"reference_anchor":refs[0]["anchor"],"target_path":CAP+"s-214.md","target_blob":b2,
         "typed_address":["214","3"],"target_label_anchor":pa,"target_text_parts":[whole(ls2,l) for l in [i]+extra],"literal_role":"prohibition"},
        {"reference_anchor":refs[1]["anchor"],"target_path":CAP+"s-214-a.md","target_blob":b,
         "typed_address":["214A","4","b"],"target_label_anchor":at(ls,k,0,(1,2)),"parent_label_anchor":pb,
         "target_text_parts":[whole(ls,k)],"literal_role":"commission_power_to_direct_applicant"}],
      "derived_applicant_obligation":"unresolved","legal_effect":"unresolved","automatic_penalty_assignment":False,"legal_replay_eligible":False})
def general(src,roots):
    ls,b,h,inv=pinned(src,CO+"s-588.md",roots)
    require(b=="47358852aef1708cc9c865468db669ba42fce2ad","general pin")
    i,off,pa,extra=block(ls,inv,inv["2"]["line"])
    require("or if a penalty or punishment is not mentioned" in ls[i] and len(extra)==2,"general guard")
    m=re.fullmatch(r"\(a\) in the case of a person who is an individual, to a fine not exceeding fifty thousand ringgit or to imprisonment for a term not exceeding three years or to both;",ls[extra[0]])
    n=re.fullmatch(r"\(b\) in the case of a person other than an individual, to a fine not exceeding fifty thousand ringgit\.",ls[extra[1]])
    require(m is not None and n is not None and "natural person" in ls[inv["3"]["line"]-1],"general branches")
    return finish({"source_path":CO+"s-588.md","source_blob":b,"source_sha256":h,"target_address":["588","2"],
      "condition_anchor":at(ls,i,0,(ls[i].index("or if a penalty or punishment is not mentioned"),len(ls[i]))),
      "actor_branch_anchors":[whole(ls,j) for j in extra],"individual_definition_anchor":whole(ls,inv["3"]["line"]-1),
      "page_image_evidence":{"url":SSM,"edition":"2025-01-31 updated text","printed_pages":[586,587]},
      "applicability":"unresolved_when_continuing_rate_is_expressly_stated","automatic_assignment":False,"legal_replay_eligible":False})
def run(src,d):
    old=d["v116"];base=old["cue_overlay"];v112=d["v112"]
    cues={r["id"]:r for r in d["v86"]["cue_ledger"]};roots={r["source_path"]:r for r in d["v93"]["file_root_inventory"]}
    by={r["prior_v86_id"]:r for r in base}
    require(len(cues)==len(base)==len(by)==1283 and set(cues)==set(by),"fixed inventory")
    require(all(r["id"]==exact_id(r) and not r["legal_replay_eligible"] for r in base),"predecessor integrity")
    require(old["counts"]["total_bound_cues"]==659 and old["counts"]["remaining_lexical_only_cues"]==478,"baseline")
    versions=versioned(src,old);cross=mixed(src,old,roots);fallback=general(src,roots)
    out=[];seen=set()
    for r in v112["residual_reviews"]:
        p=r["source_path"];act="777" if p.startswith(CO) else "502" if p.startswith(CS) else None
        if not act or r["prior_deferred_reason"]!="unsupported_trigger_grammar" or by[r["prior_v86_id"]]["disposition"]!="deferred_lexical_profile":continue
        q=cues[r["prior_v86_id"]];section=q["source_section"];n=q["cue_anchor"]["line"];key=(act,section,n)
        require(key in F and key not in seen and r["disposition"]=="deferred_lexical_profile" and r["id"]==exact_id(r) and q["id"]==exact_id(q),"fixture lineage")
        ls,b,h,inv=pinned(src,p,roots);require(b==q["blob"]==r["source_blob"] and q["path"]==p,"cue pin")
        read(ls,q["cue_anchor"]);read(ls,q["target_anchor"])
        profile=r["profile"];require(sha256("\n".join(ls[j-1] for j in profile["context_lines"]).encode())==profile["context_sha256"],"profile hash")
        kind,expected=F[key];o=parse_clause(ls,inv,section,n,q,kind)
        require([sig(b) for b in o["branches"]]==expected,"numeric fixture "+str(key))
        if kind=="partial":o["candidate_dependency_id"]=fallback["id"]
        for a in iter_anchors(o):read(ls,a)
        out.append(finish({"prior_v86_id":q["id"],"prior_v112_review_id":r["id"],"prior_v116_overlay_id":by[q["id"]]["id"],
            "source_path":p,"source_blob":b,"instrument":act,"section":section,"disposition":"actor_duty_"+kind,
            "observation":o,"legal_replay_eligible":False}));seen.add(key)
    require(seen==set(F),"27 fixture coverage")
    c=Counter(r["disposition"] for r in out);require(c=={"actor_duty_explicit":23,"actor_duty_partial":3,"actor_duty_civil":1},"dispositions")
    mapping={r["prior_v86_id"]:r for r in out};overlay=[]
    for r in base:
        n=mapping.get(r["prior_v86_id"])
        overlay.append(finish({"prior_v116_overlay_id":r["id"],"prior_v86_id":r["prior_v86_id"],"disposition":n["disposition"] if n else r["disposition"],
            "observation_id":n["id"] if n else None,"legal_replay_eligible":False}))
    require(len(overlay)==len({r["prior_v86_id"] for r in overlay})==1283,"inventory conserved")
    explicit=[b for r in out if r["disposition"]=="actor_duty_explicit" for b in r["observation"]["branches"]]
    counts={"original_cues_preserved":1283,"reviewed_cues":27,"new_dispositions":dict(c),"new_bound_cues":23,
            "total_bound_cues":682,"remaining_unbound_cues":601,"remaining_lexical_only_cues":451,
            "explicit_sanction_branches":len(explicit),"explicit_daily_branches":sum(b["daily"] is not None for b in explicit),
            "fixed_daily_branches":sum(b["daily"] is not None and b["daily"]["amount_kind"]=="fixed" for b in explicit),
            "partial_daily_clauses":3,"versioned_wording_observations":len(versions),"mixed_addresses_observed":2,
            "confirmed_legal_defects":0,"automatic_penalty_assignments":0,"legal_replay_eligible":0}
    require(counts["explicit_sanction_branches"]==26,"branch count")
    return counts,out,overlay,versions,cross,fallback
def lean_text(c,rows):
    out=["namespace ActorDutyV117V118",
      "inductive Outcome where | explicitSanction | partialDaily | civilRemedy deriving DecidableEq",
      "inductive DailyKind where | fixed | ceiling deriving DecidableEq",
      "inductive Actor where | person | firm deriving DecidableEq",
      "inductive Role where | prohibition | powerToDirect deriving DecidableEq",
      "def pairs : List (Actor × Nat) := [(Actor.person, 1), (Actor.firm, 4)]",
      "theorem pair_person : (Actor.person, 1) ∈ pairs := by decide",
      "theorem no_cartesian_person : (Actor.person, 4) ∉ pairs := by decide",
      "theorem no_cartesian_firm : (Actor.firm, 1) ∉ pairs := by decide",
      "theorem power_not_prohibition : Role.powerToDirect ≠ Role.prohibition := by decide",
      "def mayBind (o : Outcome) : Bool := o == Outcome.explicitSanction",
      "theorem no_partial_binding : mayBind Outcome.partialDaily = false := by decide",
      "theorem no_civil_binding : mayBind Outcome.civilRemedy = false := by decide",
      "structure Tier where","  baseCap : Option Nat","  custodyCap : Option Nat","  dailyRate : Option (DailyKind × Nat)",
      "def valid (t : Tier) : Bool := (match t.baseCap with | none => true | some n => decide (0 < n)) && (match t.custodyCap with | none => true | some n => decide (0 < n)) && (match t.dailyRate with | none => true | some (_, n) => decide (0 < n))",
      "theorem inventory : (682 : Nat) + 601 = 1283 := by decide"]
    def opt(n):return "none" if n is None else f"(some {n})"
    tiers=[];names={"actor_duty_explicit":"explicitSanction","actor_duty_partial":"partialDaily","actor_duty_civil":"civilRemedy"};states=[]
    for r in rows:
        states.append("Outcome."+names[r["disposition"]])
        for b in r["observation"]["branches"]:
            d=b["daily"];v="none" if not d else f"(some (DailyKind.{d['amount_kind']}, {d['amount_ringgit']}))"
            tiers.append(f"Tier.mk {opt(b['fine_upper_ringgit'])} {opt(b['custody_upper_months'])} {v}")
    out+=["def states : List Outcome := ["+", ".join(states)+"]",
          "def tiers : List Tier := ["+", ".join(tiers)+"]",
          "theorem reviewed : states.length = 27 := by decide",
          "theorem explicit_count : (states.filter mayBind).length = 23 := by decide",
          "theorem tier_count : tiers.length = 29 := by decide",
          "theorem all_valid : tiers.all valid = true := by decide",
          "theorem three_missing_base : (tiers.filter (fun t => t.baseCap.isNone)).length = 3 := by decide",
          "end ActorDutyV117V118",""]
    return "\n".join(out)
class Tests(unittest.TestCase):
    def test_daily(self):
        a="a fine not exceeding ten thousand ringgit and, in the case of a continuing offence, to a further fine not exceeding five hundred ringgit for each day during which the offence continues after conviction"
        self.assertEqual(sig(sanction([a],0,0,a)),(10000,None,500,"ceiling"))
        b="a fine not exceeding two hundred thousand ringgit and shall, in addition, be liable to a daily fine of five hundred ringgit for each day during which the offence continues after conviction"
        self.assertEqual(sig(sanction([b],0,0,b)),(200000,None,500,"fixed"))
        self.assertIsNone(sanction([a],0,0,a.replace("each day","each month")))
    def test_alternative(self):
        s="a fine not exceeding five hundred thousand ringgit or imprisonment for a term not exceeding six months or to both"
        self.assertEqual(sig(sanction([s],0,0,s)),(500000,6,None,None))
        self.assertIsNone(sanction([s],0,0,s.replace("or to both","and to both")))
    def test_pair(self):
        s="Any person who is or any firm which is appointed as an auditor contravenes subsection (1) or (4) respectively"
        self.assertIsNotNone(PAIR.fullmatch(s));self.assertIsNone(PAIR.fullmatch(s.replace(" respectively","")))
    def test_partial(self):
        s=" commits an offence and, in the case of a continuing offence, to a further fine not exceeding five hundred ringgit for each day during which the offence continues after conviction."
        self.assertIsNotNone(PARTIAL.fullmatch(s));self.assertIsNone(DECL.match(s))
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path);names=("v86","v93","v112","v116")
    for k in names+("output","lean"):p.add_argument("--"+k,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.output,a.lean,*[getattr(a,k) for k in names])),"inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw={k:getattr(a,k).read_bytes() for k in names};d={k:json.loads(v) for k,v in raw.items()}
    for k,v in d.items():require(v["version"]=="v0."+k[1:] and v["corpus_revision"]==PIN and v["research_revision"]==rev,"input revision "+k)
    for k in names[:-1]:require(d["v116"]["input_hashes"][k]==sha256(raw[k]),"v116 input chain")
    c,rows,overlay,versions,cross,fallback=run(src,d);lean=lean_text(c,rows)
    report={"version":"v0.118","research_revision":rev,"corpus_revision":PIN,"input_hashes":{k:sha256(v) for k,v in raw.items()},
      "counts":c,"observations":rows,"versioned_wording_evidence":versions,"mixed_address_evidence":cross,"general_penalty_dependency":fallback,
      "cue_overlay":overlay,"lean_sha256":sha256(lean.encode()),"limits":"Literal text and typed reference observations only; no current legal effect or sentence assignment."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(lean)
    print(json.dumps({"counts":c,"report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
