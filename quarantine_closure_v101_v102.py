#!/usr/bin/env python3
"""v101–102: preserve root annotations and independently disposition 17 cues.

Source-local lexical observations only. An asterisk is not erased from source
evidence; no conclusion about the reason for the annotation or current law.
"""
from __future__ import annotations
import argparse,json,re,unittest
from collections import Counter
from pathlib import Path
from reference_spans import ROOT,PIN,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id
from gap_penalty_replay_v84_v85 import restored,normal_address,fine_value
from direct_offence_coverage_v86 import make_anchor
from sanction_bounds_v89_v90 import parse_base

HEADER=re.compile(r"^#\s+Section\s+(\d+[A-Za-z]*)(?:[.\s]|$)",re.I)
MARKED=re.compile(r"^\s*(?P<marks>\*{1,2})(?P<section>\d+[A-Za-z]*)\.\s+(?P<body>\S.*)$")
ROOT_ANY=re.compile(r"^\s*\*{0,2}(?P<section>\d+[A-Za-z]*)\.\s+\S")
PARENT=re.compile(r"^\s*\((?P<parent>[1-9]\d*[A-Za-z]*)\)\s+")
FIRST_PARENT=re.compile(r"^\((?P<parent>[1-9]\d*[A-Za-z]*)\)\s+")
LIST=r"(?P<targets>\([1-9]\d*[A-Za-z]*\)(?:,\s+\([1-9]\d*[A-Za-z]*\))* (?:or\s+\([1-9]\d*[A-Za-z]*\))?)"
# No implicit conjunction: only a single target or an explicit final 'or'.
LIST=r"(?P<targets>\([1-9]\d*[A-Za-z]*\)(?:,\s+\([1-9]\d*[A-Za-z]*\))*(?:\s+or\s+\([1-9]\d*[A-Za-z]*\))?)"
CLAUSE=re.compile(
 r"\((?P<parent>[1-9]\d*)\)\s+(?P<actor>Any person|A person|Any prescribed institution)\s+(?:who|that)\s+"
 r"contravenes subsection\s+"+LIST+
 r"\s+(?:commits|shall be guilty of)\s+an offence and shall,?\s+on conviction,?\s+be liable to\s+(?P<sanction>.+)\.",re.I)
DAILY=re.compile(r", and in the case of a continuing offence shall in addition be liable to a daily fine not exceeding (?P<cap>[a-z0-9 ,\-]+?) ringgit for each day the offence continues to be committed",re.I)
A177="acts/1967/177-industrial-relations/s-009.md"
A562="acts/1997/562-digital-signature/s-024.md"
A731="acts/2011/731-money-services-business/s-040.md"
A173F="acts/1976/173-universiti-teknologi-mara/s-023-f.md"
A173G="acts/1976/173-universiti-teknologi-mara/s-023-g.md"
A618="acts/2002/618-development-financial-institutions/s-033-b.md"
A763="acts/2014/763-yayasan-guru-tun-hussein-onn/s-049.md"
A599="acts/1999/599-consumer-protection/s-024-z.md"
A578_47="acts/1998/578-finance/s-047.md"
A578_49="acts/1998/578-finance/s-049.md"
A851="acts/2023/851-finance-no-2/s-030.md"
A246="acts/1981/246-private-employment-agencies/s-013-b.md"
A743="acts/2012/743-limited-liability-partnerships/s-027.md"
A807="acts/2018/807-service-tax/s-056-a.md"
MARKED_FIXTURES={
 A177:("741e42dc6a89a3a54561438b477ad924b4508179","9","**",33),
 A562:("a1918ad476b4a9ae024f2c2497dfa4ce376e45ba","24","*",5),
 A731:("d5015ac0f1094bada9efb9f7ea50ba689775f660","40","*",9),
 A173F:("ac6e5ad8b2e21f47fb039430835af060b78132e0","23F","*",35),
 A173G:("beefb896585ef75a7c1357ac45fcfa9d339cf6e3","23G","*",13),
 A618:("5036eff2d4352a88d7fe21490cee4988319e653b","33B","*",15),
}
POSITIVE={
 A562:("24","2",["1"],100000,24,2000),
 A173F:("23F","5",["1","2","3","4"],1000,6,None),
 A173G:("23G","2",["1"],1000,6,None),
 A618:("33B","4",["1","3"],50000000,120,None),
 A763:("49","3",["2"],50000,None,None),
}
AMEND={
 (A578_47,9):("ce5bae20998f837ac3132bfcb3e9b0ff7d39df04","100A","The principal Act is amended by inserting after section 100"),
 (A578_49,13):("53e9d336bdeaf8c2b3e3931da3bd88c6af3ddc8c","125A","The principal Act is amended by inserting after section 125"),
 (A851,1817):("62ae650be5923a331d16c5d9817252d86b181aa1","199","The principal Act is amended by inserting after Part X"),
 (A851,2333):("62ae650be5923a331d16c5d9817252d86b181aa1","231","The principal Act is amended by inserting after Part X"),
}
def finish(row):
    row["id"]=exact_id(row);return row
