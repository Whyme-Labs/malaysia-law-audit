#!/usr/bin/env python3
"""v89–90: exact interval and continuing-sanction observations, residual profile.

This is a source-text audit, not a determination of sentencing, applicable
law, or the meaning of statutory conditions. No automatic defect promotion.
"""
from __future__ import annotations
import argparse,json,re,unittest
from collections import Counter,defaultdict
from pathlib import Path
from reference_spans import ROOT,PIN,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id
from gap_penalty_replay_v84_v85 import restored,fine_value,observe_target
from direct_offence_coverage_v86 import CUE,CUE_TEXT,ADDRESS,direct_blocks,joined_block,span_parts,target_address
from tiered_sanctions_v87_v88 import ADDRESS_TOKEN,OK_TARGET

ACTOR=r"(?:Any person|A person|Every person|An owner or a licensee|A licensee|An occupier)"
PREFIX=re.compile(r"(?P<actor>"+ACTOR+r")\s+who\s+"+CUE_TEXT+
    r"(?P<more>(?:\s+or\s+"+ADDRESS+r")*)\s+"
    r"(?:(?:commits|is guilty of|shall be guilty of)\s+an?\s+offence\s+and\s+)?"
    r"(?:shall,?\s+on conviction,?\s+be liable to|shall be liable,?\s+on conviction,?\s+to)\s+",re.I)
AMT=r"[a-z0-9 ,\-]+?"
FINE=(r"a fine (?:of\s+)?(?:(?:not less than\s+(?P<lower>"+AMT+r")\s+ringgit"
      r"\s+and\s+not more than\s+(?P<upper>"+AMT+r"))|"
      r"(?P<cap_phrase>not exceeding|not more than)\s+(?P<cap>"+AMT+r"))\s+ringgit")
PRISON=r"imprisonment for a term (?P<term_phrase>not exceeding|not more than)\s+(?P<term>[a-z0-9 -]+?)\s+(?P<unit>years?|months?)"
SANCTIONS=[
 ("fine_only",re.compile(FINE,re.I)),
 ("fine_or_prison_or_both",re.compile(FINE+r"\s+or to\s+"+PRISON+r"\s+or to both",re.I)),
 ("prison_or_fine_or_both",re.compile(PRISON+r"\s+or to\s+"+FINE+r"\s+or to both",re.I)),
 ("fine_and_prison",re.compile(FINE+r"\s+and to\s+"+PRISON,re.I)),
 ("prison_and_fine",re.compile(PRISON+r"\s+and to\s+"+FINE,re.I)),
]
DAILY=re.compile(
    r"(?P<daily_intro>(?:\s+and\s+shall\s+(?:also\s+)?be\s+liable\s+to\s+a\s+further\s+fine|"
    r"(?:,\s+and\s+|\s+and,\s+)in the case of a continuing offence,\s+"
    r"(?:shall,\s+in addition,\s+be liable to a daily fine|to a fine)))"
    r"\s+(?:not exceeding|not more than)\s+(?P<daily_cap>"+AMT+r")\s+ringgit"
    r"\s+for\s+(?P<unit>every day(?: or part of a day)?)\s+during which the offence "
    r"(?:continues|is continued)(?P<after>\s+after conviction)?",re.I)

