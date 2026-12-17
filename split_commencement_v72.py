#!/usr/bin/env python3
"""v72: exact complement/named provision date partitions, not operative law."""
from __future__ import annotations
import argparse
import json
import re
import unittest
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from reference_spans import ROOT,PIN,canonical,git,require,sha256
from reference_context_v30 import Sources
from commencement_census_v68_v69 import blocks, HEADING, PURE_TITLE, source_parts
from independent_replay_v70_v71 import independent_date, exact_id

D=r"\d{1,2}\s+[A-Za-z]+\s+\d{4}"
S=r"(?P<start>"+D+r")"
E=r"(?P<end>"+D+r")"
N=r"[1-9]\d{0,3}"
KINDS=r"paragraph|regulation|rule"
LIST=N+r"(?:\s*,\s*"+N+r")*(?:\s*,?\s+and\s+"+N+r")?"
PRED=r"(?P<verb>(?:is|are|shall be)\s+deemed\s+to\s+have\s+come|shall\s+come|comes|come)\s+into\s+(?:operation|force)"
SUBJECT=r"(?:this (?:Order|Rule|Regulation)|these (?:Rules|Regulations))"
EXCEPT=re.compile(r"\(2\)\s+Except for (?P<kind>"+KINDS+r")(?P<plural>s?)\s+(?P<addresses>"+LIST+r"),\s+"+SUBJECT+r"\s+"+PRED+r"\s+(?:on|from)\s+"+S+r"\.",re.I)
NAMED=re.compile(r"\((?P<label>[3-9]\d?)\)\s+(?P<kind>"+KINDS+r")\s+(?P<address>"+N+r")\s+"+PRED+r"\s+(?:on|from)\s+"+S+r"\.",re.I)
EFFECT=re.compile(r"\((?P<label>[3-9]\d?)\)\s+(?P<kind>"+KINDS+r")\s+(?P<address>"+N+r")\s+(?P<verb>has|shall have|is deemed to have)\s+effect for the period from\s+"+S+r"\s+(?:to|until)\s+"+E+r"\.",re.I)
PREFIX={"paragraph":"para","regulation":"reg","rule":"rule"}
CONTROLS={
 "A:140/2022":{"blob":"e5a19043cbf12088327d3f66d7196f2d1079cb93","metadata_blob":"1f9f570bde02ac6bf75c7a79ac01d5bea316b96a",
    "except":[5,6],"default":"2022-05-01","named":[[5,"explicit_commencement","2023-01-01",None],[6,"effect_period","2022-05-01","2022-12-31"]],
    "url":"https://lom.agc.gov.my/ilims/upload/portal/akta/outputp/1730859/PUA%20140%20(2022).pdf","pages":[2,6]},
 "A:376/2024":{"blob":"5fb6f1708ddcd710f7f17a3dfa2c1b9d88745d93","metadata_blob":"5072d57685120e277770455e9331d08b55e46a1c",
    "except":[4,5],"default":"2025-02-01","named":[[4,"effect_period","2025-02-01","2025-07-31"],[5,"explicit_commencement","2025-08-01",None]],
    "url":"https://lom.agc.gov.my/ilims/upload/portal/akta/outputp/2541500/PUA%20376.pdf","pages":[2,6]},
}

def clause(lines,t,parts,m,scope):
    try:
        start=independent_date(m["start"])[0]
        end=independent_date(m["end"])[0] if "end" in m.groupdict() else None
        if end is not None and end<start:return None
    except (ValueError,OverflowError):
        return None
    kind=m["kind"].lower()
    addresses=[int(x) for x in re.findall(r"\d+",m["addresses"])] if scope=="complement" else [int(m["address"])]
    if len(addresses)!=len(set(addresses)):return None
    if scope=="complement" and bool(m["plural"])!=(len(addresses)>1):return None
    verb=m["verb"].lower()
    typ=("deemed_effect_period" if "deemed" in verb else "effect_period") if end else ("deemed_commencement" if "deemed" in verb else "explicit_commencement")
    row={"scope":scope,"address_kind":kind,"addresses":addresses,"label":2 if scope=="complement" else int(m["label"]),
         "temporal_kind":typ,"start":start.isoformat(),"end":end.isoformat() if end else None,
         "clause_parts":source_parts(lines,parts,0,len(t)),"address_parts":source_parts(lines,parts,*m.span("addresses" if scope=="complement" else "address")),
         "start_parts":source_parts(lines,parts,*m.span("start")),
         "end_parts":source_parts(lines,parts,*m.span("end")) if end else [],
         "legal_replay_eligible":False}
    return row

