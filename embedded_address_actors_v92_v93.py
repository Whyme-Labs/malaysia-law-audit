#!/usr/bin/env python3
"""v92–93: inventory embedded root markers, quarantine ambiguous local references,
and recover bounded actor-specific direct offence observations.

An embedded marker or a printed label is not an operative-law determination.
The pinned source is never edited; earlier cue and graph IDs remain immutable.
"""
from __future__ import annotations
import argparse,json,re,unittest
from collections import Counter,defaultdict
from pathlib import Path
from reference_spans import ROOT,PIN,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id
from gap_penalty_replay_v84_v85 import restored,normal_address,observe_target
from direct_offence_coverage_v86 import (HEAD,ROOT_LINE,CUE_TEXT,ADDRESS,direct_blocks,
    joined_block,span_parts,target_address,make_anchor)
from tiered_sanctions_v87_v88 import ADDRESS_TOKEN,OK_TARGET
from sanction_bounds_v89_v90 import FINE,PRISON,positive_amount,parse_base

# Exact lexical marker, not inferred subsection hierarchy. Numbered examples
# and quoted amendments can match, so candidates are never auto-resolved.
EXTRA=re.compile(r"^\s*(?P<section>\d+[A-Za-z]*)\.\s+\(1\)\s+\S")
README_ENTRY=re.compile(r"^\s*\|\s*\[[^\]]+\]\((?P<file>[^)]+)\)\s*\|\s*Section\s+(?P<section>\d+[A-Za-z]*)(?:[.\s|]|$)",re.I)
EMP="acts/1981/246-private-employment-agencies/s-013-b.md"
EMP_BLOB="ce91e7a381c1d7048f5538e938b0a6829f8ae436"
EMP_README_BLOB="a0d962883615922d488a959c6106447095ddc34a"
EMP_URL="https://jtksm.mohr.gov.my/sites/default/files/2023-03/7.%20Private%20Employment%20Agencies%20Act%201981.pdf"

ACTOR=r"(?:Any person|A person|Every person|An owner or a licensee|A licensee|An occupier|A relevant person|Any relevant person|Any foreign service provider|A foreign service provider|Any private employment agency|A private employment agency|A central depository|Any central depository|Any agent|An agent|Any auditor|An auditor|Any receiver|A receiver|A credit facility provider|Any credit facility provider|A licensed person|Any licensed person)"
PREFIX=re.compile(r"(?P<actor>"+ACTOR+r")\s+(?P<relative>who|which)\s+"+CUE_TEXT+
    r"(?P<more>(?:\s+or\s+"+ADDRESS+r")*)\s+"
    r"(?:(?:commits|is guilty of|shall be guilty of)\s+an?\s+offence\s+and\s+)?"
    r"(?P<penalty_intro>shall,?\s+on conviction,?\s+(?:be liable to|be punished with)|shall be liable,?\s+on conviction,?\s+to)\s+",re.I)
