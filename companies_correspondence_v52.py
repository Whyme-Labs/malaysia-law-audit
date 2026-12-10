#!/usr/bin/env python3
"""v0.51–52: literal Act 125 address recovery and version-qualified topic links.

The archive is not the final pre-repeal text. A topic link is not a legal
substitution, subsection correspondence, or interpretation of Act 388.
"""
from __future__ import annotations
import argparse
import json
import re
import unittest
from collections import Counter, defaultdict
from pathlib import Path
from reference_spans import ROOT,PIN,canonical,git,require,sha256
from reference_context_v30 import Sources
from dvns_audit_v47 import span
from multi_repeal_v50 import MENTION

MANIFEST=ROOT/"formal/companies-correspondence-v52.json"
BASE=r"\d+[a-z]*"
SUFFIX=r"(?:\s*\([a-z0-9]+\))*"
ADDRESS=BASE+SUFFIX
SEP=r"(?:\s*,\s*(?:(?:and|or)\s+)?|\s+(?:and|or|to)\s+)"
SCOPE=re.compile(r"\b(?P<kind>subparagraphs?|paragraphs?|subsections?|sections?)\s+(?P<items>"+ADDRESS+
                 r"(?:"+SEP+ADDRESS+r")*)\s+of\s+(?:the\s+)?\*{0,2}\s*$",re.I)
ITEM=re.compile(r"(?P<section>"+BASE+r")(?P<suffix>"+SUFFIX+r")",re.I)
DEPTH={"section":0,"subsection":1,"paragraph":2,"subparagraph":3}
DEF=re.compile(r"^\s*[“\"](?P<term>[^”\"]{1,80})[”\"]\s+(?:has\s+(?:the\s+)?(?:same\s+)?meaning|means\b|includes\b)",re.I)
CUE=re.compile(r"\b(?:sections?|subsections?|paragraphs?|subparagraphs?|schedules?|parts?|divisions?)\b",re.I)
FOOTNOTE=re.compile(r"\*{1,2}\s*$")
SECTOR={"671","758","759"}
FOLDER=re.compile(r"^acts/\d{4}/(\d+)-")
NEW="acts/2016/777-companies/"
CODES={"no_direct_address":0,"unsupported_address_shape":1,"range_endpoints_only":2,
       "direct_single_address":3,"direct_list_addresses":4}

def norm_id(s):
    m=re.fullmatch(r"(\d+)([a-z]*)",s,re.I)
    require(m is not None,"invalid identifier")
    return str(int(m[1]))+m[2].upper()

def recover(line,start,lower=0):
    """Only a complete left-attached address expression, bounded by the previous
    Act 125 mention on the same line. No ellipsis, no range expansion."""
    require(0<=lower<=start<=len(line),"invalid prefix")
    prefix=line[lower:start]
    m=SCOPE.search(prefix)
    if m is None:
        # A whole-Act reference and a reference whose grammar is unsupported
        # are not interchangeable; retain the absence of a bound address.
        tail=prefix[-140:]
        return {"status":"unsupported_address_shape" if CUE.search(tail) else "no_direct_address",
                "addresses":[],"scope_span":None,"range_endpoints_only":False}
    kind=m["kind"].casefold().removesuffix("s")
    items=list(ITEM.finditer(m["items"]))
    # Do not silently reduce a malformed range/list to the last endpoint.
    a=m.start("items")
    addresses=[]
    for item in items:
        suffix=tuple(x.lower() for x in re.findall(r"\(([a-z0-9]+)\)",item["suffix"],re.I))
        if len(suffix)<DEPTH[kind] or (suffix and not re.fullmatch(r"\d+[a-z]*",suffix[0],re.I)):
            return {"status":"unsupported_address_shape","addresses":[],"scope_span":None,"range_endpoints_only":False}
        x,y=lower+a+item.start(),lower+a+item.end()
        addresses.append({"section":norm_id(item["section"]),"suffix":list(suffix),
                          "span":span(line,x,y)})
    require(addresses,"empty matched expression")
    # Avoid a truncated final singular noun in mixed coordinated expressions.
    # A preceding comma/and + a section-word is ambiguous; do not imply the
    # earlier scope belonged to the same instrument.
    isrange=bool(re.search(r"\bto\b",m["items"],re.I))
    return {"status":"range_endpoints_only" if isrange else
                    "direct_single_address" if len(addresses)==1 else "direct_list_addresses",
            "addresses":addresses,"scope_span":span(line,lower+m.start(),start),
            "range_endpoints_only":isrange}

def definition_term(line):
    m=DEF.match(line)
    return " ".join(m["term"].casefold().split()) if m else None

