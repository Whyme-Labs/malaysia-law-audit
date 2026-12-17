#!/usr/bin/env python3
"""v139–140: source-root cross-section penalty/consequence replay.

The unit is a frozen lexical cue. Named-section resolution is distinct from
a legal obligation, and source-local sanction wording is not an operative
sentence. No dates or legal eligibility are assigned.
"""
from __future__ import annotations
import argparse,json,re,unittest
from collections import Counter,defaultdict
from pathlib import Path
from reference_spans import ROOT,PIN,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id
from root_replay_v109_v110 import read,parent_inventory
from nested_actor_tiers_v113_v114 import iter_anchors
from actor_duty_versioned_v117_v118 import at,whole
from notice_annotated_sanctions_v121_v122 import W,value

# Closed, source-reviewed prefixes. Inherited addresses remain explicitly
# typed; the prefix must match exactly, including punctuation and qualifiers.
# Each expected signature: fine floor, cap, custody months, daily amount.
def sec(s,role="direct"):
    return (s,s,None,role)
def sub(s,p,token=None,role="direct"):
    return (token or f"{s}({p})",s,p,role)
F={
 ("189","9"):("12eb0bf5825adf8c3c8996aa3f0cc402377d8986",
  "Any person who contravenes section 6 or section 8",[sec("6"),sec("8")],"partial_repeat",None),
 ("118","10K"):("c01174213ffdc5c70f9469564ccfd7af2425d7e1",
  "Any person who contravenes section 10C, subsection 10D(2) or section 10E",[sec("10C"),sub("10D","2"),sec("10E")],"range_alt",(10000,100000,60,None)),
 ("543","57A"):("58439087782b7cffe2a759d703477967369311e2",
  "Any person who, without reasonable excuse, contravenes subsection 34A(1), (2), (3), (4) or (5)",
  [sub("34A","1"),*[sub("34A",p,"("+p+")") for p in "2345"]],"range_alt",(300,10000,12,None)),
 ("543","57B"):("6e9b0221a3513b1a69165d404b4f7c2f267d6946",
  "Any person who, without reasonable excuse, contravenes subsection 34B(1) or (6)",[sub("34B","1"),sub("34B","6","(6)")],"range_alt",(200,20000,6,None)),
 ("164","36"):("2766a591d27f4725f8d6eea1610bc46c362e3ecb",
  "Any person who contravenes section 32",[sec("32")],"repeat_conviction",[(None,1000,12,None),(None,2000,24,None)]),
 ("303","36"):("6014e5a0cc29e37a94bad90b6575754cfdbc5b80",
  "Any person who contravenes section 32",[sec("32")],"repeat_offence",[(None,500,3,None),(None,1000,6,None)]),
 ("441","107"):("53cfcd96adca9b81b4433b66854740e47a070614",
  "Where the register of members is kept at some place other than the registered office of a Labuan company and, by reason of any default of the person in charge of such office, the company fails to comply with section 106",[sec("106","company_default")],"derivative",None),
 ("445","22EA"):("d583dca8f1827b28c061ae4a98152766e0f89a63",
  "Any person who, without reasonable excuse, contravenes subsection 22DA(1), (6) or (7)",[sub("22DA","1"),sub("22DA","6","(6)"),sub("22DA","7","(7)")],"range_alt",(200,20000,6,None)),
 ("446","32"):("b7fae84df71152aeed60c631fb64380a67dddbc5",
  "Any resident manager who fails to comply with section 20 or with any requirement of the Medical Officer of Health under section 21",
  [sec("20"),sec("21","requirement_under")],"daily",(None,10000,None,1000)),
 ("514","19"):("3300b5274fb5346a4925ff64b28275cb9df7b019",
  "A person who contravenes the provisions of section 15, 16, 17 or 18",[sec(s) for s in ("15","16","17","18")],"range_alt",(None,50000,24,None)),
 ("520","29"):("2a30151e23014a011e99b5d2f98e691644498f14",
  "Any person who contravenes subsection 25(1)",[sub("25","1")],"range_alt",(10000,100000,None,None)),
 ("525","39"):("b469c0a6d312e03f541c40956d435185e6e06b71",
  "Any person who contravenes or fails to comply with the provisions of section 9, 11, 13, 14, 15, 16, 17, 18, 19 or 20 of this Act",
  [sec(s) for s in ("9","11","13","14","15","16","17","18","19","20")],"bare",None),
 ("618","105"):("2cf3f15520de43d959f4480362600977b7e40269",
  "Where any development financial institution for which an order is made under subsection 104(1) contravenes subsection 84(1), 85(1) or 86(1)",
  [sub("104","1",role="order_under"),sub("84","1"),sub("85","1"),sub("86","1")],"application",None),
 ("643","78"):("3a049c9271e0ed80a8da4149a997315e8668a588",
  "Where the register of members is kept at some place other than the registered office of a Langkawi company and by reason of any default of the person in charge of such place the company fails to comply with section 77",[sec("77","company_default")],"derivative",None),
 ("671","182"):("cc6b84461251133b8cb2dc7bd0bf1615daa9a7b1",
  "A person who contravenes section 175, 176, 177, 178, 179 or 181",[sec(s) for s in ("175","176","177","178","179","181")],"floor_conj",(1000000,None,120,None)),
 ("715","152"):("f48690f8f0bfa06f7fc4fd7ba7124616d28f3dbf",
  "A licensed operator who fails to comply with section 150",[sec("150")],"administrative_daily",None),
 ("827","27"):("6efb103db8e5d2027eb59aa202d14bcda54ceaa8",
  "The Bank shall not register an applicant if the applicant fails to comply with section 25",[sec("25","registration_condition")],"refusal",None),
}
ROOT_BODY=re.compile(r"^(?P<section>[1-9]\d*[A-Z]*)\. (?P<body>\S.*)$")
LABEL_BODY=re.compile(r"^(?P<section>[1-9]\d*[A-Z]*)\. ?\S")
FINE_CAP=r"a fine not exceeding (?P<fine>"+W+r") ringgit"
FINE_RANGE=r"a fine of not less than (?P<floor>"+W+r") ringgit (?:but not more than|and not more than|and not exceeding) (?P<fine>"+W+r") ringgit"
FINE_RANGE_WHICH=r"a fine which shall not be less than (?P<floor>"+W+r") ringgit but which shall not exceed (?P<fine>"+W+r") ringgit"
CUST=r"imprisonment (?:for a term )?not exceeding (?P<custody>"+W+r") (?P<unit>years?|months?)"
EXTEND=r"imprisonment for a term which may extend to (?P<custody>"+W+r") (?P<unit>years?|months?)"
RANGE_FORMS=[re.compile(f+r"(?: or to "+CUST+r" or to both)?") for f in (FINE_CAP,FINE_RANGE,FINE_RANGE_WHICH)]
CUST_FIRST=re.compile(CUST+r" or to "+FINE_CAP+r" or to both")
OFFENCE_REPEAT=re.compile(FINE_CAP+r" or with "+CUST+r" or (?:with both such fine and imprisonment|both)")
OLD_REPEAT=re.compile(FINE_CAP+r" or to "+EXTEND+r", or to both")
LOWER_CONJ=re.compile(CUST+r" and to a fine of not less than (?P<floor>"+W+r") ringgit")
DAILY=re.compile(FINE_CAP+r" and to a further fine of (?P<daily>"+W+r") ringgit a day for each day during which the offence continues")
ADMIN_DAILY=re.compile(r" shall pay to the Director General of Land Public Transport a sum of (?P<daily>"+W+r") ringgit for every day during which the default continues after the fourteenth day from the date specified for the submission of the returns\.")
DECL=" shall be guilty of an offence and shall, on conviction, be liable to "
def finish(r):
    r["id"]=exact_id(r);return r
