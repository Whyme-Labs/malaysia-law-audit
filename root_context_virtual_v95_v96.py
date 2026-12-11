#!/usr/bin/env python3
"""v95–96: contextual marker replay and source-qualified virtual address slices.

Do not infer legal targets from lexical markers. Text-index corroboration
is distinct from inspection of original page images. Preserve all prior IDs.
"""
from __future__ import annotations
import argparse,json,re,unittest
from collections import Counter,defaultdict
from pathlib import Path
from reference_spans import ROOT,PIN,canonical,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id
from gap_penalty_replay_v84_v85 import restored,normal_address
from direct_offence_coverage_v86 import make_anchor,span_parts
from embedded_address_actors_v92_v93 import EMP,readme_index,parse_sentence
from virtual_sections_act246_v94 import joined

AMEND=re.compile(r"\b(?:is|are)\s+(?:hereby\s+)?(?:amended|modified)\s+by\s+(?:inserting|substituting|replacing|adding)\b",re.I)
SCHEDULE=re.compile(r"(?:^|\.\s+)(?P<title>(?:(?:FIRST|SECOND|THIRD|FOURTH|FIFTH|SIXTH|SEVENTH|EIGHTH|NINTH|TENTH|ELEVENTH|TWELFTH|THIRTEENTH)\s+)?SCHEDULE)\s*$",re.I)
SCHED_REF=re.compile(r"^\s*\[\s*(?:Subsection|Section|Paragraph|Article)\s+[^\]]+\]\s*$",re.I)
ROOT_MARK=re.compile(r"^\s*(?P<section>\d+[A-Za-z]*)\.\s+(?P<body>\S.*)$")
DELETED=re.compile(r"\(\s*(?:Deleted|Repealed|Omitted)\b",re.I)

LLP="acts/2012/743-limited-liability-partnerships/"
HOUSING="acts/1966/118-housing-development-control-and-licensing/"
CO="acts/2016/777-companies/"
LLP_URL="https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/1738976_BI/010822_Act%20743_final.pdf"
H_URL="https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/16299_BI/Act%20118%20Muktamad.pdf"
C_URL="https://www.ssm.com.my/Pages/Legal_Framework/Document/Companies%20Act%202016_as%20at%2031%20January%202025.pdf"
A1605_URL="https://www.ssm.com.my/Pages/Legal_Framework/Document/Companies%20%28Amendment%29%20Act%202019.pdf"
# Each record pins the *entire* file. The selected editions were checked
# using official indexed text. The page-image fetches failed.
FIXTURES={
 LLP+"s-027.md":{
  "blob":"a8b4990b0875ff462f4a4560b4c9199d58b6453f","readme":"2177447687981480d28100264949ec6bf66caaf0",
  "edition":"2022-08-01","source":[{"url":LLP_URL,"pdf_pages":[4,28,29,30],"kind":"official_indexed_text"}],
  "sections":[("27",1,3,"Compliance officer"),("28",33,35,"Disqualification to act as a compliance officer")]},
 LLP+"s-071.md":{
  "blob":"803ff66756ccd3b3dd5ffaa1363c26a0c5b1dcc6","readme":"2177447687981480d28100264949ec6bf66caaf0",
  "edition":"2022-08-01","source":[{"url":LLP_URL,"pdf_pages":[6,54,55,56],"kind":"official_indexed_text"}],
  "sections":[("71",1,3,"Rectification of registers"),("72",39,41,"Relodging of lost registered documents")]},
 CO+"s-580.md":{
  "blob":"57f5a62bb0675bf6be35681804611cdf23189713","readme":"271477d31eea17247b3fd0876d9c2324e05af67f",
  "edition":"2025-01-31","source":[{"url":C_URL,"pdf_pages":[33],"kind":"official_indexed_arrangement"},
    {"url":A1605_URL,"pdf_pages":[7],"kind":"official_indexed_insertion_text_2019"},
    {"url":"https://mylaw.my/legislation/companies-act-2016/section-580a","kind":"secondary_same_date_body_text"}],
  "sections":[("580",1,3,"As to rights of witnesses to legal representation"),("580A",5,7,"Security for costs")]},
 HOUSING+"s-016-z.md":{
  "blob":"c29ba67426003133673672e2de51ce0d49dfe363","readme":"65ee9efc17f2698758242b9655bf08295a2e5690",
  "edition":"2016-03-02","source":[{"url":H_URL,"pdf_pages":[5,6,47,48,49,50],"kind":"official_indexed_text"}],
  "sections":[("16Z",1,3,"Reference to a Judge of the High Court on a question of law"),
    ("16AA",15,17,"Reasons for decision"),("16AB",19,21,"Orders and settlement to be recorded in writing"),
    ("16AC",27,29,"Decisions of Tribunal to be final"),("16AD",37,39,"Criminal penalty for failure to comply"),
    ("16AE",43,45,"Procedure where no provision is made"),("16AF",47,49,"Want of form"),
    ("16AG",51,53,"Disposal of documents, etc."),("16AH",55,57,"Act or omission done in good faith"),
    ("16AI",67,69,"Regulations in respect of the Tribunal")]},
}

