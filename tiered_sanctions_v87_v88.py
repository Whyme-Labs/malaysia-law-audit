#!/usr/bin/env python3
"""v87–88: closed alternative/tiered sanctions and residual fragment review.
Source-local extraction observations only; no determination of legal effect.
"""
from __future__ import annotations
import argparse,json,re,unittest
from collections import Counter,defaultdict
from pathlib import Path
from reference_spans import ROOT,PIN,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id
from gap_penalty_replay_v84_v85 import restored,fine_value,observe_target
from direct_offence_coverage_v86 import CUE_TEXT,ADDRESS,direct_blocks,joined_block,span_parts,target_address

BASE=r"(?:Any|A|Every)\s+person\s+who\s+"+CUE_TEXT+r"(?P<more>(?:\s+or\s+"+ADDRESS+r")*)"
CONVICTION=r"\s+(?:(?:commits|is guilty of|shall be guilty of)\s+an?\s+offence\s+and\s+)?shall,?\s+on conviction,?\s+be liable to\s+"
AMT=r"[a-z0-9 ,\-]+?"
TERM=r"[a-z0-9 -]+?"
FINE=r"a fine not exceeding\s+(?P<fine>"+AMT+r")\s+ringgit"
PRISON=r"imprisonment for a term not exceeding\s+(?P<term>"+TERM+r")\s+(?P<unit>years?|months?)"
REPEAT=re.compile(r",\s+and\s+(?P<condition>for a second or subsequent offence|in the case of a second or subsequent conviction),?\s+to\s+",re.I)
HEAD=re.compile(BASE+CONVICTION,re.I)
SANCTIONS=[
 ("fine_only",re.compile(FINE,re.I)),
 ("fine_or_prison_or_both",re.compile(FINE+r"\s+or to\s+"+PRISON+r"\s+or to both",re.I)),
 ("prison_or_fine_or_both",re.compile(PRISON+r"\s+or to\s+"+FINE+r"\s+or to both",re.I)),
 ("fine_and_prison",re.compile(FINE+r"\s+and to\s+"+PRISON,re.I)),
 ("prison_and_fine",re.compile(PRISON+r"\s+and to\s+"+FINE,re.I)),
 ("prison_only",re.compile(PRISON,re.I)),
]
ADDRESS_TOKEN=re.compile(ADDRESS)
OK_TARGET={"section_heading_and_body_observed","subsection_label_observed"}
CONTROLS={
 "acts/2009/698-feed/s-017.md":("22639fa45cbd413b43b414087526d5dcd1dbc367","17","2",[("17","1")],[(50000,12),(100000,24)]),
 "acts/2009/698-feed/s-019.md":("b9cac81228747926f589a19d3ecbcf1f914dba43","19","2",[("19","1")],[(100000,24),(200000,48)]),
 "acts/1953/647-animals/s-038.md":("e5d274be1399dcba8951e25bec108d0512594f65","38","8",[("38","1"),("38","6")],[(5000,None)]),
 "acts/1960/206-arms/s-023.md":("25f7cac235703467fc2fbd9f520d903ee4109e23","23","1",[("15","1"),("19","1")],[(10000,84)]),
}
INDIA="subsidiary/2012/pua-0338-double-taxation-relief-the-government-of-the-republic-of-ind/para-005.md"
LOAN="subsidiary/2021/pua-0071-loans-guarantee-bodies-corporate-remission-of-tax-and-stamp/para-003.md"

def parse_sanction(text):
    for form,rx in SANCTIONS:
        h=rx.fullmatch(text)
        if h is None:continue
        g=h.groupdict()
        fine=fine_value(g["fine"]) if g.get("fine") else None
        term=fine_value(g["term"]) if g.get("term") else None
        if (g.get("fine") and not (fine is not None and 0<fine<=1000000000)) or (g.get("term") and not (term is not None and 0<term<=1000)):
            return None
        months=None if term is None else term*(12 if g["unit"].lower().startswith("year") else 1)
        return {"literal_form":form,"fine_max_ringgit":fine,"imprisonment_max_months":months,
                "amount_ranges":{k:h.span(k) for k in ("fine","term","unit") if g.get(k)}}
    return None

