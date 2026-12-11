#!/usr/bin/env python3
"""v103–104: bounded general-penalty catalogue and conditional dependencies.

Never infer absence of an applicable specific sanction from a local clause.
No legal replay, currentness, or actor eligibility is established here.
"""
from __future__ import annotations
import argparse,itertools,json,re,unittest
from collections import Counter,defaultdict
from pathlib import Path
from reference_spans import ROOT,PIN,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id
from gap_penalty_replay_v84_v85 import restored,normal_address
from direct_offence_coverage_v86 import make_anchor
from sanction_bounds_v89_v90 import parse_base

HEAD=re.compile(r"^#\s+Section\s+(?P<number>\d+[A-Za-z]*)(?:\.\s+|\s+)(?P<title>.*)$",re.I)
GENERAL_TITLE=re.compile(r"^(?:General penalt(?:y|ies)|Penalty for offences not otherwise provided for|Penalty where no penalty is (?:expressly )?provided|Penalty for offences for which no penalty is (?:expressly )?provided)\.?$",re.I)
NO_PENALTY=re.compile(r"\bno\s+(?:specific\s+)?penalt(?:y|ies)\s+(?:(?:is|are|has been|have been|was|were)\s+)?(?:expressly\s+)?(?:provided|prescribed|specified)\b",re.I)
ROOT_LINE=re.compile(r"^\s*(?P<stars>\*{0,2})(?P<number>\d+[A-Za-z]*)\.\s+(?P<body>\S.*)$")
ROOT_MARK=re.compile(r"^\s*\*{0,2}\d+[A-Za-z]*\.\s+\S")
PARENT=re.compile(r"^\s*\((?P<label>[1-9]\d*[A-Za-z]*)\)\s+")
AMBIGUOUS=re.compile(r"^\s*\[|(?:is|are)\s+(?:hereby\s+)?(?:amended|modified)\s+by\b|^\s*(?:FIRST|SECOND|THIRD)\s+SCHEDULE\s*$",re.I)
GENERAL=re.compile(
 r"(?P<actor>Any person|A person|Every person)\s+(?:who\s+(?:commits|is guilty of)|guilty of)\s+an offence\s+"
 r"(?P<scope>under this Act|against this Act)\s+for which\s+(?P<condition>no penalty (?:is|has been) expressly provided),?\s+"
 r"shall,?\s+on conviction,?\s+be liable to\s+(?P<sanction>.+)\.",re.I)
GENERAL_IF=re.compile(
 r"If\s+(?P<condition>no penalty is expressly provided)\s+for an offence\s+(?P<scope>under this Act|against this Act),\s+"
 r"(?P<actor>a person)\s+who commits such offence\s+shall,?\s+on conviction,?\s+be liable to\s+(?P<sanction>.+)\.",re.I)
ACTORS=r"Any person|A person|Every person|A licensee|Any licensee|Any body corporate|A body corporate|Any prescribed institution|A prescribed institution|Any auditor|An auditor|A registered person|Any registered person"
TARGETS=r"\([1-9]\d*[A-Za-z]*\)(?:,\s+\([1-9]\d*[A-Za-z]*\))*(?:\s+or\s+\([1-9]\d*[A-Za-z]*\))?"
BARE=re.compile(r"\((?P<parent>[1-9]\d*[A-Za-z]*)\)\s+(?P<actor>"+ACTORS+r")\s+(?:who|which|that)\s+"
 r"(?P<verb>contravenes|fails to comply with)\s+subsection\s+(?P<targets>"+TARGETS+r")\s+"
 r"(?P<declaration>commits an offence|shall be guilty of an offence|is guilty of an offence)\.",re.I)

A731="acts/2011/731-money-services-business/"
FALLBACK_CONTROLS={
 A731+"s-087.md":("9459da8236d66b9fefbe8ae600c46b895eec3e13",500000,36),
 "acts/2012/743-limited-liability-partnerships/s-086.md":("8fd2fcdb40364b63b102d329dc609a2559928ab1",50000,12),
 "acts/2018/807-service-tax/s-079.md":("0c6d1374e5ba26d5203f5b46208fe56475b09fa1",30000,24),
}
DEFER_CONTROLS={
 "acts/1953/647-animals/s-072.md":"972f701319116a2a6d0306d83a25ab319440eff9",
 "acts/1996/550-education/s-135.md":"8ea082d78f75c6072af0909fbde954c7e72f2b11",
 "acts/2010/712-competition/s-061.md":"4e7ca996795c7e1d6b8351c2b47e8ae11820570d",
}
AGC="https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/9.%20Act%20731%20-%2022.10.2015.pdf"
def folder(path):return path.rsplit("/",1)[0]
def finish(row):row["id"]=exact_id(row);return row

