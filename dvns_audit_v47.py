#!/usr/bin/env python3
"""DVNS-inspired lexical audit, exact-source witnesses and blind review sample.

Independent implementation for the pinned Malaysian corpus. No legal effect,
current-law validity, nationwide coverage or defect-prevalence inference.
"""
from __future__ import annotations
import argparse
import json
import re
import unittest
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from amendment_audit import parse_file
from reference_context import embedded_context
from reference_context_v30 import Sources
from reference_spans import ROOT, PIN, canonical, git, require, sha256

ACT_FOLDER=re.compile(r"^acts/\d{4}/(?P<id>\d+|a\d+)-[^/]+$",re.I)
TITLE=re.compile(r"^#\s+(.+?)\s+\[Act\s+(\d+)\]\s*$",re.I)
HEAD=re.compile(r"^#\s+Section\s+(\d+[a-z]*)(?:[.\s]|$)",re.I)
BODY=re.compile(r"^\s*(\d+[a-z]*)\.\s*(.*)$",re.I)
TOMB=re.compile(r"^\((?:Deleted|Repealed|Revoked|Omitted)(?:\s+by\s+[^)]+)?\)\.?\s*$",re.I)
NOTE=re.compile(r"^\s*(?:\*{0,2}(?:Note|Nota)\s*[:—–-]|\[(?:Editorial|Editor's|Editor’s|Note)\b)",re.I)
CUE=re.compile(r"\b(?:sections?|subsections?|articles?|paragraphs?)\s+\d+",re.I)
ITEM=r"\d+[a-z]*(?:\([a-z0-9]+\))*"
ITEMS=ITEM+r"(?:\s*(?:,\s*(?:and\s+|or\s+)?|\s+and\s+|\s+or\s+)"+ITEM+r")*"
NAMED=re.compile(r"\b(?P<kind>subsections?|sections?)\s+(?P<items>"+ITEMS+
    r")\s+of\s+(?:the\s+)?(?:(?:Act\s+(?P<number>\d+)\b)|"
    r"(?P<title>[^\n,;:\[\]“”]{1,140}?\bAct\s+\d{4})(?:\s*\[Act\s+(?P<explicit>\d+)\])?)",re.I)
SPLIT_ITEM=re.compile(r"(?P<section>\d+[a-z]*)(?P<suffix>(?:\([a-z0-9]+\))*)",re.I)
MONTHS={name.casefold():i for i,names in enumerate((
    (),("January","Januari"),("February","Februari"),("March","Mac"),("April",),
    ("May","Mei"),("June","Jun"),("July","Julai"),("August","Ogos"),
    ("September",),("October","Oktober"),("November",),("December","Disember")))
    for name in names}
DATE=re.compile(r"(?<![\w./-])(?P<day>\d{1,2})[ \t]+(?P<month>"+
    "|".join(sorted(MONTHS,key=lambda x:(-len(x),x)))+
    r")[ \t]+(?P<year>[12]\d{3})(?![\w./-])",re.I)
DEADLINE=re.compile(r"(?:\bnot later than|\bon or before|\btidak lewat daripada|\bpada atau sebelum)\s*$",re.I)
WORD=re.compile(r"\b[^\W\d_]+(?:[-'’][^\W\d_]+)*\b",re.UNICODE)
ONE=set("the of to and or in by for under any yang dan atau bagi kepada oleh".split())
PAIR={tuple(x.split()) for x in (
    "of the","in the","to the","by the","under the","and the","of this",
    "as the","for the","to any","in any","yang tersebut","oleh yang",
    "kepada yang","di bawah","bagi maksud")}
SEED="dvns-inspired-review-v47-2026-12-11"

def norm(x):
    return " ".join(x.split()).casefold()

def source_class(folder):
    if folder=="constitution": return "constitution"
    name=folder.rsplit("/",1)[-1]
    if re.match(r"^a\d+-",name,re.I): return "amendment_designated"
    if re.match(r"^\d+-finance(?:-|$)",name,re.I): return "finance_designated"
    return "principal"

def inventory(sources):
    folders=set(); files=[]; acts=defaultdict(set); sections=defaultdict(lambda:defaultdict(list)); titles=defaultdict(set)
    for path in sorted(sources.blobs):
        folder,_,name=path.rpartition("/")
        m=ACT_FOLDER.fullmatch(folder)
        if not m and folder!="constitution":continue
        folders.add(folder)
        k=source_class(folder)
        if m and m["id"].isdigit():
            act=str(int(m["id"])); acts[act].add(folder)
            if name=="README.md":
                lines,_,_=sources.get(path)
                h=TITLE.fullmatch(lines[0]) if lines else None
                if h and str(int(h[2]))==act:titles[norm(h[1])].add((act,folder))
            if name.startswith(("s-","sec-")) and parse_file(name):
                sections[act][parse_file(name)].append(path)
        if parse_file(name) and (name.startswith("art-") if k=="constitution" else name.startswith(("s-","sec-"))):
            files.append((path,folder,k))
    return folders,files,acts,sections,titles

