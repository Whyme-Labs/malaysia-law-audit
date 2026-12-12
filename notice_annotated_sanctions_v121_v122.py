#!/usr/bin/env python3
"""v121–122: exact notice-service conditions and annotated/target-specific sanctions.

Printed source evidence, not current-law or sentencing determinations.
"""
from __future__ import annotations
import argparse,json,re,unittest
from collections import Counter
from pathlib import Path
from reference_spans import ROOT,PIN,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id
from root_replay_v109_v110 import read,amount
from nested_actor_tiers_v113_v114 import iter_anchors
from actor_duty_versioned_v117_v118 import at,whole,pinned,block,targets
from continuing_only_census_v119_v120 import numeric

ENV="acts/1974/127-environmental-quality/"
FOR="acts/1984/313-national-forestry/"
A1712="https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/2147523_BI/Act%20A1712.pdf"
F2006="https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/16094_BI/Act%20313%20(reprint%202006).pdf"
# Fine lower, upper; custody lower, upper in months; connective;
# daily rate, kind, notice action; annotation marker literals in source order.
def S(lo,hi,cl,cu,form,d=None,k=None,action=None,marks=()):
    return (lo,hi,cl,cu,form,d,k,action,tuple(marks))
def E(lo,hi,rate,kind,action="cease_act"):
    return S(lo,hi,None,60,"fine_or_custody_or_both",rate,kind,action)
def A(hi,cu,marks=()):
    return S(None,hi,None,cu,"fine_or_custody_or_both",marks=marks)
