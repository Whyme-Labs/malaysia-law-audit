#!/usr/bin/env python3
"""v131–132: exact licensed actor predicates and linked continuing penalties.

The fixed v86 cue inventory remains unchanged. Historical text is not an
operative-law determination, and malformed text is never normalized into a
valid cap. External page-image evidence is separately classified and dated.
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
from actor_duty_versioned_v117_v118 import at,whole,pinned,block,targets
from notice_annotated_sanctions_v121_v122 import W,value

P={"710":"acts/2010/710-credit-reporting-agencies/","716":"acts/2010/716-wildlife-conservation/"}
# act, section, cue line, blob, penalty parent, duty labels, fine cap, custody max (months).
# The two anomalous/conditional fixtures have no single resolved cap.
F0=[
("710","11",9,"a8fe901271a0b6bbe23dc4a6062d767173479b9a","2",["1"],1000000,36),
("710","12",5,"f0f060daf4b6131ca29ab8b8a26e75e524f92177","2",["1"],200000,24),
("710","19",25,"a0e35ef3785859e560a2b737cbcbb6e9f6045688","6",["1"],200000,24),
("710","21",9,"6775bb62a98e0f9167bf716d1c5e344a5d310d1c","4",["1","2"],200000,None),
("710","22",11,"5cad0fbf7e5cf2c18c1383a3219b5e1e1e8c0915","2",["1"],500000,24),
("710","25",15,"fa46597182dfff5979c004a2863da289068f9417","2",["1"],500000,24),
("710","27",21,"4a7d17d88fbd3ba9b5f21b60b225cbf5990b6f6e","2",["1"],200000,24),
("710","61",43,"d805ffea73edb9a9e3052e60d3eba4ec60c9fc64","5",["1"],200000,24),
("716","29",9,"fb5755892c5404e6fea0dabaadeb8ecd1a0cf65e","2",["1"],None,None),
("716","36",13,"21e6fcf534ea65416deeca5fc7c6fa1cceb6c373","2",["1"],10000,6),
("716","37",15,"7b1fe070af2c3d3fbde38f2461e4a3796972f08f","2",["1"],10000,6),
("716","38",11,"d9f9d81188486e657a0f3773df8cea9e7de1d612","2",["1"],10000,6),
("716","39",5,"5b6f219cd65f14f96aadd2eecbdee065557b0244","2",["1"],None,None),
("716","40",5,"06eb5b34134dfea55e6163aa7590e8b4246bebff","2",["1"],20000,12),
("716","41",5,"a30939be39f5faffc2e3a728e92c1585c82c5a33","2",["1"],20000,12),
("716","42",5,"3914df5e0325f90b82bf80c9272a37538b998075","2",["1"],20000,12),
("716","43",5,"2f387692e95d89afb0260fc4a183fdc4f1bba59a","2",["1"],20000,12),
("716","44",5,"494931bdaf34487d5832537aab3918e6561f7d60","2",["1"],10000,6),
]
F={(a,s,n):(b,p,tuple(t),f,c) for a,s,n,b,p,t,f,c in F0}
ACTORS=("A person","A credit reporting agency","Any person","Any licensed hunter","Any licensed dealer",
 "Any licensed taxidermist","Any birds’ nest collector","Any licensed dealer or licensed taxidermist",
 "Any licensed dealer, licensed taxidermist or birds’ nest collector")
LABEL=r"\([1-9]\d*[A-Z]*\)"
HEAD=re.compile(r"(?P<actor>"+"|".join(re.escape(x) for x in sorted(ACTORS,key=len,reverse=True))+r") (?P<relative>who|which) contravenes subsection (?P<targets>"+LABEL+r"(?: or "+LABEL+r")?) commits an offence and shall, (?P<clock>on|upon) conviction,? (?P<tail>.*)")
# The historical s29 uses conviction followed immediately by an em dash.
COND_HEAD=re.compile(r"(?P<actor>Any person) (?P<relative>who) contravenes subsection (?P<targets>"+LABEL+r") commits an offence and shall, (?P<clock>on) conviction(?P<tail>—)")
CAP=r"a fine not exceeding (?P<fine>"+W+r") ringgit"
CUST=r"imprisonment for a term not exceeding (?P<custody>"+W+r") (?P<unit>years?|months?)"
SIMPLE=re.compile(r"be liable to "+CAP+r"(?: (?P<choice>or to "+CUST+r" or to both))?\.")
BAD=re.compile(r"be liable to a fine (?P<malformed>not exceeding than) (?P<fine>"+W+r") ringgit or to "+CUST+r" or to both\.")
PAR_A=re.compile(r"\(a\) in relation to an offence under paragraph (?P<target>\(a\)), be liable to "+CAP+r" or to "+CUST+r" or to both; and")
PAR_B=re.compile(r"\(b\) in relation to an offence under paragraph (?P<target>\(b\)), be liable to a fine of not less than (?P<floor>"+W+r") ringgit and not more than (?P<fine>"+W+r") ringgit and to "+CUST+r"\.")
DAILY=re.compile(r"In the case of a continuing offence, the offender shall, in addition to the (?P<noun>penalty|penalties) under subsection (?P<parents>"+LABEL+r"(?: or "+LABEL+r")?), be liable to a fine not exceeding (?P<fine>"+W+r") ringgit for (?P<unit>each day or part of a day) during which the offence continues (?P<clock>after conviction)\.")
AGC710="https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/1878731_BI/WJW24%EF%80%A20906%20Act%20710.pdf"
AGC716="https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/Act%20716%20-%208%2010%202014.pdf"
AMEND="https://faolex.fao.org/docs/pdf/mal217997.pdf"
NOTICE="https://files.wildlife.gov.my/wildlife-wp-media/2025/09/12061249/PUB-32_Penetapan-Kuatkuasa-Akta-A1646.pdf"
EXCLUDED=(2,3,4,5,6,10,12,13,15,16,17,18,19,20,21,24,25,32,35,37,38,39,44,45,48,61,65,68,73,75)
# Namespace is the amending Act, not the principal section.
AMEND_LINK={"29":(11,[10],"replace"),"36":(14,[11],"amend"),"37":(15,[11,12],"amend"),
 "38":(16,[12],"delete"),"39":(16,[12],"delete"),"40":(17,[12,13],"amend"),
 "41":(18,[13],"amend"),"42":(19,[13,14,15],"amend"),"43":(20,[15,16],"amend"),"44":(21,[16],"amend")}

def finish(r):r["id"]=exact_id(r);return r
def months(m):
    n=value(m["custody"]);u=m["unit"]
    if n is None or (u.endswith("s"))!=(n!=1):return None
    return n*(12 if u.startswith("year") else 1)
def cap(ls,i,off,m,form):
    g=m.groupdict();fine=value(m["fine"]);floor=value(m["floor"]) if g.get("floor") else None
    custody=months(m) if g.get("custody") else None
    if fine is None or g.get("custody") and custody is None or g.get("floor") and (floor is None or floor>fine):return None
    return {"fine_lower_ringgit":floor,"fine_upper_ringgit":fine,"custody_upper_months":custody,"connective":form,
            "fine_anchor":at(ls,i,off,m.span("fine")),
            "floor_anchor":at(ls,i,off,m.span("floor")) if floor is not None else None,
            "custody_anchor":at(ls,i,off,m.span("custody")) if custody is not None else None,
            "custody_unit_anchor":at(ls,i,off,m.span("unit")) if custody is not None else None,
            "sanction_anchor":at(ls,i,off,m.span())}
def simple(ls,i,off,t):
    m=SIMPLE.fullmatch(t)
    if not m:return None
    return cap(ls,i,off,m,"fine_or_custody_or_both" if m["choice"] else "fine_only")
def clause(ls,inv,act,sec,n,q,f):
    blob,parent,labels,expected_f,expected_c=f
    i,off,par,extra=block(ls,inv,n);t=ls[i][off:]
    require(read(ls,par)==parent,"source parent")
    h=(COND_HEAD if (act,sec)==("716","29") else HEAD).fullmatch(t)
    require(h is not None,"closed actor grammar "+act+"/"+sec)
    require((h["actor"]=="A credit reporting agency")==(h["relative"]=="which"),"relative")
    refs=targets(ls,i,off,t,h.span("targets"),inv,sec,"direct_contravention")
    require(tuple(r["subsection"] for r in refs)==labels and sum(r["target_anchor"]==q["target_anchor"] for r in refs)==1 and q["target"]=={"section":sec,"subsection":labels[0]},"frozen cue target")
    o={"source_parent_anchor":par,"source_clause_parts":[whole(ls,j) for j in [i]+extra],
       "actor_anchor":at(ls,i,off,h.span("actor")),"relative_anchor":at(ls,i,off,h.span("relative")),
       "target_list_anchor":at(ls,i,off,h.span("targets")),"conviction_literal_anchor":at(ls,i,off,h.span("clock")),
       "references":refs,"tiers":[],"continuing_rate_linkage":"see_separate_dependency_registry","legal_effect":"unresolved","automatic_penalty_assignment":False,"confirmed_legal_defect":False}
    if (act,sec)==("716","29"):
        require(len(extra)==2 and h["tail"]=="—","conditional layout")
        _,_,_,target_parts=block(ls,inv,inv["1"]["line"])
        parents={k:[j for j in target_parts if ls[j].startswith("("+k+") ")] for k in "ab"}
        require(all(len(x)==1 for x in parents.values()),"paragraph candidates")
        for j,rx,k,form,expected in zip(extra,(PAR_A,PAR_B),"ab",("fine_or_custody_or_both","fine_and_custody"),((None,100000,36),(50000,100000,24))):
            m=rx.fullmatch(ls[j]);require(m is not None,"conditional branch")
            b=cap(ls,j,0,m,form)
            require(b is not None and (b["fine_lower_ringgit"],b["fine_upper_ringgit"],b["custody_upper_months"])==expected,"conditional bounds")
            b.update(paragraph_reference_anchor=at(ls,j,0,m.span("target")),candidate_paragraph_label_anchor=at(ls,parents[k][0],0,(1,2)),
                     candidate_parent_anchor=inv["1"],scope="printed_shorthand_not_promoted")
            o["tiers"].append(b)
        return "licensed_actor_partial",o
    require(not extra,"closed simple clause")
    if (act,sec)==("716","39"):
        m=BAD.fullmatch(h["tail"]);require(m is not None and value(m["fine"])==10000 and months(m)==6,"malformed fixture")
        z=off+h.start("tail")
        o["wording_anomaly"]={"literal_anchor":at(ls,i,z,m.span("malformed")),
            "printed_amount_anchor":at(ls,i,z,m.span("fine")),"printed_amount_ringgit":10000,
            "printed_custody_months":6,"custody_anchor":at(ls,i,z,m.span("custody")),"custody_unit_anchor":at(ls,i,z,m.span("unit")),
            "normalized_fine_cap":None,"source_image":{"url":AGC716,"printed_page":33,"image_checked":True},
            "classification":"historical_malformed_cap_wording","confirmed_legal_defect":False}
        return "licensed_actor_malformed",o
    b=simple(ls,i,off+h.start("tail"),h["tail"])
    require(b is not None and (b["fine_upper_ringgit"],b["custody_upper_months"])==(expected_f,expected_c),"independent bounds")
    o["tiers"]=[b]
    # Literal custody wording associated with agency does not adjudicate actor
    # eligibility or individual officer liability under the separate provisions.
    o["entity_custody_wording_review"]=act=="710" and h["actor"]=="A credit reporting agency" and b["custody_upper_months"] is not None
    return "licensed_actor_explicit",o

def continuing(ls,inv,sec,path,blob,cues,base,by_obs):
    parent="3" if sec=="11" else "6";expected=["2"] if sec=="11" else ["4","5"]
    i,off,pa,extra=block(ls,inv,inv[parent]["line"]);require(not extra,"continuation closure")
    t=ls[i][off:];m=DAILY.fullmatch(t)
    require(m is not None and value(m["fine"])==10000 and m["noun"]==("penalties" if sec=="11" else "penalty"),"continuation grammar")
    refs=targets(ls,i,off,t,m.span("parents"),inv,sec,"penalty_subsection_dependency")
    require([x["subsection"] for x in refs]==expected,"dependency label order")
    for ref in refs:
        p=ref["subsection"];j,z,a,more=block(ls,inv,inv[p]["line"])
        require(not more,"penalty parent block")
        h=HEAD.fullmatch(ls[j][z:])
        require(h is not None,"referenced declaration")
        b=simple(ls,j,z+h.start("tail"),h["tail"]);require(b is not None,"referenced sanction")
        require(b["fine_upper_ringgit"]==(1000000 if sec=="11" else 200000),"dependency amount")
        q=[q for q in cues.values() if q["path"]==path and q["cue_anchor"]["line"]==j+1]
        require(len(q)==1,"referenced cue identity")
        q=q[0];ref.update(penalty_parent_anchor=a,prior_v86_id=q["id"],prior_v130_overlay_id=base[q["id"]]["id"],
                new_observation_id=by_obs[q["id"]]["id"] if q["id"] in by_obs else None,
                penalty_clause_anchor=whole(ls,j),sanction=b)
        if p=="5":require(sec=="21" and base[q["id"]]["disposition"]=="prior_bound_preserved" and q["id"] not in by_obs,"existing bound preserved")
    return finish({"instrument":"710","section":sec,"source_path":path,"source_blob":blob,
        "source_parent_anchor":pa,"source_parent_subsection":parent,"source_anchor":whole(ls,i),"penalty_targets":refs,
        "printed_connector":"or" if len(refs)==2 else None,"daily_upper_ringgit":10000,
        "daily_amount_anchor":at(ls,i,off,m.span("fine")),"unit":"day_or_part_of_day","unit_anchor":at(ls,i,off,m.span("unit")),
        "clock":"after_conviction","clock_anchor":at(ls,i,off,m.span("clock")),
        "automatic_penalty_assignment":False,"legal_replay_eligible":False})

def versions(src):
    p=P["710"]+"README.md";ls,b,h=src.get(p)
    require(b=="39f077161fdd0f73f6a7dd9d99db835dc2f6d9ec" and ls[4]=='In force: 2024-11-01 (the day the reprint states its text is "As at").',"Act710 metadata")
    credit=finish({"instrument":"710","classification":"edition_date_used_as_commencement_metadata",
       "source_path":p,"source_blob":b,"source_sha256":h,"claim_anchor":whole(ls,4),
       "claimed_date":"2024-11-01","edition_date":"2024-11-01",
       "reprint_commencement_note":{"url":AGC710,"printed_pages":[1,7],"image_checked":True,
        "reported_commencement":"2014-01-15","notification":"P.U. (B) 12/2014","original_notification_image_verified":False},
       "automatic_current_law_selection":False,"confirmed_legal_defect":False})
    wildlife=finish({"instrument":"716","classification":"historical_edition_and_split_commencement",
       "edition_date":"2014-10-01","edition_url":AGC716,"amending_instrument":"A1646","enacted_pdf":AMEND,
       "initial_notice":{"url":NOTICE,"identifier":"P.U. (B) 32/2023","printed_page":2,"image_checked":True,
        "publication_date":"2023-01-30","appointment_date":"2023-02-01",
        "excluded_amending_sections":list(EXCLUDED)},
       "section_links":[{"principal_section":s,"amending_section":a,"operation":op,"printed_pages":pages,"page_images_checked":True,
                         "included_in_initial_appointment":a not in EXCLUDED,
                         "later_commencement_status":"unresolved"} for s,(a,pages,op) in AMEND_LINK.items()],
       "pinned_a1646_readme_paths":[p for p in sorted(src.blobs) if re.search(r"/a1646(?:-|/)",p,re.I) and p.endswith("/README.md")],
       "automatic_current_law_selection":False,"confirmed_legal_defect":False})
    require(sum(r["included_in_initial_appointment"] for r in wildlife["section_links"])==2,"initial appointment")
    return credit,wildlife
def run(src,d):
    v=d["v130"];base=v["cue_overlay"];v112=d["v112"]
    require(v["counts"]["total_bound_cues"]==730 and v["counts"]["remaining_lexical_only_cues"]==401,"v130 baseline")
    cues={q["id"]:q for q in d["v86"]["cue_ledger"]};roots={r["source_path"]:r for r in d["v93"]["file_root_inventory"]}
    by={r["prior_v86_id"]:r for r in base}
    require(len(cues)==len(base)==len(by)==1283 and set(cues)==set(by),"fixed denominator")
    require(all(r["id"]==exact_id(r) and not r["legal_replay_eligible"] for r in base),"predecessor IDs")
    credit,wildlife=versions(src);evidence={"710":credit,"716":wildlife};out=[];seen=set()
    for r in v112["residual_reviews"]:
        p=r["source_path"];act=next((a for a,pre in P.items() if p.startswith(pre)),None)
        if not act or by[r["prior_v86_id"]]["disposition"]!="deferred_lexical_profile":continue
        q=cues[r["prior_v86_id"]];sec=q["source_section"];n=q["cue_anchor"]["line"];key=(act,sec,n)
        require(key in F and key not in seen and r["id"]==exact_id(r) and q["id"]==exact_id(q),"fixture identity")
        f=F[key];ls,b,h,inv=pinned(src,p,roots)
        require(b==f[0]==q["blob"]==r["source_blob"] and q["path"]==p,"pinned source "+p)
        read(ls,q["cue_anchor"]);read(ls,q["target_anchor"])
        profile=r["profile"];require(sha256("\n".join(ls[j-1] for j in profile["context_lines"]).encode())==profile["context_sha256"],"profile hash")
        kind,o=clause(ls,inv,act,sec,n,q,f)
        for a in iter_anchors(o):read(ls,a)
        out.append(finish({"prior_v86_id":q["id"],"prior_v112_review_id":r["id"],"prior_v130_overlay_id":by[q["id"]]["id"],
           "instrument":act,"section":sec,"source_path":p,"source_blob":b,"source_sha256":h,"disposition":kind,
           "version_evidence_id":evidence[act]["id"],"observation":o,"legal_replay_eligible":False}));seen.add(key)
    require(seen==set(F),"18 fixtures")
    c=Counter(r["disposition"] for r in out);require(c=={"licensed_actor_explicit":16,"licensed_actor_partial":1,"licensed_actor_malformed":1},"counts")
    chosen={r["prior_v86_id"]:r for r in out};rates=[]
    for r in out:
        if r["instrument"]=="710" and r["section"] in {"11","21"}:
            ls,b,h,inv=pinned(src,r["source_path"],roots)
            rate=continuing(ls,inv,r["section"],r["source_path"],b,cues,by,chosen)
            for a in iter_anchors(rate):read(ls,a)
            rates.append(rate)
    # Edges point to the already identified source observations; do not create
    # duplicate cue IDs or overwrite an existing binding on the target.
    require(len(rates)==2 and sum(len(x["penalty_targets"]) for x in rates)==3,"continuing dependency conservation")
    overlay=[]
    for r in base:
        x=chosen.get(r["prior_v86_id"]);q=cues[r["prior_v86_id"]];act=next((a for a,pre in P.items() if q["path"].startswith(pre)),None)
        overlay.append(finish({"prior_v130_overlay_id":r["id"],"prior_v86_id":r["prior_v86_id"],"disposition":x["disposition"] if x else r["disposition"],
           "observation_id":x["id"] if x else r["observation_id"],"commencement_gate_id":r["commencement_gate_id"],
           "version_evidence_id":evidence[act]["id"] if act else None,"legal_replay_eligible":False}))
    require(len(overlay)==len({x["prior_v86_id"] for x in overlay})==1283 and sum(x["commencement_gate_id"] is not None for x in overlay)==22,"fixed inventory")
    require(sum(x["version_evidence_id"] is not None for x in overlay)==30,"version evidence coverage")
    counts={"original_cues_preserved":1283,"reviewed_cues":18,"new_dispositions":dict(c),"new_bound_cues":16,"total_bound_cues":746,
            "remaining_unbound_cues":537,"remaining_lexical_only_cues":383,
            "conditional_paragraph_tiers":2,"malformed_cap_observations":1,"continuing_rate_nodes":2,"continuing_penalty_edges":3,
            "entity_custody_wording_reviews":sum(bool(x["observation"].get("entity_custody_wording_review")) for x in out),
            "version_guarded_cues":30,"act674_commencement_guards_preserved":22,
            "confirmed_legal_defects":0,"automatic_penalty_assignments":0,"legal_replay_eligible":0}
    return counts,out,rates,overlay,[credit,wildlife]
def lean(rows,rates):
    out=["namespace LicensedActorsV131V132",
      "inductive State where | explicitCap | partialScope | malformedCap deriving DecidableEq",
      "def canBind (s : State) : Bool := s == State.explicitCap",
      "theorem no_malformed_binding : canBind State.malformedCap = false := by decide",
      "theorem no_partial_binding : canBind State.partialScope = false := by decide",
      "inductive Clock where | conviction | noticeService deriving DecidableEq",
      "inductive RateUnit where | day | dayOrPart deriving DecidableEq",
      "structure RateEdge where","  sourceSection : Nat","  fromParent : Nat","  penaltyParent : Nat","  cap : Nat",
      "  clock : Clock","  unit : RateUnit",
      "def edges : List RateEdge := ["+", ".join(f"RateEdge.mk {r['section']} {r['source_parent_subsection']} {x['subsection']} {r['daily_upper_ringgit']} Clock.conviction RateUnit.dayOrPart" for r in rates for x in r["penalty_targets"])+"]",
      "theorem three_edges : edges.length = 3 := by decide",
      "theorem all_rates : edges.all (fun e => e.cap == 10000 && e.clock == Clock.conviction && e.unit == RateUnit.dayOrPart) = true := by decide",
      "def excluded : List Nat := ["+", ".join(str(n) for n in EXCLUDED)+"]",
      "theorem deletion_not_initially_appointed : 16 ∈ excluded := by decide",
      "theorem substitute_29_initially_appointed : 11 ∉ excluded := by decide",
      "theorem inventory : (746 : Nat) + 537 = 1283 := by decide",
      "end LicensedActorsV131V132",""]
    return "\n".join(out)
class Tests(unittest.TestCase):
    def test_simple(self):
        s="be liable to a fine not exceeding ten thousand ringgit or to imprisonment for a term not exceeding six months or to both."
        b=simple([s],0,0,s);self.assertEqual((b["fine_upper_ringgit"],b["custody_upper_months"]),(10000,6))
        for a,b in (("not exceeding ten","not exceeding than ten"),("or to both","and to both"),("six months","six month")):
            t=s.replace(a,b);self.assertIsNone(simple([t],0,0,t))
    def test_daily(self):
        s="In the case of a continuing offence, the offender shall, in addition to the penalty under subsection (4) or (5), be liable to a fine not exceeding ten thousand ringgit for each day or part of a day during which the offence continues after conviction."
        m=DAILY.fullmatch(s);self.assertEqual(m["parents"],"(4) or (5)")
        self.assertIsNone(DAILY.fullmatch(s.replace("each day or part of a day","each day")))
        self.assertIsNone(DAILY.fullmatch(s.replace("after conviction","after notice")))
    def test_actor(self):
        s="Any licensed dealer or licensed taxidermist who contravenes subsection (1) commits an offence and shall, on conviction, be liable to a fine not exceeding twenty thousand ringgit or to imprisonment for a term not exceeding one year or to both."
        self.assertEqual(HEAD.fullmatch(s)["actor"],"Any licensed dealer or licensed taxidermist")
        self.assertIsNone(HEAD.fullmatch(s.replace("or licensed","and licensed")))
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    names=("v86","v93","v112","v130")
    for k in names+("output","lean"):p.add_argument("--"+k,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.output,a.lean,*[getattr(a,k) for k in names])),"inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw={k:getattr(a,k).read_bytes() for k in names};d={k:json.loads(v) for k,v in raw.items()}
    for k,v in d.items():require(v["version"]=="v0."+k[1:] and v["corpus_revision"]==PIN and v["research_revision"]==rev,"revision "+k)
    for k in names[:-1]:require(d["v130"]["input_hashes"][k]==sha256(raw[k]),"v130 hash chain")
    c,rows,rates,overlay,evidence=run(src,d);proof=lean(rows,rates)
    report={"version":"v0.132","research_revision":rev,"corpus_revision":PIN,"input_hashes":{k:sha256(v) for k,v in raw.items()},
     "counts":c,"observations":rows,"linked_continuing_rates":rates,"version_evidence":evidence,"cue_overlay":overlay,"lean_sha256":sha256(proof.encode()),
     "limits":"Historical textual observations only. External evidence manually checked, no automatic commencement or current-law determination; no normalized malformed cap or duplicated rate."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(proof)
    print(json.dumps({"counts":c,"report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
