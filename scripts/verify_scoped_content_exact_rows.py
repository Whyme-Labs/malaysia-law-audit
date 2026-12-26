#!/usr/bin/env python3
"""Independent bounded regression of scoped exact row output and refusal."""
from __future__ import annotations

from hashlib import sha1
from itertools import product
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
ENGINE_BLOB = "b05e928682060bf359af156d4142064de88439a7"
OLD = ("an", "operator")
NEW = ("a", "takaful", "operator")
ROWS = (
    (), ("an",), ("operator",), ("a",), ("takaful",), ("x",), ("y",),
    OLD, NEW, OLD + OLD, ("x",) + OLD, OLD + ("x",),
    NEW + OLD, OLD + NEW, ("an", "x", "operator"), ("an", "operators"),
    ("x", "y"), ("y", "x"), ("an",) + NEW, ("a", "takaful") + OLD,
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def expected(rows, target):
    if target >= len(rows):
        return "missing_scope", rows
    row = rows[target]
    splits = []
    for i in range(len(row)):
        if i + 2 <= len(row) and row[i] == "an" and row[i + 1] == "operator":
            splits.append((row[:i], row[i + 2:]))
    if len(splits) != 1:
        return ("missing_anchor" if not splits else "ambiguous_anchor"), rows
    left, right = splits[0]
    return "applied", rows[:target] + (left + NEW + right,) + rows[target + 1:]


def verify():
    source = (ROOT / "scoped_content_v36.py").read_bytes()
    actual_blob = sha1(f"blob {len(source)}\0".encode() + source).hexdigest()
    require(actual_blob == ENGINE_BLOB, "unexpected exact engine blob")
    sys.path.insert(0, str(ROOT))
    sys.dont_write_bytecode = True
    import scoped_content_v36 as engine

    require(engine.OLD == OLD and engine.NEW == NEW, "token identity")
    require(len(ROWS) == len(set(ROWS)) == 20, "row inventory drift")
    status_counts = dict.fromkeys(("applied", "missing_scope", "missing_anchor", "ambiguous_anchor"), 0)
    sibling_checks = 0
    checked_rows = 0
    for n in range(4):
        keys = tuple((str(53 + i), "110C", "1") for i in range(n))
        for rows in product(ROWS, repeat=n):
            checked_rows += 1
            state = dict(zip(keys, rows))
            for target in (*range(n + 2), 42):
                scope = (str(53 + target), "110C", "1")
                expected_status, expected_rows = expected(rows, target)
                snapshot = dict(state)
                status, out = engine.substitute(state, scope)
                require(status == expected_status, "wrong status")
                require(state == snapshot, "input mutated")
                require(set(out) == set(keys), "key inventory changed")
                require(tuple(out[key] for key in keys) == expected_rows, "wrong full row output")
                if status == "applied":
                    for i, key in enumerate(keys):
                        if i != target:
                            require(out[key] == state[key], "outside row changed")
                            sibling_checks += 1
                else:
                    require(out == state, "refusal changed rows")
                status_counts[status] += 1

    controls = []
    for rows, target, wrong_rows in (
        ((OLD, ("x",)), 0, (NEW, ("y",))),
        ((("x",), OLD, ("y",)), 1, (("y",), NEW, ("x",))),
    ):
        keys = tuple((str(53 + i), "110C", "1") for i in range(len(rows)))
        state = dict(zip(keys, rows))
        status, out = engine.substitute(state, keys[target])
        wrong = dict(zip(keys, wrong_rows))
        require(status == "applied" and out != wrong, "mutant equality drift")
        require(engine.counts(out) == engine.counts(wrong), "mutant is not count-blind")
        controls.append(True)

    require(checked_rows == sum(20**n for n in range(4)), "row case inventory")
    require(sum(status_counts.values()) == sum(20**n * (n + 3) for n in range(4)), "target case inventory")
    return {
        "engine_blob": actual_blob,
        "row_inventory": len(ROWS),
        "row_lists": checked_rows,
        "status_counts": status_counts,
        "sibling_checks": sibling_checks,
        "count_blind_controls": len(controls),
        "legal_replay_eligible": False,
    }


if __name__ == "__main__":
    try:
        print(json.dumps(verify(), sort_keys=True, separators=(",", ":")))
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(2)
