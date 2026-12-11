#!/usr/bin/env python3
"""Dated Act identities and conservative title resolution.

A literal historical identity is not proof of an operative reference.
The baseline observations and every mismatch ID remain unchanged.
"""
from __future__ import annotations
import argparse
import json
import re
import unittest
from collections import Counter,defaultdict
from datetime import date
from pathlib import Path
from reference_spans import ROOT,PIN,canonical,git,require,sha256
from reference_context_v30 import Sources
from dvns_audit_v47 import span
from dated_repeal_v48 import metadata_dates
from title_number_v55 import BRACKET,CONNECTORS,registry as registry55,scan as scan55,number

MANIFEST=ROOT/"formal/temporal-identity-evidence-v57.json"
UNRESOLVED={"title_not_matched","title_ambiguous","title_boundary_uncertain","title_number_identity_ambiguous"}
MISMATCH=lambda r:r["status"].startswith("literal_disagreement")
DEFINITION=re.compile(r'“Professional Quantity Surveyor”\s+has the same meaning assigned to it in the Quantity Surveyors Act 1967\s+\[Act 438\]',re.I)
NEW_CODES={"supplemental_identity_concordance":1,"supplemental_historical_alias":2,
           "typographic_title_concordance":3,"expanded_title_number_disagreement":4,
           "title_variant_ambiguous":5,"still_unresolved":6,"supplemental_revised_alias":7}

def normalized(s):
    # Only typography changes. Preserve all words, apostrophe position,
    # parentheses, punctuation and digits; do not singularize or edit spelling.
    s=s.casefold().replace("’","'").replace("‘","'")
    s=re.sub(r"[‐‑‒–—−]","-",s)
    s=re.sub(r"\s*-\s*","-",s)
    return " ".join(s.split())

def title_pattern(title):
    t=normalized(title)
    bits=[]
    for ch in t:
        if ch==" ":bits.append(r"\s+")
        elif ch=="'":bits.append(r"['’‘]")
        elif ch=="-":bits.append(r"\s*[-‐‑‒–—−]\s*")
        else:bits.append(re.escape(ch))
    return re.compile(r"(?<![\w])"+"".join(bits)+r"\s*$",re.I)

def build_index(registered,supplemental):
    by_key=defaultdict(list)
    for values in registered.values():
        for row in values:
            by_key[normalized(row["title"])].append({**row,"basis":"pinned_title"})
    for row in supplemental:
        by_key[normalized(row["title"])].append({**row,"basis":"external_identity"})
    tails=defaultdict(list)
    for k,values in sorted(by_key.items()):
        # Index on trailing numeric/year token where possible. For titles
        # without a year use the last word, retaining punctuation.
        tail=re.search(r"[\w]+(?=[^\w]*$)",k)
        if tail:tails[tail.group()].append((k,title_pattern(k),values))
    return tails

def recover_prefix(line,lo,hi,index):
    s=line[lo:hi].rstrip()
    if not s:return None,None,"still_unresolved"
    tail=re.search(r"[\w]+(?=[^\w]*$)",s.casefold())
    if not tail:return None,None,"still_unresolved"
    hits=[]
    for k,rx,values in index.get(tail.group(),[]):
        h=rx.search(s)
        if h:hits.append((k,h,values))
    if not hits:return None,None,"still_unresolved"
    size=max(len(k) for k,_,_ in hits)
    best=[x for x in hits if len(x[0])==size]
    if len(best)!=1:return None,None,"title_variant_ambiguous"
    k,h,values=best[0]
    prefix=s[:h.start()]
    preceding=re.search(r"([^\W\d_]+)\s+$",prefix)
    if preceding and preceding[1][:1].isupper() and preceding[1].casefold() not in CONNECTORS:
        return None,None,"still_unresolved"
    # Retain same-title duplicate identities as ambiguous even when the
    # observed bracket would select one. Never force a number match.
    ids={(v["number"],v.get("path"),v["basis"]) for v in values}
    if len(ids)!=1:return None,None,"title_variant_ambiguous"
    row=values[0];a,b=lo+h.start(),lo+h.end()
    require(normalized(line[a:b])==k,"normalized title replay drift")
    return row,span(line,a,b),"resolved"

