#!/usr/bin/env python3
"""v0.38–v0.40: typed cross-Act impacts, temporal evidence and corpus triage.
No automatic changes to the law, no inferred legal chronology or conflict.
"""
from __future__ import annotations
import argparse
import json
import re
import unittest
from collections import Counter, defaultdict
from pathlib import Path
from reference_spans import ROOT, PIN, git, require, sha256, canonical
from reference_context_v30 import Sources, context_index, find_chapter, correct_heading
from amendment_audit import parse_file
from commencement_v32 import parse_chapter, bind_section, partition_check
from nested_amendments_v37 import CUE, nested_ops, synthetic_exhaustive

# Hand-read source controls from pinned Act 683. These are development examples,
# not a statistically sampled estimate of scanner accuracy.
CONTROL = {
    6: ("3ef4df2fdb588af367cf217c037450f4a516b30b",[("53","6",("1",),"insert",("J",),"I")]),
    7: ("1ac91a3ea267bb47f8c0f471ed6685183cb0232d",[("53","27",(),"insert",("1A",),"1")]),
    8: ("30e12bc5bf362cc7a1c2d9a77ca3144b935686aa",[("53","34",("6",),"insert",("HA",),"H")]),
    10:("ca544055458557f7fa4709cd03586183b7866da3",[("53","44",(),"insert",("6B",),"6A")]),
    14:("547f4668119ff2a93ea8d4f9e55f2f7095ecc4ee",[("53","54A",("3",),"delete",("F",),None)]),
    23:("80d6092b1610479ed6997af29b87ef88eccdf2f9",[
        ("53","110",(),"replace",("1",),None),("53","110",(),"delete",("1A",),None),
        ("53","110",(),"delete",("13",),None)]),
    28:("9badbd56d78c1c979b53ec558c6f3d3c18e2756b",[("53","120",("1",),"delete",("G",),None)]),
    31:("9443bc36f62ad0dadc10246ed4eb291301b004e9",[("53","152A",(),"insert",("3","4","5","6"),"2")]),
    61:("655d451ec85bbf3a7daa4bf73bde92a6c4cc0601",[("378","37",(),"replace",("1",),None)]),
}
FINANCE = re.compile(r"^\d+-finance(?:-|$)",re.I)
AMENDMENT = re.compile(r"^a\d+-",re.I)
SOURCE = re.compile(r"^acts/\d{4}/[^/]+/[^/]+\.md$",re.I)
SUFFIX = re.compile(r"(?:\([a-z0-9]+\))*",re.I)
SCOPE_RE = re.compile(r"\(([a-z0-9]+)\)",re.I)


def normalize_op(o):
    return (o["principal_act"],o["section"],tuple(o["parent"]),o["operation"],tuple(o["targets"]),o["after"])


