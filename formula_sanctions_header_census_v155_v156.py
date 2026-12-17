#!/usr/bin/env python3
"""v155–156: value-dependent sanction ceilings and reversible header review.

Only two page-image-reviewed header occurrences are excluded from virtual
clause views. All other matches remain lexical candidates. A formula ceiling
is not a fixed ringgit cap or a minimum fine. No penalty is assigned.
"""
from __future__ import annotations
import argparse,json,re,unittest
from pathlib import Path
from collections import Counter
from reference_spans import ROOT,PIN,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id
from root_replay_v109_v110 import read,parent_inventory
from actor_duty_versioned_v117_v118 import at,whole
from nested_actor_tiers_v113_v114 import iter_anchors
from notice_annotated_sanctions_v121_v122 import W,value

P="acts/2001/613-anti-money-laundering-anti-terrorism-financing-anti-restrict/"
PDF="https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/3285881_BI/Act%20613%20(Online%202026).pdf"
HEADER="Financing, Anti-Restricted Activity Financing and Proceeds of Unlawful Activities"
# file suffix, section, source parent, cue line, blob, exact trigger,
# target order, sanction kind, expected custody months, expected daily cap.
F0=[
("004-a","4A","2",5,"610ae04271a5dc01489a5a1569c4883da1856ec4","Any person who contravenes subsection (1)",["1"],"transaction_formula",84,None),
("021","21","4",21,"8179ec2bf7698777f1856932f37b4318508fb42d","Any reporting institution which, or the director, officer or employee of the reporting institution who, contravenes subsection (1A)",["1A"],"fixed_fine",None,None),
("026","26","2",13,"2194af49764137e0a4ff280636fa747f58e035bb","Any person who contravenes subsection (1)",["1"],"fixed_daily",60,3000),
("027","27","2",5,"442429a0e02b08ab705cd84953e4fec096d92bd8","Any person who contravenes subsection (1)",["1"],"fixed_daily",60,3000),
("028-g","28G","2",5,"4888a36ac49e9b07d7778bef3473ccf1a6c28779","Any person who contravenes subsection (1)",["1"],"cash_formula",84,None),
("036","36","3",7,"739ae4d3b339cdc9a3f869e8d3b1ab2fc584e840","Any person who fails to comply with the requirement in subsection (1) or contravenes subsection (2)",["1","2"],"fixed_daily",60,3000),
("051","51","5",33,"f002f6da4eb94a08514e40a221c0c17b30ba1f14","Any person who contravenes subsection (2) or (3) or does any act which results in, or causes, a contravention of subsection (2) or (3)",["2","3","2","3"],"higher_formula",84,5000),
("066-g","66G","5",31,"e34667b4b5a95a3afee440fba3571a0d83060713","Any person who contravenes subsection (4)",["4"],"fixed_daily",60,3000),
("066-j","66J","5",29,"25c8cbda8b7b3d029bce3bc85d0ae6c361afc6be","Any person who contravenes subsection (4)",["4"],"fixed_daily",60,3000)]
F={P+"s-"+x[0]+".md":x[1:] for x in F0}
REVIEWED_HEADERS={P+"s-021.md":(21,[44,45]),P+"s-026.md":(13,[46,47])}
DECL=" commits an offence and shall, on conviction, be liable to "
DECL_ALT=" commits an offence and shall on conviction be liable to "
REF=re.compile(r"\(([1-9]\d*[A-Z]*)\)")
CUST=r" or to imprisonment for a term not exceeding (?P<custody>"+W+r") (?P<unit>years?|months?) or to both"
DAILY=r", and, in the case of a continuing offence, shall in addition be liable to a fine not exceeding (?P<daily>"+W+r") ringgit for (?P<daily_unit>each day or part thereof) (?P<daily_condition>during which the offence continues to be committed)"
FIXED=re.compile(r"a fine not exceeding (?P<fine>"+W+r") ringgit(?:"+CUST+r")?(?:"+DAILY+r")?\.")
BASIS={
"transaction_formula":"the aggregate sum or value of the transaction at the time the offence was committed",
"cash_formula":"the aggregate sum or value of the amount of cash or bearer negotiable instruments at the time the offence was committed",
"higher_formula":"the value of the property in respect of which the Public Prosecutor’s order had been contravened"}
def formula_rx(k):
    start="a fine not exceeding " if k=="higher_formula" else "a fine of not more than "
    r=re.escape(start)+r"(?P<multiple>"+W+r") times (?P<basis>"+re.escape(BASIS[k])+r")"
    if k=="higher_formula":r+=r", or (?P<comparison>"+W+r") ringgit, (?P<higher>whichever is the higher),"
    return re.compile(r+CUST+(DAILY if k=="higher_formula" else "")+r"\.")