# (line, pinned blob, printed source subsection, target labels, tier signatures, corroborating printed pages)
F={
 ("127","16"):(5,"2cdd846cab92cc681c40191cff4a7d0e5ac85ab0","2",["1"],[E(25000,250000,1000,"fixed","comply_term_or_condition")],[4]),
 ("127","18"):(17,"0ccf863845549bf87f5b9103240086b830f81f6a","3",["1","1A"],[E(25000,250000,1000,"fixed")],[4]),
 ("127","19"):(11,"f50537aeff68af29fe707cfe9564f20a620a1b8a","2",["1"],[E(25000,250000,1000,"fixed")],[5]),
 ("127","22"):(15,"27be493ffa86c035c7c2855c6960d9de64d93642","3",["1"],[E(10000,1000000,1000,"ceiling")],[5]),
 ("127","23"):(5,"179e2832b47af13dcb97be97922b2601df9ac2ef","2",["1"],[E(10000,250000,1000,"ceiling")],[5,6]),
 ("127","24"):(11,"bc7b91470cc4aa37dd9a3930e939466cff03403f","3",["1"],[E(50000,500000,1000,"ceiling")],[6]),
 ("127","25"):(13,"de579868ebad667915f78988b3712ecfe3ad0d3c","3",["1"],[S(50000,10000000,None,60,"custody_and_fine")],[6]),
 ("127","29A"):(17,"f9711d2967c7dd968978d229daa3774b7f95aa3b","5",["1","3"],[E(25000,1000000,5000,"ceiling")],[8]),
 ("127","32"):(5,"40f29f2c79506dfb5e6e76933086977a45f572c5","2",["1"],[E(5000,100000,1000,"ceiling","take_action")],[9]),
 ("313","15"):(9,"8d82f67120087a6622310d5ded03e6e4d61ae6e7","2",["1"],[S(None,500000,12,240,"fine_and_custody",marks=("*",))],[22]),
 ("313","32"):(5,"9446abe7841c8f7e7189b212f2feb12ba4afca09","2",["1"],[A(50000,60,("*","**"))],[29]),
 ("313","47"):(19,"be71fcd9838fd94d4a42bfac4fbf8a2bbfc724a3","4",["1"],[A(10000,36,("*","**"))],[34]),
 ("313","67"):(15,"3dc2c93511eb9ff183e4430e1ad7bd40b05bc3f7","2",["1"],[A(50000,60,("*","**"))],[42]),
 ("313","68"):(23,"567dcc7096a4f8f71add78ee14709a457a66889a","4",["1","2"],[A(50000,60),A(10000,36)],[43]),
 ("313","69"):(7,"812912a85afebfe2ed495d3e900c066901a09799","3",["1","2"],[A(50000,60),A(10000,36)],[44]),
 ("313","81"):(19,"35b68e72e51a2544b3470fd44146a9f9d3b7f974","2",["1"],[S(None,10000,None,None,"fine_only",marks=("*",)),A(50000,60,("**","***")),A(10000,36)],[48]),
 ("313","82"):(5,"2541d8cc5fcd75aba9b633ebd27abf729e944271","2",["1"],[A(50000,60,("*","**"))],[49]),
 ("313","83"):(5,"503abd993da4d11f55737a64316b98d59c8f7245","2",["1"],[A(10000,36,("†","††"))],[49]),
 ("313","85"):(5,"67744e55ee9ea7aa8f871480dbe9b2c73bde596a","2",["1"],[A(50000,60,("†","††"))],[50]),
}
W=r"[a-z]+(?:[ -][a-z]+)*?"
L=r"\([1-9]\d*[A-Z]*\)"
HEAD=re.compile(r"(?P<actor>Any person|Any holder of a licence) who contravenes subsection (?P<targets>"+L+r"(?: or "+L+r")?) ")
ENV_DECL=re.compile(r"commits an offence and shall, on conviction, ")
FOREST_DECL=re.compile(r"shall be guilty of an offence and shall on conviction be liable")
RANGE_FINE=r"a fine of not less than (?P<fine_lower>"+W+r") ringgit and not exceeding (?P<fine_upper>"+W+r") ringgit"
CUST=r"imprisonment for a term not exceeding (?P<custody_upper>"+W+r") (?P<upper_unit>years?|months?)"
ENV_NOTICE=re.compile(r"be liable to "+RANGE_FINE+r" or to "+CUST+r"(?P<both> or (?:to )?both), and shall also be liable to a further fine (?P<daily_kind>of|not exceeding) (?P<daily_amount>"+W+r") ringgit (?P<daily_unit>for every day) during which the offence continues (?P<notice>after a notice by the Director General requiring him to (?P<notice_action>cease the act specified therein|comply with such term or condition specified therein|take action as specified therein) has been served on him)\.")
ENV_CONJ=re.compile(r"be punished with "+CUST+r"(?P<conjunction> and shall also be liable to )"+RANGE_FINE+r"\.")
M=r"(?:\*{1,3}|†{1,2})"
MARK_FINE=r"a fine not exceeding (?P<fine_mark>"+M+r")?(?P<fine_upper>"+W+r") ringgit"
MARK_CUST=r"imprisonment for a term not exceeding (?P<term_mark>"+M+r")?(?P<custody_upper>"+W+r") (?P<unit_mark>"+M+r")?(?P<upper_unit>years?|months?)"
FOREST_ALT=re.compile(MARK_FINE+r" or to "+MARK_CUST+r"(?P<both> or to both(?: such fine and imprisonment)?)")
FOREST_RANGE=re.compile(MARK_FINE+r"(?P<conjunction> and to )imprisonment for a term which shall not be less than (?P<custody_lower>"+W+r") (?P<lower_unit>years?|months?) but shall not exceed (?P<custody_upper>"+W+r") (?P<upper_unit>years?|months?)")
FOREST_FINE=re.compile(MARK_FINE)
SUB_BRANCH=re.compile(r"\((?P<label>[ab])\) if the offence is under subsection (?P<target>\([12]\)), to (?P<sanction>.+)(?P<end>[;.])")
PAR_BRANCH=re.compile(r"\((?P<label>[abc])\) if the offence is under paragraph (?P<ref>\(1\)\(a\)|\(b\) or \(c\)|\(d\), \(e\), \(f\) or \(g\)), to (?P<sanction>.+?)(?P<end>; and|;|\.)")
ACTIONS={"cease the act specified therein":"cease_act","comply with such term or condition specified therein":"comply_term_or_condition","take action as specified therein":"take_action"}
def finish(r):
    r["id"]=exact_id(r);return r
def value(s):
    n=amount(s);v=numeric(s)
    return n if n is not None and n==v and 0<n<=1000000000 else None
