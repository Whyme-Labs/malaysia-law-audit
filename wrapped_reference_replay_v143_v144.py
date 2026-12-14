#!/usr/bin/env python3
"""v143–144: physical continuation labels and actor-scoped financial sanctions.

Every anchor is in original physical source coordinates. A single space is
inserted only in a virtual parsing view; it is not a source edit or anchor.
Duplicate-looking labels are excluded from the parent inventory only for
reviewed source-pinned continuations. No current-law or legal effect inferred.
"""
from __future__ import annotations
import argparse,json,re,unittest
from collections import Counter
from pathlib import Path
from reference_spans import ROOT,PIN,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id
from root_replay_v109_v110 import read,parent_inventory
from nested_actor_tiers_v113_v114 import iter_anchors
from actor_duty_versioned_v117_v118 import at,whole
from notice_annotated_sanctions_v121_v122 import W,value

P={"571":"acts/1997/571-bank-simpanan-nasional-berhad/","731":"acts/2011/731-money-services-business/"}
# Exact immutable file identity, expected consecutive physical parent sequence,
# and known broken reference spans. (Preceding line, continuation line, exact
# end of preceding line, exact start of continuation line, repeated label.)
WRAPS={
 ("571","18"):("64888ccb901aeae144283ce97c5de287dec877c5",[
 (51,53,"(8) Any person who fails to comply with subsection (4), (5) or","(6) shall be guilty of an offence","6")]),
 ("571","26"):("ac219aa2ba70a0cd669a2f3240bedf60ea38d47d",[
 (7,9,"(3) The report required to be submitted under subsection (1) or","(2) shall contain all relevant details","2")]),
 ("571","28"):("f5e8b99b8ae3b09f74d39e89621be7e959c3c946",[
 (23,25,"(5) No person shall be given an opportunity of being heard before the Minister makes a preliminary order under subsection","(1) against him or which affects him in any manner.","1"),
 (33,35,"(9) The proceeds of the disposal of the shares under subsection","(8) shall be paid into the High Court","8")]),
 ("731","31"):("9c573217caa7fe2dbb393b4633fd72a886a73722",[
 (47,49,"(11) A licensee who contravenes subsection (1), (2), (3), (7), (8) or","(9) commits an offence.","9")]),
 ("731","37"):("404b4bbb91f6561f297c0202488c63d24143ded7",[
 (31,33,"(8) A licensee who contravenes subsection (1), (2), (3), (4), (5) or","(6) commits an offence and shall, on conviction, be liable","6")]),
}
# Independent source controls: act, section, cue line, blob, source parent,
# exact trigger, literal target labels, disposition, (fine cap,custody months,
# daily ceiling). For proportionate or bare clauses no fixed numeric cap.
F0=[
 ("571","14",19,"c06adb125acb569679522ee7820fbd5d7beee304","6","Where the Bank fails to comply with subsection (1) or (5)",["1","5"],"proportional",None),
 ("571","15",17,"b1ec1cb973996e6d8b0c5233c8187f644207f371","5","Where the Bank fails to comply with subsection (1)",["1"],"proportional",None),
 ("571","17",57,"b6077c5f3f9f6fb2a5299c667df8262e93ac5773","14","Any person or firm who fails to comply with subsection (7)",["7"],"explicit",(1000000,None,1000)),
 ("571","18",51,"64888ccb901aeae144283ce97c5de287dec877c5","8","Any person who fails to comply with subsection (4), (5) or (6)",["4","5","6"],"explicit",(3000000,36,3000)),
 ("571","26",17,"ac219aa2ba70a0cd669a2f3240bedf60ea38d47d","4","Any person who fails to comply with subsection (1) or (2)",["1","2"],"explicit",(5000000,60,5000)),
 ("571","28",43,"f5e8b99b8ae3b09f74d39e89621be7e959c3c946","13","Any person who fails to comply with subsection (1)",["1"],"explicit",(5000000,60,None)),
 ("571","28",45,"f5e8b99b8ae3b09f74d39e89621be7e959c3c946","14","Any person who fails to comply with subsection (5)",["5"],"explicit",(5000000,60,5000)),
 ("571","28",47,"f5e8b99b8ae3b09f74d39e89621be7e959c3c946","15","Any person who fails to comply with subsection (10)",["10"],"explicit",(1000000,None,1000)),
 ("571","62",9,"4483dd1c8b11257302099d7fd90b97a01ff560c7","4","Any person who contravenes subsection (2)",["2"],"explicit",(1000000,None,1000)),
 ("731","21",13,"c7d9ce07e9ecde1f5ccc6299965da989136c228e","4","A licensee who contravenes subsection (1) or fails to comply with any condition imposed under subsection (3)",["1","3"],"explicit",(5000000,120,None)),
 ("731","31",47,"9c573217caa7fe2dbb393b4633fd72a886a73722","11","A licensee who contravenes subsection (1), (2), (3), (7), (8) or (9)",["1","2","3","7","8","9"],"bare",None),
 ("731","31",51,"9c573217caa7fe2dbb393b4633fd72a886a73722","12","An auditor who contravenes subsection (3), (4) or (6)",["3","4","6"],"bare",None),
 ("731","34",7,"e20bafa2cfed1f520b30a72477ca933ddab384a2","3","A licensee who contravenes subsection (1) or any person who fails to comply with any requirement specified under subsection (2)",["1","2"],"bare",None),
 ("731","37",31,"404b4bbb91f6561f297c0202488c63d24143ded7","8","A licensee who contravenes subsection (1), (2), (3), (4), (5) or (6)",["1","2","3","4","5","6"],"explicit",(5000000,120,None)),
 ("731","47",43,"b7bb6b140faf87d57a3921ef684fff88bef552e9","13","contravenes subsection (10)",["10"],"explicit",(5000000,120,None)),
 ("731","52",19,"83e95a3254d036cd38aea01def8a888050da5dab","6","Any person who contravenes subsection (1), (4) or (5) or fails to comply with any condition imposed under subsection (3)",["1","4","5","3"],"bare",None),
 ("731","73",63,"2e0d39cfd535a94259cf0d9207ea732ea626b93a","14","contravenes subsection (10)",["10"],"explicit",(5000000,120,None)),
]
F={(a,s,n):(b,p,pre,tuple(t),k,v) for a,s,n,b,p,pre,t,k,v in F0}
FIRST=re.compile(r"^(?P<section>[1-9]\d*)\. \((?P<label>1)\) ")
PARENT=re.compile(r"^\((?P<label>[1-9]\d*)\) ")
REF=re.compile(r"\(([1-9]\d*)\)")
DECL571=" shall be guilty of an offence and shall on conviction be liable to "
DECL731=" commits an offence and shall, on conviction, be liable to "
RATIO="a fine not exceeding one per centum of the shortfall for the day or each of the days to which the charge relates."
CAP=re.compile(r"a fine not exceeding (?P<fine>"+W+r") ringgit"
    r"(?: (?P<choice>or to imprisonment for a term not exceeding (?P<custody>"+W+r") (?P<unit>years?|months?) or to both))?"
    r"(?:(?: and,|, and) in the case of a continuing offence, to a (?P<additional>further )?fine not exceeding (?P<daily>"+W+r") ringgit for each day during which the offence continues (?P<clock>after conviction))?\.")
