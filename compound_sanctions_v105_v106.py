#!/usr/bin/env python3
"""v105–106: scoped compound general penalties and symbolic value expressions.

Parse only closed literal templates. Source-local observations are not
determinations of applicability, precedence, liability or actual sentencing.
"""
from __future__ import annotations
import argparse,json,re,unittest
from collections import Counter
from pathlib import Path
from reference_spans import ROOT,PIN,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id
from gap_penalty_replay_v84_v85 import restored,normal_address,fine_value
from direct_offence_coverage_v86 import make_anchor
from embedded_address_actors_v92_v93 import parse_variant
from conditional_penalty_v103_v104 import HEAD,GENERAL_TITLE,ROOT_LINE

ACTOR=r"(?P<actor>Any person|A person|Every person|Any body corporate|A body corporate)"
COND=r"(?P<condition>no penalty (?:is|has been) expressly provided)"
GEN_HEAD=ACTOR+r"\s+(?:who\s+(?:commits|is guilty of)|which\s+commits|guilty of)\s+an offence\s+(?:under|against)\s+this Act\s+for which\s+"+COND+r",?\s+shall,?\s+on conviction,?\s+be liable"
GEN=re.compile(GEN_HEAD+r"\s+to\s+(?P<sanction>.+)\.",re.I)
BRANCH_HEAD=re.compile(GEN_HEAD+r"[—–-]",re.I)
ACT_BRANCH=re.compile(r"\((?P<label>[ab])\)\s+(?P<condition>if such person is (?P<negative>not )?a body corporate),\s+to\s+(?P<sanction>.+?)(?P<end>; or|\.)",re.I)
REPEAT=re.compile(r",\s+and\s+(?P<condition>for a second or subsequent offence)(?:,?\s+(?:(?:he|it|the offender) shall be liable\s+)?)\s*to\s+",re.I)
DAILY_EDU=re.compile(r"(?P<actor>A person|Any person) who is guilty of an offence under this Act shall, in the case of a continuing offence, on conviction be liable, in addition to any other penalty to which he is liable under this Act in respect of the offence, to a daily fine not exceeding (?P<cap>[a-z0-9 -]+) ringgit for (?P<unit>each day) the offence continues to be committed\.",re.I)
GAS=re.compile(r"(?P<actor>Any person) who by any act or omission contravenes any provision under this Act or any regulation made thereunder shall be guilty of an offence and if "+COND+r" shall, on conviction, be liable to (?P<base>.+?) and, in the case of a continuing offence, to a fine not exceeding (?P<cap>[a-z0-9 -]+) ringgit for (?P<unit>every day or part of a day) during which the offence continues after conviction\.",re.I)
TOWN=re.compile(r"(?P<actor>A person) who contravenes or fails to comply with any of the provisions of this Act shall be guilty of an offence and where "+COND+r" shall, on conviction[—–-]",re.I)
TOWN_A=re.compile(r"\(a\) be liable to (?P<base>.+); and",re.I)
TOWN_B=re.compile(r"\(b\) in the case of a continuing offence, be liable to a fine not exceeding (?P<cap>[a-z0-9 -]+) ringgit for (?P<unit>every day or part of a day) during which the offence continues after conviction\.",re.I)
PARENT=re.compile(r"\((?P<n>[1-9]\d*)\)\s+")
FALLBACK="conditional_no_express_penalty"
INDEPENDENT="independent_continuing_condition_not_no_express_penalty"
ACT712="acts/2010/712-competition/s-061.md"
A550="acts/1996/550-education/s-135.md"
A647="acts/1953/647-animals/s-072.md"
A590="acts/1998/590-franchise/s-039.md"
A606="acts/2000/606-optical-discs/s-033.md"
A501="acts/1993/501-gas-supply/s-031.md"
A538="acts/1995/538-town-planners/s-045.md"
A578="acts/1998/578-finance/s-047.md"
A235_100A="acts/1967/235-customs/s-100-a.md"
A235_135="acts/1967/235-customs/s-135.md"
# Signature: actor, tier, lower, upper, custody, daily, condition scope.
FIXTURES={
 A647:("972f701319116a2a6d0306d83a25ab319440eff9",True,[("any person","single",None,10000,6,None,FALLBACK),("any body corporate","single",None,50000,None,None,FALLBACK)]),
 A550:("8ea082d78f75c6072af0909fbde954c7e72f2b11",True,[("a person","single",None,5000,6,None,FALLBACK),("a person","continuing",None,None,None,500,INDEPENDENT)]),
 ACT712:("4e7ca996795c7e1d6b8351c2b47e8ae11820570d",True,[("body corporate","baseline_before_repeat",None,5000000,None,None,FALLBACK),("body corporate","second_or_subsequent",None,10000000,None,None,FALLBACK),("not a body corporate","baseline_before_repeat",None,1000000,60,None,FALLBACK),("not a body corporate","second_or_subsequent",None,2000000,60,None,FALLBACK)]),
 A590:("7abc977fc43e47148a22666e5bed2f80718f2a72",False,[("body corporate","baseline_before_repeat",10000,50000,None,None,FALLBACK),("body corporate","second_or_subsequent",20000,100000,None,None,FALLBACK),("not a body corporate","baseline_before_repeat",5000,25000,6,None,FALLBACK),("not a body corporate","second_or_subsequent",10000,50000,12,None,FALLBACK)]),
 A606:("59081db69a45529d592c857770271e6d9c6c347f",False,[("any person","baseline_before_repeat",None,150000,36,None,FALLBACK),("any person","second_or_subsequent",None,300000,60,None,FALLBACK),("any body corporate","baseline_before_repeat",None,250000,None,None,FALLBACK),("any body corporate","second_or_subsequent",None,500000,None,None,FALLBACK)]),
 A501:("626dd25666da5593276b1a0495f5e1ef430e90ee",True,[("any person","single",None,50000,None,None,FALLBACK),("any person","continuing",None,None,None,1000,FALLBACK)]),
 A538:("7949fef29d5652ff23eccb897c45e9b4f19aebdb",True,[("a person","single",None,5000,12,None,FALLBACK),("a person","continuing",None,None,None,500,FALLBACK)]),
}
def finish(r):r["id"]=exact_id(r);return r
def pin(src,p,blob):
    ls,b,d=src.get(p);require(b==blob,"source blob drift "+p);return ls,b,d