def valid_date(d,m,y):
    if not 1<=m<=12 or y<1 or d<1:return False
    leap=y%4==0 and (y%100!=0 or y%400==0)
    days=29 if m==2 and leap else 28 if m==2 else 30 if m in (4,6,9,11) else 31
    return d<=days

def date_oracle(d,m,y):
    try:date(y,m,d);return True
    except ValueError:return False

def span(line,a,b):
    require(0<=a<b<=len(line),"invalid token span")
    result={"codepoints":[a,b],"utf8_bytes":[len(line[:a].encode()),len(line[:b].encode())]}
    raw=line.encode()
    require(raw[result["utf8_bytes"][0]:result["utf8_bytes"][1]]==line[a:b].encode(),"byte span mismatch")
    return result

def line_items(line):
    """Return lexical observations only. No document header or context inference."""
    for m in DATE.finditer(line):
        d,mo,y=int(m["day"]),MONTHS[m["month"].casefold()],int(m["year"])
        v=valid_date(d,mo,y)
        require(v==date_oracle(d,mo,y),"calendar oracle disagreement")
        if not v:
            yield ("invalid_calendar_date",m.start(),m.end(),{"day":d,"month":mo,"year":y})
        if DEADLINE.search(line[:m.start()]):
            yield ("deadline_cue",m.start(),m.end(),{"day":d,"month":mo,"year":y,"calendar_valid":v,
                "chronology":"publication_date_not_independently_verified"})
    words=list(WORD.finditer(line))
    for i in range(len(words)):
        for n in (1,2):
            if i+2*n>len(words):continue
            group=words[i:i+2*n]
            if not all(line[a.end():b.start()].isspace() for a,b in zip(group,group[1:])):continue
            left=tuple(x.group().casefold() for x in group[:n])
            right=tuple(x.group().casefold() for x in group[n:])
            if left!=right or (left[0] not in ONE if n==1 else left not in PAIR):continue
            yield ("repeated_word" if n==1 else "repeated_pair",group[0].start(),group[-1].end(),
                   {"left":list(left),"right":list(right)})

def source_context(lines,kind):
    # Editorial or quoted context is never promoted to operative legal text.
    flags=embedded_context(lines)
    note=False
    for i,line in enumerate(lines):
        if i==0 and line.startswith("#"):flags[i]="editorial_heading"
        if NOTE.search(line):note=True
        if note:flags[i]="editorial_note_or_following"
        if kind in ("amendment_designated","finance_designated") and i>0:
            flags.setdefault(i,"amending_instrument_context")
    return flags

def resolve_name(m,acts,titles):
    explicit=m["number"] or m["explicit"]
    number=str(int(explicit)) if explicit else None
    if m["title"]:
        hits=titles.get(norm(m["title"]),set())
        if len(hits)!=1:return None,"title_missing_or_ambiguous"
        act,folder=next(iter(hits))
        if number and number!=act:return None,"title_number_disagree"
        if acts.get(act)!= {folder}:return None,"instrument_ambiguous"
        return (act,folder),"exact_title"
    folders=acts.get(number,set())
    if len(folders)!=1:return None,"instrument_missing_or_ambiguous"
    folder=next(iter(folders))
    # Direct Act-number citation still requires a consistent principal title.
    if not any((number,folder) in entries for entries in titles.values()):
        return None,"number_title_unconfirmed"
    return (number,folder),"explicit_act_number"

def target_observation(sources,sections,act,ident):
    inv=sections.get(act,{})
    if not inv:return {"state":"target_inventory_unparsed","files":[],"inventory_size":0}
    paths=sorted(inv.get(ident,[]))
    out={"files":[sources.evidence(p) for p in paths],"inventory_size":len(inv)}
    if not paths:return {**out,"state":"target_missing_from_snapshot"}
    if len(paths)!=1:return {**out,"state":"target_ambiguous"}
    p=paths[0]; lines,_,_=sources.get(p)
    h=HEAD.match(lines[0]) if lines else None
    if not h or h[1].upper()!=ident:return {**out,"state":"target_heading_unconfirmed"}
    first=next(((i+1,l) for i,l in enumerate(lines[1:],1) if l.strip()),None)
    if first is None:return {**out,"state":"target_empty"}
    n,l=first; b=BODY.fullmatch(l)
    if not b or b[1].upper()!=ident:return {**out,"state":"target_body_label_unconfirmed"}
    # A whole-section tombstone requires a standalone body marker, not a nested
    # deleted subsection or the words "deleted" in a quotation.
    if TOMB.fullmatch(b[2]) and all(not x.strip() for x in lines[n:]):
        return {**out,"state":"target_deleted_marker","marker":sources.evidence(p,n)}
    return {**out,"state":"target_label_observed"}

