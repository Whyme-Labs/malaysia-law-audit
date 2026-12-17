#!/usr/bin/env python3
"""v109–110: finish bounded root recovery and independently replay v108.

No mutation of source, no legal applicability, currentness or sentencing claim.
"""
from __future__ import annotations
import argparse,json,re,unittest
from collections import Counter,defaultdict
from pathlib import Path
from reference_spans import ROOT,PIN,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id,read_span
from direct_offence_coverage_v86 import make_anchor

BILLS="acts/1949/204-bills-of-exchange/s-087.md"
CARE="acts/1993/506-care-centres/s-011-a.md"
MONEY="acts/1951/400-moneylenders/s-005-a.md"
PATENT="acts/1983/291-patents/s-090.md"
FIXTURES={
 BILLS:("4a48931aa5a653b52a9f198c7a0e501cd6449dd9","87","","","The provisions of sections 82 to 86"),
 CARE:("495ce6f8b82d98e251a0943d7b0791d9c793c367","11A","","","For the purposes of this Part,"),
 MONEY:("1f8f6c2a8438477a821ce1a4b34d78ba3fdcd35c","5A","***"," ","(1) An application for a licence"),
}
PATENT_BLOB="a7416f9a5ba11eecf8e1d81f4111bd8639fc2cc1"
ROOT_FORMAT=re.compile(r"^(?P<stars>\*{0,3})(?P<number>[1-9]\d*[A-Za-z]*)\.(?P<gap> ?)(?P<body>\S.*)$")
HEADING=re.compile(r"^# Section (?P<number>[1-9]\d*[A-Za-z]*)\.\s+\S")
NUMBER=re.compile(r"^(?P<stars>\*{0,2})(?P<section>[1-9]\d*[A-Za-z]*)\.\s+\((?P<label>[1-9]\d*[A-Za-z]*)\)\s+")
PARENT=re.compile(r"^\((?P<label>[1-9]\d*[A-Za-z]*)\)\s+")
ROOT_LIKE=re.compile(r"^\s*\*{0,3}[1-9]\d*[A-Za-z]*\.\s*\S")
TARGET=re.compile(r"\(([1-9]\d*[A-Za-z]*)\)")
NOTE="*NOTE—see section 69 of the Patent (Amendment) Act 2022 [Act A1649] w.e.f 18 March 2022 which provides the following provision:"
ONES=dict(zip("one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(),range(1,20)))
TENS=dict(zip("twenty thirty forty fifty sixty seventy eighty ninety".split(),range(20,100,10)))
SMALL=r"(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|(?:twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)(?: (?:one|two|three|four|five|six|seven|eight|nine))?)"
GROUP=r"(?:(?:one|two|three|four|five|six|seven|eight|nine) hundred(?: (?:and )?"+SMALL+r")?|"+SMALL+r")"
WORDS=re.compile(r"(?:(?P<million>"+GROUP+r") million(?: and)?(?: |$))?(?:(?P<thousand>"+GROUP+r") thousand(?: and)?(?: |$))?(?P<remainder>"+GROUP+r")?")

def finish(r):r["id"]=exact_id(r);return r
def read(ls,a):
    n=a["line"]
    require(type(n) is int and 1<=n<=len(ls),"anchor line bounds")
    value=read_span(ls[n-1],a["span"])
    require(sha256(value.encode())==a["text_sha256"],"anchor digest drift")
    return value
def whole(ls,i):return make_anchor(ls,i,0,len(ls[i]))
def inside(a,b):
    x,y=a["span"]["codepoints"];u,v=b["span"]["codepoints"]
    return a["line"]==b["line"] and u<=x<y<=v
def ordered_anchors(anchors):
    return all(a["line"]<b["line"] or (a["line"]==b["line"] and a["span"]["codepoints"][1]<=b["span"]["codepoints"][0]) for a,b in zip(anchors,anchors[1:]))
def amount(raw):
    """Independent grammatical word evaluation, not the discovery parser."""
    if re.fullmatch(r"[1-9][0-9]*|[1-9][0-9]{0,2}(?:,[0-9]{3})+",raw):return int(raw.replace(",",""))
    text=raw.lower().replace("-"," ")
    if text.endswith(" and"):return None
    m=WORDS.fullmatch(text)
    if not m:return None
    def small(s):
        v=0;w=s.split()
        if "hundred" in w:v=ONES[w[0]]*100;w=w[2:]
        for t in w:
            if t!="and":v+=ONES.get(t,TENS.get(t,0))
        return v
    n=sum(small(m[k])*scale for k,scale in (("million",1000000),("thousand",1000),("remainder",1)) if m[k])
    return n if n>0 else None

def recover_format(ls,number):
    if not ls:return None
    h=HEADING.match(ls[0])
    i=next((j for j in range(1,len(ls)) if ls[j].strip()),None)
    if not h or h["number"].upper()!=number or i is None:return None
    m=ROOT_FORMAT.fullmatch(ls[i])
    if not m or m["number"].upper()!=number:return None
    if m["stars"]=="***" and m["gap"]==" " and m["body"].startswith("(1) "):
        kind="triple_annotation"
    elif m["stars"]=="" and m["gap"]=="" and m["body"][0].isupper():
        kind="missing_post_dot_space"
    else:return None
    if any(ROOT_LIKE.match(l) for l in ls[i+1:]):return None
    return {"format":kind,"number":number,"root_line":i+1,"annotation_literal":m["stars"],"separator_literal":m["gap"],
        "number_anchor":make_anchor(ls,i,*m.span("number")),
        "annotation_anchor":make_anchor(ls,i,*m.span("stars")) if m["stars"] else None,
        "body_anchor":make_anchor(ls,i,*m.span("body"))}
def note_record(ls,old):
    r=old["root_observation"]
    require(r["section"]=="90" and len(r["later_root_like_markers"])==1,"patent root markers")
    m=r["later_root_like_markers"][0]
    require(m["section"]=="69" and m["anchor"]["line"]==27 and read(ls,m["anchor"])=="69","patent note marker")
    require(ls[22]==NOTE and ls[24]=="Saving and transitional provisions" and ls[26].startswith("69. (1) "),"note boundary")
    records=[
        {"namespace":"principal_section","instrument":"291","number":"90","parts":[whole(ls,i) for i in range(22) if ls[i].strip()]},
        {"namespace":"appended_amending_act_note","instrument":"A1649","number":"69","parts":[whole(ls,i) for i in range(22,len(ls)) if ls[i].strip()]},
    ]
    cover=Counter((a["line"],j) for row in records for a in row["parts"] for j in range(*a["span"]["codepoints"]))
    wanted={(i+1,j) for i,l in enumerate(ls) for j,c in enumerate(l) if not c.isspace()}
    require(wanted<=set(cover) and all(v==1 for v in cover.values()),"patent source conservation")
    for q in records:
        q.update(source_path=PATENT,source_blob=PATENT_BLOB,qualification="pinned_extraction_note_boundary_only",legal_replay_eligible=False)
        q["id"]=exact_id(q)
    return finish({"prior_root_annotation_id":old["id"],"source_path":PATENT,"source_blob":PATENT_BLOB,
        "note_heading_anchor":whole(ls,22),"note_title_anchor":whole(ls,24),"records":records,
        "nonwhitespace_characters_preserved":len(wanted),"source_review":"original_page_images_not_reviewed",
        "disposition":"explicit_instrument_qualified_note","legal_replay_eligible":False})
def roots_overlay(src,v93,v102):
    old=v102["root_annotation_overlay"];base={r["id"]:r for r in v93["file_root_inventory"]}
    require(len(old)==len({r["id"] for r in old})==77,"root denominator")
    require({r["prior_root_id"] for r in old}=={r["id"] for r in base.values() if r["root_state"]=="initial_root_unconfirmed"},"root lineage")
    rows=[];seen=set();note=None
    for r in old:
        p=r["source_path"];ls,blob,digest=src.get(p);b=base[r["prior_root_id"]]
        require(r["id"]==exact_id(r) and b["id"]==exact_id(b),"root ID")
        require(blob==r["source_blob"]==b["source_blob"] and digest==r["source_sha256"]==b["source_sha256"],"root source pin")
        row={"prior_annotation_id":r["id"],"prior_root_id":b["id"],"source_path":p,"source_blob":blob,
            "source_sha256":digest,"file_section":r["file_section"],"legal_replay_eligible":False}
        if r["disposition"]=="annotated_root_observed":
            q=r["root_observation"]
            require(read(ls,q["annotation_anchor"])==q["annotation_literal"] and read(ls,q["section_anchor"]).upper()==r["file_section"],"annotated root replay")
            for m in q["later_root_like_markers"]:require(read(ls,m["anchor"]).upper()==m["section"],"later marker replay")
            if q["later_root_like_markers"]:
                require(p==PATENT and blob==PATENT_BLOB and note is None,"unexpected note root")
                note=note_record(ls,r)
                row.update(disposition="prior_root_preserved_note_separated",note_record_id=note["id"])
            else:row["disposition"]="prior_annotated_root_preserved"
        else:
            require(r["disposition"]=="unconfirmed_root_retained" and p in FIXTURES,"unexpected unconfirmed root")
            expected,number,stars,gap,prefix=FIXTURES[p]
            q=recover_format(ls,number)
            require(blob==expected and r["file_section"]==number and q is not None,"format fixture")
            require(q["root_line"]==3 and q["annotation_literal"]==stars and q["separator_literal"]==gap and read(ls,q["body_anchor"]).startswith(prefix),"format evidence")
            if p in (BILLS,CARE):
                require(sum(bool(l.strip()) for l in ls)==2,"standalone root fixture")
            else:
                require([PARENT.match(l)["label"] for l in ls[3:] if PARENT.match(l)]==["2","3","4"],"triple annotation parents")
            row.update(disposition="new_root_address_observed",observation=q,qualification="pinned_extraction_format_only")
            seen.add(p)
        rows.append(finish(row));src.cache.pop(p,None)
    require(seen==set(FIXTURES) and note is not None,"root fixture coverage")
    c=Counter(r["disposition"] for r in rows)
    require(c=={"prior_annotated_root_preserved":73,"prior_root_preserved_note_separated":1,"new_root_address_observed":3},"root dispositions")
    return rows,note

def parent_inventory(ls,section):
    # Independent physical-line check; no calls into v108's scope/parser.
    h=HEADING.match(ls[0]) if ls else None
    i=next((j for j in range(1,len(ls)) if ls[j].strip()),None)
    if not h or h["number"].upper()!=section or i is None:return None
    m=NUMBER.match(ls[i])
    if not m or m["section"].upper()!=section or m["label"]!="1":return None
    rows=[("1",make_anchor(ls,i,*m.span("label")))]
    for j in range(i+1,len(ls)):
        if ROOT_LIKE.match(ls[j]):return None
        p=PARENT.match(ls[j])
        if p:rows.append((p["label"].upper(),make_anchor(ls,j,*p.span("label"))))
    if len({k for k,a in rows})!=len(rows):return None
    return dict(rows)

def verify_tier(ls,t,parts):
    a=t["source_anchor"];s=read(ls,a)
    require(any(inside(a,p) for p in parts),"sanction outside clause")
    ap=t["amount_parts"]
    require(all(inside(v,a) for v in ap.values()),"amount outside sanction")
    require(("upper" in ap) != ("cap" in ap),"fine upper token cardinality")
    hi=amount(read(ls,ap.get("upper") or ap["cap"]))
    lo=amount(read(ls,ap["lower"])) if "lower" in ap else None
    custody=None
    require(("term" in ap)==("unit" in ap),"custody token cardinality")
    if "term" in ap:
        unit=read(ls,ap["unit"]).lower();term=amount(read(ls,ap["term"]))
        require(unit in ("year","years","month","months") and term is not None,"custody amount")
        custody=term*(12 if unit.startswith("year") else 1)
    require(hi is not None and hi>0 and (lo is None or 0<lo<=hi),"fine interval")
    require((lo,hi,custody)==(t["fine_lower_ringgit"],t["fine_upper_ringgit"],t["imprisonment_max_months"]),"independent sanction amount drift")
    require((t["tier"]=="second_or_subsequent")==bool(t["repeat_condition"]),"repeat scope")
    if t["repeat_condition"]:
        rep=t["repeat_condition"]
        require(read(ls,rep).lower()=="for a second or subsequent offence" and rep["line"]==a["line"] and ordered_anchors([rep,a]),"repeat condition drift")
    actor=t["actor_branch"]
    if actor:
        aa=actor["condition_anchor"]
        require(read(ls,aa).lower()==actor["condition_literal"] and aa["line"]==a["line"] and ordered_anchors([aa,a]),"actor condition drift")
        require(ls[a["line"]-1].startswith("("+actor["printed_label"]+") ") and ls[a["line"]-1].endswith(actor["literal_terminal_connector"]),"branch connector drift")
    literal=t["literal_form"]
    if custody is None:require(literal=="fine_only" and "imprisonment" not in s.lower(),"fine form drift")
    else:
        require("imprisonment" in s.lower(),"custody form missing")
        # Do not turn a plain textual 'or' into an exclusive legal choice.
        require(("or_both" in literal)==("or to both" in s.lower()),"explicit both drift")
    return {"fine_lower":lo,"fine_upper":hi,"custody_months":custody,
            "tier":t["tier"],"literal_form":literal,
            "actor_condition":actor["condition_literal"] if actor else None}

def replay_clause(src,r,cues,root):
    require(r["id"]==exact_id(r) and root["id"]==exact_id(root),"clause/root identity")
    p=r["source_path"];ls,blob,digest=src.get(p);o=r["observation"]
    require(blob==r["source_blob"]==root["source_blob"] and digest==r["source_sha256"]==root["source_sha256"],"clause source binding")
    section=r["source_address"]["section"];parent=r["source_address"]["subsection"]
    require(section==root["file_section"] and r["source_root_id"]==root["id"],"clause root binding")
    labels=parent_inventory(ls,section)
    require(labels is not None and parent in labels and labels[parent]==o["source_parent_anchor"],"parent inventory drift")
    require(list(o["other_parent_anchors"])==[a for k,a in labels.items() if k!=parent],"other parents drift")
    parts=o["source_clause_parts"];require(len(parts) in (1,3) and ordered_anchors(parts),"clause parts")
    n=labels[parent]["line"];next_line=next((a["line"] for a in labels.values() if a["line"]>n),len(ls)+1)
    expected=[whole(ls,i) for i in range(n-1,next_line-1) if ls[i].strip()]
    require(parts==expected,"closed subsection text conservation")
    require(all(read(ls,a)==ls[a["line"]-1] for a in parts),"whole clause replay")
    first=parts[0]
    decl=o["declaration_anchor"];read(ls,decl);require(inside(decl,first),"declaration scope")
    q=o["qualifier_anchor"]
    if q:require(read(ls,q).lower().startswith("subject to ") and inside(q,first),"qualifier scope")
    groups=o["actor_target_groups"];triggers=[g["trigger_anchor"] for g in groups]
    require(groups and ordered_anchors(triggers+[decl]),"actor trigger scope")
    require(len(o["group_connectors"])==len(groups)-1,"group connector count")
    for a,b,c in zip(triggers,triggers[1:],o["group_connectors"]):
        require(read(ls,c["anchor"]).lower()==c["literal"] and c["literal"] in ("and","or") and ordered_anchors([a,c["anchor"],b]),"group connector drift")
    seen=[];edges=[]
    for g in groups:
        k=g["prior_v86_id"];cue=cues[k]
        require(cue["id"]==exact_id(cue) and cue["path"]==p and cue["blob"]==blob,"cue source drift")
        require(read(ls,g["subject_anchor"]).lower()==g["subject_literal"] and inside(g["subject_anchor"],g["trigger_anchor"]),"actor span drift")
        trigger=read(ls,g["trigger_anchor"])
        require(inside(g["trigger_anchor"],first) and g["verb_literal"] in trigger.lower(),"trigger verb drift")
        hits=list(TARGET.finditer(trigger))
        ts=g["targets"]
        require(len(hits)==len(ts)>0,"target list replay")
        for hit,t in zip(hits,ts):
            off=g["trigger_anchor"]["span"]["codepoints"][0]
            a=make_anchor(ls,n-1,off+hit.start(),off+hit.end())
            label=hit[1].upper()
            require(a==t["target_anchor"] and t["subsection"]==label and t["section"]==section and label in labels and labels[label]==t["observed_label_anchor"],"independent target binding")
            edges.append([section,label])
        require(ts[0]["target_anchor"]==cue["target_anchor"] and cue["target"]=={"section":section,"subsection":ts[0]["subsection"]},"cue bijection")
        require(inside(cue["cue_anchor"],g["trigger_anchor"]),"cue outside trigger")
        read(ls,cue["cue_anchor"]);seen.append(k)
    require(seen==r["prior_v86_ids"] and len(seen)==len(set(seen)),"clause cue IDs")
    tiers=[verify_tier(ls,t,parts) for t in o["sanction_tiers"]]
    require(tiers and ordered_anchors([t["source_anchor"] for t in o["sanction_tiers"]]),"tier order")
    if o["grammar"]=="closed_actor_condition_branches":
        a={t["actor_branch"]["printed_label"]:t["actor_branch"]["condition_literal"] for t in o["sanction_tiers"]}
        require(set(a)=={"a","b"} and a["b"]==a["a"].replace("is a ","is not a ",1),"complementary actor scope")
    else:require(o["grammar"]=="closed_single_line" and all(t["actor_branch"] is None for t in o["sanction_tiers"]),"branch scope")
    d=o["continuing_sanction"];rate=None
    if d:
        a=d["source_anchor"];s=read(ls,a)
        require(any(inside(a,p) for p in parts) and inside(d["amount_anchor"],a) and inside(d["unit_anchor"],a),"daily scope")
        cap=amount(read(ls,d["amount_anchor"]));unit=read(ls,d["unit_anchor"]).lower()
        require(cap==d["maximum_ringgit_per_stated_unit"] and cap>0 and unit==d["unit_literal"],"daily values")
        require(("after conviction" in s.lower())==d["after_conviction_explicit"] and ("part" in unit)==d["part_of_day_explicit"],"daily qualifier")
        rate={"cap":cap,"unit":unit,"after_conviction":d["after_conviction_explicit"]}
    src.cache.pop(p,None)
    return finish({"prior_clause_id":r["id"],"source_path":p,"source_blob":blob,"source_address":r["source_address"],
        "prior_cue_ids":seen,"edges":edges,"tiers":tiers,"daily":rate,"qualifier_observed":q is not None,
        "group_connectors":[c["literal"] for c in o["group_connectors"]],"legal_replay_eligible":False})

def replay(src,v86,v93,v104,v108):
    cues={q["id"]:q for q in v86["cue_ledger"]};roots={r["source_path"]:r for r in v93["file_root_inventory"]}
    prior=v108["cue_overlay"];clauses=v108["explicit_clause_observations"]
    require(len(cues)==len(prior)==len({q["id"] for q in prior})==1283 and {q["prior_v86_id"] for q in prior}==set(cues),"cue denominator")
    require(len({r["id"] for r in clauses})==len(clauses),"clause uniqueness")
    dependencies={r["prior_v86_id"]:r["id"] for r in v104["conditional_offence_dependencies"]}
    require(len(dependencies)==94,"conditional denominator")
    c=Counter(q["disposition"] for q in prior)
    counts=v108["counts"]
    require(c=={"prior_bound_preserved":441,"conditional_dependency_preserved":94,"new_explicit_observation":counts["new_bound_cues"],"deferred_retained":counts["other_residual_remaining"]},"partition drift")
    mapping={}
    for q in prior:
        require(q["id"]==exact_id(q),"cue overlay ID")
        a=cues[q["prior_v86_id"]];require(q["source_path"]==a["path"] and q["source_blob"]==a["blob"],"cue overlay binding")
        if q["disposition"]=="conditional_dependency_preserved":require(dependencies[q["prior_v86_id"]]==q["observation_id"],"fallback link drift")
        elif q["disposition"]=="new_explicit_observation":mapping[q["prior_v86_id"]]=q["observation_id"]
    rows=[];seen=set()
    for r in clauses:
        q=replay_clause(src,r,cues,roots[r["source_path"]])
        for k in q["prior_cue_ids"]:
            require(k not in seen and mapping[k]==r["id"],"cue/group bijection")
            seen.add(k)
        rows.append(q)
    require(seen==set(mapping),"recovered cue conservation")
    require(len(rows)==counts["new_distinct_clauses"] and sum(len(r["edges"]) for r in rows)==counts["new_target_edges"] and sum(len(r["tiers"]) for r in rows)==counts["new_sanction_tiers"],"independent aggregate mismatch")
    require(sum(r["daily"] is not None for r in rows)==counts["new_continuing_clauses"],"daily count drift")
    return rows,{"prior_cues_replayed":1283,"new_cues_replayed":len(seen),"new_clauses_replayed":len(rows),
        "new_target_edges_replayed":sum(len(r["edges"]) for r in rows),"new_sanction_tiers_replayed":sum(len(r["tiers"]) for r in rows),
        "new_continuing_clauses_replayed":sum(r["daily"] is not None for r in rows),"conditional_dependencies_preserved":94,
        "total_bound_cues":counts["total_bound_cues"],"remaining_unbound_cues":counts["remaining_unbound_cues"],
        "other_residual_remaining":counts["other_residual_remaining"]}

def lean_text(c,rows):
    out=["namespace RootReplayV109V110",
        "inductive NamespaceKind where | principal | amendingNote deriving DecidableEq",
        "structure Address where", "  instrument : String", "  namespaceKind : NamespaceKind", "  sectionNumber : String", "  deriving DecidableEq",
        "theorem patent_note_not_principal : (⟨\"A1649\", .amendingNote, \"69\"⟩ : Address) ≠ ⟨\"291\", .principal, \"69\"⟩ := by decide",
        "theorem root_inventory : (74 : Nat) + 3 = 77 := by decide",
        f"theorem cue_inventory : ({c['total_bound_cues']} : Nat) + {c['remaining_unbound_cues']} = 1283 := by decide",
        "structure Sanction where", "  fineLower : Option Nat", "  fineUpper : Nat", "  custody : Option Nat", "  actorCondition : Option String", "  repeatTier : Bool",
        "def valid (s : Sanction) : Bool := decide (0 < s.fineUpper) && (match s.fineLower with | none => true | some n => decide (0 < n ∧ n ≤ s.fineUpper)) && (match s.custody with | none => true | some n => decide (0 < n))"]
    def opt(n):return "none" if n is None else "(some "+str(n)+")"
    for i,r in enumerate(rows):
        name=f"tiers_{i}"
        xs=[]
        for t in r["tiers"]:
            actor="none" if t["actor_condition"] is None else "(some "+json.dumps(t["actor_condition"])+")"
            xs.append("⟨"+", ".join([opt(t["fine_lower"]),str(t["fine_upper"]),opt(t["custody_months"]),actor,"true" if t["tier"]=="second_or_subsequent" else "false"])+"⟩")
        out.extend([f"def {name} : List Sanction := ["+", ".join(xs)+"]",f"theorem {name}_valid : {name}.all valid = true := by decide"])
    return "\n".join(out+["end RootReplayV109V110",""])

class Tests(unittest.TestCase):
    def test_formats(self):
        self.assertEqual(recover_format(["# Section 87. Saving","87.The provisions"],"87")["format"],"missing_post_dot_space")
        self.assertEqual(recover_format(["# Section 5A. Licence","***5a. (1) Duty."],"5A")["annotation_literal"],"***")
        for l in ("****5a. (1) Duty.","***5b. (1) Duty.","5a. normal"):
            self.assertIsNone(recover_format(["# Section 5A. Licence",l],"5A"))
        self.assertIsNone(recover_format(["# Section 87. Saving","87.Text","88. Other"],"87"))
    def test_amount(self):
        for s,n in [("1,500",1500),("twenty-five million",25000000),("one million two hundred and fifty thousand",1250000),("five hundred",500),("six",6),("one thousand and one",1001)]:
            self.assertEqual(amount(s),n)
        for s in ("million","one thousand thousand","one and two","one thousand and","zero","10,00"):
            self.assertIsNone(amount(s),s)
    def test_parent(self):
        ls=["# Section 5. Test","5. (1) Duty.","(1A) Other.","(2) Offence."]
        self.assertEqual(list(parent_inventory(ls,"5")),["1","1A","2"])
        self.assertIsNone(parent_inventory(ls+["(2) Duplicate."],"5"))
        self.assertIsNone(parent_inventory(ls+["6. (1) Other."],"5"))
    def test_order(self):
        ls=["abcdef"]
        a=make_anchor(ls,0,0,3);b=make_anchor(ls,0,3,6);c=make_anchor(ls,0,2,5)
        self.assertTrue(ordered_anchors([a,b]));self.assertFalse(ordered_anchors([a,c]))
        self.assertFalse(inside(c,a))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    names=("v86","v93","v102","v104","v108")
    for k in names+("output","lean"):p.add_argument("--"+k,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.output,a.lean,*[getattr(a,k) for k in names])),"missing inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw={k:getattr(a,k).read_bytes() for k in names};d={k:json.loads(v) for k,v in raw.items()}
    for k,v in d.items():require(v["version"]=="v0."+k[1:] and v["corpus_revision"]==PIN and v["research_revision"]==rev,"baseline drift "+k)
    for k in names[:-1]:require(d["v108"]["input_hashes"][k]==sha256(raw[k]),"v108 hash chain "+k)
    roots,note=roots_overlay(src,d["v93"],d["v102"]);rows,counts=replay(src,d["v86"],d["v93"],d["v104"],d["v108"])
    counts.update(root_queue_preserved=77,new_root_addresses=3,previous_root_addresses_preserved=74,initial_root_queue_remaining=0,
        patent_note_records=2,patent_note_nonwhitespace_characters=note["nonwhitespace_characters_preserved"],confirmed_legal_defects=0,legal_replay_eligible=0)
    lean=lean_text(counts,rows)
    report={"version":"v0.110","research_revision":rev,"corpus_revision":PIN,"input_hashes":{k:sha256(v) for k,v in raw.items()},
        "counts":counts,"root_format_overlay":roots,"patent_note_record":note,"independent_clause_replay":rows,"lean_sha256":sha256(lean.encode()),
        "limits":"Bounded extraction address recovery and independent lexical/amount/span replay. No original page-image claim, legal applicability or source mutation."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(lean)
    print(json.dumps({"counts":counts,"recovered_roots":[r["source_path"] for r in roots if r["disposition"]=="new_root_address_observed"],"report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
