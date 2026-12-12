#!/usr/bin/env python3
"""v151–152: conservative physical label recovery, reviewed clause replay.

All hypotheses are on pinned physical coordinates. An unreviewed candidate
sequence is not a recovered legal parent inventory. Even reviewed source
scope is a textual observation, not a current-law or sentencing decision.
"""
from __future__ import annotations
import argparse,json,re,unittest
from collections import Counter
from pathlib import Path
from reference_spans import ROOT,PIN,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id
from root_replay_v109_v110 import read
from actor_duty_versioned_v117_v118 import at,whole
from nested_actor_tiers_v113_v114 import iter_anchors
from notice_annotated_sanctions_v121_v122 import W,value
from wrapped_reference_replay_v143_v144 import View
from physical_label_census_v147_v148 import scan

# Exact reference-tail grammar. An earlier label and a complete sequential
# remainder are also necessary. This is a hypothesis filter, not a proof
# of legislative intent or of a unique semantic parse.
LABEL=r"\([1-9]\d*[A-Z]*\)"
INCOMPLETE=re.compile(r"\bsubsections?(?:[ \t]+"+LABEL+r"(?:,[ \t]*"+LABEL+r"|[ \t]+(?:and|or)[ \t]+"+LABEL+r")*(?:,|[ \t]+(?:and|or)))?$",re.I)
REF=re.compile(r"\(([1-9]\d*)\)")
P415="acts/1965/415-statistics/s-003.md"
P171="acts/1976/171-local-government/s-034.md"
P641="acts/2005/641-chemical-weapons-convention/s-035.md"
P671="acts/2007/671-capital-markets-and-services/s-298.md"
P758="acts/2013/758-financial-services/s-134.md"
P388="acts/2016/777-companies/s-388.md"
# blob, previous line, continuation line, literal continuation, label.
# All six files were independently inspected at the immutable corpus pin.
WRAPS={
 P415:("bec4cb2d9b1e547382c7fe97a461099c803a7f5e",9,11,"(3) before the said officer commences to perform his duty under this Act.","3"),
 P171:("a1225df9872be4628ae70948d2c91ea8e9643c52",23,25,"(7) shall not be capable of being appointed a Councillor for any local authority.","7"),
 P671:("4695bcef5fdd1aa3c5b584343ce32b6dfaf717d5",19,21,"(3) or (4) commits an offence.","3"),
 P758:("f5775d0957e399e4eab95409434bf3ccbbcc50a6",23,25,"(6) commits an offence and shall, on conviction, be liable to imprisonment for a term not exceeding five years or to a fine not exceeding ten million ringgit or to both.","6"),
 P388:("c986be09d73a1a73a5a4cca6ac96166a2bad9669",19,21,"(2) to the receiver or receiver and manager shall be, subject to subsection (4) include references to his successor and to any continuing receiver or receiver and manager.","2"),
}
# parent, frozen cue line, trigger (without the declaration), ordered targets,
# exact declaration, numeric form, expected (fine ceiling, custody months).
F={
 P415:("3",7,"Any officer who contravenes subsection (2)",["2"]," shall on conviction be liable to ","custody_first",(5000,24)),
 P171:("6",19,"If any Councillor fails to comply with subsection (1)",["1"],", he shall be guilty of an offence and shall be liable on conviction to ","forfeiture",(5000,12)),
 P641:("4",21,"Any person who contravenes subsection (1), (2) or (3)",["1","2","3"]," commits an offence and shall on conviction be liable to ","fine_first",(100000,60)),
 P671:("5",19,"A management company who contravenes subsection (1), (2), (3) or (4)",["1","2","3","4"]," commits an offence.","bare",None),
 P758:("7",23,"Any person who fails to comply with conditions imposed by the Bank pursuant to subsection (2) or (3) or contravenes subsection (4) or (6)",["2","3","4","6"]," commits an offence and shall, on conviction, be liable to ","custody_first",(10000000,60)),
}
FINE=r"a fine not exceeding (?P<fine>"+W+r") ringgit"
CUST=r"imprisonment for a term not exceeding (?P<custody>"+W+r") (?P<unit>years?|months?)"
CUST_ALT=r"a term of imprisonment not exceeding (?P<custody>"+W+r") (?P<unit>years?|months?)"
CUST_FIRST=re.compile(CUST+r" or to "+FINE+r" or to both\.")
FINE_FIRST=re.compile(FINE+r" or to "+CUST+r" or to both\.")
FORFEITURE=" and in addition the Court shall make an order of forfeiture in respect of any profit which have accrued or may accrue to him as a result of such interest."
FORFEITURE_RX=re.compile(FINE+r" or to "+CUST_ALT+r" or to both(?P<forfeiture>"+re.escape(FORFEITURE)+r")")
RX={"custody_first":CUST_FIRST,"fine_first":FINE_FIRST,"forfeiture":FORFEITURE_RX}
def finish(r):r["id"]=exact_id(r);return r
def pinned(src,r):
    require(r["id"]==exact_id(r),"prior record identity")
    ls,b,h=src.get(r["source_path"])
    require(b==r["source_blob"] and h==r["source_sha256"],"source pin "+r["source_path"])
    return ls,b,h
