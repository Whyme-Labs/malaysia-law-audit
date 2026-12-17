#!/usr/bin/env python3
"""Exact schedule-reference replacement overlay. Never a legal-status adjudicator."""
from __future__ import annotations
import argparse
import json
import re
import unittest
from datetime import date
from pathlib import Path
from reference_spans import ROOT,PIN,canonical,git,require,sha256
from reference_context_v30 import Sources
from dvns_audit_v47 import span
from aviation_continuity_v62 import MENTION,MANIFEST as AVIATION_MANIFEST

MANIFEST=ROOT/"formal/aviation-schedule-closure-v63.json"
def time_window(day,repeal,replacement):
    require(repeal<replacement,"event order")
    if day is None:return "unknown_date"
    if day<repeal:return "before_repeal"
    if day<replacement:return "between_recorded_events"
    return "on_or_after_replacement"

def typed_address(act,kind,index,item):
    require(kind in ("section","schedule") and bool(str(index)) and bool(str(item)),"address")
    return (str(act),kind,str(index),str(item))

def overlay(address,day,event):
    if tuple(address)!=tuple(event["old_address"]):return "outside_exact_scope"
    w=time_window(day,date.fromisoformat(event["repeal"]),date.fromisoformat(event["replacement"]))
    if w!="on_or_after_replacement":return w
    return "textual_replacement_catalogue_dated"

def first_schedule(lines):
    """Accept only the explicit bounded schedule heading, section marker and 1..n entries."""
    starts=[i for i,l in enumerate(lines) if l.strip()=="First Schedule"]
    require(len(starts)==1,"first schedule heading")
    start=starts[0]
    require(next(l.strip() for l in lines[start+1:] if l.strip())=="[Section 3]","schedule governing section")
    rows=[]
    for i in range(start+1,len(lines)):
        l=lines[i]
        if l.strip()=="Second Schedule":break
        stop=" Second Schedule" in l
        body=l.split(" Second Schedule",1)[0] if stop else l
        hit=re.match(r"^(\d+)\.\s+.+?\[Act (\d+)\]",body)
        if hit:rows.append({"item":int(hit[1]),"act":int(hit[2]),"line":i+1})
        if stop:break
    require(rows and [x["item"] for x in rows]==list(range(1,len(rows)+1)),"schedule sequence")
    return rows

