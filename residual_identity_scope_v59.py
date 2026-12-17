#!/usr/bin/env python3
"""v58-59 residual identity and scoped term graph audit.

Every citation is bound by title independently of the printed number.
Unique number-only records remain unresolved; no legal effect is inferred.
"""
from __future__ import annotations
import argparse
import json
import re
import unittest
from collections import Counter, defaultdict
from pathlib import Path
from reference_spans import ROOT, PIN, canonical, git, require, sha256
from reference_context_v30 import Sources
from dvns_audit_v47 import span, source_context
from title_number_v55 import registry as registry55, BRACKET
from temporal_identity_v57 import (
    replay as replay57, MANIFEST as MANIFEST57, build_index, recover_prefix,
    check_observation, normalized
)

MANIFEST=ROOT/"formal/residual-identity-scope-v59.json"
REMAIN={"still_unresolved","title_variant_ambiguous"}
STATES={"external_title_concordance":0,"documented_title_alias_concordance":1,
        "new_pinned_title_concordance":2,"expanded_disagreement_review":3,
        "number_only_indexed_title_unresolved":4,"number_only_external_title_unresolved":5,
        "ambiguous_title":6,"number_ambiguous":7,"number_unindexed":8}
SECTION=re.compile(r"^(?:s|sec)-\d+(?:-?[a-z]+)*\.md$",re.I)
REG=re.compile(r"^(?:reg|rule|s|sec|para|order)-\d+(?:-?[a-z]+)*\.md$",re.I)
PARENT=re.compile(r"\bmade under ACT 441\s*-\s*LABUAN COMPANIES ACT 1990\b",re.I)
AMENDMENT=re.compile(r"^#\s+(?:Labuan Companies|Offshore Companies)\s+\(Amendment\)\s+Act\s+\d{4}\s+\[Act A\d+\]",re.I)
TERM=re.compile(r"\b(?:solvency declaration|declaration of solvency)\b",re.I)
STANDALONE=re.compile(r"(?:^|\b(?:by|under|vide|see|repealed by|deleted by|amended by|inserted by|substituted by))\s*$",re.I)

def pin(sources,path,blob):
    x=sources.get(path)
    require(x is not None and x[1]==blob,"source pin drift "+path)
    return x[0]

def verify_registry(sources,m):
    require(m["version"]=="v0.59" and m["corpus_revision"]==PIN,"manifest pin")
    registered,numbers,_=registry55(sources)
    external=m["external"];aliases=m["aliases"]
    require(len(external)==len({r["number"] for r in external})==20,"external inventory")
    require(all(not numbers.get(r["number"]) for r in external),"external record now indexed")
    require(len(aliases)==6 and {r["number"] for r in aliases}=={"360","445","613"},"alias inventory")
    require(all(len(numbers.get(r["number"],[]))==1 for r in aliases),"alias number not uniquely indexed")
    for r in external+aliases:
        require(r["url"].startswith("https://") and r["verification"] and
                r["operative_status"]=="not_inferred" and r["provision_inventory"]=="not_supplied","external scope gate")
        if "pinned_source" in r:
            p=r["pinned_source"];lines=pin(sources,p["path"],p["blob"])
            require(any("Bankruptcy Act 1967 [Act 360]" in l for l in lines),"historical alias control")
    # Reuse the previous resolver, preserving exact longest-title matching
    # and independent identity ambiguity. Supplement records are deliberately
    # not selected by their observed bracket number.
    supplements=[{**r,"v59_kind":"external"} for r in external]
    supplements += [{**r,"v59_kind":"title_alias"} for r in aliases]
    return build_index(registered,supplements),numbers,{r["number"]:r for r in external}

def disposition(expected,state,observed,number_hits,external):
    if expected:
        if expected["number"]!=observed:return "expanded_disagreement_review"
        kind=expected.get("v59_kind")
        return {"external":"external_title_concordance","title_alias":"documented_title_alias_concordance"}.get(kind,"new_pinned_title_concordance")
    if state=="title_variant_ambiguous":return "ambiguous_title"
    if len(number_hits)>1:return "number_ambiguous"
    if len(number_hits)==1:return "number_only_indexed_title_unresolved"
    if observed in external:return "number_only_external_title_unresolved"
    return "number_unindexed"