def source(src,r):
    require(r["id"]==exact_id(r),"root identity")
    ls,b,h=src.get(r["source_path"])
    require(b==r["source_blob"] and h==r["source_sha256"],"source pin "+r["source_path"])
    return ls,b,h
def root_line(ls,r):
    require(r["root_state"]=="single_verified_root","ambiguous root")
    i=r["initial_root_line"]-1
    m=LABEL_BODY.match(ls[i])
    require(m is not None and m["section"]==r["file_section"],"root label")
    return i,m
def resolve(src,index,folder,section,parent):
    rows=index.get((folder,section),[])
    require(len(rows)==1,"ambiguous target "+folder+"/"+section)
    r=rows[0];ls,b,h=source(src,r);i,m=root_line(ls,r)
    label=at(ls,i,0,m.span("section"))
    require(read(ls,label)==section,"target section")
    sublabel=None
    if parent is not None:
        inv=parent_inventory(ls,section)
        require(inv is not None and parent in inv,"target subsection "+section+"/"+parent)
        sublabel=inv[parent];require(read(ls,sublabel)==parent,"target subsection label")
    return {"target_path":r["source_path"],"target_blob":b,"target_sha256":h,"prior_v93_target_root_id":r["id"],
            "target_section_label_anchor":label,"target_subsection_label_anchor":sublabel,
            "resolved_address":{"section":section,"subsection":parent},"operative_duty":"unresolved"}