def pin(sources,e):
    got=sources.get(e["path"])
    require(got is not None and got[1]==e["blob"],"pin drift "+e["path"])
    if "line" in e:
        require(1<=e["line"]<=len(got[0]),"line drift")
        return got[0][e["line"]-1]
    return got[0]

def check_observation(sources,r):
    require(r["id"]==sha256(canonical({k:v for k,v in r.items() if k!="id"})),"baseline id drift")
    ls,blob,digest=sources.get(r["source_path"])
    require(blob==r["source_blob"] and digest==r["source_sha256"],"source pin drift")
    n=r["line"];require(1<=n<=len(ls),"source line")
    line=ls[n-1];a,b=r["bracket_span"]["codepoints"]
    require(span(line,a,b)==r["bracket_span"],"bracket span drift")
    h=BRACKET.fullmatch(line[a:b])
    require(h is not None and number(h["number"])==r["observed_number"],"bracket token drift")
    require(r["legal_replay_eligible"] is False,"baseline legal promotion")
    return line,a,b

def source_metadata(sources,r):
    p=r["source_path"].rsplit("/",1)[0]+"/README.md"
    got=sources.get(p)
    md=metadata_dates(got[0]) if got else metadata_dates([])
    return {"metadata":md,"evidence":sources.evidence(p) if got else None}

def alias_timing(md,alias):
    if md["date"] is None:return "source_metadata_date_unknown"
    d=date.fromisoformat(md["date"])
    if d<date.fromisoformat(alias["old_from"]):return "metadata_before_documented_old_number"
    if d<date.fromisoformat(alias["new_from"]):return "metadata_during_documented_old_number"
    return "metadata_on_or_after_renumbering"

def validate_manifest(sources,m):
    require(m["version"]=="v0.57" and m["corpus_revision"]==PIN,"manifest pin")
    aliases={}
    for a in m["aliases"]:
        key=(normalized(a["title"]),a["old"]);require(key not in aliases,"duplicate alias")
        require(date.fromisoformat(a["old_from"])<date.fromisoformat(a["new_from"]),"invalid alias interval")
        require(a["evidence"] in m["sources"],"missing alias evidence")
        if a["new_pin"]:
            require(pin(sources,{**a["new_pin"],"line":1})=="# "+a["title"]+" [Act "+a["new"]+"]","alias target pin")
        aliases[key]=a
    require({(a["old"],a["new"],a["new_from"]) for a in aliases.values()}==
            {("13","783","2016-11-17"),("409","784","2016-11-17"),("335","832","2021-12-01")},"alias inventory drift")
    require(pin(sources,m["identity_pins"]["act60"])=="# Legitimacy Act 1961 [Act 60]","Act60 identity drift")
    a1=pin(sources,m["identity_pins"]["act1"])
    require(any("to correct cross references" in l for l in a1) and
            any("to correct references to repealed laws" in l for l in a1),"Act1 gate drift")
    require(m["sources"]["labuan_en"]["as_at"]=="2022-06-10" and m["sources"]["labuan_bm"]["as_at"]=="2022-06-10" and
            m["sources"]["labuan_later"]["incorporates_through"]=="2025-04-23","version evidence drift")
    require(all(m["sources"][s]["verification"]=="page_images_reviewed" for s in
                ("labuan_en","labuan_bm","labuan_later","legitimacy","sd","engineers","bem","surveyors")),"page evidence drift")
    require(m["sources"]["scout"]["verification"]=="indexed_pdf_text_reviewed_image_blocked" and
            m["sources"]["society"]["verification"]=="indexed_pdf_text_reviewed_image_blocked","blocked evidence must remain explicit")
    require(len(m["supplements"])==10 and len({s["number"] for s in m["supplements"]})==10 and
            all(s["evidence"] in m["sources"] and s["operative_status"]=="not_inferred" and
                s["provision_inventory"]=="not_supplied" for s in m["supplements"]),"external identity scope")
    return aliases