def tier(ls,i,off,m,form):
    g=m.groupdict();d={};parts={};markers=[]
    for k in ("fine_lower","fine_upper","custody_lower","custody_upper"):
        n=value(g[k]) if g.get(k) else None
        if g.get(k) and n is None:return None
        if n is not None:
            parts[k]=at(ls,i,off,m.span(k))
            if k.startswith("custody"):
                u=k.split("_")[1]+"_unit";parts[u]=at(ls,i,off,m.span(u));n*=12 if g[u].startswith("year") else 1
        d[k+("_ringgit" if k.startswith("fine") else "_months")]=n
    for lo,hi in (("fine_lower_ringgit","fine_upper_ringgit"),("custody_lower_months","custody_upper_months")):
        if d[lo] is not None and (d[hi] is None or d[lo]>d[hi]):return None
    for k in ("fine_mark","term_mark","unit_mark"):
        if g.get(k):markers.append({"position":k,"literal":g[k],"anchor":at(ls,i,off,m.span(k))})
    daily=None
    if g.get("notice"):
        n=value(g["daily_amount"])
        if n is None:return None
        daily={"amount_ringgit":n,"amount_kind":"fixed" if g["daily_kind"]=="of" else "ceiling",
               "notice_action":ACTIONS[g["notice_action"]],"clock":"after_notice_service",
               "amount_anchor":at(ls,i,off,m.span("daily_amount")),
               "rate_kind_anchor":at(ls,i,off,m.span("daily_kind")),
               "unit_anchor":at(ls,i,off,m.span("daily_unit")),"notice_anchor":at(ls,i,off,m.span("notice")),
               "notice_action_anchor":at(ls,i,off,m.span("notice_action")),
               "conviction_date_as_start":False}
    d.update(connective=form,amount_parts=parts,annotation_markers=markers,daily=daily,
             source_anchor=at(ls,i,off,m.span()),
             connective_anchor=at(ls,i,off,m.span("both" if g.get("both") else "conjunction")) if g.get("both") or g.get("conjunction") else None)
    return d
def forest_tier(ls,i,off,t):
    for rx,form in ((FOREST_RANGE,"fine_and_custody"),(FOREST_ALT,"fine_or_custody_or_both"),(FOREST_FINE,"fine_only")):
        if (m:=rx.fullmatch(t)):return tier(ls,i,off,m,form)
    return None
def signature(b):
    d=b["daily"] or {};return S(b["fine_lower_ringgit"],b["fine_upper_ringgit"],b["custody_lower_months"],b["custody_upper_months"],
                                b["connective"],d.get("amount_ringgit"),d.get("amount_kind"),d.get("notice_action"),[m["literal"] for m in b["annotation_markers"]])
def clause(ls,inv,act,section,q,fixture):
    n,blob,parent,expected_targets,expected,pages=fixture
    i,off,par,extra=block(ls,inv,n);t=ls[i][off:];h=HEAD.match(t)
    require(h is not None and read(ls,par)==parent,"source parent/trigger")
    refs=targets(ls,i,off,t,h.span("targets"),inv,section,"direct_contravention")
    require([r["subsection"] for r in refs]==expected_targets and sum(r["target_anchor"]==q["target_anchor"] for r in refs)==1 and q["target"]["section"]==section,"target lineage")
    decl=(ENV_DECL if act=="127" else FOREST_DECL).match(t,h.end())
    require(decl is not None,"declaration")
    tail=t[decl.end():];z=off+decl.end();branches=[];deleted=[];partial=False
    if act=="127":
        require(not extra,"environmental closed clause")
        m=ENV_NOTICE.fullmatch(tail)
        form="fine_or_custody_or_both"
        if m is None:m=ENV_CONJ.fullmatch(tail);form="custody_and_fine"
        require(m is not None,"environmental sanction grammar")
        b=tier(ls,i,z,m,form);require(b is not None,"environmental numbers");branches=[b]
    elif tail=="—":
        if section in {"68","69"}:
            require(len(extra)==2,"target-conditioned layout")
            for idx,j in enumerate(extra):
                m=SUB_BRANCH.fullmatch(ls[j]);require(m is not None and m["label"]=="ab"[idx] and m["end"]==";."[idx],"branch label/closure")
                name=m["target"][1:-1];require(name==expected_targets[idx],"branch target pairing")
                b=forest_tier(ls,j,m.start("sanction"),m["sanction"]);require(b is not None,"branch bounds")
                b.update(condition_target=name,condition_anchor=at(ls,j,0,m.span("target")),target_label_anchor=inv[name],terminal_connector_anchor=at(ls,j,0,m.span("end")))
                branches.append(b)
        elif section=="81":
            require(len(extra)==4 and ls[extra[-1]]=="(d) (deleted by Act A864).","paragraph layout/deleted branch")
            _,_,_,target_parts=block(ls,inv,inv["1"]["line"])
            labels={}
            for j in target_parts:
                p=re.match(r"\(([a-g])\) ",ls[j])
                require(p is not None and p[1] not in labels,"paragraph target inventory");labels[p[1]]=at(ls,j,0,p.span(1))
            require(list(labels)==list("abcdefg"),"paragraph target scope")
            seen=[]
            for idx,j in enumerate(extra[:3]):
                m=PAR_BRANCH.fullmatch(ls[j]);require(m is not None and m["label"]=="abc"[idx] and m["end"]==[";","; and","."][idx],"paragraph branch")
                b=forest_tier(ls,j,m.start("sanction"),m["sanction"]);require(b is not None,"paragraph tier")
                ids=re.findall(r"\(([a-g])\)",m["ref"]);seen.extend(ids)
                b.update(condition_anchor=at(ls,j,0,m.span("ref")),
                         paragraph_candidates=[{"label":k,"source_label_anchor":labels[k]} for k in ids],
                         parent_qualification="printed_1" if idx==0 else "contextual_shorthand_unresolved",
                         terminal_connector_anchor=at(ls,j,0,m.span("end")))
                branches.append(b)
            require(seen==list("abcdefg"),"paragraph coverage")
            deleted=[whole(ls,extra[-1])];partial=True
        else:raise ValueError("unexpected branch")
    else:
        require(tail.startswith(" to ") and tail.endswith(".") and not extra,"closed forestry sanction")
        b=forest_tier(ls,i,z+4,tail[4:-1]);require(b is not None,"annotated bounds");branches=[b]
    require([signature(b) for b in branches]==expected,"independent pinned numeric/marker fixture "+act+"/"+section)
    return {"actor_anchor":at(ls,i,off,h.span("actor")),"trigger_anchor":at(ls,i,off,h.span()),"declaration_anchor":at(ls,i,off,decl.span()),
            "source_parent_anchor":par,"references":refs,"source_clause_parts":[whole(ls,j) for j in [i]+extra],
            "branches":branches,"deleted_branch_parts":deleted,"partial_paragraph_scope":partial,
            "page_image_evidence":{"url":A1712 if act=="127" else F2006,"printed_pages":pages,
                "edition":"Act A1712 enacted 2024" if act=="127" else "Act 313 reprint as at 2006-01-01",
                "page_image_checked":True,"same_edition_as_pinned":act=="313"},
            "current_version_status":"unresolved","territorial_applicability":"unresolved","legal_effect":"unresolved",
            "automatic_penalty_assignment":False,"confirmed_legal_defect":False}