def reference_spans(ls,i,off,prefix,spec):
    out=[];pos=0
    for token,sec,parent,role in spec:
        m=re.search(r"(?<![A-Za-z0-9])"+re.escape(token)+r"(?![A-Za-z0-9])",prefix[pos:])
        require(m is not None,"reference literal "+token)
        start=pos+m.start();end=pos+m.end();pos=end
        out.append({"source_reference_anchor":at(ls,i,off,(start,end)),"printed_reference":token,
                    "section":sec,"subsection":parent,"reference_kind":role,
                    "inherited_section":parent is not None and token.startswith("(")})
    return out
def signature(t):
    return (t["fine_lower_ringgit"],t["fine_upper_ringgit"],t["custody_upper_months"],t["daily_ringgit"])
def numeric_tier(ls,i,off,m,connective):
    g=m.groupdict();d={k:value(g[k]) if g.get(k) else None for k in ("floor","fine","custody","daily")}
    if any(g.get(k) and d[k] is None for k in d):return None
    if d["floor"] is not None and d["fine"] is not None and d["floor"]>d["fine"]:return None
    cu=d["custody"]
    if cu is not None:
        u=g["unit"]
        if u.endswith("s")!=(cu!=1):return None
        cu*=12 if u.startswith("year") else 1
    return {"fine_lower_ringgit":d["floor"],"fine_upper_ringgit":d["fine"],"custody_upper_months":cu,
            "daily_ringgit":d["daily"],"connective":connective,"source_anchor":at(ls,i,off,m.span()),
            "amount_anchors":{k:at(ls,i,off,m.span(k)) for k in d if g.get(k)},
            "custody_unit_anchor":at(ls,i,off,m.span("unit")) if cu is not None else None,
            "daily_clock":"not_stated_in_daily_clause" if d["daily"] is not None else None}
def match_tier(ls,i,off,t,patterns,form):
    for rx in patterns:
        m=rx.fullmatch(t)
        if m:
            return numeric_tier(ls,i,off,m,form if form else ("fine_or_custody_or_both" if m.groupdict().get("custody") else "fine_only"))
    return None
def piece(ls,i,off,t,patterns,form=None):
    b=match_tier(ls,i,off,t,patterns,form)
    require(b is not None,"closed sanction "+t[:50]);return b
