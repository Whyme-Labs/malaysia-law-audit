#!/usr/bin/env python3
"""v79: coverage overlay for hyphenated provision identifiers.

The v75 inventory remains immutable. A normalized file address is an extraction
identity, not a conclusion about the existence or operative status of a law.
"""
from __future__ import annotations
import argparse
import json
import re
import unittest
from collections import Counter,defaultdict
from pathlib import Path

from reference_spans import ROOT,PIN,canonical,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id
from structural_lineage_v74_v75 import classify_path,extract_tokens,classify_file

SUFFIX=re.compile(r"^(?P<prefix>(?:s|sec|art|para|reg|rule|order)-)(?P<number>\d+)(?P<suffix>-?[a-z]+(?:-[a-z]+)*)\.md$",re.I)
CONTROLS={
    "acts/1996/550-education/s-009-a.md":("9A","140d7181cdad0b2a46c407326f019b9b50a3c433"),
    "acts/1996/550-education/s-029-a.md":("29A","9a1f183a824b7e801ad2aca225bc80ecd0522248"),
    "acts/1996/550-education/s-033-a.md":("33A","2ae5813151c6b37383531fa4ddc3f41d5ef02173"),
    "acts/1996/550-education/s-033-b.md":("33B","5d7301d2b3b43cb4ae0ec93121e80a0255d06908"),
}

def extra_identity(path):
    """Only omitted names with an explicit hyphen in the alphabetic suffix."""
    if classify_path(path) is not None:return None
    folder,sep,name=path.rpartition("/")
    if not sep:return None
    m=SUFFIX.fullmatch(name)
    if not m or "-" not in m["suffix"]:return None
    norm=m["prefix"]+m["number"]+m["suffix"].replace("-","")+".md"
    ident=classify_path(folder+"/"+norm)
    if ident is None:return None
    return ident

def address_key(path,identity):
    return (path.rsplit("/",1)[0],identity["kind"],identity["number"])

def inventory(sources,prior,review):
    old=prior["files"]
    require(len(old)==80955 and len({r["id"] for r in old})==80955,"prior file denominator")
    priorpaths={r["source_path"] for r in old}
    require(len(priorpaths)==80955,"prior path denominator")
    enumerated={p for p in sources.blobs if classify_path(p) is not None}
    require(enumerated==priorpaths,"v75 path enumeration drift")
    require(len(prior["groups"])==65722,"prior group denominator")
    require(len(review["reviews"])==20 and len(review["preserved_candidate_ids"])==20,"v78 candidate inventory")
    require(set(review["preserved_candidate_ids"])=={r["id"] for r in prior["groups"]
        if r["state"] in ("flat_duplicate_candidate","flat_gap_candidate")},"v78 candidate conservation")
    additional={p:identity for p in sorted(sources.blobs) if (identity:=extra_identity(p)) is not None}
    require(not priorpaths.intersection(additional),"path inventory overlap")
    for p,(number,blob) in CONTROLS.items():
        require(p in additional and additional[p]["number"]==number,"missing suffix control "+p)
        require(sources.blobs[p]==blob,"suffix control pin "+p)
    index=defaultdict(list)
    for r in old:
        index[address_key(r["source_path"],r["identity"])].append(r["source_path"])
    for p,ident in additional.items():
        index[address_key(p,ident)].append(p)
    collisions=[{"folder":k[0],"kind":k[1],"number":k[2],"paths":sorted(v)}
        for k,v in sorted(index.items()) if len(v)>1 and any(p in additional for p in v)]
    collided={p for g in collisions for p in g["paths"] if p in additional}
    rows=[];groups=[]
    for p,ident in additional.items():
        lines,blob,digest=sources.get(p)
        tokens=extract_tokens(lines)
        status,local=classify_file(lines,ident,tokens)
        if p in collided:
            status="normalized_identity_collision_deferred"
            local=[]
        row={"source_path":p,"source_blob":blob,"source_sha256":digest,"identity":ident,
            "status":status,"tokens":tokens,"source_verification":"pinned_extraction_only",
            "legal_replay_eligible":False}
        row["id"]=exact_id(row);rows.append(row)
        for g in local:
            g.update(file_id=row["id"],source_path=p,source_blob=blob,
                legal_effect="unresolved",legal_replay_eligible=False)
            g["id"]=exact_id(g);groups.append(g)
        sources.cache.pop(p,None)
    require(len(rows)==len(additional)==len({r["id"] for r in rows}),"new row conservation")
    require(not {r["id"] for r in rows}.intersection(r["id"] for r in old),"old/new ID collision")
    require(len(groups)==len({r["id"] for r in groups}),"new group uniqueness")
    states=Counter(r["status"] for r in rows);families=Counter(r["identity"]["family"] for r in rows)
    group_states=Counter(g["state"] for g in groups)
    require(sum(states.values())==sum(families.values())==len(rows),"row classification conservation")
    require(sum(group_states.values())==len(groups),"group classification conservation")
    counts={"v75_files_preserved":80955,"v75_groups_preserved":65722,"v78_candidates_preserved":20,
            "new_hyphenated_files":len(rows),"combined_file_inventory":80955+len(rows),
            "new_label_tokens":sum(len(r["tokens"]) for r in rows),"new_parent_groups":len(groups),
            "new_file_status_counts":dict(states),"new_file_family_counts":dict(families),
            "new_group_status_counts":dict(group_states),"normalized_identity_collision_groups":len(collisions),
            "additional_collision_paths":len(collided),
            "new_duplicate_candidates":group_states["flat_duplicate_candidate"],
            "new_gap_candidates":group_states["flat_gap_candidate"],
            "confirmed_legal_defects":0,"legal_replay_eligible":0}
    return counts,rows,groups,collisions

