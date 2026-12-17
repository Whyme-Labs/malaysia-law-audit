"""Pinned Act 674 textual penalty bindings and commencement metadata review.

The cue denominator is unchanged. No source amendment or operative-law selection.
External PDF evidence was manually checked; CI verifies pinned source anchors and
predecessor identity, not live external publications.
"""
import argparse
import json
import re
import unittest
from collections import Counter
from pathlib import Path

from reference_spans import ROOT, PIN, git, require, sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id
from root_replay_v109_v110 import read
from nested_actor_tiers_v113_v114 import iter_anchors
from actor_duty_versioned_v117_v118 import at, whole, pinned, block, targets
from notice_annotated_sanctions_v121_v122 import value

PREFIX="acts/2007/674-pathology-laboratory/"
# Section, line, source blob, penalty subsection, referenced subsection,
# sole fine cap, custody cap months, sole daily cap, corporate/partnership fine and daily caps.
FIXTURES=[
("3",9,"85d9366e80634731cd5b726e5c84eccc4dfc86ea","2","1",200000,120,2000,300000,3000),
("22",11,"a61a9de5c855ffde5431371ea1f5fcaf9931e04b","5","1",50000,12,500,100000,1000),
("24",25,"20d95137719b852d1b07a9f9cb05c9ca067692cd","2","1",100000,60,1000,200000,2000),
("27",5,"8472c64f585ab6fcb702fc9828b4d726192ca782","2","1",30000,24,500,50000,500),
("28",5,"882329ceee507c6d9443aaa890f77b6cbc4f378d","2","1",50000,36,500,100000,1000),
("33",13,"3a4700c386f18c881a2a06b0f2ada8c447459104","2","1",200000,120,2000,300000,3000),
("36",15,"64dec8353c611136408ec3d91d97201779370856","7","3",50000,36,500,100000,1000),
("40",5,"e76c351ac1e82f832aa90ea9085793e776951bd3","2","1",50000,36,500,100000,1000),
("41",13,"a91ea3928e18ef6ee573dea808953362b02ed6b8","3","1",30000,24,500,50000,500),
("42",9,"9166d2d0264ff9db3a4461a0a1b4b47ff301eadc","4","1",100000,60,1000,200000,2000),
("44",7,"fa39c251ce5ee30e2555135834c7f13030edd102","3","1",50000,36,500,100000,1000),
("44",21,"fa39c251ce5ee30e2555135834c7f13030edd102","4","2",10000,12,500,30000,500),
("74",9,"91a42835b21caff8807e1fdef1b4f137bcc15c9a","4","3",50000,36,500,100000,1000),
("75",11,"174ef620c04c193effacb887ad932c77d7236144","2","1",50000,36,500,100000,1000),
("82",7,"f6193f7d4f21d45e00846bd8153841c5730f5800","3","1",None,None,None,None,None),
]
F={(x[0],x[1]):x for x in FIXTURES}
HEAD=re.compile(r"(?P<actor>A person) who (?P<predicate>contravenes|fails to comply with) subsection (?P<target>\([0-9]+\)) commits an offence and shall, on conviction, be liable—")
BARE=re.compile(r"(?P<actor>Any licensed pathology laboratory) which (?P<predicate>fails to comply with) subsection (?P<target>\([0-9]+\)) commits an offence\.")
WORDS=r"[a-z]+(?:[ -][a-z]+)*?"
SOLE=re.compile(r"\(i\) to a fine not exceeding (?P<fine>"+WORDS+r") ringgit or to imprisonment for a term not exceeding (?P<custody>"+WORDS+r") (?P<unit>years?), or to both; and")
CORP=re.compile(r"\(i\) to a fine not exceeding (?P<fine>"+WORDS+r") ringgit; and")
DAILY=re.compile(r"\(ii\) for a continuing offence, to a fine not exceeding (?P<amount>"+WORDS+r") ringgit for (?P<unit>every day or part of a day) during which the offence continues (?P<clock>after conviction)(?P<end>; or|\.)")
A_LABEL="(a) in the case of a sole proprietor—"
B_LABEL="(b) in the case of a body corporate or partnership—"
AS_AT="In force: 2017-11-01 (the day the reprint states its text is \"As at\")."
S1="(2) This Act comes into operation on a date to be appointed by the Minister by notification in the Gazette and the Minister may appoint different dates for the coming into operation of different provisions of this Act."
AGC="https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/15847_BI/Act%20674%20Reprint%202017.pdf"
MOH="https://www.moh.gov.my/images/04-penerbitan/petunjuk-kesihatan/PETUNJUK_KESIHATAN_2025_compressed.pdf"

