#!/usr/bin/env python3
"""v98–99: complete bounded marker triage and reference-context overlay.

This closes the classification queue, not the legal/source-currentness queue.
Pinned text, indexed editions and image-reviewed observations stay distinct.
"""
from __future__ import annotations
import argparse,json,re,unittest
from collections import Counter,defaultdict
from pathlib import Path
from reference_spans import ROOT,PIN,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id
from gap_penalty_replay_v84_v85 import restored,normal_address
from direct_offence_coverage_v86 import make_anchor
from embedded_address_actors_v92_v93 import readme_index
from root_context_virtual_v95_v96 import slice_file,EMP

CURRENCY="acts/1975/160-malaysian-currency-ringgit/s-002.md"
MP="acts/1980/237-members-of-parliament-remuneration/s-014.md"
FIN82="acts/1982/264-finance/s-009.md"
FIN85="acts/1985/323-finance-no-2/s-039.md"
FIN88="acts/1988/364-finance/s-024.md"
FIN98="acts/1998/578-finance/s-045.md"
FIN03="acts/2003/631-finance/s-025.md"
FIN05="acts/2005/644-finance/s-032.md"
LAB="acts/1990/445-labuan-business-activity-tax/s-028.md"
A28="acts/2024/a1741-labuan-business-activity-tax-amendment-no-2/s-028.md"
A29="acts/2024/a1741-labuan-business-activity-tax-amendment-no-2/s-029.md"
INT="acts/2016/778-interest-schemes/s-042.md"
NLC="acts/2020/828-national-land-code-revised-2020/s-012.md"
TAX="acts/2018/807-service-tax/s-056-a.md"
CUSTOMS="acts/1967/235-customs/s-141-z.md"
RUBBER="acts/1972/85-rubber-industry-smallholders-development-authority/s-004-e.md"
PRISON="acts/1995/537-prison/s-046-u.md"
CONSUMER="acts/1999/599-consumer-protection/s-024-z.md"
PINS={
 CURRENCY:"73c7f752ac22ecd18b96c4a244695fe3afb1ce0c",
 MP:"f8a6c008d3d374558b5d759b300be29b16d98bbb",
 FIN82:"0d042bcec4a2f96d531ca30255aca2cdeff83dc7",
 FIN85:"88f0ec97d4ae9b5fbcba24e8eb5690e7fa192885",
 FIN88:"430cd560571c826e602418722d342a28de33b828",
 FIN98:"58e2357172948b7a0147efb6f1db219cc81fcf4f",
 FIN03:"4b862a7c617987020f3fa4d3857e1758376d6b04",
 FIN05:"6265b11db156ae0c346704bb9c9e6edb48b51dc6",
 LAB:"a4b54eb6174ea4235ef3c6fc0949d069245bf347",
 A28:"c3148224707a13abeff070de5327dd40e5ef058a",
 A29:"e1db2e3148b44e60852f709566cb8745021749bb",
 INT:"5be61cf9dd45886d1a4db4f8d477c5cb27c06ea6",
 NLC:"da97730873c33180cbdf8e399b72b45daa9f5291",
 TAX:"ba40427d6d18777633c5804b22fc8eb9c5aa4064",
 CUSTOMS:"94539ae7a8f785d12c4a5bb59dd5b5207ef19966",
 RUBBER:"f5b9bf09553813414d2128001647d00f54e0a431",
 PRISON:"03430081143dbb6fc50f8ea50fd6bae4d9aa0045",
 CONSUMER:"d329c87e555d21ed45f150f84025f04205ea27a0",
}
# Root marker -> exact local command anchor, target type (section vs schedule
# paragraph). This is not a determination of the principal Act's current text.
AMEND={
 (CURRENCY,"18"):("by substituting for section 18 thereof","section"),
 (FIN82,"60B"):("the following new section 60B","section"),
 (FIN85,"15B"):("the following new paragraphs 15A and 15B","schedule_paragraph"),
 (FIN88,"34A"):("the following new paragraph 34A","schedule_paragraph"),
 (FIN98,"87A"):("by inserting after section 87 the following section","section"),
 (FIN03,"8A"):("by inserting after section 8 the following section","section"),
 (FIN05,"19A"):("by inserting after paragraph 19 the following paragraph","schedule_paragraph"),
 (FIN05,"75B"):("by inserting after paragraph 75 the following paragraphs","schedule_paragraph"),
}
MP_MARKERS={"15","16","17","19","20","21"}
NEW={
 CUSTOMS:{"readme":"cb4a0d3888d37926b0ebd9ea573e11f684dd0f34","edition":"2023-12-30",
    "sections":[("141Z",1,3,"Disposal of documents, etc."),("141AA",7,9,"Act or omission done in good faith"),("141AB",19,21,"Regulations in respect of the Tribunal")],
    "source":[{"url":"https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/1755735_BI/Act%20235%20-%20final%20%281.1.2023%29.pdf","edition":"2023-01-01","pdf_pages":[181,182],"kind":"earlier_official_indexed_text"}]},
 RUBBER:{"readme":"cb7493a3189106fdc48b8991a4ae444c0371a540","edition":"2016-11-01",
    "sections":[("4E",1,3,"Vacation of office"),("4F",25,27,"Delegation of the Authority’s functions and powers")],
    "source":[{"url":"https://faolex.fao.org/docs/pdf/mal222129.pdf","edition":"2016-11-01","pdf_pages":[3,17,18],"kind":"same_edition_reprint_indexed_text"}]},
 PRISON:{"readme":"748706c07ddfddbbbf143b81108b32704c977267","edition":"2025-12-12",
    "sections":[("46U",1,3,"Exemption of conditions for parole eligibility for transferred prisoners"),("47",11,13,"Effect of sentence of imprisonment")],
    "source":[{"url":"https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/3533463_BI/Act%20537%20%28Online%202026%29.pdf","edition":"2025-12-12","pdf_pages":[6,49,50],"kind":"same_edition_official_indexed_text"}]},
 CONSUMER:{"readme":"5651d3a65f9f4475527855a1eb2e273154dda77e","edition":"2021-11-01",
    "sections":[("24Z",1,3,"Contravention of section 24x or 24y to be an offence"),("24AA",11,13,"Regulations relating to credit sale transactions")],
    "source":[{"url":"https://www.kpdn.gov.my/images/2024/awam/akta/ttpm/Act%20599.pdf","edition":"2021-11-01","pdf_pages":[5,55],"kind":"same_edition_reprint_indexed_text"}]},
}
LAB_NOTE={"url":"https://www.hasil.gov.my/wp-content/uploads/LBATA-Act-445-online-version-as-at-1-January-2026.pdf","edition":"2026-01-01","pdf_pages":[52,53],"qualification":"official_indexed_text_page_images_unavailable"}
INT_SOURCE={"url":"https://www.ssm.com.my/acts/aktaBI_20160915_WJW007260AktaSkimKepentingan2016BI_nw.pdf","edition":"2016_enactment","pdf_pages":[49,50],"qualification":"earlier_indexed_text_page_images_unavailable"}
EXPECTED=Counter({"amendment_command_context_recovered":8,"schedule_paragraph_context_recovered":6,
                  "appended_amending_act_transition":1,"prior_image_reviewed_address":2,
                  "prior_indexed_text_address":7,"new_indexed_text_address_lead":4})
