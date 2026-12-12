#!/usr/bin/env python3
"""v113–114: replay v112 evidence; recover exact nested actor/repeat branches.
Observations of printed alternatives, not a determination of sentence or liability.
"""
from __future__ import annotations
import argparse,json,re,unittest
from collections import Counter
from pathlib import Path
from reference_spans import ROOT,PIN,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id
from direct_offence_coverage_v86 import make_anchor
from compound_offence_v107_v108 import scope_blocks
from root_replay_v109_v110 import read,amount,inside
from trigger_purpose_v111_v112 import sanction

ACT="acts/2024/852-control-of-smoking-products-for-public-health/"
# (section, physical line, source blob, target subsection, grammar)
FIXTURES=[
 ("3",5,"fab00988cde2178ce3db07add8d4679fbc1fc6d3","1","large"),
 ("8",9,"6d0362d6e2e40c3308e88cdd673d863d78d6f0c3","1","small"),
 ("9",11,"c5861ed7cf1d978a10484919f09b8bd735a50b31","1","large"),
 ("10",5,"69883a3fcac0e306540e3c4b7256bc21f9b2e1c3","1","large"),
 ("11",5,"6eb8a621ab2cfe49c1d95861fd98ee0789e3ba70","1","small"),
 ("12",13,"d89264a3bd169e700e9a9ebc2c428a9305cb2e78","1","large"),
 ("13",5,"a40f926b6f3aa8e4c1c79aa074585f6f6e147e32","1","large"),
 ("13",21,"a40f926b6f3aa8e4c1c79aa074585f6f6e147e32","3","community"),
 ("15",5,"8fb308806cac6b922acac0a789eeba0efa4e370b","1","large"),
 ("17",5,"60d5a936d715386fd2f68196c96088fc32a3655b","1","community"),
 ("20",5,"b417596803b37007da9bae26949d2fc3b994afa2","1","pair"),
 ("21",7,"7f5e6be14e5b2d8a9d057c37534e58fd6719c75b","2","large"),
]
EXPECTED={
 "large":[(None,20000,12),(None,30000,24),(20000,100000,24),(50000,300000,36)],
 "small":[(None,10000,12),(None,20000,12),(10000,50000,12),(30000,200000,24)],
 "pair":[(None,10000,12),(10000,50000,12)],
 "community":[(None,500,None)],
}
FIX={ (ACT+f"s-{int(s):03}.md",n):(blob,s,target,kind) for s,n,blob,target,kind in FIXTURES }
# Literal full-string layouts: no fuzzy keyword or nearest-number association.
HEAD=re.compile(r"Any person who contravenes subsection (?P<target>\([1-9]\d*\)) (?P<decl>commits an offence) and shall, on conviction(?P<tail>—|, be liable to .+\.)")
ACTOR=re.compile(r"\((?P<label>[ab])\) (?P<condition>where the person is (?:not )?a body corporate)(?P<sep>—|, be liable to )(?P<rest>.*)")
REPEAT=re.compile(r"\((?P<label>i|ii)\) (?P<condition>for the first offence|for the second or subsequent offence), be liable to (?P<rest>.+)")
COMMUNITY=re.compile(r"a fine not exceeding (?P<amount>five hundred) ringgit or (?P<alternative>be ordered to perform community service pursuant to the Criminal Procedure Code(?: \[Act 593\])? or the Child Act 2001(?: \[Act 611\])?)\.")
ACTOR_NAMES=("where the person is not a body corporate","where the person is a body corporate")
REPEAT_NAMES=("for the first offence","for the second or subsequent offence")
GAZETTE="https://infosihat.moh.gov.my/images/media_sihat/lain_lain/Akta%20852%20%26%20Akta%20Makanan%20Pindaan%202024/Warta%20Akta%20852%20BI.pdf"
IMAGE_PAGES={"3":11,"10":17,"20":24}

def finish(r):
    r["id"]=exact_id(r);return r
def at(ls,i,off,span):
    return make_anchor(ls,i,off+span[0],off+span[1])
def whole(ls,i):
    return make_anchor(ls,i,0,len(ls[i]))
def iter_anchors(obj):
    if isinstance(obj,dict):
        if {"line","span","text_sha256"}<=obj.keys():
            yield obj
        else:
            for v in obj.values():yield from iter_anchors(v)
    elif isinstance(obj,list):
        for v in obj:yield from iter_anchors(v)