def parse_general(ls,section):
    # An entire standalone section only. Do not bind a partial sentence
    # from a compound actor rule, amendment payload or continuing penalty.
    if not ls:return None
    h=HEAD.match(ls[0]);body=[i for i in range(1,len(ls)) if ls[i].strip()]
    if not h or normal_address(h["number"])!=section or not GENERAL_TITLE.fullmatch(h["title"]) or len(body)!=1:return None
    i=body[0];r=ROOT_LINE.fullmatch(ls[i])
    if not r or r["stars"] or normal_address(r["number"])!=section:return None
    m=GENERAL.fullmatch(r["body"]) or GENERAL_IF.fullmatch(r["body"])
    if not m:return None
    base=parse_base(m["sanction"])
    if base is None or base["fine_interval_status"]=="inverted_literal_bounds":return None
    off=r.start("body")
    result={"actor_literal":m["actor"].lower(),"instrument_scope_literal":m["scope"].lower(),
        "condition":"no_express_penalty_provided","condition_anchor":make_anchor(ls,i,off+m.start("condition"),off+m.end("condition")),
        "scope_anchor":make_anchor(ls,i,off+m.start("scope"),off+m.end("scope")),
        "source_clause":make_anchor(ls,i,off,len(ls[i])),
        "fine_lower_ringgit":base["fine_lower_ringgit"],"fine_upper_ringgit":base["fine_upper_ringgit"],
        "imprisonment_max_months":base["imprisonment_max_months"],"literal_form":base["literal_form"],
        "amount_parts":{k:make_anchor(ls,i,off+m.start("sanction")+a,off+m.start("sanction")+b) for k,(a,b) in base["amount_ranges"].items()}}
    return result

def catalogue(src,v93):
    roots=v93["file_root_inventory"]
    require(len(roots)==31457 and len({r["source_path"] for r in roots})==31457,"file inventory drift")
    rows=[];ok=set();bad=set()
    for f in roots:
        p=f["source_path"];ls,b,d=src.get(p)
        require(b==f["source_blob"] and d==f["source_sha256"],"source drift "+p)
        h=HEAD.match(ls[0]) if ls else None
        heading=bool(h and GENERAL_TITLE.fullmatch(h["title"]))
        cues=[make_anchor(ls,i,*m.span()) for i,l in enumerate(ls[1:],1) for m in NO_PENALTY.finditer(l)]
        if not heading and not cues:
            src.cache.pop(p,None);continue
        require(f["id"]==exact_id(f),"prior root record drift")
        row={"source_path":p,"source_blob":b,"source_sha256":d,"source_root_id":f["id"],
             "instrument_folder":folder(p),"section_number":f["file_section"],"heading_recognized":heading,
             "no_penalty_cue_anchors":cues,"source_root_state":f["root_state"],
             "legal_replay_eligible":False,"legal_effect":"unresolved"}
        if heading:row["heading_anchor"]=make_anchor(ls,0,*h.span("title"))
        simple=parse_general(ls,f["file_section"]) if f["root_state"]=="single_verified_root" else None
        if simple:
            row.update(disposition="closed_standalone_general_rule",rule=simple)
        elif f["root_state"]!="single_verified_root":
            row["disposition"]="root_scope_deferred"
        elif heading:
            row["disposition"]="compound_or_unsupported_general_heading"
        else:
            row["disposition"]="lexical_condition_without_recognized_heading"
        if p in FALLBACK_CONTROLS:
            blob,fine,term=FALLBACK_CONTROLS[p]
            require(b==blob and simple is not None and (simple["fine_upper_ringgit"],simple["imprisonment_max_months"])==(fine,term),"positive control "+p);ok.add(p)
        if p in DEFER_CONTROLS:
            require(b==DEFER_CONTROLS[p] and simple is None and heading,"deferred control "+p);bad.add(p)
        rows.append(finish(row));src.cache.pop(p,None)
    require(ok==set(FALLBACK_CONTROLS) and bad==set(DEFER_CONTROLS),"fixture coverage")
    require(len(rows)==len({r["id"] for r in rows}),"catalogue IDs")
    counts={"principal_section_files_screened":len(roots),"general_penalty_candidate_files":len(rows),
            "recognized_general_headings":sum(r["heading_recognized"] for r in rows),
            "literal_no_penalty_cues":sum(len(r["no_penalty_cue_anchors"]) for r in rows),
            "catalogue_dispositions":dict(Counter(r["disposition"] for r in rows)),
            "closed_standalone_rules":sum("rule" in r for r in rows)}
    return rows,counts