def finish(r):r["id"]=exact_id(r);return r
def pinned(src,r):
    require(r["id"]==exact_id(r),"root identity")
    ls,b,h=src.get(r["source_path"]);require(b==r["source_blob"] and h==r["source_sha256"],"source pin "+r["source_path"])
    return ls,b,h
class View:
    """Virtual text with exact physical source spans, no source edit."""
    def __init__(self,ls,segments):
        self.ls=ls;self.text="";self.segments=[]
        for i,a,b in segments:
            s=ls[i][a:b];require(s and s==s.strip(),"segment boundary")
            if self.text:self.text+=" "
            n=len(self.text);self.text+=s;self.segments.append((n,len(self.text),i,a,b))
    def parts(self,span):
        a,b=span;require(0<=a<b<=len(self.text),"virtual bounds")
        out=[]
        for lo,hi,i,z,_ in self.segments:
            x,y=max(lo,a),min(hi,b)
            if x<y:out.append(at(self.ls,i,z,(x-lo,y-lo)))
        require(out and " ".join(read(self.ls,x) for x in out)==self.text[a:b],"physical span reconstruction")
        return out
    def anchor(self,span):
        out=self.parts(span);require(len(out)==1,"atomic span must be contiguous");return out[0]
def header_census(src,roots):
    rows=[]
    for r in sorted(roots,key=lambda x:x["source_path"]):
        p=r["source_path"];ls,b,h=pinned(src,r)
        for i,l in enumerate(ls):
            for m in re.finditer(re.escape(HEADER),l):
                control=p in REVIEWED_HEADERS and i+1==REVIEWED_HEADERS[p][0]
                if control:require(l.endswith(" "+HEADER),"reviewed header boundary")
                rows.append(finish({"source_path":p,"source_blob":b,"source_sha256":h,"prior_v93_root_id":r["id"],
                   "literal_anchor":at(ls,i,0,m.span()),"at_end_of_physical_line":m.end()==len(l),
                   "classification":"page_image_reviewed_header" if control else "unreviewed_literal_header_candidate",
                   "page_image_evidence":{"url":PDF,"printed_pages":REVIEWED_HEADERS[p][1],"image_checked":True} if control else None,
                   "automatic_exclusion":False,"source_mutated":False,"legal_replay_eligible":False}))
        src.cache.pop(p,None)
    require(len(rows)==len({r["id"] for r in rows}),"header inventory")
    require(sum(r["classification"]=="page_image_reviewed_header" for r in rows)==2,"header controls")
    return rows
def clause_view(ls,inv,parent,path,header):
    a=inv[parent];i=a["line"]-1;off=a["span"]["codepoints"][1]+2
    require(ls[i][off-2:off]==") ","parent boundary")
    end=min([x["line"]-1 for x in inv.values() if x["line"]>i+1]+[len(ls)])
    extra=[j for j in range(i+1,end) if ls[j].strip()]
    if header:
        require(header["literal_anchor"]["line"]==i+1 and read(ls,header["literal_anchor"])==HEADER,"header anchor")
        z=header["literal_anchor"]["span"]["codepoints"][0]
        require(ls[i][z-1:z]==" " and ls[i][z:]==HEADER,"header suffix")
        seg=[(i,off,z-1)]
        if path.endswith("s-026.md"):
            require(extra==[14] and ls[14]=="to a fine not exceeding three thousand ringgit for each day or part thereof during which the offence continues to be committed.","reviewed page continuation")
            seg.append((14,0,len(ls[14])))
        else:require(path.endswith("s-021.md") and not extra,"reviewed clause ends")
    else:
        require(not extra and HEADER not in ls[i][off:],"closed original sanction clause")
        seg=[(i,off,len(ls[i]))]
    return View(ls,seg)
