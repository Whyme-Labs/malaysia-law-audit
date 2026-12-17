#!/usr/bin/env python3
"""v86: expanded literal duty-reference census and exact direct offence clauses.

The scan deliberately rejects qualifiers, multiple targets, recidivism and
ambiguous source boundaries. A bound sentence is not a legal determination.
"""
from __future__ import annotations
import argparse,json,re,unittest
from collections import Counter,defaultdict
from pathlib import Path
from reference_spans import ROOT,PIN,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id,make_span,read_span
from inserted_gap_penalty_v82_v83 import CUE as OLD_CUE
from gap_penalty_replay_v84_v85 import restored,fine_value,normal_address,parse_target,observe_target

VERB=r"(?:contravenes(?:\s+or\s+fails\s+to\s+comply\s+with)?|fails\s+to\s+comply\s+with(?:\s+or\s+contravenes)?)"
ADDRESS=r"(?:\(\d+[A-Za-z]*\)|\d+[A-Za-z]*(?:\(\d+[A-Za-z]*\))?)"
CUE_TEXT=r"(?P<verb>"+VERB+r")\s+(?:the provisions of\s+)?(?P<kind>subsection|section)\s+(?P<target>"+ADDRESS+r")(?![\w(])"
CUE=re.compile(r"\b"+CUE_TEXT,re.I)
DIRECT=re.compile(
    r"(?:Any|A|Every)\s+person\s+who\s+"+CUE_TEXT+
    r"\s+(?:(?:commits|is guilty of|shall be guilty of)\s+an?\s+offence\s+and\s+)?"
    r"shall,?\s+on conviction,?\s+be liable to a fine not exceeding\s+(?P<fine>[a-z0-9 ,\-]+?)\s+ringgit"
    r"(?:\s+or to imprisonment for a term not exceeding\s+(?P<term>[a-z0-9 -]+?)\s+(?P<unit>years?|months?)\s+or to both)?\.",re.I)
HEAD=re.compile(r"^#\s+Section\s+(\d+[A-Za-z]*)(?:[.\s]|$)",re.I)
ROOT_LINE=re.compile(r"^\s*(?P<section>\d+[A-Za-z]*)\.\s+(?:\((?P<parent>\d+[A-Za-z]*)\)\s+)?(?P<body>.*)$")
PARENT_LINE=re.compile(r"^\s*\((?P<parent>\d+[A-Za-z]*)\)\s+(?P<body>.*)$")
BOUNDARY=re.compile(r'^\s*(?:#|\||\([A-Za-z0-9]+\)\s|\d+[A-Za-z]*\.\s)|["“”]|\bProvided (?:always )?that\b',re.I)
CONTROL={
 "acts/2020/827-currency/s-024.md":("f7400851cf6b721ffd6a29db62c6e88c6959c65e",5000000),
 "acts/2020/827-currency/s-045.md":("0ff1ea92b05a8317a942905ee7723a30a6b9f610",100000),
 "acts/1953/647-animals/s-055.md":("472049f44537168e9eab74b232fa6b093a772149",15000),
}
NEG="acts/2009/698-feed/s-019.md"
NEG_BLOB="b9cac81228747926f589a19d3ecbcf1f914dba43"

def make_anchor(ls,i,a,b):
    span=make_span(ls[i],a,b)
    require(read_span(ls[i],span)==ls[i][a:b],"source span drift")
    return {"line":i+1,"span":span,"text_sha256":sha256(ls[i][a:b].encode())}
def key(path,a):
    return (path,a["line"],tuple(a["span"]["codepoints"]))
def target_address(kind,s,section):
    if re.fullmatch(r"\(\d+[A-Za-z]*\)",s):
        return {"section":section,"subsection":normal_address(s[1:-1])} if kind.lower()=="subsection" else None
    t=parse_target(s)
    if t is None or (kind.lower()=="subsection")!=(t["subsection"] is not None):return None
    return t