def verify(sources,m,report):
    require(m["version"]=="v0.63" and m["corpus_revision"]==PIN,"manifest pin")
    require(report["version"]=="v0.62" and report["corpus_revision"]==PIN and report["research_revision"]==git(ROOT,"rev-parse","HEAD"),"v62 input pin")
    old=m["old"];new=m["replacement"];ins=m["insertion"]
    require(m["principal_act"]=="712" and m["schedule"]==1 and m["governing_section"]=="3","schedule identity")
    lines,blob,_=sources.get(old["source_path"])
    require(blob==old["source_blob"] and lines[0].startswith("# Section 67."),"source blob/heading")
    require(sources.get(str(Path(old["source_path"]).parent/"README.md"))[1]==old["readme_blob"],"old metadata blob")
    items=first_schedule(lines)
    require([x["act"] for x in items]==old["act_ids"]==[588,610,144,771],"old schedule acts")
    item=items[-1]
    require(item=={"item":4,"act":771,"line":old["source_line"]},"old typed anchor")
    il,ib,_=sources.get(ins["path"])
    require(ib==ins["blob"] and sources.get(str(Path(ins["path"]).parent/"README.md"))[1]==ins["readme_blob"],"insertion blobs")
    text="\n".join(il)
    require("First Schedule to the Competition Act 2010 [Act 712]" in text and "inserting after paragraph 3" in text,"insertion scope")
    require("4. Malaysian Aviation Commission Act 2015 [Act 771]" in text,"insertion target")
    require(new["operation"]=="replace_entire_first_schedule" and new["amendment"]=="A1800" and new["section"]=="33" and new["new_item"]=="d","replacement identity")
    require(new["reviewed_pages"]==[3,5,29] and old["reviewed_page"]==49,"manual page evidence")
    require(new["effective_evidence"]=="official_catalogue_and_secondary_corroboration" and new["notification_image_verified"] is False,"date evidence overclaim")
    require(new["act_ids"]==[588,610,144,788,501,741],"new schedule inventory")
    require(m["final_pre_replacement_text_verified"] is False and m["automatic_rewrite_allowed"] is False and m["legal_effect"]=="unresolved","legal boundary")
    av=json.loads(AVIATION_MANIFEST.read_bytes())
    require(av["repeal"]["act"]==m["repeal"]["act"]=="856" and av["repeal"]["effective"]==m["repeal"]["effective"],"repeal manifest drift")
    require(new["effective"]=="2026-12-01" and new["notification"]=="P.U. (B) 490/2026","date identity")
    allrows=report["observations"]
    prior=report["preserved_v50_ids"]
    require(len(allrows)==len({x["id"] for x in allrows})==59 and len(prior)==len(set(prior))==618,"preservation denominators")
    for row in allrows:
        require(row["id"]==sha256(canonical({k:v for k,v in row.items() if k!="id"})),"v62 observation integrity")
    require(all(x["legal_replay_eligible"] is False for x in allrows),"prior legal promotion")
    hits=[r for r in allrows if r["source_path"]==old["source_path"] and r["line"]==item["line"] and r["mention_kind"]=="statutory_act"]
    require(len(hits)==1 and hits[0]["source_blob"]==blob and hits[0]["metadata"]["date"]==old["snapshot_date"],"old v62 anchor")
    inserted=[r for r in allrows if r["source_path"]==ins["path"] and r["mention_kind"]=="statutory_act"]
    require(len(inserted)==1 and inserted[0]["source_blob"]==ib,"insertion v62 anchor")
    h=next(x for x in MENTION.finditer(lines[item["line"]-1]) if x["title"])
    require(hits[0]["span"]==span(lines[item["line"]-1],h.start(),h.end()),"old literal span")
    oldaddr=typed_address(712,"schedule",1,4)
    newaddr=typed_address(712,"schedule",1,"d")
    event={"old_address":list(oldaddr),"new_address":list(newaddr),"repeal":m["repeal"]["effective"],"replacement":new["effective"]}
    elapsed=(date.fromisoformat(new["effective"])-date.fromisoformat(event["repeal"])).days
    require(elapsed==487,"elapsed days")
    event.update({"old_observation_id":hits[0]["id"],"insertion_observation_id":inserted[0]["id"],
        "old_act":771,"new_act":788,"source_file_heading_address":list(typed_address(712,"section",67,"whole")),
        "elapsed_calendar_days_between_events":elapsed,"elapsed_days_are_legal_gap":False,
        "commencement_evidence":new["effective_evidence"],"legal_effect":"unresolved","legal_replay_eligible":False})
    event["id"]=sha256(canonical(event))
    return event,[r["id"] for r in allrows],prior

def lean_text():
    return """-- Witnesses about the recorded schedule inventories and event order, not legal validity.
namespace AviationScheduleClosureV63
inductive Address where
  | sectionAddress (act sectionNumber : Nat)
  | scheduleItem (act schedule : Nat) (item : String)
  deriving DecidableEq
inductive Window where | before | between | after deriving DecidableEq
def window (d : Nat) : Window :=
  if d < 20250801 then .before else if d < 20261201 then .between else .after
def oldActs : List Nat := [588,610,144,771]
def newActs : List Nat := [588,610,144,788,501,741]
theorem source_heading_not_schedule :
  Address.sectionAddress 712 67 ≠ Address.scheduleItem 712 1 "4" := by decide
theorem old_reference_present : 771 ∈ oldActs := by decide
theorem replacement_removes_old_reference : 771 ∉ newActs := by decide
theorem replacement_contains_successor : 788 ∈ newActs := by decide
theorem old_schedule_before_repeal : window 20241101 = .before := by decide
theorem repeal_boundary : window 20250801 = .between := by decide
theorem before_replacement : window 20261130 = .between := by decide
theorem replacement_boundary : window 20261201 = .after := by decide
theorem after_replacement : window 20261211 = .after := by decide
theorem exact_address_not_section :
  Address.scheduleItem 712 1 "d" ≠ Address.sectionAddress 712 33 := by decide
end AviationScheduleClosureV63
"""