# Each positive is an actual pinned extraction, not a newly reviewed Gazette.
# Bounds are (explicit lower or None, upper, custody maximum, daily maximum,
# day-or-part flag, after-conviction flag).
CONTROLS={
 "acts/1987/332-copyright/s-043-aa.md":("6b40f7874a40460ce28c356ec6f9c521e8082d88","43AA","2","1",(10000,200000,240,None,None,None)),
 "acts/2015/772-animal-welfare/s-017.md":("416f2b33bf34825ecd9e4239e2828ef56c1943ec","17","2","1",(10000,50000,12,None,None,None)),
 "acts/2015/772-animal-welfare/s-025.md":("668cabaf449f58b96f5c8024f1a78e544a553147","25","5","2",(10000,50000,12,None,None,None)),
 "acts/2002/620-film-censorship/s-005.md":("e3627659f439b95af6844993e288c4e83a663146","5","2","1",(10000,50000,60,None,None,None)),
 "acts/2025/866-online-safety/s-060.md":("206f16ed66569cd710c025e53a1680363973abee","60","3","2",(None,1000000,None,100000,True,True)),
 "acts/2025/866-online-safety/s-061.md":("d4509fc0d3b5032b2b48a21938df0d2c90664afd","61","3","2",(None,1000000,None,100000,True,True)),
 "acts/1993/506-care-centres/s-005.md":("5e4f23af58412d9295de27eba7b4848c37735311","5","2","1",(None,10000,24,1000,False,False)),
 "acts/1990/447-electricity-supply/s-033-d.md":("3d2bc52dc00d276b29e104ed97cf23703c8017f6","33D","2","1",(None,25000,None,500,True,True)),
 "acts/1974/133-street-drainage-and-building/s-056.md":("596cb3ddeb4511b7d38ff36b828945af2f85bbc7","56","2","1",(None,500,None,100,False,True)),
}
NEGATIVES={
 "acts/1959/155-immigration-act-1959-63/s-055-e.md":("592a4101c258f1822a735eb1ba4854c9529eeab5",{"section":"55E","subsection":"1"}),
 "acts/1974/149-pesticides/s-053-a.md":("07144474cf5ed453f2678fd6c77c0c8d707d82b5",{"section":"53A","subsection":"1"}),
}
FLAGS={
 "explicit_fine_range":r"\bfine (?:of )?not less than\b",
 "fine_cap":r"\bfine (?:of )?not (?:exceeding|more than)\b",
 "continuing_offence":r"\b(?:continuing offence|for every day|for each day|daily fine|further fine)\b",
 "repeat_offence":r"\b(?:second or subsequent|first conviction|first offence)\b",
 "fixed_or_other_custody_wording":r"\bimprisonment for (?!a term not (?:exceeding|more than))",
 "imprisonment":r"\bimprisonment\b",
 "entity_specific":r"\b(?:body corporate|individual|licensee|occupier|director|credit facility provider)\b",
 "per_item_or_person":r"\b(?:for each|in respect of each|for every (?!day\b))",
 "multi_target_wording":r"\b(?:subsections|sections)\b|\b(?:section|subsection)\s+(?:\(\d+[a-z]*\)|\d+[a-z]*(?:\(\d+[a-z]*\))?)\s*(?:,|and\b|or\b)",
 "amendment_or_quotation":r"[“”\"]|\b(?:principal Act is amended|following section)\b",
 "conditional_or_exception":r"\b(?:subject to|without reasonable excuse|provided that|unless|notwithstanding|without prejudice)\b",
 "offence_wording":r"\boffence\b",
}

def positive_amount(raw,ceiling=1000000000):
    n=fine_value(raw)
    return n if n is not None and 0<n<=ceiling else None

def parse_base(text):
    for form,rx in SANCTIONS:
        h=rx.fullmatch(text)
        if h is None:continue
        g=h.groupdict()
        low=positive_amount(g["lower"]) if g.get("lower") else None
        high=positive_amount(g.get("upper") or g.get("cap"))
        term=positive_amount(g["term"],1000) if g.get("term") else None
        if high is None or (g.get("lower") and low is None) or (g.get("term") and term is None):return None
        months=None if term is None else term*(12 if g["unit"].lower().startswith("year") else 1)
        return {"literal_form":form,
                "fine_lower_ringgit":low,"fine_upper_ringgit":high,
                "fine_lower_status":"explicit" if low is not None else "not_stated",
                "fine_interval_status":"ordered" if low is not None and low<=high else "inverted_literal_bounds" if low is not None else "maximum_only",
                "imprisonment_max_months":months,
                "amount_ranges":{k:h.span(k) for k in ("lower","upper","cap","term","unit") if g.get(k)}}
    return None

