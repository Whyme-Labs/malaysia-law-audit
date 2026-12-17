#!/usr/bin/env python3
"""v100: source-qualified address registry and bounded targeted reference census.

An address observation is not proof of legal applicability, or an automatic
resolution of an ambiguous reference. Source evidence levels remain explicit.
"""
from __future__ import annotations
import argparse,json,re,unittest
from collections import Counter,defaultdict
from pathlib import Path
from reference_spans import ROOT,PIN,canonical,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id
from gap_penalty_replay_v84_v85 import restored,normal_address,fine_value
from direct_offence_coverage_v86 import make_anchor
from marker_closure_v98_v99 import LAB,TAX

LLP="acts/2012/743-limited-liability-partnerships/s-027.md"
LLP_IMAGE="https://www.investmalaysia.gov.my/media/d2ch4fmz/limited-liability-partnerships-act-2012.pdf"
TOKEN=r"\d+[A-Za-z]*(?:\([A-Za-z0-9]+\))*"
SEP=r"(?:\s*,\s*(?:(?:and|or)\s+)?|\s+(?:and|or)\s+)"
REF=re.compile(r"\b(?P<kind>sections?|subsections?)\s+(?P<addresses>"+TOKEN+r"(?:"+SEP+TOKEN+r")*)(?![\w(])",re.I)
ATOM=re.compile(TOKEN)
PART=re.compile(r"^\s+in\s+Part\s+(IXA|IX)\b",re.I)
EXTERNAL=re.compile(r"^\s+(?:of\s+(?!this\s+Act\b)|under\s+Act\s+)",re.I)
INTERNAL=re.compile(r"^\s+of\s+this\s+Act\b",re.I)
RANGE=re.compile(r"^\s*(?:to\b|[–—-]\s*\d)",re.I)
OPEN_LIST=re.compile(r"^\s*(?:,|\band\b|\bor\b)\s*(?:\(|sections?\b|subsections?\b|\d)",re.I)
BRACKET=re.compile(r"^\s*\[\s*(?:Sections?|Subsections?)\b.*\]\s*$",re.I)

def folder(p):return p.rsplit("/",1)[0]
def finish(r):r["id"]=exact_id(r);return r

def upgrade_llp(src,v86,v96):
    old=v96["penalty_scope_lead"]
    require(old["id"]==exact_id(old) and old["disposition"]=="quarantine_retained_pending_page_image_review","LLP scope lineage")
    r=next(x for x in v96["indexed_text_virtual_sections"] if x["source_path"]==LLP and x["section"]=="28")
    require(r["id"]==exact_id(r)==old["virtual_section_id"],"LLP virtual identity")
    cue=next(q for q in v86["cue_ledger"] if q["id"]==old["prior_v86_id"])
    ls,blob,_=src.get(LLP)
    require(blob==old["source_blob"]==r["source_blob"]==cue["blob"]=="a8b4990b0875ff462f4a4560b4c9199d58b6453f","LLP source pin")
    require(restored(ls,cue["target_anchor"])=="(1)" and cue["target_anchor"]["line"]==41,"target span drift")
    require(old["source_address"]=={"section":"28","subsection":"2"} and old["target"]=={"section":"28","subsection":"1"},"scope drift")
    require(old["old_file_scope_target"]=={"section":"27","subsection":"1"},"prior scope drift")
    require(r["observed_parent_labels"]==["1","2"],"subsection inventory")
    for a in old["source_parts"]:restored(ls,a)
    amounts=old["amount_parts"]
    # Numeric checks are independent of the source-image observation.
    def val(k):return fine_value(" ".join(restored(ls,a) for a in amounts[k]))
    upper=val("upper" if "upper" in amounts else "cap")
    require(upper==250000 and val("term")==3 and " ".join(restored(ls,a) for a in amounts["unit"]).lower()=="years","penalty amount drift")
    require(old["fine_upper_ringgit"]==250000 and old["imprisonment_max_months"]==36,"prior amounts")
    return finish({"prior_scope_lead_id":old["id"],"prior_v86_id":cue["id"],"virtual_section_id":r["id"],
        "source_path":LLP,"source_blob":blob,"source_address":old["source_address"],"target":old["target"],
        "fine_upper_ringgit":250000,"imprisonment_max_months":36,"sanction_form":old["sanction_form"],
        "source_parts":old["source_parts"],"amount_parts":amounts,
        "source_review":{"url":LLP_IMAGE,"edition":"2022-08-01","pdf_page":30,"verification":"page_image_reviewed_updated_text",
            "footnote_observation":"Companies Act 1965 repealed by Companies Act 2016, effective 2017-01-31, as stated in printed footnote; no interpretation of surviving reference"},
        "disposition":"image_reviewed_virtual_reference","legal_effect":"unresolved","legal_replay_eligible":False})

