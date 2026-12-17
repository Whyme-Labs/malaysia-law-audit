#!/usr/bin/env python3
"""v76: typed schedule/part reference census and bilingual image-review overlay.

A same-folder heading observation is NOT a binding of a reference to a legal
target. Absence of a heading in the extraction is not evidence of nonexistence.
"""
from __future__ import annotations
import argparse
import json
import re
import unittest
from collections import Counter,defaultdict
from pathlib import Path
from reference_spans import ROOT,PIN,canonical,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id,make_span,read_span
from structural_lineage_v74_v75 import classify_path,NEW as PREVIOUS,NEW_URL as PREVIOUS_URL

ROMAN={s:i for i,s in enumerate(("I","II","III","IV","V","VI","VII","VIII","IX","X"),1)}
EN={s:i for i,s in enumerate(("first","second","third","fourth","fifth","sixth","seventh","eighth","ninth","tenth"),1)}
MS={s:i for i,s in enumerate(("pertama","kedua","ketiga","keempat","kelima","keenam","ketujuh","kelapan","kesembilan","kesepuluh"),1)}
ROM="(?:"+ "|".join(sorted(ROMAN,key=lambda s:(-len(s),s))) +")"
E="(?:"+ "|".join(EN) +")"
M="(?:"+ "|".join(MS) +")"
EN_REF=re.compile(r"\bPart\s+(?P<p1>"+ROM+r")(?:\s+and\s+Part\s+(?P<p2>"+ROM+r"))?\s+of\s+(?:the\s+)?(?P<schedule>"+E+r")\s+Schedule\b",re.I)
MS_REF=re.compile(r"\bBahagian\s+(?P<p1>"+ROM+r")(?:\s+dan\s+Bahagian\s+(?P<p2>"+ROM+r"))?\s+Jadual\s+(?P<schedule>"+M+r")\b",re.I)
HEADING=re.compile(r"^\s*JADUAL\s+(?P<ms>"+M+r")\s*/\s*(?P<en>"+E+r")\s+SCHEDULE\s*$",re.I)
PART_HEADING=re.compile(r"^\s*BAHAGIAN\s+(?P<ms>"+ROM+r")\s*/\s*PART\s+(?P<en>"+ROM+r")\s*$",re.I)
NEXT="subsidiary/2023/pua-0122-customs-prohibition-of-exports-order/"
AMEND="subsidiary/2017/pua-0321-customs-prohibition-of-exports-amendment-order/para-002.md"
NEXT_URL="https://panmalayan.com.my/assets/files/20230414-PUA122.pdf"
PINS={
 PREVIOUS+"para-007.md":"c93a1d58c9811b918fefd825433078942104f59f",
 NEXT+"para-007.md":"cfeab77ce2ae4cc0099cbb43d1608cb43c3f4cee",
 NEXT+"para-001.md":"76569747dccb3894f4016298ac1a31132c620a83",
 NEXT+"para-011.md":"9d893c28e52e0cc123faadd168c5ffa61fcc8ae7",
 AMEND:"a1fb26caa7d7239512e9c83361acedf36d02c9fc",
}
# Manually transcribed minimal address tokens only, checked against the
# indicated page images. They are not a general bilingual translation.
MALAY_2017="Bahagian I Jadual Ketiga dan Bahagian II Jadual Ketiga"
MALAY_2023="Bahagian I dan Bahagian II Jadual Ketiga"

def ref_hits(line):
    out=[]
    for language,rx,schedules in (("en",EN_REF,EN),("ms",MS_REF,MS)):
        for h in rx.finditer(line):
            addresses=[{"schedule":schedules[h["schedule"].lower()],"part":ROMAN[h[name].upper()]}
                       for name in ("p1","p2") if h[name]]
            sp=make_span(line,*h.span())
            require(read_span(line,sp)==h[0],"reference span")
            out.append({"language":language,"form":"shared_schedule_suffix" if h["p2"] else "single_part",
                        "span":sp,"addresses":addresses})
    return sorted(out,key=lambda r:r["span"]["codepoints"][0])