def parse_sentence(text,section):
    if not text.endswith("."):return None
    h=PREFIX.match(text)
    if h is None:return None
    ts=[(h["target"],h.span("target"))]
    for m in ADDRESS_TOKEN.finditer(h["more"]):
        off=h.start("more");ts.append((m[0],(off+m.start(),off+m.end())))
    if len(ts)>8 or len({v.startswith("(") for v,_ in ts})!=1:return None
    targets=[]
    for value,span in ts:
        t=target_address(h["kind"],value,section)
        if t is None:return None
        targets.append({"target":t,"range":span})
    if len({(t["target"]["section"],t["target"]["subsection"]) for t in targets})!=len(targets):return None
    tail=text[h.end():-1];m=DAILY.search(tail)
    if m and m.end()!=len(tail):return None
    base_tail=tail[:m.start()] if m else tail
    base=parse_base(base_tail)
    if base is None:return None
    base["sanction_range"]=(h.end(),h.end()+len(base_tail))
    base["amount_ranges"]={k:(h.end()+a,h.end()+b) for k,(a,b) in base["amount_ranges"].items()}
    daily=None
    if m:
        cap=positive_amount(m["daily_cap"])
        if cap is None:return None
        daily={"maximum_ringgit_per_stated_unit":cap,
               "unit_literal":m["unit"].lower(),
               "part_of_day_explicit":"part" in m["unit"].lower(),
               "after_conviction_explicit":m["after"] is not None,
               "temporal_start_status":"after_conviction_stated" if m["after"] is not None else "start_not_explicit_in_daily_clause",
               "literal_additive":True,
               "clause_range":(h.end()+m.start(),h.end()+m.end()),
               "amount_range":(h.end()+m.start("daily_cap"),h.end()+m.end("daily_cap")),
               "unit_range":(h.end()+m.start("unit"),h.end()+m.end("unit"))}
    return {"actor_literal":h["actor"].lower(),"actor_range":h.span("actor"),
            "verb":h["verb"].lower(),"target_connective":"or" if len(targets)>1 else "single",
            "targets":targets,"base_sanction":base,"continuing_sanction":daily,"cue_range":h.span("target")}

def discover(ls,section):
    out={}
    for lo,hi,m,parent in direct_blocks(ls,section):
        j=joined_block(ls,lo,hi,m)
        if j is None:continue
        text,parts=j;d=parse_sentence(text,section)
        if d is None:continue
        first=span_parts(ls,parts,*d.pop("cue_range"))
        if len(first)!=1:continue
        k=(first[0]["line"],tuple(first[0]["span"]["codepoints"]))
        require(k not in out,"ambiguous first target")
        d["actor_parts"]=span_parts(ls,parts,*d.pop("actor_range"))
        for t in d["targets"]:t["target_parts"]=span_parts(ls,parts,*t.pop("range"))
        b=d["base_sanction"]
        b["sanction_parts"]=span_parts(ls,parts,*b.pop("sanction_range"))
        b["amount_parts"]={n:span_parts(ls,parts,*v) for n,v in b.pop("amount_ranges").items()}
        daily=d["continuing_sanction"]
        if daily:
            for n in ("clause","amount","unit"):
                daily[n+"_parts"]=span_parts(ls,parts,*daily.pop(n+"_range"))
        d.update(source_parent=parent,clause_parts=span_parts(ls,parts,0,len(text)))
        out[k]=d
    return out

def restore_join(ls,parts):
    require(bool(parts),"empty evidence span list")
    return " ".join(restored(ls,p) for p in parts)

def replay_old(ls,r,prior):
    """Validate v88 ID, target/amount spans and stated values, without reclassifying."""
    require(r["id"]==exact_id(r) and prior["id"]==exact_id(prior),"prior ID drift")
    require(r["prior_v86_id"]==prior["id"] and r["source_path"]==prior["path"] and r["source_blob"]==prior["blob"],"prior binding drift")
    cue=restored(ls,prior["cue_anchor"]);restored(ls,prior["target_anchor"])
    h=CUE.fullmatch(cue)
    require(h is not None,"prior lexical cue drift")
    d=r.get("observation")
    if d is None:return 0
    restore_join(ls,d["clause_parts"])
    for t in d["targets"]:
        value=restore_join(ls,t["target_parts"])
        require(target_address(h["kind"],value,prior["source_section"])==t["target"],"v88 target replay drift")
    for tier in d["tiers"]:
        restore_join(ls,tier["sanction_parts"])
        a=tier["amount_parts"]
        if "fine" in a:
            require(fine_value(restore_join(ls,a["fine"]))==tier["fine_max_ringgit"],"v88 fine replay drift")
        else:require(tier["fine_max_ringgit"] is None,"unexpected v88 fine")
        if "term" in a:
            unit=restore_join(ls,a["unit"]).lower()
            value=fine_value(restore_join(ls,a["term"]))
            require(value is not None and value*(12 if unit.startswith("year") else 1)==tier["imprisonment_max_months"],"v88 term replay drift")
        else:require(tier["imprisonment_max_months"] is None,"unexpected v88 term")
        if tier["condition_parts"]:restore_join(ls,tier["condition_parts"])
    return len(d["tiers"])

