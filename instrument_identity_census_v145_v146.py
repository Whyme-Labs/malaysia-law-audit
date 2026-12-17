#!/usr/bin/env python3
"""v145–146: instrument self-title census and source identity quarantine.

Names are evidence, not a replacement for authoritative identity/version
verification. Preserve original IDs, source bytes and raw textual counts.
The confirmed Act90/611 mismatch is quarantined, never silently migrated.
"""
from __future__ import annotations
import argparse,json,re,unicodedata,unittest
from pathlib import Path
from collections import Counter,defaultdict
from reference_spans import ROOT,PIN,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id
from root_replay_v109_v110 import read
from actor_duty_versioned_v117_v118 import at,whole

FOLDER="acts/1947/90-juvenile-courts"
AGC2018="https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/Act%2090-%20Repealed.pdf"
AGC2023="https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/1704249_BI/ACT%20611%20AS%20AT%2001.07.2023.pdf"
FSA2025="https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/3252974_BI/ACT%20758%20%20AS%20AT%202025.pdf"
FSA2013="https://www.bnm.gov.my/media/uffnswgb/financial-services-act-2013.pdf"
CO2025="https://www.ssm.com.my/Pages/Legal_Framework/Document/Companies%20Act%202016_as%20at%2031%20January%202025.pdf"
CO2016="https://www.ssm.com.my/Pages/Legal_Framework/Companies%20-Act%20-1965-%28Repealed%29/aktabi_20160915_companiesact2016act777_0.pdf"
TITLE=re.compile(r"^# (?P<title>.+?) \[Act (?P<number>[1-9]\d*)\]$")
SELF=re.compile(r"^(?:1\. (?:\([1-9]\d*[A-Z]*\) )?|\([1-9]\d*[A-Z]*\) )?This (?:Act|Ordinance|Enactment) (?:may|shall) be cited as (?:the )?(?P<title>[^.\n]+? (?:Act|Ordinance|Enactment) [0-9]{4})(?=\.|,| and |;|$)",re.I)
def finish(r):
    r["id"]=exact_id(r);return r
def normalize(s):
    # Pure typographic normalization. Keep all lexical tokens (including year).
    t=unicodedata.normalize("NFKC",s).casefold().replace("’","'").replace("‘","'")
    return " ".join(re.findall(r"[^\W_]+",t,re.UNICODE))
def classify(title,selftitle,number,folder_number):
    if title is None or selftitle is None:return "unparsed_or_missing_title"
    if number!=folder_number:return "metadata_number_disagrees_with_folder"
    if title==selftitle:return "literal_title_concordance"
    if normalize(title)==normalize(selftitle):return "typographic_title_concordance"
    return "literal_title_disagreement_review"
def source(src,path,blob,digest=None):
    s=src.get(path);require(s is not None,"missing source "+path)
    ls,b,h=s;require(b==blob and (digest is None or h==digest),"source pin "+path)
    return ls,b,h
def self_titles(ls):
    out=[]
    for i,l in enumerate(ls):
        m=SELF.match(l)
        if m:
            a=at(ls,i,0,m.span("title"));require(read(ls,a)==m["title"],"self-title anchor")
            out.append({"literal":m["title"],"anchor":a})
    return out