def parse_sentence(text,section):
    """Exact whole clause; no mixing relative and absolute target modes."""
    if not text.endswith("."):return None
    h=HEAD.match(text)
    if h is None:return None
    targets=[(h["target"],h.span("target"))]
    for m in ADDRESS_TOKEN.finditer(h["more"]):
        off=h.start("more")
        targets.append((m[0],(off+m.start(),off+m.end())))
    if len(targets)>8 or len({s.startswith("(") for s,_ in targets})!=1:return None
    parsed=[]
    for value,span in targets:
        t=target_address(h["kind"],value,section)
        if t is None:return None
        parsed.append({"target":t,"range":span})
    if len({(t["target"]["section"],t["target"]["subsection"]) for t in parsed})!=len(parsed):return None
    tail=text[h.end():-1]
    repeats=list(REPEAT.finditer(tail))
    if len(repeats)>1:return None
    if repeats:
        r=repeats[0]
        chunks=[("baseline_before_repeat",tail[:r.start()],h.end(),None),
                ("second_or_subsequent",tail[r.end():],h.end()+r.end(),h.end()+r.start("condition"))]
    else:chunks=[("single_stated_tier",tail,h.end(),None)]
    tiers=[]
    for tier,chunk,off,condition_start in chunks:
        s=parse_sanction(chunk)
        if s is None:return None
        s["tier"]=tier
        s["sanction_range"]=(off,off+len(chunk))
        s["amount_ranges"]={k:(off+a,off+b) for k,(a,b) in s["amount_ranges"].items()}
        s["condition_range"]=None if condition_start is None else (condition_start,h.end()+repeats[0].end("condition"))
        tiers.append(s)
    return {"targets":parsed,"target_connective":"or" if len(parsed)>1 else "single","tiers":tiers,
            "verb":h["verb"].lower(),"cue_range":h.span("target")}

def discover(ls,section):
    out={}
    for lo,hi,m,parent in direct_blocks(ls,section):
        j=joined_block(ls,lo,hi,m)
        if j is None:continue
        text,parts=j
        d=parse_sentence(text,section)
        if d is None:continue
        first=span_parts(ls,parts,*d.pop("cue_range"))
        if len(first)!=1:continue
        k=(first[0]["line"],tuple(first[0]["span"]["codepoints"]))
        require(k not in out,"ambiguous first target")
        for t in d["targets"]:
            t["target_parts"]=span_parts(ls,parts,*t.pop("range"))
        for t in d["tiers"]:
            t["sanction_parts"]=span_parts(ls,parts,*t.pop("sanction_range"))
            t["amount_parts"]={k:span_parts(ls,parts,*v) for k,v in t.pop("amount_ranges").items()}
            condition=t.pop("condition_range")
            t["condition_parts"]=span_parts(ls,parts,*condition) if condition is not None else []
        d.update(source_parent=parent,clause_parts=span_parts(ls,parts,0,len(text)))
        out[k]=d
    return out

