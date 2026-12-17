#!/usr/bin/env python3
"""v94: image-reviewed virtual section slices for Act246; no source rewrite."""
from __future__ import annotations
import argparse,json,re,unittest
from collections import Counter
from pathlib import Path
from reference_spans import ROOT,PIN,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id
from gap_penalty_replay_v84_v85 import restored
from direct_offence_coverage_v86 import make_anchor,span_parts
from embedded_address_actors_v92_v93 import EMP,EMP_BLOB,EMP_URL,parse_sentence

HEADINGS={"13B":"Assignment or transfer of licence","13C":"Rent or lease of licence","13D":"Identification document"}
# One-based original source line ranges. No inferred global segmentation.
LAYOUT={"13B":(3,5),"13C":(9,11),"13D":(13,27)}
PARENT=re.compile(r"^(?:(?P<root>\d+[a-z]*)\.\s+)?\((?P<parent>\d+)\)\s+",re.I)
FIXTURES={
 ("13B","2"):([("13B","1")],100000,24,"fine_or_prison_or_both",5),
 ("13C","2"):([("13C","1")],100000,24,"fine_or_prison_or_both",11),
 ("13D","4"):([("13D","1"),("13D","2")],10000,None,"fine_only",19),
 ("13D","7"):([("13D","6")],10000,None,"fine_only",None),
}
def section_slices(ls):
    require(len(ls)==27,"source line count drift")
    require(ls[0]=="# Section 13B. "+HEADINGS["13B"],"first heading drift")
    require(ls[6]==HEADINGS["13C"] and ls[10].endswith(". "+HEADINGS["13D"]),"heading boundary drift")
    stop=len(ls[10])-len(HEADINGS["13D"])-1
    headings=[{"section":"13B","source":make_anchor(ls,0,0,len(ls[0]))},
              {"section":"13C","source":make_anchor(ls,6,0,len(ls[6]))},
              {"section":"13D","source":make_anchor(ls,10,stop+1,len(ls[10]))}]
    sections=[]
    for sec,(lo,hi) in LAYOUT.items():
        parts=[]
        for n in range(lo,hi+1):
            l=ls[n-1]
            if not l.strip():continue
            end=stop if sec=="13C" and n==11 else len(l)
            parts.append(make_anchor(ls,n-1,0,end))
        row={"section":sec,"heading":next(h["source"] for h in headings if h["section"]==sec),
             "body_parts":parts,"source_path":EMP,"source_blob":EMP_BLOB,
             "scope":"source_reviewed_virtual_section","legal_replay_eligible":False}
        row["id"]=exact_id(row);sections.append(row)
    # All non-whitespace source characters, including embedded headings, must
    # be present exactly once in the virtual inventory.
    count=Counter()
    for s in sections:
        for a in [s["heading"]]+s["body_parts"]:
            restored(ls,a)
            x,y=a["span"]["codepoints"];n=a["line"]
            for k in range(x,y):count[(n,k)]+=1
    required={(n+1,k) for n,l in enumerate(ls) for k,c in enumerate(l) if not c.isspace()}
    require(required<=set(count) and all(v==1 for v in count.values()),"character conservation")
    return sections,len(required)

def subsection_blocks(ls,section):
    result=[];current=None
    for a in section["body_parts"]:
        text=restored(ls,a);i=a["line"]-1;offset=a["span"]["codepoints"][0]
        # Source-image-verified continuation, not a second subsection (6).
        split=i==26 and section["section"]=="13D"
        m=None if split else PARENT.match(text)
        if m:
            if current:result.append(current)
            parent=m["parent"]
            require(not m["root"] or m["root"].upper()==section["section"],"root address drift")
            current={"parent":parent,"anchor":make_anchor(ls,i,offset+m.start("parent"),offset+m.end("parent")),"chunks":[]}
            offset+=m.end();text=text[m.end():]
        require(current is not None and bool(text),"unanchored subsection")
        current["chunks"].append((i,offset,text))
    if current:result.append(current)
    require([r["parent"] for r in result]==[str(n) for n in range(1,len(result)+1)],"subsection order drift")
    return result