def one_phrase(ls,n,phrase):
    l=ls[n-1];require(l.count(phrase)==1,"phrase multiplicity")
    a=l.index(phrase);return make_anchor(ls,n-1,a,a+len(phrase))
def marked_root(ls,section):
    h=HEADER.match(ls[0]) if ls else None
    if not h or normal_address(h[1])!=section:return None
    i=next((i for i,l in enumerate(ls[1:],1) if l.strip()),None)
    if i is None:return None
    m=MARKED.fullmatch(ls[i])
    if m is None or normal_address(m["section"])!=section:return None
    other=[]
    for j in range(i+1,len(ls)):
        r=ROOT_ANY.match(ls[j])
        if r:other.append({"section":normal_address(r["section"]),"anchor":make_anchor(ls,j,*r.span("section"))})
    return {"section":section,"root_line":i+1,"annotation_literal":m["marks"],
            "annotation_anchor":make_anchor(ls,i,*m.span("marks")),
            "section_anchor":make_anchor(ls,i,*m.span("section")),
            "body_start":m.start("body"),"later_root_like_markers":other}
def root_inventory(src,v93):
    old=[r for r in v93["file_root_inventory"] if r["root_state"]=="initial_root_unconfirmed"]
    require(len(old)==77 and len({r["id"] for r in old})==77,"root queue")
    rows=[];seen=set()
    for r in old:
        require(r["id"]==exact_id(r),"root ID drift")
        p=r["source_path"];ls,b,d=src.get(p)
        require(b==r["source_blob"] and d==r["source_sha256"],"source pin")
        q=marked_root(ls,r["file_section"])
        row={"prior_root_id":r["id"],"source_path":p,"source_blob":b,"source_sha256":d,
             "file_section":r["file_section"],"disposition":"unconfirmed_root_retained","legal_replay_eligible":False}
        if q:
            row.update(root_observation=q,disposition="annotated_root_observed")
            if p in MARKED_FIXTURES:
                blob,sec,marks,line=MARKED_FIXTURES[p]
                require(b==blob and sec==q["section"] and marks==q["annotation_literal"] and q["root_line"]==3,"marked control")
                seen.add(p)
        rows.append(finish(row));src.cache.pop(p,None)
    require(seen==set(MARKED_FIXTURES),"marked control coverage")
    return rows
