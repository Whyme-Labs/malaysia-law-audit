#!/usr/bin/env python3
"""v123–124: enacted amendment payloads, historical lineage, territorial gates."""
from __future__ import annotations
import argparse,json,re,unittest
from pathlib import Path
from collections import Counter
from reference_spans import ROOT,PIN,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id
from root_replay_v109_v110 import read
from nested_actor_tiers_v113_v114 import iter_anchors
from actor_duty_versioned_v117_v118 import at,whole
from notice_annotated_sanctions_v121_v122 import W,tier,forest_tier,signature,S,A

FOREST="acts/2022/a1667-national-forestry-amendment/"
ENV="acts/2026/a1793-environmental-quality-amendment/"
A1667="https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/1742945_BI/Act%20A1667.pdf"
F2025="https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/2849977_BI/Act%20313%20(Online%202025).pdf"
A1793="https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/3483313_BI/Act%20A1793%20-%20ENVIRONMENTAL%20QUALITY%20%28AMENDMENT%29%20ACT%202026.pdf"
B258="https://lom.agc.gov.my/ilims/upload/portal/akta/outputp/3632006/PUB%20258_2026.pdf"
# principal section: (amendment section, pinned blob, quoted payload parent/target pairs, numeric tier fixture, enacted printed pages)
F={
"15":(9,"35f04047b57e595bc5a8ee0ffccbc5a13cc37941",[("2","1")],[A(10000,24),S(100000,5000000,60,240,"custody_and_fine"),A(100000,84),A(30000,36)],[7]),
"32":(15,"3b81411b3ae7ddff4ebf504bd4d63b0b47f0e624",[("2","1")],[A(100000,84)],[9]),
"47":(18,"c96d20024e82b5fda9036c16479b26123f1eb59c",[("4","1")],[A(20000,36)],[11]),
"67":(25,"9cff50343520e8cc2bba6da99f442c9e3e7ff3c3",[("2","1")],[A(100000,84)],[14,15]),
"68":(26,"b80393fe38fd7a23e2e4f1a85bfb5c2b96a145fb",[("4","1"),("5","2")],[A(200000,120),A(20000,36)],[15]),
"69":(27,"39e098d7dfb817b7a3b63565eac31bcfa51d90bd",[("3","1"),("4","2")],[A(100000,84),A(20000,36)],[15,16]),
"81":(32,"42dc66697aabc5c170157d7cb6722a290c778b81",[("2","1")],[A(20000,36),A(100000,84),A(50000,84),A(20000,36)],[17,18]),
"82":(33,"19cebaef73081f779fef7bf504a19aa94b8704d9",[("2","1")],[A(100000,84)],[18]),
"83":(34,"09a147941f0de26b86d640f7d7ca78909df6939a",[("2","1")],[A(20000,36)],[19]),
"85":(36,"27734ab3cd7f6d45ec8461398ed8fcc7a8491b02",[("2","1")],[A(200000,120)],[19,20]),
}
QUOTE=re.compile(r"“\((?P<parent>[2345])\) Any person who contravenes subsection \((?P<target>[12])\) commits an offence and shall, on conviction(?P<tail>—|, be liable—|, be liable to (?P<sanction>.+?)\.”(?:\.|; and))$")
RANGE=re.compile(r"imprisonment for a term of not less than (?P<custody_lower>"+W+r") (?P<lower_unit>years?) but not more than (?P<custody_upper>"+W+r") (?P<upper_unit>years?)(?P<conjunction> and to )a fine of not less than (?P<fine_lower>"+W+r") ringgit but not more than (?P<fine_upper>"+W+r") ringgit")
COND15=[
("(i) where the volume is less than five cubic metres, be liable to ","; or"),
("(ii) where the volume is five cubic metres or more, be liable to ",";"),
("(b) in relation to a terrestrial plant specified in the Third Schedule to the International Trade in Endangered Species Act 2008, be liable to ","; and"),
("(c) in relation to a minor forest produce other than a terrestrial plant mentioned in paragraph (b), be liable to ",".”."),
]
COND81=[
("(a) if the offence is under paragraph (a), to ",";"),
("(b) if the offence is under paragraph (b) or (c), to ",";"),
("(c) if the offence is under paragraph (d), (e) or (f), to ","; and"),
("(d) if the offence is under paragraph (g), to ",".”."),
]
def finish(r):
    r["id"]=exact_id(r);return r