def scan_amendments(sources):
    grouped=defaultdict(list)
    for path in sorted(sources.blobs):
        if not SOURCE.fullmatch(path): continue
        inst,name=path.rsplit("/",1)
        folder=inst.rsplit("/",1)[1]
        if (FINANCE.match(folder) or AMENDMENT.match(folder)) and parse_file(name):
            grouped[inst].append(path)
    ops=[];deferred=[];schedules={};coverage=[];roots=Counter()
    for inst,paths in sorted(grouped.items()):
        finance=bool(FINANCE.match(inst.rsplit("/",1)[1]))
        idx=context_index(sources,inst) if finance else {"entries":[],"chapters":[],"reason":"unmapped_amendment_instrument"}
        entries={e["file"]:e for e in idx["entries"]}
        for c in idx["chapters"]:
            path=inst+"/"+c["commencement_file"]
            got=sources.get(path); entry=entries.get(c["commencement_file"])
            if not got or not entry or not correct_heading(entry,got[0]):
                schedules[path]={"status":"source_heading_unconfirmed","principal_act":c["act"],"statements":[]}
                continue
            statements=parse_chapter(got[0])
            schedules[path]={"source":sources.evidence(path),"principal_act":c["act"],
                             "status":"scope_candidate" if c["declaration_file"] else "declaration_unconfirmed",
                             "statements":statements,"literal_partition":partition_check(statements),
                             "chapter_start":c["start"],"chapter_end":c["end"],
                             "legal_replay_eligible":False}
        start_ops=len(ops); start_deferred=len(deferred); cue_count=0
        for path in paths:
            record=sources.get(path); require(record is not None,"missing tracked source")
            lines,blob,sha=record
            # A literal commencement partition can be screened without an Act/Ordinance
            # mapping. Keep its principal unbound and never use it for operation timing.
            if finance and path not in schedules and lines and re.fullmatch(
                    r"# Section \d+\. Commencement of amendments? to .+",lines[0],re.I):
                statements=parse_chapter(lines)
                schedules[path]={"source":sources.evidence(path),"principal_act":None,
                                 "status":"principal_scope_unconfirmed","statements":statements,
                                 "literal_partition":partition_check(statements),
                                 "legal_replay_eligible":False}
            cue_lines=[i for i,line in enumerate(lines,1) if CUE.search(line)]
            if not cue_lines: continue
            cue_count+=len(cue_lines)
            e=entries.get(path.rsplit("/",1)[1])
            chapter=find_chapter(idx,e["section"]) if e else None
            meta={"source_path":path,"source_blob":blob,"source_sha256":sha,"review_required":True,"legal_replay_eligible":False}
            if not chapter or not correct_heading(e,lines):
                for n in cue_lines: deferred.append({**meta,"line":n,"reason":"principal_scope_or_heading_unconfirmed"})
                roots["unresolved_cue_files"]+=1
                continue
            roots["confirmed_chapter_cue_files"]+=1
            accepted, pending=nested_ops(e["heading"],lines)
            # Every literal cue line is explicitly accepted or retained for review.
            seen={x["line"] for x in accepted+pending}
            pending += [{"line":n,"reason":"unclassified_cue"} for n in cue_lines if n not in seen]
            schedule_path=inst+"/"+chapter["commencement_file"]
            schedule=schedules[schedule_path]
            binding=bind_section(schedule["statements"],e["section"])
            for o in accepted:
                require(o["line"] in cue_lines,"accepted cue line absent")
                op_id=sha256(canonical([PIN,path,blob,o]))
                ops.append({**meta,**o,"operation_id":op_id,
                            "amending_instrument":inst,"amending_section":e["section"],
                            "principal_act":chapter["act"],
                            "principal_declaration":sources.evidence(inst+"/"+chapter["declaration_file"],chapter["declaration_line"]),
                            "commencement_source":schedule_path,
                            "amending_section_label":binding["label"],"binding_status":binding["status"],
                            "nested_effective_scope":"unverified"})
            for d in pending:
                deferred.append({**meta,**d,"principal_act_candidate":chapter["act"]})
        coverage.append({"instrument":inst,"source_files":len(paths),"literal_cue_lines":cue_count,
                         "candidate_operations":len(ops)-start_ops,"deferred_cues":len(deferred)-start_deferred,
                         "scope_status":idx["reason"]})
    ids=[o["operation_id"] for o in ops]
    require(len(ids)==len(set(ids)),"operation identity collision")
    require(len({(d["source_path"],d["line"]) for d in deferred})==len(deferred),"duplicate deferred cue")
    controls=[]
    for n,(blob,expected) in CONTROL.items():
        path="acts/2007/683-finance/s-"+str(n).zfill(3)+".md"
        require(sources.blobs.get(path)==blob,"development source pin drift: "+path)
        actual=[normalize_op(o) for o in ops if o["source_path"]==path]
        require(actual==expected,"development control mismatch "+path+": "+str(actual))
        controls.append({"source":sources.evidence(path),"expected_operation_count":len(expected),"matched":True})
    return {"operations":ops,"deferred":deferred,"schedules":schedules,"coverage":coverage,
            "controls":controls,"root_counts":dict(roots)}