def validate_lineage(sources,f):
    d=pin(sources,f["principal_declaration"])
    require("Registration of Engineers Act 1967 [Act 138]" in d and "principal Act" in d,"principal declaration drift")
    src=pin(sources,f["insertion_source"]);target=pin(sources,f["principal_source"])
    a=DEFINITION.search(src);b=DEFINITION.search(target)
    require(a is not None and b is not None and normalized(a.group())==normalized(b.group()),"definition lineage drift")
    ls=pin(sources,{k:v for k,v in f["insertion_source"].items() if k!="line"})
    n=f["insertion_source"]["line"]
    require(any("(h) by inserting after" in l for l in ls[max(0,n-4):n-1]),"insertion anchor drift")
    require(pin(sources,f["target_identity"])=="# Quantity Surveyors Act 1967 [Act 487]","target identity drift")
    require(f["original_pdf_verified"] is False,"original PDF overclaim")
    return sha256(canonical(normalized(a.group())))

def mismatch_dispositions(sources,d,m,aliases):
    all_mismatch={r["id"]:r for r in d["observations"] if MISMATCH(r)}
    require(len(all_mismatch)==9,"baseline mismatch inventory")
    out=[];families=[];used=set()
    for oid in m["raw_alias_ids"]:
        r=all_mismatch[oid];line,_,_=check_observation(sources,r)
        key=(normalized(r["expected_identity"]["title"]),r["observed_number"])
        a=aliases[key]
        require(r["expected_identity"]["number"]==a["new"],"historical alias identity")
        md=source_metadata(sources,r)
        out.append({"observation_id":oid,"disposition":"documented_historical_number",
                    "alias":a,"source_date":md,"timing":alias_timing(md["metadata"],a),
                    "legal_effect":"unresolved","legal_replay_eligible":False})
        require(oid not in used,"duplicate disposition");used.add(oid)
    for f in m["families"]:
        ids=f["observation_ids"]
        require(ids and len(ids)==len(set(ids)),"family observation inventory")
        evidence={**f,"legal_effect":"unresolved","legal_replay_eligible":False}
        if f["id"]=="engineers-a1479-s3h-act138-s2":
            evidence["definition_fingerprint"]=validate_lineage(sources,f)
            require(len(ids)==2,"lineage size")
        if f["id"]=="labuan-441-s2-solvency-declaration":
            require(f["note_number_repeated"] is True and f["original_insertion_verified"] is False,"Labuan evidence drift")
        for oid in ids:
            r=all_mismatch[oid];line,_,_=check_observation(sources,r)
            require(r["observed_number"]==f["old"] and r["expected_identity"]["number"]==f["expected"] and
                    r["expected_identity"]["title"]==f["title"],"family literal witness drift")
            require(oid not in used,"duplicate family assignment");used.add(oid)
            if f["id"]=="labuan-441-s2-solvency-declaration":
                require("“solvency declaration”" in line and "Statutory Declarations Act 1960 [Act 60]" in line,
                        "Labuan definition control")
                require(r["observed_number_identities"][0]["title"]=="Legitimacy Act 1961","Act60 collision")
            out.append({"observation_id":oid,"disposition":"source_supported_discrepancy_family",
                        "family_id":f["id"],"legal_effect":"unresolved","legal_replay_eligible":False})
        families.append(evidence)
    require(used==set(all_mismatch) and len(out)==9 and len(families)==3,"mismatch conservation")
    require(Counter(x["disposition"] for x in out)=={"documented_historical_number":5,"source_supported_discrepancy_family":4},"disposition counts")
    return out,families