def profile(ls,prior,blocks):
    line=prior["cue_anchor"]["line"]-1
    candidates=[(lo,hi) for lo,hi,_,_ in blocks if lo<=line<hi]
    scope="cue_line_only"
    excerpt=ls[line]
    if len(candidates)==1:
        lo,hi=candidates[0]
        if hi-lo<=80 and sum(len(s) for s in ls[lo:hi])<=8000:
            excerpt="\n".join(ls[lo:hi]);scope="bounded_extracted_parent_context"
    # Flags overlap intentionally. No claim that a fine in the context
    # governs the cue; all flags are lexical observations.
    return {"context_kind":scope,"context_sha256":sha256(excerpt.encode()),
            "flags":[k for k,v in FLAGS.items() if re.search(v,excerpt,re.I)]}

def overlay(src,v75,v79,v86,v88):
    fs=v75["files"]+v79["additional_files"]
    require(len(fs)==len({f["source_path"] for f in fs})==84351,"file inventory drift")
    bypath={f["source_path"]:f for f in fs};index=defaultdict(list)
    for f in fs:
        i=f["identity"]
        if i["family"]=="act" and i["kind"]=="section" and not i["amending"]:
            index[(f["source_path"].rsplit("/",1)[0],i["number"])].append(f["source_path"])
    old=v86["cue_ledger"];prior={r["id"]:r for r in old}
    require(len(prior)==len(old)==1283,"v86 cue denominator")
    old88=v88["cue_overlay"]
    require(len(old88)==1283 and {r["prior_v86_id"] for r in old88}==set(prior),"v88 coverage")
    require(len({r["id"] for r in old88})==1283,"v88 ID uniqueness")
    bound={"prior_bound_preserved","recovered_closed_clause"}
    old_bound=v88["counts"]["total_bound_cues"]
    require(sum(r["disposition"] in bound for r in old88)==old_bound,"v88 bound denominator")
    bysource=defaultdict(list)
    for r in old88:bysource[r["source_path"]].append(r)
    controls=set();negatives=set();cache={};rows=[];tiers_replayed=0;parsed_replayed=0
    for path,group in sorted(bysource.items()):
        f=bypath[path];ls,blob,digest=src.get(path)
        require((blob,digest)==(f["source_blob"],f["source_sha256"]),"source binding drift")
        section=f["identity"]["number"];ds=discover(ls,section);blocks=direct_blocks(ls,section)
        for r in group:
            p=prior[r["prior_v86_id"]]
            require(blob==r["source_blob"]==p["blob"] and f["id"]==p["file_id"],"cue blob/file drift")
            tiers_replayed+=replay_old(ls,r,p)
            parsed_replayed+=int("observation" in r)
            k=(p["target_anchor"]["line"],tuple(p["target_anchor"]["span"]["codepoints"]))
            d=ds.get(k)
            row={"prior_v88_id":r["id"],"prior_v86_id":p["id"],"source_path":path,"source_blob":blob,
                 "prior_disposition":r["disposition"],"disposition":"prior_bound_preserved" if r["disposition"] in bound else "deferred_retained",
                 "legal_effect":"unresolved","confirmed_legal_defect":False,"legal_replay_eligible":False}
            if d is not None and r["disposition"] not in bound:
                require(d["targets"][0]["target"]==p["target"],"first target drift")
                observations=[]
                for t in d["targets"]:
                    target=t["target"];paths=index[(path.rsplit("/",1)[0],target["section"])]
                    observations.append(observe_target(src,{"path":path,"target":target,"target_section_paths":paths},cache))
                row["observation"]=d;row["target_observations"]=observations
                if not all(t["status"] in OK_TARGET for t in observations):
                    row["disposition"]="parsed_target_unresolved"
                elif d["base_sanction"]["fine_interval_status"]=="inverted_literal_bounds":
                    row["disposition"]="inverted_literal_bounds_review"
                else:row["disposition"]="recovered_closed_clause"
                if path in CONTROLS and d["source_parent"]==CONTROLS[path][2]:
                    pin,s,parent,target,expected=CONTROLS[path]
                    require((blob,section)==(pin,s) and [t["target"] for t in d["targets"]]==[{"section":s,"subsection":target}],"control target drift")
                    b=d["base_sanction"];daily=d["continuing_sanction"]
                    actual=(b["fine_lower_ringgit"],b["fine_upper_ringgit"],b["imprisonment_max_months"],
                            daily["maximum_ringgit_per_stated_unit"] if daily else None,
                            daily["part_of_day_explicit"] if daily else None,
                            daily["after_conviction_explicit"] if daily else None)
                    require(actual==expected and row["disposition"]=="recovered_closed_clause","control sanction drift")
                    controls.add(path)
            if path in NEGATIVES and p["target"]==NEGATIVES[path][1]:
                require(blob==NEGATIVES[path][0] and d is None,"negative control wrongly bound")
                negatives.add(path)
            if row["disposition"] not in ("prior_bound_preserved","recovered_closed_clause"):
                row["residual_profile"]=profile(ls,p,blocks)
            row["id"]=exact_id(row);rows.append(row)
        src.cache.pop(path,None)
    require(controls==set(CONTROLS),"positive control coverage")
    require(negatives==set(NEGATIVES),"negative control coverage")
    require(len(rows)==len({r["id"] for r in rows})==1283,"overlay denominator")
    require({r["prior_v88_id"] for r in rows}=={r["id"] for r in old88},"v88 row preservation")
    require({r["prior_v86_id"] for r in rows}==set(prior),"v86 row preservation")
    c=Counter(r["disposition"] for r in rows)
    require(c["prior_bound_preserved"]==old_bound and sum(c.values())==1283,"prior bound conservation")
    got=[r for r in rows if r["disposition"]=="recovered_closed_clause"]
    residual=[r for r in rows if "residual_profile" in r]
    require(old_bound+len(got)+len(residual)==1283,"residual conservation")
    counts={"prior_cues_preserved":1283,"prior_bound_preserved":old_bound,
            "prior_parsed_observations_replayed":parsed_replayed,"prior_sanction_tiers_replayed":tiers_replayed,
            "newly_bound_clauses":len(got),"total_bound_cues":old_bound+len(got),"remaining_unbound_cues":len(residual),
            "new_explicit_fine_ranges":sum(r["observation"]["base_sanction"]["fine_lower_ringgit"] is not None for r in got),
            "new_continuing_fine_clauses":sum(r["observation"]["continuing_sanction"] is not None for r in got),
            "inverted_literal_bounds_review":c["inverted_literal_bounds_review"],
            "dispositions":dict(c),
            "residual_profile_contexts":dict(Counter(r["residual_profile"]["context_kind"] for r in residual)),
            "residual_overlapping_flags":dict(Counter(flag for r in residual for flag in r["residual_profile"]["flags"])),
            "positive_controls":len(controls),"negative_controls":len(negatives),
            "confirmed_legal_defects":0,"legal_replay_eligible":0}
    return counts,rows