def make_row(meta,line,a,b,kind,payload):
    record={**meta,"kind":kind,"span":span(line,a,b),**payload,
            "legal_status":"independent_review_pending","legal_replay_eligible":False}
    return {**record,"id":sha256(canonical(record))}

def scan(sources):
    folders,files,acts,sections,titles=inventory(sources)
    counts=Counter(); lexical=[]; refs=[]; review_frames=defaultdict(list); target_cache={}
    provision_folders=set()
    for path,folder,kind in files:
        lines,blob,digest=sources.get(path)
        counts["files:"+kind]+=1;provision_folders.add(folder)
        if not lines:counts["empty_files"]+=1;continue
        body=lines[1:] if lines[0].startswith("#") else lines
        if not any(s.strip() for s in body):counts["empty_files"]+=1;continue
        flags=source_context(lines,kind)
        ref_bearing=False
        for i,line in enumerate(lines):
            if i==0 and line.startswith("#"):continue
            counts["body_lines"]+=1
            if not line.strip():continue
            counts["nonblank_body_lines"]+=1
            context=flags.get(i,"unreviewed_provision_text")
            if CUE.search(line):ref_bearing=True
            meta={"source_path":path,"source_blob":blob,"source_sha256":digest,
                  "source_class":kind,"line":i+1,"context":context}
            for label,a,b,payload in line_items(line):
                lexical.append(make_row(meta,line,a,b,label,payload))
            if not CUE.search(line):continue
            for m in NAMED.finditer(line):
                bound,reason=resolve_name(m,acts,titles)
                for item in SPLIT_ITEM.finditer(m["items"]):
                    ident=parse_file("s-"+item["section"]+".md")
                    require(ident is not None,"reference label parse failure")
                    payload={"target_section":ident,"target_suffix":item["suffix"],
                             "binding":reason,"reference_span":span(line,m.start(),m.end()),
                             "subsection_resolution":"unverified" if item["suffix"] else "not_requested"}
                    if bound is None:
                        payload.update(target_state="unresolved_instrument",target_act=None,target_files=[],review_status="deferred")
                    else:
                        act,target_folder=bound
                        key=(act,ident)
                        if key not in target_cache:target_cache[key]=target_observation(sources,sections,act,ident)
                        observation=target_cache[key]
                        state=observation["state"]
                        status=("same_instrument" if target_folder==folder else
                            "context_deferred" if context!="unreviewed_provision_text" else
                            "target_discrepancy_candidate" if state in ("target_missing_from_snapshot","target_deleted_marker") else
                            "observed_target" if state=="target_label_observed" else "deferred")
                        payload.update(target_act=act,target_folder=target_folder,target_state=state,
                                       target_observation=observation,review_status=status)
                    a=m.start("items")+item.start();b=m.start("items")+item.end()
                    refs.append(make_row(meta,line,a,b,"named_reference",payload))
        if kind=="principal":
            # The frame includes any nonempty provision file, including explicit
            # deleted markers: the two reviewers may mark a unit not applicable.
            stratum="reference_cue" if ref_bearing else "other"
            review_frames[stratum].append({"path":path,"blob":blob,"source_sha256":digest})
    # Real, previously reviewed reference from the earlier qualifier-only scanner.
    # The wider grammar must additionally find the later named reference on the same line.
    control_path="acts/2012/753-minimum-retirement-age/s-008.md"
    require(sources.blobs.get(control_path)=="aaab708e5cd557fe9abd574bfb05c9b7adbe78f8",
            "known reference source drift")
    control=[r for r in refs if r["source_path"]==control_path and r["line"]==21
             and r["target_act"]=="177" and r["target_section"]=="20"]
    require(len(control)==2 and sorted(r["target_suffix"].upper() for r in control)==["","(1A)"],
            "broad reference source control mismatch")
    require(all(r["target_state"]=="target_label_observed" and
                r["target_observation"]["files"][0]["blob"]=="f727f56e289f7bfc229dac1e03c03ab90c815bf1"
                for r in control),"known reference target drift")
    ids=[r["id"] for r in lexical+refs]
    require(len(ids)==len(set(ids)),"observation ID collision")
    proof_rows=[r for r in lexical if r["kind"]!="deadline_cue" and r["context"]=="unreviewed_provision_text"]
    proof_rows += [r for r in refs if r["review_status"]=="target_discrepancy_candidate"]
    summary={"instrument_folders":len(folders),"folders_with_provision_files":len(provision_folders),
             "folders_without_supported_provision_files":len(folders-provision_folders),
             "provision_files":len(files),"source_counts":dict(counts),
             "lexical_observations":dict(Counter(r["kind"] for r in lexical)),
             "lexical_contexts":dict(Counter(r["context"] for r in lexical)),
             "named_reference_occurrences":len(refs),
             "reference_target_states":dict(Counter(r["target_state"] for r in refs)),
             "reference_review_statuses":dict(Counter(r["review_status"] for r in refs)),
             "candidate_proofs":len(proof_rows),"source_controls_passed":2,"confirmed_legal_defects":0,
             "deadline_legal_chronology_verified":0}
    return summary,lexical,refs,proof_rows,review_frames