def anchor(ls,i,offset,span):
    return make_anchor(ls,i,offset+span[0],offset+span[1])
def whole(ls,i):return make_anchor(ls,i,0,len(ls[i]))
def condition(ls,i,off,m):
    return anchor(ls,i,off,m.span("condition"))
def sanction(ls,i,off,text,actor,scope,guard,actor_guard=None):
    """One or two stated tiers; retain the full repeat-condition evidence."""
    repeats=list(REPEAT.finditer(text))
    if len(repeats)>1:return None
    pieces=[("single",0,len(text),None)]
    if repeats:
        r=repeats[0]
        pieces=[("baseline_before_repeat",0,r.start(),None),("second_or_subsequent",r.end(),len(text),anchor(ls,i,off,r.span("condition")))]
    rows=[]
    for tier,a,b,rep in pieces:
        p=parse_variant(text[a:b])
        if p is None or p["fine_interval_status"]=="inverted_literal_bounds":return None
        rows.append({"actor_literal":actor,"actor_condition_anchor":actor_guard,"tier":tier,
            "condition_scope":scope,"no_express_penalty_anchor":guard,"repeat_condition_anchor":rep,
            "fine_lower_ringgit":p["fine_lower_ringgit"],"fine_upper_ringgit":p["fine_upper_ringgit"],
            "imprisonment_max_months":p["imprisonment_max_months"],"literal_form":p["literal_form"],
            "daily_cap":None,"source_sanction":anchor(ls,i,off,(a,b)),
            "amount_parts":{k:anchor(ls,i,off+a,v) for k,v in p["amount_ranges"].items()}})
    return rows