def revised_alias(aliases,title,expected,observed):
    # A supplemental record can hold the predecessor rather than the revised number.
    a=aliases.get((normalized(title),expected))
    return a if a and a["old"]==expected and a["new"]==observed else None


def expand_unresolved(sources,d,m,aliases):
    registered,numbers,_=registry55(sources)
    # External records must actually be absent from the pinned registry.
    # If the baseline is updated, this milestone fails closed.
    require(all(not numbers.get(x["number"]) for x in m["supplements"]),"supplement now indexed")
    index=build_index(registered,m["supplements"])
    rows=[]
    for r in d["observations"]:
        if r["status"] not in UNRESOLVED:continue
        line,a,b=check_observation(sources,r)
        lo=max((h.end() for h in BRACKET.finditer(line[:a])),default=0)
        expected,ts,state=recover_prefix(line,lo,a,index)
        st=state;alias=None;md=None
        if expected:
            observed=r["observed_number"]
            if expected["number"]==observed:
                alias=aliases.get((normalized(expected["title"]),observed))
                if alias is not None:
                    st="supplemental_historical_alias";md=source_metadata(sources,r)
                else:st="supplemental_identity_concordance" if expected["basis"]=="external_identity" else "typographic_title_concordance"
            else:
                # A title number disagreement from the expanded grammar is
                # only a new review candidate, not an automatically fixed alias.
                alias=aliases.get((normalized(expected["title"]),observed))
                if alias and alias["new"]==expected["number"]:
                    st="supplemental_historical_alias";md=source_metadata(sources,r)
                else:
                    alias=revised_alias(aliases,expected["title"],expected["number"],observed)
                    if alias:
                        st="supplemental_revised_alias";md=source_metadata(sources,r)
                    else:st="expanded_title_number_disagreement";alias=None
        require(st in NEW_CODES,"unrecognized disposition")
        rows.append({"observation_id":r["id"],"source_path":r["source_path"],"line":r["line"],
                    "bracket_span":r["bracket_span"],"title_span":ts,"observed_number":r["observed_number"],
                    "old_status":r["status"],"disposition":st,"identity":expected,"alias":alias,
                    "source_date":md,"alias_timing":alias_timing(md["metadata"],alias) if md and alias else None,
                    "legal_effect":"unresolved","legal_replay_eligible":False})
    require(len(rows)==len({r["observation_id"] for r in rows})==1069,"unresolved denominator drift")
    # Independent real control: known absent Income Tax Act identity.
    controls=[r for r in rows if r["source_path"]=="acts/2000/608-finance-no-2/s-002.md" and r["observed_number"]=="53"]
    require(len(controls)==1 and controls[0]["disposition"]=="supplemental_identity_concordance","external recovery control")
    revised=[r for r in rows if r["source_path"]=="acts/2013/759-islamic-financial-services/s-002.md" and r["observed_number"]=="832"]
    require(len(revised)==1 and revised[0]["disposition"]=="supplemental_revised_alias","revised alias recovery control")
    return rows