def overlay(src,v75,v79,v86):
    files=v75["files"]+v79["additional_files"]
    require(len(files)==len({f["source_path"] for f in files})==84351,"file inventory drift")
    index=defaultdict(list)
    bypath={}
    for f in files:
        bypath[f["source_path"]]=f
        ident=f["identity"]
        if ident["family"]=="act" and ident["kind"]=="section" and not ident["amending"]:
            index[(f["source_path"].rsplit("/",1)[0],ident["number"])].append(f["source_path"])
    old=v86["cue_ledger"]
    require(len(old)==len({r["id"] for r in old})==1283,"v86 denominator")
    accepted={"prior_accepted_preserved","prior_deferred_recovered","new_direct_observation"}
    require(sum(r["disposition"] in accepted for r in old)==258,"prior accepted denominator")
    bysource=defaultdict(list)
    for r in old:bysource[r["path"]].append(r)
    rows=[];controls=set();negative=False;cache={}
    for p,group in sorted(bysource.items()):
        f=bypath[p];ls,blob,digest=src.get(p)
        require(blob==f["source_blob"] and digest==f["source_sha256"],"source drift "+p)
        section=f["identity"]["number"];ds=discover(ls,section)
        for r in group:
            require(r["id"]==exact_id(r) and r["file_id"]==f["id"] and r["blob"]==blob,"prior cue drift")
            restored(ls,r["cue_anchor"]);restored(ls,r["target_anchor"])
            k=(r["target_anchor"]["line"],tuple(r["target_anchor"]["span"]["codepoints"]))
            d=ds.get(k)
            row={"prior_v86_id":r["id"],"source_path":p,"source_blob":blob,
                 "prior_disposition":r["disposition"],"disposition":"prior_bound_preserved" if r["disposition"] in accepted else "deferred_retained",
                 "legal_effect":"unresolved","confirmed_legal_defect":False,"legal_replay_eligible":False}
            if d is not None and r["disposition"] not in accepted:
                require(d["targets"][0]["target"]==r["target"],"first target drift")
                obs=[]
                for t in d["targets"]:
                    target=t["target"]
                    paths=index[(p.rsplit("/",1)[0],target["section"])]
                    obs.append(observe_target(src,{"path":p,"target":target,"target_section_paths":paths},cache))
                row["observation"]=d;row["target_observations"]=obs
                row["disposition"]="recovered_closed_clause" if all(x["status"] in OK_TARGET for x in obs) else "parsed_target_unresolved"
                if p in CONTROLS:
                    pin,s,parent,ts,pen=CONTROLS[p]
                    if d["source_parent"]==parent:
                        require((blob,section)==(pin,s),"control source drift")
                        require([(x["target"]["section"],x["target"]["subsection"]) for x in d["targets"]]==ts,"control target drift")
                        require([(x["fine_max_ringgit"],x["imprisonment_max_months"]) for x in d["tiers"]]==pen,"control sanction drift")
                        require(row["disposition"]=="recovered_closed_clause","control target not observed")
                        controls.add(p)
            if p=="acts/1960/206-arms/s-023.md" and r["target"]=={"section":"15","subsection":"3"}:
                require(d is None,"mixed target kind accidentally bound")
                negative=True
            row["id"]=exact_id(row);rows.append(row)
        src.cache.pop(p,None)
    require(controls==set(CONTROLS) and negative,"pinned controls not replayed")
    require(len(rows)==len({r["id"] for r in rows})==1283 and {r["prior_v86_id"] for r in rows}=={r["id"] for r in old},"cue overlay conservation")
    c=Counter(r["disposition"] for r in rows)
    require(c["prior_bound_preserved"]==258 and c["recovered_closed_clause"]+c["parsed_target_unresolved"]+c["deferred_retained"]==1025,"disposition conservation")
    got=[r for r in rows if r["disposition"]=="recovered_closed_clause"]
    return {"prior_cues_preserved":1283,"prior_bound_preserved":258,"newly_bound_clauses":len(got),
            "total_bound_cues":258+len(got),"remaining_unbound_cues":1025-len(got),"dispositions":dict(c),
            "recovered_target_addresses":sum(len(r["observation"]["targets"]) for r in got),
            "recovered_tier_observations":sum(len(r["observation"]["tiers"]) for r in got),
            "repeat_tier_clauses":sum(len(r["observation"]["tiers"])==2 for r in got),
            "disjunctive_target_clauses":sum(len(r["observation"]["targets"])>1 for r in got),
            "sanction_forms":dict(Counter(t["literal_form"] for r in got for t in r["observation"]["tiers"])),
            "confirmed_legal_defects":0,"legal_replay_eligible":0},rows

