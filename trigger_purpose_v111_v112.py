#!/usr/bin/env python3
"""v111–112: residual purpose census and additional closed sanction templates.

A contravention cue is not necessarily an offence. Lexical negation, remedies,
derivative sanctions and bare declarations are not assigned a numerical penalty.
"""
from __future__ import annotations
import argparse,json,re,unittest
from collections import Counter,defaultdict
from pathlib import Path
from reference_spans import ROOT,PIN,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id
from direct_offence_coverage_v86 import make_anchor,VERB
from compound_offence_v107_v108 import ACTORS,LIST,TOKEN,QUALIFIER,scope_blocks,DAILY
from embedded_address_actors_v92_v93 import parse_variant
from sanction_bounds_v89_v90 import FINE,PRISON
from root_replay_v109_v110 import read,amount

EXTRA_ACTORS=(
 "Any energy consumer","An energy consumer","Any registered energy manager","A registered energy manager",
 "Any person in charge of a building","A person in charge of a building",
 "Any manufacturer or importer","A manufacturer or importer","Any registered manufacturer or registered importer",
 "A registered manufacturer or registered importer","Any training institution","A training institution",
 "A terminal licensee","Any terminal licensee","A licensed operator","Any licensed operator",
 "A licensee or its employee","A licensed operator or his employee",
 "A person, other than a company or corporation,","A company or corporation",
 "Any co-operative society or officer of the co-operative society",
 "Every officer of the company","The master of any ship","Any holder of a licence",
 "Any person, or other authority (but not the local authority)","A stock exchange, derivatives exchange or approved clearing house",
)
SUBJECT="(?:"+"|".join(re.escape(x) for x in sorted(set(ACTORS+EXTRA_ACTORS),key=len,reverse=True))+")"
TRIGGER=re.compile(r"(?P<actor>"+SUBJECT+r")\s+(?:who|which|that)\s+(?P<verb>"+VERB+r")\s+(?:the provisions of\s+)?subsection\s+(?P<targets>"+LIST+r")",re.I)
NEG=re.compile(r"\s+(?P<literal>does not commit an offence|shall not be guilty of an offence|is not guilty of an offence)\.",re.I)
BARE=re.compile(r"\s+(?P<literal>commits an offence|shall be guilty of an offence|is guilty of an offence)(?: (?:under|against) this Act)?\.",re.I)
DECL=r"(?:commits an offence|shall be guilty of an offence|is guilty of an offence)"
EXPLICIT=re.compile(r"\s+(?P<declaration>"+DECL+r")\s+and\s+(?:shall\s*,?\s*on conviction\s*,?\s*be liable|shall be liable\s*,?\s*on conviction\s*,?|is liable on conviction)\s+to\s+(?P<sanction>.+)\.",re.I)
BRANCH_HEAD=re.compile(r"\s+(?P<declaration>"+DECL+r")\s+and\s+shall\s*,?\s*on conviction\s*(?P<kind>,?\s*be liable)?[—–-]",re.I)
BRANCH=re.compile(r"\((?P<label>[ab])\)\s+(?P<condition>where such person is (?:an individual|a body corporate)|in the case of (?:a co-operative society|an officer of the co-operative society|officer of the co-operative society)),\s+(?P<intro>be liable to|to)\s+(?P<sanction>.+?)(?P<ending>; or|;|\.)",re.I)
FIXED_DAILY=re.compile(r"\s+and shall in addition\s*,?\s*be liable to a daily fine of\s+(?P<cap>[a-z0-9 -]+?)\s+ringgit for (?P<unit>each day) during which the offence continues(?P<after> after conviction)$",re.I)
# Preserve the alternative connector as text; never rewrite source offsets.
RANGE_FINE=FINE.replace(r"\s+and\s+not more than",r"\s+(?:but|and)\s+(?:not more than|not exceeding)")
RANGE_PATTERNS=[
 ("fine_only",re.compile(RANGE_FINE,re.I)),
 ("fine_or_prison_or_both",re.compile(RANGE_FINE+r"\s*,?\s+or to\s+"+PRISON+r"\s*,?\s+or to both",re.I)),
 ("prison_or_fine_or_both",re.compile(PRISON+r"\s*,?\s+or to\s+"+RANGE_FINE+r"\s*,?\s+or to both",re.I)),
]
FLAGS={
 "negative_offence_wording":r"\b(?:does not commit an offence|shall not be guilty of an offence|is not guilty of an offence|shall not constitute an offence|not an offence)\b",
 "affirmative_offence_wording":r"\b(?:commits? an offence|shall be guilty of an offence|is guilty of an offence)\b",
 "fine_wording":r"\bfine\b","custody_wording":r"\bimprisonment\b",
 "continuing_wording":r"\b(?:continuing offence|daily fine|for each day|for every day)\b",
 "court_remedy_wording":r"\b(?:may apply to the Court|order of the Court|liable to pay compensation|damages)\b",
 "administrative_refusal_wording":r"\b(?:may refuse to proceed|may refuse the application|may reject the application)\b",
 "derivative_penalty_wording":r"\b(?:same penalties as if|same penalty as|penalty provided for under|liable to the penalty provided)\b",
 "qualification_wording":r"\b(?:subject to|notwithstanding|without prejudice|provided that|unless)\b",
 "actor_branch_wording":r"\b(?:where such person is|if such person is|in the case of an individual|in the case of a body corporate|in the case of a co-operative society)\b",
}
CAP="acts/2007/671-capital-markets-and-services/"
LAND="acts/2010/715-land-public-transport/"
CO="acts/2016/777-companies/"
ENERGY="acts/2024/861-energy-efficiency-and-conservation/"
COOP="acts/1993/502-co-operative-societies/"
SPACE="acts/2022/834-malaysian-space-board/"
BIO="acts/2007/678-biosafety/"
# Whole-line purpose witnesses. These are selected literal observations;
# they do not prove absence of other offences, remedies or liability.
PURPOSE={
 (LAND+"s-007.md",7):("dced43d62158653ac998c0c7034aea5aff8fcb6c","administrative_remedy_review","may refuse to proceed with, hear or determine such application"),
 (LAND+"s-024.md",9):("39937a6661802e745239e84e6dc49b9951a6c320","administrative_remedy_review","may refuse to proceed with, hear or determine such application"),
 (LAND+"s-043.md",9):("b0f49b887422d8f092c27d2391894d9cfdf74cfd","administrative_remedy_review","may refuse to proceed with, hear or determine such application"),
 (LAND+"s-059.md",9):("ba02c241dda3cbbc99a93345d948cc2a3954be68","administrative_remedy_review","may refuse to proceed with, hear or determine such application"),
 (CO+"s-099.md",5):("00605ec033f975868a0dc86c95858254766c2e68","civil_remedy_review","may apply to the Court for an order"),
 (CO+"s-054.md",9):("4e61325256d0f29e785ddd2138dbeb5f6f958455","derivative_penalty_review","the same penalties as if he were an officer of the company"),
}
# Expected ordered target labels, fine lower/upper, custody months, daily
# amounts and literal daily type. Only observed source-local bounds.
POS={
 (ENERGY+"s-005.md",21):("ed32309bc2ac865c82098a4395b04397a651d36f",["1"],[(None,50000,None,None,None)]),
 (ENERGY+"s-005.md",23):("ed32309bc2ac865c82098a4395b04397a651d36f",["2"],[(None,20000,None,None,None)]),
 (ENERGY+"s-006.md",7):("1541b96594441607d95a48ff87344d85eb1fc8f1",["1"],[(None,50000,None,None,None)]),
 (ENERGY+"s-006.md",9):("1541b96594441607d95a48ff87344d85eb1fc8f1",["2"],[(None,20000,None,None,None)]),
 (ENERGY+"s-007.md",17):("34c8a7214fa9ad2746230c8cbc0dfe135ac7107e",["1"],[(None,20000,None,None,None)]),
 (ENERGY+"s-007.md",19):("34c8a7214fa9ad2746230c8cbc0dfe135ac7107e",["2"],[(None,50000,None,None,None)]),
 (ENERGY+"s-008.md",9):("890a585e3a9628b82440bdb7dff93b5af6a4e60c",["2"],[(None,50000,None,None,None)]),
 (ENERGY+"s-011.md",5):("2367b75f82e2fc02a35161e232068a6e54a32c13",["1"],[(None,50000,None,None,None)]),
 (ENERGY+"s-013.md",17):("2ed34590999b7797782705cf3e8835fd068a21b8",["5","6"],[(None,50000,None,None,None)]),
 (ENERGY+"s-018.md",5):("410f21956a68ed7f081d1b63e3c702649e32bcb9",["1"],[(None,50000,24,None,None)]),
 (ENERGY+"s-023.md",15):("ff7b88e0a5fbe84b35a185a8d97b6b94cd4db99d",["2"],[(None,50000,None,None,None)]),
 (ENERGY+"s-024.md",5):("4089c48ce9fce276f7d3ffd2d38f226931cdc665",["1"],[(None,50000,None,None,None)]),
 (ENERGY+"s-031.md",11):("8a04014fb457eccadb037e1922f2582e71ffe557",["1"],[(None,50000,None,None,None)]),
 (LAND+"s-010.md",5):("75edf71b956164552911a6169c041cfa27009a09",["1"],[(1000,10000,12,None,None)]),
 (LAND+"s-011.md",5):("9ce2bef166e6d52ea0bef7f945610e092c6b732e",["1"],[(1000,10000,6,None,None)]),
 (LAND+"s-012.md",13):("98ed385651dac97a62a4b08afb22afca7a11304a",["1"],[(1000,10000,6,None,None)]),
 (LAND+"s-016.md",21):("558372861f3499dc4b216df26f9775c7db2e42fe",["1"],[(1000,10000,12,None,None)]),
 (LAND+"s-016.md",23):("558372861f3499dc4b216df26f9775c7db2e42fe",["1"],[(None,100000,None,None,None)]),
 (COOP+"s-013.md",19):("5a13d1fbec3a87fe5194d163e9323e19aa445fe8",["1"],[(None,200000,None,100,"fixed"),(None,200000,12,100,"fixed")]),
 (COOP+"s-014.md",11):("fb2a5b8497c00c84f28c0ad6ea808aff8c07bec9",["1"],[(None,200000,None,100,"fixed"),(None,200000,12,100,"fixed")]),
 (SPACE+"s-015.md",15):("3ef1846d6758f9b7b503eebf6043103e7592c5d6",["1"],[(None,50000000,360,None,None),(None,100000000,None,None,None)]),
 (BIO+"s-012.md",5):("bc6b38ee8b400e7000f73160d6742f441898b793",["1"],[(None,250000,60,10000,"ceiling"),(None,500000,None,20000,"ceiling")]),
 ("acts/1953/647-animals/s-010.md",7):("ec3f8c123044a9e232b72f35479ea49526aa6701",["1","2"],[(None,5000,None,None,None)]),
}
NEG_CONTROL=(CAP+"s-092.md",13)
BARE_CONTROLS={
 (CO+"s-117.md",39):"4a426248c14734ab526954099203e366372c3449",
 ("acts/1952/366-poisons/s-009.md",7):"4e8867f8dbfed2a5a9677f0f6fab4bdd9eafbf0b",
 ("acts/1975/154-destruction-of-disease-bearing-insects/s-013.md",5):"29d46e3e9367126d543afd34b2147f43ae492a17",
}
def finish(r):r["id"]=exact_id(r);return r
def anchor(ls,i,off,span):return make_anchor(ls,i,off+span[0],off+span[1])
def whole(ls,i):return make_anchor(ls,i,0,len(ls[i]))
def num(raw):
    n=amount(raw)
    return n if type(n) is int and 0<n<=1000000000 else None
