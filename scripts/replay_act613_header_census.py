#!/usr/bin/env python3
"""Conservative census of a literal Act 613 running-header fragment."""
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
TREE = "965819fbf4c2980125cb35a6597cd9382dbea055"
FRAGMENT = "Financing, Anti-Restricted Activity Financing and Proceeds of Unlawful Activities"
OCCURRENCES = "6ee913622dd37dfb8cd5cf49abfb9efcac0e61d31defa3f4d9ee40bf87942812"
WINDOW = 8
MAPPING = "19b6c0f28ec7f9d38e45258ed0f3eec43610f1735dfc1bec43b06b820edf35ef"


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()


def words(s):
    return s.split()


def windows(left, right):
    a, b = words(left), words(right)
    if len(a) < WINDOW or len(b) < WINDOW:
        return None
    return (tuple(a[-WINDOW:]), tuple(b[:WINDOW]))


def git(corpus, *args):
    return subprocess.run(["git", "-C", str(corpus), *args],
                          capture_output=True, check=True, timeout=30).stdout


def corpus_rows(corpus):
    need(corpus.is_dir() and git(corpus,"rev-parse","HEAD").decode().strip() == PIN,
         "wrong corpus checkout revision")
    tree = git(corpus,"ls-tree","HEAD","--",FOLDER).decode().strip()
    need(tree == f"040000 tree {TREE}\t{FOLDER}", "wrong pinned Act 613 tree")
    entries = git(corpus,"ls-tree","-r","-z","HEAD","--",FOLDER).decode().split("\0")
    expected = {}
    for entry in entries:
        if not entry:
            continue
        role,path = entry.split("\t",1)
        name = Path(path).name
        if not re.fullmatch(r"s-.*\.md",name):
            continue
        mode,kind,sha = role.split()
        need(mode == "100644" and kind == "blob" and path == FOLDER+"/"+name
             and name not in expected, "unexpected corpus section tree entry")
        expected[name] = sha
    folder = corpus/FOLDER
    actual = {p.name for p in folder.glob("s-*.md")}
    need(len(expected) == 130 and actual == set(expected), "corpus principal-section file roster mismatch")
    out = []
    for name,sha in sorted(expected.items()):
        p = folder/name
        need(p.is_file() and not p.is_symlink(), "corpus regular section file required")
        raw = p.read_bytes()
        need(blob(raw)==sha, f"{name}: pinned blob mismatch")
        text = raw.decode("utf-8")
        for match in re.finditer(re.escape(FRAGMENT),text):
            start = match.start()-text.rfind("\n",0,match.start())-1
            line = text.count("\n",0,match.start())+1
            line_start = match.start()-start
            byte_start = len(text[line_start:match.start()].encode())
            out.append({
                "file":name,"blob":sha,"line":line,
                "codepoints":[start,start+len(FRAGMENT)],
                "utf8_bytes":[byte_start,byte_start+len(FRAGMENT.encode())],
                "window":windows(text[:match.start()],text[match.end():])
            })
    identity = "".join(f"{r['file']}:{r['line']}:{r['codepoints'][0]}\n" for r in out)
    need(len(out)==65 and len({r["file"] for r in out})==55
         and digest(identity.encode())==OCCURRENCES, "frozen literal occurrence roster mismatch")
    return out