def sequential(ls,a,allow_no_separator=False):
    """Return a strict candidate inventory or a fail-closed reason.

    Only explicitly referenced repeated labels may be excluded. Do not infer
    a missing label from a numeric gap, a suffix, or a different edition.
    """
    ms=a["markers"];ds={x["duplicate_marker_anchor"]["line"]:x for x in a["duplicates"]}
    if not ms or not ms[0]["at_root"] or ms[0]["label"]!="1":return None,"initial_label_unresolved"
    if any(not m["label"].isdigit() for m in ms):return None,"suffix_or_mixed_labels"
    if not allow_no_separator and any(not m["separator"] for m in ms):return None,"separator_unresolved"
    if not ds and not allow_no_separator:return None,"no_duplicate_hypothesis"
    keep={};excluded=[]
    for m in ms:
        label=m["label"];line=m["physical_line"]
        require(read(ls,m["label_anchor"])==label,"marker literal")
        if line in ds:
            x=ds[line];prev=x["preceding_line_anchor"]
            if (label not in keep or len(x["earlier_label_anchors"])!=1
                or keep[label]!=x["earlier_label_anchors"][0] or not x["lexical_continuation_candidate"] or prev is None):
                return None,"duplicate_not_unique_reference_candidate"
            if prev["line"]<=keep[label]["line"] or prev["line"]>=line:return None,"reference_order_unresolved"
            if any(s.strip() for s in ls[prev["line"]:line-1]):return None,"nonadjacent_reference_continuation"
            if not INCOMPLETE.search(read(ls,prev)):return None,"reference_tail_outside_strict_grammar"
            excluded.append({"label":label,"continuation_marker_anchor":m["marker_anchor"],
               "continuation_line_anchor":m["source_line_anchor"],"preceding_line_anchor":prev,
               "earlier_parent_label_anchor":keep[label]})
            continue
        if label in keep or int(label)!=len(keep)+1:return None,"nonconsecutive_remaining_labels"
        keep[label]=m["label_anchor"]
    if len(excluded)!=len(ds):return None,"duplicate_inventory_unresolved"
    return {"parent_label_anchors":keep,"excluded_reference_candidates":excluded},"strict_sequential_candidate"