def observation(ls,v,f,q,inv,header):
    sec,parent,n,blob,prefix,labels,kind,months,daily=f
    t=v.text;decl=DECL_ALT if kind in ("transaction_formula","cash_formula") else DECL
    require(t.startswith(prefix+decl),"exact trigger "+sec)
    refs=[]
    for j,m in enumerate(REF.finditer(prefix)):
        lab=m[1];require(lab in inv,"target label "+sec)
        role="literal_contravention"
        if sec=="36" and j==0:role="requirement_reference"
        if sec=="51" and j>=2:role="caused_contravention_reference"
        refs.append({"subsection":lab,"reference_role":role,"source_reference_anchor":v.anchor(m.span()),"observed_target_label_anchor":inv[lab],"instantiated_duty":"unresolved"})
    require([r["subsection"] for r in refs]==labels and sum(r["source_reference_anchor"]==q["target_anchor"] and r["subsection"]==q["target"]["subsection"] for r in refs)==1 and q["target"]["section"]==sec,"frozen reference "+sec)
    rx=formula_rx(kind) if kind in BASIS else FIXED
    m=rx.fullmatch(t,len(prefix+decl));require(m is not None,"sanction grammar "+sec)
    g=m.groupdict();cu=value(g["custody"]) if g.get("custody") else None
    if cu is not None:
        u=g["unit"];require(u.endswith("s")==(cu!=1),"custody number")
        cu*=12 if u.startswith("year") else 1
    da=value(g["daily"]) if g.get("daily") else None
    require((cu,da)==(months,daily),"custody/daily fixture "+sec)
    formula=None;fine=None
    if kind in BASIS:
        n=value(m["multiple"]);require(n==5 and read(ls,v.anchor(m.span("basis")))==BASIS[kind],"formula operand")
        floor=value(m["comparison"]) if g.get("comparison") else None
        require(floor==(5000000 if kind=="higher_formula" else None),"higher comparator")
        formula={"operator":"maximum_of_multiplier_and_comparison" if floor is not None else "multiplier",
            "multiplier":n,"basis_kind":kind,"basis_anchor":v.anchor(m.span("basis")),
            "multiplier_anchor":v.anchor(m.span("multiple")),
            "comparison_amount_ringgit":floor,"comparison_anchor":v.anchor(m.span("comparison")) if floor is not None else None,
            "higher_connector_anchor":v.anchor(m.span("higher")) if floor is not None else None,
            "fine_ceiling_depends_on_case_value":True,"fixed_fine_upper_ringgit":None,
            "fine_lower_ringgit":None,"case_value_unresolved":True}
    else:
        fine=value(m["fine"]);require(fine==(1000000 if kind=="fixed_fine" else 3000000),"fine fixture "+sec)
    o={"source_parent_label_anchor":inv[parent],"trigger_anchor_parts":v.parts((0,len(prefix))),
       "declaration_anchor_parts":v.parts((len(prefix),len(prefix+decl))),"references":refs,
       "source_clause_parts":v.parts((0,len(t))),"physical_clause_line_anchors":[whole(ls,i) for _,_,i,_,_ in v.segments],
       "reviewed_excluded_header_id":header["id"] if header else None,
       "fine_upper_ringgit":fine,"fine_anchor":v.anchor(m.span("fine")) if fine is not None else None,
       "value_dependent_ceiling":formula,"custody_upper_months":cu,
       "custody_anchor":v.anchor(m.span("custody")) if cu is not None else None,
       "custody_unit_anchor":v.anchor(m.span("unit")) if cu is not None else None,
       "connective":"fine_or_custody_or_both" if cu is not None else "fine_only",
       "continuing_rate":None if da is None else {"amount_ringgit":da,"amount_kind":"ceiling","amount_anchor":v.anchor(m.span("daily")),
           "unit":"day_or_part_thereof","unit_anchor":v.anchor(m.span("daily_unit")),
           "condition_anchor":v.anchor(m.span("daily_condition")),"clock":"start_not_explicit_in_daily_clause","after_conviction_start_inferred":False},
       "legal_effect":"unresolved","automatic_penalty_assignment":False,"confirmed_statutory_defect":False}
    for a in iter_anchors(o):read(ls,a)
    return o
