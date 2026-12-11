#!/usr/bin/env python3
"""v84–85: immutable source-review overlay and independent penalty replay.

Only version-qualified source labels and bounded lexical sanction observations.
No legal effect, target nonexistence, equivalence of offences, or conflict inferred.
"""
from __future__ import annotations
import argparse,itertools,json,re,unittest
from collections import Counter,defaultdict
from pathlib import Path
from reference_spans import ROOT,PIN,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id,read_span

DVS="https://www.dvs.gov.my/dvs/resources/user_1/2024/UUU/AKTA%20RUMAH%20PENYEMBELIHAN/Abattoirs_%28Privatization%29_Act_1993_%5BAct_507%5D_versi_Bahasa_Inggeris.pdf"
STD_EN="https://www.jsm.gov.my/images/1-about-dsm/corporate-info/document/Act_549_-_Standards_of_Malaysia_Act_1996_as_at_30_April_2012.pdf"
STD_MS="https://jsm.gov.my/images/1-about-dsm/corporate-info/document/Akta_549-Akta_Standard_Malaysia_1996-30Apr2012-BM.pdf"
WATER="https://jkt.kpkt.gov.my/wp-content/d/sites/default/files/2019-06/Garis_Panduan_ATL/WSIA_2006.pdf"
RUBBER="https://lom.agc.gov.my/ilims/upload/portal/akta/outputp/pua_20140430_P%20U%20%20(A)%20119.pdf"
PRISON="https://arturio-pdfs.cancode.codes/my/13118.pdf"
PETRO="https://lom.agc.gov.my/ilims/upload/portal/akta/outputp/pua_20130329_P.U.%20(A)%20119.pdf"

def image(url,pages,lang,labels,edition,host):
    return {"url":url,"pdf_pages":pages,"language":lang,"labels":list(labels),
            "edition":edition,"host":host,"verification":"page_images_reviewed"}

REVIEWS={
 "acts/1993/507-abattoirs-privatization/s-011.md":{
  "blob":"0252d485af3be8e1f0310dece7900e0d8ba92331","parent":"2","old":"unresolved_gap","extracted":"abcefgh",
  "disposition":"image_reviewed_extraction_text_loss","source_labels":"abcdefgh",
  "images":[image(DVS,[11,12],"en","abcdefgh","updated reprint as at 2011-12-01","DVS")],
  "retained_fragment":"limits of abattoirs, and to prevent pollution of the surroundings",
  "absent_opening":"to provide for the cleanliness of abattoirs and premises within the",
  "note":"Printed (d) starts on p12; extraction retains only its latter words after (c)."},
 "acts/1996/549-standards-of-malaysia/s-008.md":{
  "blob":"ad40aa9cad1a9a7c790a321ad093194b4de99e62","parent":"2","old":"unresolved_gap","extracted":"ac",
  "disposition":"image_reviewed_bilingual_label_discrepancy","source_labels":"ac",
  "images":[image(STD_EN,[14,15],"en","ac","updated reprint as at 2012-04-30","Standards Malaysia"),
            image(STD_MS,[16],"ms","ab","updated reprint as at 2012-04-30","Standards Malaysia")],
  "note":"English and Malay have two conditions with different second labels."},
 "subsidiary/2013/pua-0214-water-services-industry-planning-design-and-construction-of/rule-007.md":{
  "blob":"757997424893fae6fcacc427558c4ec77507fd75","parent":None,"old":"unresolved_gap","extracted":"abd",
  "disposition":"image_reviewed_extraction_label_discrepancy","source_labels":"abc",
  "images":[image(WATER,[7,8],"en","abc","P.U. (A) 214/2013; printed pp1759–1760","KPKT")],
  "note":"Third source item is (c), extracted as (d); no source numbering gap."},
 "subsidiary/2014/pua-0119-malaysian-rubber-board-licensing-and-permit-regulations/reg-051.md":{
  "blob":"b904b8b0a3473aa1e5c0ad2606c263216f8aa0b9","parent":"7","old":"unresolved_gap","extracted":"acd",
  "disposition":"image_reviewed_bilingual_label_discrepancy","source_labels":"acd",
  "images":[image(RUBBER,[1,91],"en","acd","P.U. (A) 119/2014; 2014-04-30","AGC"),
            image(RUBBER,[1,42],"ms","abc","P.U. (A) 119/2014; 2014-04-30","AGC")],
  "note":"Three appeal-decision alternatives occur in each language, with different labels."},
 "subsidiary/2016/pua-0179-international-transfer-of-prisoners-regulations/reg-007.md":{
  "blob":"923d5b153c560f63b9218a54763d3b3284c48515","parent":"1","old":"unresolved_gap","extracted":"ac",
  "disposition":"image_reviewed_bilingual_label_discrepancy","source_labels":"ac",
  "images":[image(PRISON,[1,15],"en","ac","P.U. (A) 179/2016; 2016-06-24","Aturio mirror of Gazette"),
            image(PRISON,[1,4,5],"ms","ab","P.U. (A) 179/2016; 2016-06-24","Aturio mirror of Gazette")],
  "note":"Third-party hosted Gazette page images, not independently authenticated bytes."},
 "subsidiary/2013/pua-0119-petroleum-income-tax-accelerated-capital-allowances-marginal/rule-008.md":{
  "blob":"14b865010572422ff6963e81225f480236b8e21b","parent":None,"old":"page_fragment_candidate","extracted":"abd",
  "disposition":"image_reviewed_extraction_text_loss","source_labels":"abcd",
  "images":[image(PETRO,[1,6,7],"en","abcd","P.U. (A) 119/2013; 2013-03-29","AGC")],
  "retained_fragment":"or arrangement made by the Government",
  "absent_opening":"carries on petroleum operations in an area under any agreement",
  "note":"The first line of printed (c) is missing; a later fragment survives."},
}
NEW_TYPES=Counter({"image_reviewed_bilingual_label_discrepancy":3,"image_reviewed_extraction_text_loss":2,
                   "image_reviewed_extraction_label_discrepancy":1})