def direct_blocks(ls,section):
    if not ls:return []
    h=HEAD.match(ls[0])
    if not h or normal_address(h[1])!=section:return []
    start=next((i for i,l in enumerate(ls[1:],1) if l.strip()),None)
    if start is None:return []
    m=ROOT_LINE.fullmatch(ls[start])
    if not m or normal_address(m["section"])!=section:return []
    anchors=[(start,m)]
    for i in range(start+1,len(ls)):
        h=PARENT_LINE.fullmatch(ls[i])
        if h:anchors.append((i,h))
    parents=[normal_address(h["parent"]) if h["parent"] else None for _,h in anchors]
    if len(parents)!=len(set(parents)) or (parents[0] is None and len(parents)>1):return []
    if parents[0] not in (None,"1"):return []
    return [(i,anchors[k+1][0] if k+1<len(anchors) else len(ls),m,parents[k])
            for k,(i,m) in enumerate(anchors)]

def joined_block(ls,lo,hi,m):
    segments=[];chunks=[];pos=0
    for i in range(lo,hi):
        l=ls[i];off=m.start("body") if i==lo else 0
        s=l[off:]
        if not s.strip():continue
        if BOUNDARY.search(s):return None
        a=off+len(s)-len(s.lstrip());b=len(l.rstrip())
        t=l[a:b]
        if len(chunks)>=6 or pos+len(t)>1800:return None
        segments.append((i,a,pos,pos+len(t)))
        chunks.append(t);pos+=len(t)+1
    return " ".join(chunks),segments

def span_parts(ls,segments,a,b):
    pieces=[]
    for i,off,lo,hi in segments:
        x,y=max(a,lo),min(b,hi)
        if x<y:pieces.append(make_anchor(ls,i,off+x-lo,off+y-lo))
    require(bool(pieces),"empty joined span")
    return pieces

def direct_observations(ls,section):
    out={}
    for lo,hi,m,parent in direct_blocks(ls,section):
        joined=joined_block(ls,lo,hi,m)
        if joined is None:continue
        t,parts=joined
        h=DIRECT.fullmatch(t)
        if h is None:continue
        target=target_address(h["kind"],h["target"],section)
        fine=fine_value(h["fine"]);term=fine_value(h["term"]) if h["term"] else None
        if target is None or fine is None or fine>1000000000 or (h["term"] and term is None):continue
        target_parts=span_parts(ls,parts,*h.span("target"))
        # Lexical denominator is single-line cues only. Multi-line sanctions
        # are supported, but a split target belongs to a future census.
        if len(target_parts)!=1:continue
        a=target_parts[0];k=(a["line"],tuple(a["span"]["codepoints"]))
        require(k not in out,"direct target ambiguity")
        out[k]={"source_parent":parent,"target":target,"target_anchor":a,
                "verb":h["verb"].lower(),"fine_max_ringgit":fine,
                "fine_parts":span_parts(ls,parts,*h.span("fine")),
                "imprisonment_max_months":None if term is None else term*(12 if h["unit"].lower().startswith("year") else 1),
                "source_clause_parts":span_parts(ls,parts,0,len(t)),
                "grammar":"closed_direct_offence_sentence"}
    return out

def prior_inventory(src,v83):
    old={}
    for r in v83["penalty_occurrences"]:
        require(r["id"]==exact_id(r),"prior accepted ID")
        k=key(r["path"],r["target_anchor"])
        require(k not in old,"prior target collision")
        old[k]={"id":r["id"],"state":"accepted"}
    for r in v83["deferred_cues"]:
        require(r["id"]==exact_id(r),"prior deferred ID")
        ls,blob,_=src.get(r["path"])
        require(blob==r["blob"],"prior deferred blob drift")
        a=r["cue_anchor"];value=restored(ls,a);h=OLD_CUE.fullmatch(value)
        require(h is not None,"prior cue grammar drift")
        off=a["span"]["codepoints"][0]
        target=make_anchor(ls,a["line"]-1,off+h.start("target"),off+h.end("target"))
        k=key(r["path"],target)
        require(k not in old,"prior target collision")
        old[k]={"id":r["id"],"state":"deferred","reason":r["reason"]}
        src.cache.pop(r["path"],None)
    require(len(old)==39 and Counter(r["state"] for r in old.values())=={"accepted":3,"deferred":36},"prior denominator")
    return old

