#!/usr/bin/env python3
"""Check three physical pages of one archived Child Act 2001 PDF."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

SHA256 = "65fbb4b54766123f3b56276cfdf9f4883e7d689fa6c6eb01040abd3d42638e1f"


def check_pages(pages):
    cover, title, transition = (" ".join(pages[i].split()) for i in (0, 13, 150))
    if "Act 611 CHILD ACT 2001 As at 1 February 2018" not in cover:
        raise ValueError("Act 611 dated cover mismatch")
    if "1. (1) This Act may be cited as the Child Act 2001." not in title:
        raise ValueError("Act 611 short-title anchor missing")
    definition = '“repealed Acts” means the Juvenile Courts Act 1947 [Act 90]'
    repeal = ("130. The Juvenile Courts Act 1947, the Women and Girls Protection Act 1973 "
              "and the Child Protection Act 1991 are repealed.")
    if "129." not in transition or definition not in transition or repeal not in transition:
        raise ValueError("distinct Act 90 definition or repeal anchor missing")


def check_pdf(raw):
    if not raw.startswith(b"%PDF-") or hashlib.sha256(raw).hexdigest() != SHA256:
        raise ValueError("archived PDF signature or SHA-256 mismatch")
    result = subprocess.run(
        ["pdftotext", "-layout", "-enc", "UTF-8", "-", "-"],
        input=raw, capture_output=True, check=True,
    )
    pages = result.stdout.decode("utf-8").removesuffix("\f").split("\f")
    if len(pages) != 160:
        raise ValueError("unexpected page count")
    check_pages(pages)
    return {
        "sha256": SHA256, "bytes": len(raw), "page_count": len(pages),
        "cover": {"act": 611, "edition_as_at": "2018-02-01", "pdf_page": 1},
        "short_title_pdf_page": 14, "act_90_definition_and_repeal_pdf_page": 151,
        "scope": "archived Act 611 updated-text copy only; no publisher byte equivalence or legal effect",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    args = parser.parse_args()
    try:
        report = check_pdf(args.pdf.read_bytes())
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(2, f"BLOCKED: {exc}\n")
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