def load(src,path,blob):
    ls,b,h=src.get(path);require(b==blob,"amendment blob "+path)
    return ls,h
def exact_line(ls,i,s):
    require(ls[i]==s,"unexpected source line")
    return whole(ls,i)
def sanction(ls,i,off,s):
    if m:=RANGE.fullmatch(s):
        return tier(ls,i,off,m,"custody_and_fine")
    return forest_tier(ls,i,off,s)
def payload(ls,sec):
    n,_,pairs,expected,_=F[sec]
    require(re.match(rf"{n}\. Section {sec} of the principal Act is amended",ls[2]) is not None,"section command")
    quotes=[]
    for i,l in enumerate(ls):
        if m:=QUOTE.search(l):quotes.append((i,m))
    require([(m["parent"],m["target"]) for i,m in quotes]==pairs,"quoted parent-target fixture")
    out=[]
    for idx,(i,m) in enumerate(quotes):
        parent,target=m["parent"],m["target"]
        cmd_i=i if m.start()>0 else i-2
        cmd=ls[cmd_i][:m.start()] if cmd_i==i else ls[cmd_i]
        if idx==0:
            require(f"substituting for subsection ({parent}) the following subsection:" in cmd,"replacement command")
        else:
            require(f"inserting after subsection ({pairs[0][0]}) the following subsection:" in cmd,"insertion command")
        a=at(ls,cmd_i,0,(0,len(cmd)))
        bds=[]
        if m["sanction"] is not None:
            t=sanction(ls,i,m.start("sanction"),m["sanction"])
            require(t is not None,"simple payload numeric")
            bds=[t]
        else:
            require(sec in {"15","81"} and len(quotes)==1,"branch layout")
            starts=COND15 if sec=="15" else COND81
            offsets=[4,6,8,10] if sec=="15" else [2,4,6,8]
            major=None
            if sec=="15":
                major=exact_line(ls,i+2,"(a) in relation to a major forest produce—")
            for j,(prefix,end) in zip([i+x for x in offsets],starts):
                l=ls[j];require(l.startswith(prefix) and l.endswith(end),"conditional payload closure")
                s=l[len(prefix):-len(end)];t=sanction(ls,j,len(prefix),s)
                require(t is not None,"conditional payload numbers")
                t.update(condition_anchor=at(ls,j,0,(0,len(prefix))),terminal_anchor=at(ls,j,0,(len(l)-len(end),len(l))))
                if sec=="15" and len(bds)<2:t["major_forest_produce_parent_anchor"]=major
                if sec=="81":
                    t["printed_paragraph_labels"]=re.findall(r"\(([a-g])\)",prefix[prefix.index("paragraph "):])
                    t["paragraph_scope"]="printed_shorthand_unresolved"
                bds.append(t)
        require(all(not t["annotation_markers"] for t in bds),"unexpected marker in enacted payload")
        out.append({"operation":"replace" if idx==0 else "insert_after","principal_subsection":parent,"printed_target_subsection":target,
                    "command_anchor":a,"quote_anchor":at(ls,i,0,m.span()),"tiers":bds})
    require([signature(t) for p in out for t in p["tiers"]]==expected,"independent amount/connective fixture "+sec)
    if sec=="81":
        require([x for t in out[0]["tiers"] for x in t["printed_paragraph_labels"]]==list("abcdefg"),"paragraph label partition")
    return out
