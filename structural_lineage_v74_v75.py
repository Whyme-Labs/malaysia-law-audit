#!/usr/bin/env python3
"""v74: bounded flat-list identifier census; v75: dated bilingual successor controls.

All observations are source text or extraction context, not legal defects.
Never infer a sibling relationship in a flattened or unsupported nested list.
"""
from __future__ import annotations
import argparse
import json
import re
import unittest
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from reference_spans import ROOT,PIN,canonical,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id,make_span,read_span

FILE=re.compile(r"^(?:(?P<act>acts/\d{4}/(?:a?\d+)-[^/]+)/(?P<sec>s|sec)|(?P<con>constitution)/(?P<art>art)|(?P<sub>subsidiary/\d{4}/[^/]+)/(?P<prov>para|reg|rule|order))-(?P<num>\d+[a-z]*)\.md$",re.I)
KINDS={"s":"section","sec":"section","art":"article","para":"paragraph","reg":"regulation","rule":"rule","order":"order"}
HEADING=re.compile(r"^#\s+(Section|Article|Paragraph|Regulation|Rule|Order)\s+(\d+[a-z]*)(?:[.\s]|$)",re.I)
ROOT_LABEL=re.compile(r"^\s*(\d+[a-z]*)\.(?:\s+|$)",re.I)
MARK=re.compile(r"^\s*\((?P<label>[A-Za-z0-9]+)\)(?:\s+|$)")
PAGE=re.compile(r"^\s*\d{1,4}\s*$")
LAYOUT=re.compile(r"^\s*(?:#|\||(?:FIRST|SECOND|THIRD|FOURTH|FIFTH|SIXTH|SEVENTH|EIGHTH|NINTH|TENTH)\s+SCHEDULE\s*$|JADUAL\b|SCHEDULE\s*$|PART\s+[IVXLCDM]+\s*$|(?:Editorial\s+)?Note\s*:|Provided\s+that\b)",re.I)
AMEND=re.compile(r"\b(?:amendment|pindaan|substitution of|insertion of|deletion of)\b",re.I)
QUOTE=re.compile(r'["“”]')
INTRO=re.compile(r"[:—–-]\s*$")
SEPARATOR=re.compile(r";\s*(?:and|or)?\s*$",re.I)
ALPHA=set("abcdefgh")
OLD="subsidiary/2012/pua-0491-customs-prohibition-of-exports-order/"
NEW="subsidiary/2017/pua-0102-customs-prohibition-of-exports-order/"
OLD_URL="https://www.env.go.jp/en/recycle/asian_net/Country_Information/Law_N_Regulation/Malaysia/pua_20121231_Larangan%20Export.pdf"
NEW_URL="https://www.env.go.jp/en/recycle/asian_net/Country_Information/Law_N_Regulation/Malaysia/Customs%20(Prohibition%20of%20Exports)%20Order%20(2017).pdf"
PINS={
 OLD+"para-003.md":"e297ac1b7904a3ea07e1321395cbd9b0e4b7cee7",
 OLD+"para-008.md":"31bf15ec6364e5c1a0a73cacea65ee2e75bb4b00",
 OLD+"para-009.md":"c3e9576daeef6725b9d82f86488e7a74f2138af9",
 NEW+"README.md":"c8cca17b62ec576300c40036b85591a41a68f35d",
 NEW+"para-001.md":"f58ec68df759ca75f9f6cb29c1c9a31f6aeac6a3",
 NEW+"para-003.md":"613368991e0934ffc939661e6347b4e9280eff73",
 NEW+"para-007.md":"c93a1d58c9811b918fefd825433078942104f59f",
 NEW+"para-010.md":"52866d0731dd7fcc772a8b5bdfcb31f866bc916a",
 NEW+"para-011.md":"aa256ecdc8addf3c604ce0334dcfb3eb0aafdca8",
 NEW+"para-012.md":"8d17142b2e63b7b34572bf649ee104f334230efd",
}

def norm_num(s):
    h=re.fullmatch(r"(\d+)([a-z]*)",s,re.I)
    return str(int(h[1]))+h[2].upper()

def classify_path(path):
    m=FILE.fullmatch(path)
    if not m:return None
    p=m["sec"] or m["art"] or m["prov"]
    return {"kind":KINDS[p.lower()],"number":norm_num(m["num"]),
        "family":"act" if m["act"] else "constitution" if m["con"] else "subsidiary",
        "amending":bool(re.search(r"/a\d+-",path,re.I) or AMEND.search(path.replace("-"," ")))}

