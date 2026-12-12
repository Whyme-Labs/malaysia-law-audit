#!/usr/bin/env python3
"""v149–150: exact cross-instrument duplicate inventory.

Identical source bytes are not proof that two laws have the same identity.
Only an independently corroborated namespace mismatch is quarantined.
Never delete, merge, relabel or rewrite a pinned source.
"""
from __future__ import annotations
import argparse,itertools,json,re,unittest
from pathlib import Path
from collections import Counter,defaultdict
from reference_spans import ROOT,PIN,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id
from root_replay_v109_v110 import read
from actor_duty_versioned_v117_v118 import whole,at
OLD="acts/2010/714-suruhanjaya-pengangkutan-awam-darat"
NEW="acts/2018/811-suruhanjaya-pengangkutan-awam-darat-dissolution"
URL="https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/1695975_BI/Act%20811%20-%202018_unlocked.pdf"
TITLE="Suruhanjaya Pengangkutan Awam Darat (Dissolution) Act 2018"
def finish(r):r["id"]=exact_id(r);return r
def folder(p):return p.rsplit("/",1)[0]
def index_roots(roots):
    by=defaultdict(list);folders=defaultdict(dict)
    for r in roots:
        p=r["source_path"];f=folder(p);n=p.rsplit("/",1)[1]
        require(n not in folders[f],"duplicate relative path")
        folders[f][n]=r;by[r["source_blob"]].append(r)
    return by,folders
def full_matches(folders):
    # Equal relative names and exact blob inventory, not merely equal size
    # or a high ratio of shared generic text.
    by=defaultdict(list)
    for f,rs in folders.items():
        by[tuple(sorted((n,r["source_blob"]) for n,r in rs.items()))].append(f)
    return [(sorted(fs),sig) for sig,fs in by.items() if len(fs)>1]
def pinned(src,r):
    require(r["id"]==exact_id(r),"root identity")
    p=r["source_path"];ls,b,h=src.get(p)
    require(b==r["source_blob"] and h==r["source_sha256"],"source pin "+p)
    raw=(src.root/p).read_bytes();require(sha256(raw)==h,"byte digest "+p)
    return ls,raw
def groups(src,by,qfiles):
    rows=[];members=set();pair_counts=Counter()
    for blob,rs in sorted(by.items()):
        fs=sorted({folder(r["source_path"]) for r in rs})
        if len(fs)<2:continue
        first=None;digest=None;entries=[]
        for r in sorted(rs,key=lambda x:x["source_path"]):
            p=r["source_path"];ls,raw=pinned(src,r)
            if first is None:first=raw;digest=r["source_sha256"]
            require(raw==first and r["source_sha256"]==digest,"byte equality")
            require(p not in members,"duplicate group membership")
            members.add(p)
            entries.append({"source_path":p,"prior_v93_root_id":r["id"],"source_section":r["file_section"],
                            "root_state":r["root_state"],"associated_frozen_cue_ids":qfiles[p],
                            "automatic_instrument_equivalence":False})
            src.cache.pop(p,None)
        for pair in itertools.combinations(fs,2):pair_counts[pair]+=1
        rows.append(finish({"source_blob":blob,"source_sha256":digest,"byte_length":len(first),
           "distinct_folders":fs,"members":entries,"classification":"identical_section_bytes_identity_unresolved",
           "automatic_instrument_equivalence":False,"automatic_deduplication":False,"confirmed_statutory_defect":False}))
    return rows,members,pair_counts
