#!/usr/bin/env python3
"""First dated-repeal pilot: Act 139 / Act 835. Review leads, not legal defects."""
from __future__ import annotations
import argparse
import json
import re
import unittest
from collections import Counter
from datetime import date
from pathlib import Path
from reference_context_v30 import Sources
from reference_spans import ROOT, PIN, canonical, git, require, sha256
from dvns_audit_v47 import inventory, source_context, span

MANIFEST=ROOT/"formal/dated-repeal-evidence-v48.json"
ACT="139"
REPEAL=date(2024,6,1)
TITLE=r"(?:Factories and Machinery Act,?\s+1967|Akta Kilang dan Jentera\s+1967)"
MENTION=re.compile(r"\b(?:(?P<title>"+TITLE+
    r")(?:\s*\[(?:Act|Akta)\s+(?P<id>\d+)\])?|(?P<number>(?:Act|Akta)\s+139)\b)",re.I)
DATE=r"(\d{4}-\d{2}-\d{2})"
AS_AT=re.compile(r"\bas at\s+"+DATE,re.I)
THROUGH=re.compile(r"\bincorporating all amendments up to\s+"+DATE,re.I)
VERSION=re.compile(r"\blatest in force:\s*"+DATE,re.I)
SAVING_CUE=re.compile(r"\b(?:repeal(?:ed)?|saving(?:s)?|transitional|pending|before the coming into operation|"
                      r"as if|historical|dimansuhkan|pemansuhan|peralihan|belum selesai|sebelum)\b",re.I)

def metadata_dates(lines):
    # Only README preamble; never infer a snapshot date from a statute's
    # original commencement, a section number, or an arbitrary body date.
    intro=[]
    for line in lines[1:]:
        if line.lstrip().startswith("|"):break
        intro.append(line)
    text="\n".join(intro)
    out={}
    for name,rx in (("as_at",AS_AT),("incorporates_through",THROUGH),("latest_in_force",VERSION)):
        values=set()
        for m in rx.finditer(text):
            try:values.add(date.fromisoformat(m[1]).isoformat())
            except ValueError:pass
        out[name]=sorted(values)
    for name in ("as_at","incorporates_through","latest_in_force"):
        if len(out[name])>1:
            return {"kind":"ambiguous_metadata","date":None,"observations":out}
        if len(out[name])==1:
            return {"kind":name,"date":out[name][0],"observations":out}
    return {"kind":"unknown","date":None,"observations":out}

def timing(metadata):
    if metadata["date"] is None:return "source_date_unknown"
    d=date.fromisoformat(metadata["date"])
    return "source_metadata_before_repeal" if d<REPEAL else "source_metadata_on_or_after_repeal"

def classify(context,folder,manifest,metadata,conflict):
    if conflict:return "title_number_disagree"
    if folder==manifest["target"]["folder"]:return "same_instrument"
    if folder==manifest["repeal"]["folder"]:return "repeal_instrument_context"
    if context!="unreviewed_provision_text":return "context_deferred"
    relation=timing(metadata)
    if relation=="source_metadata_on_or_after_repeal":
        return "post_repeal_source_metadata_review"
    if relation=="source_metadata_before_repeal":
        return "historical_source_metadata_review"
    return "source_date_unknown_review"

def check_registry(sources,m):
    require(m["version"]=="v0.48" and m["corpus_revision"]==PIN,"registry version/pin")
    require(m["target"]["act"]==ACT and m["repeal"]["act"]=="835" and
            m["repeal"]["section"]=="3" and m["repeal"]["effective"]==REPEAL.isoformat(),
            "repeal registry identity")
    require(m["repeal"]["commencement_instrument"]=="P.U. (B) 127/2024" and
            m["repeal"]["gazette_date"]=="2024-04-02","commencement registry")
    target=m["target"]["folder"]+"/README.md"
    lines,blob,_=sources.get(target)
    require(blob==m["target"]["readme_blob"] and lines[0]=="# Factories and Machinery Act 1967 [Act 139]",
            "target source drift")
    f=m["repeal"]["folder"]
    require(set(m["pinned_files"])=={"README.md",*(f"s-{n:03}.md" for n in range(1,7))},
            "repeal files incomplete")
    got={}
    for file,expected in m["pinned_files"].items():
        p=f+"/"+file
        ls,actual,digest=sources.get(p)
        require(actual==expected,"repeal source pin drift "+p+" actual="+actual)
        got[file]=" ".join(" ".join(ls).split())
    require("In force: 2024-06-01" in got["README.md"] and "P.U.(B) 127/2024" in got["README.md"],
            "repeal metadata drift")
    require("date to be appointed" in got["s-001.md"] and "[Act 139]" in got["s-002.md"] and
            "3. The Factories and Machinery Act 1967 is repealed." in got["s-003.md"],"repeal clause drift")
    require("[Act 514]" in got["s-004.md"] and "19(2), 39(3) or 40(4)" in got["s-004.md"],
            "section 4 transition drift")
    require(all(x in got["s-005.md"] for x in ("29(2)","34(2)","36(1)","36(3)","36(6)","section 40","40(5)")) and
            "pending legal proceeding" in got["s-006.md"],"sections 5–6 transition drift")
    require(len(m["source_observations"])==2 and [s["section"] for s in m["savings"]]==["4(1)","4(2)","5","6"],
            "manual evidence incomplete")
    return {"source_files_verified":len(got)+1,"external_pdf_byte_authentication":False}

