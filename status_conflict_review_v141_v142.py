#!/usr/bin/env python3
"""v141–142: source-evidence triage for the five conflicting status labels.

A dated ministry statement, a historic edition note, a reported appointment,
and a third-party transcription are distinct evidence. None establishes the
complete operative history of every provision.
"""
from __future__ import annotations
import argparse,json,unittest
from pathlib import Path
from collections import Counter
from datetime import date
from reference_spans import ROOT,PIN,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id
from root_replay_v109_v110 import read

AS_OF="2026-12-12"
F={
 "564":("acts/1997/564-telemedicine","daa44bbc2a67f352dcae7b7b6c9dac6537b388a1","b20d409aa00e815c65d8a998dbb6b3eb3a28b1d5","2006-01-01",0),
 "568":("acts/1997/568-lembaga-kemajuan-johor-tenggara-dissolution","b796daad45f9568ca1c79a632ad65fd94a0b4628","08331c5ef9d7efac7d54b743062e5b5b33cf7d9b","2011-12-01",0),
 "571":("acts/1997/571-bank-simpanan-nasional-berhad","a6c321bbf33ece7b697e0f792db938c547ceb367","ba73460620342385a3bc322fea7cb0350a0d5130","2006-01-01",56),
 "638":("acts/2004/638-national-anti-drugs-agency","1135ff89bdba11abeafbbb8e8f5676885ca2e5f3","f8a4f9acac67ddfdb45b2728331c3c48425792ba","2016-08-18",0),
 "643":("acts/2005/643-langkawi-international-yachting-companies","e6c2720e29fd1e91cf41643ca068c5e4a8117586","071252b86c1b6776d2b4ca01b0d1225f3b3daaf3","2006-01-01",4),
}
EXCLUDED=["6(a)","6(c)","6(d)"]
# Reviewed external evidence metadata, not a live CI fetch. The page-image
# status is intentionally distinct from text extracted by the web reader.
E={
 "564":{"classification":"ministry_reported_not_enforced_and_blank_pdf_date",
        "evidence_level":"official_ministry_page_and_pdf_image",
        "sources":[{"url":"https://www.moh.gov.my/en/publications-and-reports/policies-act-policies-guide-lines/akta-kesihatan/senarai-akta-kesihatan/telemedicine-act-1997",
          "kind":"official_ministry_status_page","page_last_updated":"2026-02-13","reported_status":"not_yet_enforced"},
          {"url":"https://www.moh.gov.my/images/04-penerbitan/akta-kesihatan/telemedicine%20act%201997.pdf",
          "kind":"ministry_hosted_act_text","pdf_page_indices":[0],"image_checked":True,"operation_date_field":"blank"}],
        "reported_initial_commencement":None,"original_notification_retrieved":False},
 "568":{"classification":"secondary_not_in_force_report_only","evidence_level":"secondary_text",
        "sources":[{"url":"https://lawplayer.com/my/act/act-568","kind":"third_party_transcription",
          "reported_status":"not_in_force","reported_data_sync_date":"2026-09-22"}],
        "reported_initial_commencement":None,"original_notification_retrieved":False},
 "571":{"classification":"secondary_not_in_force_report_only","evidence_level":"secondary_text",
        "sources":[{"url":"https://lawplayer.com/my/act/act-571","kind":"third_party_transcription",
          "reported_status":"not_yet_in_force","reported_data_sync_date":"2026-09-23"}],
        "reported_initial_commencement":None,"original_notification_retrieved":False},
 "638":{"classification":"qualified_historical_commencement_distinct_from_amendment_date",
        "evidence_level":"official_updated_text_page_images",
        "sources":[{"url":"https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/MY/Akta%20638%20%289_9_2016%29.pdf",
          "kind":"official_malay_updated_text","edition_as_at":"2016-10-15","pdf_page_indices":[1,4],
          "printed_pages":[2,5],"image_checked":True}],
        "reported_initial_commencement":"2007-08-01","reported_notification":"P.U. (B) 287/2007",
        "excluded_at_initial_appointment":EXCLUDED,"reported_latest_amendment":"A1514",
        "reported_latest_amendment_date":"2016-08-18","original_notification_retrieved":False},
 "643":{"classification":"official_hosted_historical_not_in_force_note_text_only",
        "evidence_level":"official_hosted_pdf_text_image_unavailable",
        "sources":[{"url":"https://www.kpdn.gov.my/images/2024/awam/akta/ssm/Act%20643.pdf",
          "kind":"ministry_hosted_reprint","edition_cutoff":"2006-01-01","pdf_page_indices":[0,10],
          "printed_pages":[1,11],"text_reviewed":True,"image_checked":False,
          "image_retrieval_status":"failed","reported_edition_status":"not_yet_in_force"},
          {"url":"https://lawplayer.com/my/act/act-643","kind":"third_party_transcription",
          "reported_status":"not_in_force","reported_data_sync_date":"2026-09-22"}],
        "reported_initial_commencement":None,"original_notification_retrieved":False},
}
def finish(r):
    r["id"]=exact_id(r);return r