def penalties(ls,i,off,tail,kind,expected):
    # The source span offsets are from the exact unmodified source body.
    require(tail.endswith("."),"clause closure")
    t=tail[:-1];out=[];extra={}
    if kind=="range_alt":
        prefix=DECL if t.startswith(DECL) else ","+DECL
        require(t.startswith(prefix),"declaration")
        out=[piece(ls,i,off+len(prefix),t[len(prefix):],RANGE_FORMS)]
    elif kind=="floor_conj":
        p=" commits an offence and shall be punished on conviction to "
        require(t.startswith(p),"conjunctive declaration")
        out=[piece(ls,i,off+len(p),t[len(p):],[LOWER_CONJ],"custody_and_fine")]
    elif kind=="daily":
        p=" commits an offence and shall, on conviction, be liable to "
        require(t.startswith(p),"daily declaration")
        out=[piece(ls,i,off+len(p),t[len(p):],[DAILY],"fine_and_further_daily_fine")]
        out[0]["daily_amount_kind"]="fixed"
    elif kind in {"repeat_conviction","repeat_offence"}:
        if kind=="repeat_conviction":
            p=" shall, on conviction, be liable to ";sep="; and for a second or subsequent conviction shall be liable to ";rx=CUST_FIRST
        else:
            p=" commits an offence and shall be punished with ";sep="; and for a second or subsequent offence shall be punished with ";rx=OFFENCE_REPEAT
        require(t.startswith(p) and t.count(sep)==1,"repeat declaration")
        j=t.index(sep)
        out=[piece(ls,i,off+len(p),t[len(p):j],[rx],"alternative"),
             piece(ls,i,off+j+len(sep),t[j+len(sep):],[rx],"alternative")]
        out[0]["repeat_scope"]="base_wording"
        out[1]["repeat_scope"]="second_or_subsequent_conviction" if kind=="repeat_conviction" else "second_or_subsequent_offence"
        out[1]["repeat_condition_anchor"]=at(ls,i,off,(j,j+len(sep)))
    elif kind=="partial_repeat":
        p=" shall, on conviction, be liable, for a first offence, to "
        s1=", and, for a second or subsequent offence, to "
        s2=", and, if the goods dealt in consist, in whole or in part, of motor vehicle parts, shall, on conviction, be liable, whether for a first or subsequent offence, to "
        require(t.startswith(p) and t.count(s1)==1 and t.count(s2)==1,"repeat goods scope")
        a=t.index(s1);b=t.index(s2);require(a<b,"tier order")
        out=[piece(ls,i,off+len(p),t[len(p):a],[OLD_REPEAT],"alternative"),
             piece(ls,i,off+a+len(s1),t[a+len(s1):b],[OLD_REPEAT],"alternative"),
             piece(ls,i,off+b+len(s2),t[b+len(s2):],[OLD_REPEAT],"alternative")]
        require([signature(x) for x in out]==[(None,1000,3,None),(None,5000,24,None),(None,20000,60,None)],"conditional amounts")
        for x,k,span in zip(out,("first_offence","second_or_subsequent_offence","motor_parts_first_or_subsequent"),((0,len(p)),(a,a+len(s1)),(b,b+len(s2)))):
            x.update(repeat_scope=k,repeat_condition_anchor=at(ls,i,off,span))
        extra["relationship_between_goods_and_repeat_tiers"]="unresolved"
    elif kind=="bare":
        require(t==" shall be guilty of an offence","bare declaration")
    elif kind=="derivative":
        require(t==" or with any other requirements of this Act as to the production of the register, that person shall be liable to the same penalties as if he were an officer of the company who was in default","derivative")
        extra["derivative_penalty_status"]="unresolved_officer_default_dependency"
    elif kind=="application":
        require(t==", sections 89 to 101 shall apply to that development financial institution","application")
        extra["application_range"]={"first":"89","last":"101","anchor":at(ls,i,off,(t.index("89"),t.index("101")+3)),"applicability":"unresolved"}
    elif kind=="administrative_daily":
        m=ADMIN_DAILY.fullmatch(tail);require(m is not None and value(m["daily"])==1000,"administrative daily amount")
        extra["administrative_payment"]={"daily_ringgit":1000,"amount_anchor":at(ls,i,off,m.span("daily")),
            "clock":"after_fourteenth_day_from_specified_return_date","conviction_clock":False,"offence_assignment":False}
    elif kind=="refusal":
        require(t==" and the Bank shall notify the applicant on the refusal of the application for registration","refusal")
    else:raise ValueError("unknown type")
    if expected is not None:
        got=[signature(x) for x in out]
        require(got==(expected if isinstance(expected,list) else [expected]),"numeric fixture "+kind)
    return out,extra
