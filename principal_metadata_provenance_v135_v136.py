#!/usr/bin/env python3
"""v135–136: principal-Act README provenance census and guard overlay.

A label in a corpus is not a gazetted appointment. Record its stated rationale
without silently relabelling the source. All legal applicability remains open.
"""
from __future__ import annotations
import argparse,json,re,unittest
from collections import Counter,defaultdict
from datetime import date
from pathlib import Path
from reference_spans import ROOT,PIN,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id
from root_replay_v109_v110 import read
from actor_duty_versioned_v117_v118 import whole,at

DATE=r"\d{4}-\d{2}-\d{2}"
CLAIM=re.compile(r"^In force:\s*(?P<date>"+DATE+r")(?P<tail>.*)$")
STATUS=re.compile(r"\b(?:Belum Berkuat Kuasa|not yet in force|not yet commenced)\b",re.I)
EDITION=re.compile(r"\b(?P<kind>as at|incorporating all amendments up to)\s+(?P<date>"+DATE+r")\b",re.I)
APPOINT=re.compile(r"\b(?:comes? into (?:operation|force)|(?:shall|will) come into (?:operation|force))\b",re.I)
GAZETTE=re.compile(r"\bGazette\b",re.I)
APPOINT_WORD=re.compile(r"\bappoint(?:ed|ment)?\b",re.I)
SPLIT=re.compile(r"\bdifferent dates\b",re.I)
F={
"acts/1997/571-bank-simpanan-nasional-berhad":("a6c321bbf33ece7b697e0f792db938c547ceb367","2006-01-01","amendment_cutoff_only",56),
"acts/2007/674-pathology-laboratory":("6ab9835e966a730f50715e687e75f36407d9c8ba","2017-11-01","edition_as_at_only",22),
"acts/2010/710-credit-reporting-agencies":("39f077161fdd0f73f6a7dd9d99db835dc2f6d9ec","2024-11-01","edition_as_at_only",None),
"acts/2011/731-money-services-business":("c04fcb0f4b3adbc28b8df4b44733440c1b6c9f97","2015-10-01","edition_as_at_only",36),
}
EDITION_BASES={"edition_as_at_only","amendment_cutoff_only","latest_amendment_commencement"}
def finish(r):
    r["id"]=exact_id(r);return r
def valid_date(s):
    try:return date.fromisoformat(s).isoformat()==s
    except (TypeError,ValueError):return False
def basis(t):
    s=t.strip().lower()
    # classify exact literal rationale, not whether the date is legally correct.
    if s=='(the day the reprint states its text is "as at").':
        return "edition_as_at_only"
    if s=="(the day up to which the reprint states it incorporates all amendments).":
        return "amendment_cutoff_only"
    if re.fullmatch(r"\(the day the latest amendment the reprint incorporates, .+, came into operation, as page 2 of the reprint states\)\.",s):
        return "latest_amendment_commencement"
    if "commencement the portal lists" in s:return "portal_reported_commencement"
    if "date of publication" in s or "day of publication" in s:return "publication_rationale"
    if "appointed" in s or "notification" in s:return "appointment_reference_rationale"
    return "unsupported_or_other_rationale"
def head(ls):
    stop=next((i for i,l in enumerate(ls) if l.startswith("| ")),len(ls))
    return [(i,l) for i,l in enumerate(ls[:stop]) if l.strip()]