def verify_branch(ls,b):
    parts=b["amount_parts"];base=b["source_anchor"]
    for a in parts.values():
        require(inside(a,base),"amount outside sanction")
    def value(k):
        return amount(read(ls,parts[k])) if k in parts else None
    low=value("lower");upper=value("upper") if "upper" in parts else value("cap")
    require(low==b["fine_lower_ringgit"] and upper==b["fine_upper_ringgit"] and upper is not None and upper>0,"fine replay")
    require(low is None or 0<low<=upper,"inverted fine")
    term=value("term")
    unit=read(ls,parts["unit"]).lower() if "unit" in parts else None
    require((term is None)==(unit is None),"custody unit")
    require(unit is None or unit in {"year","years","month","months"},"custody unit unknown")
    require((None if term is None else term*(12 if unit.startswith("year") else 1))==b["imprisonment_max_months"],"custody replay")
    d=b.get("daily")
    if d:
        require(d["amount_kind"] in ("fixed","ceiling") and amount(read(ls,d["amount_anchor"]))==d["ringgit_per_stated_unit"]>0,"daily replay")
        require(read(ls,d["unit_anchor"]).lower()==d["unit_literal"],"daily unit replay")
        require(inside(d["amount_anchor"],d["source_anchor"]) and inside(d["unit_anchor"],d["source_anchor"]),"daily scope")
        require(("not exceeding" in read(ls,d["source_anchor"]).lower())==(d["amount_kind"]=="ceiling"),"daily kind replay")
    return 1

def replay_v112(src,d,cues):
    rows=d["residual_reviews"];overlay=d["cue_overlay"]
    require(len(rows)==len({r["id"] for r in rows})==616,"review denominator")
    require(len(overlay)==len({r["prior_v86_id"] for r in overlay})==1283 and {r["prior_v86_id"] for r in overlay}==set(cues),"overlay denominator")
    by_review={r["id"]:r for r in rows}
    require({r["residual_review_id"] for r in overlay if r["residual_review_id"] is not None}==set(by_review),"review bijection")
    for r in overlay:
        require(r["id"]==exact_id(r) and not r["legal_replay_eligible"],"overlay identity")
        if r["residual_review_id"]:
            x=by_review[r["residual_review_id"]]
            require(x["prior_v86_id"]==r["prior_v86_id"] and x["disposition"]==r["disposition"] and x["prior_v108_id"]==r["prior_v108_id"],"overlay join")
    stats=Counter()
    for r in rows:
        q=cues[r["prior_v86_id"]]
        require(r["id"]==exact_id(r) and q["id"]==exact_id(q),"review identity")
        require(r["source_path"]==q["path"] and r["source_blob"]==q["blob"] and r["cue_anchor"]==q["cue_anchor"],"review source join")
        ls,b,_=src.get(q["path"]);require(b==q["blob"],"source blob")
        for a in iter_anchors(r):read(ls,a);stats["anchors_replayed"]+=1
        read(ls,q["target_anchor"])
        p=r["profile"];ns=p["context_lines"]
        require(ns==sorted(set(ns)) and all(1<=n<=len(ls) for n in ns) and q["cue_anchor"]["line"] in ns,"profile lines")
        require(sha256("\n".join(ls[n-1] for n in ns).encode())==p["context_sha256"],"profile hash")
        stats["profiles_replayed"]+=1
        if r["disposition"]=="new_explicit_sanction":
            o=r["observation"];parts=o["source_clause_parts"]
            require(o["targets"][0]["target_anchor"]==q["target_anchor"] and o["targets"][0]["section"]==q["target"]["section"] and o["targets"][0]["subsection"]==q["target"]["subsection"],"target lineage")
            for t in o["targets"]:
                require(read(ls,t["target_anchor"]).upper()=="("+t["subsection"]+")" and read(ls,t["observed_label_anchor"]).upper()==t["subsection"],"target tokens")
                stats["prior_target_edges"]+=1
            for b in o["branches"]:
                require(any(inside(b["source_anchor"],a) for a in parts),"branch containment")
                stats["prior_branches"]+=verify_branch(ls,b)
            require(not o["automatic_penalty_assignment"] and o["applicability"]=="unresolved","nonpromotion")
            stats["prior_explicit_cues"]+=1
        src.cache.pop(q["path"],None)
    require(stats["profiles_replayed"]==616 and stats["prior_explicit_cues"]==65 and stats["prior_target_edges"]==70 and stats["prior_branches"]==87,"v112 replay totals")
    return dict(stats)

def split_ending(s,ending):
    return s[:-len(ending)] if s.endswith(ending) and len(s)>len(ending) else None
