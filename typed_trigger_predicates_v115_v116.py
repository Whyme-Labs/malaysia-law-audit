#!/usr/bin/env python3
"""v115–116: scoped typed triggers and partial sanction bounds (Act 671).

Conserve the frozen cue inventory. A delegated instrument is not its enabling
provision; a printed minimum is not a maximum; a civil remedy or negation
is not an affirmative offence. All results are literal evidence only.
"""
from __future__ import annotations
import argparse,json,re,unittest
from collections import Counter
from pathlib import Path
from reference_spans import ROOT,PIN,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id
from direct_offence_coverage_v86 import make_anchor
from compound_offence_v107_v108 import scope_blocks
from root_replay_v109_v110 import read,amount
from nested_actor_tiers_v113_v114 import iter_anchors

ACT="acts/2007/671-capital-markets-and-services/"
# Frozen section / source-line controls for all 33 unsupported trigger cues.
FIX={
 "9":(33,"bare"),"92":(15,"civil"),"97":(17,"civil"),"105":(43,"explicit"),
 "123":(11,"bare"),"139ZC":(11,"bare"),"139ZF":(11,"bare"),"139ZN":(13,"civil"),
 "139ZO":(11,"explicit"),"188":(21,"explicit"),"214A":(45,"cross"),
 "215":(43,"explicit"),"256K":(25,"explicit"),"256Q":(29,"wording"),
 "256ZL":(5,"bare"),"256ZP":(43,"explicit"),"262":(23,"bare"),
 "264":(17,"bare"),"265":(9,"bare"),"267":(19,"bare"),"270":(19,"bare"),
 "273":(67,"negative"),"277":(41,"bare"),"289":(17,"bare"),"292":(21,"bare"),
 "299":(17,"bare"),"300":(27,"negative"),"301":(13,"negative"),
 "305":(35,"bare"),"310":(7,"explicit"),"317A":(7,"explicit"),
 "320A":(11,"explicit"),"325":(19,"bare")}
EXPECTED={
 "105":(None,1000000,None,120,"fine_or_custody_or_both"),
 "139ZO":(None,1000000,None,36,"custody_or_fine_or_both"),
 "188":(1000000,None,None,120,"custody_and_fine"),
 "215":(None,3000000,None,120,"custody_and_fine"),
 "256K":(None,10000000,None,120,"custody_and_fine"),
 "256Q":(None,10000000,None,120,"custody_and_fine"),
 "256ZP":(None,3000000,None,120,"custody_and_fine"),
 "310":(None,50000,None,None,"fine_only"),
 "317A":(None,10000000,24,120,"custody_and_fine"),
 "320A":(None,10000000,24,120,"custody_and_fine"),
 "214A":(None,1000000,None,120,"fine_or_custody_or_both")}