def finish(r):
    r["id"]=exact_id(r)
    return r

def parse_tiers(ls,extra):
    """Require full closed layout; never attach a detached continuing cap."""
    if len(extra)!=6:return None
    a,p,d,b,q,e=extra
    if ls[a]!=A_LABEL or ls[b]!=B_LABEL:return None
    sm=SOLE.fullmatch(ls[p]);cm=CORP.fullmatch(ls[q])
    sd=DAILY.fullmatch(ls[d]);cd=DAILY.fullmatch(ls[e])
    if not all((sm,cm,sd,cd)) or sd["end"]!="; or" or cd["end"]!=".":return None
    nums=[value(m[k]) for m,k in ((sm,"fine"),(sm,"custody"),(sd,"amount"),(cm,"fine"),(cd,"amount"))]
    if any(n is None or n<=0 for n in nums):return None
    sf,years,sday,cf,cday=nums
    if (sm["unit"]=="year")!=(years==1):return None
    def rate(m,i,n):
        return {"amount_kind":"ceiling","amount_ringgit":n,"unit":"day_or_part_of_day","clock":"conviction",
                "amount_anchor":at(ls,i,0,m.span("amount")),"unit_anchor":at(ls,i,0,m.span("unit")),
                "clock_anchor":at(ls,i,0,m.span("clock")),"clause_anchor":whole(ls,i),"terminal_connector":m["end"]}
    return [
        {"actor":"sole_proprietor","actor_anchor":whole(ls,a),"fine_upper_ringgit":sf,
         "custody_upper_months":12*years,"connective":"fine_or_custody_or_both",
         "fine_anchor":at(ls,p,0,sm.span("fine")),"custody_anchor":at(ls,p,0,sm.span("custody")),
         "custody_unit_anchor":at(ls,p,0,sm.span("unit")),"principal_anchor":whole(ls,p),
         "principal_daily_connector":"; and","daily":rate(sd,d,sday)},
        {"actor":"body_corporate_or_partnership","actor_anchor":whole(ls,b),"fine_upper_ringgit":cf,
         "custody_upper_months":None,"connective":"fine_only","fine_anchor":at(ls,q,0,cm.span("fine")),
         "custody_anchor":None,"custody_unit_anchor":None,"principal_anchor":whole(ls,q),
         "principal_daily_connector":"; and","daily":rate(cd,e,cday)}]

def signature(t):
    return (t[0]["fine_upper_ringgit"],t[0]["custody_upper_months"],t[0]["daily"]["amount_ringgit"],
            t[1]["fine_upper_ringgit"],t[1]["daily"]["amount_ringgit"])

