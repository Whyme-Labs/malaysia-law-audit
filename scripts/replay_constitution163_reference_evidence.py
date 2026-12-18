#!/usr/bin/env python3
"""Replay the retained Article 163 reference and its separate repeal."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
CASE = "inactive-19"
REV = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
SOURCE = "constitution/art-162.md"
TARGET = "constitution/art-163.md"
PINS = {
    "reprint": "b5b3af38c6fef1a5b7a95ed0232588baece9b26beaf810643411f63be949bd9d",
    "amendment": "8fcf749e5b3ee64ce2c7310e3bc2c4e4e29d6c589133989e463c98d0302dab9e",
}
STATE = {
    "bucket": "context_review",
    "legal_status": "independent_review_pending",
    "ir_eligible": False,
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def normalized(text):
    return " ".join(text.casefold().split())


def git_blob(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode("ascii") + data).hexdigest()


def check_corpus(reg, source, target):
    rows = [row for row in reg["cases"] if row["review_id"] == CASE]
    need(reg["corpus_revision"] == REV and len(rows) == 1, "frozen case identity drift")
    row = rows[0]
    need(row["source"] == SOURCE and row["line"] == 2 and row["target"] == "163"
         and row["target_paths"] == [TARGET] and row["reason_code"] == "transitional_continuation"
         and all(row.get(k) == v for k, v in STATE.items()) and row["ir_eligible"] is False,
         "frozen scope or review state drift")
    need(git_blob(source) == row["source_blob"]
         and hashlib.sha256(source).hexdigest() == row["source_sha256"],
         "pinned Article 162 bytes mismatch")
    need(git_blob(target) == row["target_blob"], "pinned Article 163 bytes mismatch")
    lines = source.decode("utf-8").splitlines()
    need(len(lines) > 1 and lines[1].startswith("162. (1)") and "Article 163," in lines[1],
         "Article 162(1) corpus reference missing")
    need(re.search(r"^\s*163\.\s*\(repealed\)\.$",
                   target.decode("utf-8"), re.IGNORECASE | re.MULTILINE),
         "Article 163 corpus repeal marker missing")


def check_pdf(data, role):
    need(data.startswith(b"%PDF-") and hashlib.sha256(data).hexdigest() == PINS[role],
         f"{role}: PDF signature or SHA-256 mismatch")


def run(argv, data):
    env = (dict(os.environ, OMP_THREAD_LIMIT="1") if argv[0] == "tesseract" else None)
    return subprocess.run(argv, input=data, capture_output=True, check=True, env=env).stdout


def reprint_pages(data):
    extracted = run(["pdftotext", "-enc", "UTF-8", "-layout", "-", "-"], data)
    pages = extracted.decode("utf-8").removesuffix("\f").split("\f")
    need(len(pages) == 450, "unexpected English reprint page count")
    return {n: pages[n - 1] for n in (1, 310, 312, 314)}


def amendment_pages(data):
    result = {}
    for n, dpi in ((1, 175), (3, 175), (4, 200)):
        image = run(["pdftoppm", "-f", str(n), "-l", str(n), "-r", str(dpi),
                     "-singlefile", "-gray", "-"], data)
        result[n] = run(["tesseract", "stdin", "stdout", "-l", "eng", "--psm", "6"],
                        image).decode("utf-8")
    return result


def check_reprint(p):
    need("as at 15 october 2020" in normalized(p[1]), "unexpected English reprint edition")
    clause = re.search(r"^\s*162\.\s*\(1\)([^*]+\*)", p[310], re.MULTILINE)
    need(clause and "article 163*" in normalized(clause[1]), "Art 162(1) reference missing")
    need(re.search(r"^\s*163\.\s*\(repealed\)\.", p[312], re.IGNORECASE | re.MULTILINE),
         "Art 163 repeal marker missing")
    note = normalized(p[314]).split("art. 166", 1)[0]
    need("repealed art. 163 in art. 162(1)" in note
         and "reference to article 163 is retained" in note, "editorial retention note missing")


def check_amendment(p):
    title, repeal = normalized(p[1]), normalized(p[3])
    need("no. 25 of 1963" in title and "constitution (amendment) act, 1963" in title
         and re.search(r"remaining provisions\W+29th august, 1963", title),
         "original Act number, title or commencement locator missing")
    need("8. the provisions of the constitution" in repeal
         and "schedule to this" in repeal and "hereby repealed" in repeal,
         "s8 Schedule cross-reference missing")
    # Check adjacent rows separately: layout OCR can read the right column
    # before the wrapped left-column 'and 165'. Anchor to the next heading.
    schedule = normalized(p[4])
    row162 = re.search(r"\barticle 162\b(.*?)\barticles 163\b", schedule)
    row163 = re.search(r"\barticles 163\b(.*?)\barticle 166\b", schedule)
    need(row162 and "(4)" in row162[1] and "without prejudice" in row162[1]
         and "order made under the clause" in row162[1],
         "separate Art 162(4) saving row missing")
    need(row163 and row163[1].startswith(", 164 ") and "and 165" in row163[1]
         and "whole of these articles" in row163[1]
         and "without prejudice" not in row163[1],
         "whole-repeal row for Arts 163–165 missing or mixed with saving")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for role in ("corpus", *PINS):
        p.add_argument("--" + role, type=Path, required=True)
    args = p.parse_args()
    try:
        reg = json.loads((ROOT / "formal/inactive-target-review.json").read_bytes())
        check_corpus(reg, (args.corpus / SOURCE).read_bytes(), (args.corpus / TARGET).read_bytes())
        reprint, amendment = args.reprint.read_bytes(), args.amendment.read_bytes()
        check_pdf(reprint, "reprint")
        check_pdf(amendment, "amendment")
        check_reprint(reprint_pages(reprint))
        check_amendment(amendment_pages(amendment))
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        p.exit(2, f"BLOCKED: {exc}\n")
    print(json.dumps({
        "review_id": CASE,
        "corpus_revision": REV,
        "reprint": {"as_at": "2020-10-15", "retained_reference_pdf_page": 310,
                    "repeal_marker_pdf_page": 312, "editorial_retention_note_pdf_page": 314},
        "amendment": {"act": "25/1963", "section": 8, "date": "1963-08-29",
                      "pdf_pages": [1, 3, 4], "whole_repeal_articles": [163, 164, 165],
                      "separate_order_saving_clause": "162(4)"},
        **STATE,
        "sha256": PINS,
        "scope": "Dated textual evidence only; no grant, revival or present legal effect decided",
    }, indent=2))


if __name__ == "__main__":
    main()