def residual(sources,d55,d57,m):
    index,numbers,external=verify_registry(sources,m)
    raw={r["id"]:r for r in d55["observations"]}
    require(len(raw)==len(d55["observations"])==3924,"v55 inventory")
    candidates=[r for r in d57["expanded_dispositions"] if r["disposition"] in REMAIN]
    require(len(candidates)==len({r["observation_id"] for r in candidates})==625,"v57 residual denominator")
    out=[]
    for p in candidates:
        r=raw[p["observation_id"]]
        line,a,b=check_observation(sources,r)
        lo=max((h.end() for h in BRACKET.finditer(line[:a])),default=0)
        expected,ts,state=recover_prefix(line,lo,a,index)
        observed=r["observed_number"]
        hits=numbers.get(observed,[])
        st=disposition(expected,state,observed,hits,external)
        syntax="explicit_number_only_cue" if STANDALONE.search(line[lo:a]) else "title_or_context_unresolved"
        out.append({"observation_id":r["id"],"source_path":r["source_path"],"source_blob":r["source_blob"],
                    "line":r["line"],"bracket_span":r["bracket_span"],"observed_number":observed,
                    "original_number_indexed":bool(hits),"prior_status":p["disposition"],
                    "title_span":ts,"expected_identity":expected,"number_candidates":hits or
                    ([external[observed]] if observed in external else []),
                    "syntax_hint":syntax,"disposition":st,
                    "operative_status":"not_inferred","legal_effect":"unresolved","legal_replay_eligible":False})
    require(len(out)==len({r["observation_id"] for r in out})==625,"residual conservation")
    require(sum(not r["original_number_indexed"] for r in out)==447,"unindexed baseline drift")
    # Positive real controls and negative ambiguity. Not a match merely
    # because an expected number appears in the bracket.
    for path,n,number,st in (
        ("acts/1958/411-loans-international-bank/s-012.md",9,"17","external_title_concordance"),
        ("acts/1967/235-customs/s-099-a.md",11,"151","external_title_concordance"),
        ("acts/1972/65-gaming-tax/s-003.md",3,"384","ambiguous_title")
    ):
        q=[r for r in out if (r["source_path"],r["line"],r["observed_number"])==(path,n,number)]
        require(len(q)==1 and q[0]["disposition"]==st,"real citation control "+path+":"+str(n))
    untouched=[r["id"] for r in d55["observations"] if r["id"] not in {x["observation_id"] for x in out}]
    require(len(untouched)==3299 and len(set(untouched)|{r["observation_id"] for r in out})==3924,"prior ID conservation")
    counts=Counter(r["disposition"] for r in out)
    return {"residual_input":625,"old_unindexed_number":447,"old_indexed_number":178,
            "external_identities":20,"same_number_title_variants":6,
            "dispositions":dict(counts),"original_observation_ids":3924,
            "unchanged_observation_ids":3299,
            "title_concordances_recovered":sum(counts[x] for x in ("external_title_concordance","documented_title_alias_concordance","new_pinned_title_concordance")),
            "new_disagreement_candidates":counts["expanded_disagreement_review"],
            "remaining_without_confirmed_title":sum(v for k,v in counts.items() if k not in
                ("external_title_concordance","documented_title_alias_concordance","new_pinned_title_concordance","expanded_disagreement_review")),
            "confirmed_legal_defects":0,"legal_replay_eligible":0},out,untouched

def labuan_inventory(sources,m):
    lab=m["labuan"];base=lab["folder"]
    pin(sources,base+"/README.md",lab["readme_blob"])
    folders={base:{"kind":"principal","binding":"exact_pinned_instrument"}}
    for p in sorted(sources.blobs):
        if not p.endswith("/README.md"):continue
        folder=p.rsplit("/",1)[0]
        if not (p.startswith("subsidiary/") or p.startswith("acts/")):continue
        # No folder-name guessing for subsidiary parent identity.
        lines=sources.get(p)[0];head=lines[0] if lines else ""
        if p.startswith("subsidiary/") and any(PARENT.search(l) for l in lines[:8]):
            folders[folder]={"kind":"subsidiary","binding":"explicit_readme_parent_441","readme":sources.evidence(p)}
        elif p.startswith("acts/") and AMENDMENT.match(head):
            folders[folder]={"kind":"amendment","binding":"exact_amendment_title_candidate","readme":sources.evidence(p)}
    for path,blob in lab["subsidiary_readmes"].items():
        ls=pin(sources,path,blob)
        require(any(PARENT.search(l) for l in ls[:8]) and path.rsplit("/",1)[0] in folders,"subsidiary inventory control")
    files=[];unsupported=[]
    for p in sorted(sources.blobs):
        folder,_,name=p.rpartition("/")
        if folder not in folders or name=="README.md":continue
        kind=folders[folder]["kind"];rx=REG if kind=="subsidiary" else SECTION
        if rx.fullmatch(name) or (kind=="subsidiary" and name=="preamble.md"):
            files.append((p,folder,kind))
        elif name.endswith(".md"):
            unsupported.append(p)
    require(files and any(k=="subsidiary" for _,_,k in files) and any(k=="amendment" for _,_,k in files),"scope inventory empty")
    return folders,files,unsupported