ACTORS=(
 "A stock exchange, derivatives exchange or approved clearing house",
 "Any holder of a Capital Markets Services Licence who carries on the business of dealing in derivatives or fund management in relation to derivatives",
 "A holder of a Capital Markets Services Licence",
 "An officer or an agent of the trustee-manager of a business trust",
 "A recognized self-regulatory organization","A trustee or a management company",
 "A management company","A trustee-manager","A scheme trustee","An employer trustee",
 "A borrower","A trustee","Any person","A person",
)
LABEL=r"\([1-9]\d*[A-Z]*\)"
LIST=LABEL+r"(?:(?:,\s*"+LABEL+r")*(?:,?\s+or\s+"+LABEL+r"))?"
HEAD=re.compile(r"(?P<actor>"+ "|".join(re.escape(x) for x in sorted(ACTORS,key=len,reverse=True))+r") (?P<relative>who|which) contravenes subsection (?P<targets>"+LIST+r")")
DELEGATED=re.compile(r"(?P<join> or )(?P<kind>which contravenes a requirement made under subsection|a written notice made under subsection|any direction made under subsection|any terms or conditions imposed under subsection) (?P<targets>"+LIST+r")")
INTENT="with the intention to deceive a private retirement scheme administrator or an approved private retirement scheme provider"
BARE=" commits an offence."
NEGATIVE=" shall not be guilty of an offence."
DECL=re.compile(r" (?P<wording>commits an offence|commits of an offence)(?P<tail> and shall(?:, on conviction, (?:be liable to |be liable with |be punished with )| be punished on conviction to ))")
WORD=r"[a-z]+(?:[ -][a-z]+)*?"
FINE_MAX=r"a fine not exceeding (?P<fine_upper>"+WORD+r") ringgit"
FINE_MIN=r"a fine of not less than (?P<fine_lower>"+WORD+r") ringgit"
CUSTODY=r"imprisonment for a term not exceeding (?P<custody_upper>"+WORD+r") (?P<upper_unit>years?|months?)"
CUSTODY_RANGE=r"imprisonment for a term which shall not be less than (?P<custody_lower>"+WORD+r") (?P<lower_unit>years?|months?) but not exceeding (?P<custody_upper>"+WORD+r") (?P<upper_unit>years?|months?)"
SANCTIONS=[
 ("fine_only",re.compile(FINE_MAX)),
 ("fine_or_custody_or_both",re.compile(FINE_MAX+r"(?P<connector> or to )"+CUSTODY+r"(?P<both> or to both)")),
 ("custody_or_fine_or_both",re.compile(CUSTODY+r"(?P<connector> or to )"+FINE_MAX+r"(?P<both> or to both)")),
 ("custody_and_fine",re.compile(CUSTODY+r"(?P<connector> and to )"+FINE_MIN)),
 ("custody_and_fine",re.compile(CUSTODY+r"(?P<connector> and (?:shall also |shall )?be liable to )"+FINE_MAX)),
 ("custody_and_fine",re.compile(CUSTODY_RANGE+r"(?P<connector> and be liable to )"+FINE_MAX))]
GOV_REPRINT="https://www.investmalaysia.gov.my/media/qz2ktych/capital-markets-and-services-act-2007.pdf"
SC_AMENDMENT="https://www.sc.com.my/api/documentms/download.ashx?id=569c48aa-ff79-48c2-b61c-0e88a3a458c9"
def finish(r):
    r["id"]=exact_id(r);return r
def at(ls,i,off,span):return make_anchor(ls,i,off+span[0],off+span[1])
def whole(ls,i):return at(ls,i,0,(0,len(ls[i])))
def signature(b):
    return tuple(b[k] for k in ("fine_lower_ringgit","fine_upper_ringgit","custody_lower_months","custody_upper_months","connective"))
def parse_sanction(ls,i,off,t):
    for form,rx in SANCTIONS:
        m=rx.fullmatch(t)
        if not m:continue
        g=m.groupdict();out={};parts={}
        for k in ("fine_lower","fine_upper","custody_lower","custody_upper"):
            n=amount(g[k]) if g.get(k) else None
            if g.get(k) and (n is None or n<=0 or n>1000000000):return None
            if g.get(k):
                parts[k]=at(ls,i,off,m.span(k))
                if k.startswith("custody"):
                    u=k.split("_")[1]+"_unit";parts[u]=at(ls,i,off,m.span(u))
                    n*=12 if g[u].startswith("year") else 1
            out[k+("_ringgit" if k.startswith("fine") else "_months")]=n
        for a,b in ((out["fine_lower_ringgit"],out["fine_upper_ringgit"]),(out["custody_lower_months"],out["custody_upper_months"])):
            if a is not None and b is not None and a>b:return None
        out.update(connective=form,source_anchor=at(ls,i,off,(0,len(t))),amount_parts=parts,
                   connector_anchor=at(ls,i,off,m.span("connector")) if g.get("connector") else None,
                   both_anchor=at(ls,i,off,m.span("both")) if g.get("both") else None)
        return out
    return None
