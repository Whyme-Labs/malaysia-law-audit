#!/usr/bin/env python3
"""v77: close six duplicate-group reviews; v78: definition-local scope overlay.

Retain all twenty v75 duplicate/gap groups and their identities. An observed
numbering discrepancy in a reprint is not a conclusion about operative law.
"""
from __future__ import annotations
import argparse
import json
import re
import unittest
from collections import Counter
from pathlib import Path

from reference_spans import ROOT,PIN,canonical,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id,make_span,read_span

EDU="acts/1996/550-education/s-132.md"
CUSTOMS="subsidiary/2012/pua-0491-customs-prohibition-of-exports-order/para-003.md"
P16="subsidiary/2016/pua-0349-price-control-and-anti-profiteering-mechanism-to-determine-u/"
P18="subsidiary/2018/pua-0130-price-control-and-anti-profiteering-mechanism-to-determine-u/"
EXPECTED={
 EDU:("44f20c0e76a89d1eda542307f6311ed3224bdda4","dfb7f34fa9a31a50053408adafca5aa7ece95575779dacf634741815c93f3f4f","abdd efgh".replace(" ",""),"2"),
 CUSTOMS:("e297ac1b7904a3ea07e1321395cbd9b0e4b7cee7","fb580373c770b288f2f8792d80a498f43df0a4851ba92b07bf9f478bf629d394","abb",None),
 P16+"reg-005.md":("69ce4c430375884a6b23b00c21fa12896fda5915","57d99bc57c8204cf6b6f8617a2876971bfb8b9f30fff97df3d7611a24a044078","abbb","3"),
 P16+"reg-006.md":("250760532c5890f364baca50daba8dfe22f652c5","a8dcd303841518e6c62497e06cdc3f844af59f96a099755ad46945563f474213","abbb","3"),
 P18+"reg-004.md":("1a36e656df98fbc3139b438edcf3d5e2727d247a","5f71c66a9a37d6efbec25e1b7a6d03eed4d4b107f543fb6ee8f3055f97fa7906","abbb","3"),
 P18+"reg-005.md":("f971bf4a3ce51046a167d03e6166b6ec80b3a482","cbd047d9c45f4568b7f486f3f280ed98b91826c4ae52ae4f5ba2d8f30c8074a4","abbb","3"),
}
EDU_EN="https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/1677640_BI/001%20-%20Act%20550%20-%20Draf%20Bersih.pdf"
EDU_MS="https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/1677640_BM/001%20-%20Akta%20550%20-%20Draf%20Bersih.pdf"
EDU_2016="https://www.unesco.org/education/edurights/media/docs/86f152c6bff6581e5b8d9caee77a3c4921703faa.pdf"
CUSTOMS_URL="https://www.env.go.jp/en/recycle/asian_net/Country_Information/Law_N_Regulation/Malaysia/pua_20121231_Larangan%20Export.pdf"

PARENT=re.compile(r"^\s*\(3\)\s+For the purposes of subregulation \(1\), where X1 does not exists? due to[—–-]\s*$",re.I)
COMMAND=re.compile(r"^\s*X1 shall be calculated according to the following formula:\s*$")
EQUATION=re.compile(r"^\s*X1\s*=\s*SP1\s*[-–−]\s*C1\s*[x×]\s*100\s*$")
DENOMINATOR=re.compile(r"^\s*(?:C1|SP1)\s*$")
X_START=re.compile(r"^\s*(?:\d{1,4}\s+)?where\s+(?P<variable>X1)\s+\((?P<label>a)\)\s+in relation to paragraph \(a\) of SP1,\s+is\b")
SP_START=re.compile(r"^\s*(?:\d{1,4}\s+)?(?P<variable>SP1)\s+\((?P<label>a)\)\s+is the selling price\b")
C_START=re.compile(r"^\s*(?:\d{1,4}\s+)?C1\s+is the price paid\b")
ALPHA=re.compile(r"^\s*\((?P<label>[a-z]+)\)\s+")
X_B=re.compile(r"^\s*\(b\)\s+in relation to paragraph \(b\) of SP1,\s+is\b")
SP_B=re.compile(r"^\s*\(b\)\s+is the selling price\b")
PAGE=re.compile(r"^\s*\d{1,4}\s*$")

def token(line,lineno,match):
    a,b=match.span("label")
    sp=make_span(line,a,b)
    require(read_span(line,sp)==match["label"],"label span mismatch")
    return {"line":lineno,"label":match["label"],"span":sp}

def match_one(lines,lo,hi,pattern):
    found=[(i,pattern.match(lines[i])) for i in range(lo,hi)]
    found=[(i,h) for i,h in found if h]
    if len(found)!=1:return None
    return found[0]