def mapping_links(address,term,mappings,definitions):
    sec=address["section"]
    if sec not in mappings:return []
    row=mappings[sec];targets=row["new_sections"]
    if sec=="4" and term in definitions and address["suffix"] in ([],["1"]):
        d=definitions[term]
        targets=[d["new_section"]]
        mode="definition_term_topic_candidate"
        relation=d["relation"]
    elif len(targets)>1:
        mode="multiple_topic_candidates"
        relation=row["relation"]
    else:
        mode="section_topic_candidate"
        relation=row["relation"]
    return [{"old_section":sec,"old_suffix":address["suffix"],"new_act":"777",
             "new_section":x,"new_suffix":None,"basis":mode,"relation":relation,
             "legal_equivalence":"unverified","automatic_rewrite_allowed":False}
            for x in targets]

def verify_manifest(sources,m):
    require(m["version"]=="v0.52" and m["corpus_revision"]==PIN,"manifest revision")
    require(m["historical_archive"]["advertised_amendment"]=="A1299/2007" and
            m["historical_archive"]["final_pre_repeal_version_verified"] is False,"archive version overclaim")
    maps={x["old_section"]:x for x in m["mappings"]}
    expected={"4":["2","3"],"5":["4"],"5A":["5"],"5B":["6"],"6":["7"],"6A":["8"],"292":["527"]}
    require(len(maps)==len(m["mappings"])==7 and {k:v["new_sections"] for k,v in maps.items()}==expected,"mapping inventory drift")
    require(all(x["legal_equivalence"]=="unverified" and x["old_source"]["verification"]=="historical_html_text_reviewed"
                and x["new_source"]["verification"]=="page_images_reviewed" for x in maps.values()),"source evidence overclaim")
    pins=m["successor_pins"];expected_pins={x for vs in expected.values() for x in vs}|{"619","620"}
    require(set(pins)==expected_pins,"successor pins missing")
    lines={}
    for k,b in pins.items():
        p=NEW+"s-"+k.zfill(3)+".md"
        got=sources.get(p)
        require(got is not None and got[1]==b,"successor blob drift "+p)
        require(got[0] and re.match(r"^# Section "+k+r"\.",got[0][0]),"successor heading drift "+p)
        lines[k]=got[0]
    defs=m["definition_terms"]
    require(set(defs)=={"books","company","corporation","director","financial year","foreign company"},"definition controls drift")
    for term,d in defs.items():
        require(d["new_section"]==("3" if term=="corporation" else "2"),"definition routing drift")
        require(any("“"+term+"”" in l.casefold() for l in lines[d["new_section"]]),"definition token absent "+term)
    require(any("majority of directors" in l for l in lines["2"]),"director difference drift")
    require(any("limited liability partnership" in l for l in lines["3"]),"corporation difference drift")
    p=m["priority_observation"]
    require((p["old_stated_amount_myr"],p["new_stated_amount_myr"])==(1500,15000),"amount observation drift")
    require(any(l.startswith("(b) secondly") and "fifteen thousand ringgit" in l for l in lines["527"]),"successor wage amount drift")
    require(any(l.startswith("(e) fifthly") and "social security contribution" in l for l in lines["527"]),"successor priority category drift")
    require(any(l.startswith("(6)") and "winding up" in l and "Companies Act 1965" in l for l in lines["619"]),"specific winding-up savings drift")
    require(any(l.startswith("(7)") and "Section 308" in l for l in lines["619"]),"specific strike-off savings drift")
    require(any("620. (1) The Companies Act 1965 is repealed." in l for l in lines["620"]),"repeal clause drift")
    c=m["source_corroboration"]
    require(c["verification"]=="page_images_reviewed" and c["editorial_repeal_note"] is True and c["authenticity_disclaimer"] is True,"source evidence missing")
    for p,b in c["source_pins"].items():require(sources.get(p)[1]==b,"corroboration blob drift "+p)
    return maps,defs