def scan_labuan(sources,m):
    lab=m["labuan"];d=lab["definition"]
    ls=pin(sources,d["path"],d["blob"])
    require("“solvency declaration” means" in ls[d["line"]-1] and
            "Statutory Declarations Act 1960 [Act 60]" in ls[d["line"]-1],"definition anchor drift")
    folders,files,unsupported=labuan_inventory(sources,m)
    rows=[];defined=[]
    for p,folder,kind in files:
        lines,blob,digest=sources.get(p)
        flags=source_context(lines,kind)
        for i,line in enumerate(lines):
            if i==0 and line.startswith("#"):continue
            for hit in TERM.finditer(line):
                term=hit.group().casefold()
                if p==d["path"] and i+1==d["line"] and term=="solvency declaration":
                    st="definition_anchor";defined.append(p)
                elif kind=="amendment":st="amendment_text_candidate"
                elif kind=="subsidiary":st="subsidiary_literal_candidate"
                elif term=="declaration of solvency":st="reverse_phrase_review"
                elif flags.get(i) and flags[i]!="unreviewed_provision_text":st="context_deferred"
                else:st="principal_exact_term_candidate"
                r={"source_path":p,"source_blob":blob,"source_sha256":digest,"line":i+1,
                   "span":span(line,hit.start(),hit.end()),"literal_term":term,
                   "context":flags.get(i,"unreviewed_provision_text"),"source_kind":kind,
                   "parent_binding":folders[folder]["binding"],"status":st,
                   "definition_case_issue":74,"definition_path":d["path"],"definition_line":d["line"],
                   "semantic_dependency":"unverified","legal_effect":"unresolved","legal_replay_eligible":False}
                r["id"]=sha256(canonical(r));rows.append(r)
    require(defined==[d["path"]],"definition anchor multiplicity")
    require(len(rows)==len({r["id"] for r in rows}),"dependency edge collision")
    for f,b in lab["known_direct_files"].items():
        p=lab["folder"]+"/"+f;pin(sources,p,b)
        require(any(r["source_path"]==p and r["literal_term"]=="solvency declaration" for r in rows),"known direct control "+f)
    for key,kind in (("reverse_control","reverse_phrase_review"),("amendment_control","amendment_text_candidate")):
        c=lab[key];pin(sources,c["path"],c["blob"])
        require(any(r["source_path"]==c["path"] and r["status"]==kind for r in rows),"context control "+key)
    for p in lab["subsidiary_readmes"]:
        folder=p.rsplit("/",1)[0]
        require(any(r["source_path"].startswith(folder+"/") and r["literal_term"]=="solvency declaration" for r in rows),"subsidiary term control "+folder)
    counts={"folders":len(folders),"folders_by_kind":dict(Counter(x["kind"] for x in folders.values())),
            "supported_files_screened":len(files),"files_by_kind":dict(Counter(k for _,_,k in files)),
            "unsupported_files":len(unsupported),"literal_occurrences":len(rows),
            "occurrences_by_status":dict(Counter(r["status"] for r in rows)),
            "distinct_files_by_status":{k:len({r["source_path"] for r in rows if r["status"]==k}) for k in sorted({r["status"] for r in rows})},
            "principal_exact_term_sections":len({r["source_path"] for r in rows if r["status"]=="principal_exact_term_candidate"}),
            "confirmed_semantic_dependencies":0,"confirmed_legal_defects":0}
    return counts,rows,folders,unsupported