def run(src,d):
    v=d["v136"];v138=d["v138"];base=v["cue_overlay"];v112=d["v112"]
    require(v["counts"]["total_bound_cues_preserved"]==752 and v["counts"]["remaining_lexical_only_cues_preserved"]==373,"v136 baseline")
    require(v138["preserved_v136_overlay_ids"]==[x["id"] for x in base],"v138 lineage")
    cues={q["id"]:q for q in d["v86"]["cue_ledger"]}
    roots={r["source_path"]:r for r in d["v93"]["file_root_inventory"]}
    idx=defaultdict(list)
    for r in roots.values():idx[(r["source_path"].rsplit("/",1)[0],r["file_section"])].append(r)
    by={r["prior_v86_id"]:r for r in base}
    require(len(cues)==len(base)==len(by)==1283 and set(cues)==set(by),"fixed inventory")
    require(all(r["id"]==exact_id(r) and not r["legal_replay_eligible"] for r in base),"predecessor identities")
    seen=set();out=[]
    for r in v112["residual_reviews"]:
        if r["prior_deferred_reason"]!="root_scope_deferred" or by[r["prior_v86_id"]]["disposition"]!="deferred_lexical_profile":continue
        q=cues[r["prior_v86_id"]];path=r["source_path"];folder=path.rsplit("/",1)[0];act=folder.rsplit("/",1)[-1].split("-")[0];secid=q["source_section"];key=(act,secid)
        if key not in F:continue
        blob,prefix,spec,kind,expected=F[key];require(key not in seen and q["cue_anchor"]["line"]==3,"fixture identity")
        require(q["id"]==exact_id(q) and r["id"]==exact_id(r) and q["path"]==path,"cue lineage")
        root=roots[path];ls,b,h=source(src,root);require(b==blob==q["blob"]==r["source_blob"],"fixture source "+path)
        i,_=root_line(ls,root);m=ROOT_BODY.fullmatch(ls[i])
        require(m is not None and m["section"]==secid and i==2 and not any(x.strip() for x in ls[i+1:]),"closed root body "+path)
        off=m.start("body");body=m["body"];require(body.startswith(prefix),"typed prefix "+path)
        read(ls,q["cue_anchor"]);read(ls,q["target_anchor"])
        profile=r["profile"];require(sha256("\n".join(ls[j-1] for j in profile["context_lines"]).encode())==profile["context_sha256"],"profile hash")
        refs=reference_spans(ls,i,off,prefix,spec)
        require(sum(x["source_reference_anchor"]==q["target_anchor"] and x["section"]==q["target"]["section"] and x["subsection"]==q["target"]["subsection"] for x in refs)==1,"frozen cue target "+path)
        for x in refs:x.update(resolve(src,idx,folder,x["section"],x["subsection"]))
        tiers,extra=penalties(ls,i,off+len(prefix),body[len(prefix):],kind,expected)
        disposition="cross_section_explicit" if expected is not None else "cross_section_"+kind
        o={"source_root_label_anchor":at(ls,i,0,m.span("section")),"source_clause_anchor":whole(ls,i),
           "trigger_anchor":at(ls,i,off,(0,len(prefix))),"references":refs,"tiers":tiers,**extra,
           "legal_effect":"unresolved","automatic_penalty_assignment":False,"confirmed_legal_defect":False}
        # Source and target anchors are replayed against their own files.
        for a in iter_anchors({k:v for k,v in o.items() if k!="references"}):read(ls,a)
        for x in refs:
            read(ls,x["source_reference_anchor"])
            t,tb,th=src.get(x["target_path"]);require(tb==x["target_blob"] and th==x["target_sha256"],"target pin")
            read(t,x["target_section_label_anchor"])
            if x["target_subsection_label_anchor"]:read(t,x["target_subsection_label_anchor"])
        out.append(finish({"instrument":act,"section":secid,"prior_v86_id":q["id"],"prior_v112_review_id":r["id"],
            "prior_v136_overlay_id":by[q["id"]]["id"],"source_path":path,"source_blob":b,"source_sha256":h,
            "disposition":disposition,"observation":o,"legal_replay_eligible":False}));seen.add(key)
    require(seen==set(F),"17 fixtures")
    c=Counter(x["disposition"] for x in out);require(c=={"cross_section_explicit":10,"cross_section_partial_repeat":1,
       "cross_section_derivative":2,"cross_section_bare":1,"cross_section_application":1,
       "cross_section_administrative_daily":1,"cross_section_refusal":1},"dispositions")
    chosen={r["prior_v86_id"]:r for r in out};overlay=[]
    for r in base:
        x=chosen.get(r["prior_v86_id"])
        overlay.append(finish({"prior_v136_overlay_id":r["id"],"prior_v86_id":r["prior_v86_id"],
           "disposition":x["disposition"] if x else r["disposition"],"observation_id":x["id"] if x else r["observation_id"],
           "commencement_gate_id":r["commencement_gate_id"],"version_evidence_id":r["version_evidence_id"],
           "metadata_provenance_id":r["metadata_provenance_id"],"metadata_review_id":r["metadata_review_id"],"legal_replay_eligible":False}))
    require(len(overlay)==len({r["prior_v86_id"] for r in overlay})==1283,"cue conservation")
    refs=[x for r in out for x in r["observation"]["references"]];tiers=[x for r in out for x in r["observation"]["tiers"]]
    counts={"original_cues_preserved":1283,"reviewed_cues":17,"new_dispositions":dict(c),"new_bound_cues":10,
          "total_bound_cues":762,"remaining_unbound_cues":521,"remaining_lexical_only_cues":356,
          "root_scope_residuals_remaining":29,"resolved_literal_references":len(refs),
          "inherited_section_reference_occurrences":sum(x["inherited_section"] for x in refs),
          "source_tiers":len(tiers),"source_tiers_with_unstated_fine_upper":sum(x["fine_upper_ringgit"] is None for x in tiers),
          "automatic_penalty_assignments":0,"confirmed_legal_defects":0,"legal_replay_eligible":0}
    require(len(tiers)==15,"tier count")
    return counts,out,overlay