def heading_hits(lines):
    out=[]
    for i,l in enumerate(lines):
        h=HEADING.fullmatch(l)
        if not h:continue
        en=EN[h["en"].lower()];ms=MS[h["ms"].lower()]
        row={"line":i+1,"span":make_span(l,*h.span()),"english_schedule":en,"malay_schedule":ms,
             "part":None,"part_line":None,"part_span":None,
             "classification":"bilingual_schedule_heading" if en==ms else "bilingual_schedule_heading_disagreement"}
        j=next((k for k in range(i+1,min(i+5,len(lines))) if lines[k].strip()),None)
        p=PART_HEADING.fullmatch(lines[j]) if j is not None else None
        if p:
            e,m=ROMAN[p["en"].upper()],ROMAN[p["ms"].upper()]
            row.update(part_line=j+1,part_span=make_span(lines[j],*p.span()),english_part=e,malay_part=m)
            if en==ms and e==m:row.update(part=e,classification="bilingual_schedule_part_heading")
            else:row["classification"]="bilingual_schedule_part_heading_disagreement"
        out.append(row)
    return out

def scan(sources):
    references=[];headings=[];scanned=0;inventory_files=0
    # Include flattened schedule material for the heading inventory. This is
    # explicitly a source-file inventory, not an exhaustive schedule index.
    for path in sorted(sources.blobs):
        if not path.startswith("subsidiary/") or not path.endswith(".md") or path.endswith("/README.md"):continue
        lines,blob,digest=sources.get(path);inventory_files+=1
        for h in heading_hits(lines):
            row={"source_path":path,"source_blob":blob,"source_sha256":digest,**h,
                 "legal_replay_eligible":False}
            row["id"]=exact_id(row);headings.append(row)
        identity=classify_path(path)
        if identity:
            scanned+=1
            for i,l in enumerate(lines[1:],2):
                for h in ref_hits(l):
                    row={"source_path":path,"source_blob":blob,"source_sha256":digest,"line":i,
                         "source_identity":identity,**h,"legal_replay_eligible":False}
                    row["id"]=exact_id(row);references.append(row)
        sources.cache.pop(path,None)
    require(len(references)==len({r["id"] for r in references}),"reference ID uniqueness")
    require(len(headings)==len({r["id"] for r in headings}),"heading ID uniqueness")
    index=defaultdict(list)
    for h in headings:
        if h["classification"]=="bilingual_schedule_part_heading":
            folder=h["source_path"].rsplit("/",1)[0]
            index[(folder,h["english_schedule"],h["part"])].append(h["id"])
    dispositions=[]
    for r in references:
        folder=r["source_path"].rsplit("/",1)[0]
        for addr in r["addresses"]:
            matches=index.get((folder,addr["schedule"],addr["part"]),[])
            dispositions.append({"reference_id":r["id"],"address":addr,
                "same_folder_heading_ids":matches,
                "state":"heading_observed_binding_unresolved" if matches else "heading_not_observed_in_bounded_inventory",
                "legal_replay_eligible":False})
    require(len(dispositions)==sum(len(r["addresses"]) for r in references),"address conservation")
    counts={"numbered_subsidiary_files_screened":scanned,"heading_inventory_files":inventory_files,
            "reference_occurrences":len(references),"typed_address_occurrences":len(dispositions),
            "language_counts":dict(Counter(r["language"] for r in references)),
            "heading_counts":dict(Counter(h["classification"] for h in headings)),
            "address_dispositions":dict(Counter(d["state"] for d in dispositions)),
            "confirmed_legal_defects":0,"legal_replay_eligible":0}
    return counts,references,headings,dispositions