RESTARTS={(MP,167),(LAB,7),(INT,23),(NLC,27),(NLC,149),(TAX,11)}
def pin(src,path):
    ls,b,d=src.get(path)
    if path in PINS:require(b==PINS[path],"fixture blob drift "+path)
    return ls,b,d
def anchor(ls,n,phrase):
    l=ls[n-1];require(l.count(phrase)==1,"source phrase not unique on line")
    a=l.index(phrase);return make_anchor(ls,n-1,a,a+len(phrase))
def unique_phrase(ls,phrase,until=None):
    ns=[i+1 for i,l in enumerate(ls) if phrase in l and (until is None or i+1<until)]
    require(len(ns)==1,"source phrase multiplicity "+phrase)
    return anchor(ls,ns[0],phrase)
def replay_marker(src,m):
    require(m["id"]==exact_id(m),"marker ID drift")
    ls,b,d=pin(src,m["source_path"])
    require(b==m["source_blob"] and normal_address(restored(ls,m["marker_anchor"]))==m["marker_section"],"marker span drift")
    return ls
def finish(r):
    r["id"]=exact_id(r);return r
def text_body(ls,start,end):
    return [l for l in ls[start-1:end] if l.strip()]
def labuan_comparison(src):
    ls,_,_=pin(src,LAB);a,ab,_=pin(src,A28);b,bb,_=pin(src,A29)
    require(ls[4]=="Year of assessment 2025" and ls[14]=="Saving and transitional provision","transition heading drift")
    rows=[]
    for path,blob,section,start,end,original in [(A28,ab,"28",7,13,a),(A29,bb,"29",17,23,b)]:
        appended=text_body(ls,start,end);dedicated=text_body(original,3,len(original))
        require(appended==dedicated,"transition body not verbatim")
        rows.append(finish({"source_path":LAB,"source_blob":PINS[LAB],
            "note_body_parts":[make_anchor(ls,n-1,0,len(ls[n-1])) for n in range(start,end+1) if ls[n-1].strip()],
            "origin_path":path,"origin_blob":blob,"origin_act":"A1741","origin_section":section,
            "same_nonblank_lines":len(appended),"body_sha256":sha256("\n".join(appended).encode()),
            "source_review":LAB_NOTE,"disposition":"appended_amending_act_note_not_principal_root",
            "legal_replay_eligible":False}))
    return rows