def metadata(ls):
    h=head(ls)
    claims=[(i,m) for i,l in h if (m:=CLAIM.fullmatch(l))]
    status=[at(ls,i,0,m.span()) for i,l in h for m in STATUS.finditer(l)]
    edition=[{"kind":m["kind"].lower(),"date":m["date"],"anchor":at(ls,i,0,m.span())}
             for i,l in h for m in EDITION.finditer(l)]
    edition_unique={x["date"] for x in edition}
    out={"basis":"missing_or_unparsed_claim","claimed_date":None,
         "claim_anchors":[whole(ls,i) for i,l in h if l.startswith("In force:")],
         "date_anchor":None,"edition_mentions":edition,"not_in_force_marker_anchors":status,
         "edition_date":next(iter(edition_unique)) if len(edition_unique)==1 else None,
         "metadata_internal_status_conflict":False}
    if len(claims)!=1 or len(out["claim_anchors"])!=1:return out
    i,m=claims[0]
    if not valid_date(m["date"]):return out
    out.update(basis=basis(m["tail"]),claimed_date=m["date"],date_anchor=at(ls,i,0,m.span("date")),
               metadata_internal_status_conflict=bool(status))
    return out
def commencement(ls):
    rows=[]
    for i,l in enumerate(ls):
        if not APPOINT.search(l):continue
        # Source cue only. Even an exact "appointed" formula is not evidence
        # that no appointment occurred, or that all provisions share a date.
        rows.append({"anchor":whole(ls,i),"gazette_wording":bool(GAZETTE.search(l)),
                     "appointment_wording":bool(APPOINT_WORD.search(l)),
                     "different_dates_wording":bool(SPLIT.search(l))})
    return rows
def primary_control(folder,row,v128,v132):
    if folder not in F:return None
    blob,d,k,count=F[folder]
    require(row["metadata_blob"]==blob and row["metadata"]["claimed_date"]==d and row["metadata"]["basis"]==k,"metadata control")
    if count is not None:require(len(row["cue_ids"])==count,"cue control")
    a=folder.split("/")[-1].split("-")[0]
    if a=="674":
        q=v128["commencement_evidence"]
        require(q["id"]==exact_id(q) and q["metadata_blob"]==blob and q["claimed_commencement"]==d,"v128 evidence")
        evidence={"classification":"source_reviewed_not_in_force_note","prior_evidence_id":q["id"],
                  "verified_at_edition_date":True,"original_appointment_retrieved":False,
                  "current_status":"unresolved","date_comparison":"not_in_force_note_vs_scalar_date"}
    elif a=="710":
        q=next(q for q in v132["version_evidence"] if q["instrument"]=="710")
        require(q["id"]==exact_id(q) and q["source_blob"]==blob and q["claimed_date"]==d,"v132 evidence")
        evidence={"classification":"source_reviewed_earlier_commencement_note","prior_evidence_id":q["id"],
                  "reported_initial_commencement":q["reprint_commencement_note"]["reported_commencement"],
                  "original_appointment_retrieved":False,"current_status":"unresolved","date_comparison":"different_date_axes"}
    elif a=="731":
        require(row["commencement_source"]["source_blob"]=="46e9e2f46046cefde1aa4a2002bdeb80bb1ecc62","Act731 section 1")
        evidence={"classification":"source_reviewed_earlier_commencement_note","reported_initial_commencement":"2011-12-01",
            "notification":"P.U. (B) 590/2011","original_appointment_retrieved":False,
            "sources":[{"url":"https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/9.%20Act%20731%20-%2022.10.2015.pdf",
                        "pdf_page_indices":[0,8],"printed_pages":[1,9],"image_checked":True},
                       {"url":"https://www.bnm.gov.my/media/xh1juww4/act731_msba2011_en.pdf","pdf_page_indices":[0],"image_checked":True},
                       {"url":"https://www.bnm.gov.my/-/akta-perniagaan-perkhidmatan-wang-2011-berkuat-kuasa-hari-ini",
                        "publication_date":"2011-12-01","kind":"official_regulator_announcement"}],
            "current_status":"unresolved","date_comparison":"different_date_axes"}
        require(date.fromisoformat(evidence["reported_initial_commencement"])<date.fromisoformat(d),"earlier commencement")
    else:
        require(a=="571" and row["metadata"]["metadata_internal_status_conflict"],"internal conflict")
        require(row["commencement_source"]["source_blob"]=="ba73460620342385a3bc322fea7cb0350a0d5130","Act571 section 1")
        evidence={"classification":"pinned_metadata_internal_status_conflict",
                  "primary_pdf_url":"https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/Act%20571%20Jan%202006.pdf",
                  "primary_pdf_image_verified":False,"primary_pdf_retrieval_status":"unavailable_in_web_reader",
                  "corroboration":[{"url":"https://lawplayer.com/my/act/act-571","kind":"third_party_transcription","reported_status":"not_yet_in_force"},
                                   {"url":"https://www.lowpartners.com/bank-simpanan-nasional-berhad-act-1997-part-1/","kind":"third_party_reproduction","reported_status":"not_yet_in_force"}],
                  "original_appointment_retrieved":False,"current_status":"unresolved","date_comparison":"internal_status_conflict"}
    return finish({"instrument":a,"folder":folder,"metadata_claim_id":row["id"],"cue_ids":row["cue_ids"],
                   "evidence":evidence,"automatic_current_law_selection":False,"confirmed_legal_defect":False})
