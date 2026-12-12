#!/usr/bin/env python3
"""v125–126: dated adoption evidence without nationwide version inference."""
from __future__ import annotations
import argparse,json,unittest,re
from collections import Counter
from datetime import date
from pathlib import Path
from reference_spans import ROOT,PIN,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id
from root_replay_v109_v110 import read
from nested_actor_tiers_v113_v114 import iter_anchors
from continuing_only_census_v119_v120 import numeric

AS_OF="2026-12-12"
SECTIONS=("15","32","47","67","68","69","81","82","83","85")
STATES=("Johor","Kedah","Kelantan","Melaka","Negeri Sembilan","Pahang","Perak","Perlis","Pulau Pinang","Sabah","Sarawak","Selangor","Terengganu")
FT=("Kuala Lumpur","Labuan","Putrajaya")
PERLIS_URL="https://www.perlis.gov.my/phocadownload/DUN/EnakmenPindaan/1%20Jun%202023.pdf"
FT_URL="https://lom.agc.gov.my/principal-act.php?type=amendment"
PAC_URL="https://www.parlimen.gov.my/pac/review/docs-288-356.pdf#page=43"
# Source-reviewed metadata, not a downloaded or hash-verified copy of an external publication.
# Scope lists are explicitly in the principal or amendment namespace.
def event(jurisdiction,stage,event_date,url,**kw):
    return dict(jurisdiction=jurisdiction,stage=stage,event_date=event_date,url=url,**kw)
EVENTS=[
 event("Perlis","gazetted_adoption","2023-06-01",PERLIS_URL,identifier="A66",source_kind="official_state_gazette",
       publication_date="2023-06-01",effective_date="2023-04-01",assent_date="2023-03-29",passage_date="2023-03-16",
       image_checked_pdf_indices=[0,13,16],operative_locator="A66 ss1(2),2 (Malay printed page 4)",
       scope_namespace="amendment_act",scope="whole_A1667",exceptions=[],later_state_consolidation_verified=False),
 *[event(j,"commencement_reported","2025-02-01",FT_URL,identifier="P.U. (B) 57/2025",
       source_kind="official_federal_index",effective_date_reported="2025-02-01",
       original_notification_image_verified=False,scope="reported_FT_commencement",
       corroboration="https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/2849977_BM/Akta%20313%20%28Dalam%20talian%202025%29.pdf#page=2",
       english_front_matter_discrepancy=(j=="Labuan")) for j in FT],
 event("Selangor","passage_reported","2026-04-28","https://www.sgparliament.com/my/sgr/2026-04-28?lang=ms",
       source_kind="draft_hansard_transcript",corroboration="https://www.bernama.com/bm/am/news.php?id=2550914",
       scope_namespace="principal_act",full=["15"],partial=["47","68","81","82","83","85"],excluded=["32","67","69"],
       whole_bill_reported_counts=[40,10,14],scope="partial_adoption_reported_higher_state_penalties_retained",
       source_locator="ministerial second-reading speech and passage; final state gazette not obtained"),
 event("Perak","passage_reported","2026-04-21","https://bernama.com/bm/am/news.php?id=2547748",
       source_kind="news_reporting_passage",corroboration="https://www.sgparliament.com/my/prk/2026-04-21?lang=ms",
       scope_namespace="amendment_act",reported_exceptions=["7","8","24(a)","24(b)(i)","60(d)"],
       scope="adoption_with_reported_exceptions"),
 event("Pahang","passage_reported","2026-08-27","https://www.sgparliament.com/my/phg/2026-08-27?lang=ms",
       source_kind="hansard_transcript",corroboration="https://www.pahang.gov.my/instance/pahang/modules_resources/database_stores/4/1789976821-application-VBJIB.pdf#page=33",
       scope_namespace="amendment_act",reported_exceptions=["7","8"],scope="adoption_with_reported_modification",
       modification_review={"reported_address":"32(2)","candidate_principal_section":"81",
          "reported_change":"move paragraph (d) into the group with (b) and (c) and remove (d) from the next group",
          "exact_address_status":"unresolved_from_speech","do_not_rewrite_payload":True}),
 event("Negeri Sembilan","passage_reported","2025-08-05","https://www.sgparliament.com/my/nsn/2025-08-05?lang=ms",
       source_kind="hansard_transcript",scope_namespace="principal_act",reported_exceptions=["11","12"],
       scope="adoption_with_reported_exceptions",source_locator="second-reading explanation and third-reading vote"),
 event("Melaka","passage_reported","2026-07-15","https://www.melakahariini.my/dun-melaka-lulus-usul-perkukuh-tadbir-urus-sektor-perhutanan/",
       source_kind="news_reporting_passage",scope_namespace="amendment_act",scope="whole_A1667_proposed",
       source_locator="chief minister explanation of clause 2 and reported vote"),
 event("Pulau Pinang","withdrawal_reported","2026-05-14","https://www.sgparliament.com/my/png/2026-05-14?lang=ms",
       source_kind="hansard_transcript",scope="particular_bill_withdrawn_after_first_reading",
       source_locator="forestry adoption bill withdrawal under standing order 83; later legislative action not determined"),
 event("Kelantan","related_amendment_reported","2024-11-27","https://www.sgparliament.com/my/ktn/2024-11-27",
       source_kind="hansard_transcript",scope="related_state_forestry_amendment_passed_A1667_identity_unresolved",
       corroboration="https://inforakyat.kelantan.my/index.php/berita/1363-51-79-peratus-tanah-kelantan-diliputi-kawasan-berhutan"),
]
# Older government status report is a time-stamped baseline, never a negative
# finding about later adoption. Its text was available, full PDF image was not.
PAC={"url":PAC_URL,"source_kind":"official_parliament_report_text","status_as_of":"2024-08-31",
     "printed_page":38,"pdf_page":43,"page_image_checked":False,
     "statuses":{"Perlis":"adopted_reported","Kelantan":"gazette_process","Kedah":"assembly_process","Melaka":"assembly_process",
        "Pulau Pinang":"assembly_process","Negeri Sembilan":"state_legal_adviser_process","Pahang":"state_legal_adviser_process",
        "Perak":"state_legal_adviser_process","Selangor":"state_legal_adviser_process","Terengganu":"consultation","Johor":"consultation"}}