def scan(src,v75,v79,v83,v85):
    files=v75["files"]+v79["additional_files"]
    require(len(files)==len({r["source_path"] for r in files})==84351,"file inventory")
    eligible=[r for r in files if r["identity"]["family"]=="act" and r["identity"]["kind"]=="section" and not r["identity"]["amending"]]
    require(len(eligible)==31457,"principal file denominator")
    index=defaultdict(list)
    for f in eligible:index[(f["source_path"].rsplit("/",1)[0],f["identity"]["number"])].append(f["source_path"])
    old=prior_inventory(src,v83)
    require(v85["counts"]["accepted_replayed"]==3 and v85["counts"]["deferred_replayed"]==36,"v85 replay drift")
    seen=set();rows=[];target_cache={};controls=set();negative=False
    for f in eligible:
        p=f["source_path"];section=f["identity"]["number"]
        ls,blob,digest=src.get(p)
        require(blob==f["source_blob"] and digest==f["source_sha256"],"source file drift "+p)
        lexical=[(i,h) for i,l in enumerate(ls) for h in CUE.finditer(l)]
        if not lexical:
            src.cache.pop(p,None);continue
        direct=direct_observations(ls,section)
        matched=set()
        for i,h in lexical:
            target=make_anchor(ls,i,*h.span("target"));k=key(p,target)
            q=old.get(k)
            if q:
                require(k not in seen,"prior cue double link");seen.add(k)
            local_key=(target["line"],tuple(target["span"]["codepoints"]))
            d=direct.get(local_key)
            if d:matched.add(local_key)
            row={"path":p,"blob":blob,"file_id":f["id"],"source_section":section,
                 "cue_anchor":make_anchor(ls,i,h.start(),h.end()),"target_anchor":target,
                 "target":target_address(h["kind"],h["target"],section),
                 "prior_v83":q,"disposition":"unsupported_direct_grammar","legal_effect":"unresolved",
                 "confirmed_legal_defect":False,"legal_replay_eligible":False}
            if q and q["state"]=="accepted":
                row["disposition"]="prior_accepted_preserved"
            elif d:
                require(d["target"]==row["target"],"target resolution drift")
                row["direct_observation"]=d
                target_paths=index[(p.rsplit("/",1)[0],d["target"]["section"])]
                row["target_observation"]=observe_target(src,{"path":p,"target":d["target"],"target_section_paths":target_paths},target_cache)
                row["disposition"]="prior_deferred_recovered" if q else "new_direct_observation"
            elif q:
                row["disposition"]="prior_deferred_retained"
            row["id"]=exact_id(row);rows.append(row)
            if p in CONTROL and d:
                pin,amount=CONTROL[p]
                require(blob==pin and d["fine_max_ringgit"]==amount and d["target"]=={"section":section,"subsection":"1"} and d["source_parent"]=="2","positive control drift")
                require(row["disposition"]=="new_direct_observation" and row["target_observation"]["status"]=="subsection_label_observed","control binding")
                controls.add(p)
            if p==NEG:
                require(blob==NEG_BLOB,"negative control blob drift")
                require(d is None,"recidivist clause incorrectly bound")
                negative=True
        # Direct grammar may match a cue split across physical lines; that
        # is outside the single-line lexical census, not a missing record.
        src.cache.pop(p,None)
    require(seen==set(old),"prior cue conservation")
    require(controls==set(CONTROL) and negative,"pinned fixture coverage")
    require(len(rows)==len({r["id"] for r in rows}),"cue ID uniqueness")
    c=Counter(r["disposition"] for r in rows)
    require(c["prior_accepted_preserved"]==3 and c["prior_deferred_recovered"]+c["prior_deferred_retained"]==36,"prior disposition conservation")
    require(sum(c.values())==len(rows),"expanded denominator")
    counts={"principal_files_screened":len(eligible),"expanded_literal_cues":len(rows),
            "prior_accepted_preserved":3,"prior_deferred_recovered":c["prior_deferred_recovered"],
            "prior_deferred_retained":c["prior_deferred_retained"],"new_direct_observations":c["new_direct_observation"],
            "new_unsupported_cues":c["unsupported_direct_grammar"],"dispositions":dict(c),
            "direct_target_statuses":dict(Counter(r["target_observation"]["status"] for r in rows if "target_observation" in r)),
            "confirmed_legal_defects":0,"legal_replay_eligible":0}
    return counts,rows