def scope(src,r,v144_by,edition,quarantined):
    ls,b,h=pinned(src,r)
    a=scan(ls,r["section"],r["root_anchor"]["line"]-1)
    require(a is not None and all(a[k]==r[k] for k in ("markers","duplicates","flags","raw_numbered_shape")),"v148 physical replay")
    p=r["source_path"];prior=v144_by.get(p)
    recovered=None;reason=None;state=None
    if r["prior_v93_root_id"] in quarantined:
        state="identity_quarantined"
    elif p in edition:
        state="published_edition_difference_unresolved"
    else:
        recovered,reason=sequential(ls,a,p==P641)
        if prior is not None:
            require(recovered is not None and list(recovered["parent_label_anchors"].values())==prior["parent_label_anchors"],"v144 independent recovery "+p)
            require([x["continuation_line_anchor"]["line"] for x in recovered["excluded_reference_candidates"]]==[x["continuation_anchor"]["line"] for x in prior["continuations"]],"v144 continuation conservation")
            state="prior_validated_textual_scope"
        elif p in WRAPS:
            blob,i,j,literal,lab=WRAPS[p]
            require(b==blob and ls[j-1]==literal and recovered is not None,"reviewed exact wrap "+p)
            xs=recovered["excluded_reference_candidates"]
            require(len(xs)==1 and xs[0]["label"]==lab and xs[0]["preceding_line_anchor"]["line"]==i and xs[0]["continuation_line_anchor"]["line"]==j,"reviewed wrap location")
            state="new_reviewed_textual_scope"
        elif p==P641:
            require(b=="5bebfc303389fed4d12851fed2b56d957cdaec81" and recovered is not None and list(recovered["parent_label_anchors"])==["1","2","3","4"],"no-space scope")
            m=[m for m in a["markers"] if not m["separator"]]
            require(len(m)==1 and m[0]["physical_line"]==19 and m[0]["label"]=="3" and ls[18].startswith("(3)The person"),"no-space control")
            state="new_reviewed_textual_scope"
        elif recovered is not None:
            state="unreviewed_strict_sequence_hypothesis"
        else:
            state="unresolved_physical_shape"
    row=finish({"source_path":p,"source_blob":b,"source_sha256":h,"prior_v148_record_id":r["id"],"prior_v93_root_id":r["prior_v93_root_id"],
      "associated_frozen_cue_ids":r["associated_frozen_cue_ids"],"classification":state,"unresolved_reason":reason if recovered is None else None,
      "sequence_hypothesis":recovered,"prior_validated_scope_id":prior["id"] if prior else None,
      "prior_edition_review_id":edition[p]["id"] if p in edition else None,
      "scope_usable_for_reviewed_textual_replay_only":state in ("prior_validated_textual_scope","new_reviewed_textual_scope"),
      "automatic_source_label_repair":False,"legal_replay_eligible":False,"confirmed_statutory_defect":False})
    if recovered:
        for x in iter_anchors(recovered):read(ls,x)
    return row
def clause_view(ls,inv,parent):
    a=inv[parent];i=a["line"]-1;z=a["span"]["codepoints"][1]
    require(ls[i][z:z+2]==") ","sanction parent separator")
    stop=min([v["line"]-1 for v in inv.values() if v["line"]>i+1]+[len(ls)])
    extra=[j for j in range(i+1,stop) if ls[j].strip()]
    return View(ls,[(i,z+2)]+[(j,0) for j in extra])