def run(src,d):
    base=d["v152"]["cue_overlay"];t=d["v154"];by={x["prior_v86_id"]:x for x in base}
    require(t["counts"]["raw_textual_bound_cues_preserved"]==777 and t["counts"]["raw_lexical_only_cues_preserved"]==334,"v154 baseline")
    title={x["prior_v86_id"]:x for x in t["cue_title_links"]};cues={x["id"]:x for x in d["v86"]["cue_ledger"]}
    require(len(base)==len(by)==len(title)==len(cues)==1283 and set(by)==set(title)==set(cues),"cue inventory")
    for x in base:
        y=title[x["prior_v86_id"]]
        require(x["id"]==exact_id(x) and y["id"]==exact_id(y) and y["prior_v152_overlay_id"]==x["id"] and not x["legal_replay_eligible"] and not y["legal_replay_eligible"],"lineage")
        require(x["source_identity_quarantine_id"]==y["source_identity_quarantine_id"],"quarantine preservation")
    roots={r["source_path"]:r for r in d["v93"]["file_root_inventory"] if r["source_path"].startswith(P)}
    require(len(roots)==130,"Act613 inventory")
    headers=header_census(src,roots.values())
    reviewed={r["source_path"]:r for r in headers if r["classification"]=="page_image_reviewed_header"}
    require(set(reviewed)==set(REVIEWED_HEADERS),"reviewed header inventory")
    selected=[r for r in d["v112"]["residual_reviews"] if r["source_path"].startswith(P) and by[r["prior_v86_id"]]["disposition"]=="deferred_lexical_profile"]
    require(len(selected)==9 and {r["source_path"] for r in selected}==set(F),"nine residuals")
    out=[]
    for r in selected:
        p=r["source_path"];f=F[p];sec,parent,n,blob,*_=f
        q=cues[r["prior_v86_id"]];require(r["id"]==exact_id(r) and q["id"]==exact_id(q) and q["path"]==p and q["cue_anchor"]["line"]==n,"fixture identity")
        root=roots[p];ls,b,h=pinned(src,root)
        require(root["root_state"]=="single_verified_root" and root["file_section"]==sec and b==blob==r["source_blob"]==q["blob"],"fixture pin")
        read(ls,q["cue_anchor"]);read(ls,q["target_anchor"])
        profile=r["profile"];require(sha256("\n".join(ls[j-1] for j in profile["context_lines"]).encode())==profile["context_sha256"],"profile replay")
        inv=parent_inventory(ls,sec);require(inv is not None and parent in inv and inv[parent]["line"]==n,"physical parent")
        hdr=reviewed.get(p);v=clause_view(ls,inv,parent,p,hdr);o=observation(ls,v,f,q,inv,hdr)
        out.append(finish({"source_path":p,"source_blob":b,"source_sha256":h,"instrument":"613","section":sec,"prior_v86_id":q["id"],
            "prior_v112_review_id":r["id"],"prior_v152_overlay_id":by[q["id"]]["id"],"title_review_id":title[q["id"]]["title_lineage_review_id"],
            "disposition":"act613_formula_ceiling" if o["value_dependent_ceiling"] else "act613_fixed_explicit",
            "observation":o,"legal_replay_eligible":False}))
    require(Counter(x["disposition"] for x in out)=={"act613_fixed_explicit":6,"act613_formula_ceiling":3},"dispositions")
    require(all(x["title_review_id"] is not None for x in out),"title linkage")
    chosen={r["prior_v86_id"]:r for r in out};overlay=[]
    for x in base:
        k=x["prior_v86_id"];q=chosen.get(k);y=title[k]
        overlay.append(finish({"prior_v152_overlay_id":x["id"],"prior_v154_title_link_id":y["id"],"prior_v86_id":k,
           "disposition":q["disposition"] if q else x["disposition"],"observation_id":q["id"] if q else x["observation_id"],
           "title_lineage_review_id":y["title_lineage_review_id"],
           **{j:x[j] for j in ("scope_recovery_id","source_identity_quarantine_id","edition_label_review_id","identity_census_id","commencement_gate_id","version_evidence_id","metadata_provenance_id","metadata_review_id","status_conflict_review_id")},
           "legal_replay_eligible":False}))
    require(len(overlay)==len({x["prior_v86_id"] for x in overlay})==1283 and sum(x["disposition"]=="deferred_lexical_profile" for x in overlay)==325,"cue conservation")
    require(sum(x["source_identity_quarantine_id"] is not None for x in overlay)==5 and sum(x["title_lineage_review_id"] is not None for x in overlay)==35,"identity guards")
    require(sum(x["status_conflict_review_id"] is not None for x in overlay)==60 and sum(x["commencement_gate_id"] is not None for x in overlay)==22 and sum(x["version_evidence_id"] is not None for x in overlay)==30,"prior guards")
    require(sum(x["observation"]["continuing_rate"] is not None for x in out)==6,"daily controls")
    counts={"act613_principal_files_screened":130,"header_literal_candidates":len(headers),"header_candidate_files":len({x["source_path"] for x in headers}),
       "image_reviewed_header_spans_excluded_from_virtual_views":2,"unreviewed_header_candidates":len(headers)-2,
       "reviewed_cues":9,"new_fixed_bound_cues":6,"value_dependent_ceiling_observations":3,
       "higher_of_ceiling_observations":1,"continuing_rate_observations":6,
       "typed_reference_occurrences":sum(len(x["observation"]["references"]) for x in out),
       "raw_textual_bound_cues":783,"raw_unbound_cues":500,"remaining_lexical_only_cues":325,
       "original_cues_preserved":1283,"identity_quarantined_cues_preserved":5,"title_reviewed_cues_preserved":35,
       "automatic_header_deletions":0,"automatic_penalty_assignments":0,"confirmed_statutory_defects":0,"legal_replay_eligible":0}
    return counts,headers,out,overlay