def census(src,v136):
    folders=v136["principal_metadata_records"]
    require(len(folders)==len({r["folder"] for r in folders})==668,"folder inventory")
    rows=[]
    for r in sorted(folders,key=lambda x:x["folder"]):
        require(r["id"]==exact_id(r),"metadata identity")
        p=r["metadata_path"];ls=None
        if r["metadata_blob"] is not None:ls,_,_=source(src,p,r["metadata_blob"],r["metadata_sha256"])
        m=TITLE.fullmatch(ls[0]) if ls else None
        title=m["title"] if m else None;num=m["number"] if m else None
        a=at(ls,0,0,m.span("title")) if m else None
        na=at(ls,0,0,m.span("number")) if m else None
        if m:require(read(ls,a)==title and read(ls,na)==num,"metadata title replay")
        s=r["commencement_source"];matches=[]
        if s:
            body,_,_=source(src,s["source_path"],s["source_blob"],s["source_sha256"])
            matches=self_titles(body)
        observed=matches[0]["literal"] if len(matches)==1 else None
        folder_num=r["folder"].rsplit("/",1)[-1].split("-",1)[0]
        state=classify(title,observed,num,folder_num)
        rows.append(finish({"folder":r["folder"],"folder_number":folder_num,"prior_v136_metadata_id":r["id"],
            "metadata_path":p,"metadata_blob":r["metadata_blob"],"metadata_title":title,
            "metadata_title_anchor":a,"metadata_number":num,"metadata_number_anchor":na,
            "section1_path":s["source_path"] if s else None,"section1_blob":s["source_blob"] if s else None,
            "self_title_candidates":matches,"unique_self_title":observed,"classification":state,
            "principal_file_count":r["principal_file_count"],"cue_ids":r["cue_ids"],
            "identity_verified_by_concordance_alone":False,"automatic_version_selection":False,"legal_replay_eligible":False}))
        src.cache.pop(p,None)
        if s:src.cache.pop(s["source_path"],None)
    require(sum(r["principal_file_count"] for r in rows)==31457 and sum(len(r["cue_ids"]) for r in rows)==1283,"exposure partition")
    return rows
def quarantine(src,rows,roots,cues,base):
    r=next(x for x in rows if x["folder"]==FOLDER)
    require(r["metadata_title"]=="Juvenile Courts Act 1947" and r["metadata_number"]=="90" and r["unique_self_title"]=="Child Act 2001" and r["classification"]=="literal_title_disagreement_review","identity control")
    require(r["metadata_blob"]=="e4b22d0de4a608660b715116a64f3ba0c7ccf092" and r["section1_blob"]=="528af265920c7613c613f1a3b115b249f8d7e028","control pins")
    meta,_,_=source(src,r["metadata_path"],r["metadata_blob"]);s1,_,_=source(src,r["section1_path"],r["section1_blob"])
    require(AGC2018 in meta[2] and read(s1,r["self_title_candidates"][0]["anchor"])=="Child Act 2001","source identity anchors")
    s129,p129,h129=source(src,FOLDER+"/s-129.md","a60acdc2ec04bc6e74d307ca0004efec7683d69a")
    s130,p130,h130=source(src,FOLDER+"/s-130.md","2498c24a03d799e3818751f1988108cd3945ed1f")
    phrase="Juvenile Courts Act 1947 [Act 90]"
    require(phrase in s129[4] and "repealed under this Act" in s129[4],"repeal definition")
    require(s130[2]=="130. The Juvenile Courts Act 1947, the Women and Girls Protection Act 1973 and the Child Protection Act 1991 are repealed.","repeal clause")
    affected=[x for x in roots if x["source_path"].rsplit("/",1)[0]==FOLDER]
    require(len(affected)==154 and len({x["id"] for x in affected})==154 and r["principal_file_count"]==154,"folder exposure")
    for x in affected:
        require(x["id"]==exact_id(x),"root identity")
        source(src,x["source_path"],x["source_blob"],x["source_sha256"]);src.cache.pop(x["source_path"],None)
    # No claim every section was image-compared. This is a folder-level
    # quarantine because the folder identity is proven wrong by its source.
    require(not any(x["folder_number"]=="611" for x in rows),"separate Act611 principal folder absent in inventory")
    q=[x for x in cues if x["path"].rsplit("/",1)[0]==FOLDER];by={x["prior_v86_id"]:x for x in base}
    require(len(q)==5 and {x["id"] for x in q}==set(r["cue_ids"]),"cue exposure")
    require(Counter(by[x["id"]]["disposition"] for x in q)=={"prior_bound_preserved":2,"deferred_lexical_profile":3},"raw binding exposure")
    return finish({"classification":"confirmed_source_namespace_mismatch","folder":FOLDER,
         "prior_identity_census_id":r["id"],"labelled_instrument":{"number":"90","title":"Juvenile Courts Act 1947"},
         "observed_publication":{"number":"611","title":"Child Act 2001","edition":"2018-02-01"},
         "metadata_url_anchor":at(meta,2,0,(meta[2].index(AGC2018),meta[2].index(AGC2018)+len(AGC2018))),
         "source_self_title_anchor":r["self_title_candidates"][0]["anchor"],
         "external_primary_evidence":{"url":AGC2018,"pdf_page_indices":[0,58,59,150],"printed_pages":[1,59,60,151],
            "page_images_checked":True,"cover_identity_observed":"Act 611 Child Act 2001","repeal_section":"130"},
         "pinned_repeal_anchors":[{"path":FOLDER+"/s-129.md","blob":p129,"sha256":h129,"anchor":whole(s129,4)},
                                  {"path":FOLDER+"/s-130.md","blob":p130,"sha256":h130,"anchor":whole(s130,2)}],
         "affected_principal_root_ids":[x["id"] for x in affected],
         "affected_cue_ids":[x["id"] for x in q],
         "affected_prior_overlay_ids":[by[x["id"]]["id"] for x in q],
         "raw_bound_cue_ids":[x["id"] for x in q if by[x["id"]]["disposition"]=="prior_bound_preserved"],
         "separate_act611_folder_in_screened_inventory":False,"all_154_external_page_images_compared":False,
         "automatic_migration_or_relabel":False,"source_mutated":False,"legal_replay_eligible":False,"confirmed_statutory_defect":False})