def alpha_tokens(lines,lo,hi):
    return [token(lines[i],i+1,h) for i in range(lo,hi) if (h:=ALPHA.match(lines[i]))]

def recover_formula_partition(lines,start_line,end_line):
    """Closed grammar for the observed X1 conditional formula.

    The preceding conditions and each separately introduced symbol have a
    different local address space. Fail closed on ambiguous or extra anchors,
    extra letters, missing equation, or inconsistent paragraph wording.
    """
    lo,hi=start_line-1,end_line
    if not (0<=lo<hi<=len(lines)) or not PARENT.fullmatch(lines[lo]):
        return None
    anchors=[]
    for pattern in (COMMAND,EQUATION,DENOMINATOR,X_START,SP_START,C_START):
        hit=match_one(lines,lo+1,hi,pattern)
        if not hit:return None
        anchors.append(hit)
    indexes=[i for i,_ in anchors]
    if indexes!=sorted(set(indexes)):return None
    cmd,eq,den,x,sp,c=indexes
    conditions=alpha_tokens(lines,lo+1,cmd)
    x_tail=alpha_tokens(lines,x+1,sp)
    sp_tail=alpha_tokens(lines,sp+1,c)
    if [t["label"] for t in conditions]!=["a","b"]:return None
    if [t["label"] for t in x_tail]!=["b"] or [t["label"] for t in sp_tail]!=["b"]:return None
    if not X_B.match(lines[x_tail[0]["line"]-1]) or not SP_B.match(lines[sp_tail[0]["line"]-1]):
        return None
    if alpha_tokens(lines,cmd,x) or alpha_tokens(lines,c,hi):return None
    # Formula command/equation/denominator are consecutive significant lines.
    significant=[i for i in range(cmd,x) if lines[i].strip() and not PAGE.fullmatch(lines[i])]
    if significant!=[cmd,eq,den]:return None
    x_head=token(lines[x],x+1,anchors[3][1])
    sp_head=token(lines[sp],sp+1,anchors[4][1])
    partitions=[
        {"scope":"subregulation_condition","variable":None,"tokens":conditions},
        {"scope":"formula_definition","variable":"X1","tokens":[x_head,*x_tail]},
        {"scope":"formula_definition","variable":"SP1","tokens":[sp_head,*sp_tail]},
    ]
    return {"partitions":partitions,"command_line":cmd+1,"equation_line":eq+1,
            "denominator_line":den+1,"definition_end_line":c+1}

def replay_group(sources,files,g):
    require(g["id"]==exact_id(g),"group ID drift")
    f=files[g["file_id"]]
    require(f["id"]==exact_id(f),"file ID drift")
    require(f["source_path"]==g["source_path"] and f["source_blob"]==g["source_blob"],"file-group binding drift")
    lines,blob,digest=sources.get(g["source_path"])
    require(blob==f["source_blob"] and digest==f["source_sha256"],"pinned source drift")
    old=[]
    for i in g["token_indexes"]:
        t=f["tokens"][i]
        n=t["line"]
        require(g["start_line"]<=n<=g["end_line"] and read_span(lines[n-1],t["span"])==t["label"],"prior label span drift")
        old.append({"line":n,"label":t["label"],"span":t["span"]})
    require([x["label"] for x in old]==g["labels"],"group token replay")
    return lines,old

def gap_review(g,old):
    observed=[x["label"] for x in old]
    missing=[chr(n) for n in range(ord(observed[0]),ord(observed[-1])+1) if chr(n) not in observed]
    require(bool(missing),"gap without missing letter")
    return {"disposition":"gap_review_pending","missing_between_observed_endpoints":missing,
            "scope_status":"unverified_may_include_intentional_numbering_or_extraction"}