def replay(sources,d,m):
    require(d["version"]=="v0.50" and d["corpus_revision"]==PIN,"input version")
    allrows=d["observations"]
    require(len(allrows)==len({r["id"] for r in allrows})==618,"baseline identity conservation")
    require(Counter(r["target_act"] for r in allrows)=={"125":604,"139":14},"baseline target conservation")
    maps,defs=verify_manifest(sources,m)
    selected=[r for r in allrows if r["target_act"]=="125" and r["review_status"]=="post_repeal_source_metadata_review"]
    require(len(selected)==230,"selected denominator drift")
    group=defaultdict(list)
    for row in selected:group[(row["source_path"],row["line"])].append(row)
    results=[];checked=set()
    for (path,n),rows in sorted(group.items()):
        got=sources.get(path)
        require(got is not None,"missing source")
        ls,blob,digest=got
        require(1<=n<=len(ls),"line drift")
        line=ls[n-1]
        exact={(h.start(),h.end()):h for h in MENTION.finditer(line)}
        # The boundary must consider every literal mention on the line, not only
        # selected candidates. Do not allow the scope of one mention to leak.
        for row in sorted(rows,key=lambda r:r["span"]["codepoints"]):
            a,b=row["span"]["codepoints"]
            require(blob==row["source_blob"] and digest==row["source_sha256"] and span(line,a,b)==row["span"],"source pin drift")
            require(row["id"]==sha256(canonical({k:v for k,v in row.items() if k!="id"})),"observation identity drift")
            require(row["legal_replay_eligible"] is False and (a,b) in exact,"mention drift or legal promotion")
            h=exact[(a,b)]
            require(h["id"] is None or h["id"]=="125","conflicting instrument identity")
            lower=max((end for start,end in exact if end<=a),default=0)
            scope=recover(line,a,lower);term=definition_term(line)
            links=[]
            # Ranges are not expanded and do not generate mapping links.
            if not scope["range_endpoints_only"]:
                for addr in scope["addresses"]:links.extend(mapping_links(addr,term,maps,defs))
            for l in links:
                require(l["new_suffix"] is None and l["automatic_rewrite_allowed"] is False,"subsection mapping overclaim")
                l["target_evidence"]=sources.evidence(NEW+"s-"+l["new_section"].zfill(3)+".md")
            f=FOLDER.match(path);act=f[1] if f else None
            high_risk=any(x["old_section"]=="292" for x in links)
            results.append({"observation_id":row["id"],"source_path":path,"source_blob":blob,"line":n,
                "mention_span":row["span"],"source_act":act,"source_metadata":row["metadata"],
                "source_class":row["source_class"],"scope":scope,"definition_term":term,
                "editorial_star_marker":bool(FOOTNOTE.search(line[:a])),
                "mapping_links":links,"review_priority":"winding_up_priority" if high_risk else
                    "financial_sector" if act in SECTOR else "ordinary_review",
                "specific_savings_applicability":"unverified","general_interpretation_gate":"Act 388 ss28–35",
                "legal_effect":"unresolved","legal_replay_eligible":False})
            checked.add(row["id"])
    require(checked=={r["id"] for r in selected} and len(results)==len(checked),"scope conservation")
    require(sum(r["source_act"] in SECTOR for r in results)==114,"sector denominator drift")
    # Check the exact PDF-image corroborated FSA controls, including multiple
    # references on one line. 340 is intentionally not in the mapping inventory.
    control=[]
    for r in results:
        if r["source_path"] not in m["source_corroboration"]["source_pins"]:continue
        addresses=[a["section"]+"".join("("+v+")" for v in a["suffix"]) for a in r["scope"]["addresses"]]
        require(len(addresses)==1 and addresses[0] in m["source_corroboration"]["observed_old_addresses"],"FSA address control drift")
        control.extend(addresses)
    require(Counter(control)=={"292(1)":4,"292(1)(a)":1,"292(1)(f)":1,"340":1},"FSA image-control inventory drift "+str(Counter(control)))
    counts={"baseline_mentions":618,"baseline_unselected_preserved":618-230,"selected_post_repeal_companies_mentions":230,
            "financial_sector_mentions":114,"scope_statuses":dict(Counter(r["scope"]["status"] for r in results)),
            "direct_address_occurrences":sum(len(r["scope"]["addresses"]) for r in results),
            "mentions_with_mapping_candidates":sum(bool(r["mapping_links"]) for r in results),
            "mapping_links":sum(len(r["mapping_links"]) for r in results),
            "winding_up_priority_mentions":sum(r["review_priority"]=="winding_up_priority" for r in results),
            "distinct_old_sections":len({x["section"] for r in results for x in r["scope"]["addresses"]}),
            "mapped_old_sections":dict(Counter(x["old_section"] for r in results for x in r["mapping_links"])),
            "editorial_star_marker_mentions":sum(r["editorial_star_marker"] for r in results),
            "source_pdf_control_mentions":len(control),"confirmed_legal_defects":0,"legal_replay_eligible":0}
    unselected=[r["id"] for r in allrows if r["id"] not in checked]
    require(len(unselected)==388 and set(unselected).isdisjoint(checked),"baseline preservation")
    return counts,results,unselected