def lean_text(dispositions,families,expanded,counts):
    out=["-- Finite identity/lineage observations, no operative legal conclusions.",
         "namespace TemporalIdentityV57","set_option maxRecDepth 10000","set_option maxHeartbeats 5000000",
         "def sameNumber (a b : String) : Bool := a == b",
         "def inOldInterval (d oldFrom newFrom : Nat) : Bool := decide (oldFrom ≤ d ∧ d < newFrom)",
         "theorem statDec_boundary : inOldInterval 20161117 19700414 20161117 = false := by decide",
         "theorem scout_boundary : inOldInterval 20161117 19891214 20161117 = false := by decide",
         "theorem societies_boundary : inOldInterval 20211201 19871019 20211201 = false := by decide",
         "theorem act60_not_predecessor : (60 : Nat) ≠ 13 := by decide",
         "theorem act60_not_revised_number : (60 : Nat) ≠ 783 := by decide",
         "theorem original_mismatch_conservation : 5 + 4 = (9 : Nat) := by decide",
         "theorem original_bracket_conservation : 2846 + 9 + 1069 = (3924 : Nat) := by decide",
         "theorem discrepancy_family_conservation : ([1,2,1] : List Nat).foldl (· + ·) 0 = 4 := by decide"]
    index=[]
    for r in expanded:
        if r["disposition"] not in ("supplemental_identity_concordance","typographic_title_concordance","expanded_title_number_disagreement"):continue
        expected=r["identity"]["number"];observed=r["observed_number"]
        equal=expected==observed
        require(equal==(r["disposition"]!="expanded_title_number_disagreement"),"numeric witness drift")
        name="w_"+r["observation_id"]
        out.append(f"theorem {name} : sameNumber {json.dumps(expected)} {json.dumps(observed)} = {str(equal).lower()} := by decide")
        index.append({"observation_id":r["observation_id"],"theorem":name})
    codes=[NEW_CODES[r["disposition"]] for r in expanded]
    chunks=[codes[i:i+32] for i in range(0,len(codes),32)]
    # Chunk kernel computation rather than relying on a very deep literal list.
    for i,chunk in enumerate(chunks):
        out.append(f"def chunk{i} : List Nat := ["+",".join(map(str,chunk))+"]")
    expr=" + ".join(f"chunk{i}.length" for i in range(len(chunks)))
    out.append(f"theorem all_unmatched_preserved : {expr} = 1069 := by decide")
    for state,code in NEW_CODES.items():
        expr=" + ".join(f"(chunk{i}.filter (fun n => n == {code})).length" for i in range(len(chunks)))
        n=counts["expanded_dispositions"].get(state,0)
        out.append(f"theorem disposition_{code} : {expr} = {n} := by decide")
    out+=["end TemporalIdentityV57",""]
    return "\n".join(out),index

def replay(sources,d,m):
    require(d["version"]=="v0.55" and d["corpus_revision"]==PIN,"baseline pin")
    raw=d["observations"]
    require(len(raw)==len({r["id"] for r in raw})==3924,"bracket inventory")
    aliases=validate_manifest(sources,m)
    dispositions,families=mismatch_dispositions(sources,d,m,aliases)
    expanded=expand_unresolved(sources,d,m,aliases)
    touched={r["observation_id"] for r in dispositions+expanded}
    rest=[r["id"] for r in raw if r["id"] not in touched]
    require(len(touched)==1078 and len(rest)==2846 and len(touched|set(rest))==3924,"baseline conservation")
    counts={"original_brackets":3924,"original_concordances_preserved":2846,"raw_mismatch_occurrences":9,
            "documented_historical_alias_occurrences":5,"discrepancy_occurrences":4,"discrepancy_families":3,
            "alias_registry_entries":len(aliases),"supplemental_identity_entries":len(m["supplements"]),
            "alias_metadata_timing":dict(Counter(r["timing"] for r in dispositions if "timing" in r)),
            "expanded_unresolved_brackets":len(expanded),"expanded_dispositions":dict(Counter(r["disposition"] for r in expanded)),
            "supplemental_by_number":dict(Counter(r["observed_number"] for r in expanded
                if r["disposition"] in ("supplemental_identity_concordance","supplemental_historical_alias","supplemental_revised_alias"))),
            "additional_review_candidates":sum(r["disposition"]=="expanded_title_number_disagreement" for r in expanded),
            "confirmed_legal_defects":0,"legal_replay_eligible":0}
    return counts,dispositions,families,expanded,rest