def new_virtual(src,index,readmes):
    result=[];chars=0
    for path,q in NEW.items():
        ls,blob,_=pin(src,path);rd=readme_index(src,path.rsplit("/",1)[0],readmes)
        require(rd and rd["blob"]==q["readme"],"README drift "+path)
        f={**q,"blob":blob}
        if path==PRISON:
            # Part V belongs to the following section, not to section 46U.
            require(ls[6]=="PART V" and ls[8]=="EMPLOYMENT AND PRISON DISCIPLINE","Part boundary drift")
            # slice_file retains all lines; reclassify the two Part labels
            # from preceding body to explicit structural context on s47.
        rows,n=slice_file(ls,path,f,index,rd)
        if path==PRISON:
            part=[a for a in rows[0]["body_parts"] if a["line"] in (7,9)]
            require(len(part)==2,"Part context count")
            rows[0]["body_parts"]=[a for a in rows[0]["body_parts"] if a["line"] not in (7,9)]
            rows[1]["part_context_parts"]=part
            rows[0]["part_number"]="IVB";rows[1]["part_number"]="V"
        for r in rows:
            r["source_qualification"]="earlier_edition_indexed_text_only" if path==CUSTOMS else "same_edition_indexed_text_only"
            r["disposition"]="virtual_address_review_only"
            r["id"]=exact_id(r)
        chars+=n;result.extend(rows)
    require(len(result)==9 and sum(r["address_kind"]=="embedded_address_no_dedicated_path" for r in result)==5,"new virtual denominator")
    return result,chars

