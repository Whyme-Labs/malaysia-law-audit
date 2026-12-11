#!/usr/bin/env python3
"""Independent source-span and calendar replay of v69, with source review.

This checks the pinned extraction, not legal validity or statistical accuracy
against original Gazettes. Independent narrow line discovery on withheld paths
is retained as a review queue, never promoted to whole-instrument conclusions.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import re
import unittest
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from reference_spans import ROOT, PIN, canonical, git, require, sha256
from reference_context_v30 import Sources

MONTH_GROUPS = (
    ("january", "januari"), ("february", "februari"), ("march", "mac"),
    ("april",), ("may", "mei"), ("june", "jun"), ("july", "julai"),
    ("august", "ogos"), ("september",), ("october", "oktober"),
    ("november",), ("december", "disember"),
)
MONTH = {token:n for n, group in enumerate(MONTH_GROUPS,1) for token in group}
MALAY_ONLY = {token for group in MONTH_GROUPS for token in group[1:]}
DATE_PATTERN = r"[0-9]{1,2}\s+[A-Za-z]+\s+[0-9]{4}"
DIRECT_LINE = re.compile(
    r"^\s*(?:1\.\s*(?:\([12]\)\s*)?|\(2\)\s+)"
    r"(?:this\s+(?:order|notification|proclamation|direction|rule|regulation|instrument|by-law)"
    r"|these\s+(?:rules|regulations|by-laws|orders|directions))\s+"
    r"(?P<verb>(?:(?:is|are|shall be)\s+deemed\s+to\s+have\s+come|shall\s+come|comes|come)"
    r"\s+into\s+(?:operation|force))\s+(?:on|from)\s+(?P<date>"+DATE_PATTERN+r")\.\s*$", re.I)
EXPECTED = {
    "unsupported_or_multiple_temporal_clauses":578,
    "single_explicit_date":3402,
    "outside_exact_heading":1733,
    "prior_period_or_scope":522,
    "no_active_temporal_cue":9,
}
CASE_PATH="subsidiary/2012/pua-0491-customs-prohibition-of-exports-order/"
CLAUSE_SHA="02157b4a9aac167d1533a8d6e8f504763918e3e2"
README_SHA="3f4a88de796578c0c5e3b276c7102ce12ce124c0"
PARA3_SHA="e297ac1b7904a3ea07e1321395cbd9b0e4b7cee7"
PARA9_SHA="c3e9576daeef6725b9d82f86488e7a74f2138af9"
MIRROR="https://www.env.go.jp/en/recycle/asian_net/Country_Information/Law_N_Regulation/Malaysia/pua_20121231_Larangan%20Export.pdf"
PRIMARY="https://www.customs.gov.my/ms/ip/ip_co1/Pengedaran%20Perintah%20Bil%202%282013%29/pua_20121231_Larangan%20Export.pdf"
SECONDARY="https://www.ctim.org.my/file/Jan%202013/e-CTIM%2012%20of%202013%20-%20Customs%20%28Prohibition%20of%20Imports%29%20%20Customs%20%28Prohibition%20of%20Exports%29%20Order%202012%20%28F210113%29.pdf"
DEFAULT_SUFFIX="(the day after its publication in the Gazette; it names no other day (Interpretation Acts 1948 and 1967 [Act 388], s. 19(1)))."
NAMED_SUFFIX="(the day the instrument itself names for its coming into operation)."

def norm(s):
    return " ".join(s.split())

def independent_date(s):
    d,m,y=s.lower().split()
    require(d.isascii() and d.isdecimal() and y.isascii() and y.isdecimal() and len(y)==4,"invalid date tokens")
    require(m in MONTH,"unknown month token")
    return date(int(y),MONTH[m],int(d)),m

def read_span(line, sp):
    a,b=sp["codepoints"]; x,y=sp["utf8_bytes"]
    require(type(a) is int and type(b) is int and 0<=a<b<=len(line),"bad codepoint bounds")
    raw=line.encode("utf-8")
    require(type(x) is int and type(y) is int and 0<=x<y<=len(raw),"bad byte bounds")
    require(len(line[:a].encode("utf-8"))==x and len(line[:b].encode("utf-8"))==y,"byte offset drift")
    require(raw[x:y]==line[a:b].encode("utf-8"),"span byte mismatch")
    return line[a:b]

def restore(lines,parts):
    require(bool(parts),"empty source parts")
    prev=0;out=[]
    for p in parts:
        n=p["line"]
        require(type(n) is int and prev<n<=len(lines),"bad span line order")
        out.append(read_span(lines[n-1],p["span"]))
        prev=n
    return " ".join(out)

def make_span(l,a,b):
    require(0<=a<b<=len(l),"invalid bounds")
    return {"codepoints":[a,b],"utf8_bytes":[len(l[:a].encode("utf-8")),len(l[:b].encode("utf-8"))]}

def exact_id(row):
    body={k:v for k,v in row.items() if k!="id"}
    return sha256(canonical(body))

def read_metadata(lines, m):
    # Independently reconstruct the two recognized metadata forms from the
    # selected assertion and publication lines; no import of v69 parser.
    header=[]
    for l in lines:
        if l.lstrip().startswith("|"):break
        header.append(l)
    assertions=[i for i,l in enumerate(header,1) if l.lstrip().lower().startswith("in force:")]
    require(assertions==[m["assertion_line"]],"metadata assertion multiplicity")
    a=m["assertion_line"]
    text=read_span(lines[a-1],m["assertion_span"])
    require(text==lines[a-1].strip(),"partial assertion")
    head,tail=text.split(":",1)
    require(head.lower()=="in force","wrong metadata prefix")
    date_text,suffix=tail.strip().split(" ",1)
    md=date.fromisoformat(date_text)
    require(md.isoformat()==m["start"],"metadata date drift")
    require((m["kind"],suffix)==("default_no_named_day",DEFAULT_SUFFIX) or
            (m["kind"],suffix)==("instrument_named_day",NAMED_SUFFIX),"metadata rationale drift")
    pub_line=m["publication_line"]
    require(type(pub_line) is int and 0<pub_line<=len(header),"missing publication line")
    match=re.search(r"as published in the Federal Government Gazette on (\d{4}-\d{2}-\d{2})\b",lines[pub_line-1],re.I)
    require(match is not None,"missing publication date")
    pub=date.fromisoformat(match[1])
    require(pub.isoformat()==m["publication"],"publication date drift")
    if m["kind"]=="default_no_named_day":
        require((md-pub).days==1 and m["default_publication_delta_days"]==1,"default arithmetic drift")
    return md,pub

def independent_line_hits(lines):
    out=[]
    for i,l in enumerate(lines,1):
        h=DIRECT_LINE.fullmatch(l)
        if h is None:continue
        try:d,m=independent_date(h["date"])
        except (ValueError,OverflowError):continue
        out.append({"line":i,"date":d.isoformat(),"month_token_language":"malay_only" if m in MALAY_ONLY else "english_or_shared",
                    "clause_span":make_span(l,h.start(),h.end()),
                    "date_span":make_span(l,*h.span("date")),
                    "predicate_span":make_span(l,*h.span("verb"))})
    return out

def check_row(sources,r):
    require(r["id"]==exact_id(r),"row ID drift")
    lines,blob,digest=sources.get(r["source_path"])
    require((blob,digest)==(r["source_blob"],r["source_sha256"]),"source pin drift")
    mlines,mblob,mdigest=sources.get(r["metadata_path"])
    require((mblob,mdigest)==(r["metadata_blob"],r["metadata_sha256"]),"metadata pin drift")
    md,pub=read_metadata(mlines,r["metadata"])
    for cue in r["cue_blocks"]:
        whole=restore(lines,cue["source_parts"])
        for c in cue["cue_parts"]:
            require(norm(restore(lines,c)) in norm(whole),"cue not contained in block")
        if cue["candidate"]:
            c=cue["candidate"]
            dates=restore(lines,c["date_parts"])
            verbs=restore(lines,c["verb_parts"])
            d,_=independent_date(dates)
            require(d.isoformat()==c["date"],"candidate date drift")
            require(norm(dates) in norm(whole) and norm(verbs) in norm(whole),"candidate not contained in block")
            require(("deemed" in verbs.lower())==(c["predicate"]=="deemed_commencement"),"predicate drift")
    require(r["legal_replay_eligible"] is False,"legal replay unexpectedly enabled")
    c=r["candidate"];diag=r["diagnostics"]
    if c is None:
        require(diag["date_comparison"]=="withheld" and diag["date_delta_days"] is None,"withheld comparison drift")
        return lines,None,None
    require(r["status"]=="single_explicit_date","candidate status drift")
    active=[x for x in r["cue_blocks"] if x["classification"]!="title_only"]
    require(len(active)==1 and active[0]["classification"]=="dated" and active[0]["candidate"]==c,"candidate cue binding")
    whole=norm(restore(lines,active[0]["source_parts"]))
    dt=norm(restore(lines,c["date_parts"]))
    verb=norm(restore(lines,c["verb_parts"]))
    # Verify an independently delimited exact date tail. This verifies source
    # consistency but is not an independent semantic judgement of the full clause.
    require(whole.endswith(dt+"."),"date not terminal")
    lead=whole[:-(len(dt)+1)].rstrip()
    require(lead.lower().endswith(verb.lower()+" on") or lead.lower().endswith(verb.lower()+" from"),"predicate/date boundary")
    d,month=independent_date(dt)
    delta=(md-d).days
    require(delta==diag["date_delta_days"] and diag["date_comparison"]==("match" if delta==0 else "mismatch"),"date comparison drift")
    rationale=r["metadata"]["kind"]=="default_no_named_day"
    require((diag["default_rationale"]=="contradicted_by_explicit_date")==rationale,"default rationale diagnostic drift")
    return lines,d,month

def source_review(sources,rows):
    r=next(x for x in rows if x["source_path"]==CASE_PATH+"para-001.md")
    require((r["source_blob"],r["metadata_blob"])==(CLAUSE_SHA,README_SHA),"A491 source pin")
    require(r["candidate"]["date"]=="2013-03-01" and r["metadata"]["start"]=="2013-01-01" and
            r["diagnostics"]["date_delta_days"]==-59,"A491 calendar drift")
    ls,blob,digest=sources.get(CASE_PATH+"para-003.md")
    require(blob==PARA3_SHA,"A491 para3 pin")
    labels=[]
    for i,l in enumerate(ls,1):
        h=re.match(r"^\(([a-z])\)\s+",l)
        if h:labels.append({"label":h[1],"line":i,"span":make_span(l,1,2)})
    require([x["label"] for x in labels]==["a","b","b"],"A491 label sequence drift")
    para9,p9blob,p9digest=sources.get(CASE_PATH+"para-009.md")
    require(p9blob==PARA9_SHA,"A491 para9 pin")
    lexical=[]
    for i,l in enumerate(para9,1):
        for h in re.finditer(r"\bimportation\b",l,re.I):
            lexical.append({"line":i,"span":make_span(l,*h.span()),"token":h[0]})
    require(len(lexical)==1 and not any(re.search(r"\bexportation\b",l,re.I) for l in para9),"A491 savings token drift")
    cases=[
      {"kind":"commencement_metadata_discrepancy","prior_id":r["id"],
       "source_path":r["source_path"],"source_blob":CLAUSE_SHA,"metadata_blob":README_SHA,
       "publication":"2012-12-31","stated_date":"2013-03-01","metadata_date":"2013-01-01","delta_days":-59,
       "month_token":"Mac","primary_source":{"url":PRIMARY,"pages":[1,2,6],"verification":"bilingual_indexed_text_reviewed_images_unavailable"},
       "secondary_source":{"url":SECONDARY,"page":2,"date":"2013-01-21","verification":"page_image_reviewed"},
       "page_image_review":{"url":MIRROR,"pages":[1,2,6],"verification":"bilingual_gazette_images_reviewed_on_government_mirror"},
       "finding":"pinned_metadata_contradicted_by_bilingual_gazette_images_and_secondary_source",
       "legal_effect":"unresolved","legal_replay_eligible":False},
      {"kind":"bilingual_label_sequence_candidate","source_path":CASE_PATH+"para-003.md","source_blob":blob,"source_sha256":digest,
       "english_extracted_labels":labels,"english_hosted_indexed_labels":["a","b","b"],"malay_hosted_indexed_labels":["a","b","c"],
       "primary_source":{"url":PRIMARY,"pages":[2,3,6],"verification":"bilingual_indexed_text_reviewed_images_unavailable"},
       "page_image_review":{"url":MIRROR,"pages":[2,3,6],"verification":"bilingual_gazette_images_reviewed_on_government_mirror"},
       "finding":"page_image_confirmed_duplicate_english_label_and_malay_distinct_labels",
       "legal_effect":"unresolved","legal_replay_eligible":False},
      {"kind":"bilingual_trade_direction_discrepancy","source_path":CASE_PATH+"para-009.md",
       "source_blob":p9blob,"source_sha256":p9digest,"english_tokens":lexical,
       "english_direction":"importation","malay_direction":"pengeksportan",
       "normalized_english_direction":"import","normalized_malay_direction":"export",
       "page_image_review":{"url":MIRROR,"pages":[5,8],"verification":"bilingual_gazette_images_reviewed_on_government_mirror"},
       "finding":"page_image_confirmed_different_trade_direction_in_savings_clause",
       "legal_effect":"unresolved","legal_replay_eligible":False}
    ]
    for c in cases:c["id"]=exact_id(c)
    return cases

def replay(sources,prior):
    rows=prior["rows"];paths={p for p in sources.blobs if p.startswith("subsidiary/") and
        re.fullmatch(r"(?:para|reg|rule|order)-0*1\.md",p.rsplit("/",1)[-1])}
    require(len(paths)==len(rows)==len({r["source_path"] for r in rows})==6244,"inventory denominator")
    require(paths=={r["source_path"] for r in rows},"inventory mismatch")
    require(len({r["id"] for r in rows})==6244,"row ID denominator")
    require(Counter(r["status"] for r in rows)==EXPECTED,"v69 status drift")
    require(len({p["id"] for r in rows for p in r["prior_links"] if p["id"] is not None})==526,"prior link denominator")
    review=[];withheld=[];months=[];matched=0;compared=0;direct_matches=0;accepted_not_direct=0
    for r in rows:
        lines,d,month=check_row(sources,r)
        hits=independent_line_hits(lines)
        if d is not None:
            compared+=1
            same=[x for x in hits if x["date"]==d.isoformat()]
            if len(same)==1:direct_matches+=1
            else:accepted_not_direct+=1
            if month in MALAY_ONLY:
                months.append({"prior_id":r["id"],"path":r["source_path"],"instrument":r["instrument_key"],"date":d.isoformat(),"month_token":month})
            if r["diagnostics"]["date_comparison"]=="match":matched+=1
            if r["diagnostics"]["date_comparison"]=="mismatch" or r["diagnostics"]["default_rationale"]=="contradicted_by_explicit_date":
                review.append({"prior_id":r["id"],"path":r["source_path"],"instrument":r["instrument_key"],
                  "date":d.isoformat(),"metadata_date":r["metadata"]["start"],"diagnostics":r["diagnostics"],
                  "source_blob":r["source_blob"],"metadata_blob":r["metadata_blob"]})
        elif hits:
            # Independent line grammar has no authority to assign instrument
            # scope if the baseline withheld it. Keep all hits, not just discrepancies.
            m=r["metadata"]["start"]
            for h in hits:
                h["literal_delta_days"]=(date.fromisoformat(m)-date.fromisoformat(h["date"])).days
            withheld.append({"prior_id":r["id"],"path":r["source_path"],"instrument":r["instrument_key"],
                "status":r["status"],"source_blob":r["source_blob"],"metadata_blob":r["metadata_blob"],
                "metadata_kind":r["metadata"]["kind"],"line_candidates":hits,
                "disposition":"review_only_scope_unresolved","legal_replay_eligible":False})
    require(compared==3402 and matched==3401 and len(review)==2,"comparison denominator")
    require(direct_matches+accepted_not_direct==compared,"independent recognizer conservation")
    require(sum(len(r["cue_blocks"]) for r in rows)==4997,"cue denominator")
    sample=[]
    # Deterministic, status-stratified review queue, not a random sample of
    # legal accuracy and not an external false-positive estimate.
    for status in sorted(EXPECTED):
        group=sorted((r for r in rows if r["status"]==status),
            key=lambda r:hashlib.sha256(("v70-sample:"+r["source_path"]).encode()).hexdigest())
        for r in group[:min(20,len(group))]:
            sample.append({"prior_id":r["id"],"path":r["source_path"],"status":status,"instrument":r["instrument_key"],
                "source_blob":r["source_blob"],"metadata_blob":r["metadata_blob"],"candidate":r["candidate"],
                "metadata":r["metadata"],"diagnostics":r["diagnostics"],"external_review":"pending"})
    return {"paths_replayed":len(rows),"cue_blocks_replayed":4997,"accepted_date_tokens_replayed":compared,
        "date_matches":matched,"date_mismatches":compared-matched,"default_rationale_candidates":len(review),
        "default_publication_arithmetic_replayed":1904,"prior_ids_linked":526,
        "independent_single_line_agreement":direct_matches,"accepted_outside_narrow_line_recognizer":accepted_not_direct,
        "accepted_malay_only_month_tokens":len(months),"withheld_paths_with_independent_line_hits":len(withheld),
        "withheld_line_hits":sum(len(x["line_candidates"]) for x in withheld),
        "sample_size":len(sample),"confirmed_legal_defects":0,"legal_replay_eligible":0},review,withheld,months,sample

def lean_text(counts,review,cases):
    out=["-- Calendar and finite source-token predicates only.","namespace IndependentReplayV70V71",
      "theorem paths_conserved : (3402 : Nat) + 2842 = 6244 := by decide",
      "theorem date_conserved : (3401 : Nat) + 1 = 3402 := by decide",
      f"theorem recognizer_conserved : ({counts['independent_single_line_agreement']} : Nat) + {counts['accepted_outside_narrow_line_recognizer']} = 3402 := by decide",
      "theorem english_duplicate_label : ([1,2,2] : List Nat).Nodup = False := by decide",
      "theorem malay_label_sequence_distinct : ([1,2,3] : List Nat).Nodup := by decide"]
    # Nodup is a proposition; use a negated proposition rather than equality to False.
    out[-2]="theorem english_duplicate_label : ¬ ([1,2,2] : List Nat).Nodup := by decide"
    out += ["inductive TradeDirection where | imports | exports deriving DecidableEq",
            "theorem savings_direction_discrepancy : TradeDirection.imports ≠ TradeDirection.exports := by decide"]
    for r in review:
        a=date.fromisoformat(r["date"]).toordinal();b=date.fromisoformat(r["metadata_date"]).toordinal()
        out.append(f"theorem d_{r['prior_id']} : ({b} : Int) - {a} = ({r['diagnostics']['date_delta_days']} : Int) := by decide")
    out+=["end IndependentReplayV70V71",""]
    return "\n".join(out)

class Tests(unittest.TestCase):
    def test_dates(self):
        self.assertEqual(independent_date("1 Mac 2013")[0],date(2013,3,1))
        self.assertEqual(independent_date("29 February 2024")[0],date(2024,2,29))
        with self.assertRaises(ValueError):independent_date("29 February 2023")
        with self.assertRaises(ValueError):independent_date("1 Foo 2024")
    def test_spans(self):
        s="é Mac 2013";sp=make_span(s,2,5)
        self.assertEqual(read_span(s,sp),"Mac")
        with self.assertRaises(ValueError):read_span(s,{"codepoints":[2,5],"utf8_bytes":[2,5]})
        self.assertEqual(restore(["1 Mac","2013"],[{"line":1,"span":make_span("1 Mac",0,5)},{"line":2,"span":make_span("2013",0,4)}]),"1 Mac 2013")
    def test_narrow_recognizer(self):
        self.assertEqual(independent_line_hits(["(2) This Order comes into operation on 1 Mac 2013."])[0]["date"],"2013-03-01")
        for l in ["(2) This Order comes into operation on 31 April 2024.",
          "(2) Except paragraph 2, this Order comes into operation on 1 January 2024.",
          "(2) This Order comes into operation on 1 January 2024, subject to paragraph 2.",
          "(2) This Order has effect from 1 January 2024."]:
            self.assertEqual(independent_line_hits([l]),[])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus",nargs="?",type=Path);p.add_argument("--prior",type=Path)
    p.add_argument("--output",type=Path);p.add_argument("--lean",type=Path);p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.prior,a.output,a.lean)),"missing inputs")
    src=Sources(a.corpus);raw=a.prior.read_bytes();prior=json.loads(raw);rev=git(ROOT,"rev-parse","HEAD")
    require(prior["version"]=="v0.69" and prior["corpus_revision"]==PIN and prior["research_revision"]==rev,"prior revision drift")
    counts,review,withheld,months,sample=replay(src,prior)
    cases=source_review(src,prior["rows"])
    lean=lean_text(counts,review,cases)
    report={"version":"v0.71","research_revision":rev,"corpus_revision":PIN,"prior_sha256":sha256(raw),
      "counts":counts,"preserved_v69_ids":[r["id"] for r in prior["rows"]],"rationale_review":review,
      "withheld_line_review_queue":withheld,"malay_only_month_candidates":months,
      "stratified_review_sample":sample,"source_review":cases,"lean_sha256":sha256(lean.encode()),
      "limits":"Source replay is not external adjudication; no false-positive estimate or legal validity claim. Customs-hosted indexed text corroborated; bilingual Gazette page images reviewed on Japan Ministry of Environment mirror. No authenticated bytes, correction-history completeness or legal effect asserted."}
    paths=[a.output.resolve(),a.lean.resolve()]
    require(len(set(paths))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in paths),"unsafe output")
    with paths[0].open("x",encoding="utf-8") as f:json.dump(report,f,indent=2,ensure_ascii=False);f.write("\n")
    with paths[1].open("x",encoding="utf-8") as f:f.write(lean)
    priority=[{"instrument":r["instrument"],"path":r["path"],"status":r["status"],"metadata_kind":r["metadata_kind"],
       "dates":[[h["date"],h["literal_delta_days"]] for h in r["line_candidates"]]}
       for r in withheld if any(h["literal_delta_days"]!=0 for h in r["line_candidates"])]
    print(json.dumps({"counts":counts,"rationale_review":review,"malay_only_month_candidates":months,
       "withheld_mismatch_candidates":priority[:100],"source_review_ids":[c["id"] for c in cases],
       "report_sha256":sha256(paths[0].read_bytes())},indent=2))

if __name__=="__main__":main()