def parse_nested(ls,indices):
    # Two mutually labelled printed branches, with exact repeat order/closures.
    if len(indices) not in (2,6):return None
    nested=len(indices)==6
    out=[]
    for ai,j in enumerate((0,3) if nested else (0,1)):
        i=indices[j];a=ACTOR.fullmatch(ls[i])
        if not a or a["label"]!="ab"[ai] or a["condition"]!=ACTOR_NAMES[ai]:return None
        actor=at(ls,i,0,a.span("condition"))
        if nested:
            if a["sep"]!="—" or a["rest"]:return None
            for ri in range(2):
                k=indices[j+1+ri];m=REPEAT.fullmatch(ls[k])
                if not m or m["label"]!=("i","ii")[ri] or m["condition"]!=REPEAT_NAMES[ri]:return None
                ending="." if (ai,ri)==(1,1) else "; and"
                s=split_ending(m["rest"],ending)
                if s is None:return None
                b=sanction(ls,k,m.start("rest"),s)
                if b is None or b["daily"] is not None:return None
                b.update(actor_scope=ACTOR_NAMES[ai],actor_scope_anchor=actor,actor_label="ab"[ai],
                         repeat_scope=REPEAT_NAMES[ri],repeat_scope_anchor=at(ls,k,0,m.span("condition")),
                         repeat_label=m["label"],terminal_connector=ending,alternative_kind="fine_or_custody_or_both")
                out.append(b)
        else:
            if a["sep"]!=", be liable to ":return None
            ending="; or" if ai==0 else "."
            s=split_ending(a["rest"],ending)
            if s is None:return None
            b=sanction(ls,i,a.start("rest"),s)
            if b is None or b["daily"] is not None:return None
            b.update(actor_scope=ACTOR_NAMES[ai],actor_scope_anchor=actor,actor_label="ab"[ai],
                     repeat_scope=None,repeat_scope_anchor=None,repeat_label=None,
                     terminal_connector=ending,alternative_kind="fine_or_custody_or_both")
            out.append(b)
    if any(b["imprisonment_max_months"] is None or b["literal_form"]!="fine_or_prison_or_both" for b in out):return None
    return out

def observe(ls,block,labels,q,expected):
    blob,section,target,kind=expected
    i=block["line"];off=block["body_offset"];t=ls[i][off:];m=HEAD.fullmatch(t)
    if not m or m["target"]!="("+target+")" or target not in labels:return None
    target_anchor=at(ls,i,off,m.span("target"))
    if target_anchor!=q["target_anchor"] or q["target"]!={"section":section,"subsection":target}:return None
    extra=block["continuation_lines"]
    if kind=="community":
        if extra or not m["tail"].startswith(", be liable to "):return None
        start=m.start("tail")+len(", be liable to ");c=COMMUNITY.fullmatch(t[start:])
        if c is None:return None
        fine=amount(c["amount"]);z=off+start
        b={"actor_scope":None,"actor_scope_anchor":None,"actor_label":None,
           "repeat_scope":None,"repeat_scope_anchor":None,"repeat_label":None,
           "fine_lower_ringgit":None,"fine_upper_ringgit":fine,"imprisonment_max_months":None,
           "source_anchor":at(ls,i,z,(0,len(c[0])-1)),"amount_parts":{"cap":at(ls,i,z,c.span("amount"))},
           "daily":None,"alternative_kind":"fine_or_community_service",
           "community_service_anchor":at(ls,i,z,c.span("alternative")),"terminal_connector":"."}
        branches=[b]
    else:
        if m["tail"]!="—":return None
        branches=parse_nested(ls,extra)
        if branches is None:return None
    sig=[(b["fine_lower_ringgit"],b["fine_upper_ringgit"],b["imprisonment_max_months"]) for b in branches]
    require(sig==EXPECTED[kind],"pinned numeric control")
    for b in branches:verify_branch(ls,b)
    review=[j for j,b in enumerate(branches) if b["actor_scope"]==ACTOR_NAMES[1] and b["imprisonment_max_months"] is not None]
    return {"section":section,"target_subsection":target,"target_anchor":target_anchor,
            "observed_label_anchor":labels[target]["parent_anchor"],"source_parent_anchor":block["parent_anchor"],
            "declaration_anchor":at(ls,i,off,m.span("decl")),"source_clause_parts":[whole(ls,j) for j in [i]+extra],
            "branches":branches,"corporate_custody_wording_branch_indices":review,
            "gazette":{"url":GAZETTE,"printed_page":IMAGE_PAGES.get(section),"review":"page_image_checked" if section in IMAGE_PAGES else "indexed_text_only"},
            "context_dependencies":["Act 852 s2 definition of body corporate","Act 852 s49 officer liability"] if review else [],
            "legal_effect":"unresolved","automatic_penalty_assignment":False,"confirmed_legal_defect":False}

