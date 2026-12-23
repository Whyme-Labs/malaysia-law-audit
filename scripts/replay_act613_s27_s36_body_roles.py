#!/usr/bin/env python3
"""Replay Act 613 s27 and s36 printed body and reference-role boundaries."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

PDF = "71592c46120cc401dbc283c14b7be3c843f503380046e86cc2ed0d334f30ecda"
PIN = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
FOLDER = "acts/2001/613-anti-money-laundering-anti-terrorism-financing-anti-restrict"
ROLES = {
    27: ("Appearance before examiner", 4, 47, 2, "s-027.md",
         "442429a0e02b08ab705cd84953e4fec096d92bd8",
         "f5193590604b5780d1bbd3d6d118a15123066c576c18cabe50dded186c5e9567"),
    36: ("Requirement to provide translation", 5, 63, 4, "s-036.md",
         "739ae4d3b339cdc9a3f869e8d3b1ab2fc584e840",
         "171a7b3c5b1166e4893cfe743240c2b5a0585ccaa09300b39a36c0f938ce6a38"),
}
SLOTS = {
    27: [[("25(1)",86,91),("26(1)",131,136)],[("(1)",42,45)]],
    36: [[],[("(1)",69,72)],[("(1)",70,73),("(2)",100,103)],[("(1)",72,75)]],
}


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def pinned(path, sha):
    need(path.is_file(),"regular input file required")
    raw=path.read_bytes()
    need(digest(raw)==sha,f"{path.name}: SHA-256 mismatch")
    return raw


def anchor(lines,pattern):
    hits=[i for i,line in enumerate(lines) if re.search(pattern,line)]
    need(len(hits)==1,f"missing or ambiguous anchor: {pattern}")
    return hits[0]


def normalize(lines):
    return " ".join(" ".join(lines).split())


def section_blocks(lines,section):
    count=ROLES[section][3]
    need(lines[0].startswith(f"{section}. (1) "),"incorrect opening subsection")
    cuts=[0]
    labels=[]
    for i,line in enumerate(lines[1:],1):
        m=re.match(r"^\((\d+)\) ",line)
        if m:
            labels.append(int(m.group(1)))
            cuts.append(i)
        need(not re.match(r"^\d+[A-Z]?\. ",line),"intervening section label")
    need(labels==list(range(2,count+1)),"incorrect subsection sequence")
    cuts.append(len(lines))
    return [normalize(lines[a:b]) for a,b in zip(cuts,cuts[1:])]


def printed(pdf):
    need(len(pdf)==1555177 and pdf.startswith(b"%PDF-") and digest(pdf)==PDF,"incorrect PDF identity")
    raw=subprocess.run(["pdftotext","-layout","-enc","UTF-8","-","-"],
                       input=pdf,capture_output=True,check=True,timeout=45).stdout.decode("utf-8")
    pages=raw.split("\f")
    need(len(pages)==185 and not pages[-1].strip(),"incorrect physical page count")
    cover=normalize(pages[0].splitlines())
    need("ONLINE VERSION OF UPDATED TEXT OF REPRINT Act 613" in cover
         and "As at 1 March 2026" in cover and "NOT AN AUTHENTIC TEXT." in cover,
         "incorrect printed cover")
    out={}
    for section,(heading,arrangement,page,_,_,_,_) in ROLES.items():
        entries=pages[arrangement-1].splitlines()
        need(sum(bool(re.fullmatch(rf"\s*{section}\.\s+{re.escape(heading)}\s*",line))
                 for line in entries)==1,"incorrect arrangement entry")
        lines=[l.strip() for l in pages[page-1].splitlines() if l.strip()]
        need(re.fullmatch(rf"Anti-Money Laundering, Anti-Terrorism\s+{page}",lines[0])
             and lines[1:3]==["Financing, Anti-Restricted Activity Financing",
                              "and Proceeds of Unlawful Activities"],"incorrect body running header")
        h=anchor(lines,"^"+heading+"$")
        start=anchor(lines,rf"^{section}\. \(1\)")
        previous=anchor(lines,r"^\(3\) Notwithstanding" if section==27 else r"^\(5\) An investigating officer")
        need(3<=previous<h and start==h+1,"incorrect preceding or opening boundary")
        if section==27:
            stop=anchor(lines,r"^28\. \(Deleted by Act A1467\)\.$")
            need(start<stop,"incorrect following deletion-marker boundary")
        else:
            stop=len(lines)
            following=[l.strip() for l in pages[63].splitlines() if l.strip()]
            need(re.fullmatch(r"64\s+Laws of Malaysia\s+ACT 613",following[0])
                 and following[1]=="Delivery of property, document or information"
                 and following[2].startswith("37. (1) "),"incorrect following section boundary")
        out[section]=section_blocks(lines[start:stop],section)
    return out


def corpus(raw,section):
    heading,_,_,count,_,sha,file_sha=ROLES[section]
    need(digest(raw)==file_sha and hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==sha,
         f"s{section}: wrong corpus role")
    lines=raw.decode("utf-8").splitlines()
    need(lines[0]==f"# Section {section}. {heading}" and len(lines)==2*count+1
         and all(not lines[i] for i in range(1,len(lines),2)),"incorrect corpus block layout")
    blocks=lines[2::2]
    return blocks


def reference_roles(blocks,section):
    output=[]
    need(len(blocks)==len(SLOTS[section]),"wrong reference block roster")
    for number,(body,expected) in enumerate(zip(blocks,SLOTS[section]),1):
        # Opening subsection label is not an inline reference.
        need(body.startswith(f"{section}. (1) " if number==1 else f"({number}) "),
             "wrong opening label")
        matches=[(m.group(1),*m.span(1))
                 for m in re.finditer(r"subsections? (\d+\(\d\)|\(\d\))",body)]
        need(matches==expected,"incorrect subsection-reference slots or order")
        for literal,a,b in matches:
            output.append({"parent_subsection":number,"literal":literal,
                           "printed_role":"bare_subsection_designator" if literal.startswith("(")
                                          else "section_prefixed_subsection_designator",
                           "span_codepoints":[a,b],
                           "span_utf8_bytes":[len(body[:a].encode()),len(body[:b].encode())]})
    return output


def replay(pdf,by_role):
    need(set(by_role)==set(ROLES),"missing expected corpus role")
    source=printed(pdf)
    out=[]
    for section,(heading,arrangement,page,count,path,sha,_) in ROLES.items():
        blocks=corpus(by_role[section],section)
        need(source[section]==blocks,f"s{section}: full printed section differs")
        slots=reference_roles(blocks,section)
        selected=2 if section==27 else 3
        out.append({"section":section,"heading":heading,"arrangement_page":arrangement,
                    "body_physical_page":page,"corpus_path":FOLDER+"/"+path,
                    "corpus_blob":sha,"complete_subsection_blocks":count,
                    "selected_subsection":selected,"selected_corpus_line":2*selected+1,
                    "selected_body_sha256":digest(blocks[selected-1].encode()),
                    "selected_reference_slot_count":sum(s["parent_subsection"]==selected for s in slots),
                    "all_reference_slots":slots,
                    "following_boundary":"s28 deletion marker, same page" if section==27 else "s37 heading, next page"})
    return {"scope":"Dated printed body and reference roles only; no sanctions, target assessment, legal effect or classification",
            "source_pdf_sha256":PDF,"source_edition":"2026-03-01",
            "printed_edition_limitation":"not an authentic text","corpus_revision":PIN,
            "comparison":"Whole sections; PDF whitespace normalization only",
            "sections":out}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("pdf","s27","s36"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    try:
        result=replay(pinned(a.pdf,PDF),
                      {27:pinned(a.s27,ROLES[27][6]),36:pinned(a.s36,ROLES[36][6])})
    except (ValueError,OSError,KeyError,IndexError,TypeError,subprocess.SubprocessError) as exc:
        print(f"Act 613 body-role replay refused: {exc}",file=sys.stderr)
        return 2
    print(json.dumps(result,indent=2,sort_keys=True))
    return 0


if __name__=="__main__":
    sys.exit(main())