VARIANTS=[
 ("prison_and_fine",re.compile(PRISON+r"\s+and shall also be liable to\s+"+FINE,re.I)),
 ("fine_and_prison",re.compile(FINE+r"\s+and shall also be liable to\s+"+PRISON,re.I)),
 ("fine_or_prison_or_both",re.compile(FINE+r"\s+or (?:to\s+)?"+PRISON+r",?\s+or to both(?: such fine and imprisonment)?",re.I)),
 ("prison_or_fine_or_both",re.compile(PRISON+r"\s+or (?:to\s+)?"+FINE+r",?\s+or to both(?: such fine and imprisonment)?",re.I)),
 ("fine_or_prison_both_not_stated",re.compile(FINE+r"\s+or (?:to\s+)?"+PRISON,re.I)),
 ("prison_or_fine_both_not_stated",re.compile(PRISON+r"\s+or (?:to\s+)?"+FINE,re.I)),
]
# Pinned controls extracted from the actual residual inventory. Each must
# recover exactly its recorded target and numeric sanction or fail closed.
CONTROLS={
 "acts/2007/671-capital-markets-and-services/s-139-b.md":("8d6ee1b491db99f173ae61d917ac3efb1b16330c","139B","2","1",10000000,120,"prison_and_fine"),
 "acts/2007/671-capital-markets-and-services/s-127.md":("90973610246997a72397b0dd13139561b7677ff8","127","3","1",1000000,36,"fine_or_prison_or_both"),
 "acts/2018/807-service-tax/s-056-c.md":("2f590a724ee4f01d1c3bf6dbc4189260bf83a39a","56C","4","1",30000,24,"fine_or_prison_or_both"),
 "acts/2007/674-pathology-laboratory/s-081.md":("b319e0af371807de873f4ab12dd5a6535babe758","81","3","1",50000,36,"fine_or_prison_or_both"),
 "acts/1991/453-securities-industry-central-depositories/s-036.md":("8a56edf98a15a2c1455119e4f42afee8c5adfaad","36","2","1",500000,24,"fine_or_prison_or_both"),
 "acts/2017/800-employment-insurance-system/s-025.md":("80371e9aae2e813f707e4703e98acf715fa6ed3f","25","3","2",10000,24,"fine_or_prison_or_both"),
 "acts/2016/778-interest-schemes/s-053.md":("25144693fe0780abb3b58b78bb31589b5341529a","53","9","7",3000000,60,"prison_or_fine_or_both"),
 "acts/2019/813-departure-levy/s-061.md":("9ea5e56d9426395b7808d9d033ef8c9625f9eb23","61","3","1",100000,12,"fine_or_prison_or_both"),
}

def root_markers(ls,section):
    h=HEAD.match(ls[0]) if ls else None
    if not h or normal_address(h[1])!=section:return None,[]
    first=next((i for i,l in enumerate(ls[1:],1) if l.strip()),None)
    if first is None:return None,[]
    r=ROOT_LINE.fullmatch(ls[first])
    if r is None or normal_address(r["section"])!=section:return None,[]
    extras=[]
    for i in range(first+1,len(ls)):
        m=EXTRA.match(ls[i])
        if m:
            extras.append({"section":normal_address(m["section"]),"line":i+1,
                           "anchor":make_anchor(ls,i,*m.span("section"))})
    return first+1,extras

def readme_index(src,folder,cache):
    if folder in cache:return cache[folder]
    path=folder+"/README.md"
    if path not in src.blobs:
        cache[folder]=None
        return None
    ls,blob,digest=src.get(path);idx=defaultdict(list)
    for i,l in enumerate(ls):
        h=README_ENTRY.match(l)
        if h:idx[normal_address(h["section"])].append({"file":h["file"],"line":i+1})
    cache[folder]={"path":path,"blob":blob,"entries":dict(idx)}
    src.cache.pop(path,None)
    return cache[folder]