def duplicate_review(g,old,lines,prior_case):
    path=g["source_path"]
    blob,identifier,labels,parent=EXPECTED[path]
    require((g["source_blob"],g["id"],"".join(g["labels"]),g["parent"])==(blob,identifier,labels,parent),"duplicate fixture drift "+path)
    if path==EDU:
        return {"disposition":"reprint_bilingual_numbering_discrepancy",
                "observed_sequence":list("abddefgh"),"comparison_sequence":list("abcdefgh"),
                "source_review":[
                    {"url":EDU_EN,"version":"2020-07-01","language":"en","pdf_pages":[85,86],"labels":list("abddefgh"),"verification":"page_images_reviewed"},
                    {"url":EDU_MS,"version":"2020-07-01","language":"ms","pdf_pages":[89,90],"labels":list("abcdefgh"),"verification":"page_images_reviewed"},
                    {"url":EDU_2016,"version":"2016-07","language":"en","pdf_pages":[85],"labels":list("abcdefgh"),"verification":"page_image_reviewed"}],
                "provision":"132(2)","first_discrepancy_date":"unresolved",
                "original_enactment_and_later_correction_history":"unverified"}
    if path==CUSTOMS:
        return {"disposition":"previously_reviewed_gazette_numbering_discrepancy",
                "observed_sequence":list("abb"),"comparison_sequence":list("abc"),
                "existing_registry_case":prior_case,
                "source_review":[{"url":CUSTOMS_URL,"pdf_pages":[2,3,6],"verification":"bilingual_page_images_previously_reviewed"}]}
    result=recover_formula_partition(lines,g["start_line"],g["end_line"])
    require(result is not None,"formula partition not recovered "+path)
    # Exactly the prior four line-initial tokens plus the two explicit
    # variable-prefixed anchors; never discard a prior label occurrence.
    all_tokens=[t for p in result["partitions"] for t in p["tokens"]]
    old_keys={(t["line"],t["label"],tuple(t["span"]["codepoints"])) for t in old}
    all_keys={(t["line"],t["label"],tuple(t["span"]["codepoints"])) for t in all_tokens}
    require(len(all_keys)==6 and old_keys<all_keys and len(old_keys)==4,"definition label conservation")
    require([p["variable"] for p in result["partitions"]]==[None,"X1","SP1"],"typed scope drift")
    require(all([t["label"] for t in p["tokens"]]==["a","b"] for p in result["partitions"]),"definition sequence drift")
    return {"disposition":"scanner_context_merge_false_positive",
            "verification":"pinned_extraction_scope_evidence_only",
            "source_image_review":"original_Gazette_unavailable",
            "recovered_formula":result,"legal_scope_inference":"none"}

def build(sources,v75,v76):
    require(v75["counts"]["screened_files"]==80955 and len(v75["files"])==80955,"v75 file denominator")
    require(v75["counts"]["parent_groups"]==65722 and len(v75["groups"])==65722,"v75 group denominator")
    require(len({r["id"] for r in v75["files"]})==80955 and len({r["id"] for r in v75["groups"]})==65722,"prior ID uniqueness")
    require(v75["counts"]["line_initial_label_tokens"]==271683,"v75 token denominator")
    hist=v75["historical_lineage"]
    require(hist["id"]==exact_id(hist) and v76["source_review"]["prior_lineage_id"]==hist["id"],"v75/v76 lineage drift")
    case=next(x for x in hist["prior_cases"] if x["kind"]=="bilingual_label_sequence_candidate")
    files={r["id"]:r for r in v75["files"]}
    groups=[g for g in v75["groups"] if g["state"] in ("flat_duplicate_candidate","flat_gap_candidate")]
    require(Counter(g["state"] for g in groups)=={"flat_duplicate_candidate":6,"flat_gap_candidate":14},"candidate denominator")
    rows=[]
    for g in groups:
        lines,old=replay_group(sources,files,g)
        detail=(duplicate_review(g,old,lines,case) if g["state"]=="flat_duplicate_candidate" else gap_review(g,old))
        row={"prior_group_id":g["id"],"prior_file_id":g["file_id"],"source_path":g["source_path"],
             "source_blob":g["source_blob"],"parent":g["parent"],"prior_state":g["state"],
             "source_tokens":old,**detail,"legal_effect":"unresolved","legal_replay_eligible":False,
             "confirmed_legal_defect":False}
        row["id"]=exact_id(row);rows.append(row)
        sources.cache.pop(g["source_path"],None)
    require(len({r["prior_group_id"] for r in rows})==len(rows)==20,"candidate conservation")
    c=Counter(r["disposition"] for r in rows)
    require(c=={"reprint_bilingual_numbering_discrepancy":1,"previously_reviewed_gazette_numbering_discrepancy":1,
                "scanner_context_merge_false_positive":4,"gap_review_pending":14},"review disposition denominator")
    counts={"prior_files_preserved":80955,"prior_groups_preserved":65722,"prior_tokens_preserved":271683,
            "duplicate_groups_reviewed":6,"gap_groups_queued":14,"reviewed_candidate_groups":20,
            "new_image_reviewed_reprint_discrepancies":1,"previously_reviewed_gazette_discrepancies":1,
            "context_merge_false_positives":4,"definition_local_lists_recovered":12,
            "additional_definition_anchor_tokens":8,"dispositions":dict(c),
            "confirmed_legal_defects":0,"legal_replay_eligible":0}
    return counts,rows