def lean_text(crows,lrows,cc,lc):
    out=["-- Literal observation and conservation witnesses only.",
         "namespace ResidualIdentityScopeV59","set_option maxRecDepth 10000","set_option maxHeartbeats 5000000",
         "def equalNumber (a b : String) : Bool := a == b",
         "theorem residual_conserved : 625 + 3299 = (3924 : Nat) := by decide",
         "theorem original_number_partition : 447 + 178 = (625 : Nat) := by decide"]
    proof=[]
    for r in crows:
        if r["expected_identity"] is None:continue
        expected=r["expected_identity"]["number"];actual=r["observed_number"]
        agrees=expected==actual
        require(agrees==(r["disposition"]!="expanded_disagreement_review"),"number witness drift")
        name="w_"+r["observation_id"]
        out.append(f"theorem {name} : equalNumber {json.dumps(expected)} {json.dumps(actual)} = {str(agrees).lower()} := by decide")
        proof.append({"observation_id":r["observation_id"],"theorem":name})
    codes=[STATES[r["disposition"]] for r in crows]
    chunks=[codes[i:i+32] for i in range(0,len(codes),32)]
    for i,ch in enumerate(chunks):
        out.append(f"def chunk{i} : List Nat := ["+",".join(map(str,ch))+"]")
    for st,k in STATES.items():
        expr=" + ".join(f"(chunk{i}.filter (fun n => n == {k})).length" for i in range(len(chunks)))
        out.append(f"theorem state_{k} : {expr} = {cc['dispositions'].get(st,0)} := by decide")
    out.append("def termForms : List Nat := ["+",".join("0" if r["literal_term"]=="solvency declaration" else "1" for r in lrows)+"]")
    out.append(f"theorem term_count : termForms.length = {lc['literal_occurrences']} := by decide")
    out.append("theorem two_forms_differ : (\"solvency declaration\" : String) ≠ \"declaration of solvency\" := by decide")
    out+=["def legalPromotion (authentic operativeScope reviewed : Bool) : Bool := authentic && operativeScope && reviewed",
          "theorem literal_not_legal : legalPromotion false false false = false := by decide",
          "end ResidualIdentityScopeV59",""]
    return "\n".join(out),proof

class Tests(unittest.TestCase):
    def test_number_only(self):
        self.assertEqual(disposition(None,"still_unresolved","7",[{"title":"X"}],{}),"number_only_indexed_title_unresolved")
        self.assertEqual(disposition(None,"still_unresolved","17",[],{"17":{}}),"number_only_external_title_unresolved")
    def test_title_before_number(self):
        idx=build_index({},[{"number":"151","title":"Service Tax Act 1975","v59_kind":"external"}])
        s="under the Service Tax Act 1975 [Act 64]";h=next(BRACKET.finditer(s))
        v,_,st=recover_prefix(s,0,h.start(),idx)
        self.assertEqual(disposition(v,st,"64",[],{}),"expanded_disagreement_review")
    def test_term_boundaries(self):
        self.assertEqual([h.group().lower() for h in TERM.finditer("solvency declaration and declaration of solvency")],
                         ["solvency declaration","declaration of solvency"])
        self.assertIsNone(TERM.search("insolvency declaration"))
        self.assertIsNone(TERM.search("solvency declarations"))
    def test_parent(self):
        self.assertTrue(PARENT.search("made under ACT 441 - LABUAN COMPANIES ACT 1990;"))
        self.assertFalse(PARENT.search("made under ACT 4410 - LABUAN COMPANIES ACT 1990;"))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    p.add_argument("--title-audit",type=Path);p.add_argument("--identity",type=Path)
    p.add_argument("--output",type=Path);p.add_argument("--lean",type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.title_audit,a.identity,a.output,a.lean)),"missing input")
    sources=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    b55=a.title_audit.read_bytes();b57=a.identity.read_bytes();d55=json.loads(b55);d57=json.loads(b57)
    require(d55["research_revision"]==d57["research_revision"]==rev and d57["input_hashes"]["v55"]==sha256(b55),"input revision/hash")
    c,d,f,e,rest=replay57(sources,d55,json.loads(MANIFEST57.read_bytes()))
    require((d,f,e,rest)==(d57["mismatch_dispositions"],d57["discrepancy_families"],d57["expanded_dispositions"],d57["unchanged_original_ids"]),"v57 replay disagreement")
    raw=MANIFEST.read_bytes();m=json.loads(raw)
    cc,crows,untouched=residual(sources,d55,d57,m);lc,lrows,folders,unsupported=scan_labuan(sources,m)
    generated,proof=lean_text(crows,lrows,cc,lc);cc["number_witnesses"]=len(proof)
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=sources.root and sources.root not in x.parents for x in out),"unsafe output")
    report={"version":"v0.59","corpus_revision":PIN,"research_revision":rev,
            "scope":"Residual title identity and bounded literal Labuan definition-scope observations.",
            "input_hashes":{"v55":sha256(b55),"v57":sha256(b57),"manifest":sha256(raw)},
            "counts":{"identity":cc,"labuan":lc},"citation_dispositions":crows,"unchanged_observation_ids":untouched,
            "labuan_term_observations":lrows,"labuan_folder_inventory":folders,"unsupported_files":unsupported,
            "evidence":m,"proof_index":proof,"lean_sha256":sha256(generated.encode())}
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,indent=2,ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(generated)
    candidates=[{"source_path":r["source_path"],"line":r["line"],"title":r["expected_identity"]["title"],
                 "expected":r["expected_identity"]["number"],"observed":r["observed_number"]} for r in crows if r["disposition"]=="expanded_disagreement_review"]
    print(json.dumps({"counts":report["counts"],"new_review_candidates":candidates,
                      "report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