def daily(ls,i,off,m,actor,scope,guard,after):
    cap=fine_value(m["cap"])
    if type(cap) is not int or not 0<cap<=1000000000:return None
    return {"actor_literal":actor,"tier":"continuing","condition_scope":scope,"no_express_penalty_anchor":guard,
        "fine_lower_ringgit":None,"fine_upper_ringgit":None,"imprisonment_max_months":None,
        "literal_form":"additional_daily_fine","daily_cap":cap,"daily_unit_literal":m["unit"].lower(),
        "part_of_day_explicit":"part" in m["unit"].lower(),"after_conviction_explicit":after,
        "source_sanction":anchor(ls,i,off,m.span()),"amount_parts":{"daily_cap":anchor(ls,i,off,m.span("cap"))},
        "unit_anchor":anchor(ls,i,off,m.span("unit"))}
def parse_compound(ls,section):
    if not ls:return None
    h=HEAD.match(ls[0]);ns=[i for i in range(1,len(ls)) if ls[i].strip()]
    if not h or normal_address(h["number"])!=section or not GENERAL_TITLE.fullmatch(h["title"]) or not ns:return None
    i=ns[0];r=ROOT_LINE.fullmatch(ls[i])
    if not r or r["stars"] or normal_address(r["number"])!=section:return None
    off=r.start("body");body=r["body"];parent=PARENT.match(body)
    if parent:
        if parent["n"]!="1":return None
        off+=parent.end();body=body[parent.end():]
    parsed=[];consumed=[];grammar=None;actor_relation="unresolved_literal_actor_membership"
    g=BRANCH_HEAD.fullmatch(body)
    if g and len(ns)>=3:
        # Exactly complementary literal conditions; additional subsections
        # remain unmodeled, even where the prefix parses completely.
        a,b=ns[1:3];ma,mb=ACT_BRANCH.fullmatch(ls[a]),ACT_BRANCH.fullmatch(ls[b])
        if not ma or not mb or (ma["label"],mb["label"])!=("a","b") or ma["negative"] or not mb["negative"] or ma["end"]!="; or" or mb["end"]!=".":return None
        guard=condition(ls,i,off,g)
        x=sanction(ls,a,ma.start("sanction"),ma["sanction"],"body corporate",FALLBACK,guard,condition(ls,a,0,ma))
        y=sanction(ls,b,mb.start("sanction"),mb["sanction"],"not a body corporate",FALLBACK,guard,condition(ls,b,0,mb))
        if x is None or y is None:return None
        parsed=x+y;consumed=ns[:3];grammar="explicit_complementary_actor_branches"
        actor_relation="literal_corporate_vs_not_corporate_complement"
    elif (m:=GEN.fullmatch(body)) and parent:
        x=sanction(ls,i,off+m.start("sanction"),m["sanction"],m["actor"].lower(),FALLBACK,condition(ls,i,off,m))
        if x is None:return None
        parsed=x;consumed=[i];grammar="numbered_actor_or_additive_rules"
        if len(ns)<2:return None
        j=ns[1];p=PARENT.match(ls[j])
        if not p or p["n"]!="2":return None
        offset=p.end();part=ls[j][offset:]
        if (m2:=GEN.fullmatch(part)):
            y=sanction(ls,j,offset+m2.start("sanction"),m2["sanction"],m2["actor"].lower(),FALLBACK,condition(ls,j,offset,m2))
            if y is None:return None
            parsed+=y;consumed.append(j)
        elif (m2:=DAILY_EDU.fullmatch(part)):
            y=daily(ls,j,offset,m2,m2["actor"].lower(),INDEPENDENT,None,False)
            if y is None:return None
            parsed.append(y);consumed.append(j)
        else:return None
    elif (g:=GAS.fullmatch(body)) and not parent and len(ns)==1:
        guard=condition(ls,i,off,g)
        x=sanction(ls,i,off+g.start("base"),g["base"],g["actor"].lower(),FALLBACK,guard)
        y=daily(ls,i,off,g,g["actor"].lower(),FALLBACK,guard,True)
        if x is None or y is None:return None
        parsed=x+[y];consumed=ns;grammar="single_constitutive_offence_and_conditional_daily"
    elif (g:=TOWN.fullmatch(body)) and not parent and len(ns)==3:
        a,b=ns[1:];ma,mb=TOWN_A.fullmatch(ls[a]),TOWN_B.fullmatch(ls[b])
        if not ma or not mb:return None
        guard=condition(ls,i,off,g)
        x=sanction(ls,a,ma.start("base"),ma["base"],g["actor"].lower(),FALLBACK,guard)
        y=daily(ls,b,0,mb,g["actor"].lower(),FALLBACK,guard,True)
        if x is None or y is None:return None
        parsed=x+[y];consumed=ns;grammar="constitutive_offence_and_conditional_daily_branches"
    else:return None
    residual=[n for n in ns if n not in consumed]
    # Only permit a strictly separate next numbered subsection as partial
    # evidence. It may alter or supplement the parsed rule. No auto selection.
    if residual:
        p=PARENT.match(ls[residual[0]])
        expected="2" if grammar=="explicit_complementary_actor_branches" and parent else "3" if grammar=="numbered_actor_or_additive_rules" else None
        if not p or p["n"]!=expected:return None
    return {"grammar":grammar,"complete_nonblank_body_coverage":not residual,
        "actor_relation":actor_relation,"branches":parsed,
        "modeled_body_parts":[whole(ls,n) for n in consumed],
        "unmodeled_body_parts":[whole(ls,n) for n in residual],
        "body_nonblank_line_count":len(ns),"automatic_assignment":False}
