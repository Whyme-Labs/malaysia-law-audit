#!/usr/bin/env python3
"""Expand v52 with separately qualified topic candidates and literal Act778 discrepancies.

No legal equivalence, correction, applicable saving, or current-law defect inferred.
"""
from __future__ import annotations
import argparse
import json
import re
import unittest
from collections import Counter
from pathlib import Path
from reference_spans import ROOT,PIN,canonical,git,require,sha256
from reference_context_v30 import Sources
from dvns_audit_v47 import span
from companies_correspondence_v52 import replay as replay52, MANIFEST as MANIFEST52

MANIFEST=ROOT/"formal/companies-successor-expansion-v54.json"
OLD_COUNTS={"84":6,"64":4,"8":3,"176":3,"224":3,"223":3,"96":2,"222":2,"296":2,
    "293":2,"132":2,"130":2,"130A":2,"132C":2,"132D":2,"132E":2,"234":2,"300":2,
    "236":2,"16":1,"128":1,"9":1,"174":1,"226":1,"291":1,"304":1,"255":1,
    "260":1,"363":1,"70":1,"135":1,"139":1,"319":1,"219":1,"340":1}
ALLOWED={"topic_heading","partial_topic_heading","merged_topic_heading","split_topic_heading","body_topic_observed_cross_act"}
TOC=re.compile(r"^\|\s*\[(s-\d+(?:-[a-z]+)?\.md)\]\(\1\)\s*\|\s*Section\s+(\d+[a-z]*)\.\s*(.*?)\s*\|\s*$",re.I)

def norm(x):
    return " ".join(x.casefold().split())

def read_inventory(sources,act,meta):
    base=meta["folder"]
    p=base+"/README.md";got=sources.get(p)
    require(got is not None and got[1]==meta["readme_blob"],"inventory pin mismatch "+act)
    require(got[0][0].endswith("[Act "+act+"]"),"inventory Act identity")
    entries={}
    for n,line in enumerate(got[0],1):
        hit=TOC.fullmatch(line)
        if not hit:continue
        f,sec,head=hit.groups();sec=sec.upper()
        require(sec not in entries,"ambiguous inventory section "+act+":"+sec)
        entries[sec]={"path":base+"/"+f,"toc_line":n,"toc_heading":head}
    require(entries,"empty successor inventory")
    return entries

def target_evidence(sources,act,section,heading_prefix,entries,meta):
    require(section in entries,"missing successor "+act+":"+section)
    entry=entries[section];got=sources.get(entry["path"])
    require(got is not None and got[0],"missing successor file")
    h=re.fullmatch(r"# Section (\d+[a-z]*)\.\s*(.+)",got[0][0],re.I)
    require(h is not None and h[1].upper()==section,"heading identifier drift")
    # The generated markdown sometimes has a truncated heading. Require
    # corroboration in both the arrangement and file heading, not a guessed label.
    require(norm(entry["toc_heading"]).startswith(norm(heading_prefix)) and
            norm(h[2]).startswith(norm(heading_prefix)),"heading topic drift "+act+":"+section+" "+got[0][0])
    return {"new_act":act,"new_section":section,"new_suffix":None,
            "target_evidence":sources.evidence(entry["path"],1),
            "inventory_evidence":sources.evidence(meta["folder"]+"/README.md",entry["toc_line"]),
            "heading_prefix":heading_prefix,"target_snapshot_as_at":meta["as_at"],
            "legal_equivalence":"unverified","automatic_rewrite_allowed":False}