def freeze_sample(frames):
    strata={};sample=[]
    for name,n in (("reference_cue",200),("other",100)):
        frame=frames.get(name,[])
        require(len({x["path"] for x in frame})==len(frame),"sample frame duplication")
        ordered=sorted(frame,key=lambda x:(sha256(canonical([SEED,PIN,name,x["path"],x["blob"]])),x["path"]))
        selection=ordered[:n]
        strata[name]={"population":len(frame),"selected":len(selection)}
        for x in selection:
            sample.append({"sample_id":sha256(canonical([PIN,SEED,name,x["path"],x["blob"]])),
                           "stratum":name,**x,"reviewer_1":None,"reviewer_2":None,"adjudication":None})
    require(len({x["path"] for x in sample})==len(sample),"sample overlap")
    return {"seed":SEED,"unit":"nonempty ordinary numbered principal provision file",
            "strata":strata,"sample":sample,"review_protocol":
            "Two independent reviewers receive only this sample, not scanner results or each other's labels. Review entire file, record source-confirmed findings and uncertainty, distinguish historical/saving references and extraction artifacts. Adjudicate disagreements separately. No prevalence estimate before review; this frame is not nationwide law.",
            "review_complete":False}

LEAN_HEADER="""/- Generated finite witnesses over extracted source observations.
The Python scanner checks exact pinned blobs and offsets. Lean does not read law
or certify legal interpretation, authoritative status, or parser completeness.
-/
namespace DVNSInspiredAudit
def leap (y : Nat) : Bool := (y % 4 == 0 && y % 100 != 0) || y % 400 == 0
def monthDays (m y : Nat) : Nat :=
  if m == 2 then (if leap y then 29 else 28)
  else if [4,6,9,11].contains m then 30 else 31
def dateValid (d m y : Nat) : Bool :=
  decide (0 < y ∧ 1 ≤ m ∧ m ≤ 12 ∧ 1 ≤ d ∧ d ≤ monthDays m y)
def repeated (a b : List String) : Bool := !a.isEmpty && a == b
def targetResult (inventorySize matchCount : Nat) (deleted : Bool) : Nat :=
  if inventorySize == 0 then 0
  else if matchCount == 0 then 1
  else if matchCount != 1 then 0
  else if deleted then 2 else 3
theorem leapCentury : dateValid 29 2 2000 = true := by decide
theorem nonLeapCentury : dateValid 29 2 2100 = false := by decide
theorem noInventoryNotMissing : targetResult 0 0 false = 0 := by decide
theorem ambiguousNotDeleted : targetResult 10 2 true = 0 := by decide
"""

def lean_text(rows):
    out=[LEAN_HEADER];names=set();ids=[]
    for r in sorted(rows,key=lambda r:r["id"]):
        name="w_"+r["id"]
        require(name not in names,"proof name collision");names.add(name)
        k=r["kind"]
        if k=="invalid_calendar_date":
            prop=f"dateValid {r['day']} {r['month']} {r['year']} = false"
        elif k in ("repeated_word","repeated_pair"):
            prop=f"repeated {json.dumps(r['left'])} {json.dumps(r['right'])} = true"
        else:
            o=r["target_observation"];n=len(o["files"]);deleted=o["state"]=="target_deleted_marker"
            prop=f"targetResult {o['inventory_size']} {n} {'true' if deleted else 'false'} = {2 if deleted else 1}"
        out.append(f"theorem {name} : {prop} := by decide\n")
        ids.append({"observation_id":r["id"],"theorem":name,"predicate":k})
    out.append("end DVNSInspiredAudit\n")
    return "".join(out),ids