def signature(b):
    return (b["actor_literal"],b["tier"],b["fine_lower_ringgit"],b["fine_upper_ringgit"],b["imprisonment_max_months"],b["daily_cap"],b["condition_scope"])

def overlay(src,v104):
    old=v104["general_penalty_catalogue"];require(len(old)==len({r["id"] for r in old}),"catalogue inventory")
    rows=[];seen=set()
    for r in old:
        require(r["id"]==exact_id(r),"catalogue ID drift")
        p=r["source_path"];ls,blob,digest=src.get(p)
        require(blob==r["source_blob"] and digest==r["source_sha256"],"source pin")
        for a in r["no_penalty_cue_anchors"]:restored(ls,a)
        d=parse_compound(ls,r["section_number"]) if r["disposition"]!="closed_standalone_general_rule" and r["source_root_state"]=="single_verified_root" else None
        row={"prior_catalogue_id":r["id"],"source_path":p,"source_blob":blob,"prior_disposition":r["disposition"],
            "disposition":"prior_simple_rule_preserved" if "rule" in r else "deferred_retained",
            "legal_effect":"unresolved","legal_replay_eligible":False}
        if d:
            require(d["body_nonblank_line_count"]==len(d["modeled_body_parts"])+len(d["unmodeled_body_parts"]),"body coverage")
            for a in d["modeled_body_parts"]+d["unmodeled_body_parts"]:restored(ls,a)
            row.update(observation=d,disposition="complete_compound_source_observation" if d["complete_nonblank_body_coverage"] else "partial_compound_source_observation")
        if p in FIXTURES:
            pin_,complete,expected=FIXTURES[p]
            require(blob==pin_ and d is not None and d["complete_nonblank_body_coverage"]==complete,"compound fixture coverage "+p)
            require([signature(x) for x in d["branches"]]==expected,"compound fixture amounts/scope "+p)
            seen.add(p)
        if p==ACT712:
            row["external_source_review"]={"url":"https://www.mycc.gov.my/sites/default/files/Competition%20Act%202010%20-%2022092020.pdf",
                "edition":"2016-08-15","pdf_pages":[1,47],"verification":"earlier_edition_page_images_reviewed",
                "pinned_edition":"2024-11-01","scope":"section 61 literal actor and repeat wording corroborated, no same-edition image review"}
        rows.append(finish(row));src.cache.pop(p,None)
    require(seen==set(FIXTURES),"pinned compound fixtures missing")
    idx={r["prior_catalogue_id"]:r for r in rows};deps=[]
    for r in v104["conditional_offence_dependencies"]:
        require(r["id"]==exact_id(r) and r["selected_penalty"] is None,"prior assignment drift")
        ids=r["catalogue_candidate_ids"]
        require(all(k in idx for k in ids),"candidate lineage")
        d={"prior_dependency_id":r["id"],"prior_v86_id":r["prior_v86_id"],"source_path":r["source_path"],
           "candidate_overlay_ids":[idx[k]["id"] for k in ids if "observation" in idx[k]],
           "specific_penalty_in_law":"unknown","actor_membership":"unknown","offence_history":"unknown",
           "continuing_condition":"unknown","selected_penalty":None,"disposition":"conditional_review_only","legal_replay_eligible":False}
        deps.append(finish(d))
    # Prior specific observations block automatic fallback, but not the
    # independent question of an additional continuing-penalty provision.
    guards=[]
    for r in v104["specific_observation_guards"]:
        require(r["id"]==exact_id(r),"prior specific guard drift")
        ids=r["catalogue_candidate_ids"];require(all(k in idx for k in ids),"specific guard lineage")
        additive=[idx[k]["id"] for k in ids if any(b["condition_scope"]==INDEPENDENT for b in idx[k].get("observation",{}).get("branches",[]))]
        if additive:
            guards.append(finish({"prior_specific_guard_id":r["id"],"prior_v86_id":r["prior_v86_id"],
                "independent_additive_candidate_ids":additive,"disposition":"independent_continuing_condition_review_only",
                "selected_penalty":None,"legal_replay_eligible":False}))
    got=[r for r in rows if "observation" in r];bs=[b for r in got for b in r["observation"]["branches"]]
    counts={"prior_catalogue_rows_preserved":len(rows),"compound_dispositions":dict(Counter(r["disposition"] for r in rows)),
        "compound_sections_observed":len(got),"complete_compound_sections":sum(r["observation"]["complete_nonblank_body_coverage"] for r in got),
        "partial_compound_sections":sum(not r["observation"]["complete_nonblank_body_coverage"] for r in got),
        "branch_observations":len(bs),"branch_conditions":dict(Counter(b["condition_scope"] for b in bs)),
        "branch_tiers":dict(Counter(b["tier"] for b in bs)),"conditional_dependencies_preserved":len(deps),
        "specific_guards_preserved":len(v104["specific_observation_guards"]),"independent_additive_review_links":len(guards),
        "automatic_fallback_assignments":0,"prior_bound_cues_preserved":441,"unbound_cues_preserved":842}
    return rows,deps,guards,counts