def lean_text(c):
    return "\n".join(["namespace DirectOffenceCoverageV86",
        f"theorem old_deferred_conservation : ({c['prior_deferred_recovered']} : Nat) + {c['prior_deferred_retained']} = 36 := by decide",
        f"theorem expanded_cue_conservation : (3 : Nat) + {c['prior_deferred_recovered']} + {c['prior_deferred_retained']} + {c['new_direct_observations']} + {c['new_unsupported_cues']} = {c['expanded_literal_cues']} := by decide",
        "theorem local_reference_is_not_root : (24,1) ≠ (24,0) := by decide",
        "end DirectOffenceCoverageV86",""])

class Tests(unittest.TestCase):
    def example(self,tail=None):
        return ["# Section 24. Test","24. (1) No person shall act.","(2) Any person who contravenes subsection (1) commits an offence and shall, on conviction, be liable to a fine not exceeding five million ringgit."+("" if tail is None else tail)]
    def test_local(self):
        rows=list(direct_observations(self.example(),"24").values())
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["target"],{"section":"24","subsection":"1"})
        self.assertEqual(rows[0]["fine_max_ringgit"],5000000)
    def test_standalone(self):
        lines=["# Section 24. Test","24. Any person who fails to comply with section 23 shall, on conviction, be liable to a fine not exceeding one thousand ringgit."]
        r=list(direct_observations(lines,"24").values())
        self.assertEqual(len(r),1);self.assertIsNone(r[0]["source_parent"])
    def test_qualified(self):
        for tail in (" For a second offence the fine is higher.", " Provided that the court may order compensation."):
            self.assertEqual(direct_observations(self.example(tail),"24"),{})
        for replacement in ("subsection (1) of Act 10","subsection (1) or (2)"):
            ls=self.example();ls[-1]=ls[-1].replace("subsection (1)",replacement)
            self.assertEqual(direct_observations(ls,"24"),{})
    def test_multiline(self):
        ls=self.example();ls[-1]=ls[-1].replace("five million ringgit.","five million");ls.append("ringgit.")
        self.assertEqual(len(direct_observations(ls,"24")),1)
    def test_heading(self):
        self.assertEqual(direct_observations(self.example(),"25"),{})

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    for n in ("v75","v79","v83","v85","output","lean"):p.add_argument("--"+n,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.v75,a.v79,a.v83,a.v85,a.output,a.lean)),"missing inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw={k:getattr(a,k).read_bytes() for k in ("v75","v79","v83","v85")}
    v75,v79,v83,v85=[json.loads(raw[k]) for k in raw]
    for r,v in ((v75,"v0.75"),(v79,"v0.79"),(v83,"v0.83"),(v85,"v0.85")):
        require(r["version"]==v and r["corpus_revision"]==PIN and r["research_revision"]==rev,"baseline drift")
    require(v83["input_hashes"]["v75"]==sha256(raw["v75"]) and v83["input_hashes"]["v79"]==sha256(raw["v79"]) and v85["input_hashes"]["v83"]==sha256(raw["v83"]),"input hash chain")
    counts,rows=scan(src,v75,v79,v83,v85);lean=lean_text(counts)
    report={"version":"v0.86","corpus_revision":PIN,"research_revision":rev,
            "input_hashes":{k:sha256(v) for k,v in raw.items()},"counts":counts,"cue_ledger":rows,
            "lean_sha256":sha256(lean.encode()),"limits":"Single-line lexical cues and closed direct offence sentence grammar, not a comprehensive offence inventory or legal determination."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(lean)
    print(json.dumps({"counts":counts,
      "prior_deferred_dispositions":[{"path":r["path"],"prior_id":r["prior_v83"]["id"],"disposition":r["disposition"],"reason":r["prior_v83"]["reason"]} for r in rows if r["prior_v83"] and r["prior_v83"]["state"]=="deferred"],
      "report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":
    main()