# Keep the historical meaning of a "raw textual bound" (issue #190).
# A held overlap, dangling condition, or formula-only observation is unbound.
BOUND_DISPOSITIONS=frozenset("""
    prior_bound_preserved new_explicit_observation new_explicit_sanction
    new_literal_sanction_observation explicit actor_duty_explicit
    notice_annotated_explicit nested_actor_explicit financial_predicate_explicit
    licensed_actor_explicit hierarchical_explicit cross_section_explicit
    wrapped_financial_explicit scope_recovered_explicit act613_fixed_explicit
""".split())
UNBOUND_DISPOSITIONS=frozenset("""
    conditional_dependency_preserved deferred_lexical_profile
    additional_bare_offence_declaration explicit_negative_offence_wording
    administrative_remedy_review civil_remedy_review derivative_penalty_review
    bare negative civil wording cross actor_duty_partial actor_duty_civil
    notice_annotated_partial nested_actor_bare licensed_actor_partial
    licensed_actor_malformed hierarchical_overlap_review cross_section_partial_repeat
    cross_section_derivative cross_section_bare cross_section_application
    cross_section_administrative_daily cross_section_refusal wrapped_financial_proportional
    wrapped_financial_bare scope_recovered_bare act613_formula_ceiling
""".split())

def cue_partition(cue_ledger,overlay):
    frozen=[];bound=[];unbound=[]
    for q in cue_ledger:
        require(q["id"]==exact_id(q),"invalid frozen cue ID")
        frozen.append(q["id"])
    for row in overlay:
        require(row["id"]==exact_id(row),"invalid overlay row ID")
        kind=row["disposition"]
        require(kind in BOUND_DISPOSITIONS or kind in UNBOUND_DISPOSITIONS,"unknown disposition "+kind)
        (bound if kind in BOUND_DISPOSITIONS else unbound).append(row["prior_v86_id"])
    require(BOUND_DISPOSITIONS.isdisjoint(UNBOUND_DISPOSITIONS),"overlapping disposition classes")
    expected=Counter(frozen);observed=Counter(bound+unbound)
    require(all(v==1 for v in expected.values()),"duplicate frozen cue ID")
    require(expected==observed,"cue partition has duplicate, omitted, unknown, or overlapping IDs")
    return tuple(sorted(ids) for ids in (frozen,bound,unbound))

