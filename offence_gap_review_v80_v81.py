#!/usr/bin/env python3
"""v80–81: bounded penalty overlap model and complete v78 gap triage.
No legal effect or legal contradiction is certified.
"""
from __future__ import annotations
import argparse,json,re,unittest
from collections import Counter
from pathlib import Path
from reference_spans import ROOT,PIN,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id,make_span,read_span
from duplicate_review_v77_v78 import EDU,EDU_EN,EDU_MS,EDU_2016

DUTY="acts/1996/550-education/s-094.md"
EDU_BLOB="44f20c0e76a89d1eda542307f6311ed3224bdda4"
DUTY_BLOB="2600ee6a29942a75d48fb3a0ab6ff297b0c6eaa9"
# Source-bound review dispositions, not automatic inference from gaps.
# Each entry includes the pinned blob and exact local clue.
GAPS={
"acts/1927/593-criminal-procedure-code/s-009.md":("a0d77e212648f715ae670ca7d8c0a28cf4adc70a","explicit_deleted_range",r"\(b\)[–—-]\(c\)\s*\(Deleted by Act A908\)"),
"acts/1949/208-trustee/s-005.md":("dfbfd6645383dc88fb95025e996fef476d532358","image_reviewed_numbering_gap",r"paragraph\s+3\(b\)"),
"acts/1993/507-abattoirs-privatization/s-011.md":("0252d485af3be8e1f0310dece7900e0d8ba92331","unresolved_gap",r"^\s*\(c\)"),
"acts/1995/538-town-planners/s-036.md":("b924ac13da99e2579239fb3a9d73f1dc52dbe0f6","inline_label_present",r";\s*\(e\)\s+"),
"acts/1996/549-standards-of-malaysia/s-008.md":("ad40aa9cad1a9a7c790a321ad093194b4de99e62","unresolved_gap",r"^\s*\(c\)"),
"acts/2009/701-central-bank-of-malaysia/s-055.md":("b8b48b79e1785fdbc5faec8227a7b5bcfdbff131","image_reviewed_numbering_gap",r"^\s*\(c\)"),
"subsidiary/2012/pua-0338-double-taxation-relief-the-government-of-the-republic-of-ind/para-005.md":("37f42b03bb50a2e3f39d676115ae5fba7cec1bf2","page_fragment_candidate",r"\b50\s+goods or merchandise on behalf of the enterprise"),
"subsidiary/2013/pua-0119-petroleum-income-tax-accelerated-capital-allowances-marginal/rule-008.md":("14b865010572422ff6963e81225f480236b8e21b","page_fragment_candidate",r"\b6\s+or arrangement made by the Government"),
"subsidiary/2013/pua-0214-water-services-industry-planning-design-and-construction-of/rule-007.md":("757997424893fae6fcacc427558c4ec77507fd75","unresolved_gap",r"^\s*\(d\)"),
"subsidiary/2014/pua-0119-malaysian-rubber-board-licensing-and-permit-regulations/reg-051.md":("b904b8b0a3473aa1e5c0ad2606c263216f8aa0b9","unresolved_gap",r"^\s*\(c\)"),
"subsidiary/2016/pua-0179-international-transfer-of-prisoners-regulations/reg-007.md":("923d5b153c560f63b9218a54763d3b3284c48515","unresolved_gap",r"^\s*\(c\)"),
"subsidiary/2019/pua-0397-customs-regulations/reg-018.md":("47f72e323721e6948f8445af31cabc295118ef51","page_prefixed_label_present",r"\b164\s+\(c\)\s+"),
"subsidiary/2021/pua-0071-loans-guarantee-bodies-corporate-remission-of-tax-and-stamp/para-003.md":("94a946d041e65f22fdb77c156b1f7d5eb27605fe","page_fragment_candidate",r"\b4\s+Sdn\.\s+Bhd\.\s+pursuant to the Sukuk Murabahah"),
"subsidiary/2025/pua-0445-administration-of-islamic-law-federal-territories-wakaf-rule/rule-016.md":("93b068cadeb60b324d8f5a60a6144a78f77106b3","spaced_label_present",r"\(\s+b\)\s+mawquf"),
}
EXPECTED=Counter({"explicit_deleted_range":1,"inline_label_present":1,"spaced_label_present":1,
"page_prefixed_label_present":1,"page_fragment_candidate":3,"image_reviewed_numbering_gap":2,"unresolved_gap":5})
IMAGE={
"acts/1949/208-trustee/s-005.md":{"url":"https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/Act%20%20208%20-%2031.3.2016.pdf","version":"2016 reprint","page":14,"observed_labels":["a","d"],"separate_reference_status":"3(b) reference replayed in pinned extraction only"},
"acts/2009/701-central-bank-of-malaysia/s-055.md":{"url":"https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/1683920_BI/Draf%20Kedua%20Act%20701%20(final)(KU)%20(1).pdf","version":"2020-11-01","page":62,"observed_labels":["a","c"]},
}
def matches(lines,pattern,lo=0,hi=None):
    out=[]
    for i in range(lo,len(lines) if hi is None else hi):
        for m in re.finditer(pattern,lines[i],re.I):
            sp=make_span(lines[i],m.start(),m.end())
            require(read_span(lines[i],sp)==m.group(0),"clue span drift")
            out.append({"line":i+1,"span":sp,"text_sha256":sha256(m.group(0).encode())})
    return out