def lean_text(c,rows):
    out=["namespace SanctionBoundsV89V90",
         "inductive AmountScope where | baseFine | dailyFine deriving DecidableEq",
         "theorem distinct_amount_units : AmountScope.baseFine ≠ AmountScope.dailyFine := by decide",
         f"theorem conserved : ({c['total_bound_cues']} : Nat) + {c['remaining_unbound_cues']} = 1283 := by decide"]
    for r in rows:
        if r["disposition"] not in ("recovered_closed_clause","inverted_literal_bounds_review"):continue
        d=r["observation"];b=d["base_sanction"];low=b["fine_lower_ringgit"];high=b["fine_upper_ringgit"]
        if low is not None:
            relation="≤" if low<=high else ">"
            out.append(f"theorem bounds_{r['id']} : ({low} : Nat) {relation} {high} := by decide")
        if d["continuing_sanction"] is not None:
            cap=d["continuing_sanction"]["maximum_ringgit_per_stated_unit"]
            out.append(f"theorem positive_daily_{r['id']} : 0 < ({cap} : Nat) := by decide")
    return "\n".join(out+["end SanctionBoundsV89V90",""])

class Tests(unittest.TestCase):
    def sample(self):
        return "Any person who contravenes subsection (1) commits an offence and shall, on conviction, be liable to a fine of not less than ten thousand ringgit and not more than fifty thousand ringgit or to imprisonment for a term not more than one year or to both."
    def test_range(self):
        d=parse_sentence(self.sample(),"17");self.assertIsNotNone(d)
        self.assertEqual((d["base_sanction"]["fine_lower_ringgit"],d["base_sanction"]["fine_upper_ringgit"],d["base_sanction"]["imprisonment_max_months"]),(10000,50000,12))
        d=parse_sentence(self.sample().replace("not less than ten thousand","not less than sixty thousand"),"17")
        self.assertEqual(d["base_sanction"]["fine_interval_status"],"inverted_literal_bounds")
    def test_daily(self):
        b="A person who contravenes subsection (2) commits an offence and shall, on conviction, be liable to a fine not exceeding one million ringgit"
        d=parse_sentence(b+" and shall be liable to a further fine not exceeding one hundred thousand ringgit for every day or part of a day during which the offence continues after conviction.","60")
        self.assertEqual(d["base_sanction"]["fine_upper_ringgit"],1000000)
        self.assertIsNone(d["base_sanction"]["fine_lower_ringgit"])
        self.assertEqual(d["continuing_sanction"]["maximum_ringgit_per_stated_unit"],100000)
        self.assertTrue(d["continuing_sanction"]["after_conviction_explicit"])
        self.assertTrue(d["continuing_sanction"]["part_of_day_explicit"])
        d=parse_sentence(b+", and in the case of a continuing offence, shall, in addition, be liable to a daily fine not exceeding one thousand ringgit for every day during which the offence continues.","60")
        self.assertFalse(d["continuing_sanction"]["after_conviction_explicit"])
    def test_actor(self):
        d=parse_sentence(self.sample().replace("Any person","An owner or a licensee").replace("shall, on conviction, be liable to","shall be liable on conviction to"),"25")
        self.assertEqual(d["actor_literal"],"an owner or a licensee")
    def test_negative(self):
        for s in (self.sample()[:-1]+" for each person.",self.sample()[:-1]+", and for a second offence, to a fine.",self.sample().replace("subsection (1)","subsection (1) of Act 10"),self.sample().replace("not more than fifty thousand","not more than thirty hundred"),self.sample().replace("subsection (1)","subsection (1) or 2(1)")):
            self.assertIsNone(parse_sentence(s,"17"),s)
    def test_spans(self):
        ls=["# Section 17. Test","17. (1) Duty.","(2) "+self.sample()]
        d=list(discover(ls,"17").values())[0]
        self.assertEqual(restore_join(ls,d["base_sanction"]["amount_parts"]["lower"]),"ten thousand")
        self.assertEqual(restore_join(ls,d["actor_parts"]),"Any person")

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    for n in ("v75","v79","v86","v88","output","lean"):p.add_argument("--"+n,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.v75,a.v79,a.v86,a.v88,a.output,a.lean)),"missing inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw={k:getattr(a,k).read_bytes() for k in ("v75","v79","v86","v88")}
    v75,v79,v86,v88=[json.loads(raw[k]) for k in raw]
    for r,v in ((v75,"v0.75"),(v79,"v0.79"),(v86,"v0.86"),(v88,"v0.88")):
        require(r["version"]==v and r["corpus_revision"]==PIN and r["research_revision"]==rev,"baseline drift")
    require(all(v88["input_hashes"][k]==sha256(raw[k]) for k in ("v75","v79","v86")),"input hash chain")
    fragments=v88["fragment_overlay"]
    require(len(fragments)==2 and all(r["id"]==exact_id(r) for r in fragments),"fragment lineage")
    counts,rows=overlay(src,v75,v79,v86,v88);counts["prior_fragment_records_preserved"]=2
    lean=lean_text(counts,rows)
    report={"version":"v0.90","research_revision":rev,"corpus_revision":PIN,
            "input_hashes":{k:sha256(v) for k,v in raw.items()},"counts":counts,"cue_overlay":rows,
            "preserved_fragment_ids":[r["id"] for r in fragments],
            "lean_sha256":sha256(lean.encode()),
            "limits":"Source-text observations only. Unstated lower bounds are not zero; daily rates are not base fines; profile flags overlap and are not penalty bindings. Inverted literal bounds, if any, require source and legal review."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(lean)
    got=[r for r in rows if r["disposition"]=="recovered_closed_clause"]
    print(json.dumps({"counts":counts,"examples":[{"path":r["source_path"],"parent":r["observation"]["source_parent"],
           "fine_lower":r["observation"]["base_sanction"]["fine_lower_ringgit"],"fine_upper":r["observation"]["base_sanction"]["fine_upper_ringgit"],
           "daily":r["observation"]["continuing_sanction"]["maximum_ringgit_per_stated_unit"] if r["observation"]["continuing_sanction"] else None} for r in got[:15]],
           "inverted_bound_paths":[r["source_path"] for r in rows if r["disposition"]=="inverted_literal_bounds_review"],
           "report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
