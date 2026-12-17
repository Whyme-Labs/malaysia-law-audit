#!/usr/bin/env python3
"""Replay Act 140 reprint locators without interpreting an offence."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
ACT = "acts/1955/140-penang-port-commission"
REV = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
MOT_PIN = "73856b53beb6bd129f3c2621d62c7a26b54f132d8e8abae4e632ec34354b2afb"


def need(ok, message):
    if not ok:
        raise ValueError(message)


def norm(text):
    return " ".join(text.casefold().split())


def read_pdf(path):
    raw = path.read_bytes()
    need(raw.startswith(b"%PDF-") and hashlib.sha256(raw).hexdigest() == MOT_PIN,
         "MOT reprint: PDF signature or SHA-256 mismatch")
    p = subprocess.run(["pdftotext", "-enc", "UTF-8", "-layout", "-", "-"],
                       input=raw, capture_output=True, check=True)
    pages = p.stdout.decode("utf-8").removesuffix("\f").split("\f")
    need(len(pages) == 90, "unexpected Act 140 PDF page count")
    return dict(enumerate(pages, 1))


def check_page68(page):
    s81 = re.search(r"^\s*81\.\s+(.*?)(?=^\s*Penalties on evading rates|^\s*82\.)",
                    page, re.I | re.M | re.S)
    s82 = re.search(r"^\s*82\.\s+(.*?)(?=^\s*List of all goods|^\s*83\.)",
                    page, re.I | re.M | re.S)
    need(s81 and s82, "expected distinct s81 and s82 boundaries")
    first, following = norm(s81[1]), norm(s82[1])
    need(re.search(r"auditor under section 49\s+or to produce any book of account to any"
                   r" member of the commission or other person specially authorized by the minister",
                   first), "s81 auditor reference or separate book-production phrase missing")
    need("*" not in first and "fine not exceeding *" in following
         and re.search(r"\*note[—–:-]\s*previously.*?\[act a855\]", norm(page)),
         "A855 penalty note is not anchored to the s82 amount")


def check_pages(pages):
    title = norm(pages[1])
    need("act 140" in title and "penang port commission act 1955" in title
         and "up to 1 january 2006" in title, "wrong Act number or reprint cover")
    need(re.search(r"(?<!\d)49\.\s*\(deleted by act a855\)", norm(pages[38]))
         and re.search(r"(?m)^\s*49\s+Act A855\s+30-09-1993\s*$", pages[88]),
         "s49 deletion marker or reprint table date missing")
    check_page68(pages[68])


def check_corpus(corpus):
    registry = json.loads((ROOT / "formal/inactive-target-review.json").read_bytes())
    rows = [r for r in registry["cases"] if r["review_id"] == "inactive-03"]
    need(registry["corpus_revision"] == REV and len(rows) == 1, "wrong corpus revision or review identity")
    c = rows[0]
    source, target = f"{ACT}/s-081.md", f"{ACT}/s-049.md"
    need(c["instrument"] == ACT and c["source"] == source and c["line"] == 3
         and c["target"] == "49" and c["target_paths"] == [target]
         and c["bucket"] == "residual_reference" and c["reason_code"] == "offence_predicate"
         and c["legal_status"] == "independent_review_pending" and c["ir_eligible"] is False,
         "historical row drift or unsupported promotion")
    for path, pin in ((source, c["source_blob"]), (target, c["target_blob"])):
        raw = (corpus / path).read_bytes()
        git_sha = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
        need(git_sha == pin, f"pinned corpus bytes mismatch: {path}")
        if path == source:
            need(hashlib.sha256(raw).hexdigest() == c["source_sha256"], "source SHA-256 mismatch")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--corpus", type=Path, required=True)
    p.add_argument("--reprint", type=Path, required=True)
    args = p.parse_args()
    try:
        check_corpus(args.corpus)
        check_pages(read_pdf(args.reprint))
    except (OSError, ValueError, subprocess.CalledProcessError) as e:
        p.exit(2, f"BLOCKED: {e}\n")
    print(json.dumps({
        "review_id": "inactive-03", "corpus_revision": REV,
        "source_identity": {"act": "140", "year": "1955", "reprint": "MOT/2006-01-01", "sha256": MOT_PIN},
        "deleted_target": {"section": "49", "page": 38, "reprint_table_date": "1993-09-30",
                           "reprint_table_page": 88},
        "source": {"section": "81", "page": 68, "other_text": "book production to specified persons"},
        "a855_penalty_note": {"owner_section": "82", "page": 68},
        "not_verified": ["separate AGC-hosted PDF bytes", "enacted A855 or commencement instrument",
                         "legal effect"],
        "bucket": "residual_reference", "legal_status": "independent_review_pending", "ir_eligible": False,
    }, indent=2))


if __name__ == "__main__":
    main()
