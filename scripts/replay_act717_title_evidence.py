#!/usr/bin/env python3
"""Verify the literal Act 717 title and two distinct dates in a dated source."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

PDF_SHA256 = "f903460034afa2dfe996dd3359d84c533825441295b2d0b5b0fe7c0c137c46e6"
FOLDER = Path("acts/2010/717-perbadanan-stadium-malaysia")
PINS = {
    "README.md": "2ad128b4477b57267ec4f3e905b62908da661795",
    "s-001.md": "9970fa3caa91c4e24bdd1e391c2e9f947f7d4475",
}


def blob_sha(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def check_pages(cover, body):
    cover, body = (" ".join(p.split()) for p in (cover, body))
    if not re.search(
        r"Act 717 PERBADANAN STADIUM MALAYSIA ACT 2010 As at 1 December 2016",
        cover, re.I,
    ):
        raise ValueError("dated English Act 717 cover mismatch")
    if not re.search(
        r"1\.\s*\(1\)\s*This Act may be cited as the Perbadanan Stadium Malaysia Act 2010\.",
        body,
    ):
        raise ValueError("p7 section 1(1) title missing")
    if not re.search(r"\[1 March 2011\s*;\s*P\.U\.\s*\(B\)\s*92/2011\]", body):
        raise ValueError("p7 date note mismatch")


def check_pdf(raw):
    if not raw.startswith(b"%PDF-") or hashlib.sha256(raw).hexdigest() != PDF_SHA256:
        raise ValueError("archived PDF signature or SHA-256 mismatch")
    result = subprocess.run(
        ["pdftotext", "-layout", "-enc", "UTF-8", "-", "-"],
        input=raw, capture_output=True, check=True,
    )
    pages = result.stdout.decode("utf-8").removesuffix("\f").split("\f")
    if len(pages) != 34:
        raise ValueError("unexpected PDF page count")
    check_pages(pages[0], pages[6])


def check_corpus(corpus):
    sources = {}
    for name, pin in PINS.items():
        raw = (corpus / FOLDER / name).read_bytes()
        if blob_sha(raw) != pin:
            raise ValueError(f"{name}: corpus blob mismatch")
        sources[name] = raw.decode("utf-8").splitlines()
    m, s = sources["README.md"], sources["s-001.md"]
    if (m[0] != "# Perbadanan Stadium Malaysia 2010 [Act 717]"
        or not m[4].startswith("In force: 2016-12-01 (the day the reprint states")
        or s[2] != "1. (1) This Act may be cited as the Perbadanan Stadium Malaysia Act 2010."):
        raise ValueError("literal corpus title or date anchor mismatch")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--corpus", type=Path, required=True)
    args = parser.parse_args()
    try:
        check_pdf(args.pdf.read_bytes())
        check_corpus(args.corpus)
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        parser.exit(2, f"BLOCKED: {exc}\n")
    print(json.dumps({
        "act": 717, "pdf_sha256": PDF_SHA256, "corpus_blobs": PINS,
        "edition_as_at": {"pdf_page": 1, "date": "2016-12-01"},
        "date_note": {"pdf_page": 7, "date": "2011-03-01", "citation": "P.U.(B) 92/2011"},
        "short_title_pdf_page": 7,
        "source_scope": "one archived English updated text and two exact local corpus blobs; no legal effect",
    }, sort_keys=True))


if __name__ == "__main__":
    main()