def run(src,d):
    roots=d["v93"]["file_root_inventory"];v=d["v134"];base=v["cue_overlay"];cues=d["v86"]["cue_ledger"]
    require(len(roots)==len({r["source_path"] for r in roots})==31457,"principal inventory")
    require(v["counts"]["total_bound_cues"]==752 and v["counts"]["remaining_lexical_only_cues"]==373,"v134 baseline")
    by={r["prior_v86_id"]:r for r in base};qby={q["id"]:q for q in cues}
    require(len(base)==len(by)==len(qby)==1283 and set(by)==set(qby),"cue inventory")
    require(all(r["id"]==exact_id(r) and not r["legal_replay_eligible"] for r in base),"cue identities")
    groups=defaultdict(list);qgroups=defaultdict(list)
    for r in roots:groups[r["source_path"].rsplit("/",1)[0]].append(r)
    for q in cues:
        folder=q["path"].rsplit("/",1)[0];require(folder in groups,"cue folder");qgroups[folder].append(q["id"])
    require(len(groups)==668 and len(qgroups)==222,"folder inventory")
    rows=[];reviews=[]
    for folder,rs in sorted(groups.items()):
        path=folder+"/README.md";source=src.get(path)
        m=metadata(source[0]) if source else {"basis":"metadata_file_missing","claimed_date":None,"claim_anchors":[],
             "date_anchor":None,"edition_mentions":[],"not_in_force_marker_anchors":[],"edition_date":None,"metadata_internal_status_conflict":False}
        if source:
            ls,b,h=source
            for a in m["claim_anchors"]+m["not_in_force_marker_anchors"]+[x["anchor"] for x in m["edition_mentions"]]:read(ls,a)
            if m["date_anchor"]:require(read(ls,m["date_anchor"])==m["claimed_date"],"date anchor")
        one=[r for r in rs if r["file_section"]=="1"];require(len(one)<=1,"section1 uniqueness")
        section=None
        if one:
            r=one[0];require(r["id"]==exact_id(r),"section1 root identity")
            s,sb,sh=src.get(r["source_path"])
            require(sb==r["source_blob"] and sh==r["source_sha256"],"section1 source pin")
            cc=commencement(s)
            for c in cc:read(s,c["anchor"])
            section={"source_path":r["source_path"],"source_blob":sb,"source_sha256":sh,"prior_v93_root_id":r["id"],
                     "root_state":r["root_state"],"commencement_cues":cc}
        row=finish({"folder":folder,"metadata_path":path,"metadata_blob":source[1] if source else None,
                    "metadata_sha256":source[2] if source else None,"metadata":m,"commencement_source":section,
                    "principal_file_count":len(rs),"cue_ids":qgroups[folder],
                    "edition_basis_not_initial_commencement_proof":m["basis"] in EDITION_BASES,
                    "initial_commencement_from_metadata":None,"automatic_current_law_selection":False,"legal_replay_eligible":False})
        rows.append(row)
        if x:=primary_control(folder,row,d["v128"],d["v132"]):reviews.append(x)
        src.cache.pop(path,None)
        if section:src.cache.pop(section["source_path"],None)
    require(len(rows)==668 and sum(r["principal_file_count"] for r in rows)==31457 and len(reviews)==4,"folder conservation")
    require(sum(r["commencement_source"] is not None for r in rows)==667,"section1 coverage")
    rowby={r["folder"]:r for r in rows};reviewby={r["folder"]:r for r in reviews}
    overlay=[]
    for r in base:
        q=qby[r["prior_v86_id"]];folder=q["path"].rsplit("/",1)[0];row=rowby[folder]
        overlay.append(finish({"prior_v134_overlay_id":r["id"],"prior_v86_id":r["prior_v86_id"],"disposition":r["disposition"],
              "observation_id":r["observation_id"],"commencement_gate_id":r["commencement_gate_id"],"version_evidence_id":r["version_evidence_id"],
              "metadata_provenance_id":row["id"],"metadata_review_id":reviewby[folder]["id"] if folder in reviewby else None,
              "legal_replay_eligible":False}))
    require(len(overlay)==len({r["prior_v86_id"] for r in overlay})==1283,"overlay conservation")
    require(sum(r["commencement_gate_id"] is not None for r in overlay)==22 and sum(r["version_evidence_id"] is not None for r in overlay)==30,"prior guards")
    basis_counts=Counter(r["metadata"]["basis"] for r in rows)
    cue_basis=Counter()
    for r in rows:cue_basis[r["metadata"]["basis"]]+=len(r["cue_ids"])
    require(sum(basis_counts.values())==668 and sum(cue_basis.values())==1283,"basis partition")
    counts={"principal_folders_screened":668,"principal_section_files_in_inventory":31457,"section1_files_replayed":667,
       "cue_bearing_folders":222,"metadata_basis_counts":dict(basis_counts),"cue_exposure_by_basis":dict(cue_basis),
       "edition_basis_folders":sum(basis_counts[x] for x in EDITION_BASES),"edition_basis_cue_exposure":sum(cue_basis[x] for x in EDITION_BASES),
       "internal_status_conflict_folders":sum(r["metadata"]["metadata_internal_status_conflict"] for r in rows),
       "internal_status_conflict_cue_exposure":sum(len(r["cue_ids"]) for r in rows if r["metadata"]["metadata_internal_status_conflict"]),
       "review_controls":len(reviews),"source_reviewed_date_axis_cases":sum(r["evidence"]["classification"].startswith("source_reviewed") for r in reviews),
       "prior_cues_preserved":1283,"total_bound_cues_preserved":752,"remaining_unbound_cues_preserved":531,
       "remaining_lexical_only_cues_preserved":373,"automatic_initial_commencement_assignments":0,"automatic_current_law_selections":0,
       "confirmed_legal_defects":0,"legal_replay_eligible":0}
    return counts,rows,reviews,overlay