def review_clause(src,scope_row,r,q,profile):
    p=r["source_path"];parent,n,prefix,labels,decl,form,expected=F[p]
    ls,b,h=pinned(src,scope_row)
    require(scope_row["classification"]=="new_reviewed_textual_scope","reviewed scope")
    inv=scope_row["sequence_hypothesis"]["parent_label_anchors"]
    require(q["cue_anchor"]["line"]==n==inv[parent]["line"] and q["path"]==p and q["blob"]==b==profile["source_blob"],"frozen cue pin")
    read(ls,q["cue_anchor"]);read(ls,q["target_anchor"])
    pr=profile["profile"];require(sha256("\n".join(ls[j-1] for j in pr["context_lines"]).encode())==pr["context_sha256"],"profile hash")
    v=clause_view(ls,inv,parent);t=v.text
    require(t.startswith(prefix+decl),"closed trigger "+p)
    refs=[]
    for m in REF.finditer(prefix):
        lab=m[1];require(lab in inv,"target label")
        role="delegated_condition_reference" if p==P758 and lab in ("2","3") else "direct_literal_reference"
        refs.append({"subsection":lab,"source_reference_anchor":v.anchor(m.span()),"target_label_anchor":inv[lab],
                     "reference_role":role,"instantiated_duty":"unresolved"})
    require([x["subsection"] for x in refs]==labels and len(refs)==len(set(labels)),"target inventory")
    require(sum(x["source_reference_anchor"]==q["target_anchor"] and x["subsection"]==q["target"]["subsection"] for x in refs)==1 and q["target"]["section"]==q["source_section"],"frozen target")
    tier=None;consequence=None;extra=[]
    if form=="bare":
        require(t==prefix+decl,"bare declaration closure")
    else:
        m=RX[form].fullmatch(t,len(prefix+decl));require(m is not None,"closed penalty grammar "+p)
        fine=value(m["fine"]);cu=value(m["custody"]);unit=m["unit"]
        require(cu is not None and unit.endswith("s")== (cu!=1),"custody amount")
        months=cu*(12 if unit.startswith("year") else 1)
        require((fine,months)==expected,"independent numeric fixture "+p)
        end=m.start("forfeiture") if form=="forfeiture" else m.end()
        tier={"fine_upper_ringgit":fine,"custody_upper_months":months,"choice":"fine_or_custody_or_both",
             "fine_anchor":v.anchor(m.span("fine")),"custody_anchor":v.anchor(m.span("custody")),
             "custody_unit_anchor":v.anchor(m.span("unit")),"penalty_anchor_parts":v.parts((m.start(),end))}
        if form=="forfeiture":
            consequence={"kind":"additional_court_forfeiture_order","source_anchor_parts":v.parts(m.span("forfeiture")),
                "automatic_amount_assignment":False}
            require(ls[20]=="(7) Any Councillor convicted of an offence under this section shall thereupon become disqualified from continuing to be a Councillor.","separate disqualification")
            extra=[{"kind":"separate_subsection_disqualification","source_anchor":whole(ls,20),"parent_label_anchor":inv["7"],"automatic_assignment":False}]
    o={"source_parent_label_anchor":inv[parent],"trigger_anchor_parts":v.parts((0,len(prefix))),
       "declaration_anchor_parts":v.parts((len(prefix),len(prefix+decl))),
       "physical_clause_parts":[whole(ls,i) for _,_,i,_ in v.segments],
       "references":refs,"numeric_sanction":tier,"additional_consequence":consequence,"separate_subsection_consequences":extra,
       "legal_effect":"unresolved","automatic_penalty_assignment":False,"confirmed_statutory_defect":False}
    for a in iter_anchors(o):read(ls,a)
    return o
def continuing_review(src,s,prior):
    require(prior["id"]==exact_id(prior) and prior["source_path"]==P388,"v120 identity")
    ls,b,h=pinned(src,s);require(b==prior["source_blob"] and h==prior["source_sha256"],"v120 source")
    require(s["classification"]=="new_reviewed_textual_scope","s388 scope")
    inv=s["sequence_hypothesis"]["parent_label_anchors"];v=clause_view(ls,inv,"5")
    o=prior["observation"]
    require(o["disposition"]=="daily_rate_observed_scope_unresolved" and o["rate_kind"]=="ceiling" and o["daily_rate_ringgit"]==500 and o["after_conviction_explicit"],"v120 observation")
    for a in iter_anchors(o):read(ls,a)
    prefix="The receiver or receiver and manager who contravene this section"
    require(v.text==prefix+" commits an offence, and in the case of a continuing offence, to a further fine not exceeding five hundred ringgit for each day during which the offence continues after conviction.","whole-section continuing clause")
    require(read(ls,o["amount_anchor"])=="five hundred" and value(read(ls,o["amount_anchor"]))==500,"amount")
    j=prefix.index("this section")
    return finish({"source_path":P388,"source_blob":b,"source_sha256":h,"prior_v120_observation_id":prior["id"],
       "reviewed_scope_id":s["id"],"source_parent_label_anchor":inv["5"],
       "whole_section_reference_anchor":v.anchor((j,j+len("this section"))),"source_clause_anchor_parts":v.parts((0,len(v.text))),
       "daily_rate_ringgit":500,"rate_kind":"ceiling","after_conviction_explicit":True,
       "daily_rate_anchor":o["daily_rate_anchor"],"base_penalty_in_clause":"not_stated_in_closed_clause",
       "base_penalty_in_applicable_law":"unknown","fallback_status":prior["fallback_status"],
       "automatic_fallback_assignment":False,"legal_replay_eligible":False})