def pin(sources,path):
    lines,blob,digest=sources.get(path)
    require(blob==PINS[path],"source pin drift "+path)
    return lines,blob,digest

def addresses(rows):
    return [a for r in rows for a in r["addresses"]]

def key(rows):
    return [(a["schedule"],a["part"]) for a in rows]

def source_overlay(sources,prior,refs,dispositions):
    for p in PINS:pin(sources,p)
    cases=[]
    for folder,expected,malay,url,pages in [
        (PREVIOUS,[(2,1),(3,2)],MALAY_2017,PREVIOUS_URL,[4,9,16,44,129]),
        (NEXT,[(3,1),(3,2)],MALAY_2023,NEXT_URL,[3,8])]:
        path=folder+"para-007.md";lines,blob,digest=pin(sources,path)
        # Do not conflate paragraph 7(c) or nested labels with (a).
        hits=[i+1 for i,l in enumerate(lines) if re.match(r"^\(a\)\s+",l)]
        require(len(hits)==1,"paragraph (a) multiplicity")
        n=hits[0]
        rows=[r for r in refs if r["source_path"]==path and r["line"]==n and r["language"]=="en"]
        en=addresses(rows);ms=addresses(ref_hits(malay))
        require(key(en)==expected and key(ms)==[(3,1),(3,2)],"page-review address drift")
        require(all(r["source_blob"]==blob for r in rows),"reference source binding")
        cases.append({"instrument":"A:102/2017" if folder==PREVIOUS else "A:122/2023",
           "source_path":path,"source_blob":blob,"source_sha256":digest,"provision":"7(a)",
           "english_reference_ids":[r["id"] for r in rows],"english_addresses":en,"malay_addresses":ms,
           "source_image_review":{"url":url,"pages":pages,"verification":"bilingual_gazette_images_reviewed"},
           "address_comparison":"different" if en!=ms else "same","legal_effect":"unresolved",
           "legal_replay_eligible":False})
    lines,_,_=pin(sources,NEXT+"para-001.md")
    require(any(re.fullmatch(r"\(2\) This Order comes into operation on 15 April 2023\.",l) for l in lines),"2023 commencement drift")
    lines,_,_=pin(sources,NEXT+"para-011.md")
    t=" ".join(lines)
    require("[P.U. (A) 102/2017]" in t and "is revoked" in t,"2023 revocation drift")
    a,_,_=pin(sources,AMEND)
    t=" ".join(a)
    require("[P.U. (A) 102/2017]" in t and "in subparagraph (c)" in t,"amendment scope drift")
    history=prior["historical_lineage"]
    require(history["id"]==exact_id(history) and history["successor_instrument"]=="A:102/2017","v75 lineage drift")
    for c in cases:c["id"]=exact_id(c)
    row={"kind":"bilingual_schedule_part_reference_discrepancy","cases":cases,
         "prior_lineage_id":history["id"],"successor_commencement":"2023-04-15",
         "successor_revocation_provision":11,"successor_savings_provision":12,
         "successor_transition_source":{"url":NEXT_URL,"pages":[2,6,7,10,11],"verification":"bilingual_gazette_images_reviewed"},
         "observed_2017_schedule_headings":[{"schedule":2,"part":None,"page":16},{"schedule":3,"part":1,"page":44},{"schedule":3,"part":2,"page":129}],
         "bounded_amendment_observation":{"path":AMEND,"blob":PINS[AMEND],"target":"7(c)","verification":"pinned_extraction_only"},
         "first_correction_date":"unresolved","amendment_history":"not_exhaustively_reviewed",
         "finding":"2017_english_malay_reference_differs_2023_corresponding_references_agree",
         "legal_effect":"unresolved","legal_replay_eligible":False}
    row["id"]=exact_id(row)
    return row