class Tests(unittest.TestCase):
    def test_boundaries(self):
        r=date(2025,8,1);c=date(2026,12,1)
        for d,expected in [(None,"unknown_date"),(date(2024,11,1),"before_repeal"),(r,"between_recorded_events"),(date(2026,11,30),"between_recorded_events"),(c,"on_or_after_replacement"),(date(2026,12,11),"on_or_after_replacement")]:
            self.assertEqual(time_window(d,r,c),expected)
    def test_exact_scope(self):
        event={"old_address":["712","schedule","1","4"],"repeal":"2025-08-01","replacement":"2026-12-01"}
        d=date(2026,12,11)
        self.assertEqual(overlay(typed_address(712,"schedule",1,4),d,event),"textual_replacement_catalogue_dated")
        for a in [typed_address(712,"section",67,"whole"),typed_address(712,"schedule",2,4),typed_address(599,"schedule",1,4),typed_address(712,"schedule",1,3)]:
            self.assertEqual(overlay(a,d,event),"outside_exact_scope")
    def test_schedule_bounds(self):
        self.assertEqual(first_schedule(["# Section 67.","First Schedule","[Section 3]","1. X [Act 1]","2. Y [Act 2]. Second Schedule","3. Z [Act 3]"]),[{"item":1,"act":1,"line":4},{"item":2,"act":2,"line":5}])
        self.assertRaises(Exception,first_schedule,["# Section 67.","1. X [Act 1]"])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus",nargs="?",type=Path);p.add_argument("--aviation",type=Path)
    p.add_argument("--output",type=Path);p.add_argument("--lean",type=Path);p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.aviation,a.output,a.lean)),"missing inputs")
    sources=Sources(a.corpus);raw=a.aviation.read_bytes();mr=MANIFEST.read_bytes()
    m=json.loads(mr);event,ids,prior=verify(sources,m,json.loads(raw))
    checkpoints=[date(2024,11,1),date(2025,7,31),date(2025,8,1),date(2026,11,30),date(2026,12,1),date(2026,12,11)]
    rows=[{"date":d.isoformat(),"evidence_state":overlay(event["old_address"],d,event)} for d in checkpoints]
    out={"version":"v0.63","corpus_revision":PIN,"research_revision":git(ROOT,"rev-parse","HEAD"),"input_hashes":{"v62":sha256(raw),"manifest":sha256(mr)},
         "counts":{"preserved_aviation_observations":len(ids),"preserved_earlier_repeal_observations":len(prior),"exact_schedule_replacements":1,"linked_source_observations":2,"date_checkpoints":len(rows),"lean_witnesses":10,"confirmed_legal_defects":0,"legal_replay_eligible":0},
         "preserved_v62_ids":ids,"preserved_v50_ids":prior,"event":event,"checkpoints":rows}
    paths=[a.output.resolve(),a.lean.resolve()]
    require(len(set(paths))==2 and all(not x.exists() and x!=sources.root and sources.root not in x.parents for x in paths),"unsafe output")
    with paths[0].open("x",encoding="utf-8") as f:json.dump(out,f,indent=2);f.write("\n")
    with paths[1].open("x",encoding="utf-8") as f:f.write(lean_text())
    print(json.dumps({"counts":out["counts"],"event":event,"checkpoints":rows,"report_sha256":sha256(paths[0].read_bytes())},indent=2))
if __name__=="__main__":main()