ENV_EVENT={"jurisdiction":"Sarawak","instrument":"Act 127","event_date":"2026-11-06","source_kind":"government_broadcaster_report",
  "url":"https://berita.rtm.gov.my/nasional/senarai-berita-nasional/senarai-artikel/kerajaan-setuju-pemberian-kuasa-perundangan-kepada-sarawak-perkukuh-pelaksanaan-ma63/",
  "corroboration":"https://www.bernama.com/en/region/news.php?id=2630917",
  "stage":"cabinet_memorandum_reported","subject":"scheduled waste management",
  "actual_suspension_order_verified":False,"order_identifier":None,"order_effective_date":None,
  "territorial_and_provision_scope":"unresolved","automatic_suspension_assignment":False}
def finish(r):
    r["id"]=exact_id(r);return r
def dt(s):
    x=date.fromisoformat(s);require(x.isoformat()==s,"date format");return x
def visible_adoption(e,event_on,knowledge_on):
    """Historical candidate only; NOT a current legal selection."""
    if e is None or e["stage"]!="gazetted_adoption" or e.get("scope")!="whole_A1667":return False
    if not e.get("image_checked_pdf_indices"):return False
    return dt(event_on)>=dt(e["effective_date"]) and dt(knowledge_on)>=dt(e["publication_date"])
def current_selection(adoption,local_text,current_history):
    return adoption and local_text and current_history
def status(e,section,amendment_section):
    if e is None:return "no_specific_event_retrieved"
    if e["jurisdiction"]=="Selangor":
        for k in ("full","partial","excluded"):
            if section in e[k]:return "bill_"+k+"_reported"
        raise ValueError("missing principal scope")
    if e["jurisdiction"]=="Pahang" and section=="81":return "bill_modification_address_unresolved"
    if e["stage"]=="passage_reported":
        if e.get("scope")=="whole_A1667_proposed":return "bill_full_reported"
        ns=e["scope_namespace"];s=section if ns=="principal_act" else amendment_section
        if s in e.get("reported_exceptions",[]):return "bill_exception_reported"
        return "bill_not_in_reported_exceptions"
    return e["stage"]