def new_range(text):
    for form,rx in RANGE_PATTERNS:
        m=rx.fullmatch(text)
        if not m or not m.groupdict().get("lower"):continue
        g=m.groupdict();lo=num(g["lower"]);hi=num(g["upper"])
        term=num(g["term"]) if g.get("term") else None
        if lo is None or hi is None or lo>hi or (g.get("term") and term is None):return None
        return {"fine_lower_ringgit":lo,"fine_upper_ringgit":hi,
            "imprisonment_max_months":None if term is None else term*(12 if g["unit"].lower().startswith("year") else 1),
            "literal_form":form,"fine_interval_status":"ordered",
            "amount_ranges":{k:m.span(k) for k in ("lower","upper","cap","term","unit") if g.get(k)}}
    return None
def sanction(ls,i,off,text,branch=None):
    cap=DAILY.search(text);fixed=FIXED_DAILY.search(text)
    if cap and fixed:return None
    d=cap or fixed
    if d and d.end()!=len(text):return None
    base=text[:d.start()] if d else text
    p=parse_variant(base) or new_range(base)
    if p is None or p["fine_interval_status"]=="inverted_literal_bounds":return None
    daily=None
    if d:
        n=num(d["cap"])
        if n is None:return None
        daily={"amount_kind":"fixed" if fixed else "ceiling","ringgit_per_stated_unit":n,
            "unit_literal":d["unit"].lower(),"after_conviction_explicit":d["after"] is not None,
            "source_anchor":anchor(ls,i,off,d.span()),"amount_anchor":anchor(ls,i,off,d.span("cap")),
            "unit_anchor":anchor(ls,i,off,d.span("unit"))}
    return {"actor_condition":branch,"fine_lower_ringgit":p["fine_lower_ringgit"],
        "fine_upper_ringgit":p["fine_upper_ringgit"],"imprisonment_max_months":p["imprisonment_max_months"],
        "literal_form":p["literal_form"],"source_anchor":anchor(ls,i,off,(0,len(base))),
        "amount_parts":{k:anchor(ls,i,off,v) for k,v in p["amount_ranges"].items()},"daily":daily}
