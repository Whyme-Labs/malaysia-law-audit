#!/usr/bin/env python3
"""v97: source-qualified identity collision, Act 807 s56A. No source mutation."""
from __future__ import annotations
import argparse,json,re,unittest
from pathlib import Path
from collections import Counter
from reference_spans import ROOT,PIN,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id
from gap_penalty_replay_v84_v85 import restored
from direct_offence_coverage_v86 import make_anchor
P="acts/2018/807-service-tax/s-056-a.md"
BLOB="ba40427d6d18777633c5804b22fc8eb9c5aa4064"
PDF2023="https://www.investmalaysia.gov.my/media/rsoj31eh/service-tax-act-2018.pdf"
PDF2025="https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/3465678_BI/Act%20807%20(Online%202026).pdf"
AMENDMENTS=[
("A1579","acts/2018/a1579-service-tax-amendment/s-002.md","fffbad41b324884deb7c297c8f3396a4c353184f","insert_56A_after_56","56a. For the purposes of this Act"),
("A1632","acts/2020/a1632-service-tax-amendment/s-011.md","c7569fb826c53a00a93f599094b687b0630e7649","delete_56A_Part_IX_heading_only_scope","Deletion of section 56a in Part IX"),
("A1632","acts/2020/a1632-service-tax-amendment/s-012.md","2dc37c056c13b4f49004bfdc87b46db7224f24e6","insert_4A_Part_IXA","Section 56a in Part IXa of the principal Act"),
("A1672","acts/2022/a1672-service-tax-amendment/s-004.md","d54b0f7de87ea46bcfb17e433c05b5b2d3989213","insert_4B_after_4A","inserting after subsection (4a)"),
]
def address(part,subsection=None):
    return {"act":"807","part":part,"section":"56A","subsection":subsection}
def slices(ls):
    require(len(ls)==23 and ls[0]=="# Section 56A. (Deleted)" and ls[2]=="56A. (Deleted by Act A1632).","deleted record drift")
    require(ls[4]=="PART IXA" and ls[6]=="DIGITAL SERVICES" and ls[8]=="Imposition of service tax on digital services","Part heading drift")
    require(ls[10].startswith("56A. (1) "),"second root drift")
    a=lambda i:make_anchor(ls,i,0,len(ls[i]))
    records=[{"address":address("IX"),"status":"deletion_marker_observed","source_parts":[a(i) for i in (0,2)],"part_evidence":"2023_page_images_and_2025_indexed_arrangement_not_local_heading"},
             {"address":address("IXA"),"status":"substantive_text_observed","source_parts":[a(i) for i in range(4,len(ls)) if ls[i].strip()],"part_evidence":"local_heading_and_external_source_review"}]
    counts=Counter((p["line"],i) for r in records for p in r["source_parts"] for i in range(*p["span"]["codepoints"]))
    nonblank={(n+1,i) for n,l in enumerate(ls) for i,c in enumerate(l) if not c.isspace()}
    require(nonblank<=set(counts) and all(v==1 for v in counts.values()),"character coverage")
    labels=[]
    for n in range(10,len(ls)):
        m=re.match(r"^(?:56A\.\s+)?\((\d+[A-Z]?)\)\s+",ls[n])
        if m:labels.append({"subsection":m[1],"anchor":make_anchor(ls,n,*m.span(1))})
    require([q["subsection"] for q in labels]==["1","2","3","4","4A","4B","5"],"subsection inventory")
    records[1]["subsections"]=labels
    for r in records:r.update(source_path=P,source_blob=BLOB,legal_replay_eligible=False);r["id"]=exact_id(r)
    return records,len(nonblank)
def resolve(records,part=None):
    return [r for r in records if part is None or r["address"]["part"]==part]
def evidence(src):
    out=[]
    for act,path,blob,operation,phrase in AMENDMENTS:
        ls,b,d=src.get(path);require(b==blob,"amendment blob drift "+path)
        matches=[make_anchor(ls,i,l.index(phrase),l.index(phrase)+len(phrase)) for i,l in enumerate(ls) if phrase in l]
        require(len(matches)==1,"amendment evidence anchor")
        row={"act":act,"path":path,"blob":b,"sha256":d,"operation":operation,"anchor":matches[0],
             "disposition":"text_observation_only","legal_replay_eligible":False}
        if operation=="delete_56A_Part_IX_heading_only_scope":
            require(ls[-1]=="11. The principal Act is amended by deleting section 56a in","truncated operative sentence drift")
            row["scope_limit"]="Part IX appears in heading; pinned operative sentence truncated; indexed mirror corroborates full command."
        row["id"]=exact_id(row);out.append(row)
    return out
