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


def verify(pdf, corpus):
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
    verify_pages(output.decode("utf-8").removesuffix("\f").split("\f"))
    lines = raw_corpus.decode("utf-8").splitlines()
    if not (len(lines) >= 27 and lines[20].startswith("(7) Any Councillor convicted")
            and lines[22] == "(8) Any Councillor disqualified under the provisions of subsection"
            and lines[24].startswith("(7) shall not be capable of being appointed a Councillor")
            and lines[26].startswith("(9) A prosecution")):
        raise ValueError("pinned corpus anchors do not match")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("corpus_s034", type=Path)
    args = parser.parse_args()
    try:
        verify(args.pdf, args.corpus_s034)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(2, f"{parser.prog}: {exc}\n")
    print("Act 171: p31 opens subsection (7); p32 wraps a reference to (7) within subsection (8).")


if __name__ == "__main__":
    main()