def marker_triage(src,v94,v96,v97,new,lab):
    old=v96["marker_context_overlay"]
    queue=[m for m in old if m["context"]=="unqualified_marker_no_dedicated_path"]
    rest=[m for m in old if m["context"]=="same_address_restart"]
    require(len(old)==414 and len(queue)==28 and len(rest)==6,"v96 denominators")
    prior_virtual={(r["source_path"],r["section"]):r for r in v94["virtual_sections"]+v96["indexed_text_virtual_sections"]}
    newidx={(r["source_path"],r["section"]):r for r in new}
    out=[]
    for m in queue:
        ls=replay_marker(src,m);p=m["source_path"];section=m["marker_section"];k=(p,section);n=m["marker_anchor"]["line"]
        row={"prior_marker_id":m["id"],"source_path":p,"source_blob":m["source_blob"],
             "marker_section":section,"marker_anchor":m["marker_anchor"],"legal_replay_eligible":False}
        if k in AMEND:
            phrase,kind=AMEND[k]
            row.update(disposition="amendment_command_context_recovered",target_kind=kind,
                       command_anchor=unique_phrase(ls,phrase,n),qualification="pinned_extraction_context_only")
        elif p==MP and section in MP_MARKERS:
            row.update(disposition="schedule_paragraph_context_recovered",target_kind="schedule_paragraph",
                       schedule_heading=unique_phrase(ls,"First Schedule",n),
                       schedule_reference=unique_phrase(ls,"[Sections 8, 10, 12 and 13]",n),
                       qualification="pinned_extraction_context_only")
        elif k==(LAB,"29"):
            row.update(disposition="appended_amending_act_transition",origin_record_id=lab[1]["id"],
                       qualification="exact_pinned_body_comparison_and_official_indexed_note")
        elif k in prior_virtual:
            r=prior_virtual[k];require(r["id"]==exact_id(r),"prior virtual ID drift")
            row.update(disposition="prior_image_reviewed_address" if p==EMP else "prior_indexed_text_address",
                       virtual_section_id=r["id"])
        elif k in newidx:
            row.update(disposition="new_indexed_text_address_lead",virtual_section_id=newidx[k]["id"],
                       qualification=newidx[k]["source_qualification"])
        else:raise ValueError("unclassified marker "+repr(k))
        out.append(finish(row));src.cache.pop(p,None)
    require(Counter(r["disposition"] for r in out)==EXPECTED,"marker classification denominator")
    restarts=[]
    for m in rest:
        ls=replay_marker(src,m);p=m["source_path"];n=m["marker_anchor"]["line"]
        require((p,n) in RESTARTS,"unexpected restart")
        row={"prior_marker_id":m["id"],"source_path":p,"source_blob":m["source_blob"],
             "marker_anchor":m["marker_anchor"],"section":m["marker_section"],"legal_replay_eligible":False}
        if p==MP:
            row.update(disposition="same_number_schedule_paragraph",
                       schedule_heading=unique_phrase(ls,"First Schedule",n),
                       schedule_reference=unique_phrase(ls,"[Sections 8, 10, 12 and 13]",n))
        elif p==LAB:
            row.update(disposition="same_number_appended_amending_act_note",origin_record_id=lab[0]["id"])
        elif p==INT:
            # Prefix (1)-(5) repeated exactly, with heading appended to
            # the first copy. The second copy continues through (8).
            first=text_body(ls,3,21);second=text_body(ls,23,41)
            require(first[-1].endswith(" Stop order"),"repeat heading drift")
            first[-1]=first[-1][:-len(" Stop order")]
            require(first==second and len(first)==len(second)==10,"repeated prefix not exact")
            require(ls[42].startswith("(6) ") and ls[58].startswith("(8) "),"continuation drift")
            row.update(disposition="exact_extracted_duplicate_prefix",matched_nonblank_lines=len(first),
                       prefix_sha256=sha256("\n".join(first).encode()),source_review=INT_SOURCE,
                       first_parts=[make_anchor(ls,i-1,0,len(ls[i-1])-(len(" Stop order") if i==21 else 0)) for i in range(3,22) if ls[i-1].strip()],
                       second_parts=[make_anchor(ls,i-1,0,len(ls[i-1])) for i in range(23,42) if ls[i-1].strip()])
        elif p==NLC:
            territory="Kuala Lumpur" if n==27 else "Putrajaya"
            phrase="In its application to the Federal Territory of "+territory
            row.update(disposition="territorial_modification_note",territory=territory,
                       territory_anchor=unique_phrase(ls,phrase,n),
                       qualification="pinned_modification_note_only")
        elif p==TAX:
            require(v97["prior_marker_id"]==m["id"] and len(v97["records"])==2,"v97 lineage drift")
            row.update(disposition="part_qualified_identity_previously_reviewed",qualified_record_ids=[r["id"] for r in v97["records"]])
        restarts.append(finish(row));src.cache.pop(p,None)
    require(len({r["prior_marker_id"] for r in out+restarts})==34,"marker conservation")
    return out,restarts