def previous_nonblank(ls,i):
    return next((n for n in range(i-1,-1,-1) if ls[n].strip()),None)

def root_context(ls,f,m):
    # These are context clues only, not a proof of the quoted text's legal
    # address or scope. The first-root command has precedence.
    initial=f["initial_root_line"]-1;line=m["line"]-1
    a=AMEND.search(ls[initial])
    amendment=make_anchor(ls,initial,*a.span()) if a else None
    schedules=[]
    for i in range(initial,line):
        h=SCHEDULE.search(ls[i])
        if h:
            j=next((k for k in range(i+1,min(i+5,line+1)) if ls[k].strip()),None)
            if j is not None and SCHED_REF.fullmatch(ls[j]):
                schedules.append({"heading":make_anchor(ls,i,*h.span("title")),"bracket_reference":make_anchor(ls,j,0,len(ls[j]))})
    same=m["section"]==f["file_section"]
    deleted=DELETED.search(ls[initial]) if same else None
    if same:state="same_address_restart"
    elif amendment:state="explicit_amendment_command_context"
    elif schedules:state="schedule_heading_and_reference_context"
    else:state="unqualified_marker_dedicated_path" if m["dedicated_paths"] else "unqualified_marker_no_dedicated_path"
    return {"context":state,"amendment_command":amendment,"schedule_context":schedules[-1] if schedules else None,
            "initial_deletion_marker":make_anchor(ls,initial,*deleted.span()) if deleted else None}