def run(src,d):
    cues={r["id"]:r for r in d["v86"]["cue_ledger"]}
    require(len(cues)==1283,"cue count")
    v112=d["v112"];counts=replay_v112(src,v112,cues)
    roots={r["source_path"]:r for r in d["v93"]["file_root_inventory"]}
    rows=[];seen=set()
    for r in v112["residual_reviews"]:
        key=(r["source_path"],r["cue_anchor"]["line"])
        if key not in FIX:continue
        require(r["disposition"]=="deferred_lexical_profile" and key not in seen,"fixture disposition")
        p,n=key;exp=FIX[key];ls,b,digest=src.get(p);root=roots[p];q=cues[r["prior_v86_id"]]
        require(b==exp[0]==r["source_blob"]==root["source_blob"] and digest==root["source_sha256"],"pinned source")
        labels=scope_blocks(ls,exp[1],root,None)
        require(labels is not None,"scope gate")
        block=next((x for x in labels.values() if x["line"]==n-1),None)
        require(block is not None,"parent boundary")
        o=observe(ls,block,labels,q,exp)
        require(o is not None,"closed fixture grammar")
        rows.append(finish({"prior_v112_review_id":r["id"],"prior_v86_id":q["id"],"source_path":p,"source_blob":b,
            "disposition":"new_literal_sanction_observation","observation":o,"legal_replay_eligible":False}))
        seen.add(key)
    require(seen==set(FIX),"all twelve controls recovered")
    new={r["prior_v86_id"]:r for r in rows};overlay=[]
    for r in v112["cue_overlay"]:
        n=new.get(r["prior_v86_id"])
        overlay.append(finish({"prior_v112_overlay_id":r["id"],"prior_v86_id":r["prior_v86_id"],
             "disposition":n["disposition"] if n else r["disposition"],"new_observation_id":n["id"] if n else None,
             "legal_replay_eligible":False}))
    require(len(overlay)==len({r["prior_v86_id"] for r in overlay})==1283,"inventory")
    n=len(rows);prior=v112["counts"]
    require(prior["total_bound_cues"]==638 and prior["remaining_unbound_cues"]==645 and prior["unresolved_profile_only_cues"]==523,"baseline")
    counts.update(original_cues_preserved=1283,new_bound_cues=n,total_bound_cues=638+n,remaining_unbound_cues=645-n,
        unresolved_profile_only_cues=523-n,new_sanction_branches=sum(len(r["observation"]["branches"]) for r in rows),
        corporate_custody_wording_branches=sum(len(r["observation"]["corporate_custody_wording_branch_indices"]) for r in rows),
        community_service_alternatives=sum(b["alternative_kind"]=="fine_or_community_service" for r in rows for b in r["observation"]["branches"]),
        confirmed_legal_defects=0,automatic_penalty_assignments=0,legal_replay_eligible=0)
    require((counts["new_bound_cues"],counts["new_sanction_branches"],counts["corporate_custody_wording_branches"],counts["community_service_alternatives"])==(12,40,19,2),"fixture totals")
    return counts,rows,overlay

