import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

SHA = "c7026bcfa45fede144cf4e6b958e16980397c8f68a52bbbc7bac135710fb1124"
BLOB = "c986be09d73a1a73a5a4cca6ac96166a2bad9669"
REV = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"

def need(ok, what):
    if not ok:
        raise ValueError(what)

def markers(t):
    return re.findall(r"(?m)^[ \t]*\(([1-9])\)[ \t]+", t)

def seam(t):
    need(len(re.findall(r"(?m)the references in subsections \(1\) and[ \t]*\n[ \t]*\(2\) to the receiver or receiver and manager shall be", t)) == 1,
         "line-start (2) is not uniquely an immediately continued reference")

def pdf_check(raw):
    need(raw.startswith(b"%PDF-") and len(raw) == 3907568 and hashlib.sha256(raw).hexdigest() == SHA, "PDF byte pin")
    s = subprocess.run(["pdftotext","-enc","UTF-8","-layout","-","-"], input=raw,
                       capture_output=True, check=True).stdout.decode("utf-8").removesuffix("\f").split("\f")
    need(len(s) == 657, "page count")
    need("Act 777 COMPANIES ACT 2016 As at 31 January 2025" in " ".join(s[0].split()), "edition cover")
    page = s[411].split("388. (1) If a receiver or receiver and manager", 1)
    need(len(page) == 2 and markers(page[1]) == ["2"] and "(2) The receiver or receiver and manager" in page[1],
         "page 412 section-388 opening and real (2)")
    need(markers(s[412]) == ["3","2","4","5"], "page 413 printed line-start labels")
    seam(s[412])
    need(re.search(r"(?m)^[ \t]*\(5\) The receiver or receiver and manager who contravene this\b", s[412])
         and re.search(r"(?m)^[ \t]*389\. \(1\) If a receiver or receiver and manager\b", s[413]),
         "scope boundaries")
    return s[412]

def corpus_check(raw):
    need(hashlib.sha1(("blob %d\0" % len(raw)).encode("ascii") + raw).hexdigest() == BLOB, "corpus blob pin")
    t = raw.decode("utf-8")
    seam(re.sub(r"\n(?:[ \t]*\n)+", "\n", t))
    need(markers(t) == ["2","3","2","4","5"], "corpus printed-order witness")
    return t

def compare_terminal_clause(page, corpus):
    matches = list(re.finditer(r"(?m)^[ \t]*\(5\)[ \t]+", page))
    need(len(matches) == 1, "unique terminal s388(5) opener")
    rows = [line.strip() for line in corpus.splitlines() if line.strip()]
    need(rows and sum(line.startswith("(5) ") for line in rows) == 1
         and rows[-1].startswith("(5) "), "unique terminal corpus s388(5)")
    need(" ".join(page[matches[0].start():].split()) == " ".join(rows[-1].split()),
         "whole terminal s388(5) wording mismatch")

def main():
    p = argparse.ArgumentParser(description="Replay the line-start reference in Act 777 s388.")
    p.add_argument("--pdf", required=True, type=Path)
    p.add_argument("--corpus-section", required=True, type=Path)
    p.add_argument("--whole-clause", action="store_true", help="Also compare the entire terminal s388(5) paragraph.")
    args = p.parse_args()
    try:
        page = pdf_check(args.pdf.read_bytes())
        corpus = corpus_check(args.corpus_section.read_bytes())
        if args.whole_clause:
            compare_terminal_clause(page, corpus)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        p.exit(2, f"BLOCKED: {exc}\n")
    result = {"pdf_sha256": SHA, "physical_pages": [1,412,413,414],
                      "corpus_revision_for_pin": REV, "corpus_blob": BLOB,
                      "scope": "Dated publication and selected corpus layout only; no legal effect or classification verified."}
    if args.whole_clause:
        result["whole_s388_5_clause_matched"] = True
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