def replay(src,v122,v124):
    require(v122["version"]=="v0.122" and v124["version"]=="v0.124","predecessor version")
    require(v124["counts"]["total_bound_cues_preserved"]==700 and v124["counts"]["remaining_unbound_cues_preserved"]==583,"predecessor counts")
    overlay=v122["cue_overlay"]
    require(len(overlay)==1283 and len({r["id"] for r in overlay})==1283 and [r["id"] for r in overlay]==v124["preserved_v122_overlay_ids"],"overlay conservation")
    require(all(r["id"]==exact_id(r) and not r["legal_replay_eligible"] for r in overlay),"overlay identity")
    hist={r["id"]:r for r in v122["observations"]}
    require(len(hist)==19 and all(r["id"]==exact_id(r) for r in hist.values()),"historical identity")
    scopes={r["instrument"]:r for r in v124["scope_records"]}
    require(set(scopes)=={"A1667","A1793"} and all(r["id"]==exact_id(r) for r in scopes.values()),"scope identity")
    forest=v124["forestry_versions"];require({r["principal_section"] for r in forest}==set(SECTIONS) and len(forest)==10,"section inventory")
    tier_count=0;anchors=0;amounts=0
    for r in forest:
        require(r["id"]==exact_id(r) and r["territorial_gate_id"]==scopes["A1667"]["id"],"version identity")
        h=hist[r["historical_observation_id"]]
        require(h["instrument"]=="313" and h["section"]==r["principal_section"] and h["prior_v86_id"]==r["historical_cue_id"],"historical lineage")
        ls,b,digest=src.get(r["source_path"])
        require(b==r["source_blob"] and digest==r["source_sha256"],"source pin")
        for p in r["enacted_payloads"]:
            for a in iter_anchors(p):read(ls,a);anchors+=1
            command=read(ls,p["command_anchor"])
            if p["operation"]=="replace":require("substituting for subsection ("+p["principal_subsection"]+")" in command,"replace")
            else:require(p["operation"]=="insert_after" and "inserting after subsection" in command,"insert")
            quote=read(ls,p["quote_anchor"])
            require(quote.startswith("“("+p["principal_subsection"]+")") and "contravenes subsection ("+p["printed_target_subsection"]+")" in quote,"quoted address")
            for t in p["tiers"]:
                for k,suffix in (("fine_lower","ringgit"),("fine_upper","ringgit"),("custody_lower","months"),("custody_upper","months")):
                    val=t[k+"_"+suffix];ap=t["amount_parts"]
                    if val is None:require(k not in ap,"absent amount");continue
                    n=numeric(read(ls,ap[k]));require(n is not None,"numeric replay")
                    if suffix=="months":
                        u=read(ls,ap[k.split("_")[1]+"_unit"]);require(u in ("year","years","month","months"),"unit")
                        n*=12 if u.startswith("year") else 1
                    require(n==val,"amount mismatch");amounts+=1
                tier_count+=1
    env=v124["environment_scope_links"]
    require(len(env)==9 and all(hist[e["historical_observation_id"]]["instrument"]=="127" and e["territorial_gate_id"]==scopes["A1793"]["id"] for e in env),"environment lineage")
    require(tier_count==18,"tier count")
    return {"enacted_tiers_replayed":tier_count,"amendment_anchors_replayed":anchors,"amounts_replayed":amounts},scopes
def matrix(v124):
    events=[finish(dict(e)) for e in EVENTS]
    index={e["jurisdiction"]:e for e in events}
    require(len(index)==len(events) and all(j in STATES+FT for j in index),"unique jurisdiction events")
    for e in events:require(dt(e["event_date"])<=dt(AS_OF),"future evidence")
    rows=[]
    for j in STATES+FT:
        e=index.get(j)
        for r in v124["forestry_versions"]:
            sec=r["principal_section"];a=r["amendment_section"]
            candidate=visible_adoption(e,AS_OF,AS_OF)
            rows.append(finish({"jurisdiction":j,"principal_act":"313","principal_section":sec,"amendment_act":"A1667","amendment_section":a,
                     "prior_v124_id":r["id"],"prior_cue_id":r["historical_cue_id"],"event_evidence_id":e["id"] if e else None,
                     "evidence_status":status(e,sec,a),"historical_adoption_candidate":candidate,
                     "local_current_text_verified":False,"subsequent_state_history_verified":False,
                     "automatic_version_selection":current_selection(candidate,False,False),"legal_replay_eligible":False}))
    require(len(rows)==len({(r["jurisdiction"],r["principal_section"]) for r in rows})==160,"matrix conservation")
    require(sum(r["historical_adoption_candidate"] for r in rows)==10,"only Perlis")
    require(not any(r["automatic_version_selection"] for r in rows),"no selection")
    c=Counter(r["evidence_status"] for r in rows if r["jurisdiction"]=="Selangor")
    require(c=={"bill_full_reported":1,"bill_partial_reported":6,"bill_excluded_reported":3},"Selangor scope partition")
    return events,rows