class Tests(unittest.TestCase):
    def test_typography(self):
        self.assertEqual(normalized("Hire – Purchase Act 1967"),normalized("Hire-Purchase Act 1967"))
        self.assertEqual(normalized("Employees’ Social Security Act 1969"),normalized("Employees' Social Security Act 1969"))
        self.assertNotEqual(normalized("Banker's Books"),normalized("Bankers' Books"))
        self.assertNotEqual(normalized("Development Fund Act 1966"),normalized("Development Funds Act 1966"))
    def test_independent_title(self):
        idx=build_index({"x":[{"title":"Hire - Purchase Act 1967","number":"212","path":"a"}]},[])
        s="under the Hire-Purchase Act 1967 [Act 213]";h=next(BRACKET.finditer(s))
        v,sp,state=recover_prefix(s,0,h.start(),idx)
        self.assertEqual((v["number"],state),("212","resolved"))
        self.assertEqual(s[slice(*sp["codepoints"])],"Hire-Purchase Act 1967")
    def test_missing_title(self):
        idx=build_index({},[{"title":"Companies Act 1965","number":"125"}])
        s="repealed by [Act 125]";h=next(BRACKET.finditer(s))
        self.assertEqual(recover_prefix(s,0,h.start(),idx)[2],"still_unresolved")
    def test_boundary(self):
        idx=build_index({},[{"title":"Companies Act 1965","number":"125"}])
        s="Unknown Companies Act 1965 [Act 125]";h=next(BRACKET.finditer(s))
        self.assertEqual(recover_prefix(s,0,h.start(),idx)[2],"still_unresolved")
    def test_revised_alias(self):
        a={"title":"Societies Act 1966","old":"335","new":"832","old_from":"1987-10-19","new_from":"2021-12-01"}
        aliases={(normalized(a["title"]),a["old"]):a}
        self.assertEqual(revised_alias(aliases,"Societies Act 1966","335","832"),a)
        self.assertIsNone(revised_alias(aliases,"Societies Act 1966","335","60"))
        self.assertIsNone(revised_alias(aliases,"Different Act 1966","335","832"))
    def test_alias(self):
        a={"old_from":"1970-04-14","new_from":"2016-11-17"}
        self.assertEqual(alias_timing({"date":"2016-11-16"},a),"metadata_during_documented_old_number")
        self.assertEqual(alias_timing({"date":"2016-11-17"},a),"metadata_on_or_after_renumbering")
        self.assertEqual(alias_timing({"date":None},a),"source_metadata_date_unknown")

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    p.add_argument("--title-audit",type=Path);p.add_argument("--output",type=Path);p.add_argument("--lean",type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.title_audit,a.output,a.lean)),"missing input")
    sources=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw=a.title_audit.read_bytes();d=json.loads(raw)
    require(d["research_revision"]==rev,"baseline research revision drift")
    fresh,_,_=scan55(sources)
    require(fresh==d["observations"],"independent v55 full-scan disagreement")
    mr=MANIFEST.read_bytes();m=json.loads(mr)
    counts,dispositions,families,expanded,rest=replay(sources,d,m)
    generated,proof=lean_text(dispositions,families,expanded,counts)
    counts["generated_expanded_number_witnesses"]=len(proof)
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=sources.root and sources.root not in x.parents for x in out),"unsafe output")
    report={"version":"v0.57","corpus_revision":PIN,"research_revision":rev,
            "scope":"Historical Act-number identities, source-supported discrepancy lineages, and conservative supplemental literal title resolution.",
            "input_hashes":{"v55":sha256(raw),"manifest":sha256(mr)},"counts":counts,
            "mismatch_dispositions":dispositions,"discrepancy_families":families,"expanded_dispositions":expanded,
            "unchanged_original_ids":rest,"evidence":m,"proof_index":proof,"lean_sha256":sha256(generated.encode())}
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,indent=2,ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(generated)
    candidates=[{"source_path":r["source_path"],"line":r["line"],"observed":r["observed_number"],
                 "expected":r["identity"]["number"],"title":r["identity"]["title"]} for r in expanded
                if r["disposition"]=="expanded_title_number_disagreement"]
    print(json.dumps({"counts":counts,"additional_review_candidates":candidates,"report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