def inventory(src,files,bycue,v91):
    eligible=[f for f in files if f["identity"]["family"]=="act" and f["identity"]["kind"]=="section" and not f["identity"]["amending"]]
    require(len(eligible)==31457,"principal file denominator")
    index=defaultdict(list)
    for f in eligible:
        index[(f["source_path"].rsplit("/",1)[0],f["identity"]["number"])].append(f["source_path"])
    graph={r["cue_id"]:r for r in v91["clauses"]}
    require(len(graph)==405,"v91 graph denominator")
    readmes={};file_rows=[];cue_rows=[];controls=set()
    counts=Counter();extras_count=Counter()
    for f in eligible:
        p=f["source_path"];section=f["identity"]["number"];folder=p.rsplit("/",1)[0]
        ls,blob,digest=src.get(p)
        require(blob==f["source_blob"] and digest==f["source_sha256"],"source pin drift "+p)
        initial,extra=root_markers(ls,section)
        state="initial_root_unconfirmed" if initial is None else "additional_root_markers" if extra else "single_verified_root"
        counts[state]+=1
        for m in extra:
            address=m["section"];dedicated=index[(folder,address)]
            rd=readme_index(src,folder,readmes)
            m["dedicated_paths"]=dedicated
            m["readme_entries"]=rd["entries"].get(address,[]) if rd else None
            m["readme_blob"]=rd["blob"] if rd else None
            m["disposition"]="same_address_restart_candidate" if address==section else (
                 "different_address_dedicated_file_observed" if dedicated else "different_address_no_dedicated_file_observed")
            extras_count[m["disposition"]]+=1
        row={"source_path":p,"file_id":f["id"],"source_blob":blob,"source_sha256":digest,
             "file_section":section,"initial_root_line":initial,"additional_markers":extra,"root_state":state,
             "legal_replay_eligible":False}
        if p==EMP:
            require(blob==EMP_BLOB and section=="13B" and [m["section"] for m in extra]==["13C","13D"],"employment root fixture")
            require(all(not m["dedicated_paths"] and m["readme_entries"]==[] and m["readme_blob"]==EMP_README_BLOB for m in extra),"employment index fixture")
            row["source_review"]={"url":EMP_URL,"pdf_pages":[15,16],"edition":"2018-10-01","verification":"JTKSM_hosted_reprint_page_images_reviewed",
                "observed_sections":["13B","13C","13D"],"disposition":"source_confirmed_distinct_sections_combined_in_extraction"}
            controls.add(p)
        row["id"]=exact_id(row);file_rows.append(row)
        for q in bycue.get(p,[]):
            restored(ls,q["cue_anchor"]);restored(ls,q["target_anchor"])
            line=q["cue_anchor"]["line"]
            preceding=[m for m in extra if m["line"]<=line]
            c={"prior_v86_id":q["id"],"root_record_id":row["id"],"source_path":p,"source_blob":blob,
               "file_section":section,"cue_line":line,"root_state":state,
               "preceding_additional_root_marker":preceding[-1]["section"] if preceding else None,
               "scope_disposition":"withhold_new_binding" if state!="single_verified_root" else "eligible_for_bounded_direct_grammar",
               "prior_graph_record_id":graph[q["id"]]["id"] if q["id"] in graph else None,
               "prior_bound_requires_root_review":q["id"] in graph and state!="single_verified_root",
               "legal_replay_eligible":False}
            c["id"]=exact_id(c);cue_rows.append(c)
        src.cache.pop(p,None)
    require(controls=={EMP},"missing source-reviewed fixture")
    require(sum(counts.values())==len(file_rows)==31457 and len({r["id"] for r in file_rows})==31457,"file conservation")
    require(len(cue_rows)==len({r["prior_v86_id"] for r in cue_rows})==1283,"cue root conservation")
    require(sum(r["prior_graph_record_id"] is not None for r in cue_rows)==405,"graph link conservation")
    return {"principal_files_screened":31457,"root_states":dict(counts),"additional_root_marker_counts":dict(extras_count),
            "additional_root_markers":sum(extras_count.values()),
            "source_confirmed_embedded_sections":2,
            "cue_root_states":dict(Counter(r["root_state"] for r in cue_rows)),
            "prior_bound_root_review_candidates":sum(r["prior_bound_requires_root_review"] for r in cue_rows)},file_rows,cue_rows,index

def parse_variant(text):
    d=parse_base(text)
    if d is not None:return d
    for form,rx in VARIANTS:
        h=rx.fullmatch(text)
        if not h:continue
        g=h.groupdict()
        low=positive_amount(g["lower"]) if g.get("lower") else None
        high=positive_amount(g.get("upper") or g.get("cap"))
        term=positive_amount(g["term"],1000)
        if high is None or term is None or (g.get("lower") and low is None):return None
        return {"literal_form":form,"fine_lower_ringgit":low,"fine_upper_ringgit":high,
                "fine_lower_status":"explicit" if low is not None else "not_stated",
                "fine_interval_status":"ordered" if low is not None and low<=high else "inverted_literal_bounds" if low is not None else "maximum_only",
                "imprisonment_max_months":term*(12 if g["unit"].lower().startswith("year") else 1),
                "amount_ranges":{k:h.span(k) for k in ("lower","upper","cap","term","unit") if g.get(k)}}
    return None