def fragment_overlay(src,v85):
    old=[r for r in v85["gap_overlay"] if r["disposition"]=="page_fragment_candidate"]
    require(len(old)==2 and {r["source_path"] for r in old}=={INDIA,LOAN},"fragment denominator")
    result=[]
    for r in old:
        require(r["id"]==exact_id(r),"fragment prior ID drift")
        p=r["source_path"];ls,blob,digest=src.get(p)
        require(blob==r["source_blob"],"fragment source drift")
        row={"prior_v85_id":r["id"],"source_path":p,"source_blob":blob,"source_sha256":digest,
             "prior_disposition":r["disposition"],"image_review":"unavailable","legal_effect":"unresolved",
             "confirmed_legal_defect":False,"legal_replay_eligible":False}
        if p==INDIA:
            require(blob=="37f42b03bb50a2e3f39d676115ae5fba7cec1bf2","India pin drift")
            require(any("50 goods or merchandise on behalf of the enterprise; or" in l for l in ls),"India retained fragment drift")
            require(not any("has no such authority, but habitually maintains" in l for l in ls),"India opening present")
            row.update(disposition="official_indexed_gazette_text_corroborates_extraction_loss",
                evidence={"url":"https://phl.hasil.gov.my/pdf/pdfam/India_PUA_338_2012.pdf#page=50","printed_page":50,
                          "address":"Schedule, Article 5(5)(b)","language":"en",
                          "observed_labels":["a","b","c"],"source_status":"official_host_indexed_text_not_page_image",
                          "missing_opening_token_sha256":sha256(b"has no such authority, but habitually maintains")},
                note="Treaty paragraph is embedded in the Schedule; file name is not an Order paragraph identity.")
        else:
            require(blob=="94a946d041e65f22fdb77c156b1f7d5eb27605fe","loan pin drift")
            require(any("4 Sdn. Bhd. pursuant to the Sukuk Murabahah; or" in l for l in ls),"loan fragment drift")
            row.update(disposition="primary_paragraph_unverified",
                evidence={"primary_url":"https://lom.agc.gov.my/ilims/upload/portal/akta/outputp/pua_20210224_P.U.%20(A)%2071.pdf",
                          "secondary_url":"https://amcham.com.my/wp-content/uploads/Tax-Alert-Vol-24-No-5_8-March-2021.pdf#page=6",
                          "source_status":"secondary_summary_instrument_only"},
                note="Secondary summary does not verify the exact omitted words or paragraph label.")
        row["id"]=exact_id(row);result.append(row)
    return result

def lean_text(counts,rows):
    out=["namespace TieredSanctionsV87V88",
         "inductive Tier where | single | baseline | repeat deriving DecidableEq",
         "theorem distinct_tiers : Tier.baseline ≠ Tier.repeat := by decide",
         f"theorem cue_conservation : ({counts['total_bound_cues']} : Nat) + {counts['remaining_unbound_cues']} = 1283 := by decide",
         "theorem fragment_conservation : (1 : Nat) + 1 = 2 := by decide"]
    for r in rows:
        if r["disposition"]!="recovered_closed_clause":continue
        for i,t in enumerate(r["observation"]["tiers"]):
            values=[n for n in (t["fine_max_ringgit"],t["imprisonment_max_months"]) if n is not None]
            prop=" ∧ ".join(f"0 < ({n} : Nat)" for n in values)
            out.append(f"theorem amount_{r['id']}_{i} : {prop} := by decide")
    return "\n".join(out+["end TieredSanctionsV87V88",""])