def run(src,d):
    base=d["v118"]["cue_overlay"];v120=d["v120"];v112=d["v112"]
    require(v120["counts"]["total_bound_cues_preserved"]==682 and v120["counts"]["physical_line_occurrences"]==12 and v120["counts"]["occurrence_dispositions"]=={"closed_scoped_daily_only_clause":11,"daily_rate_observed_scope_unresolved":1},"v120 baseline")
    cues={q["id"]:q for q in d["v86"]["cue_ledger"]};roots={r["source_path"]:r for r in d["v93"]["file_root_inventory"]}
    by={r["prior_v86_id"]:r for r in base};require(len(cues)==len(base)==len(by)==1283 and set(cues)==set(by),"fixed denominator")
    require(all(r["id"]==exact_id(r) and not r["legal_replay_eligible"] for r in base),"overlay integrity")
    for r in v120["continuing_only_occurrences"]:
        require(r["id"]==exact_id(r) and not r["legal_replay_eligible"],"v120 preservation")
    out=[];seen=set()
    for r in v112["residual_reviews"]:
        p=r["source_path"];act="127" if p.startswith(ENV) else "313" if p.startswith(FOR) else None
        if not act or by[r["prior_v86_id"]]["disposition"]!="deferred_lexical_profile":continue
        q=cues[r["prior_v86_id"]];section=q["source_section"];key=(act,section)
        require(key in F and key not in seen and r["id"]==exact_id(r) and q["id"]==exact_id(q) and r["disposition"]=="deferred_lexical_profile","fixture lineage")
        f=F[key];ls,b,h,inv=pinned(src,p,roots)
        require(b==q["blob"]==r["source_blob"]==f[1] and q["path"]==p and q["cue_anchor"]["line"]==f[0],"fixture pin")
        read(ls,q["cue_anchor"]);read(ls,q["target_anchor"])
        profile=r["profile"];require(sha256("\n".join(ls[j-1] for j in profile["context_lines"]).encode())==profile["context_sha256"],"profile hash")
        o=clause(ls,inv,act,section,q,f)
        for a in iter_anchors(o):read(ls,a)
        out.append(finish({"prior_v86_id":q["id"],"prior_v112_review_id":r["id"],"prior_v118_overlay_id":by[q["id"]]["id"],
                            "instrument":act,"section":section,"source_path":p,"source_blob":b,"source_sha256":h,
                            "disposition":"notice_annotated_partial" if o["partial_paragraph_scope"] else "notice_annotated_explicit",
                            "observation":o,"legal_replay_eligible":False}));seen.add(key)
    require(seen==set(F),"19 control coverage")
    c=Counter(r["disposition"] for r in out)
    require(c=={"notice_annotated_explicit":18,"notice_annotated_partial":1},"disposition counts")
    selected={r["prior_v86_id"]:r for r in out};overlay=[]
    for r in base:
        x=selected.get(r["prior_v86_id"])
        overlay.append(finish({"prior_v118_overlay_id":r["id"],"prior_v86_id":r["prior_v86_id"],"disposition":x["disposition"] if x else r["disposition"],
                               "observation_id":x["id"] if x else None,"legal_replay_eligible":False}))
    require(len(overlay)==len({r["prior_v86_id"] for r in overlay})==1283,"cue conservation")
    tiers=[b for r in out for b in r["observation"]["branches"]];daily=[b["daily"] for b in tiers if b["daily"]]
    marks=[m for b in tiers for m in b["annotation_markers"]]
    counts={"original_cues_preserved":1283,"reviewed_cues":19,"new_dispositions":dict(c),"new_bound_cues":18,"total_bound_cues":700,
            "remaining_unbound_cues":583,"remaining_lexical_only_cues":432,"observed_tiers":len(tiers),
            "notice_service_tiers":len(daily),"fixed_notice_daily":sum(d["amount_kind"]=="fixed" for d in daily),
            "ceiling_notice_daily":sum(d["amount_kind"]=="ceiling" for d in daily),"annotation_marker_occurrences":len(marks),
            "target_conditioned_tiers":sum("condition_target" in b for b in tiers),"partial_paragraph_tiers":sum(len(r["observation"]["branches"]) for r in out if r["observation"]["partial_paragraph_scope"]),
            "v120_occurrences_preserved":len(v120["continuing_only_occurrences"]),"confirmed_legal_defects":0,"automatic_penalty_assignments":0,"legal_replay_eligible":0}
    require((len(tiers),len(daily),counts["fixed_notice_daily"],counts["ceiling_notice_daily"],len(marks),counts["target_conditioned_tiers"],counts["partial_paragraph_tiers"])==(23,8,3,5,16,4,3),"expected tier counts")
    return counts,out,overlay