def target_group(ls,i,off,t,span,kind,labels,section,join=None):
    x,y=span;members=[]
    for m in re.finditer(LABEL,t[x:y]):
        label=m[0][1:-1].upper()
        if label not in labels:return None
        members.append({"section":section,"subsection":label,"target_anchor":at(ls,i,off,(x+m.start(),x+m.end())),
                        "label_anchor":labels[label]["parent_anchor"]})
    if not members or len({m["subsection"] for m in members})!=len(members):return None
    return {"predicate_kind":kind,"targets":members,"target_list_anchor":at(ls,i,off,span),"preceding_connector_anchor":join}
def parse_local(ls,i,off,t,labels,section,q):
    m=HEAD.match(t)
    if not m:return None
    first=target_group(ls,i,off,t,m.span("targets"),"direct_contravention",labels,section)
    if first is None or first["targets"][0]["target_anchor"]!=q["target_anchor"]:return None
    if q["target"]!={"section":section,"subsection":first["targets"][0]["subsection"]}:return None
    groups=[first];pos=m.end()
    actor=at(ls,i,off,m.span("actor"));relative=at(ls,i,off,m.span("relative"))
    qualifier=None;actor_qualifier=None
    if " who carries on the business" in m["actor"]:
        start=m.start("actor")+m["actor"].index(" who carries on the business")+1
        actor_qualifier=at(ls,i,off,(start,m.end("actor")))
    while (d:=DELEGATED.match(t,pos)) is not None:
        kind={"which contravenes a requirement made under subsection":"requirement_under",
              "a written notice made under subsection":"written_notice_under",
              "any direction made under subsection":"direction_under",
              "any terms or conditions imposed under subsection":"terms_or_conditions_under"}[d["kind"]]
        group=target_group(ls,i,off,t,d.span("targets"),kind,labels,section,at(ls,i,off,d.span("join")))
        if group is None or len(groups)>=4:return None
        group["predicate_wording_anchor"]=at(ls,i,off,d.span("kind"));groups.append(group);pos=d.end()
    if t[pos:].startswith(" "+INTENT):
        qualifier=at(ls,i,off,(pos+1,pos+1+len(INTENT)));pos+=1+len(INTENT)
    tail=t[pos:];b=None
    if tail==BARE:kind="bare"
    elif tail==NEGATIVE:kind="negative"
    else:
        d=DECL.match(t,pos)
        if not d or not t.endswith("."):return None
        b=parse_sanction(ls,i,off+d.end(),t[d.end():-1])
        if b is None:return None
        kind="wording" if d["wording"]=="commits of an offence" else "explicit"
    return {"kind":kind,"actor_anchor":actor,"actor_relative_anchor":relative,"actor_qualifier_anchor":actor_qualifier,
            "additional_intent_anchor":qualifier,"predicate_groups":groups,"outcome_anchor":at(ls,i,off,(pos,len(t))),
            "sanction":b}
def unique_phrase(ls,indices,phrase):
    matches=[at(ls,i,0,(m.start(),m.end())) for i in indices for m in re.finditer(re.escape(phrase),ls[i])]
    require(len(matches)==1,"unique literal phrase "+phrase)
    return matches[0]
def historical_wording(src,section,path,blob,line):
    ls,b,digest=src.get(path);require(b==blob,"wording pin")
    phrase=unique_phrase(ls,[line-1],"commits of an offence")
    return finish({"instrument":"671","section":section,"source_path":path,"source_blob":b,"source_sha256":digest,
          "phrase_anchor":phrase,"evidence":[{"url":SC_AMENDMENT,"printed_page":52 if section=="256P" else 53,"version":"Act A1437 2012","page_image_checked":True},
            {"url":GOV_REPRINT,"printed_page":393 if section=="256P" else 395,"version":"2021-07-01 reprint","page_image_checked":True}],
          "classification":"historically_source_verified_extra_word","current_edition_page_image_checked":False,
          "legal_effect":"unresolved","confirmed_legal_defect":False,"legal_replay_eligible":False})