def printed_candidates(pdf):
    need(len(pdf)==1555177 and pdf.startswith(b"%PDF-") and digest(pdf)==PDF,
         "wrong exact BNM PDF")
    text = subprocess.run(["pdftotext","-layout","-enc","UTF-8","-","-"],
                          input=pdf,capture_output=True,check=True,timeout=45).stdout.decode("utf-8")
    pages = text.split("\f")
    need(len(pages)==185 and not pages[-1].strip(),"wrong physical page count")
    cover = " ".join(pages[0].split())
    need("ONLINE VERSION OF UPDATED TEXT OF REPRINT Act 613" in cover
         and "As at 1 March 2026" in cover and "NOT AN AUTHENTIC TEXT." in cover,
         "wrong dated cover")
    nonempty = [[l.strip() for l in p.splitlines() if l.strip()] for p in pages[:-1]]
    candidates = []
    for n,lines in enumerate(nonempty,1):
        if len(lines)>=3 and " ".join(lines[1:3])==FRAGMENT and n>2:
            need(n%2==1 and re.fullmatch(rf"Anti-Money Laundering, Anti-Terrorism\s+{n}",lines[0]),
                 "wrong printed odd running header")
            previous = nonempty[n-2]
            need(re.fullmatch(rf"{n-1}\s+Laws of Malaysia\s+ACT 613",previous[0])
                 or (n==175 and previous[0]=="174"),
                 "wrong preceding even header")
            candidates.append((n,"running_header_boundary",
                               windows(" ".join(previous[1:])," ".join(lines[3:]))))
            body = lines[3:]
        else:
            body = lines
        joined = " ".join(" ".join(body).split())
        for m in re.finditer(re.escape(FRAGMENT),joined):
            candidates.append((n,"literal_inside_printed_page",
                               windows(joined[:m.start()],joined[m.end():])))
    headers=[p for p,role,_ in candidates if role=="running_header_boundary"]
    literal=[p for p,role,_ in candidates if role=="literal_inside_printed_page"]
    need(len(headers)==len(set(headers))==88 and literal==[9,134],
         "unexpected printed header/nonheader roster")
    return candidates


def match_rows(rows,candidates):
    out=[]
    for r in rows:
        target = r["window"]
        hits = [(p,role) for p,role,window in candidates if window is not None and target==window]
        item = {k:v for k,v in r.items() if k!="window"}
        item["printed_match_candidates"] = [{"page":p,"role":role} for p,role in hits]
        if len(hits)==1:
            item["evidence_status"]="unique_two_sided_match"
        elif not hits:
            item["evidence_status"]="unresolved_no_exact_window"
        else:
            item["evidence_status"]="unresolved_ambiguous_window"
        out.append(item)
    return out


def replay(pdf,corpus):
    rows=corpus_rows(corpus)
    candidates=printed_candidates(pdf)
    matches=match_rows(rows,candidates)
    header=[r for r in matches if r["evidence_status"]=="unique_two_sided_match"
            and r["printed_match_candidates"][0]["role"]=="running_header_boundary"]
    body=[r for r in matches if r["evidence_status"]=="unique_two_sided_match"
          and r["printed_match_candidates"][0]["role"]=="literal_inside_printed_page"]
    held=[r for r in matches if r["evidence_status"]!="unique_two_sided_match"]
    need(len(header)==45 and len(body)==2 and len(held)==18,
         "expected conservative match distribution changed")
    need([(r["file"],r["line"],r["printed_match_candidates"][0]["page"]) for r in body]
         == [("s-001.md",3,9),("s-093.md",7,134)],"nonheader controls changed")
    need(digest(json.dumps(matches,sort_keys=True,separators=(",",":")).encode())==MAPPING,
         "unexpected exact mapped/held identity")
    page_ids=[r["printed_match_candidates"][0]["page"] for r in header]
    need(len(page_ids)==len(set(page_ids)), "repeated physical header assigned to distinct rows")
    return {"scope":"Literal source-provenance census only; no corpus edits, deletion rule, legal classification or IR promotion",
            "source_pdf_sha256":PDF,"source_edition":"2026-03-01","physical_pdf_pages":184,
            "corpus_revision":PIN,"corpus_act_tree":TREE,"principal_section_files":130,
            "matching_section_files":55,"literal_occurrences":65,"occurrence_fingerprint":OCCURRENCES,
            "mapping_fingerprint":MAPPING,
            "adjacent_word_window_each_side":WINDOW,"unique_header_boundary_matches":45,
            "unique_printed_page_literal_matches":2,"unresolved_by_this_rule":18,
            "ambiguity_policy":"Require a unique exact match across both adjacent windows; do not force unresolved rows",
            "items":matches}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pdf",type=Path,required=True)
    p.add_argument("--corpus",type=Path,required=True)
    a=p.parse_args()
    try:
        need(a.pdf.is_file(),"regular PDF file required")
        result=replay(a.pdf.read_bytes(),a.corpus)
    except (ValueError,OSError,KeyError,TypeError,IndexError,subprocess.SubprocessError) as exc:
        print(f"Act 613 header census refused: {exc}",file=sys.stderr)
        return 2
    print(json.dumps(result,indent=2,sort_keys=True))
    return 0


if __name__=="__main__":
    sys.exit(main())