def parse_sentence(text,section):
    if not text.endswith("."):return None
    h=PREFIX.match(text)
    if h is None:return None
    values=[(h["target"],h.span("target"))]
    for m in ADDRESS_TOKEN.finditer(h["more"]):
        off=h.start("more");values.append((m[0],(off+m.start(),off+m.end())))
    if len(values)>8 or len({v.startswith("(") for v,_ in values})!=1:return None
    targets=[]
    for value,span in values:
        t=target_address(h["kind"],value,section)
        if t is None:return None
        targets.append({"target":t,"range":span})
    if len({(t["target"]["section"],t["target"]["subsection"]) for t in targets})!=len(targets):return None
    b=parse_variant(text[h.end():-1])
    if b is None:return None
    # "punished with" is only accepted with the explicit conjunction form.
    if "punished with" in h["penalty_intro"].lower() and b["literal_form"]!="prison_and_fine":return None
    b["sanction_range"]=(h.end(),len(text)-1)
    b["amount_ranges"]={k:(h.end()+a,h.end()+z) for k,(a,z) in b["amount_ranges"].items()}
    return {"actor_literal":h["actor"].lower(),"actor_range":h.span("actor"),
            "relative_pronoun":h["relative"].lower(),"penalty_intro_literal":h["penalty_intro"].lower(),
            "verb":h["verb"].lower(),"target_connective":"or" if len(targets)>1 else "single",
            "targets":targets,"base_sanction":b,"cue_range":h.span("target")}

def discover(ls,section):
    first,extra=root_markers(ls,section)
    if first is None or extra:return {}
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
        b["amount_parts"]={k:span_parts(ls,parts,*v) for k,v in b.pop("amount_ranges").items()}
        d.update(source_parent=parent,clause_parts=span_parts(ls,parts,0,len(text)))
        out[k]=d
    return out

def recover(src,v86,v90,scopes,index):
    byscope={r["prior_v86_id"]:r for r in scopes}
    old={r["id"]:r for r in v86["cue_ledger"]}
    require(len(old)==len(byscope)==1283 and set(old)==set(byscope),"scope denominator")
    prior=v90["cue_overlay"]
    require(len(prior)==1283 and {r["prior_v86_id"] for r in prior}==set(old),"v90 cue denominator")
    bound={"prior_bound_preserved","recovered_closed_clause"}
    require(sum(r["disposition"] in bound for r in prior)==405,"prior bound denominator")
    groups=defaultdict(list)
    for r in prior:groups[r["source_path"]].append(r)
    rows=[];controls=set();cache={}
    for path,group in sorted(groups.items()):
        ls,blob,digest=src.get(path);section=old[group[0]["prior_v86_id"]]["source_section"]
        ds=discover(ls,section)
        for r in group:
            q=old[r["prior_v86_id"]];scope=byscope[q["id"]]
            require(r["id"]==exact_id(r) and q["id"]==exact_id(q) and scope["id"]==exact_id(scope),"prior ID drift")
            require(blob==q["blob"]==r["source_blob"]==scope["source_blob"] and path==q["path"],"cue binding drift")
            restored(ls,q["cue_anchor"]);restored(ls,q["target_anchor"])
            state="prior_bound_preserved" if r["disposition"] in bound else "root_scope_quarantined" if scope["scope_disposition"]=="withhold_new_binding" else "deferred_retained"
            row={"prior_v90_id":r["id"],"prior_v86_id":q["id"],"root_scope_id":scope["id"],"source_path":path,"source_blob":blob,
                 "disposition":state,"legal_effect":"unresolved","confirmed_legal_defect":False,"legal_replay_eligible":False}
            k=(q["target_anchor"]["line"],tuple(q["target_anchor"]["span"]["codepoints"]))
            d=ds.get(k)
            if state=="deferred_retained" and d is not None:
                require(d["targets"][0]["target"]==q["target"],"first target drift")
                obs=[]
                for t in d["targets"]:
                    address=t["target"];paths=index[(path.rsplit("/",1)[0],address["section"])]
                    obs.append(observe_target(src,{"path":path,"target":address,"target_section_paths":paths},cache))
                row["observation"]=d;row["target_observations"]=obs
                b=d["base_sanction"]
                row["disposition"]="parsed_target_unresolved" if not all(t["status"] in OK_TARGET for t in obs) else (
                    "inverted_literal_bounds_review" if b["fine_interval_status"]=="inverted_literal_bounds" else "recovered_actor_or_sanction_variant")
                if path in CONTROLS and d["source_parent"]==CONTROLS[path][2]:
                    pin,s,parent,target,fine,term,form=CONTROLS[path]
                    require((blob,section)==(pin,s) and [t["target"] for t in d["targets"]]==[{"section":s,"subsection":target}],"control target drift")
                    require((b["fine_upper_ringgit"],b["imprisonment_max_months"],b["literal_form"])==(fine,term,form),"control amount drift")
                    require(row["disposition"]=="recovered_actor_or_sanction_variant","control binding")
                    controls.add(path)
            if path==EMP:
                require(blob==EMP_BLOB and not ds and state=="root_scope_quarantined","employment quarantine drift")
            row["id"]=exact_id(row);rows.append(row)
        src.cache.pop(path,None)
    require(controls==set(CONTROLS),"actor fixture coverage "+repr(sorted(set(CONTROLS)-controls)))
    require(len(rows)==len({r["id"] for r in rows})==1283,"overlay conservation")
    require({r["prior_v86_id"] for r in rows}==set(old),"cue identity conservation")
    c=Counter(r["disposition"] for r in rows)
    got=[r for r in rows if r["disposition"]=="recovered_actor_or_sanction_variant"]
    require(c["prior_bound_preserved"]==405 and sum(c.values())==1283,"disposition conservation")
    return {"prior_bound_preserved":405,"newly_bound_clauses":len(got),"total_bound_cues":405+len(got),
            "remaining_unbound_cues":878-len(got),"cue_dispositions":dict(c),
            "new_target_edges":sum(len(r["observation"]["targets"]) for r in got),
            "actor_literals":dict(Counter(r["observation"]["actor_literal"] for r in got)),
            "sanction_forms":dict(Counter(r["observation"]["base_sanction"]["literal_form"] for r in got)),
            "positive_controls":len(controls)},rows