def bind_registry(sources,m):
    require(m["version"]=="v0.54" and m["corpus_revision"]==PIN,"manifest pin")
    require(m["archive"]["advertised_amendment"]=="A1299/2007" and
            m["archive"]["final_pre_repeal_version_verified"] is False and
            m["archive"]["later_change_scope"]=="unverified","archive overclaim")
    metas=m["successor_inventories"];require(set(metas)=={"777","778"},"successor inventory drift")
    inventories={a:read_inventory(sources,a,v) for a,v in metas.items()}
    result={}
    for r in m["rows"]:
        s=r["old_section"];require(s in OLD_COUNTS and s not in result,"old section inventory")
        require(r["legal_equivalence"]=="unverified" and r["automatic_rewrite_allowed"] is False and
                isinstance(r["archive_line"],int) and r["archive_line"]>0,"manifest review gate")
        targets=r["targets"];links=[]
        if not targets:
            require(s=="319" and r["status"]=="unresolved_no_verified_successor","unexpected empty mapping")
        else:
            require(r["status"]=="candidate_topic_links" and r["evidence_level"] in ALLOWED,"evidence status")
            for t in targets:
                act=t["act"];sec=t["section"]
                require(act==("778" if s in {"84","96"} else "777"),"wrong successor routing")
                e=target_evidence(sources,act,sec,t["heading_prefix"],inventories[act],metas[act])
                links.append({**e,"old_section":s,"basis":r["evidence_level"]})
            require(len({(x["new_act"],x["new_section"]) for x in links})==len(links),"duplicate target")
        result[s]={"old_section":s,"archive_url":m["archive"]["url"],"archive_line":r["archive_line"],
                   "topic":r["topic"],"evidence_level":r["evidence_level"],"links":links}
    require(set(result)==set(OLD_COUNTS) and len(result)==35,"incomplete reviewed family inventory")
    require({(l["new_act"],l["new_section"]) for s in ("84","96") for l in result[s]["links"]}
            =={("778","2"),("778","4"),("778","73"),("778","91")},"cross-act control")
    return result

def structural(sources,m):
    cross=m["cross_act_evidence"]
    require(cross["verification"]=="page_images_reviewed" and cross["pdf_pages"]==[10,11,14,72,83,84],"image observation set")
    require(cross["old_scope"]=={"part":"IV","division":"5","archive_lines":[148,161]} and
            cross["savings"]["applicability"]=="unverified","savings/structure gate")
    folder=m["successor_inventories"]["778"]["folder"]
    texts={}
    for sec,blob in cross["body_pins"].items():
        p=folder+"/s-"+sec.zfill(3)+".md";got=sources.get(p)
        require(got is not None and got[1]==blob,"body source drift "+p)
        texts[sec]=got[0]
    require(set(texts)=={"2","4","73","91","92"},"cross-act source set")
    for sec,pattern in (("4",r"\ban investment scheme\b"),("73",r"\bexempt any company\b"),
                        ("91",r"\bmore appropriately regulated under securities laws\b"),("92",r"\brecognized scheme\b")):
        require(any(re.search(pattern,l,re.I) for l in texts[sec]),"body topic control "+sec)
    ds={d["id"]:d for d in m["structural_discrepancies"]}
    require(set(ds)=={"act778-s2-title-number","act778-s92-hierarchy"},"discrepancy inventory")
    a=ds["act778-s2-title-number"];z=ds["act778-s92-hierarchy"]
    require(a["observed_number"]=="617" and a["expected_number"]=="671" and a["pdf_page"]==11 and
            a["correction_instrument"]=="unverified","title-number observation drift")
    title_source=a["target_title_source"];t=sources.get(title_source["path"])
    require(t is not None and t[1]==title_source["blob"] and t[0][0]=="# Capital Markets and Services Act 2007 [Act 671]","title source drift")
    rows=[]
    for d,sec,rx in ((a,"2",r"Capital Markets and Services Act 2007 \[Act 671\]"),
                     (z,"92",r"Part IV of Division 5")):
        p=d["pinned_source"];got=sources.get(p["path"])
        require(got is not None and got[1]==p["blob"] and got[0]==texts[sec],"later source pin")
        hits=[(n,l,h) for n,l in enumerate(got[0],1) for h in re.finditer(rx,l)]
        require(len(hits)==1,"later text control multiplicity")
        n,line,h=hits[0]
        rows.append({"id":d["id"],"manual_original_observation":d,"original_pdf":cross["original_pdf"],
                     "later_source":sources.evidence(p["path"],n),"later_span":span(line,h.start(),h.end()),
                     "later_snapshot_as_at":"2018-03-01","later_pdf_image_verified":False,
                     "legal_effect":"unresolved","automatic_rewrite_allowed":False,"legal_replay_eligible":False})
    require(z["pdf_page"]==84 and z["observed_order"]==["Division:5","Part:IV"] and
            z["archive_order"]==["Part:IV","Division:5"],"hierarchy control drift")
    return rows

def occurrence_identity(row,index,address):
    return sha256(canonical([PIN,row["observation_id"],index,address["section"],address["suffix"],address["span"]]))