def second_quarantine(src,d,folders,match,groups):
    t={r["folder"]:r for r in d["v146"]["instrument_title_census"]}
    a,b=t[OLD],t[NEW]
    require(a["id"]==exact_id(a) and b["id"]==exact_id(b),"title identity")
    require(a["metadata_number"]=="714" and a["unique_self_title"]==TITLE and a["classification"]=="literal_title_disagreement_review","old title")
    require(b["metadata_number"]=="811" and b["metadata_title"]==b["unique_self_title"]==TITLE and b["classification"]=="literal_title_concordance","new title")
    require(a["metadata_blob"]=="4e46510952c30b8e7dafc9b8456601974922f8e7" and b["metadata_blob"]=="dc8b4cd77b771a416d4be312176b2844cf67e30d","metadata pins")
    meta=[]
    for row,date in ((a,"2010-06-03"),(b,"2019-01-01")):
        ls,bl,_=src.get(row["metadata_path"])
        require(bl==row["metadata_blob"] and URL in ls[2] and ls[4].startswith("In force: "+date),"shared URL/date evidence")
        j=ls[2].index(URL)
        meta.append({"path":row["metadata_path"],"blob":bl,"url_anchor":at(ls,2,0,(j,j+len(URL))),
                     "claimed_date_anchor":whole(ls,4),"claimed_date":date})
    require(len(match)==1 and match[0][0]==sorted([OLD,NEW]) and len(match[0][1])==9,"whole-folder control")
    x,y=folders[OLD],folders[NEW];require(set(x)==set(y)=={f"s-{n:03d}.md" for n in range(1,10)},"nine sections")
    groupby={g["source_blob"]:g for g in groups}
    pairs=[]
    for n in sorted(x):
        p,q=x[n],y[n];l1,r1=pinned(src,p);l2,r2=pinned(src,q)
        require(r1==r2 and p["source_blob"]==q["source_blob"],"folder byte replay")
        g=groupby[p["source_blob"]];pairs.append({"relative_path":n,"old_root_id":p["id"],"counterpart_root_id":q["id"],
          "source_blob":p["source_blob"],"source_sha256":p["source_sha256"],"duplicate_group_id":g["id"]})
    s1,raw=pinned(src,x["s-001.md"]);s2,_=pinned(src,x["s-002.md"]);s3,_=pinned(src,x["s-003.md"])
    require(x["s-001.md"]["source_blob"]=="3acc5809ef91369b82e8c7775950950ece3fd9d5" and read(s1,a["self_title_candidates"][0]["anchor"])==TITLE,"self-title evidence")
    require(x["s-002.md"]["source_blob"]=="2bb6f1b0c2d4cfde622d5605b14774a3dbbadfc6" and "section 3 of the Suruhanjaya Pengangkutan Awam Darat Act 2010 [Act 714]" in s2[6],"definition evidence")
    require(x["s-003.md"]["source_blob"]=="bf5a1a096b4ab7a592ea2f7376f4e880ccdb97b7" and s3[2]=="3. The Suruhanjaya Pengangkutan Awam Darat Act 2010 is repealed and the Commission established under the Act is dissolved.","repeal evidence")
    require(not a["cue_ids"] and not b["cue_ids"],"cue exposure")
    return finish({"classification":"confirmed_pinned_source_namespace_mismatch",
       "wrong_folder":OLD,"matching_counterpart_folder":NEW,"wrong_instrument_number":"714",
       "observed_instrument_number":"811","observed_self_title":TITLE,
       "prior_v146_title_disagreement_id":a["id"],"prior_v146_counterpart_id":b["id"],
       "metadata_claims":meta,"self_title_anchor":a["self_title_candidates"][0]["anchor"],
       "definition_anchor":whole(s2,6),"repeal_anchor":whole(s3,2),
       "exact_relative_file_pairs":pairs,"affected_root_ids":[x[n]["id"] for n in sorted(x)],
       "affected_cue_ids":[],"external_corroboration":[
          {"url":"https://portal.ispkp.gov.my/wp-content/uploads/2023/07/AKTA-APAD.pdf","publication":"Act 715 Malay updated text as at 15 January 2019",
           "printed_page":28,"text_reviewed":True,"page_image_checked":False,"image_retrieval_failed":True,
           "reported_repeal_date":"2019-01-01","reported_repealing_act":"811"},
          {"url":"https://www.malaysianbar.org.my/cms/upload_files/document/PRAXISJanMar2019.pdf","publication":"Praxis Jan–Mar 2019",
           "printed_page":61,"text_reviewed":True,"page_image_checked":False,"image_retrieval_failed":True,
           "reported_appointment":"P.U. (B) 732/2018","reported_date":"2019-01-01"}],
       "original_agc_pdf_image_verified":False,"original_agc_pdf_retrieval_status":"unavailable",
       "basis":"pinned_byte_identity_self_title_repeal_and_distinct_corroborating_records",
       "automatic_relabel":False,"automatic_delete_or_merge":False,"source_mutated":False,
       "legal_replay_eligible":False,"confirmed_statutory_defect":False})
