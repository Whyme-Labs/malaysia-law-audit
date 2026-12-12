#!/usr/bin/env python3
"""v153–154: amendment-backed title lineage without fuzzy identity promotion.

All observations retain the immutable principal and amendment source spans.
A title-change command is not proof of its commencement or current operation.
Do not assign a missing publication date, edit metadata, or undo quarantine.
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
from actor_duty_versioned_v117_v118 import at,whole

# (path, immutable blob, exact source line fragment, role)
def S(folder,file,blob,fragment,role):
    return (folder+"/"+file,blob,fragment,role)
A242="acts/2017/a1550-valuers-appraisers-and-estate-agents-amendment"
A446="acts/2019/a1604-workers-minimum-standards-of-housing-and-amenities-amendment"
A498="acts/2015/a1489-securities-commission-amendment"
A613="acts/2025/a1761-anti-money-laundering-anti-terrorism-financing-and-proceeds"
A437="acts/2019/a1589-co-operative-college-incorporation-amendment"
A221="acts/2016/a1513-civil-defence-amendment"
A397="acts/2011/a1399-malaysian-industrial-development-authority-incorporation-ame"
# Source-reviewed metadata, not fresh CI retrieval. Page-image status is
# separate from extracted source text and pinned amendment commands.
F={
"242":{"amendment":"A1550","old":"Valuers, Appraisers and Estate Agents Act 1981","old_token":"Valuers, Appraisers and Estate Agents Act 1981","new_token":"Valuers, Appraisers, Estate Agents and Property Managers Act 1981","kind":"amendment_explains_title_change","cues":1,
 "metadata_title":"Valuers, Appraisers and Estate Agents Act 1981","self_title":"Valuers, Appraisers, Estate Agents and Property Managers Act 1981",
 "pins":[S(A242,"s-002.md","d12f5295cd8e72a19530253fffc6aee929da8f87","Valuers, Appraisers and Estate Agents Act 1981 [Act 242]","principal_identity"),
 S(A242,"s-003.md","0a776ca596e9aa39973958174254d5c887747fe9","3. Section 1 of the principal Act is amended by substituting for the words “Valuers, Appraisers and Estate Agents Act 1981” the words “Valuers, Appraisers, Estate Agents and Property Managers Act 1981”.","title_command"),
 S(A242,"README.md","6d960b848a89394414975d1aeceadc3e21c2f9a9","In force: 2018-01-02","reported_commencement_metadata")],
 "external":[{"url":"https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/Act%20242-1%20August%202018%20Online.pdf","printed_pages":[7],"image_checked":True,"kind":"updated_text_title_note"}],
 "reported_date":"2018-01-02","notification":"P.U. (B) 605/2017","date_scope":"amendment_reported_not_original_notification"},
"446":{"amendment":"A1604","old":"Workers’ Minimum Standards of Housing and Amenities Act 1990","old_token":"Workers’ Minimum Standards of Housing","new_token":"Employees’ Minimum Standards of Housing, Accommodations","kind":"amendment_explains_title_change","cues":5,
 "metadata_title":"Workers' Minimum Standards of Housing and Amenities Act 1990","self_title":"**Employees’ Minimum Standards of Housing, Accommodations and Amenities Act 1990",
 "pins":[S(A446,"s-002.md","b88cd02abb7bcb6206cd0e7cd6717166f515f299","Workers’ Minimum Standards of Housing and Amenities Act 1990 [Act 446]","principal_identity"),
 S(A446,"s-004.md","6dde72aaed963bc2a15a8f72711d90f2384e8c33","(a) in subsection (1), by substituting for the words “Workers’ Minimum Standards of Housing” the words “Employees’ Minimum Standards of Housing, Accommodations”; and","title_command"),
 S(A446,"s-004.md","6dde72aaed963bc2a15a8f72711d90f2384e8c33","(b) in subsection (2), by substituting for the words “throughout Malaysia” the words “to Peninsular Malaysia and the Federal Territory of Labuan”.","separate_territorial_command"),
 S(A446,"README.md","6d8416321fa6efb0bdc46a631bd5b7b6b8db265d","In force: 2020-06-01","reported_commencement_metadata")],
 "external":[{"url":"https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/1678637_BI/Act%20446%20-%20Reprint%202021.pdf","printed_pages":[1,7],"image_checked":True,"kind":"reprint_title_and_date_note"}],
 "reported_date":"2020-06-01","notification":"P.U. (B) 248/2020","date_scope":"amendment_and_territorial_scope_require_separate_verification"},
"498":{"amendment":"A1489","old":"Securities Commission Act 1993","old_token":"Securities Commission","new_token":"Securities Commission Malaysia","kind":"amendment_explains_title_change","cues":4,
 "metadata_title":"Securities Commission Act 1993","self_title":"Securities Commission Malaysia Act 1993",
 "pins":[S(A498,"s-002.md","66208ffd9866212590889aa3e68050b5c74d1656","Securities Commission Act 1993 [Act 498]","principal_identity"),
 S(A498,"s-002.md","66208ffd9866212590889aa3e68050b5c74d1656","by inserting after the words “Securities Commission” wherever appearing the word “Malaysia” including in the long title, short title, Parts and shoulder notes of the principal Act.","title_command"),
 S(A498,"s-003.md","8be54b658e427b7a3fd22c33760cf487427c5c18","3. All references to the Securities Commission Act 1993 in any written law or document shall, when this Act comes into operation, be construed as references to the Securities Commission Malaysia Act 1993.","reference_continuity_command"),
 S(A498,"README.md","897226fa0b97a28b3bbeefcaf4ee5f3e4842f6fb","In force: 2015-09-15","reported_commencement_metadata")],
 "external":[{"url":"https://www.sc.com.my/api/documentms/download.ashx?id=3cb3dc57-2b57-4b12-a42a-4ddfff418c2e","printed_pages":[3,4],"image_checked":True,"kind":"enacted_amendment"},
 {"url":"https://www.sc.com.my/regulation/acts/securities-commission-malaysia-act-1993","kind":"regulator_reported_date"}],
 "reported_date":"2015-09-15","notification":"P.U. (B) 368/2015","date_scope":"reference_continuity_conditional_on_commencement"},
"613":{"amendment":"A1761","old":"Anti-Money Laundering, Anti-Terrorism Financing and Proceeds of Unlawful Activities Act 2001","old_token":"Anti-Terrorism Financing","new_token":"Anti-Terrorism Financing, Anti-Restricted Activity Financing","kind":"amendment_and_metadata_spelling_discrepancy","cues":23,
 "metadata_title":"Anti-Money Laundering, Anti-Terrorism Financing, Anti-Restricted Activity Financing and Proceeeds of Unlawful Activities Act 2001",
 "self_title":"*Anti-Money Laundering, Anti-Terrorism Financing, Anti-Restricted Activity Financing and Proceeds of Unlawful Activities Act 2001",
 "pins":[S(A613,"s-002.md","8b11329877e5ab24a85ea1fcbc30f0ae1b513488","Anti-Money Laundering, Anti-Terrorism Financing and Proceeds of Unlawful Activities Act 2001 [Act 613]","principal_identity"),
 S(A613,"s-003.md","6f99aa3c6b9b313b10f924c0fef784d8b0023bb4","3. Subsection 1(1) of the principal Act is amended by inserting after the words “Anti-Terrorism Financing” the words “, Anti-Restricted Activity Financing”.","title_command"),
 S(A613,"README.md","9349cb9fd0ded77bdda7d2133851f3b07903666c","In force: 2026-03-01","reported_commencement_metadata")],
 "external":[{"url":"https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/2843970_BI/Act%20A1761-%20ANTI-MONEY%20LAUNDERING,%20ANTI-TERRORISM%20FINANCING%20DAN%20PROCEEDS%20ON%20UNLAWFUL%20ACTIVITIES%20(AMENDMENT)%20ACT%202025.pdf","printed_pages":[4],"image_checked":True,"kind":"enacted_amendment"},
 {"url":"https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/3285881_BI/Act%20613%20(Online%202026).pdf","printed_pages":[1],"image_checked":True,"kind":"updated_text_cover_spelling","observed_spelling":"Proceeds"}],
 "reported_date":"2026-03-01","notification":"P.U. (B) 76/2026","date_scope":"amendment_reported_not_original_notification"},
"437":{"amendment":"A1589","old":"Co-operative College (Incorporation) Act 1968","old_token":"Co-operative College","new_token":"Co-operative Institute","kind":"amendment_explains_title_change","cues":1,
 "metadata_title":"Co-Operative College (Incorporation) Act 1968","self_title":"Co-operative Institute (Incorporation) Act 1968",
 "pins":[S(A437,"s-013.md","dc47db0637fa884cfa58b26c926d058f5ad4aebe","Part IV","amendment_part_boundary"),
 S(A437,"s-013.md","dc47db0637fa884cfa58b26c926d058f5ad4aebe","11. The Co-operative College (Incorporation) Act 1968 [Act 437], which is referred to as the “principal Act” in this Part","principal_identity"),
 S(A437,"s-013.md","dc47db0637fa884cfa58b26c926d058f5ad4aebe","13. Subsection 1(1) of the principal Act is amended by substituting for the words “Co-operative College” the words “Co-operative Institute”.","title_command"),
 S(A437,"s-014.md","7300357a5ff30f2c293f56ddada0f56e3d7c936f","14. Where, on and after the coming into operation of this Part, a reference is made in any written law to the “Co-operative College (Incorporation) Act 1968”, such reference shall be construed as a reference to the “Co-operative Institute (Incorporation) Act 1968”.","reference_continuity_command"),
 S(A437,"s-001.md","dd732a17dd62de5ceb4f8b065560ebff67dcc20b","(2) Part II of this Act is deemed to have come into operation on 1 September 2011.","retrospective_part_II"),
 S(A437,"s-001.md","dd732a17dd62de5ceb4f8b065560ebff67dcc20b","(3) Parts III and IV of this Act come into operation on a date to be appointed by the Minister by notification in the Gazette.","appointed_parts_III_IV"),
 S(A437,"README.md","40d77bf482d8714e3ed389fc0a52016122fcf8bc","In force: 2011-09-01","scalar_metadata_not_part_IV_date")],
 "external":[{"url":"https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/1695991_BM/AKTA%20A1589.pdf","printed_pages":[3,24],"image_checked":True,"kind":"enacted_malay_split_commencement_and_english_title_command"}],
 "reported_date":None,"notification":None,"date_scope":"part_IV_notification_not_retrieved"},
"397":{"amendment":"A1399","old":"Malaysian Industrial Development Authority (Incorporation) Act 1965","old_token":"Industrial","new_token":"Investment","kind":"amendment_explains_title_change","cues":0,
 "metadata_title":"Malaysian Industrial Development Authority (Incorporation) Act 1965","self_title":"*Malaysian Investment Development Authority (Incorporation) Act 1965",
 "pins":[S(A397,"s-002.md","642a0a23e7bd8dfb0b414f4f8ad03d371fb73142","Malaysian Industrial Development Authority (Incorporation) Act 1965 [Act 397]","principal_identity"),
 S(A397,"s-003.md","58fb5385b5e900c0e7109aa34bb1159dc0a971e4","3. Subsection 1(1) of the principal Act is amended by substituting for the word “Industrial” the word “Investment”.","title_command"),
 S(A397,"README.md","c319ecd31405f0e1205d30025c6f3e68d1284b82","In force: 2011-08-19","reported_commencement_metadata")],
 "external":[],"reported_date":"2011-08-19","notification":None,"date_scope":"pinned_portal_metadata_only"},
"221":{"amendment":"A1513","old":"Civil Defence Act 1951","old_token":"Civil Defence Act 1951","new_token":"Malaysia Civil Defence Force Act 1951","kind":"amendment_explains_self_title_metadata_variant_unresolved","cues":0,
 "metadata_title":"Malaysia Civil Defence Act 1951","self_title":"Malaysia Civil Defence Force Act 1951",
 "pins":[S(A221,"s-002.md","a014193cc27f3e7ba88fdc31d09674bf0ec01ce7","Civil Defence Act 1951 [Act 221]","principal_identity"),
 S(A221,"s-003.md","62c551f49d4fc0cc58d9697b8484786459ea255f","3. Section 1 of the principal Act is amended by substituting for the words “Civil Defence Act 1951” the words “Malaysia Civil Defence Force Act 1951”.","title_command"),
 S(A221,"README.md","872fc6ac7b4f8cdcffc4b6e484d025097045f54a","In force: 2016-09-01","reported_commencement_metadata")],
 "external":[],"reported_date":"2016-09-01","notification":"P.U. (B) 374/2016","date_scope":"pinned_portal_metadata_only"},
"717":{"amendment":None,"old":None,"old_token":None,"new_token":None,"kind":"metadata_omits_act_word","cues":1,
 "metadata_title":"Perbadanan Stadium Malaysia 2010","self_title":"Perbadanan Stadium Malaysia Act 2010","pins":[],
 "external":[{"url":"https://www.kbs.gov.my/phocadownload/2024/PUU/ACT%20717.pdf","printed_pages":[1,7],"image_checked":False,"text_reviewed":True,"image_retrieval_failed":True,"kind":"ministry_hosted_2016_updated_text"}],
 "reported_date":"2011-03-01","notification":"P.U. (B) 92/2011","date_scope":"updated_text_note_original_notification_not_retrieved"},
}
def finish(r):r["id"]=exact_id(r);return r
def title_text(s):
    # Preserve the raw title in the report. Only explicitly observed leading
    # footnote marks and apostrophe typography are ignored for comparison.
    return s.lstrip("*").replace("’","'").casefold()
def replace_once(s,old,new):
    require(s.count(old)==1,"title replacement not unique")
    return s.replace(old,new,1)
def source(src,p,blob):
    f=src.get(p);require(f is not None,"missing source "+p)
    ls,b,h=f;require(b==blob,"source blob "+p)
    return ls,b,h
def pin_fragment(src,s):
    p,b,literal,role=s;ls,_,h=source(src,p,b)
    matches=[(i,x.index(literal)) for i,x in enumerate(ls) if literal in x]
    require(len(matches)==1 and ls[matches[0][0]].count(literal)==1,"unique command "+p+" "+role)
    i,j=matches[0];a=at(ls,i,0,(j,j+len(literal)))
    require(read(ls,a)==literal,"literal span")
    return {"source_path":p,"source_blob":b,"source_sha256":h,"role":role,"anchor":a}
def review(src,r,f):
    require(r["id"]==exact_id(r) and r["classification"]=="literal_title_disagreement_review","census identity")
    require(r["metadata_title"]==f["metadata_title"] and r["unique_self_title"]==f["self_title"] and len(r["cue_ids"])==f["cues"],"fixture title and exposure")
    ml,_,mh=source(src,r["metadata_path"],r["metadata_blob"])
    sl,_,sh=source(src,r["section1_path"],r["section1_blob"])
    require(read(ml,r["metadata_title_anchor"])==f["metadata_title"],"metadata anchor")
    require(len(r["self_title_candidates"])==1 and read(sl,r["self_title_candidates"][0]["anchor"])==f["self_title"],"self-title anchor")
    pins=[pin_fragment(src,s) for s in f["pins"]]
    act=r["metadata_number"]
    new=None;split=None;meta_review=None
    if f["amendment"]:
        new=replace_once(f["old"],f["old_token"],f["new_token"])
        require(title_text(new)==title_text(f["self_title"]),"exact command result")
        require(sum(p["role"]=="title_command" for p in pins)==1 and sum(p["role"]=="principal_identity" for p in pins)==1,"title command inventory")
        if f["kind"]=="amendment_explains_title_change":
            require(title_text(f["old"])==title_text(f["metadata_title"]),"historical metadata title")
        if act=="437":
            part=next(p for p in pins if p["role"]=="amendment_part_boundary")
            ident=next(p for p in pins if p["role"]=="principal_identity")
            cmd=next(p for p in pins if p["role"]=="title_command")
            require(part["source_path"]==ident["source_path"]==cmd["source_path"] and part["anchor"]["line"]<ident["anchor"]["line"]<cmd["anchor"]["line"],"Part IV scope")
            split={"retrospective_date":"2011-09-01","retrospective_part":"II","title_command_part":"IV","part_IV_appointment":None,
              "metadata_scalar_not_title_effective_date":True}
        if act=="613":
            require(replace_once(f["metadata_title"],"Proceeeds","Proceeds")==f["self_title"].lstrip("*"),"spelling control")
            meta_review={"kind":"metadata_spelling_discrepancy","metadata_literal":"Proceeeds","observed_self_title_literal":"Proceeds","statutory_typo_claim":False}
        if act=="221":
            require(title_text(f["metadata_title"])!=title_text(f["old"]) and title_text(f["metadata_title"])!=title_text(new),"intermediate metadata variant")
            meta_review={"kind":"intermediate_metadata_variant_unresolved"}
    else:
        require(act=="717" and replace_once(f["metadata_title"]," 2010"," Act 2010")==f["self_title"],"omission control")
        meta_review={"kind":"metadata_omits_act_word","official_text_only":True,"statutory_typo_claim":False}
    if f["reported_date"]:require(date.fromisoformat(f["reported_date"]).isoformat()==f["reported_date"],"reported date format")
    return finish({"instrument":act,"folder":r["folder"],"prior_v146_title_record_id":r["id"],
      "classification":f["kind"],"metadata_title":f["metadata_title"],"self_title":f["self_title"],
      "metadata_title_anchor":r["metadata_title_anchor"],"metadata_source_sha256":mh,
      "self_title_anchor":r["self_title_candidates"][0]["anchor"],"self_title_source_sha256":sh,
      "amendment_instrument":f["amendment"],"historical_title":f["old"],"derived_title":new,
      "amendment_source_evidence":pins,"external_publication_evidence":f["external"],
      "reported_date":f["reported_date"],"reported_notification":f["notification"],"date_scope":f["date_scope"],
      "split_commencement":split,"metadata_review":meta_review,"cue_ids":r["cue_ids"],
      "original_notification_image_verified":False,"operative_title_date_resolved":False,
      "automatic_alias_or_metadata_edit":False,"automatic_current_law_selection":False,"legal_replay_eligible":False,
      "confirmed_statutory_defect":False})
def run(src,d):
    v146,v150,v152=(d[k] for k in ("v146","v150","v152"))
    require(v152["counts"]["raw_textual_bound_cues"]==777 and v152["counts"]["remaining_lexical_only_cues"]==334,"v152 baseline")
    c=v146["instrument_title_census"];require(len(c)==668,"title inventory")
    disagreement=[r for r in c if r["classification"]=="literal_title_disagreement_review"]
    require(len(disagreement)==24 and sum(len(r["cue_ids"]) for r in disagreement)==40,"disagreement denominator")
    old=v146["source_identity_quarantine"];other=v150["second_namespace_quarantine"]
    require(old["id"]==exact_id(old) and other["id"]==exact_id(other),"quarantine IDs")
    require(len(set(old["affected_principal_root_ids"])|set(other["affected_root_ids"]))==163,"quarantine roots")
    selected={r["metadata_number"]:r for r in disagreement if r["metadata_number"] in F}
    require(set(selected)==set(F),"fixture coverage")
    rows=[review(src,selected[k],f) for k,f in F.items()]
    require(len(rows)==8 and sum(len(r["cue_ids"]) for r in rows)==35,"reviewed cue exposure")
    rb={r["prior_v146_title_record_id"]:r for r in rows}
    qf={old["folder"]:old["id"],other["wrong_folder"]:other["id"]}
    resolution=[]
    for r in disagreement:
        x=rb.get(r["id"]);qid=qf.get(r["folder"])
        require(not(x and qid),"review cannot override quarantine")
        resolution.append(finish({"prior_v146_title_record_id":r["id"],"folder":r["folder"],"cue_ids":r["cue_ids"],
            "classification":"amendment_or_metadata_reviewed" if x else "confirmed_namespace_quarantine" if qid else "unreviewed_title_disagreement",
            "title_review_id":x["id"] if x else None,"namespace_quarantine_id":qid,"legal_replay_eligible":False}))
    states=Counter(r["classification"] for r in resolution)
    require(states=={"amendment_or_metadata_reviewed":8,"confirmed_namespace_quarantine":2,"unreviewed_title_disagreement":14},"title disagreement partition")
    base=v152["cue_overlay"];ident={r["prior_v86_id"]:r for r in v146["cue_identity_links"]};qby={q:r for r in rows for q in r["cue_ids"]}
    require(len(base)==len({r["prior_v86_id"] for r in base})==len(ident)==1283 and len(qby)==35,"cue identity")
    links=[]
    for r in base:
        k=r["prior_v86_id"];i=ident[k]
        require(r["id"]==exact_id(r) and i["id"]==exact_id(i) and not r["legal_replay_eligible"],"prior cue identity")
        require(r["identity_census_id"]==i["identity_census_id"] and r["source_identity_quarantine_id"]==i["source_identity_quarantine_id"],"identity lineage")
        x=qby.get(k)
        if x:require(r["source_identity_quarantine_id"] is None,"no title override")
        links.append(finish({"prior_v152_overlay_id":r["id"],"prior_v86_id":k,"identity_census_id":i["identity_census_id"],
            "title_lineage_review_id":x["id"] if x else None,"source_identity_quarantine_id":r["source_identity_quarantine_id"],
            "raw_disposition_preserved":r["disposition"],"legal_replay_eligible":False}))
    require(sum(x["source_identity_quarantine_id"] is not None for x in links)==5 and sum(x["title_lineage_review_id"] is not None for x in links)==35,"cue exposure")
    counts={"title_disagreements_preserved":24,"associated_cues_preserved":40,"reviewed_title_folders":8,"reviewed_associated_cues":35,
        "title_command_replays":7,"exact_historical_metadata_title_transforms":5,"reference_continuity_commands":2,
        "title_changes_with_separate_territorial_command":1,"part_scoped_commencement_controls":1,
        "reviewed_metadata_spelling_or_omission_cases":2,"intermediate_metadata_variant_unresolved":1,
        "title_disagreement_dispositions":dict(states),"unreviewed_disagreement_cue_exposure":sum(len(r["cue_ids"]) for r in resolution if r["classification"]=="unreviewed_title_disagreement"),
        "namespace_quarantines_preserved":2,"quarantined_root_records_preserved":163,"quarantined_cues_preserved":5,
        "raw_textual_bound_cues_preserved":777,"raw_unbound_cues_preserved":506,"raw_lexical_only_cues_preserved":334,
        "automatic_title_aliases":0,"automatic_current_law_selections":0,"confirmed_statutory_defects":0,"legal_replay_eligible":0}
    return counts,rows,resolution,links
def lean():
    return "\n".join(["namespace TitleLineageV153V154",
       "inductive Part where | ii | iii | iv deriving DecidableEq",
       "def retrospective2011 (p : Part) : Bool := p == Part.ii",
       "theorem part_iv_not_2011 : retrospective2011 Part.iv = false := by decide",
       "theorem part_iii_not_2011 : retrospective2011 Part.iii = false := by decide",
       "inductive Evidence where | lexical | amendmentCommand | operativeScope | namespaceMismatch deriving DecidableEq",
       "def maySelect (e : Evidence) (history : Bool) : Bool := (e == Evidence.operativeScope) && history",
       "theorem command_not_operability (h : Bool) : maySelect Evidence.amendmentCommand h = false := rfl",
       "theorem mismatch_no_selection (h : Bool) : maySelect Evidence.namespaceMismatch h = false := rfl",
       "theorem review_partition : (8 : Nat) + 2 + 14 = 24 := by decide",
       "theorem cue_partition : (35 : Nat) + 5 = 40 := by decide",
       "theorem quarantine_roots : (154 : Nat) + 9 = 163 := by decide",
       "theorem fixed_inventory : (777 : Nat) + 506 = 1283 := by decide",
       "end TitleLineageV153V154",""])
class Tests(unittest.TestCase):
    def test_commands(self):
        for f in F.values():
            if f["amendment"]:self.assertEqual(title_text(replace_once(f["old"],f["old_token"],f["new_token"])),title_text(f["self_title"]))
    def test_not_fuzzy(self):
        self.assertNotEqual(title_text("Civil Defence Act 1951"),title_text("Malaysia Civil Defence Act 1951"))
        self.assertNotEqual(title_text("Proceeeds"),title_text("Proceeds"))
        with self.assertRaises(ValueError):replace_once("College College","College","Institute")
    def test_part_scope(self):
        self.assertIsNone(F["437"]["reported_date"]);self.assertEqual(F["437"]["date_scope"],"part_IV_notification_not_retrieved")
        self.assertEqual(len([x for x in F["437"]["pins"] if x[3]=="retrospective_part_II"]),1)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    names=("v146","v150","v152")
    for k in names+("output","lean"):p.add_argument("--"+k,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.output,a.lean,*[getattr(a,k) for k in names])),"inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw={k:getattr(a,k).read_bytes() for k in names};d={k:json.loads(v) for k,v in raw.items()}
    for k,v in d.items():require(v["version"]=="v0."+k[1:] and v["corpus_revision"]==PIN and v["research_revision"]==rev,"revision "+k)
    for k in ("v146","v150"):require(d["v152"]["input_hashes"][k]==sha256(raw[k]),"v152 lineage")
    c,rows,resolution,links=run(src,d);proof=lean()
    report={"version":"v0.154","research_revision":rev,"corpus_revision":PIN,"input_hashes":{k:sha256(v) for k,v in raw.items()},
        "counts":c,"title_lineage_reviews":rows,"disagreement_dispositions":resolution,"cue_title_links":links,"lean_sha256":sha256(proof.encode()),
        "limits":"Exact amendment payload and edition evidence only. Source-reviewed publication metadata not fetched by CI. No inferred current law, automatic alias, metadata repair or statutory defect."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(proof)
    print(json.dumps({"counts":c,"report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
