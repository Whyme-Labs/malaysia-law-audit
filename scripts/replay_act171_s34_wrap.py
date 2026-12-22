"""Replay the physical Act 171 s34(7) opening and s34(8) wrapped reference."""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess


PDF_SHA = "6f92cb27b5b4001f4fe84ffe15e12790bdf71be7f1bd64d61eab8fbd726276a6"
PDF_SIZE = 429353
CORPUS_BLOB = "a1225df9872be4628ae70948d2c91ea8e9643c52"


def verify_pages(pages):
    if len(pages) != 132 or "As at 1 December 2012" not in pages[0]:
        raise ValueError("physical page count or edition mismatch")
    a, b = ([line.strip() for line in pages[n - 1].splitlines() if line.strip()]
            for n in (31, 32))
    if len(a) < 2 or len(b) < 5:
        raise ValueError("incomplete lines at the page boundary")
    if not (a[-2].startswith("(7) Any Councillor convicted of an offence under this section")
            and a[-1].endswith("be a Councillor.")):
        raise ValueError("p31 actual subsection (7) opening mismatch")
    if not (re.fullmatch(r"32\s+Laws of Malaysia\s+ACT 171", b[0])
            and b[1] == "(8) Any Councillor disqualified under the provisions of subsection"
            and b[2].startswith("(7) shall not be capable of being appointed a Councillor")
            and b[3] == "authority."
            and b[4].startswith("(9) A prosecution")):
        raise ValueError("p32 wrapped reference or next subsection mismatch")



def unique_line(text, pattern, label):
    matches = list(re.finditer(pattern, text, re.MULTILINE))
    if len(matches) != 1:
        raise ValueError(f"{label}: expected one line anchor")
    return matches[0].start()


def verify_clause_text(pages, corpus):
    """Compare the complete (6)/(7) text without treating the two as one clause."""
    unique_line(pages[29], r"^[ \t]*34\.[ \t]+\(1\)[ \t]+", "p30 s34 opening")
    p32 = pages[31]
    following = unique_line(p32, r"^[ \t]*35\.[ \t]+", "p32 s35 opening")
    first = unique_line(p32, r"^[ \t]*\(8\)[ \t]+Any Councillor", "p32 (8) opening")
    if first >= following:
        raise ValueError("p32 (8) is outside s34")
    p31 = pages[30]
    p6, p7 = [unique_line(p31, rf"^[ \t]*\({n}\)[ \t]+", f"p31 ({n})")
              for n in (6, 7)]
    root = unique_line(corpus, r"^[ \t]*34\.[ \t]+\(1\)[ \t]+", "corpus s34 opening")
    c8 = unique_line(corpus, r"^[ \t]*\(8\)[ \t]+Any Councillor", "corpus (8) opening")
    # The later line-initial (7) is a reference inside (8), not an opener.
    c6, c7 = [unique_line(corpus[:c8], rf"^[ \t]*\({n}\)[ \t]+", f"corpus ({n})")
              for n in (6, 7)]
    if not (p6 < p7 and root < c6 < c7 < c8):
        raise ValueError("s34 clause boundaries out of order")

    a, b = [" ".join(text.split()) for text in (p31[p6:p7], p31[p7:])]
    for sub, physical, source in ((6, a, corpus[c6:c7]), (7, b, corpus[c7:c8])):
        if physical != " ".join(source.split()):
            raise ValueError(f"s34({sub}) whole-clause wording mismatch")
    if not ("order of forfeiture" in a and "disqualified from continuing" not in a and
            "order of forfeiture" not in b and "disqualified from continuing" in b):
        raise ValueError("s34(6) and (7) printed roles do not remain separate")


def verify(pdf, corpus, *, check_clauses=False):
    with pdf.open("rb") as stream:
        raw_pdf = stream.read(PDF_SIZE + 1)
    if (len(raw_pdf) != PDF_SIZE or not raw_pdf.startswith(b"%PDF-")
            or hashlib.sha256(raw_pdf).hexdigest() != PDF_SHA):
        raise ValueError("PDF size, signature or SHA-256 does not match")
    with corpus.open("rb") as stream:
        raw_corpus = stream.read(65537)
    if (len(raw_corpus) > 65536 or hashlib.sha1(
            f"blob {len(raw_corpus)}\0".encode("ascii") + raw_corpus
    ).hexdigest() != CORPUS_BLOB):
        raise ValueError("exact corpus blob does not match")
    output = subprocess.run(
        ["pdftotext", "-layout", "-enc", "UTF-8", "-", "-"],
        input=raw_pdf, capture_output=True, check=True, timeout=30,
    ).stdout
    pages = output.decode("utf-8").removesuffix("\f").split("\f")
    verify_pages(pages)
    corpus_text = raw_corpus.decode("utf-8")
    lines = corpus_text.splitlines()
    if not (len(lines) >= 27 and lines[20].startswith("(7) Any Councillor convicted")
            and lines[22] == "(8) Any Councillor disqualified under the provisions of subsection"
            and lines[24].startswith("(7) shall not be capable of being appointed a Councillor")
            and lines[26].startswith("(9) A prosecution")):
        raise ValueError("pinned corpus anchors do not match")
    if check_clauses:
        verify_clause_text(pages, corpus_text)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("corpus_s034", type=Path)
    parser.add_argument("--check-clauses", action="store_true",
                        help="also compare the whole printed s34(6) and (7) against the corpus")
    args = parser.parse_args()
    try:
        verify(args.pdf, args.corpus_s034, check_clauses=args.check_clauses)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(2, f"{parser.prog}: {exc}\n")
    print("Act 171: p31 opens subsection (7); p32 wraps a reference to (7) within subsection (8).")
    if args.check_clauses:
        print("Act 171: complete s34(6) and (7) match after layout whitespace normalization.")


if __name__ == "__main__":
    main()
