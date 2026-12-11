#!/usr/bin/env python3
"""Literal title/number concordance across the pinned provision inventory.

The corpus is a set of dated snapshots. A disagreement is a review candidate,
not proof of historical identity, legal invalidity, or a current-law error.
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
from dvns_audit_v47 import inventory,source_context,span

MANIFEST=ROOT/"formal/title-number-evidence-v55.json"
FOLDER=re.compile(r"^acts/\d{4}/([a]?\d+)-[^/]+$",re.I)
HEADING=re.compile(r"^#\s+(.+?)\s+\[Act\s+([a]?\d+)\]\s*$",re.I)
BRACKET=re.compile(r"\[\s*Act\s+(?P<number>A?\d+)\s*\]",re.I)
WORD=re.compile(r"\w+",re.UNICODE)
CONNECTORS={"the","this","that","under","of","to","and","or","by","in","as","from","see",
            "except","including","with","pursuant","notwithstanding","subject","for","amendment","amendments"}

def norm(s):return " ".join(s.casefold().split())
def number(s):
    s=s.upper()
    return ("A" if s.startswith("A") else "")+str(int(s.lstrip("A")))

def registry(sources):
    by_title=defaultdict(list);by_number=defaultdict(list);unresolved=[]
    for p in sorted(sources.blobs):
        if not p.endswith("/README.md"):continue
        folder=p.rsplit("/",1)[0];f=FOLDER.fullmatch(folder)
        if not f:continue
        got=sources.get(p);h=HEADING.fullmatch(got[0][0]) if got and got[0] else None
        if h is None or number(h[2])!=number(f[1]):
            unresolved.append({"path":p,"reason":"title_or_folder_number_unconfirmed"});continue
        rec={"title":h[1],"number":number(h[2]),"path":p,"blob":got[1],"line":1}
        by_title[norm(h[1])].append(rec);by_number[rec["number"]].append(rec)
    return by_title,by_number,unresolved

def compile_titles(by_title):
    tails=defaultdict(list)
    for k,records in by_title.items():
        tokens=k.split()
        if not tokens:continue
        pattern=re.compile(r"(?<![\w])"+r"\s+".join(re.escape(t) for t in tokens)+r"\s*$",re.I)
        tails[tokens[-1]].append((k,pattern,records))
    for tail in tails:tails[tail].sort(key=lambda r:-len(r[0]))
    return tails

def resolve_prefix(line,lower,start,tails):
    text=line[lower:start].rstrip()
    if not text:return "title_not_matched",None,None
    last=text.split()[-1].casefold()
    # The last title token is normally its year. No approximate title matching.
    hits=[]
    for k,rx,records in tails.get(last,[]):
        m=rx.search(text)
        if m:hits.append((k,m,records))
    if not hits:return "title_not_matched",None,None
    longest=max(len(k) for k,_,_ in hits)
    best=[(k,m,rs) for k,m,rs in hits if len(k)==longest]
    if len(best)!=1:return "title_ambiguous",None,None
    k,m,rs=best[0]
    a=lower+m.start();b=lower+m.end()
    preceding=text[:m.start()]
    # An unknown capitalized word immediately preceding the known suffix
    # may be part of a longer title. Retain as unresolved rather than guessing.
    w=re.search(r"([^\W\d_]+)\s+$",preceding)
    if w and w[1][:1].isupper() and w[1].casefold() not in CONNECTORS:
        return "title_boundary_uncertain",None,span(line,a,b)
    if len(rs)!=1:return "title_ambiguous",None,span(line,a,b)
    return "title_resolved",rs[0],span(line,a,b)

def classify(row,rec,by_number):
    if rec is None:return row["resolution"]
    if len(by_number[rec["number"]])!=1:return "title_number_identity_ambiguous"
    observed=row["observed_number"]
    if observed==rec["number"]:return "literal_concordance"
    if len(by_number.get(observed,[]))==1:return "literal_disagreement"
    return "literal_disagreement_number_unindexed_or_ambiguous"

def scan(sources):
    titles,numbers,unresolved=registry(sources);tails=compile_titles(titles)
    _,files,_,_,_=inventory(sources);rows=[];seen=set()
    for path,folder,kind in files:
        lines,blob,digest=sources.get(path)
        flags=source_context(lines,kind)
        for i,line in enumerate(lines):
            if i==0 and line.startswith("#"):continue
            lower=0
            for hit in BRACKET.finditer(line):
                state,rec,title_span=resolve_prefix(line,lower,hit.start(),tails)
                observed=number(hit["number"])
                row={"source_path":path,"source_blob":blob,"source_sha256":digest,
                     "line":i+1,"bracket_span":span(line,hit.start(),hit.end()),
                     "number_span":span(line,hit.start("number"),hit.end("number")),
                     "observed_number":observed,"resolution":state,"title_span":title_span,
                     "source_class":kind,"context":flags.get(i,"unreviewed_provision_text"),
                     "expected_identity":rec,"observed_number_identities":numbers.get(observed,[]),
                     "legal_effect":"unresolved","legal_replay_eligible":False}
                row["status"]=classify(row,rec,numbers)
                row["id"]=sha256(canonical(row));require(row["id"] not in seen,"bracket identity collision")
                seen.add(row["id"]);rows.append(row);lower=hit.end()
    counts=Counter(r["status"] for r in rows)
    require(sum(counts.values())==len(rows),"bracket conservation")
    return rows,{"files_screened":len(files),"registered_title_keys":len(titles),
                 "registered_number_keys":len(numbers),"unresolved_inventory_rows":len(unresolved),
                 "explicit_bracket_cues":len(rows),"statuses":dict(counts),
                 "mismatch_candidates":sum(v for k,v in counts.items() if k.startswith("literal_disagreement")),
                 "confirmed_legal_defects":0,"legal_replay_eligible":0},unresolved

def pin(sources,e):
    x=sources.get(e["path"])
    require(x is not None and x[1]==e["blob"],"source pin drift "+e["path"])
    return x[0]

def controls(sources,rows,prior,manifest):
    require(manifest["version"]=="v0.55" and manifest["corpus_revision"]==PIN,"manifest identity")
    c=manifest["case"];a=c["source"];p=pin(sources,a)
    require("Customs Act 1967 [Act 438]" in p[a["line"]-1],"mismatch source drift")
    p2=pin(sources,c["same_document_control"])
    require("Customs Act 1967 [Act 235]" in p2[c["same_document_control"]["line"]-1],"same document control")
    require(pin(sources,c["expected_identity"])[0]=="# Customs Act 1967 [Act 235]","expected identity drift")
    require(pin(sources,c["observed_identity"])[0]=="# Free Zones Act 1990 [Act 438]","observed identity drift")
    hits=[r for r in rows if r["source_path"]==a["path"] and r["line"]==a["line"]]
    require(len(hits)==1 and hits[0]["status"]=="literal_disagreement" and
            hits[0]["expected_identity"]["number"]=="235" and hits[0]["observed_number"]=="438","mismatch control")
    same=[r for r in rows if r["source_path"]==c["same_document_control"]["path"] and
          r["observed_number"]=="235"]
    require(len(same)==1 and same[0]["status"]=="literal_concordance","same-document concordance control")
    later=c["later_principal_observation"];ls=pin(sources,later["source"])
    l=ls[later["source"]["line"]-1]
    require(re.search(r"“value” in relation to imported goods.*section 2 of the Customs Act 1967\.",l) is not None and
            "Customs Act 1967 [Act 438]" not in l,"later principal observation drift")
    require(later["verification"]=="page_images_reviewed" and later["authenticity_disclaimer"] is True and
            c["correction_instrument"]=="unverified","later authority gate")
    q=manifest["later_match_control"];pin(sources,q)
    neg=[r for r in rows if r["source_path"]==q["path"] and r["line"]==q["line"]]
    require(len(neg)==1 and neg[0]["status"]=="literal_concordance" and
            neg[0]["expected_identity"]["number"]==q["number"],"Act778 later match control")
    prev=[r for r in prior["named_references"] if r["binding"]=="title_number_disagree"]
    require(len(prev)==1 and prev[0]["source_path"]==a["path"] and prev[0]["line"]==a["line"],"prior control drift")
    x=hits[0];ra,rb=prev[0]["reference_span"]["codepoints"];ba,bb=x["bracket_span"]["codepoints"]
    require(ra<=ba<bb<=rb,"prior reference span does not cover bracket")
    require(c["source_observation"]["verification"]=="page_images_reviewed" and
            c["source_observation"]["pdf_pages"]==[7,34],"manual image control")
    return {"source_reviewed_mismatch_id":x["id"],"same_document_match_id":same[0]["id"],
            "later_act778_match_id":neg[0]["id"],"prior_v47_reference_id":prev[0]["id"],
            "reviewed_case":c,"legal_effect":"unresolved","legal_replay_eligible":False}

def lean_text(rows):
    mismatch=[r for r in rows if r["status"].startswith("literal_disagreement")]
    out=["-- Finite literal number disagreement witnesses, not legal effect.",
         "namespace TitleNumberV55","set_option maxRecDepth 10000","set_option maxHeartbeats 5000000",
         "def equalNumber (a b : String) : Bool := a == b",
         'theorem known_match : equalNumber "671" "671" = true := by decide']
    index=[]
    for r in mismatch:
        a=r["expected_identity"]["number"];b=r["observed_number"];require(a!=b,"invalid mismatch")
        name="w_"+r["id"]
        out.append(f"theorem {name} : equalNumber {json.dumps(a)} {json.dumps(b)} = false := by decide")
        index.append({"observation_id":r["id"],"theorem":name})
    out+=["end TitleNumberV55",""]
    return "\n".join(out),index

class Tests(unittest.TestCase):
    def setup_index(self):
        n={"customs act 1967":[{"title":"Customs Act 1967","number":"235"}],
           "free zones act 1990":[{"title":"Free Zones Act 1990","number":"438"}]}
        return compile_titles(n)
    def test_mismatch(self):
        s="under section 2 of the Customs Act 1967 [Act 438]"
        b=next(BRACKET.finditer(s));status,rec,sp=resolve_prefix(s,0,b.start(),self.setup_index())
        self.assertEqual(status,"title_resolved")
        self.assertEqual(rec["number"],"235")
        self.assertEqual(classify({"observed_number":"438","resolution":status},rec,{"235":[1],"438":[2]}),"literal_disagreement")
    def test_boundary(self):
        s="Unregistered Customs Act 1967 [Act 438]"
        b=next(BRACKET.finditer(s))
        self.assertEqual(resolve_prefix(s,0,b.start(),self.setup_index())[0],"title_boundary_uncertain")
    def test_longest(self):
        t=compile_titles({"act 1967":[{"number":"1"}],"customs act 1967":[{"number":"235"}]})
        s="the Customs Act 1967 [Act 235]";b=next(BRACKET.finditer(s))
        self.assertEqual(resolve_prefix(s,0,b.start(),t)[1]["number"],"235")
    def test_standalone(self):
        s="(Deleted by [Act A1594])";b=next(BRACKET.finditer(s))
        self.assertEqual(resolve_prefix(s,0,b.start(),self.setup_index())[0],"title_not_matched")
    def test_ambiguous(self):
        t=compile_titles({"customs act 1967":[{"number":"1"},{"number":"2"}]})
        s="Customs Act 1967 [Act 235]";b=next(BRACKET.finditer(s))
        self.assertEqual(resolve_prefix(s,0,b.start(),t)[0],"title_ambiguous")

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    p.add_argument("--dvns",type=Path);p.add_argument("--output",type=Path);p.add_argument("--lean",type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.dvns,a.output,a.lean)),"missing inputs")
    sources=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw=a.dvns.read_bytes();d=json.loads(raw)
    require(d["version"]=="v0.47" and d["corpus_revision"]==PIN and d["research_revision"]==rev,"v47 input pin")
    mr=MANIFEST.read_bytes();m=json.loads(mr)
    rows,counts,unresolved=scan(sources)
    checked=controls(sources,rows,d,m);generated,proof=lean_text(rows)
    counts["generated_mismatch_witnesses"]=len(proof);counts["manual_pdf_reviewed_cases"]=1
    require(len(proof)==counts["mismatch_candidates"],"proof count drift")
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=sources.root and sources.root not in x.parents for x in out),"unsafe output")
    report={"version":"v0.55","corpus_revision":PIN,"research_revision":rev,
            "scope":"Literal bracketed Act identities in supported provision files, exact title registry only.",
            "input_hashes":{"v47":sha256(raw),"manifest":sha256(mr)},"counts":counts,
            "observations":rows,"unresolved_inventory":unresolved,"controls":checked,
            "proof_index":proof,"lean_sha256":sha256(generated.encode())}
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,indent=2,ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(generated)
    # Metadata-only list lets the reviewers prioritize the resulting cases.
    candidates=[{"source_path":r["source_path"],"line":r["line"],"title":r["expected_identity"]["title"],
                 "expected":r["expected_identity"]["number"],"observed":r["observed_number"],
                 "status":r["status"]} for r in rows if r["status"].startswith("literal_disagreement")]
    print(json.dumps({"counts":counts,"mismatch_candidates":candidates,
                      "report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
