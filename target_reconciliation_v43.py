#!/usr/bin/env python3
"""v0.41–v0.43: explicit principal binding, subsection snapshot evidence,
and monotonic cross-Act candidate joins. No authoritative legal replay."""
from __future__ import annotations
import argparse
import json
import re
import unittest
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from reference_spans import ROOT, PIN, git, require, sha256, canonical
from reference_context_v30 import Sources, arrangement, correct_heading, first_body, target_index
from nested_amendments_v37 import CUE, nested_ops
from amendment_audit import parse_file
from amendment_context import resolve_commencement, load_registry
from amendment_triage_v40 import build_operation_index, join_reference

AMEND_ID = re.compile(r"^(a\d+)-", re.I)
AMEND_TITLE = re.compile(r"^#\s+(.+?)\s+\(Amendment(?:\s+No\.\s*\d+)?\)\s+Act\s+\d{4}\s+\[Act\s+(A\d+)\]\s*$", re.I)
PRINCIPAL_TITLE = re.compile(r"^#\s+(.+?)\s+Act\s+(\d{4})\s+\[Act\s+(\d+)\]\s*$", re.I)
DECLARATION = re.compile(
    r"^(\d+)\.\s+The\s+(.+?\s+Act\s+\d{4})\s+\[\s*Act\s+(\d+)\s*\],\s*"
    r"which\s+(?:is referred to as\s+the\s+[“\"']principal Act[”\"']\s+in this Act|"
    r"in this Act is referred to as\s+[“\"'](?:the\s+)?principal Act[”\"']),\s*is amended\s*(.*)$",
    re.I)
DECL_CUE = re.compile(r"\breferred to as\b.{0,70}\bprincipal Act\b",re.I)
ROOT2 = re.compile(r"^(\d+)\.\s+The principal Act is amended in section\s+(\d+[a-z]*)\s*(.*)$",re.I)
HEAD = re.compile(r"^#\s+Section\s+(\d+[a-z]*)\.",re.I)
SUB = re.compile(r"^\s*\((\d+[a-z]*)\)\s*(.*)$",re.I)
DELETED = re.compile(r"^\s*\((?:Deleted|Repealed|Omitted)(?:\s+by\s+[^)]*)?\)\.?\s*$",re.I)
DATE_CUE = re.compile(r"(?:\bIn force:|\blatest in force:)\s*(\d{4}-\d{2}-\d{2})",re.I)

def norm(s):
    return " ".join(s.split()).casefold()

def metadata_date(lines):
    for line in lines[1:6]:
        m=DATE_CUE.search(line)
        if m:
            try: return date.fromisoformat(m[1]).isoformat()
            except ValueError: return None
    return None

def decls(records):
    """Extract whole-instrument declarations from first body lines only.
    An unsupported apparent principal declaration blocks automatic binding."""
    result=[]; unknown=[]
    for path,lines,blob in records:
        n,first=first_body(lines)
        if not DECL_CUE.search(first): continue
        m=DECLARATION.fullmatch(first)
        if not m: unknown.append(path); continue
        if str(parse_file(path.rsplit("/",1)[1]))!=m[1]:
            unknown.append(path); continue
        result.append({"path":path,"blob":blob,"line":n,"section_number":int(m[1]),
                       "principal_act":m[3],"principal_title":m[2],"suffix":m[4]})
    return result,unknown

A_TOC = re.compile(r"^\|\s*\[((?:s|sec)-\d+\.md)\]\(\1\)\s*\|\s*Section\s+(\d+)(?:\.\s+(.+?))?\s*\|\s*$",re.I)

def a_arrangement(lines):
    """A-act tables permit bare Section N rows; retain them for continuity only."""
    entries=[]
    for n,line in enumerate(lines,1):
        m=A_TOC.fullmatch(line)
        if not m: continue
        file,section,heading=m.groups()
        if int(section)!=int(re.search(r"\d+",file).group()): return None
        entries.append({"file":file,"section":int(section),"heading":heading or "","toc_line":n})
    if not entries or len({e["file"] for e in entries})!=len(entries): return None
    if [e["section"] for e in entries]!=list(range(1,len(entries)+1)): return None
    return entries