def mark(line,offset=0):
    h=MARK.match(line[offset:])
    if not h:return None
    a,b=h.span("label")
    return {"label":h["label"],"span":make_span(line,offset+a,offset+b),"indent":offset+h.start("label")-1}

def extract_tokens(lines):
    out=[]
    for i,l in enumerate(lines[1:],1):
        off=0
        h=ROOT_LABEL.match(l)
        if h:off=h.end()
        item=mark(l,off)
        if item:
            item.update(line=i+1,root_prefix=bool(off))
            require(read_span(l,item["span"])==item["label"],"token span replay")
            out.append(item)
    return out

def significant(lines,lo,hi):
    return [l.strip() for l in lines[lo:hi] if l.strip() and not PAGE.fullmatch(l)]

def classify_parent(lines,lo,hi,marks,parent):
    """Return a disposition with all token indexes, no implicit nested scope."""
    row={"parent":parent,"start_line":lo+1,"end_line":hi,"token_indexes":[i for i,_ in marks]}
    if not marks:return {**row,"state":"no_child_labels"}
    if any(t["label"] not in ALPHA or t["root_prefix"] for _,t in marks):
        return {**row,"state":"unsupported_nested_or_nonalpha"}
    labels=[t["label"] for _,t in marks]
    row["labels"]=labels
    if labels[0]!="a":
        return {**row,"state":"unsupported_noninitial_alpha"}
    if len({t["indent"] for _,t in marks})!=1:
        return {**row,"state":"unsupported_mixed_indentation"}
    # Require an explicit list-introducing delimiter and bounded item endings.
    first=marks[0][1]["line"]-1
    prefix=significant(lines,lo,first)
    if not prefix or not INTRO.search(prefix[-1]):
        return {**row,"state":"unsupported_list_introduction"}
    for (_,left),(_,right) in zip(marks,marks[1:]):
        seg=significant(lines,left["line"]-1,right["line"]-1)
        if not seg or not SEPARATOR.search(seg[-1]):
            return {**row,"state":"unsupported_sibling_separator"}
    if any(ord(b)<ord(a) for a,b in zip(labels,labels[1:])):
        return {**row,"state":"unsupported_label_reset_or_backtrack"}
    duplicates=[{"left_token":a[0],"right_token":b[0],"label":a[1]["label"]}
                for a,b in zip(marks,marks[1:]) if a[1]["label"]==b[1]["label"]]
    if duplicates:
        return {**row,"state":"flat_duplicate_candidate","duplicate_pairs":duplicates}
    # A skipped letter can be intentional after amendments. Never claim
    # nonexistence of a missing address or a drafting defect.
    if any(ord(b)-ord(a)!=1 for a,b in zip(labels,labels[1:])):
        return {**row,"state":"flat_gap_candidate"}
    return {**row,"state":"flat_sequential_control"}

def classify_file(lines,identity,tokens):
    if not tokens:return "no_line_initial_labels",[]
    h=HEADING.match(lines[0]) if lines else None
    if not h or (h[1].lower(),norm_num(h[2]))!=(identity["kind"],identity["number"]):
        return "heading_unconfirmed",[]
    first=next((i for i,l in enumerate(lines[1:],1) if l.strip() and not PAGE.fullmatch(l)),None)
    if first is None:return "body_unconfirmed",[]
    m=ROOT_LABEL.match(lines[first])
    if not m or norm_num(m[1])!=identity["number"]:
        return "body_unconfirmed",[]
    if identity["amending"] or AMEND.search(lines[0]):
        return "amendment_context_deferred",[]
    if any(LAYOUT.match(l) or QUOTE.search(l) or ROOT_LABEL.match(l)
           for l in lines[first+1:]) or QUOTE.search(lines[first]):
        return "layout_or_quote_context_deferred",[]
    # A root inline numeric parent, if present, must be (1).
    rootmark=mark(lines[first],m.end())
    if rootmark and rootmark["label"]!="1":
        return "ambiguous_root_parent",[]
    numerics=[(i,t) for i,t in enumerate(tokens) if t["label"].isdigit()]
    parent_starts=[]
    if rootmark:
        if not numerics or numerics[0][1]["line"]!=first+1:
            return "ambiguous_root_parent",[]
        labels=[int(t["label"]) for _,t in numerics]
        if labels!=list(range(1,len(labels)+1)):
            return "unsupported_numeric_parent_sequence",[]
        parent_starts=[(t["line"]-1,t["label"],i) for i,t in numerics]
    elif numerics:
        return "unanchored_numeric_or_nested_context",[]
    else:
        parent_starts=[(first,None,None)]
    groups=[]
    for k,(lo,parent,parent_idx) in enumerate(parent_starts):
        hi=parent_starts[k+1][0] if k+1<len(parent_starts) else len(lines)
        child=[(i,t) for i,t in enumerate(tokens) if lo<=t["line"]-1<hi and i!=parent_idx]
        groups.append(classify_parent(lines,lo,hi,child,parent))
    return "partitioned_parent_groups",groups