def lean_text(rows):
    out=["namespace DuplicateReviewV77V78",
         "inductive Scope where | condition | x1 | sp1 deriving DecidableEq",
         "structure Address where", "  scope : Scope", "  label : Nat", "  deriving DecidableEq",
         "theorem same_letter_different_scope : (⟨.condition,2⟩ : Address) ≠ ⟨.x1,2⟩ := by decide",
         "theorem duplicate_dispositions : (2 : Nat) + 4 = 6 := by decide",
         "theorem candidate_dispositions : (6 : Nat) + 14 = 20 := by decide",
         "theorem education_reprint_duplicate : ¬ ([1,2,4,4,5,6,7,8] : List Nat).Nodup := by decide",
         "theorem education_comparison_distinct : ([1,2,3,4,5,6,7,8] : List Nat).Nodup := by decide"]
    for r in rows:
        if r["disposition"]!="scanner_context_merge_false_positive":continue
        vals=[]
        names=["condition","x1","sp1"]
        for name,p in zip(names,r["recovered_formula"]["partitions"]):
            vals.extend("⟨."+name+","+str(ord(t["label"])-96)+"⟩" for t in p["tokens"])
        out.append("theorem typed_"+r["id"]+" : (["+ ",".join(vals)+"] : List Address).Nodup := by decide")
    out+=["end DuplicateReviewV77V78",""]
    return "\n".join(out)

class Tests(unittest.TestCase):
    def sample(self):
        return ["(3) For the purposes of subregulation (1), where X1 does not exists due to—",
                "(a) goods being sold; or","(b) business being in existence,",
                "X1 shall be calculated according to the following formula:",
                "X1 = SP1 – C1 x 100","C1",
                "88 where X1 (a) in relation to paragraph (a) of SP1, is the mark-up percentage; or",
                "(b) in relation to paragraph (b) of SP1, is the mark-up percentage;",
                "SP1 (a) is the selling price of the goods; or","89",
                "(b) is the selling price of the goods;",
                "C1 is the price paid on acquisition."]
    def test_scope(self):
        ls=self.sample()
        p=recover_formula_partition(ls,1,len(ls))
        self.assertIsNotNone(p)
        self.assertEqual([[t["label"] for t in x["tokens"]] for x in p["partitions"]],[["a","b"]]*3)
    def test_fail_closed(self):
        for index,replacement in ((4,"X1 = SP2 – C1 x 100"),(6,"(a) unrelated definition;"),
                                  (8,"X1 (a) is the selling price;"),(10,"(c) is the selling price;")):
            ls=self.sample();ls[index]=replacement
            self.assertIsNone(recover_formula_partition(ls,1,len(ls)))
        ls=self.sample();ls.insert(8,"(b) in relation to paragraph (b) of SP1, is another definition;")
        self.assertIsNone(recover_formula_partition(ls,1,len(ls)))
    def test_flat_gap(self):
        r=gap_review({},[{"label":"a"},{"label":"c"},{"label":"d"}])
        self.assertEqual(r["missing_between_observed_endpoints"],["b"])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus",nargs="?",type=Path);p.add_argument("--v75",type=Path);p.add_argument("--v76",type=Path)
    p.add_argument("--output",type=Path);p.add_argument("--lean",type=Path);p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.v75,a.v76,a.output,a.lean)),"missing inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw75=a.v75.read_bytes();raw76=a.v76.read_bytes();v75=json.loads(raw75);v76=json.loads(raw76)
    for r,version in ((v75,"v0.75"),(v76,"v0.76")):
        require(r["version"]==version and r["corpus_revision"]==PIN and r["research_revision"]==rev,"baseline drift")
    require(v76["prior_sha256"]==sha256(raw75),"baseline hash chain")
    counts,rows=build(src,v75,v76);lean=lean_text(rows)
    report={"version":"v0.78","research_revision":rev,"corpus_revision":PIN,
            "input_hashes":{"v75":sha256(raw75),"v76":sha256(raw76)},"counts":counts,
            "preserved_candidate_ids":[r["prior_group_id"] for r in rows],
            "preserved_registry_ids":v76["preserved_registry_ids"],
            "reviews":rows,"lean_sha256":sha256(lean.encode()),
            "limits":"Selected candidate review, not a population precision estimate. Formula findings describe scanner scope only, not proof of legally correct equations or labels."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,indent=2,ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(lean)
    print(json.dumps({"counts":counts,"reviews":[{"path":r["source_path"],"parent":r["parent"],
        "disposition":r["disposition"],"prior_id":r["prior_group_id"],
        "missing":r.get("missing_between_observed_endpoints")} for r in rows],
        "report_sha256":sha256(out[0].read_bytes())},indent=2))

if __name__=="__main__":
    main()