def replay_markers(src,v93):
    roots=v93["file_root_inventory"]
    require(len(roots)==len({f["id"] for f in roots})==31457,"file denominator")
    index=defaultdict(list);bypath={f["source_path"]:f for f in roots}
    for f in roots:index[(f["source_path"].rsplit("/",1)[0],f["file_section"])].append(f["source_path"])
    rows=[];missing=defaultdict(list);readmes={};states=Counter();oldcounts=Counter()
    for f in roots:
        if not f["additional_markers"]:continue
        require(f["id"]==exact_id(f),"root record drift")
        p=f["source_path"];folder=p.rsplit("/",1)[0]
        ls,blob,digest=src.get(p)
        require(blob==f["source_blob"] and digest==f["source_sha256"],"root source drift")
        actual=readme_index(src,folder,readmes)
        for ordinal,m in enumerate(f["additional_markers"]):
            require(normal_address(restored(ls,m["anchor"]))==m["section"],"marker span drift")
            paths=index.get((folder,m["section"]),[])
            require(sorted(paths)==sorted(m["dedicated_paths"]),"dedicated inventory drift")
            require(m["readme_entries"]==(actual["entries"].get(m["section"],[]) if actual else None),"README inventory drift")
            context=root_context(ls,f,m)
            row={"prior_root_record_id":f["id"],"marker_ordinal":ordinal,"source_path":p,"source_blob":blob,
                 "file_section":f["file_section"],"marker_section":m["section"],"marker_anchor":m["anchor"],
                 "prior_disposition":m["disposition"],"dedicated_paths":paths,"readme_entries":m["readme_entries"],
                 **context,"legal_replay_eligible":False}
            if p==EMP and m["section"] in ("13C","13D"):
                row["source_qualification"]="v94_page_image_reviewed"
            if p in FIXTURES and m["section"] in [s[0] for s in FIXTURES[p]["sections"][1:]]:
                row["source_qualification"]="official_indexed_text_corroborated"
            row["id"]=exact_id(row);rows.append(row)
            states[row["context"]]+=1;oldcounts[m["disposition"]]+=1
            if m["disposition"]=="different_address_no_dedicated_file_observed":missing[(folder,m["section"])].append(row)
        src.cache.pop(p,None)
    require(len(rows)==len({r["id"] for r in rows})==414,"marker denominator")
    require(oldcounts=={"different_address_dedicated_file_observed":218,"different_address_no_dedicated_file_observed":190,"same_address_restart_candidate":6},"prior marker dispositions")
    require(len(missing)==189 and sum(map(len,missing.values()))==190,"missing address denominator")
    def fixture(path,number,context):
        got=[r for r in rows if r["source_path"]==path and r["marker_section"]==number]
        require(len(got)==1 and got[0]["context"]==context,"context control "+path)
    fixture("acts/1981/241-finance/s-005.md","6B","explicit_amendment_command_context")
    fixture("acts/1983/283-drug-dependants-treatment-and-rehabilitation/s-031.md","38A","explicit_amendment_command_context")
    fixture("acts/2020/829-temporary-measures-for-reducing-the-impact-of-coronavirus-di/s-026.md","24V","explicit_amendment_command_context")
    fixture("acts/1965/141-federal-agricultural-marketing-authority/s-029.md","4A","schedule_heading_and_reference_context")
    fixture("acts/2018/807-service-tax/s-056-a.md","56A","same_address_restart")
    return rows,missing,index,readmes,{"context_counts":dict(states),"prior_marker_counts":dict(oldcounts),
            "marker_occurrences_replayed":414,"missing_path_marker_addresses":189,
            "missing_path_marker_contexts":dict(Counter(r["context"] for g in missing.values() for r in g))}

def join_references(src,spans,context,missing):
    old=spans["occurrences"];ctx={r["occurrence_id"]:r for r in context["results"]}
    require(len(old)==len(ctx)==459 and {r["occurrence_id"] for r in old}==set(ctx),"reference inventory")
    rows=[]
    for r in old:
        k=(r["instrument"],r["target"])
        if k not in missing:continue
        p=r["source"];ls,blob,digest=src.get(p)
        require(blob==r["source_blob"] and digest==r["source_sha256"],"reference source drift")
        a,b=r["token_span_codepoints"];n=r["line"]
        require(ls[n-1][a:b].upper()==r["target"],"reference token drift")
        anchor=make_anchor(ls,n-1,a,b)
        require(anchor["span"]["utf8_bytes"]==r["token_span_utf8_bytes"],"reference byte span drift")
        require(sha256(canonical([PIN,p,blob,n,a,b]))==r["occurrence_id"],"reference ID drift")
        q=ctx[r["occurrence_id"]]
        require(q["source"]==p and q["target"]==r["target"] and q["source_blob"]==blob,"context lineage drift")
        row={"prior_occurrence_id":r["occurrence_id"],"source_path":p,"source_blob":blob,"target":r["target"],
             "source_anchor":anchor,"prior_kind":r["kind"],"prior_context_disposition":q["automatic"],
             "prior_queue":q["queue"],"marker_ids":[m["id"] for m in missing[k]],
             "marker_contexts":sorted({m["context"] for m in missing[k]}),
             "disposition":"same_folder_address_join_review_only","legal_replay_eligible":False}
        row["id"]=exact_id(row);rows.append(row);src.cache.pop(p,None)
    require(len(rows)==len({r["prior_occurrence_id"] for r in rows})==81,"independent reference join control")
    return rows