def binding(sources, inst, paths, index):
    rd=sources.get(inst+"/README.md")
    if not rd: return {"status":"missing_amendment_readme"}
    am=AMEND_TITLE.fullmatch(rd[0][0]) if rd[0] else None
    ident=AMEND_ID.match(inst.rsplit("/",1)[1])
    if not am or not ident or am[2].upper()!=ident[1].upper():
        return {"status":"amendment_title_unconfirmed"}
    entries=a_arrangement(rd[0])
    if not entries: return {"status":"arrangement_unconfirmed"}
    paths_expected={inst+"/"+e["file"] for e in entries}
    if not paths_expected.issubset(set(paths)):
        return {"status":"arrangement_source_missing"}
    records=[]
    # Inspect extra provision files too; do not ignore competing declarations.
    for p in sorted(paths):
        got=sources.get(p)
        if got: records.append((p,got[0],got[1]))
    ds,unknown=decls(records)
    if unknown or len(ds)!=1:
        return {"status":"principal_declaration_ambiguous_or_missing",
                "declaration_count":len(ds),"unsupported_declarations":len(unknown)}
    d=ds[0];act=d["principal_act"]
    if d["section_number"] not in (1,2,3):
        return {"status":"late_principal_declaration"}
    entry=next((e for e in entries if inst+"/"+e["file"]==d["path"]),None)
    if not entry or not correct_heading(entry,sources.get(d["path"])[0]):
        return {"status":"declaration_heading_unconfirmed"}
    _,folders=index
    principal_folders=sorted(folders.get(act,[]))
    if len(principal_folders)!=1:
        return {"status":"principal_folder_missing_or_ambiguous","principal_act_candidate":act}
    folder=principal_folders[0]
    pr=sources.get(folder+"/README.md")
    pm=PRINCIPAL_TITLE.fullmatch(pr[0][0]) if pr and pr[0] else None
    if not pm or pm[3]!=act or norm(pm[1])!=norm(am[1]) or norm(d["principal_title"])!=norm(pm[1]+" Act "+pm[2]):
        return {"status":"principal_title_number_mismatch","principal_act_candidate":act}
    # Verify the short title against the amendment README, not just the folder name.
    short=inst+"/s-001.md"; s1=sources.get(short)
    if not s1:
        return {"status":"short_title_missing"}
    _,line=first_body(s1[0])
    st=re.search(r"\bThis Act may be cited as the (.+?)\.\s*$",line,re.I)
    expected=re.sub(r"\s+\[Act\s+A\d+\]\s*$","",rd[0][0][2:],flags=re.I)
    if not st or norm(st[1])!=norm(expected):
        return {"status":"short_title_unconfirmed"}
    return {"status":"explicit_whole_act_principal_candidate","principal_act":act,
            "principal_folder":folder,"declaration":{k:v for k,v in d.items() if k!="suffix"},
            "amendment_readme":sources.evidence(inst+"/README.md"),
            "principal_readme":sources.evidence(folder+"/README.md"),
            "short_title_source":sources.evidence(short),
            "amendment_metadata_date":metadata_date(rd[0]),
            "principal_metadata_date":metadata_date(pr[0]),
            "act_id":ident[1].upper(),"legal_replay_eligible":False}

def normalize_root(lines, path, entry, b):
    """Only normalize explicitly stated section addresses, retaining source line offsets."""
    copied=list(lines)
    n,line=first_body(lines)
    if not n or entry["section"]<b["declaration"]["section_number"]:
        return copied
    if path==b["declaration"]["path"]:
        m=DECLARATION.fullmatch(line)
        if not m or m[3]!=b["principal_act"]: return copied
        candidate=m[1]+". The principal Act is amended "+m[4]
    else: candidate=line
    m=ROOT2.fullmatch(candidate)
    if m and int(m[1])==entry["section"]:
        copied[n-1]=m[1]+". Section "+m[2]+" of the principal Act is amended "+m[3]
    return copied

