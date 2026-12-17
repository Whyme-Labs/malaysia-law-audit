#!/usr/bin/env python3
"""Verify the dated cross-instrument insertion in inactive-12."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
FIN = "acts/2018/812-finance"
SST = "acts/2018/806-sales-tax"
REV = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
PINS = {
    "finance": ("9ce76ceec42f4c3aa8fab6cbe1a56e1244c5b3ad6f42e68ffc668a447edcf33e", 57),
    "sales_tax": ("6431b678a30025dc4a5f8777d42e91f8409df63e0592c2e63446bec004e19233", 121),
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def norm(text):
    return " ".join(text.casefold().split())


def read_pages(path, role):
    raw = path.read_bytes()
    digest, count = PINS[role]
    need(raw.startswith(b"%PDF-") and hashlib.sha256(raw).hexdigest() == digest,
         f"{role}: PDF signature or SHA-256 mismatch")
    p = subprocess.run(["pdftotext", "-enc", "UTF-8", "-layout", "-", "-"],
                       input=raw, capture_output=True, check=True)
    pages = p.stdout.decode("utf-8").removesuffix("\f").split("\f")
    need(len(pages) == count, f"{role}: unexpected page count")
    return dict(enumerate(map(norm, pages), 1))


def check_pages(fin, tax):
    need("act 812" in fin[1] and "as at 1 june 2023" in fin[1], "wrong Act 812 edition")
    need("act 806" in tax[1] and "as at 1 january 2025" in tax[1], "wrong Act 806 edition")
    need(re.search(r"(?<!\d)41\.\s+\(deleted\)", fin[34]), "false local s41 marker missing")

    chapter = re.search(r"chapter viii amendments to the sales tax act 2018(.*)$", fin[52])
    scope = r"92\.\s+the sales tax act 2018, which is referred to as the .principal act. in this chapter"
    insertion = re.search(r"95\.\s+the principal act is amended by inserting after section 41\b", fin[53])
    need(chapter and re.search(scope, chapter[1]), "Chapter VIII principal Act binding missing")
    need(insertion and not re.search(r"\bchapter [ivxlcdm]+\b", chapter[1] + fin[53][:insertion.start()]),
         "section 95 insertion is outside the verified chapter")
    need(re.search(r"\b41a\.\s*\(1\).*?\(a\) any amount", fin[54]),
         "original inserted s41A amount missing")
    need(re.search(r"(?<!\d)41\.\s*\(1\).*?remit", tax[56]),
         "Act 806 s41 insertion anchor missing")
    need(re.search(r"\b41a\.\s*\(1\).*?\(a\) any percentage", tax[57])
         and re.search(r"\b41a act 812 01-01-2019 act a1596 01-01-2020\b", tax[120]),
         "later s41A wording or amendment table missing")


def git_blob_sha(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def check_corpus(corpus):
    register = json.loads((ROOT / "formal/inactive-target-review.json").read_bytes())
    need(register["corpus_revision"] == REV, "unexpected frozen corpus revision")
    selected = [row for row in register["cases"] if row["review_id"] == "inactive-12"]
    need(len(selected) == 1, "expected one inactive-12 row")
    row = selected[0]
    source, wrong, scope, target, inserted = (
        f"{FIN}/s-095.md", f"{FIN}/s-041.md", f"{FIN}/s-092.md",
        f"{SST}/s-041.md", f"{SST}/s-041-a.md")
    need(row["instrument"] == FIN and row["source"] == source and row["line"] == 3
         and row["target"] == "41" and row["target_paths"] == [wrong]
         and row["bucket"] == "context_exclusion" and row["reason_code"] == "wrong_instrument"
         and row["legal_status"] == "independent_review_pending" and row["ir_eligible"] is False,
         "historical row drift or unsupported promotion")
    extras = row["additional_pins"]
    need(len(extras) == 2 and {(p["path"], p["role"]) for p in extras}
         == {(scope, "chapter_principal_act"), (target, "correct_target")},
         "historical chapter-binding or target pins switched")
    pins = {source: row["source_blob"], wrong: row["target_blob"],
            inserted: "cbf283d4310f34acb0c13ac3619144028d7126a3"}
    pins.update((p["path"], p["blob"]) for p in extras)
    for rel, expected in pins.items():
        raw = (corpus / rel).read_bytes()
        need(git_blob_sha(raw) == expected, f"pinned corpus bytes mismatch: {rel}")
        if rel == source:
            need(hashlib.sha256(raw).hexdigest() == row["source_sha256"],
                 "historical source SHA-256 mismatch")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--corpus", type=Path, required=True)
    for role in PINS:
        p.add_argument("--" + role.replace("_", "-"), type=Path, required=True)
    args = p.parse_args()
    try:
        check_corpus(args.corpus)
        check_pages(read_pages(args.finance, "finance"), read_pages(args.sales_tax, "sales_tax"))
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        p.exit(2, f"BLOCKED: {exc}\n")
    print(json.dumps({
        "review_id": "inactive-12", "corpus_revision": REV,
        "binding": {"act": "812", "chapter": "VIII", "section": "92", "pdf_page": 52},
        "insertion": {"act": "812", "section": "95", "pdf_pages": [53, 54]},
        "wrong_local_target": {"act": "812", "section": "41", "pdf_page": 34},
        "correct_anchor": {"act": "806", "section": "41", "pdf_page": 56},
        "inserted_provision": {"act": "806", "section": "41A", "pdf_page": 57,
                               "amendment_table_pdf_page": 120,
                               "original_term": "amount", "later_term": "percentage"},
        "bucket": "context_exclusion", "legal_status": "independent_review_pending", "ir_eligible": False,
        "sha256": {role: pin[0] for role, pin in PINS.items()},
        "scope": "Dated textual provenance only; no assessment of legal effect",
    }, indent=2))


if __name__ == "__main__":
    main()
