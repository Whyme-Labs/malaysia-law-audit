#!/usr/bin/env python3
"""Literal amendment address screening and source-bound discrepancy certificates.
No automatic repair or legal-validity inference; manual external evidence remains manual."""
from __future__ import annotations
import argparse
import json
import re
import unittest
from collections import Counter
from pathlib import Path
from reference_spans import ROOT, PIN, git, require, sha256, canonical
from reference_context_v30 import Sources, target_index
from amendment_audit import parse_file
from commencement_v32 import parse_chapter, partition_check

FOLDER=re.compile(r"^(?:a\d+-|\d+-finance(?:-|$))",re.I)
ID=r"\d+[a-z]*"
HEAD=re.compile(r"^#\s+Section\s+(?P<amending>"+ID+r")\.\s+(?P<kind>Amendment|Deletion|Substitution) of section\s+(?P<target>"+ID+r")\s*$",re.I)
BODY_HEAD=re.compile(r"^(?P<amending>"+ID+r")\.\s+",re.I)
DIRECT=re.compile(r"^(?P<form>Section|Subsection)\s+(?P<target>"+ID+r")(?P<sub>\([a-z0-9]+\))?\s+of the principal Act\s+is amended\b",re.I)
PASSIVE=re.compile(r"^The principal Act\s+is amended\s+in section\s+(?P<target>"+ID+r")(?=\s|[—–:.,;]|$)",re.I)
DELETE=re.compile(r"^The principal Act\s+is amended\s+by deleting section\s+(?P<target>"+ID+r")\s*\.\s*$",re.I)
SUBSTITUTE=re.compile(r"^The principal Act\s+is amended\s+by substituting for section\s+(?P<target>"+ID+r")\s+the following section\s*:\s*$",re.I)
NAMED=re.compile(r"^The\s+[^“”\n]+?\s+\[Act\s+\d+\],\s+which\s+is referred to as the [“\"]principal Act[”\"]\s+in this (?:Act|Chapter),\s+is amended\s+in section\s+(?P<target>"+ID+r")(?=\s|[—–:.,;]|$)",re.I)
LIST_PREFIX=re.compile(r"^\s*[“\"]licensed premises[”\"]\s+includes\b.*?\bunder sections\s+([0-9A-Z, ]+?)\s+and\s+("+ID+r")\s+of this Act\b",re.I)
PINS={
"acts/1976/176-excise/s-002.md":"90e4dbc4bdf13982edfa884804daab5d59b7cd6a",
"acts/1976/176-excise/s-024.md":"1725c02e742c14d4af1b5edf27d93eac06094f40",
"acts/1976/176-excise/README.md":"749cc18f66982b22eb707270ebbacadce83b0916",
"acts/2019/a1594-excise-amendment/s-025.md":"cf63439724f9adfcffc8916a1e95ca27a747c2f6",
"acts/2019/a1594-excise-amendment/s-080.md":"59c64a502c961fc4a378afd9b23cafc11cd4510a",
"acts/2019/a1594-excise-amendment/s-074.md":"13e63d7462f70666572c36fba64df333864908d9",
"acts/1976/176-excise/s-091-de.md":"9e80391ec9e4b9b32994ae49671dff25fb124b94",
"acts/1983/293-finance/s-003.md":"d654b9effc2e4c329e711dc413fb0b44c032ff24",
}

def canonical_id(x):
    m=re.fullmatch(r"(\d+)([a-z]*)",x,re.I)
    require(m is not None,"invalid section ID")
    return str(int(m[1]))+m[2].upper()

def token_span(line,m,group,offset=0):
    start,end=m.span(group)
    start+=offset;end+=offset
    return {"span_codepoints":[start,end],"span_utf8_bytes":[len(line[:start].encode()),len(line[:end].encode())],
            "identifier":canonical_id(line[start:end])}

