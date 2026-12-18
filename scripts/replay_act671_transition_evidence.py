#!/usr/bin/env python3
"""Replay dated evidence for Act 671's retained section 68 reference."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
REV = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
ACT = "acts/2007/671-capital-markets-and-services"
SOURCE, TARGET = (f"{ACT}/s-{n:03}.md" for n in (384, 68))
CASE = "inactive-10"
STATE = {"bucket": "context_review", "legal_status": "independent_review_pending", "ir_eligible": False}
PINS = {
    "original": "f65b7ac0c5bb7f6350dd0312756b8dbe2731054ab31c2c588b98157c2c199452",
    "updated": "a37182b2a1532511561bbd269e7058dce658c56086c58087271d810bdb4c3fb9",
    "notice": "a69c16f518726e6fb279cf00d81b7d8c514583ebfe9dcfa1d9bd63378d0044a5",
}
PAGES = {"original": (1, 86, 311, 313), "updated": (1, 136, 547, 550), "notice": (1,)}
PAGE_COUNTS = {"original": 346, "updated": 607, "notice": 1}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def norm(text):
    return " ".join(text.casefold().split())


def git_blob(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode("ascii") + data).hexdigest()


def check_corpus(reg, source, target):
    hits = [row for row in reg["cases"] if row["review_id"] == CASE]
    need(reg["corpus_revision"] == REV and len(hits) == 1, "frozen case identity drift")
    row = hits[0]
    need(row["source"] == SOURCE and row["line"] == 59 and row["target"] == "68"
         and row["instrument"] == ACT and row["target_paths"] == [TARGET]
         and row["reason_code"] == "transitional_licence"
         and all(row.get(k) == v for k, v in STATE.items()) and row["ir_eligible"] is False,
         "frozen scope or review state drift")
    need(git_blob(source) == row["source_blob"]
         and hashlib.sha256(source).hexdigest() == row["source_sha256"],
         "pinned s384 corpus bytes mismatch")
    need(git_blob(target) == row["target_blob"], "pinned s68 corpus bytes mismatch")
    need(re.search(r"(?im)^[ \t]*68\.\s*\(deleted by act a1406\)\.", target.decode("utf-8")),
         "corpus s68 deletion marker missing")
    lines = source.decode("utf-8").splitlines()
    need(len(lines) >= 59 and lines[58].startswith("(a) "), "frozen s384 clause line missing")
    return norm(lines[58])


def check_pdf(data, role):
    need(data.startswith(b"%PDF-") and hashlib.sha256(data).hexdigest() == PINS[role],
         f"{role}: PDF signature or SHA-256 mismatch")


def read_pages(data, role):
    raw = subprocess.run(["pdftotext", "-enc", "UTF-8", "-layout", "-", "-"],
                         input=data, capture_output=True, check=True).stdout
    pages = raw.decode("utf-8").removesuffix("\f").split("\f")
    need(len(pages) == PAGE_COUNTS[role], f"{role}: PDF page count mismatch")
    return {i: pages[i - 1] for i in PAGES[role]}


def check_principal(pages, role):
    cover = norm(pages[1])
    need("act 671" in cover, f"{role}: wrong principal Act")
    if role == "original":
        need("as at 28 september 2007" in cover, "original cover date missing")
        old = re.search(r"(?ims)^[ \t]*68\.\s*\(1\)(.*?)(?=^[ \t]*\(2\)|\Z)", pages[86])
        need(old and "shall expire twelve months" in norm(old[1]), "older s68 duration clause missing")
    else:
        need("as at 5 february 2024" in cover and "not an authentic text" in cover,
             "AGC updated edition date or disclaimer missing")
        need(re.search(r"(?im)^[ \t]*68\.\s*\(deleted by act a1406\)\.", pages[136]),
             "updated principal s68 deletion marker missing")
    start_page, child_page = PAGES[role][2:]
    start = re.search(r"(?ims)^[ \t]*384\.\s*\(1\)(.*?)(?=^[ \t]*\(b\)|\Z)", pages[start_page])
    need(start and "immediately before the effective date" in norm(start[1])
         and "be deemed to hold" in norm(start[1]), f"{role}: s384 transitional parent missing")
    sub6 = re.search(r"(?ims)^[ \t]*\(6\)(.*?)(?=^[ \t]*\(7\)|\Z)", pages[child_page])
    need(sub6, f"{role}: s384(6) missing")
    clause_a = re.search(r"(?ims)^[ \t]*(\(a\).*?)(?=^[ \t]*\(b\)|\Z)", sub6[1])
    need(clause_a, f"{role}: s384(6)(a) missing")
    intro = norm(sub6[1][:clause_a.start()])
    clause = norm(clause_a[1])
    need("by notice in writing" in intro and "referred to in subsection (1)" in intro,
         f"{role}: notice or existing-holder condition missing")
    need(clause.startswith("(a) notwithstanding section 68,") and "date of expiry" in clause
         and "deemed to hold by virtue of subsection (1)" in clause,
         f"{role}: s384(6)(a) does not retain scoped expiry wording")
    return clause


def check_notice(pages):
    text = norm(pages[1])
    need("p.u.(b) 518/2011" in text and "act a1406" in text
         and "appointment of date of coming into operation" in text,
         "wrong appointment notice identity")
    need(re.search(r"appoints 3 october 2011\b.*?all the provisions of the act\b"
                   r".*?except paragraph 25\(a\)", text),
         "appointment date or express exception missing")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--corpus", type=Path, required=True)
    for role in PINS:
        p.add_argument("--" + role, type=Path, required=True)
    args = p.parse_args()
    try:
        reg = json.loads((ROOT / "formal/inactive-target-review.json").read_bytes())
        source_line = check_corpus(reg, (args.corpus / SOURCE).read_bytes(),
                                   (args.corpus / TARGET).read_bytes())
        docs = {}
        for role in PINS:
            data = getattr(args, role).read_bytes()
            check_pdf(data, role)
            docs[role] = read_pages(data, role)
        check_principal(docs["original"], "original")
        need(check_principal(docs["updated"], "updated") == source_line,
             "updated s384(6)(a) does not match the frozen source line")
        check_notice(docs["notice"])
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        p.exit(2, f"BLOCKED: {exc}\n")
    print(json.dumps({
        "review_id": CASE, "corpus_revision": REV, "updated_clause_matches_corpus": True,
        "original": {"as_at": "2007-09-28", "duration_page": 86, "transition_pages": [311, 313]},
        "agc_updated": {"as_at": "2024-02-05", "deletion_page": 136, "transition_pages": [547, 550],
                        "disclaims_authentic_text": True},
        "notice": {"number": "P.U.(B) 518/2011", "appointment_date_in_notice": "2011-10-03",
                   "exception_in_notice": "paragraph 25(a)", "pdf_page": 1},
        "not_checked": ["original A1406 gazette", "later SC consolidated PDF bytes", "legal effect"],
        "sha256": PINS, **STATE,
        "scope": "Dated source evidence only; no licence status or effect of a notice decided",
    }, indent=2))


if __name__ == "__main__":
    main()