def finish(r):r["id"]=exact_id(r);return r
def recover_parents(ls,sec,blob,wrap_spec):
    first=next((i for i in range(1,len(ls)) if ls[i].strip()),None)
    require(first is not None,"missing root")
    m=FIRST.match(ls[first]);require(m is not None and m["section"]==sec,"first parent")
    inv={"1":at(ls,first,0,m.span("label"))};excluded={}
    if wrap_spec:
        want,items=wrap_spec;require(blob==want,"wrap fixture pin")
        for a,b,pre,post,label in items:
            i=a-1;j=b-1
            require(i<j<len(ls) and ls[i]==pre and ls[j].startswith(post) and all(not x.strip() for x in ls[i+1:j]),"exact continuation")
            mm=PARENT.match(ls[j]);require(mm is not None and mm["label"]==label,"continuation marker")
            require(j not in excluded,"duplicate continuation")
            excluded[j]=(i,label)
    wraps=[]
    for i in range(first+1,len(ls)):
        l=ls[i];p=PARENT.match(l)
        require(not re.match(r"^[1-9]\d*[A-Z]*\. ",l),"additional root marker")
        if i in excluded:
            j,label=excluded[i];require(p is not None and label in inv and inv[label]["line"]<j+1,"already observed label required")
            wraps.append({"preceding_anchor":whole(ls,j),"continuation_anchor":whole(ls,i),
              "continuation_label_anchor":at(ls,i,0,p.span("label")),"existing_parent_label_anchor":inv[label],
              "label":label,"classification":"wrapped_reference_not_new_parent","virtual_separator":"single_space","source_mutated":False})
            continue
        if p:
            label=p["label"];require(label not in inv and int(label)==len(inv)+1,"unexpected duplicate or unordered parent")
            inv[label]=at(ls,i,0,p.span("label"))
    require(len(wraps)==len(excluded),"wrap count")
    if not wraps:
        prior=parent_inventory(ls,sec);require(prior==inv,"independent parent inventory")
    else:
        require(parent_inventory(ls,sec) is None,"expected physical ambiguity")
    return inv,wraps