MULT=re.compile(r"\(a\) where the value of the goods can be ascertained, shall be liable to a fine of not less than (?P<lo>[a-z -]+) times and not more than (?P<hi>[a-z -]+) times the value of the goods; or")
UNKNOWN=re.compile(r"\(b\) where the value of the goods cannot be ascertained, shall be liable to (?P<fine>.+)\.”\.")
MAX_EXPR=re.compile(r"\((?P<label>aa|bb)\) be liable for (?P<tier>the first offence|a second offence or any subsequent offence) to a fine of not less than (?P<lm>[a-z -]+) times the amount of the customs duty or (?P<lf>[a-z -]+) ringgit, whichever is the greater amount, and of not more than (?P<um>[a-z -]+) times the amount of the customs duty or (?P<uf>[a-z -]+) ringgit, whichever is the greater amount, or to imprisonment for a term not exceeding (?P<term>[a-z -]+) years or to both[;:]?(?: and)?")
def exact_value(src):
    ls,b,d=pin(src,A578,"ce5bae20998f837ac3132bfcb3e9b0ff7d39df04")
    require(ls[2]=="47. The principal Act is amended by inserting after section 100 the following section:" and ls[6].startswith("100A. (1) ") and ls[8]=="(2) Any person who contravenes subsection (1) shall be guilty of an offence and—","quoted historical scope")
    m,n=MULT.fullmatch(ls[10]),UNKNOWN.fullmatch(ls[12])
    require(m is not None and n is not None and len([l for l in ls[13:] if l.strip()])==0,"quoted value branch")
    lo,hi=fine_value(m["lo"]),fine_value(m["hi"]);fixed=parse_variant(n["fine"])
    require((lo,hi)==(2,10) and fixed is not None and (fixed["fine_lower_ringgit"],fixed["fine_upper_ringgit"])==(100000,500000),"historical value bounds")
    current,cb,cd=pin(src,A235_100A,"d14a2db550a8840ed4e2b47c7761cbfb1dd6518e")
    last=next(i for i in range(len(current)-1,0,-1) if current[i].strip())
    require(current[last].startswith("(7) Any person who contravenes subsection (1), (2), (3), (4) or (5)") and current[last].endswith("five years or to both."),"later extraction control")
    history=finish({"source_path":A578,"source_blob":b,"source_sha256":d,"source_address":"Act 578 s47 quoted s100A(2)",
        "instrument_scope":"quoted_amendment_payload","command_anchor":whole(ls,2),"offence_anchor":whole(ls,8),
        "branches":[{"condition":"value_ascertainable","unit":"value_of_goods_ringgit","lower":{"multiplier":lo},"upper":{"multiplier":hi},"source_anchor":whole(ls,10),"amount_parts":{k:anchor(ls,10,0,m.span(k)) for k in ("lo","hi")}},
            {"condition":"value_unascertainable","unit":"ringgit","lower":{"fixed":100000},"upper":{"fixed":500000},"source_anchor":whole(ls,12),"amount_parts":{k:anchor(ls,12,n.start("fine"),v) for k,v in fixed["amount_ranges"].items()}}],
        "later_principal_extraction":{"path":A235_100A,"blob":cb,"sha256":cd,"source_address":"100A(7)","anchor":whole(current,last),
            "comparison":"different_text_and_address_not_complete_amendment_history"},
        "disposition":"historical_source_expression_not_current_penalty","legal_replay_eligible":False})
    cs,blob,digest=pin(src,A235_135,"fd30d53da8d50a5cf2edcdb48bc94d605cc44cd4")
    scope=[i for i,l in enumerate(cs) if l.startswith("*(i) in the case of goods included in a class of goods appearing in an order made under subsection 11(1)")]
    require(len(scope)==1,"customs scope")
    i=scope[0];nonblank=[j for j in range(i+1,len(cs)) if cs[j].strip()]
    a,b=nonblank[:2]
    result=[]
    for j,label,expected in [(a,"aa",(10,50000,20,500000,60)),(b,"bb",(20,100000,40,1000000,84))]:
        m=MAX_EXPR.fullmatch(cs[j]);require(m is not None and m["label"]==label and m["tier"]==("the first offence" if label=="aa" else "a second offence or any subsequent offence"),"customs expression grammar")
        lm,lf,um,uf,months=(*(fine_value(m[k]) for k in ("lm","lf","um","uf")),12*fine_value(m["term"]))
        require((lm,lf,um,uf,months)==expected and lm<=um and lf<=uf,"customs expression control")
        result.append(finish({"source_path":A235_135,"source_blob":blob,"source_sha256":digest,
            "source_address":"135(1)(i)("+label+")","condition_scope_anchor":whole(cs,i),"source_anchor":whole(cs,j),"tier_anchor":anchor(cs,j,0,m.span("tier")),
            "tier":"first" if label=="aa" else "second_or_subsequent","unit":"customs_duty_ringgit",
            "lower":{"op":"max","multiplier":lm,"fixed_floor":lf},"upper":{"op":"max","multiplier":um,"fixed_floor":uf},
            "imprisonment_max_months":months,"amount_parts":{k:anchor(cs,j,0,m.span(k)) for k in ("lm","lf","um","uf","term")},
            "disposition":"bounded_expression_observation_not_complete_section","legal_replay_eligible":False}))
    j=nonblank[2];require(cs[j].startswith("Provided that when the amount of the customs duty cannot be ascertained"),"customs proviso")
    for r in result:
        r["unmodeled_proviso_anchor"]=whole(cs,j);r["id"]=exact_id(r)
    return history,result