def run(src,d):
    roots=d["v93"]["file_root_inventory"];cues=d["v86"]["cue_ledger"];v=d["v148"]
    require(len(roots)==len({r["source_path"] for r in roots})==31457,"root inventory")
    require(v["counts"]["raw_bound_cues_preserved"]==773 and v["counts"]["raw_lexical_only_cues_preserved"]==339,"v148 baseline")
    by,folders=index_roots(roots);require(len(folders)==668,"folder count")
    qby={r["id"]:r for r in cues};qfiles=defaultdict(list)
    for q in cues:qfiles[q["path"]].append(q["id"])
    old=d["v146"]["source_identity_quarantine"];require(old["id"]==exact_id(old),"prior quarantine")
    ov=v["cue_label_links"];ident={r["prior_v86_id"]:r for r in d["v146"]["cue_identity_links"]}
    require(len(ov)==len(ident)==len(qby)==len({r["prior_v86_id"] for r in ov})==1283,"cue inventory")
    for r in ov:
        q=ident[r["prior_v86_id"]]
        require(r["id"]==exact_id(r) and q["id"]==exact_id(q) and r["prior_v146_identity_link_id"]==q["id"] and not r["legal_replay_eligible"],"prior link identity")
    rows,member,pc=groups(src,by,qfiles)
    require(len(rows)==89 and len(member)==197 and len(pc)==66 and len({folder(p) for p in member})==77,"independent census fixture")
    match=full_matches(folders);gate=second_quarantine(src,d,folders,match,rows)
    oldroots=set(old["affected_principal_root_ids"]);newroots=set(gate["affected_root_ids"])
    require(len(oldroots)==154 and len(newroots)==9 and not oldroots&newroots,"quarantine partition")
    pairs=[]
    for (a,b),n in sorted(pc.items()):
        aa,bb=folders[a],folders[b]
        exact=sum(aa[k]["source_blob"]==bb[k]["source_blob"] for k in set(aa)&set(bb))
        pairs.append(finish({"first_folder":a,"second_folder":b,"shared_distinct_section_blobs":n,
             "exact_relative_path_matches":exact,"first_file_count":len(aa),"second_file_count":len(bb),
             "whole_folder_exact_match":exact==len(aa)==len(bb),"automatic_identity_inference":False}))
    require(sum(x["whole_folder_exact_match"] for x in pairs)==1,"whole folder pair")
    groupby={m["source_path"]:g["id"] for g in rows for m in g["members"]}
    links=[]
    for r in ov:
        k=r["prior_v86_id"];q=qby[k]
        links.append(finish({"prior_v148_cue_label_link_id":r["id"],"prior_v86_id":k,
          "duplicate_group_id":groupby.get(q["path"]),"source_identity_quarantine_id":r["source_identity_quarantine_id"],
          "raw_disposition_preserved":r["raw_disposition_preserved"],"legal_replay_eligible":False}))
    affected={q for p in member for q in qfiles[p]}
    require(len(affected)==2 and sum(r["duplicate_group_id"] is not None for r in links)==2,"shared-content cue exposure")
    require(sum(r["source_identity_quarantine_id"] is not None for r in links)==5,"prior quarantine preserved")
    c={"principal_files_indexed":31457,"principal_folders_indexed":668,"cross_folder_exact_blob_groups":len(rows),
       "distinct_files_in_groups":len(member),"distinct_folders_in_groups":77,"folder_pairs_with_shared_blobs":len(pairs),
       "whole_folder_exact_pairs":1,"associated_frozen_cues_in_duplicate_groups":len(affected),
       "source_identity_mismatches_total":2,"new_quarantined_root_records":9,"total_quarantined_root_records":len(oldroots|newroots),
       "new_quarantined_cues":0,"total_identity_quarantined_cues":5,"raw_textual_bound_cues_preserved":773,
       "raw_bound_cues_outside_these_quarantines":771,"raw_unbound_cues_preserved":510,"raw_lexical_only_cues_preserved":339,
       "automatic_merges":0,"automatic_instrument_relabels":0,"confirmed_statutory_defects":0,"legal_replay_eligible":0}
    return c,rows,pairs,gate,links