def restored(ls,a):
    n=a["line"]
    require(type(n) is int and 0<n<=len(ls),"line bounds")
    value=read_span(ls[n-1],a["span"])
    require(sha256(value.encode())==a["text_sha256"],"anchor digest drift")
    return value

def gap_overlay(src,v81,v83):
    old=v81["gap_reviews"]
    require(len(old)==len({r["id"] for r in old})==14,"gap denominator")
    require(v83["preserved_v81_gap_ids"]==[r["id"] for r in old],"gap lineage drift")
    require(len(v83["gap_reviews"])==4 and all(r["id"]==exact_id(r) for r in v83["gap_reviews"]),"inserted review drift")
    result=[];seen=set()
    for r in old:
        require(r["id"]==exact_id(r),"prior gap ID drift")
        p=r["source_path"];ls,blob,digest=src.get(p)
        require(blob==r["source_blob"],"gap source drift "+p)
        for a in r["source_clues"]:restored(ls,a)
        for t in r["prior_tokens"]:
            require(read_span(ls[t["line"]-1],t["span"])==t["label"],"prior label drift")
        extracted="".join(t["label"] for t in r["prior_tokens"])
        row={"prior_v81_gap_id":r["id"],"prior_group_id":r["prior_group_id"],"source_path":p,
             "source_blob":blob,"source_sha256":digest,"parent":r["parent"],"prior_disposition":r["disposition"],
             "extracted_labels":list(extracted),"disposition":r["disposition"],"review_status":"prior_retained",
             "legal_effect":"unresolved","confirmed_legal_defect":False,"legal_replay_eligible":False}
        if p in REVIEWS:
            q=REVIEWS[p];seen.add(p)
            require((blob,r["parent"],r["disposition"],extracted)==(q["blob"],q["parent"],q["old"],q["extracted"]),"review control drift "+p)
            require(q["images"][0]["labels"]==list(q["source_labels"]),"image label control drift")
            if q["disposition"]=="image_reviewed_bilingual_label_discrepancy":
                require(q["images"][0]["labels"]!=q["images"][1]["labels"] and q["source_labels"]==extracted,"bilingual control drift")
            else:
                require(q["source_labels"]!=extracted,"extraction label control drift")
            if "retained_fragment" in q:
                require(any(q["retained_fragment"] in l for l in ls),"fragment missing")
                require(not any(q["absent_opening"] in l for l in ls),"opening present")
                row["extraction_fragment_evidence"]={"retained_fragment_sha256":sha256(q["retained_fragment"].encode()),
                    "absent_opening_sha256":sha256(q["absent_opening"].encode())}
            row.update(disposition=q["disposition"],review_status="new_page_image_review",
                       english_source_labels=list(q["source_labels"]),source_review=q["images"],note=q["note"])
        row["id"]=exact_id(row);result.append(row)
    require(seen==set(REVIEWS),"review control coverage")
    require(Counter(r["disposition"] for r in result if r["review_status"]=="new_page_image_review")==NEW_TYPES,"new disposition denominator")
    c=Counter(r["disposition"] for r in result)
    require(c["unresolved_gap"]==0 and c["page_fragment_candidate"]==2,"residual gap denominator")
    return result