def scan(sources,m):
    checked=check_registry(sources,m)
    _,files,_,_,_=inventory(sources)
    meta_cache={};rows=[];seen=set()
    for path,folder,kind in files:
        lines,blob,digest=sources.get(path)
        if folder not in meta_cache:
            readme=sources.get(folder+"/README.md")
            metadata=metadata_dates(readme[0]) if readme else metadata_dates([])
            meta_cache[folder]=(metadata,sources.evidence(folder+"/README.md") if readme else None)
        md,md_source=meta_cache[folder]
        flags=source_context(lines,kind)
        for i,line in enumerate(lines):
            if i==0 and line.startswith("#"):continue
            for hit in MENTION.finditer(line):
                context=flags.get(i,"unreviewed_provision_text")
                conflict=hit["id"] is not None and hit["id"]!=ACT
                row={"source_path":path,"source_blob":blob,"source_sha256":digest,"source_class":kind,
                    "line":i+1,"span":span(line,hit.start(),hit.end()),"context":context,
                    "mention_form":"title" if hit["title"] else "number_only",
                    "explicit_number":hit["id"] or (ACT if hit["number"] else None),
                    "target_act":ACT,"target_repeal_date":REPEAL.isoformat(),
                    "metadata":md,"metadata_source":md_source,"timing":timing(md),
                    "possible_saving_or_historical_cue":bool(SAVING_CUE.search(line)),
                    "review_status":classify(context,folder,m,md,conflict),
                    "savings_applicability":"unverified","legal_status":"independent_review_pending",
                    "legal_replay_eligible":False}
                row["id"]=sha256(canonical(row))
                require(row["id"] not in seen,"duplicate occurrence");seen.add(row["id"])
                rows.append(row)
    # Old OSHA s32(2) is a real negative control: its 2006 reprint
    # must not turn into a post-2024 defect based on today's date.
    path="acts/1994/514-occupational-safety-and-health/s-032.md"
    require(sources.blobs.get(path)=="79ed543fdf33a566c4dd87d1e290d8db78e3eac6","OSHA source drift")
    known=[r for r in rows if r["source_path"]==path and r["explicit_number"]==ACT]
    require(len(known)==1 and known[0]["metadata"]["date"]=="2006-01-01" and
            known[0]["review_status"]=="historical_source_metadata_review","historical control mismatch")
    p=m["repeal"]["folder"]+"/s-002.md"
    require(any(r["source_path"]==p and r["review_status"]=="repeal_instrument_context" for r in rows),
            "repeal-instrument negative control")
    summary={"files_screened":len(files),"mention_occurrences":len(rows),
             "distinct_source_files":len({r["source_path"] for r in rows}),
             "review_statuses":dict(Counter(r["review_status"] for r in rows)),
             "source_metadata_kinds":dict(Counter(r["metadata"]["kind"] for r in rows)),
             "potential_saving_context_mentions":sum(r["possible_saving_or_historical_cue"] for r in rows),
             "source_controls_passed":2,"confirmed_legal_defects":0,**checked}
    return summary,rows

LEAN_HEADER="""/- Date-order witnesses about source metadata only.
These do not establish legal validity, source provision commencement or
the application of savings. The repeal fact and dates were read separately. -/
namespace DatedRepealAudit
def relation (sourceDay repealDay : Nat) : Bool := decide (sourceDay < repealDay)
theorem before_boundary : relation 20240531 20240601 = true := by decide
theorem on_boundary : relation 20240601 20240601 = false := by decide
theorem after_boundary : relation 20240602 20240601 = false := by decide
"""