def scan(sources):
    files=[];groups=[];counts=Counter();states=Counter();families=Counter();gs=Counter();tokens_n=0
    for path in sorted(sources.blobs):
        identity=classify_path(path)
        if identity is None:continue
        lines,blob,digest=sources.get(path)
        tokens=extract_tokens(lines);tokens_n+=len(tokens)
        status,local=classify_file(lines,identity,tokens)
        row={"source_path":path,"source_blob":blob,"source_sha256":digest,"identity":identity,
             "status":status,"tokens":tokens,"legal_replay_eligible":False}
        row["id"]=exact_id(row);files.append(row)
        states[status]+=1;families[identity["family"]]+=1
        for g in local:
            g.update(file_id=row["id"],source_path=path,source_blob=blob,
                     "legal_effect":"unresolved","legal_replay_eligible":False)
            g["id"]=exact_id(g);groups.append(g);gs[g["state"]]+=1
        # Bound retained corpus text; metadata ledger does not store full text.
        sources.cache.pop(path,None)
    require(len(files)==len({r["source_path"] for r in files})==len({r["id"] for r in files}),"file ID census")
    require(len(groups)==len({r["id"] for r in groups}),"group ID census")
    require(sum(states.values())==sum(families.values())==len(files),"file conservation")
    require(sum(gs.values())==len(groups),"group conservation")
    byfile={r["id"]:r for r in files}
    for g in groups:
        r=byfile[g["file_id"]]
        require(r["source_blob"]==g["source_blob"],"group source pin")
        inds=g["token_indexes"]
        require(len(inds)==len(set(inds)) and all(0<=i<len(r["tokens"]) for i in inds),"group token index")
        if "labels" in g:require(g["labels"]==[r["tokens"][i]["label"] for i in inds],"group label replay")
    counts={"screened_files":len(files),"line_initial_label_tokens":tokens_n,
        "file_status_counts":dict(states),"file_family_counts":dict(families),
        "parent_groups":len(groups),"group_status_counts":dict(gs),
        "flat_duplicate_candidates":gs["flat_duplicate_candidate"],"flat_gap_candidates":gs["flat_gap_candidate"],
        "confirmed_legal_defects":0,"legal_replay_eligible":0}
    return counts,files,groups

def pin(sources,path):
    lines,blob,digest=sources.get(path)
    require(blob==PINS[path],"control blob drift "+path)
    return lines,blob,digest