def expand(sources,d,m):
    require(d["version"]=="v0.52" and d["corpus_revision"]==PIN,"baseline version")
    rows=d["review_rows"];others=d["unselected_original_ids"]
    require(len(rows)==230 and len(others)==388 and len({r["observation_id"] for r in rows}|set(others))==618,"baseline identity conservation")
    require(d["counts"]["direct_address_occurrences"]==107 and d["counts"]["mentions_with_mapping_candidates"]==42,"baseline totals")
    registry=bind_registry(sources,m);disc=structural(sources,m)
    results=[];all_occ=[];missing_counts=Counter()
    for row in rows:
        source=sources.get(row["source_path"])
        require(source is not None and source[1]==row["source_blob"],"source blob drift")
        n=row["line"];require(1<=n<=len(source[0]),"source line drift");line=source[0][n-1]
        a,b=row["mention_span"]["codepoints"];require(span(line,a,b)==row["mention_span"],"mention span drift")
        old_links=row["mapping_links"];old_sections={x["old_section"] for x in old_links}
        require(row["legal_replay_eligible"] is False and all(x["automatic_rewrite_allowed"] is False and x["new_suffix"] is None for x in old_links),"baseline promotion")
        occurrences=[];new_links=[]
        for ix,addr in enumerate(row["scope"]["addresses"]):
            aa,bb=addr["span"]["codepoints"];require(span(line,aa,bb)==addr["span"],"address span drift")
            ident=occurrence_identity(row,ix,addr);sec=addr["section"]
            rec={"address_id":ident,"observation_id":row["observation_id"],"address_index":ix,"address":addr}
            if sec in old_sections:
                rec["status"]="baseline_topic_candidate";rec["new_links"]=[]
            else:
                require(sec in registry,"unreviewed old section "+sec);missing_counts[sec]+=1
                # Never infer links from range endpoints even if a later corpus has them.
                r=registry[sec]
                ls=[] if row["scope"]["range_endpoints_only"] else [
                    {**l,"address_id":ident,"old_suffix":addr["suffix"]} for l in r["links"]]
                rec["status"]="new_topic_candidate" if ls else "reviewed_unresolved"
                rec["new_links"]=ls;new_links.extend(ls)
            occurrences.append(rec);all_occ.append(rec)
        results.append({**row,"address_dispositions":occurrences,"new_mapping_links":new_links,
                        "review_v54":"topic_only","legal_effect":"unresolved"})
    require(missing_counts==Counter(OLD_COUNTS),"unmapped baseline inventory drift "+str(missing_counts))
    require(len(all_occ)==len({r["address_id"] for r in all_occ})==107,"address identity collision")
    require([r["mapping_links"] for r in results]==[r["mapping_links"] for r in rows],"baseline links changed")
    require(all(l["new_suffix"] is None and l["automatic_rewrite_allowed"] is False and
                l["legal_equivalence"]=="unverified" for r in results for l in r["new_mapping_links"]),"unsafe promotion")
    states=Counter(x["status"] for x in all_occ)
    require(states=={"baseline_topic_candidate":43,"new_topic_candidate":63,"reviewed_unresolved":1},"coverage drift "+str(states))
    counts={"baseline_mentions":618,"review_rows":230,"unselected_preserved":388,"direct_address_occurrences":107,
            "previously_unmapped_families_reviewed":35,"new_families_with_topic_candidates":34,"unresolved_families":1,
            "address_dispositions":dict(states),"new_candidate_links":sum(len(r["new_mapping_links"]) for r in results),
            "previous_candidate_mentions":42,"combined_candidate_mentions":sum(bool(r["mapping_links"] or r["new_mapping_links"]) for r in results),
            "cross_act_address_occurrences":sum(any(l["new_act"]=="778" for l in o["new_links"]) for o in all_occ),
            "literal_structural_discrepancies":len(disc),"confirmed_legal_defects":0,"legal_replay_eligible":0}
    return counts,results,disc,registry