def reconcile(src,v96,v94,triage):
    bymarker={r["prior_marker_id"]:r for r in triage}
    markers={r["id"]:r for r in v96["marker_context_overlay"]}
    virtual={r["section"]:r for r in v94["virtual_sections"]}
    rows=[]
    for r in v96["reference_join_overlay"]:
        require(r["id"]==exact_id(r),"reference join ID drift")
        ls,b,_=src.get(r["source_path"]);require(b==r["source_blob"],"reference source drift")
        token=restored(ls,r["source_anchor"])
        require(token.upper()==r["target"],"reference token drift")
        require(all(k in markers for k in r["marker_ids"]),"marker join missing")
        contexts=r["marker_contexts"]
        q={"prior_join_id":r["id"],"prior_occurrence_id":r["prior_occurrence_id"],"source_path":r["source_path"],
           "source_blob":b,"source_anchor":r["source_anchor"],"target":r["target"],"marker_ids":r["marker_ids"],
           "prior_context_disposition":r["prior_context_disposition"],"prior_queue":r["prior_queue"],
           "legal_replay_eligible":False}
        if contexts==["explicit_amendment_command_context"]:
            q["disposition"]="prior_amendment_context_preserved"
        elif all(k in bymarker and bymarker[k]["disposition"]=="amendment_command_context_recovered" for k in r["marker_ids"]):
            q.update(disposition="new_amendment_context_link",triage_ids=[bymarker[k]["id"] for k in r["marker_ids"]])
        else:
            require(r["source_path"]==EMP.rsplit("/",1)[0]+"/s-032.md" and b=="33aeca6000426ef7c95f2804968a0adead2f89bc" and r["target"]=="13D","unexpected reference join")
            require(r["source_anchor"]["line"]==21 and ls[20].startswith("[Sections ") and ls[20].endswith("]"),"schedule reference context")
            q.update(disposition="image_reviewed_virtual_target_observed",reference_context="First Schedule bracket_reference",
                     schedule_heading=unique_phrase(ls,"First Schedule",21),virtual_target_id=virtual["13D"]["id"],
                     scope_limit="target address observed; legal reference binding and currentness not adjudicated")
        rows.append(finish(q));src.cache.pop(r["source_path"],None)
    require(len(rows)==len({r["prior_occurrence_id"] for r in rows})==81,"reference join conservation")
    require(Counter(r["disposition"] for r in rows)=={"prior_amendment_context_preserved":74,"new_amendment_context_link":6,"image_reviewed_virtual_target_observed":1},"reference context counts")
    return rows

def lean_text():
    return """namespace MarkerClosureV98V99
inductive Scope where
  | principal
  | schedule
  | amendingNote
  | territoryKL
  | territoryPutrajaya
  deriving DecidableEq
structure Address where
  instrument : String
  scope : Scope
  number : String
  deriving DecidableEq
theorem principal_vs_schedule : (⟨"237", .principal, "14"⟩ : Address) ≠ ⟨"237", .schedule, "14"⟩ := by decide
theorem transition_vs_principal : (⟨"445", .principal, "28"⟩ : Address) ≠ ⟨"A1741", .amendingNote, "28"⟩ := by decide
theorem territorial_distinction : (⟨"828", .territoryKL, "12"⟩ : Address) ≠ ⟨"828", .territoryPutrajaya, "12"⟩ := by decide
theorem marker_dispositions : (8 : Nat) + 6 + 1 + 2 + 7 + 4 = 28 := by decide
theorem reference_dispositions : (74 : Nat) + 6 + 1 = 81 := by decide
theorem scope_review_inventory : (28 : Nat) + 6 = 34 := by decide
theorem bound_cues_unchanged : (435 : Nat) + 848 = 1283 := by decide
end MarkerClosureV98V99
"""