def joined(chunks):
    pieces=[];text=[];pos=0
    for i,off,t in chunks:
        pieces.append((i,off,pos,pos+len(t)));text.append(t);pos+=len(t)+1
    return " ".join(text),pieces

def recover(src,v86,v93):
    ls,blob,digest=src.get(EMP)
    require(blob==EMP_BLOB,"pinned source drift")
    sections,char_count=section_slices(ls)
    roots=[r for r in v93["file_root_inventory"] if r["source_path"]==EMP]
    require(len(roots)==1 and roots[0]["id"]==exact_id(roots[0]),"root lineage")
    root=roots[0]
    require(root["source_blob"]==blob and [r["section"] for r in root["additional_markers"]]==["13C","13D"],"root review drift")
    require(root["source_review"]["observed_sections"]==list(LAYOUT),"page review drift")
    cues=[r for r in v86["cue_ledger"] if r["path"]==EMP]
    require(len(cues)==3 and {r["cue_anchor"]["line"] for r in cues}=={5,11,19},"old cue inventory")
    old93={r["prior_v86_id"]:r for r in v93["cue_recovery_overlay"] if r["source_path"]==EMP}
    require(set(old93)=={r["id"] for r in cues} and all(r["disposition"]=="root_scope_quarantined" for r in old93.values()),"quarantine lineage")
    byline={r["cue_anchor"]["line"]:r for r in cues}
    rows=[];seen=set();other=[]
    for sec in sections:
        blocks=subsection_blocks(ls,sec)
        require(len(blocks)==(7 if sec["section"]=="13D" else 2),"parent inventory")
        sec["subsections"]=[{"parent":b["parent"],"anchor":b["anchor"]} for b in blocks]
        sec["id"]=exact_id(sec)
        observed={b["parent"] for b in blocks}
        for b in blocks:
            text,parts=joined(b["chunks"])
            key=(sec["section"],b["parent"])
            if key not in FIXTURES:
                if key==("13D","5"):
                    require(text.startswith("Any employee of a private employment agency who fails to produce") and text.endswith("two thousand ringgit."),"nonreference control drift")
                    other.append({"section":"13D","parent":"5","clause_parts":span_parts(ls,parts,0,len(text)),
                        "disposition":"source_reviewed_nonreference_offence_outside_v86_census"})
                continue
            d=parse_sentence(text,sec["section"])
            require(d is not None,"closed sentence not recovered "+repr(key))
            ts,high,term,form,line=FIXTURES[key]
            require([(t["target"]["section"],t["target"]["subsection"]) for t in d["targets"]]==ts,"virtual target drift")
            require(all(s==sec["section"] and p in observed for s,p in ts),"virtual target not observed")
            base=d["base_sanction"]
            require((base["fine_upper_ringgit"],base["imprisonment_max_months"],base["literal_form"])==(high,term,form),"sanction drift")
            cue=span_parts(ls,parts,*d.pop("cue_range"))
            old=None
            if line is not None:
                old=byline[line];require(old["id"]==exact_id(old),"old cue ID drift")
                require(len(cue)==1 and cue[0]==old["target_anchor"],"original target span drift")
                seen.add(old["id"])
            else:
                require(key==("13D","7") and cue[0]["line"]==27 and b["anchor"]["line"]==25,"split-reference drift")
            d["actor_parts"]=span_parts(ls,parts,*d.pop("actor_range"))
            for t in d["targets"]:t["target_parts"]=span_parts(ls,parts,*t.pop("range"))
            base["sanction_parts"]=span_parts(ls,parts,*base.pop("sanction_range"))
            base["amount_parts"]={n:span_parts(ls,parts,*v) for n,v in base.pop("amount_ranges").items()}
            row={"virtual_section_id":sec["id"],"section":sec["section"],"parent":b["parent"],
                 "parent_anchor":b["anchor"],"source_path":EMP,"source_blob":blob,
                 "source_clause_parts":span_parts(ls,parts,0,len(text)),"observation":d,
                 "prior_v86_id":old["id"] if old else None,"prior_v93_quarantine_id":old93[old["id"]]["id"] if old else None,
                 "disposition":"source_reviewed_virtual_reference" if old else "source_reviewed_split_reference_outside_v86_census",
                 "legal_effect":"unresolved","confirmed_legal_defect":False,"legal_replay_eligible":False}
            row["id"]=exact_id(row);rows.append(row)
    require(seen=={r["id"] for r in cues} and len(rows)==4 and len(other)==1,"observation conservation")
    counts={"source_reviewed_virtual_sections":3,"new_virtual_addresses":2,"nonwhitespace_characters_preserved":char_count,
            "prior_quarantined_cues_recovered":3,"new_split_reference_observations_outside_v86":1,
            "nonreference_observations_outside_v86":1,"target_edges":sum(len(r["observation"]["targets"]) for r in rows),
            "source_modified":False,"confirmed_legal_defects":0,"legal_replay_eligible":0}
    return counts,sections,rows,other