def lean_text(rows,counts):
    codes={"baseline_topic_candidate":0,"new_topic_candidate":1,"reviewed_unresolved":2}
    states=[codes[o["status"]] for r in rows for o in r["address_dispositions"]]
    routes=[778 if any(l["new_act"]=="778" for l in o["new_links"]) else 0 for r in rows for o in r["address_dispositions"]]
    out=["-- Finite source-observation witnesses; no legal interpretation.",
         "namespace MultiSuccessorV54","set_option maxRecDepth 10000","set_option maxHeartbeats 5000000",
         "def states : List Nat := ["+",".join(map(str,states))+"]",
         "def routes : List Nat := ["+",".join(map(str,routes))+"]",
         "theorem conserved : states.length = 107 := by decide",
         "theorem original_mentions_conserved : 230 + 388 = (618 : Nat) := by decide",
         "theorem baseline_addresses : (states.filter (fun x => x == 0)).length = 43 := by decide",
         "theorem new_addresses : (states.filter (fun x => x == 1)).length = 63 := by decide",
         "theorem unresolved_address : (states.filter (fun x => x == 2)).length = 1 := by decide",
         "theorem cross_act_addresses : (routes.filter (fun x => x == 778)).length = "+str(counts["cross_act_address_occurrences"])+" := by decide",
         "theorem original_title_number_disagrees : (617 : Nat) ≠ 671 := by decide",
         "inductive Level where | part | division deriving DecidableEq",
         "def observedHierarchy : List (Level × Nat) := [(.division,5),(.part,4)]",
         "def archiveHierarchy : List (Level × Nat) := [(.part,4),(.division,5)]",
         "theorem literal_hierarchy_disagrees : observedHierarchy ≠ archiveHierarchy := by decide",
         "def rewriteAllowed (historicalComplete exactScope savingsCleared legalReview : Bool) : Bool :=",
         "  historicalComplete && exactScope && savingsCleared && legalReview",
         "theorem heading_only_blocks_rewrite : rewriteAllowed false false true true = false := by decide",
         "end MultiSuccessorV54",""]
    return "\n".join(out)

class Tests(unittest.TestCase):
    def test_registry_denominator(self):
        self.assertEqual(len(OLD_COUNTS),35);self.assertEqual(sum(OLD_COUNTS.values()),64)
    def test_occurrence_id(self):
        a={"section":"84","suffix":["1"],"span":{"codepoints":[0,5]}}
        r={"observation_id":"abc"}
        self.assertNotEqual(occurrence_identity(r,0,a),occurrence_identity(r,1,a))
        self.assertNotEqual(occurrence_identity(r,0,a),occurrence_identity(r,0,{**a,"suffix":[]}))
    def test_toc(self):
        self.assertEqual(TOC.fullmatch("| [s-472.md](s-472.md) | Section 472. Avoidance of dispositions |").groups(),
                         ("s-472.md","472","Avoidance of dispositions"))
        self.assertIsNone(TOC.fullmatch("| [s-472.md](s-473.md) | Section 472. Wrong link |"))
    def test_manifest(self):
        m=json.loads(MANIFEST.read_bytes())
        self.assertEqual({r["old_section"] for r in m["rows"]},set(OLD_COUNTS))
        self.assertEqual([r["old_section"] for r in m["rows"] if not r["targets"]],["319"])

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    p.add_argument("--correspondence",type=Path);p.add_argument("--repeals",type=Path)
    p.add_argument("--output",type=Path);p.add_argument("--lean",type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.correspondence,a.repeals,a.output,a.lean)),"missing inputs")
    sources=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw=a.correspondence.read_bytes();d=json.loads(raw)
    rr=a.repeals.read_bytes();dr=json.loads(rr)
    require(d["research_revision"]==dr["research_revision"]==rev and d["input_hashes"]["v50"]==sha256(rr),"baseline revision/hash drift")
    # Independently rerun v52 to guard complete observation identity and mapping content.
    c52,rows52,others52=replay52(sources,dr,json.loads(MANIFEST52.read_bytes()))
    require((c52,rows52,others52)==(d["counts"],d["review_rows"],d["unselected_original_ids"]),"baseline replay disagreement")
    mr=MANIFEST.read_bytes();m=json.loads(mr)
    counts,rows,disc,registry=expand(sources,d,m);generated=lean_text(rows,counts)
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=sources.root and sources.root not in x.parents for x in out),"unsafe output")
    report={"version":"v0.54","corpus_revision":PIN,"research_revision":rev,
            "scope":"Topic-level successor links for all reviewed direct addresses; literal structural observations, not legal defects.",
            "input_hashes":{"v52":sha256(raw),"manifest":sha256(mr)},"counts":counts,"review_rows":rows,
            "unselected_original_ids":others52,"expanded_registry":registry,"structural_observations":disc,
            "evidence":m,"lean_sha256":sha256(generated.encode())}
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,indent=2,ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(generated)
    print(json.dumps({"counts":counts,"report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