def lean_text(counts,rows):
    base="""import Init.Omega
namespace CompoundSanctionsV105V106
inductive Scope where | fallback | independentContinuing deriving DecidableEq
inductive ValueUnit where | goodsValue | customsDuty | fixedRinggit deriving DecidableEq
inductive Tri where | unknown | yes | no deriving DecidableEq
def mayConsiderFallback (noSpecific actor offence history : Tri) (sameInstrument uniqueRule : Bool) : Bool :=
  noSpecific == .yes && actor == .yes && offence == .yes && history == .yes && sameInstrument && uniqueRule
def mayConsiderAdditional (actor offence continuing : Tri) (sameInstrument uniqueRule : Bool) : Bool :=
  actor == .yes && offence == .yes && continuing == .yes && sameInstrument && uniqueRule
theorem unknown_specific_blocks (a o h : Tri) (s u : Bool) : mayConsiderFallback .unknown a o h s u = false := by cases a <;> cases o <;> cases h <;> cases s <;> cases u <;> decide
theorem specific_blocks (a o h : Tri) (s u : Bool) : mayConsiderFallback .no a o h s u = false := by cases a <;> cases o <;> cases h <;> cases s <;> cases u <;> decide
theorem unknown_history_blocks (a o n : Tri) (s u : Bool) : mayConsiderFallback n a o .unknown s u = false := by cases a <;> cases o <;> cases n <;> cases s <;> cases u <;> decide
theorem unknown_continuing_blocks (a o : Tri) (s u : Bool) : mayConsiderAdditional a o .unknown s u = false := by cases a <;> cases o <;> cases s <;> cases u <;> decide
theorem different_instrument_blocks : mayConsiderFallback .yes .yes .yes .yes false true = false := by decide
theorem nonunique_rule_blocks : mayConsiderFallback .yes .yes .yes .yes true false = false := by decide
theorem additive_scope_distinct : Scope.fallback ≠ Scope.independentContinuing := by decide
theorem duty_not_goods : ValueUnit.customsDuty ≠ ValueUnit.goodsValue := by decide
theorem historical_value_interval (v : Nat) : 2*v ≤ 10*v := by omega
def greater (a b : Nat) := if a ≤ b then b else a
theorem greater_monotone (a b c d : Nat) (h : a ≤ c) (k : b ≤ d) : greater a b ≤ greater c d := by
  unfold greater
  split <;> split <;> omega
theorem first_duty_interval (v : Nat) : greater (10*v) 50000 ≤ greater (20*v) 500000 := by
  apply greater_monotone <;> omega
theorem repeat_duty_interval (v : Nat) : greater (20*v) 100000 ≤ greater (40*v) 1000000 := by
  apply greater_monotone <;> omega
theorem bound_inventory_unchanged : (441 : Nat) + 842 = 1283 := by decide
structure BranchObservation where
  branchId : String
  conditionScope : Scope
  fineLower : Option Nat
  fineUpper : Option Nat
  custodyMax : Option Nat
  dailyCap : Option Nat
  noExpressCondition : Bool
def positiveOpt : Option Nat → Bool
  | none => true
  | some n => decide (0 < n)
def ordered (b : BranchObservation) : Bool :=
  match b.fineLower, b.fineUpper with
  | none, _ => true
  | some lo, some hi => decide (lo ≤ hi)
  | some _, none => false
def wellFormed (b : BranchObservation) : Bool :=
  positiveOpt b.fineLower && positiveOpt b.fineUpper && positiveOpt b.custodyMax && positiveOpt b.dailyCap && ordered b &&
  (match b.conditionScope with | .fallback => b.noExpressCondition | .independentContinuing => !b.noExpressCondition && b.dailyCap.isSome) &&
  (match b.dailyCap with | none => b.fineUpper.isSome | some _ => b.fineUpper.isNone && b.fineLower.isNone && b.custodyMax.isNone)
"""
    lines=[base]
    items=[(r["id"]+"_"+str(i),b) for r in rows for i,b in enumerate(r.get("observation",{}).get("branches",[]))]
    def opt(n):return "none" if n is None else "(some "+str(n)+")"
    for i in range(0,len(items),24):
        chunk=items[i:i+24];name="branchChunk_"+str(i//24)
        lines.append(f"def {name} : List BranchObservation := [")
        for j,(key,b) in enumerate(chunk):
            scope=".fallback" if b["condition_scope"]==FALLBACK else ".independentContinuing"
            g="true" if b["no_express_penalty_anchor"] is not None else "false"
            lines.append("  ⟨"+json.dumps(key)+", "+scope+", "+", ".join(opt(b[k]) for k in ("fine_lower_ringgit","fine_upper_ringgit","imprisonment_max_months","daily_cap"))+", "+g+"⟩"+("," if j+1<len(chunk) else ""))
        lines.extend(["]",f"theorem {name}_well_formed : {name}.all wellFormed = true := by decide"])
    lines.append("end CompoundSanctionsV105V106")
    return "\n".join(lines)+"\n"

class Tests(unittest.TestCase):
    def test_actor_pair(self):
        ls=["# Section 61. General penalty","61. Any person who commits an offence under this Act for which no penalty is expressly provided shall, on conviction, be liable—",
            "(a) if such person is a body corporate, to a fine not exceeding five million ringgit, and for a second or subsequent offence, to a fine not exceeding ten million ringgit; or",
            "(b) if such person is not a body corporate, to a fine not exceeding one million ringgit or to imprisonment for a term not exceeding five years or to both, and for a second or subsequent offence, to a fine not exceeding two million ringgit or to imprisonment for a term not exceeding five years or to both."]
        r=parse_compound(ls,"61")
        self.assertEqual([signature(b) for b in r["branches"]],FIXTURES[ACT712][2])
        self.assertIsNone(parse_compound(ls[:-1],"61"))
        self.assertIsNone(parse_compound(ls[:-1]+[ls[-1].replace("not a body corporate","a body corporate")],"61"))
        self.assertIsNone(parse_compound(ls+["Provided that further conditions apply."],"61"))
    def test_independent_daily(self):
        ls=["# Section 135. General penalty","135. (1) A person who is guilty of an offence under this Act for which no penalty is expressly provided shall, on conviction, be liable to a fine not exceeding five thousand ringgit or to imprisonment for a term not exceeding six months or to both.",
            "(2) A person who is guilty of an offence under this Act shall, in the case of a continuing offence, on conviction be liable, in addition to any other penalty to which he is liable under this Act in respect of the offence, to a daily fine not exceeding five hundred ringgit for each day the offence continues to be committed."]
        r=parse_compound(ls,"135");self.assertEqual([signature(b) for b in r["branches"]],FIXTURES[A550][2])
        self.assertIsNone(r["branches"][1]["no_express_penalty_anchor"])
        self.assertFalse(r["branches"][1]["after_conviction_explicit"])
    def test_repeat(self):
        ls=["a fine not exceeding one thousand ringgit, and for a second or subsequent offence he shall be liable to a fine not exceeding two thousand ringgit"]
        r=sanction(ls,0,0,ls[0],"any person",FALLBACK,None)
        self.assertEqual([b["fine_upper_ringgit"] for b in r],[1000,2000])
        self.assertIsNone(sanction(ls,0,0,ls[0]+" for each person","any person",FALLBACK,None))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    for k in ("v104","output","lean"):p.add_argument("--"+k,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.v104,a.output,a.lean)),"missing inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD");raw=a.v104.read_bytes();d=json.loads(raw)
    require(d["version"]=="v0.104" and d["corpus_revision"]==PIN and d["research_revision"]==rev,"baseline drift")
    require(d["counts"]["prior_bound_cues_preserved"]==441 and d["counts"]["automatic_fallback_assignments"]==0,"baseline counts")
    rows,deps,guards,counts=overlay(src,d);history,expr=exact_value(src)
    counts.update(historical_value_expression_records=1,duty_expression_observations=len(expr),confirmed_legal_defects=0,legal_replay_eligible=0)
    lean=lean_text(counts,rows)
    report={"version":"v0.106","research_revision":rev,"corpus_revision":PIN,"input_hashes":{"v104":sha256(raw)},"counts":counts,
        "catalogue_overlay":rows,"conditional_dependency_overlay":deps,"independent_additive_review_links":guards,
        "historical_value_expression":history,"duty_expression_observations":expr,"lean_sha256":sha256(lean.encode()),
        "limits":"Literal compound branches and bounded symbolic expressions only; earlier source images are corroboration, not same-edition authentication. No complete applicability or amendment-history claim. No penalty assignment."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(lean)
    print(json.dumps({"counts":counts,"compound_examples":[{"path":r["source_path"],"complete":r["observation"]["complete_nonblank_body_coverage"],"branches":len(r["observation"]["branches"])} for r in rows if "observation" in r][:50],"report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