class View:
    """A virtual string with a reversible per-segment source map."""
    def __init__(self,ls,segments):
        self.ls=ls;self.segments=[];self.text=""
        for i,off in segments:
            if self.text:self.text+=" "
            t=ls[i][off:];require(t and t==t.strip(),"segment whitespace")
            s=len(self.text);self.text+=t;self.segments.append((s,len(self.text),i,off))
    def parts(self,span):
        a,b=span;require(0<=a<b<=len(self.text),"virtual span")
        out=[]
        for lo,hi,i,off in self.segments:
            x,y=max(lo,a),min(hi,b)
            if x<y:out.append(at(self.ls,i,off,(x-lo,y-lo)))
        require(out and " ".join(read(self.ls,x) for x in out)==self.text[a:b],"virtual source replay")
        return out
    def anchor(self,span):
        out=self.parts(span);require(len(out)==1,"noncontiguous atomic anchor");return out[0]
def parent_block(ls,inv,parent):
    i=inv[parent]["line"]-1;off=inv[parent]["span"]["codepoints"][1]+2
    require(ls[i][off-2:off]==") ","parent delimiter")
    stop=min([a["line"]-1 for a in inv.values() if a["line"]>i+1]+[len(ls)])
    return i,off,[j for j in range(i+1,stop) if ls[j].strip()]
