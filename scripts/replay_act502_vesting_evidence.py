#!/usr/bin/env python3
"""Replay dated evidence for inactive-09, not an assessment of legal effect."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

# Official SKM 2021 (502) and 2023 (665) editions; PPJ-hosted 2017 Gazette bundle.
PINS = {
    "act502": ("d6c7f6cf58cd7c69f9bab75f5add08e2756792e39a901b40172ce6088de472c9", 103),
    "act665": ("370c1c24dd3629d2ff9ce408df1cac46a6bec8f113c0749890d9d442d3defbb3", 62),
    "vesting_order": ("47770d0d3b58b532cc8ba46f0cd1b34e1ff84947c0aba2387f8fb432ce8db7f7", 45),
}
REGISTER = Path(__file__).resolve().parents[1] / "formal" / "inactive-target-review.json"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pdf_pages(path, role):
    raw = path.read_bytes()
    digest, count = PINS[role]
    require(raw.startswith(b"%PDF-") and hashlib.sha256(raw).hexdigest() == digest,
            f"{role}: PDF signature or SHA-256 mismatch")
    # Parse the exact bytes verified above rather than reopening their path.
    proc = subprocess.run(["pdftotext", "-enc", "UTF-8", "-layout", "-", "-"],
                          input=raw, capture_output=True, check=True)
    pages = proc.stdout.decode("utf-8").removesuffix("\f").split("\f")
    require(len(pages) == count, f"{role}: unexpected page count")
    return dict(enumerate(pages, 1))


def norm(page):
    return " ".join(page.casefold().split())


def check_scope(act502, act665, order):
    require("act 502" in norm(act502[1]) and "as at 1 october 2021" in norm(act502[1]),
            "wrong Act 502 edition")
    require(re.search(r"(?<!\d)3\.\s*\(deleted by act a1297\)", norm(act502[17])),
            "Act 502 s3 deletion marker missing")
    require(re.search(r"(?<!\d)95\.\s*\(1\).*?\(2\).*?section 3a.*?1948.*?shall continue",
                      norm(act502[94]))
            and re.search(r"established under \*?section 3\.", norm(act502[95])),
            "Act 502 s95(2) historical reference missing")
    require(re.search(r"^\s*3\s+act a928.*\n\s*act a963.*\n\s*act a1297\s+01-01-2008\b",
                      act502[99], re.I | re.M),
            "Act 502 s3 amendment-table date missing")

    require("act 665" in norm(act665[1]) and "as at 1 october 2023" in norm(act665[1]),
            "wrong Act 665 edition")
    require(re.search(r"(?<!\d)3\.\s*\(1\) a body corporate", norm(act665[11])),
            "different Act's s3 establishment clause missing")
    require(re.search(r"(?<!\d)5\.\s*\(1\).*?vesting date", norm(act665[12]))
            and "as specified by the minister in such order" in norm(act665[13])
            and re.search(r"\(2\)\s*every power, function and duty of the transferor",
                          norm(act665[13])),
            "Act 665 s5(1) order boundary or distinct s5(2) missing")

    require("government gazette" in norm(order[1]) and "14hb november 2017" in norm(order[1]),
            "wrong Gazette issue")
    require(re.search(r"p\.u\. \(a\) 345", norm(order[4]))
            and "act 665" in norm(order[4])
            and re.search(r"vesting date\s+2\..*?1 january 2008.*?section 5"
                          r".*?government of malaysia on the land specified in the schedule",
                          norm(order[4])),
            "vesting order date or land-specific scope missing")
    schedule = re.search(r"(?is)list of land(.*?)made 31 october 2017", order[5])
    require(schedule and len(re.findall(r"^\s*\d+\.\s", schedule[1], re.M)) == 1,
            "expected exactly one scheduled land entry in this order")


def replay(paths):
    selected = [c for c in json.loads(REGISTER.read_bytes())["cases"]
                if c["review_id"] == "inactive-09"]
    require(len(selected) == 1, "expected one historical inactive-09 record")
    c = selected[0]
    instrument = "acts/1993/502-co-operative-societies"
    require(c["instrument"] == instrument and c["source"] == f"{instrument}/s-095.md"
            and c["target"] == "3" and c["target_paths"] == [f"{instrument}/s-003.md"]
            and c["bucket"] == "context_review" and c["reason_code"] == "transitional_continuation"
            and c["legal_status"] == "independent_review_pending" and c["ir_eligible"] is False,
            "historical row drift or unsupported promotion")

    check_scope(*(pdf_pages(paths[role], role) for role in PINS))
    return {
        "review_id": c["review_id"], "bucket": c["bucket"],
        "legal_status": c["legal_status"], "ir_eligible": c["ir_eligible"],
        "retained_reference": {"act": "502", "source": "95(2)", "deleted_target": "3",
                               "deletion_authority": "A1297", "pages": [17, 94, 95, 99]},
        "separate_instrument": {"act": "665", "sections": ["3", "5(1)", "5(2)"],
                                "pages": [11, 12, 13]},
        "vesting_order": {"instrument": "P.U. (A) 345/2017", "gazetted": "2017-11-14",
                          "vesting_date": "2008-01-01", "pages": [4, 5],
                          "scope": "Government property, rights and liabilities in scheduled land",
                          "scheduled_land_entries": 1},
        "sha256": {role: pin[0] for role, pin in PINS.items()},
        "limits": "Corroborating editions only; no general succession or legal effect determined",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for role in PINS:
        parser.add_argument("--" + role.replace("_", "-"), type=Path, required=True)
    try:
        result = replay(vars(parser.parse_args()))
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(2, f"BLOCKED: {exc}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