def run(src,d):
    v144,v146,v148,v150=(d[k] for k in ("v144","v146","v148","v150"))
    require(v150["counts"]["raw_textual_bound_cues_preserved"]==773 and v150["counts"]["raw_lexical_only_cues_preserved"]==339,"v150 baseline")
    require(v148["counts"]["files_with_label_shape_candidates"]==359,"v148 inventory")
    candidates=v148["physical_label_candidates"]
    require(len(candidates)==len({r["source_path"] for r in candidates})==359,"physical census")
    prior={r["source_path"]:r for r in v144["physical_scope_records"] if r["continuations"]}
    require(len(prior)==5 and all(r["id"]==exact_id(r) for r in prior.values()),"v144 scope controls")
    edition={r["source_path"]:r for r in v146["edition_label_differences"]}
    old=v146["source_identity_quarantine"];new=v150["second_namespace_quarantine"]
    require(old["id"]==exact_id(old) and new["id"]==exact_id(new),"quarantine identity")
    quarantine=set(old["affected_principal_root_ids"])|set(new["affected_root_ids"])
    require(len(quarantine)==163,"quarantine roots")
    base=v144["cue_overlay"];by={r["prior_v86_id"]:r for r in base}
    a148={r["prior_v86_id"]:r for r in v148["cue_label_links"]}
    a150={r["prior_v86_id"]:r for r in v150["cue_duplicate_links"]}
    a146={r["prior_v86_id"]:r for r in v146["cue_identity_links"]}
    cues={r["id"]:r for r in d["v86"]["cue_ledger"]}
    require(len(base)==len(by)==len(a148)==len(a150)==len(a146)==len(cues)==1283 and set(by)==set(cues)==set(a148)==set(a150)==set(a146),"fixed cue identity")
    for k,r in by.items():
        x,y,z=a146[k],a148[k],a150[k]
        require(all(t["id"]==exact_id(t) and not t["legal_replay_eligible"] for t in (r,x,y,z)),"prior link integrity")
        require(x["prior_v144_overlay_id"]==r["id"] and y["prior_v144_overlay_id"]==r["id"] and y["prior_v146_identity_link_id"]==x["id"] and z["prior_v148_cue_label_link_id"]==y["id"],"prior link chain")
        require(x["source_identity_quarantine_id"]==y["source_identity_quarantine_id"]==z["source_identity_quarantine_id"],"prior quarantine lineage")
    scopes=[scope(src,r,prior,edition,quarantine) for r in candidates]
    sb={r["source_path"]:r for r in scopes};cb={r["source_path"]:r for r in candidates}
    count=Counter(r["classification"] for r in scopes)
    require(count["prior_validated_textual_scope"]==5 and count["new_reviewed_textual_scope"]==6 and set(WRAPS)|{P641}=={p for p,r in sb.items() if r["classification"]=="new_reviewed_textual_scope"},"reviewed scope controls")
    profiles={r["prior_v86_id"]:r for r in d["v112"]["residual_reviews"]};out=[]
    for p in F:
        r=cb[p];s=sb[p];ks=r["associated_frozen_cue_ids"]
        require(len(ks)==1,"fixture cue cardinality")
        k=ks[0];q=cues[k];pr=profiles[k]
        require(q["id"]==exact_id(q) and pr["id"]==exact_id(pr) and by[k]["disposition"]=="deferred_lexical_profile" and pr["prior_deferred_reason"]=="root_scope_deferred","fixture lineage")
        obs=review_clause(src,s,r,q,pr)
        out.append(finish({"source_path":p,"source_blob":s["source_blob"],"source_sha256":s["source_sha256"],"prior_v86_id":k,
          "prior_v112_review_id":pr["id"],"prior_v144_overlay_id":by[k]["id"],"reviewed_scope_id":s["id"],
          "disposition":"scope_recovered_explicit" if obs["numeric_sanction"] else "scope_recovered_bare",
          "observation":obs,"legal_replay_eligible":False}))
    require(Counter(r["disposition"] for r in out)=={"scope_recovered_explicit":4,"scope_recovered_bare":1},"new bindings")
    s388=continuing_review(src,sb[P388],next(r for r in d["v120"]["continuing_only_occurrences"] if r["source_path"]==P388))
    chosen={r["prior_v86_id"]:r for r in out};overlay=[]
    for r in base:
        k=r["prior_v86_id"];x=chosen.get(k);q=cues[k];s=sb.get(q["path"])
        overlay.append(finish({"prior_v144_overlay_id":r["id"],"prior_v150_duplicate_link_id":a150[k]["id"],"prior_v86_id":k,
          "disposition":x["disposition"] if x else r["disposition"],"observation_id":x["id"] if x else r["observation_id"],
          "scope_recovery_id":s["id"] if s else None,
          "source_identity_quarantine_id":a150[k]["source_identity_quarantine_id"],
          "edition_label_review_id":a146[k]["edition_label_review_id"],"identity_census_id":a146[k]["identity_census_id"],
          "commencement_gate_id":r["commencement_gate_id"],"version_evidence_id":r["version_evidence_id"],
          "metadata_provenance_id":r["metadata_provenance_id"],"metadata_review_id":r["metadata_review_id"],
          "status_conflict_review_id":r["status_conflict_review_id"],"legal_replay_eligible":False}))
    require(len(overlay)==len({r["prior_v86_id"] for r in overlay})==1283,"overlay conservation")
    require(sum(r["source_identity_quarantine_id"] is not None for r in overlay)==5 and sum(r["status_conflict_review_id"] is not None for r in overlay)==60,"identity/status guards")
    require(sum(r["commencement_gate_id"] is not None for r in overlay)==22 and sum(r["version_evidence_id"] is not None for r in overlay)==30,"previous version guards")
    require(sum(r["disposition"]=="deferred_lexical_profile" for r in overlay)==334,"residual conservation")
    c={"physical_label_candidate_files_replayed":len(scopes),"scope_classifications":dict(count),
       "prior_reviewed_scope_files_replayed":5,"new_reviewed_scope_files":6,
       "unreviewed_strict_sequence_hypotheses":count["unreviewed_strict_sequence_hypothesis"],
       "new_reviewed_frozen_cues":5,"new_bound_cues":4,"new_bare_declarations":1,
       "new_source_reference_occurrences":sum(len(r["observation"]["references"]) for r in out),
       "additional_forfeiture_observations":1,"separate_disqualification_observations":1,
       "separate_v120_continuing_scope_reviews":1,"v120_base_penalty_assignments":0,
       "original_cues_preserved":1283,"raw_textual_bound_cues":777,"raw_unbound_cues":506,"remaining_lexical_only_cues":334,
       "raw_bound_cues_outside_identity_quarantines":775,"identity_quarantined_root_records_preserved":163,
       "identity_quarantined_cues_preserved":5,"automatic_parent_repairs":0,"automatic_penalty_assignments":0,
       "confirmed_statutory_defects":0,"legal_replay_eligible":0}
    return c,scopes,out,s388,overlay