def read_subsections(lines, section, quoted=False):
    """A literal top-level numeric-label projection. No hierarchical legal interpretation.
    Require a labelled first body line and unique labels; refuse unlabeled prefixes."""
    if not lines: return None
    rows=list(lines)
    if quoted:
        nonempty=[i for i,x in enumerate(rows) if x.strip()]
        if not nonempty: return None
        a,b=nonempty[0],nonempty[-1]
        if not rows[a].lstrip().startswith("“"): return None
        rows[a]=rows[a].lstrip()[1:]
        m=re.search(r"”[.;]?(?:\s+and)?\s*$",rows[b])
        if not m: return None
        rows[b]=rows[b][:m.start()]
        offset=0
    else:
        h=HEAD.match(rows[0])
        if not h or h[1].upper()!=section.upper(): return None
        rows=rows[1:];offset=1
        n=next((i for i,x in enumerate(rows) if x.strip()),None)
        if n is None: return None
        start=re.match(r"^\s*"+re.escape(section)+r"\.\s*(.*)$",rows[n],re.I)
        if not start: return None
        rows[n]=start[1]
    out={};current=None;tokens=[];first=0;last=0
    def finish():
        if current is None: return
        text=" ".join(" ".join(tokens).split())
        out[current]={"status":"deleted_marker" if DELETED.fullmatch(text) else "label_observed",
                      "fingerprint_sha256":sha256(text.encode("utf-8")),"lines":[first,last]}
    for i,line in enumerate(rows,offset+1):
        if not line.strip(): continue
        m=SUB.fullmatch(line)
        if m:
            finish()
            current=m[1].upper()
            if current in out: return None
            first=last=i;tokens=[m[2]]
        elif current is None: return None
        else: tokens.append(line);last=i
    finish()
    return out or None

def classify_observation(mode, expected, actual):
    if actual is None: return "label_unobserved"
    if mode=="delete":
        return "deleted_marker_observed" if actual["status"]=="deleted_marker" else "label_still_observed"
    if mode=="renumber": return "label_observed_renumber_unverified"
    if actual["status"]=="deleted_marker": return "deleted_marker_in_target"
    if expected is None: return "label_observed_payload_unverified"
    return ("literal_fingerprint_equal" if expected["fingerprint_sha256"]==actual["fingerprint_sha256"]
            else "literal_fingerprint_different")

def observations(sources,op,b,index):
    acts,folders=index
    ps=sorted(acts.get(op["principal_act"],{}).get(op["section"],[]))
    meta={"operation_id":op["operation_id"],"principal_act":op["principal_act"],"section":op["section"],
          "parent":op["parent"],"operation":op["operation"],"amendment_metadata_date":b["amendment_metadata_date"],
          "target_metadata_date":b["principal_metadata_date"],"legal_replay_eligible":False}
    md,td=b["amendment_metadata_date"],b["principal_metadata_date"]
    meta["metadata_date_relation"]=("unknown" if not md or not td else
        "target_metadata_precedes_amendment_metadata" if td<md else "target_metadata_not_earlier")
    if op["parent"]:
        return {**meta,"status":"nested_parent_projection_deferred","targets":[]}
    if len(folders.get(op["principal_act"],[]))!=1 or len(ps)!=1:
        return {**meta,"status":"target_section_missing_or_ambiguous","target_paths":ps,"targets":[]}
    got=sources.get(ps[0]); target=read_subsections(got[0],op["section"])
    meta["target_source"]=sources.evidence(ps[0])
    if not target:
        return {**meta,"status":"target_subsection_boundaries_unconfirmed","targets":[]}
    expected={}
    if op["operation"] in {"insert","replace"}:
        a,z=op["quote_lines"]
        source=sources.get(op["source_path"])[0]
        expected=read_subsections(source[a-1:z],op["section"],quoted=True)
        if not expected or list(expected)!=op["targets"]:
            return {**meta,"status":"source_subsection_boundaries_unconfirmed","targets":[]}
    labels=op["targets"]
    if op["operation"]=="renumber": labels=labels+[op["new_label"]]
    rows=[]
    for t in labels:
        exp=expected.get(t);actual=target.get(t)
        rows.append({"label":t,"status":classify_observation(op["operation"],exp,actual),
                     "expected":exp,"observed":actual})
    return {**meta,"status":"literal_subsection_projection","targets":rows}