def civil(ls,i,block,section,q,labels):
    indices=[i]+block["continuation_lines"]
    require(q["target"]["subsection"] in labels,"civil target")
    # Exact pinned complete clause, with distinct civil remedy observations.
    if section in {"92","139ZN"}:
        require(len(indices)==5,"damages block")
        actor="Where the licensed person" if section=="92" else "If the licenced person"
        phrase=("the licensed person" if section=="92" else "the licenced person")+" shall be liable to pay damages"
        require(ls[i][block["body_offset"]:].startswith(actor+" contravenes subsection (1)"),"civil actor")
        remedy=[unique_phrase(ls,indices,phrase)]
        require(all(ls[j].startswith("("+x+")") for j,x in zip(indices[1:4],"abc")),"civil conditions")
    else:
        require(section=="97" and len(indices)==3,"rescission block")
        remedy=[unique_phrase(ls,[j],"rescind the contract") for j in indices[1:]]
        require(ls[i][block["body_offset"]:].startswith("Where a holder of a Capital Markets Services Licence"),"civil actor")
    # Only a literal remedy, not a proof of no liability elsewhere.
    return {"kind":"civil","source_clause_parts":[whole(ls,j) for j in indices],"remedy_anchors":remedy,
            "target_reference_anchor":q["target_anchor"],"sanction":None}