def lean_text(counts):
    total=counts["typed_address_occurrences"]
    matched=counts["address_dispositions"].get("heading_observed_binding_unresolved",0)
    other=counts["address_dispositions"].get("heading_not_observed_in_bounded_inventory",0)
    return "\n".join(["namespace ScheduleReferenceV76",
        "structure Address where", "  schedule : Nat", "  part : Nat", "  deriving DecidableEq",
        "def oldEnglish : List Address := [⟨2,1⟩,⟨3,2⟩]",
        "def oldMalay : List Address := [⟨3,1⟩,⟨3,2⟩]",
        "def successorEnglish : List Address := [⟨3,1⟩,⟨3,2⟩]",
        "def successorMalay : List Address := [⟨3,1⟩,⟨3,2⟩]",
        "theorem old_reference_disagrees : oldEnglish ≠ oldMalay := by decide",
        "theorem successor_reference_agrees : successorEnglish = successorMalay := by rfl",
        "theorem schedule_identity_matters : (⟨2,1⟩ : Address) ≠ ⟨3,1⟩ := by decide",
        f"theorem observations_conserved : ({matched} : Nat) + {other} = {total} := by decide",
        "end ScheduleReferenceV76",""])

class Tests(unittest.TestCase):
    def test_bilingual_normalization(self):
        self.assertEqual(key(addresses(ref_hits("Part I of the Second Schedule and Part II of the Third Schedule"))),[(2,1),(3,2)])
        self.assertEqual(key(addresses(ref_hits(MALAY_2017))),[(3,1),(3,2)])
        self.assertEqual(key(addresses(ref_hits("Part I and Part II of the Third Schedule"))),key(addresses(ref_hits(MALAY_2023))))
    def test_boundaries(self):
        for s in ("Part I of Act 235","Second Schedule","Part XII of the Third Schedule","Part I of the Third Schedules"):
            self.assertEqual(ref_hits(s),[])
    def test_heading(self):
        h=heading_hits(["JADUAL KETIGA/THIRD SCHEDULE","","BAHAGIAN I/PART I"])
        self.assertEqual((h[0]["english_schedule"],h[0]["part"]),(3,1))
        self.assertEqual(heading_hits(["JADUAL KEDUA/SECOND SCHEDULE","table"])[0]["part"],None)
        self.assertEqual(heading_hits(["JADUAL KEDUA/THIRD SCHEDULE","BAHAGIAN I/PART I"])[0]["classification"],"bilingual_schedule_part_heading_disagreement")
    def test_utf8_span(self):
        s="é Part I of the Third Schedule";r=ref_hits(s)[0]
        self.assertEqual(read_span(s,r["span"]),"Part I of the Third Schedule")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus",nargs="?",type=Path);p.add_argument("--prior",type=Path)
    p.add_argument("--output",type=Path);p.add_argument("--lean",type=Path);p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.prior,a.output,a.lean)),"missing inputs")
    sources=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD");raw=a.prior.read_bytes();prior=json.loads(raw)
    require(prior["version"]=="v0.75" and prior["corpus_revision"]==PIN and prior["research_revision"]==rev,"prior revision drift")
    counts,refs,heads,dispositions=scan(sources)
    history=source_overlay(sources,prior,refs,dispositions)
    lean=lean_text(counts)
    report={"version":"v0.76","corpus_revision":PIN,"research_revision":rev,"prior_sha256":sha256(raw),
       "counts":counts,"references":refs,"headings":heads,"address_dispositions":dispositions,
       "source_review":history,"preserved_registry_ids":prior["preserved_registry_ids"],
       "lean_sha256":sha256(lean.encode()),"limits":"Single-line bounded lexical references; heading inventory is not legal binding or exhaustive coverage. Source-image evidence is separate."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=sources.root and sources.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(lean)
    print(json.dumps({"counts":counts,"review_cases":[{"instrument":r["instrument"],"english":r["english_addresses"],"malay":r["malay_addresses"],"comparison":r["address_comparison"]} for r in history["cases"]],"source_review_id":history["id"],"report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