def lean(c,rows):
    L=["namespace RootCrossSectionV139V140",
       "inductive State where | explicit | partialScope | bare | derivative | application | administrative | refusal deriving DecidableEq",
       "def mayBind (s : State) : Bool := s == State.explicit",
       "theorem derivative_not_bound : mayBind State.derivative = false := by decide",
       "theorem administration_not_bound : mayBind State.administrative = false := by decide",
       "theorem partial_not_bound : mayBind State.partialScope = false := by decide",
       "structure Bounds where","  lo : Option Nat","  hi : Option Nat",
       "def valid (b : Bounds) : Bool := (match b.lo with | none => true | some n => decide (0 < n)) && (match b.hi with | none => true | some n => decide (0 < n)) && (match b.lo, b.hi with | some l, some h => decide (l ≤ h) | _, _ => true)",
       "theorem floor_not_cap : (Bounds.mk (some 1000000) none).hi = none := rfl",
       "def legalReplayEligible (_ : State) : Bool := false",
       "theorem no_legal_replay (s : State) : legalReplayEligible s = false := rfl",
       "theorem fixed_inventory : (762 : Nat) + 521 = 1283 := by decide"]
    def opt(x):return "none" if x is None else f"(some {x})"
    bs=[f"Bounds.mk {opt(t['fine_lower_ringgit'])} {opt(t['fine_upper_ringgit'])}" for r in rows for t in r["observation"]["tiers"]]
    states=["State."+{"cross_section_explicit":"explicit","cross_section_partial_repeat":"partialScope","cross_section_bare":"bare","cross_section_derivative":"derivative","cross_section_application":"application","cross_section_administrative_daily":"administrative","cross_section_refusal":"refusal"}[r["disposition"]] for r in rows]
    L+=["def bounds : List Bounds := ["+", ".join(bs)+"]","def states : List State := ["+", ".join(states)+"]",
        "theorem all_valid : bounds.all valid = true := by decide",
        "theorem reviewed : states.length = 17 := by decide",
        "theorem ten_bound : (states.filter mayBind).length = 10 := by decide",
        "theorem fifteen_tiers : bounds.length = 15 := by decide","end RootCrossSectionV139V140",""]
    return "\n".join(L)