def lean_text(results,counts):
    # Finite count and observed numerical witnesses, not a legal proof of
    # correspondence. Explicitly no subsection mapping/automatic substitution.
    statuses=[CODES[r["scope"]["status"]] for r in results]
    links=[len(r["mapping_links"]) for r in results]
    out=["-- Generated finite scope and numerical observations; no legal effect claims.",
         "namespace CompaniesCorrespondenceV52",
         "set_option maxRecDepth 10000",
         "set_option maxHeartbeats 5000000",
         "def scopeCodes : List Nat := ["+",".join(map(str,statuses))+"]",
         "def linkCounts : List Nat := ["+",".join(map(str,links))+"]",
         "theorem conserved : scopeCodes.length = 230 := by decide",
         "theorem baseline_conserved : 230 + 388 = (618 : Nat) := by decide",
         "theorem link_count_conserved : linkCounts.foldl (· + ·) 0 = "+str(counts["mapping_links"])+" := by decide",
         "theorem observed_ceiling_ratio : 15000 = (10 : Nat) * 1500 := by decide",
         "theorem observed_ceiling_difference : (1500 : Nat) ≠ 15000 := by decide",
         "def rewriteAllowed (sourceComplete scopeEqual savingsReviewed legalReview : Bool) : Bool :=",
         "  sourceComplete && scopeEqual && savingsReviewed && legalReview",
         "theorem incomplete_archive_blocks : rewriteAllowed false true true true = false := by decide",
         "theorem open_savings_blocks : rewriteAllowed true true false true = false := by decide"]
    for st,code in CODES.items():
        n=counts["scope_statuses"].get(st,0)
        out.append(f"theorem scope_count_{code} : (scopeCodes.filter (fun n => n == {code})).length = {n} := by decide")
    out+=["end CompaniesCorrespondenceV52",""]
    return "\n".join(out)

class Tests(unittest.TestCase):
    def rec(self,s):
        hit=next(MENTION.finditer(s))
        return recover(s,hit.start())
    def test_single(self):
        r=self.rec("under paragraph 292(1)(a) of the *Companies Act 1965")
        self.assertEqual(r["status"],"direct_single_address")
        self.assertEqual(r["addresses"][0]["suffix"],["1","a"])
    def test_list(self):
        r=self.rec("in sections 5 and 5A of the *Companies Act 1965")
        self.assertEqual([x["section"] for x in r["addresses"]],["5","5A"])
        self.assertEqual(r["status"],"direct_list_addresses")
    def test_ranges_and_abbreviation(self):
        self.assertEqual(self.rec("sections 12 to 15 of the Companies Act 1965")["status"],"range_endpoints_only")
        self.assertEqual(self.rec("subsections 6A(2) to (10) of the Companies Act 1965")["status"],"unsupported_address_shape")
        self.assertEqual(self.rec("paragraph 292(1) of the Companies Act 1965")["status"],"unsupported_address_shape")
    def test_scope_isolation(self):
        s="section 5 of the Companies Act 1965 and the Companies Act 1965"
        a,b=list(MENTION.finditer(s))
        self.assertEqual(recover(s,b.start(),a.end())["status"],"no_direct_address")
        self.assertEqual(self.rec("section 5 of this Act and under the Companies Act 1965")["addresses"],[])
    def test_mapping_gate(self):
        m={"4":{"new_sections":["2","3"],"relation":"split"}}
        defs={"corporation":{"new_section":"3","relation":"different"}}
        row={"section":"4","suffix":["1"]}
        self.assertEqual([x["new_section"] for x in mapping_links(row,"corporation",m,defs)],["3"])
        self.assertEqual(len(mapping_links(row,None,m,defs)),2)
        self.assertFalse(mapping_links(row,"corporation",m,defs)[0]["automatic_rewrite_allowed"])

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    p.add_argument("--repeals",type=Path);p.add_argument("--output",type=Path);p.add_argument("--lean",type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.repeals,a.output,a.lean)),"missing inputs")
    sources=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw=a.repeals.read_bytes();d=json.loads(raw);mr=MANIFEST.read_bytes();m=json.loads(mr)
    require(d["research_revision"]==rev,"input research revision")
    counts,rows,unselected=replay(sources,d,m);generated=lean_text(rows,counts)
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=sources.root and sources.root not in x.parents for x in out),"unsafe output")
    report={"version":"v0.52","research_revision":rev,"corpus_revision":PIN,
            "scope":"Act125 post-repeal source-metadata review candidates, literal directly attached addresses and topic correspondence only.",
            "input_hashes":{"v50":sha256(raw),"manifest":sha256(mr)},"counts":counts,
            "review_rows":rows,"unselected_original_ids":unselected,"evidence":m,
            "lean_sha256":sha256(generated.encode())}
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,indent=2,ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(generated)
    print(json.dumps({"counts":counts,"report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