def registry(v94,v96,v97,v99,upgrade):
    entries=[]
    for release,rows in (("v0.94",v94["virtual_sections"]),("v0.96",v96["indexed_text_virtual_sections"]),("v0.99",v99["indexed_virtual_sections"])):
        for r in rows:
            if release=="v0.94":
                if r["section"]=="13B":continue
                qualification="page_image_reviewed"
            else:
                if r["address_kind"]!="embedded_address_no_dedicated_path":continue
                qualification=r["source_qualification"]
            if r["id"]==upgrade["virtual_section_id"]:qualification="page_image_reviewed_updated_text"
            entries.append(finish({"folder":folder(r["source_path"]),"number":r["section"],
                "namespace":"embedded_section","record_id":r["id"],"source_path":r["source_path"],"source_blob":r["source_blob"],
                "qualification":qualification,"release":release,"legal_replay_eligible":False}))
    require(len(entries)==19 and len({(r["folder"],r["number"]) for r in entries})==19,"embedded address conservation")
    for r in v97["records"]:
        entries.append(finish({"folder":folder(TAX),"number":"56A","namespace":"part_qualified_section","part":r["address"]["part"],
            "record_id":r["id"],"source_path":r["source_path"],"source_blob":r["source_blob"],
            "qualification":"prior_v97_source_review","release":"v0.97","legal_replay_eligible":False}))
    # A1741 notes are distinct from principal Act 445 s28. A note is
    # never made an ordinary principal section just because its numeral matches.
    entries.append(finish({"folder":folder(LAB),"number":"28","namespace":"principal_section","record_id":None,
        "source_path":LAB,"source_blob":"a4b54eb6174ea4235ef3c6fc0949d069245bf347",
        "qualification":"pinned_principal_root","release":"v0.99","legal_replay_eligible":False}))
    for r in v99["appended_transition_comparisons"]:
        entries.append(finish({"folder":folder(LAB),"number":r["origin_section"],"namespace":"amending_act_note","origin_act":"A1741",
            "record_id":r["id"],"source_path":LAB,"source_blob":r["source_blob"],
            "qualification":"exact_pinned_body_and_indexed_note","release":"v0.99","legal_replay_eligible":False}))
    require(len(entries)==24 and len({r["id"] for r in entries})==24,"registry count")
    idx=defaultdict(list)
    for r in entries:idx[(r["folder"],r["number"])].append(r)
    require(len(idx)==22 and len({r["folder"] for r in entries})==10,"registry key count")
    require(len(idx[(folder(TAX),"56A")])==len(idx[(folder(LAB),"28")])==2,"qualified collision count")
    return entries,idx

def extract_refs(line):
    out=[]
    for m in REF.finditer(line):
        end=m.end();suffix=line[end:]
        # Avoid partial alphanumeric tokens and retain lexical context.
        if end<len(line) and (line[end].isalnum() or line[end] in "_("):continue
        part=PART.match(suffix)
        scope=("explicit_part_suffix" if part else "explicit_this_act_suffix" if INTERNAL.match(suffix)
            else "external_or_other_scope_suffix" if EXTERNAL.match(suffix)
            else "range_or_unparsed_list_tail" if RANGE.match(suffix) or OPEN_LIST.match(suffix)
            else "unqualified_suffix")
        if BRACKET.fullmatch(line):scope="bracketed_schedule_or_arrangement_reference"
        for a in ATOM.finditer(m["addresses"]):
            token=a[0];root=re.match(r"\d+[A-Za-z]*",token)[0]
            out.append({"number":normal_address(root),"token":token,
                "token_span":(m.start("addresses")+a.start(),m.start("addresses")+a.end()),
                "reference_span":m.span(),"reference_kind":m["kind"].lower(),"lexical_scope":scope,
                "part_suffix":part[1].upper() if part else None,
                "suffix_span":(end,end+part.end()) if part else None})
    return out