def run(src,d):
    v112=d["v112"];v114=d["v114"];base=v114["cue_overlay"]
    cues={r["id"]:r for r in d["v86"]["cue_ledger"]};roots={r["source_path"]:r for r in d["v93"]["file_root_inventory"]}
    old={r["prior_v86_id"]:r for r in base};require(len(cues)==len(old)==len(base)==1283 and set(cues)==set(old),"inventory")
    require(all(r["id"]==exact_id(r) and not r["legal_replay_eligible"] for r in base),"v114 identities")
    require(v114["counts"]["total_bound_cues"]==650 and v114["counts"]["unresolved_profile_only_cues"]==511,"v114 counts")
    selected=[r for r in v112["residual_reviews"] if r["source_path"].startswith(ACT) and r["disposition"]=="deferred_lexical_profile" and r["prior_deferred_reason"]=="unsupported_trigger_grammar"]
    require(len(selected)==33,"Act 671 grammar denominator")
    out=[];seen=set();wording=[]
    for r in selected:
        q=cues[r["prior_v86_id"]];p=q["path"];root=roots[p];section=q["source_section"];n=q["cue_anchor"]["line"]
        require(section in FIX and FIX[section][0]==n and section not in seen,"fixture identity");seen.add(section)
        kind=FIX[section][1];require(r["id"]==exact_id(r) and q["id"]==exact_id(q) and old[q["id"]]["disposition"]=="deferred_lexical_profile","lineage")
        ls,b,digest=src.get(p);require(b==r["source_blob"]==q["blob"]==root["source_blob"] and digest==root["source_sha256"],"source pin")
        for a in (q["cue_anchor"],q["target_anchor"]):read(ls,a)
        profile=r["profile"];require(sha256("\n".join(ls[j-1] for j in profile["context_lines"]).encode())==profile["context_sha256"],"profile replay")
        labels=scope_blocks(ls,section,root,None);require(labels is not None,"root scope")
        block=next((x for x in labels.values() if x["line"]==n-1),None);require(block is not None,"parent")
        i=n-1;off=block["body_offset"];t=ls[i][off:];extra=block["continuation_lines"]
        trailing=[]
        if section=="256ZP":
            require([ls[j] for j in extra]==["Division 4","Debentures","Subdivision 1 — Trust deeds, duties of trustees, borrowers, etc."],"trailing division heading")
            trailing=[whole(ls,j) for j in extra];extra=[]
        if kind=="civil":
            o=civil(ls,i,block,section,q,labels)
        elif kind=="cross":
            require(not extra,"cross clause layout")
            h=re.fullmatch(r"Any person who contravenes subsection (?P<first>214\(3\)) or paragraph (?P<second>214A\(4\)\(b\)) commits an offence and shall, on conviction, be liable to (?P<sanction>.+)\.",t)
            require(h is not None,"mixed address fixture")
            a=at(ls,i,off,h.span("first"));require(a==q["target_anchor"],"mixed address cue")
            bnd=parse_sanction(ls,i,off+h.start("sanction"),h["sanction"])
            require(bnd is not None and signature(bnd)==EXPECTED[section],"mixed address amount")
            o={"kind":"cross","sanction":bnd,"mixed_address_review":[
                {"kind":"absolute_subsection","section":"214","subsection":"3","anchor":a},
                {"kind":"absolute_paragraph","section":"214A","subsection":"4","paragraph":"b","anchor":at(ls,i,off,h.span("second"))}],
                "target_resolution":"deferred","source_clause_parts":[whole(ls,i)]}
        else:
            require(not extra,"closed trigger block")
            o=parse_local(ls,i,off,t,labels,section,q)
            require(o is not None and o["kind"]==kind,"trigger fixture "+section)
            if section in EXPECTED:require(signature(o["sanction"])==EXPECTED[section],"numeric fixture "+section)
            o["source_clause_parts"]=[whole(ls,i)]
            if kind=="wording":
                wording.append(historical_wording(src,section,p,b,n));o["wording_review_id"]=wording[-1]["id"]
        o.update(trailing_heading_parts=trailing,source_parent_anchor=block["parent_anchor"],legal_effect="unresolved",
                 automatic_penalty_assignment=False,confirmed_legal_defect=False)
        for a in iter_anchors(o):read(ls,a)
        out.append(finish({"prior_v86_id":q["id"],"prior_v112_review_id":r["id"],"prior_v114_overlay_id":old[q["id"]]["id"],
                "source_path":p,"source_blob":q["blob"],"section":section,"disposition":kind,"observation":o,"legal_replay_eligible":False}))
    require(seen==set(FIX),"fixture coverage")
    wording.append(historical_wording(src,"256P",ACT+"s-256-p.md","de593da313b3c46a24fe11bcce8dc2e52556e6a5",21))
    c=Counter(r["disposition"] for r in out)
    require(c=={"explicit":9,"bare":16,"negative":3,"civil":3,"wording":1,"cross":1},"disposition conservation")
    mapping={r["prior_v86_id"]:r for r in out};overlay=[]
    for r in base:
        q=mapping.get(r["prior_v86_id"])
        overlay.append(finish({"prior_v114_overlay_id":r["id"],"prior_v86_id":r["prior_v86_id"],"disposition":q["disposition"] if q else r["disposition"],
                               "observation_id":q["id"] if q else None,"legal_replay_eligible":False}))
    require(len(overlay)==len({r["prior_v86_id"] for r in overlay})==1283,"overlay count")
    counts={"original_cues_preserved":1283,"reviewed_act671_trigger_cues":33,"new_dispositions":dict(c),
            "new_bound_cues":9,"total_bound_cues":659,"remaining_unbound_cues":624,
            "remaining_lexical_only_cues":478,"historically_verified_wording_anomalies":len(wording),
            "confirmed_legal_defects":0,"automatic_penalty_assignments":0,"legal_replay_eligible":0}
    return counts,out,wording,overlay