def local_labels(ls,section):
    h=HEAD.match(ls[0]) if ls else None
    if not h or normal_address(h["number"])!=section:return None
    i=next((i for i,l in enumerate(ls[1:],1) if l.strip()),None)
    if i is None:return None
    r=ROOT_LINE.fullmatch(ls[i])
    if not r or normal_address(r["number"])!=section:return None
    first=PARENT.match(r["body"])
    if not first:return None
    off=r.start("body")
    pairs=[(normal_address(first["label"]),make_anchor(ls,i,off+first.start("label"),off+first.end("label")))]
    for j in range(i+1,len(ls)):
        l=ls[j]
        if ROOT_MARK.match(l) or AMBIGUOUS.search(l):return None
        m=PARENT.match(l)
        if m:pairs.append((normal_address(m["label"]),make_anchor(ls,j,*m.span("label"))))
    if [k for k,a in pairs]!=[str(i+1) for i in range(len(pairs))]:return None
    return dict(pairs)

def parse_bare(ls,q,root,marked):
    if root["root_state"]=="single_verified_root":pass
    elif root["root_state"]=="initial_root_unconfirmed" and marked and marked["disposition"]=="annotated_root_observed" and not marked["root_observation"]["later_root_like_markers"]:pass
    else:return None
    i=q["cue_anchor"]["line"]-1
    m=BARE.fullmatch(ls[i])
    if not m:return None
    raw=m["targets"];matches=list(re.finditer(r"\(([1-9]\d*[A-Za-z]*)\)",raw))
    nums=[normal_address(x[1]) for x in matches]
    if len(nums)!=len(set(nums)) or (len(nums)>1 and " or " not in raw.lower()):return None
    parent=normal_address(m["parent"]);labels=local_labels(ls,q["source_section"])
    if not labels or parent not in labels or labels[parent]["line"]!=i+1 or any(n not in labels for n in nums):return None
    # A locally complete subsection: no continuation or second sentence.
    nxt=next((l for l in ls[i+1:] if l.strip()),None)
    if nxt is not None and PARENT.match(nxt) is None:return None
    anchors=[make_anchor(ls,i,m.start("targets")+x.start(),m.start("targets")+x.end()) for x in matches]
    if anchors[0]!=q["target_anchor"] or q["target"]!={"section":q["source_section"],"subsection":nums[0]}:return None
    return {"source_address":{"section":q["source_section"],"subsection":parent},"actor_literal":m["actor"].lower(),
            "verb_literal":m["verb"].lower(),"offence_declaration_literal":m["declaration"].lower(),
            "source_clause":make_anchor(ls,i,0,len(ls[i])),"parent_anchor":labels[parent],
            "local_targets":[{"section":q["source_section"],"subsection":n,"reference_anchor":a,"observed_label_anchor":labels[n]} for n,a in zip(nums,anchors)],
            "specific_penalty_in_this_clause":"not_stated",
            "applicable_specific_penalty_in_law":"unknown",
            "actor_eligibility":"unknown","operative_offence_status":"unknown"}

def prior_bound(v93,v94,v100,v102):
    a={r["prior_v86_id"] for r in v93["cue_recovery_overlay"] if r["disposition"] in ("prior_bound_preserved","recovered_actor_or_sanction_variant")}
    b={r["prior_v86_id"] for r in v94["reference_observations"] if r["prior_v86_id"] is not None}
    c={v100["llp_image_scope_upgrade"]["prior_v86_id"]}
    d={r["prior_v86_id"] for r in v102["quarantine_dispositions"] if r["disposition"]=="new_source_local_penalty_observation"}
    require(tuple(map(len,(a,b,c,d)))==(432,3,1,5) and len(a|b|c|d)==441,"bound inventory")
    require(v102["counts"]["total_bound_cues"]==441,"bound count drift")
    return a|b|c|d