def one(lines,pattern,lo=0,hi=None):
    h=matches(lines,pattern,lo,hi)
    require(len(h)==1,"expected one source anchor: "+pattern)
    return h[0]

def penalty(sources,prior):
    ls,blob,_=sources.get(EDU);ds,db,_=sources.get(DUTY)
    require(blob==EDU_BLOB and db==DUTY_BLOB,"Education source drift")
    section2=one(ls,r"^\(2\) A person who")
    section3=one(ls,r"^\(3\) A person who")
    lo,mid=section2["line"],section3["line"]-1
    conduct=r"being the chairman of (?:a|the) board of governors of an educational institution contravenes subsection 94\(1\)"
    a=one(ls,conduct,lo,mid);b=one(ls,conduct,mid+1)
    label2=one(ls,r"^\(d\)\s+being the chairman",a["line"]-1,a["line"])
    label3=one(ls,r"^\(c\)\s+being the chairman",b["line"]-1,b["line"])
    require(len(matches(ls,r"^\(d\)",lo,a["line"]))==2,"printed duplicate occurrence drift")
    high=one(ls,r"fine not exceeding thirty thousand ringgit or to imprisonment for a term not exceeding two years or to both",lo,mid)
    low=one(ls,r"fine not exceeding five thousand ringgit",mid+1)
    duty=one(ds,r"within twenty-one days of the retirement or cessation")
    require(prior["disposition"]=="reprint_bilingual_numbering_discrepancy","numbering lineage drift")
    return {"kind":"same_reference_conduct_penalty_overlap_candidate","source_path":EDU,"source_blob":blob,
      "prior_numbering_review_id":prior["id"],"duty":{"path":DUTY,"blob":db,"address":"94(1)","deadline_days":21,"anchor":duty},
      "occurrences":[{"address":"132(2)(d)","printed_label_occurrence":2,"conduct":a,"label_anchor":label2,"penalty_anchor":high,"fine_max_ringgit":30000,"imprisonment_max_months":24},
                     {"address":"132(3)(c)","printed_label_occurrence":1,"conduct":b,"label_anchor":label3,"penalty_anchor":low,"fine_max_ringgit":5000,"imprisonment_max_months":None}],
      "source_review":[{"url":EDU_EN,"version":"2020-07-01","pages":[85,86,87,66]},{"url":EDU_MS,"version":"2020-07-01","pages":[90,91]},{"url":EDU_2016,"version":"2016-07","pages":[85,86]}],
      "model":{"scope":"abstract positive fine ceilings only","common_fine_ringgit":5000,"higher_only_example_ringgit":5001,"lower_ceiling_subset_of_higher":True},
      "legal_effect":"unresolved","confirmed_legal_defect":False,"legal_replay_eligible":False,
      "limits":"Same referenced duty and closely matching actor/conduct wording are not proof of identical legal triggers, actual sentencing options, statutory conflict or double punishment. None means no imprisonment term specified in this clause, not a global prohibition."}

def gap(sources,r):
    p=r["source_path"];blob,kind,pattern=GAPS[p]
    ls,actual,_=sources.get(p)
    require(actual==blob==r["source_blob"],"gap blob drift "+p)
    require(r["id"]==exact_id(r),"v78 row ID drift")
    for t in r["source_tokens"]:
        require(read_span(ls[t["line"]-1],t["span"])==t["label"],"prior span drift "+p)
    clues=matches(ls,pattern)
    require(bool(clues),"source clue missing "+p)
    item={"prior_review_id":r["id"],"prior_group_id":r["prior_group_id"],"source_path":p,"source_blob":blob,
          "parent":r["parent"],"prior_tokens":r["source_tokens"],"missing_labels":r["missing_between_observed_endpoints"],
          "disposition":kind,"source_clues":clues,"legal_effect":"unresolved","confirmed_legal_defect":False,"legal_replay_eligible":False}
    if p in IMAGE:item["page_image_review"]=IMAGE[p]
    item["limits"]="Candidate disposition only. A present label need not imply complete extracted text; an image-reviewed numbering gap does not establish an omitted operative provision. Historical status and amendment history remain open."
    item["id"]=exact_id(item)
    return item