def lean_text(counts):
    return "\n".join(["namespace SuffixInventoryV79",
        "structure ProvisionAddress where",
        "  number : Nat",
        "  suffix : List Nat",
        "  deriving DecidableEq",
        "def contiguous29A : ProvisionAddress := ⟨29,[1]⟩",
        "def separated29A : ProvisionAddress := ⟨29,[1]⟩",
        "theorem separator_is_not_address : contiguous29A = separated29A := by rfl",
        "theorem bare29_is_distinct : (⟨29,[]⟩ : ProvisionAddress) ≠ separated29A := by decide",
        f"theorem inventory_conserved : (80955 : Nat) + {counts['new_hyphenated_files']} = {counts['combined_file_inventory']} := by decide",
        f"theorem collision_disposition_conserved : ({counts['additional_collision_paths']} : Nat) + {counts['new_hyphenated_files']-counts['additional_collision_paths']} = {counts['new_hyphenated_files']} := by decide",
        "end SuffixInventoryV79",""])

class Tests(unittest.TestCase):
    def test_suffix(self):
        p="acts/1996/550-education/s-029-a.md"
        self.assertIsNone(classify_path(p))
        self.assertEqual(extra_identity(p)["number"],"29A")
        self.assertEqual(extra_identity("acts/1996/550-education/s-029-a-b.md")["number"],"29AB")
        self.assertEqual(extra_identity("subsidiary/2024/pua-0001-test/reg-012-a.md")["kind"],"regulation")
    def test_negative(self):
        for p in ("acts/1996/550-education/s-029A.md","acts/1996/550-education/s-029--a.md",
                  "acts/1996/550-education/s-029-2.md","acts/1996/550-education/schedule-029-a.md",
                  "notes/s-029-a.md","acts/1996/550-education/s-029-a.txt"):
            self.assertIsNone(extra_identity(p),p)
    def test_collision(self):
        a="acts/1996/550-education/s-029-a.md";b="acts/1996/550-education/s-029A.md"
        self.assertEqual(address_key(a,extra_identity(a)),address_key(b,classify_path(b)))
        self.assertNotEqual(address_key(a,extra_identity(a)),address_key(a,classify_path(a.replace("-029-a","-029"))))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus",nargs="?",type=Path);p.add_argument("--v75",type=Path);p.add_argument("--v78",type=Path)
    p.add_argument("--output",type=Path);p.add_argument("--lean",type=Path);p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.v75,a.v78,a.output,a.lean)),"missing inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw75=a.v75.read_bytes();raw78=a.v78.read_bytes();v75=json.loads(raw75);v78=json.loads(raw78)
    for r,version in ((v75,"v0.75"),(v78,"v0.78")):
        require(r["version"]==version and r["corpus_revision"]==PIN and r["research_revision"]==rev,"baseline drift")
    require(v78["input_hashes"]["v75"]==sha256(raw75),"input hash chain")
    counts,rows,groups,collisions=inventory(src,v75,v78);lean=lean_text(counts)
    report={"version":"v0.79","research_revision":rev,"corpus_revision":PIN,
            "input_hashes":{"v75":sha256(raw75),"v78":sha256(raw78)},
            "counts":counts,"additional_files":rows,"additional_groups":groups,
            "identity_collisions":collisions,"preserved_v78_candidate_ids":v78["preserved_candidate_ids"],
            "lean_sha256":sha256(lean.encode()),
            "limits":"Incremental coverage only; no claim of exhaustive national provision coverage or legal target binding."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(lean)
    print(json.dumps({"counts":counts,"candidates":[{"path":g["source_path"],"id":g["id"],"state":g["state"],"labels":g["labels"]}
      for g in groups if g["state"] in ("flat_duplicate_candidate","flat_gap_candidate")][:200],
      "identity_collisions":collisions[:100],"report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":
    main()