def screen(path,lines):
    """First-body direct address only. Do not confuse insertion anchors or
    embedded references with an amendment destination."""
    if not lines:return None
    h=HEAD.fullmatch(lines[0])
    if not h:return None
    heading_id=canonical_id(h["target"])
    result={"heading_target":heading_id,"heading_line":1,
            "heading_span":token_span(lines[0],h,"target"),"heading_kind":h["kind"].lower()}
    expected=parse_file(path.rsplit("/",1)[-1])
    if expected!=canonical_id(h["amending"]):
        return {**result,"status":"heading_filename_mismatch"}
    n=next((i for i,l in enumerate(lines[1:],2) if l.strip()),None)
    if n is None:return {**result,"status":"body_missing"}
    line=lines[n-1]; b=BODY_HEAD.match(line)
    if not b or canonical_id(b["amending"])!=expected:
        return {**result,"status":"body_section_number_unconfirmed","body_line":n}
    tail=line[b.end():]
    patterns={"amendment":[("direct",DIRECT),("passive",PASSIVE),("named_declaration",NAMED),
                           ("substitution",SUBSTITUTE)],
              "deletion":[("deletion",DELETE)],"substitution":[("substitution",SUBSTITUTE),
                                                             ("direct",DIRECT)]}
    found=None
    for form,p in patterns[result["heading_kind"]]:
        m=p.match(tail)
        if not m:continue
        if form=="direct":
            # Require section/subsection syntax to agree.
            if (m["form"].casefold()=="subsection")!=bool(m["sub"]):continue
        found=(form,m);break
    if not found:return {**result,"status":"direct_body_target_unresolved","body_line":n}
    form,m=found
    body=token_span(line,m,"target",b.end())
    return {**result,"status":"address_match" if body["identifier"]==heading_id else "address_mismatch_review",
            "body_target":body["identifier"],"body_line":n,"body_span":body,"body_form":form}

def verify_span(lines,line,span):
    require(type(line) is int and 1<=line<=len(lines),"invalid span line")
    s=lines[line-1];a,b=span["span_codepoints"];x,y=span["span_utf8_bytes"]
    require(all(type(i) is int for i in (a,b,x,y)) and
            0<=a<b<=len(s) and 0<=x<y<=len(s.encode()),"invalid span bounds")
    # Equal strings at distinct coordinates do not prove occurrence identity.
    require((x,y)==(len(s[:a].encode()),len(s[:b].encode())),"span coordinate mismatch")
    require(s[a:b].encode()==s.encode()[x:y],"span byte mismatch")
    require(canonical_id(s[a:b])==span["identifier"],"span identity mismatch")

def verify_capture_role(lines,line,span,match,group,offset=0):
    verify_span(lines,line,span)
    a,b=match.span(group)
    require(span["span_codepoints"]==[a+offset,b+offset],"span capture role mismatch")

def verify_screen_spans(lines,row,*,path=None):
    # Bind metadata to the original capture positions, independently of
    # token_span, not another occurrence of an equal identifier. Derive
    # status, first applicable body capture and field inventory independently
    # of the supplied row, including refusal states.
    require(bool(lines) and type(row["heading_line"]) is int and row["heading_line"]==1,"heading line role mismatch")
    h=HEAD.fullmatch(lines[0])
    require(h is not None and row["heading_kind"]==h["kind"].lower() and
            row["heading_target"]==row["heading_span"]["identifier"],"heading role mismatch")
    verify_capture_role(lines,1,row["heading_span"],h,"target")
    amending=canonical_id(h["amending"])
    expected=amending if path is None else parse_file(path.rsplit("/",1)[-1])
    # The optional path preserves direct span-only fixture callers; scan
    # always supplies the real source path for filename/screen status binding.
    n=None; found=None
    if expected!=amending:
        status="heading_filename_mismatch"
    else:
        n=next((i for i,l in enumerate(lines[1:],2) if l.strip()),None)
        if n is None:
            status="body_missing"
        else:
            line=lines[n-1];b=BODY_HEAD.match(line)
            if not b or canonical_id(b["amending"])!=expected:
                status="body_section_number_unconfirmed"
            else:
                status="direct_body_target_unresolved"
                # Preserve the declared role precedence, independent of row["body_form"].
                patterns={
                    "amendment":(("direct",DIRECT),("passive",PASSIVE),("named_declaration",NAMED),
                                 ("substitution",SUBSTITUTE)),
                    "deletion":(("deletion",DELETE),),
                    "substitution":(("substitution",SUBSTITUTE),("direct",DIRECT)),
                }
                for form,pattern in patterns[h["kind"].lower()]:
                    m=pattern.match(line[b.end():])
                    if not m:continue
                    if form=="direct" and (m["form"].casefold()=="subsection")!=bool(m["sub"]):continue
                    found=(form,m)
                    target=canonical_id(m["target"])
                    status="address_match" if target==canonical_id(h["target"]) else "address_mismatch_review"
                    break
    resolved=row["status"] in {"address_match","address_mismatch_review"}
    require(("body_span" in row)==resolved,"body span role inventory")
    require(row["status"]==status,"screen status mismatch")
    require(("body_line" in row)==(n is not None),"body line role inventory")
    if n is not None:
        require(type(row["body_line"]) is int and row["body_line"]==n,"body line role mismatch")
    require(all((field in row)==resolved for field in ("body_target","body_form")),"body metadata role inventory")
    if not resolved:return
    form,m=found
    require(row["body_form"]==form,"body capture form mismatch")
    require(row["body_target"]==row["body_span"]["identifier"],"body target role mismatch")
    verify_capture_role(lines,n,row["body_span"],m,"target",b.end())