def lineage(sources,prior,files,groups):
    bypath={r["source_path"]:r for r in files}
    bygroup=defaultdict(list)
    for r in groups:bygroup[r["source_path"]].append(r)
    for path in PINS:pin(sources,path)
    controls=[(OLD+"para-003.md",["a","b","b"],"flat_duplicate_candidate"),
              (OLD+"para-008.md",list("abcdefgh"),"flat_sequential_control"),
              (NEW+"para-003.md",["a","b","c"],"flat_sequential_control")]
    linked=[]
    for path,labels,state in controls:
        found=[g for g in bygroup[path] if g.get("labels")==labels and g["state"]==state]
        require(len(found)==1,"control group not recovered "+path)
        linked.append({"path":path,"file_id":bypath[path]["id"],"group_id":found[0]["id"],"labels":labels,"state":state})
    nested=bygroup[NEW+"para-007.md"]
    require(len(nested)==1 and nested[0]["state"]=="unsupported_nested_or_nonalpha","nested control was flattened")
    # Exact word-level observations; no equivalence of entire provisions.
    direction=[]
    for path,token in [(OLD+"para-009.md","importation"),(NEW+"para-010.md","exportation")]:
        lines,blob,digest=pin(sources,path)
        found=[]
        for i,l in enumerate(lines,1):
            for h in re.finditer(r"\b(?:importation|exportation)\b",l,re.I):
                found.append({"line":i,"token":h[0].lower(),"span":make_span(l,*h.span())})
        require(len(found)==1 and found[0]["token"]==token,"direction control drift")
        direction.append({"path":path,"blob":blob,"sha256":digest,**found[0]})
    commencement=pin(sources,NEW+"para-001.md")[0]
    require(any(re.fullmatch(r"\(2\) This Order comes into operation on 1 April 2017\.",l) for l in commencement),"commencement pin drift")
    revocation=pin(sources,NEW+"para-011.md")[0]
    require(any(re.search(r"\[P\.U\. \(A\) 491/2012\] is revoked",l) for l in revocation),"revocation pin drift")
    saving=pin(sources,NEW+"para-012.md")[0]
    # Only the opening text before the schedule, not the flattened schedule.
    before=[]
    for l in saving:
        if re.match(r"^\s*(?:JADUAL|FIRST SCHEDULE)\b",l,re.I):break
        before.append(l)
    normalized=" ".join(" ".join(before).split()).lower()
    require("export licence issued under the revoked order" in normalized and
            "in force immediately before the coming into operation" in normalized and
            "until the period approved" in normalized,"savings pin drift")
    cases=prior["cases"]
    require(all(r["id"]==exact_id(r) for r in cases),"registry case ID drift")
    oldcases=[r for r in cases if r["instrument"]=="A:491/2012" and r["kind"] in
             {"bilingual_label_sequence_candidate","bilingual_trade_direction_discrepancy"}]
    require(len(oldcases)==2,"prior Customs case linkage")
    require({r["source_path"] for r in oldcases}=={OLD+"para-003.md",OLD+"para-009.md"},"prior source address")
    row={"old_instrument":"A:491/2012","successor_instrument":"A:102/2017",
         "source_reviewed_commencement":"2017-04-01","revocation_provision":11,"savings_provision":12,
         "source_pins":[{"path":p,"blob":b} for p,b in sorted(PINS.items())],
         "prior_cases":[{"case_id":r["case_id"],"record_id":r["id"],"kind":r["kind"]} for r in oldcases],
         "label_controls":linked,"nested_negative_control":{"path":NEW+"para-007.md","group_id":nested[0]["id"]},
         "direction_tokens":direction,
         "bilingual_source_images":[{"url":OLD_URL,"pages":[2,3,5,6,8],"english_labels":["a","b","b"],
             "malay_labels":["a","b","c"],"english_direction":"import","malay_direction":"export"},
            {"url":NEW_URL,"pages":[2,3,6,7,8,11],"english_labels":["a","b","c"],
             "malay_labels":["a","b","c"],"english_direction":"export","malay_direction":"export"}],
         "finding":"corresponding_successor_provisions_differ_from_old_discrepant_text",
         "savings_literal":"existing_export_licences_subject_to_express_transition",
         "first_correction_date":"unresolved","legal_effect":"unresolved","legal_replay_eligible":False}
    row["id"]=exact_id(row)
    return row

def lean_text(counts,groups,history):
    out=["-- Literal labels only. No proof of legal defect or current legal effect.",
         "namespace StructuralLineageV74V75",
         "inductive TradeDirection where | imports | exports deriving DecidableEq",
         "theorem old_direction_different : TradeDirection.imports ≠ TradeDirection.exports := by decide",
         "theorem successor_direction_agrees : TradeDirection.exports = TradeDirection.exports := by rfl",
         "theorem old_labels_duplicate : ¬ ([1,2,2] : List Nat).Nodup := by decide",
         "theorem successor_labels_distinct : ([1,2,3] : List Nat).Nodup := by decide"]
    for label,key,total in [("files","file_status_counts",counts["screened_files"]),("groups","group_status_counts",counts["parent_groups"])]:
        vals=list(counts[key].values())
        if vals:out.append(f"theorem {label}_conserved : ({vals[0]} : Nat)"+"".join(f" + {v}" for v in vals[1:])+f" = {total} := by decide")
    for g in groups:
        if g["state"]!="flat_duplicate_candidate":continue
        values=[ord(x)-96 for x in g["labels"]]
        nums="["+",".join(map(str,values))+"]"
        out.append(f"theorem duplicate_{g['id']} : ¬ ({nums} : List Nat).Nodup := by decide")
    out+=["end StructuralLineageV74V75",""]
    return "\n".join(out)