def branch_pair(ls,block,head,off):
    if len(block["continuation_lines"])!=2:return None
    a,b=block["continuation_lines"];x,y=BRANCH.fullmatch(ls[a]),BRANCH.fullmatch(ls[b])
    if not x or not y or (x["label"],y["label"])!=("a","b") or x["ending"] not in (";","; or") or y["ending"]!=".":return None
    conditions=(x["condition"].lower(),y["condition"].lower())
    if head["kind"]:
        if conditions!=("where such person is an individual","where such person is a body corporate") or x["intro"].lower()!="to" or y["intro"].lower()!="to":return None
    else:
        if conditions!=("in the case of a co-operative society","in the case of an officer of the co-operative society") or x["intro"].lower()!="be liable to" or y["intro"].lower()!="be liable to":return None
    result=[]
    for j,m in ((a,x),(b,y)):
        actor={"literal":m["condition"].lower(),"anchor":anchor(ls,j,0,m.span("condition")),
            "printed_label":m["label"],"terminal_connector":m["ending"]}
        r=sanction(ls,j,m.start("sanction"),m["sanction"],actor)
        if r is None:return None
        result.append(r)
    return result
def observe(ls,block,section,labels,cue):
    i=block["line"];off=block["body_offset"];text=ls[i][off:]
    if len(text)>3000:return None
    qualifier=QUALIFIER.match(text);start=qualifier.end() if qualifier else 0
    m=TRIGGER.match(text,start)
    if not m:return None
    hits=list(TOKEN.finditer(m["targets"]));names=[h[0][1:-1].upper() for h in hits]
    if not names or len(set(names))!=len(names) or any(n not in labels for n in names):return None
    targets=[{"section":section,"subsection":n,"target_anchor":anchor(ls,i,off+m.start("targets"),h.span()),
              "observed_label_anchor":labels[n]["parent_anchor"]} for n,h in zip(names,hits)]
    if targets[0]["target_anchor"]!=cue["target_anchor"] or cue["target"]!={"section":section,"subsection":names[0]}:return None
    t=text[m.end():];tailoff=off+m.end();branches=None;kind=None
    if not block["continuation_lines"] and (neg:=NEG.fullmatch(t)):
        kind="explicit_negative_offence_wording";outcome=anchor(ls,i,tailoff,neg.span("literal"))
    elif not block["continuation_lines"] and (bare:=BARE.fullmatch(t)):
        kind="additional_bare_offence_declaration";outcome=anchor(ls,i,tailoff,bare.span("literal"))
    elif not block["continuation_lines"] and (e:=EXPLICIT.fullmatch(t)):
        b=sanction(ls,i,tailoff+e.start("sanction"),e["sanction"])
        if b is None:return None
        branches=[b];kind="new_explicit_sanction";outcome=anchor(ls,i,tailoff,e.span("declaration"))
    elif (e:=BRANCH_HEAD.fullmatch(t)):
        branches=branch_pair(ls,block,e,tailoff)
        if not branches:return None
        kind="new_explicit_sanction";outcome=anchor(ls,i,tailoff,e.span("declaration"))
    else:return None
    return {"disposition":kind,"actor_literal":m["actor"].lower(),"actor_anchor":anchor(ls,i,off,m.span("actor")),
        "verb_literal":m["verb"].lower(),"trigger_anchor":anchor(ls,i,off,m.span()),
        "qualifier_anchor":anchor(ls,i,off,qualifier.span()) if qualifier else None,
        "outcome_anchor":outcome,"targets":targets,
        "source_parent_anchor":block["parent_anchor"],
        "source_clause_parts":[whole(ls,j) for j in [i]+block["continuation_lines"]],
        "branches":branches or [],"applicability":"unresolved","automatic_penalty_assignment":False}