# Independent amount evaluator: segment by descending scales then evaluate
# each small group. Does not call the v83 amount parser.
ONES="one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS="twenty thirty forty fifty sixty seventy eighty ninety".split()
VALUES={w:i+1 for i,w in enumerate(ONES)}
VALUES.update({w:(i+2)*10 for i,w in enumerate(TENS)})
def group_value(words):
    if not words:return None
    hundred=0
    if "hundred" in words:
        if len(words)<2 or words[1]!="hundred" or words.count("hundred")!=1:return None
        n=VALUES.get(words[0],0)
        if not 1<=n<=9:return None
        hundred=n*100;words=words[2:]
        if words[:1]==["and"]:words=words[1:]
    if not words:return hundred or None
    if len(words)==1:
        return hundred+VALUES[words[0]] if words[0] in VALUES else None
    if len(words)==2 and words[0] in TENS and 1<=VALUES.get(words[1],0)<=9:
        return hundred+VALUES[words[0]]+VALUES[words[1]]
    return None
def fine_value(text):
    if re.fullmatch(r"[1-9]\d*|[1-9]\d{0,2}(?:,\d{3})+",text):
        return int(text.replace(",",""))
    words=text.lower().replace("-"," ").split()
    total=0;start=0;last=10**9
    for i,w in enumerate(words):
        if w not in ("million","thousand"):continue
        scale=1000000 if w=="million" else 1000
        if scale>=last:return None
        n=group_value(words[start:i])
        if n is None:return None
        total+=n*scale;last=scale;start=i+1
        if start<len(words) and words[start]=="and":start+=1
    if start<len(words):
        n=group_value(words[start:])
        if n is None:return None
        total+=n
    return total if total>0 else None

def normal_address(s):
    m=re.fullmatch(r"(\d+)([A-Za-z]*)",s)
    return str(int(m[1]))+m[2].upper() if m else None
def parse_target(s):
    m=re.fullmatch(r"(\d+[A-Za-z]*)(?:\((\d+[A-Za-z]*)\))?",s)
    return {"section":normal_address(m[1]),"subsection":normal_address(m[2]) if m[2] else None} if m else None

def observe_target(src,r,cache):
    paths=r["target_section_paths"]
    t=r["target"]
    if len(paths)!=1:return {"status":"section_file_missing_or_ambiguous"}
    p=paths[0];key=(p,t["section"],t["subsection"])
    if key in cache:return cache[key]
    require(p.rsplit("/",1)[0]==r["path"].rsplit("/",1)[0],"cross-instrument target")
    ls,blob,digest=src.get(p)
    header=re.match(r"^#\s+Section\s+(\d+[A-Za-z]*)(?:[.\s]|$)",ls[0],re.I) if ls else None
    body=next((l for l in ls[1:] if l.strip()),"")
    root=re.match(r"^\s*(\d+[A-Za-z]*)\.(?:\s|$)",body)
    row={"path":p,"blob":blob,"sha256":digest,"status":"section_identity_unconfirmed","observed_parent_lines":[]}
    if header and root and normal_address(header[1])==normal_address(root[1])==t["section"]:
        if t["subsection"] is None:row["status"]="section_heading_and_body_observed"
        else:
            for i,l in enumerate(ls[1:],2):
                h=re.match(r"^\s*(?:\d+[A-Za-z]*\.\s+)?\((\d+[A-Za-z]*)\)\s+",l)
                if h and normal_address(h[1])==t["subsection"]:row["observed_parent_lines"].append(i)
            row["status"]="subsection_label_observed" if len(row["observed_parent_lines"])==1 else "subsection_label_not_uniquely_observed"
    cache[key]=row
    src.cache.pop(p,None)
    return row

