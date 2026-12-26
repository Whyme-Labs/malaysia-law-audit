#!/usr/bin/env python3
"""Bounded synthetic exact-key literal start relation and chain regression."""
from __future__ import annotations

from datetime import date
from hashlib import sha1
from itertools import product
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
PINS = {
    "commencement_v32.py": "06ff9a40002159205cfe7b8a067cae66e6ac5f10",
    "amendment_audit.py": "0434b647b010a621c1052b1eae3809db114a4aac",
    "amendment_context.py": "11f7a3d65917638f13524f0892f866e0b0b77df6",
    "corpus_scan.py": "ce423182fe433fbc76203b072bd5eddd277c03d3",
    "reference_context.py": "b9e52179b3b0515564f0c33d2143f824c24611d7",
    "reference_context_v30.py": "18c30f16fdcc6bcc7ac225f5268f49d8f3e21df9",
    "reference_spans.py": "7bd93099c930b1f54bcb93a287495473eeb7da16",
}
EARLIER = "earlier_start_label"
SAME = "same_start_label"
LATER = "later_start_label"
LE = (EARLIER, SAME)
OTHER = ("scope_unaligned", "unresolved_label", "incomparable_temporal_axes",
         "relative_event_unresolved")
REVERSE = {EARLIER: LATER, SAME: SAME, LATER: EARLIER, **{r: r for r in OTHER}}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def expected(a, b):
    principal_a, instrument_a, label_a = a
    principal_b, instrument_b, label_b = b
    if (principal_a, instrument_a) != (principal_b, instrument_b):
        return "scope_unaligned"
    if label_a is None or label_b is None:
        return "unresolved_label"
    axis_a, axis_b = label_a["axis"], label_b["axis"]
    if axis_a != axis_b:
        return "incomparable_temporal_axes"
    x, y = label_a["start"], label_b["start"]
    if x is None or y is None:
        return "relative_event_unresolved"
    if axis_a in ("calendar", "financial_year_start"):
        x, y = date.fromisoformat(x), date.fromisoformat(y)
    else:
        require(axis_a == "assessment_year" and type(x) is int and type(y) is int,
                "unexpected synthetic typed domain")
    return EARLIER if x < y else LATER if x > y else SAME


def verify():
    for name, pin in PINS.items():
        data = (ROOT / name).read_bytes()
        actual = sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
        require(actual == pin, f"wrong code pin: {name}")
    sys.path.insert(0, str(ROOT))
    sys.dont_write_bytecode = True
    import commencement_v32 as engine

    labels = [None]
    def add(tail, axis, start, end=None, deemed=False):
        predicate = "is deemed to have effect" if deemed else "comes into operation"
        label = engine.parse_time(predicate, tail)
        require(label is not None and (label["axis"], label["start"], label["end"], label["deemed"]) ==
                (axis, start, end, deemed), "typed synthetic parse drift")
        labels.append(label)

    for year in (2000, 2001, 2002):
        add(f"on 1 January {year}", "calendar", f"{year}-01-01")
        add(f"for the year of assessment {year}", "assessment_year", year, year)
        add(f"for the Financial Year beginning on or after 1 January {year} and subsequent Financial Years",
            "financial_year_start", f"{year}-01-01")
    add("on the coming into operation of this Act", "act_commencement", None)
    add("from 1 January 2000 to 31 December 2001", "calendar", "2000-01-01", "2001-12-31")
    add("on 1 January 2000", "calendar", "2000-01-01", deemed=True)
    add("for the year of assessment 2000 and subsequent years", "assessment_year", 2000)
    add("for the year of assessment 2000", "assessment_year", 2000, 2000, deemed=True)
    # Explicit missing-start conditions in the typed comparator domain only.
    for axis in ("calendar", "assessment_year", "financial_year_start"):
        labels.append(engine.label(axis, None, None, "synthetic_missing_start"))
    require(len(labels) == 18, "label inventory drift")

    records = list(product((1, 2), (1, 2), labels))
    tallies = dict.fromkeys(REVERSE, 0)
    relations = {}
    equal_start_distinct_metadata = 0
    for i, a in enumerate(records):
        for j, b in enumerate(records):
            actual = engine.start_relation(a[2], b[2], same_principal=a[0] == b[0],
                                           same_instrument=a[1] == b[1])
            require(actual == expected(a, b), "literal comparison disagreement")
            require(actual in tallies, "unknown status")
            relations[i, j] = actual
            tallies[actual] += 1
            if actual == SAME and a[2] != b[2]:
                equal_start_distinct_metadata += 1

    for (i, j), actual in relations.items():
        require(relations[j, i] == REVERSE[actual], "reverse relation mismatch")

    ordered_paths = strict_paths = invalid_bridge_ordered_endpoint = 0
    scope_bridge_fail = axis_bridge_fail = missing_bridge_fail = 0
    for i, j, k in product(range(len(records)), repeat=3):
        ab, bc, ac = relations[i, j], relations[j, k], relations[i, k]
        if ab in LE and bc in LE:
            ordered_paths += 1
            require(ac in LE, "nondecreasing transitivity failure")
            if ab == EARLIER or bc == EARLIER:
                strict_paths += 1
                require(ac == EARLIER, "strict transitivity failure")
        elif ac in LE:
            invalid_bridge_ordered_endpoint += 1
            if "scope_unaligned" in (ab, bc):
                scope_bridge_fail += 1
            if "incomparable_temporal_axes" in (ab, bc):
                axis_bridge_fail += 1
            if any(r in ("unresolved_label", "relative_event_unresolved") for r in (ab, bc)):
                missing_bridge_fail += 1

    require(all(tallies.values()), "status inventory not exercised")
    require(ordered_paths > 0 and strict_paths > 0 and equal_start_distinct_metadata > 0,
            "missing positive/metadata cases")
    require(scope_bridge_fail > 0 and axis_bridge_fail > 0 and missing_bridge_fail > 0,
            "missing negative bridge cases")
    return {"engine_blob": PINS["commencement_v32.py"], "label_inventory": len(labels),
            "scoped_records": len(records), "pair_cases": len(relations), "relation_counts": tallies,
            "triple_cases": len(records) ** 3, "nondecreasing_paths": ordered_paths,
            "strict_paths": strict_paths, "ordered_endpoint_with_invalid_bridge": invalid_bridge_ordered_endpoint,
            "scope_bridge_fail": scope_bridge_fail, "axis_bridge_fail": axis_bridge_fail,
            "missing_bridge_fail": missing_bridge_fail,
            "same_start_distinct_metadata_pairs": equal_start_distinct_metadata,
            "legal_replay_eligible": False}


if __name__ == "__main__":
    try:
        print(json.dumps(verify(), sort_keys=True, separators=(",", ":")))
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(2)