def edition_differences(src,rootby,cues,gate):
    fixtures=[
      (FOLDER+"/s-035.md","e831072d2be9d5d56d62e0f63e660f501f93b495","611","35","duplicate_initial_label",
       [(3,"35. (3)"),(17,"(3) If, after the inquiry")],45,"(1)",
       {"url":AGC2018,"edition":"2018-02-01","pdf_page_indices":[58,59],"printed_pages":[59,60],"observed_label":"3","page_images_checked":True},
       {"url":AGC2023,"edition":"2023-07-01","pdf_page_indices":[0,55],"printed_pages":[1,56],"observed_label":"1","page_images_checked":True}),
      ("acts/2013/758-financial-services/s-226.md","bde1c4fbdf9aa7907a3577aada84dc4413eaa8d1","758","226","missing_initial_label",
       [(3,"226. No person shall")],21,"(1)",
       {"url":FSA2025,"edition":"2025-01-02","pdf_page_indices":[208,209],"printed_pages":[209,210],"observed_label":None,"page_images_checked":True},
       {"url":FSA2013,"edition":"2013 BNM-hosted text","pdf_page_indices":[118],"printed_pages":[119],"observed_label":"1","page_images_checked":True}),
      ("acts/2016/777-companies/s-266.md","1d285df3b270daf6b18d45978ad381d4b96aa7bf","777","266","duplicate_label",
       [(13,"(2) An auditor shall"),(39,"(2) An auditor of a company shall have a duty")],91,"(8)",
       {"url":CO2025,"edition":"2025-01-31","pdf_page_indices":[299,301],"printed_pages":[300,302],"observed_label":"2","page_images_checked":True,"additional_wording":"imprisonment to a term"},
       {"url":CO2016,"edition":"2016 enacted English text","pdf_page_indices":[271],"printed_pages":[272],"observed_label":"3","page_images_checked":True}),
    ];out=[]
    for path,blob,act,sec,kind,spans,n,target,current,compare in fixtures:
        root=rootby[path];require(root["id"]==exact_id(root) and root["source_blob"]==blob and root["file_section"]==sec,"edition root")
        ls,_,h=source(src,path,blob,root["source_sha256"])
        anchors=[]
        for line,start in spans:
            require(ls[line-1].startswith(start),"edition source literal");anchors.append(at(ls,line-1,0,(0,len(start))))
        matches=[q for q in cues if q["path"]==path and q["cue_anchor"]["line"]==n]
        require(len(matches)==1,"edition cue")
        q=matches[0];require(q["id"]==exact_id(q) and q["blob"]==blob and read(ls,q["target_anchor"])==target,"edition target")
        # Observe physical parent labels without correcting or reassigning them.
        labels=[m[1] for l in ls if (m:=re.match(r"^(?:[0-9]+\. )?\(([1-9]\d*)\) ",l))]
        require(("1" not in labels and labels.count("3")==2) if sec=="35" else ("1" not in labels and labels==["2"]) if sec=="226" else (labels.count("2")==2 and "3" not in labels),"label shape")
        out.append(finish({"source_path":path,"source_blob":blob,"source_sha256":h,
            "principal_identity_as_observed_in_publication":act,"section":sec,"prior_v93_root_id":root["id"],"prior_v86_id":q["id"],
            "classification":"published_edition_label_difference","physical_label_problem":kind,"physical_labels":labels,
            "source_anomaly_anchors":anchors,"source_reference_anchor":q["target_anchor"],
            "pinned_edition_evidence":current,"comparison_edition_evidence":compare,
            "source_namespace_quarantine_id":gate["id"] if act=="611" else None,
            "formal_amendment_or_correction_authority":"unresolved","current_operative_text":"unresolved",
            "automatic_parent_label_repair":False,"legal_replay_eligible":False,"confirmed_statutory_defect":False}))
    return out