def replay_penalties(src,v83):
    originals=v83["penalty_occurrences"];deferred=v83["deferred_cues"];prior_pairs=v83["overlap_pairs"]
    old_counts=v83["counts"]
    require(len(originals)==old_counts["bound_simple_penalty_occurrences"] and len(deferred)==old_counts["deferred_cues"],"cue denominator drift")
    require(len(originals)+len(deferred)==old_counts["literal_contravention_cues"],"cue conservation")
    require(len({r["id"] for r in originals+deferred})==len(originals)+len(deferred),"cue ID uniqueness")
    cache={};rows=[];groups=defaultdict(list)
    for r in originals:
        require(r["id"]==exact_id(r),"accepted occurrence ID drift")
        ls,blob,_=src.get(r["path"]);require(blob==r["blob"],"occurrence blob drift")
        conduct=restored(ls,r["conduct_anchor"])
        target=restored(ls,r["target_anchor"])
        fine=restored(ls,r["fine_anchor"])
        require(parse_target(target)==r["target"],"independent target drift")
        require(fine_value(fine)==r["fine_max_ringgit"],"independent fine drift "+r["path"])
        norm=" ".join(conduct.lower().split())
        review_norm=re.sub(r"\b(?:a|the) board of governors\b","board of governors",norm)
        require(sha256(norm.encode())==r["conduct_exact_sha256"] and sha256(review_norm.encode())==r["conduct_review_normalized_sha256"],"conduct hash drift")
        observation=observe_target(src,r,cache)
        row={"prior_occurrence_id":r["id"],"source_path":r["path"],"source_blob":blob,"source_section":r["source_section"],
             "source_parent":r["source_parent"],"target":r["target"],"target_observation":observation,
             "fine_max_ringgit":r["fine_max_ringgit"],"exact_conduct_sha256":r["conduct_exact_sha256"],
             "review_conduct_sha256":r["conduct_review_normalized_sha256"],
             "legal_effect":"unresolved","legal_replay_eligible":False}
        row["id"]=exact_id(row);rows.append(row)
        if observation["status"] in ("section_heading_and_body_observed","subsection_label_observed"):
            groups[(observation["path"],r["target"]["subsection"])].append(row)
        src.cache.pop(r["path"],None)
    for r in deferred:
        require(r["id"]==exact_id(r),"deferred cue ID drift")
        ls,blob,_=src.get(r["path"]);require(blob==r["blob"],"deferred blob drift")
        restored(ls,r["cue_anchor"]);src.cache.pop(r["path"],None)
    byid={r["id"]:r for r in originals}
    for p in prior_pairs:
        require(p["id"]==exact_id(p),"prior pair ID drift")
        a,b=[byid[x] for x in p["occurrence_ids"]]
        require(a["path"]==b["path"]==p["path"] and a["source_parent"]!=b["source_parent"],"prior pair scope drift")
        require(a["target"]==b["target"]==p["target"] and sorted([a["fine_max_ringgit"],b["fine_max_ringgit"]])==p["fine_maxima"],"prior pair data drift")
    pairs=[]
    for key,group in sorted(groups.items(),key=lambda v:repr(v[0])):
        for a,b in itertools.combinations(group,2):
            if a["source_path"]==b["source_path"] or a["source_section"]==b["source_section"]:continue
            low,high=sorted([a["fine_max_ringgit"],b["fine_max_ringgit"]])
            if low==high:continue
            relation="exact_conduct_text" if a["exact_conduct_sha256"]==b["exact_conduct_sha256"] else (
                "bounded_article_normalization" if a["review_conduct_sha256"]==b["review_conduct_sha256"] else "same_reference_only")
            p={"prior_occurrence_ids":sorted([a["prior_occurrence_id"],b["prior_occurrence_id"]]),
               "source_paths":[a["source_path"],b["source_path"]],"source_parents":[a["source_parent"],b["source_parent"]],
               "target_path":key[0],"target_subsection":key[1],"target_observation_status":a["target_observation"]["status"],
               "fine_maxima":[low,high],"conduct_relation":relation,
               "abstract_positive_common_fine":low,"abstract_higher_only_fine":low+1,
               "disposition":"cross_section_same_reference_review_only","legal_effect":"unresolved",
               "confirmed_legal_defect":False,"legal_replay_eligible":False}
            p["id"]=exact_id(p);pairs.append(p)
    require(len({r["id"] for r in rows})==len(rows) and len({r["id"] for r in pairs})==len(pairs),"overlay ID uniqueness")
    counts={"accepted_replayed":len(rows),"deferred_replayed":len(deferred),"prior_same_section_pairs_replayed":len(prior_pairs),
            "target_observations":dict(Counter(r["target_observation"]["status"] for r in rows)),
            "cross_section_review_pairs":len(pairs),"cross_section_conduct_relations":dict(Counter(r["conduct_relation"] for r in pairs))}
    return counts,rows,pairs