def lean_text(rows):
    parts=[LEAN_HEADER];index=[]
    for r in sorted(rows,key=lambda r:r["id"]):
        d=r["metadata"]["date"]
        if d is None:continue
        if r["review_status"] not in ("post_repeal_source_metadata_review","historical_source_metadata_review"):continue
        n=int(d.replace("-",""));rday=20240601
        expected=r["timing"]=="source_metadata_before_repeal"
        require((n<rday)==expected,"calendar order oracle disagreement")
        name="w_"+r["id"]
        parts.append(f"theorem {name} : relation {n} {rday} = {'true' if expected else 'false'} := by decide\n")
        index.append({"observation_id":r["id"],"theorem":name})
    parts.append("end DatedRepealAudit\n")
    return "".join(parts),index

class Tests(unittest.TestCase):
    def test_mentions(self):
        hits=list(MENTION.finditer("under the Factories and Machinery Act 1967 [Act 139] and Act 139"))
        self.assertEqual(len(hits),2);self.assertEqual(hits[0]["id"],"139")
        self.assertEqual(MENTION.search("Akta Kilang dan Jentera 1967 [Akta 139]")["id"],"139")
        self.assertEqual(MENTION.search("Factories and Machinery Act 1967 [Act 140]")["id"],"140")
        self.assertIsNone(MENTION.search("Act 1390"))
    def test_metadata(self):
        self.assertEqual(metadata_dates(["# Act","In force: 2007-01-01"])["kind"],"unknown")
        m=metadata_dates(["# Act","reprint as at 2016-08-01","In force: 2007-01-01"])
        self.assertEqual(m["date"],"2016-08-01");self.assertEqual(timing(m),"source_metadata_before_repeal")
        m=metadata_dates(["# Act","incorporating all amendments up to 2006-01-01"])
        self.assertEqual(m["kind"],"incorporates_through")
        m=metadata_dates(["# Act","as at 2024-06-01"])
        self.assertEqual(timing(m),"source_metadata_on_or_after_repeal")
        self.assertEqual(metadata_dates(["# Act","as at 2024-01-01 and as at 2025-01-01"])["kind"],"ambiguous_metadata")
    def test_fail_closed(self):
        m={"target":{"folder":"T"},"repeal":{"folder":"R"}}
        md={"date":"2026-12-11"}
        self.assertEqual(classify("unreviewed_provision_text","X",m,md,False),"post_repeal_source_metadata_review")
        self.assertEqual(classify("editorial_note_or_following","X",m,md,False),"context_deferred")
        self.assertEqual(classify("unreviewed_provision_text","R",m,md,False),"repeal_instrument_context")
        self.assertEqual(classify("unreviewed_provision_text","X",m,md,True),"title_number_disagree")

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    p.add_argument("--output",type=Path);p.add_argument("--lean",type=Path);p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=["dated_repeal_v48.py"],verbosity=2);return
    if not all((a.corpus,a.output,a.lean)):p.error("supply corpus and both outputs")
    sources=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    paths=[a.output.resolve(),a.lean.resolve()]
    require(len(set(paths))==2 and all(not x.exists() and x!=sources.root and sources.root not in x.parents for x in paths),"unsafe output")
    raw=MANIFEST.read_bytes();manifest=json.loads(raw)
    summary,rows=scan(sources,manifest);lean,index=lean_text(rows)
    summary["timing_witnesses"]=len(index)
    report={"version":"v0.48","research_revision":rev,"corpus_revision":PIN,"evidence_sha256":sha256(raw),
            "scope":"Act 139 literal title/number mentions in pinned provision files; metadata date relation, not current-law determination. Savings and later amendments unresolved.",
            "counts":summary,"repeal_evidence":manifest,"observations":rows,"proof_index":index,"lean_sha256":sha256(lean.encode())}
    with paths[0].open("x",encoding="utf-8") as f:json.dump(report,f,indent=2,ensure_ascii=False);f.write("\n")
    with paths[1].open("x",encoding="utf-8") as f:f.write(lean)
    print(json.dumps({"counts":summary,"report_sha256":sha256(paths[0].read_bytes()),"lean_sha256":report["lean_sha256"]},indent=2))
if __name__=="__main__":main()