# Pinned source controls, manually inspected at PIN. All claims concern the corpus.
OSHA="acts/2022/a1648-occupational-safety-and-health-amendment"
PDPA="acts/2024/a1727-personal-data-protection-amendment"
CONTROLS={
    (OSHA,2):("86f0b6376e12fd684ae647fec5afeeae2f477f6f","514","1",
              [("replace","2","literal_fingerprint_different"),("replace","3","literal_fingerprint_different")],
              "dca0b9b1883d5ef9196f43ef01fe87fd0840c66e"),
    (OSHA,14):("4979b50b19052e71b1a54cb6d2e1c84560299e","514","15",
               [("delete","3","label_still_observed")],"79deca2f1669130a4a77388abf64034b68836b10"),
    (OSHA,28):("de9d1d72aa5e6609440a71e57ed0f7df4966b77d","514","29",
               [("replace","4","literal_fingerprint_different")],"b7725dc1de32b4560f45d7dd066dfc25402a731d"),
    (PDPA,4):("1f869d81cf419a38b8cf157de27eae7b160205f6","709","5",
              [("insert","1A","literal_fingerprint_equal")],"f21428ec42e91847f1e2c687552c53f6bd21c8d1"),
    (PDPA,12):("b68804e948367d3b32a31fb4c145896f9a0d08a8","709","129",
               [("delete","1","deleted_marker_observed"),("delete","4","deleted_marker_observed")],
               "15824e8d788333bef1d1a8c3db1342d7f7b10f22"),
}