def run(src,d):
    v136=d["v136"];base=d["v144"]["cue_overlay"];cues=d["v86"]["cue_ledger"];roots=d["v93"]["file_root_inventory"]
    require(d["v144"]["counts"]["total_bound_cues"]==773 and d["v144"]["counts"]["remaining_lexical_only_cues"]==339,"v144 baseline")
    require(len(base)==len({r["prior_v86_id"] for r in base})==len(cues)==1283 and all(r["id"]==exact_id(r) and not r["legal_replay_eligible"] for r in base),"cue inventory")
    require(len(roots)==len({r["source_path"] for r in roots})==31457,"root inventory")
    qby={r["id"]:r for r in cues};rootby={r["source_path"]:r for r in roots}
    require(set(qby)=={r["prior_v86_id"] for r in base},"cue identities")
    rows=census(src,v136);by={r["folder"]:r for r in rows}
    gate=quarantine(src,rows,roots,cues,base);differences=edition_differences(src,rootby,cues,gate)
    dq={x["prior_v86_id"]:x["id"] for x in differences};qc=set(gate["affected_cue_ids"])
    links=[]
    for r in base:
        q=qby[r["prior_v86_id"]];folder=q["path"].rsplit("/",1)[0];x=by[folder]
        require(x["prior_v136_metadata_id"]==r["metadata_provenance_id"],"metadata lineage")
        links.append(finish({"prior_v144_overlay_id":r["id"],"prior_v86_id":q["id"],"identity_census_id":x["id"],
             "source_identity_quarantine_id":gate["id"] if q["id"] in qc else None,
             "edition_label_review_id":dq.get(q["id"]),"raw_textual_disposition_preserved":r["disposition"],
             "legal_replay_eligible":False,"automatic_instrument_relabel":False}))
    require(len(links)==len({r["prior_v86_id"] for r in links})==1283 and sum(r["source_identity_quarantine_id"] is not None for r in links)==5,"quarantine exposure")
    statuses=Counter(r["classification"] for r in rows);exposure=Counter()
    for r in rows:exposure[r["classification"]]+=len(r["cue_ids"])
    require(sum(statuses.values())==668 and sum(exposure.values())==1283,"census conservation")
    c={"principal_folders_screened":668,"section1_records_available":sum(r["section1_path"] is not None for r in rows),
       "title_classifications":dict(statuses),"cue_exposure_by_title_classification":dict(exposure),
       "confirmed_source_namespace_mismatches":1,"principal_files_identity_quarantined":154,
       "identity_quarantined_cues":5,"identity_quarantined_raw_bindings":2,"published_edition_label_differences":3,
       "raw_cue_denominator_preserved":1283,"raw_textual_bound_cues_preserved":773,
       "raw_bound_cues_outside_this_specific_quarantine":771,"raw_unbound_preserved":510,
       "raw_lexical_only_preserved":339,"automatic_instrument_relabels":0,
       "automatic_current_law_selections":0,"confirmed_statutory_defects":0,"legal_replay_eligible":0}
    return c,rows,gate,differences,links
