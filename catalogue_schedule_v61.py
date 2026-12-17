#!/usr/bin/env python3
"""v60-61: residual title identities and strict fee-schedule scope recovery.

Catalogue identity and literal extraction hierarchy are not legal validity.
The detector supports a narrow, auditable substitution pattern; other layouts
remain explicitly unreviewed/deferred. No input corpus files are changed.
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
from title_number_v55 import BRACKET,registry as registry55,CONNECTORS
from temporal_identity_v57 import build_index,recover_prefix,check_observation,normalized
from residual_identity_scope_v59 import (
    residual as replay59,scan_labuan,MANIFEST as MANIFEST59
)
from dvns_audit_v47 import span

MANIFEST=ROOT/"formal/catalogue-schedule-v61.json"
REMAIN={"number_unindexed","number_only_indexed_title_unresolved",
        "number_only_external_title_unresolved","ambiguous_title","number_ambiguous"}
RECOVERED={"catalogue_title_concordance","documented_title_variant_concordance","pinned_title_concordance"}
STATES={k:i for i,k in enumerate(("catalogue_title_concordance","documented_title_variant_concordance",
    "pinned_title_concordance","compact_title_review","literal_disagreement_review",
    "ambiguous_title","unresolved"),1)}
REGFILE=re.compile(r"^reg-(\d+)\.md$")
ORD=r"(First|Second|Third|Fourth|Fifth|Sixth|Seventh|Eighth|Ninth|Tenth)"
ORDS={x.casefold():i for i,x in enumerate("First Second Third Fourth Fifth Sixth Seventh Eighth Ninth Tenth".split(),1)}
SUB=re.compile(r"\b(?:are|is)\s+amended\s+by\s+substituting\s+for\s+the\s+"+ORD+r"\s+Schedule\s+the\s+following\s+schedule\s*:",re.I)
QUOTED=re.compile(r'^[“"]\s*'+ORD+r"\s+SCHEDULE\b",re.I)
TABLE=re.compile(r"\bNo\.\s+Item\s+Fee\b",re.I)
GENERIC=re.compile(r"^# Regulation (\d+)\s*$",re.I)
SIGNATURE=re.compile(r"^Made\s+\d{1,2}\s+\w+\s+\d{4}\b",re.I)
CLOSE=re.compile(r'[”"]\s*\.\s*$')

def pin(sources,p,blob):
    g=sources.get(p)
    require(g is not None and g[1]==blob,"pin drift "+p)
    return g[0]

def compact_candidates(registered):
    """Allow a missing inter-word space only; do not remove words or punctuation."""
    index=defaultdict(list)
    for rows in registered.values():
        for r in rows:
            title=normalized(r["title"])
            if not title.isascii() or " " not in title:continue
            words=title.split(" ")
            # Only look under the unchanged final token. The main resolver
            # handles exact and whitespace-normalized matches before this pass.
            rx=re.compile(r"(?<![\w])"+r"\s*".join(re.escape(w) for w in words)+r"\s*$",re.I)
            index[words[-1]].append((title,rx,r))
    return index

def compact_resolve(line,lo,hi,index):
    s=line[lo:hi].rstrip()
    if not s:return None,None
    tail=s.split()[-1].casefold()
    hits=[]
    for title,rx,r in index.get(tail,[]):
        h=rx.search(s)
        if h is None:continue
        actual=s[h.start():h.end()]
        # Candidate must really need whitespace compaction, not merely
        # resurrect a rejected exact title or cross a title boundary.
        if normalized(actual)==title:continue
        w=re.search(r"([^\W\d_]+)\s+$",s[:h.start()])
        if w and w[1][:1].isupper() and w[1].casefold() not in CONNECTORS:continue
        if re.sub(r"\s+","",normalized(actual))!=re.sub(r"\s+","",title):continue
        hits.append((len(title.replace(" ","")),r,h))
    if not hits:return None,None
    longest=max(x[0] for x in hits)
    hits=[x for x in hits if x[0]==longest]
    if len(hits)!=1:return None,None
    _,r,h=hits[0]
    return r,span(line,lo+h.start(),lo+h.end())

def identity(sources,d55,d59,m):
    registered,numbers,_=registry55(sources)
    external=m["external"];variants=m["title_variants"]
    require(len(external)==len({r["number"] for r in external})==36,"catalogue inventory")
    require(all(not numbers.get(r["number"]) for r in external),"external now indexed")
    require(len(variants)==6 and all(len(numbers.get(r["number"],[]))==1 for r in variants),"variant inventory")
    require(all(r["url"].startswith("https://") and r["verification"] and
        r["operative_status"]=="not_inferred" and r["provision_inventory"]=="not_supplied"
        for r in external+variants),"identity authority scope")
    supplements=[{**r,"v61_kind":"catalogue"} for r in external]
    supplements += [{**r,"v61_kind":"variant"} for r in variants]
    idx=build_index(registered,supplements)
    compact=compact_candidates(registered)
    byid={r["id"]:r for r in d55["observations"]}
    selected=[p for p in d59["citation_dispositions"] if p["disposition"] in REMAIN]
    require(len(byid)==3924 and len(selected)==383 and len({r["observation_id"] for r in selected})==383,"baseline denominator")
    out=[]
    for prior in selected:
        r=byid[prior["observation_id"]]
        line,a,b=check_observation(sources,r)
        lo=max((h.end() for h in BRACKET.finditer(line[:a])),default=0)
        expected,ts,state=recover_prefix(line,lo,a,idx)
        observed=r["observed_number"]
        candidate=None;cs=None
        if expected is not None:
            if expected["number"]!=observed:st="literal_disagreement_review"
            else:st={"catalogue":"catalogue_title_concordance","variant":"documented_title_variant_concordance"}.get(expected.get("v61_kind"),"pinned_title_concordance")
        elif state=="title_variant_ambiguous":st="ambiguous_title"
        else:
            candidate,cs=compact_resolve(line,lo,a,compact)
            st="compact_title_review" if candidate is not None else "unresolved"
        out.append({"observation_id":r["id"],"source_path":r["source_path"],
            "source_blob":r["source_blob"],"line":r["line"],"bracket_span":r["bracket_span"],
            "observed_number":observed,"prior_status":prior["disposition"],"disposition":st,
            "expected_identity":expected,"title_span":ts,"compact_candidate":candidate,
            "compact_span":cs,"operative_status":"not_inferred",
            "legal_effect":"unresolved","legal_replay_eligible":False})
    require(len(out)==len({r["observation_id"] for r in out})==383,"residual conservation")
    for path,n,number,st in (
        ("acts/1981/241-finance/s-002.md",3,"54","catalogue_title_concordance"),
        ("acts/1969/3-civil-aviation/s-024-a.md",3,"771","catalogue_title_concordance"),
        ("acts/1996/544-finance/s-027.md",7,"441","documented_title_variant_concordance"),
        ("acts/1983/282-lembaga-kemajuan-wilayah-pulau-pinang/s-023.md",3,"240","compact_title_review")):
        q=[x for x in out if (x["source_path"],x["line"],x["observed_number"])==(path,n,number)]
        require(len(q)==1 and q[0]["disposition"]==st,"identity control "+path+":"+number)
    used={r["observation_id"] for r in out}
    rest=[r["id"] for r in d55["observations"] if r["id"] not in used]
    require(len(rest)==3541 and len(used|set(rest))==3924,"full ID conservation")
    c=Counter(r["disposition"] for r in out)
    return {"residual_input":383,"external_identities_added":len(external),"title_variants_added":len(variants),
        "dispositions":dict(c),"recovered_concordances":sum(c[k] for k in RECOVERED),
        "additional_disagreement_candidates":c["literal_disagreement_review"],
        "remaining_without_confirmed_title":sum(v for k,v in c.items() if k not in RECOVERED|{"literal_disagreement_review"}),
        "original_observation_ids":3924,"unchanged_observation_ids":3541,
        "confirmed_legal_defects":0},out,rest

def candidate_anchor(lines):
    """Only replacement of a named schedule, followed by quoted fee table."""
    if not lines:return None
    # Don't mistake a text fragment anywhere in a later item for an amendment.
    sub=[(i,l,SUB.search(l)) for i,l in enumerate(lines[:12],1) if SUB.search(l)]
    if len(sub)!=1:return None
    i,l,h=sub[0]
    ordnum=ORDS[h[1].casefold()]
    q=[(j,l,QUOTED.match(l)) for j,l in enumerate(lines[i:],i+1) if QUOTED.match(l)]
    if len(q)!=1:return {"status":"deferred_quoted_schedule_boundary","schedule":ordnum}
    j,l,h=q[0]
    if ORDS[h[1].casefold()]!=ordnum:return {"status":"deferred_schedule_name_disagrees","schedule":ordnum}
    after=lines[j:]
    tables=[k for k,l in enumerate(after,j+1) if TABLE.search(l)]
    if not tables:return {"status":"deferred_no_fee_table","schedule":ordnum}
    first=tables[0]
    items=[(k,int(h[1])) for k,l in enumerate(lines[first:],first+1)
           if (h:=re.match(r"^\s*(\d+)\.\s+\S",l))]
    # This grammar is deliberately limited to the two initial embedded rows.
    if [n for _,n in items]!=[1,2]:return {"status":"deferred_initial_items_not_1_2","schedule":ordnum}
    if any(CLOSE.search(l) or SIGNATURE.search(l) for l in after):
        return {"status":"deferred_schedule_ends_in_anchor","schedule":ordnum}
    return {"status":"fee_table_anchor","schedule":ordnum,"substitution_line":i,
            "schedule_heading_line":j,"table_line":first,"embedded_items":[{"item":n,"line":k} for k,n in items]}

def fragment_number(lines):
    if not lines:return None
    h=GENERIC.fullmatch(lines[0])
    if h is None:return None
    b=next(((i,l) for i,l in enumerate(lines[1:],2) if l.strip()),None)
    if b is None:return None
    i,l=b;body=re.match(r"^\s*(\d+)\.\s+\S",l)
    if body is None or int(h[1])!=int(body[1]):return None
    return int(body[1]),i

def closure(lines):
    signatures=[i for i,l in enumerate(lines,1) if SIGNATURE.search(l)]
    if len(signatures)!=1:return None
    n=signatures[0]
    hits=[i for i,l in enumerate(lines[:n-1],1) if CLOSE.search(l.strip())]
    if not hits:return None
    last=hits[-1]
    # A closing quote and punctuation must terminate the text before the
    # signature, not be an incidental internal quotation.
    if any(l.strip() for l in lines[last:n-1]):return None
    return {"closing_quote_line":last,"signature_line":n}

def detect_folder(sources,folder,paths):
    anchor_path=folder+"/reg-002.md"
    if anchor_path not in paths:return None
    lines=sources.get(anchor_path)[0]
    anchor=candidate_anchor(lines)
    if anchor is None:return None
    rec={"folder":folder,"anchor":sources.evidence(anchor_path),"anchor_observation":anchor}
    if anchor["status"]!="fee_table_anchor":return {**rec,"status":anchor["status"],"items":[]}
    indexed={}
    for p in paths:
        h=REGFILE.fullmatch(p.rsplit("/",1)[-1])
        if h:
            num=int(h[1])
            if num in indexed:return {**rec,"status":"deferred_duplicate_numbered_file","items":[]}
            indexed[num]=p
    if len(indexed)<3 or sorted(indexed)!=list(range(1,max(indexed)+1)):
        return {**rec,"status":"deferred_noncontinuous_numbered_files","items":[]}
    extra=[p for p in paths if p.rsplit("/",1)[-1] not in ("README.md","preamble.md") and not REGFILE.fullmatch(p.rsplit("/",1)[-1])]
    if extra:return {**rec,"status":"deferred_additional_file_types","items":[]}
    # Reg 1 must actually have a substantive citation/commencement heading,
    # rather than an extraction that begins at fee item 1.
    one=sources.get(indexed[1])[0]
    if not one or not re.match(r"^# Regulation 1\.\s+Citation and commencement\b",one[0],re.I):
        return {**rec,"status":"deferred_first_regulation","items":[]}
    end=max(indexed);items=[]
    for n in range(3,end+1):
        p=indexed[n];ls=sources.get(p)[0];f=fragment_number(ls)
        if f is None or f[0]!=n:return {**rec,"status":"deferred_fragment_label","items":[]}
        if n!=end and (any(SIGNATURE.search(l) for l in ls) or any(CLOSE.search(l.strip()) for l in ls)):
            return {**rec,"status":"deferred_early_closure","items":[]}
        e={"folder":folder,"schedule":anchor["schedule"],"item":n,
            "source":sources.evidence(p,f[1]),"extracted_label":{"kind":"regulation","number":n},
            "typed_address":{"kind":"schedule_item","schedule":anchor["schedule"],"item":n},
            "scope_basis":"literal_pinned_schedule_boundary","legal_replay_eligible":False}
        e["id"]=sha256(canonical(e));items.append(e)
    cl=closure(sources.get(indexed[end])[0])
    if cl is None:return {**rec,"status":"deferred_terminal_closure","items":[]}
    return {**rec,"status":"bounded_fee_schedule_candidate","last_item":end,"terminal":sources.evidence(indexed[end]),
            "closure":cl,"items":items,"legal_replay_eligible":False}

def schedule_scope(sources,d59,m):
    grouped=defaultdict(set)
    for p in sources.blobs:
        if p.startswith("subsidiary/") and p.endswith(".md"):
            grouped[p.rsplit("/",1)[0]].add(p)
    rows=[]
    for folder,ps in sorted(grouped.items()):
        rec=detect_folder(sources,folder,ps)
        if rec:rows.append(rec)
    byfolder={r["folder"]:r for r in rows};controls=m["scope_controls"]
    for folder,c in controls.items():
        rec=byfolder[folder]
        require(rec["status"]=="bounded_fee_schedule_candidate" and rec["last_item"]==c["last_item"]==67
                and len(rec["items"])==65,"positive schedule range "+folder+" "+rec["status"])
        require(rec["anchor"]["blob"]==c["anchor_blob"] and rec["terminal"]["blob"]==c["terminal_blob"],"schedule boundary pin")
        rec["external_evidence"]=c
        for n,blob in c.get("item_control_blobs",{}).items():
            hit=next(x for x in rec["items"] if x["item"]==int(n))
            require(hit["source"]["blob"]==blob,"Gazette item pin")
            require("solvency declaration" in " ".join(sources.get(hit["source"]["path"])[0]).casefold(),"Gazette item term drift")
    for folder,blob in m["negative_controls"].items():
        pin(sources,folder+"/reg-002.md",blob)
        require(folder not in byfolder or byfolder[folder]["status"]!="bounded_fee_schedule_candidate","non-substitution false positive")
    typed={}
    for r in rows:
        for item in r["items"]:
            p=item["source"]["path"]
            require(p not in typed,"duplicate typed path")
            typed[p]=item
    # A dependency occurrence may appear at several offsets in one source.
    # Keep its original ID and span; record the separate address observation.
    old=d59["labuan_term_observations"]
    require(len(old)==29 and len({r["id"] for r in old})==29,"v59 term inventory")
    deps=[]
    for r in old:
        if r["status"]!="subsidiary_literal_candidate":continue
        item=typed.get(r["source_path"])
        require(item is not None and item["source"]["blob"]==r["source_blob"],"missing subsidiary rebind")
        deps.append({"observation_id":r["id"],"source_path":r["source_path"],"line":r["line"],"span":r["span"],
            "typed_address_id":item["id"],"typed_address":item["typed_address"],"prior_status":r["status"],
            "legal_effect":"unresolved","semantic_dependency":"unverified","legal_replay_eligible":False})
    require(len(deps)==6 and {d["typed_address"]["item"] for d in deps}=={27,28},"dependency conservation")
    dead=m["deleted_schedule"];ls=pin(sources,dead["path"],dead["blob"])
    require(ls[0]=="# Schedule" and "(Deleted by Act A1367)" in ls[2],"deleted schedule marker drift")
    require(d59["unsupported_files"]==[dead["path"]],"unsupported schedule inventory drift")
    counts={"subsidiary_folders_screened":len(grouped),
        "reg_002_anchors_screened":sum(folder+"/reg-002.md" in ps for folder,ps in grouped.items()),
        "replacement_schedule_observations":len(rows),"anchor_dispositions":dict(Counter(x["status"] for x in rows)),
        "bounded_fee_schedule_candidates":sum(x["status"]=="bounded_fee_schedule_candidate" for x in rows),
        "typed_extraction_fragments":len(typed),"labuan_control_fragments":sum(len(byfolder[f]["items"]) for f in controls),
        "labuan_subsidiary_dependencies_rebound":len(deps),"deleted_schedule_markers_recovered":1,
        "confirmed_legal_defects":0,"legal_replay_eligible":0}
    return counts,rows,deps,{**dead,"legal_replay_eligible":False}

def lean_text(crows,cc,srows,sc,deps):
    out=["-- Literal identity and typed-address observations; no legal validity inferred.",
         "namespace CatalogueScheduleV61","set_option maxRecDepth 10000","set_option maxHeartbeats 5000000",
         "def eqNumber (a b : String) : Bool := a == b",
         "theorem prior_inventory_conserved : 383 + 3541 = (3924 : Nat) := by decide",
         "inductive Address where | regulation (n : Nat) | scheduleItem (schedule item : Nat) deriving DecidableEq",
         "theorem distinct_address_types (s n : Nat) : Address.regulation n ≠ Address.scheduleItem s n := by intro h; cases h"]
    proof=[]
    for r in crows:
        if r["expected_identity"] is None:continue
        x=r["expected_identity"]["number"];y=r["observed_number"]
        require((x==y)==(r["disposition"] in RECOVERED),"identity proof predicate")
        name="i_"+r["observation_id"]
        out.append(f"theorem {name} : eqNumber {json.dumps(x)} {json.dumps(y)} = {str(x==y).lower()} := by decide")
        proof.append({"observation_id":r["observation_id"],"theorem":name})
    codes=[STATES[r["disposition"]] for r in crows]
    for i in range(0,len(codes),32):
        out.append(f"def chunk{i//32} : List Nat := ["+",".join(map(str,codes[i:i+32]))+"]")
    n=(len(codes)+31)//32
    for k,code in STATES.items():
        expr=" + ".join(f"(chunk{i}.filter (fun n => n == {code})).length" for i in range(n))
        out.append(f"theorem state_{code} : {expr} = {cc['dispositions'].get(k,0)} := by decide")
    for row in srows:
        for item in row["items"]:
            n=item["item"];s=item["schedule"];name="t_"+item["id"]
            out.append(f"theorem {name} : Address.regulation {n} ≠ Address.scheduleItem {s} {n} := by decide")
            proof.append({"observation_id":item["id"],"theorem":name})
    out.append(f"theorem labuan_count : 65 + 65 + 65 = ({sc['labuan_control_fragments']} : Nat) := by decide")
    for d in deps:
        a=d["typed_address"];name="d_"+d["observation_id"]
        out.append(f"theorem {name} : Address.regulation {a['item']} ≠ Address.scheduleItem {a['schedule']} {a['item']} := by decide")
        proof.append({"observation_id":d["observation_id"],"theorem":name})
    out+=["end CatalogueScheduleV61",""]
    return "\n".join(out),proof

class Tests(unittest.TestCase):
    def test_compaction(self):
        idx=compact_candidates({"x":[{"title":"Annual Reports Act 2000","number":"1"}]})
        s="under the AnnualReports Act 2000 [Act 9]"
        a=next(BRACKET.finditer(s)).start()
        self.assertEqual(compact_resolve(s,0,a,idx)[0]["number"],"1")
        self.assertIsNone(compact_resolve("Annual Reports Act 2000",0,23,idx)[0])
        self.assertIsNone(compact_resolve("Unknown AnnualReports Act 2000",0,30,idx)[0])
    def test_schedule_anchor(self):
        ls=["# Regulation 2. Substitution of Third Schedule","",
            "2. Regulations are amended by substituting for the Third Schedule the following schedule:","",
            "“THIRD SCHEDULE (Regulations 15 and 16)","","PAYMENT OF FEES","","No. Item Fee","",
            "1. Application 30","","2. Certificate 100"]
        r=candidate_anchor(ls)
        self.assertEqual((r["status"],r["schedule"]),("fee_table_anchor",3))
        self.assertEqual(candidate_anchor(ls[:10])["status"],"deferred_initial_items_not_1_2")
        self.assertIsNone(candidate_anchor(["2. The Regulations are amended in the Third Schedule by inserting after item 67"]))
    def test_fragment_and_close(self):
        self.assertEqual(fragment_number(["# Regulation 27","","27. Lodging of document Nil"]),(27,3))
        self.assertIsNone(fragment_number(["# Regulation 27. Procedure","","27. Lodging"]))
        self.assertIsNone(fragment_number(["# Regulation 27","","28. Lodging"]))
        self.assertEqual(closure(["# Regulation 67","","67. Fee ”.","","Made 26 June 2026"])["closing_quote_line"],3)
        self.assertIsNone(closure(["# Regulation 67","","67. Fee ”.","Still open","Made 26 June 2026"]))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    p.add_argument("--title-audit",type=Path);p.add_argument("--identity",type=Path)
    p.add_argument("--scope",type=Path);p.add_argument("--output",type=Path);p.add_argument("--lean",type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.title_audit,a.identity,a.scope,a.output,a.lean)),"missing input")
    sources=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw55=a.title_audit.read_bytes();raw57=a.identity.read_bytes();raw59=a.scope.read_bytes()
    d55=json.loads(raw55);d57=json.loads(raw57);d59=json.loads(raw59)
    require(d55["research_revision"]==d57["research_revision"]==d59["research_revision"]==rev,"baseline revision drift")
    require(d59["version"]=="v0.59" and d59["corpus_revision"]==PIN and
            d59["input_hashes"]["v55"]==sha256(raw55) and d59["input_hashes"]["v57"]==sha256(raw57),"baseline hash drift")
    m59=json.loads(MANIFEST59.read_bytes())
    _,cr,rest=replay59(sources,d55,d57,m59)
    lc,lr,folders,unsupported=scan_labuan(sources,m59)
    require((cr,rest,lr,folders,unsupported)==(d59["citation_dispositions"],d59["unchanged_observation_ids"],
            d59["labuan_term_observations"],d59["labuan_folder_inventory"],d59["unsupported_files"]),"v59 independent replay disagreement")
    raw=MANIFEST.read_bytes();m=json.loads(raw)
    require(m["version"]=="v0.61" and m["corpus_revision"]==PIN,"manifest pin")
    cc,crows,unchanged=identity(sources,d55,d59,m);sc,srows,deps,deleted=schedule_scope(sources,d59,m)
    lean,proof=lean_text(crows,cc,srows,sc,deps)
    paths=[a.output.resolve(),a.lean.resolve()]
    require(len(set(paths))==2 and all(not x.exists() and x!=sources.root and sources.root not in x.parents for x in paths),"unsafe output")
    report={"version":"v0.61","corpus_revision":PIN,"research_revision":rev,
            "scope":"Residual catalogue identity and strictly bounded numbered fee schedule fragments; no legal-effect determination.",
            "input_hashes":{"v55":sha256(raw55),"v57":sha256(raw57),"v59":sha256(raw59),"manifest":sha256(raw)},
            "counts":{"identity":cc,"schedule":sc,"generated_witnesses":len(proof)},
            "citation_dispositions":crows,"unchanged_original_ids":unchanged,"schedule_observations":srows,
            "labuan_dependency_rebindings":deps,"deleted_schedule_observation":deleted,
            "proof_index":proof,"evidence":m,"lean_sha256":sha256(lean.encode())}
    with paths[0].open("x",encoding="utf-8") as f:json.dump(report,f,indent=2,ensure_ascii=False);f.write("\n")
    with paths[1].open("x",encoding="utf-8") as f:f.write(lean)
    print(json.dumps({"counts":report["counts"],"review_candidates":[
        {"source":r["source_path"],"line":r["line"],"observed":r["observed_number"],
         "expected":r["expected_identity"]["number"]} for r in crows if r["disposition"]=="literal_disagreement_review"],
        "report_sha256":sha256(paths[0].read_bytes())},indent=2))
if __name__=="__main__":main()