def lean(c,rows):
    state_counts=list(c["scope_classifications"].values())
    states=["Observation.explicitCap" if r["observation"]["numeric_sanction"] else "Observation.bare" for r in rows]
    return "\n".join(["namespace ScopeRecoveryV151V152",
      "inductive ScopeEvidence where | unreviewed | sourceReviewed | identityQuarantined | editionUnresolved deriving DecidableEq",
      "def textualScope (s : ScopeEvidence) : Bool := s == ScopeEvidence.sourceReviewed",
      "theorem unreviewed_not_recovered : textualScope ScopeEvidence.unreviewed = false := by decide",
      "theorem identity_not_recovered : textualScope ScopeEvidence.identityQuarantined = false := by decide",
      "theorem edition_not_repaired : textualScope ScopeEvidence.editionUnresolved = false := by decide",
      "inductive Observation where | explicitCap | bare | continuingOnly deriving DecidableEq",
      "def hasFixedBase (o : Observation) : Bool := o == Observation.explicitCap",
      "theorem continuing_does_not_assign_base : hasFixedBase Observation.continuingOnly = false := by decide",
      "theorem bare_does_not_assign_base : hasFixedBase Observation.bare = false := by decide",
      "def legalReplayEligible (_ : ScopeEvidence) : Bool := false",
      "theorem no_legal_replay (s : ScopeEvidence) : legalReplayEligible s = false := rfl",
      "def scopeCounts : List Nat := ["+", ".join(map(str,state_counts))+"]",
      "theorem scope_partition : scopeCounts.foldl Nat.add 0 = 359 := by decide",
      "def reviewed : List Observation := ["+", ".join(states)+"]",
      "theorem five_reviewed : reviewed.length = 5 := by decide",
      "theorem four_fixed : (reviewed.filter hasFixedBase).length = 4 := by decide",
      "theorem raw_inventory : (777 : Nat) + 506 = 1283 := by decide",
      "theorem quarantine_partition : (775 : Nat) + 2 = 777 := by decide",
      "end ScopeRecoveryV151V152",""])