def parse_penalty(line):
    m=CLAUSE.fullmatch(line)
    if not m:return None
    raw=m["targets"];labels=[normal_address(x) for x in re.findall(r"\(([1-9]\d*[A-Za-z]*)\)",raw)]
    if len(labels)!=len(set(labels)) or (len(labels)>1 and " or " not in raw.lower()):return None
    text=m["sanction"];daily=DAILY.search(text)
    if daily and daily.end()!=len(text):return None
    base=parse_base(text[:daily.start()] if daily else text)
    if base is None or base["fine_interval_status"]=="inverted_literal_bounds":return None
    cap=fine_value(daily["cap"]) if daily else None
    if daily and not (type(cap) is int and 0<cap<=1000000000):return None
    return {"parent":m["parent"],"actor":m["actor"].lower(),"targets":labels,
            "target_ranges":[(m.start("targets")+q.start(),m.start("targets")+q.end()) for q in re.finditer(r"\([1-9]\d*[A-Za-z]*\)",raw)],
            "base":base,"base_offset":m.start("sanction"),"daily_cap":cap,
            "daily_range":(m.start("sanction")+daily.start(),m.start("sanction")+daily.end()) if daily else None,
            "daily_cap_range":(m.start("sanction")+daily.start("cap"),m.start("sanction")+daily.end("cap")) if daily else None}
def labels_for(ls,root_line,body_start,stop_line):
    h=FIRST_PARENT.match(ls[root_line-1][body_start:])
    if not h:return None
    out=[(normal_address(h["parent"]),make_anchor(ls,root_line-1,body_start+h.start("parent"),body_start+h.end("parent")))]
    for i in range(root_line,stop_line):
        l=ls[i]
        if ROOT_ANY.match(l):return None
        m=PARENT.match(l)
        if m:out.append((normal_address(m["parent"]),make_anchor(ls,i,*m.span("parent"))))
    if [k for k,_ in out]!=[str(i+1) for i in range(len(out))]:return None
    return dict(out)
def observe_positive(ls,path,q,root):
    section,parent,targets,fine,term,daily=POSITIVE[path];line=q["cue_anchor"]["line"]
    require(q["target"]=={"section":section,"subsection":targets[0]},"old target")
    if path==A763:
        require(ls[0].startswith("# Section 49.") and ls[2].startswith("49. (1) ") and ls[8]=="[Section 10]","prefix boundary")
        labels=labels_for(ls,3,4,7)
        require(line==7 and labels is not None and set(labels)=={"1","2","3"},"prefix labels")
        scope={"kind":"bounded_prefix_before_bracketed_schedule_reference","boundary_anchor":make_anchor(ls,8,0,len(ls[8]))}
    else:
        require(root and not root["later_root_like_markers"],"marked root scope ambiguous")
        labels=labels_for(ls,root["root_line"],root["body_start"],len(ls))
        require(labels is not None,"parent sequence unconfirmed")
        scope={"kind":"annotated_root_no_later_root_like_marker","annotation_anchor":root["annotation_anchor"]}
    parsed=parse_penalty(ls[line-1]);require(parsed is not None,"closed penalty parse "+path)
    b=parsed["base"]
    require((parsed["parent"],parsed["targets"],b["fine_upper_ringgit"],b["imprisonment_max_months"],parsed["daily_cap"])==(parent,targets,fine,term,daily),"pinned sanction drift")
    require(parent in labels and all(t in labels for t in targets),"target label observation")
    anchors=[make_anchor(ls,line-1,*v) for v in parsed["target_ranges"]]
    require(anchors[0]==q["target_anchor"],"old target span drift")
    result={"source_address":{"section":section,"subsection":parent},"scope":scope,
            "source_parent_anchor":labels[parent],"targets":[{"section":section,"subsection":k,"reference_anchor":a,"target_parent_anchor":labels[k]} for k,a in zip(targets,anchors)],
            "actor_literal":parsed["actor"],"sanction_form":b["literal_form"],"fine_lower_ringgit":b["fine_lower_ringgit"],
            "fine_upper_ringgit":fine,"imprisonment_max_months":term,
            "amount_parts":{k:make_anchor(ls,line-1,parsed["base_offset"]+a,parsed["base_offset"]+z) for k,(a,z) in b["amount_ranges"].items()},
            "source_clause":make_anchor(ls,line-1,0,len(ls[line-1])),
            "continuing_sanction":None,"qualification":"pinned_extraction_source_local_only"}
    if daily is not None:
        result["continuing_sanction"]={"maximum_ringgit_per_stated_unit":daily,"unit_literal":"each day",
            "after_conviction_explicit":False,"temporal_start_status":"not_stated_in_continuing_clause",
            "clause_anchor":make_anchor(ls,line-1,*parsed["daily_range"]),"cap_anchor":make_anchor(ls,line-1,*parsed["daily_cap_range"])}
    return result
