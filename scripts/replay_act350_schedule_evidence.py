#!/usr/bin/env python3
"""Check the Act 350 omitted schedule attachment marker, not legal effect."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
ACT = "acts/1966/350-children-and-young-persons-employment"
REV = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
PIN = "f0a607d1ef4452ee46288cb603acefa7bf4c469e59d2260a6858e687ba090ba9"
MARKER = "[section 17]"


def need(ok, message):
    if not ok:
        raise ValueError(message)


def norm(text):
    return " ".join(text.casefold().split())


def omitted_second_schedule_marker(lines, index):
    """Recognize only this standalone label within these schedule boundaries."""
    visible = [(i, norm(line)) for i, line in enumerate(lines) if line.strip()]
    values = [value for _, value in visible]
    # Multiple candidate labels are ambiguous, not evidence of the known shape.
    if values.count(MARKER) != 1:
        return False
    pos = values.index(MARKER)
    return (
        pos > 0
        and visible[pos][0] == index
        and values[pos - 1:pos + 3] == ["second schedule", MARKER, "(omitted)", "third schedule"]
    )


def read_pdf(path):
    raw = path.read_bytes()
    need(raw.startswith(b"%PDF-") and hashlib.sha256(raw).hexdigest() == PIN,
         "reprint: PDF signature or SHA-256 mismatch")
    p = subprocess.run(["pdftotext", "-enc", "UTF-8", "-layout", "-", "-"],
                       input=raw, capture_output=True, check=True)
    pages = p.stdout.decode("utf-8").removesuffix("\f").split("\f")
    need(len(pages) == 24, "unexpected Act 350 PDF page count")
    return dict(enumerate(pages, 1))


def check_pages(pages):
    cover, body = norm(pages[1]), norm(pages[15])
    need("act 350" in cover and "as at 1 october 2019" in cover, "unexpected reprint edition")
    need(re.search(r"(?<!\d)17\.\s*\(omitted\)", body), "s17 omission marker missing")
    s18 = re.search(r"^18\.\s+(.*?)(?=^\s*\*note\b|\Z)", pages[15], re.I | re.M | re.S)
    need(s18 and not re.search(r"\bsection\s+17\b", norm(s18[1])),
         "s18 body is not separate from the scheduled s17 label")
    schedule = pages[16].splitlines()
    markers = [i for i, line in enumerate(schedule) if norm(line) == MARKER]
    need(len(markers) == 1 and omitted_second_schedule_marker(schedule, markers[0]),
         "omitted Second Schedule body/label boundary missing")
    need(re.search(r"\(3\) the regulations contained in the third schedule", body)
         and re.search(r"third schedule\s+children and young persons \(employment\) regulations 1966",
                       norm(pages[16])),
         "distinct Third Schedule comparator missing")


def check_corpus(corpus):
    r = json.loads((ROOT / "formal/inactive-target-review.json").read_bytes())
    rows = [c for c in r["cases"] if c["review_id"] == "inactive-07"]
    need(r["corpus_revision"] == REV and len(rows) == 1, "unexpected frozen corpus or case identity")
    c = rows[0]
    source, target = f"{ACT}/s-018.md", f"{ACT}/s-017.md"
    need(c["instrument"] == ACT and c["source"] == source and c["line"] == 13
         and c["target"] == "17" and c["target_paths"] == [target]
         and c["bucket"] == "context_exclusion" and c["reason_code"] == "omitted_schedule"
         and c["legal_status"] == "independent_review_pending" and c["ir_eligible"] is False,
         "historical row drift or unsupported promotion")
    for rel, pin in ((source, c["source_blob"]), (target, c["target_blob"])):
        raw = (corpus / rel).read_bytes()
        need(hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest() == pin,
             f"pinned corpus bytes mismatch: {rel}")
        if rel == source:
            need(hashlib.sha256(raw).hexdigest() == c["source_sha256"]
                 and omitted_second_schedule_marker(raw.decode("utf-8").splitlines(), c["line"] - 1),
                 "pinned corpus attachment-marker scope mismatch")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--corpus", required=True, type=Path)
    p.add_argument("--reprint", required=True, type=Path)
    args = p.parse_args()
    try:
        check_corpus(args.corpus)
        check_pages(read_pdf(args.reprint))
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        p.exit(2, f"BLOCKED: {exc}\n")
    print(json.dumps({
        "review_id": "inactive-07", "corpus_revision": REV,
        "edition": "2019-10-01", "sha256": PIN,
        "source_locator": {"owner": "Second Schedule", "role": "omitted_schedule_attachment_label",
                           "page": 16, "label_target": "17", "corpus_row": 13},
        "separate_s18_body_page": 15,
        "comparator": {"source": "15(3)", "source_page": 15, "schedule": "Third Schedule", "page": 16},
        "bucket": "context_exclusion", "legal_status": "independent_review_pending", "ir_eligible": False,
        "scope": "Dated textual evidence only; no legal classification changed",
    }, indent=2))


if __name__ == "__main__":
    main()