def lean_text(c):
    states=c["root_states"];a=states.get("single_verified_root",0);b=states.get("additional_root_markers",0);d=states.get("initial_root_unconfirmed",0)
    return "\n".join(["namespace EmbeddedAddressActorsV92V93",
        "structure Address where", "  sectionNumber : String", "  subsectionNumber : Nat", "  deriving DecidableEq",
        "theorem embedded_address_distinct : (⟨\"13C\",1⟩ : Address) ≠ ⟨\"13B\",1⟩ := by decide",
        "theorem embedded_duty_distinct : (⟨\"13D\",1⟩ : Address) ≠ ⟨\"13C\",1⟩ := by decide",
        f"theorem file_conservation : ({a} : Nat) + {b} + {d} = 31457 := by decide",
        f"theorem cue_conservation : ({c['total_bound_cues']} : Nat) + {c['remaining_unbound_cues']} = 1283 := by decide",
        "end EmbeddedAddressActorsV92V93",""])

class Tests(unittest.TestCase):
    def test_root(self):
        ls=["# Section 13B. Test","13b. (1) Duty.","(2) Other.","13c. (1) New duty.","(2) Other.","13D. (1) Third duty."]
        first,extra=root_markers(ls,"13B")
        self.assertEqual(first,2)
        self.assertEqual([r["section"] for r in extra],["13C","13D"])
        self.assertEqual(discover(ls,"13B"),{})
    def test_wrong_heading(self):
        self.assertEqual(root_markers(["# Section 1. Test","2. (1) Duty."],"1"),(None,[]))
    def test_actor(self):
        s="A central depository which contravenes subsection (1) shall be guilty of an offence and shall, on conviction, be liable to a fine not exceeding five hundred thousand ringgit or to imprisonment for a term not exceeding two years or to both."
        d=parse_sentence(s,"36")
        self.assertEqual(d["actor_literal"],"a central depository")
        self.assertEqual(d["base_sanction"]["fine_upper_ringgit"],500000)
    def test_combined(self):
        s="A person who contravenes subsection (1) commits an offence and shall, on conviction, be punished with imprisonment for a term not exceeding ten years and shall also be liable to a fine not exceeding ten million ringgit."
        d=parse_sentence(s,"139B")
        self.assertEqual(d["base_sanction"]["literal_form"],"prison_and_fine")
        self.assertEqual(d["base_sanction"]["imprisonment_max_months"],120)
    def test_negative(self):
        s="Any agent who contravenes subsection (2) commits an offence and shall, on conviction, be liable to a fine not exceeding ten thousand ringgit or to imprisonment for a term not exceeding two years."
        self.assertEqual(parse_sentence(s,"25")["base_sanction"]["literal_form"],"fine_or_prison_both_not_stated")
        for x in (s.replace("subsection (2)","subsection (2) of Act 10"),s.replace("ten thousand","*ten thousand"),s[:-1]+" for each person.",s.replace("Any agent","Any unknown actor")):
            self.assertIsNone(parse_sentence(x,"25"),x)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    for n in ("v75","v79","v86","v90","v91","output","lean"):p.add_argument("--"+n,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.v75,a.v79,a.v86,a.v90,a.v91,a.output,a.lean)),"missing inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw={k:getattr(a,k).read_bytes() for k in ("v75","v79","v86","v90","v91")}
    docs={k:json.loads(v) for k,v in raw.items()}
    for k,d in docs.items():
        require(d["version"]=="v0."+k[1:] and d["corpus_revision"]==PIN and d["research_revision"]==rev,"baseline drift "+k)
    for consumer,producer in (("v79","v75"),("v86","v75"),("v86","v79"),("v90","v86"),("v91","v86"),("v91","v90")):
        require(docs[consumer]["input_hashes"][producer]==sha256(raw[producer]),"input hash chain "+consumer)
    files=docs["v75"]["files"]+docs["v79"]["additional_files"]
    require(len(files)==len({f["source_path"] for f in files})==84351,"file inventory")
    cues=docs["v86"]["cue_ledger"];bycue=defaultdict(list)
    for q in cues:bycue[q["path"]].append(q)
    counts,roots,scopes,index=inventory(src,files,bycue,docs["v91"])
    more,rows=recover(src,docs["v86"],docs["v90"],scopes,index)
    counts.update(more,confirmed_legal_defects=0,legal_replay_eligible=0)
    lean=lean_text(counts)
    report={"version":"v0.93","research_revision":rev,"corpus_revision":PIN,
            "input_hashes":{k:sha256(v) for k,v in raw.items()},"counts":counts,
            "file_root_inventory":roots,"cue_scope_overlay":scopes,"cue_recovery_overlay":rows,
            "preserved_v91_graph_ids":[r["id"] for r in docs["v91"]["clauses"]],"lean_sha256":sha256(lean.encode()),
            "limits":"Bounded line-initial (1) root marker inventory; not complete embedded section detection. Marker observations are review candidates, not legal addresses. No new binding in contaminated files. Literal sanctions are not actual legal outcomes."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(lean)
    print(json.dumps({"counts":counts,
      "embedded_examples":[{"path":r["source_path"],"section":r["file_section"],"markers":[{"section":m["section"],"line":m["line"],"disposition":m["disposition"]} for m in r["additional_markers"]]} for r in roots if r["additional_markers"]][:40],
      "source_reviewed_root_records":[r["id"] for r in roots if "source_review" in r],
      "prior_bound_root_review":[{"path":r["source_path"],"cue":r["prior_v86_id"],"state":r["root_state"]} for r in scopes if r["prior_bound_requires_root_review"]][:100],
      "new_examples":[{"path":r["source_path"],"actor":r["observation"]["actor_literal"],"form":r["observation"]["base_sanction"]["literal_form"]} for r in rows if r["disposition"]=="recovered_actor_or_sanction_variant"][:30],
      "report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