def build(src,v78,v79):
    old=v78["reviews"]
    require(len(old)==20 and len({r["id"] for r in old})==20,"review denominator")
    require(all(r["id"]==exact_id(r) for r in old),"old row identity")
    require(v79["preserved_v78_candidate_ids"]==v78["preserved_candidate_ids"],"coverage overlay lineage")
    gaps=[r for r in old if r["disposition"]=="gap_review_pending"]
    require(len(gaps)==14 and {r["source_path"] for r in gaps}==set(GAPS),"gap inventory drift")
    rows=[gap(src,r) for r in gaps]
    c=Counter(r["disposition"] for r in rows)
    require(c==EXPECTED,"disposition drift")
    p=penalty(src,next(r for r in old if r["source_path"]==EDU))
    p["id"]=exact_id(p)
    return {"prior_reviews_preserved":20,"gap_reviews":14,"dispositions":dict(c),
            "penalty_overlap_candidates":1,"confirmed_legal_defects":0,"legal_replay_eligible":0},rows,p

def lean_text(counts):
    return "\n".join(["namespace OffenceGapReviewV80V81",
      "def highFine (n : Nat) : Prop := 0 < n ∧ n ≤ 30000",
      "def lowFine (n : Nat) : Prop := 0 < n ∧ n ≤ 5000",
      "theorem common_fine : highFine 5000 ∧ lowFine 5000 := by unfold highFine lowFine; decide",
      "theorem distinct_ceilings : highFine 5001 ∧ ¬ lowFine 5001 := by unfold highFine lowFine; decide",
      "theorem low_in_high (n : Nat) (h : lowFine n) : highFine n := ⟨h.1, Nat.le_trans h.2 (by decide)⟩",
      "theorem not_disjoint : ∃ n, highFine n ∧ lowFine n := ⟨5000, common_fine⟩",
      "theorem different_printed_addresses : ((2,4,2) : Nat × Nat × Nat) ≠ (3,3,1) := by decide",
      "theorem all_gaps_dispositioned : (1 : Nat) + 1 + 1 + 1 + 3 + 2 + 5 = 14 := by decide",
      "theorem prior_inventory_preserved : (6 : Nat) + 14 = 20 := by decide",
      "end OffenceGapReviewV80V81",""])

class Tests(unittest.TestCase):
    def test_count(self):
        self.assertEqual(Counter(x[1] for x in GAPS.values()),EXPECTED)
    def test_span(self):
        self.assertEqual(one(["(b)—(c) (Deleted by Act A908)"],GAPS["acts/1927/593-criminal-procedure-code/s-009.md"][2])["line"],1)
        self.assertEqual(one(["164 (c) text"],r"\b164\s+\(c\)\s+")["line"],1)
    def test_bounds(self):
        self.assertEqual([n for n in (0,1,5000,5001,30000,30001) if 0<n<=5000],[1,5000])
        self.assertTrue(all(n<=30000 for n in range(1,5001)))
    def test_ambiguous(self):
        with self.assertRaises(Exception):one(["x","x"],"x")
        with self.assertRaises(Exception):one(["y"],"x")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus",nargs="?",type=Path)
    for name in ("v78","v79","output","lean"):p.add_argument("--"+name,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.v78,a.v79,a.output,a.lean)),"missing input")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw78=a.v78.read_bytes();raw79=a.v79.read_bytes();v78=json.loads(raw78);v79=json.loads(raw79)
    for r,v in ((v78,"v0.78"),(v79,"v0.79")):
        require(r["version"]==v and r["corpus_revision"]==PIN and r["research_revision"]==rev,"baseline drift")
    require(v79["input_hashes"]["v78"]==sha256(raw78),"baseline hash chain")
    counts,rows,case=build(src,v78,v79);lean=lean_text(counts)
    report={"version":"v0.81","research_revision":rev,"corpus_revision":PIN,"input_hashes":{"v78":sha256(raw78),"v79":sha256(raw79)},
        "counts":counts,"gap_reviews":rows,"penalty_candidate":case,"preserved_v78_candidate_ids":v78["preserved_candidate_ids"],
        "lean_sha256":sha256(lean.encode()),"limits":"Source-local bounded review only. Arithmetic certificates are not legal determinations."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,indent=2,ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(lean)
    print(json.dumps({"counts":counts,"report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