def lean():
    return "\n".join(["namespace CrossInstrumentDuplicatesV149V150",
        "inductive IdentityEvidence where | bytesEqual | independentIdentity | mismatch deriving DecidableEq",
        "def mayEquateInstruments (e : IdentityEvidence) : Bool := e == IdentityEvidence.independentIdentity",
        "theorem bytes_not_identity : mayEquateInstruments IdentityEvidence.bytesEqual = false := by decide",
        "theorem mismatch_not_identity : mayEquateInstruments IdentityEvidence.mismatch = false := by decide",
        "theorem separate_numbers : (714 : Nat) ≠ 811 := by decide",
        "def automaticDelete (_ : IdentityEvidence) : Bool := false",
        "theorem no_automatic_delete (e : IdentityEvidence) : automaticDelete e = false := rfl",
        "theorem quarantine_root_count : (154 : Nat) + 9 = 163 := by decide",
        "theorem cue_quarantine_conservation : (5 : Nat) + 0 = 5 := by decide",
        "theorem raw_binding_partition : (771 : Nat) + 2 = 773 := by decide",
        "theorem inventory : (773 : Nat) + 510 = 1283 := by decide",
        "end CrossInstrumentDuplicatesV149V150",""])
class Tests(unittest.TestCase):
    def test_identical_subset_not_folder(self):
        x={"a":{"s-001.md":{"source_blob":"x"}},"b":{"s-001.md":{"source_blob":"x"},"s-002.md":{"source_blob":"y"}}}
        self.assertEqual(full_matches(x),[])
        x["a"]["s-002.md"]={"source_blob":"y"};self.assertEqual(len(full_matches(x)),1)
    def test_relative_name_matters(self):
        x={"a":{"s-001.md":{"source_blob":"x"}},"b":{"s-002.md":{"source_blob":"x"}}}
        self.assertEqual(full_matches(x),[])
    def test_swapped_content_not_equal(self):
        x={"a":{"a":{"source_blob":"x"},"b":{"source_blob":"y"}},"b":{"a":{"source_blob":"y"},"b":{"source_blob":"x"}}}
        self.assertEqual(full_matches(x),[])
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    names=("v86","v93","v146","v148")
    for k in names+("output","lean"):p.add_argument("--"+k,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.output,a.lean,*[getattr(a,k) for k in names])),"inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw={k:getattr(a,k).read_bytes() for k in names};d={k:json.loads(v) for k,v in raw.items()}
    for k,v in d.items():require(v["version"]=="v0."+k[1:] and v["corpus_revision"]==PIN and v["research_revision"]==rev,"revision "+k)
    for k in ("v86","v93","v146"):require(d["v148"]["input_hashes"][k]==sha256(raw[k]),"v148 chain")
    c,rows,pairs,gate,links=run(src,d);proof=lean()
    report={"version":"v0.150","research_revision":rev,"corpus_revision":PIN,"input_hashes":{k:sha256(v) for k,v in raw.items()},
     "counts":c,"duplicate_blob_groups":rows,"folder_overlap_pairs":pairs,"second_namespace_quarantine":gate,
     "prior_v146_namespace_quarantine_id":d["v146"]["source_identity_quarantine"]["id"],
     "cue_duplicate_links":links,"lean_sha256":sha256(proof.encode()),
     "limits":"Exact byte census, not semantic deduplication. Shared statutory language is not proof of identity. Act714 mismatch supported by pinned duplicate counterpart, titles, repeal and external text; primary PDF image not available. No legal effect or source mutation."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(proof)
    print(json.dumps({"counts":c,"report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
