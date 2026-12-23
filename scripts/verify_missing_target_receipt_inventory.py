"""Verify the frozen missing-target source-role receipt inventory.

This read-only tool verifies the previously established receipt bytes and
their exact, disjoint context IDs. It does not replay source documents,
determine legal effect, or change any queue or coverage.
"""
import argparse
import hashlib
import json
from pathlib import Path

PINS = {
    "act860": "308ed52f58ef1917268b3675b31aa04c08cd71cde4e7a80d0c4bf841aef24a49",
    "act720": "b2ff9aa14ac8546b3f614fc42bd519cf0b2a05290637b75d78e4c8f99f625962",
    "act851": "557ee40404b62787ba698a31e59a0e49837c8376323fabb8843a142fbc5add52",
    "act274": "5d3f461152a3a43c90b2a42ce484e8a2105f953593a2d99eb3e57b495b37c757",
    "act638": "913fd26d9ef51bd0352c2be946e34b5ddb02cd802eb97d63d9e3294c6f0e0bce",
    "context": "ae22b9c89ff9023ed9d16cb5566738b1e5641ea39083cb27c60954a13c4d6a6a",
}
BASE_ACTS = (860, 720, 851, 274)
COUNTS = {860: 43, 720: 15, 851: 2, 274: 15, 638: 2}
BASE_FINGERPRINT = "a84e3e25b0c6d56081a3ba77caf048c7099449db496970576cb6040dc3134314"
EXTENDED_FINGERPRINT = "a96c4cdf4e2080f22905498894e0cc1efdd8e701d1f67b48d102f81c0428ade8"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_pinned(role, path):
    raw = Path(path).read_bytes()
    require(hashlib.sha256(raw).hexdigest() == PINS[role],
            f"{role}: byte identity mismatch")
    return json.loads(raw)


def extract_ids(receipts):
    a, b, c, d = (receipts[act] for act in BASE_ACTS)
    groups = {
        860: [t["occurrence_id"] for row in a["items"] for t in row["tokens"]],
        720: [t["occurrence_id"] for row in b["sections"] for t in row["tokens"]],
        851: [row["frozen_occurrence_id"] for row in c["branches"]],
        274: [row["occurrence_id"] for row in d["occurrences"]],
    }
    if 638 in receipts:
        tokens = receipts[638]["tokens"]
        require([(t["literal"], t["printed_reference_role"]) for t in tokens]
                == [("16", "explicitly_excepted_section_designator"),
                    ("17", "explicitly_excepted_section_designator")],
                "unexpected Act 638 receipt roles")
        groups[638] = [t["occurrence_id"] for t in tokens]
    return groups


def fingerprint(ids):
    return hashlib.sha256("".join(i + "\n" for i in sorted(ids)).encode()).hexdigest()


def verify(receipts, context):
    expected_acts = set(BASE_ACTS) | ({638} if 638 in receipts else set())
    require(set(receipts) == expected_acts, "unexpected receipt set")
    groups = extract_ids(receipts)
    ids = set().union(*map(set, groups.values()))
    require(all(len(groups[act]) == COUNTS[act] for act in expected_acts)
            and len(ids) == sum(COUNTS[act] for act in expected_acts),
            "missing or overlapping occurrence IDs")
    base_ids = set().union(*(set(groups[act]) for act in BASE_ACTS))
    require(fingerprint(base_ids) == BASE_FINGERPRINT, "different base occurrence set")
    if 638 in groups:
        require(fingerprint(ids) == EXTENDED_FINGERPRINT, "different extended occurrence set")
    rows = context["results"]
    index = {r["occurrence_id"]: r for r in rows}
    require(len(rows) == len(index), "duplicate frozen context IDs")
    for act, group in groups.items():
        queue = "prior_review_preserved" if act == 860 else "deferred"
        for oid in group:
            r = index.get(oid)
            require(r is not None and r["kind"] == "missing_from_snapshot"
                    and f"/{act}-" in r["source"] and r["queue"] == queue
                    and r["ir_eligible"] is False and r["automatic"] == {
                        "status": "deferred", "reason": "principal_chapter_unconfirmed"
                    }, "unexpected frozen queue or status")
    return len(ids)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for act in BASE_ACTS:
        parser.add_argument(f"--act{act}", required=True, type=Path)
    parser.add_argument("--act638", type=Path,
                        help="include the separate Act 638 two-ID replay")
    parser.add_argument("--context", required=True, type=Path)
    args = parser.parse_args()
    try:
        acts = BASE_ACTS + ((638,) if args.act638 is not None else ())
        receipts = {act: read_pinned(f"act{act}", getattr(args, f"act{act}"))
                    for act in acts}
        total = verify(receipts, read_pinned("context", args.context))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"receipt inventory refused: {exc}\n")
    print(f"{total} distinct frozen IDs; 43 prior-review preserved + {total - 43} queue deferred")


if __name__ == "__main__":
    main()