class Tests(unittest.TestCase):
    def test_denominators(self):
        self.assertEqual(len(AMEND),8)
        self.assertEqual(sum(EXPECTED.values()),28)
        self.assertEqual(len(RESTARTS),6)
    def test_phrase_bounds(self):
        ls=["other","quoted target","other"]
        self.assertEqual(restored(ls,unique_phrase(ls,"target",3)),"target")
        with self.assertRaises(ValueError):unique_phrase(ls,"target",2)
        with self.assertRaises(ValueError):unique_phrase(["target","target"],"target")
    def test_text_body(self):
        self.assertEqual(text_body(["head","","one","","two"],3,5),["one","two"])

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    for k in ("v93","v94","v96","v97","output","lean"):p.add_argument("--"+k,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.v93,a.v94,a.v96,a.v97,a.output,a.lean)),"missing inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw={k:getattr(a,k).read_bytes() for k in ("v93","v94","v96","v97")};docs={k:json.loads(v) for k,v in raw.items()}
    for k,d in docs.items():require(d["version"]=="v0."+k[1:] and d["corpus_revision"]==PIN and d["research_revision"]==rev,"baseline drift "+k)
    for consumer,producer in (("v94","v93"),("v96","v93"),("v96","v94"),("v97","v93"),("v97","v96")):
        require(docs[consumer]["input_hashes"][producer]==sha256(raw[producer]),"input hash chain")
    roots=docs["v93"]["file_root_inventory"];require(len(roots)==31457,"root denominator")
    index=defaultdict(list)
    for f in roots:index[(f["source_path"].rsplit("/",1)[0],f["file_section"])].append(f["source_path"])
    new,chars=new_virtual(src,index,{})
    lab=labuan_comparison(src)
    triage,restarts=marker_triage(src,docs["v94"],docs["v96"],docs["v97"],new,lab)
    joins=reconcile(src,docs["v96"],docs["v94"],triage)
    counts={"unqualified_marker_reviews":len(triage),"unclassified_marker_reviews":0,
      "marker_dispositions":dict(Counter(r["disposition"] for r in triage)),
      "same_address_restart_reviews":len(restarts),"restart_dispositions":dict(Counter(r["disposition"] for r in restarts)),
      "new_virtual_records":len(new),"new_embedded_address_leads":5,"new_virtual_nonwhitespace_characters_preserved":chars,
      "appended_note_sections_compared":len(lab),"reference_join_reviews":len(joins),
      "reference_dispositions":dict(Counter(r["disposition"] for r in joins)),
      "prior_bound_cues_preserved":435,"confirmed_legal_defects":0,"legal_replay_eligible":0}
    lean=lean_text()
    report={"version":"v0.99","research_revision":rev,"corpus_revision":PIN,
      "input_hashes":{k:sha256(v) for k,v in raw.items()},"counts":counts,
      "marker_triage":triage,"same_address_restarts":restarts,"indexed_virtual_sections":new,
      "appended_transition_comparisons":lab,"reference_join_review":joins,
      "lean_sha256":sha256(lean.encode()),
      "limits":"All selected markers have review dispositions, not verified legal resolutions. New virtual leads have indexed-text evidence only. No source mutation or promotion to operative law."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(lean)
    print(json.dumps({"counts":counts,"new_embedded_addresses":[[r["source_path"],r["section"],r["source_qualification"]] for r in new if r["address_kind"]=="embedded_address_no_dedicated_path"],
        "report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