def profile(ls,i,block):
    ns=[i] if block is None else [block["line"]]+block["continuation_lines"]
    if len(ns)>80 or sum(len(ls[j]) for j in ns)>12000:ns=[i]
    text="\n".join(ls[j] for j in ns)
    # Overlapping lexical flags, not semantic classification. For affirmative
    # wording remove exact negated phrases first, to avoid a known false flag.
    flags=[]
    for k,rx in FLAGS.items():
        s=re.sub(FLAGS["negative_offence_wording"],"",text,flags=re.I) if k=="affirmative_offence_wording" else text
        if re.search(rx,s,re.I):flags.append(k)
    return {"context":"single_cue_line" if ns==[i] else "bounded_subsection_text",
        "context_sha256":sha256(text.encode()),"context_lines":[j+1 for j in ns],"flags":flags}
def signature(o):
    return [(b["fine_lower_ringgit"],b["fine_upper_ringgit"],b["imprisonment_max_months"],
             b["daily"]["ringgit_per_stated_unit"] if b["daily"] else None,b["daily"]["amount_kind"] if b["daily"] else None) for b in o["branches"]]
def run(src,d):
    cues={q["id"]:q for q in d["v86"]["cue_ledger"]};prior=d["v108"]["cue_overlay"]
    require(len(cues)==len(prior)==len({r["prior_v86_id"] for r in prior})==1283,"cue inventory")
    require({r["prior_v86_id"] for r in prior}==set(cues),"cue lineage")
    require(d["v110"]["counts"]["total_bound_cues"]==573 and d["v110"]["counts"]["other_residual_remaining"]==616,"validated v110 baseline")
    roots={r["source_path"]:r for r in d["v93"]["file_root_inventory"]}
    marks={r["source_path"]:r for r in d["v102"]["root_annotation_overlay"]}
    catalogue=defaultdict(list)
    for r in d["v104"]["general_penalty_catalogue"]:catalogue[r["instrument_folder"]].append(r["id"])
    groups=defaultdict(list)
    for r in prior:
        q=cues[r["prior_v86_id"]]
        require(r["id"]==exact_id(r) and r["source_path"]==q["path"] and r["source_blob"]==q["blob"],"prior record drift")
        groups[(q["path"],q["cue_anchor"]["line"])].append(r)
    result={};seen=set();bare_seen=set();purpose_seen=set();negative=False
    for (path,n),group in sorted(groups.items()):
        residual=[r for r in group if r["disposition"]=="deferred_retained"]
        if not residual:continue
        ls,b,digest=src.get(path);root=roots[path]
        require(b==root["source_blob"] and digest==root["source_sha256"],"source pin")
        labels=scope_blocks(ls,root["file_section"],root,marks.get(path))
        block=None if labels is None else next((v for v in labels.values() if v["line"]==n-1),None)
        for r in residual:
            q=cues[r["prior_v86_id"]];require(q["id"]==exact_id(q) and q["blob"]==b,"cue source")
            read(ls,q["cue_anchor"]);read(ls,q["target_anchor"])
            row={"prior_v108_id":r["id"],"prior_v86_id":q["id"],"source_path":path,"source_blob":b,
                "prior_deferred_reason":r["deferred_reason"],"cue_anchor":q["cue_anchor"],
                "disposition":"deferred_lexical_profile","profile":profile(ls,n-1,block),
                "legal_effect":"unresolved","legal_replay_eligible":False}
            o=observe(ls,block,root["file_section"],labels,q) if len(group)==1 and block is not None else None
            if o:
                row.update(disposition=o["disposition"],observation=o)
                if o["disposition"]=="additional_bare_offence_declaration":
                    row["conditional_rule_candidate_ids"]=catalogue[path.rsplit("/",1)[0]]
                    row["specific_penalty_in_law"]="unknown";row["selected_penalty"]=None
            if (path,n) in PURPOSE:
                blob,state,phrase=PURPOSE[path,n];line=ls[n-1]
                require(b==blob and line.count(phrase)==1 and o is None and len(group)==1,"purpose fixture")
                a=line.index(phrase);row.update(disposition=state,purpose_anchor=make_anchor(ls,n-1,a,a+len(phrase)),
                     qualification="selected_pinned_wording_not_no_liability_conclusion")
                purpose_seen.add((path,n))
            if (path,n)==NEG_CONTROL:
                require(b=="0a206c18093e04b68e6a2359b3c98ace56a80e80" and o and o["disposition"]=="explicit_negative_offence_wording" and not o["branches"],"negative fixture")
                negative=True
            if (path,n) in BARE_CONTROLS:
                require(b==BARE_CONTROLS[path,n] and o and o["disposition"]=="additional_bare_offence_declaration" and not o["branches"],"bare fixture")
                bare_seen.add((path,n))
            if (path,n) in POS:
                pin,ts,expected=POS[path,n]
                require(b==pin and o and o["disposition"]=="new_explicit_sanction","positive fixture "+path+":"+str(n))
                require([t["subsection"] for t in o["targets"]]==ts and signature(o)==expected,"positive amounts "+path)
                seen.add((path,n))
            result[q["id"]]=finish(row)
        src.cache.pop(path,None)
    require(seen==set(POS) and bare_seen==set(BARE_CONTROLS) and purpose_seen==set(PURPOSE) and negative,"fixture inventory")
    require(len(result)==616 and len({r["id"] for r in result.values()})==616,"residual conservation")
    require(set(result)=={r["prior_v86_id"] for r in prior if r["disposition"]=="deferred_retained"},"residual ID lineage")
    rows=list(result.values());c=Counter(r["disposition"] for r in rows)
    explicit=[r for r in rows if r["disposition"]=="new_explicit_sanction"]
    bare=c["additional_bare_offence_declaration"]
    count=len(explicit)
    overlay=[]
    for r in prior:
        q=result.get(r["prior_v86_id"])
        overlay.append(finish({"prior_v108_id":r["id"],"prior_v86_id":r["prior_v86_id"],
             "disposition":q["disposition"] if q else r["disposition"],"residual_review_id":q["id"] if q else None,
             "legal_replay_eligible":False}))
    require(len(overlay)==1283 and len({r["prior_v86_id"] for r in overlay})==1283,"full inventory conservation")
    counts={"original_cues_preserved":1283,"prior_bound_preserved":573,"prior_conditional_dependencies_preserved":94,
        "residual_cues_reviewed":616,"residual_dispositions":dict(c),"new_bound_cues":count,"total_bound_cues":573+count,
        "remaining_unbound_cues":710-count,"additional_bare_dependencies":bare,
        "new_sanction_branches":sum(len(r["observation"]["branches"]) for r in explicit),
        "new_target_edges":sum(len(r["observation"]["targets"]) for r in explicit),
        "new_fixed_daily_branches":sum(b["daily"] is not None and b["daily"]["amount_kind"]=="fixed" for r in explicit for b in r["observation"]["branches"]),
        "new_ceiling_daily_branches":sum(b["daily"] is not None and b["daily"]["amount_kind"]=="ceiling" for r in explicit for b in r["observation"]["branches"]),
        "unresolved_profile_only_cues":c["deferred_lexical_profile"],
        "residual_overlapping_flags":dict(Counter(f for r in rows for f in r["profile"]["flags"])),
        "pinned_positive_controls":len(seen),"pinned_bare_controls":len(bare_seen),"pinned_purpose_controls":len(purpose_seen),
        "pinned_negative_controls":1,"automatic_fallback_assignments":0,"confirmed_legal_defects":0,"legal_replay_eligible":0}
    return counts,rows,overlay