class Tests(unittest.TestCase):
    def test_repeat(self):
        s="Any person who contravenes subsection (1) commits an offence and shall, on conviction, be liable to a fine not exceeding fifty thousand ringgit or to imprisonment for a term not exceeding one year or to both, and for a second or subsequent offence, to a fine not exceeding one hundred thousand ringgit or to imprisonment for a term not exceeding two years or to both."
        d=parse_sentence(s,"17")
        self.assertEqual([(t["fine_max_ringgit"],t["imprisonment_max_months"]) for t in d["tiers"]],[(50000,12),(100000,24)])
    def test_or_targets_and_reverse(self):
        s="Any person who contravenes subsection 15(1) or 19(1) shall, on conviction, be liable to imprisonment for a term not exceeding seven years or to a fine not exceeding ten thousand ringgit or to both."
        d=parse_sentence(s,"23")
        self.assertEqual([x["target"] for x in d["targets"]],[{"section":"15","subsection":"1"},{"section":"19","subsection":"1"}])
        self.assertEqual(d["tiers"][0]["literal_form"],"prison_or_fine_or_both")
        for replacement in ("15(1) or (2)","15(1), section 16 or 20","15(1) or 15(1)","15(1) of Act 10"):
            self.assertIsNone(parse_sentence(s.replace("15(1) or 19(1)",replacement),"23"))
    def test_disjunction(self):
        s="Any person who contravenes subsection (1) or (6) commits an offence and shall, on conviction, be liable to a fine not exceeding five thousand ringgit."
        d=parse_sentence(s,"38")
        self.assertEqual([x["target"]["subsection"] for x in d["targets"]],["1","6"])
        self.assertIsNone(parse_sentence(s[:-1]+" and for each day during which the offence continues.", "38"))
    def test_qualified(self):
        s="Any person who contravenes section 1 shall, on conviction, be liable to a fine not exceeding one thousand ringgit."
        self.assertIsNotNone(parse_sentence(s,"2"))
        for x in (s+" Provided that...",s.replace("section 1","section 1 of another Act"),s.replace("not exceeding","not less than")):
            self.assertIsNone(parse_sentence(x,"2"))
    def test_span(self):
        ls=["# Section 38. Test","38. (1) Duty.","(2) Any person who contravenes subsection (1) commits an offence and shall, on conviction, be liable to imprisonment for a term not exceeding two months."]
        d=list(discover(ls,"38").values())[0]
        self.assertEqual(d["tiers"][0]["imprisonment_max_months"],2)
        self.assertEqual(restored(ls,d["tiers"][0]["amount_parts"]["term"][0]),"two")

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    for n in ("v75","v79","v85","v86","output","lean"):p.add_argument("--"+n,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.v75,a.v79,a.v85,a.v86,a.output,a.lean)),"missing inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw={k:getattr(a,k).read_bytes() for k in ("v75","v79","v85","v86")}
    v75,v79,v85,v86=[json.loads(raw[k]) for k in raw]
    for r,v in ((v75,"v0.75"),(v79,"v0.79"),(v85,"v0.85"),(v86,"v0.86")):
        require(r["version"]==v and r["corpus_revision"]==PIN and r["research_revision"]==rev,"baseline drift")
    require(all(v86["input_hashes"][k]==sha256(raw[k]) for k in ("v75","v79","v85")),"input hash chain")
    counts,rows=overlay(src,v75,v79,v86);fragments=fragment_overlay(src,v85)
    counts.update(residual_fragment_cases_preserved=2,official_indexed_text_corroborated=1,primary_paragraph_unverified=1)
    lean=lean_text(counts,rows)
    report={"version":"v0.88","research_revision":rev,"corpus_revision":PIN,
            "input_hashes":{k:sha256(v) for k,v in raw.items()},"counts":counts,"cue_overlay":rows,
            "fragment_overlay":fragments,"lean_sha256":sha256(lean.encode()),
            "limits":"Closed source-text grammar, not comprehensive offence inventory. Tier/target observations and arithmetic proofs are not legal applicability or contradiction determinations. Fragment corroboration is not image authentication."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(lean)
    got=[r for r in rows if r["disposition"]=="recovered_closed_clause"]
    print(json.dumps({"counts":counts,"recovered_examples":[{"path":r["source_path"],"parent":r["observation"]["source_parent"],
          "targets":[t["target"] for t in r["observation"]["targets"]],
          "tiers":[{k:t[k] for k in ("tier","literal_form","fine_max_ringgit","imprisonment_max_months")} for t in r["observation"]["tiers"]]} for r in got[:12]],
          "fragment_dispositions":[{"path":r["source_path"],"disposition":r["disposition"]} for r in fragments],
          "report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