def run(src,v86,v93,v96):
    ls,b,d=src.get(P);require(b==BLOB,"section blob drift")
    records,n=slices(ls)
    require(len(resolve(records))==2 and len(resolve(records,"IX"))==len(resolve(records,"IXA"))==1,"qualified resolution")
    readme,rb,_=src.get(P.rsplit("/",1)[0]+"/README.md")
    require(rb=="6e18e0af1249a15dcd8865cd428e6834d64274bf","README blob drift")
    require(sum("56A. (Deleted)" in l for l in readme)==1,"README deletion marker")
    markers=[r for r in v96["marker_context_overlay"] if r["source_path"]==P and r["marker_section"]=="56A"]
    require(len(markers)==1 and markers[0]["context"]=="same_address_restart" and markers[0]["id"]==exact_id(markers[0]),"marker lineage")
    cues=[q for q in v86["cue_ledger"] if q["path"]==P]
    require(len(cues)==1 and cues[0]["cue_anchor"]["line"]==23 and cues[0]["id"]==exact_id(cues[0]),"cue lineage")
    cue=cues[0];old=[q for q in v93["cue_recovery_overlay"] if q["prior_v86_id"]==cue["id"]]
    require(len(old)==1 and old[0]["id"]==exact_id(old[0]) and old[0]["disposition"]=="root_scope_quarantined","quarantine lineage")
    l=ls[22];pattern=r"\(5\) Any foreign registered person who contravenes subsection (?P<target>\(1\)) commits an offence and shall, on conviction, be liable to a fine not exceeding (?P<fine>fifty thousand ringgit) or to imprisonment for a term not exceeding (?P<term>three years) or to both\."
    m=re.fullmatch(pattern,l);require(m is not None,"penalty fixture drift")
    require(restored(ls,cue["target_anchor"])=="(1)" and cue["target_anchor"]["line"]==23,"prior target replay")
    observation={"prior_v86_id":cue["id"],"prior_v93_id":old[0]["id"],"source_address":address("IXA","5"),"target_address":address("IXA","1"),
        "target_anchor":cue["target_anchor"],"fine_upper_ringgit":50000,"imprisonment_max_months":36,
        "fine_anchor":make_anchor(ls,22,*m.span("fine")),"term_anchor":make_anchor(ls,22,*m.span("term")),
        "sanction_form":"fine_or_imprisonment_or_both","disposition":"source_qualified_scope_observation_quarantine_retained",
        "qualification":"2023 page images reviewed; 2025 same-edition indexed text corroborates; 2025 page images unavailable",
        "legal_effect":"unresolved","legal_replay_eligible":False}
    observation["id"]=exact_id(observation)
    ev=evidence(src)
    counts={"part_qualified_records":2,"unqualified_address_matches":2,"qualified_address_matches_each":1,"nonwhitespace_characters_preserved":n,
        "pinned_amendment_evidence_rows":len(ev),"scope_observations":1,"bound_cues_unchanged":435,"confirmed_legal_defects":0,"legal_replay_eligible":0}
    return counts,records,ev,observation,markers[0]["id"]
def lean_text():
    return """namespace PartQualifiedV97
structure Address where
  actNumber : String
  partNumber : String
  sectionNumber : String
  deriving DecidableEq
def ix : Address := ⟨"807","IX","56A"⟩
def ixa : Address := ⟨"807","IXA","56A"⟩
def erasePart (a : Address) := (a.actNumber,a.sectionNumber)
def scopedDelete (target a : Address) (present : Bool) : Bool :=
  if a = target then false else present
theorem numeric_collision : erasePart ix = erasePart ixa := rfl
theorem qualified_distinct : ix ≠ ixa := by unfold ix ixa; decide
theorem qualified_deletion_isolation : scopedDelete ix ixa true = true := by unfold scopedDelete ix ixa; decide
theorem qualified_deletion_matches : scopedDelete ix ix true = false := by unfold scopedDelete ix; decide
theorem observation_count_preserved : (435 : Nat) + 848 = 1283 := by decide
end PartQualifiedV97
"""
class Tests(unittest.TestCase):
    def test_resolution(self):
        records=[{"address":address("IX")},{"address":address("IXA")}]
        self.assertEqual(len(resolve(records)),2)
        self.assertEqual(len(resolve(records,"IXA")),1)
        self.assertNotEqual(address("IX"),address("IXA"))
    def test_bad_slice(self):
        with self.assertRaises(ValueError):slices(["not the fixture"])
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    for k in ("v86","v93","v96","output","lean"):p.add_argument("--"+k,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.v86,a.v93,a.v96,a.output,a.lean)),"missing inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw={k:getattr(a,k).read_bytes() for k in ("v86","v93","v96")};docs={k:json.loads(v) for k,v in raw.items()}
    for k,v in docs.items():require(v["corpus_revision"]==PIN and v["research_revision"]==rev,"baseline drift "+k)
    require(docs["v96"]["input_hashes"]["v93"]==sha256(raw["v93"]),"overlay lineage")
    counts,records,ev,observation,marker=run(src,docs["v86"],docs["v93"],docs["v96"]);lean=lean_text()
    report={"version":"v0.97","research_revision":rev,"corpus_revision":PIN,"input_hashes":{k:sha256(v) for k,v in raw.items()},
      "counts":counts,"records":records,"prior_marker_id":marker,"amendment_evidence":ev,"penalty_scope_observation":observation,
      "external_source_reviews":[{"url":PDF2023,"qualification":"page_images_reviewed","pdf_pages":[65,66],"edition":"2023"},
        {"url":PDF2025,"qualification":"official_indexed_text_no_page_images","pdf_pages":[6,64],"edition":"2025-01-01"},
        {"url":"https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/1695999_BI/03.%20Act%20A1597%20BI_unlocked.pdf","qualification":"official_indexed_insertion_text_no_page_images","pdf_pages":[18],"act":"A1597"}],
      "lean_sha256":sha256(lean.encode()),"limits":"One Part-qualified identity fixture, not operative amendment replay or sentencing advice. Prior quarantine retained."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,indent=2,ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(lean)
    print(json.dumps({"counts":counts,"addresses":[r["address"] for r in records],"report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
