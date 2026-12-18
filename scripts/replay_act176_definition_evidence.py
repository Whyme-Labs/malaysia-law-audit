#!/usr/bin/env python3
"""Check Act 176 and a distinct, narrowly scoped regulation using pinned sources."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
ACT = "acts/1976/176-excise"
REV = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
MIDA_PIN = "ec324a61357297e1b010eea3fb1722b3cb684704be8849e6f476e3eb94207862"
REG_PIN = "f390cd32bcb8ec84b2e2e187dc32764e9cd8d4cd1a6a21887879ec3169241cbb"
CASE = "inactive-08"
STATE = {"bucket": "residual_reference", "legal_status": "independent_review_pending", "ir_eligible": False}


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def norm(text):
    return " ".join(text.casefold().split())


def pages(path, digest, count, role):
    raw = path.read_bytes()
    need(raw.startswith(b"%PDF-") and hashlib.sha256(raw).hexdigest() == digest,
         f"{role}: PDF signature or SHA-256 mismatch")
    result = subprocess.run(["pdftotext", "-enc", "UTF-8", "-layout", "-", "-"],
                            input=raw, capture_output=True, check=True)
    found = result.stdout.decode("utf-8").removesuffix("\f").split("\f")
    need(len(found) == count, f"{role}: unexpected PDF page count")
    return dict(enumerate(found, 1))


def check_definition(paragraph):
    # A single definition with two distinct statutory namespaces, in order.
    found = re.search(
        r'“licensed premises”[^;]*?sections (20, 24, 25 and 35) of this act'
        r' and sections (65 and 65a) of the customs act 1967;', norm(paragraph))
    need(found, "Act 176 s2 definition missing or enactment scope moved")


def check_reprint(page):
    cover = norm(page[1])
    need("act 176" in cover and "excise act 1976" in cover and "as at 1 julai 2021" in cover,
         "wrong MIDA edition")
    check_definition(page[18])
    need(re.search(r"(?m)^\s*24\.\s*\(Deleted by Act A1594\)\.\s*$", page[50]),
         "Act 176 s24 deletion missing in body")
    need(re.search(r"(?m)^\s*24\s+Act A1594\s+01-01-2020\s*$", page[147]),
         "Act 176 s24 date missing in reprint table")


def check_regulations(page):
    cover = norm(page[1])
    need("p.u. (a) 408" in cover and "31 december 2019" in cover, "wrong regulation Gazette")
    p6, p7 = norm(page[6]), norm(page[7])
    notice_date = re.search(r"citation and commencement 1\. (.*?) amendment of regulation 2", p6)
    need("[act 176]" in p6 and notice_date and "1 january 2020" in notice_date[1],
         "regulation's enabling Act or commencement date missing")
    reg2 = re.search(r"amendment of regulation 2 2\. (.*?) amendment of regulation 4", p6)
    need(reg2 and "p.u. (a) 158/1977" in reg2[1] and
         re.search(r'deleting[^.]*“licensee”[^.]*“licensed premises”', reg2[1]),
         "regulation-2 removal is not in the 1977 principal regulations")
    reg5 = re.search(r"amendment of regulation 5 4\. (.*?) substitution of schedule one", p7)
    need(reg5 and re.search(r'\(3\) for the purpose of this regulation, “licensed premises”'
                            r' means [^.;]*section 20 or 25 of the act\.', reg5[1]),
         "definition is not limited to regulation 5(3) and Act 176 sections 20 or 25")


def check_corpus(corpus):
    reg = json.loads((ROOT / "formal/inactive-target-review.json").read_bytes())
    rows = [row for row in reg["cases"] if row["review_id"] == CASE]
    need(reg["corpus_revision"] == REV and len(rows) == 1, "wrong corpus revision or review identity")
    row = rows[0]
    source, target = f"{ACT}/s-002.md", f"{ACT}/s-024.md"
    need(row["instrument"] == ACT and row["source"] == source and row["target_paths"] == [target]
         and row["target"] == "24" and row["line"] == 57 and row["scope"] == "explicit_internal"
         and row["reason_code"] == "definition_dependency"
         and row["bucket"] == STATE["bucket"] and row["legal_status"] == STATE["legal_status"]
         and row["ir_eligible"] is False, "historical row drift or unsupported promotion")
    for path, pin in ((source, row["source_blob"]), (target, row["target_blob"])):
        raw = (corpus / path).read_bytes()
        git = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
        need(git == pin, f"pinned corpus bytes mismatch: {path}")
        if path == source:
            need(hashlib.sha256(raw).hexdigest() == row["source_sha256"], "source SHA-256 mismatch")
            check_definition(raw.decode("utf-8").splitlines()[56])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for role in ("corpus", "mida-reprint", "bottling-regulations"):
        p.add_argument("--" + role, type=Path, required=True)
    args = p.parse_args()
    try:
        check_corpus(args.corpus)
        check_reprint(pages(args.mida_reprint, MIDA_PIN, 156, "mida-reprint"))
        check_regulations(pages(args.bottling_regulations, REG_PIN, 9, "bottling-regulations"))
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        p.exit(2, f"BLOCKED: {exc}\n")
    print(json.dumps({
        "review_id": CASE, "corpus_revision": REV, **STATE,
        "act": {"number": 176, "edition": "MIDA/2021-07-01", "sha256": MIDA_PIN,
                "source_section": 2, "source_pdf_page": 18, "deleted_section": 24,
                "deletion_pdf_page": 50, "reprint_table_pdf_page": 147, "reprint_table_date": "2020-01-01"},
        "separate_regulations": {"gazette": "P.U. (A) 408/2019", "sha256": REG_PIN,
                                 "principal_regulations": "P.U. (A) 158/1977",
                                 "interpretation_amendment_pdf_page": 6,
                                 "regulation_5_3_pdf_page": 7, "act_sections": [20, 25]},
        "not_verified": ["AGC 2023 reprint PDF bytes", "A1594 amending Act PDF bytes",
                         "P.U. (B) 665/2019 commencement notice", "later law and legal effect"],
    }, indent=2))


if __name__ == "__main__":
    main()