def lean_ids(name,ids):
    # exact_id returns canonical 64-digit SHA-256 hex; emit all bits, no truncation.
    require(all(re.fullmatch(r"[0-9a-f]{64}",i) for i in ids),"invalid proof cue ID")
    lines=[", ".join("0x"+i for i in ids[j:j+6]) for j in range(0,len(ids),6)]
    return f"def {name} : List Nat := ["+",\n".join(lines)+"]"

def lean_partition(partition):
    frozen,bound,unbound=partition
    return [
       "def strictlyIncreasing : List Nat → Bool",
       "  | [] | [_] => true",
       "  | a :: b :: t => Nat.blt a b && strictlyIncreasing (b :: t)",
       "def matchesInventory : List Nat → List Nat → List Nat → Bool",
       "  | [], a, b => a.isEmpty && b.isEmpty",
       "  | _ :: _, [], [] => false",
       "  | h :: t, x :: xs, [] => (h == x) && matchesInventory t xs []",
       "  | h :: t, [], y :: ys => (h == y) && matchesInventory t [] ys",
       "  | h :: t, x :: xs, y :: ys =>",
       "    if Nat.blt x y then (h == x) && matchesInventory t xs (y :: ys)",
       "    else (h == y) && matchesInventory t (x :: xs) ys",
       lean_ids("frozenCueIds",frozen),
       lean_ids("rawBoundCueIds",bound),
       lean_ids("rawUnboundCueIds",unbound),
       "theorem frozen_ids_unique : strictlyIncreasing frozenCueIds = true := by decide",
       "theorem exact_cue_partition : matchesInventory frozenCueIds rawBoundCueIds rawUnboundCueIds = true := by decide",
       "theorem inventory : frozenCueIds.length = 1283 ∧ rawBoundCueIds.length = 783 ∧ rawUnboundCueIds.length = 500 := by decide",
    ]

def lean(c,partition):
    return "\n".join(["namespace FormulaSanctionsV155V156",
       "set_option maxRecDepth 20000",
       "set_option maxHeartbeats 1600000",
       "inductive Ceiling where | fixed (amount : Nat) | multiplier (factor : Nat) | higher (factor comparison : Nat)",
       "def fixedCap (c : Ceiling) : Option Nat := match c with | Ceiling.fixed n => some n | _ => none",
       "def eval (c : Ceiling) (v : Nat) : Nat := match c with | Ceiling.fixed n => n | Ceiling.multiplier k => k*v | Ceiling.higher k n => max (k*v) n",
       "theorem multiplier_not_fixed : fixedCap (Ceiling.multiplier 5) = none := rfl",
       "theorem higher_not_fixed : fixedCap (Ceiling.higher 5 5000000) = none := rfl",
       "theorem higher_low_example : eval (Ceiling.higher 5 5000000) 1 = 5000000 := by decide",
       "theorem higher_high_example : eval (Ceiling.higher 5 5000000) 2000000 = 10000000 := by decide",
       "def minimumFine (_ : Ceiling) : Option Nat := none",
       "theorem comparison_not_minimum : minimumFine (Ceiling.higher 5 5000000) = none := rfl",
       "inductive HeaderEvidence where | lexical | pageImage deriving DecidableEq",
       "def mayExcludeFromView (e : HeaderEvidence) : Bool := e == HeaderEvidence.pageImage",
       "theorem lexical_not_excluded : mayExcludeFromView HeaderEvidence.lexical = false := by decide",
       f"theorem header_partition : (2 : Nat) + {c['unreviewed_header_candidates']} = {c['header_literal_candidates']} := by decide",
       *lean_partition(partition),
       "end FormulaSanctionsV155V156",""])