class Tests(unittest.TestCase):
    def test_inherited(self):
        s="contravenes subsection 34A(1), (2) or (3)"
        r=reference_spans([s],0,0,s,[sub("34A","1"),sub("34A","2","(2)"),sub("34A","3","(3)")])
        self.assertEqual([x["inherited_section"] for x in r],[False,True,True])
        self.assertEqual(read([s],r[1]["source_reference_anchor"]),"(2)")
    def test_floor(self):
        s="imprisonment for a term not exceeding ten years and to a fine of not less than one million ringgit"
        b=piece([s],0,0,s,[LOWER_CONJ],"custody_and_fine")
        self.assertEqual(signature(b),(1000000,None,120,None))
    def test_admin(self):
        s=" shall pay to the Director General of Land Public Transport a sum of one thousand ringgit for every day during which the default continues after the fourteenth day from the date specified for the submission of the returns."
        t,e=penalties([s],0,0,s,"administrative_daily",None)
        self.assertEqual(t,[]);self.assertFalse(e["administrative_payment"]["conviction_clock"])
    def test_mismatch(self):
        s="a fine of not less than ten thousand ringgit but not more than one thousand ringgit"
        self.assertIsNone(match_tier([s],0,0,s,RANGE_FORMS,None))
    def test_ambiguous_target(self):
        with self.assertRaises(ValueError):resolve(None,{("a","1"):[{},{}]},"a","1",None)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    names=("v86","v93","v112","v136","v138")
    for k in names+("output","lean"):p.add_argument("--"+k,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.output,a.lean,*[getattr(a,k) for k in names])),"inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw={k:getattr(a,k).read_bytes() for k in names};d={k:json.loads(v) for k,v in raw.items()}
    for k,v in d.items():require(v["version"]=="v0."+k[1:] and v["corpus_revision"]==PIN and v["research_revision"]==rev,"revision "+k)
    for k in ("v86","v93"):require(d["v136"]["input_hashes"][k]==sha256(raw[k]),"v136 chain")
    require(d["v138"]["input_hashes"]["v136"]==sha256(raw["v136"]),"v138 chain")
    c,rows,overlay=run(src,d);proof=lean(c,rows)
    report={"version":"v0.140","research_revision":rev,"corpus_revision":PIN,
            "input_hashes":{k:sha256(v) for k,v in raw.items()},"counts":c,"observations":rows,"cue_overlay":overlay,
            "lean_sha256":sha256(proof.encode()),"limits":"Closed pinned root clauses, named target address observations and literal penalty bounds only. No instantiated duty, current applicability, penalty assignment or legal defect."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(proof)
    print(json.dumps({"counts":c,"report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