def slice_file(ls,path,fixture,index,readme):
    section_defs=fixture["sections"];folder=path.rsplit("/",1)[0]
    head_parts=[]
    for i,(section,heading_line,body_line,title) in enumerate(section_defs):
        text=ls[heading_line-1]
        if i==0:
            require(text=="# Section "+section+". "+title,"initial heading drift")
            a=0
        else:
            require(text==title or text.endswith(". "+title),"embedded heading drift "+section)
            a=len(text)-len(title)
            require(not index.get((folder,section)) and not readme["entries"].get(section),"dedicated address unexpectedly present")
        h=ROOT_MARK.fullmatch(ls[body_line-1])
        require(h is not None and normal_address(h["section"])==section,"body root drift "+section)
        require(previous_nonblank(ls,body_line-1)==heading_line-1,"heading not adjacent")
        head_parts.append(make_anchor(ls,heading_line-1,a,len(text)))
    rows=[];occupied=Counter()
    for i,(section,heading_line,body_line,title) in enumerate(section_defs):
        stop=len(ls)+1 if i+1==len(section_defs) else section_defs[i+1][1]
        parts=[]
        for n in range(body_line, min(stop,len(ls)+1)):
            if ls[n-1].strip():parts.append(make_anchor(ls,n-1,0,len(ls[n-1])))
        if i+1<len(section_defs):
            h=head_parts[i+1];a=h["span"]["codepoints"][0]
            if a>0:
                n=h["line"];end=len(ls[n-1][:a].rstrip())
                if end>0:parts.append(make_anchor(ls,n-1,0,end))
        for part in [head_parts[i]]+parts:
            restored(ls,part);a,b=part["span"]["codepoints"]
            for x in range(a,b):occupied[(part["line"],x)]+=1
        parent_labels=[]
        for part in parts:
            text=restored(ls,part)
            h=re.match(r"^(?:\d+[A-Za-z]*\.\s+)?\((\d+[A-Za-z]*)\)\s+",text)
            if h:parent_labels.append(normal_address(h[1]))
        row={"source_path":path,"source_blob":fixture["blob"],"section":section,
             "heading_anchor":head_parts[i],"body_parts":parts,"observed_parent_labels":parent_labels,
             "source_edition":fixture["edition"],"source_review":fixture["source"],
             "source_qualification":"indexed_text_corrob_no_page_images",
             "address_kind":"original_file_address" if i==0 else "embedded_address_no_dedicated_path",
             "legal_effect":"unresolved","legal_replay_eligible":False}
        row["id"]=exact_id(row);rows.append(row)
    wanted={(n+1,i) for n,l in enumerate(ls) for i,c in enumerate(l) if not c.isspace()}
    require(wanted<=set(occupied) and all(v==1 for v in occupied.values()),"nonwhitespace slice conservation "+path)
    return rows,len(wanted)