def scan(sources,v40,context):
    index=target_index(sources)
    ops=[];deferred=[];diagnostics=[];bindings=[];results=[]
    oldops=v40["nested"]["operations"]
    olddef=v40["nested"]["deferred"]
    base_cues={}; base_diagnostics=[]
    # Reconcile all original rows with the literal cue-line inventory.
    for status,rows in (("accepted",oldops),("deferred",olddef)):
        for r in rows:
            p,n=r["source_path"],r["line"]
            got=sources.get(p)
            require(got and got[1]==r["source_blob"] and 0<n<=len(got[0]),"baseline evidence drift")
            key=(p,n)
            if not CUE.search(got[0][n-1]):
                require(status=="deferred","noncue accepted baseline")
                base_diagnostics.append({"source_path":p,"line":n,"reason":r["reason"]});continue
            require(key not in base_cues,"duplicate baseline cue")
            base_cues[key]=status
    require(len(base_cues)==v40["counts"]["literal_nested_cue_lines"],"baseline cue inventory mismatch")
    require(len(oldops)+len(olddef)==len(base_cues)+len(base_diagnostics),"baseline diagnostic conservation")
    a_paths=defaultdict(list)
    for p in sorted(sources.blobs):
        parts=p.split("/")
        if len(parts)==4 and parts[0]=="acts" and AMEND_ID.match(parts[2]) and parse_file(parts[3]):
            a_paths["/".join(parts[:3])].append(p)
    covered=set()
    registry=load_registry()
    for inst,paths in sorted(a_paths.items()):
        b=binding(sources,inst,paths,index)
        bindings.append({"instrument":inst,**b})
        confirmed=b["status"]=="explicit_whole_act_principal_candidate"
        entries={}
        if confirmed:
            rd=sources.get(inst+"/README.md")
            entries={e["file"]:e for e in a_arrangement(rd[0])}
        for path in paths:
            lines,blob,rawsha=sources.get(path)
            cue_lines=[i for i,line in enumerate(lines,1) if CUE.search(line)]
            if not cue_lines: continue
            meta={"source_path":path,"source_blob":blob,"source_sha256":rawsha,"review_required":True,"legal_replay_eligible":False}
            e=entries.get(path.rsplit("/",1)[1])
            accepted=[];pending=[]
            if confirmed and e and correct_heading(e,lines) and e["section"]>=b["declaration"]["section_number"]:
                accepted,pending=nested_ops(e["heading"],normalize_root(lines,path,e,b))
            else:
                pending=[{"line":n,"reason":"principal_or_source_scope_unconfirmed"} for n in cue_lines]
            by_line={o["line"]:o for o in accepted}
            require(len(by_line)==len(accepted),"duplicate accepted cue")
            reasons=defaultdict(list)
            for d in pending:
                if d["line"] in cue_lines: reasons[d["line"]].append(d["reason"])
                else: diagnostics.append({**meta,**d})
            for n in cue_lines:
                key=(path,n)
                require(base_cues.get(key)=="deferred" and key not in covered,"unexpected A-act baseline cue")
                covered.add(key)
                o=by_line.get(n)
                if not o:
                    deferred.append({**meta,"line":n,"reasons":sorted(set(reasons.get(n,["unsupported_instruction"]))),
                                     "principal_binding_status":b["status"]});continue
                require(confirmed,"unbound accepted")
                op_id=sha256(canonical([PIN,path,blob,o,b["principal_act"]]))
                s1=inst+"/s-001.md"
                raw=(sources.root/s1).read_bytes() if s1 in sources.blobs else None
                commencement=resolve_commencement(b["act_id"],e["section"],b["amendment_metadata_date"],
                                                  "2026-12-10",None,raw,registry)
                op={**meta,**o,"operation_id":op_id,"amending_instrument":inst,"amending_section":e["section"],
                    "principal_act":b["principal_act"],"principal_declaration":b["declaration"],
                    "commencement_evidence":commencement,"nested_effective_scope":"unverified"}
                ops.append(op);results.append(observations(sources,op,b,index))
    expected_keys={k for k in base_cues if AMEND_ID.match(k[0].split("/")[2])}
    require(covered==expected_keys,"A-act cue coverage mismatch")
    require(len(ops)+len(deferred)==len(covered),"A-act cue disposition conservation")
    require(len({o["operation_id"] for o in ops})==len(ops),"operation collision")
    require(not ({o["operation_id"] for o in ops}&{o["operation_id"] for o in oldops}),"prior ID collision")
    byid={r["operation_id"]:r for r in results}
    controls=[]
    for (inst,n),(blob,principal,sec,expected,tblob) in CONTROLS.items():
        path=inst+"/s-"+str(n).zfill(3)+".md"
        # The connector's A1648 s14 blob identifier was reported inconsistently.
        # Bind this control to exact independently hashed source bytes instead;
        # Sources.get still verifies the actual Git blob against the pinned tree.
        if (inst,n)==(OSHA,14):
            got=sources.get(path)
            require(got is not None and got[2]=="c0d2eba7fa2b23f479bc360d8a302b3137fbf9f7b692b49527287fd8d2ef64b7",
                    "control raw SHA-256 drift "+path+" actual="+str(got[2] if got else None))
        else:
            require(sources.blobs.get(path)==blob,
                    "control pin drift "+path+" expected="+blob+" actual="+str(sources.blobs.get(path)))
        found=[]
        for o in ops:
            if o["source_path"]!=path: continue
            require(o["principal_act"]==principal and o["section"]==sec,"control scope mismatch")
            result=byid[o["operation_id"]]
            require(result.get("target_source",{}).get("blob")==tblob,"target pin drift "+path+" expected="+tblob+" actual="+str(result.get("target_source",{}).get("blob")))
            if inst==OSHA:
                require(result["target_metadata_date"]=="2006-01-01" and result["metadata_date_relation"]=="target_metadata_precedes_amendment_metadata","OSHA historical snapshot control")
            else:
                require(result["target_metadata_date"]=="2025-06-01" and o["commencement_evidence"]["effective"]=="2025-04-01" and o["commencement_evidence"]["mode"]=="phased","PDPA provision timing control")
            found.extend((o["operation"],t["label"],t["status"]) for t in result["targets"])
        require(found==expected,"control observation mismatch "+path+": "+str(found)+"; binding="+str(next((b for b in bindings if b["instrument"]==inst),None))+"; deferred="+str([d for d in deferred if d["source_path"]==path]))
        controls.append({"source":sources.evidence(path),"target_blob":tblob,
                         "expected":expected,"matched":True})
    oldindex=build_operation_index(oldops,context["operation_candidates"])
    newindex=build_operation_index(oldops+ops,context["operation_candidates"])
    refs=[]
    for row in v40["cross_act_references"]:
        r={**row,"status":row["source_status"]}
        old,status=join_reference(r,oldindex)
        require(old==row["impact_candidates"] and status==row["status"],"baseline impact replay drift")
        new,status=join_reference(r,newindex)
        require(all(x in new for x in old),"old overlap lost")
        additions=[x for x in new if x not in old]
        refs.append({"reference_id":row["reference_id"],"source_path":row["source_path"],"source_blob":row["source_blob"],
                     "line":row["line"],"target_act":row["target_act"],"target_section":row["target_section"],
                     "target_suffix":row["target_suffix"],"status":status,"prior_edge_count":len(old),
                     "new_edges":additions,"impact_candidates":new,"legal_replay_eligible":False})
    require(len(refs)==len(v40["cross_act_references"]),"reference count drift")
    target_status=Counter(t["status"] for row in results for t in row["targets"])
    counts={"baseline_literal_cues":len(base_cues),"baseline_noncues":len(base_diagnostics),
            "a_instruments_screened":len(bindings),"explicit_principal_bindings":sum(x["status"]=="explicit_whole_act_principal_candidate" for x in bindings),
            "a_literal_cues":len(covered),"new_nested_candidates":len(ops),"a_cues_still_deferred":len(deferred),
            "prior_nested_candidates":len(oldops),"combined_nested_candidates":len(oldops)+len(ops),
            "literal_projection_operations":sum(x["status"]=="literal_subsection_projection" for x in results),
            "observed_target_labels":sum(target_status.values()),"development_controls_passed":len(controls),
            "cross_act_rows":len(refs),"prior_overlap_edges":sum(r["prior_edge_count"] for r in refs),
            "new_overlap_edges":sum(len(r["new_edges"]) for r in refs),
            "new_confirmed_legal_defects":0,"legal_replays_eligible":0}
    return {"counts":counts,"binding_statuses":dict(Counter(b["status"] for b in bindings)),
            "observation_statuses":dict(Counter(r["status"] for r in results)),
            "target_statuses":dict(target_status),"commencement_statuses":dict(Counter(o["commencement_evidence"]["status"] for o in ops)),
            "bindings":bindings,"new_operations":ops,"deferred_cues":deferred,"noncue_diagnostics":diagnostics,
            "prior_noncue_diagnostics":base_diagnostics,"observations":results,"cross_act_references":refs,"controls":controls}