def clause(ls,inv,wraps,act,sec,n,q,f):
    blob,parent,prefix,labels,kind,expected=f
    i,off,extra=parent_block(ls,inv,parent)
    separate=None
    if (act,sec) in {("731","47"),("731","73")}:
        require(len(extra)==2 and extra[1]==n-1 and ls[i][off:]==("A licensee who—" if sec=="47" else "Any person who—"),"split actor")
        a,b=extra;require(ls[a]==("(a) fails to comply with any condition imposed under subsection ("+("7" if sec=="47" else "9")+") commits an offence; or") and ls[b].startswith("(b) "),"sibling closure")
        label="7" if sec=="47" else "9";mm=REF.search(ls[a])
        require(mm is not None and mm[1]==label and label in inv,"sibling target")
        separate={"actor_scope_anchor":whole(ls,i),"bare_sibling_anchor":whole(ls,a),"sibling_reference_anchor":at(ls,a,0,mm.span()),
                  "sibling_target_label_anchor":inv[label],"sibling_penalty":"not_stated_in_sibling",
                  "express_branch_anchor":whole(ls,b),"cross_branch_penalty_assignment":False}
        v=View(ls,[(b,4)])
    else:
        require(i==n-1,"source cue parent")
        allowed={w["continuation_anchor"]["line"]-1 for w in wraps}
        require(all(j in allowed for j in extra),"unsupported extra lines")
        v=View(ls,[(i,off)]+[(j,0) for j in extra])
    t=v.text;require(t.startswith(prefix),"exact trigger "+act+"/"+sec)
    refs=[]
    for m in REF.finditer(prefix):
        label=m[1];require(label in inv,"target label")
        role="direct_literal_reference"
        if "condition imposed under" in prefix[:m.start()] or "requirement specified under" in prefix[:m.start()]:role="delegated_condition_or_requirement_reference"
        refs.append({"subsection":label,"source_reference_anchor":v.anchor(m.span()),"target_label_anchor":inv[label],
                     "reference_role":role,"operative_duty":"unresolved"})
    require(tuple(x["subsection"] for x in refs)==labels and sum(x["source_reference_anchor"]==q["target_anchor"] and x["subsection"]==q["target"]["subsection"] for x in refs)==1 and q["target"]["section"]==sec,"frozen target")
    tail=t[len(prefix):];tier=None;rate=None
    if kind=="proportional":
        p=" it shall be guilty of an offence and shall on conviction be liable to "
        require(tail==","+p+RATIO,"proportional fine wording")
        start=len(prefix)+len(",")+len(p);needle="one per centum"
        rate={"numerator":1,"denominator":100,"basis":"shortfall","ratio_anchor":v.anchor((start+RATIO.index(needle),start+RATIO.index(needle)+len(needle))),
              "scope_anchor_parts":v.parts((start,len(t))),"fixed_myr_cap":None,
              "time_basis":"day_or_each_day_to_which_charge_relates","automatic_amount_assignment":False}
    elif kind=="bare":
        require(tail==" commits an offence.","bare declaration")
    else:
        p=DECL571 if act=="571" else DECL731;require(tail.startswith(p),"explicit declaration")
        z=len(prefix)+len(p);m=CAP.fullmatch(t,z)
        require(m is not None,"closed sanction grammar "+act+"/"+sec+"/"+str(n))
        fine=value(m["fine"]);cust=value(m["custody"]) if m["custody"] else None;daily=value(m["daily"]) if m["daily"] else None
        if cust is not None:
            unit=m["unit"];require(unit.endswith("s")==(cust!=1),"custody number")
            cust*=12 if unit.startswith("year") else 1
        require((fine,cust,daily)==expected,"numeric control "+act+"/"+sec)
        tier={"fine_upper_ringgit":fine,"custody_upper_months":cust,"daily_upper_ringgit":daily,
              "fine_anchor":v.anchor(m.span("fine")),"custody_anchor":v.anchor(m.span("custody")) if cust is not None else None,
              "custody_unit_anchor":v.anchor(m.span("unit")) if cust is not None else None,"daily_anchor":v.anchor(m.span("daily")) if daily is not None else None,
              "daily_clock_anchor":v.anchor(m.span("clock")) if daily is not None else None,
              "daily_kind":"ceiling" if daily is not None else None,
              "choice":"fine_or_custody_or_both" if cust is not None else "fine_only",
              "sanction_anchor_parts":v.parts(m.span())}
    return {"source_parent_anchor":inv[parent],"trigger_anchor_parts":v.parts((0,len(prefix))),
            "physical_clause_parts":[whole(ls,j) for _,_,j,_ in v.segments],
            "references":refs,"tier":tier,"proportionate_rate":rate,"separate_actor_branches":separate,
            "legal_effect":"unresolved","automatic_penalty_assignment":False,"confirmed_legal_defect":False}