def parse(lines):
    if not lines or not HEADING.fullmatch(lines[0].strip()):return None
    groups=blocks(lines)
    if len(groups)<3 or not PURE_TITLE.fullmatch(groups[0][0]):return None
    # No truncating trailing provisos, headings, unrelated declarations.
    found=[]
    for i,(t,parts) in enumerate(groups[1:]):
        if len(parts)>4 or len(t)>1000 or parts[-1][0]-parts[0][0]>6:return None
        if i==0:
            m=EXCEPT.fullmatch(t);scope="complement"
        else:
            m=NAMED.fullmatch(t) or EFFECT.fullmatch(t);scope="named"
        if m is None:return None
        r=clause(lines,t,parts,m,scope)
        if r is None:return None
        found.append(r)
    base,*named=found
    if [r["label"] for r in found]!=list(range(2,2+len(found))):return None
    if any(r["address_kind"]!=base["address_kind"] for r in named):return None
    actual=[r["addresses"][0] for r in named]
    if len(actual)!=len(set(actual)) or set(actual)!=set(base["addresses"]):return None
    return found

def target_inventory(sources,path,base,folder_index):
    folder=path.rsplit("/",1)[0];out=[]
    for n in base["addresses"]:
        k=base["address_kind"];prefix=PREFIX[k]
        paths=folder_index.get((folder,prefix,n),[])
        if len(paths)!=1:return None
        lines,blob,digest=sources.get(paths[0])
        if not lines or not re.match(r"^# "+k+r"\s+"+str(n)+r"\.(?:\s|$)",lines[0],re.I):return None
        out.append({"kind":k,"number":n,"path":paths[0],"blob":blob,"sha256":digest})
    return out

def scan(sources,prior):
    rows=prior["rows"]
    require(len(rows)==len({r["id"] for r in rows})==6244,"prior IDs")
    require(all(r["id"]==exact_id(r) for r in rows),"prior ID drift")
    idx=defaultdict(list)
    for p in sources.blobs:
        if not p.startswith("subsidiary/"):continue
        folder,file=p.rsplit("/",1)
        h=re.fullmatch(r"(para|reg|rule)-0*([1-9]\d*)\.md",file)
        if h:idx[(folder,h[1],int(h[2]))].append(p)
    accepted=[];deferred=[];seen=set();eligible=0
    for r in rows:
        if r["candidate"] is not None:continue
        # Preserve already accepted prior periods. A previously unpaired
        # scope-only lead may now be revisited, without altering its v69 ID.
        if any(x["id"] is not None for x in r["prior_links"]):continue
        eligible+=1
        path=r["source_path"];lines,blob,digest=sources.get(path)
        require((blob,digest)==(r["source_blob"],r["source_sha256"]),"source replay drift")
        if not any(re.search(r"\bExcept for (?:paragraphs?|regulations?|rules?)\b",l,re.I) for l in lines):continue
        parts=parse(lines)
        if parts is None:
            deferred.append({"prior_id":r["id"],"path":path,"reason":"unsupported_or_incomplete_partition","source_blob":blob});continue
        base,*named=parts
        inv=target_inventory(sources,path,base,idx)
        if inv is None:
            deferred.append({"prior_id":r["id"],"path":path,"reason":"typed_target_inventory_unverified","source_blob":blob});continue
        key=r["instrument_key"];control=CONTROLS.get(key)
        quality="pinned_extraction_only"
        if control:
            require((blob,r["metadata_blob"])==(control["blob"],control["metadata_blob"]),"control blob drift")
            require(base["addresses"]==control["except"] and base["start"]==control["default"],"control complement drift")
            require([[x["addresses"][0],x["temporal_kind"],x["start"],x["end"]] for x in named]==control["named"],"control named drift")
            require(r["metadata"]["start"]==control["default"],"control metadata drift")
            quality="bilingual_gazette_images_reviewed";seen.add(key)
        # A README scalar can match the complement date while omitting the
        # rest of the partition. Do not label its numerical date as wrong.
        row={"prior_id":r["id"],"source_path":path,"source_blob":blob,"source_sha256":digest,
            "metadata_blob":r["metadata_blob"],"instrument_key":key,"clauses":parts,"typed_targets":inv,
            "metadata_start":r["metadata"]["start"],"metadata_comparison":"scalar_metadata_scope_incomplete",
            "complement_date_matches_metadata":r["metadata"]["start"]==base["start"],
            "source_verification":quality,"source_review":({"url":control["url"],"pages":control["pages"]} if control else None),
            "legal_effect":"unresolved","legal_replay_eligible":False}
        row["id"]=exact_id(row);accepted.append(row)
    require(seen==set(CONTROLS),"positive controls missing")
    require(len({r["id"] for r in accepted})==len(accepted),"partition ID collision")
    require(len({r["prior_id"] for r in accepted+deferred})==len(accepted)+len(deferred),"path disposition overlap")
    return {"withheld_paths_eligible":eligible,"partition_cue_paths":len(accepted)+len(deferred),
        "accepted_exact_partitions":len(accepted),"deferred_partition_paths":len(deferred),
        "typed_named_targets":sum(len(r["typed_targets"]) for r in accepted),
        "source_reviewed_partitions":len(seen),"scalar_date_matches_complement":sum(r["complement_date_matches_metadata"] for r in accepted),
        "confirmed_legal_defects":0,"legal_replay_eligible":0},accepted,deferred