class Tests(unittest.TestCase):
    def test_bare_arrangement_rows(self):
        rows=["| [s-001.md](s-001.md) | Section 1. Short title and commencement |",
              "| [s-002.md](s-002.md) | Section 2 |",
              "| [s-003.md](s-003.md) | Section 3. Amendment of section 5 |"]
        es=a_arrangement(rows)
        self.assertEqual([e["section"] for e in es],[1,2,3])
        self.assertEqual(es[1]["heading"],"")
        self.assertFalse(correct_heading(es[1],["# Section 2"]))
        self.assertTrue(correct_heading(es[2],["# Section 3. Amendment of section 5"]))
        self.assertIsNone(a_arrangement([rows[0],rows[2]]))
    def test_decl(self):
        l=["# Section 2. Amendment of section 1","",
           "2. The Example Act 1994 [Act 514], which is referred to as the “principal Act” in this Act, is amended in section 1—"]
        ds,u=decls([("acts/2022/a1-example/s-002.md",l,"x")])
        self.assertEqual(ds[0]["principal_act"],"514");self.assertFalse(u)
        l[2]=l[2].replace("in this Act","in this Chapter")
        ds,u=decls([("acts/2022/a1-example/s-002.md",l,"x")])
        self.assertFalse(ds);self.assertTrue(u)
    def test_projection(self):
        old=read_subsections(["# Section 5. Example","5. (1) Alpha","(a) subordinate","(2) (Deleted by Act A1)."],"5")
        new=read_subsections(["“(1) Alpha","(a) subordinate”."],"5",True)
        self.assertEqual(classify_observation("replace",new["1"],old["1"]),"literal_fingerprint_equal")
        self.assertEqual(classify_observation("delete",None,old["2"]),"deleted_marker_observed")
        self.assertEqual(classify_observation("delete",None,old.get("3")),"label_unobserved")
        self.assertIsNone(read_subsections(["# Section 5. Example","5. (1) Alpha","(1) duplicate"],"5"))
        self.assertIsNone(read_subsections(["# Section 5. Example","5. Unnumbered","(2) Later"],"5"))
        self.assertIsNone(read_subsections(["# Section 6. Wrong","6. (1) Alpha"],"5"))
    def test_dates(self):
        self.assertEqual(metadata_date(["# Example","latest in force: 2025-06-01"]),"2025-06-01")
        self.assertIsNone(metadata_date(["# Example","In force: 2025-02-31"]))
    def test_scope_and_fingerprint(self):
        old={"status":"label_observed","fingerprint_sha256":"a"}
        new={"status":"label_observed","fingerprint_sha256":"b"}
        self.assertEqual(classify_observation("replace",new,old),"literal_fingerprint_different")
        self.assertEqual(classify_observation("delete",None,old),"label_still_observed")
        self.assertEqual(classify_observation("replace",None,old),"label_observed_payload_unverified")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus",nargs="?",type=Path)
    p.add_argument("--triage",type=Path);p.add_argument("--context",type=Path);p.add_argument("--output",type=Path)
    p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    if a.self_test:
        unittest.main(argv=["target_reconciliation_v43.py"],verbosity=2);return
    if not all((a.corpus,a.triage,a.context,a.output)):p.error("supply corpus and all report paths")
    sources=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw=[x.read_bytes() for x in (a.triage,a.context)]
    v40,context=map(json.loads,raw)
    require(v40["version"]=="v0.40" and context["version"]=="v0.30" and
            v40["corpus_revision"]==context["corpus_revision"]==PIN and
            v40["research_revision"]==context["research_revision"]==rev and
            v40["input_sha256"]["context"]==sha256(raw[1]),"input provenance mismatch")
    result=scan(sources,v40,context)
    report={"version":"v0.43","research_revision":rev,"corpus_revision":PIN,
            "input_sha256":{"triage":sha256(raw[0]),"context":sha256(raw[1])},
            "scope":"Single-principal A-act declarations, literal subsection labels and whitespace-normalized payload fingerprints; snapshot observations, not legal effect or authenticated text.",**result}
    out=a.output.resolve()
    require(not out.exists() and out!=sources.root and sources.root not in out.parents,"unsafe output")
    with out.open("xb") as f:f.write(json.dumps(report,indent=2,ensure_ascii=False).encode()+b"\n")
    print(json.dumps({k:report[k] for k in ("counts","binding_statuses","observation_statuses","target_statuses","commencement_statuses")}|{"report_sha256":sha256(out.read_bytes())},indent=2))

if __name__=="__main__":
    main()