class Tests(unittest.TestCase):
    def test_cue_identity_partition(self):
        frozen=[finish({"fixture":i}) for i in range(4)]
        ids=[x["id"] for x in frozen]
        def row(i,kind):
            return finish({"prior_v86_id":i,"disposition":kind})
        valid=[row(ids[0],"prior_bound_preserved"),row(ids[1],"act613_fixed_explicit"),
               row(ids[2],"act613_formula_ceiling"),row(ids[3],"conditional_dependency_preserved")]
        expected=tuple(map(sorted,(ids,ids[:2],ids[2:])))
        self.assertEqual(cue_partition(frozen,valid),expected)
        self.assertEqual(cue_partition(frozen[::-1],valid[::-1]),expected)
        # A duplicate replacing a different cue leaves both aggregate counts intact.
        duplicates=[valid[0],valid[0],*valid[2:]]
        overlap=[valid[0],row(ids[2],"act613_fixed_explicit"),*valid[2:]]
        outside=[valid[0],row("0"*64,"act613_fixed_explicit"),*valid[2:]]
        for malformed in (duplicates,valid[:-1],overlap,outside):
            with self.subTest(malformed=malformed), self.assertRaisesRegex(ValueError,"cue partition"):
                cue_partition(frozen,malformed)
        with self.assertRaisesRegex(ValueError,"duplicate frozen"):
            cue_partition([frozen[0],*frozen[:-1]],valid)
        with self.assertRaisesRegex(ValueError,"unknown disposition"):
            cue_partition(frozen,[row(ids[0],"future_unreviewed"),*valid[1:]])
        with self.assertRaisesRegex(ValueError,"invalid frozen cue ID"):
            cue_partition([dict(frozen[0],fixture=47),*frozen[1:]],valid)
        with self.assertRaisesRegex(ValueError,"invalid overlay row ID"):
            cue_partition(frozen,[dict(valid[0],disposition="act613_formula_ceiling"),*valid[1:]])
    def test_value_ceiling(self):
        for k in ("transaction_formula","cash_formula"):
            s="a fine of not more than five times "+BASIS[k]+" or to imprisonment for a term not exceeding seven years or to both."
            m=formula_rx(k).fullmatch(s);self.assertIsNotNone(m);self.assertEqual(value(m["multiple"]),5)
            self.assertIsNone(formula_rx(k).fullmatch(s.replace("not more than","not less than")))
    def test_header_view(self):
        ls=["first "+HEADER,"second"]
        v=View(ls,[(0,0,5),(1,0,6)])
        self.assertEqual(v.text,"first second");self.assertEqual(len(v.parts((0,len(v.text)))),2)
        self.assertIn(HEADER,ls[0])
    def test_daily_no_clock_inference(self):
        s="a fine not exceeding three million ringgit or to imprisonment for a term not exceeding five years or to both, and, in the case of a continuing offence, shall in addition be liable to a fine not exceeding three thousand ringgit for each day or part thereof during which the offence continues to be committed."
        m=FIXED.fullmatch(s);self.assertIsNotNone(m);self.assertEqual(value(m["daily"]),3000)
        self.assertIsNone(FIXED.fullmatch(s.replace("continues to be committed","continues after conviction")))
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    names=("v86","v93","v112","v152","v154")
    for k in names+("output","lean"):p.add_argument("--"+k,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.output,a.lean,*[getattr(a,k) for k in names])),"inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw={k:getattr(a,k).read_bytes() for k in names};d={k:json.loads(v) for k,v in raw.items()}
    for k,v in d.items():require(v["version"]=="v0."+k[1:] and v["corpus_revision"]==PIN and v["research_revision"]==rev,"revision "+k)
    require(d["v154"]["input_hashes"]["v152"]==sha256(raw["v152"]),"v154 chain")
    for k in ("v86","v112"):require(d["v152"]["input_hashes"][k]==sha256(raw[k]),"v152 chain")
    c,headers,rows,ov=run(src,d)
    partition=cue_partition(d["v86"]["cue_ledger"],ov)
    names=("original_cues_preserved","raw_textual_bound_cues","raw_unbound_cues")
    require(tuple(map(len,partition))==tuple(c[k] for k in names),"published cue counts")
    proof=lean(c,partition)
    report={"version":"v0.156","research_revision":rev,"corpus_revision":PIN,"input_hashes":{k:sha256(v) for k,v in raw.items()},
      "counts":c,"header_candidates":headers,"observations":rows,"cue_overlay":ov,"lean_sha256":sha256(proof.encode()),
      "limits":"Literal text and manually image-reviewed virtual header exclusions only. Formula ceiling not fixed or minimum fine; no case value, start clock, current law, or penalty assignment. No source mutation."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(proof)
    print(json.dumps({"counts":c,"report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