def lean_text(c,rows):
    out=["namespace NestedActorTiersV113V114",
         "inductive Actor where | noncorporate | corporate | unqualified deriving DecidableEq",
         "inductive Repeat where | first | subsequent | unstated deriving DecidableEq",
         "inductive Alternative where | fineCustodyBoth | fineCommunity deriving DecidableEq",
         "structure Tier where","  actor : Actor","  repeatScope : Repeat","  lower : Option Nat","  upper : Nat","  custodyMonths : Option Nat","  alternative : Alternative",
         "def valid (t : Tier) : Bool := decide (0 < t.upper) && (match t.lower with | none => true | some x => decide (0 < x ∧ x ≤ t.upper)) && (match t.alternative, t.custodyMonths with | .fineCustodyBoth, some n => decide (0 < n) | .fineCommunity, none => true | _, _ => false)",
         "def corporateCustody (t : Tier) : Bool := t.actor == .corporate && t.custodyMonths.isSome",
         "def mayAssign (_ : Tier) : Bool := false",
         "theorem no_automatic_assignment (t : Tier) : mayAssign t = false := rfl",
         f"theorem inventory : ({c['total_bound_cues']} : Nat) + {c['remaining_unbound_cues']} = 1283 := by decide"]
    def opt(n):return "none" if n is None else f"(some {n})"
    items=[]
    for r in rows:
        for b in r["observation"]["branches"]:
            actor={None:"unqualified",ACTOR_NAMES[0]:"noncorporate",ACTOR_NAMES[1]:"corporate"}[b["actor_scope"]]
            repeat={None:"unstated",REPEAT_NAMES[0]:"first",REPEAT_NAMES[1]:"subsequent"}[b["repeat_scope"]]
            alt="fineCommunity" if b["alternative_kind"]=="fine_or_community_service" else "fineCustodyBoth"
            items.append(f"⟨.{actor}, .{repeat}, {opt(b['fine_lower_ringgit'])}, {b['fine_upper_ringgit']}, {opt(b['imprisonment_max_months'])}, .{alt}⟩")
    out.extend(["def tiers : List Tier := ["+", ".join(items)+"]",
                "theorem tier_count : tiers.length = 40 := by decide",
                "theorem valid_tiers : tiers.all valid = true := by decide",
                "theorem flagged_count : (tiers.filter corporateCustody).length = 19 := by decide",
                "end NestedActorTiersV113V114",""])
    return "\n".join(out)

class Tests(unittest.TestCase):
    def test_actor_pair(self):
        ls=["(a) where the person is not a body corporate, be liable to a fine not exceeding ten thousand ringgit or to imprisonment for a term not exceeding one year or to both; or",
            "(b) where the person is a body corporate, be liable to a fine not less than ten thousand ringgit and not exceeding fifty thousand ringgit or to imprisonment for a term not exceeding one year or to both."]
        x=parse_nested(ls,[0,1]);self.assertIsNotNone(x)
        self.assertEqual([(b["fine_lower_ringgit"],b["fine_upper_ringgit"],b["imprisonment_max_months"]) for b in x],EXPECTED["pair"])
        self.assertIsNone(parse_nested(ls[::-1],[0,1]))
        self.assertIsNone(parse_nested([ls[0],ls[1].replace("fifty thousand","five thousand")],[0,1]))
        self.assertIsNone(parse_nested(ls+[ls[1]],[0,1,2]))
    def test_nested(self):
        base="a fine not exceeding twenty thousand ringgit or to imprisonment for a term not exceeding one year or to both"
        ls=["(a) where the person is not a body corporate—","(i) for the first offence, be liable to "+base+"; and","(ii) for the second or subsequent offence, be liable to "+base+"; and",
            "(b) where the person is a body corporate—","(i) for the first offence, be liable to "+base+"; and","(ii) for the second or subsequent offence, be liable to "+base+"."]
        self.assertEqual(len(parse_nested(ls,list(range(6)))),4)
        bad=ls[:];bad[5]=bad[5].replace("second or subsequent","first")
        self.assertIsNone(parse_nested(bad,list(range(6))))
        bad=ls[:];bad[4]=bad[4].replace("; and","; or")
        self.assertIsNone(parse_nested(bad,list(range(6))))
    def test_community(self):
        s="a fine not exceeding five hundred ringgit or be ordered to perform community service pursuant to the Criminal Procedure Code or the Child Act 2001."
        self.assertIsNotNone(COMMUNITY.fullmatch(s))
        self.assertIsNone(COMMUNITY.fullmatch(s.replace("or be ordered","and be ordered")))
        self.assertIsNone(COMMUNITY.fullmatch(s+" Extra."))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    names=("v86","v93","v112")
    for k in names+("output","lean"):p.add_argument("--"+k,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.output,a.lean,*[getattr(a,k) for k in names])),"inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw={k:getattr(a,k).read_bytes() for k in names};d={k:json.loads(v) for k,v in raw.items()}
    for k,v in d.items():require(v["version"]=="v0."+k[1:] and v["corpus_revision"]==PIN and v["research_revision"]==rev,"baseline "+k)
    for k in names[:-1]:require(d["v112"]["input_hashes"][k]==sha256(raw[k]),"hash chain")
    c,rows,overlay=run(src,d);lean=lean_text(c,rows)
    report={"version":"v0.114","research_revision":rev,"corpus_revision":PIN,"input_hashes":{k:sha256(v) for k,v in raw.items()},
            "counts":c,"observations":rows,"cue_overlay":overlay,"lean_sha256":sha256(lean.encode()),
            "limits":"Literal alternatives only; no sentencing, actor eligibility, currentness, legal defect or legal applicability inference."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(lean)
    print(json.dumps({"counts":c,"report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