def triage(src,v86,v93,v94,v97,v100,roots):
    old={r["id"]:r for r in v86["cue_ledger"]}
    scope=[r for r in v93["cue_scope_overlay"] if r["scope_disposition"]=="withhold_new_binding"]
    recovery={r["prior_v86_id"]:r for r in v93["cue_recovery_overlay"]}
    rootmap={r["source_path"]:r for r in roots}
    prior94={r["prior_v86_id"]:r for r in v94["reference_observations"] if r["prior_v86_id"] is not None}
    prior97=v97["penalty_scope_observation"];prior100=v100["llp_image_scope_upgrade"]
    require(len(old)==1283 and len(scope)==17 and len(prior94)==3,"prior denominators")
    rows=[]
    for s in scope:
        require(s["id"]==exact_id(s),"scope identity")
        q=old[s["prior_v86_id"]];p=q["path"];line=q["cue_anchor"]["line"]
        old93=recovery[q["id"]]
        require(q["id"]==exact_id(q) and old93["id"]==exact_id(old93) and old93["disposition"]=="root_scope_quarantined","cue lineage")
        ls,b,d=src.get(p)
        require(b==s["source_blob"]==q["blob"]==old93["source_blob"],"cue pin")
        restored(ls,q["cue_anchor"]);restored(ls,q["target_anchor"])
        row={"prior_v86_id":q["id"],"prior_v93_scope_id":s["id"],"prior_v93_recovery_id":old93["id"],
             "source_path":p,"source_blob":b,"source_sha256":d,"cue_anchor":q["cue_anchor"],
             "original_target":q["target"],"legal_effect":"unresolved","confirmed_legal_defect":False,"legal_replay_eligible":False}
        if q["id"] in prior94:
            r=prior94[q["id"]];require(p==A246 and r["id"]==exact_id(r),"v94 identity")
            row.update(disposition="prior_v94_recovered_preserved",prior_recovery_id=r["id"])
        elif q["id"]==prior100["prior_v86_id"]:
            require(p==A743 and prior100["id"]==exact_id(prior100),"v100 identity")
            row.update(disposition="prior_v100_recovered_preserved",prior_recovery_id=prior100["id"])
        elif q["id"]==prior97["prior_v86_id"]:
            require(p==A807 and prior97["id"]==exact_id(prior97),"v97 identity")
            row.update(disposition="prior_part_qualified_review_retained",prior_review_id=prior97["id"])
        elif (p,line) in AMEND:
            blob,section,phrase=AMEND[p,line];require(b==blob and s["preceding_additional_root_marker"]==section,"quoted marker drift")
            row.update(disposition="quoted_amendment_payload_review_only",payload_section=section,
                       amendment_command_anchor=one_phrase(ls,3,phrase),
                       qualification="pinned_amendment_context_only_no_principal_address_binding")
        elif p in POSITIVE:
            root=None
            if p in MARKED_FIXTURES:
                require(rootmap[p]["disposition"]=="annotated_root_observed","root review missing")
                root=rootmap[p]["root_observation"]
                require(b==MARKED_FIXTURES[p][0],"positive pin")
            else:require(p==A763 and b=="0113eeafb658210d921204a12863b297995c165d","schedule prefix pin")
            row.update(disposition="new_source_local_penalty_observation",observation=observe_positive(ls,p,q,root))
        elif p==A177:
            require(b==MARKED_FIXTURES[p][0] and line==33 and "may, within fourteen days" in ls[line-1],"procedural control")
            row.update(disposition="procedural_nonoffence_cue",procedural_anchor=one_phrase(ls,line,"may, within fourteen days"))
        elif p==A731:
            require(b==MARKED_FIXTURES[p][0] and line==9 and ls[line-1]=="(4) A licensee who contravenes subsection (1) or (3) commits an offence.","offence without express sanction fixture")
            require(rootmap[p]["disposition"]=="annotated_root_observed","root review")
            row.update(disposition="offence_without_express_sanction_in_clause",offence_clause=make_anchor(ls,line-1,0,len(ls[line-1])),
                       source_address={"section":"40","subsection":"4"},local_target_labels=["1","3"],
                       qualification="no_explicit_sanction_in_clause_not_general_penalty_resolution")
        elif p==A599:
            require(b=="d329c87e555d21ed45f150f84025f04205ea27a0" and line==3 and ls[12].startswith("24aa. (1) "),"consumer boundary fixture")
            require("if such person is a body corporate" in ls[4] and "if such person is not a body corporate" in ls[6],"actor tier fixture")
            row.update(disposition="complex_actor_repeat_daily_tiers_retained",
                       next_root_anchor=make_anchor(ls,12,0,4),
                       actor_condition_anchors=[one_phrase(ls,5,"if such person is a body corporate"),one_phrase(ls,7,"if such person is not a body corporate")],
                       qualification="no_flattened_penalty_or_legal_scope_inference")
        else:raise ValueError("unclassified quarantined cue "+p+":"+str(line))
        rows.append(finish(row));src.cache.pop(p,None)
    c=Counter(r["disposition"] for r in rows)
    require(c=={"prior_v94_recovered_preserved":3,"prior_v100_recovered_preserved":1,
       "prior_part_qualified_review_retained":1,"quoted_amendment_payload_review_only":4,
       "new_source_local_penalty_observation":5,"procedural_nonoffence_cue":1,
       "offence_without_express_sanction_in_clause":1,"complex_actor_repeat_daily_tiers_retained":1},"cue disposition denominator")
    require(len(rows)==len({r["prior_v86_id"] for r in rows})==17,"cue conservation")
    return rows