def prefix(a,b):
    return len(a)<=len(b) and b[:len(a)]==a


def relation(ref_path,edit_path):
    """Lexical scope overlap only. A parent reference is not a specific child."""
    if ref_path==edit_path: return "exact_scope"
    if prefix(ref_path,edit_path): return "reference_to_ancestor"
    if prefix(edit_path,ref_path): return "edit_to_ancestor"
    return None


def ref_scope(row):
    suffix=row.get("target_suffix","")
    if not isinstance(suffix,str) or not SUFFIX.fullmatch(suffix): return None
    return tuple(x.upper() for x in SCOPE_RE.findall(suffix))


def build_operation_index(nested,whole):
    out=defaultdict(list)
    for o in nested:
        paths=[tuple(o["parent"])+(t,) for t in o["targets"]]
        if o["operation"]=="renumber":
            paths.append(tuple(o["parent"])+(o["new_label"],))
        k=(o["principal_act"],o["section"].upper())
        out[k].append({"operation_id":o["operation_id"],"operation":o["operation"],"paths":paths,"origin":"nested_candidate",
                       "amending_instrument":o["amending_instrument"]})
    for o in whole:
        k=(o["principal_act"],o["target"].upper())
        out[k].append({"operation_id":o["operation_id"],"operation":o["operation"],"paths":[()],"origin":"whole_section_candidate",
                       "amending_instrument":o["amending_instrument"]})
    return out


def join_reference(row,index):
    if row["status"]!="candidate": return [],"source_reference_deferred"
    scope=ref_scope(row)
    if scope is None: return [],"unsupported_reference_suffix"
    k=(row["target_act"],row["target_section"].upper())
    hits=[]
    for op in index.get(k,[]):
        for p in op["paths"]:
            r=relation(scope,p)
            if r: hits.append({"operation_id":op["operation_id"],"edit_path":list(p),"relation":r,"origin":op["origin"],
                               "operation":op["operation"],"amending_instrument":op["amending_instrument"]})
    return hits,"overlap_review_candidate" if hits else "no_overlap_in_supported_inventory"


def cross_act_ledger(sources,report,index):
    require(report["revision"]==PIN,"cross-Act scan revision mismatch")
    require(not report["read_failures"],"cross-Act scan has read failures")
    require(report["candidates"]+report["deferred"]==len(report["rows"]),"cross-Act conservation")
    rows=[];seen=set()
    for row in report["rows"]:
        path=row["source_path"]; blob=row["source_blob"]; n=row["line"]
        require(sources.blobs.get(path)==blob,"cross-Act source blob mismatch")
        # Source spans are UTF-16 positions from the JS scanner, never reinterpret
        # them as Python codepoint or UTF-8 byte offsets.
        key=[PIN,path,blob,n,row["cue_span"],row.get("reference_span")]
        ident=sha256(canonical(key))
        require(ident not in seen,"cross-Act reference identity collision"); seen.add(ident)
        if row["status"]=="candidate":
            require(row.get("target_path") in sources.blobs,"missing resolved target path")
        hits,status=join_reference(row,index)
        rows.append({"reference_id":ident,"source_path":path,"source_blob":blob,"line":n,
                     "cue":row["cue"],"cue_span_utf16":row["cue_span"],"reference_span_utf16":row.get("reference_span"),
                     "source_status":row["status"],"source_reason":row.get("reason"),
                     "target_act":row.get("target_act"),"target_section":row.get("target_section"),
                     "target_suffix":row.get("target_suffix"),"target_path":row.get("target_path"),
                     "status":status,"impact_candidates":hits,
                     "legal_replay_eligible":False,"review_required":True})
    require(len(rows)==len(report["rows"]),"reference rows lost")
    # Real source control already frozen in the v0.24 development benchmark.
    known=[r for r in rows if r["source_path"]=="acts/2012/753-minimum-retirement-age/s-008.md"
           and r["line"]==21 and r["target_act"]=="177" and r["target_section"]=="20"
           and r["target_suffix"]=="(1A)"]
    require(len(known)==1 and known[0]["source_status"]=="candidate","known cross-Act override lost")
    return rows