def virtual_overlay(src,v86,v93,v94,markers,index,readmes):
    rows=[];characters=0;seen=set()
    for path,f in FIXTURES.items():
        ls,blob,_=src.get(path);require(blob==f["blob"],"fixture pin")
        rd=readme_index(src,path.rsplit("/",1)[0],readmes)
        require(rd and rd["blob"]==f["readme"],"fixture README pin")
        result,n=slice_file(ls,path,f,index,rd);characters+=n
        roots=[m for m in markers if m["source_path"]==path]
        expected=[(s[0],s[2]) for s in f["sections"][1:]]
        known={(m["marker_section"],m["marker_anchor"]["line"]):m["id"] for m in roots}
        for r,(section,heading,body,title) in zip(result,f["sections"]):
            if r["address_kind"]=="embedded_address_no_dedicated_path":
                r["prior_marker_id"]=known.get((section,body))
                if not r["prior_marker_id"]:
                    require(not r["observed_parent_labels"],"missed numbered parent marker "+section)
                seen.add((path,section))
            r["id"]=exact_id(r);rows.append(r)
        require(set(known)<=set(expected),"unaccounted fixture marker")
        src.cache.pop(path,None)
    require(len(rows)==16 and len(seen)==12,"fixture address denominator")
    embedded=[r for r in rows if r["address_kind"]=="embedded_address_no_dedicated_path"]
    require(sum(r["prior_marker_id"] is None for r in embedded)==5,"standalone-section control")
    # Recover s28(2) as a source-local interpretation only. It is NOT
    # added to the bound population because the page-image review failed.
    p=LLP+"s-027.md";ls,blob,_=src.get(p)
    r=next(r for r in rows if r["source_path"]==p and r["section"]=="28")
    candidates=[q for q in v86["cue_ledger"] if q["path"]==p]
    require(len(candidates)==1 and candidates[0]["cue_anchor"]["line"]==41,"LLP cue inventory")
    cue=candidates[0];old=next(q for q in v93["cue_recovery_overlay"] if q["prior_v86_id"]==cue["id"])
    require(cue["id"]==exact_id(cue) and old["id"]==exact_id(old) and old["disposition"]=="root_scope_quarantined","LLP quarantine lineage")
    h=re.match(r"^\(2\)\s+",ls[40]);require(h is not None,"LLP parent anchor")
    text,segments=joined([(40,h.end(),ls[40][h.end():])])
    d=parse_sentence(text,"28");require(d is not None,"LLP sentence grammar")
    target=d["targets"][0]["target"];b=d["base_sanction"]
    require(target=={"section":"28","subsection":"1"} and r["observed_parent_labels"]==["1","2"],"LLP virtual target")
    require((b["fine_upper_ringgit"],b["imprisonment_max_months"])==(250000,36),"LLP amount drift")
    require(span_parts(ls,segments,*d["cue_range"])==[cue["target_anchor"]],"LLP target span drift")
    observation={"prior_v86_id":cue["id"],"prior_v93_id":old["id"],"virtual_section_id":r["id"],"source_blob":blob,
        "source_address":{"section":"28","subsection":"2"},"target":target,"old_file_scope_target":cue["target"],
        "fine_upper_ringgit":250000,"imprisonment_max_months":36,"sanction_form":b["literal_form"],
        "source_parts":span_parts(ls,segments,0,len(text)),
        "amount_parts":{k:span_parts(ls,segments,*v) for k,v in b["amount_ranges"].items()},
        "source_qualification":"official_indexed_text_only","disposition":"quarantine_retained_pending_page_image_review",
        "legal_replay_eligible":False}
    observation["id"]=exact_id(observation)
    require(v94["counts"]["prior_quarantined_cues_recovered"]==3 and v94["counts"]["source_reviewed_virtual_sections"]==3,"v94 baseline drift")
    return rows,observation,{"indexed_text_virtual_sections":len(rows),"embedded_addresses_corroborated":len(embedded),
        "additional_standalone_addresses":sum(r["prior_marker_id"] is None for r in embedded),
        "nonwhitespace_characters_preserved":characters,"indexed_text_penalty_scope_leads":1,
        "prior_image_reviewed_virtual_addresses_preserved":2,"bound_cues_unchanged":435}

def lean_text(counts,virtual):
    lines=["namespace RootContextVirtualV95V96",
           "structure Address where", "  sourceFile : String", "  sectionNumber : String", "  deriving DecidableEq",
           "def addresses : List Address := ["]
    for i,r in enumerate(virtual):
        lines.append("  ⟨"+json.dumps(r["source_path"])+", "+json.dumps(r["section"])+"⟩"+("," if i+1<len(virtual) else ""))
    lines+=["]","theorem addresses_distinct : addresses.Nodup := by unfold addresses; decide",
            "theorem address_count : addresses.length = 16 := by rfl",
            "theorem distinct_marker_inventory : (218 : Nat) + 190 + 6 = 414 := by decide",
            "theorem standalone_recovery : (7 : Nat) + 5 = 12 := by decide",
            "theorem reference_join_conservation : (81 : Nat) + 378 = 459 := by decide",
            "theorem cue_denominator_preserved : (435 : Nat) + 848 = 1283 := by decide",
            "end RootContextVirtualV95V96",""]
    return "\n".join(lines)

