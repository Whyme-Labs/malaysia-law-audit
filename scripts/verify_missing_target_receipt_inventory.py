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


EXTRA_ACTS = (28, 303, 283)
EXTRA_COUNTS = {28: 3, 303: 5, 283: 6}
FULL_FINGERPRINT = "8501a4de1967f3111ce9e174e14383e17d32ee04cb9b74d48e59d6bfabb4d884"
PINS.update({
    "act28": "5ced9d88c4240a555573e4c015325a9e82b35d7dadf93928210775daddd57857",
    "act303": "8f1db143efcdef885a27b76d42c51755bdce7c4cd7125e649b20a88d3ece73ce",
    "act283": "c254919f811454483727ece0abeb62bfb7cf33b0809138ee5e0543b919b02b58",
})
EXTRA_SOURCE = {
    28: ("acts/1971/28-kootu-funds-prohibition/s-009.md", "efdbf45b72587fd72c7c67a7c5482abcd1b3c80d",
         "principal_chapter_unconfirmed"),
    303: ("acts/1984/303-islamic-family-law-federal-territory/s-135.md", "b1d1e385f9655d261eccc694045f5d0ce9992406",
          "principal_chapter_unconfirmed"),
    283: ("acts/1983/283-drug-dependants-treatment-and-rehabilitation/s-031.md", "080a77f23bbcffc1c9680fdc88e706ac61fa85ea",
          "arrangement_or_source_heading_unconfirmed"),
}
EXTRA_ROSTER = {
    28: [(11, "205", [393, 396], "repeated_said_section_designator"),
         (11, "205", [574, 577], "repeated_said_section_designator"),
         (11, "205", [643, 646], "repeated_said_section_designator")],
    303: [(3, t, [a, a+3], "section_designator_in_defined_enactment_list")
          for t, a in zip(("155", "156", "158", "159", "160"), (29, 34, 39, 44, 49))],
    283: [(3, "38", [83, 85], "outer_insertion_predecessor"),
          (3, "38A", [99, 102], "outer_inserted_label"),
          (3, "38B", [107, 110], "outer_inserted_label"),
          (7, "6B", [156, 158], "inner_38A_reference"),
          (7, "39B", [162, 165], "inner_38A_reference"),
          (7, "39A", [300, 303], "inner_38A_reference")],
}


def verify_full(receipts, context):
    base_acts = BASE_ACTS + (638,)
    require(set(receipts) == set(base_acts + EXTRA_ACTS), "complete eight-receipt set required")
    base = {act: receipts[act] for act in base_acts}
    require(verify(base, context) == 77, "prior 77-ID verification failed")
    ids = set().union(*map(set, extract_ids(base).values()))
    rows = {r["occurrence_id"]: r for r in context["results"]}
    control = receipts[28]["named_control"]
    require(control["in_frozen_occurrence_inventory"] is False
            and control["literal"] == "205" and control["span_codepoints"] == [171, 174],
            "Act 28 named control confused with frozen IDs")
    roster = receipts[303]["typed_reference_roster"]
    require([(t["kind"], t["designator"], t["in_frozen_occurrence_inventory"]) for t in roster]
            == [("part", "VI", False), ("part", "VII", False)]
            + [("section", t, True) for _, t, _, _ in EXTRA_ROSTER[303]]
            + [("paragraph", "178(n)", False)],
            "Act 303 mixed list roles changed")
    for act in EXTRA_ACTS:
        receipt = receipts[act]
        path, blob, reason = EXTRA_SOURCE[act]
        tokens = receipt["tokens"]
        require(len(tokens) == receipt["frozen_occurrences_checked"] == EXTRA_COUNTS[act],
                f"Act {act}: wrong occurrence count")
        for t, (line, literal, offsets, role) in zip(tokens, EXTRA_ROSTER[act]):
            oid = t["occurrence_id"]
            require(oid not in ids, "missing or overlapping occurrence IDs")
            if act == 283:
                require(t["line"] == line and t["quote_depth"] == (0 if line == 3 else 1),
                        "Act 283: wrong outer/inner quote depth")
                actual_role = t["printed_role"]
                cp, byte = t["token_span_codepoints"], t["token_span_utf8_bytes"]
            else:
                actual_role = t["printed_reference_role"]
                cp, byte = t["span_codepoints"], t["span_utf8_bytes"]
            require(t["literal"] == literal and actual_role == role and cp == byte == offsets,
                    f"Act {act}: printed role or literal position changed")
            r = rows.get(oid)
            require(r is not None and r["kind"] == "missing_from_snapshot"
                    and r["source"] == path and r["source_blob"] == blob
                    and r["target"] == literal and r["line"] == line
                    and r["token_span_codepoints"] == offsets and r["queue"] == "deferred"
                    and r["legal_status"] == "independent_review_pending"
                    and r["prior_review"] is None and r["ir_eligible"] is False
                    and r["automatic"] == {"status": "deferred", "reason": reason},
                    f"Act {act}: unexpected frozen identity, queue or hold")
            ids.add(oid)
    require(len(ids) == 91 and fingerprint(ids) == FULL_FINGERPRINT,
            "different complete occurrence set")
    return len(ids)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for act in BASE_ACTS:
        parser.add_argument(f"--act{act}", required=True, type=Path)
    parser.add_argument("--act638", type=Path,
                        help="include the separate Act 638 two-ID replay")
    for act in EXTRA_ACTS:
        parser.add_argument(f"--act{act}", type=Path,
                            help="include in the complete eight-receipt inventory")
    parser.add_argument("--context", required=True, type=Path)
    args = parser.parse_args()
    try:
        acts = BASE_ACTS + ((638,) if args.act638 is not None else ())
        extras = tuple(act for act in EXTRA_ACTS if getattr(args, f"act{act}") is not None)
        require(not extras or (extras == EXTRA_ACTS and 638 in acts),
                "all three additional receipt roles and Act 638 are required together")
        acts += extras
        receipts = {act: read_pinned(f"act{act}", getattr(args, f"act{act}"))
                    for act in acts}
        context = read_pinned("context", args.context)
        total = verify_full(receipts, context) if extras else verify(receipts, context)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"receipt inventory refused: {exc}\n")
    print(f"{total} distinct frozen IDs; 43 prior-review preserved + {total - 43} queue deferred")


if __name__ == "__main__":
    main()