def lean_text(c,rows):
    out=["namespace TypedTriggerV115V116",
      "inductive Outcome where | explicitSanction | bareOffence | negativeWording | civilRemedy | malformedWording | mixedAddress deriving DecidableEq",
      "inductive LinkKind where | direct | delegated deriving DecidableEq",
      "structure Bounds where","  lo : Option Nat","  hi : Option Nat",
      "def valid (b : Bounds) : Bool := (match b.lo with | none => true | some n => decide (0 < n)) && (match b.hi with | none => true | some n => decide (0 < n)) && (match b.lo, b.hi with | some l, some h => decide (l ≤ h) | _, _ => true)",
      "def mayBind (o : Outcome) : Bool := o == Outcome.explicitSanction",
      "theorem no_negative_binding : mayBind Outcome.negativeWording = false := by decide",
      "theorem no_civil_binding : mayBind Outcome.civilRemedy = false := by decide",
      "theorem no_malformed_binding : mayBind Outcome.malformedWording = false := by decide",
      "theorem no_mixed_address_binding : mayBind Outcome.mixedAddress = false := by decide",
      "theorem no_bare_binding : mayBind Outcome.bareOffence = false := by decide",
      "theorem direct_not_delegated : LinkKind.direct ≠ LinkKind.delegated := by decide",
      "theorem inventory : (659 : Nat) + 624 = 1283 := by decide"]
    def opt(n):return "none" if n is None else "(some "+str(n)+")"
    table=[];bounds=[];names={"explicit":"explicitSanction","bare":"bareOffence","negative":"negativeWording","civil":"civilRemedy","wording":"malformedWording","cross":"mixedAddress"}
    for r in rows:
        table.append("Outcome."+names[r["disposition"]])
        b=r["observation"]["sanction"]
        if b:
            for p,unit in (("fine","ringgit"),("custody","months")):
                bounds.append("Bounds.mk "+opt(b[p+"_lower_"+unit])+" "+opt(b[p+"_upper_"+unit]))
    out+=["def dispositions : List Outcome := ["+", ".join(table)+"]",
          "def bounds : List Bounds := ["+", ".join(bounds)+"]",
          "theorem review_count : dispositions.length = 33 := by decide",
          "theorem explicit_count : (dispositions.filter mayBind).length = 9 := by decide",
          "theorem valid_bounds : bounds.all valid = true := by decide",
          "theorem lower_only_retained : (Bounds.mk (some 1000000) none).hi = none := rfl",
          "end TypedTriggerV115V116",""]
    return "\n".join(out)
class Tests(unittest.TestCase):
    def test_lower_only(self):
        s="imprisonment for a term not exceeding ten years and to a fine of not less than one million ringgit"
        self.assertEqual(signature(parse_sanction([s],0,0,s)),EXPECTED["188"])
    def test_custody_range(self):
        s="imprisonment for a term which shall not be less than two years but not exceeding ten years and be liable to a fine not exceeding ten million ringgit"
        self.assertEqual(signature(parse_sanction([s],0,0,s)),EXPECTED["317A"])
        self.assertIsNone(parse_sanction([s],0,0,s.replace("two years","twenty years")))
    def test_connectives(self):
        s="a fine not exceeding one million ringgit or to imprisonment for a term not exceeding ten years or to both"
        self.assertEqual(signature(parse_sanction([s],0,0,s)),EXPECTED["105"])
        self.assertIsNone(parse_sanction([s],0,0,s.replace("or to both","and to both")))
    def test_delegated(self):
        s=" or any terms or conditions imposed under subsection (3) or (4)"
        m=DELEGATED.fullmatch(s);self.assertEqual(m["targets"],"(3) or (4)")
        self.assertIsNone(DELEGATED.fullmatch(s.replace("under","contravening")))
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path);names=("v86","v93","v112","v114")
    for k in names+("output","lean"):p.add_argument("--"+k,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.output,a.lean,*[getattr(a,k) for k in names])),"inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw={k:getattr(a,k).read_bytes() for k in names};d={k:json.loads(v) for k,v in raw.items()}
    for k,v in d.items():require(v["version"]=="v0."+k[1:] and v["corpus_revision"]==PIN and v["research_revision"]==rev,"input revision "+k)
    for k in names[:-1]:require(d["v114"]["input_hashes"][k]==sha256(raw[k]),"v114 hash chain")
    c,rows,wording,overlay=run(src,d);lean=lean_text(c,rows)
    report={"version":"v0.116","research_revision":rev,"corpus_revision":PIN,"input_hashes":{k:sha256(v) for k,v in raw.items()},
      "counts":c,"observations":rows,"historical_wording_review":wording,"cue_overlay":overlay,"lean_sha256":sha256(lean.encode()),
      "limits":"Pinned literal evidence; historical page-image corroboration only, no current legal effect or automatic sanction assignment."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(lean)
    print(json.dumps({"counts":c,"report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