def census(src,v93,spans,idx):
    roots=v93["file_root_inventory"]
    require(len(roots)==31457,"principal file denominator")
    folders={k[0] for k in idx};selected=[f for f in roots if folder(f["source_path"]) in folders]
    require({folder(f["source_path"]) for f in selected}==folders,"folder coverage")
    old=spans["occurrences"];require(len(old)==459 and len({r["occurrence_id"] for r in old})==459,"frozen reference denominator")
    oldmap={(r["source"],r["line"],tuple(r["token_span_codepoints"])):r["occurrence_id"] for r in old}
    embedded_keys={k for k,v in idx.items() if any(r["namespace"]=="embedded_section" for r in v)}
    joins=[r for r in old if (r["instrument"],r["target"]) in embedded_keys]
    require(len(joins)==1 and joins[0]["source"].endswith("246-private-employment-agencies/s-032.md") and joins[0]["target"]=="13D","independent frozen join")
    rows=[];counts=Counter()
    for f in selected:
        p=f["source_path"];ls,blob,digest=src.get(p)
        require(blob==f["source_blob"] and digest==f["source_sha256"],"source drift")
        for i,l in enumerate(ls[1:],1):
            for h in extract_refs(l):
                candidates=idx.get((folder(p),h["number"]))
                if not candidates:continue
                a,b=h["token_span"]
                token=make_anchor(ls,i,a,b)
                scope=h["lexical_scope"]
                if scope=="explicit_part_suffix" and (folder(p),h["number"])==(folder(TAX),"56A"):
                    # Explicit qualifier observed, but never declare legal
                    # resolution, particularly inside amendment or note text.
                    matches=[r["id"] for r in candidates if r.get("part")==h["part_suffix"]]
                    require(len(matches)==1,"Part qualifier mismatch")
                else:matches=[]
                record={"source_path":p,"source_blob":blob,"source_sha256":digest,"source_root_record_id":f["id"],
                    "source_root_state":f["root_state"],"target_number":h["number"],"token_anchor":token,
                    "reference_anchor":make_anchor(ls,i,*h["reference_span"]),
                    "reference_kind":h["reference_kind"],"lexical_scope":scope,
                    "registry_candidate_ids":[r["id"] for r in candidates],
                    "observed_part_candidate_ids":matches,
                    "prior_frozen_occurrence_id":oldmap.get((p,i+1,(a,b))),
                    "disposition":"targeted_lexical_reference_review_only","legal_replay_eligible":False}
                if h["suffix_span"]:record["part_suffix_anchor"]=make_anchor(ls,i,*h["suffix_span"])
                rows.append(finish(record));counts[scope]+=1
        src.cache.pop(p,None)
    require(len(rows)==len({r["id"] for r in rows}),"reference occurrence uniqueness")
    matched=[r for r in rows if r["prior_frozen_occurrence_id"] is not None]
    require(any(r["prior_frozen_occurrence_id"]==joins[0]["occurrence_id"] for r in matched),"known bracket reference not recovered")
    return rows,{"selected_principal_section_files":len(selected),"reference_occurrences":len(rows),
        "lexical_scope_counts":dict(counts),"frozen_occurrences_preserved":459,
        "frozen_embedded_address_joins":len(joins),"targeted_occurrences_linked_to_frozen":len(matched),
        "new_targeted_occurrences_outside_frozen":len(rows)-len(matched),
        "targeted_reference_address_counts":dict(Counter(r["source_path"].rsplit("/",1)[0]+":"+r["target_number"] for r in rows))}