def metadata(src):
    p=PREFIX+"README.md";ls,b,h=src.get(p)
    require(b=="6ab9835e966a730f50715e687e75f36407d9c8ba" and ls[4]==AS_AT,"README pin")
    q=PREFIX+"s-001.md";ss,sb,sh=src.get(q)
    require(sb=="3ad67f07f9afed9795a9c2123b95fd9e0efbc54e" and ss[4]==S1,"s1(2) pin")
    return finish({"instrument":"674","classification":"corpus_metadata_conflicts_with_edition_note",
                   "metadata_path":p,"metadata_blob":b,"metadata_sha256":h,"metadata_anchor":whole(ls,4),
                   "commencement_section_path":q,"commencement_section_blob":sb,"commencement_section_sha256":sh,
                   "commencement_anchor":whole(ss,4),"claimed_commencement":"2017-11-01",
                   "claim_basis":"reprint_as_at_date_only","section_specific_appointment_possible":True,
                   "external_evidence":[
                       {"url":AGC,"printed_page":9,"pdf_page_index":8,"edition_as_at":"2017-11-01",
                        "observed_note":"This Act is not yet in force.","image_checked":True},
                       {"url":MOH,"printed_page":211,"pdf_page_index":211,"table":"4.65","publication_year":2025,
                        "status_as_at_year":2024,"observed_status":"Not Yet Enforced","image_checked":True}],
                   "later_commencement_notification_retrieved":False,"operative_status_as_at_2026_12_12":"unresolved",
                   "automatic_version_selection":False,"confirmed_legal_defect":False,
                   "limits":"External observations manually reviewed. Neither the reprint as-at date nor a later enforcement report supplies a provision-specific commencement appointment."})

def run(src,d):
    v86,v93,v112,v122,v126=(d[k] for k in ("v86","v93","v112","v122","v126"))
    cues={r["id"]:r for r in v86["cue_ledger"]}
    roots={r["source_path"]:r for r in v93["file_root_inventory"]}
    base=v122["cue_overlay"];by={r["prior_v86_id"]:r for r in base}
    require(len(cues)==len(base)==len(by)==1283 and set(cues)==set(by),"fixed denominator")
    require([r["id"] for r in base]==v126["preserved_v122_overlay_ids"],"v126 lineage")
    require(all(r["id"]==exact_id(r) and not r["legal_replay_eligible"] for r in base),"overlay integrity")
    require(v122["counts"]["total_bound_cues"]==700 and v122["counts"]["remaining_lexical_only_cues"]==432,"v122 counts")
    act=[q for q in v86["cue_ledger"] if q["path"].startswith(PREFIX)]
    require(len(act)==22 and Counter(by[q["id"]]["disposition"] for q in act)=={
        "deferred_lexical_profile":15,"conditional_dependency_preserved":6,"prior_bound_preserved":1},"Act 674 inventory")
    gate=metadata(src);rows=[];seen=set()
    for r in v112["residual_reviews"]:
        p=r["source_path"]
        if not p.startswith(PREFIX) or by[r["prior_v86_id"]]["disposition"]!="deferred_lexical_profile":continue
        q=cues[r["prior_v86_id"]];key=(q["source_section"],q["cue_anchor"]["line"])
        require(key in F and key not in seen and r["id"]==exact_id(r) and q["id"]==exact_id(q),"fixture lineage")
        sec,n,blob,parent,target,*expected=F[key]
        ls,b,h,inv=pinned(src,p,roots)
        require(b==blob==r["source_blob"]==q["blob"] and q["path"]==p,"source pin")
        read(ls,q["cue_anchor"]);read(ls,q["target_anchor"])
        profile=r["profile"]
        require(sha256("\n".join(ls[j-1] for j in profile["context_lines"]).encode())==profile["context_sha256"],"profile hash")
        i,off,par,extra=block(ls,inv,n);t=ls[i][off:]
        require(read(ls,par)==parent,"penalty subsection")
        bare=sec=="82"
        m=(BARE if bare else HEAD).fullmatch(t)
        require(m is not None and m["target"]=="("+target+")","closed trigger")
        require(m["predicate"]==("fails to comply with" if sec in ("74","82") else "contravenes"),"predicate")
        refs=targets(ls,i,off,t,m.span("target"),inv,sec,"direct_contravention_or_noncompliance")
        require(len(refs)==1 and refs[0]["target_anchor"]==q["target_anchor"] and q["target"]=={"section":sec,"subsection":target},"cue target")
        tiers=[] if bare else parse_tiers(ls,extra)
        if bare:require(not extra and expected==[None]*5,"bare declaration")
        else:require(tiers is not None and signature(tiers)==tuple(expected),"independent pinned amounts")
        obs={"source_parent_anchor":par,"trigger_anchor":at(ls,i,off,m.span()),"actor_anchor":at(ls,i,off,m.span("actor")),
             "predicate_anchor":at(ls,i,off,m.span("predicate")),"references":refs,
             "source_clause_parts":[whole(ls,j) for j in [i]+extra],"tiers":tiers,
             "actor_branch_connector":None if bare else "or","general_penalty_status":"unresolved" if bare else "not_assigned",
             "commencement_gate_id":gate["id"],"legal_effect":"unresolved","automatic_penalty_assignment":False,"confirmed_legal_defect":False}
        for a in iter_anchors(obs):read(ls,a)
        rows.append(finish({"prior_v86_id":q["id"],"prior_v112_review_id":r["id"],"prior_v122_overlay_id":by[q["id"]]["id"],
                            "instrument":"674","section":sec,"source_path":p,"source_blob":b,"source_sha256":h,
                            "disposition":"nested_actor_bare" if bare else "nested_actor_explicit","observation":obs,"legal_replay_eligible":False}))
        seen.add(key)
    require(seen==set(F),"15 fixture coverage")
    require(Counter(r["disposition"] for r in rows)=={"nested_actor_explicit":14,"nested_actor_bare":1},"dispositions")
    chosen={r["prior_v86_id"]:r for r in rows};actids={q["id"] for q in act}
    overlay=[]
    for r in base:
        k=r["prior_v86_id"];x=chosen.get(k)
        overlay.append(finish({"prior_v122_overlay_id":r["id"],"prior_v86_id":k,
                              "disposition":x["disposition"] if x else r["disposition"],
                              "observation_id":x["id"] if x else r["observation_id"],
                              "commencement_gate_id":gate["id"] if k in actids else None,
                              "legal_replay_eligible":False}))
    require(len(overlay)==len({r["prior_v86_id"] for r in overlay})==1283,"overlay conservation")
    require(sum(r["commencement_gate_id"] is not None for r in overlay)==22,"instrument-wide gate")
    tiers=[t for r in rows for t in r["observation"]["tiers"]]
    require(len(tiers)==28 and sum(t["custody_upper_months"] is not None for t in tiers)==14,"tier count")
    return {"original_cues_preserved":1283,"reviewed_cues":15,"new_bound_cues":14,"total_bound_cues":714,
            "remaining_unbound_cues":569,"remaining_lexical_only_cues":417,"new_bare_declarations":1,
            "actor_penalty_tiers":28,"daily_ceiling_tiers":28,"day_or_part_of_day_tiers":28,
            "act674_cues_commencement_guarded":22,"source_metadata_conflicts":1,
            "automatic_penalty_assignments":0,"confirmed_legal_defects":0,"legal_replay_eligible":0},rows,overlay,gate