def run(src,d):
    v=d["v140"];st=d["v142"];base=v["cue_overlay"];v112=d["v112"]
    require(v["counts"]["total_bound_cues"]==762 and v["counts"]["remaining_lexical_only_cues"]==356,"v140 baseline")
    require(st["counts"]["cue_exposure_preserved"]==60,"v142 exposure")
    cues={q["id"]:q for q in d["v86"]["cue_ledger"]};roots={r["source_path"]:r for r in d["v93"]["file_root_inventory"]}
    by={r["prior_v86_id"]:r for r in base};stby={r["prior_v86_id"]:r for r in st["cue_review_links"]}
    require(len(cues)==len(base)==len(by)==len(stby)==1283 and set(cues)==set(by)==set(stby),"fixed inventory")
    for r in base:
        s=stby[r["prior_v86_id"]];require(r["id"]==exact_id(r) and s["id"]==exact_id(s) and s["prior_v140_overlay_id"]==r["id"] and not r["legal_replay_eligible"] and not s["legal_replay_eligible"],"prior identity")
    out=[];seen=set();files={}
    for r in v112["residual_reviews"]:
        p=r["source_path"];act=next((a for a,pre in P.items() if p.startswith(pre)),None)
        if not act or by[r["prior_v86_id"]]["disposition"]!="deferred_lexical_profile":continue
        q=cues[r["prior_v86_id"]];sec=q["source_section"];n=q["cue_anchor"]["line"];key=(act,sec,n)
        require(key in F and key not in seen and r["id"]==exact_id(r) and q["id"]==exact_id(q) and q["path"]==p,"fixture lineage")
        f=F[key];root=roots[p];ls,b,h=src.get(p)
        require(root["id"]==exact_id(root) and root["root_state"]=="single_verified_root" and root["file_section"]==sec and b==root["source_blob"]==f[0]==q["blob"]==r["source_blob"] and h==root["source_sha256"],"source pin "+p)
        read(ls,q["cue_anchor"]);read(ls,q["target_anchor"])
        profile=r["profile"];require(sha256("\n".join(ls[j-1] for j in profile["context_lines"]).encode())==profile["context_sha256"],"profile hash")
        inv,wraps=recover_parents(ls,sec,b,WRAPS.get((act,sec)))
        if p not in files:
            fr=finish({"source_path":p,"source_blob":b,"source_sha256":h,"prior_v93_root_id":root["id"],
                       "parent_labels":list(inv),"parent_label_anchors":list(inv.values()),"continuations":wraps,"legal_replay_eligible":False})
            for a in iter_anchors(fr):read(ls,a)
            files[p]=fr
        o=clause(ls,inv,wraps,act,sec,n,q,f)
        for a in iter_anchors(o):read(ls,a)
        out.append(finish({"instrument":act,"section":sec,"source_path":p,"source_blob":b,"source_sha256":h,
            "prior_v86_id":q["id"],"prior_v112_review_id":r["id"],"prior_v140_overlay_id":by[q["id"]]["id"],
            "file_scope_record_id":files[p]["id"],"status_conflict_review_id":stby[q["id"]]["status_conflict_review_id"],
            "disposition":"wrapped_financial_"+f[4],"observation":o,"legal_replay_eligible":False}));seen.add(key)
    require(seen==set(F),"17 fixtures")
    c=Counter(r["disposition"] for r in out);require(c=={"wrapped_financial_explicit":11,"wrapped_financial_proportional":2,"wrapped_financial_bare":4},"dispositions")
    require(sum(len(r["continuations"]) for r in files.values())==6 and sum(bool(r["continuations"]) for r in files.values())==5,"continuation inventory")
    chosen={r["prior_v86_id"]:r for r in out};overlay=[]
    for r in base:
        k=r["prior_v86_id"];x=chosen.get(k);s=stby[k]
        overlay.append(finish({"prior_v140_overlay_id":r["id"],"prior_v142_review_link_id":s["id"],"prior_v86_id":k,
          "disposition":x["disposition"] if x else r["disposition"],"observation_id":x["id"] if x else r["observation_id"],
          "commencement_gate_id":r["commencement_gate_id"],"version_evidence_id":r["version_evidence_id"],
          "metadata_provenance_id":r["metadata_provenance_id"],"metadata_review_id":r["metadata_review_id"],
          "status_conflict_review_id":s["status_conflict_review_id"],"legal_replay_eligible":False}))
    require(len(overlay)==len({r["prior_v86_id"] for r in overlay})==1283 and sum(r["status_conflict_review_id"] is not None for r in overlay)==60,"overlay conservation")
    require(sum(r["commencement_gate_id"] is not None for r in overlay)==22 and sum(r["version_evidence_id"] is not None for r in overlay)==30,"prior guards")
    counts={"original_cues_preserved":1283,"reviewed_cues":17,"new_dispositions":dict(c),"new_bound_cues":11,
         "total_bound_cues":773,"remaining_unbound_cues":510,"remaining_lexical_only_cues":339,
         "source_files_reviewed":len(files),"files_with_recovered_parent_inventory":5,"wrapped_reference_continuations":6,
         "separate_actor_branch_clauses":2,"proportional_fine_observations":2,
         "literal_target_references":sum(len(r["observation"]["references"]) for r in out),
         "status_conflict_guards_preserved":60,"automatic_penalty_assignments":0,"confirmed_legal_defects":0,"legal_replay_eligible":0}
    return counts,out,list(files.values()),overlay