class Tests(unittest.TestCase):
    def test_calendar_exhaustive(self):
        for y in range(2000,2400):
            for m in range(14):
                for d in range(33):
                    self.assertEqual(valid_date(d,m,y),date_oracle(d,m,y))
    def test_text(self):
        rows=list(line_items("not later than 31 April 2020 and the the and of the of the law"))
        self.assertEqual(Counter(x[0] for x in rows),{"invalid_calendar_date":1,"deadline_cue":1,"repeated_word":1,"repeated_pair":1})
        self.assertEqual(list(line_items("29 Februari 2024 and bail-in in this Act")),[])
        self.assertEqual([x[0] for x in line_items("31 Disember 2020; 29 Februari 2100")],["invalid_calendar_date"])
        self.assertEqual(list(line_items("the, the")),[])
    def test_named(self):
        m=NAMED.search("See sections 20, 24 and 35 of the Excise Act 1976 [Act 176].")
        self.assertIsNotNone(m)
        self.assertEqual([x["section"] for x in SPLIT_ITEM.finditer(m["items"])],["20","24","35"])
        acts={"176":{"acts/1976/176-excise"}}
        titles={"excise act 1976":{("176","acts/1976/176-excise")}}
        self.assertEqual(resolve_name(m,acts,titles)[0][0],"176")
        wrong=NAMED.search("See section 20 of the Excise Act 1976 [Act 177].")
        self.assertEqual(resolve_name(wrong,acts,titles),(None,"title_number_disagree"))
        self.assertEqual(resolve_name(NAMED.search("subsection 20(2) of Act 176"),acts,titles)[0][0],"176")
    def test_target(self):
        class Fake:
            def get(self,p):return (["# Section 24. (Deleted)","","24. (Deleted by Act A1594)."],"blob","hash")
            def evidence(self,p,line=None):return {"path":p,"line":line,"blob":"blob"}
        f=Fake();sections={"176":{"24":["s-024.md"]}}
        self.assertEqual(target_observation(f,sections,"176","24")["state"],"target_deleted_marker")
        self.assertEqual(target_observation(f,sections,"176","25")["state"],"target_missing_from_snapshot")
        self.assertEqual(target_observation(f,{},"176","25")["state"],"target_inventory_unparsed")
    def test_sample(self):
        f={"reference_cue":[{"path":str(i),"blob":"x","source_sha256":"y"} for i in range(220)],
           "other":[{"path":"b"+str(i),"blob":"x","source_sha256":"y"} for i in range(105)]}
        a=freeze_sample(f)
        b=freeze_sample({k:list(reversed(v)) for k,v in f.items()})
        self.assertEqual(a,b);self.assertEqual(len(a["sample"]),300)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus",nargs="?",type=Path)
    p.add_argument("--output",type=Path);p.add_argument("--sample",type=Path);p.add_argument("--lean",type=Path)
    p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    if a.self_test:unittest.main(argv=["dvns_audit_v47.py"],verbosity=2);return
    if not all((a.corpus,a.output,a.sample,a.lean)):p.error("supply corpus and all three output paths")
    sources=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    outputs=[p.resolve() for p in (a.output,a.sample,a.lean)]
    require(len(set(outputs))==3 and all(not p.exists() and p!=sources.root and sources.root not in p.parents for p in outputs),"unsafe output")
    summary,lexical,refs,proof_rows,frames=scan(sources)
    sample=freeze_sample(frames);sample.update(corpus_revision=PIN,research_revision=rev)
    lean,proof_index=lean_text(proof_rows)
    report={"version":"v0.47","corpus_revision":PIN,"research_revision":rev,
            "scope":"Pinned provision-file inventory only; broad lexical scan with no legal defect promotion. Explicit named references limited to supported line grammar. Subsection targets, publication dates, historical law, savings and authoritative text remain unverified.",
            "counts":summary,"lexical_observations":lexical,"named_references":refs,"proof_index":proof_index,
            "review_sample_strata":sample["strata"],"review_sample_sha256":sha256(canonical(sample)),
            "lean_sha256":sha256(lean.encode())}
    for p,obj in ((outputs[0],report),(outputs[1],sample)):
        with p.open("x",encoding="utf-8") as f:json.dump(obj,f,indent=2,ensure_ascii=False);f.write("\n")
    with outputs[2].open("x",encoding="utf-8") as f:f.write(lean)
    print(json.dumps({"counts":summary,"sample_strata":sample["strata"],
                      "report_sha256":sha256(outputs[0].read_bytes()),"lean_sha256":report["lean_sha256"]},indent=2))

if __name__=="__main__":main()