def scan(sources):
    rows=[];scanned=0;folders=set()
    for path in sorted(sources.blobs):
        bits=path.split("/")
        if len(bits)!=4 or bits[0]!="acts" or not FOLDER.match(bits[2]) or not parse_file(bits[3]):continue
        lines,blob,digest=sources.get(path);scanned+=1;folders.add("/".join(bits[:3]))
        r=screen(path,lines)
        if not r:continue
        verify_screen_spans(lines,r,path=path)
        rid=sha256(canonical([PIN,path,blob,r]))
        rows.append({"id":rid,"source_path":path,"source_blob":blob,"source_sha256":digest,
                     **r,"legal_replay_eligible":False,"review_required":True})
    require(len({r["id"] for r in rows})==len(rows),"row identity collision")
    return rows,scanned,len(folders)

def pin(sources,path):
    got=sources.get(path)
    require(got and got[1]==PINS[path],"source pin drift "+path)
    return got

def cert(kind,identity,payload):
    c={"kind":kind,"identity":identity,"evidence":payload,
       "corpus_revision":PIN,"legal_status":"independent_review_pending",
       "legal_replay_eligible":False}
    return {**c,"certificate_sha256":sha256(canonical(c))}

def source_cases(sources,rows,v40,manifest):
    require(manifest["version"]=="v0.44" and manifest["corpus_revision"]==PIN,"manifest version")
    cases={c["id"]:c for c in manifest["cases"]}
    require(set(cases)=={"act176_s2_to_s24","actA1594_s74"} and len(manifest["cases"])==2,"manifest cases")
    for c in cases.values():
        require(c["legal_status"]=="unresolved" and c["remaining"],"authority promotion")
        for s in c["sources"]:
            require(s["verification"] in {"page_images_reviewed","indexed_text_only"}
                    and all(type(n) is int and n>0 for n in s["pages"]),"source observation anchors")
    p2="acts/1976/176-excise/s-002.md"
    p24="acts/1976/176-excise/s-024.md"
    pdel="acts/2019/a1594-excise-amendment/s-025.md"
    psav="acts/2019/a1594-excise-amendment/s-080.md"
    p74="acts/2019/a1594-excise-amendment/s-074.md"
    p91="acts/1976/176-excise/s-091-de.md"
    p293="acts/1983/293-finance/s-003.md"
    s2=pin(sources,p2); s24=pin(sources,p24); d=pin(sources,pdel); saving=pin(sources,psav)
    pin(sources,"acts/1976/176-excise/README.md")
    matches=[(n,m) for n,line in enumerate(s2[0],1) if (m:=LIST_PREFIX.match(line))]
    require(len(matches)==1 and matches[0][0]==57,"definition anchor drift")
    n,m=matches[0]
    ids=[canonical_id(x) for x in re.findall(ID,m[1],re.I)]+[canonical_id(m[2])]
    require(ids==["20","24","25","35"],"licensed premises list drift")
    require(any(re.fullmatch(r"24\.\s+\(Deleted by Act A1594\)\.",x,re.I) for x in s24[0]),"deletion marker")
    dr=screen(pdel,d[0])
    require(dr and dr["status"]=="address_match" and dr["body_target"]=="24","deletion instruction")
    # Only the explicit special saving in this provision is checked; general saving law is not ruled out.
    require(sum("section 69" in line.casefold() for line in saving[0])==1
            and not any(re.search(r"\bsection 24\b",x,re.I) for x in saving[0]),"specific saving cue drift")
    acts,folders=target_index(sources)
    require(len(folders.get("176",[]))==1,"Act 176 scope ambiguous")
    require(acts["176"]["24"]==[p24],"target identity drift")
    other=[x for x in ids if x!="24"]
    require(all(len(acts["176"].get(x,[]))==1 for x in other),"active comparator missing")
    for x in other:
        got=sources.get(acts["176"][x][0])
        require(not any(re.match(r"^\s*"+x+r"\.\s*\((?:Deleted|Repealed|Omitted)\b",l,re.I) for l in got[0]),
                "comparator unexpectedly deleted")
    obs=cases["act176_s2_to_s24"]["sources"]
    for language in ("en","ms"):
        aligned=[s for s in obs if s["language"]==language and s["document"]=="Act 176 updated text"]
        require(len(aligned)==1 and aligned[0]["internal_reference_ids"]==ids
                and aligned[0]["deleted_section"]=="24" and aligned[0]["authenticity_disclaimer"] is True,
                "bilingual reference observation drift")
    c1=cert("definition_reference_to_deleted_slot","act176_s2_to_s24",
            {"source":sources.evidence(p2,n),"target":sources.evidence(p24,3),
             "literal_references":ids,"deleted":["24"],"other_targets_observed":other,
             "deletion_instruction":sources.evidence(pdel,3),"special_saving":sources.evidence(psav,3),
             "external_observation":cases["act176_s2_to_s24"],
             "classification":"bilingual_dated_textual_discrepancy"})
    pin(sources,p74); r91=pin(sources,p91)
    m74=[r for r in rows if r["source_path"]==p74]
    require(len(m74)==1 and m74[0]["status"]=="address_mismatch_review"
            and m74[0]["heading_target"]=="91DE" and m74[0]["body_target"]=="90DE","A1594 mismatch regression")
    require(acts["176"].get("91DE")==[p91] and not acts["176"].get("90DE"),"full-tree target control drift")
    require(any(re.search(r"^\(c\).*vehicles, vessels or aircraft",l,re.I) for l in r91[0]),"observed wording drift")
    bilingual=[s for s in cases["actA1594_s74"]["sources"] if s["document"]=="Act A1594"]
    require([(s["language"],s["heading_target"],s["body_target"]) for s in bilingual]
            ==[("en","91DE","90DE"),("ms","91DE","91DE")],"bilingual address observation drift")
    c2=cert("bilingual_amendment_address_disagreement","actA1594_s74",
            {"scanner_row":m74[0],"target_observed":sources.evidence(p91),
             "body_target_absent_from_pinned_principal_index":True,
             "external_observation":cases["actA1594_s74"],
             "classification":"bilingual_target_disagreement_observed_consolidation_matches_malay_address"})
    a293=pin(sources,p293);blocks=parse_chapter(a293[0]);partition=partition_check(blocks)
    require(partition and partition["uncovered"]==["22"] and partition["unexpected"]==["2"],"Act293 regression")
    temporal=[x for x in v40["temporal_chapters"] if x["source_path"]==p293]
    require(len(temporal)==1 and temporal[0]["literal_partition"]==partition,"upstream partition drift")
    c3=cert("literal_commencement_partition_disagreement","act293_s3",
            {"source":sources.evidence(p293),"partition":partition,"source_status":"pinned_english_text",
             "prior_external_evidence":{"url":"https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/Act%20293%20REPRINT%202006.pdf",
                                        "page":10,"verification":"prior_project_evidence_not_rechecked"},
             "classification":"literal_list_mismatch_not_effective_date_conclusion",
             "remaining":["authentic Gazette and Malay text","legal effect and correction history"]})
    return [c1,c2,c3]