def lean_text(rows):
    lines=["namespace NoticeAnnotatedV121V122",
      "inductive DailyClock where | noticeService | conviction deriving DecidableEq",
      "inductive RateKind where | fixed | ceiling deriving DecidableEq",
      "inductive Choice where | fineOnly | alternative | conjunction deriving DecidableEq",
      "structure Bounds where","  lower : Option Nat","  upper : Option Nat",
      "def valid (b : Bounds) : Bool := (match b.lower with | none => true | some n => decide (0 < n)) && (match b.upper with | none => true | some n => decide (0 < n)) && (match b.lower, b.upper with | some l, some h => decide (l ≤ h) | _, _ => true)",
      "structure NoticeRate where","  amount : Nat","  kind : RateKind","  clock : DailyClock",
      "def mayStartAtConviction (r : NoticeRate) : Bool := r.clock == DailyClock.conviction",
      "theorem no_notice_conviction (n : Nat) (k : RateKind) : mayStartAtConviction (NoticeRate.mk n k DailyClock.noticeService) = false := by cases k <;> decide",
      "theorem fixed_not_ceiling : RateKind.fixed ≠ RateKind.ceiling := by decide",
      "theorem distinct_connectives : Choice.alternative ≠ Choice.conjunction := by decide",
      "def targetCaps : List (Nat × Nat) := [(1, 50000), (2, 10000)]",
      "theorem no_cross_binding : (2, 50000) ∉ targetCaps := by decide",
      "theorem inventory : (700 : Nat) + 583 = 1283 := by decide"]
    def opt(n):return "none" if n is None else "(some "+str(n)+")"
    bds=[];rates=[];markers=[]
    for row in rows:
        for b in row["observation"]["branches"]:
            for p,u in (("fine","ringgit"),("custody","months")):
                bds.append("Bounds.mk "+opt(b[p+"_lower_"+u])+" "+opt(b[p+"_upper_"+u]))
            if d:=b["daily"]:rates.append(f"NoticeRate.mk {d['amount_ringgit']} RateKind.{d['amount_kind']} DailyClock.noticeService")
            markers.extend(m["literal"] for m in b["annotation_markers"])
    lines+=["def bounds : List Bounds := ["+", ".join(bds)+"]","def noticeRates : List NoticeRate := ["+", ".join(rates)+"]",
            "def markers : List String := ["+", ".join(json.dumps(m,ensure_ascii=False) for m in markers)+"]",
            "theorem all_bounds_valid : bounds.all valid = true := by decide",
            "theorem eight_notice_rates : noticeRates.length = 8 := by decide",
            "theorem no_conviction_clocks : (noticeRates.filter mayStartAtConviction).length = 0 := by decide",
            "theorem three_fixed : (noticeRates.filter (fun r => r.kind == RateKind.fixed)).length = 3 := by decide",
            "theorem marker_count : markers.length = 16 := by decide",
            "end NoticeAnnotatedV121V122",""]
    return "\n".join(lines)