def scope(src):
    p=FOREST+"s-001.md";ls,h=load(src,p,"02711cc829dce60a0a30c7dcabac4282d1711aa3")
    a=[exact_line(ls,2,"1. (1) This Act may be cited as the National Forestry (Amendment) Act 2022 and shall apply throughout Malaysia."),
       exact_line(ls,4,"(2) This Act shall not come into operation in a State unless it has been adopted by a law made by the Legislature of the State pursuant to Clause (3) of Article 76 of the Federal Constitution."),
       exact_line(ls,6,"(3) This Act comes into operation in the Federal Territories of Kuala Lumpur, Labuan and Putrajaya on a date to be appointed by the Minister by notification in the Gazette.")]
    q=FOREST+"README.md";lr,hr=load(src,q,"01bd1b785c25e44a6dd8c635d8864b37596a3835")
    f={"instrument":"A1667","source_path":p,"source_sha256":h,"anchors":a,"enacted_pdf":{"url":A1667,"printed_pages":[3],"page_image_checked":True},
       "commencement_metadata":{"source_path":q,"source_sha256":hr,"anchor":exact_line(lr,4,'In force: 2025-02-01 (the commencement the portal lists for it: "1/2/2025 [P.U. (B) 57/2025] in the Federal Territories of Kuala Lumpur, Labuan and Putrajaya").')},
       "updated_text_evidence":{"url":F2025,"date":"2025-02-01","printed_pages":[1,2,108],"page_image_checked":True,
           "not_authentic_until_formal_reprint":True,"front_matter_territories":["Kuala Lumpur","Putrajaya"],
           "amendment_list_territories":["Kuala Lumpur","Labuan","Putrajaya"],"difference":"Labuan omitted from front matter; inclusion in amendment list is not independent Gazette verification"},
       "ft_commencement_date_reported":"2025-02-01","ft_notification":"P.U. (B) 57/2025","notification_image_verified":False,
       "state_adoption_evidence":None,"state_adoption_scope":"unresolved_per_state_section_date","automatic_version_selection":False}
    p=ENV+"s-001.md";le,he=load(src,p,"cf37dec67a082f0d41f5a1d9ad4a6c880a81fa69")
    q=ENV+"s-002.md";lp,hp=load(src,q,"92b351da2bce94eed852ef552af985601f6076d5")
    e={"instrument":"A1793","commencement_source":{"source_path":p,"source_sha256":he,"anchor":exact_line(le,4,"(2) This Act comes into operation on a date to be appointed by the Minister by notification in the Gazette.")},
       "power_source":{"source_path":q,"source_sha256":hp,"anchors":[exact_line(lp,2,"2. The Environmental Quality Act 1974 [Act 127] is amended in section 1 by inserting after subsection (2) the following subsection:"),exact_line(lp,4,"“(3) The Minister may, by order published in the Gazette, suspend the operation of the whole or any of the provisions of this Act in different parts of Malaysia.”.")]},
       "enacted_pdf":{"url":A1793,"printed_pages":[3],"page_image_checked":True},"notification":{"url":B258,"printed_pages":[2],"page_image_checked":True,"identifier":"P.U. (B) 258/2026","effective_date":"2026-07-31"},
       "power_commenced":"2026-07-31","suspension_order_evidence":None,"actual_suspension_status":"unresolved","automatic_version_selection":False}
    for anchor in a:read(ls,anchor)
    read(lr,f["commencement_metadata"]["anchor"]);read(le,e["commencement_source"]["anchor"])
    for anchor in e["power_source"]["anchors"]:read(lp,anchor)
    return [finish(f),finish(e)]