def lean_text():
    return "\n".join(["namespace VirtualAct246V94",
      "structure Address where", "  sectionNumber : String", "  parentNumber : Nat", "  deriving DecidableEq",
      "def references : List Address := [⟨\"13B\",1⟩,⟨\"13C\",1⟩,⟨\"13D\",1⟩,⟨\"13D\",2⟩,⟨\"13D\",6⟩]",
      "theorem five_distinct_targets : references.Nodup := by unfold references; decide",
      "theorem reference_count : references.length = 5 := by rfl",
      "theorem section13D_is_not13B : (⟨\"13D\",1⟩ : Address) ≠ ⟨\"13B\",1⟩ := by decide",
      "theorem original_and_new : (3 : Nat) + 1 = 4 := by decide",
      "end VirtualAct246V94",""])

class Tests(unittest.TestCase):
    def test_join(self):
        text,parts=joined([(24,4,"subsection"),(26,0,"(6) commits")])
        self.assertEqual(text,"subsection (6) commits")
        self.assertEqual(parts,[(24,4,0,10),(26,0,11,22)])
    def test_reference(self):
        s="Any private employment agency which contravenes subsection (6) commits an offence and shall, on conviction, be liable to a fine not exceeding ten thousand ringgit."
        self.assertEqual(parse_sentence(s,"13D")["targets"][0]["target"],{"section":"13D","subsection":"6"})
    def test_malformed_fixture(self):
        with self.assertRaises(ValueError):section_slices(["bad"])

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    for n in ("v86","v93","output","lean"):p.add_argument("--"+n,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.v86,a.v93,a.output,a.lean)),"missing inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw86=a.v86.read_bytes();raw93=a.v93.read_bytes();v86=json.loads(raw86);v93=json.loads(raw93)
    for r,v in ((v86,"v0.86"),(v93,"v0.93")):
        require(r["version"]==v and r["corpus_revision"]==PIN and r["research_revision"]==rev,"baseline drift")
    require(v93["input_hashes"]["v86"]==sha256(raw86),"hash chain")
    counts,sections,rows,other=recover(src,v86,v93);lean=lean_text()
    report={"version":"v0.94","research_revision":rev,"corpus_revision":PIN,
            "input_hashes":{"v86":sha256(raw86),"v93":sha256(raw93)},"counts":counts,"virtual_sections":sections,
            "reference_observations":rows,"nonreference_observations":other,
            "source_review":{"url":EMP_URL,"pdf_pages":[15,16],"edition":"2018-10-01","verification":"page_images_reviewed"},
            "lean_sha256":sha256(lean.encode()),
            "limits":"One pinned, page-reviewed reconstruction. Not a generalized embedded-section parser or change to prior cue denominator or operative law."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,indent=2,ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(lean)
    print(json.dumps({"counts":counts,"references":[{"section":r["section"],"parent":r["parent"],"targets":[t["target"] for t in r["observation"]["targets"]],"disposition":r["disposition"]} for r in rows],"report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