class Tests(unittest.TestCase):
    def test_numbers(self):
        self.assertEqual(value("twenty-five thousand"),25000);self.assertEqual(value("two hundred and fifty thousand"),250000)
        self.assertIsNone(value("one hundred hundred"))
    def test_marker_position(self):
        s="a fine not exceeding *ten thousand ringgit or to imprisonment for a term not exceeding three **years or to both such fine and imprisonment"
        b=forest_tier([s],0,0,s);self.assertEqual(signature(b),A(10000,36,("*","**")))
        self.assertEqual([x["position"] for x in b["annotation_markers"]],["fine_mark","unit_mark"])
        self.assertIsNone(forest_tier([s],0,0,s.replace("*ten","*†ten")))
    def test_range(self):
        s="a fine not exceeding *five hundred thousand ringgit and to imprisonment for a term which shall not be less than one year but shall not exceed twenty years"
        self.assertEqual(signature(forest_tier([s],0,0,s)),F[("313","15")][4][0])
        invalid=s.replace("one year","thirty years")
        self.assertIsNone(forest_tier([invalid],0,0,invalid))
    def test_notice(self):
        s="be liable to a fine of not less than twenty-five thousand ringgit and not exceeding two hundred and fifty thousand ringgit or to imprisonment for a term not exceeding five years or to both, and shall also be liable to a further fine of one thousand ringgit for every day during which the offence continues after a notice by the Director General requiring him to cease the act specified therein has been served on him."
        m=ENV_NOTICE.fullmatch(s);self.assertIsNotNone(m);b=tier([s],0,0,m,"fine_or_custody_or_both")
        self.assertEqual(signature(b),E(25000,250000,1000,"fixed"))
        self.assertIsNone(ENV_NOTICE.fullmatch(s.replace("after a notice by the Director General requiring him to cease the act specified therein has been served on him","after conviction")))
        self.assertIsNone(ENV_NOTICE.fullmatch(s.replace("has been served on him","has been issued")))
    def test_conditional_branch(self):
        s="(a) if the offence is under subsection (1), to a fine not exceeding fifty thousand ringgit or to imprisonment for a term not exceeding five years or to both;"
        m=SUB_BRANCH.fullmatch(s);self.assertEqual(m["target"],"(1)");self.assertEqual(m["end"],";")
        self.assertIsNone(SUB_BRANCH.fullmatch(s.replace("subsection (1)","subsection (3)")))
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path);names=("v86","v93","v112","v118","v120")
    for k in names+("output","lean"):p.add_argument("--"+k,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.output,a.lean,*[getattr(a,k) for k in names])),"inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw={k:getattr(a,k).read_bytes() for k in names};d={k:json.loads(v) for k,v in raw.items()}
    for k,v in d.items():require(v["version"]=="v0."+k[1:] and v["corpus_revision"]==PIN and v["research_revision"]==rev,"input revision "+k)
    for k in ("v86","v93","v118"):require(d["v120"]["input_hashes"][k]==sha256(raw[k]),"v120 chain")
    require(d["v118"]["input_hashes"]["v112"]==sha256(raw["v112"]),"v118 chain")
    c,rows,overlay=run(src,d);lean=lean_text(rows)
    report={"version":"v0.122","research_revision":rev,"corpus_revision":PIN,"input_hashes":{k:sha256(v) for k,v in raw.items()},
            "counts":c,"observations":rows,"cue_overlay":overlay,"lean_sha256":sha256(lean.encode()),
            "limits":"Pinned literal text, edition-limited evidence. Notice clock distinct from conviction. Historical annotation not an operative-law determination. No automatic penalty assignment."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(lean)
    print(json.dumps({"counts":c,"report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
