#!/usr/bin/env python3
"""Check six frozen Article 17 locators; do not verify the historical PDF bytes."""
import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
REV = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
TARGET = "constitution/art-017.md"
ROWS = {
    "inactive-13": ("art-025.md", 2, "25(1)", 50),
    "inactive-14": ("art-025.md", 6, "25(1A)", 52),
    "inactive-15": ("art-025.md", 8, "25(2)", 52),
    "inactive-16": ("art-028.md", 3, "28(1)(a)", 57),
    "inactive-17": ("art-028a.md", 8, "28A(4)", 61),
    "inactive-18": ("art-043.md", 11, "43(7)", 85),
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def norm(text):
    return " ".join(text.casefold().split())


def check_locator(review_id, lines):
    _, index, clause, _ = ROWS[review_id]
    need(len(lines) >= index, f"{clause}: expected source line missing")
    source = norm(lines[index - 1])
    starts = {"inactive-13": "25. (1)", "inactive-14": "(1a)", "inactive-15": "(2)",
              "inactive-16": "(a)", "inactive-17": "(4)", "inactive-18": "(7)"}
    need(source.startswith(starts[review_id] + " "), f"{clause}: wrong clause locator")
    if review_id in ("inactive-13", "inactive-14", "inactive-15"):
        ok = re.search(r"\bcitizen by registration under article 16a or 17\b", source)
    elif review_id == "inactive-16":
        ok = (re.search(r"28\.\s*\(1\).*?for the purposes of the foregoing provisions of this chapter",
                        norm(lines[1]))
              and re.search(r"\bbefore merdeka day\b.*?shall be treated.*?"
                            r"if he was not born within the federation.*?under article 17\b", source))
    elif review_id == "inactive-17":
        ok = re.search(r"\bborn before malaysia day\b.*?not born in the territories.*?"
                       r"article 25 shall apply to him as if.*?under article 16a or 17\b", source)
    else:
        ok = re.search(r"\bcitizen by naturalization or by registration under article 17\b.*?"
                       r"shall not be appointed prime minister", source)
    need(ok, f"{clause}: historical-status wording or scope boundary missing")


def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def verify(corpus):
    reg = json.loads((ROOT / "formal/inactive-target-review.json").read_bytes())
    hits = [c for c in reg["cases"] if c["review_id"] in ROWS]
    need(reg["corpus_revision"] == REV and len(hits) == len(ROWS)
         and {c["review_id"] for c in hits} == ROWS.keys(), "unexpected frozen corpus or case membership")
    target = (corpus / TARGET).read_bytes()
    need(re.search(r"(?m)^17\.\s*\(Repealed\)\.\s*$", target.decode("utf-8")),
         "Article 17 repeal marker missing")
    for row in hits:
        i = row["review_id"]
        name, line, _, _ = ROWS[i]
        path = f"constitution/{name}"
        need(row["instrument"] == "constitution" and row["source"] == path and row["line"] == line
             and row["target"] == "17" and row["target_paths"] == [TARGET]
             and row["bucket"] == "context_review" and row["reason_code"] == "historical_status"
             and row["legal_status"] == "independent_review_pending" and row["ir_eligible"] is False,
             "historical row drift or unsupported promotion")
        raw = (corpus / path).read_bytes()
        need(blob(raw) == row["source_blob"] and blob(target) == row["target_blob"]
             and hashlib.sha256(raw).hexdigest() == row["source_sha256"],
             f"pinned corpus bytes mismatch: {path}")
        check_locator(i, raw.decode("utf-8").splitlines())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--corpus", type=Path, required=True)
    try:
        verify(p.parse_args().corpus)
    except (OSError, ValueError) as e:
        p.exit(2, f"BLOCKED: {e}\n")
    print(json.dumps({
        "corpus_revision": REV, "checked_corpus_case_ids": list(ROWS),
        "published_locators": {"edition": "2025-11-30", "repeal_page": 41, "editorial_note_page": 42,
                               "references": {i: {"clause": r[2], "pdf_page": r[3]} for i, r in ROWS.items()}},
        "not_checked": ["Eighth Schedule references", "source PDF bytes", "legal effect"],
        "source_pdf_bytes_verified": False, "bucket": "context_review",
        "legal_status": "independent_review_pending", "ir_eligible": False,
    }, indent=2))


if __name__ == "__main__":
    main()