def lean_text(c,rows):
    out=["namespace TriggerPurposeV111V112",
      "inductive Outcome where | explicitSanction | bareOffence | negatedOffence | reviewOnly deriving DecidableEq",
      "inductive DailyKind where | fixed | ceiling deriving DecidableEq",
      "structure Daily where","  kind : DailyKind","  amount : Nat",
      "structure Branch where","  fineLower : Option Nat","  fineUpper : Nat","  custody : Option Nat","  daily : Option Daily",
      "def validBranch (b : Branch) : Bool := decide (0 < b.fineUpper) && (match b.fineLower with | none => true | some n => decide (0 < n ∧ n ≤ b.fineUpper)) && (match b.daily with | none => true | some r => decide (0 < r.amount))",
      "def mayBind (o : Outcome) : Bool := o == .explicitSanction",
      "theorem no_negation_binding : mayBind .negatedOffence = false := by decide",
      "theorem no_bare_binding : mayBind .bareOffence = false := by decide",
      "theorem fixed_not_ceiling : DailyKind.fixed ≠ DailyKind.ceiling := by decide",
      f"theorem inventory : ({c['total_bound_cues']} : Nat) + {c['remaining_unbound_cues']} = 1283 := by decide"]
    def opt(n):return "none" if n is None else "(some "+str(n)+")"
    for i,r in enumerate(r for r in rows if r["disposition"]=="new_explicit_sanction"):
        name="branches_"+str(i);items=[]
        for b in r["observation"]["branches"]:
            daily=b["daily"]
            rate="none" if daily is None else "(some ⟨."+daily["amount_kind"]+", "+str(daily["ringgit_per_stated_unit"])+"⟩)"
            items.append("⟨"+", ".join((opt(b["fine_lower_ringgit"]),str(b["fine_upper_ringgit"]),opt(b["imprisonment_max_months"]),rate))+"⟩")
        out.extend([f"def {name} : List Branch := ["+", ".join(items)+"]",f"theorem {name}_valid : {name}.all validBranch = true := by decide"])
    return "\n".join(out+["end TriggerPurposeV111V112",""])