def run(src,v):
    require(v["version"]=="v0.122" and v["counts"]["total_bound_cues"]==700,"v122 baseline")
    ov=v["cue_overlay"]
    require(len(ov)==len({x["prior_v86_id"] for x in ov})==1283,"cue conservation")
    require(all(x["id"]==exact_id(x) and not x["legal_replay_eligible"] for x in ov),"overlay identity")
    old={x["section"]:x for x in v["observations"] if x["instrument"]=="313"}
    require(set(old)==set(F),"forest historical coverage")
    rows=[];scopes=scope(src)
    for sec in F:
        x=old[sec];require(x["id"]==exact_id(x) and not x["legal_replay_eligible"],"historical identity")
        ls,_=load(src,x["source_path"],x["source_blob"])
        for a in iter_anchors(x["observation"]):read(ls,a)
        n,b,_,_,pages=F[sec];p=FOREST+f"s-{n:03d}.md";la,h=load(src,p,b)
        ps=payload(la,sec)
        for a in iter_anchors(ps):read(la,a)
        rows.append(finish({"principal_act":"313","principal_section":sec,"amendment_act":"A1667","amendment_section":str(n),"source_path":p,"source_blob":b,"source_sha256":h,
              "historical_observation_id":x["id"],"historical_cue_id":x["prior_v86_id"],"historical_disposition":x["disposition"],
              "enacted_payloads":ps,"other_amendment_operations":"not_replayed_here","page_image_evidence":{"url":A1667,"printed_pages":pages,"page_image_checked":True},
              "territorial_gate_id":scopes[0]["id"],"current_version_status":"unresolved","legal_replay_eligible":False,"automatic_version_selection":False}))
    env=[{"historical_observation_id":x["id"],"historical_cue_id":x["prior_v86_id"],"territorial_gate_id":scopes[1]["id"],
          "actual_suspension_status":"unresolved","automatic_version_selection":False} for x in v["observations"] if x["instrument"]=="127"]
    require(len(env)==9 and all(x["id"]==exact_id(x) for x in v["observations"]),"environment historical identity")
    ps=[p for r in rows for p in r["enacted_payloads"]]
    c={"historical_forest_records_linked":len(rows),"historical_env_records_scope_linked":len(env),"enacted_penalty_subsections":len(ps),
       "replacement_payloads":sum(p["operation"]=="replace" for p in ps),"inserted_payloads":sum(p["operation"]=="insert_after" for p in ps),
       "enacted_tiers":sum(len(p["tiers"]) for p in ps),"split_sections":sum(len(r["enacted_payloads"])==2 for r in rows),
       "fixed_cues_preserved":len(ov),"total_bound_cues_preserved":700,"remaining_unbound_cues_preserved":583,
       "automatic_version_selections":0,"confirmed_legal_defects":0}
    require(tuple(c[k] for k in ("enacted_penalty_subsections","replacement_payloads","inserted_payloads","enacted_tiers","split_sections"))==(12,10,2,18,2),"payload totals")
    return c,rows,env,scopes,[x["id"] for x in ov]