class Tests(unittest.TestCase):
    def fixture(self,head,body):
        return screen("acts/2020/a1-example/s-002.md",["# Section 2. "+head,"",body])
    def test_mismatch(self):
        x=self.fixture("Amendment of section 91de","2. Section 90DE of the principal Act is amended by substituting words.")
        self.assertEqual((x["heading_target"],x["body_target"],x["status"]),("91DE","90DE","address_mismatch_review"))
    def test_equal_case_and_subsection(self):
        x=self.fixture("Amendment of section 91de","2. Subsection 91DE(1) of the principal Act is amended by inserting words.")
        self.assertEqual(x["status"],"address_match")
    def test_unsupported_and_anchor(self):
        self.assertIsNone(self.fixture("New section 10","2. The principal Act is amended by inserting after section 9 the following section:"))
        x=self.fixture("Amendment of section 10","2. The principal Act is amended by inserting after section 9 the following section:")
        self.assertEqual(x["status"],"direct_body_target_unresolved")
        self.assertEqual(self.fixture("Amendment of section 10","2. Subject to section 9 of the principal Act, section 10 applies.")["status"],"direct_body_target_unresolved")
    def test_number(self):
        self.assertEqual(self.fixture("Amendment of section 10","3. Section 10 of the principal Act is amended.")["status"],"body_section_number_unconfirmed")
    def test_delete(self):
        self.assertEqual(self.fixture("Deletion of section 10","2. The principal Act is amended by deleting section 10.")["status"],"address_match")
        self.assertEqual(self.fixture("Deletion of section 10","2. The principal Act is amended by deleting section 9.")["status"],"address_mismatch_review")
    def test_spans(self):
        lines=["# Section 2. Amendment of section 91de","","2. Section 90DE of the principal Act is amended."]
        x=screen("s-002.md",lines)
        verify_span(lines,1,x["heading_span"]);verify_span(lines,3,x["body_span"])
        mutant={**x["body_span"],"identifier":"91DE"}
        with self.assertRaises(ValueError):verify_span(lines,3,mutant)
    def test_repeated_identifier_coordinates_and_heading_role(self):
        lines=["# Section 18. Amendment of section 18","","18. Section 18 of the principal Act is amended."]
        row=screen("s-018.md",lines)
        verify_screen_spans(lines,row)
        genuine=row["heading_span"]
        other=token_span(lines[0],HEAD.fullmatch(lines[0]),"amending")
        self.assertNotEqual(genuine["span_codepoints"],other["span_codepoints"])
        for key in ("span_codepoints","span_utf8_bytes"):
            with self.subTest(key=key):
                mutant={**genuine,key:other[key]}
                with self.assertRaisesRegex(ValueError,"span coordinate mismatch"):
                    verify_span(lines,1,mutant)
        verify_span(lines,1,other)
        with self.assertRaisesRegex(ValueError,"span capture role mismatch"):
            verify_screen_spans(lines,{**row,"heading_span":other})

    def test_unicode_body_exact_coordinates_and_capture_role(self):
        lines=["# Section 2. Amendment of section 2","",
               "2. The café Act [Act 7], which is referred to as the “principal Act” in this Act, is amended in section 2."]
        row=screen("s-002.md",lines)
        self.assertEqual(row["body_form"],"named_declaration")
        true=row["body_span"]
        self.assertNotEqual(true["span_codepoints"],true["span_utf8_bytes"])
        verify_screen_spans(lines,row)
        other=token_span(lines[2],BODY_HEAD.match(lines[2]),"amending")
        for key in ("span_codepoints","span_utf8_bytes"):
            with self.subTest(key=key):
                with self.assertRaisesRegex(ValueError,"span coordinate mismatch"):
                    verify_span(lines,3,{**true,key:other[key]})
        with self.assertRaisesRegex(ValueError,"span capture role mismatch"):
            verify_screen_spans(lines,{**row,"body_span":other})

    def test_role_line_and_integer_bounds(self):
        heading="# Section 2. Amendment of section 2"
        body="2. Section 2 of the principal Act is amended."
        lines=[heading,"",body,body,heading]
        row=screen("s-002.md",lines)
        verify_screen_spans(lines,row)
        for line in (0,-1,len(lines)+1,True,1.0):
            with self.subTest(line=line):
                with self.assertRaisesRegex(ValueError,"invalid span line"):
                    verify_span(lines,line,row["heading_span"])
        verify_span(lines,5,row["heading_span"])
        verify_span(lines,4,row["body_span"])
        for forged in (5,True,1.0):
            with self.subTest(heading_line=forged):
                with self.assertRaisesRegex(ValueError,"heading line role mismatch"):
                    verify_screen_spans(lines,{**row,"heading_line":forged})
        for forged in (4,3.0):
            with self.subTest(body_line=forged):
                with self.assertRaisesRegex(ValueError,"body line role mismatch"):
                    verify_screen_spans(lines,{**row,"body_line":forged})
        with self.assertRaisesRegex(ValueError,"invalid span bounds"):
            verify_span(lines,1,{**row["heading_span"],"span_codepoints":[34.0,35]})

    def test_unresolved_heading_role_and_missing_resolved_body(self):
        lines=["# Section 10. Amendment of section 10","",
               "10. The principal Act is amended by inserting after section 9 the following section:"]
        row=screen("s-010.md",lines)
        self.assertEqual(row["status"],"direct_body_target_unresolved")
        verify_screen_spans(lines,row)
        with self.assertRaisesRegex(ValueError,"span capture role mismatch"):
            verify_screen_spans(lines,{**row,"heading_span":token_span(lines[0],HEAD.fullmatch(lines[0]),"amending")})
        lines[2]="10. Section 10 of the principal Act is amended."
        row=screen("s-010.md",lines)
        row.pop("body_span")
        with self.assertRaisesRegex(ValueError,"body span role inventory"):
            verify_screen_spans(lines,row)

    def test_screen_status_rederived(self):
        h="# Section 2. Amendment of section 10"
        fixtures=[
            ("s-002.md",[h,"","2. Section 10 of the principal Act is amended."],"address_match"),
            ("s-002.md",[h,"","2. Section 11 of the principal Act is amended."],"address_mismatch_review"),
            ("s-002.md",[h,""],"body_missing"),
            ("s-002.md",[h,"","3. Section 10 of the principal Act is amended."],"body_section_number_unconfirmed"),
            ("s-002.md",[h,"","2. The principal Act is amended by inserting after section 9 the following section:"],
             "direct_body_target_unresolved"),
            ("s-003.md",[h,"","2. Section 10 of the principal Act is amended."],"heading_filename_mismatch"),
        ]
        statuses=[case[2] for case in fixtures]
        for path,lines,status in fixtures:
            row=screen(path,lines)
            self.assertEqual(row["status"],status)
            verify_screen_spans(lines,row,path=path)
            for bad in statuses:
                if bad==status:continue
                with self.subTest(status=status,forged=bad):
                    with self.assertRaises(ValueError):
                        verify_screen_spans(lines,{**row,"status":bad},path=path)
            if status in {"address_match","address_mismatch_review"}:
                for bad in statuses[2:]:
                    forged={k:v for k,v in row.items() if k not in {"body_span","body_target","body_form"}}
                    forged["status"]=bad
                    if bad in {"body_missing","heading_filename_mismatch"}:forged.pop("body_line")
                    with self.subTest(status=status,suppressed=bad):
                        with self.assertRaisesRegex(ValueError,"screen status mismatch"):
                            verify_screen_spans(lines,forged,path=path)

    def test_unresolved_field_inventory(self):
        heading="# Section 2. Amendment of section 10"
        lines=[heading,"","2. The principal Act is amended by inserting after section 9 the following section:"]
        row=screen("s-002.md",lines)
        verify_screen_spans(lines,row,path="s-002.md")
        for field,value in (("body_target","10"),("body_form","direct"),("body_span",{})):
            with self.subTest(field=field):
                with self.assertRaises(ValueError):
                    verify_screen_spans(lines,{**row,field:value},path="s-002.md")
        for value in (1,True,3.0,4):
            with self.subTest(body_line=value):
                with self.assertRaisesRegex(ValueError,"body line role mismatch"):
                    verify_screen_spans(lines,{**row,"body_line":value},path="s-002.md")
        with self.assertRaisesRegex(ValueError,"body line role inventory"):
            verify_screen_spans(lines,{k:v for k,v in row.items() if k!="body_line"},path="s-002.md")
        absent=screen("s-002.md",[heading])
        with self.assertRaisesRegex(ValueError,"body line role inventory"):
            verify_screen_spans([heading],{**absent,"body_line":1},path="s-002.md")

    def test_filename_status_bound_to_path(self):
        lines=["# Section 2. Amendment of section 10","","2. Section 10 of the principal Act is amended."]
        correct=screen("s-002.md",lines)
        mismatch=screen("s-003.md",lines)
        verify_screen_spans(lines,correct,path="s-002.md")
        verify_screen_spans(lines,mismatch,path="s-003.md")
        for row,path in ((correct,"s-003.md"),(mismatch,"s-002.md")):
            with self.assertRaisesRegex(ValueError,"screen status mismatch"):
                verify_screen_spans(lines,row,path=path)
        with self.assertRaisesRegex(ValueError,"screen status mismatch"):
            verify_screen_spans(lines,mismatch)

    def test_resolved_body_metadata_inventory(self):
        lines=["# Section 2. Amendment of section 10","","2. Section 10 of the principal Act is amended."]
        row=screen("s-002.md",lines)
        for field in ("body_target","body_form"):
            with self.subTest(field=field):
                with self.assertRaisesRegex(ValueError,"body metadata role inventory"):
                    verify_screen_spans(lines,{k:v for k,v in row.items() if k!=field},path="s-002.md")
        with self.assertRaisesRegex(ValueError,"body capture form mismatch"):
            verify_screen_spans(lines,{**row,"body_form":"passive"},path="s-002.md")
        with self.assertRaisesRegex(ValueError,"body target role mismatch"):
            verify_screen_spans(lines,{**row,"body_target":"11"},path="s-002.md")

    def test_certificate_integrity(self):
        x=cert("test","case",{"status":"literal"})
        h=x.pop("certificate_sha256")
        self.assertEqual(h,sha256(canonical(x)))
        x["evidence"]["status"]="changed"
        self.assertNotEqual(h,sha256(canonical(x)))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus",nargs="?",type=Path);p.add_argument("--triage",type=Path)
    p.add_argument("--output",type=Path);p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    if a.self_test:unittest.main(argv=["discrepancy_certificates_v44.py"],verbosity=2);return
    if not all((a.corpus,a.triage,a.output)):p.error("supply corpus, triage and output")
    sources=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw=a.triage.read_bytes();v40=json.loads(raw)
    require(v40["version"]=="v0.40" and v40["corpus_revision"]==PIN
            and v40["research_revision"]==rev,"triage provenance")
    mr=(ROOT/"formal/discrepancy-evidence-v44.json").read_bytes();manifest=json.loads(mr)
    rows,scanned,folders=scan(sources)
    require(scanned==v40["counts"]["amendment_provision_files_screened"]
            and folders==v40["counts"]["amendment_instruments_screened"],"amendment inventory drift")
    reviewed=source_cases(sources,rows,v40,manifest)
    mismatch=[r for r in rows if r["status"]=="address_mismatch_review"]
    certs=[cert("literal_amendment_address_disagreement",r["id"],r) for r in mismatch]
    status=Counter(r["status"] for r in rows)
    report={"version":"v0.44","corpus_revision":PIN,"research_revision":rev,
            "inputs":{"triage_sha256":sha256(raw),"manual_observation_sha256":sha256(mr)},
            "scope":"Exact supported singular section-address heading/body patterns only; not comprehensive legal review. External evidence manually observed, never automatically authenticated.",
            "counts":{"instruments_screened":folders,"files_screened":scanned,
                      "supported_heading_rows":len(rows),"files_without_supported_heading":scanned-len(rows),
                      "address_matches":status["address_match"],"address_mismatches":len(mismatch),
                      "unresolved_supported_headings":len(rows)-status["address_match"]-len(mismatch),
                      "reviewed_case_certificates":len(reviewed),"new_confirmed_legal_defects":0,"legal_replays_eligible":0},
            "status_counts":dict(status),"screen_rows":rows,"address_mismatch_certificates":certs,
            "reviewed_case_certificates":reviewed}
    out=a.output.resolve()
    require(not out.exists() and out!=sources.root and sources.root not in out.parents,"unsafe output")
    with out.open("xb") as f:f.write(json.dumps(report,indent=2,ensure_ascii=False).encode()+b"\n")
    print(json.dumps({"counts":report["counts"],"status_counts":dict(status),
                      "mismatches":[{"path":r["source_path"],"heading":r["heading_target"],"body":r["body_target"]} for r in mismatch],
                      "report_sha256":sha256(out.read_bytes())},indent=2))

if __name__=="__main__":main()