def partition_ledger(schedules):
    rows=[]
    for path,s in sorted(schedules.items()):
        if not s.get("literal_partition"):
            status="scope_deferred" if s["status"]!="scope_candidate" else "no_supported_literal_partition"
        else:
            p=s["literal_partition"]
            status=("literal_partition_discrepancy_review" if any(p[k] for k in ("uncovered","unexpected","duplicate_special_assignments"))
                    else "literal_partition_balanced")
        rows.append({"source_path":path,"source_blob":s.get("source",{}).get("blob"),
                     "principal_act_candidate":s["principal_act"],"scope_status":s["status"],"status":status,
                     "statement_count":len(s["statements"]),
                     "statement_statuses":dict(Counter(x["status"] for x in s["statements"])),
                     "label_axes":dict(Counter(x["label"]["axis"] for x in s["statements"] if x["label"])),
                     "literal_partition":s.get("literal_partition"),
                     "effective_order":"unresolved","legal_replay_eligible":False})
    p=[r for r in rows if r["source_path"]=="acts/1983/293-finance/s-003.md"]
    require(len(p)==1 and p[0]["literal_partition"] and
            p[0]["literal_partition"]["uncovered"]==["22"] and p[0]["literal_partition"]["unexpected"]==["2"],
            "Act 293 literal discrepancy regression")
    return rows