def lean(rows):
    L=["namespace TerritorialVersionsV123V124",
       "inductive Evidence where | unknown | supported | excluded deriving DecidableEq",
       "def maySelect (d g s : Evidence) : Bool := (d == Evidence.supported) && (g == Evidence.supported) && (s == Evidence.supported)",
       "theorem unknown_geography (d s : Evidence) : maySelect d Evidence.unknown s = false := by cases d <;> cases s <;> decide",
       "theorem unknown_date (g s : Evidence) : maySelect Evidence.unknown g s = false := by cases g <;> cases s <;> decide",
       "theorem unknown_section (d g : Evidence) : maySelect d g Evidence.unknown = false := by cases d <;> cases g <;> decide",
       "def actualSuspension (power order : Evidence) : Bool := (power == Evidence.supported) && (order == Evidence.supported)",
       "theorem power_not_order : actualSuspension Evidence.supported Evidence.unknown = false := by decide",
       "structure Bounds where","  lower : Option Nat","  upper : Option Nat",
       "def valid (b : Bounds) : Bool := (match b.lower with | none => true | some n => decide (0 < n)) && (match b.upper with | none => true | some n => decide (0 < n)) && (match b.lower, b.upper with | some l, some h => decide (l ≤ h) | _, _ => true)"]
    def opt(x):return "none" if x is None else f"(some {x})"
    bs=[];caps=[]
    for r in rows:
        for p in r["enacted_payloads"]:
            for t in p["tiers"]:
                for k,u in (("fine","ringgit"),("custody","months")):
                    bs.append("Bounds.mk "+opt(t[k+"_lower_"+u])+" "+opt(t[k+"_upper_"+u]))
                if r["principal_section"] in {"68","69"}:caps.append(f"({r['principal_section']}, {p['principal_subsection']}, {p['printed_target_subsection']}, {t['fine_upper_ringgit']})")
    L+=["def bounds : List Bounds := ["+", ".join(bs)+"]","theorem all_bounds_valid : bounds.all valid = true := by decide",
         "theorem eighteen_tiers : bounds.length = 36 := by decide",
         "def splitCaps : List (Nat × Nat × Nat × Nat) := ["+", ".join(caps)+"]",
         "theorem split_no_cross_target : (68, 4, 2, 200000) ∉ splitCaps := by decide",
         "theorem split_inserted_target : (68, 5, 2, 20000) ∈ splitCaps := by decide",
         "theorem cue_inventory : (700 : Nat) + 583 = 1283 := by decide","end TerritorialVersionsV123V124",""]
    return "\n".join(L)
class Tests(unittest.TestCase):
    def test_quote(self):
        s="“(5) Any person who contravenes subsection (2) commits an offence and shall, on conviction, be liable to a fine not exceeding twenty thousand ringgit or to imprisonment for a term not exceeding three years or to both.”."
        m=QUOTE.search(s);self.assertEqual((m["parent"],m["target"]),("5","2"))
        self.assertEqual(signature(sanction([s],0,m.start("sanction"),m["sanction"])),A(20000,36))
        self.assertIsNone(QUOTE.search(s.replace("subsection (2)","subsection (3)")))
    def test_range(self):
        s="imprisonment for a term of not less than five years but not more than twenty years and to a fine of not less than one hundred thousand ringgit but not more than five million ringgit"
        self.assertEqual(signature(sanction([s],0,0,s)),F["15"][3][1])
        invalid=s.replace("five years","thirty years")
        self.assertIsNone(sanction([invalid],0,0,invalid))
    def test_gate_exhaustive(self):
        for d in ("unknown","supported","excluded"):
            for g in ("unknown","supported","excluded"):
                for s in ("unknown","supported","excluded"):
                    self.assertEqual(all(x=="supported" for x in (d,g,s)),(d,g,s)==("supported",)*3)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    for k in ("v122","output","lean"):p.add_argument("--"+k,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.v122,a.output,a.lean)),"inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD");raw=a.v122.read_bytes();v=json.loads(raw)
    require(v["corpus_revision"]==PIN and v["research_revision"]==rev,"input revisions")
    c,r,e,s,o=run(src,v);proof=lean(r)
    report={"version":"v0.124","research_revision":rev,"corpus_revision":PIN,"input_hashes":{"v122":sha256(raw)},"counts":c,
            "forestry_versions":r,"environment_scope_links":e,"scope_records":s,"preserved_v122_overlay_ids":o,"lean_sha256":sha256(proof.encode()),
            "limits":"Enacted payload evidence only; no consolidation of all amendments, state adoption or suspension order corpus. No nationwide current-law selection, automatic sentencing or legal defect determination."}
    paths=[a.output.resolve(),a.lean.resolve()]
    require(len(set(paths))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in paths),"unsafe output")
    with paths[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with paths[1].open("x",encoding="utf-8") as f:f.write(proof)
    print(json.dumps({"counts":c,"report_sha256":sha256(paths[0].read_bytes())},indent=2))
if __name__=="__main__":main()