def lean(c,rows):
    out=["set_option maxRecDepth 4096","namespace PrincipalMetadataV135V136",
         "inductive Basis where | edition | cutoff | latestAmendment | portal | publication | appointmentReference | other deriving DecidableEq",
         "inductive ProofStatus where | absent | independentlyVerified deriving DecidableEq",
         "def metadataAloneInitialProof (_ : Basis) : Bool := false",
         "theorem no_edition_as_initial : metadataAloneInitialProof Basis.edition = false := rfl",
         "theorem no_cutoff_as_initial : metadataAloneInitialProof Basis.cutoff = false := rfl",
         "theorem no_amendment_as_initial : metadataAloneInitialProof Basis.latestAmendment = false := rfl",
         "def maySelectCurrent (p : ProofStatus) (scope history : Bool) : Bool := (p == ProofStatus.independentlyVerified) && scope && history",
         "theorem no_selection_without_proof (s h : Bool) : maySelectCurrent ProofStatus.absent s h = false := rfl",
         "theorem no_selection_without_history (p : ProofStatus) (s : Bool) : maySelectCurrent p s false = false := by cases p <;> cases s <;> decide"]
    # Count partitions, not a huge reduction over thousands of individual IDs.
    keys=sorted(c["metadata_basis_counts"]);sizes=[c["metadata_basis_counts"][k] for k in keys]
    exposure=[c["cue_exposure_by_basis"].get(k,0) for k in keys]
    out+=["def folderCounts : List Nat := ["+", ".join(map(str,sizes))+"]",
          "def cueCounts : List Nat := ["+", ".join(map(str,exposure))+"]",
          "theorem folders_conserved : folderCounts.foldl Nat.add 0 = 668 := by decide",
          "theorem cues_conserved : cueCounts.foldl Nat.add 0 = 1283 := by decide",
          "theorem fixed_binding_inventory : (752 : Nat) + 531 = 1283 := by decide",
          "end PrincipalMetadataV135V136",""]
    return "\n".join(out)