class Tests(unittest.TestCase):
    def test_strict_wrap(self):
        ls=["3. (1) First.","(2) Under subsection","(1) a provision applies.","(3) Last."]
        x,k=sequential(ls,scan(ls,"3",0))
        self.assertEqual(k,"strict_sequential_candidate");self.assertEqual(list(x["parent_label_anchors"]),["1","2","3"])
    def test_repeat_not_reference(self):
        ls=["3. (1) First.","(2) Second.","(1) Another parent."]
        self.assertIsNone(sequential(ls,scan(ls,"3",0))[0])
    def test_gap(self):
        ls=["3. (1) First.","(3) Under subsection","(1) a provision applies."]
        self.assertIsNone(sequential(ls,scan(ls,"3",0))[0])
    def test_ambiguous_repeat(self):
        ls=["3. (1) First.","(2) Under subsection","(1) a provision applies.","(3) Under subsection","(1) another provision applies."]
        self.assertIsNone(sequential(ls,scan(ls,"3",0))[0])
    def test_no_space(self):
        ls=["3. (1) First.","(2)Second.","(3) Last."]
        a=scan(ls,"3",0);self.assertIsNone(sequential(ls,a)[0]);self.assertIsNotNone(sequential(ls,a,True)[0])
    def test_predicate_tail(self):
        for s in ("under subsection","subsections (1) and","subsection (1), (2),","subsection (4) or"):
            self.assertIsNotNone(INCOMPLETE.search(s))
        for s in ("paragraph (2) or","subsection (1).","subsection (1) or (2)"):
            self.assertIsNone(INCOMPLETE.search(s))
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    names=("v86","v112","v120","v144","v146","v148","v150")
    for k in names+("output","lean"):p.add_argument("--"+k,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.output,a.lean,*[getattr(a,k) for k in names])),"inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw={k:getattr(a,k).read_bytes() for k in names};d={k:json.loads(v) for k,v in raw.items()}
    for k,v in d.items():require(v["version"]=="v0."+k[1:] and v["corpus_revision"]==PIN and v["research_revision"]==rev,"revision "+k)
    for k in ("v86","v146","v148"):require(d["v150"]["input_hashes"][k]==sha256(raw[k]),"v150 chain")
    for k in ("v86","v120","v144","v146"):require(d["v148"]["input_hashes"][k]==sha256(raw[k]),"v148 chain")
    require(d["v144"]["input_hashes"]["v112"]==sha256(raw["v112"]),"v144 profile chain")
    c,scopes,rows,s388,ov=run(src,d);proof=lean(c,rows)
    report={"version":"v0.152","research_revision":rev,"corpus_revision":PIN,"input_hashes":{k:sha256(v) for k,v in raw.items()},
      "counts":c,"scope_records":scopes,"observations":rows,"separate_continuing_scope_review":s388,"cue_overlay":ov,
      "lean_sha256":sha256(proof.encode()),"limits":"Strict physical hypotheses remain unreviewed except explicit pinned controls. Source-text replay only, not legal applicability or source repair."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(proof)
    print(json.dumps({"counts":c,"report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