def lean_text(counts,pairs):
    lines=["namespace GapPenaltyReplayV84V85",
           "theorem original_gap_review_conservation : (6 : Nat) + 8 = 14 := by decide",
           "theorem new_source_review_conservation : (3 : Nat) + 2 + 1 = 6 := by decide",
           "theorem bilingual_ac_ab : ([1,3] : List Nat) ≠ [1,2] := by decide",
           "theorem bilingual_acd_abc : ([1,3,4] : List Nat) ≠ [1,2,3] := by decide",
           "theorem extraction_abd_abcd : ([1,2,4] : List Nat) ≠ [1,2,3,4] := by decide",
           f"theorem cue_replay_conservation : ({counts['accepted_replayed']} : Nat) + {counts['deferred_replayed']} = {counts['accepted_replayed']+counts['deferred_replayed']} := by decide"]
    for p in pairs:
        a,b=p["fine_maxima"]
        lines.append(f"theorem positive_common_{p['id']} : 0 < ({a} : Nat) ∧ {a} < {b} := by decide")
    return "\n".join(lines+["end GapPenaltyReplayV84V85",""])

class Tests(unittest.TestCase):
    def test_amount(self):
        for s,n in [("five thousand",5000),("thirty thousand",30000),("one hundred and twenty-five",125),
                    ("1,500",1500),("one million two hundred thousand",1200000),("twenty-one",21)]:
            self.assertEqual(fine_value(s),n)
        for s in ("zero","two thousand thousand","ten hundred","two and five","10,00"):
            self.assertIsNone(fine_value(s))
    def test_target(self):
        self.assertEqual(parse_target("094(1a)"),{"section":"94","subsection":"1A"})
        self.assertIsNone(parse_target("94(1)(a)"))
    def test_review_types(self):
        self.assertEqual(Counter(q["disposition"] for q in REVIEWS.values()),NEW_TYPES)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus",nargs="?",type=Path)
    for n in ("v81","v83","output","lean"):p.add_argument("--"+n,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.v81,a.v83,a.output,a.lean)),"missing inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw81=a.v81.read_bytes();raw83=a.v83.read_bytes();v81=json.loads(raw81);v83=json.loads(raw83)
    for r,v in ((v81,"v0.81"),(v83,"v0.83")):
        require(r["version"]==v and r["corpus_revision"]==PIN and r["research_revision"]==rev,"baseline drift")
    require(v83["input_hashes"]["v81"]==sha256(raw81),"v81 input hash drift")
    gaps=gap_overlay(src,v81,v83);counts,rows,pairs=replay_penalties(src,v83)
    counts.update(prior_gap_reviews_preserved=14,inserted_gap_reviews_preserved=4,new_page_image_reviews=6,
         new_bilingual_numbering_discrepancies=3,new_extraction_discrepancies=3,
         unresolved_original_gap_classification=0,unresolved_page_fragments=2,
         gap_dispositions=dict(Counter(r["disposition"] for r in gaps)),confirmed_legal_defects=0,legal_replay_eligible=0)
    lean=lean_text(counts,pairs)
    report={"version":"v0.85","research_revision":rev,"corpus_revision":PIN,
        "input_hashes":{"v81":sha256(raw81),"v83":sha256(raw83)},"counts":counts,
        "gap_overlay":gaps,"independent_penalty_replay":rows,"cross_section_review_pairs":pairs,
        "preserved_v83_inserted_gap_ids":[r["id"] for r in v83["gap_reviews"]],
        "preserved_v83_pair_ids":[r["id"] for r in v83["overlap_pairs"]],
        "preserved_v83_deferred_ids":[r["id"] for r in v83["deferred_cues"]],
        "lean_sha256":sha256(lean.encode()),
        "limits":"Independent span/amount replay and typed extraction target observations only. Cross-section pairs are review leads, not equivalent offences. No source editing or operative-law conclusion."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(lean)
    print(json.dumps({"counts":counts,"gap_upgrades":[{"path":r["source_path"],"disposition":r["disposition"]} for r in gaps if r["review_status"]=="new_page_image_review"],
        "cross_section_pairs":[{k:r[k] for k in ("id","source_paths","source_parents","target_path","target_subsection","fine_maxima","conduct_relation")} for r in pairs][:100],
        "report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":
    main()
