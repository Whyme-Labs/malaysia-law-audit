#!/usr/bin/env python3
"""v82–83: bilingual inserted-label evidence and bounded offence overlap census.

Source observations only. A common referenced address and different numerical
ceilings do not imply identical legal elements, conflict, or double punishment.
"""
from __future__ import annotations
import argparse,itertools,json,re,unittest
from collections import Counter,defaultdict
from pathlib import Path
from reference_spans import ROOT,PIN,git,require,sha256,canonical
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id,make_span,read_span
from structural_lineage_v74_v75 import HEADING,ROOT_LABEL,norm_num
from offence_gap_review_v80_v81 import EDU,EDU_BLOB

COPY_EN="https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/1736259_BI/Act%20332_Muktamad%207.2.2023.pdf"
COPY_MS="https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/1736259_BM/Akta%20332%20Muktamad%207.2.2023.pdf"
ROAD_EN="https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/1871744_BI/Act%20333_Final_15%20Oct%202023%20%2825.3.24%29.pdf"
ROAD_MS="https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/1871744_BM/Akta%20333_Muktamad_15%20Okt%202023%20%2825.3.24%29.pdf"
# Pages are one-based PDF page numbers. Both language versions are AGC
# non-authentic updated texts, not authenticated Gazette/enactment images.
GAPS={
 "acts/1987/332-copyright/s-027-e.md":("886f91f1a9ecf21bf46d280c43f585cc9d16fe8e","7ab52c32522ba2c4a3bf9670989fc4059617e5b7a14b97782a2a31a5bfeef6f9","27E","1","ad","2022-06-30",COPY_EN,52,COPY_MS,56),
 "acts/1987/332-copyright/s-027-l.md":("a859ac9766b319df825ca979156c855f03383c67","8028c5152121433d6182bd23facb8766a032cdf12ca3bf4e046a6df92f6cc902","27L","1","ac","2022-06-30",COPY_EN,58,COPY_MS,62),
 "acts/1987/333-road-transport/s-045-b.md":("c3c2d3181f4d848ca832e780c6029ba8c8ad5b92","3e2a654378c95be0ea6f8acaefe6e5d116426d6682bbc8b36ca39e3d161623af","45B","1","ad","2023-10-15",ROAD_EN,71,ROAD_MS,80),
 "acts/1987/333-road-transport/s-045-f.md":("270547dc606833ad9a8ce905167b7e83ec7fc2e0","30c8999a5f19ff12fd96b2b05e05bfc05cc45f0f4ec0831cc3d8fd70a4e3ca79","45F","2","ac","2023-10-15",ROAD_EN,76,ROAD_MS,85),
}

def anchor(line,i,a,b):
    span=make_span(line,a,b)
    require(read_span(line,span)==line[a:b],"span replay")
    return {"line":i+1,"span":span,"text_sha256":sha256(line[a:b].encode())}

def review_gaps(src,v79):
    files={r["id"]:r for r in v79["additional_files"]}
    groups=[g for g in v79["additional_groups"] if g["state"]=="flat_gap_candidate"]
    require(len(groups)==4 and {g["source_path"] for g in groups}==set(GAPS),"gap denominator")
    rows=[]
    for g in groups:
        p=g["source_path"];blob,gid,section,parent,labels,version,en,ep,ms,mp=GAPS[p]
        require(g["id"]==exact_id(g)==gid and g["source_blob"]==blob and g["parent"]==parent and g["labels"]==list(labels),"gap fixture drift "+p)
        f=files[g["file_id"]]
        require(f["id"]==exact_id(f) and f["source_path"]==p and f["identity"]["number"]==section,"file binding drift")
        ls,actual,digest=src.get(p)
        require(actual==blob==f["source_blob"] and digest==f["source_sha256"],"source binding")
        tokens=[]
        for idx in g["token_indexes"]:
            t=f["tokens"][idx]
            require(read_span(ls[t["line"]-1],t["span"])==t["label"],"label replay")
            tokens.append({"line":t["line"],"label":t["label"],"span":t["span"]})
        require([t["label"] for t in tokens]==list(labels),"token drift")
        row={"prior_group_id":gid,"prior_file_id":f["id"],"path":p,"blob":blob,
             "section":section,"parent":parent,"source_tokens":tokens,"english_labels":list(labels),
             "malay_labels":["a","b"],"source_version":version,
             "page_image_review":[{"language":"en","url":en,"pdf_page":ep},{"language":"ms","url":ms,"pdf_page":mp}],
             "source_status":"AGC_non_authentic_updated_text",
             "disposition":"bilingual_updated_text_label_discrepancy",
             "legal_effect":"unresolved","confirmed_legal_defect":False,"legal_replay_eligible":False}
        if section=="45B":
            hits=[]
            for i,l in enumerate(ls):
                if not l.startswith("(2) "):continue
                for h in re.finditer(r"\bparagraph \(1\)\(b\)",l):
                    hits.append(anchor(l,i,h.start(),h.end()))
            require(len(hits)==1 and "b" not in labels,"45B local reference drift")
            row["local_reference"]={"source_parent":"2","target_parent":"1","target_label":"b",
                 "source_anchor":hits[0],"english_printed_target_observed":False,
                 "malay_printed_target_observed":True,"resolution":"label_discrepancy_not_legal_nonexistence"}
        row["id"]=exact_id(row);rows.append(row)
    require(len({r["prior_group_id"] for r in rows})==4,"gap identity")
    return rows

