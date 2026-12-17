#!/usr/bin/env python3
"""Verify dated Act 530 source identities and locators, not legal effect."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
ACT = Path("acts/1960/530-land-group-settlement-areas")
CORPUS_REVISION = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
PINS = {
    "reprint": ("fa20d7ce27669fdac1401ebd26ccf4fbc7bd376bacbfbf81122d647077c30851", 39),
    "amendment": ("caeff8f0d2a693a37a829a63fa88e993be397f132ce8ee0a5d4fe82382709df4", 5),
}
CASES = {
    "inactive-05": ("s-046.md", 21, "transitional_continuation"),
    "inactive-06": ("s-048.md", 169, "schedule_context"),
}


def need(condition, message):
    if not condition:
        raise ValueError(message)


def norm(text):
    return " ".join(text.casefold().split())


def read_pdf(path, role):
    raw = path.read_bytes()
    sha, count = PINS[role]
    need(raw.startswith(b"%PDF-") and hashlib.sha256(raw).hexdigest() == sha,
         f"{role}: PDF signature or SHA-256 mismatch")
    result = subprocess.run(["pdftotext", "-enc", "UTF-8", "-layout", "-", "-"],
                            input=raw, capture_output=True, check=True)
    parts = result.stdout.decode("utf-8").removesuffix("\f").split("\f")
    need(len(parts) == count, f"{role}: unexpected PDF page count")
    return dict(enumerate(map(norm, parts), 1))


def check_pages(r, a):
    need("act 530" in r[1] and "as at 1 november 2018" in r[1], "wrong Act 530 edition")
    need("16. (deleted by act a1176)" in r[14] and "16 act a1176 27-12-2002" in r[38],
         "s16 deletion marker or reprint table date missing")
    need("act a1176" in a[1] and "26 december 2002" in a[2] and "[act 530]" in a[3]
         and re.search(r"deletion of section 16\s+6\..*?deleting section 16\.", a[4]),
         "A1176 publication, principal Act or enacted deletion missing")
    need(re.search(r"46\. \(1\).*?occupied in expectation of title", r[29])
         and re.search(r"\(6\) until.*?subsection 79\(2\).*?\(c\) section 16 shall continue", r[30]),
         "s46(6)(c) or its continuation condition missing")
    need(re.search(r"\(d\).*?modifications specified in the second schedule", r[27])
         and re.search(r"second schedule\s+\[subsection 38\(2\)\].*?"
                       r"4\. \(1\) except in sections 16 and 18", r[36]),
         "source is not the linked Second Schedule paragraph")
    body48 = re.search(r"right of way 48\.\s+(.*)$", r[31])
    need(body48 and "section 18" in body48[1] and "section 16" not in body48[1],
         "body of s48 does not match its distinct s18 reference")


def blob_sha(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def check_corpus_locations(p46, p48):
    need(norm(p46[20]).startswith("(c) section 16 shall continue"), "historical s46 row shifted")
    num = CASES["inactive-06"][1]
    schedule_markers = [i for i, line in enumerate(p48[:num - 1], 1)
                        if norm(line) == "second schedule"]
    need(len(schedule_markers) == 1
         and "[subsection 38(2)]" in map(norm, p48[schedule_markers[0]:num - 1])
         and norm(p48[num - 1]).startswith("4. (1) except in sections 16 and 18"),
         "pinned s-048.md row is outside its Second Schedule scope")


def check_corpus(corpus):
    register = json.loads((ROOT / "formal/inactive-target-review.json").read_bytes())
    need(register["corpus_revision"] == CORPUS_REVISION, "unexpected frozen corpus revision")
    rows = [c for c in register["cases"] if c["review_id"] in CASES]
    need(len(rows) == len(CASES) and {x["review_id"] for x in rows} == CASES.keys(),
         "expected each historical reference exactly once")
    target = ACT / "s-016.md"
    raw_target = (corpus / target).read_bytes()
    need("16. (deleted by act a1176)" in norm(raw_target.decode("utf-8")),
         "pinned s16 deletion marker missing")
    source_lines = {}
    for c in rows:
        name, line, reason = CASES[c["review_id"]]
        rel = ACT / name
        need(c["instrument"] == ACT.as_posix() and c["source"] == rel.as_posix()
             and c["line"] == line and c["target"] == "16"
             and c["target_paths"] == [target.as_posix()]
             and c["bucket"] == "context_review" and c["reason_code"] == reason
             and c["legal_status"] == "independent_review_pending" and c["ir_eligible"] is False,
             "historical row drift or unsupported promotion")
        raw = (corpus / rel).read_bytes()
        need(blob_sha(raw) == c["source_blob"] and hashlib.sha256(raw).hexdigest() == c["source_sha256"]
             and blob_sha(raw_target) == c["target_blob"], f"pinned corpus bytes mismatch: {name}")
        source_lines[name] = raw.decode("utf-8").splitlines()
    check_corpus_locations(source_lines["s-046.md"], source_lines["s-048.md"])
    return register["corpus_revision"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("corpus", *PINS):
        parser.add_argument("--" + arg, required=True, type=Path)
    args = parser.parse_args()
    try:
        revision = check_corpus(args.corpus)
        check_pages(read_pdf(args.reprint, "reprint"), read_pdf(args.amendment, "amendment"))
    except (OSError, ValueError, IndexError, subprocess.CalledProcessError) as exc:
        parser.exit(2, f"BLOCKED: {exc}\n")
    print(json.dumps({
        "corpus_revision": revision,
        "act530": {"edition": "2018-11-01", "target": "16", "target_pdf_page": 14,
                   "amendment_table_pdf_page": 38, "table_date": "2002-12-27"},
        "a1176": {"gazette_publication": "2002-12-26", "deletion_section": 6, "pdf_page": 4},
        "references": {
            "inactive-05": {"source": "46(6)(c)", "pdf_page": 30},
            "inactive-06": {"source": "Second Schedule paragraph 4(1) under 38(2)", "pdf_page": 36},
        },
        "body_section_48": {"target": "18", "pdf_page": 31},
        "bucket": "context_review", "legal_status": "independent_review_pending", "ir_eligible": False,
        "sha256": {role: pin[0] for role, pin in PINS.items()},
        "limits": "Textual provenance only; no assessment of commencement instrument or legal effect",
    }, indent=2))


if __name__ == "__main__":
    main()