class Tests(unittest.TestCase):
    def evaluate(self,*lines,path="subsidiary/2024/pua-0001-test-order/para-003.md"):
        ls=["# Paragraph 3. Test",*lines];t=extract_tokens(ls)
        return classify_file(ls,classify_path(path),t)
    def test_duplicate_and_clean(self):
        status,groups=self.evaluate("3. Terms—","(a) first; or","(b) second; or","(b) third,","and conditions.")
        self.assertEqual(status,"partitioned_parent_groups")
        self.assertEqual(groups[0]["state"],"flat_duplicate_candidate")
        self.assertEqual(groups[0]["labels"],["a","b","b"])
        _,g=self.evaluate("3. Terms—","(a) first;","(b) second; or","7","(c) third.")
        self.assertEqual(g[0]["state"],"flat_sequential_control")
    def test_parent_reset(self):
        _,g=self.evaluate("3. (1) Terms—","(a) first;","(b) second.","(2) Terms—","(a) first;","(b) second.")
        self.assertEqual([x["state"] for x in g],["flat_sequential_control"]*2)
        _,g=self.evaluate("3. Terms—","(a) first;","(b) second;","(a) new;","(b) next.")
        self.assertEqual(g[0]["state"],"unsupported_label_reset_or_backtrack")
    def test_ambiguous(self):
        _,g=self.evaluate("3. Terms—","(a) first:","(i) nested;","(ii) nested;","(b) second.")
        self.assertEqual(g[0]["state"],"unsupported_nested_or_nonalpha")
        _,g=self.evaluate("3. Terms—","(a) first;","(b) second:","(b) third.")
        self.assertEqual(g[0]["state"],"unsupported_sibling_separator")
        status,_=self.evaluate("3. Terms—","(a) first;","(a) second.","JADUAL PERTAMA")
        self.assertEqual(status,"layout_or_quote_context_deferred")
        status,_=self.evaluate("3. Terms—","(a) first;","(a) second.",path="subsidiary/2024/pua-0001-test-amendment-order/para-003.md")
        self.assertEqual(status,"amendment_context_deferred")
    def test_typed_identity(self):
        self.assertEqual(classify_path("acts/2017/777-companies/s-002A.md")["number"],"2A")
        self.assertIsNone(classify_path("subsidiary/2024/pua-0001-test/schedule-001.md"))
        status,_=self.evaluate("4. Terms—","(a) first;","(a) second.")
        self.assertEqual(status,"body_unconfirmed")
    def test_utf8(self):
        tokens=extract_tokens(["# Paragraph 3. Test","3. Terms—","  (a) é;","  (b) end."])
        self.assertEqual(read_span("  (a) é;",tokens[0]["span"]),"a")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus",nargs="?",type=Path);p.add_argument("--registry",type=Path)
    p.add_argument("--output",type=Path);p.add_argument("--lean",type=Path);p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.registry,a.output,a.lean)),"missing inputs")
    sources=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw=a.registry.read_bytes();prior=json.loads(raw)
    require(prior["version"]=="v0.73" and prior["corpus_revision"]==PIN and prior["research_revision"]==rev,"registry revision drift")
    counts,files,groups=scan(sources)
    history=lineage(sources,prior,files,groups)
    lean=lean_text(counts,groups,history)
    report={"version":"v0.75","corpus_revision":PIN,"research_revision":rev,
        "registry_sha256":sha256(raw),"preserved_registry_ids":[r["id"] for r in prior["cases"]],
        "counts":counts,"files":files,"groups":groups,"historical_lineage":history,
        "lean_sha256":sha256(lean.encode()),"limits":"Only typed, bounded, flat-list source observations. No national defect prevalence, legal equivalence or first correction date established."}
    paths=[a.output.resolve(),a.lean.resolve()]
    require(len(set(paths))==2 and all(not x.exists() and x!=sources.root and sources.root not in x.parents for x in paths),"unsafe output")
    with paths[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with paths[1].open("x",encoding="utf-8") as f:f.write(lean)
    candidates=[{"path":g["source_path"],"labels":g["labels"],"id":g["id"],"state":g["state"]}
                for g in groups if g["state"]=="flat_duplicate_candidate"]
    print(json.dumps({"counts":counts,"duplicate_candidates":candidates[:200],"lineage_id":history["id"],
        "prior_cases_linked":history["prior_cases"],"report_sha256":sha256(paths[0].read_bytes())},indent=2))

if __name__=="__main__":main()