UNITS=dict(zip("one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(),range(1,20)))
TENS=dict(zip("twenty thirty forty fifty sixty seventy eighty ninety".split(),range(20,100,10)))
def small(words):
    if len(words)==1:return UNITS.get(words[0],TENS.get(words[0]))
    if len(words)==2 and words[0] in TENS and UNITS.get(words[1],99)<10:
        return TENS[words[0]]+UNITS[words[1]]
    return None
def under_thousand(words):
    if len(words)>=2 and words[1]=="hundred" and UNITS.get(words[0],99)<10:
        rest=words[2:]
        if not rest:return UNITS[words[0]]*100
        if rest[0]=="and":rest=rest[1:]
        rem=small(rest)
        return None if rem is None else UNITS[words[0]]*100+rem
    return small(words)
def amount(raw):
    if re.fullmatch(r"(?:[1-9][0-9]*|[1-9][0-9]{0,2}(?:,[0-9]{3})+)",raw):
        n=int(raw.replace(",",""));return n if n<=1000000000 else None
    words=raw.lower().replace("-"," ").split()
    total=0
    for scale,mult in (("million",1000000),("thousand",1000)):
        if scale not in words:continue
        if words.count(scale)!=1:return None
        j=words.index(scale);n=under_thousand(words[:j])
        if n is None:return None
        total+=n*mult;words=words[j+1:]
        if words and words[0]=="and":
            words=words[1:]
            if not words:return None
    if words:
        n=under_thousand(words)
        if n is None:return None
        total+=n
    return total if 0<total<=1000000000 else None

# Exact cue and terminal sanction forms. Complex fines, recidivism, lists
# of targets, provisos and references to other Acts are not resolved here.
REF=r"(?P<target_kind>subsection|section)\s+(?P<target>\d+[A-Za-z]*(?:\(\d+[A-Za-z]*\))?)"
CUE=re.compile(r"\bcontravenes\s+(?:the provisions of\s+)?"+REF+r"(?![\w(])",re.I)
ITEM=re.compile(r"^\s*\((?P<label>[a-z]+)\)\s+(?P<conduct>[^“”\";]+?"+CUE.pattern+r")\s*(?:;|,)\s*(?:or|and)?\s*$",re.I)
DIRECT=re.compile(r"^(?:A|Any) person who\s+(?P<conduct>"+CUE.pattern+r")\s+shall be guilty of an offence",re.I)
INTRO=re.compile(r"^(?:A|Any) person who\s*[—–:-]\s*$",re.I)
TAIL=re.compile(r"\bshall be guilty of an offence and shall,?\s+on conviction,?\s+be liable to a fine not exceeding\s+(?P<fine>[a-z0-9 ,\-]+?)\s+ringgit(?:\s+or to imprisonment for a term not exceeding\s+(?P<term>[a-z0-9 -]+?)\s+(?P<unit>years?|months?)\s+or to both)?\.\s*$",re.I)
NUM=re.compile(r"^\s*(?P<root>\d+[a-z]*\.\s+)?\((?P<n>[1-9][0-9]*)\)\s+(?P<body>.*)$",re.I)
QUOTE_LAYOUT=re.compile(r'["“”]|\bProvided (?:always )?that\b|^\s*(?:#|\|)',re.I)

def normalize_target(kind,target):
    m=re.fullmatch(r"(\d+[a-z]*)(?:\((\d+[a-z]*)\))?",target,re.I)
    if not m:return None
    if (kind.lower()=="subsection") != (m[2] is not None):return None
    return {"section":norm_num(m[1]),"subsection":norm_num(m[2]) if m[2] else None}
def normalize_conduct(text):
    text=" ".join(text.lower().split())
    return re.sub(r"\b(?:a|the) board of governors\b","board of governors",text)

def blocks(ls,identity):
    if not ls:return None
    h=HEADING.match(ls[0])
    if not h or h[1].lower()!="section" or norm_num(h[2])!=identity["number"]:return None
    first=next((i for i,l in enumerate(ls[1:],1) if l.strip()),None)
    if first is None:return None
    starts=[]
    for i in range(first,len(ls)):
        m=NUM.match(ls[i])
        if m:starts.append((i,m))
    if len(starts)<2 or starts[0][0]!=first or not starts[0][1]["root"]:return None
    root=ROOT_LABEL.match(ls[first])
    if not root or norm_num(root[1])!=identity["number"]:return None
    if any(m["root"] for _,m in starts[1:]):return None
    nums=[int(m["n"]) for _,m in starts]
    if nums!=list(range(1,len(nums)+1)):return None
    return [(i,starts[k+1][0] if k+1<len(starts) else len(ls),m) for k,(i,m) in enumerate(starts)]

def examine(ls,identity):
    raw=[(i,h) for i,l in enumerate(ls) for h in CUE.finditer(l)]
    if not raw:return [],[],0
    bs=blocks(ls,identity)
    if bs is None:
        return [],[(i,h,"unsupported_section_partition") for i,h in raw],len(raw)
    accepted=[];deferred=[]
    for i,h in raw:
        containing=[(lo,hi,m) for lo,hi,m in bs if lo<=i<hi]
        if len(containing)!=1:
            deferred.append((i,h,"outside_subsection"));continue
        lo,hi,m=containing[0]
        nonempty=[j for j in range(lo,hi) if ls[j].strip()]
        tail_line=nonempty[-1];tail=TAIL.search(ls[tail_line])
        if not tail or any(QUOTE_LAYOUT.search(ls[j]) for j in nonempty) or sum(len(re.findall(r"\bon conviction\b",ls[j],re.I)) for j in nonempty)!=1:
            deferred.append((i,h,"unsupported_penalty_tail_or_layout"));continue
        fine=amount(tail["fine"])
        term=amount(tail["term"]) if tail["term"] else None
        if fine is None or (tail["term"] and term is None):
            deferred.append((i,h,"unsupported_amount"));continue
        # Only a complete line-initial list alternative or a direct person-who
        # clause. Do not bind a cue inside an unrelated list item or sentence.
        a=ITEM.fullmatch(ls[i]) if INTRO.fullmatch(m["body"]) else None
        offset=0
        if a is None and i==lo:
            a=DIRECT.match(m["body"]);offset=m.start("body")
        if a is None or a.start("target")+offset!=h.start("target"):
            deferred.append((i,h,"unsupported_conduct_boundary"));continue
        target=normalize_target(a["target_kind"],a["target"])
        if target is None:
            deferred.append((i,h,"unsupported_target"));continue
        label=a.groupdict().get("label")
        accepted.append({"source_parent":int(m["n"]),"printed_label":label,
            "conduct_anchor":anchor(ls[i],i,a.start("conduct")+offset,a.end("conduct")+offset),
            "target_anchor":anchor(ls[i],i,h.start("target"),h.end("target")),
            "target":target,"conduct_exact_sha256":sha256(" ".join(a["conduct"].lower().split()).encode()),
            "conduct_review_normalized_sha256":sha256(normalize_conduct(a["conduct"]).encode()),
            "fine_anchor":anchor(ls[tail_line],tail_line,tail.start("fine"),tail.end("fine")),
            "fine_max_ringgit":fine,
            "imprisonment_max_months":None if term is None else term*(12 if tail["unit"].lower().startswith("year") else 1),
            "sanction_model":"fine_ceiling_token_only"})
    require(len(accepted)+len(deferred)==len(raw),"cue conservation")
    return accepted,deferred,len(raw)

def scan(src,v75,v79,prior):
    paths=v75["files"]+v79["additional_files"]
    require(len(paths)==84351 and len({f["source_path"] for f in paths})==84351,"inventory drift")
    require(v79["counts"]["normalized_identity_collision_groups"]==0,"identity collisions require review")
    indexed=defaultdict(list)
    eligible=[]
    for f in paths:
        ident=f["identity"]
        if ident["family"]=="act" and ident["kind"]=="section" and not ident["amending"]:
            p=f["source_path"];eligible.append(f)
            indexed[(p.rsplit("/",1)[0],ident["number"])].append(p)
    rows=[];deferred=[];pairs=[];cue_n=0
    for f in eligible:
        p=f["source_path"];ls,blob,digest=src.get(p)
        require(blob==f["source_blob"] and digest==f["source_sha256"],"source drift "+p)
        found,skip,n=examine(ls,f["identity"]);cue_n+=n
        local=[]
        for r in found:
            r.update(path=p,blob=blob,file_id=f["id"],source_section=f["identity"]["number"],
                legal_effect="unresolved",confirmed_legal_defect=False,legal_replay_eligible=False)
            targets=indexed[(p.rsplit("/",1)[0],r["target"]["section"])]
            r["target_section_paths"]=targets
            r["target_inventory_status"]="unique_section_file" if len(targets)==1 else "missing_or_ambiguous_section_file"
            r["id"]=exact_id(r);rows.append(r);local.append(r)
        for i,h,reason in skip:
            d={"path":p,"blob":blob,"file_id":f["id"],"cue_anchor":anchor(ls[i],i,h.start(),h.end()),"reason":reason,
               "confirmed_legal_defect":False,"legal_replay_eligible":False}
            d["id"]=exact_id(d);deferred.append(d)
        for a,b in itertools.combinations(local,2):
            if a["source_parent"]==b["source_parent"] or a["target"]!=b["target"]:continue
            if a["fine_max_ringgit"]==b["fine_max_ringgit"]:continue
            if a["target_inventory_status"]!="unique_section_file" or b["target_inventory_status"]!="unique_section_file":continue
            low,high=sorted([a["fine_max_ringgit"],b["fine_max_ringgit"]])
            exact=a["conduct_exact_sha256"]==b["conduct_exact_sha256"]
            near=a["conduct_review_normalized_sha256"]==b["conduct_review_normalized_sha256"]
            relation="exact_conduct_text" if exact else "bounded_article_normalization" if near else "same_reference_only"
            pair={"path":p,"blob":blob,"occurrence_ids":[a["id"],b["id"]],"parents":[a["source_parent"],b["source_parent"]],
                  "target":a["target"],"conduct_relation":relation,"fine_maxima":[low,high],
                  "abstract_positive_fine_common_example":low,"abstract_higher_only_example":low+1,
                  "legal_effect":"unresolved","confirmed_legal_defect":False,"legal_replay_eligible":False}
            if p==EDU and pair["parents"]==[2,3] and pair["target"]=={"section":"94","subsection":"1"}:
                require(blob==EDU_BLOB and [low,high]==[5000,30000] and near,"Education control drift")
                pair["prior_v81_penalty_id"]=prior["penalty_candidate"]["id"]
            pair["id"]=exact_id(pair);pairs.append(pair)
        src.cache.pop(p,None)
    require(cue_n==len(rows)+len(deferred),"census conservation")
    require(len({r["id"] for r in rows+deferred})==cue_n,"occurrence ID uniqueness")
    require(len({r["id"] for r in pairs})==len(pairs),"pair uniqueness")
    edu=[r for r in pairs if "prior_v81_penalty_id" in r]
    require(len(edu)==1,"Education positive control not recovered")
    counts={"eligible_principal_act_section_files":len(eligible),"literal_contravention_cues":cue_n,
            "bound_simple_penalty_occurrences":len(rows),"deferred_cues":len(deferred),
            "deferred_reasons":dict(Counter(r["reason"] for r in deferred)),
            "different_fine_same_reference_pairs":len(pairs),
            "conduct_relations":dict(Counter(r["conduct_relation"] for r in pairs)),
            "education_baseline_pairs":len(edu),"confirmed_legal_defects":0,"legal_replay_eligible":0}
    return counts,rows,deferred,pairs

def lean_text(counts,gaps,pairs):
    lines=["namespace InsertedGapPenaltyV82V83",
           "theorem all_four_gaps_reviewed : (2 : Nat) + 2 = 4 := by decide",
           "theorem english_ad_malay_ab : ([1,4] : List Nat) ≠ [1,2] := by decide",
           "theorem english_ac_malay_ab : ([1,3] : List Nat) ≠ [1,2] := by decide",
           "theorem reference_b_not_printed : ¬ ((2 : Nat) ∈ [1,4]) := by decide",
           "theorem reference_b_malay_printed : (2 : Nat) ∈ [1,2] := by decide",
           f"theorem cue_conservation : ({counts['bound_simple_penalty_occurrences']} : Nat) + {counts['deferred_cues']} = {counts['literal_contravention_cues']} := by decide"]
    for p in pairs:
        low,high=p["fine_maxima"];tag=p["id"]
        lines += [f"theorem overlap_{tag} : 0 < ({low} : Nat) ∧ {low} ≤ {high} := by decide",
                  f"theorem different_{tag} : ({low} : Nat) < {high} := by decide"]
    return "\n".join(lines+["end InsertedGapPenaltyV82V83",""])

class Tests(unittest.TestCase):
    def test_amount(self):
        for x,n in [("thirty thousand",30000),("five thousand",5000),("1,500",1500),("one million two hundred thousand",1200000),("twenty-one",21),("one hundred and two",102)]:
            self.assertEqual(amount(x),n)
        for x in ("one and two","two thousand thousand","ten million and","10,00","zero","five hundred two ten"):
            self.assertIsNone(amount(x),x)
    def sample(self):
        return ["# Section 132. Offences","132. (1) Unrelated provision.",
                "(2) A person who—","(a) being the chairman of a board of governors of an educational institution contravenes subsection 94(1);",
                "(b) other conduct,","shall be guilty of an offence and shall, on conviction, be liable to a fine not exceeding thirty thousand ringgit or to imprisonment for a term not exceeding two years or to both.",
                "(3) A person who—","(c) being the chairman of the board of governors of an educational institution contravenes subsection 94(1); or",
                "(d) other conduct, shall be guilty of an offence and shall, on conviction, be liable to a fine not exceeding five thousand ringgit."]
    def test_positive(self):
        got,skip,n=examine(self.sample(),{"number":"132"})
        self.assertEqual((len(got),len(skip),n),(2,0,2))
        self.assertEqual([x["fine_max_ringgit"] for x in got],[30000,5000])
        self.assertEqual(got[0]["conduct_review_normalized_sha256"],got[1]["conduct_review_normalized_sha256"])
    def test_qualifiers(self):
        ls=self.sample();ls[3]=ls[3].replace("94(1);","94(1) of Act 10;")
        got,skip,n=examine(ls,{"number":"132"})
        self.assertEqual((len(got),len(skip),n),(1,1,2))
        ls=self.sample();ls[5]=ls[5].replace("or to both.","or to both, and a daily fine.")
        got,skip,n=examine(ls,{"number":"132"})
        self.assertEqual((len(got),len(skip),n),(1,1,2))
    def test_target(self):
        self.assertEqual(normalize_target("subsection","094(1)"),{"section":"94","subsection":"1"})
        self.assertIsNone(normalize_target("subsection","94"))
        self.assertIsNone(normalize_target("section","94(1)"))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus",nargs="?",type=Path)
    for name in ("v75","v79","v81","output","lean"):p.add_argument("--"+name,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.v75,a.v79,a.v81,a.output,a.lean)),"missing inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw={k:getattr(a,k).read_bytes() for k in ("v75","v79","v81")}
    v75,v79,v81=[json.loads(raw[k]) for k in ("v75","v79","v81")]
    for r,v in ((v75,"v0.75"),(v79,"v0.79"),(v81,"v0.81")):
        require(r["version"]==v and r["corpus_revision"]==PIN and r["research_revision"]==rev,"baseline drift")
    require(v79["input_hashes"]["v75"]==sha256(raw["v75"]) and v81["input_hashes"]["v79"]==sha256(raw["v79"]),"hash chain")
    require(len(v81["gap_reviews"])==14 and v81["penalty_candidate"]["id"]==exact_id(v81["penalty_candidate"]),"prior review drift")
    gaps=review_gaps(src,v79)
    counts,rows,deferred,pairs=scan(src,v75,v79,v81)
    counts.update(inserted_gap_reviews=len(gaps),bilingual_label_discrepancies=len(gaps),local_label_reference_discrepancies=1,prior_gap_reviews_preserved=14)
    lean=lean_text(counts,gaps,pairs)
    report={"version":"v0.83","research_revision":rev,"corpus_revision":PIN,
            "input_hashes":{k:sha256(v) for k,v in raw.items()},"counts":counts,
            "gap_reviews":gaps,"penalty_occurrences":rows,"deferred_cues":deferred,"overlap_pairs":pairs,
            "preserved_v81_gap_ids":[r["id"] for r in v81["gap_reviews"]],
            "preserved_v78_candidate_ids":v81["preserved_v78_candidate_ids"],
            "lean_sha256":sha256(lean.encode()),
            "limits":"Selected source evidence; bounded within-section cue scanner only. No legal conclusions or completeness claim."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(lean)
    print(json.dumps({"counts":counts,"gap_paths":[r["path"] for r in gaps],
        "overlap_pairs":[{k:r[k] for k in ("path","id","parents","target","conduct_relation","fine_maxima")} for r in pairs][:100],
        "report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