def lean_text(rows,counts):
    out=["-- Finite typed partition observations; no determination of operative law.","namespace SplitCommencementV72",
         "def complementCovers (excluded : List Nat) (p : Nat) : Bool := !(excluded.contains p)",
         f"theorem disposition_conservation : ({counts['accepted_exact_partitions']} : Nat) + {counts['deferred_partition_paths']} = {counts['partition_cue_paths']} := by decide",
         "inductive TemporalKind where | commencement | effectPeriod deriving DecidableEq",
         "theorem effect_distinct : TemporalKind.commencement ≠ TemporalKind.effectPeriod := by decide"]
    for r in rows:
        base,*named=r["clauses"]
        exc=sorted(base["addresses"]);names=sorted(x["addresses"][0] for x in named);id=r["id"]
        l=lambda xs:"["+",".join(str(x) for x in xs)+"]"
        out.append(f"theorem partition_{id} : ({l(exc)} : List Nat) = {l(names)} := by decide")
        out.append(f"theorem unique_{id} : ({l(exc)} : List Nat).Nodup := by decide")
        for n in exc:out.append(f"theorem exclude_{id}_{n} : complementCovers {l(exc)} {n} = false := by decide")
    out+=["end SplitCommencementV72",""]
    return "\n".join(out)

class Tests(unittest.TestCase):
    def fixture(self,*lines):
        return ["# Paragraph 1. Citation and commencement","","1. (1) This order may be cited as the Test Order 2024.",*lines]
    def test_complete(self):
        a=self.fixture("(2) Except for paragraphs 4 and 5, this Order comes into operation on 1 February 2025.",
              "(3) Paragraph 4 has effect for the period from 1 February 2025 to 31 July 2025.",
              "(4) Paragraph 5 comes into operation on 1 August 2025.")
        r=parse(a);self.assertEqual(r[0]["addresses"],[4,5])
        self.assertEqual(r[1]["temporal_kind"],"effect_period")
        self.assertEqual(r[2]["temporal_kind"],"explicit_commencement")
        self.assertIsNone(parse(a[:-1]))
        self.assertIsNone(parse(a+[ "(5) Paragraph 7 comes into operation on 1 June 2025."]))
        self.assertIsNone(parse(a[:-1]+[a[-1].replace("Paragraph 5","Regulation 5")]))
        self.assertIsNone(parse(a[:-1]+[a[-1].replace("Paragraph 5","Paragraph 4")]))
        self.assertIsNone(parse(a[:-1]+[a[-1]+ " Subject to paragraph 8."]))
    def test_single_and_plural(self):
        a=self.fixture("(2) Except for paragraph 4, this Order comes into operation on 1 February 2025.",
            "(3) Paragraph 4 comes into operation on 1 August 2025.")
        self.assertEqual(parse(a)[0]["addresses"],[4])
        self.assertIsNone(parse(a[:-2]+[a[-2].replace("paragraph 4","paragraphs 4"),a[-1]]))
    def test_invalid_date(self):
        a=self.fixture("(2) Except for paragraph 4, this Order comes into operation on 31 February 2025.",
            "(3) Paragraph 4 comes into operation on 1 August 2025.")
        self.assertIsNone(parse(a))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus",nargs="?",type=Path);p.add_argument("--prior",type=Path)
    p.add_argument("--output",type=Path);p.add_argument("--lean",type=Path);p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.prior,a.output,a.lean)),"missing inputs")
    sources=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw=a.prior.read_bytes();prior=json.loads(raw)
    require(prior["version"]=="v0.69" and prior["corpus_revision"]==PIN and prior["research_revision"]==rev,"baseline drift")
    counts,rows,deferred=scan(sources,prior);lean=lean_text(rows,counts)
    report={"version":"v0.72","corpus_revision":PIN,"research_revision":rev,"v69_sha256":sha256(raw),
        "counts":counts,"preserved_v69_ids":[r["id"] for r in prior["rows"]],"partitions":rows,"deferred":deferred,
        "lean_sha256":sha256(lean.encode()),"limits":"Complete literal complement/named partition only; not complete applicability or employer coverage, not correction of source metadata."}
    paths=[a.output.resolve(),a.lean.resolve()]
    require(len(set(paths))==2 and all(not x.exists() and x!=sources.root and sources.root not in x.parents for x in paths),"unsafe output")
    with paths[0].open("x",encoding="utf-8") as f:json.dump(report,f,indent=2,ensure_ascii=False);f.write("\n")
    with paths[1].open("x",encoding="utf-8") as f:f.write(lean)
    print(json.dumps({"counts":counts,"partitions":[{"instrument":r["instrument_key"],"scope":[[x["scope"],x["addresses"],x["temporal_kind"],x["start"],x["end"]] for x in r["clauses"]],
       "verification":r["source_verification"]} for r in rows],"deferred":deferred,"report_sha256":sha256(paths[0].read_bytes())},indent=2))

if __name__=="__main__":main()