class Tests(unittest.TestCase):
    def test_context(self):
        f={"initial_root_line":2,"file_section":"29"}
        m={"line":4,"section":"4A","dedicated_paths":[]}
        ls=["# Section 29. Saving","29. No proceedings. First Schedule","[Subsection 2(2)]","4A. (1) Text."]
        self.assertEqual(root_context(ls,f,m)["context"],"schedule_heading_and_reference_context")
        ls=["# Section 29. Insertion","29. The principal Act is amended by inserting a new section:","New section","4A. (1) Text."]
        self.assertEqual(root_context(ls,f,m)["context"],"explicit_amendment_command_context")
        ls=["# Section 29. Text","29. Any reference in the First Schedule.","Something else","4A. (1) Text."]
        self.assertEqual(root_context(ls,f,m)["context"],"unqualified_marker_no_dedicated_path")
    def test_slice(self):
        ls=["# Section 1. A","","1. Text. Second heading","","2. (1) Other.","(2) More."]
        f={"sections":[("1",1,3,"A"),("2",3,5,"Second heading")],"blob":"x","edition":"test","source":[]}
        rows,n=slice_file(ls,"acts/test/s-001.md",f,{},{"entries":{}})
        self.assertEqual([restored(ls,p) for p in rows[0]["body_parts"]],["1. Text."])
        self.assertEqual(rows[1]["observed_parent_labels"],["1","2"])
        self.assertEqual(n,sum(not c.isspace() for l in ls for c in l))
    def test_collision(self):
        ls=["# Section 1. A","1. Text.","B","2. Other."]
        f={"sections":[("1",1,2,"A"),("2",3,4,"B")],"blob":"x","edition":"test","source":[]}
        with self.assertRaises(ValueError):slice_file(ls,"acts/test/s-001.md",f,{("acts/test","2"):["existing"]},{"entries":{}})

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    for n in ("spans","context","v86","v93","v94","output","lean"):p.add_argument("--"+n,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.spans,a.context,a.v86,a.v93,a.v94,a.output,a.lean)),"missing inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw={k:getattr(a,k).read_bytes() for k in ("spans","context","v86","v93","v94")}
    docs={k:json.loads(v) for k,v in raw.items()}
    for k,d in docs.items():
        require(d["corpus_revision"]==PIN and d["research_revision"]==rev,"baseline drift "+k)
    require(docs["context"]["span_report_sha256"]==sha256(raw["spans"]),"reference input hash drift")
    require(docs["v93"]["input_hashes"]["v86"]==sha256(raw["v86"]) and docs["v94"]["input_hashes"]["v93"]==sha256(raw["v93"]),"overlay hash drift")
    markers,missing,index,readmes,counts=replay_markers(src,docs["v93"])
    joins=join_references(src,docs["spans"],docs["context"],missing)
    virtual,penalty,more=virtual_overlay(src,docs["v86"],docs["v93"],docs["v94"],markers,index,readmes)
    counts.update(more,reference_join_candidates=len(joins),reference_original_occurrences_preserved=459,confirmed_legal_defects=0,legal_replay_eligible=0)
    lean=lean_text(counts,virtual)
    report={"version":"v0.96","research_revision":rev,"corpus_revision":PIN,
        "input_hashes":{k:sha256(v) for k,v in raw.items()},"counts":counts,"marker_context_overlay":markers,
        "reference_join_overlay":joins,"indexed_text_virtual_sections":virtual,"penalty_scope_lead":penalty,
        "preserved_v94_section_ids":[r["id"] for r in docs["v94"]["virtual_sections"]],
        "lean_sha256":sha256(lean.encode()),
        "limits":"Context clues and selected indexed-text corroboration only. No image review claimed for new virtual sections. No automatic target or penalty promotion. Existing bound cue count unchanged."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(lean)
    print(json.dumps({"counts":counts,"virtual_addresses":[{"path":r["source_path"],"section":r["section"],"prior_marker_id":r.get("prior_marker_id")} for r in virtual if r["address_kind"]=="embedded_address_no_dedicated_path"],
        "joined_context_counts":dict(Counter(x for r in joins for x in r["marker_contexts"])),
        "penalty_scope_lead":{"source":penalty["source_address"],"target":penalty["target"],"disposition":penalty["disposition"]},
        "report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