def historic_scope(address,event_on):
    """Only the complement of the printed initial exclusions, at that date.
    Does not model later notifications or assert current force."""
    dt=date.fromisoformat(event_on)
    if dt<date(2007,8,1):return "before_reported_initial_date"
    if address is None or address=="6":return "specific_scope_not_established"
    if address in EXCLUDED:return "excluded_from_reported_initial_appointment"
    # Do not treat arbitrary string labels as verified existing addresses.
    return "outside_printed_exception_list_subject_to_address_validation"
def may_select_current(notification,scope,history):
    return notification and scope and history
def replay(src,v136,v140):
    require(v136["version"]=="v0.136" and v140["version"]=="v0.140","predecessor version")
    require(v136["counts"]["internal_status_conflict_folders"]==5 and v136["counts"]["internal_status_conflict_cue_exposure"]==60,"conflict baseline")
    require(v140["counts"]["total_bound_cues"]==762 and v140["counts"]["remaining_lexical_only_cues"]==356,"v140 baseline")
    rows=[r for r in v136["principal_metadata_records"] if r["metadata"]["metadata_internal_status_conflict"]]
    by={r["folder"]:r for r in rows};require(set(by)=={x[0] for x in F.values()},"five folders")
    v136by={r["prior_v86_id"]:r for r in v136["cue_overlay"]};base=v140["cue_overlay"]
    require(len(base)==len(v136by)==len({r["prior_v86_id"] for r in base})==1283,"fixed inventory")
    for r in base:
        q=v136by[r["prior_v86_id"]]
        require(r["id"]==exact_id(r) and q["id"]==exact_id(q) and not r["legal_replay_eligible"],"overlay identity")
        require(r["prior_v136_overlay_id"]==q["id"] and r["metadata_provenance_id"]==q["metadata_provenance_id"] and r["metadata_review_id"]==q["metadata_review_id"],"provenance conservation")
    prior571=next(r for r in v136["review_cases"] if r["instrument"]=="571")
    require(prior571["id"]==exact_id(prior571),"prior review")
    out=[]
    for act,(folder,mb,sb,d,n) in F.items():
        r=by[folder];m=r["metadata"];s=r["commencement_source"]
        require(r["id"]==exact_id(r) and r["metadata_blob"]==mb and m["claimed_date"]==d and len(r["cue_ids"])==n,"metadata identity")
        require(s is not None and s["source_blob"]==sb and len(s["commencement_cues"])==1,"appointment source")
        ls,b,h=src.get(r["metadata_path"]);require(b==mb and h==r["metadata_sha256"],"metadata pin")
        require(read(ls,m["date_anchor"])==d and len(m["not_in_force_marker_anchors"])==1,"date/status anchor")
        require(read(ls,m["not_in_force_marker_anchors"][0])=="Belum Berkuat Kuasa","status literal")
        for a in m["claim_anchors"]:read(ls,a)
        sl,b,h=src.get(s["source_path"]);require(b==sb and h==s["source_sha256"],"section1 pin")
        cc=s["commencement_cues"][0]
        require(cc["appointment_wording"] and cc["gazette_wording"],"Gazette cue");read(sl,cc["anchor"])
        for k in r["cue_ids"]:require(v136by[k]["metadata_provenance_id"]==r["id"],"cue provenance")
        e=E[act]
        if act=="638":
            require(e["reported_latest_amendment_date"]==d and date.fromisoformat(e["reported_initial_commencement"])<date.fromisoformat(d),"date axes")
            require(cc["different_dates_wording"] and e["excluded_at_initial_appointment"]==EXCLUDED,"qualified scope")
        if act=="571":require(prior571["metadata_claim_id"]==r["id"] and prior571["cue_ids"]==r["cue_ids"],"prior 571 lineage")
        # Preserve the official PDF access limitation, even if an alternative
        # official ministry-hosted publication was available.
        out.append(finish({"instrument":act,"folder":folder,"prior_v136_metadata_id":r["id"],
            "prior_review_id":prior571["id"] if act=="571" else None,"metadata_blob":mb,"section1_blob":sb,
            "claimed_date":d,"basis":m["basis"],"status_marker_anchor":m["not_in_force_marker_anchors"][0],
            "claim_date_anchor":m["date_anchor"],"appointment_anchor":cc["anchor"],"cue_ids":r["cue_ids"],
            "pinned_agc_english_pdf_retrieval":"unavailable_in_web_reader",
            "external_evidence":e,"later_notifications_and_current_history":"unresolved",
            "automatic_initial_commencement_assignment":False,"automatic_current_law_selection":False,"legal_replay_eligible":False,
            "confirmed_legal_defect":False}))
    bycue={q:r for r in out for q in r["cue_ids"]}
    require(len(bycue)==60 and sum(len(r["cue_ids"]) for r in out)==60,"cue exposure")
    links=[finish({"prior_v140_overlay_id":r["id"],"prior_v86_id":r["prior_v86_id"],
           "status_conflict_review_id":bycue[r["prior_v86_id"]]["id"] if r["prior_v86_id"] in bycue else None,
           "legal_replay_eligible":False}) for r in base]
    require(sum(x["status_conflict_review_id"] is not None for x in links)==60,"linked exposure")
    c=Counter(r["external_evidence"]["evidence_level"] for r in out)
    return {"internal_conflicts_reviewed":5,"evidence_level_counts":dict(c),"cue_exposure_preserved":60,
            "official_publication_evidence_cases":3,"official_page_image_cases":2,"secondary_only_cases":2,
            "qualified_initial_exclusions":3,"original_cues_preserved":1283,"total_bound_cues_preserved":762,
            "remaining_unbound_cues_preserved":521,"remaining_lexical_only_cues_preserved":356,
            "automatic_initial_commencement_assignments":0,"automatic_current_law_selections":0,
            "confirmed_legal_defects":0,"legal_replay_eligible":0},out,links