def lean_text(counts,rows):
    lines=["namespace QuarantineClosureV101V102",
      "structure Address where", "  instrumentPath : String", "  sectionNumber : String", "  subsectionNumber : String", "  deriving DecidableEq",
      "inductive Annotation where | none | oneStar | twoStars deriving DecidableEq",
      "theorem annotation_not_section : Annotation.oneStar ≠ Annotation.twoStars := by decide",
      f"theorem root_review_conservation : ({counts['annotated_roots_observed']} : Nat) + {counts['roots_still_unconfirmed']} = 77 := by decide",
      "theorem quarantine_conservation : (3 : Nat) + 1 + 1 + 4 + 5 + 1 + 1 + 1 = 17 := by decide",
      "theorem fixed_inventory_conservation : (436 : Nat) + 5 + 842 = 1283 := by decide",
      "theorem distinct_quoted_and_principal : (⟨\"Act578\", \"47\", \"1\"⟩ : Address) ≠ ⟨\"Act578\", \"100A\", \"1\"⟩ := by decide"]
    for r in rows:
        if r["disposition"]!="new_source_local_penalty_observation":continue
        b=r["observation"];tag=r["id"]
        lines.append(f"theorem fine_{tag} : 0 < ({b['fine_upper_ringgit']} : Nat) := by decide")
        if b["continuing_sanction"]:
            cap=b["continuing_sanction"]["maximum_ringgit_per_stated_unit"]
            lines.append(f"theorem daily_{tag} : 0 < ({cap} : Nat) := by decide")
    return "\n".join(lines+["end QuarantineClosureV101V102",""])