def lean_text():
    return """namespace ScopedReferenceV100
inductive Scope where
  | principal
  | embedded
  | partIX
  | partIXA
  | amendingNote
  deriving DecidableEq
structure Address where
  instrument : String
  scope : Scope
  number : String
  deriving DecidableEq
theorem part_distinct : (⟨"807",.partIX,"56A"⟩ : Address) ≠ ⟨"807",.partIXA,"56A"⟩ := by decide
theorem note_distinct : (⟨"445",.principal,"28"⟩ : Address) ≠ ⟨"A1741",.amendingNote,"28"⟩ := by decide
theorem corrected_llp_scope : (⟨"743",.principal,"27"⟩ : Address) ≠ ⟨"743",.embedded,"28"⟩ := by decide
theorem registry_count : (19 : Nat) + 2 + 1 + 2 = 24 := by decide
theorem cue_count : (435 : Nat) + 1 + 847 = 1283 := by decide
end ScopedReferenceV100
"""

class Tests(unittest.TestCase):
    def test_list(self):
        r=extract_refs("under sections 8, 9a, 13d and 14 of this Act")
        self.assertEqual([q["number"] for q in r],["8","9A","13D","14"])
        self.assertTrue(all(q["lexical_scope"]=="explicit_this_act_suffix" for q in r))
    def test_bracket(self):
        self.assertEqual(extract_refs("[Sections 8, 13d, 28]")[1]["lexical_scope"],"bracketed_schedule_or_arrangement_reference")
    def test_scope(self):
        self.assertEqual(extract_refs("section 56a in Part IXa")[0]["part_suffix"],"IXA")
        self.assertEqual(extract_refs("subsection 13D(1) of Act 5")[0]["lexical_scope"],"external_or_other_scope_suffix")
        self.assertEqual(extract_refs("sections 16AA to 16AI")[0]["lexical_scope"],"range_or_unparsed_list_tail")
    def test_boundary(self):
        self.assertEqual(extract_refs("subsection (1)"),[])
        self.assertEqual(extract_refs("section 16AA")[0]["number"],"16AA")
        self.assertEqual(extract_refs("subsection 13D(2)(a)")[0]["token"],"13D(2)(a)")

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    for k in ("spans","v86","v93","v94","v96","v97","v99","output","lean"):p.add_argument("--"+k,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    names=("spans","v86","v93","v94","v96","v97","v99")
    require(all((a.corpus,a.output,a.lean,*[getattr(a,k) for k in names])),"missing inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw={k:getattr(a,k).read_bytes() for k in names};d={k:json.loads(v) for k,v in raw.items()}
    for k,v in d.items():require(v["corpus_revision"]==PIN and v["research_revision"]==rev,"baseline drift "+k)
    for c,pr in (("v96","spans"),("v96","v86"),("v96","v94"),("v99","v93"),("v99","v94"),("v99","v96"),("v99","v97")):
        require(d[c]["input_hashes"][pr]==sha256(raw[pr]),"input hash chain "+c)
    require(d["v99"]["counts"]["prior_bound_cues_preserved"]==435,"prior cue denominator")
    up=upgrade_llp(src,d["v86"],d["v96"])
    entries,idx=registry(d["v94"],d["v96"],d["v97"],d["v99"],up)
    rows,counts=census(src,d["v93"],d["spans"],idx)
    counts.update(embedded_addresses=19,registry_records=len(entries),registry_keys=len(idx),
        new_image_reviewed_scope_observations=1,total_bound_cues=436,remaining_unbound_cues=847,
        prior_multiline_observation_outside_v86=1,confirmed_legal_defects=0,legal_replay_eligible=0)
    lean=lean_text()
    report={"version":"v0.100","research_revision":rev,"corpus_revision":PIN,
      "input_hashes":{k:sha256(v) for k,v in raw.items()},"counts":counts,
      "llp_image_scope_upgrade":up,"address_registry":entries,"targeted_reference_census":rows,
      "lean_sha256":sha256(lean.encode()),
      "limits":"Single-line explicit section/subsection tokens in ten selected principal Act folders only. Lexical context and registry joins are review leads, not operative legal bindings. Source-image evidence does not establish current law."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(lean)
    print(json.dumps({"counts":counts,"report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