def lean():
    return "\n".join(["namespace StatusConflictV141V142",
       "inductive Scope where | unverified | excludedAtInitial | complementCandidate deriving DecidableEq",
       "inductive Evidence where | metadata | secondary | datedPublication | originalNotification deriving DecidableEq",
       "def maySelectCurrent (e : Evidence) (s : Scope) (history : Bool) : Bool := (e == Evidence.originalNotification) && (s == Scope.complementCandidate) && history",
       "theorem no_metadata (s : Scope) (h : Bool) : maySelectCurrent Evidence.metadata s h = false := by rfl",
       "theorem no_secondary (s : Scope) (h : Bool) : maySelectCurrent Evidence.secondary s h = false := by rfl",
       "theorem no_publication_only (s : Scope) (h : Bool) : maySelectCurrent Evidence.datedPublication s h = false := by rfl",
       "theorem no_initial_exclusion_as_current (e : Evidence) (h : Bool) : maySelectCurrent e Scope.excludedAtInitial h = false := by cases e <;> cases h <;> decide",
       "theorem no_current_without_history (e : Evidence) (s : Scope) : maySelectCurrent e s false = false := by cases e <;> cases s <;> decide",
       'def initialExcluded : List String := ["6(a)", "6(c)", "6(d)"]',
       "theorem three_exclusions : initialExcluded.length = 3 := by decide",
       'theorem whole_section_not_same_as_paragraph : ("6" : String) ∉ initialExcluded := by decide',
       "theorem date_axes : (20070801 : Nat) < 20160818 := by decide",
       "theorem conflict_exposure : (56 : Nat) + 4 = 60 := by decide",
       "theorem fixed_inventory : (762 : Nat) + 521 = 1283 := by decide",
       "end StatusConflictV141V142",""])
class Tests(unittest.TestCase):
    def test_qualified_scope(self):
        self.assertEqual(historic_scope("6(a)","2007-08-01"),"excluded_from_reported_initial_appointment")
        self.assertEqual(historic_scope("6(d)","2026-12-12"),"excluded_from_reported_initial_appointment")
        self.assertEqual(historic_scope("6","2026-12-12"),"specific_scope_not_established")
        self.assertEqual(historic_scope("6(b)","2007-07-31"),"before_reported_initial_date")
    def test_no_current_selection(self):
        for scope in (False,True):
            self.assertFalse(may_select_current(False,scope,True))
            self.assertFalse(may_select_current(True,scope,False))
    def test_external_levels(self):
        self.assertFalse(E["643"]["sources"][0]["image_checked"])
        self.assertTrue(E["638"]["sources"][0]["image_checked"])
        self.assertTrue(all(not x["original_notification_retrieved"] for x in E.values()))
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    for k in ("v136","v140","output","lean"):p.add_argument("--"+k,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.v136,a.v140,a.output,a.lean)),"inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw136=a.v136.read_bytes();raw140=a.v140.read_bytes();v136=json.loads(raw136);v140=json.loads(raw140)
    require(all(v["research_revision"]==rev and v["corpus_revision"]==PIN for v in (v136,v140)),"revision")
    require(v140["input_hashes"]["v136"]==sha256(raw136),"input hash chain")
    c,rows,links=replay(src,v136,v140);proof=lean()
    report={"version":"v0.142","research_revision":rev,"corpus_revision":PIN,"reviewed_as_of":AS_OF,
            "input_hashes":{"v136":sha256(raw136),"v140":sha256(raw140)},"counts":c,"status_conflict_reviews":rows,
            "cue_review_links":links,"lean_sha256":sha256(proof.encode()),
            "limits":"Dated external publication evidence manually reviewed; not independently fetched by CI. Metadata status labels are not findings of current law. No original appointment verified in this milestone, no actual current status or legal defect assigned."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(proof)
    print(json.dumps({"counts":c,"report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
