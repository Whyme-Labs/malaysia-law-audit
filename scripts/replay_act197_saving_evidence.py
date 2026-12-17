#!/usr/bin/env python3
"""Read-only source replay for inactive-04. No finding of legal effect."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

PINNED = {
    "reprint": "e89014870637b393b1ba27e27815139ed9f232ba54714ea8cf028c4a9c50f9d4",
    "amendment": "61408dc258ef4afd4dee97cb3be689d700ac4e785691bd97f1fb3394be8591a0",
    "notice": "695c903c4e0282063565b566b934f0bf643e2733697c289113416baa63bf8782",
}
REGISTER = Path(__file__).resolve().parents[1] / "formal" / "inactive-target-review.json"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def read_pages(path, role):
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == PINNED[role], f"{role}: PDF SHA-256 mismatch")
    require(raw.startswith(b"%PDF-"), f"{role}: PDF signature missing")
    # Parse the exact checked bytes, not a path that can change after hashing.
    process = subprocess.run(
        ["pdftotext", "-enc", "UTF-8", "-layout", "-", "-"], input=raw, capture_output=True, check=True)
    pages = process.stdout.decode("utf-8").removesuffix("\f").split("\f")
    require(len(pages) == {"reprint": 25, "amendment": 4, "notice": 2}[role],
            f"{role}: unexpected page count")
    return [" ".join(page.casefold().split()) for page in pages]


def replay(reprint, amendment, notice):
    records = json.loads(REGISTER.read_bytes())["cases"]
    selected = [c for c in records if c["review_id"] == "inactive-04"]
    require(len(selected) == 1, "expected one historical inactive-04 record")
    c = selected[0]
    require(c["instrument"] == "acts/1956/197-registration-of-businesses"
            and c["source"].endswith("/s-012.md") and c["target"] == "10"
            and c["bucket"] == "context_review" and c["reason_code"] == "express_saving"
            and c["legal_status"] == "independent_review_pending" and c["ir_eligible"] is False,
            "historical row drift or unsupported promotion")

    r = read_pages(reprint, "reprint")
    require("as at 1 june 2017" in r[0], "unexpected reprint title date")
    require(re.search(r"(?<!\d)10\.\s*\(deleted by act a1476\)", r[13]),
            "section 10 deletion marker missing from reprint p14")
    require(re.search(r"(?<!\d)12\.\s*\(1\).*?\(c\).*?registrar under section 10", r[14]),
            "section 12(1)(c) target reference missing from reprint p15")

    a = read_pages(amendment, "amendment")
    require("act a1476" in a[0] and "5 january 2015" in a[1],
            "unexpected amending Act or publication date")
    require(re.search(r"3\.\s+the principal act.*?deleting sections 3,\s*9,\s*10\s+and\s+14", a[3]),
            "section 3 deletion missing from A1476 p4")
    require(re.search(r"4\.\s+any act.*?pending or existing.*?immediately before.*?coming into operation", a[3]),
            "section 4 saving boundary missing from A1476 p4")

    n = read_pages(notice, "notice")
    require("p.u. (b) 54" in n[0] and "26 january 2017" in n[0],
            "unexpected Gazette number or date")
    require("subsection 1(2)" in n[1] and "act a1476" in n[1] and "appoints 31 january 2017" in n[1],
            "A1476-specific appointment missing from the notice")
    return {
        "review_id": c["review_id"], "bucket": c["bucket"],
        "legal_status": c["legal_status"], "ir_eligible": c["ir_eligible"],
        "reprint": {"edition": "2017-06-01", "deleted_target": "10", "target_page": 14,
                    "textual_reference": "12(1)(c)->10", "source_page": 15, "sha256": PINNED["reprint"]},
        "amending_act": {"identifier": "A1476", "published": "2015-01-05", "deletion_section": 3,
                         "saving_section": 4, "page": 4, "sha256": PINNED["amendment"]},
        "commencement": {"notice": "P.U. (B) 54/2017", "gazetted": "2017-01-26",
                         "date_appointed": "2017-01-31", "page": 2, "sha256": PINNED["notice"]},
        "saving_scope": "Specified matters pending or existing immediately before commencement",
        "scope": "Dated textual evidence only; no determination of applicability to any matter",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for role in PINNED:
        parser.add_argument("--" + role, type=Path, required=True)
    args = parser.parse_args()
    try:
        result = replay(args.reprint, args.amendment, args.notice)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(2, f"BLOCKED: {exc}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