def lean(rows):
    out=["namespace ActorNestedCommencementV127V128",
         "inductive Actor where | sole | corporateOrPartnership deriving DecidableEq",
         "inductive Unit where | day | dayOrPartOfDay deriving DecidableEq",
         "structure Tier where","  actor : Actor","  fineCap : Nat","  custodyCap : Option Nat",
         "  dailyCap : Nat","  unit : Unit",
         "def good (t : Tier) : Bool := decide (0 < t.fineCap) && decide (0 < t.dailyCap) && (match t.actor with | Actor.sole => t.custodyCap.isSome | Actor.corporateOrPartnership => t.custodyCap.isNone)",
         "def operative (appointed scope dateMatch : Bool) : Bool := appointed && scope && dateMatch",
         "theorem no_reprint_only (s d : Bool) : operative false s d = false := by rfl",
         "theorem no_scope_only (d : Bool) : operative true false d = false := by rfl",
         "theorem distinct_units : Unit.day ≠ Unit.dayOrPartOfDay := by decide"]
    values=[]
    for r in rows:
        for t in r["observation"]["tiers"]:
            a="Actor.sole" if t["actor"]=="sole_proprietor" else "Actor.corporateOrPartnership"
            c="none" if t["custody_upper_months"] is None else "(some "+str(t["custody_upper_months"])+")"
            values.append(f"Tier.mk {a} {t['fine_upper_ringgit']} {c} {t['daily']['amount_ringgit']} Unit.dayOrPartOfDay")
    out+=["def tiers : List Tier := ["+", ".join(values)+"]",
          "theorem tier_count : tiers.length = 28 := by decide",
          "theorem all_tiers_valid : tiers.all good = true := by decide",
          "theorem fourteen_custody_caps : (tiers.filter (fun t => t.custodyCap.isSome)).length = 14 := by decide",
          "theorem all_part_day : tiers.all (fun t => t.unit == Unit.dayOrPartOfDay) = true := by decide",
          "theorem fixed_denominator : (714 : Nat) + 569 = 1283 := by decide",
          "theorem residual_partition : (417 : Nat) + 15 = 432 := by decide",
          "end ActorNestedCommencementV127V128",""]
    return "\n".join(out)

