#!/usr/bin/env python3
"""Replay the two references in Act 593 s420 against two dated reprints."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
REV = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
ACT = "acts/1927/593-criminal-procedure-code"
SOURCE, TARGET, ALTERNATIVE = (f"{ACT}/s-{n}.md" for n in (420, 115, 256))
CASE = "inactive-02"
STATE = {"bucket": "context_review", "legal_status": "independent_review_pending", "ir_eligible": False}
PINS = {
    "older-reprint": "61bc15c41d3de04ee43ab4257aa997eaac92243c37ac9ed8a7cb676c2a7fd8b6",
    "later-reprint": "49af93b5e9310109bdd09a9aaa908a5a86319a0bd7a3c78734f69419074b11dd",
}
# Physical PDF page numbers, cross-checked with printed page labels.
EDITIONS = {
    "older-reprint": {
        "as_at": "2006-01-01", "edition_locator": "up to 1 january 2006",
        "page_count": 288, "s115": 72, "s256": 108, "s420": 175,
    },
    "later-reprint": {
        "as_at": "2018-10-01", "edition_locator": "as at 1 october 2018",
        "page_count": 358, "s115": 81, "s256": 129, "s420": 216,
    },
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def normalized(text):
    return " ".join(text.casefold().split())


def git_blob(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode("ascii") + data).hexdigest()


def has_pair(text):
    return re.search(r"\brecorded under \*?section 115 or 256 is tendered\b", normalized(text))


def check_corpus(reg, source, target, alternative):
    hits = [row for row in reg["cases"] if row["review_id"] == CASE]
    need(reg["corpus_revision"] == REV and len(hits) == 1, "frozen case identity drift")
    row = hits[0]
    need(row["instrument"] == ACT and row["source"] == SOURCE and row["line"] == 3
         and row["target"] == "115" and row["target_paths"] == [TARGET]
         and row["reason_code"] == "historical_event"
         and all(row.get(k) == v for k, v in STATE.items()) and row["ir_eligible"] is False,
         "frozen scope or review state drift")
    need(git_blob(source) == row["source_blob"]
         and hashlib.sha256(source).hexdigest() == row["source_sha256"],
         "pinned s420 corpus bytes mismatch")
    need(git_blob(target) == row["target_blob"], "pinned s115 corpus bytes mismatch")
    need(git_blob(alternative) == "51086608bc346699a87f65a002b85edd8c1168af",
         "pinned separate s256 corpus bytes mismatch")
    lines = source.decode("utf-8").splitlines()
    need(len(lines) >= 3 and lines[2].startswith("420.") and has_pair(lines[2]),
         "s420 alternatives not present on the frozen source line")
    need(re.search(r"^\s*115\.\s*\(deleted by act a1274\)\.",
                   target.decode("utf-8"), re.IGNORECASE | re.MULTILINE)
         and re.search(r"^\s*256\.\s*\(1\)", alternative.decode("utf-8"), re.MULTILINE),
         "frozen s115 deletion or s256 body missing")


def check_pdf(data, role):
    need(data.startswith(b"%PDF-") and hashlib.sha256(data).hexdigest() == PINS[role],
         f"{role}: PDF signature or SHA-256 mismatch")


def read_pages(data, role):
    out = subprocess.run(["pdftotext", "-enc", "UTF-8", "-layout", "-", "-"],
                         input=data, capture_output=True, check=True).stdout
    pages = out.decode("utf-8").removesuffix("\f").split("\f")
    ed = EDITIONS[role]
    need(len(pages) == ed["page_count"], f"{role}: wrong PDF page count")
    return {n: pages[n - 1] for n in (1, ed["s115"], ed["s256"], ed["s420"])}


def check_pages(pages, role):
    ed = EDITIONS[role]
    cover = normalized(pages[1])
    need("act 593" in cover and ed["edition_locator"] in cover
         and "commissioner of law revision, malaysia" in cover, f"{role}: edition cover mismatch")
    # Inspect s420's body, not the table of contents, adjacent rules or footnote.
    p420 = pages[ed["s420"]]
    body = re.search(r"^\s*420\.\s*(.*?)(?=^\s*421\.|^\s*\*note|\Z)",
                     p420, re.MULTILINE | re.DOTALL | re.IGNORECASE)
    need(body and has_pair(body[1]), f"{role}: s420 source alternatives missing")
    need(re.search(r"^\s*256\.\s*\(1\)", pages[ed["s256"]], re.MULTILINE),
         f"{role}: separate s256 body missing")
    p115 = pages[ed["s115"]]
    if role == "older-reprint":
        need(re.search(r"^\s*115\.\s*\(1\)\s+any magistrate may record", p115,
                       re.IGNORECASE | re.MULTILINE), "older s115 recording provision missing")
    else:
        need(re.search(r"^\s*115\.\s*\(deleted by act a1274\)\.", p115,
                       re.IGNORECASE | re.MULTILINE), "later s115 deletion marker missing")
        note = re.search(r"^\s*\*note(.*)\Z", p420, re.IGNORECASE | re.MULTILINE | re.DOTALL)
        note_text = normalized(note[1]) if note else ""
        need("section 115 has been deleted" in note_text and "act a1274" in note_text
             and "7 september 2007" in note_text and re.search(r"\bsee section 16\b", note_text),
             "later s420 editorial deletion note missing")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--corpus", type=Path, required=True)
    for role in PINS:
        p.add_argument("--" + role, type=Path, required=True)
    args = p.parse_args()
    try:
        record = json.loads((ROOT / "formal/inactive-target-review.json").read_bytes())
        check_corpus(record, *((args.corpus / f).read_bytes() for f in (SOURCE, TARGET, ALTERNATIVE)))
        for role in PINS:
            data = getattr(args, role.replace("-", "_")).read_bytes()
            check_pdf(data, role)
            check_pages(read_pages(data, role), role)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        p.exit(2, f"BLOCKED: {exc}\n")
    print(json.dumps({
        "review_id": CASE,
        "corpus_revision": REV,
        "references": {"deleted_target": "115", "separate_alternative": "256", "source": "420"},
        "older_reprint": {"as_at": EDITIONS["older-reprint"]["as_at"], "pdf_pages": [72, 108, 175]},
        "later_reprint": {"as_at": EDITIONS["later-reprint"]["as_at"], "pdf_pages": [81, 129, 216],
                          "editorial_deletion_note": {"amendment": "A1274", "section": 16,
                                                     "date_in_note": "2007-09-07"}},
        "independent_appointment_notice_checked": False,
        **STATE,
        "sha256": PINS,
        "scope": "Dated textual evidence; no saving, admissibility or current legal effect decided",
    }, indent=2))


if __name__ == "__main__":
    main()