class Tests(unittest.TestCase):
    def test_provenance(self):
        for text,k in [('(the day the reprint states its text is "As at").',"edition_as_at_only"),
          ("(the day up to which the reprint states it incorporates all amendments).","amendment_cutoff_only"),
          ("(the day the latest amendment the reprint incorporates, Act A1234, came into operation, as page 2 of the reprint states).","latest_amendment_commencement")]:
            self.assertEqual(basis(text),k)
    def test_internal_conflict(self):
        ls=["# Act","Name (Belum Berkuat Kuasa), reprint incorporating all amendments up to 2006-01-01",
            "In force: 2006-01-01 (the day up to which the reprint states it incorporates all amendments).","| File |"]
        m=metadata(ls);self.assertTrue(m["metadata_internal_status_conflict"])
        self.assertEqual(m["edition_date"],"2006-01-01");self.assertEqual(read(ls,m["date_anchor"]),"2006-01-01")
    def test_invalid_or_multiple(self):
        self.assertIsNone(metadata(["In force: 2025-02-30"])["claimed_date"])
        self.assertIsNone(metadata(["In force: 2025-01-01","In force: 2025-01-02"])["claimed_date"])
    def test_commencement(self):
        a="(2) This Act comes into operation on a date to be appointed by the Minister by notification in the Gazette, and the Minister may appoint different dates for different provisions of this Act."
        r=commencement([a]);self.assertEqual(len(r),1)
        self.assertTrue(r[0]["appointment_wording"] and r[0]["different_dates_wording"])
    def test_no_table_match(self):
        self.assertIsNone(metadata(["# Act","| File |","In force: 2025-01-01"])["claimed_date"])
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    names=("v86","v93","v128","v132","v134")
    for k in names+("output","lean"):p.add_argument("--"+k,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.output,a.lean,*[getattr(a,k) for k in names])),"inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw={k:getattr(a,k).read_bytes() for k in names};d={k:json.loads(v) for k,v in raw.items()}
    for k,v in d.items():require(v["version"]=="v0."+k[1:] and v["corpus_revision"]==PIN and v["research_revision"]==rev,"revision "+k)
    for k in ("v86","v93","v132"):require(d["v134"]["input_hashes"][k]==sha256(raw[k]),"v134 chain")
    c,rows,reviews,overlay=run(src,d);proof=lean(c,rows)
    report={"version":"v0.136","research_revision":rev,"corpus_revision":PIN,"input_hashes":{k:sha256(v) for k,v in raw.items()},
            "counts":c,"principal_metadata_records":rows,"review_cases":reviews,"cue_overlay":overlay,
            "lean_sha256":sha256(proof.encode()),"limits":"Census of literal rationale and exposure, not a count of legal errors. External source images manually reviewed. No current-law, commencement, or penalty assignment."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(proof)
    print(json.dumps({"counts":c,"report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