class Tests(unittest.TestCase):
    def setUp(self):
        self.ls=[A_LABEL,"(i) to a fine not exceeding two hundred thousand ringgit or to imprisonment for a term not exceeding ten years, or to both; and",
          "(ii) for a continuing offence, to a fine not exceeding two thousand ringgit for every day or part of a day during which the offence continues after conviction; or",
          B_LABEL,"(i) to a fine not exceeding three hundred thousand ringgit; and",
          "(ii) for a continuing offence, to a fine not exceeding three thousand ringgit for every day or part of a day during which the offence continues after conviction."]
    def test_positive(self):
        self.assertEqual(signature(parse_tiers(self.ls,list(range(6)))),(200000,120,2000,300000,3000))
    def test_layout(self):
        self.assertIsNone(parse_tiers(self.ls,[0,1,2,4,5]))
        self.assertIsNone(parse_tiers(self.ls,[3,4,5,0,1,2]))
    def test_reject_connector_clock_unit(self):
        for a,b in (("after conviction; or","after conviction; and"),("after conviction","after notice"),
                    ("every day or part of a day","every day"),("not exceeding two thousand","of two thousand")):
            ls=[s.replace(a,b) for s in self.ls]
            self.assertIsNone(parse_tiers(ls,list(range(6))))
    def test_distinct_actor(self):
        ls=list(self.ls);ls[3]=A_LABEL
        self.assertIsNone(parse_tiers(ls,list(range(6))))
    def test_bare(self):
        self.assertIsNotNone(BARE.fullmatch("Any licensed pathology laboratory which fails to comply with subsection (1) commits an offence."))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    keys=("v86","v93","v112","v122","v126")
    for k in keys+("output","lean"):p.add_argument("--"+k,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.output,a.lean,*[getattr(a,k) for k in keys])),"inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw={k:getattr(a,k).read_bytes() for k in keys};d={k:json.loads(v) for k,v in raw.items()}
    for k,v in d.items():require(v["version"]=="v0."+k[1:] and v["corpus_revision"]==PIN and v["research_revision"]==rev,"revision "+k)
    for k in ("v86","v93","v112"):require(d["v122"]["input_hashes"][k]==sha256(raw[k]),"v122 chain")
    require(d["v126"]["input_hashes"]["v122"]==sha256(raw["v122"]),"v126 chain")
    c,rows,overlay,gate=run(src,d);proof=lean(rows)
    report={"version":"v0.128","research_revision":rev,"corpus_revision":PIN,
            "input_hashes":{k:sha256(v) for k,v in raw.items()},"counts":c,"observations":rows,
            "cue_overlay":overlay,"commencement_evidence":gate,"lean_sha256":sha256(proof.encode()),
            "limits":"Textual bindings only. No operative penalty or legal defect inferred. Source metadata contradiction retained outside corpus."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(proof)
    print(json.dumps({"counts":c,"report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