def dependencies(src,v86,v93,v94,v100,v102,rules):
    cues=v86["cue_ledger"];require(len(cues)==len({r["id"] for r in cues})==1283,"cue inventory")
    bound=prior_bound(v93,v94,v100,v102)
    roots={r["source_path"]:r for r in v93["file_root_inventory"]}
    marks={r["source_path"]:r for r in v102["root_annotation_overlay"]}
    byfolder=defaultdict(list)
    for r in rules:byfolder[r["instrument_folder"]].append(r)
    rows=[];overrides=[];seen=set()
    for q in cues:
        p=q["path"];local=byfolder[folder(p)]
        if q["id"] in bound:
            if local:
                overrides.append(finish({"prior_v86_id":q["id"],"source_path":p,"source_blob":q["blob"],
                  "catalogue_candidate_ids":[r["id"] for r in local],"specific_sanction_observation":"previous_bound_source_observation",
                  "disposition":"do_not_auto_apply_general_penalty","legal_replay_eligible":False}))
            continue
        f=roots[p];ls,b,d=src.get(p)
        require(q["id"]==exact_id(q) and b==q["blob"]==f["source_blob"] and d==f["source_sha256"],"source pin")
        restored(ls,q["cue_anchor"]);restored(ls,q["target_anchor"])
        bare=parse_bare(ls,q,f,marks.get(p))
        if bare:
            candidates=[r for r in local if "rule" in r]
            disposition=("unique_closed_general_rule_review_only" if len(local)==len(candidates)==1 else
                 "general_rule_candidates_ambiguous_or_complex" if local else "no_catalogue_candidate_observed")
            row={"prior_v86_id":q["id"],"source_path":p,"source_blob":b,"source_root_id":f["id"],"offence_observation":bare,
                 "catalogue_candidate_ids":[r["id"] for r in local],"closed_rule_candidate_ids":[r["id"] for r in candidates],
                 "disposition":disposition,"selected_penalty":None,"legal_replay_eligible":False,"legal_effect":"unresolved"}
            if p==A731+"s-040.md":
                require(b=="d5015ac0f1094bada9efb9f7ea50ba689775f660" and bare["source_address"]=={"section":"40","subsection":"4"},"MSBA scope")
                require(len(candidates)==1 and candidates[0]["source_path"]==A731+"s-087.md","MSBA fallback candidate")
                require(bare["local_targets"][0]["subsection"]=="1" and bare["local_targets"][1]["subsection"]=="3","MSBA target list")
                dl,db,dd=src.get(A731+"s-094.md")
                require(db=="01756c74d92a9acec46de5389faa3af35c011d77","s94 pin")
                phrase="shall be deemed to be approved under section 40 on the appointed date"
                hits=[make_anchor(dl,j,l.index(phrase),l.index(phrase)+len(phrase)) for j,l in enumerate(dl) if l.startswith("(d)") and phrase in l]
                require(len(hits)==1,"s94 transitional anchor")
                row["source_review"]={"url":AGC,"edition":"2015-10-01","pdf_pages":[43,44,86],"qualification":"official_indexed_text_only_page_images_unavailable"}
                row["additional_context_dependency"]={"path":A731+"s-094.md","blob":db,"sha256":dd,"address":"94(1)(d)",
                    "anchor":hits[0],"source_footnote":"See paragraph 94(1)(d).","footnote_source_pdf_page":43,
                    "footnote_status":"official_indexed_text_not_present_in_pinned_section_file",
                    "disposition":"transitional_context_review_only"}
                require(not any("See paragraph 94(1)(d)" in l for l in ls),"footnote extraction drift")
                seen.add(p)
            rows.append(finish(row))
        src.cache.pop(p,None)
    require(seen=={A731+"s-040.md"},"MSBA control missing")
    require(len({r["prior_v86_id"] for r in rows})==len(rows) and not bound.intersection(r["prior_v86_id"] for r in rows),"dependency overlap")
    require(len({r["prior_v86_id"] for r in overrides})==len(overrides),"specific guard overlap")
    counts={"prior_bound_cues_preserved":len(bound),"remaining_unbound_cues_preserved":1283-len(bound),
            "bare_offence_declarations":len(rows),"conditional_dependency_dispositions":dict(Counter(r["disposition"] for r in rows)),
            "prior_bound_cues_with_general_catalogue_candidates":len(overrides),
            "automatic_fallback_assignments":0,"source_footnote_context_leads":1,
            "confirmed_legal_defects":0,"legal_replay_eligible":0}
    return rows,overrides,counts