class Tests(unittest.TestCase):
    def test_root(self):
        s=["# Section 24. Test","","*24. (1) Duty.","(2) Offence."]
        q=marked_root(s,"24")
        self.assertEqual(q["annotation_literal"],"*")
        self.assertEqual(restored(s,q["section_anchor"]),"24")
        self.assertEqual(set(labels_for(s,q["root_line"],q["body_start"],len(s))),{"1","2"})
        self.assertIsNone(marked_root(s,"25"))
        self.assertIsNone(marked_root([s[0],"***24. (1) Text."],"24"))
        self.assertEqual(len(marked_root(s+["25. Other root."],"24")["later_root_like_markers"]),1)
    def test_target_list(self):
        s="(5) Any person who contravenes subsection (1), (2), (3) or (4) shall be guilty of an offence and shall, on conviction, be liable to a fine not exceeding one thousand ringgit or to imprisonment for a term not exceeding six months or to both."
        d=parse_penalty(s);self.assertEqual(d["targets"],["1","2","3","4"])
        self.assertEqual(d["base"]["imprisonment_max_months"],6)
        self.assertIsNone(parse_penalty(s.replace(" or (4)",", (4)")))
        self.assertIsNone(parse_penalty(s.replace(" or (4)"," or (1)")))
        self.assertIsNone(parse_penalty(s.replace("subsection (1)","subsection (1) of Act 5")))
        self.assertIsNone(parse_penalty(s[:-1]+" for each person."))
    def test_daily(self):
        s="(2) A person who contravenes subsection (1) commits an offence and shall, on conviction, be liable to a fine not exceeding one hundred thousand ringgit or to imprisonment for a term not exceeding two years or to both, and in the case of a continuing offence shall in addition be liable to a daily fine not exceeding two thousand ringgit for each day the offence continues to be committed."
        d=parse_penalty(s);self.assertEqual(d["daily_cap"],2000)
        self.assertIsNone(parse_penalty(s[:-1]+" after conviction."))
    def test_no_sanction(self):
        self.assertIsNone(parse_penalty("(4) A licensee who contravenes subsection (1) or (3) commits an offence."))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    names=("v86","v93","v94","v97","v100")
    for k in names+("output","lean"):p.add_argument("--"+k,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.output,a.lean,*[getattr(a,k) for k in names])),"missing inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw={k:getattr(a,k).read_bytes() for k in names};d={k:json.loads(v) for k,v in raw.items()}
    for k,v in d.items():require(v["version"]=="v0."+k[1:] and v["corpus_revision"]==PIN and v["research_revision"]==rev,"baseline drift "+k)
    for k in ("v86","v93","v94","v97"):require(d["v100"]["input_hashes"][k]==sha256(raw[k]),"v100 hash chain")
    require(d["v100"]["counts"]["total_bound_cues"]==436,"prior bound denominator")
    roots=root_inventory(src,d["v93"])
    rows=triage(src,*[d[k] for k in names],roots)
    rc=Counter(r["disposition"] for r in roots);c=Counter(r["disposition"] for r in rows)
    got=[r for r in rows if r["disposition"]=="new_source_local_penalty_observation"]
    counts={"root_files_reviewed":len(roots),"annotated_roots_observed":rc["annotated_root_observed"],
       "roots_still_unconfirmed":rc["unconfirmed_root_retained"],
       "annotated_roots_with_later_markers":sum(bool(r.get("root_observation",{}).get("later_root_like_markers")) for r in roots),
       "quarantined_cues_reviewed":len(rows),"cue_dispositions":dict(c),
       "new_bound_source_local_observations":len(got),"new_target_edges":sum(len(r["observation"]["targets"]) for r in got),
       "total_bound_cues":436+len(got),"remaining_unbound_cues":1283-436-len(got),
       "confirmed_legal_defects":0,"legal_replay_eligible":0}
    lean=lean_text(counts,rows)
    report={"version":"v0.102","research_revision":rev,"corpus_revision":PIN,"input_hashes":{k:sha256(v) for k,v in raw.items()},
       "counts":counts,"root_annotation_overlay":roots,"quarantine_dispositions":rows,"lean_sha256":sha256(lean.encode()),
       "limits":"Five new bounded extraction observations; not source-image reviews or legal outcomes. All 17 quarantined cues receive dispositions, not necessarily binding. No global annotation removal or operative law inference."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,indent=2,ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(lean)
    print(json.dumps({"counts":counts,"recovered":[{"path":r["source_path"],"source":r["observation"]["source_address"],"targets":[t["subsection"] for t in r["observation"]["targets"]]} for r in got],"report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