def lean(c):
    values=list(c["title_classifications"].values());q=list(c["cue_exposure_by_title_classification"].values())
    return "\n".join(["namespace InstrumentIdentityV145V146",
        "inductive IdentityState where | unverified | titleConcordant | namespaceMismatch deriving DecidableEq",
        "def mayUseNamespace (i : IdentityState) (verifiedIdentity : Bool) : Bool := (i == IdentityState.titleConcordant) && verifiedIdentity",
        "theorem no_mismatch_replay (b : Bool) : mayUseNamespace IdentityState.namespaceMismatch b = false := rfl",
        "theorem title_alone_not_verified : mayUseNamespace IdentityState.titleConcordant false = false := rfl",
        "theorem distinct_instruments : (90 : Nat) ≠ 611 := by decide",
        "def automaticRelabel (_ : IdentityState) : Bool := false",
        "theorem no_relabel (i : IdentityState) : automaticRelabel i = false := rfl",
        "def folderCounts : List Nat := ["+", ".join(map(str,values))+"]",
        "def cueCounts : List Nat := ["+", ".join(map(str,q))+"]",
        "theorem folder_conservation : folderCounts.foldl Nat.add 0 = 668 := by decide",
        "theorem cue_conservation : cueCounts.foldl Nat.add 0 = 1283 := by decide",
        "theorem quarantine_partition : (2 : Nat) + 3 = 5 := by decide",
        "theorem raw_binding_partition : (771 : Nat) + 2 = 773 := by decide",
        "theorem raw_inventory : (773 : Nat) + 510 = 1283 := by decide",
        "end InstrumentIdentityV145V146",""])
class Tests(unittest.TestCase):
    def test_self_title(self):
        ls=["# Section 1. Short title","","1. (1) This Act may be cited as the Child Act 2001.","","(2) This Act applies throughout Malaysia."]
        x=self_titles(ls);self.assertEqual(len(x),1);self.assertEqual(read(ls,x[0]["anchor"]),"Child Act 2001")
        self.assertEqual(classify("Juvenile Courts Act 1947",x[0]["literal"],"90","90"),"literal_title_disagreement_review")
    def test_exact_title(self):
        self.assertEqual(classify("Child Act 2001","Child Act 2001","611","611"),"literal_title_concordance")
        self.assertEqual(classify("Co-Operative Societies Act 1993","Co-operative Societies Act 1993","502","502"),"typographic_title_concordance")
        self.assertEqual(classify("Child Act 2001","Child Act 2001","90","611"),"metadata_number_disagrees_with_folder")
        self.assertEqual(classify("Child Act 2001","Child Act 2002","611","611"),"literal_title_disagreement_review")
    def test_no_citation_as_self_title(self):
        self.assertEqual(self_titles(["References to the Child Act 2001."]),[])
        self.assertEqual(self_titles(["1. A person who refers to the Child Act 2001."]),[])
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    names=("v86","v93","v136","v144")
    for k in names+("output","lean"):p.add_argument("--"+k,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.output,a.lean,*[getattr(a,k) for k in names])),"inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw={k:getattr(a,k).read_bytes() for k in names};d={k:json.loads(v) for k,v in raw.items()}
    for k,v in d.items():require(v["version"]=="v0."+k[1:] and v["corpus_revision"]==PIN and v["research_revision"]==rev,"revision "+k)
    for k in ("v86","v93"):require(d["v136"]["input_hashes"][k]==sha256(raw[k]) and d["v144"]["input_hashes"][k]==sha256(raw[k]),"input chain")
    c,rows,gate,diffs,links=run(src,d);proof=lean(c)
    report={"version":"v0.146","research_revision":rev,"corpus_revision":PIN,
        "input_hashes":{k:sha256(v) for k,v in raw.items()},"counts":c,"instrument_title_census":rows,
        "source_identity_quarantine":gate,"edition_label_differences":diffs,"cue_identity_links":links,
        "lean_sha256":sha256(proof.encode()),"limits":"Literal self-title scan, one manually source-verified namespace mismatch, three manually image-reviewed edition differences. Not a full legal identity or current-law certification; no source mutation, automatic relabel or legal defect promotion."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(proof)
    print(json.dumps({"counts":c,"report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