def lean(rows):
    out=["set_option maxRecDepth 4096","namespace StateAdoptionV125V126",
      "inductive Stage where | gazetted | reported | withdrawn | unknown deriving DecidableEq",
      "structure Evidence where","  stage : Stage","  wholeScope : Bool","  effectiveDate : Nat","  publicationDate : Nat",
      "def candidate (e : Evidence) (eventOn knownOn : Nat) : Bool := (e.stage == Stage.gazetted) && e.wholeScope && decide (e.effectiveDate ≤ eventOn) && decide (e.publicationDate ≤ knownOn)",
      "def selectCurrent (localText currentHistory adoption : Bool) : Bool := localText && currentHistory && adoption",
      "theorem no_current_without_local_text (h a : Bool) : selectCurrent false h a = false := by rfl",
      "theorem no_current_without_history (a : Bool) : selectCurrent true false a = false := by rfl",
      "def perlis : Evidence := ⟨Stage.gazetted, true, 20230401, 20230601⟩",
      "def reportedFT : Evidence := ⟨Stage.reported, true, 20250201, 20250201⟩",
      "theorem prior_to_effective : candidate perlis 20230331 20260601 = false := by decide",
      "theorem prior_to_publication : candidate perlis 20230401 20230531 = false := by decide",
      "theorem retrospective_candidate : candidate perlis 20230401 20230601 = true := by decide",
      "theorem reported_not_gazetted : candidate reportedFT 20261212 20261212 = false := by decide",
      "def suspensionSupported (gazettedOrder scope dateMatch : Bool) : Bool := gazettedOrder && scope && dateMatch",
      "theorem no_suspension_from_memorandum (s d : Bool) : suspensionSupported false s d = false := by rfl"]
    values=["true" if r["historical_adoption_candidate"] else "false" for r in rows]
    out+=["def historicalCandidates : List Bool := ["+", ".join(values)+"]",
          "theorem matrix_size : historicalCandidates.length = 160 := by decide",
          "theorem ten_candidates : (historicalCandidates.filter id).length = 10 := by decide",
          "theorem no_current_choices : (historicalCandidates.filter (fun a => selectCurrent false false a)).length = 0 := by decide",
          "theorem fixed_cue_inventory : (700 : Nat) + 583 = 1283 := by decide","end StateAdoptionV125V126",""]
    return "\n".join(out)
class Tests(unittest.TestCase):
    def test_perlis_dates(self):
        e=EVENTS[0]
        self.assertFalse(visible_adoption(e,"2023-03-31",AS_OF))
        self.assertFalse(visible_adoption(e,"2023-04-01","2023-05-31"))
        self.assertTrue(visible_adoption(e,"2023-04-01","2023-06-01"))
        self.assertFalse(current_selection(True,False,False))
    def test_no_inference(self):
        for e in EVENTS[1:]:self.assertFalse(visible_adoption(e,AS_OF,AS_OF))
        self.assertFalse(visible_adoption(None,AS_OF,AS_OF))
    def test_namespaces(self):
        e=next(e for e in EVENTS if e["jurisdiction"]=="Selangor")
        self.assertEqual(status(e,"32","15"),"bill_excluded_reported")
        self.assertEqual(status(e,"81","32"),"bill_partial_reported")
        self.assertEqual(status(e,"15","9"),"bill_full_reported")
    def test_date_validation(self):
        with self.assertRaises(ValueError):dt("2023-02-30")
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    for k in ("v122","v124","output","lean"):p.add_argument("--"+k,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.v122,a.v124,a.output,a.lean)),"inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw122=a.v122.read_bytes();raw124=a.v124.read_bytes();v122=json.loads(raw122);v124=json.loads(raw124)
    require(all(v["corpus_revision"]==PIN and v["research_revision"]==rev for v in (v122,v124)),"revision pin")
    require(v124["input_hashes"]["v122"]==sha256(raw122),"input lineage")
    stats,scopes=replay(src,v122,v124);events,rows=matrix(v124);proof=lean(rows)
    env=finish({**ENV_EVENT,"prior_scope_id":scopes["A1793"]["id"],"prior_environment_observation_ids":[r["historical_observation_id"] for r in v124["environment_scope_links"]]})
    report={"version":"v0.126","research_revision":rev,"corpus_revision":PIN,"as_of":AS_OF,
      "input_hashes":{"v122":sha256(raw122),"v124":sha256(raw124)},
      "counts":{**stats,"jurisdictions":16,"principal_sections":10,"jurisdiction_section_records":len(rows),
          "dated_events":len(events),"gazette_verified_adoption_jurisdictions":1,
          "historical_adoption_candidates":sum(r["historical_adoption_candidate"] for r in rows),
          "automatic_version_selections":0,"environment_suspension_orders_verified":0,
          "fixed_cues_preserved":1283,"total_bound_cues_preserved":700,"remaining_unbound_cues_preserved":583,"confirmed_legal_defects":0},
      "adoption_events":events,"older_status_report":finish(dict(PAC)),"jurisdiction_section_matrix":rows,
      "environment_suspension_followup":env,"preserved_v122_overlay_ids":v124["preserved_v122_overlay_ids"],"lean_sha256":sha256(proof.encode()),
      "limits":"External evidence metadata manually reviewed, not downloaded or reverified in CI. Passage, gazettal and commencement separate; one original state enactment observed. No current consolidation or operative-law determination; negative search is not proof of absence."}
    paths=[a.output.resolve(),a.lean.resolve()]
    require(len(set(paths))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in paths),"unsafe output")
    with paths[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with paths[1].open("x",encoding="utf-8") as f:f.write(proof)
    print(json.dumps({"counts":report["counts"],"report_sha256":sha256(paths[0].read_bytes())},indent=2))
if __name__=="__main__":main()