def lean(rows):
    L=["namespace WrappedFinancialV143V144",
       "inductive Outcome where | explicit | proportional | bare deriving DecidableEq",
       "def mayBind (o : Outcome) : Bool := o == Outcome.explicit",
       "theorem proportional_not_fixed : mayBind Outcome.proportional = false := by decide",
       "theorem bare_not_fixed : mayBind Outcome.bare = false := by decide",
       "inductive LabelRole where | parent | continuation deriving DecidableEq",
       "def isParent (l : LabelRole) : Bool := l == LabelRole.parent",
       "theorem no_continuation_parent : isParent LabelRole.continuation = false := by decide",
       "structure Rate where","  numerator : Nat","  denominator : Nat","  fixedCap : Option Nat",
       "def shortfallRate : Rate := ⟨1,100,none⟩",
       "theorem rate_has_no_fixed_cap : shortfallRate.fixedCap = none := rfl",
       "def replayEligible (_ : Outcome) : Bool := false",
       "theorem no_legal_replay (o : Outcome) : replayEligible o = false := rfl",
       "theorem inventory : (773 : Nat) + 510 = 1283 := by decide"]
    states=["Outcome."+r["disposition"].removeprefix("wrapped_financial_") for r in rows]
    L+=["def states : List Outcome := ["+", ".join(states)+"]",
        "theorem reviewed : states.length = 17 := by decide",
        "theorem eleven_bound : (states.filter mayBind).length = 11 := by decide",
        "theorem two_ratios : (states.filter (fun x => x == Outcome.proportional)).length = 2 := by decide",
        "end WrappedFinancialV143V144",""]
    return "\n".join(L)
class Tests(unittest.TestCase):
    def test_virtual(self):
        ls=["(3) Any person who contravenes subsection (1) or","","(2) commits an offence."]
        v=View(ls,[(0,4),(2,0)])
        self.assertEqual(v.text,"Any person who contravenes subsection (1) or (2) commits an offence.")
        m=REF.search(v.text,v.text.index(" or "))
        a=v.anchor(m.span());self.assertEqual(a["line"],3);self.assertEqual(read(ls,a),"(2)")
        self.assertEqual(len(v.parts((0,len(v.text)))),2)
    def test_continuation_recovery(self):
        ls=["# Section 1. Example","","1. (1) First.","","(2) A reference under subsection","","(1) applies."]
        w=("fixture",[(5,7,"(2) A reference under subsection","(1) applies.","1")])
        inv,rows=recover_parents(ls,"1","fixture",w)
        self.assertEqual(list(inv),["1","2"]);self.assertEqual(len(rows),1)
        with self.assertRaises(ValueError):recover_parents(ls,"1","fixture",None)
        with self.assertRaises(ValueError):recover_parents(ls,"1","different",w)
    def test_fixed_cap(self):
        s="a fine not exceeding one million ringgit and, in the case of a continuing offence, to a fine not exceeding one thousand ringgit for each day during which the offence continues after conviction."
        m=CAP.fullmatch(s);self.assertIsNotNone(m);self.assertEqual(value(m["daily"]),1000)
        self.assertIsNone(CAP.fullmatch(s.replace("after conviction","after notice")))
        self.assertIsNone(CAP.fullmatch(RATIO))
        t="a fine not exceeding three million ringgit or to imprisonment for a term not exceeding three years or to both, and in the case of a continuing offence, to a further fine not exceeding three thousand ringgit for each day during which the offence continues after conviction."
        self.assertEqual(value(CAP.fullmatch(t)["daily"]),3000)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    names=("v86","v93","v112","v140","v142")
    for k in names+("output","lean"):p.add_argument("--"+k,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.output,a.lean,*[getattr(a,k) for k in names])),"inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw={k:getattr(a,k).read_bytes() for k in names};d={k:json.loads(v) for k,v in raw.items()}
    for k,v in d.items():require(v["version"]=="v0."+k[1:] and v["corpus_revision"]==PIN and v["research_revision"]==rev,"revision "+k)
    for k in ("v86","v93","v112"):require(d["v140"]["input_hashes"][k]==sha256(raw[k]),"v140 chain")
    require(d["v142"]["input_hashes"]["v140"]==sha256(raw["v140"]),"v142 chain")
    c,rows,files,ov=run(src,d);proof=lean(rows)
    report={"version":"v0.144","research_revision":rev,"corpus_revision":PIN,"input_hashes":{k:sha256(v) for k,v in raw.items()},
          "counts":c,"observations":rows,"physical_scope_records":files,"cue_overlay":ov,"lean_sha256":sha256(proof.encode()),
          "limits":"Exact source-reviewed continuation fixtures, literal sanction wording only. No source mutation, fixed cap for proportional fines, or legal applicability."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(proof)
    print(json.dumps({"counts":c,"report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