class Tests(unittest.TestCase):
    def test_range(self):
        t="a fine of not less than one thousand ringgit but not more than ten thousand ringgit or to imprisonment for a term not exceeding six months or to both"
        d=new_range(t)
        self.assertEqual((d["fine_lower_ringgit"],d["fine_upper_ringgit"],d["imprisonment_max_months"]),(1000,10000,6))
        self.assertIsNone(new_range(t.replace("ten thousand","five hundred")))
    def test_negation(self):
        self.assertIsNotNone(NEG.fullmatch(" does not commit an offence."))
        self.assertIsNone(BARE.fullmatch(" does not commit an offence."))
        self.assertIsNone(EXPLICIT.fullmatch(" does not commit an offence."))
        self.assertNotIn("affirmative_offence_wording",profile(["does not commit an offence."],0,None)["flags"])
    def test_daily(self):
        s="a fine not exceeding two hundred thousand ringgit and shall in addition , be liable to a daily fine of one hundred ringgit for each day during which the offence continues after conviction"
        r=sanction([s],0,0,s)
        self.assertEqual(r["daily"]["amount_kind"],"fixed");self.assertEqual(r["daily"]["ringgit_per_stated_unit"],100)
        s2="a fine not exceeding two hundred thousand ringgit and, in the case of a continuing offence, to a further fine not exceeding one hundred ringgit for each day during which the offence continues after conviction"
        self.assertEqual(sanction([s2],0,0,s2)["daily"]["amount_kind"],"ceiling")
    def test_trigger(self):
        s="Any energy consumer who contravenes subsection (1) or (2) commits an offence."
        m=TRIGGER.match(s);self.assertEqual([x[0] for x in TOKEN.finditer(m["targets"])],["(1)","(2)"])
        self.assertIsNone(TRIGGER.match(s.replace("Any energy consumer","Some unidentified actor")))
    def test_bare(self):
        self.assertIsNotNone(BARE.fullmatch(" shall be guilty of an offence against this Act."))
        self.assertIsNone(BARE.fullmatch(" commits an offence and shall be liable to a fine."))
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    names=("v86","v93","v102","v104","v108","v110")
    for k in names+("output","lean"):p.add_argument("--"+k,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.output,a.lean,*[getattr(a,k) for k in names])),"missing inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw={k:getattr(a,k).read_bytes() for k in names};d={k:json.loads(v) for k,v in raw.items()}
    for k,v in d.items():require(v["version"]=="v0."+k[1:] and v["corpus_revision"]==PIN and v["research_revision"]==rev,"baseline drift "+k)
    for k in names[:-1]:require(d["v110"]["input_hashes"][k]==sha256(raw[k]),"v110 hash chain")
    counts,rows,overlay=run(src,d);lean=lean_text(counts,rows)
    report={"version":"v0.112","research_revision":rev,"corpus_revision":PIN,"input_hashes":{k:sha256(v) for k,v in raw.items()},
        "counts":counts,"residual_reviews":rows,"cue_overlay":overlay,"lean_sha256":sha256(lean.encode()),
        "limits":"Literal source observations only. Lexical profiles overlap; exact negated wording is not a general exemption or adjudication. No automatic assignment, no legal applicability or source mutation."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(lean)
    print(json.dumps({"counts":counts,"report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