# Abstract guard, not a legal reasoning engine. 'Verified absent' is an
# externally supplied premise; no extraction operation may produce it here.
def choose(specific,actor,offence,same,unique):
    if specific=="present":return "specific_review"
    if specific=="absent_verified" and actor=="yes" and offence=="yes" and same and unique:return "conditional_fallback"
    return "withhold"

def truth_table():
    return Counter(choose(*v) for v in itertools.product(("unknown","present","absent_verified"),("unknown","yes","no"),("unknown","yes","no"),(False,True),(False,True)))

def lean_text(rules,rows,counts):
    lines=["namespace ConditionalPenaltyV103V104",
        "inductive SpecificEvidence where | unknown | present | absentVerified deriving DecidableEq",
        "inductive Evidence where | unknown | yes | no deriving DecidableEq",
        "inductive Decision where | withhold | specificReview | conditionalFallback deriving DecidableEq",
        "def choose (s : SpecificEvidence) (actor offence : Evidence) (sameInstrument uniqueRule : Bool) : Decision :=",
        "  match s, actor, offence, sameInstrument, uniqueRule with",
        "  | .present, _, _, _, _ => .specificReview",
        "  | .absentVerified, .yes, .yes, true, true => .conditionalFallback",
        "  | _, _, _, _, _ => .withhold",
        "theorem unknown_specific_withholds (a o : Evidence) (s u : Bool) : choose .unknown a o s u = .withhold := by cases a <;> cases o <;> cases s <;> cases u <;> rfl",
        "theorem specific_evidence_blocks_default (a o : Evidence) (s u : Bool) : choose .present a o s u = .specificReview := by cases a <;> cases o <;> cases s <;> cases u <;> rfl",
        "theorem verified_preconditions_allow_abstract_fallback : choose .absentVerified .yes .yes true true = .conditionalFallback := by rfl",
        "theorem missing_actor_blocks : choose .absentVerified .unknown .yes true true = .withhold := by rfl",
        "theorem missing_offence_blocks : choose .absentVerified .yes .unknown true true = .withhold := by rfl",
        "theorem different_instrument_blocks : choose .absentVerified .yes .yes false true = .withhold := by rfl",
        "theorem nonunique_rule_blocks : choose .absentVerified .yes .yes true false = .withhold := by rfl",
        "structure RuleObservation where", "  ruleId : String", "  fineUpper : Nat", "  custodyMax : Option Nat",
        "structure Dependency where", "  cueId : String", "  candidateIds : List String", "  specific : SpecificEvidence",
        "def observe (d : Dependency) : Decision := choose d.specific .unknown .unknown true (d.candidateIds.length == 1)",
        f"theorem unchanged_bound_inventory : ({counts['prior_bound_cues_preserved']} : Nat) + {counts['remaining_unbound_cues_preserved']} = 1283 := by decide"]
    closed=[r for r in rules if "rule" in r]
    for i in range(0,len(closed),32):
        chunk=closed[i:i+32];name="rules_"+str(i//32)
        lines.append(f"def {name} : List RuleObservation := [")
        for j,r in enumerate(chunk):
            b=r["rule"];term="none" if b["imprisonment_max_months"] is None else "(some "+str(b["imprisonment_max_months"])+")"
            lines.append("  ⟨"+json.dumps(r["id"])+", "+str(b["fine_upper_ringgit"])+", "+term+"⟩"+("," if j+1<len(chunk) else ""))
        lines+=["]",f"theorem {name}_positive : {name}.all (fun r => decide (0 < r.fineUpper)) = true := by decide"]
    for i in range(0,len(rows),24):
        chunk=rows[i:i+24];name="deps_"+str(i//24)
        lines.append(f"def {name} : List Dependency := [")
        for j,r in enumerate(chunk):
            ids=", ".join(json.dumps(k) for k in r["closed_rule_candidate_ids"])
            lines.append("  ⟨"+json.dumps(r["prior_v86_id"])+", ["+ids+"], .unknown⟩"+("," if j+1<len(chunk) else ""))
        lines+=["]",f"theorem {name}_withhold : {name}.all (fun d => decide (observe d = .withhold)) = true := by decide"]
    return "\n".join(lines+["end ConditionalPenaltyV103V104",""])

class Tests(unittest.TestCase):
    def test_general(self):
        s="87. Any person who commits an offence under this Act for which no penalty is expressly provided shall, on conviction, be liable to a fine not exceeding five hundred thousand ringgit or to imprisonment for a term not exceeding three years or to both."
        r=parse_general(["# Section 87. General penalty","",s],"87")
        self.assertEqual((r["fine_upper_ringgit"],r["imprisonment_max_months"]),(500000,36))
        self.assertIsNone(parse_general(["# Section 87. General penalty",s,"(2) An additional penalty."],"87"))
        self.assertIsNone(parse_general(["# Section 87. General penalty",s.replace("this Act","Act 731")],"87"))
        self.assertIsNone(parse_general(["# Section 87. General penalty",s.replace("no penalty","a penalty")],"87"))
    def test_local_labels(self):
        ls=["# Section 40. Test","*40. (1) Duty.","(2) Another duty.","(3) A licensee who contravenes subsection (1) or (2) commits an offence."]
        self.assertEqual(list(local_labels(ls,"40")),["1","2","3"])
        self.assertIsNone(local_labels(ls+["41. Another section."],"40"))
        self.assertIsNone(local_labels(ls+["[Section 10]"],"40"))
    def test_bare(self):
        s="(4) A licensee who contravenes subsection (1) or (3) commits an offence."
        self.assertIsNotNone(BARE.fullmatch(s))
        self.assertIsNone(BARE.fullmatch(s[:-1]+" and shall be liable to a fine."))
        self.assertIsNone(BARE.fullmatch(s.replace("subsection (1)","subsection (1) of Act 1")))
    def test_guard(self):
        self.assertEqual(truth_table(),{"withhold":71,"specific_review":36,"conditional_fallback":1})
        self.assertEqual(choose("unknown","yes","yes",True,True),"withhold")
        self.assertEqual(choose("present","yes","yes",True,True),"specific_review")

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    names=("v86","v93","v94","v100","v102")
    for k in names+("output","lean"):p.add_argument("--"+k,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.output,a.lean,*[getattr(a,k) for k in names])),"missing inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw={k:getattr(a,k).read_bytes() for k in names};d={k:json.loads(v) for k,v in raw.items()}
    for k,v in d.items():require(v["version"]=="v0."+k[1:] and v["corpus_revision"]==PIN and v["research_revision"]==rev,"baseline drift "+k)
    for k in names[:-1]:require(d["v102"]["input_hashes"][k]==sha256(raw[k]),"v102 input hash chain "+k)
    rules,counts=catalogue(src,d["v93"])
    deps,overrides,more=dependencies(src,*[d[k] for k in names],rules)
    counts.update(more,abstract_guard_truth_table=dict(truth_table()))
    lean=lean_text(rules,deps,counts)
    report={"version":"v0.104","research_revision":rev,"corpus_revision":PIN,"input_hashes":{k:sha256(v) for k,v in raw.items()},
        "counts":counts,"general_penalty_catalogue":rules,"conditional_offence_dependencies":deps,"specific_observation_guards":overrides,
        "lean_sha256":sha256(lean.encode()),
        "limits":"Bounded headings and literal condition census, not complete general penalty discovery. Local no-sanction observation never certifies absence of an applicable specific penalty. No automatic penalty assignment or legal applicability."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(lean)
    print(json.dumps({"counts":counts,"dependency_examples":[{"path":r["source_path"],"source_address":r["offence_observation"]["source_address"],
          "candidate_rules":len(r["closed_rule_candidate_ids"]),"disposition":r["disposition"]} for r in deps[:50]],
          "report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