class Tests(unittest.TestCase):
    def test_scope(self):
        self.assertEqual(relation(("1",),("1","A")),"reference_to_ancestor")
        self.assertEqual(relation(("1","A"),("1",)),"edit_to_ancestor")
        self.assertEqual(relation(("1",),("1",)),"exact_scope")
        self.assertIsNone(relation(("1","A"),("1","B")))
        self.assertIsNone(relation(("1",),("1A",)))
    def test_cross_act_and_rename(self):
        nested=[{"principal_act":"53","section":"20","parent":[],"targets":["1"],"new_label":"2",
                 "operation":"renumber","operation_id":"a","amending_instrument":"synthetic"}]
        index=build_operation_index(nested,[])
        ref={"status":"candidate","target_act":"53","target_section":"20","target_suffix":"(1)"}
        self.assertEqual(join_reference(ref,index)[0][0]["relation"],"exact_scope")
        self.assertEqual(join_reference({**ref,"target_suffix":"(2)"},index)[0][0]["operation_id"],"a")
        self.assertEqual(len(join_reference({**ref,"target_suffix":""},index)[0]),2)
        self.assertFalse(join_reference({**ref,"target_act":"378"},index)[0])
        self.assertFalse(join_reference({**ref,"target_suffix":"(1A)"},index)[0])
        self.assertEqual(join_reference({**ref,"status":"deferred"},index)[1],"source_reference_deferred")
    def test_whole_edit(self):
        w={"principal_act":"177","target":"20","operation":"delete","operation_id":"b","amending_instrument":"synthetic"}
        index=build_operation_index([], [w])
        r={"status":"candidate","target_act":"177","target_section":"20","target_suffix":"(1A)"}
        self.assertEqual(join_reference(r,index)[0][0]["relation"],"edit_to_ancestor")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus",nargs="?",type=Path)
    p.add_argument("--context",type=Path);p.add_argument("--scoped",type=Path)
    p.add_argument("--cross-act",type=Path);p.add_argument("--output",type=Path)
    p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    if a.self_test:
        unittest.main(argv=["amendment_triage_v40.py"],verbosity=2);return
    if not all((a.corpus,a.context,a.scoped,a.cross_act,a.output)):
        p.error("supply corpus and all report paths")
    sources=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw=[x.read_bytes() for x in (a.context,a.scoped,a.cross_act)]
    context,scoped,cross=map(json.loads,raw)
    require(context["version"]=="v0.30" and scoped["version"]=="v0.36" and
            context["corpus_revision"]==scoped["corpus_revision"]==PIN and
            context["research_revision"]==scoped["research_revision"]==rev,"input provenance")
    require(len(context["operation_candidates"])==84 and scoped["matching_updated_texts"]==2 and
            scoped["oracle_disagreements"]==0,"previous gates missing")
    nested=scan_amendments(sources)
    index=build_operation_index(nested["operations"],context["operation_candidates"])
    refs=cross_act_ledger(sources,cross,index)
    temporal=partition_ledger(nested["schedules"])
    tally=synthetic_exhaustive()
    report={"version":"v0.40","corpus_revision":PIN,"research_revision":rev,
            "scope":"Pinned amendment-designated and Finance provision files, supported direct nested cues, principal-Act leading named qualifiers, literal Finance commencement partitions. Review-only; not a full legal audit.",
            "input_sha256":dict(zip(("context","scoped","cross_act"),map(sha256,raw))),
            "counts":{"amendment_instruments_screened":len(nested["coverage"]),
                      "amendment_provision_files_screened":sum(c["source_files"] for c in nested["coverage"]),
                      "literal_nested_cue_lines":sum(c["literal_cue_lines"] for c in nested["coverage"]),
                      "nested_candidates":len(nested["operations"]),"deferred_nested_cues":len(nested["deferred"]),
                      "development_source_controls":len(nested["controls"]),"whole_section_candidates_indexed":84,
                      "principal_instruments_screened":cross["instruments"],"principal_files_screened":cross["files_scanned"],
                      "cross_act_reference_rows":len(refs),"cross_act_source_candidates":cross["candidates"],
                      "cross_act_source_deferred":cross["deferred"],"reference_overlap_candidates":sum(r["status"]=="overlap_review_candidate" for r in refs),
                      "overlap_edges":sum(len(r["impact_candidates"]) for r in refs),
                      "commencement_chapters":len(temporal),
                      "literal_partition_discrepancy_candidates":sum(r["status"]=="literal_partition_discrepancy_review" for r in temporal),
                      "new_confirmed_legal_defects":0,"legal_replays_eligible":0},
            "nested_operations_by_kind":dict(Counter(o["operation"] for o in nested["operations"])),
            "deferred_reasons":dict(Counter(r["reason"] for r in nested["deferred"])),
            "cross_act_status":dict(Counter(r["status"] for r in refs)),
            "temporal_status":dict(Counter(r["status"] for r in temporal)),
            "temporal_scope_status":dict(Counter(r["scope_status"] for r in temporal)),
            "synthetic_replay":tally,"nested":nested,"cross_act_references":refs,"temporal_chapters":temporal,
            "limitations":["No non-Finance principal binding for amendment-designated instruments.",
                           "No subordinate grammar, inferred legal scope, text equivalence or authenticated Gazette.",
                           "No cross-Act causal propagation; overlap only. Unsupported or unresolved rows retained.",
                           "No calendar coercion of assessment years or inferred legal order."]}
    # Metadata only; no source provision text. Protect the pinned corpus.
    output=a.output.resolve()
    require(not output.exists() and output!=sources.root and sources.root not in output.parents,"unsafe output")
    with output.open("xb") as f: f.write(json.dumps(report,indent=2,ensure_ascii=False).encode()+b"\n")
    print(json.dumps({"counts":report["counts"],"nested_operations_by_kind":report["nested_operations_by_kind"],
                      "deferred_reasons":report["deferred_reasons"],"cross_act_status":report["cross_act_status"],
                      "temporal_status":report["temporal_status"],"synthetic_replay":tally,
                      "report_sha256":sha256(output.read_bytes())},indent=2))


if __name__=="__main__":
    main()
